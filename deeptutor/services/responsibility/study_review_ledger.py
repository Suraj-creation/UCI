"""Private SQLite custody for the study-review pilot.

The responsibility owner is the only caller. It supplies current authority and
verified results. A lease permits writing only to the revision that issued it.
"""

from __future__ import annotations

from collections.abc import Iterable
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import logging
import math
import os
from pathlib import Path
import sqlite3
import time
from typing import Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

from .study_review_checks import (
    Window,
    native_request_id,
    notice_initial_state,
    notice_release,
    objective_rating,
    origin_record,
)
from .study_review_checks import (
    notice_id as make_notice_id,
)
from .study_review_errors import (
    StudyReviewCapacity,
    StudyReviewConflict,
    StudyReviewNotFound,
    StudyReviewUnavailable,
)
from .study_review_guidance import (
    ANSWER_LIMIT,
    CHECK_DELAY_SECONDS,
    GuidanceAction,
    GuidedPractice,
    GuidedQuestions,
    visible_phase,
)

logger = logging.getLogger(__name__)

_APPLICATION_ID = 0x41565256
_SCHEMA_VERSION = 3
_UPGRADE_ATTEMPTS = 8
_MIGRATION_BUSY_SECONDS = 5.0
_COPY_RETRY_SECONDS = 0.2
_WAL_TRIES = 5
_WAL_BACKOFF_SECONDS = 0.4
# OD-17 (clarified 2026-11-26): reserved output tokens per ACCOUNT (owner_id), summed across every
# workspace of the deployment's store, per rolling day. The name predates the clarification.
_MEMBER_TOKEN_CEILING = 61_440
_MEMBER_TOKEN_WINDOW = 86_400
_OUTCOME_RETENTION_SECONDS = 180 * 86_400  # OD-5
_ERASURE_CONFIRM_SECONDS = 86_400
_RELEASE_PAGES = 8
_NOTICE_OPEN = frozenset({"pending", "deferred", "available"})
_CHECK_OPEN_ENTRIES = ("due_checks", "continue", "direct")
_CHECK_OPEN = "check_open:"
_CHECK_OPEN_UNCOUNTED = "check_open_uncounted:"
_TRANSACTION_SECONDS = 1.0
_MAX_OPEN = 3
_MAX_ATTEMPTS = 3
_MAX_LIST = 100
_RETIRE_BATCH = 16
_MAX_REVISION = 2**63 - 1  # SQLite INTEGER
_MAX_DOCUMENT_BYTES = 262144
_MAX_STAGE_OUTPUT_TOKENS = 3072
_OUTPUT_TOKEN_KEYS = {"completion_tokens", "output_tokens"}
_USAGE_TOKEN_KEYS = _OUTPUT_TOKEN_KEYS | {
    "prompt_tokens",
    "input_tokens",
    "total_tokens",
    "reasoning_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
    "cached_tokens",
}
_USAGE_PHASES = {"draft": "drafting", "verification": "verifying"}
_PHASES = ("queued", "reading", "drafting", "verifying", "verified")
_RESULT_STATES = {"ready", "partial"}
_FINISH_STATES = _RESULT_STATES | {"failed", "blocked", "stop_not_confirmed"}
_STOP_REASONS = {
    "cancelled": "owner_cancelled",
    "blocked": "pilot_access_changed",
    "failed": "worker_interrupted",
}
_CONTROL_STATES = {
    "complete": {"ready"},
    "accept_partial": {"partial"},
    "request_changes": {
        "ready",
        "partial",
        "completed",
        "accepted_partial",
        "failed",
        "blocked",
        "cancelled",
        "stop_not_confirmed",
    },
    "cancel": {"queued", "working", "blocked", "failed", "partial"},
    "retry": {"failed", "blocked", "stop_not_confirmed"},
}
_SCHEMA = (
    """CREATE TABLE study_review_items (
        id TEXT PRIMARY KEY,
        owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL, session_id TEXT NOT NULL,
        title TEXT NOT NULL, source TEXT NOT NULL, criteria TEXT NOT NULL, model TEXT NOT NULL,
        created_at REAL NOT NULL, expires_at REAL NOT NULL CHECK(expires_at > created_at),
        retired_at REAL,
        latest_revision INTEGER NOT NULL CHECK(latest_revision >= 1),
        UNIQUE(id, owner_id, workspace_id),
        FOREIGN KEY(id, latest_revision) REFERENCES study_review_revisions(id, revision)
            DEFERRABLE INITIALLY DEFERRED,
        CHECK(retired_at IS NULL OR (title='' AND session_id='' AND source='{}' AND criteria='[]' AND model='{}'))
    ) STRICT""",
    """CREATE TABLE study_review_revisions (
        id TEXT NOT NULL REFERENCES study_review_items(id),
        revision INTEGER NOT NULL CHECK(revision >= 1),
        created_at REAL NOT NULL, updated_at REAL NOT NULL, retired_at REAL,
        status TEXT NOT NULL CHECK(status IN (
            'queued','working','ready','partial','failed','blocked','stopping',
            'stop_not_confirmed','cancelled','completed','accepted_partial'
        )),
        phase TEXT NOT NULL CHECK(phase IN ('queued','reading','drafting','verifying','verified')),
        reason TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
        lease_id TEXT UNIQUE, lease_expires_at REAL,
        stop_target TEXT CHECK(stop_target IN ('cancelled','blocked','failed')),
        draft TEXT, result TEXT,
        PRIMARY KEY(id, revision),
        CHECK((lease_id IS NULL) = (lease_expires_at IS NULL)),
        CHECK(retired_at IS NOT NULL OR (status IN ('working','stopping')) = (lease_id IS NOT NULL)),
        CHECK(retired_at IS NOT NULL OR (status IN ('ready','partial','completed','accepted_partial')) = (result IS NOT NULL)),
        CHECK(retired_at IS NULL OR (note='' AND reason='' AND draft IS NULL AND result IS NULL AND lease_id IS NULL))
    ) STRICT""",
    """CREATE TABLE study_review_attempts (
        lease_id TEXT PRIMARY KEY,
        id TEXT NOT NULL, revision INTEGER NOT NULL,
        started_at REAL NOT NULL, expires_at REAL NOT NULL CHECK(expires_at > started_at),
        ended_at REAL,
        FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision)
    ) STRICT""",
    """CREATE TABLE study_review_usage (
        lease_id TEXT NOT NULL REFERENCES study_review_attempts(lease_id),
        stage TEXT NOT NULL CHECK(stage IN ('draft','verification')),
        reserved_output_tokens INTEGER NOT NULL CHECK(reserved_output_tokens BETWEEN 1 AND 3072),
        reserved_at REAL NOT NULL,
        output_tokens INTEGER CHECK(output_tokens >= 0),
        usage TEXT,
        settled_at REAL,
        PRIMARY KEY(lease_id, stage),
        CHECK((settled_at IS NULL) = (output_tokens IS NULL)),
        CHECK((settled_at IS NULL) = (usage IS NULL))
    ) STRICT""",
    """CREATE TABLE study_review_receipts (
        owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL, command_id TEXT NOT NULL,
        fingerprint TEXT NOT NULL, id TEXT NOT NULL, revision INTEGER NOT NULL,
        action TEXT NOT NULL, created_at REAL NOT NULL,
        PRIMARY KEY(owner_id, workspace_id, command_id),
        FOREIGN KEY(id, owner_id, workspace_id) REFERENCES study_review_items(id, owner_id, workspace_id),
        FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision)
    ) STRICT""",
    "CREATE INDEX study_review_scope ON study_review_items(owner_id, workspace_id, session_id)",
    """CREATE INDEX study_review_expiry ON study_review_items(expires_at) WHERE retired_at IS NULL""",
    """CREATE INDEX study_review_unretired_revisions
       ON study_review_revisions(id, revision) WHERE retired_at IS NULL""",
    """CREATE INDEX study_review_unsettled_attempts
       ON study_review_attempts(id, revision, expires_at) WHERE ended_at IS NULL""",
    """CREATE INDEX study_review_recent_receipts
       ON study_review_receipts(owner_id, workspace_id, created_at DESC, command_id)""",
)
_GUIDANCE_SCHEMA = """CREATE TABLE study_review_guidance (
    id TEXT NOT NULL, revision INTEGER NOT NULL,
    version INTEGER NOT NULL CHECK(version >= 1),
    phase TEXT NOT NULL CHECK(phase IN ('question','comparison','scheduled','checked','finished')),
    position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 3),
    responses TEXT NOT NULL, due_at REAL, check_answer TEXT,
    last_command TEXT NOT NULL, updated_at REAL NOT NULL,
    PRIMARY KEY(id, revision),
    FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
    CHECK((phase IN ('scheduled','checked')) = (due_at IS NOT NULL)),
    CHECK((phase = 'checked') = (check_answer IS NOT NULL))
) STRICT"""
# Frozen v2 definition above and `_SCHEMA` are kept only to recognise legacy stores.
_GUIDANCE_SCHEMA_V3 = """CREATE TABLE study_review_guidance (
    id TEXT NOT NULL, revision INTEGER NOT NULL,
    version INTEGER NOT NULL CHECK(version >= 1),
    binding TEXT NOT NULL DEFAULT 'private' CHECK(binding IN ('private','practice')),
    phase TEXT NOT NULL CHECK(phase IN ('question','comparison','scheduled','submitted','checked','finished')),
    position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 3),
    responses TEXT NOT NULL,
    due_at REAL,
    check_answer TEXT,
    submitted_at REAL,
    self_assessment TEXT CHECK(self_assessment IN ('got_it','partly','not_yet')),
    remind INTEGER NOT NULL DEFAULT 0 CHECK(remind IN (0,1)),
    window_json TEXT,
    last_command TEXT NOT NULL, updated_at REAL NOT NULL,
    PRIMARY KEY(id, revision),
    FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
    CHECK((phase IN ('scheduled','submitted','checked')) = (due_at IS NOT NULL)),
    CHECK((phase IN ('submitted','checked')) = (submitted_at IS NOT NULL)),
    CHECK(binding = 'practice' OR phase != 'submitted'),
    CHECK(binding = 'practice' OR (phase = 'checked') = (check_answer IS NOT NULL)),
    CHECK(binding = 'private' OR (phase IN ('submitted','checked')) = (check_answer IS NOT NULL)),
    CHECK(self_assessment IS NULL OR (binding = 'private' AND phase = 'checked')),
    CHECK(remind = 0 OR window_json IS NOT NULL)
) STRICT"""
_GUIDANCE_REBUILD = (
    _GUIDANCE_SCHEMA_V3.replace(
        "CREATE TABLE study_review_guidance (", "CREATE TABLE study_review_guidance_v3 (", 1
    ),
    """INSERT INTO study_review_guidance_v3
       (id, revision, version, binding, phase, position, responses, due_at, check_answer,
        submitted_at, self_assessment, remind, window_json, last_command, updated_at)
       SELECT id, revision, version, 'private', phase, position, responses, due_at, check_answer,
              CASE WHEN phase = 'checked' THEN updated_at END, NULL, 0, NULL, last_command, updated_at
       FROM study_review_guidance""",
    "DROP TABLE study_review_guidance",
    "ALTER TABLE study_review_guidance_v3 RENAME TO study_review_guidance",
)
_V3_STATEMENTS = (
    """CREATE TABLE study_review_check_outcomes (
        id TEXT NOT NULL, revision INTEGER NOT NULL,
        owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
        native_owner TEXT NOT NULL CHECK(native_owner = 'practice'),
        native_request_id TEXT NOT NULL UNIQUE CHECK(length(native_request_id) = 32),
        entry_id INTEGER NOT NULL CHECK(entry_id > 0),
        entry_version INTEGER NOT NULL CHECK(entry_version >= 0),
        state TEXT NOT NULL CHECK(state IN ('pending','recorded','refused')),
        refusal TEXT CHECK(refusal IN ('native_conflict','native_source_unavailable','access_lost')),
        pending_answer TEXT,
        self_report INTEGER NOT NULL CHECK(self_report IN (0,1)),
        confidence INTEGER CHECK(confidence BETWEEN 1 AND 4),
        rating TEXT NOT NULL CHECK(rating IN ('again','hard','good','easy')),
        correct INTEGER CHECK(correct IN (0,1)),
        native_due_at REAL,
        origin_json TEXT NOT NULL,
        aid TEXT NOT NULL DEFAULT 'none_offered' CHECK(aid = 'none_offered'),
        reference_access TEXT NOT NULL DEFAULT 'retrievable' CHECK(reference_access = 'retrievable'),
        exposure TEXT NOT NULL DEFAULT 'reviewed_reference' CHECK(exposure = 'reviewed_reference'),
        delay_seconds REAL NOT NULL CHECK(delay_seconds >= 43200),
        preceded_by_native INTEGER NOT NULL DEFAULT 0 CHECK(preceded_by_native IN (0,1)),
        access_checked_at REAL,
        late INTEGER NOT NULL DEFAULT 0 CHECK(late IN (0,1)),
        offer_id TEXT, offer_version INTEGER, signal_revision TEXT,
        created_at REAL NOT NULL, recorded_at REAL, retain_until REAL NOT NULL,
        PRIMARY KEY(id, revision),
        FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
        CHECK((state = 'pending') = (pending_answer IS NOT NULL)),
        CHECK((state = 'refused') = (refusal IS NOT NULL)),
        CHECK((state = 'recorded') = (recorded_at IS NOT NULL)),
        CHECK(state != 'recorded' OR self_report = 1 OR correct IS NOT NULL),
        CHECK(self_report = 0 OR correct IS NULL),
        CHECK(state != 'recorded' OR access_checked_at IS NOT NULL OR late = 1),
        CHECK(retain_until > created_at)
    ) STRICT""",
    """CREATE INDEX study_review_pending_outcomes
       ON study_review_check_outcomes(created_at) WHERE state = 'pending'""",
    "CREATE INDEX study_review_outcome_retention ON study_review_check_outcomes(retain_until)",
    "CREATE INDEX study_review_outcome_owner ON study_review_check_outcomes(owner_id)",
    """CREATE TABLE study_review_notices (
        notice_id TEXT PRIMARY KEY CHECK(length(notice_id) = 32),
        id TEXT NOT NULL, revision INTEGER NOT NULL,
        kind TEXT NOT NULL CHECK(kind = 'check_due'),
        owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
        due_at REAL NOT NULL, window_json TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('pending','deferred','available','acknowledged','suppressed')),
        reason TEXT CHECK(reason IN (
            'quiet','cap','stale','superseded_by_native','superseded_by_revision',
            'access_lost','opt_in_off','expired'
        )),
        created_at REAL NOT NULL,
        available_at REAL, available_day TEXT, acknowledged_at REAL,
        UNIQUE(id, revision, kind),
        FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
        CHECK((state IN ('available','acknowledged')) = (available_at IS NOT NULL AND available_day IS NOT NULL)
              OR (state = 'suppressed' AND available_at IS NOT NULL AND available_day IS NOT NULL)),
        CHECK((state = 'acknowledged') = (acknowledged_at IS NOT NULL)),
        CHECK((state IN ('deferred','suppressed')) = (reason IS NOT NULL))
    ) STRICT""",
    """CREATE UNIQUE INDEX study_review_notice_daily
       ON study_review_notices(owner_id, workspace_id, available_day)
       WHERE available_day IS NOT NULL""",
    """CREATE INDEX study_review_open_notices ON study_review_notices(due_at)
       WHERE state IN ('pending','deferred','available')""",
    "CREATE INDEX study_review_notice_scope ON study_review_notices(owner_id, workspace_id, state)",
    """CREATE TABLE study_review_shadow_notices (
        id TEXT NOT NULL, revision INTEGER NOT NULL,
        owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
        due_at REAL NOT NULL, window_json TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('waiting','would_release','would_cap','closed')),
        would_release_at REAL, would_release_day TEXT,
        PRIMARY KEY(id, revision),
        FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
        CHECK((state IN ('would_release','would_cap')) = (would_release_at IS NOT NULL))
    ) STRICT""",
    """CREATE TABLE study_review_erasure_candidates (
        owner_id TEXT PRIMARY KEY,
        absent_since REAL NOT NULL
    ) STRICT""",
    """CREATE TABLE study_review_incarnations (
        incarnation INTEGER PRIMARY KEY CHECK(incarnation >= 1),
        started_at REAL NOT NULL
    ) STRICT""",
    "ALTER TABLE study_review_attempts ADD COLUMN owner_incarnation INTEGER",
    """ALTER TABLE study_review_attempts ADD COLUMN close_basis TEXT
       CHECK(close_basis IN ('finished','lease_expired','owner_restart','fenced','stopped','fenced_no_effect'))""",
)
_GUIDANCE_SCOPE = """
    WHERE i.owner_id=? AND i.workspace_id=? AND r.id=? AND r.revision=?
      AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL AND r.result IS NOT NULL
"""
_GUIDANCE_JOIN = " JOIN study_review_guidance AS g ON g.id=r.id AND g.revision=r.revision"
_RELEASABLE_NOTICE = """
    FROM study_review_notices AS n
    JOIN study_review_items AS i ON i.id=n.id
    JOIN study_review_revisions AS r ON r.id=n.id AND r.revision=n.revision
    JOIN study_review_guidance AS g ON g.id=n.id AND g.revision=n.revision
    LEFT JOIN study_review_shadow_notices AS s ON s.id=n.id AND s.revision=n.revision
    WHERE n.state IN ('pending','deferred') AND g.phase='scheduled' AND g.remind=1
      AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL
      AND (s.state IS NULL OR s.state IN ('waiting','closed'))
"""
_RECORD_FIELDS = """
    SELECT i.id, i.owner_id, i.workspace_id, i.latest_revision, i.expires_at,
        i.title, i.source, i.criteria, i.model, r.revision, r.created_at, r.updated_at,
        r.status, r.phase, r.reason, r.note, r.attempts, r.lease_id, r.lease_expires_at,
        r.stop_target, r.draft IS NOT NULL AS has_draft,
        (i.retired_at IS NOT NULL OR r.retired_at IS NOT NULL) AS retired,
"""
_JOIN = " FROM study_review_items AS i JOIN study_review_revisions AS r USING(id)"
_RECORD = _RECORD_FIELDS + "r.draft, r.result" + _JOIN
_CARD = _RECORD_FIELDS + "NULL AS draft, NULL AS result" + _JOIN
_RECEIPT = """
    SELECT e.command_id, e.id, e.revision, e.action, e.created_at
    FROM study_review_receipts AS e JOIN study_review_items AS i USING(id, owner_id, workspace_id)
    WHERE e.owner_id=? AND e.workspace_id=? AND i.expires_at>? AND i.retired_at IS NULL
"""
# A research connection is a distinct work kind. Its pinned `source` names it while it is live.
# Retirement scrubs `source`, so a retired row is still recognised by its admission receipt.
_RESEARCH_ITEM = (
    "(json_extract(i.source,'$.work_kind') IS 'research_connection'"
    " OR (i.retired_at IS NOT NULL AND EXISTS(SELECT 1 FROM study_review_receipts AS k"
    " WHERE k.id=i.id AND k.owner_id=i.owner_id AND k.workspace_id=i.workspace_id"
    " AND k.action='research:admit')))"
)
_RESEARCH_RECEIPT = "substr({column},1,9)='research:'"


