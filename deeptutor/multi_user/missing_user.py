"""What happens when request-scoped identity is missing (invariant I2).

The personal profile keeps its historical behaviour: with no request user, the
caller falls back to the local admin user and the deployment workspace. Each
such fallback is counted (``context_fallback_total``).

The institutional profile switches this module to *fail closed* at startup:
every fallback point raises :class:`MissingContextError`, and the admin scope
itself is refused, so no code path can resolve the admin data root.

This module is deliberately dependency-free. Personal code calls it; it never
imports ``deeptutor.institution`` (I14).
"""

from __future__ import annotations

from collections import Counter
import threading

__all__ = [
    "MissingContextError",
    "context_fallback_counts",
    "context_fallback_total",
    "enable_fail_closed",
    "is_fail_closed",
    "on_admin_scope",
    "on_missing_user",
]

#: The five places that used to fall back to the local admin (G §1.1 F1–F5).
FALLBACK_POINTS = frozenset(
    {
        "get_current_user",
        "user_from_token_payload",
        "get_account_path_service",
        "resolve_owner",
        "admin_scope",
    }
)


class MissingContextError(RuntimeError):
    """Raised in the institutional profile when no Principal/context is set."""

    def __init__(self, point: str) -> None:
        super().__init__(f"missing request context at {point} (fail-closed profile)")
        self.point = point


_lock = threading.Lock()
_fail_closed = False
_counts: Counter[str] = Counter()


def enable_fail_closed(enabled: bool = True) -> None:
    """Called once by the institutional profile at startup (and by tests)."""
    global _fail_closed
    _fail_closed = enabled


def is_fail_closed() -> bool:
    return _fail_closed


def _count(point: str) -> None:
    with _lock:
        _counts[point] += 1


def on_missing_user(point: str) -> None:
    """Record a missing-user fallback; raise when the profile fails closed."""
    _count(point)
    if _fail_closed:
        raise MissingContextError(point)


def on_admin_scope() -> None:
    """The admin scope is legitimate in personal installs, refused otherwise."""
    if _fail_closed:
        _count("admin_scope")
        raise MissingContextError("admin_scope")


def reset_fallback_counts() -> None:
    """Called when the institutional profile starts: from then on the metric must
    stay at zero, so counts from the personal-mode phase are discarded."""
    with _lock:
        _counts.clear()


def context_fallback_total() -> int:
    with _lock:
        return sum(_counts.values())


def context_fallback_counts() -> dict[str, int]:
    with _lock:
        return dict(_counts)
