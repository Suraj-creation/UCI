"""Public re-exports for backend-owned, adapter-neutral turn contracts."""

from deeptutor.core.turn_request import (
    BookReference,
    ExplanationIntent,
    ExplanationRequest,
    LLMSelection,
    MemoryReference,
    NarrationResult,
    NotebookReference,
    OutgoingAttachment,
    ReadingReference,
    ReadingViewport,
    TimedMediaViewport,
    TurnRequest,
)

__all__ = [
    "BookReference",
    "ExplanationIntent",
    "ExplanationRequest",
    "NarrationResult",
    "LLMSelection",
    "MemoryReference",
    "NotebookReference",
    "OutgoingAttachment",
    "ReadingReference",
    "ReadingViewport",
    "TimedMediaViewport",
    "TurnRequest",
]
