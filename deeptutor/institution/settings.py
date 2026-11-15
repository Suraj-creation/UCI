"""Validated settings for the ``institutional`` deployment profile (A2).

``deployment.json`` carries references only, never secrets:

    {"profile": "institutional",
     "tenant_key": "fintech-school",
     "database_settings_ref": "env:AVEN_DATABASE_URL",
     "object_storage_ref": "file:/srv/aven/object_storage.json",
     "public_base_url": "https://aven.example.org"}

A reference is ``env:NAME`` (process environment, injected by the host from
Secrets Manager) or ``file:/abs/path.json`` (a JSON object kept outside the
repository).
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse

from deeptutor.runtime.deployment_profile import DeploymentProfile

from .errors import InstitutionConfigError

_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]", "::1"}


def resolve_ref(ref: str, *, field: str) -> Any:
    """Resolve an ``env:`` or ``file:`` reference. Never logs the value."""
    if not isinstance(ref, str) or ":" not in ref:
        raise InstitutionConfigError(f"{field} must be an env: or file: reference")
    kind, _, target = ref.partition(":")
    if kind == "env":
        value = os.environ.get(target, "")
        if not value:
            raise InstitutionConfigError(f"{field}: environment variable {target} is not set")
        return value
    if kind == "file":
        path = Path(target)
        if not path.is_absolute() or not path.is_file():
            raise InstitutionConfigError(f"{field}: {target} is not an existing absolute path")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise InstitutionConfigError(f"{field}: unreadable settings file") from exc
    raise InstitutionConfigError(f"{field}: unsupported reference kind {kind!r}")


def is_valid_key(value: str) -> bool:
    return bool(_KEY_RE.match(value or ""))


@dataclass(frozen=True)
class MailSettings:
    """A12. ``provider`` is ``ses`` in any real deployment; ``recording`` keeps
    messages in memory and is accepted only for a localhost ``public_base_url``."""

    provider: str = "ses"
    region: str = "ap-south-1"
    from_address: str = ""
    sns_topic_arn: str = ""
    directory: str = ""  # provider ``file`` only (localhost end-to-end tests)

    @classmethod
    def from_raw(cls, raw: Any, *, local: bool) -> MailSettings:
        raw = raw or {}
        if not isinstance(raw, dict):
            raise InstitutionConfigError("mail must be an object")
        provider = str(raw.get("provider") or "ses")
        if provider not in {"ses", "recording", "file"}:
            raise InstitutionConfigError("mail.provider must be ses, recording or file")
        if provider in {"recording", "file"} and not local:
            raise InstitutionConfigError(f"mail.provider={provider} is allowed only on localhost")
        if provider == "file" and not raw.get("directory"):
            raise InstitutionConfigError("mail.directory is required for the file provider")
        region = str(raw.get("region") or "ap-south-1")
        if provider == "ses" and region != "ap-south-1":
            raise InstitutionConfigError("SES must run in ap-south-1 (IP-D40)")
        settings = cls(
            provider=provider,
            region=region,
            from_address=str(raw.get("from_address") or ""),
            sns_topic_arn=str(raw.get("sns_topic_arn") or ""),
            directory=str(raw.get("directory") or ""),
        )
        if provider == "ses" and "@" not in settings.from_address:
            raise InstitutionConfigError("mail.from_address is required for SES")
        return settings


@dataclass(frozen=True)
class InstitutionalSettings:
    tenant_key: str
    database_settings_ref: str
    public_base_url: str
    jwt_secret_ref: str = ""
    operator_key_ref: str = ""
    object_storage_ref: str | None = None
    mail: MailSettings = MailSettings(provider="recording")
    institutional_turns_enabled: bool = False
    local_demo_tutor: bool = False  # explicit localhost-only approval mode; never production certification
    storage_root: str = ""  # tenant KB roots on the app volume (C4)
    local: bool = False
    llm_routes: tuple = ()  # approved routes (E9); empty means no institutional call runs
    personal_chat_models: tuple = ()  # explicit logical defaults for absent personal grants only
    export_signing_key_ref: str = ""  # Ed25519 key for departure exports (E14, G §7.2)

    @classmethod
    def from_profile(cls, profile: DeploymentProfile) -> InstitutionalSettings:
        if not profile.is_institutional:
            raise InstitutionConfigError("deployment profile is not institutional")
        raw = profile.settings
        tenant_key = str(raw.get("tenant_key") or "")
        if not is_valid_key(tenant_key):
            raise InstitutionConfigError("tenant_key must be a lowercase slug")
        db_ref = raw.get("database_settings_ref")
        if not db_ref:
            raise InstitutionConfigError("database_settings_ref is required")
        base = str(raw.get("public_base_url") or "").rstrip("/")
        parsed = urlparse(base)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc:
            raise InstitutionConfigError("public_base_url must be an absolute URL")
        local = (parsed.hostname or "") in _LOCAL_HOSTS
        if parsed.scheme == "http" and not local:
            raise InstitutionConfigError("public_base_url must use https outside localhost")
        if raw.get("local_demo_tutor") and not local:
            raise InstitutionConfigError("local_demo_tutor is allowed only on localhost")
        from .llm_routes import parse_routes
        from .personal_models import parse_personal_chat_models

        routes = parse_routes(raw.get("llm_routes"))
        return cls(
            tenant_key=tenant_key,
            database_settings_ref=str(db_ref),
            public_base_url=base,
            jwt_secret_ref=str(raw.get("jwt_secret_ref") or ""),
            operator_key_ref=str(raw.get("operator_key_ref") or ""),
            object_storage_ref=raw.get("object_storage_ref"),
            mail=MailSettings.from_raw(raw.get("mail"), local=local),
            storage_root=str(raw.get("institution_storage_root") or ""),
            local=local,
            institutional_turns_enabled=bool(raw.get("institutional_turns_enabled")),
            local_demo_tutor=bool(raw.get("local_demo_tutor")),
            llm_routes=routes,
            personal_chat_models=parse_personal_chat_models(raw.get("personal_chat_models")),
            export_signing_key_ref=str(raw.get("export_signing_key_ref") or ""),
        )

    def object_store(self):
        """S3 (SSE-KMS, ap-south-1) in any real deployment; filesystem on localhost
        only. ``None`` when not configured: content operations then refuse."""
        from deeptutor.institution.content.storage import FilesystemObjectStore, S3ObjectStore

        if not self.object_storage_ref:
            return None
        spec = resolve_ref(self.object_storage_ref, field="object_storage_ref")
        if not isinstance(spec, dict):
            raise InstitutionConfigError("object_storage_ref must resolve to a JSON object")
        if spec.get("kind") == "s3":
            if not spec.get("bucket") or not spec.get("kms_key_id"):
                raise InstitutionConfigError("S3 object storage needs bucket and kms_key_id")
            return S3ObjectStore(spec["bucket"], kms_key_id=spec["kms_key_id"],
                                 region=spec.get("region", "ap-south-1"))
        if spec.get("kind") == "filesystem" and self.local:
            return FilesystemObjectStore(Path(spec["root"]))
        raise InstitutionConfigError("object storage must be s3 (filesystem only on localhost)")

    def resolved_storage_root(self) -> Path:
        if self.storage_root:
            path = Path(self.storage_root)
            if not path.is_absolute():
                raise InstitutionConfigError("institution_storage_root must be absolute")
            return path
        from deeptutor.runtime.home import get_runtime_home

        return get_runtime_home() / "data" / "institution"

    def jwt_secret(self) -> str:
        value = resolve_ref(self.jwt_secret_ref, field="jwt_secret_ref")
        if not isinstance(value, str) or len(value) < 32:
            raise InstitutionConfigError("jwt_secret_ref must resolve to at least 32 characters")
        return value

    def operator_key(self) -> bytes:
        """Fernet key that encrypts operator TOTP secrets at rest (A8)."""
        value = resolve_ref(self.operator_key_ref, field="operator_key_ref")
        if not isinstance(value, str) or len(value) != 44:
            raise InstitutionConfigError("operator_key_ref must resolve to a Fernet key")
        return value.encode()

    def database_url(self) -> str:
        value = resolve_ref(self.database_settings_ref, field="database_settings_ref")
        if isinstance(value, dict):
            value = value.get("url", "")
        if not isinstance(value, str) or not value.startswith("postgresql"):
            raise InstitutionConfigError("database_settings_ref must resolve to a postgresql URL")
        if value.startswith("postgresql://"):
            value = "postgresql+psycopg://" + value[len("postgresql://") :]
        return value

    @property
    def public_origin(self) -> str:
        parsed = urlparse(self.public_base_url)
        return f"{parsed.scheme}://{parsed.netloc}"

    @property
    def cookie_secure(self) -> bool:
        return urlparse(self.public_base_url).scheme == "https"
