"""Manually read, closed bodies for the additive test-effects surface."""

from typing import Literal

from deeptutor.services.responsibility.effects_models import (
    CombinedAccountingView,
    EffectCommandEnvelope,
    EffectCommandResult,
    EffectDetail,
    EffectsView,
)
from deeptutor.services.responsibility.models import StrictModel


class EffectsProtocolDocument(StrictModel):
    protocol: Literal["responsibility-effects-v1"] = "responsibility-effects-v1"
    command: EffectCommandEnvelope
    result: EffectCommandResult
    summary: EffectsView
    detail: EffectDetail
    accounting: CombinedAccountingView
