from datetime import UTC, datetime, timedelta, timezone

from pydantic import ValidationError
import pytest

from deeptutor.services.responsibility.occurrence_models import (
    Configure,
    OccurrenceEnvelope,
    Schedule,
    Signal,
)
from deeptutor.services.responsibility.occurrence_policy import (
    format_stamp,
    latest_slot,
    parse_stamp,
    quiet_now,
    slot_due,
)

ID = "12345678-1234-4234-8234-123456789abc"
SCHEDULE = {
    "zone": "America/New_York",
    "minute_of_day": 150,
    "grace_minutes": 120,
    "triggers": ["schedule", "event", "context"],
    "quiet_start_minute": None,
    "quiet_end_minute": None,
    "max_notices_per_day": 3,
}
CUT = {
    "expected_scope_version": 1,
    "expected_control_version": 1,
    "expected_policy_revision": 0,
}
CONFIGURE = {
    "operation": "configure",
    **CUT,
    "grant_kind": "reusable",
    "reuse_grant_id": None,
    "max_occurrences": 3,
    "expires_at": "2026-11-19T18:00:00Z",
    "schedule": SCHEDULE,
}
SIGNAL = {
    "operation": "signal",
    **CUT,
    "trigger": "event",
    "event_id": ID,
    "slot_at": "2026-11-19T07:30:00Z",
}


def test_spring_gap_skips_the_missing_local_slot():
    schedule = Schedule.model_validate(SCHEDULE)
    now = datetime(2026, 3, 8, 8, tzinfo=UTC)

    assert latest_slot(schedule, now) == datetime(2026, 3, 7, 7, 30, tzinfo=UTC)
    assert slot_due(schedule, now) is None


def test_fall_repeat_uses_first_fold_even_when_observed_during_second_fold():
    schedule = Schedule.model_validate({**SCHEDULE, "minute_of_day": 90})
    now = datetime(2026, 11, 1, 6, 10, tzinfo=UTC)

    assert slot_due(schedule, now) == datetime(2026, 11, 1, 5, 30, tzinfo=UTC)


def test_yesterdays_slot_stays_due_through_the_grace_boundary():
    schedule = Schedule.model_validate(
        {**SCHEDULE, "zone": "UTC", "minute_of_day": 1430, "grace_minutes": 15}
    )
    now = datetime(2026, 11, 19, 0, 5, tzinfo=UTC)

    assert slot_due(schedule, now) == datetime(2026, 11, 18, 23, 50, tzinfo=UTC)
    assert slot_due(schedule, now + timedelta(microseconds=1)) is None


def test_quiet_window_crosses_midnight_in_the_configured_zone():
    schedule = Schedule.model_validate(
        {**SCHEDULE, "quiet_start_minute": 22 * 60, "quiet_end_minute": 6 * 60}
    )

    for hour in (3, 10):
        assert quiet_now(schedule, datetime(2026, 11, 19, hour, tzinfo=UTC))
    now = datetime(2026, 11, 19, 11, tzinfo=UTC)
    assert not quiet_now(schedule, now)
    assert not quiet_now(Schedule.model_validate(SCHEDULE), now)


def test_stamps_are_canonical_utc_whole_seconds():
    local = datetime(2026, 11, 19, 12, 30, 0, 999999, tzinfo=timezone(timedelta(hours=2)))
    stamp = "2026-11-19T10:30:00Z"

    assert format_stamp(local) == stamp
    assert parse_stamp(stamp) == datetime(2026, 11, 19, 10, 30, tzinfo=UTC)
    with pytest.raises(ValueError):
        format_stamp(local.replace(tzinfo=None))


def test_envelope_dispatches_valid_commands_and_preserves_the_closed_wire_shape():
    for command, model in ((CONFIGURE, Configure), (SIGNAL, Signal)):
        envelope = OccurrenceEnvelope.model_validate({"command_id": ID, "command": command})

        assert isinstance(envelope.command, model)
        assert envelope.model_dump(mode="json") == {"command_id": ID, "command": command}


@pytest.mark.parametrize(
    "change",
    [
        {"zone": "Local/Invented"},
        {"zone": "localtime"},
        {"minute_of_day": 1440},
        {"minute_of_day": True},
        {"grace_minutes": 0},
        {"grace_minutes": 121},
        {"triggers": []},
        {"triggers": ["event", "event"]},
        {"triggers": ["webhook"]},
        {"quiet_end_minute": -1},
        {"quiet_start_minute": 60},
        {"quiet_end_minute": 45},
        {"quiet_start_minute": 720, "quiet_end_minute": 720},
        {"max_notices_per_day": 4},
    ],
)
def test_schedule_rejects_invalid_or_unbounded_configuration(change):
    with pytest.raises(ValidationError):
        Schedule.model_validate({**SCHEDULE, **change})


@pytest.mark.parametrize("max_occurrences", [0, 4, "1"])
def test_configure_rejects_out_of_range_or_coerced_admission_bounds(max_occurrences):
    with pytest.raises(ValidationError):
        Configure.model_validate({**CONFIGURE, "max_occurrences": max_occurrences})


@pytest.mark.parametrize(
    "change",
    [
        {"trigger": "schedule"},
        {"event_id": "12345678-1234-1234-8234-123456789abc"},
        {"slot_at": "2026-11-19T07:30:00"},
        {"slot_at": "2026-11-19T07:30:00-05:00"},
        {"expected_policy_revision": -1},
        {"payload": {}},
        {"source": "webhook"},
    ],
)
def test_signal_rejects_malformed_or_non_fixture_events(change):
    with pytest.raises(ValidationError):
        OccurrenceEnvelope.model_validate({"command_id": ID, "command": {**SIGNAL, **change}})
