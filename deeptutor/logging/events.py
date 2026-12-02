"""Allow-listed structured fields of named log events.

A record logged with `extra={"event": name, ...}` carries its fields as record attributes, which
the managed formatters would otherwise drop. Only the fields listed here per event are written,
never "all extras", so content can not leak by adding a key. Fields are identifiers, states,
counts and durations (FIRST_SLICE.md 9.1).
"""

from __future__ import annotations

import logging
from typing import Any

EVENT_FIELDS: dict[str, tuple[str, ...]] = {
    "study_review.upgrade": (
        "outcome",
        "copy_path",
        "bytes",
        "from_version",
        "to_version",
        "guidance_rows",
        "journal_mode",
    ),
    "study_review.profile_loaded": ("digest", "members", "native_check", "due_notices"),
    "study_review.availability": ("reason",),
    "study_review.incarnation": (
        "incarnation",
        "closed_attempts",
        "requeued",
        "stop_not_confirmed",
    ),
    "study_review.attempt_closed": (
        "review_id",
        "revision",
        "lease_id",
        "incarnation",
        "close_basis",
        "failure_class",
        "stage",
        "duration_ms",
        "reserved_tokens",
        "settled_tokens",
    ),
    "study_review.lease_lost": ("review_id", "revision", "lease_id"),
    "study_review.guidance_bound": ("review_id", "revision", "binding", "reason"),
    "study_review.check_scheduled": ("review_id", "revision", "binding", "remind", "due_notices"),
    "study_review.notice_transition": ("notice_id", "from", "to", "reason", "lag_s"),
    "study_review.native_write": (
        "review_id",
        "revision",
        "native_request_id",
        "result",
        "attempt",
        "duration_ms",
    ),
    "study_review.native_pending_age": ("native_request_id", "age_s"),
    "study_review.native_integrity": ("native_request_id", "kind"),
    "study_review.revocation_observed": ("owner_hash", "cause", "observed_at"),
    "study_review.access_restored_observed": (
        "owner_hash",
        "cause",
        "observed_at",
        "restored_at",
    ),
    "study_review.write_after_revocation": (
        "owner_hash",
        "table",
        "access_checked_at",
        "observed_at",
        "restored_at",
    ),
    "study_review.store_locked": ("lock_path",),
    "study_review.budget_exhausted": ("owner_hash", "reserved_24h"),
    "study_review.erased": ("owner_hash", "rows"),
    "study_review.erasure_suspended": ("absent_owners", "known_owners"),
    "study_review.copy_purged": (
        "outcome",
        "refusal",
        "copy_generation",
        "schema",
        "accounts",
        "named",
        "owner_hashes",
        "rows",
        "sidecars",
        "practice_backups",
        "dispositions",
    ),
    "entitlements.flag": ("enabled",),
}


def event_fields(record: logging.LogRecord) -> dict[str, Any]:
    """The allow-listed fields of `record`'s event, or nothing for an unlisted event."""
    event = getattr(record, "event", None)
    if not isinstance(event, str):
        return {}
    return {
        key: getattr(record, key) for key in EVENT_FIELDS.get(event, ()) if hasattr(record, key)
    }
