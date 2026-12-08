"""Transactional review history and import staging in the user's notebook DB."""

from __future__ import annotations

from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import time
import uuid

from .institute import register_institute_visibility
from .scheduler import DAY, Rating, day_bounds, schedule

# Legacy correct or manually mastered questions start with a three-day interval.
# Once reviewed, the saved adaptive schedule is authoritative.
_DUE_AT_SQL = """(CASE WHEN (n.resolved=1 OR n.is_correct=1)
    AND COALESCE(r.review_count, 0)=0 THEN n.updated_at + 259200
    ELSE COALESCE(r.due_at, n.created_at) END)"""


class ReviewConflict(ValueError):
    """A different tab or source changed this question since it was opened."""


_ORIGIN_KEYS = ("kind", "aid", "reference_access", "delay_s")


def _last_review(row: sqlite3.Row | None) -> dict | None:
    """Reduce the newest event to what a learner-facing caption may show."""
    if row is None:
        return None
    outcome = json.loads(row["outcome_json"])
    origin = outcome.get("origin")
    return {
        "reviewed_at": row["reviewed_at"],
        "rating": row["rating"],
        "self_report": bool(outcome.get("self_report")),
        "origin": (
            {key: origin.get(key) for key in _ORIGIN_KEYS} if isinstance(origin, dict) else None
        ),
    }


