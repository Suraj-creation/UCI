"""Bounded pointers to places a learner explicitly kept in one workspace."""

from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import time

_RETENTION = 60 * 86400
_CAPACITY = 32


@dataclass(frozen=True, slots=True)
class ResumePlace:
    kind: str
    object_id: str
    revision: int
    message_id: int | None
    branch_id: int | None
    section: str | None
    view: str | None
    kept_at: float


class ResumePlaces:
    def __init__(self, path: Path) -> None:
        self.path = path

    def recent(self, *, now: float | None = None) -> list[ResumePlace]:
        if not self.path.is_file():
            return []
        cutoff = (time.time() if now is None else now) - _RETENTION
        with closing(sqlite3.connect(self.path)) as connection:
            if not connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'resume_places'",
            ).fetchone():
                return []
            rows = connection.execute(
                """SELECT kind, object_id, revision, message_id, branch_id, section, view, kept_at
                   FROM resume_places WHERE kept_at >= ? ORDER BY kept_at DESC, rowid DESC LIMIT ?""",
                (cutoff, _CAPACITY),
            ).fetchall()
        return [ResumePlace(*row) for row in rows]

    def keep(
        self,
        kind: str,
        object_id: str,
        *,
        revision: int = 0,
        message_id: int | None = None,
        branch_id: int | None = None,
        section: str | None = None,
        view: str | None = None,
        now: float | None = None,
    ) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            kept_at = time.time() if now is None else now
            connection.execute(
                """CREATE TABLE IF NOT EXISTS resume_places (
                    kind TEXT NOT NULL, object_id TEXT NOT NULL, revision INTEGER NOT NULL,
                    message_id INTEGER, branch_id INTEGER, section TEXT, view TEXT,
                    kept_at REAL NOT NULL, PRIMARY KEY (kind, object_id, revision)
                )""",
            )
            connection.execute(
                """INSERT OR REPLACE INTO resume_places VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (kind, object_id, revision, message_id, branch_id, section, view, kept_at),
            )
            connection.execute(
                """DELETE FROM resume_places WHERE kept_at < ? OR rowid IN (
                    SELECT rowid FROM resume_places ORDER BY kept_at DESC, rowid DESC LIMIT -1 OFFSET ?
                )""",
                (kept_at - _RETENTION, _CAPACITY),
            )