def _kind_items(kind: str) -> str:
    """SQL predicate over `study_review_items AS i` for one kind (`review` or `research`)."""
    if kind not in {"review", "research"}:
        raise ValueError("Invalid study review kind")
    return _RESEARCH_ITEM if kind == "research" else "NOT " + _RESEARCH_ITEM


def _kind_receipts(kind: str, column: str = "e.action") -> str:
    """SQL predicate over a receipt's `action` column for one kind."""
    if kind not in {"review", "research"}:
        raise ValueError("Invalid study review kind")
    predicate = _RESEARCH_RECEIPT.format(column=column)
    return predicate if kind == "research" else "NOT " + predicate


def _check_text(value: str, *, limit: int = 255, empty: bool = False) -> str:
    if type(value) is not str or len(value) > limit or "\0" in value or (not value and not empty):
        raise ValueError("Invalid study review text")
    return value


def _encode(value, *, limit: int = _MAX_DOCUMENT_BYTES) -> str:
    data = json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )
    if len(data) > limit:
        raise ValueError("Study review content exceeds its storage limit")
    return data


def _document(value, *, limit: int = _MAX_DOCUMENT_BYTES) -> str:
    if type(value) is not dict or not value:
        raise ValueError("Expected a study review object")
    return _encode(value, limit=limit)


def _fingerprint(value) -> str:
    return sha256(_encode(value).encode("ascii")).hexdigest()


# What a receipt keeps once its review is retired: nothing derived from the learner's input
# (a guided fingerprint over a short answer or choice could be recovered by enumeration).
_RETIRED_FINGERPRINT = "retired"


def _deadline(now: float, duration: float) -> float:
    if (
        type(duration) not in (int, float)
        or not math.isfinite(now + duration)
        or now + duration <= now
    ):
        raise ValueError("Invalid study review duration")
    return now + duration


def _resume_phase(draft: str | None) -> str:
    return "verifying" if draft is not None else "queued"


def _usage_report(usage: dict[str, int]) -> tuple[int, str] | None:
    # Provider usage can use Chat Completions or Responses token names.
    # Without an exact output count the original reservation stays held.
    if not isinstance(usage, dict):
        return None
    report = {key: usage[key] for key in _USAGE_TOKEN_KEYS if key in usage}
    if any(type(value) is not int or not 0 <= value < (1 << 63) for value in report.values()):
        return None
    output = {report[key] for key in _OUTPUT_TOKEN_KEYS if key in report}
    if len(output) != 1:
        return None
    return output.pop(), _encode(report)


def _is_busy(error: sqlite3.OperationalError) -> bool:
    code = getattr(error, "sqlite_errorcode", None)
    if code is not None:
        return code & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
    return "locked" in str(error).lower() or "busy" in str(error).lower()


def _unsafe_path(path: Path) -> bool:
    """A symlink, or on Windows a reparse point."""
    return path.is_symlink() or (
        os.name == "nt" and path.exists() and path.lstat().st_file_attributes & 0x400 != 0
    )


def _backup_copy(source: Path, target: Path) -> None:
    with closing(sqlite3.connect(source, timeout=_MIGRATION_BUSY_SECONDS)) as origin:
        with closing(sqlite3.connect(target)) as copy:
            origin.backup(copy)


class _CopyExists(Exception):
    """Another opener owns the pre-upgrade copy path."""


@contextmanager
def _open_stopped(path: Path):
    """A read-only connection to a store whose process is stopped.

    A file with nothing in its WAL is read as immutable, which creates no sidecar and takes no
    lock; a WAL that holds frames needs the normal read-only open to be seen.
    """
    if _unsafe_path(path) or not path.is_file():
        raise OSError("unavailable")
    wal = path.with_name(path.name + "-wal")
    mode = "mode=ro" if wal.exists() and wal.stat().st_size else "immutable=1"
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?{mode}", uri=True)) as connection:
        yield connection


def _copy_owners(connection, kind: str) -> set[str]:
    """Every owner holding a row in a copy of this version (the live sweep's `known_owners`)."""
    tables = ["study_review_items"]
    if kind == "v3":
        tables += [
            "study_review_check_outcomes",
            "study_review_notices",
            "study_review_shadow_notices",
        ]
    return {
        row[0]
        for table in tables
        for row in connection.execute(f"SELECT DISTINCT owner_id FROM {table}")
    }


def _erase_owners(connection, kind: str, owners: Iterable[str]) -> dict[str, int]:
    """Delete every row of these owners from a copy of this version, in foreign-key order.

    The tables follow the version: v1 has no guidance table, v3 adds the outcome links, notices,
    shadow notices and erasure candidates. Returns the rows deleted per table.
    """
    counts: dict[str, int] = {}
    ids = "(SELECT id FROM study_review_items WHERE owner_id=?)"
    plan = [
        (
            "usage",
            "DELETE FROM study_review_usage WHERE lease_id IN "
            f"(SELECT lease_id FROM study_review_attempts WHERE id IN {ids})",
        ),
        ("attempts", f"DELETE FROM study_review_attempts WHERE id IN {ids}"),
    ]
    if kind != "v1":
        plan.append(("guidance", f"DELETE FROM study_review_guidance WHERE id IN {ids}"))
    if kind == "v3":
        plan += [
            ("outcomes", "DELETE FROM study_review_check_outcomes WHERE owner_id=?"),
            ("notices", "DELETE FROM study_review_notices WHERE owner_id=?"),
            ("shadow", "DELETE FROM study_review_shadow_notices WHERE owner_id=?"),
        ]
    plan += [
        ("receipts", "DELETE FROM study_review_receipts WHERE owner_id=?"),
        ("revisions", f"DELETE FROM study_review_revisions WHERE id IN {ids}"),
        ("reviews", "DELETE FROM study_review_items WHERE owner_id=?"),
    ]
    if kind == "v3":
        plan.append(("candidates", "DELETE FROM study_review_erasure_candidates WHERE owner_id=?"))
    for name, sql in plan:
        counts[name] = sum(
            max(0, connection.execute(sql, (owner,)).rowcount or 0) for owner in sorted(owners)
        )
    return counts


@dataclass(frozen=True)
class ReviewRetention:
    expires_at: float
    state: Literal["live", "expired_cleanup_pending", "expired_removed"]