def initialize_practice(conn: sqlite3.Connection) -> None:
    existing = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name='practice_review_state'"
    ).fetchone()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS practice_review_state (
            entry_id INTEGER PRIMARY KEY REFERENCES notebook_entries(id) ON DELETE CASCADE,
            is_mistake INTEGER NOT NULL DEFAULT 1,
            first_wrong_at REAL NOT NULL,
            due_at REAL NOT NULL,
            interval_days REAL NOT NULL DEFAULT 1,
            ease REAL NOT NULL DEFAULT 2.5,
            streak INTEGER NOT NULL DEFAULT 0,
            lapses INTEGER NOT NULL DEFAULT 0,
            review_count INTEGER NOT NULL DEFAULT 0,
            last_review_at REAL,
            version INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_practice_due ON practice_review_state(due_at, entry_id);
        CREATE TABLE IF NOT EXISTS practice_review_events (
            request_id TEXT PRIMARY KEY,
            entry_id INTEGER NOT NULL REFERENCES notebook_entries(id) ON DELETE CASCADE,
            rating TEXT NOT NULL,
            answer TEXT NOT NULL,
            reviewed_at REAL NOT NULL,
            outcome_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_practice_history ON practice_review_events(entry_id, reviewed_at);
        CREATE TABLE IF NOT EXISTS practice_imports (
            token TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            target TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            created_at REAL NOT NULL,
            result_json TEXT
        );
        CREATE TRIGGER IF NOT EXISTS practice_capture_insert
        AFTER INSERT ON notebook_entries
        WHEN NEW.is_correct = 0 AND COALESCE(NEW.result, '') != 'ungraded'
        BEGIN
            INSERT INTO practice_review_state(entry_id, first_wrong_at, due_at)
            SELECT NEW.id, NEW.created_at, NEW.created_at + 86400
            WHERE NOT EXISTS(SELECT 1 FROM practice_review_state WHERE entry_id=NEW.id);
        END;
        CREATE TRIGGER IF NOT EXISTS practice_invalidate_question
        AFTER UPDATE OF question, options_json, correct_answer ON notebook_entries
        WHEN OLD.question != NEW.question OR OLD.options_json != NEW.options_json OR OLD.correct_answer != NEW.correct_answer
        BEGIN
            UPDATE practice_review_state SET version=version+1 WHERE entry_id=NEW.id;
        END;
        DROP TRIGGER IF EXISTS practice_capture_update;
        CREATE TRIGGER practice_capture_update
        AFTER UPDATE OF is_correct, result ON notebook_entries
        WHEN NEW.is_correct = 0 AND COALESCE(NEW.result, '') != 'ungraded'
        BEGIN
            INSERT INTO practice_review_state(entry_id, first_wrong_at, due_at)
            SELECT NEW.id, NEW.updated_at, NEW.updated_at + 86400
            WHERE NOT EXISTS(SELECT 1 FROM practice_review_state WHERE entry_id=NEW.id);
            UPDATE practice_review_state SET
                first_wrong_at = CASE WHEN is_mistake=0 THEN NEW.updated_at ELSE first_wrong_at END,
                is_mistake = 1,
                due_at = NEW.updated_at + 86400, interval_days = 1, streak = 0,
                version = version + 1
            WHERE entry_id = NEW.id AND (OLD.is_correct = 1 OR OLD.result = 'ungraded');
        END;
    """)
    if not existing:
        # Additive migration: original IDs, answers, timestamps and categories stay intact.
        conn.execute("""
            INSERT OR IGNORE INTO practice_review_state(entry_id, first_wrong_at, due_at)
            SELECT id, created_at, created_at + 86400 FROM notebook_entries
            WHERE is_correct = 0 AND COALESCE(result, '') != 'ungraded'
        """)


class PracticeStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path, timeout=30)
        register_institute_visibility(conn, self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    @staticmethod
    def _scope(session_ids: list[str] | None) -> tuple[str, list]:
        # Independent imports/document questions have no chat to delete. They
        # stay visible in the global bank, while an explicit course/session
        # scope continues to select conversation-backed entries only.
        sql = (
            "(n.session_id IS NULL OR s.deleted_at IS NULL) "
            "AND (n.origin_ref NOT LIKE 'institute:%' OR institute_visible(n.origin_ref))"
        )
        params: list = []
        if session_ids is not None:
            sql += " AND n.session_id IN (" + (",".join("?" for _ in session_ids) or "NULL") + ")"
            params.extend(session_ids)
        return sql, params

    def overview(
        self, timezone: str, session_ids: list[str] | None = None, now: float | None = None
    ) -> dict:
        now = time.time() if now is None else now
        start, end = day_bounds(timezone, now)
        scope, params = self._scope(session_ids)
        with self.connect() as conn:
            row = conn.execute(
                f"""
                SELECT COUNT(*) AS total,
                    COALESCE(SUM(r.is_mistake = 1), 0) AS mistakes,
                    COALESCE(SUM({_DUE_AT_SQL} <= ?), 0) AS due,
                    COALESCE(SUM({_DUE_AT_SQL} <= ?), 0) AS overdue,
                    MIN({_DUE_AT_SQL}) AS next_due_at
                FROM notebook_entries n LEFT JOIN sessions s ON s.id = n.session_id
                LEFT JOIN practice_review_state r ON r.entry_id = n.id WHERE {scope}
            """,  # nosec B608 - fixed scope SQL; values bound
                [now, start, *params],
            ).fetchone()  # nosec B608 - bound scope values
            completed = conn.execute(
                f"""
                SELECT COUNT(DISTINCT e.entry_id) FROM practice_review_events e
                JOIN notebook_entries n ON n.id = e.entry_id LEFT JOIN sessions s ON s.id = n.session_id
                WHERE e.reviewed_at >= ? AND e.reviewed_at < ? AND {scope}
            """,  # nosec B608 - fixed scope SQL; values bound
                [start, end, *params],
            ).fetchone()[0]  # nosec B608
        return {**dict(row), "reviewed_today": completed, "day_end": end, "timezone": timezone}

    def analytics(
        self,
        timezone: str,
        days: int = 30,
        session_ids: list[str] | None = None,
        now: float | None = None,
    ) -> dict:
        from .analytics import analytics

        scope, params = self._scope(session_ids)
        with self.connect() as conn:
            return analytics(
                conn, timezone, days, time.time() if now is None else now, scope, params
            )

    def queue(
        self,
        timezone: str,
        session_ids: list[str] | None = None,
        category_id: int | None = None,
        limit: int = 20,
        now: float | None = None,
    ) -> list[int]:
        now = time.time() if now is None else now
        day_bounds(timezone, now)
        scope, params = self._scope(session_ids)
        if category_id is not None:
            scope += " AND EXISTS(SELECT 1 FROM notebook_entry_categories c WHERE c.entry_id=n.id AND c.category_id=?)"
            params.append(category_id)
        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT n.id FROM notebook_entries n LEFT JOIN sessions s ON s.id=n.session_id
                LEFT JOIN practice_review_state r ON r.entry_id=n.id
                WHERE {_DUE_AT_SQL} <= ? AND {scope}
                ORDER BY {_DUE_AT_SQL}, n.id LIMIT ?
            """,  # nosec B608 - fixed scope SQL; values bound
                [now, *params, limit],
            ).fetchall()  # nosec B608
        return [row["id"] for row in rows]

    def state(self, entry_id: int) -> dict:
        with self.connect() as conn:
            conn.execute("BEGIN")  # one snapshot for the state row and the newest event
            row = conn.execute(
                "SELECT * FROM practice_review_state WHERE entry_id=?", (entry_id,)
            ).fetchone()
            latest = conn.execute(
                """SELECT rating, reviewed_at, outcome_json FROM practice_review_events
                WHERE entry_id=? ORDER BY reviewed_at DESC, rowid DESC LIMIT 1""",
                (entry_id,),
            ).fetchone()
        state = (
            dict(row)
            if row
            else {
                "entry_id": entry_id,
                "is_mistake": 0,
                "version": 0,
                "review_count": 0,
                "interval_days": 1,
                "due_at": None,
            }
        )
        state["last_review"] = _last_review(latest)
        return state

    def read_due_mistakes(
        self, *, now: float, entry_id: int | None = None, limit: int = 64
    ) -> list[dict]:
        """Read the current mistake candidates without initializing or writing the notebook."""
        try:
            self.db_path.stat()
        except FileNotFoundError:
            return []
        with closing(
            sqlite3.connect(f"{self.db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2)
        ) as conn:
            conn.row_factory = sqlite3.Row
            register_institute_visibility(conn, self.db_path)
            rows = conn.execute(
                f"""
                SELECT n.id,
                       SUBSTR(n.question, 1, 512) AS title,
                       SUBSTR(COALESCE(NULLIF(n.material_title, ''), s.title, ''), 1, 512)
                           AS source_title,
                       {_DUE_AT_SQL} AS effective_due_at,
                       r.version, r.first_wrong_at, r.last_review_at, r.review_count,
                       n.mastery_path_id, n.knowledge_point_id,
                       EXISTS (
                           SELECT 1 FROM assessment_attempts a
                           WHERE a.notebook_entry_id = n.id
                             AND a.mastery_path_id = n.mastery_path_id
                             AND a.knowledge_point_id = n.knowledge_point_id
                             AND a.result NOT IN ('voided', 'ungraded')
                       ) AS verified_objective
                FROM practice_review_state r
                JOIN notebook_entries n ON n.id = r.entry_id
                LEFT JOIN sessions s ON s.id = n.session_id
                WHERE r.is_mistake = 1 AND n.resolved = 0 AND n.result != 'voided'
                  AND (n.session_id IS NULL OR s.deleted_at IS NULL)
                  AND (n.origin_ref NOT LIKE 'institute:%' OR institute_visible(n.origin_ref))
                  AND (:entry_id IS NULL OR n.id = :entry_id)
                  AND {_DUE_AT_SQL} <= :now
                ORDER BY effective_due_at, n.id
                LIMIT :limit
                """,  # nosec B608 - canonical due expression; values bound
                {"entry_id": entry_id, "now": now, "limit": min(64, max(1, limit))},
            ).fetchall()  # nosec B608
        return [dict(row) for row in rows]

    def read_study_review_question(
        self,
        entry_id: int | None,
        *,
        evidence_id: str = "",
        linkage: tuple[str, str, str, str] | None = None,
    ) -> dict | None:
        """Read one notebook reference and, when requested, its exact native receipt."""
        with closing(
            sqlite3.connect(f"{self.db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2)
        ) as conn:
            conn.row_factory = sqlite3.Row
            register_institute_visibility(conn, self.db_path)
            conn.execute("BEGIN")
            receipt = None
            if linkage is not None:
                receipt = conn.execute(
                    """
                    SELECT notebook_entry_id, origin_type, origin_ref, turn_id,
                           mastery_path_id, knowledge_point_id, source, question_id,
                           linked_applied, result = 'voided' AS voided,
                           json_extract(assessment_json, '$.question') AS question,
                           json_extract(assessment_json, '$.options') AS options_json,
                           json_extract(assessment_json, '$.correct_answer') AS correct_answer,
                           json_extract(assessment_json, '$.explanation') AS explanation
                    FROM assessment_attempts WHERE attempt_id = ?
                    """,
                    (evidence_id,),
                ).fetchone()
                if receipt is None:
                    return None
                if tuple(
                    receipt[key]
                    for key in ("mastery_path_id", "knowledge_point_id", "source", "question_id")
                ) != linkage or (
                    receipt["source"] != "mastery_path" and not receipt["linked_applied"]
                ):
                    raise ValueError("Unconfirmed native evidence linkage")
                if receipt["voided"]:
                    return {"withdrawn": True}
                entry_id = receipt["notebook_entry_id"]

            row = conn.execute(
                """
                SELECT n.question, n.options_json, n.correct_answer, n.explanation,
                       n.origin_type, n.origin_ref, n.turn_id, n.question_id,
                       COALESCE(NULLIF(n.material_title, ''), s.title, '') AS source_title,
                       (n.result = 'voided' OR s.deleted_at IS NOT NULL OR
                        (n.origin_type = 'conversation' AND s.id IS NULL)) AS withdrawn,
                       json_extract(s.preferences_json, '$.workspace_id') AS session_workspace
                FROM notebook_entries n LEFT JOIN sessions s ON s.id = n.session_id
                WHERE n.id = ? AND (n.origin_ref NOT LIKE 'institute:%' OR institute_visible(n.origin_ref))
                """,
                (entry_id,),
            ).fetchone()
            if row is None:
                return {"withdrawn": True}
            if receipt is not None and any(
                row[key] != receipt[key]
                for key in ("origin_type", "origin_ref", "turn_id", "question_id")
            ):
                raise ValueError("Unconfirmed native evidence origin")
            return {
                **dict(row),
                "receipt": dict(receipt) if receipt is not None else None,
            }

    @staticmethod
    def _connect_readonly(path: Path) -> sqlite3.Connection:
        conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=2)
        register_institute_visibility(conn, path)
        conn.row_factory = sqlite3.Row
        return conn

    def read_check_item(self, entry_id: int) -> dict | None:
        """Read the question a guided check re-attempts, without writing the notebook.

        ``None`` when the entry does not exist; an unreadable store raises ``sqlite3.Error``.
        ``version`` is the current Practice version (0 before the first review).
        """
        with closing(self._connect_readonly(self.db_path)) as conn:
            row = conn.execute(
                """
                SELECT n.question, n.question_type, n.options_json, n.correct_answer,
                       n.explanation,
                       (n.result = 'voided' OR s.deleted_at IS NOT NULL OR
                        (n.origin_type = 'conversation' AND s.id IS NULL)) AS withdrawn,
                       json_extract(s.preferences_json, '$.workspace_id') AS session_workspace,
                       COALESCE(r.version, 0) AS version, r.last_review_at
                FROM notebook_entries n LEFT JOIN sessions s ON s.id = n.session_id
                LEFT JOIN practice_review_state r ON r.entry_id = n.id
                WHERE n.id = ? AND (n.origin_ref NOT LIKE 'institute:%' OR institute_visible(n.origin_ref))
                """,
                (entry_id,),
            ).fetchone()
        if row is None:
            return None
        return {**dict(row), "withdrawn": bool(row["withdrawn"])}

    def read_native_reviews_since(
        self, entry_id: int, since: float, *, exclude_origin: tuple[str, int]
    ) -> float | None:
        """Latest review time after ``since`` that supersedes a guided check, or ``None``.

        Counts events with no origin (native Practice) and events whose origin belongs to a
        different ``(review_id, revision)`` than ``exclude_origin``. ``exclude_origin`` is
        required so a check's own guided event can never count as superseding activity.
        """
        review_id, revision = exclude_origin
        with closing(self._connect_readonly(self.db_path)) as conn:
            row = conn.execute(
                """
                SELECT MAX(reviewed_at) FROM practice_review_events
                WHERE entry_id = :entry_id AND reviewed_at > :since
                  AND (json_extract(outcome_json, '$.origin') IS NULL
                       OR json_extract(outcome_json, '$.origin.review_id') IS NOT :review_id
                       OR json_extract(outcome_json, '$.origin.revision') IS NOT :revision)
                """,
                {
                    "entry_id": entry_id,
                    "since": since,
                    "review_id": review_id,
                    "revision": revision,
                },
            ).fetchone()
        return row[0]

    def read_first_native_review_after(self, entry_id: int, after: float) -> dict | None:
        """First native (origin-free) review after ``after``, for the operator summary."""
        with closing(self._connect_readonly(self.db_path)) as conn:
            row = conn.execute(
                """
                SELECT reviewed_at, rating, json_extract(outcome_json, '$.correct') AS correct
                FROM practice_review_events
                WHERE entry_id = ? AND reviewed_at > ?
                  AND json_extract(outcome_json, '$.origin') IS NULL
                ORDER BY reviewed_at, rowid LIMIT 1
                """,
                (entry_id, after),
            ).fetchone()
        if row is None:
            return None
        return {
            "reviewed_at": row["reviewed_at"],
            "rating": row["rating"],
            "correct": None if row["correct"] is None else bool(row["correct"]),
        }

    def read_event(self, request_id: str) -> dict | None:
        """Read one review event by its idempotency key (reconciliation and verification)."""
        with closing(self._connect_readonly(self.db_path)) as conn:
            row = conn.execute(
                "SELECT * FROM practice_review_events WHERE request_id = ?", (request_id,)
            ).fetchone()
        if row is None:
            return None
        return {
            "request_id": row["request_id"],
            "entry_id": row["entry_id"],
            "rating": row["rating"],
            "answer": row["answer"],
            "reviewed_at": row["reviewed_at"],
            "outcome": json.loads(row["outcome_json"]),
        }

    def is_visible(self, entry_id: int) -> bool:
        with self.connect() as conn:
            return (
                conn.execute(
                    """SELECT 1 FROM notebook_entries n LEFT JOIN sessions s ON s.id=n.session_id
                WHERE n.id=? AND (n.session_id IS NULL OR s.deleted_at IS NULL)
                AND (n.origin_ref NOT LIKE 'institute:%' OR institute_visible(n.origin_ref))""",
                    (entry_id,),
                ).fetchone()
                is not None
            )

    def review(
        self,
        entry_id: int,
        request_id: str,
        version: int,
        rating: Rating,
        answer: str,
        now: float | None = None,
        *,
        self_report: bool = False,
        origin: dict | None = None,
    ) -> dict:
        now = time.time() if now is None else now
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            previous = conn.execute(
                "SELECT * FROM practice_review_events WHERE request_id=?", (request_id,)
            ).fetchone()
            if previous:
                if (
                    previous["entry_id"] != entry_id
                    or previous["rating"] != rating
                    or previous["answer"] != answer
                    or bool(json.loads(previous["outcome_json"]).get("self_report")) != self_report
                    or json.loads(previous["outcome_json"]).get("origin") != origin
                ):
                    raise ReviewConflict(
                        "This submission ID was already used for a different answer"
                    )
                return json.loads(previous["outcome_json"])
            entry = conn.execute(
                """SELECT n.* FROM notebook_entries n LEFT JOIN sessions s ON s.id=n.session_id
                WHERE n.id=? AND (n.session_id IS NULL OR s.deleted_at IS NULL)
                AND (n.origin_ref NOT LIKE 'institute:%' OR institute_visible(n.origin_ref))""",
                (entry_id,),
            ).fetchone()
            if not entry:
                raise LookupError("Question not found")
            row = conn.execute(
                "SELECT * FROM practice_review_state WHERE entry_id=?", (entry_id,)
            ).fetchone()
            state = dict(row) if row else {"version": 0}
            if state["version"] != version:
                raise ReviewConflict(
                    "This question changed in another tab. Reload it before reviewing again."
                )
            # Objective answers are checked again at the transaction boundary.
            from .answers import check_answer

            correct = None if self_report else check_answer(dict(entry), answer)
            if correct is False and rating != "again":
                raise ValueError("An incorrect answer must be reviewed again")
            next_state = schedule(state, rating, now)
            mistake = bool(state.get("is_mistake")) or rating == "again"
            conn.execute(
                """
                INSERT INTO practice_review_state(entry_id, is_mistake, first_wrong_at, due_at,
                    interval_days, ease, streak, lapses, review_count, last_review_at, version)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(entry_id) DO UPDATE SET is_mistake=excluded.is_mistake, due_at=excluded.due_at,
                    first_wrong_at=CASE WHEN practice_review_state.is_mistake=0 AND excluded.is_mistake=1
                        THEN excluded.first_wrong_at ELSE practice_review_state.first_wrong_at END,
                    interval_days=excluded.interval_days, ease=excluded.ease, streak=excluded.streak,
                    lapses=excluded.lapses, review_count=excluded.review_count,
                    last_review_at=excluded.last_review_at, version=excluded.version
            """,
                (
                    entry_id,
                    int(mistake),
                    now,
                    *(
                        next_state[key]
                        for key in (
                            "due_at",
                            "interval_days",
                            "ease",
                            "streak",
                            "lapses",
                            "review_count",
                            "last_review_at",
                            "version",
                        )
                    ),
                ),
            )
            if rating == "again":
                conn.execute("UPDATE notebook_entries SET resolved=0 WHERE id=?", (entry_id,))
            outcome = {
                **next_state,
                "entry_id": entry_id,
                "is_mistake": mistake,
                "correct": correct,
                "rating": rating,
                "self_report": self_report,
                "mastered": rating in {"good", "easy"},
            }
            if origin is not None:
                outcome["origin"] = origin
            conn.execute(
                "INSERT INTO practice_review_events VALUES(?, ?, ?, ?, ?, ?)",
                (request_id, entry_id, rating, answer, now, json.dumps(outcome)),
            )
        return outcome

    def stage_import(
        self, filename: str, target: str, questions: list[dict], course_id: str = ""
    ) -> str:
        token, now = uuid.uuid4().hex, time.time()
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM practice_imports WHERE created_at < ? AND result_json IS NULL",
                (now - DAY,),
            )
            conn.execute(
                "INSERT INTO practice_imports VALUES(?, ?, ?, ?, ?, NULL)",
                (
                    token,
                    filename[:200],
                    target,
                    json.dumps(
                        {"questions": questions, "course_id": course_id}, ensure_ascii=False
                    ),
                    now,
                ),
            )
        return token

    def commit_import(self, token: str) -> dict:
        now = time.time()
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            staged = conn.execute(
                "SELECT * FROM practice_imports WHERE token=?", (token,)
            ).fetchone()
            if not staged:
                raise LookupError("Import preview not found. Select the file again.")
            if staged["result_json"]:
                return json.loads(staged["result_json"])
            if now - staged["created_at"] > DAY:
                raise ValueError("Import preview expired. Select the file again.")
            payload = json.loads(staged["payload_json"])
            questions = payload if isinstance(payload, list) else payload["questions"]
            # All practice-file imports share one durable origin namespace.
            # ``question_id`` is a content hash, so re-importing the same
            # question remains idempotent without tying ownership to an
            # ephemeral preview receipt or a synthetic chat session.
            origin_ref = "practice-import"
            created, skipped = 0, 0
            for question in questions:
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO notebook_entries(
                        session_id, origin_type, origin_ref, question_id, question, question_type,
                        options_json, correct_answer, explanation, difficulty, user_answer, source,
                        result, assessment_type, created_at, updated_at, material_title, material_id)
                    VALUES(NULL, 'external_import', ?, ?, ?, ?, ?, ?, ?, ?, ?, 'import', ?, 'quiz', ?, ?, ?, ?)
                """,
                    (
                        origin_ref,
                        question["question_id"],
                        question["question"],
                        question["question_type"],
                        json.dumps(question["options"], ensure_ascii=False),
                        question["correct_answer"],
                        question["explanation"],
                        question["difficulty"],
                        question["user_answer"],
                        "incorrect" if staged["target"] == "mistakes" else "ungraded",
                        now,
                        now,
                        staged["filename"],
                        "import:" + token,
                    ),
                )
                created += cursor.rowcount
                skipped += 1 - cursor.rowcount
                entry_id = conn.execute(
                    """SELECT id FROM notebook_entries
                    WHERE origin_type='external_import' AND origin_ref=?
                      AND question_id=? AND turn_id=''""",
                    (origin_ref, question["question_id"]),
                ).fetchone()[0]
                if staged["target"] == "mistakes":
                    conn.execute(
                        "INSERT OR IGNORE INTO practice_review_state(entry_id, first_wrong_at, due_at) VALUES(?, ?, ?)",
                        (entry_id, now, now + DAY),
                    )
                    conn.execute(
                        """UPDATE practice_review_state SET is_mistake=1, first_wrong_at=?,
                            due_at=?, interval_days=1, version=version+1
                            WHERE entry_id=? AND is_mistake=0""",
                        (now, now + DAY, entry_id),
                    )
                for tag in question["tags"]:
                    conn.execute(
                        "INSERT OR IGNORE INTO notebook_categories(name, created_at) VALUES(?, ?)",
                        (tag, now),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO notebook_entry_categories(entry_id, category_id) SELECT ?, id FROM notebook_categories WHERE name=?",
                        (entry_id, tag),
                    )
            result = {"created": created, "duplicates": skipped, "total": created + skipped}
            conn.execute(
                "UPDATE practice_imports SET result_json=?, payload_json='[]' WHERE token=?",
                (json.dumps(result), token),
            )
        return result
