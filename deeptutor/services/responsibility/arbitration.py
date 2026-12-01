"""Ordering shared by participating native writers and the one canonical worker."""

from contextlib import contextmanager
import threading


class ControlBusy(RuntimeError):
    """The owner never entered G."""


class ControlArbiter:
    def __init__(self):
        self._lock = threading.RLock()
        self._local = threading.local()

    @contextmanager
    def source_update(self, *, blocking=True, timeout=-1):
        if not self._lock.acquire(blocking=blocking, timeout=timeout):
            raise ControlBusy("control_busy")
        try:
            yield
        finally:
            self._lock.release()

    @contextmanager
    def operation(self, owner, *, timeout):
        if not self._lock.acquire(timeout=timeout):
            raise ControlBusy("control_busy")
        try:
            if getattr(self._local, "owner", None) is not None:
                raise RuntimeError("nested canonical operation")
            self._local.owner = owner
            try:
                yield
            finally:
                del self._local.owner
        finally:
            self._lock.release()

    def owns_operation(self, owner):
        return getattr(self._local, "owner", None) is owner


CONTROL = ControlArbiter()
