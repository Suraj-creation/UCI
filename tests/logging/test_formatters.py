"""ConsoleFormatter must surface exc_info, not swallow it.

Previously it printed only ``record.getMessage()``, so ``logger.error(...,
exc_info=True)`` produced a one-line summary on the console with no traceback —
hiding the real cause of failures (the stale SSL_CERT_FILE crash was diagnosed
only because the JSONL file handler still wrote the exception).
"""

from __future__ import annotations

import logging
import sys

from deeptutor.logging.formatters import ConsoleFormatter


def _make_record(msg: str, exc_info=None) -> logging.LogRecord:
    return logging.LogRecord(
        name="deeptutor.test.formatter",
        level=logging.ERROR,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=(),
        exc_info=exc_info,
        func="fn",
    )


def test_console_formatter_without_exc_info_has_no_traceback() -> None:
    out = ConsoleFormatter().format(_make_record("hello"))
    assert "hello" in out
    assert "Traceback" not in out


def test_console_formatter_appends_traceback() -> None:
    try:
        raise ValueError("kaboom")
    except ValueError:
        exc_info = sys.exc_info()
    out = ConsoleFormatter().format(_make_record("boom", exc_info=exc_info))
    assert "boom" in out
    assert "Traceback" in out
    assert "ValueError" in out
    assert "kaboom" in out


def test_event_fields_are_allow_listed_per_event_and_never_all_extras() -> None:
    import json

    from deeptutor.logging.formatters import JsonlFormatter

    record = _make_record("study_review.write_after_revocation")
    record.__dict__.update(
        event="study_review.write_after_revocation",
        owner_hash="0123456789abcdef",
        table="study_review_check_outcomes",
        answer="the learner's answer",  # not a §9.1 field: must never be written
    )
    entry = json.loads(JsonlFormatter().format(record))
    assert entry["event"] == "study_review.write_after_revocation"
    assert entry["fields"] == {
        "owner_hash": "0123456789abcdef",
        "table": "study_review_check_outcomes",
    }
    assert "learner" not in ConsoleFormatter().format(record)

    unlisted = _make_record("other.event")
    unlisted.__dict__.update(event="other.event", answer="x")
    assert "fields" not in json.loads(JsonlFormatter().format(unlisted))
    assert ConsoleFormatter().format(unlisted).endswith("other.event")


def test_every_s1_event_the_code_emits_has_an_allow_list() -> None:
    from pathlib import Path
    import re

    from deeptutor.logging.events import EVENT_FIELDS

    root = Path(__file__).resolve().parents[2]
    emitted = {
        name
        for package in ("deeptutor", "deeptutor_cli")
        for path in (root / package).rglob("*.py")
        for name in re.findall(
            r'"event":\s*"((?:study_review\.|entitlements\.)[a-z_.]+)"',
            path.read_text(encoding="utf-8"),
        )
    }
    assert emitted and emitted <= set(EVENT_FIELDS)
