"""Read-only local evidence for a companion chat and its selected speech targets."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from ipaddress import ip_address
import json
from typing import Any, Literal
from urllib.parse import urlsplit

from deeptutor.multi_user.context import get_current_user
from deeptutor.multi_user.learning_access import inspect_learning_access
from deeptutor.multi_user.model_access import allowed_llm_options
from deeptutor.services.config.model_catalog import CATALOG_SECRET_MASK
from deeptutor.services.config.provider_links import provider_endpoint, resolve_profile_provider
from deeptutor.services.config.provider_runtime import (
    STT_PROVIDERS,
    TTS_PROVIDERS,
    VOICE_PROVIDER_ALIASES,
    resolve_stt_runtime_config,
    resolve_tts_runtime_config,
)
from deeptutor.services.voice.adapters import STT_ADAPTERS, TTS_ADAPTERS
from deeptutor.services.voice.adapters.dashscope import _tts_input, _tts_url
from deeptutor.services.voice.adapters.gemini import _model_id as gemini_model_id
from deeptutor.services.voice.base import VoiceProviderError
from deeptutor.services.voice.config import STTConfig, TTSConfig
from deeptutor.services.voice.options import voice_model_options
from deeptutor.services.workspace.context import WorkspaceScope


def _unique_row(rows: Any, identifier: Any) -> dict[str, Any]:
    if not isinstance(identifier, str) or not identifier.strip() or not isinstance(rows, list):
        raise ValueError("Missing selection")
    matches = [row for row in rows if isinstance(row, dict) and row.get("id") == identifier]
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous selection")
    return matches[0]


def _service_override(source: dict, kind: str | None) -> dict:
    override = (source.get("service_overrides") or {}).get(kind, {})
    return override if isinstance(override, dict) and override.get("enabled") is True else {}


def _checked_ref(row: dict) -> dict | None:
    if "provider_ref" not in row:
        return None
    ref = row["provider_ref"]
    if not isinstance(ref, dict):
        raise ValueError("Invalid provider reference")
    if "connection_id" in ref:
        fields = ["connection_id"]
        if "profile_id" in ref or "service" in ref:
            raise ValueError("Ambiguous provider reference")
    else:
        fields = ["service", "profile_id"]
    if not all(isinstance(ref.get(key), str) and ref[key].strip() for key in fields):
        raise ValueError("Incomplete provider reference")
    return ref


def _provider_source(
    catalog: dict, profile: dict, model: dict, kind: str
) -> tuple[str | list[str], str]:
    profile_ref = _checked_ref(profile)
    ref = _checked_ref(model) or profile_ref
    source = profile
    source_service = kind
    identity: str | list[str] = ""
    if "connection_id" in profile:
        _unique_row(catalog.get("connections"), profile["connection_id"])
    if ref is not None:
        if "connection_id" in ref:
            source = _unique_row(catalog.get("connections"), ref["connection_id"])
            source_service = source.get("source_service")
            identity = source["id"]
        else:
            source_service = ref["service"]
            source = _unique_row(catalog["services"][source_service]["profiles"], ref["profile_id"])
            if "provider_ref" in source:
                raise ValueError("Unresolved provider")
            identity = [source_service, source["id"]]
        override = _service_override(source, kind)
        if source.get("enabled", True) is not True or not (
            override.get("binding")
            or ref.get("binding")
            or source.get("binding")
            or source.get("provider")
        ):
            raise ValueError("No explicit provider")
    explicit_url = source.get("base_url", "")
    if "connection_id" in source:
        link = _unique_row(catalog.get("connections"), source["connection_id"])
        if link.get("enabled", True) is not True:
            raise ValueError("Unavailable connection")
        identity = link["id"]
        explicit_url = _service_override(link, source_service).get("base_url") or link.get(
            "base_url", ""
        )
    # A native registry default may produce a usable hosted endpoint but it is
    # never evidence of an explicitly installed custom or keyless loopback URL.
    explicit_url = explicit_url.strip() if isinstance(explicit_url, str) else ""
    override_url = _service_override(source, kind).get("base_url")
    if isinstance(override_url, str) and override_url.strip():
        explicit_url = override_url.strip()
    elif ref and explicit_url:
        explicit_url = provider_endpoint(explicit_url, source_service, kind)
    return identity, explicit_url


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def _usable_voice_settings(config: TTSConfig | STTConfig) -> bool:
    if isinstance(config, STTConfig):
        if config.adapter == "dashscope":
            return config.model.startswith("paraformer-realtime-") and "-8k-" not in config.model
        return True
    if config.adapter == "dashscope":
        # These native payload/URL builders validate the model, region, voice
        # and audio parameters locally; only synthesize() makes a request.
        _tts_url(config)
        _tts_input("", config)
    if config.adapter == "gemini":
        gemini_model_id(config.model)
    if config.adapter in ("minimax", "volcengine", "gemini") and not config.voice:
        return False
    if config.adapter == "mimo_tts" and config.model != "mimo-v2.5-tts":
        return False
    if config.adapter in ("mimo_tts", "gemini") and config.speed is not None:
        return False
    if config.adapter in ("minimax", "volcengine", "mimo_tts", "gemini"):
        options = voice_model_options(config.provider_name, "tts", config.model)
        fmt = config.response_format
        if config.adapter in ("gemini", "mimo_tts"):
            fmt = fmt.lower()
        if config.adapter == "gemini" and fmt == "pcm16":
            fmt = "pcm"
        if config.adapter == "mimo_tts" and fmt == "pcm":
            fmt = "pcm16"
        return fmt in options["formats"] and (
            not options.get("sample_rates") or config.sample_rate in options["sample_rates"]
        )
    return True


def configured_voice_selection(
    catalog: dict[str, Any], kind: Literal["stt", "tts"], principal: str, workspace: str
) -> str | None:
    """Bind an explicit, locally usable target to this principal and normalized scope."""
    if kind not in ("stt", "tts"):
        return None
    try:
        service = catalog["services"][kind]
        profile = _unique_row(service["profiles"], service["active_profile_id"])
        if profile.get("enabled", True) is not True or profile.get("provider_only"):
            return None
        model = _unique_row(profile["models"], service["active_model_id"])
        if (
            model.get("enabled", True) is not True
            or not isinstance(model.get("model"), str)
            or not model["model"].strip()
        ):
            return None
        identity, configured_url = _provider_source(catalog, profile, model, kind)
        effective = resolve_profile_provider(catalog, kind, profile, model)
        binding = effective["binding"].strip().lower().replace("-", "_")
        binding = VOICE_PROVIDER_ALIASES.get(binding, binding)
        providers = STT_PROVIDERS if kind == "stt" else TTS_PROVIDERS
        spec = providers[binding]  # The ordinary resolver maps unknown names to custom.
        adapters = STT_ADAPTERS if kind == "stt" else TTS_ADAPTERS
        if spec.adapter not in adapters:
            return None
        # This adapter automatically retries synthesis on another endpoint.
        if spec.adapter == "openrouter_tts":
            return None
        resolve = resolve_stt_runtime_config if kind == "stt" else resolve_tts_runtime_config
        config = resolve(catalog=catalog)
        base = config.base_url
        url = urlsplit(base)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username is not None
            or "?" in base
            or "#" in base
            or "\\" in base
            or any(char.isspace() for char in base)
        ):
            return None
        # Accessing port also rejects invalid values that urlsplit alone accepts.
        port = url.port
        explicit_url = bool(configured_url) and configured_url.rstrip("/") == base.rstrip("/")
        key = effective.get("api_key") or ""
        if (
            not isinstance(key, str)
            or key.strip() == CATALOG_SECRET_MASK
            or CATALOG_SECRET_MASK in config.extra_headers.values()
        ):
            return None
        if key.strip() in ("", "sk-no-key-required") and not (
            explicit_url and (spec.is_local or binding == "custom") and _loopback(url.hostname)
        ):
            return None
        if binding == "custom" and not explicit_url:
            return None
        if not _usable_voice_settings(config):
            return None
        hostname = f"[{url.hostname}]" if ":" in url.hostname else url.hostname
        origin = f"{url.scheme}://{hostname}" + (f":{port}" if port is not None else "")
        target = [
            1,
            principal,
            workspace,
            kind,
            profile["id"],
            model["id"],
            binding,
            config.model,
            identity,
            origin + url.path,
        ]
        encoded = json.dumps(target, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        IndexError,
        OverflowError,
        VoiceProviderError,
    ):
        # Malformed or unresolved catalog rows are unavailable; never try the first row.
        return None


@dataclass(frozen=True)
class CompanionChatAccess:
    principal: str
    options: dict[str, Any]
    chat_allowed: bool
    learning_restricted: bool | None

    def selection(
        self, catalog: dict[str, Any], scope: WorkspaceScope, kind: Literal["stt", "tts"]
    ) -> str | None:
        if scope.archived or self.learning_restricted is not False or not self.chat_allowed:
            return None
        return configured_voice_selection(catalog, kind, self.principal, scope.workspace_id)


def companion_chat_access(catalog: dict[str, Any], *, auth_enabled: bool) -> CompanionChatAccess:
    user = get_current_user()
    principal = f"user:{user.id}" if auth_enabled else "single-user"
    grant = None
    policy = None
    if not user.is_admin:
        sampled = inspect_learning_access(user)
        if sampled is None:
            return CompanionChatAccess(principal, {"active": None, "options": []}, False, None)
        grant, policy = sampled
    try:
        options = allowed_llm_options(catalog=catalog, grant=grant)
    except (AttributeError, KeyError, TypeError, ValueError):
        options = {"active": None, "options": []}
    chat_allowed = any(
        all(
            isinstance(row.get(key), str) and row[key].strip()
            for key in ("profile_id", "model_id", "model")
        )
        for row in options["options"]
    )
    if policy is not None:
        chat_allowed = (
            chat_allowed
            and "chat" in (policy.get("allowed_surfaces") or ["chat", "reading"])
            and "chat" in (policy.get("allowed_capabilities") or [])
        )
    return CompanionChatAccess(
        principal,
        options,
        chat_allowed,
        policy is not None,
    )
