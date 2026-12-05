"""Pure rules of the guided later check: identities, windows, notice release, origin."""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from zoneinfo import ZoneInfo

import pytest

from deeptutor.services.responsibility import study_review_checks as checks
from deeptutor.services.responsibility.study_review_checks import (
    Release,
    Window,
    native_request_id,
    notice_id,
    notice_initial_state,
    notice_release,
    objective_rating,
    origin_record,
)

LONDON = ZoneInfo("Europe/London")
DAYTIME = Window("Europe/London", 480, 1260)  # 08:00-21:00
NEVER_TAKEN = lambda day: False  # noqa: E731


def local(year, month, day, hour=0, minute=0, second=0, zone=LONDON):
    return datetime(year, month, day, hour, minute, second, tzinfo=zone).timestamp()


def test_module_uses_only_the_standard_library():
    tree = ast.parse(Path(checks.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "no package-relative imports"
            imported.add(node.module.split(".")[0])
    assert imported <= {
        "__future__",
        "collections",
        "dataclasses",
        "datetime",
        "math",
        "typing",
        "uuid",
        "zoneinfo",
    }, imported


def test_identities_are_deterministic_32_hex_and_separated():
    first = native_request_id("review", 1, 7)
    assert first == native_request_id("review", 1, 7)
    assert re.fullmatch(r"[0-9a-f]{32}", first)
    others = {
        native_request_id("review", 1, 8),
        native_request_id("review", 2, 7),
        native_request_id("other", 1, 7),
        notice_id("review", 1),
    }
    assert first not in others and len(others) == 4
    assert re.fullmatch(r"[0-9a-f]{32}", notice_id("review", 1))
    assert notice_id("review", 1) == notice_id("review", 1) != notice_id("review", 2)
    # The key is pinned: changing the derivation would orphan every recorded link.
    import uuid

    assert checks.NS == uuid.uuid5(uuid.NAMESPACE_URL, "aven:study-review:native-check:v1")
    assert first == uuid.uuid5(checks.NS, "review:1:check:7").hex
    assert notice_id("review", 1) == uuid.uuid5(checks.NS, "review:1:check_due").hex


@pytest.mark.parametrize(
    "raw",
    [
        {"tz": "Europe/London", "start": 0, "end": 1440},
        {"tz": "Europe/London", "start": 480, "end": 1260},
        {"tz": "UTC", "start": 1380, "end": 1440},
        {"tz": "UTC", "start": 0, "end": 60},
        {"tz": "Pacific/Chatham", "start": 59, "end": 119},
    ],
)
def test_window_parse_accepts_valid_bounds(raw):
    window = Window.parse(raw)
    assert (window.tz, window.start, window.end) == (raw["tz"], raw["start"], raw["end"])
    assert window.as_dict() == raw
    with pytest.raises(Exception):
        window.start = 1  # frozen


@pytest.mark.parametrize(
    "raw",
    [
        None,
        [],
        "08:00",
        {},
        {"tz": "Europe/London", "start": 480},
        {"tz": "Not/AZone", "start": 480, "end": 1260},
        {"tz": "", "start": 480, "end": 1260},
        {"tz": "x" * 65, "start": 480, "end": 1260},
        {"tz": "../etc/passwd", "start": 480, "end": 1260},
        {"tz": 1, "start": 480, "end": 1260},
        {"tz": "localtime", "start": 480, "end": 1260},  # host-dependent
        {"tz": "posixrules", "start": 480, "end": 1260},
        {"tz": "Factory", "start": 480, "end": 1260},
        {"tz": "UTC", "start": -1, "end": 600},
        {"tz": "UTC", "start": 1440, "end": 1441},
        {"tz": "UTC", "start": 0, "end": 0},
        {"tz": "UTC", "start": 0, "end": 1441},
        {"tz": "UTC", "start": 600, "end": 600},
        {"tz": "UTC", "start": 600, "end": 540},
        {"tz": "UTC", "start": 600, "end": 659},  # shorter than an hour
        {"tz": "UTC", "start": 480.0, "end": 1260},
        {"tz": "UTC", "start": "480", "end": 1260},
        {"tz": "UTC", "start": True, "end": 1260},
        {"tz": "UTC", "start": 480, "end": 1260, "extra": 1},
    ],
)
def test_window_parse_rejects_invalid_zone_or_bounds(raw):
    with pytest.raises(ValueError):
        Window.parse(raw)


def test_initial_state_defers_a_due_time_outside_the_window():
    """AC-6 (unit): due 07:20 London with a 08:00-21:00 window is `deferred/quiet`."""
    due = local(2026, 11, 24, 7, 20)
    assert notice_initial_state(due, DAYTIME) == ("deferred", "quiet")
    assert notice_initial_state(local(2026, 11, 24, 7, 59, 59), DAYTIME) == ("deferred", "quiet")
    assert notice_initial_state(local(2026, 11, 24, 8, 0), DAYTIME) == ("pending", None)
    assert notice_initial_state(local(2026, 11, 24, 20, 59, 59), DAYTIME) == ("pending", None)
    assert notice_initial_state(local(2026, 11, 24, 21, 0), DAYTIME) == ("deferred", "quiet")


def test_release_waits_for_due_and_for_the_window_then_releases_once_open():
    """AC-6 (unit): 07:59:59 does not release, 08:00:00 does."""
    due = local(2026, 11, 24, 7, 20)
    assert notice_release(due, DAYTIME, due - 1, NEVER_TAKEN) is None
    assert notice_release(due, DAYTIME, local(2026, 11, 24, 7, 59, 59), NEVER_TAKEN) is None
    opened = local(2026, 11, 24, 8, 0, 0)
    assert notice_release(due, DAYTIME, opened, NEVER_TAKEN) == Release(
        "available", None, opened, "2026-11-24"
    )
    # Still open later the same morning, and closed again at 21:00.
    later = local(2026, 11, 24, 20, 59, 59)
    assert notice_release(due, DAYTIME, later, NEVER_TAKEN).available_at == later
    assert notice_release(due, DAYTIME, local(2026, 11, 24, 21, 0), NEVER_TAKEN) is None
    # A due time inside the window releases at due, not before.
    midday = local(2026, 11, 24, 12, 0)
    assert notice_release(midday, DAYTIME, midday - 1, NEVER_TAKEN) is None
    assert notice_release(midday, DAYTIME, midday, NEVER_TAKEN).state == "available"


def test_release_overnight_waits_for_the_next_morning_and_names_the_local_day():
    due = local(2026, 11, 24, 22, 30)
    assert notice_release(due, DAYTIME, local(2026, 11, 24, 23, 0), NEVER_TAKEN) is None
    assert notice_release(due, DAYTIME, local(2026, 11, 25, 3, 0), NEVER_TAKEN) is None
    release = notice_release(due, DAYTIME, local(2026, 11, 25, 8, 0), NEVER_TAKEN)
    assert (release.state, release.available_day) == ("available", "2026-11-25")


def test_a_taken_day_caps_without_taking_the_day():
    asked = []

    def taken(day):
        asked.append(day)
        return True

    due = local(2026, 11, 24, 7, 20)
    now = local(2026, 11, 24, 9, 0)
    assert notice_release(due, DAYTIME, now, taken) == Release("suppressed", "cap", None, None)
    assert asked == ["2026-11-24"]
    # Not asked while the notice is not yet releasable.
    asked.clear()
    assert notice_release(due, DAYTIME, local(2026, 11, 24, 7, 0), taken) is None
    assert asked == []


@pytest.mark.parametrize(
    ("window", "inside", "outside"),
    [
        (Window("UTC", 0, 1440), [(0, 0), (12, 0), (23, 59)], []),
        (Window("UTC", 0, 60), [(0, 0), (0, 59)], [(1, 0), (23, 59)]),
        (Window("UTC", 1380, 1440), [(23, 0), (23, 59)], [(0, 0), (22, 59)]),
        (Window("UTC", 480, 1260), [(8, 0), (20, 59)], [(7, 59), (21, 0)]),
    ],
)
def test_window_membership_at_the_zero_and_1440_bounds(window, inside, outside):
    for hour, minute in inside:
        now = local(2026, 6, 1, hour, minute, zone=timezone.utc)
        release = notice_release(0.0, window, now, NEVER_TAKEN)
        assert release is not None and release.state == "available", (hour, minute)
        assert notice_initial_state(now, window) == ("pending", None)
    for hour, minute in outside:
        now = local(2026, 6, 1, hour, minute, zone=timezone.utc)
        assert notice_release(0.0, window, now, NEVER_TAKEN) is None, (hour, minute)
        assert notice_initial_state(now, window) == ("deferred", "quiet")


def test_release_at_the_first_existing_in_window_minute_across_a_dst_gap():
    """AC-44: 01:00-09:00 London on 2026-03-29, when 01:00-02:00 does not exist."""
    window = Window("Europe/London", 60, 540)
    due = local(2026, 3, 28, 12, 0)
    before = datetime(2026, 3, 29, 0, 59, 59, tzinfo=timezone.utc).timestamp()  # 00:59:59 GMT
    first = datetime(2026, 3, 29, 1, 0, 0, tzinfo=timezone.utc).timestamp()  # 02:00:00 BST
    assert datetime.fromtimestamp(first, LONDON).hour == 2
    assert notice_release(due, window, before, NEVER_TAKEN) is None
    assert notice_release(due, window, first, NEVER_TAKEN) == Release(
        "available", None, first, "2026-03-29"
    )
    # The window closes at 09:00 BST, which is 08:00 UTC.
    last = datetime(2026, 3, 29, 7, 59, 59, tzinfo=timezone.utc).timestamp()
    over = datetime(2026, 3, 29, 8, 0, 0, tzinfo=timezone.utc).timestamp()
    assert notice_release(due, window, last, NEVER_TAKEN) is not None
    assert notice_release(due, window, over, NEVER_TAKEN) is None


def test_release_in_a_45_minute_offset_zone_uses_the_local_date():
    """AC-44: Chatham is UTC+12:45 (+13:45 in summer), so the local date can lead UTC."""
    chatham = ZoneInfo("Pacific/Chatham")
    window = Window("Pacific/Chatham", 480, 1260)
    due = local(2026, 7, 1, 12, 0, zone=chatham)
    opens = local(2026, 7, 2, 8, 0, zone=chatham)
    assert datetime.fromtimestamp(opens, chatham).utcoffset() == timedelta(hours=12, minutes=45)
    # 08:00 Chatham on 2 July is still 1 July in UTC.
    assert datetime.fromtimestamp(opens, timezone.utc).date().isoformat() == "2026-07-01"
    assert notice_release(due, window, opens - 1, NEVER_TAKEN) is None
    release = notice_release(due, window, opens, NEVER_TAKEN)
    assert (release.state, release.available_at, release.available_day) == (
        "available",
        opens,
        "2026-07-02",
    )


def test_a_repeated_hour_can_match_twice_but_never_leaves_the_window():
    window = Window("Europe/London", 60, 120)  # 01:00-02:00; 01:xx occurs twice on 2026-10-25
    due = local(2026, 10, 24, 12, 0)
    first_pass = datetime(2026, 10, 25, 0, 30, tzinfo=timezone.utc).timestamp()  # 01:30 BST
    second_pass = datetime(2026, 10, 25, 1, 30, tzinfo=timezone.utc).timestamp()  # 01:30 GMT
    for now in (first_pass, second_pass):
        assert notice_release(due, window, now, NEVER_TAKEN).available_day == "2026-10-25"
    assert notice_release(due, window, second_pass + 3600, NEVER_TAKEN) is None  # 02:30 GMT


@pytest.mark.parametrize(("correct", "rating"), [(True, "good"), (False, "again")])
def test_objective_rating_never_rates_above_good_or_defaults_a_missing_grade(correct, rating):
    assert objective_rating(correct) == rating


@pytest.mark.parametrize("not_a_grade", [None, 1, 0, "true", ""])
def test_objective_rating_refuses_anything_but_a_bool(not_a_grade):
    with pytest.raises(TypeError):
        objective_rating(not_a_grade)


def test_origin_record_is_the_frozen_unaided_but_retrievable_label():
    """AC-44/OD-3: never independent; the reference stays retrievable."""
    record = origin_record("7c1e" * 8, 1, 43512.4, False)
    assert record == {
        "schema": "aven.guided_check.v1",
        "kind": "guided_check",
        "review_id": "7c1e" * 8,
        "revision": 1,
        "aid": "none_offered",
        "reference_access": "retrievable",
        "exposure": "reviewed_reference",
        "delay_s": 43512.4,
        "preceded_by_native": False,
    }
    assert origin_record("r", 2, 1.0, True)["preceded_by_native"] is True
    assert origin_record("r", 2, 1.0, True) is not origin_record("r", 2, 1.0, True)
    assert "independent" not in str(record).lower()


@pytest.mark.parametrize(
    "args",
    [
        ("", 1, 1.0, False),
        ("r", 0, 1.0, False),
        ("r", True, 1.0, False),
        ("r", 1, -1.0, False),
        ("r", 1, float("nan"), False),
        ("r", 1, float("inf"), False),
        ("r", 1, 1.0, None),
        ("r", 1, 1.0, 1),
    ],
)
def test_origin_record_refuses_values_that_could_mislabel_the_event(args):
    with pytest.raises(ValueError):
        origin_record(*args)
