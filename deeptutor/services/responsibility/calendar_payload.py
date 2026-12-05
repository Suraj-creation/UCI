"""The one bounded study-session payload accepted by the sandbox calendar."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import re

CALENDAR_TARGET = "test-aven-study-calendar"
CALENDAR_FORMAT = "aven-calendar-session-v1"


@dataclass(frozen=True)
class CalendarPayload:
    title: str
    start_utc: str
    end_utc: str

    @classmethod
    def parse(cls, content):
        try:
            value = json.loads(content)
            if (
                not isinstance(value, dict)
                or set(value) != {"format", "title", "start_utc", "end_utc"}
                or value["format"] != CALENDAR_FORMAT
            ):
                raise ValueError()
            title = value["title"]
            if (
                not isinstance(title, str)
                or title != title.strip()
                or not 1 <= len(title) <= 160
                or not title.isprintable()
            ):
                raise ValueError()
            times = []
            for key in ("start_utc", "end_utc"):
                stamp = value[key]
                if not isinstance(stamp, str) or not re.fullmatch(
                    r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", stamp
                ):
                    raise ValueError()
                times.append(datetime.fromisoformat(stamp))
            if not timedelta() < times[1] - times[0] <= timedelta(hours=24):
                raise ValueError()
            return cls(title, value["start_utc"], value["end_utc"])
        except (ValueError, TypeError, KeyError):
            raise ValueError("Invalid study session") from None


def calendar_bound(binding, account, target):
    return getattr(binding, "calendar_account", None) == account and target == CALENDAR_TARGET
