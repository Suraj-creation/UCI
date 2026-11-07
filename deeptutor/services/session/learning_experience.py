"""Bounded restoration information, never an authorization or mastery record.

I3 legacy identities and optional I4 whole-delivery evidence share this bounded
namespace. Restoration independently verifies current source/narration; neither
stored evidence nor this schema grants authorization or proves understanding.
"""

from __future__ import annotations

import json
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_serializer,
    model_validator,
)

from deeptutor.services.voice.preparation import NarrationSpeechReceipt

MAX_CHECKPOINT_BYTES = 64 * 1024
MAX_SAFE_REVISION = 2**53 - 1
Identity = Annotated[str, Field(min_length=1, max_length=512)]
ShortIdentity = Annotated[str, Field(min_length=1, max_length=100)]


class CheckpointConflict(RuntimeError):
    def __init__(self, current_revision: int | None, *, invalid: bool = False):
        self.current_revision = current_revision
        self.code = "invalid_checkpoint" if invalid else "checkpoint_conflict"
        super().__init__(self.code)


class _Value(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class CheckpointSource(_Value):
    sessionId: ShortIdentity
    messageId: Identity
    unitId: Identity
    revision: Identity


class CheckpointTarget(_Value):
    kind: Literal["home_unit"]
    key: Identity
    revision: Identity
    source: CheckpointSource


class CheckpointBatch(_Value):
    sessionId: ShortIdentity
    messageId: Identity
    turnId: ShortIdentity
    contentRevision: Identity
    unitContract: Literal["lu1"]
    displayedUnitIds: list[Identity] = Field(min_length=1, max_length=128)


class CheckpointWholeDelivery(_Value):
    attemptId: Identity
    coverage: Literal["whole"]
    startedFromZero: Literal[True]
    naturalEnd: Literal[True]
    unskipped: Literal[True]

    @field_validator("startedFromZero", "naturalEnd", "unskipped", mode="before")
    @classmethod
    def exact_boolean(cls, value):
        if type(value) is not bool:
            raise ValueError("Delivery evidence requires exact boolean values")
        return value


class CheckpointNarration(_Value):
    id: Identity
    revision: Identity
    targetRevision: Identity
    deliveryRole: Literal["full", "recap", "clarification"]
    scriptDigest: Identity
    complete: bool
    speechReceipt: NarrationSpeechReceipt | None = None
    wholeDelivery: CheckpointWholeDelivery | None = None

    @model_validator(mode="after")
    def matching_delivery(self) -> Self:
        receipt = self.speechReceipt
        if receipt is not None and (
            receipt.target_revision != self.targetRevision
            or receipt.narration_revision != self.revision
            or receipt.raw_script_sha256 != self.scriptDigest
        ):
            raise ValueError("Speech receipt must match the exact narration and target")
        if self.wholeDelivery is not None and (receipt is None or not self.complete):
            raise ValueError("Whole delivery requires a complete matching speech receipt")
        return self

    @model_serializer(mode="wrap")
    def legacy_compatible_dump(self, handler):
        value = handler(self)
        for key in ("speechReceipt", "wholeDelivery"):
            if value.get(key) is None:
                value.pop(key, None)
        return value


class CheckpointUnit(_Value):
    target: CheckpointTarget
    state: Literal["not_started", "started", "completed", "uncertain"]
    narration: CheckpointNarration | None


class LearningExperienceDraft(_Value):
    v: Literal[1]
    mode: Literal["quiet", "interactive", "default"]
    experience_id: ShortIdentity
    batch: CheckpointBatch | None
    return_unit: Identity | None
    units: list[CheckpointUnit] = Field(max_length=128)

    @field_validator("v", mode="before")
    @classmethod
    def exact_version(cls, value):
        if type(value) is not int:
            raise ValueError("Checkpoint version must be integer one")
        return value

    @model_validator(mode="after")
    def bounded_batch(self) -> Self:
        if self.batch is None or self.mode == "default":
            if self.batch is not None or self.units or self.return_unit is not None:
                raise ValueError("An inactive or unbound experience has no batch or units")
        else:
            ids = [unit.target.source.unitId for unit in self.units]
            keys = [unit.target.key for unit in self.units]
            if (
                ids != self.batch.displayedUnitIds
                or len(set(ids)) != len(ids)
                or len(set(keys)) != len(keys)
            ):
                raise ValueError("Units must match the unique ordered displayed batch")
            if self.return_unit is not None and self.return_unit not in keys:
                raise ValueError("Return unit must belong to the current batch")
            for unit in self.units:
                source = unit.target.source
                if (
                    source.sessionId != self.batch.sessionId
                    or source.messageId != self.batch.messageId
                    or source.revision != unit.target.revision
                ):
                    raise ValueError("Unit source must match the current batch")
                if (
                    unit.narration is not None
                    and unit.narration.targetRevision != unit.target.revision
                ):
                    raise ValueError("Narration must match its target revision")
        if (
            len(
                json.dumps(self.model_dump(), ensure_ascii=False, separators=(",", ":")).encode(
                    "utf-8"
                )
            )
            > MAX_CHECKPOINT_BYTES
        ):
            raise ValueError("Checkpoint exceeds 64 KiB")
        return self


class LearningExperienceCheckpoint(LearningExperienceDraft):
    revision: int = Field(ge=1, le=MAX_SAFE_REVISION)


class LearningExperienceWrite(_Value):
    expected_revision: int = Field(ge=0, le=MAX_SAFE_REVISION)
    checkpoint: LearningExperienceDraft
