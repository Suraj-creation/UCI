"""Browser transport over the separate, backend-owned responsibility-v1 domain."""

from typing import Literal

from deeptutor.services.responsibility.models import (
    Availability,
    ChangeEnvelope,
    CommandEnvelope,
    CommandResult,
    PositiveInteger,
    ResponsibilityDetail,
    Snapshot,
    StrictModel,
    UUID4String,
)


class CurrentVersions(StrictModel):
    record_version: PositiveInteger
    scope_version: PositiveInteger
    control_version: PositiveInteger


class ResponsibilityErrorDetail(StrictModel):
    code: str
    message: str
    outcome: Literal["not_applied", "unknown"]
    command_id: UUID4String | None = None
    current_versions: CurrentVersions | None = None


class ResponsibilityTransportError(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    error: ResponsibilityErrorDetail


class AccessLost(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    event: Literal["access_lost"] = "access_lost"


class ResponsibilityProtocolDocument(StrictModel):
    protocol: Literal["responsibility-v1"] = "responsibility-v1"
    protocol_version: Literal["1.0"] = "1.0"
    command: CommandEnvelope
    result: CommandResult
    error: ResponsibilityTransportError
    availability: Availability
    snapshot: Snapshot
    detail: ResponsibilityDetail
    change: ChangeEnvelope
    access_lost: AccessLost