class StudyReviewLedger:
    """A fresh, versioned store whose record and receipt writes are atomic."""

    def __init__(self, path: Path, *, clock=time.time, guided_clock=None):
        self.path = Path(path)
        self._clock = clock
        self._guided_clock = guided_clock if guided_clock is not None else clock
        try:
            descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(descriptor)
        self._open_store()

    # -- schema v3 open, upgrade and journal mode (FIRST_SLICE.md section 5.2) --

    @staticmethod
    def _classify(connection) -> str:
        """Name the store held by this connection or refuse it."""
        application_id = connection.execute("PRAGMA application_id").fetchone()[0]
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if (application_id, version) == (_APPLICATION_ID, _SCHEMA_VERSION):
            return "v3"
        existing = {
            row[0]
            for row in connection.execute(
                "SELECT sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
            )
        }
        if (application_id, version) == (_APPLICATION_ID, 1) and existing == set(_SCHEMA):
            return "v1"
        if (application_id, version) == (_APPLICATION_ID, 2) and existing == {
            *_SCHEMA,
            _GUIDANCE_SCHEMA,
        }:
            return "v2"
        if (application_id, version) == (0, 0) and not existing:
            return "empty"
        raise StudyReviewConflict("Incompatible study review store")

    def _open_store(self) -> None:
        busy_reason = "store_busy"
        for _ in range(_UPGRADE_ATTEMPTS):
            copy = None
            try:
                try:
                    with closing(
                        sqlite3.connect(self.path, isolation_level=None, timeout=0.25)
                    ) as probe:
                        kind = self._classify(probe)  # a fast path outside the write lock
                        reviews = (
                            probe.execute("SELECT count(*) FROM study_review_items").fetchone()[0]
                            if kind in {"v1", "v2"}
                            else 0
                        )
                except sqlite3.OperationalError:
                    raise
                except sqlite3.DatabaseError:  # not a database, or a damaged one
                    raise StudyReviewConflict("Incompatible study review store") from None
                if kind == "v3":
                    self._enable_wal()
                    return
                if reviews:
                    copy = self._pre_upgrade_copy()
                try:
                    outcome, guidance_rows = self._migrate(kind)
                except BaseException:
                    self._log_upgrade(copy, kind, "aborted", 0, None)
                    raise
            except _CopyExists:
                busy_reason = "upgrade_copy_failed"  # a stale copy keeps the name
                time.sleep(_COPY_RETRY_SECONDS)  # another opener may be taking its copy
                continue
            except sqlite3.OperationalError as error:
                if not _is_busy(error):
                    raise
                busy_reason = "store_busy"
                time.sleep(_COPY_RETRY_SECONDS)
                continue
            if outcome == "v3" and copy is not None:
                copy.unlink(missing_ok=True)  # another opener migrated first; this copy is v3
                return
            if outcome == "restart":
                self._log_upgrade(copy, kind, "restart", 0, None)
                busy_reason = "store_busy"
                continue
            mode = self._enable_wal()
            self._log_upgrade(copy, kind, outcome, guidance_rows, mode)
            return
        raise StudyReviewUnavailable(busy_reason)

    @staticmethod
    def _log_upgrade(copy, kind, outcome, guidance_rows, mode) -> None:
        if copy is None and outcome != "migrated":
            return
        logger.info(
            "study_review.upgrade",
            extra={
                "event": "study_review.upgrade",
                "outcome": outcome,
                "copy_path": str(copy) if copy is not None else None,
                "bytes": copy.stat().st_size if copy is not None and copy.exists() else None,
                "from_version": 0 if kind == "empty" else int(kind[1]),
                "to_version": _SCHEMA_VERSION,
                "guidance_rows": guidance_rows,
                "journal_mode": mode,
            },
        )

    def _pre_upgrade_copy(self) -> Path:
        stamp = datetime.fromtimestamp(self._clock(), timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        target = self.path.with_name(f"{self.path.name}.pre-v3-{stamp}")
        if _unsafe_path(target):
            raise StudyReviewUnavailable("upgrade_copy_unsafe")
        try:
            descriptor = os.open(
                target,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                0o600,
            )
        except FileExistsError:
            raise _CopyExists from None
        except OSError:
            raise StudyReviewUnavailable("upgrade_copy_failed") from None
        os.close(descriptor)
        try:
            _backup_copy(self.path, target)
        except BaseException as error:
            target.unlink(missing_ok=True)  # only the file this call created
            if isinstance(error, (sqlite3.Error, OSError)):
                raise StudyReviewUnavailable("upgrade_copy_failed") from None
            raise
        return target

    def _migrate(self, kind: str) -> tuple[str, int]:
        """Upgrade `kind` to v3 in one transaction, or report why nothing was done."""
        with closing(
            sqlite3.connect(self.path, isolation_level=None, timeout=_MIGRATION_BUSY_SECONDS)
        ) as connection:
            connection.execute("PRAGMA foreign_keys=OFF")  # cannot change inside a transaction
            try:
                connection.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as error:
                if _is_busy(error):
                    raise StudyReviewUnavailable("store_busy") from None
                raise
            try:
                current = self._classify(connection)
                if current != kind:
                    connection.rollback()
                    return ("v3" if current == "v3" else "restart"), 0
                guidance_rows = (
                    connection.execute("SELECT count(*) FROM study_review_guidance").fetchone()[0]
                    if kind == "v2"
                    else 0
                )
                if kind == "empty":
                    for statement in _SCHEMA:
                        connection.execute(statement)
                    connection.execute(f"PRAGMA application_id={_APPLICATION_ID}")
                if kind == "v2":
                    for statement in _GUIDANCE_REBUILD:
                        connection.execute(statement)
                else:
                    connection.execute(_GUIDANCE_SCHEMA_V3)
                for statement in _V3_STATEMENTS:
                    connection.execute(statement)
                if connection.execute("PRAGMA foreign_key_check").fetchall():
                    raise StudyReviewConflict("Incompatible study review store")
                connection.execute(f"PRAGMA user_version={_SCHEMA_VERSION}")
                connection.commit()
            except BaseException as error:
                if connection.in_transaction:
                    connection.rollback()
                if isinstance(error, sqlite3.OperationalError) and _is_busy(error):
                    raise StudyReviewUnavailable("store_busy") from None
                raise
        return "migrated", guidance_rows

    def _enable_wal(self) -> str:
        """Switch to WAL outside any transaction, retrying while another connection holds the file."""
        for attempt in range(_WAL_TRIES):
            try:
                with closing(
                    sqlite3.connect(self.path, isolation_level=None, timeout=0.25)
                ) as connection:
                    mode = connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]
                if str(mode).lower() == "wal":
                    return "wal"
            except sqlite3.OperationalError as error:
                if not _is_busy(error):
                    raise
            if attempt + 1 < _WAL_TRIES:
                time.sleep(_WAL_BACKOFF_SECONDS)
        raise StudyReviewUnavailable("store_busy")

    @contextmanager
    def _transaction(self, *, write: bool):
        with closing(self._connect_transaction()) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA synchronous=FULL")
            deadline = time.monotonic() + _TRANSACTION_SECONDS
            connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 500)
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                self._assert_generation(connection)
                yield connection
                if time.monotonic() >= deadline:
                    raise sqlite3.OperationalError("Study review transaction timed out")
                connection.commit()
            except BaseException:
                connection.set_progress_handler(None, 0)
                connection.rollback()
                raise

    def _connect_transaction(self):
        return sqlite3.connect(self.path, isolation_level=None, timeout=0.25)

    def _assert_generation(self, connection):
        if connection.execute("PRAGMA user_version").fetchone()[0] != _SCHEMA_VERSION:
            raise StudyReviewConflict("Study review generation changed")

    @staticmethod
    def _lookup(connection, review_id, revision=None):
        if revision is None:
            query = _RECORD + " WHERE i.id=? AND r.revision=i.latest_revision"
            return connection.execute(query, (review_id,)).fetchone()
        return connection.execute(
            _RECORD + " WHERE i.id=? AND r.revision=?", (review_id, revision)
        ).fetchone()

    @staticmethod
    def _render(row, now, *, content=True):
        if row is None or row["retired"] or row["expires_at"] <= now:
            return None
        record = dict(row)
        record.pop("stop_target")
        record.pop("retired")
        has_draft = record.pop("has_draft")
        for field in ("source", "criteria", "model"):
            record[field] = json.loads(record[field])
        if record["status"] in {"working", "stopping"} and record["lease_expires_at"] <= now:
            if record["status"] == "stopping":
                record["status"], record["reason"] = "stop_not_confirmed", "stop_unconfirmed"
            elif record["attempts"] >= _MAX_ATTEMPTS:
                record["status"], record["reason"] = "failed", "attempts_exhausted"
            else:
                record["status"], record["reason"] = "queued", "worker_lease_expired"
                record["phase"] = "verifying" if has_draft else "queued"
            record["lease_id"] = record["lease_expires_at"] = None
        for field in ("draft", "result"):
            record[field] = (
                json.loads(record[field]) if content and record[field] is not None else None
            )
        return record

    @staticmethod
    def _capacity(connection, owner_id, workspace_id, now, *, research=False):
        # Each kind has its own open limit, so one kind cannot fill another's.
        open_count = connection.execute(
            """SELECT count(*) FROM study_review_items AS i
               JOIN study_review_revisions AS r ON r.id=i.id AND r.revision=i.latest_revision
               WHERE i.owner_id=? AND i.workspace_id=? AND i.expires_at>? AND i.retired_at IS NULL
               AND (r.status='queued' OR (r.status='working' AND (r.lease_expires_at>? OR r.attempts<?))
                 OR (r.status='stopping' AND r.lease_expires_at>?)
                 OR (r.status='blocked' AND r.reason='brief_needs_focus'))
               AND """
            + _kind_items("research" if research else "review"),
            (owner_id, workspace_id, now, now, _MAX_ATTEMPTS, now),
        ).fetchone()[0]
        if open_count >= _MAX_OPEN:
            raise StudyReviewCapacity("Study review capacity reached")

    @staticmethod
    def _repeat(connection, owner_id, workspace_id, command_id, fingerprint):
        prior = connection.execute(
            """SELECT id, revision, fingerprint, action FROM study_review_receipts
               WHERE owner_id=? AND workspace_id=? AND command_id=?""",
            (owner_id, workspace_id, command_id),
        ).fetchone()
        if prior is not None and prior["fingerprint"] not in {fingerprint, _RETIRED_FINGERPRINT}:
            raise StudyReviewConflict("Study review command ID was already used")
        return prior

    @staticmethod
    def _receipt(
        connection,
        owner_id,
        workspace_id,
        command_id,
        fingerprint,
        review_id,
        revision,
        action,
        now,
    ):
        connection.execute(
            "INSERT INTO study_review_receipts VALUES (?,?,?,?,?,?,?,?)",
            (owner_id, workspace_id, command_id, fingerprint, review_id, revision, action, now),
        )

    @staticmethod
    def _add_revision(connection, review_id, revision, now, note=""):
        connection.execute(
            """INSERT INTO study_review_revisions
               (id,revision,created_at,updated_at,status,phase,note) VALUES (?,?,?,?,'queued','queued',?)""",
            (review_id, revision, now, now, note),
        )

    def admit(
        self,
        owner_id,
        workspace_id,
        command_id,
        source,
        title,
        criteria,
        model,
        *,
        retention_seconds,
    ):
        with self._transaction(write=True) as connection:
            return self._admit(
                connection,
                owner_id,
                workspace_id,
                command_id,
                source,
                title,
                criteria,
                model,
                retention_seconds=retention_seconds,
            )

    def _admit(
        self,
        connection,
        owner_id,
        workspace_id,
        command_id,
        source,
        title,
        criteria,
        model,
        *,
        retention_seconds,
        action="admit",
    ):
        _check_text(owner_id)
        _check_text(workspace_id, empty=True)
        _check_text(command_id)
        _check_text(title, limit=160)
        source_json = _document(source, limit=32768)
        research = source.get("work_kind") == "research_connection"
        if research != (action == "research:admit") or (
            research and getattr(self, "supports_research_connections", False) is not True
        ):
            raise ValueError("Invalid study review kind")
        session_id = ""
        if source.get("kind") not in {"mastery", "practice", "workspace_file"}:
            session_id = _check_text(source.get("session_id"))
        if not isinstance(criteria, (list, tuple)) or not 1 <= len(criteria) <= 20:
            raise ValueError("Expected one to twenty study review criteria")
        criteria_json = _encode([_check_text(item, limit=1000) for item in criteria])
        model_json = _document(model, limit=8192)
        fingerprint = _fingerprint([action, source, title, criteria, model])
        now = self._clock()
        prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
        if prior is not None:
            original = self._render(self._lookup(connection, prior["id"], prior["revision"]), now)
            if original is None:
                raise StudyReviewNotFound("The saved study review expired")
            return original
        self._capacity(connection, owner_id, workspace_id, now, research=research)
        review_id = str(uuid4())
        connection.execute(
            """INSERT INTO study_review_items
               (id,owner_id,workspace_id,session_id,title,source,criteria,model,created_at,expires_at,latest_revision)
               VALUES (?,?,?,?,?,?,?,?,?,?,1)""",
            (
                review_id,
                owner_id,
                workspace_id,
                session_id,
                title,
                source_json,
                criteria_json,
                model_json,
                now,
                _deadline(now, retention_seconds),
            ),
        )
        self._add_revision(connection, review_id, 1, now)
        self._receipt(
            connection,
            owner_id,
            workspace_id,
            command_id,
            fingerprint,
            review_id,
            1,
            action,
            now,
        )
        return self._render(self._lookup(connection, review_id, 1), now)

    def get(self, owner_id, workspace_id, review_id, revision, *, kind="review"):
        if revision is not None and (
            type(revision) is not int or not 1 <= revision <= _MAX_REVISION
        ):
            return None
        with self._transaction(write=False) as connection:
            match = "r.revision=i.latest_revision" if revision is None else "r.revision=?"
            params = (owner_id, workspace_id, review_id, self._clock())
            row = connection.execute(
                _RECORD
                + """
                WHERE i.owner_id=? AND i.workspace_id=? AND i.id=? AND i.expires_at>?
                AND i.retired_at IS NULL AND r.retired_at IS NULL AND
                """
                + match
                + " AND "
                + _kind_items(kind),
                params if revision is None else (*params, revision),
            ).fetchone()
            return self._render(row, self._clock())

    def retention(
        self, owner_id, workspace_id, review_id, revision, *, kind="review"
    ) -> ReviewRetention | None:
        """Read the exact revision's deadline and shared cleanup markers in one snapshot."""
        if type(revision) is not int or not 1 <= revision <= _MAX_REVISION:
            return None
        with self._transaction(write=False) as connection:
            row = connection.execute(
                """SELECT i.expires_at, i.retired_at IS NOT NULL AS item_retired,
                       r.retired_at IS NOT NULL AS revision_retired,
                       EXISTS(
                           SELECT 1 FROM study_review_revisions AS remaining
                           WHERE remaining.id=i.id AND remaining.retired_at IS NULL
                       ) AS revisions_pending
                   FROM study_review_items AS i JOIN study_review_revisions AS r USING(id)
                   WHERE i.owner_id=? AND i.workspace_id=? AND i.id=? AND r.revision=?
                   AND """
                + _kind_items(kind),
                (owner_id, workspace_id, review_id, revision),
            ).fetchone()
            if row is None:
                return None
            if row["item_retired"] and not row["revisions_pending"]:
                return ReviewRetention(row["expires_at"], "expired_removed")
            if row["item_retired"] or row["revision_retired"] or row["expires_at"] <= self._clock():
                return ReviewRetention(row["expires_at"], "expired_cleanup_pending")
            return ReviewRetention(row["expires_at"], "live")

    def live_revisions(
        self, owner_id: str, workspace_id: str, targets: Iterable[tuple[str, int]]
    ) -> set[tuple[str, int]]:
        """Recheck a bounded set of projected revisions in one scoped read."""
        keys = tuple(targets)
        if not keys:
            return set()
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                """SELECT i.id, r.revision, i.expires_at
                   FROM json_each(?) AS target
                   JOIN study_review_items AS i ON i.id=json_extract(target.value,'$[0]')
                   JOIN study_review_revisions AS r
                     ON r.id=i.id AND r.revision=json_extract(target.value,'$[1]')
                   WHERE i.owner_id=? AND i.workspace_id=?
                     AND i.retired_at IS NULL AND r.retired_at IS NULL""",
                (json.dumps(keys), owner_id, workspace_id),
            ).fetchall()
            now = self._clock()
            return {(row["id"], row["revision"]) for row in rows if row["expires_at"] > now}

    # -- guided practice, outcome links and due notices (FIRST_SLICE.md sections 5.1, 6.1, 6.2) --

    @staticmethod
    def _link(connection, review_id, revision):
        return connection.execute(
            "SELECT * FROM study_review_check_outcomes WHERE id=? AND revision=?",
            (review_id, revision),
        ).fetchone()

    @staticmethod
    def _notice(connection, review_id, revision):
        return connection.execute(
            "SELECT * FROM study_review_notices WHERE id=? AND revision=? AND kind='check_due'",
            (review_id, revision),
        ).fetchone()

    @staticmethod
    def _outcome_view(row) -> dict | None:
        if row is None:
            return None
        return {
            "state": row["state"],
            "refusal": row["refusal"],
            "rating": row["rating"],
            "correct": None if row["correct"] is None else bool(row["correct"]),
            "self_report": bool(row["self_report"]),
            "recorded_at": row["recorded_at"],
            "native_due_at": row["native_due_at"],
            "preceded_by_native": bool(row["preceded_by_native"]),
        }

    @staticmethod
    def _notice_view(row) -> dict | None:
        if row is None:
            return None
        return {
            "state": row["state"],
            "reason": row["reason"],
            "available_at": row["available_at"],
        }

    def _guided_practice(
        self, connection, owner_id, workspace_id, review_id, revision, binding="private"
    ):
        if type(revision) is not int or revision < 1:
            raise StudyReviewNotFound()
        if binding not in ("private", "practice"):
            raise ValueError("Invalid guidance binding")
        review = connection.execute(
            "SELECT i.expires_at, r.result" + _JOIN + _GUIDANCE_SCOPE,
            (owner_id, workspace_id, review_id, revision, self._clock()),
        ).fetchone()
        if review is None:
            raise StudyReviewNotFound()
        row = connection.execute(
            "SELECT * FROM study_review_guidance WHERE id=? AND revision=?",
            (review_id, revision),
        ).fetchone()
        # The binding is fixed when the row is created; later calls cannot change it.
        bound = row["binding"] if row is not None else binding
        questions = GuidedQuestions.for_binding(json.loads(review["result"]), bound)
        return (
            GuidedPractice.from_row(row, len(questions.practice), bound),
            questions,
            review["expires_at"],
        )

    def _projection(self, connection, state, questions, review_id, revision, now):
        return state.projection(
            questions,
            now,
            outcome=self._outcome_view(self._link(connection, review_id, revision)),
            notice=self._notice_view(self._notice(connection, review_id, revision)),
        )

    def guided(self, owner_id, workspace_id, review_id, revision, binding="private"):
        """Read one published revision's guidance without starting practice."""
        with self._transaction(write=False) as connection:
            state, questions, _ = self._guided_practice(
                connection, owner_id, workspace_id, review_id, revision, binding
            )
            return self._projection(
                connection, state, questions, review_id, revision, self._guided_clock()
            )

    def guided_status(self, owner_id, workspace_id, review_id, revision):
        """Return only persisted guidance availability for an exact review revision."""
        if type(revision) is not int or revision < 1:
            return None
        with self._transaction(write=False) as connection:
            row = connection.execute(
                "SELECT g.phase, g.due_at, g.updated_at" + _JOIN + _GUIDANCE_JOIN + _GUIDANCE_SCOPE,
                (owner_id, workspace_id, review_id, revision, self._clock()),
            ).fetchone()
            if row is None:
                return None
            phase = visible_phase(row["phase"], row["due_at"], self._guided_clock())
            updated_at = row["updated_at"]
            if phase in {"question", "comparison"}:
                phase = "in_progress"
            elif phase == "due":
                updated_at = max(updated_at, row["due_at"])
            return {"phase": phase, "updated_at": updated_at}

    def guided_targets(self, owner_id, workspace_id):
        """Find retained exact revisions with unfinished practice, a due check or a saving one."""
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                "SELECT g.id, g.revision"
                + _JOIN
                + _GUIDANCE_JOIN
                + """
                WHERE i.owner_id=? AND i.workspace_id=?
                  AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL
                  AND r.result IS NOT NULL
                  AND (g.phase IN ('question','comparison','submitted')
                       OR (g.phase='scheduled' AND g.due_at<=?))
                ORDER BY CASE g.phase WHEN 'scheduled' THEN MAX(g.updated_at,g.due_at)
                        ELSE g.updated_at END DESC, g.id, g.revision DESC
                LIMIT 12
                """,
                (owner_id, workspace_id, self._clock(), self._guided_clock()),
            ).fetchall()
            return [(row["id"], row["revision"]) for row in rows]

    @staticmethod
    def _window_json(window: dict | None) -> str | None:
        return None if window is None else _encode(Window.parse(window).as_dict())

    @staticmethod
    def _write_guidance(connection, review_id, revision, state, fingerprint, now):
        connection.execute(
            """INSERT INTO study_review_guidance
               (id,revision,version,binding,phase,position,responses,due_at,check_answer,
                submitted_at,self_assessment,remind,window_json,last_command,updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id,revision) DO UPDATE SET version=excluded.version,
               phase=excluded.phase, position=excluded.position, responses=excluded.responses,
               due_at=excluded.due_at, check_answer=excluded.check_answer,
               submitted_at=excluded.submitted_at, self_assessment=excluded.self_assessment,
               remind=excluded.remind, window_json=excluded.window_json,
               last_command=excluded.last_command, updated_at=excluded.updated_at""",
            (
                review_id,
                revision,
                state.version,
                state.binding,
                state.phase,
                state.position,
                _encode(state.responses),
                state.due_at,
                state.check_answer,
                state.submitted_at,
                state.self_assessment,
                int(state.remind),
                None if state.window is None else _encode(state.window),
                fingerprint,
                now,
            ),
        )

    @staticmethod
    def _guided_fingerprints(
        action,
        review_id,
        revision,
        version,
        answer,
        confidence,
        rating,
        self_assessment,
        remind,
        window,
    ):
        fields = [answer, confidence, rating, self_assessment, remind, window]
        return (
            _fingerprint(["guided", action, review_id, revision, version, *fields]),
            _fingerprint([action, *fields]),
        )

    def guided_action(
        self,
        owner_id,
        workspace_id,
        review_id,
        revision,
        version,
        action: GuidanceAction,
        *,
        answer=None,
        pilot_ends_at,
        binding="private",
        command_id=None,
        confidence=None,
        self_assessment=None,
        remind=None,
        window=None,
        due_notices="shadow",
    ):
        """Apply a guided action that needs no Practice write (section 6.1.1).

        `binding` is used only when this call creates the row. A practice-bound `check` here is
        the prose path (`submitted`); an objective check goes through `submit_check` and a
        prose rating through `rate`, because those create the outcome link.
        """
        if type(version) is not int or version < 0:
            raise ValueError("Invalid guided review version")
        if action == "rate":
            raise ValueError("A rating is written through rate()")
        if due_notices not in ("shadow", "visible"):
            raise ValueError("Invalid due-notice mode")
        if action in {"answer", "check"}:
            if not _check_text(answer, limit=ANSWER_LIMIT).strip():
                raise ValueError("A guided answer is required")
        elif answer is not None:
            raise ValueError("Only a submission can include an answer")
        if confidence is not None and (
            action != "check" or type(confidence) is not int or not 1 <= confidence <= 4
        ):
            raise ValueError("Invalid confidence")
        if (self_assessment is not None) != (action == "self_assess") or (
            action == "self_assess" and self_assessment not in {"got_it", "partly", "not_yet"}
        ):
            raise ValueError("A self-assessment belongs to its own action")
        if remind is not None and (type(remind) is not bool or action not in {"advance", "remind"}):
            raise ValueError("Invalid reminder choice")
        if action == "remind" and remind is None:
            raise ValueError("A reminder action needs a choice")
        if window is not None and (
            action not in {"advance", "remind"} or (action == "remind" and not remind)
        ):
            raise ValueError("A window belongs to scheduling or enabling a reminder")
        window_json = self._window_json(window)
        if window is not None:
            window = json.loads(window_json)
        if command_id is not None:
            _check_text(command_id)
        receipt_fp, fingerprint = self._guided_fingerprints(
            action,
            review_id,
            revision,
            version,
            answer,
            confidence,
            None,
            self_assessment,
            remind,
            window,
        )
        scheduled = False
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            if command_id is not None:
                prior = self._repeat(connection, owner_id, workspace_id, command_id, receipt_fp)
                if prior is not None:
                    state, questions, _ = self._guided_practice(
                        connection, owner_id, workspace_id, review_id, revision, binding
                    )
                    return self._projection(connection, state, questions, review_id, revision, now)
            state, questions, expires_at = self._guided_practice(
                connection, owner_id, workspace_id, review_id, revision, binding
            )
            if version != state.version:
                if (
                    command_id is None
                    and version + 1 == state.version
                    and fingerprint == state.last_command
                ):
                    return self._projection(connection, state, questions, review_id, revision, now)
                raise StudyReviewConflict("Guided review version changed")
            if confidence is not None and state.binding != "practice":
                raise StudyReviewConflict("Guided review action is unavailable")
            notice = self._notice(connection, review_id, revision)
            if action == "remind" and remind:
                # A reminder released to the learner is never offered again for this check.
                if (
                    state.binding == "practice"
                    and self._has_newer_scheduled_practice(connection, review_id, revision)
                ) or (
                    notice is not None
                    and not (
                        notice["state"] == "suppressed"
                        and notice["reason"] == "opt_in_off"
                        and notice["available_day"] is None
                    )
                ):
                    raise StudyReviewConflict("Guided review action is unavailable")
            was_scheduled = state.phase == "scheduled"
            state.apply(
                action,
                answer.strip() if answer is not None else None,
                now=now,
                schedule_until=min(expires_at, pilot_ends_at),
                self_assessment=self_assessment,
                remind=remind,
                window=window,
                notices_visible=due_notices == "visible",
            )
            scheduled = state.phase == "scheduled" and not was_scheduled
            state.version += 1
            state.updated_at = now
            state.last_command = fingerprint
            self._write_guidance(connection, review_id, revision, state, fingerprint, now)
            events: list[dict] = []
            if scheduled:
                superseded = state.binding == "practice" and self._has_newer_scheduled_practice(
                    connection, review_id, revision
                )
                if state.binding == "practice" and not superseded:
                    self._supersede_earlier_revisions(connection, review_id, revision, events)
                if state.remind:
                    self._open_notice(
                        connection,
                        owner_id,
                        workspace_id,
                        review_id,
                        revision,
                        state,
                        now,
                        events,
                        superseded=superseded,
                    )
                if state.window is not None and (superseded or not state.remind):
                    self._open_shadow(
                        connection,
                        owner_id,
                        workspace_id,
                        review_id,
                        revision,
                        state,
                        closed=superseded,
                    )
            elif action == "check":
                self._settle_notice_on_check(connection, review_id, revision, now, events)
            elif action == "remind" and remind:
                self._open_notice(
                    connection, owner_id, workspace_id, review_id, revision, state, now, events
                )
            elif action == "remind":
                self._suppress(connection, review_id, revision, "opt_in_off", events)
            if command_id is not None:
                self._receipt(
                    connection,
                    owner_id,
                    workspace_id,
                    command_id,
                    receipt_fp,
                    review_id,
                    revision,
                    f"guided:{action}",
                    now,
                )
            view = self._projection(connection, state, questions, review_id, revision, now)
        self._log_notice_events(events)
        if scheduled:
            logger.info(
                "study_review.check_scheduled",
                extra={
                    "event": "study_review.check_scheduled",
                    "review_id": review_id,
                    "revision": revision,
                    "binding": state.binding,
                    "remind": state.remind,
                    "due_notices": due_notices,
                },
            )
        return view

    # -- notices --

    @staticmethod
    def _log_notice_events(events) -> None:
        for event in events:
            logger.info(
                "study_review.notice_transition",
                extra={"event": "study_review.notice_transition", **event},
            )

    @staticmethod
    def _event(row, to, reason, lag_s=None) -> dict:
        return {
            "notice_id": row["notice_id"],
            "from": row["state"],
            "to": to,
            "reason": reason,
            "lag_s": lag_s,
        }

    def _open_notice(
        self,
        connection,
        owner_id,
        workspace_id,
        review_id,
        revision,
        state,
        now,
        events,
        *,
        superseded=False,
    ):
        """Create the check's notice, or reopen one the learner stopped before it was released."""
        window = Window.parse(state.window)
        initial, reason = (
            ("suppressed", "superseded_by_revision")
            if superseded
            else notice_initial_state(state.due_at, window)
        )
        existing = self._notice(connection, review_id, revision)
        window_json = _encode(window.as_dict())
        if existing is None:
            row = {
                "notice_id": make_notice_id(review_id, revision),
                "state": "created",
            }
            connection.execute(
                """INSERT INTO study_review_notices
                   (notice_id,id,revision,kind,owner_id,workspace_id,due_at,window_json,state,
                    reason,created_at) VALUES (?,?,?,'check_due',?,?,?,?,?,?,?)""",
                (
                    row["notice_id"],
                    review_id,
                    revision,
                    owner_id,
                    workspace_id,
                    state.due_at,
                    window_json,
                    initial,
                    reason,
                    now,
                ),
            )
            events.append(self._event(row, initial, reason))
        else:
            connection.execute(
                """UPDATE study_review_notices SET state=?, reason=?, window_json=?, due_at=?
                   WHERE notice_id=?""",
                (initial, reason, window_json, state.due_at, existing["notice_id"]),
            )
            events.append(self._event(existing, initial, reason))
        connection.execute(
            "UPDATE study_review_shadow_notices SET state='closed' WHERE id=? AND revision=?"
            " AND state='waiting'",
            (review_id, revision),
        )

    @staticmethod
    def _open_shadow(
        connection, owner_id, workspace_id, review_id, revision, state, *, closed=False
    ):
        connection.execute(
            """INSERT INTO study_review_shadow_notices
               (id,revision,owner_id,workspace_id,due_at,window_json,state)
               VALUES (?,?,?,?,?,?,?)""",
            (
                review_id,
                revision,
                owner_id,
                workspace_id,
                state.due_at,
                _encode(Window.parse(state.window).as_dict()),
                "closed" if closed else "waiting",
            ),
        )

    @staticmethod
    def _has_newer_scheduled_practice(connection, review_id, revision):
        return (
            connection.execute(
                """SELECT 1 FROM study_review_guidance AS g
               JOIN study_review_revisions AS r ON r.id=g.id AND r.revision=g.revision
               WHERE g.id=? AND g.revision>? AND g.binding='practice' AND g.phase='scheduled'
                 AND r.retired_at IS NULL AND r.result IS NOT NULL LIMIT 1""",
                (review_id, revision),
            ).fetchone()
            is not None
        )

    def _supersede_earlier_revisions(self, connection, review_id, revision, events):
        """All practice-bound revisions of this review share its Practice entry pin."""
        practice = (
            "AND EXISTS (SELECT 1 FROM study_review_guidance AS g WHERE g.id=t.id"
            " AND g.revision=t.revision AND g.binding='practice')"
        )
        rows = connection.execute(
            f"""SELECT * FROM study_review_notices AS t WHERE id=? AND revision<?
               AND kind='check_due' AND state IN ('pending','deferred','available') {practice}""",
            (review_id, revision),
        ).fetchall()
        for row in rows:
            self._set_suppressed(connection, row, "superseded_by_revision", events)
        connection.execute(
            f"""UPDATE study_review_shadow_notices AS t SET state='closed'
               WHERE id=? AND revision<? AND state='waiting' {practice}""",
            (review_id, revision),
        )

    def _set_suppressed(self, connection, row, reason, events):
        # An available notice keeps its day, so the daily cap still counts it.
        connection.execute(
            "UPDATE study_review_notices SET state='suppressed', reason=? WHERE notice_id=?",
            (reason, row["notice_id"]),
        )
        events.append(self._event(row, "suppressed", reason))

    def _suppress(self, connection, review_id, revision, reason, events):
        row = self._notice(connection, review_id, revision)
        if row is not None and row["state"] in _NOTICE_OPEN:
            self._set_suppressed(connection, row, reason, events)

    def _settle_notice_on_check(self, connection, review_id, revision, now, events):
        """A submitted check acknowledges a released notice and makes an unreleased one stale."""
        row = self._notice(connection, review_id, revision)
        if row is not None:
            if row["state"] == "available":
                connection.execute(
                    "UPDATE study_review_notices SET state='acknowledged', acknowledged_at=?"
                    " WHERE notice_id=?",
                    (now, row["notice_id"]),
                )
                events.append(self._event(row, "acknowledged", None))
            elif row["state"] in {"pending", "deferred"}:
                self._set_suppressed(connection, row, "stale", events)
        connection.execute(
            "UPDATE study_review_shadow_notices SET state='closed' WHERE id=? AND revision=?"
            " AND state='waiting'",
            (review_id, revision),
        )

    def list_notices(self, owner_id, workspace_id, limit=20) -> list[dict]:
        """Released notices of this member and workspace, oldest first, for live reviews."""
        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError("Invalid notice limit")
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                """SELECT n.notice_id, n.id, n.revision, n.due_at, n.available_at, n.window_json
                   FROM study_review_notices AS n
                   JOIN study_review_items AS i ON i.id=n.id
                   JOIN study_review_revisions AS r ON r.id=n.id AND r.revision=n.revision
                   WHERE n.owner_id=? AND n.workspace_id=? AND n.state='available'
                     AND i.owner_id=n.owner_id AND i.workspace_id=n.workspace_id
                     AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL
                   ORDER BY n.due_at, n.notice_id LIMIT ?""",
                (owner_id, workspace_id, self._clock(), limit),
            ).fetchall()
            return [
                {
                    "notice_id": row["notice_id"],
                    "review_id": row["id"],
                    "revision": row["revision"],
                    "due_at": row["due_at"],
                    "available_at": row["available_at"],
                    "scheduled_at": row["due_at"] - CHECK_DELAY_SECONDS,
                    "window": json.loads(row["window_json"]),
                }
                for row in rows
            ]

    def _scoped_notice(self, connection, owner_id, workspace_id, notice_id):
        row = connection.execute(
            """SELECT n.* FROM study_review_notices AS n
               JOIN study_review_items AS i ON i.id=n.id
               JOIN study_review_revisions AS r ON r.id=n.id AND r.revision=n.revision
               WHERE n.notice_id=? AND n.owner_id=? AND n.workspace_id=?
                 AND i.owner_id=n.owner_id AND i.workspace_id=n.workspace_id
                 AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL""",
            (notice_id, owner_id, workspace_id, self._clock()),
        ).fetchone()
        if row is None:
            raise StudyReviewNotFound()
        return row

    def record_check_open(
        self, owner_id, workspace_id, review_id, revision, command_id, entry
    ) -> bool:
        """Record the first answer for an authorized check-page open (FIRST_SLICE.md 6.2)."""
        _check_text(command_id)
        if entry not in _CHECK_OPEN_ENTRIES:
            raise ValueError("Invalid check-open entry")
        if type(revision) is not int or not 1 <= revision <= _MAX_REVISION:
            raise StudyReviewNotFound()
        fingerprint = _fingerprint(["check_open", review_id, revision, entry])
        with self._transaction(write=True) as connection:
            scope = (owner_id, workspace_id, review_id, revision)
            now = self._guided_clock()
            check = connection.execute(
                "SELECT g.phase, g.due_at, n.available_at"
                + _JOIN
                + " LEFT"
                + _GUIDANCE_JOIN
                + " LEFT JOIN study_review_notices AS n ON n.id=r.id AND n.revision=r.revision"
                + " AND n.kind='check_due'"
                + _GUIDANCE_SCOPE,
                (*scope, self._clock()),
            ).fetchone()
            if check is None:
                raise StudyReviewNotFound()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
            if prior is not None:
                return prior["action"].startswith(_CHECK_OPEN)
            counted = (
                visible_phase(check["phase"], check["due_at"], now) == "due"
                and check["available_at"] is not None
                and now >= check["available_at"]
                and connection.execute(
                    """SELECT 1 FROM study_review_receipts
                       WHERE owner_id=? AND workspace_id=? AND id=? AND revision=?
                         AND action GLOB ? LIMIT 1""",
                    (*scope, _CHECK_OPEN + "*"),
                ).fetchone()
                is None
            )
            self._receipt(
                connection,
                owner_id,
                workspace_id,
                command_id,
                fingerprint,
                review_id,
                revision,
                (_CHECK_OPEN if counted else _CHECK_OPEN_UNCOUNTED) + entry,
                now,
            )
            return counted

    def acknowledge_notice(self, owner_id, workspace_id, notice_id, command_id, reason):
        """`available` to `acknowledged` ("opened" or "not_now"). Repeats return the notice."""
        if reason not in {"opened", "not_now"}:
            raise ValueError("Invalid acknowledgement reason")
        _check_text(command_id)
        _check_text(notice_id, limit=32)
        fingerprint = _fingerprint(["notice", "acknowledge", notice_id, reason])
        events: list[dict] = []
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
            row = self._scoped_notice(connection, owner_id, workspace_id, notice_id)
            if prior is None:
                if row["state"] == "available":
                    connection.execute(
                        "UPDATE study_review_notices SET state='acknowledged', acknowledged_at=?"
                        " WHERE notice_id=?",
                        (now, notice_id),
                    )
                    events.append(self._event(row, "acknowledged", reason))
                elif row["state"] != "acknowledged":
                    raise StudyReviewConflict("The notice is no longer available")
                self._receipt(
                    connection,
                    owner_id,
                    workspace_id,
                    command_id,
                    fingerprint,
                    row["id"],
                    row["revision"],
                    "notice:acknowledge",
                    now,
                )
            view = self._notice_view(self._notice(connection, row["id"], row["revision"]))
        self._log_notice_events(events)
        return view

    def stop_notice(self, owner_id, workspace_id, notice_id, command_id):
        """Stop reminders for one check: guidance `remind = 0` and `version + 1`."""
        _check_text(command_id)
        _check_text(notice_id, limit=32)
        fingerprint = _fingerprint(["notice", "stop", notice_id])
        events: list[dict] = []
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
            row = self._scoped_notice(connection, owner_id, workspace_id, notice_id)
            if prior is None:
                repeat = row["state"] == "suppressed" and row["reason"] == "opt_in_off"
                if not repeat:
                    # Section 6.2: stop applies to an open notice; a terminal one changes nothing.
                    if row["state"] not in _NOTICE_OPEN:
                        raise StudyReviewConflict("The notice is no longer available")
                    self._set_suppressed(connection, row, "opt_in_off", events)
                    connection.execute(
                        """UPDATE study_review_guidance SET remind=0, version=version+1,
                           last_command=?, updated_at=? WHERE id=? AND revision=? AND remind=1""",
                        (f"notice:stop:{notice_id}", now, row["id"], row["revision"]),
                    )
                self._receipt(
                    connection,
                    owner_id,
                    workspace_id,
                    command_id,
                    fingerprint,
                    row["id"],
                    row["revision"],
                    "notice:stop",
                    now,
                )
            view = self._notice_view(self._notice(connection, row["id"], row["revision"]))
        self._log_notice_events(events)
        return view

    def suppress_notices(
        self, owner_id, workspace_id, reason, *, review_id=None, revision=None
    ) -> int:
        """Suppress this member's non-terminal notices (optionally one check) with a reason."""
        if reason not in {
            "stale",
            "superseded_by_native",
            "access_lost",
            "expired",
            "opt_in_off",
        }:
            raise ValueError("Invalid suppression reason")
        events: list[dict] = []
        with self._transaction(write=True) as connection:
            query = """SELECT * FROM study_review_notices WHERE owner_id=? AND workspace_id=?
                       AND state IN ('pending','deferred','available')"""
            params: list = [owner_id, workspace_id]
            if review_id is not None:
                query += " AND id=? AND revision=?"
                params += [review_id, revision]
            for row in connection.execute(query, params).fetchall():
                self._set_suppressed(connection, row, reason, events)
            self._close_shadows(connection, owner_id, workspace_id, review_id, revision)
        self._log_notice_events(events)
        return len(events)

    def suppress_ineligible_notices(
        self, eligible: set[tuple[str, str]], reason="access_lost"
    ) -> int:
        """Suppress notices of every member missing from `eligible` (batch of 100)."""
        if reason not in {"access_lost", "expired"}:
            raise ValueError("Invalid suppression reason")
        scope_json = _encode(sorted(eligible))
        events: list[dict] = []
        with self._transaction(write=True) as connection:
            rows = connection.execute(
                """SELECT n.* FROM study_review_notices AS n
                   WHERE n.state IN ('pending','deferred','available')
                   AND NOT EXISTS (
                       SELECT 1 FROM json_each(?) AS scope
                       WHERE json_extract(scope.value,'$[0]')=n.owner_id
                         AND json_extract(scope.value,'$[1]')=n.workspace_id
                   ) ORDER BY n.due_at LIMIT ?""",
                (scope_json, _MAX_LIST),
            ).fetchall()
            for row in rows:
                self._set_suppressed(connection, row, reason, events)
            # Shadow rows follow the same rule, so the section 9.3 counts do not include them.
            connection.execute(
                """UPDATE study_review_shadow_notices SET state='closed' WHERE state='waiting'
                   AND NOT EXISTS (
                       SELECT 1 FROM json_each(?) AS scope
                       WHERE json_extract(scope.value,'$[0]')=study_review_shadow_notices.owner_id
                         AND json_extract(scope.value,'$[1]')=study_review_shadow_notices.workspace_id
                   )""",
                (scope_json,),
            )
        self._log_notice_events(events)
        return len(events)

    @staticmethod
    def _close_shadows(connection, owner_id, workspace_id, review_id=None, revision=None):
        query = (
            "UPDATE study_review_shadow_notices SET state='closed'"
            " WHERE owner_id=? AND workspace_id=? AND state='waiting'"
        )
        params: list = [owner_id, workspace_id]
        if review_id is not None:
            query += " AND id=? AND revision=?"
            params += [review_id, revision]
        connection.execute(query, params)

    @staticmethod
    def _window_opened_at(window: Window, at: float) -> float:
        day = datetime.fromtimestamp(at, ZoneInfo(window.tz)).date()
        opened = datetime(
            day.year,
            day.month,
            day.day,
            window.start // 60,
            window.start % 60,
            tzinfo=ZoneInfo(window.tz),
        )
        return opened.timestamp()

    def release_due_notices(self, batch=16, *, notices=True) -> list[dict]:
        """Release due notices, one transaction each; also settle shadow rows (section 9.4).

        With `notices=False` (`due_notices: "shadow"`) eligible release opportunities are
        recorded on shadow rows and no learner-visible notice is released.

        Due notices are paged by `(due_at, notice_id)` so overdue notices outside their window
        never crowd out in-window ones; a poll reads at most `_RELEASE_PAGES` pages. A failure
        on one notice is logged and skipped. Returns the transitions made.
        """
        if type(batch) is not int or not 1 <= batch <= 100:
            raise ValueError("Invalid release batch")
        now = self._guided_clock()
        released: list[dict] = []
        processed = 0
        cursor = (-math.inf, "")
        for _ in range(_RELEASE_PAGES):
            with self._transaction(write=False) as connection:
                due = [
                    (row["due_at"], row["notice_id"])
                    for row in connection.execute(
                        "SELECT n.due_at, n.notice_id"
                        + _RELEASABLE_NOTICE
                        + """ AND n.due_at<=? AND (n.due_at>? OR (n.due_at=? AND n.notice_id>?))
                            ORDER BY n.due_at, n.notice_id LIMIT ?""",
                        (self._clock(), now, cursor[0], cursor[0], cursor[1], batch * 4),
                    ).fetchall()
                ]
            for due_at, notice_id_ in due:
                cursor = (due_at, notice_id_)
                if processed >= batch:
                    break
                try:
                    if notices:
                        events = self._release_one(notice_id_)
                        released.extend(events)
                        processed += len(events)
                    else:
                        processed += self._observe_notice_in_shadow(notice_id_)
                except Exception:
                    logger.exception("Study review notice release failed")
            if processed >= batch or len(due) < batch * 4:
                break
        settled = 0
        cursor_shadow = (-math.inf, "", 0)
        for _ in range(_RELEASE_PAGES):
            with self._transaction(write=False) as connection:
                shadows = [
                    (row["due_at"], row["id"], row["revision"])
                    for row in connection.execute(
                        """SELECT due_at, id, revision FROM study_review_shadow_notices
                           WHERE state='waiting' AND due_at<=?
                             AND (due_at>? OR (due_at=? AND (id>? OR (id=? AND revision>?))))
                           ORDER BY due_at, id, revision LIMIT ?""",
                        (
                            now,
                            cursor_shadow[0],
                            cursor_shadow[0],
                            *[cursor_shadow[1]] * 2,
                            cursor_shadow[2],
                            batch * 4,
                        ),
                    ).fetchall()
                ]
            for key in shadows:
                cursor_shadow = key
                if settled >= batch:
                    break
                try:
                    settled += bool(self._settle_shadow(key[1], key[2]))
                except Exception:
                    logger.exception("Study review shadow release failed")
            if settled >= batch or len(shadows) < batch * 4:
                break
        return released

    def _release_candidate(self, connection, notice_id_):
        row = connection.execute(
            "SELECT n.*, g.binding" + _RELEASABLE_NOTICE + " AND n.notice_id=?",
            (self._clock(), notice_id_),
        ).fetchone()
        if (
            row is not None
            and row["binding"] == "practice"
            and self._has_newer_scheduled_practice(connection, row["id"], row["revision"])
        ):
            return None
        return row

    def _release_one(self, notice_id_) -> list[dict]:
        events: list[dict] = []
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            row = self._release_candidate(connection, notice_id_)
            if row is None:
                return []
            window = Window.parse(json.loads(row["window_json"]))

            def day_taken(day: str) -> bool:
                return (
                    connection.execute(
                        """SELECT 1 FROM study_review_notices WHERE owner_id=? AND workspace_id=?
                           AND available_day=?""",
                        (row["owner_id"], row["workspace_id"], day),
                    ).fetchone()
                    is not None
                )

            release = notice_release(row["due_at"], window, now, day_taken)
            if release is None:
                return []
            if release.state == "suppressed":
                connection.execute(
                    "UPDATE study_review_notices SET state='suppressed', reason='cap'"
                    " WHERE notice_id=?",
                    (notice_id_,),
                )
                events.append(self._event(row, "suppressed", "cap"))
            else:
                connection.execute(
                    """UPDATE study_review_notices SET state='available', reason=NULL,
                       available_at=?, available_day=? WHERE notice_id=?""",
                    (release.available_at, release.available_day, notice_id_),
                )
                lag = max(0.0, now - max(row["due_at"], self._window_opened_at(window, now)))
                events.append(self._event(row, "available", None, lag))
            connection.execute(
                """UPDATE study_review_shadow_notices SET state='closed'
                   WHERE id=? AND revision=? AND state='waiting'""",
                (row["id"], row["revision"]),
            )
        self._log_notice_events(events)
        return events

    def _observe_notice_in_shadow(self, notice_id_) -> bool:
        with self._transaction(write=True) as connection:
            row = self._release_candidate(connection, notice_id_)
            return row is not None and self._record_shadow_opportunity(
                connection, row, self._guided_clock()
            )

    def _settle_shadow(self, review_id, revision) -> bool:
        with self._transaction(write=True) as connection:
            row = connection.execute(
                """SELECT s.* FROM study_review_shadow_notices AS s
                   JOIN study_review_items AS i ON i.id=s.id
                   JOIN study_review_revisions AS r ON r.id=s.id AND r.revision=s.revision
                   JOIN study_review_guidance AS g ON g.id=s.id AND g.revision=s.revision
                   WHERE s.id=? AND s.revision=? AND s.state='waiting' AND g.phase='scheduled'
                     AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL""",
                (review_id, revision, self._clock()),
            ).fetchone()
            return row is not None and self._record_shadow_opportunity(
                connection, row, self._guided_clock()
            )

    @staticmethod
    def _record_shadow_opportunity(connection, row, now) -> bool:
        window = Window.parse(json.loads(row["window_json"]))

        def day_taken(day: str) -> bool:
            return (
                connection.execute(
                    """SELECT 1 FROM study_review_notices WHERE owner_id=?1 AND workspace_id=?2
                   AND available_day=?3
                   UNION ALL
                   SELECT 1 FROM study_review_shadow_notices WHERE owner_id=?1 AND workspace_id=?2
                   AND state='would_release' AND would_release_day=?3 LIMIT 1""",
                    (row["owner_id"], row["workspace_id"], day),
                ).fetchone()
                is not None
            )

        release = notice_release(row["due_at"], window, now, day_taken)
        if release is None:
            return False
        day = window.local(now)[1]
        state = "would_cap" if release.state == "suppressed" else "would_release"
        connection.execute(
            """INSERT INTO study_review_shadow_notices
               (id,revision,owner_id,workspace_id,due_at,window_json,state,
                would_release_at,would_release_day)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id,revision) DO UPDATE SET due_at=excluded.due_at,
                 window_json=excluded.window_json, state=excluded.state,
                 would_release_at=excluded.would_release_at,
                 would_release_day=excluded.would_release_day
               WHERE state IN ('waiting','closed')""",
            (
                row["id"],
                row["revision"],
                row["owner_id"],
                row["workspace_id"],
                row["due_at"],
                row["window_json"],
                state,
                now,
                day,
            ),
        )
        return True

    def open_native_targets(self, batch=16, *, after=None) -> list[dict]:
        """Practice-bound scheduled checks still unsubmitted, for the native-review sweep.

        `after` is the `(id, revision)` of the last target of the previous page.
        """
        if type(batch) is not int or not 1 <= batch <= 100:
            raise ValueError("Invalid sweep batch")
        after = ("", 0) if after is None else after
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                """SELECT g.id, g.revision, g.due_at, i.owner_id, i.workspace_id,
                          json_extract(i.source,'$.item_id') AS entry
                   FROM study_review_guidance AS g
                   JOIN study_review_items AS i ON i.id=g.id
                   JOIN study_review_revisions AS r ON r.id=g.id AND r.revision=g.revision
                   WHERE g.binding='practice' AND g.phase='scheduled'
                     AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL
                     AND (g.id>? OR (g.id=? AND g.revision>?))
                   ORDER BY g.id, g.revision LIMIT ?""",
                (self._clock(), after[0], after[0], after[1], batch),
            ).fetchall()
            targets = []
            for row in rows:
                entry = row["entry"]
                if not isinstance(entry, str) or not entry.isdecimal() or int(entry) < 1:
                    continue
                notice = self._notice(connection, row["id"], row["revision"])
                targets.append(
                    {
                        "review_id": row["id"],
                        "revision": row["revision"],
                        "owner_id": row["owner_id"],
                        "workspace_id": row["workspace_id"],
                        "entry_id": int(entry),
                        "scheduled_at": row["due_at"] - CHECK_DELAY_SECONDS,
                        "notice_state": notice["state"] if notice is not None else None,
                    }
                )
            return targets

    def held_back(self, owner_id, workspace_id, review_id, revision, prospective_binding) -> bool:
        """True while the generated check question must stay out of the result and download."""
        if type(revision) is not int or revision < 1:
            return False
        with self._transaction(write=False) as connection:
            review = connection.execute(
                "SELECT r.result" + _JOIN + _GUIDANCE_SCOPE,
                (owner_id, workspace_id, review_id, revision, self._clock()),
            ).fetchone()
            if review is None:
                return False
            questions = json.loads(review["result"]).get("questions")
            if not isinstance(questions, list) or len(questions) < 2:
                return False
            row = connection.execute(
                "SELECT binding, phase FROM study_review_guidance WHERE id=? AND revision=?",
                (review_id, revision),
            ).fetchone()
            binding = row["binding"] if row is not None else prospective_binding
            phase = row["phase"] if row is not None else "question"
            return binding == "private" and phase not in {"checked", "finished"}

    # -- outcome links (tx1 and tx2 of a native check, section 2.4) --

    @staticmethod
    def _practice_pin(connection, review_id, entry_id) -> dict:
        row = connection.execute(
            "SELECT source FROM study_review_items WHERE id=?", (review_id,)
        ).fetchone()
        pin = json.loads(row["source"]) if row is not None else {}
        if (
            type(entry_id) is not int
            or entry_id < 1
            or pin.get("kind") != "practice"
            or pin.get("item_id") != str(entry_id)
        ):
            raise StudyReviewConflict("The check does not belong to this entry")
        return pin

    @staticmethod
    def _frozen(row) -> dict:
        """The Practice payload, rebuilt only from the link row (every write is identical)."""
        return {
            "native_request_id": row["native_request_id"],
            "payload": {
                "answer": row["pending_answer"],
                "rating": row["rating"],
                "self_report": bool(row["self_report"]),
                "origin": json.loads(row["origin_json"]),
            },
            "entry_id": row["entry_id"],
            "entry_version": row["entry_version"],
        }

    def _create_link(
        self,
        connection,
        owner_id,
        workspace_id,
        review_id,
        revision,
        state,
        now,
        *,
        entry_id,
        entry_version,
        answer,
        rating,
        self_report,
        confidence,
        preceded,
    ) -> dict:
        pin = self._practice_pin(connection, review_id, entry_id)
        delay = now - (state.due_at - CHECK_DELAY_SECONDS)
        origin = origin_record(
            review_id, revision, max(delay, float(CHECK_DELAY_SECONDS)), preceded
        )
        key = native_request_id(review_id, revision, state.version)
        try:
            connection.execute(
                """INSERT INTO study_review_check_outcomes
                   (id,revision,owner_id,workspace_id,native_owner,native_request_id,entry_id,
                    entry_version,state,pending_answer,self_report,confidence,rating,origin_json,
                    delay_seconds,preceded_by_native,offer_id,offer_version,created_at,retain_until)
                   VALUES (?,?,?,?,'practice',?,?,?,'pending',?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    review_id,
                    revision,
                    owner_id,
                    workspace_id,
                    key,
                    entry_id,
                    entry_version,
                    answer,
                    int(self_report),
                    confidence,
                    rating,
                    _encode(origin),
                    origin["delay_s"],
                    int(preceded),
                    pin.get("offer_id") if isinstance(pin.get("offer_id"), str) else None,
                    pin.get("offer_version") if type(pin.get("offer_version")) is int else None,
                    now,
                    now + _OUTCOME_RETENTION_SECONDS,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise StudyReviewConflict("Guided review action is unavailable") from exc
        return self._frozen(self._link(connection, review_id, revision))

    def submit_check(
        self,
        owner_id,
        workspace_id,
        review_id,
        revision,
        version,
        *,
        command_id,
        answer,
        confidence=None,
        entry_id,
        entry_version,
        correct,
        preceded_by_native=False,
    ) -> dict:
        """tx1 of an objective practice check: receipt, guidance `submitted`, link `pending`.

        `correct` is the port's grade (it also derives the rating Practice will accept). The
        link freezes the answer, rating and origin, so the foreground write and the reconciler
        send identical payloads. Returns that frozen payload; `replayed` is true when this
        command already committed (the caller then writes nothing).
        """
        if type(version) is not int or version < 0 or type(correct) is not bool:
            raise ValueError("Invalid check")
        _check_text(command_id)
        if not _check_text(answer, limit=ANSWER_LIMIT).strip():
            raise ValueError("A guided answer is required")
        if confidence is not None and (type(confidence) is not int or not 1 <= confidence <= 4):
            raise ValueError("Invalid confidence")
        if (
            type(entry_version) is not int
            or entry_version < 0
            or type(preceded_by_native) is not bool
        ):
            raise ValueError("Invalid check")
        answer = answer.strip()
        receipt_fp, fingerprint = self._guided_fingerprints(
            "check", review_id, revision, version, answer, confidence, None, None, None, None
        )
        events: list[dict] = []
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, receipt_fp)
            if prior is not None:
                link = self._link(connection, review_id, revision)
                if link is None:
                    raise StudyReviewConflict("Guided review action is unavailable")
                return {**self._frozen(link), "replayed": True, "version": None}
            state, _, _ = self._guided_practice(
                connection, owner_id, workspace_id, review_id, revision, "practice"
            )
            if (
                version != state.version
                or state.binding != "practice"
                or state.visible_phase(now) != "due"
            ):
                raise StudyReviewConflict("Guided review version changed")
            frozen = self._create_link(
                connection,
                owner_id,
                workspace_id,
                review_id,
                revision,
                state,
                now,
                entry_id=entry_id,
                entry_version=entry_version,
                answer=answer,
                rating=objective_rating(correct),
                self_report=False,
                confidence=confidence,
                preceded=preceded_by_native,
            )
            state.check_answer, state.submitted_at, state.phase = answer, now, "submitted"
            state.version += 1
            self._write_guidance(connection, review_id, revision, state, fingerprint, now)
            self._settle_notice_on_check(connection, review_id, revision, now, events)
            self._receipt(
                connection,
                owner_id,
                workspace_id,
                command_id,
                receipt_fp,
                review_id,
                revision,
                "guided:check",
                now,
            )
        self._log_notice_events(events)
        return {**frozen, "replayed": False, "version": state.version}

    def rate(
        self,
        owner_id,
        workspace_id,
        review_id,
        revision,
        version,
        *,
        command_id,
        rating,
        entry_id,
        entry_version,
        preceded_by_native=False,
    ) -> dict:
        """tx1 for a prose practice check: the learner's rating creates the link (`self_report`)."""
        if (
            type(version) is not int
            or version < 0
            or rating not in {"again", "hard", "good", "easy"}
        ):
            raise ValueError("Invalid rating")
        _check_text(command_id)
        if (
            type(entry_version) is not int
            or entry_version < 0
            or type(preceded_by_native) is not bool
        ):
            raise ValueError("Invalid rating")
        receipt_fp, fingerprint = self._guided_fingerprints(
            "rate", review_id, revision, version, None, None, rating, None, None, None
        )
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, receipt_fp)
            if prior is not None:
                link = self._link(connection, review_id, revision)
                if link is None:
                    raise StudyReviewConflict("Guided review action is unavailable")
                return {**self._frozen(link), "replayed": True, "version": None}
            state, _, _ = self._guided_practice(
                connection, owner_id, workspace_id, review_id, revision, "practice"
            )
            if (
                version != state.version
                or state.binding != "practice"
                or state.phase != "submitted"
                or state.check_answer is None
                or self._link(connection, review_id, revision) is not None
            ):
                raise StudyReviewConflict("Guided review version changed")
            frozen = self._create_link(
                connection,
                owner_id,
                workspace_id,
                review_id,
                revision,
                state,
                now,
                entry_id=entry_id,
                entry_version=entry_version,
                answer=state.check_answer,
                rating=rating,
                self_report=True,
                confidence=None,
                preceded=preceded_by_native,
            )
            state.version += 1
            self._write_guidance(connection, review_id, revision, state, fingerprint, now)
            self._receipt(
                connection,
                owner_id,
                workspace_id,
                command_id,
                receipt_fp,
                review_id,
                revision,
                "guided:rate",
                now,
            )
        return {**frozen, "replayed": False, "version": state.version}

    def _settle_link(self, connection, row, now, *, recorded: dict | None, refusal: str | None):
        """Move a pending link to its terminal state and finish guidance (tx2)."""
        if recorded is not None:
            connection.execute(
                """UPDATE study_review_check_outcomes SET state='recorded', refusal=NULL,
                   pending_answer=NULL, correct=?, native_due_at=?,
                   access_checked_at=COALESCE(?, access_checked_at), late=?,
                   rating=?, recorded_at=? WHERE id=? AND revision=? AND state='pending'""",
                (
                    recorded["correct"],
                    recorded["native_due_at"],
                    recorded["access_checked_at"],
                    int(recorded["late"]),
                    recorded["rating"],
                    now,
                    row["id"],
                    row["revision"],
                ),
            )
            outcome = "recorded"
        else:
            connection.execute(
                """UPDATE study_review_check_outcomes SET state='refused', refusal=?,
                   pending_answer=NULL WHERE id=? AND revision=? AND state='pending'""",
                (refusal, row["id"], row["revision"]),
            )
            outcome = "refused"
        connection.execute(
            """UPDATE study_review_guidance SET phase='checked', version=version+1,
               last_command=?, updated_at=? WHERE id=? AND revision=? AND phase='submitted'""",
            (f"native:{outcome}", now, row["id"], row["revision"]),
        )

    def _pending_link(self, connection, review_id, revision, native_id):
        row = self._link(connection, review_id, revision)
        if row is None or row["native_request_id"] != native_id:
            raise StudyReviewNotFound()
        return row

    def record_outcome(
        self,
        review_id,
        revision,
        native_request_id_,
        rating,
        correct,
        native_due_at,
        *,
        access_checked_at=None,
        late=False,
    ) -> dict:
        """tx2: the Practice event exists. Idempotent on a terminal link.

        A write the foreground made carries `access_checked_at`, persisted by `note_access_check`
        before the Practice write began; a value already persisted is never overwritten with
        NULL. A `late` link comes from an event found under the key after access, expiry or
        content changed; it takes the event's rating and needs no access check.
        """
        if rating not in {"again", "hard", "good", "easy"} or type(late) is not bool:
            raise ValueError("Invalid outcome")
        if access_checked_at is not None and (
            isinstance(access_checked_at, bool) or not isinstance(access_checked_at, (int, float))
        ):
            raise ValueError("Invalid access check time")
        if native_due_at is not None and not isinstance(native_due_at, (int, float)):
            raise ValueError("Invalid outcome")
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            row = self._pending_link(connection, review_id, revision, native_request_id_)
            if row["state"] != "pending":
                return self._outcome_view(row)
            if not late and access_checked_at is None and row["access_checked_at"] is None:
                raise ValueError("A recorded outcome needs its access check time")
            if row["self_report"]:
                correct = None
            elif type(correct) is not bool:
                raise ValueError("An objective outcome needs a definite grade")
            if not late and (
                rating != row["rating"]
                or (correct is not None and objective_rating(correct) != row["rating"])
            ):
                raise StudyReviewConflict("The recorded rating differs from the frozen payload")
            self._settle_link(
                connection,
                row,
                now,
                recorded={
                    "correct": None if correct is None else int(correct),
                    "native_due_at": native_due_at,
                    "access_checked_at": access_checked_at,
                    "late": late,
                    "rating": rating,
                },
                refusal=None,
            )
            return self._outcome_view(self._link(connection, review_id, revision))

    def note_access_check(self, review_id, revision, native_request_id_, checked_at) -> bool:
        """Persist the time the writer's authority recheck passed, before its Practice write.

        Content-free: it changes nothing but `access_checked_at` and only on a `pending` link
        (FIRST_SLICE.md 8.1 item 2). Returns whether the link was pending and was updated.
        """
        if isinstance(checked_at, bool) or not isinstance(checked_at, (int, float)):
            raise ValueError("Invalid access check time")
        with self._transaction(write=True) as connection:
            row = self._pending_link(connection, review_id, revision, native_request_id_)
            if row["state"] != "pending":
                return False
            connection.execute(
                """UPDATE study_review_check_outcomes SET access_checked_at=?
                   WHERE id=? AND revision=? AND state='pending'""",
                (float(checked_at), review_id, revision),
            )
            return True

    def outcome_link(self, review_id, revision, native_request_id_) -> dict | None:
        """The link under one exact key for the Practice port: state, frozen payload, check time.

        Identifiers, states and the frozen payload only; `None` when no link has that key.
        """
        with self._transaction(write=False) as connection:
            row = self._link(connection, review_id, revision)
            if row is None or row["native_request_id"] != native_request_id_:
                return None
            return {
                **self._frozen(row),
                "review_id": row["id"],
                "revision": row["revision"],
                "owner_id": row["owner_id"],
                "workspace_id": row["workspace_id"],
                "state": row["state"],
                "refusal": row["refusal"],
                "late": bool(row["late"]),
                "access_checked_at": row["access_checked_at"],
                "created_at": row["created_at"],
            }

    def refuse_outcome(self, review_id, revision, native_request_id_, refusal) -> dict:
        """tx2: no Practice event exists and none will be written. Idempotent on a terminal link."""
        if refusal not in {"native_conflict", "native_source_unavailable", "access_lost"}:
            raise ValueError("Invalid refusal")
        with self._transaction(write=True) as connection:
            now = self._guided_clock()
            row = self._pending_link(connection, review_id, revision, native_request_id_)
            if row["state"] != "pending":
                return self._outcome_view(row)
            self._settle_link(connection, row, now, recorded=None, refusal=refusal)
            return self._outcome_view(self._link(connection, review_id, revision))

    def pending_outcomes(self, older_than, limit, *, after=None) -> list[dict]:
        """Pending links at least `older_than` seconds old, oldest first (the reconciler's queue).

        `after` is the `(created_at, id, revision)` of the last link of the previous page.
        """
        if (
            isinstance(older_than, bool)
            or not isinstance(older_than, (int, float))
            or older_than < 0
            or type(limit) is not int
            or not 1 <= limit <= 100
        ):
            raise ValueError("Invalid pending outcome query")
        if after is not None and not (
            isinstance(after, (tuple, list))
            and len(after) == 3
            and isinstance(after[0], (int, float))
            and isinstance(after[1], str)
            and type(after[2]) is int
        ):
            raise ValueError("Invalid pending outcome cursor")
        page = (
            ""
            if after is None
            else (
                " AND (o.created_at>? OR (o.created_at=? AND (o.id>? OR (o.id=? AND o.revision>?))))"
            )
        )
        cursor = () if after is None else (after[0], after[0], after[1], after[1], after[2])
        with self._transaction(write=False) as connection:
            now = self._clock()
            rows = connection.execute(
                f"""SELECT o.*, (i.expires_at>? AND i.retired_at IS NULL) AS review_live
                   FROM study_review_check_outcomes AS o JOIN study_review_items AS i ON i.id=o.id
                   WHERE o.state='pending' AND o.created_at<=?{page}
                   ORDER BY o.created_at, o.id, o.revision LIMIT ?""",
                (now, self._guided_clock() - older_than, *cursor, limit),
            ).fetchall()
            return [
                {
                    **self._frozen(row),
                    "review_id": row["id"],
                    "revision": row["revision"],
                    "owner_id": row["owner_id"],
                    "workspace_id": row["workspace_id"],
                    "created_at": row["created_at"],
                    "review_live": bool(row["review_live"]),
                }
                for row in rows
            ]

    def outcome(self, owner_id, workspace_id, review_id, revision) -> dict | None:
        """The link of one exact revision in this member's scope, as the learner view shows it."""
        with self._transaction(write=False) as connection:
            row = self._link(connection, review_id, revision)
            if row is None or (row["owner_id"], row["workspace_id"]) != (owner_id, workspace_id):
                return None
            return self._outcome_view(row)

    def outcome_links(self, limit=200) -> list[dict]:
        """Newest links with identifiers only, for operator verification against Practice."""
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid limit")
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                """SELECT id, revision, owner_id, workspace_id, native_request_id, entry_id, state,
                          refusal, late, self_report, created_at, access_checked_at, recorded_at
                   FROM study_review_check_outcomes ORDER BY created_at DESC, id LIMIT ?""",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def eligible_check_links(self, since, until) -> list[dict]:
        """First recorded objective check per scoped Practice item and count of later checks."""
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                """WITH ranked AS (
                     SELECT o.id, o.revision, o.owner_id, o.workspace_id, o.entry_id,
                            o.native_request_id, o.created_at, o.recorded_at, o.native_due_at,
                            o.correct, o.rating, o.preceded_by_native, o.origin_json,
                            o.created_at-o.delay_seconds AS scheduled_at,
                            row_number() OVER (
                                scoped_item
                                ORDER BY o.recorded_at, o.created_at, o.id, o.revision
                            ) AS item_rank,
                            count(*) OVER scoped_item - 1 AS later_checks
                     FROM study_review_check_outcomes AS o
                     WHERE o.state='recorded' AND o.self_report=0 AND o.correct IS NOT NULL
                       AND o.recorded_at>=? AND o.recorded_at<?
                     WINDOW scoped_item AS (PARTITION BY o.owner_id, o.workspace_id, o.entry_id)
                   )
                   SELECT c.id, c.revision, c.owner_id, c.workspace_id, c.entry_id,
                          c.native_request_id, c.created_at, c.recorded_at, c.native_due_at,
                          c.correct, c.rating, c.preceded_by_native, c.origin_json, c.scheduled_at,
                          c.later_checks,
                          EXISTS (
                              SELECT 1 FROM study_review_check_outcomes AS o
                              WHERE o.owner_id=c.owner_id AND o.workspace_id=c.workspace_id
                                AND o.entry_id=c.entry_id AND o.state='recorded'
                                AND (o.id!=c.id OR o.revision!=c.revision)
                                AND o.recorded_at>c.scheduled_at AND o.recorded_at<c.created_at
                          ) AS intervening_check,
                          EXISTS (
                              SELECT 1 FROM study_review_items AS i
                              JOIN study_review_revisions AS r ON r.id=i.id
                              WHERE i.owner_id=c.owner_id AND i.workspace_id=c.workspace_id
                                AND json_extract(i.source,'$.kind')='practice'
                                AND json_extract(i.source,'$.item_id')=CAST(c.entry_id AS TEXT)
                                AND (r.id!=c.id OR r.revision!=c.revision)
                                AND r.created_at>c.scheduled_at AND r.created_at<c.created_at
                          ) AS intervening_admission
                   FROM ranked AS c WHERE c.item_rank=1
                   ORDER BY c.recorded_at, c.created_at, c.id, c.revision""",
                (since, until),
            ).fetchall()
        links = []
        for row in rows:
            link = dict(row)
            link["origin"] = json.loads(link.pop("origin_json"))
            for key in ("correct", "preceded_by_native", "intervening_check"):
                link[key] = bool(link[key])
            admitted = link.pop("intervening_admission")
            link["intervening_review"] = link["intervening_check"] or bool(admitted)
            links.append(link)
        return links

    def outcome_link_count(self, *, checked_since: float | None = None) -> int:
        """Retained outcome links, or only those whose access check happened at or after
        `checked_since`."""
        with self._transaction(write=False) as connection:
            return connection.execute(
                "SELECT count(*) FROM study_review_check_outcomes"
                " WHERE ?1 IS NULL OR access_checked_at>=?1",
                (checked_since,),
            ).fetchone()[0]

    def outcome_links_page(
        self,
        limit=200,
        after: tuple[float, str, int] | None = None,
        *,
        checked_since: float | None = None,
    ) -> tuple[list[dict], bool]:
        """One page of every retained link in the stable total order `(created_at, id, revision)`,
        oldest first, after the key `after`. Identifiers only. Complete verification follows the
        keys page by page, so a link that stayed pending and resolved late is reached however many
        newer links exist. `checked_since` keeps only links whose access check is that recent (the
        revocation oracle's scope). Returns the page and whether more links follow it."""
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid limit")
        page, cursor = "", ()
        if after is not None:
            created, link_id, revision = after
            if (
                type(created) not in (int, float)
                or type(link_id) is not str
                or type(revision) is not int
            ):
                raise ValueError("Invalid cursor")
            page = " AND (created_at>? OR (created_at=? AND (id>? OR (id=? AND revision>?))))"
            cursor = (created, created, link_id, link_id, revision)
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                f"""SELECT id, revision, owner_id, workspace_id, native_request_id, entry_id, state,
                          refusal, late, self_report, created_at, access_checked_at, recorded_at
                   FROM study_review_check_outcomes
                   WHERE (?1 IS NULL OR access_checked_at>=?1){page}
                   ORDER BY created_at, id, revision LIMIT ?""",
                (checked_since, *cursor, limit + 1),
            ).fetchall()
            return [dict(row) for row in rows[:limit]], len(rows) > limit

    # -- erasure and operator counts --

    def known_owners(self, *, limit=32, after=None) -> list[str]:
        """Distinct owners holding any row of this store, in a stable order, for the erasure sweep."""
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid limit")
        from .practice_routine import has_routine_schema

        with self._transaction(write=False) as connection:
            routines = (
                "UNION SELECT owner_id FROM study_review_routines"
                if has_routine_schema(connection)
                else ""
            )
            rows = connection.execute(
                f"""SELECT owner_id FROM (
                       SELECT owner_id FROM study_review_items
                       UNION SELECT owner_id FROM study_review_check_outcomes
                       UNION SELECT owner_id FROM study_review_notices
                       UNION SELECT owner_id FROM study_review_shadow_notices {routines})
                   WHERE owner_id>? ORDER BY owner_id LIMIT ?""",
                (after or "", limit),
            ).fetchall()
            return [row["owner_id"] for row in rows]

    def observe_absence(self, absent: Iterable[str], present: Iterable[str]) -> list[str]:
        """Record account-record observations; return owners absent on two sweeps 24 h apart."""
        absent, present = set(absent), set(present)
        confirmed = []
        with self._transaction(write=True) as connection:
            now = self._clock()
            connection.executemany(
                "DELETE FROM study_review_erasure_candidates WHERE owner_id=?",
                ((owner,) for owner in present),
            )
            for owner in sorted(absent - present):
                connection.execute(
                    "INSERT OR IGNORE INTO study_review_erasure_candidates VALUES (?,?)",
                    (owner, now),
                )
                since = connection.execute(
                    "SELECT absent_since FROM study_review_erasure_candidates WHERE owner_id=?",
                    (owner,),
                ).fetchone()["absent_since"]
                if now - since >= _ERASURE_CONFIRM_SECONDS:
                    confirmed.append(owner)
        return confirmed

    def erase_account(self, owner_id) -> dict:
        """Delete every row of one account (OD-5), including its reviews, so a restore fences it."""
        _check_text(owner_id)
        counts = {}
        with self._transaction(write=True) as connection:
            connection.execute("PRAGMA secure_delete=ON")
            ids = "(SELECT id FROM study_review_items WHERE owner_id=?)"
            for name, sql in (
                (
                    "usage",
                    f"""DELETE FROM study_review_usage WHERE lease_id IN
                        (SELECT lease_id FROM study_review_attempts WHERE id IN {ids})""",
                ),
                ("attempts", f"DELETE FROM study_review_attempts WHERE id IN {ids}"),
                ("guidance", f"DELETE FROM study_review_guidance WHERE id IN {ids}"),
                ("outcomes", "DELETE FROM study_review_check_outcomes WHERE owner_id=?"),
                ("notices", "DELETE FROM study_review_notices WHERE owner_id=?"),
                ("shadow", "DELETE FROM study_review_shadow_notices WHERE owner_id=?"),
                ("receipts", "DELETE FROM study_review_receipts WHERE owner_id=?"),
                ("revisions", f"DELETE FROM study_review_revisions WHERE id IN {ids}"),
                ("reviews", "DELETE FROM study_review_items WHERE owner_id=?"),
                ("candidates", "DELETE FROM study_review_erasure_candidates WHERE owner_id=?"),
            ):
                counts[name] = connection.execute(sql, (owner_id,)).rowcount
            from .practice_routine import erase_routine_account

            routines = erase_routine_account(connection, owner_id)
            if routines:
                counts["routines"] = routines
        return {**counts, "rows": sum(counts.values())}

    def notice_open_counts(self, since, until) -> dict:
        """Raw D-6 counts for notices made available in [since, until), through this read."""
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                """WITH evidence AS (
                     SELECT (
                       SELECT substr(e.action,length(:prefix)+1)
                       FROM study_review_receipts AS e
                       WHERE e.owner_id=n.owner_id AND e.workspace_id=n.workspace_id
                         AND e.id=n.id AND e.revision=n.revision
                         AND e.action GLOB :counted AND e.created_at>=n.available_at
                       ORDER BY e.created_at, e.rowid LIMIT 1
                     ) AS entry,
                     g.submitted_at>=n.available_at AND NOT EXISTS (
                       SELECT 1 FROM study_review_receipts AS e
                       WHERE e.owner_id=n.owner_id AND e.workspace_id=n.workspace_id
                         AND e.id=n.id AND e.revision=n.revision
                         AND (e.action GLOB :counted OR e.action GLOB :uncounted)
                     ) AS missing_receipt
                     FROM study_review_notices AS n
                     LEFT JOIN study_review_guidance AS g ON g.id=n.id AND g.revision=n.revision
                     WHERE n.available_at>=:since AND n.available_at<:until
                   )
                   SELECT entry, count(*) AS available, coalesce(sum(missing_receipt),0) AS missing
                   FROM evidence GROUP BY entry""",
                {
                    "since": since,
                    "until": until,
                    "prefix": _CHECK_OPEN,
                    "counted": _CHECK_OPEN + "*",
                    "uncounted": _CHECK_OPEN_UNCOUNTED + "*",
                },
            ).fetchall()
            retired = connection.execute(
                "SELECT count(*) FROM study_review_revisions WHERE retired_at>=?", (since,)
            ).fetchone()[0]
        by_entry = dict.fromkeys(_CHECK_OPEN_ENTRIES, 0)
        for row in rows:
            if row["entry"] in by_entry:
                by_entry[row["entry"]] = row["available"]
        return {
            "available": sum(row["available"] for row in rows),
            "opened": sum(by_entry.values()),
            "missing_receipt": sum(row["missing"] for row in rows),
            "retired_in_window": retired,
            "by_entry": by_entry,
        }

    def operator_counts(self, since, until=None) -> dict:
        """Aggregate counts over [since, until) for the operator summary (section 9.3).

        Identifiers and counts only; small-cell suppression is the router's job.
        """
        until = self._clock() if until is None else until
        if not all(isinstance(value, (int, float)) for value in (since, until)) or until < since:
            raise ValueError("Invalid summary window")
        window = (since, until)

        def grouped(connection, sql, params=window):
            return {
                tuple(row)[:-1] if len(row) > 2 else row[0]: row[-1]
                for row in connection.execute(sql, params).fetchall()
            }

        with self._transaction(write=False) as connection:
            attempts = grouped(
                connection,
                """SELECT coalesce(close_basis,'legacy'), count(*) FROM study_review_attempts
                   WHERE ended_at>=? AND ended_at<? GROUP BY 1""",
            )
            held = connection.execute(
                """SELECT count(*) FROM study_review_usage AS u JOIN study_review_attempts AS a
                   USING(lease_id) WHERE a.ended_at>=? AND a.ended_at<? AND u.settled_at IS NULL""",
                window,
            ).fetchone()[0]
            # AC-48 (b): a claim closed without any reservation made no provider dispatch,
            # whatever its close basis; it is reported apart from provider attempts and usage.
            dispatch = connection.execute(
                """SELECT count(*) FILTER (WHERE n=0), count(*) FILTER (WHERE n>0),
                          coalesce(sum(settled),0), coalesce(sum(unsettled),0)
                   FROM (SELECT count(u.lease_id) AS n,
                                sum(CASE WHEN u.settled_at IS NOT NULL
                                    THEN u.reserved_output_tokens END) AS settled,
                                sum(CASE WHEN u.lease_id IS NOT NULL AND u.settled_at IS NULL
                                    THEN u.reserved_output_tokens END) AS unsettled
                         FROM study_review_attempts AS a
                         LEFT JOIN study_review_usage AS u USING(lease_id)
                         WHERE a.ended_at>=? AND a.ended_at<? GROUP BY a.lease_id)""",
                window,
            ).fetchone()
            unconfirmed = connection.execute(
                "SELECT count(*) FROM study_review_revisions WHERE status='stop_not_confirmed'"
            ).fetchone()[0]
            guidance_by_binding = grouped(
                connection,
                "SELECT binding, count(*) FROM study_review_guidance"
                " WHERE updated_at>=? AND updated_at<? GROUP BY 1",
            )
            scheduled = connection.execute(
                """SELECT count(*), coalesce(sum(remind),0) FROM study_review_guidance
                   WHERE due_at IS NOT NULL AND due_at-?>=? AND due_at-?<?""",
                (CHECK_DELAY_SECONDS, since, CHECK_DELAY_SECONDS, until),
            ).fetchone()
            finished = connection.execute(
                """SELECT count(*) FROM study_review_guidance WHERE phase='finished'
                   AND updated_at>=? AND updated_at<?""",
                window,
            ).fetchone()[0]
            notices = {
                (row["state"], row["reason"]): row["n"]
                for row in connection.execute(
                    """SELECT state, reason, count(*) AS n FROM study_review_notices
                       WHERE created_at>=? AND created_at<? GROUP BY 1,2""",
                    window,
                ).fetchall()
            }
            # Legacy interaction totals by notice creation time. D-6 uses the separate
            # availability window and first authorized open receipts.
            released, acknowledged = connection.execute(
                """SELECT count(*) FILTER (WHERE available_at IS NOT NULL),
                          count(*) FILTER (WHERE state='acknowledged')
                   FROM study_review_notices WHERE created_at>=? AND created_at<?""",
                window,
            ).fetchone()
            lags = []
            for row in connection.execute(
                """SELECT due_at, window_json, available_at FROM study_review_notices
                   WHERE available_at>=? AND available_at<?""",
                window,
            ).fetchall():
                opened = self._window_opened_at(
                    Window.parse(json.loads(row["window_json"])), row["available_at"]
                )
                lags.append(max(0.0, row["available_at"] - max(row["due_at"], opened)))
            lags.sort()
            shadow = grouped(
                connection,
                """SELECT state, would_release_day, count(*) FROM study_review_shadow_notices
                   WHERE state IN ('would_release','would_cap') AND would_release_at>=?
                   AND would_release_at<? GROUP BY 1,2""",
            )
            outcomes = [
                dict(row)
                for row in connection.execute(
                    """SELECT state, refusal, late, rating, correct, self_report, confidence,
                              preceded_by_native, (state='pending' AND created_at<?) AS stuck
                       FROM study_review_check_outcomes WHERE created_at>=? AND created_at<?""",
                    (self._clock() - 300, since, until),
                ).fetchall()
            ]
            at_ceiling = connection.execute(
                """SELECT count(*) FROM (
                       SELECT i.owner_id FROM study_review_usage AS u
                       JOIN study_review_attempts AS a USING(lease_id)
                       JOIN study_review_items AS i ON i.id=a.id
                       WHERE u.reserved_at>? GROUP BY 1 HAVING sum(u.reserved_output_tokens)>?)""",
                (
                    self._clock() - _MEMBER_TOKEN_WINDOW,
                    _MEMBER_TOKEN_CEILING - _MAX_STAGE_OUTPUT_TOKENS,
                ),
            ).fetchone()[0]

        def count(key, rows):
            result: dict = {}
            for row in rows:
                result[row[key]] = result.get(row[key], 0) + 1
            return result

        def percentile(fraction):
            return lags[min(len(lags) - 1, int(fraction * len(lags)))] if lags else None

        confidence = {}
        for row in outcomes:
            if row["confidence"] is not None and row["correct"] is not None:
                key = f"{row['confidence']}:{row['correct']}"
                confidence[key] = confidence.get(key, 0) + 1
        return {
            "executor": {
                "attempts_by_close_basis": attempts,
                "reservations_held": held,
                "stop_not_confirmed": unconfirmed,
                "claims_closed_without_provider_dispatch": dispatch[0],
                "provider_attempts": dispatch[1],
                "reserved_output_tokens_settled": dispatch[2],
                "reserved_output_tokens_held": dispatch[3],
            },
            "guidance": {
                "by_binding": guidance_by_binding,
                "checks_scheduled": scheduled[0],
                "scheduled_with_reminder": scheduled[1],
                "finished_without_check": finished,
            },
            "notices": {
                "by_state": {
                    f"{state}/{reason or ''}": n for (state, reason), n in notices.items()
                },
                "released": released,
                "acknowledged": acknowledged,
                "release_lag_median_s": percentile(0.5),
                "release_lag_p95_s": percentile(0.95),
            },
            "shadow": {f"{state}/{day}": n for (state, day), n in shadow.items()},
            "outcomes": {
                "by_state": count("state", outcomes),
                "refused_by_reason": count("refusal", [r for r in outcomes if r["refusal"]]),
                "late": sum(r["late"] for r in outcomes),
                "by_rating": count("rating", [r for r in outcomes if r["state"] == "recorded"]),
                "correct": sum(1 for r in outcomes if r["correct"] == 1),
                "incorrect": sum(1 for r in outcomes if r["correct"] == 0),
                "self_report": sum(r["self_report"] for r in outcomes),
                "preceded_by_native": sum(r["preceded_by_native"] for r in outcomes),
                "confidence_by_correct": confidence,
                "pending_over_5_minutes": sum(r["stuck"] for r in outcomes),
            },
            "spend": {"accounts_at_ceiling": at_ceiling},
        }

    def list(self, owner_id, workspace_id, *, session_id=None, ready_only=False, kind="review"):
        with self._transaction(write=False) as connection:
            now = self._clock()
            # The kind filter runs in SQL, before the list limit, so one kind never crowds out
            # another.
            query = (
                _CARD
                + """
                WHERE i.owner_id=? AND i.workspace_id=? AND i.expires_at>? AND i.retired_at IS NULL
                AND r.revision=i.latest_revision AND """
                + _kind_items(kind)
            )
            args = [owner_id, workspace_id, now]
            if session_id is not None:
                query += " AND i.session_id=?"
                args.append(session_id)
            if ready_only:
                query += (
                    " AND (r.status IN ('ready','partial')"
                    " OR (r.status='blocked' AND r.reason='brief_needs_focus'))"
                )
            query += " ORDER BY r.updated_at DESC, i.rowid DESC LIMIT ?"
            rows = connection.execute(query, (*args, _MAX_LIST)).fetchall()
            return [self._render(row, now, content=False) for row in rows]

    def command(self, owner_id, workspace_id, command_id, *, kind="review"):
        with self._transaction(write=False) as connection:
            row = connection.execute(
                _RECEIPT + " AND e.command_id=? AND " + _kind_receipts(kind),
                (owner_id, workspace_id, self._clock(), command_id),
            ).fetchone()
            return dict(row) if row is not None else None

    def receipt(self, owner_id, workspace_id, command_id, *, kind="review"):
        """A command's receipt even after its review expired or was retired.

        `command` hides the receipts of retired reviews; the lookup route uses this to tell a
        command that committed (its review is gone) from one that never did.
        """
        with self._transaction(write=False) as connection:
            row = connection.execute(
                """SELECT command_id, id, revision, action, created_at
                   FROM study_review_receipts
                   WHERE owner_id=? AND workspace_id=? AND command_id=? AND """
                + _kind_receipts(kind, "action"),
                (owner_id, workspace_id, command_id),
            ).fetchone()
            return None if row is None else dict(row)

    def list_commands(self, owner_id, workspace_id, *, kind="review"):
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                _RECEIPT
                + " AND "
                + _kind_receipts(kind)
                + " ORDER BY e.created_at DESC, e.rowid DESC LIMIT ?",
                (owner_id, workspace_id, self._clock(), _MAX_LIST),
            ).fetchall()
            return [dict(row) for row in rows]

    def claim(self, eligible: set[tuple[str, str]], *, lease_seconds=180, incarnation=None):
        if incarnation is not None and (type(incarnation) is not int or incarnation < 1):
            raise ValueError("Invalid study review owner incarnation")
        if not eligible:
            return None
        scope_json = _encode(sorted(eligible))
        with self._transaction(write=True) as connection:
            now = self._clock()
            next_claim = connection.execute(
                """SELECT i.id, r.revision, i.expires_at, r.draft
                   FROM json_each(?) AS scope
                   JOIN study_review_items AS i
                     ON i.owner_id=json_extract(scope.value,'$[0]')
                     AND i.workspace_id=json_extract(scope.value,'$[1]')
                   JOIN study_review_revisions AS r ON r.id=i.id AND r.revision=i.latest_revision
                   WHERE i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL AND r.attempts<?
                   AND (r.status='queued' OR (r.status='working' AND r.lease_expires_at<=?))
                   ORDER BY i.created_at, i.rowid LIMIT 1""",
                (scope_json, now, _MAX_ATTEMPTS, now),
            ).fetchone()
            if next_claim is None:
                return None
            review_id, revision, expires_at, draft = next_claim
            lease_id = str(uuid4())
            lease_expires_at = min(_deadline(now, lease_seconds), expires_at)
            # Re-claiming an expired lease ends the attempts it replaces (F6).
            connection.execute(
                """UPDATE study_review_attempts SET ended_at=?, close_basis='lease_expired'
                   WHERE id=? AND revision=? AND ended_at IS NULL""",
                (now, review_id, revision),
            )
            connection.execute(
                """INSERT INTO study_review_attempts
                   (lease_id,id,revision,started_at,expires_at,owner_incarnation)
                   VALUES (?,?,?,?,?,?)""",
                (lease_id, review_id, revision, now, lease_expires_at, incarnation),
            )
            connection.execute(
                """UPDATE study_review_revisions SET status='working', phase=?, reason='',
                   lease_id=?, lease_expires_at=?, attempts=attempts+1, updated_at=?
                   WHERE id=? AND revision=?""",
                (
                    "reading" if draft is None else "verifying",
                    lease_id,
                    lease_expires_at,
                    now,
                    review_id,
                    revision,
                ),
            )
            return self._render(self._lookup(connection, review_id, revision), now)

    @staticmethod
    def _active(row, revision, lease_id, now):
        return (
            row is not None
            and not row["retired"]
            and row["status"] == "working"
            and row["latest_revision"] == revision
            and row["lease_id"] == lease_id
            and now < min(row["expires_at"], row["lease_expires_at"])
        )

    def renew(
        self, review_id, revision, lease_id, *, lease_seconds=180
    ) -> Literal["renewed", "stopping", "lost"]:
        """Extend a live lease in one transaction (FIRST_SLICE.md section 8.2).

        A busy or I/O error propagates: it is not a loss, and the caller tries again.
        """
        if type(revision) is not int or revision < 1 or type(lease_id) is not str or not lease_id:
            return "lost"
        with self._transaction(write=True) as connection:
            now = self._clock()
            row = self._lookup(connection, review_id, revision)
            if (
                row is None
                or row["retired"]
                or row["expires_at"] <= now
                or row["latest_revision"] != revision
                or row["lease_id"] != lease_id
            ):
                return "lost"
            if row["status"] == "stopping":
                return "stopping"  # the stop is still the lease holder's to confirm
            if not self._active(row, revision, lease_id, now):
                return "lost"
            lease_expires_at = max(
                row["lease_expires_at"], min(_deadline(now, lease_seconds), row["expires_at"])
            )
            if not connection.execute(
                """UPDATE study_review_attempts SET expires_at=?
                   WHERE lease_id=? AND id=? AND revision=? AND ended_at IS NULL""",
                (lease_expires_at, lease_id, review_id, revision),
            ).rowcount:
                return "lost"
            connection.execute(
                "UPDATE study_review_revisions SET lease_expires_at=? WHERE id=? AND revision=?",
                (lease_expires_at, review_id, revision),
            )
            return "renewed"

    def start_incarnation(self) -> int:
        """Record a new owner start and close what the previous owners left open."""
        with self._transaction(write=True) as connection:
            now = self._clock()
            incarnation, closed_attempts, requeued, unconfirmed = self._start_incarnation(
                connection, now
            )
        logger.info(
            "study_review.incarnation",
            extra={
                "event": "study_review.incarnation",
                "incarnation": incarnation,
                "closed_attempts": closed_attempts,
                "requeued": requeued,
                "stop_not_confirmed": unconfirmed,
            },
        )
        return incarnation

    def _start_incarnation(self, connection, now, *, prior_epoch=0):
        incarnation = (
            max(
                prior_epoch,
                connection.execute(
                    "SELECT coalesce(max(incarnation), 0) FROM study_review_incarnations"
                ).fetchone()[0],
            )
            + 1
        )
        connection.execute(
            "INSERT INTO study_review_incarnations (incarnation, started_at) VALUES (?,?)",
            (incarnation, now),
        )
        open_attempts: dict[tuple[str, int], list[str]] = {}
        for attempt in connection.execute(
            """SELECT lease_id, id, revision FROM study_review_attempts
               WHERE ended_at IS NULL AND (owner_incarnation IS NULL OR owner_incarnation < ?)
               ORDER BY started_at, rowid""",
            (incarnation,),
        ):
            open_attempts.setdefault((attempt["id"], attempt["revision"]), []).append(
                attempt["lease_id"]
            )
        requeued = 0
        for (review_id, revision), leases in open_attempts.items():
            row = self._lookup(connection, review_id, revision)
            stopping = row is not None and row["status"] == "stopping"
            connection.executemany(
                "UPDATE study_review_attempts SET ended_at=?, close_basis=? WHERE lease_id=?",
                (
                    (now, "fenced_no_effect" if stopping else "owner_restart", lease)
                    for lease in leases
                ),
            )
            if row is None or row["lease_id"] not in leases:
                continue
            if stopping:
                # The in-process call died with its owner. Every write of the attempt is
                # fenced, so the only possible effect is spend, which stays reserved.
                self._fence(connection, row, now, row["stop_target"] or "cancelled")
            elif row["status"] == "working":
                exhausted = row["attempts"] >= _MAX_ATTEMPTS
                requeued += not exhausted
                connection.execute(
                    """UPDATE study_review_revisions SET status=?, phase=?, reason=?,
                       lease_id=NULL, lease_expires_at=NULL, updated_at=?
                       WHERE id=? AND revision=?""",
                    (
                        "failed" if exhausted else "queued",
                        _resume_phase(row["draft"]),
                        "attempts_exhausted" if exhausted else "owner_restart",
                        now,
                        review_id,
                        revision,
                    ),
                )
        unconfirmed = connection.execute(
            """SELECT count(*) FROM study_review_revisions
               WHERE status='stop_not_confirmed' AND retired_at IS NULL"""
        ).fetchone()[0]
        return incarnation, sum(map(len, open_attempts.values())), requeued, unconfirmed

    def checkpoint(self, review_id, revision, lease_id, *, phase, draft=None):
        if phase not in _PHASES[1:]:
            raise ValueError("Invalid study review checkpoint")
        if type(revision) is not int or revision < 1 or not lease_id:
            return False
        draft_json = None if draft is None else _document(draft)
        with self._transaction(write=True) as connection:
            now = self._clock()
            row = self._lookup(connection, review_id, revision)
            if not self._active(row, revision, lease_id, now):
                return False
            if _PHASES.index(phase) < _PHASES.index(row["phase"]) or (
                draft_json is not None and row["draft"] not in (None, draft_json)
            ):
                return False
            if phase == row["phase"] and draft_json in (None, row["draft"]):
                return True
            connection.execute(
                """UPDATE study_review_revisions SET phase=?, draft=coalesce(draft,?), updated_at=?
                   WHERE id=? AND revision=?""",
                (phase, draft_json, now, review_id, revision),
            )
            return True

    def brief_dispatch(self, review_id, revision, lease_id, stage):
        """The owner incarnation and current lease for an unsettled stage reservation."""
        with self._transaction(write=False) as connection:
            now = self._clock()
            current = self._lookup(connection, review_id, revision)
            if not self._active(current, revision, lease_id, now):
                return None
            row = connection.execute(
                """SELECT a.owner_incarnation, a.expires_at
                   FROM study_review_attempts a JOIN study_review_usage u USING(lease_id)
                   WHERE a.lease_id=? AND u.stage=? AND a.ended_at IS NULL
                   AND a.expires_at>? AND u.usage IS NULL""",
                (lease_id, stage, now),
            ).fetchone()
            if not row:
                return None
            return {"owner_incarnation": row[0], "expires_at": row[1]}

    def reserve_usage(
        self, review_id, revision, lease_id, stage, *, max_output_tokens=_MAX_STAGE_OUTPUT_TOKENS
    ) -> bool:
        """Reserve one dispatch for the current stage under an unfenced lease.

        Boolean form of `reserve_usage_result`; a caller that must tell the budget ceiling from a
        fence (T7) uses that method instead of inferring the reason after a `False`.
        """
        return (
            self.reserve_usage_result(
                review_id, revision, lease_id, stage, max_output_tokens=max_output_tokens
            )
            == "reserved"
        )

    def reserve_usage_result(
        self, review_id, revision, lease_id, stage, *, max_output_tokens=_MAX_STAGE_OUTPUT_TOKENS
    ) -> Literal["reserved", "lost", "duplicate", "budget_exhausted"]:
        """Reserve one dispatch and report the refusal reason decided in the same transaction.

        Checks run in this order: `lost` (stale or fenced lease, wrong phase or draft state),
        `duplicate` (a reservation of this lease and stage exists; for a research connection, a
        reservation of this revision and stage on any lease), `budget_exhausted` (OD-17: the
        account's reserved output tokens over the rolling day, every workspace, held included).
        Only `budget_exhausted` is a budget refusal.
        """
        if stage not in _USAGE_PHASES or (
            type(max_output_tokens) is not int
            or not 1 <= max_output_tokens <= _MAX_STAGE_OUTPUT_TOKENS
        ):
            raise ValueError("Invalid study review token reservation")
        if type(revision) is not int or revision < 1 or not lease_id:
            return "lost"
        with self._transaction(write=True) as connection:
            now = self._clock()
            row = self._lookup(connection, review_id, revision)
            if (
                not self._active(row, revision, lease_id, now)
                or row["phase"] != _USAGE_PHASES[stage]
                or (row["draft"] is not None) != (stage == "verification")
            ):
                return "lost"
            if json.loads(row["source"]).get("work_kind") == "research_connection":
                # A paid research stage is sent once per revision: a reservation left by an
                # earlier lease means its outcome is unknown, so no later lease resends it.
                taken = connection.execute(
                    """SELECT 1 FROM study_review_usage AS u
                       JOIN study_review_attempts AS a USING(lease_id)
                       WHERE a.id=? AND a.revision=? AND u.stage=?""",
                    (review_id, revision, stage),
                ).fetchone()
            else:
                taken = connection.execute(
                    "SELECT 1 FROM study_review_usage WHERE lease_id=? AND stage=?",
                    (lease_id, stage),
                ).fetchone()
            if taken:
                return "duplicate"
            if (
                self._reserved_tokens(connection, row["owner_id"], now) + max_output_tokens
                > _MEMBER_TOKEN_CEILING
            ):
                return "budget_exhausted"
            connection.execute(
                """INSERT INTO study_review_usage
                   (lease_id,stage,reserved_output_tokens,reserved_at) VALUES (?,?,?,?)""",
                (lease_id, stage, max_output_tokens, now),
            )
            return "reserved"

    @staticmethod
    def _reserved_tokens(connection, owner_id, now) -> int:
        return connection.execute(
            """SELECT coalesce(sum(u.reserved_output_tokens), 0) FROM study_review_usage AS u
               JOIN study_review_attempts AS a USING(lease_id)
               JOIN study_review_items AS i ON i.id=a.id
               WHERE i.owner_id=? AND u.reserved_at>?""",
            (owner_id, now - _MEMBER_TOKEN_WINDOW),
        ).fetchone()[0]

    def reserved_tokens_24h(self, owner_id, workspace_id=None) -> int:
        """Output tokens this account reserved in the last 24 hours, every workspace.

        Settled or held. `workspace_id` is accepted for older callers and ignored.
        """
        with self._transaction(write=False) as connection:
            return self._reserved_tokens(connection, owner_id, self._clock())

    def settle_usage(self, review_id, revision, lease_id, stage, usage: dict[str, int]) -> bool:
        """Attach a provider's exact numeric evidence to its original dispatch."""
        if stage not in _USAGE_PHASES:
            raise ValueError("Invalid study review usage stage")
        if type(revision) is not int or revision < 1 or not lease_id:
            return False
        report = _usage_report(usage)
        if report is None:
            return False
        output_tokens, usage_json = report
        with self._transaction(write=True) as connection:
            row = connection.execute(
                """SELECT u.usage FROM study_review_usage AS u
                   JOIN study_review_attempts AS a USING(lease_id)
                   WHERE a.id=? AND a.revision=? AND u.lease_id=? AND u.stage=?""",
                (review_id, revision, lease_id, stage),
            ).fetchone()
            if row is None:
                return False
            if row["usage"] is not None:
                return row["usage"] == usage_json
            connection.execute(
                """UPDATE study_review_usage SET output_tokens=?, usage=?, settled_at=?
                   WHERE lease_id=? AND stage=?""",
                (output_tokens, usage_json, self._clock(), lease_id, stage),
            )
            return True

    @staticmethod
    def _end_attempt(connection, review_id, revision, lease_id, now, close_basis):
        return bool(
            connection.execute(
                """UPDATE study_review_attempts SET ended_at=?, close_basis=?
               WHERE id=? AND revision=? AND lease_id=? AND ended_at IS NULL""",
                (now, close_basis, review_id, revision, lease_id),
            ).rowcount
        )

    @staticmethod
    def _stop_state(connection, review_id, revision, now, target):
        last_expiry = connection.execute(
            """SELECT max(expires_at) FROM study_review_attempts
               WHERE id=? AND revision=? AND ended_at IS NULL""",
            (review_id, revision),
        ).fetchone()[0]
        if last_expiry is None:
            return target, _STOP_REASONS[target]
        if last_expiry <= now:
            return "stop_not_confirmed", "stop_unconfirmed"
        return "stopping", _STOP_REASONS[target]

    @staticmethod
    def _fence(connection, row, now, target, *, unconfirmed=False):
        if unconfirmed:
            status, reason = "stop_not_confirmed", "stop_unconfirmed"
        else:
            status, reason = StudyReviewLedger._stop_state(
                connection, row["id"], row["revision"], now, target
            )
            if status == "stopping" and row["lease_id"] is None:
                status, reason = "stop_not_confirmed", "stop_unconfirmed"
        retain = status == "stopping"
        connection.execute(
            """UPDATE study_review_revisions SET status=?, reason=?, updated_at=?, stop_target=?,
               result=NULL, lease_id=?, lease_expires_at=? WHERE id=? AND revision=?""",
            (
                status,
                reason,
                now,
                target,
                row["lease_id"] if retain else None,
                row["lease_expires_at"] if retain else None,
                row["id"],
                row["revision"],
            ),
        )

    def fence_ineligible(self, eligible: set[tuple[str, str]]) -> int:
        """Fence one bounded batch after a definite profile or scope change."""
        scope_json = _encode(sorted(eligible))
        with self._transaction(write=True) as connection:
            now = self._clock()
            rows = connection.execute(
                _CARD
                + """
                WHERE i.expires_at>? AND i.retired_at IS NULL AND r.revision=i.latest_revision
                AND r.status IN ('queued','working')
                AND NOT EXISTS (
                    SELECT 1 FROM json_each(?) AS scope
                    WHERE json_extract(scope.value,'$[0]')=i.owner_id
                      AND json_extract(scope.value,'$[1]')=i.workspace_id
                )
                ORDER BY i.rowid LIMIT ?
                """,
                (now, scope_json, _MAX_LIST),
            ).fetchall()
            for row in rows:
                self._fence(connection, row, now, "blocked")
            return len(rows)

    def retire_expired(self) -> int:
        """Drop expired review content in bounded batches, retaining proof metadata.

        Expiry scrubs content only (guidance, notices, shadow rows, review text, receipt
        fingerprints) and settles no outcome link (FIRST_SLICE.md 8.1 item 6, AC-71): a link
        still pending at review expiry keeps its frozen payload until the reconciler settles it
        through `PracticeCheckPort`'s keyed resolver (the event read first, then `recorded/late`
        or `refused/native_source_unavailable`, which scrubs `pending_answer`). Settled links
        are deleted once `retain_until` passes.
        """
        with self._transaction(write=True) as connection:
            now = self._clock()
            items = connection.execute(
                """SELECT id FROM study_review_items WHERE expires_at<=? AND retired_at IS NULL
                   ORDER BY expires_at, rowid LIMIT ?""",
                (now, _RETIRE_BATCH),
            ).fetchall()
            if items:
                connection.execute("PRAGMA secure_delete=ON")
                for table in (
                    "study_review_guidance",
                    "study_review_notices",
                    "study_review_shadow_notices",
                ):
                    connection.executemany(
                        f"DELETE FROM {table} WHERE id=?", ((row["id"],) for row in items)
                    )
            connection.executemany(
                """UPDATE study_review_items SET title='', session_id='', source='{}',
                   criteria='[]', model='{}', retired_at=? WHERE id=?""",
                ((now, row["id"]) for row in items),
            )
            # Section 9.5: a retired review keeps its receipt rows (the lookup still tells a
            # retired check from a command that never committed) but not what they were
            # computed from. Rows scrubbed earlier are skipped.
            connection.execute("PRAGMA secure_delete=ON")
            connection.execute(
                """UPDATE study_review_receipts SET fingerprint=?
                   WHERE fingerprint!=? AND id IN (
                       SELECT id FROM study_review_items WHERE retired_at IS NOT NULL)""",
                (_RETIRED_FINGERPRINT, _RETIRED_FINGERPRINT),
            )
            revisions = connection.execute(
                """SELECT r.id, r.revision FROM study_review_items AS i
                   JOIN study_review_revisions AS r USING(id)
                   WHERE (i.retired_at IS NOT NULL OR i.expires_at<=?) AND r.retired_at IS NULL
                   ORDER BY i.expires_at, i.rowid, r.revision LIMIT ?""",
                (now, _RETIRE_BATCH),
            ).fetchall()
            connection.executemany(
                """UPDATE study_review_revisions SET note='', reason='', draft=NULL, result=NULL,
                   lease_id=NULL, lease_expires_at=NULL, retired_at=? WHERE id=? AND revision=?""",
                ((now, row["id"], row["revision"]) for row in revisions),
            )
            expired = connection.execute(
                """DELETE FROM study_review_check_outcomes WHERE rowid IN (
                       SELECT rowid FROM study_review_check_outcomes
                       WHERE state!='pending' AND retain_until<=? ORDER BY retain_until LIMIT ?)""",
                (now, _RETIRE_BATCH),
            ).rowcount
            return len(items) + len(revisions) + expired

    def fence_restored_copy(self, restored_path, *, erased_owners: Iterable[str] = ()) -> dict:
        """Make a stopped pre-upgrade copy or cold backup safe to restore (FIRST_SLICE.md 5.3).

        In the copy, open work is cancelled so code never re-runs what the learner stopped,
        reviews retired in (or absent from) this live store are scrubbed, and every owner erased
        from this store, or named in `erased_owners`, is erased across every table the copy's
        version has. Accepts a v1 or v2 pre-upgrade copy and a v3 cold backup. Returns counts only.
        """
        with self._transaction(write=False) as live:
            now = self._clock()
            held = {
                row["id"]: (
                    row["owner_id"],
                    row["retired_at"] is not None or row["expires_at"] <= now,
                )
                for row in live.execute(
                    "SELECT id, owner_id, retired_at, expires_at FROM study_review_items"
                )
            }
        return self.fence_copy(
            restored_path,
            live=held or None,
            require_live=True,
            erased_owners=erased_owners,
            now=now,
            live_path=self.path,
        )

    @staticmethod
    def inspect_copy(copy_path) -> tuple[str, set[str]]:
        """The schema kind (`v1`, `v2` or `v3`) and every owner of a stopped copy, read without
        opening it through `StudyReviewLedger` (no migration, no copy, no sidecar)."""
        path = Path(copy_path)
        try:
            with _open_stopped(path) as copy:
                kind = StudyReviewLedger._classify(copy)
                if kind not in {"v1", "v2", "v3"}:
                    raise StudyReviewConflict("Incompatible study review store")
                return kind, _copy_owners(copy, kind)
        except (sqlite3.DatabaseError, OSError):
            raise StudyReviewConflict("Incompatible study review store") from None

    @staticmethod
    def read_live_holdings(live_path, now: float) -> dict[str, tuple[str, bool]] | None:
        """The reviews of a stopped live store as `{id: (owner_id, retired_or_expired)}`, read
        without opening it through `StudyReviewLedger` (no migration, no copy, no creation).

        `None` when the file is missing, is not a recognised study-review store, or holds no
        reviews: none of those can say which owners were erased.
        """
        try:
            with _open_stopped(Path(live_path)) as live:
                StudyReviewLedger._classify(live)
                rows = live.execute(
                    "SELECT id, owner_id, retired_at, expires_at FROM study_review_items"
                ).fetchall()
        except (sqlite3.Error, StudyReviewConflict, OSError):
            return None
        held = {
            id_: (owner, retired is not None or expires <= now)
            for id_, owner, retired, expires in rows
        }
        return held or None

    @staticmethod
    def live_owners(live_path) -> set[str] | None:
        """Every owner that still holds a row in a stopped live store, or `None` when the store is
        missing, unrecognised or holds no reviews (then it proves nothing about an erasure)."""
        try:
            with _open_stopped(Path(live_path)) as live:
                kind = StudyReviewLedger._classify(live)
                if kind not in {"v1", "v2", "v3"}:
                    return None
                if not live.execute("SELECT 1 FROM study_review_items LIMIT 1").fetchone():
                    return None
                return _copy_owners(live, kind)
        except (sqlite3.Error, StudyReviewConflict, OSError):
            return None

    @staticmethod
    def fence_copy(
        restored_path,
        *,
        live: dict[str, tuple[str, bool]] | None,
        erased_owners: Iterable[str] = (),
        now: float,
        live_path=None,
        require_live: bool = False,
    ) -> dict:
        """Fence a stopped copy with a direct connection (never through `StudyReviewLedger`).

        `live` maps each review of the live store to `(owner_id, retired_or_expired)`; `None`
        means no live reviews are known (a cold restore after loss), in which case only the
        owners in `erased_owners` are erased, the absent-owner guard does not apply, and a
        review is scrubbed only when the copy itself holds it retired or expired. With
        `require_live` a copy that holds reviews is refused while `live` is `None` (an empty or
        misdirected store must not erase the only copy).
        """
        copy_path = Path(restored_path)
        owners = {_check_text(owner) for owner in erased_owners}
        problem = "Restored study review copy is unavailable"
        if _unsafe_path(copy_path) or not copy_path.is_file():
            raise StudyReviewConflict(problem)
        if live_path is not None and copy_path.resolve() == Path(live_path).resolve():
            raise StudyReviewConflict("The live study review store cannot be fenced as a copy")
        for suffix in ("-journal", "-wal"):
            sidecar = copy_path.with_name(copy_path.name + suffix)
            if sidecar.exists() and (suffix == "-journal" or sidecar.stat().st_size):
                raise StudyReviewConflict("The restored study review copy is not stopped")
        held = live or {}
        live_owners = {owner for owner, _ in held.values()}
        with closing(sqlite3.connect(copy_path, isolation_level=None, timeout=5.0)) as copy:
            copy.execute("PRAGMA foreign_keys=ON")
            copy.execute("BEGIN IMMEDIATE")
            try:
                kind = StudyReviewLedger._classify(copy)
                if kind not in {"v1", "v2", "v3"}:
                    raise StudyReviewConflict(problem)
                copy.execute("PRAGMA secure_delete=ON")
                items = copy.execute(
                    "SELECT id, owner_id, retired_at, expires_at FROM study_review_items"
                ).fetchall()
                if require_live and items and live is None:
                    raise StudyReviewConflict("The live study review store holds no reviews")
                copy_owners = _copy_owners(copy, kind)
                absent = set() if live is None else copy_owners - live_owners - owners
                if len(absent) > max(2, len(copy_owners) // 10):
                    raise StudyReviewConflict("Too many owners are absent from the live store")
                erase = owners | absent
                erased_reviews = {id_ for id_, owner, _, _ in items if owner in erase}
                _erase_owners(copy, kind, erase)
                open_work = (
                    "SELECT id, revision FROM study_review_revisions "
                    "WHERE status IN ('queued','working','stopping')"
                )
                closed = ", close_basis='fenced'" if kind == "v3" else ""
                copy.execute(
                    f"UPDATE study_review_attempts SET ended_at=?{closed} "
                    f"WHERE ended_at IS NULL AND (id, revision) IN ({open_work})",
                    (now,),
                )
                cancelled = copy.execute(
                    """UPDATE study_review_revisions SET status='cancelled', reason='rollback_fenced',
                       stop_target='cancelled', lease_id=NULL, lease_expires_at=NULL, updated_at=?
                       WHERE status IN ('queued','working','stopping')""",
                    (now,),
                ).rowcount
                if live is None:
                    scrub = [
                        id_
                        for id_, owner, retired_at, expires_at in items
                        if owner not in erase and (retired_at is not None or expires_at <= now)
                    ]
                else:
                    scrub = [
                        id_
                        for id_, owner, _, _ in items
                        if owner not in erase and (id_ not in held or held[id_][1])
                    ]
                retired = 0
                for id_ in scrub:
                    if kind != "v1":
                        copy.execute("DELETE FROM study_review_guidance WHERE id=?", (id_,))
                    if kind == "v3":
                        for table in ("study_review_notices", "study_review_shadow_notices"):
                            copy.execute(f"DELETE FROM {table} WHERE id=?", (id_,))
                    retired += copy.execute(
                        """UPDATE study_review_items SET title='', session_id='', source='{}',
                           criteria='[]', model='{}', retired_at=? WHERE id=? AND retired_at IS NULL""",
                        (now, id_),
                    ).rowcount
                    copy.execute(
                        """UPDATE study_review_revisions SET note='', reason='', draft=NULL,
                           result=NULL, lease_id=NULL, lease_expires_at=NULL, retired_at=?
                           WHERE id=? AND retired_at IS NULL""",
                        (now, id_),
                    )
                if copy.execute("PRAGMA foreign_key_check").fetchall():
                    raise StudyReviewConflict(problem)
                copy.commit()
            except BaseException:
                if copy.in_transaction:
                    copy.rollback()
                raise
        return {
            "cancelled": cancelled,
            "retired": retired,
            "erased_owners": len(erase & copy_owners),
            "erased_reviews": len(erased_reviews),
        }

    @staticmethod
    def purge_copy(copy_path, accounts: Iterable[str]) -> dict:
        """Remove the named accounts from a stopped copy, keeping its schema (OD-5, AC-66).

        The copy is opened with a direct connection, never through `StudyReviewLedger`: that
        open would migrate a v1 or v2 copy and write another `.pre-v3-*` copy. The rows of every
        named account go in one `secure_delete` transaction across the tables the copy's version
        has. No `backup()`, no `VACUUM INTO` and no journal-mode switch is used, and
        `application_id`, `user_version`, the schema text and the journal mode are verified
        unchanged. Returns counts only. The caller owns the evidence, the identity checks and the
        recovery-set inventory.
        """
        named = {_check_text(account) for account in accounts}
        if not named:
            raise ValueError("No account named for purge")
        path = Path(copy_path)
        problem = "Study review copy is unavailable"
        if _unsafe_path(path) or not path.is_file():
            raise StudyReviewConflict(problem)
        for suffix in ("-journal", "-wal"):
            sidecar = path.with_name(path.name + suffix)
            if sidecar.exists() and (suffix == "-journal" or sidecar.stat().st_size):
                raise StudyReviewConflict("The study review copy is not stopped")

        def shape(connection) -> tuple:
            return (
                connection.execute("PRAGMA application_id").fetchone()[0],
                connection.execute("PRAGMA user_version").fetchone()[0],
                connection.execute("PRAGMA journal_mode").fetchone()[0].lower(),
                sorted(
                    row[0]
                    for row in connection.execute(
                        "SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL"
                    )
                ),
            )

        with closing(sqlite3.connect(path, isolation_level=None, timeout=5.0)) as copy:
            copy.execute("PRAGMA foreign_keys=ON")
            copy.execute("PRAGMA secure_delete=ON")
            before = shape(copy)
            copy.execute("BEGIN IMMEDIATE")
            try:
                kind = StudyReviewLedger._classify(copy)
                if kind not in {"v1", "v2", "v3"}:
                    raise StudyReviewConflict(problem)
                held = _copy_owners(copy, kind) & named
                counts = _erase_owners(copy, kind, named)
                if copy.execute("PRAGMA foreign_key_check").fetchall():
                    raise StudyReviewConflict(problem)
                copy.commit()
            except BaseException:
                if copy.in_transaction:
                    copy.rollback()
                raise
            if before[2] == "wal":
                # Fold the deletion into the main file so no frame of the old rows survives.
                copy.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            if shape(copy) != before:
                raise StudyReviewConflict("The study review copy changed shape during the purge")
        return {
            "schema": kind,
            "accounts": len(held),
            "rows": sum(counts.values()),
            "tables": counts,
        }

    def finish(
        self,
        review_id,
        revision,
        lease_id,
        *,
        state,
        result=None,
        reason="",
        retry=False,
        stop_confirmed=True,
        stop_basis: Literal["fenced_no_effect", "fenced"] | None = None,
    ):
        """Close the attempt and settle its revision.

        `stop_basis` names a closure that is not ordinary completion: `fenced_no_effect` for a
        call that may still be outstanding, `fenced` for a claim AVEN closed without completing
        it (a definitive source withdrawal, AC-48 (b); the ineligibility fence also closes
        `fenced`). `fenced` says nothing about provider work: an earlier stage's dispatch shows
        only through the attempt's reservations (`provider_attempts` in `operator_counts`).
        """
        if state not in _FINISH_STATES or (state in _RESULT_STATES) != (result is not None):
            raise ValueError("Invalid study review outcome")
        if stop_basis not in (None, "fenced_no_effect", "fenced") or (
            stop_basis is not None and (not stop_confirmed or state == "stop_not_confirmed")
        ):
            # A no-effect closure confirms the stop; it cannot also leave it unconfirmed.
            raise ValueError("Invalid study review stop basis")
        if type(revision) is not int or revision < 1 or not lease_id:
            return False
        result_json = _document(result) if result is not None else None
        _check_text(reason, limit=256, empty=True)
        with self._transaction(write=True) as connection:
            now = self._clock()
            row = self._lookup(connection, review_id, revision)
            if row is None:
                return False
            active = self._active(row, revision, lease_id, now)
            if not stop_confirmed or state == "stop_not_confirmed":
                if (
                    row["retired"]
                    or row["expires_at"] <= now
                    or row["latest_revision"] != revision
                    or row["lease_id"] != lease_id
                ):
                    return False
                target = row["stop_target"] or ("blocked" if state == "blocked" else "failed")
                self._fence(connection, row, now, target, unconfirmed=True)
                return True
            close_basis = stop_basis or (
                "stopped" if row["stop_target"] is not None else "finished"
            )
            if not self._end_attempt(connection, review_id, revision, lease_id, now, close_basis):
                return False
            if row["retired"] or row["expires_at"] <= now or row["latest_revision"] != revision:
                return False
            if row["stop_target"] is not None:
                self._fence(connection, row, now, row["stop_target"])
                return True
            if not active:
                return False
            phase = row["phase"]
            if state in _RESULT_STATES:
                phase = "verified"
            elif retry and state == "failed" and row["attempts"] < _MAX_ATTEMPTS:
                state, phase = "queued", _resume_phase(row["draft"])
            connection.execute(
                """UPDATE study_review_revisions SET status=?, phase=?, result=?, reason=?,
                   lease_id=NULL, lease_expires_at=NULL, updated_at=? WHERE id=? AND revision=?""",
                (state, phase, result_json, reason, now, review_id, revision),
            )
            return True

    def action(
        self, owner_id, workspace_id, review_id, revision, action, *, note="", command_id=None
    ):
        _check_text(note, limit=4000, empty=True)
        if action not in _CONTROL_STATES:
            raise ValueError("Invalid study review action")
        if type(revision) is not int or revision < 1:
            raise ValueError("Invalid study review revision")
        fingerprint = None
        if command_id is not None:
            _check_text(command_id)
            fingerprint = _fingerprint([action, review_id, revision, note])
        with self._transaction(write=True) as connection:
            now = self._clock()
            if command_id is not None:
                prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
                if prior is not None:
                    replay = self._render(
                        self._lookup(connection, prior["id"], prior["revision"]), now
                    )
                    if replay is None:
                        raise StudyReviewNotFound("The saved study review expired")
                    return replay
            row = self._lookup(connection, review_id)
            if (
                row is None
                or row["retired"]
                or row["expires_at"] <= now
                or (row["owner_id"], row["workspace_id"]) != (owner_id, workspace_id)
            ):
                raise StudyReviewNotFound("Study review not found")
            current = self._render(row, now, content=False)
            if current["source"].get("work_kind") == "research_connection":
                # Research work is controlled only through its own routes.
                raise StudyReviewNotFound("Study review not found")
            if row["revision"] != revision:
                raise StudyReviewConflict("Study review revision changed")
            if current["source"].get("kind") == "workspace_file" and action == "request_changes":
                raise StudyReviewConflict("Start a new proposal for a new source selection")
            waiting_brief = (
                current["source"].get("work_kind") == "study_brief"
                and current["status"] == "blocked"
                and current["reason"] == "brief_needs_focus"
            )
            if current["source"].get("work_kind") == "study_brief" and (
                action == "request_changes" or (waiting_brief and action != "cancel")
            ):
                raise StudyReviewConflict("Use the exact brief controls")
            if current["status"] not in _CONTROL_STATES[action] and not (
                waiting_brief and action == "cancel"
            ):
                raise StudyReviewConflict("Study review action is unavailable")
            if (
                current["status"] == "stop_not_confirmed"
                and action in {"retry", "request_changes"}
                and connection.execute(
                    "SELECT 1 FROM study_review_attempts WHERE id=? AND revision=? AND expires_at>?",
                    (review_id, revision, now),
                ).fetchone()
            ):
                raise StudyReviewConflict("Study review action is unavailable")  # may still run

            if action in {"request_changes", "retry"}:
                self._capacity(connection, owner_id, workspace_id, now)
            if action == "request_changes":
                revision += 1
                self._add_revision(connection, review_id, revision, now, note)
                connection.execute(
                    "UPDATE study_review_items SET latest_revision=? WHERE id=?",
                    (revision, review_id),
                )
            elif action == "cancel":
                self._fence(connection, row, now, "cancelled")
            elif action == "retry":
                connection.execute(
                    """UPDATE study_review_revisions SET status='queued', phase=?, attempts=0,
                       reason='', lease_id=NULL, lease_expires_at=NULL, stop_target=NULL, updated_at=?
                       WHERE id=? AND revision=?""",
                    (_resume_phase(row["draft"]), now, review_id, revision),
                )
            else:
                closed = "completed" if action == "complete" else "accepted_partial"
                connection.execute(
                    "UPDATE study_review_revisions SET status=?, updated_at=? WHERE id=? AND revision=?",
                    (closed, now, review_id, revision),
                )
            if command_id is not None:
                self._receipt(
                    connection,
                    owner_id,
                    workspace_id,
                    command_id,
                    fingerprint,
                    review_id,
                    revision,
                    action,
                    now,
                )
            return self._render(self._lookup(connection, review_id, revision), now)
