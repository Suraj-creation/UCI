"""Pure rules of the guided later check: identities, notice windows and the Practice origin.

Standard library only. No storage, no learning or Practice imports.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
import math
from typing import Literal, NamedTuple
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

NS = uuid5(NAMESPACE_URL, "aven:study-review:native-check:v1")
_MINUTES_PER_DAY = 1440
_MIN_WINDOW_MINUTES = 60
_ZONE_NAME_LIMIT = 64


def native_request_id(review_id: str, revision: int, guidance_version: int) -> str:
    """Idempotency key of the one Practice write a check may make (tx1 guidance version)."""
    return uuid5(NS, f"{review_id}:{revision}:check:{guidance_version}").hex


def notice_id(review_id: str, revision: int) -> str:
    return uuid5(NS, f"{review_id}:{revision}:check_due").hex


# Host-dependent pseudo-zones that ZoneInfo may resolve on some systems.
_PSEUDO_ZONES = frozenset({"localtime", "posixrules", "Factory"})


_KNOWN_ZONES = frozenset(available_timezones()) - _PSEUDO_ZONES


def _strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class Window:
    """Local quiet-hours snapshot: notices may be released at minutes in [start, end)."""

    tz: str
    start: int
    end: int

    @classmethod
    def parse(cls, raw: object) -> Window:
        if not isinstance(raw, dict) or set(raw) != {"tz", "start", "end"}:
            raise ValueError("A window needs exactly tz, start and end")
        tz, start, end = raw["tz"], raw["start"], raw["end"]
        if not isinstance(tz, str) or not 1 <= len(tz) <= _ZONE_NAME_LIMIT:
            raise ValueError("The window time zone must be a short name")
        if tz not in _KNOWN_ZONES:
            raise ValueError("Unknown window time zone")
        try:
            ZoneInfo(tz)
        except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
            raise ValueError("Unknown window time zone") from exc
        if not (_strict_int(start) and _strict_int(end)):
            raise ValueError("Window bounds must be whole minutes")
        if not (0 <= start <= _MINUTES_PER_DAY - 1 and 1 <= end <= _MINUTES_PER_DAY):
            raise ValueError("Window bounds must lie within one day")
        if end - start < _MIN_WINDOW_MINUTES:
            raise ValueError("A window must last at least one hour")
        return cls(tz, start, end)

    def as_dict(self) -> dict:
        return {"tz": self.tz, "start": self.start, "end": self.end}

    def local(self, at: float) -> tuple[int, str]:
        """Local minute of day and ISO date. DST gaps never occur here: only existing times map."""
        moment = datetime.fromtimestamp(at, ZoneInfo(self.tz))
        return moment.hour * 60 + moment.minute, moment.date().isoformat()

    def contains(self, at: float) -> bool:
        return self.start <= self.local(at)[0] < self.end


class Release(NamedTuple):
    state: Literal["available", "suppressed"]
    reason: Literal["cap"] | None
    available_at: float | None
    available_day: str | None


def notice_initial_state(
    due_at: float, window: Window
) -> tuple[Literal["pending", "deferred"], Literal["quiet"] | None]:
    """`deferred/quiet` when the check falls due outside the learner's hours."""
    return ("pending", None) if window.contains(due_at) else ("deferred", "quiet")


def notice_release(
    due_at: float, window: Window, now: float, day_taken: Callable[[str], bool]
) -> Release | None:
    """Decide a due notice now. `None` while it is not due or the window is closed.

    A capped notice never takes the day (it is written with no day), so the one that holds the
    day keeps the unique index. `day_taken` checks the (owner, workspace, local day) scope.
    """
    if now < due_at:
        return None
    minute, day = window.local(now)
    if not window.start <= minute < window.end:
        return None
    if day_taken(day):
        return Release("suppressed", "cap", None, None)
    return Release("available", None, now, day)


def objective_rating(correct: bool) -> Literal["again", "good"]:
    """Rating Practice accepts for an objectively graded check. Never above `good`."""
    if not isinstance(correct, bool):
        raise TypeError("An objective rating needs a definite grade")
    return "good" if correct else "again"


def origin_record(review_id: str, revision: int, delay_s: float, preceded: bool) -> dict:
    """The Practice origin label, built once at tx1 and sent verbatim on every write.

    The check offers no hint, but the reference stays retrievable from the review, so the event
    is never classed as independent (`aid = none_offered`, `reference_access = retrievable`).
    """
    if not isinstance(review_id, str) or not review_id:
        raise ValueError("An origin needs a review id")
    if not _strict_int(revision) or revision < 1:
        raise ValueError("An origin needs a revision of at least 1")
    if (
        isinstance(delay_s, bool)
        or not isinstance(delay_s, (int, float))
        or not math.isfinite(delay_s)
        or delay_s < 0
    ):
        raise ValueError("An origin needs a finite, non-negative delay")
    if not isinstance(preceded, bool):
        raise ValueError("preceded_by_native must be a bool")
    return {
        "schema": "aven.guided_check.v1",
        "kind": "guided_check",
        "review_id": review_id,
        "revision": revision,
        "aid": "none_offered",
        "reference_access": "retrievable",
        "exposure": "reviewed_reference",
        "delay_s": float(delay_s),
        "preceded_by_native": preceded,
    }
