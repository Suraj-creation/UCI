"""In-process rate limits for authentication endpoints (A5).

ponytail: process memory is correct only because the pilot runs one worker
(IP-D37). Moving this to PostgreSQL is a recorded blocker before a second
worker is added (ADR-014).
"""

from __future__ import annotations

from collections import defaultdict, deque
import threading
import time

from deeptutor.institution.errors import RateLimited

_lock = threading.Lock()
_windows: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_failures: dict[str, tuple[int, float]] = {}

#: (limit, window seconds) per bucket.
LIMITS = {
    "login.ip": (30, 300),
    "reset.ip": (10, 900),
    "reset.email": (3, 3600),
    "verify.ip": (10, 900),
    "verify.email": (3, 3600),
    "claim.ip": (20, 900),
}
FAILURE_THRESHOLD = 5
MAX_DELAY = 900


def hit(bucket: str, key: str) -> None:
    limit, window = LIMITS[bucket]
    now = time.monotonic()
    with _lock:
        stamps = _windows[(bucket, key)]
        while stamps and stamps[0] <= now - window:
            stamps.popleft()
        if len(stamps) >= limit:
            retry = int(stamps[0] + window - now) + 1
            raise RateLimited("Too many attempts. Try again later.", headers={"Retry-After": str(retry)})
        stamps.append(now)


def check_backoff(account_key: str) -> None:
    """Progressive delay per account after repeated failures; never a permanent lock."""
    with _lock:
        count, until = _failures.get(account_key, (0, 0.0))
    remaining = until - time.monotonic()
    if remaining > 0:
        raise RateLimited(
            "Too many failed attempts. Try again later.",
            headers={"Retry-After": str(int(remaining) + 1)},
        )


def record_failure(account_key: str) -> None:
    with _lock:
        count, _ = _failures.get(account_key, (0, 0.0))
        count += 1
        delay = 0 if count < FAILURE_THRESHOLD else min(2 ** (count - FAILURE_THRESHOLD + 1), MAX_DELAY)
        _failures[account_key] = (count, time.monotonic() + delay)


def clear_failures(account_key: str) -> None:
    with _lock:
        _failures.pop(account_key, None)


def reset_all() -> None:
    """Tests only."""
    with _lock:
        _windows.clear()
        _failures.clear()
