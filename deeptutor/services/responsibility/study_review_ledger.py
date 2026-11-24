"""Private SQLite custody for the study-review pilot.

The responsibility owner is the only caller. It supplies current authority and
verified results. A lease permits writing only to the revision that issued it.
"""

from __future__ import annotations

from collections.abc import Iterable
from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sqlite3
import time
from typing import Literal
from uuid import uuid4

from .study_review_errors import StudyReviewConflict, StudyReviewNotFound
from .study_review_guidance import (
    ANSWER_LIMIT,
    GuidanceAction,
    GuidedPractice,
    GuidedQuestions,
    visible_phase,
)

_APPLICATION_ID = 0x41565256
_SCHEMA_VERSION = 2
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
    },
    "cancel": {"queued", "working", "blocked", "failed", "partial"},
    "retry": {"failed", "blocked"},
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
_GUIDANCE_SCOPE = """
    WHERE i.owner_id=? AND i.workspace_id=? AND r.id=? AND r.revision=?
      AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL AND r.result IS NOT NULL
"""
_GUIDANCE_JOIN = " JOIN study_review_guidance AS g ON g.id=r.id AND g.revision=r.revision"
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
        with self._transaction(write=True) as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            application_id = connection.execute("PRAGMA application_id").fetchone()[0]
            if (application_id, version) == (_APPLICATION_ID, _SCHEMA_VERSION):
                return
            existing = connection.execute(
                "SELECT sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
            ).fetchall()
            if (application_id, version) == (_APPLICATION_ID, 1):
                if {row["sql"] for row in existing} != set(_SCHEMA):
                    raise StudyReviewConflict("Incompatible study review store")
            elif (application_id, version) == (0, 0) and not existing:
                for statement in _SCHEMA:
                    connection.execute(statement)
                connection.execute(f"PRAGMA application_id={_APPLICATION_ID}")
            else:
                raise StudyReviewConflict("Incompatible study review store")
            connection.execute(_GUIDANCE_SCHEMA)
            connection.execute(f"PRAGMA user_version={_SCHEMA_VERSION}")

    @contextmanager
    def _transaction(self, *, write: bool):
        with closing(sqlite3.connect(self.path, isolation_level=None, timeout=0.25)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA synchronous=FULL")
            deadline = time.monotonic() + _TRANSACTION_SECONDS
            connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 500)
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield connection
                if time.monotonic() >= deadline:
                    raise sqlite3.OperationalError("Study review transaction timed out")
                connection.commit()
            except BaseException:
                connection.set_progress_handler(None, 0)
                connection.rollback()
                raise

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
    def _capacity(connection, owner_id, workspace_id, now):
        open_count = connection.execute(
            """SELECT count(*) FROM study_review_items AS i
               JOIN study_review_revisions AS r ON r.id=i.id AND r.revision=i.latest_revision
               WHERE i.owner_id=? AND i.workspace_id=? AND i.expires_at>? AND i.retired_at IS NULL
               AND (r.status='queued' OR (r.status='working' AND (r.lease_expires_at>? OR r.attempts<?))
                 OR (r.status='stopping' AND r.lease_expires_at>?))""",
            (owner_id, workspace_id, now, now, _MAX_ATTEMPTS, now),
        ).fetchone()[0]
        if open_count >= _MAX_OPEN:
            raise StudyReviewConflict("Study review capacity reached")

    @staticmethod
    def _repeat(connection, owner_id, workspace_id, command_id, fingerprint):
        prior = connection.execute(
            """SELECT id, revision, fingerprint FROM study_review_receipts
               WHERE owner_id=? AND workspace_id=? AND command_id=?""",
            (owner_id, workspace_id, command_id),
        ).fetchone()
        if prior is not None and prior["fingerprint"] != fingerprint:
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
        _check_text(owner_id)
        _check_text(workspace_id, empty=True)
        _check_text(command_id)
        _check_text(title, limit=160)
        source_json = _document(source, limit=32768)
        session_id = ""
        if source.get("kind") not in {"mastery", "practice"}:
            session_id = _check_text(source.get("session_id"))
        if not isinstance(criteria, (list, tuple)) or not 1 <= len(criteria) <= 20:
            raise ValueError("Expected one to twenty study review criteria")
        criteria_json = _encode([_check_text(item, limit=1000) for item in criteria])
        model_json = _document(model, limit=8192)
        fingerprint = _fingerprint(["admit", source, title, criteria, model])
        with self._transaction(write=True) as connection:
            now = self._clock()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
            if prior is not None:
                original = self._render(
                    self._lookup(connection, prior["id"], prior["revision"]), now
                )
                if original is None:
                    raise StudyReviewNotFound("The saved study review expired")
                return original
            self._capacity(connection, owner_id, workspace_id, now)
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
                "admit",
                now,
            )
            return self._render(self._lookup(connection, review_id, 1), now)

    def get(self, owner_id, workspace_id, review_id, revision):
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
                + match,
                params if revision is None else (*params, revision),
            ).fetchone()
            return self._render(row, self._clock())

    def retention(self, owner_id, workspace_id, review_id, revision) -> ReviewRetention | None:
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
                   WHERE i.owner_id=? AND i.workspace_id=? AND i.id=? AND r.revision=?""",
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

    def _guided_practice(self, connection, owner_id, workspace_id, review_id, revision):
        if type(revision) is not int or revision < 1:
            raise StudyReviewNotFound()
        review = connection.execute(
            "SELECT i.expires_at, r.result" + _JOIN + _GUIDANCE_SCOPE,
            (owner_id, workspace_id, review_id, revision, self._clock()),
        ).fetchone()
        if review is None:
            raise StudyReviewNotFound()
        questions = GuidedQuestions.from_result(json.loads(review["result"]))
        row = connection.execute(
            "SELECT * FROM study_review_guidance WHERE id=? AND revision=?",
            (review_id, revision),
        ).fetchone()
        return (
            GuidedPractice.from_row(row, len(questions.practice)),
            questions,
            review["expires_at"],
        )

    def guided(self, owner_id, workspace_id, review_id, revision):
        """Read one published revision's guidance without starting practice."""
        with self._transaction(write=False) as connection:
            state, questions, _ = self._guided_practice(
                connection, owner_id, workspace_id, review_id, revision
            )
            return state.projection(questions, self._guided_clock())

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
        """Find retained exact revisions with unfinished practice or a due check."""
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                "SELECT g.id, g.revision"
                + _JOIN
                + _GUIDANCE_JOIN
                + """
                WHERE i.owner_id=? AND i.workspace_id=?
                  AND i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL
                  AND r.result IS NOT NULL
                  AND (g.phase IN ('question','comparison') OR (g.phase='scheduled' AND g.due_at<=?))
                ORDER BY CASE g.phase WHEN 'scheduled' THEN MAX(g.updated_at,g.due_at)
                        ELSE g.updated_at END DESC, g.id, g.revision DESC
                LIMIT 12
                """,
                (owner_id, workspace_id, self._clock(), self._guided_clock()),
            ).fetchall()
            return [(row["id"], row["revision"]) for row in rows]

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
    ):
        if type(version) is not int or version < 0:
            raise ValueError("Invalid guided review version")
        if action in {"answer", "check"}:
            if not _check_text(answer, limit=ANSWER_LIMIT).strip():
                raise ValueError("A guided answer is required")
        elif answer is not None:
            raise ValueError("Only a submission can include an answer")
        fingerprint = _fingerprint([action, answer])
        with self._transaction(write=True) as connection:
            state, questions, expires_at = self._guided_practice(
                connection, owner_id, workspace_id, review_id, revision
            )
            now = self._guided_clock()
            if version != state.version:
                if version + 1 == state.version and fingerprint == state.last_command:
                    return state.projection(questions, now)
                raise StudyReviewConflict("Guided review version changed")
            state.apply(
                action,
                answer.strip() if answer is not None else None,
                now=now,
                schedule_until=min(expires_at, pilot_ends_at),
            )
            state.version += 1
            state.updated_at = now
            state.last_command = fingerprint
            connection.execute(
                """INSERT INTO study_review_guidance
                   (id,revision,version,phase,position,responses,due_at,check_answer,last_command,updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id,revision) DO UPDATE SET version=excluded.version,
                   phase=excluded.phase, position=excluded.position, responses=excluded.responses,
                   due_at=excluded.due_at, check_answer=excluded.check_answer,
                   last_command=excluded.last_command, updated_at=excluded.updated_at""",
                (
                    review_id,
                    revision,
                    state.version,
                    state.phase,
                    state.position,
                    _encode(state.responses),
                    state.due_at,
                    state.check_answer,
                    fingerprint,
                    now,
                ),
            )
            return state.projection(questions, now)

    def list(self, owner_id, workspace_id, *, session_id=None, ready_only=False):
        with self._transaction(write=False) as connection:
            now = self._clock()
            query = (
                _CARD
                + """
                WHERE i.owner_id=? AND i.workspace_id=? AND i.expires_at>? AND i.retired_at IS NULL
                AND r.revision=i.latest_revision
            """
            )
            args = [owner_id, workspace_id, now]
            if session_id is not None:
                query += " AND i.session_id=?"
                args.append(session_id)
            if ready_only:
                query += " AND r.status IN ('ready','partial')"
            query += " ORDER BY r.updated_at DESC, i.rowid DESC LIMIT ?"
            rows = connection.execute(query, (*args, _MAX_LIST)).fetchall()
            return [self._render(row, now, content=False) for row in rows]

    def command(self, owner_id, workspace_id, command_id):
        with self._transaction(write=False) as connection:
            row = connection.execute(
                _RECEIPT + " AND e.command_id=?",
                (owner_id, workspace_id, self._clock(), command_id),
            ).fetchone()
            return dict(row) if row is not None else None

    def list_commands(self, owner_id, workspace_id):
        with self._transaction(write=False) as connection:
            rows = connection.execute(
                _RECEIPT + " ORDER BY e.created_at DESC, e.rowid DESC LIMIT ?",
                (owner_id, workspace_id, self._clock(), _MAX_LIST),
            ).fetchall()
            return [dict(row) for row in rows]

    def claim(self, eligible: set[tuple[str, str]], *, lease_seconds=180):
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
            connection.execute(
                """INSERT INTO study_review_attempts (lease_id,id,revision,started_at,expires_at)
                   VALUES (?,?,?,?,?)""",
                (lease_id, review_id, revision, now, lease_expires_at),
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

    def reserve_usage(
        self, review_id, revision, lease_id, stage, *, max_output_tokens=_MAX_STAGE_OUTPUT_TOKENS
    ) -> bool:
        """Reserve one dispatch for the current stage under an unfenced lease."""
        if stage not in _USAGE_PHASES or (
            type(max_output_tokens) is not int
            or not 1 <= max_output_tokens <= _MAX_STAGE_OUTPUT_TOKENS
        ):
            raise ValueError("Invalid study review token reservation")
        if type(revision) is not int or revision < 1 or not lease_id:
            return False
        with self._transaction(write=True) as connection:
            now = self._clock()
            row = self._lookup(connection, review_id, revision)
            if (
                not self._active(row, revision, lease_id, now)
                or row["phase"] != _USAGE_PHASES[stage]
                or (row["draft"] is not None) != (stage == "verification")
            ):
                return False
            return bool(
                connection.execute(
                    """INSERT INTO study_review_usage
                       (lease_id,stage,reserved_output_tokens,reserved_at) VALUES (?,?,?,?)
                       ON CONFLICT (lease_id,stage) DO NOTHING""",
                    (lease_id, stage, max_output_tokens, now),
                ).rowcount
            )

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
    def _end_attempt(connection, review_id, revision, lease_id, now):
        return bool(
            connection.execute(
                """UPDATE study_review_attempts SET ended_at=?
               WHERE id=? AND revision=? AND lease_id=? AND ended_at IS NULL""",
                (now, review_id, revision, lease_id),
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
        """Drop expired review content in bounded batches, retaining proof metadata."""
        with self._transaction(write=True) as connection:
            now = self._clock()
            items = connection.execute(
                """SELECT id FROM study_review_items WHERE expires_at<=? AND retired_at IS NULL
                   ORDER BY expires_at, rowid LIMIT ?""",
                (now, _RETIRE_BATCH),
            ).fetchall()
            if items:
                connection.execute("PRAGMA secure_delete=ON")
                connection.executemany(
                    "DELETE FROM study_review_guidance WHERE id=?", ((row["id"],) for row in items)
                )
            connection.executemany(
                """UPDATE study_review_items SET title='', session_id='', source='{}',
                   criteria='[]', model='{}', retired_at=? WHERE id=?""",
                ((now, row["id"]) for row in items),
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
            return len(items) + len(revisions)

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
    ):
        if state not in _FINISH_STATES or (state in _RESULT_STATES) != (result is not None):
            raise ValueError("Invalid study review outcome")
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
            if not self._end_attempt(connection, review_id, revision, lease_id, now):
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
            if row["revision"] != revision:
                raise StudyReviewConflict("Study review revision changed")
            if current["status"] not in _CONTROL_STATES[action]:
                raise StudyReviewConflict("Study review action is unavailable")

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
