"""Wire contracts for owner review, scoped recall and artifact withdrawal."""

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StrictBool, StringConstraints

from .models import (
    Fingerprint,
    NativeUID,
    NonnegativeInteger,
    PositiveInteger,
    StrictModel,
    UtcTimestamp,
    UUID4String,
)
from .u2_models import ArtifactName


def _visible(value):
    if not value.strip() or any(
        (ord(char) < 32 and char not in "\n\t")
        or 0xD800 <= ord(char) <= 0xDFFF
        or 0x202A <= ord(char) <= 0x202E
        or 0x2066 <= ord(char) <= 0x2069
        for char in value
    ):
        raise ValueError("plain text required")
    return value


MemoryText = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=4000), AfterValidator(_visible)
]
QueryText = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=200), AfterValidator(_visible)
]
Operation = Literal["propose", "approve", "reject", "delete", "withdraw"]
MemoryState = Literal["active", "superseded", "deleted", "expired", "expiry_pending", "withdrawn"]


class ArtifactReference(StrictModel):
    kind: Literal["artifact"]
    run_id: UUID4String
    name: ArtifactName
    sha256: Fingerprint


class NoticeReference(StrictModel):
    kind: Literal["notice"]
    run_id: UUID4String
    name: Literal["decision_report.md"]
    sha256: Fingerprint
    notice_id: UUID4String


SourceReference = Annotated[ArtifactReference | NoticeReference, Field(discriminator="kind")]


class _ScopedCommand(StrictModel):
    expected_scope_version: PositiveInteger


class Propose(_ScopedCommand):
    operation: Literal["propose"]
    text: MemoryText
    restricted: StrictBool
    expires_at: UtcTimestamp | None
    source: SourceReference | None
    previous_id: UUID4String | None


class Decide(_ScopedCommand):
    operation: Literal["approve", "reject"]
    review_id: UUID4String
    review_digest: Fingerprint


class Delete(_ScopedCommand):
    operation: Literal["delete"]
    memory_id: UUID4String


class Withdraw(_ScopedCommand):
    operation: Literal["withdraw"]
    source: ArtifactReference


class MemoryEnvelope(StrictModel):
    command_id: UUID4String
    command: Annotated[Propose | Decide | Delete | Withdraw, Field(discriminator="operation")]


class RecallQuery(StrictModel):
    query: QueryText


class RetainedSource(StrictModel):
    reference: SourceReference
    scope_version: PositiveInteger
    occurrence_id: UUID4String | None
    observed_at: UtcTimestamp | None
    published_at: UtcTimestamp
    attempt_no: PositiveInteger
    checkpoint_sha256: Fingerprint


class ArtifactVersion(StrictModel):
    run_id: UUID4String
    name: ArtifactName
    sha256: Fingerprint
    bytes: PositiveInteger
    scope_version: PositiveInteger
    occurrence_id: UUID4String | None
    notice_id: UUID4String | None
    published_at: UtcTimestamp
    attempt_no: PositiveInteger
    checkpoint_sha256: Fingerprint
    withdrawn: StrictBool
    intact: StrictBool


class Review(StrictModel):
    review_id: UUID4String
    scope_version: PositiveInteger
    text: MemoryText
    digest: Fingerprint
    restricted: StrictBool
    expires_at: UtcTimestamp | None
    source: RetainedSource | None
    previous_id: UUID4String | None
    proposed_at: UtcTimestamp


class MemoryRecord(StrictModel):
    memory_id: UUID4String
    previous_id: UUID4String | None
    scope_version: PositiveInteger
    state: MemoryState
    text: MemoryText | None
    restricted: StrictBool
    expires_at: UtcTimestamp | None
    source: RetainedSource | None
    basis: Literal["owner_statement", "owner_interpretation"]
    approved_by: NativeUID
    approved_at: UtcTimestamp
    approval_digest: Fingerprint | None


class MemoryView(StrictModel):
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    read_only: StrictBool
    pending_review_cleanup: NonnegativeInteger
    reviews: tuple[Review, ...]
    memories: tuple[MemoryRecord, ...]
    artifacts: tuple[ArtifactVersion, ...]
    next_artifact_offset: NonnegativeInteger | None


class RecallResult(StrictModel):
    memories: tuple[MemoryRecord, ...]


class MemoryReceipt(StrictModel):
    command_id: UUID4String
    operation: Operation
    subject_id: UUID4String
    committed_at: UtcTimestamp
    duplicate: StrictBool
