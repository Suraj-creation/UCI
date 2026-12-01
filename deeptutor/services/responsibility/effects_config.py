"""Closed, qualified operator binding for the fake-only level-4 exercise."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import hmac
import json
from pathlib import Path
import re
from types import MappingProxyType

from pydantic import SecretStr, TypeAdapter

from .effects import canonical_json
from .effects_models import EffectTargetView
from .models import NativeUID, UUID4String
from .occurrence_config import PARENT_ATTEMPTS_LIMIT as N6_PARENT_ATTEMPTS_LIMIT
from .u2_config import PARENT_ATTEMPTS_LIMIT

REQUIRED_EFFECT_LIMITS = MappingProxyType(
    {
        "canonical_bytes": 16384,
        "request_bytes": 32768,
        "approval_ttl_seconds": 300,
        "preparation_attempts": 1,
        "preparation_bytes": 16384,
        "preparation_fixture_units": 1,
        "preparation_slots": 1,
        "dispatch_attempts": 1,
        "dispatch_bytes": 278528,
        "dispatch_fixture_units": 16,
        "dispatch_slots": 1,
        "lookup_attempts": 0,
        "lookup_bytes": 16384,
        "lookup_fixture_units": 1,
        "lookup_slots": 0,
        "payer_recovery_reserve": 8,
        "fact_bytes": 4096,
        "facts_per_dispatch": 16,
        "facts_per_lookup": 4,
    }
)


@dataclass(frozen=True, slots=True)
class EffectTarget:
    account_id: str
    operation: str
    target: str
    audience: str | None


@dataclass(frozen=True, slots=True)
class EffectsBinding:
    digest: str
    store_id: str
    instance_id: str
    accounting_digest: str
    receiver_id: str
    receiver_key_fingerprint: str
    catalogue_version: str
    preparer_worker_ids: tuple[str, ...]
    targets: tuple[EffectTarget, ...]
    limits: object
    receiver_key: SecretStr = field(repr=False, compare=False)
    calendar_account: str | None = None
    calendar_port: int | None = None
    paired_account: str | None = None
    paired_workspace: str | None = None
    paired_port: int | None = None
    classroom_account: str | None = None
    classroom_id: str | None = None


class EffectsFileInvalid(ValueError):
    def __init__(self):
        super().__init__("invalid_effects_file")


def validate_effects(
    data, *, accounting, registration, u2=False, occurrences=False
) -> EffectsBinding:
    try:
        if (
            not isinstance(data, dict)
            or set(data) - {"sandbox_calendar", "paired_notes", "synthetic_classroom"}
            != {
                "profile",
                "store_id",
                "instance_id",
                "accounting_digest",
                "receiver",
                "catalogue_version",
                "preparer_worker_ids",
                "targets",
                "limits",
            }
            or data["profile"] != "evaluation-v1-effects"
            or data["catalogue_version"] != "fake-effects-v1"
        ):
            raise ValueError()
        receiver = data["receiver"]
        if not isinstance(receiver, dict) or set(receiver) != {"identity", "key"}:
            raise ValueError()
        if not isinstance(receiver["key"], str) or not re.fullmatch(
            r"[0-9a-f]{64}", receiver["key"]
        ):
            raise ValueError()
        limits = data["limits"]
        if (
            not isinstance(limits, dict)
            or set(limits) != set(REQUIRED_EFFECT_LIMITS)
            or any(type(v) is not int or v != REQUIRED_EFFECT_LIMITS[k] for k, v in limits.items())
        ):
            raise ValueError()
        terms = accounting.terms
        if (data["store_id"], data["instance_id"], data["accounting_digest"]) != (
            terms.store_id,
            terms.instance_id,
            accounting.digest,
        ) or terms.registration_digest != registration.digest:
            raise ValueError()
        allowed_attempts = (
            (N6_PARENT_ATTEMPTS_LIMIT,)
            if occurrences
            else (4, PARENT_ATTEMPTS_LIMIT)
            if u2
            else (4,)
        )
        if (
            terms.parent.attempts not in allowed_attempts
            or (
                terms.parent.checkpoint_bytes,
                terms.parent.fixture_units,
                terms.parent.fixture_units_recovery_reserve,
            )
            != (1048576, 40, 8)
            or (terms.attempt.attempts, terms.attempt.checkpoint_bytes, terms.attempt.fixture_units)
            != (1, 278528, 16)
            or any(
                p.open_attempts_ceiling not in ((1, 2) if u2 else (1,))
                or p.fixture_units_ceiling != 48
                for p in terms.payers
            )
        ):
            raise ValueError()
        workers = data["preparer_worker_ids"]
        if (
            not isinstance(workers, list)
            or not workers
            or len(workers) != len(set(workers))
            or any(w not in registration.worker_ids for w in workers)
        ):
            raise ValueError()
        if u2:
            from deeptutor.u2_fixture.identity import WORKER_STAGES

            if not set(workers).isdisjoint(WORKER_STAGES):
                raise ValueError()
        targets, identities = [], set()
        allowed = {a for p in terms.payers for a in p.member_account_ids}
        if not isinstance(data["targets"], list) or not 1 <= len(data["targets"]) <= 200:
            raise ValueError()
        for item in data["targets"]:
            if not isinstance(item, dict) or set(item) != {
                "account_id",
                "operation",
                "target",
                "audience",
            }:
                raise ValueError()
            account = TypeAdapter(NativeUID).validate_python(item["account_id"])
            public = EffectTargetView.model_validate(
                {k: item[k] for k in ("operation", "target", "audience")}
            )
            if account not in allowed or (public.operation == "message.send") != (
                public.audience is not None
            ):
                raise ValueError()
            target = EffectTarget(account, public.operation, public.target, public.audience)
            identity = (account, public.operation, public.target, public.audience)
            if identity in identities:
                raise ValueError()
            identities.add(identity)
            targets.append(target)
        calendar = data.get("sandbox_calendar")
        if "sandbox_calendar" in data:
            from .calendar_payload import CALENDAR_TARGET

            if (
                not isinstance(calendar, dict)
                or set(calendar) != {"account_id", "port"}
                or type(calendar["port"]) is not int
                or not 1024 <= calendar["port"] <= 65535
                or (calendar["account_id"], "document.update", CALENDAR_TARGET, None)
                not in identities
            ):
                raise ValueError()
        from .models import WorkspaceID
        from .paired_copy_payload import TARGET as PAIRED_TARGET

        paired = data.get("paired_notes")
        paired_targets = {item for item in identities if item[2] == PAIRED_TARGET}
        if "paired_notes" in data:
            if (
                not isinstance(paired, dict)
                or set(paired) != {"account_id", "workspace_id", "port"}
                or type(paired["port"]) is not int
                or not 1024 <= paired["port"] <= 65535
                or not isinstance(paired["workspace_id"], str)
                or paired_targets != {(paired["account_id"], "document.update", PAIRED_TARGET, None)}
                or (calendar and paired["port"] == calendar["port"])
            ):
                raise ValueError()
            TypeAdapter(WorkspaceID).validate_python(paired['workspace_id'])
        elif paired_targets:
            raise ValueError()
        classroom = data.get("synthetic_classroom")
        if "synthetic_classroom" in data:
            if (
                not isinstance(classroom, dict)
                or set(classroom) != {"account_id", "class_id"}
                or not isinstance(classroom["class_id"], str)
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", classroom["class_id"])
                or (
                    classroom["account_id"], "document.update", "test-aven-classroom-share", None
                ) not in identities
            ):
                raise ValueError()
        for identity in (data["store_id"], data["instance_id"], receiver["identity"]):
            TypeAdapter(UUID4String).validate_python(identity)
        digest = hashlib.sha256(canonical_json(data)).hexdigest()
        secret = bytes.fromhex(receiver["key"])
        if any(
            hmac.compare_digest(secret, worker_secret)
            for worker_secret in getattr(registration, "secrets", {}).values()
        ):
            raise ValueError()
        return EffectsBinding(
            digest,
            data["store_id"],
            data["instance_id"],
            accounting.digest,
            receiver["identity"],
            hashlib.sha256(secret).hexdigest(),
            "fake-effects-v1",
            tuple(workers),
            tuple(targets),
            MappingProxyType(dict(limits)),
            SecretStr(receiver["key"]),
            calendar["account_id"] if calendar else None,
            calendar["port"] if calendar else None,
            paired["account_id"] if paired else None,
            paired["workspace_id"] if paired else None,
            paired["port"] if paired else None,
            classroom["account_id"] if classroom else None,
            classroom["class_id"] if classroom else None,
        )
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError, RecursionError):
        raise EffectsFileInvalid() from None


def effects_path(home: Path) -> Path:
    return home / "data" / "system" / "aven-effects" / "effects.json"


def read_effects(
    home, profile, registration, accounting, *, u2=False, occurrences=False
) -> EffectsBinding | None:
    # Local import avoids making the ledger's value-only binding import config,
    # which already imports the ledger's limit values.
    from .config import ProfileError, _finite, _qualify_operator_file, _unique

    path = _qualify_operator_file(effects_path(home))
    if path is None:
        return None
    if registration is None or accounting is None:
        raise ProfileError("effects_requires_accounting")
    try:
        with path.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError()
        data = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        binding = validate_effects(
            data, accounting=accounting, registration=registration, u2=u2, occurrences=occurrences
        )
        if (binding.store_id, binding.instance_id) != (
            profile.store_id,
            profile.authority.instance_id,
        ):
            raise ValueError()
        return binding
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        raise ProfileError("invalid_effects_file") from None
