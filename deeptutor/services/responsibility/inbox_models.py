"""Scoped Inbox metadata for existing native decision and result subjects."""

from typing import Annotated, Literal

from pydantic import Field, StrictBool

from .effects_models import TargetID
from .models import PositiveInteger, StrictModel, UtcTimestamp, UUID4String
from .occurrence_models import OccurrenceReport

INBOX_LIMIT = 50
InboxFilter = Literal["decisions", "results", "acknowledged"]


class InboxDecision(StrictModel):
    kind: Literal["decision"]
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    intent_id: UUID4String
    action_id: UUID4String
    approval_id: UUID4String
    review_revision: PositiveInteger
    operation: Literal["message.send", "document.update"]
    target: TargetID
    audience: TargetID | None
    available_at: UtcTimestamp
    expires_at: UtcTimestamp


class InboxResult(StrictModel):
    kind: Literal["result"]
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    occurrence_id: UUID4String
    run_id: UUID4String
    notice_id: UUID4String
    available_at: UtcTimestamp
    acknowledged_at: UtcTimestamp | None
    report: OccurrenceReport | None


InboxItem = Annotated[InboxDecision | InboxResult, Field(discriminator="kind")]


class InboxView(StrictModel):
    items: Annotated[tuple[InboxItem, ...], Field(max_length=INBOX_LIMIT)]
    read_only: StrictBool
    has_more: StrictBool


class InboxPage(InboxView):
    next_after: str | None
