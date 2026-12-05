"""The backend contract: drive one connected agent as a subagent.

A backend knows how to report whether its local or remote runtime is usable
(:meth:`detect`), and how to put one question to it while streaming native
events (:meth:`consult`). Runtime-specific flags, protocols, event schemas, and
session resumption live behind this interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import asyncio
from collections.abc import Awaitable, Callable
from typing import final

from deeptutor.services.subagent.config import BackendConfig
from deeptutor.services.subagent.process_tree import StopNotConfirmed
from deeptutor.services.subagent.types import (
    EVENT_ERROR,
    ConsultResult,
    DetectResult,
    SubagentEvent,
)

# Called once per native event as it streams in. Backends must await it so
# backpressure (e.g. a slow WebSocket consumer) is respected.
OnEvent = Callable[[SubagentEvent], Awaitable[None]]
LOCAL_RUN_TIMEOUT_SECONDS = 15 * 60


def local_cli_block_reason() -> str | None:
    """Use the deployment's auth mode, independent of user settings and role."""
    from deeptutor.services.auth import AUTH_ENABLED

    return "Not available on a shared server." if AUTH_ENABLED else None


class SubagentBackend(ABC):
    """Drive one subagent through a local CLI, remote API, or Partner."""

    kind: str
    display_name: str
    cli_command: str
    # Local-CLI backends are detected on this machine. A non-local backend can
    # opt into connection discovery with ``detectable``; Partners use their
    # own list and sit out detection.
    local_cli: bool = True
    detectable: bool = False

    @abstractmethod
    async def detect(self) -> DetectResult:
        """Report whether this backend is configured and usable."""

    @abstractmethod
    async def consult(
        self,
        question: str,
        *,
        on_event: OnEvent,
        cwd: str | None = None,
        session_id: str | None = None,
        config: BackendConfig | None = None,
        images: list[str] | None = None,
        partner_id: str | None = None,
    ) -> ConsultResult:
        """Put one question to the subagent and stream every native event.

        ``session_id`` resumes the backend's prior session for this turn (so the
        subagent keeps context across AVEN's successive questions); the
        returned :class:`ConsultResult` carries the session id to thread into the
        next consult. ``images`` are local file paths the user forwarded with the
        question (Codex attaches them with ``-i``; Claude Code is pointed at them
        for its Read tool). ``partner_id`` names the bound partner for the partner
        backend (the other backends ignore it).
        """


class LocalCliBackend(SubagentBackend):
    """Authorize host access before invoking any local adapter code."""

    @final
    async def detect(self) -> DetectResult:
        reason = local_cli_block_reason()
        if reason is not None:
            return DetectResult(
                kind=self.kind,
                display_name=self.display_name,
                available=False,
                detail=reason,
                blocked_reason="shared_server",
            )
        return await self._detect()

    @final
    async def consult(
        self,
        question: str,
        *,
        on_event: OnEvent,
        cwd: str | None = None,
        session_id: str | None = None,
        config: BackendConfig | None = None,
        images: list[str] | None = None,
        partner_id: str | None = None,
    ) -> ConsultResult:
        reason = local_cli_block_reason()
        if reason is not None:
            await on_event(SubagentEvent(kind=EVENT_ERROR, text=reason))
            return ConsultResult(success=False, error=reason, event_count=1)
        deadline = asyncio.timeout(LOCAL_RUN_TIMEOUT_SECONDS)
        try:
            async with deadline:
                return await self._consult(
                    question,
                    on_event=on_event,
                    cwd=cwd,
                    session_id=session_id,
                    config=config,
                    images=images,
                    partner_id=partner_id,
                )
        except TimeoutError:
            if not deadline.expired():
                raise
            reason = "Run timed out."
        except StopNotConfirmed as exc:
            reason = str(exc)
        try:
            await asyncio.wait_for(on_event(SubagentEvent(kind=EVENT_ERROR, text=reason)), 2)
        except TimeoutError:
            return ConsultResult(success=False, error=reason)
        return ConsultResult(success=False, error=reason, event_count=1)

    @abstractmethod
    async def _detect(self) -> DetectResult:
        """Inspect the runtime after host access has been authorized."""

    @abstractmethod
    async def _consult(
        self,
        question: str,
        *,
        on_event: OnEvent,
        cwd: str | None = None,
        session_id: str | None = None,
        config: BackendConfig | None = None,
        images: list[str] | None = None,
        partner_id: str | None = None,
    ) -> ConsultResult:
        """Run the adapter after host access has been authorized."""


__all__ = ["LocalCliBackend", "OnEvent", "SubagentBackend", "local_cli_block_reason"]
