"""Bounded cleanup for institutional SSE responses, including client disconnects."""

from collections.abc import Callable, Iterator
import logging
import threading

import anyio
from starlette.responses import StreamingResponse

logger = logging.getLogger(__name__)
_END = object()


class _ClosingIterator:
    """Request closure without calling close() on an executing generator."""

    def __init__(self, source: Iterator[str]):
        self.source = source
        self.lock = threading.Lock()
        self.stopping = threading.Event()
        self.closed = False

    def _close_locked(self):
        if not self.closed:
            self.closed = True
            close = getattr(self.source, "close", None)
            if close:
                close()

    def advance(self):
        with self.lock:
            if self.stopping.is_set():
                return _END
            try:
                return next(self.source)
            except StopIteration:
                return _END
            finally:
                if self.stopping.is_set():
                    self._close_locked()

    def close(self):
        self.stopping.set()
        if self.lock.acquire(blocking=False):
            try:
                self._close_locked()
            finally:
                self.lock.release()


class InstitutionStreamingResponse(StreamingResponse):
    """Close the sync producer and terminalize even a never-started turn."""

    def __init__(self, source: Iterator[str], *, on_closed: Callable[[], None], **kwargs):
        self._iterator = _ClosingIterator(source)
        super().__init__(self._iterate(), **kwargs)
        self._on_closed = on_closed
        self.cleanup_timeout_seconds = 5.0

    async def _iterate(self):
        while True:
            # Do not hold an ASGI disconnect hostage to a blocked provider
            # read. The worker retains its quota slot and closes the producer
            # as soon as that bounded provider request advances/returns.
            chunk = await anyio.to_thread.run_sync(self._iterator.advance, abandon_on_cancel=True)
            if chunk is _END:
                return
            yield chunk

    async def _cleanup(self, action: Callable[[], None]) -> None:
        with anyio.move_on_after(self.cleanup_timeout_seconds, shield=True) as scope:
            try:
                await anyio.to_thread.run_sync(action, abandon_on_cancel=True)
            except Exception as exc:
                # Provider/database exception strings can contain credentials.
                logger.warning("Institution stream cleanup failed: %s", type(exc).__name__)
        if scope.cancel_called:
            logger.warning("Institution stream cleanup exceeded its time limit")

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            try:
                await self._cleanup(self._iterator.close)
            finally:
                # Closing an unstarted Python generator does not run its
                # finally block. The store preserves existing terminal states.
                await self._cleanup(self._on_closed)
