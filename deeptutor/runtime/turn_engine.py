"""Shared lower-level execution engine used by every application adapter."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from deeptutor.core.context import UnifiedContext
from deeptutor.core.stream import StreamEvent

if TYPE_CHECKING:
    from deeptutor.services.llm.factory import CompletionReceipt


class TurnEngine:
    """Execute an assembled context through the canonical orchestrator."""

    def __init__(self, capability_registry=None) -> None:  # noqa: ANN001
        self.capability_registry = capability_registry

    async def execute(self, context: UnifiedContext) -> AsyncIterator[StreamEvent]:
        # Lazy loading avoids provider/plugin import side effects at process
        # boot and leaves one stable patch point for tests and embedders.
        from deeptutor.runtime.orchestrator import ChatOrchestrator

        orchestrator = (
            ChatOrchestrator()
            if self.capability_registry is None
            else ChatOrchestrator(capability_registry=self.capability_registry)
        )
        async for event in orchestrator.handle(context):
            yield event

    async def complete_private_study_review(
        self, selection: dict[str, str], content: str, instructions: str, schema: dict | None = None
    ) -> CompletionReceipt:
        """Invoke the pinned model without chat tools, history, or public events."""
        from deeptutor.services.llm.capabilities import get_capability
        from deeptutor.services.llm.factory import complete_with_config_receipt
        from deeptutor.services.model_selection.runtime import resolve_llm_config_for_selection
        from deeptutor.services.session.turns.model_selection import resolve_turn_model_selection

        resolved = resolve_turn_model_selection(selection)
        keys = ("profile_id", "model_id")
        if not resolved or any(
            not selection.get(key) or resolved.get(key) != selection[key] for key in keys
        ):
            raise PermissionError("The selected review model is no longer available.")
        config = resolve_llm_config_for_selection(resolved)
        response_format = {"type": "json_object"}
        if schema is not None and get_capability(
            config.provider_name or config.binding, "supports_json_schema", config.model
        ):
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": "study_review", "schema": schema},
            }
        return await complete_with_config_receipt(
            config,
            content,
            system_prompt=instructions,
            response_format=response_format,
            max_retries=0,
            max_tokens=3072,
            allow_image_fallback=False,
        )


_default_engine: TurnEngine | None = None


def get_turn_engine() -> TurnEngine:
    global _default_engine
    if _default_engine is None:
        _default_engine = TurnEngine()
    return _default_engine


__all__ = ["TurnEngine", "get_turn_engine"]
