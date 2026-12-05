"""Pure clock matching and fake notice values for the closed N6 fixture."""

from datetime import UTC, date, datetime, time, timedelta
from fnmatch import fnmatchcase
from zoneinfo import ZoneInfo

from .occurrence_models import Schedule

NOTICE_SUBJECT = "Synthetic U2 result available"
_NOTICE_BODY = "Owner notice {notice_id}. Retained decision report SHA-256: {digest}."
_HEX = "[0-9a-f]"
NOTICE_BODY_GLOB = _NOTICE_BODY.format(
    notice_id="-".join((_HEX * 8, _HEX * 4, "4" + _HEX * 3, "[89ab]" + _HEX * 3, _HEX * 12)),
    digest=_HEX * 64,
)


def is_generated_notice(draft) -> bool:
    return (
        draft.operation == "message.send"
        and draft.subject == NOTICE_SUBJECT
        and fnmatchcase(draft.body, NOTICE_BODY_GLOB)
    )


def _as_utc(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("an aware datetime is required")
    return value.astimezone(UTC)


def format_stamp(value: datetime) -> str:
    return _as_utc(value).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_stamp(value: str) -> datetime:
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() != timedelta(0):
        raise ValueError("a UTC timestamp is required")
    return stamp.astimezone(UTC)


def latest_slot(schedule: Schedule, now: datetime, *, weekdays=None) -> datetime | None:
    """Return the latest daily slot as a UTC instant, skipping missing wall times."""
    now = _as_utc(now)
    zone = ZoneInfo(schedule.zone)
    day = now.astimezone(zone).date()
    hour, minute = divmod(schedule.minute_of_day, 60)
    wall_time = time(hour, minute, tzinfo=zone, fold=0)
    for _ in range(8 if weekdays is not None else 4):
        candidate = datetime.combine(day, wall_time)
        slot = candidate.astimezone(UTC)
        if (
            (weekdays is None or day.weekday() in weekdays)
            and slot <= now
            and slot.astimezone(zone).replace(tzinfo=None) == candidate.replace(tzinfo=None)
        ):
            return slot
        if day == date.min:
            return None
        day -= timedelta(days=1)
    return None


def slot_due(schedule: Schedule, now: datetime) -> datetime | None:
    slot = latest_slot(schedule, now)
    if slot is not None and now - slot <= timedelta(minutes=schedule.grace_minutes):
        return slot
    return None


def quiet_now(schedule: Schedule, now: datetime) -> bool:
    start, end = schedule.quiet_start_minute, schedule.quiet_end_minute
    if start is None or end is None:
        return False
    local = _as_utc(now).astimezone(ZoneInfo(schedule.zone))
    minute = 60 * local.hour + local.minute
    if start <= end:
        return start <= minute < end
    return minute >= start or minute < end


def notice_draft(notice_id: str, digest: str, target: str, audience: str) -> dict[str, str]:
    return dict(
        operation="message.send",
        target=target,
        audience=audience,
        subject=NOTICE_SUBJECT,
        body=_NOTICE_BODY.format(notice_id=notice_id, digest=digest),
    )
