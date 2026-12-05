"""Strict identities and signed receipts used on the effects wire."""

from __future__ import annotations

from datetime import datetime
import hashlib
import hmac
import json
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictBool, StringConstraints

# Leave headroom below SQLite's signed 64-bit boundary; never wrap or reset.
MAX_INTEGER = (1 << 63) - 2
PositiveInteger = Annotated[int, Field(strict=True, ge=1, le=MAX_INTEGER)]
NonnegativeInteger = Annotated[int, Field(strict=True, ge=0, le=MAX_INTEGER)]
UUID4String = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    ),
]
Fingerprint = Annotated[str, StringConstraints(strict=True, pattern=r"^[0-9a-f]{64}$")]


def _utc_timestamp(value: str) -> str:
    if not (value.endswith("Z") or value.endswith("+00:00")):
        raise ValueError("timestamp must be RFC3339 UTC")
    datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value


UtcTimestamp = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$",
    ),
    AfterValidator(_utc_timestamp),
]


def _native_identity(value: str) -> str:
    # Opaque native identities (including ws_* and local-admin), never UUID
    # coercion. Source membership is separately rechecked under the owner gate.
    if value in {".", ".."} or any(ord(char) < 32 or char in "/\\" for char in value):
        raise ValueError("invalid native identity")
    return value


NativeUID = Annotated[
    str,
    StringConstraints(strict=True, min_length=1, max_length=255),
    AfterValidator(_native_identity),
]
WorkspaceID = Annotated[
    str, StringConstraints(strict=True, max_length=255), AfterValidator(_native_identity)
]


class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, allow_inf_nan=False, validate_default=True
    )


TargetID = Annotated[str, StringConstraints(strict=True, pattern=r"^test-[a-z0-9][a-z0-9-]{0,62}$")]


class ProviderFact(StrictModel):
    receipt_id: UUID4String
    receiver_id: UUID4String
    store_epoch: UUID4String
    operation_id: UUID4String
    action_id: UUID4String
    attempt_id: UUID4String
    digest: Fingerprint
    target: TargetID
    outcome: Literal["unknown", "succeeded", "failed"] = "unknown"
    fixture_units: NonnegativeInteger | None = None
    byte_count: NonnegativeInteger | None = None
    usage_final: StrictBool = False
    stopped: StrictBool | None = None
    observed_invocations: NonnegativeInteger = 0
    committed_effects: NonnegativeInteger = 0
    signature: Fingerprint


def canonical_json(value) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def fact_body(fact: ProviderFact) -> bytes:
    return canonical_json(fact.model_dump(mode="json", exclude={"signature"}))


def sign_fact(fact: ProviderFact, key: bytes) -> ProviderFact:
    signature = hmac.new(
        key, b"aven-effects-receiver-v1\n" + fact_body(fact), hashlib.sha256
    ).hexdigest()
    return fact.model_copy(update={"signature": signature})
