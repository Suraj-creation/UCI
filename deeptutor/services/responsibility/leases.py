"""In-memory attempt leases against a caller-supplied monotonic clock. No I/O.

Leases need not survive a restart: startup closure ends every open attempt.
Validity is decided only by the monotonic `now` the owner passes in; the
optional `contact_at` text is a display stamp carried verbatim, never compared.
An expired lease is never extended or re-granted; only a write closes it.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType


class LeaseRefused(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class LeaseFact:
    expired: bool
    last_contact_mono: float
    last_contact_wall: str | None


@dataclass(slots=True)
class _Lease:
    fence: int
    holder: str
    deadline: float
    last_contact_mono: float
    last_contact_wall: str | None


class LeaseTable:
    def __init__(self, lease_ms: int):
        if type(lease_ms) is not int or lease_ms < 1:
            raise ValueError("lease_ms must be a positive integer")
        self._duration = lease_ms / 1000
        self._lease_ms = lease_ms
        self._leases: dict[Hashable, _Lease] = {}

    def grant(
        self, key: Hashable, fence: int, holder: str, now: float, *, contact_at: str | None = None
    ) -> None:
        """Start the lease of a just-committed claim; a key is granted once."""
        if key in self._leases:
            raise ValueError("lease already granted for this attempt")
        self._leases[key] = _Lease(fence, holder, now + self._duration, now, contact_at)

    def renew(self, key: Hashable, fence: int, now: float, *, contact_at: str | None = None) -> int:
        """Extend a current lease to now + lease_ms; return the remaining ms."""
        lease = self._leases.get(key)
        if lease is None:
            raise LeaseRefused("attempt_closed")
        if lease.fence != fence:
            raise LeaseRefused("stale_fence")
        if now >= lease.deadline:
            raise LeaseRefused("lease_expired")
        lease.deadline = now + self._duration
        lease.last_contact_mono = now
        lease.last_contact_wall = contact_at
        return self._lease_ms

    def expired(self, now: float) -> frozenset:
        return frozenset(key for key, lease in self._leases.items() if now >= lease.deadline)

    def drop(self, keys: Iterable[Hashable]) -> None:
        for key in keys:
            self._leases.pop(key, None)

    def snapshot(self, now: float) -> Mapping[Hashable, LeaseFact]:
        return MappingProxyType(
            {
                key: LeaseFact(
                    now >= lease.deadline, lease.last_contact_mono, lease.last_contact_wall
                )
                for key, lease in self._leases.items()
            }
        )
