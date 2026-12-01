"""The closed-fixture class roster and worksheet publication authority."""

from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from uuid import uuid4


class ClassroomDenied(RuntimeError):
    pass


class ClassroomConflict(RuntimeError):
    pass


class ClassroomUnavailable(RuntimeError):
    """The classroom store could not complete the operation."""


def worksheet_approval_identity(payload):
    try:
        value = json.loads(payload)
    except (TypeError, RecursionError):
        raise ValueError("Invalid worksheet approval") from None
    if not isinstance(value, dict) or value.get("format") != "aven-classroom-worksheet-v1":
        raise ValueError("Invalid worksheet approval")
    review_id, worksheet = value.get("review_id"), value.get("worksheet")
    if not isinstance(review_id, str) or not review_id or not isinstance(worksheet, dict):
        raise ValueError("Invalid worksheet approval")
    revision = worksheet.get("revision")
    if type(revision) is not int or revision < 1:
        raise ValueError("Invalid worksheet revision")
    return review_id, revision


def _now():
    return datetime.now(UTC)


def _stamp(value):
    return datetime.fromisoformat(value)


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _text(value, limit, *, multiline=False):
    if (
        not value
        or not value.strip()
        or len(value) > limit
        or any(not char.isprintable() and not (multiline and char in "\n\t") for char in value)
    ):
        raise ValueError("Invalid worksheet text")
    return value


@dataclass(frozen=True)
class Scope:
    account: str
    workspace: str
    course: str
    role: str


@dataclass(frozen=True)
class Member:
    account: str
    workspace: str
    course: str
    name: str
    consent_until: str


@dataclass(frozen=True)
class Worksheet:
    id: str
    revision: int
    title: str
    body: str
    digest: str


@dataclass(frozen=True)
class ReviewedWorksheet:
    id: str
    class_id: str
    class_name: str
    roster_revision: int
    recipients: tuple[str, ...]
    audience_digest: str
    worksheet: Worksheet
    expires_at: str | None = None
    parent_id: str | None = None
    intent_id: str | None = None

    def payload(self):
        return _json(
            {
                "format": "aven-classroom-worksheet-v1",
                "review_id": self.id,
                "class_id": self.class_id,
                "class_name": self.class_name,
                "roster_revision": self.roster_revision,
                "recipients": self.recipients,
                "audience_digest": self.audience_digest,
                "worksheet": asdict(self.worksheet),
            }
        )


@dataclass(frozen=True)
class ClassroomView:
    role: str
    class_name: str
    draft: Worksheet | None = None
    reviewed: ReviewedWorksheet | None = None
    shared: Worksheet | None = None
    review_expired: bool = False


_SCHEMA = """
CREATE TABLE IF NOT EXISTS classes(
    id TEXT PRIMARY KEY, name TEXT NOT NULL, teacher_account TEXT NOT NULL,
    teacher_workspace TEXT NOT NULL, teacher_course TEXT NOT NULL,
    roster_revision INTEGER NOT NULL, assignment_revision INTEGER NOT NULL,
    UNIQUE(teacher_account, teacher_workspace, teacher_course)
);
CREATE TABLE IF NOT EXISTS members(
    class_id TEXT NOT NULL REFERENCES classes(id), account TEXT NOT NULL,
    workspace TEXT NOT NULL, course TEXT NOT NULL, name TEXT NOT NULL,
    consent_until TEXT NOT NULL, PRIMARY KEY(class_id, account),
    UNIQUE(class_id, name)
);
CREATE TABLE IF NOT EXISTS worksheets(
    class_id TEXT NOT NULL REFERENCES classes(id), assignment_revision INTEGER NOT NULL,
    id TEXT NOT NULL, revision INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
    digest TEXT NOT NULL, PRIMARY KEY(class_id, assignment_revision, revision)
);
CREATE TABLE IF NOT EXISTS reviews(
    id TEXT PRIMARY KEY, class_id TEXT NOT NULL REFERENCES classes(id),
    revision INTEGER NOT NULL, roster_revision INTEGER NOT NULL, payload TEXT NOT NULL,
    expires_at TEXT, parent_id TEXT, intent_id TEXT,
    UNIQUE(class_id, revision, roster_revision)
);
CREATE TABLE IF NOT EXISTS shares(
    operation_id TEXT PRIMARY KEY, review_id TEXT UNIQUE NOT NULL REFERENCES reviews(id),
    fact TEXT NOT NULL
);
"""


class ClassroomStore:
    def __init__(self, directory, *, course_current=None):
        self.directory = Path(directory)
        self.path = self.directory / "synthetic-classroom.sqlite3"
        self._course_current = course_current

    def _require_active_course(self, classroom):
        if self._course_current is not None and not self._course_current(
            classroom["teacher_account"],
            classroom["teacher_workspace"],
            classroom["teacher_course"],
        ):
            raise ClassroomDenied()

    @staticmethod
    def _plain(path):
        stat = path.lstat()
        return not path.is_symlink() and not (os.name == "nt" and stat.st_file_attributes & 0x400)

    def connect(self):
        # An unopened, unprovisioned or redirected fixture is always closed.
        try:
            if (
                not self.path.is_file()
                or not all(self._plain(p) for p in (self.path, *self.path.parents))
                or self.path.stat().st_nlink != 1
            ):
                raise ClassroomDenied()
        except OSError:
            raise ClassroomDenied() from None
        db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=0.1)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @contextmanager
    def _transaction(self, *, write=False):
        try:
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
        except sqlite3.Error as exc:
            raise ClassroomUnavailable() from exc

    def set_synthetic_roster(self, class_id, name, teacher, members):
        """Operator fixture only. Live institution account mapping has no writer."""
        _text(name, 100)
        members = tuple(members)
        if teacher.role != "teacher" or not 1 <= len(members) <= 30:
            raise ValueError("Invalid synthetic roster")
        for member in members:
            _text(member.name, 100)
            if _stamp(member.consent_until).tzinfo is None:
                raise ValueError("Consent expiry requires timezone")
        self.directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        if not self.path.exists():
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.close(fd)
            except FileExistsError:
                pass
        with closing(self.connect()) as db:
            db.executescript(_SCHEMA)
        with self._transaction(write=True) as db:
            db.execute(
                """INSERT INTO classes VALUES(?,?,?,?,?,1,1)
                   ON CONFLICT(id) DO UPDATE SET name=excluded.name,
                       teacher_account=excluded.teacher_account,
                       teacher_workspace=excluded.teacher_workspace,
                       teacher_course=excluded.teacher_course,
                       roster_revision=classes.roster_revision+1,
                       assignment_revision=classes.assignment_revision + CASE WHEN
                           (classes.teacher_account,classes.teacher_workspace,classes.teacher_course)
                           != (excluded.teacher_account,excluded.teacher_workspace,excluded.teacher_course)
                           THEN 1 ELSE 0 END""",
                (class_id, name, teacher.account, teacher.workspace, teacher.course),
            )
            db.execute("DELETE FROM members WHERE class_id=?", (class_id,))
            db.executemany(
                "INSERT INTO members VALUES(?,?,?,?,?,?)",
                (
                    (class_id, m.account, m.workspace, m.course, m.name, m.consent_until)
                    for m in members
                ),
            )

    @staticmethod
    def _class(db, scope, *, class_id=None):
        values = (scope.account, scope.workspace, scope.course)
        if scope.role == "teacher":
            rows = db.execute(
                """SELECT * FROM classes WHERE
                   (teacher_account, teacher_workspace, teacher_course)=(?,?,?)""",
                values,
            ).fetchall()
        elif scope.role == "student":
            stamp = _now()
            rows = [
                row
                for row in db.execute(
                    """SELECT c.*, m.consent_until FROM classes c JOIN members m ON c.id=m.class_id
                       WHERE (m.account, m.workspace, m.course)=(?,?,?)""",
                    values,
                )
                if _stamp(row["consent_until"]) > stamp
            ]
        else:
            raise ClassroomDenied()
        if class_id is not None:
            rows = [row for row in rows if row["id"] == class_id]
        if len(rows) != 1:
            raise ClassroomDenied()
        return rows[0]

    def _teacher(self, db, scope):
        if scope.role != "teacher":
            raise ClassroomDenied()
        classroom = self._class(db, scope)
        self._require_active_course(classroom)
        return classroom

    @staticmethod
    def _worksheet(db, classroom, revision=None):
        query = "SELECT * FROM worksheets WHERE (class_id, assignment_revision)=(?,?)"
        args = (classroom["id"], classroom["assignment_revision"])
        if revision is None:
            query += " ORDER BY revision DESC LIMIT 1"
        else:
            query += " AND revision=?"
            args += (revision,)
        row = db.execute(query, args).fetchone()
        if row is None:
            return None
        draft = Worksheet(row["id"], row["revision"], row["title"], row["body"], row["digest"])
        if draft.digest != _digest((draft.id, draft.revision, draft.title, draft.body)):
            raise ClassroomDenied()
        return draft

    @staticmethod
    def _review(db, classroom, worksheet, review_id):
        members = db.execute(
            """SELECT account,workspace,course,name,consent_until FROM members
               WHERE class_id=? ORDER BY name,account""",
            (classroom["id"],),
        ).fetchall()
        stamp = _now()
        if not members or any(_stamp(m["consent_until"]) <= stamp for m in members):
            raise ClassroomDenied()
        return ReviewedWorksheet(
            review_id,
            classroom["id"],
            classroom["name"],
            classroom["roster_revision"],
            tuple(m["name"] for m in members),
            _digest([tuple(m) for m in members]),
            worksheet,
        )

    @staticmethod
    def _review_row(row, review):
        return ReviewedWorksheet(
            review.id,
            review.class_id,
            review.class_name,
            review.roster_revision,
            review.recipients,
            review.audience_digest,
            review.worksheet,
            row["expires_at"],
            row["parent_id"],
            row["intent_id"],
        )

    @staticmethod
    def _expired_without_share(db, row):
        return (
            row["expires_at"] is not None
            and _stamp(row["expires_at"]) <= _now()
            and db.execute("SELECT 1 FROM shares WHERE review_id=?", (row["id"],)).fetchone()
            is None
        )

    def view(self, scope, *, class_id=None):
        with self._transaction() as db:
            classroom = self._class(db, scope, class_id=class_id)
            self._require_active_course(classroom)
            class_id = classroom["id"]
            if scope.role == "teacher":
                worksheet = self._worksheet(db, classroom)
                reviewed = None
                expired = False
                if worksheet is not None:
                    row = db.execute(
                        """SELECT * FROM reviews WHERE class_id=? AND revision=?
                           AND roster_revision=?""",
                        (class_id, worksheet.revision, classroom["roster_revision"]),
                    ).fetchone()
                    if row is not None:
                        try:
                            exact = self._review(db, classroom, worksheet, row["id"])
                        except ClassroomDenied:
                            pass
                        else:
                            if exact.payload() == row["payload"]:
                                expired = self._expired_without_share(db, row)
                                if not expired:
                                    reviewed = self._review_row(row, exact)
                return ClassroomView(
                    "teacher", classroom["name"], worksheet, reviewed, review_expired=expired
                )
            row = db.execute(
                """SELECT r.* FROM reviews r JOIN shares s ON s.review_id=r.id
                   WHERE r.class_id=? AND r.roster_revision=? ORDER BY r.revision DESC LIMIT 1""",
                (class_id, classroom["roster_revision"]),
            ).fetchone()
            shared = None
            if row is not None:
                worksheet = self._worksheet(db, classroom, row["revision"])
                if worksheet is not None:
                    exact = self._review(db, classroom, worksheet, row["id"])
                    if exact.payload() == row["payload"]:
                        shared = worksheet
            return ClassroomView("student", classroom["name"], shared=shared)

    def save(self, scope, expected_revision, title, body):
        title = _text(title.strip(), 160)
        body = _text(body.replace("\r\n", "\n"), 2400, multiline=True)
        with self._transaction(write=True) as db:
            classroom = self._teacher(db, scope)
            current = self._worksheet(db, classroom)
            if expected_revision != (current.revision if current else 0):
                raise ClassroomConflict()
            draft_id = current.id if current else str(uuid4())
            revision = expected_revision + 1
            digest = _digest((draft_id, revision, title, body))
            db.execute(
                "INSERT INTO worksheets VALUES(?,?,?,?,?,?,?)",
                (
                    classroom["id"],
                    classroom["assignment_revision"],
                    draft_id,
                    revision,
                    title,
                    body,
                    digest,
                ),
            )

    def review(self, scope, revision, digest):
        with self._transaction(write=True) as db:
            classroom = self._teacher(db, scope)
            draft = self._worksheet(db, classroom)
            if draft is None or (draft.revision, draft.digest) != (revision, digest):
                raise ClassroomConflict()
            row = db.execute(
                """SELECT * FROM reviews WHERE class_id=? AND revision=? AND roster_revision=?""",
                (classroom["id"], draft.revision, classroom["roster_revision"]),
            ).fetchone()
            review = self._review(db, classroom, draft, row["id"] if row else str(uuid4()))
            if row:
                if row["payload"] != review.payload():
                    raise ClassroomConflict()
                if not self._expired_without_share(db, row):
                    return self._review_row(row, review)
                # This transaction competes with receiver apply. A committed receipt
                # keeps the old ID. Otherwise the old canonical intent loses its permit.
                renewed = self._review(db, classroom, draft, str(uuid4()))
                db.execute(
                    """UPDATE reviews SET id=?,payload=?,expires_at=NULL,parent_id=NULL,intent_id=NULL
                       WHERE id=?""",
                    (renewed.id, renewed.payload(), row["id"]),
                )
                return renewed
            db.execute(
                "INSERT INTO reviews VALUES(?,?,?,?,?,NULL,NULL,NULL)",
                (
                    review.id,
                    review.class_id,
                    draft.revision,
                    review.roster_revision,
                    review.payload(),
                ),
            )
            return review

    def _current_review(self, db, classroom, review_id):
        row = db.execute(
            "SELECT * FROM reviews WHERE id=? AND class_id=?", (review_id, classroom["id"])
        ).fetchone()
        draft = self._worksheet(db, classroom)
        if row is None or draft is None:
            raise ClassroomConflict()
        review = self._review(db, classroom, draft, review_id)
        if row["payload"] != review.payload():
            raise ClassroomConflict()
        return self._review_row(row, review)

    def stage(self, scope, review_id, *, limit=None):
        with self._transaction(write=True) as db:
            classroom = self._teacher(db, scope)
            review = self._current_review(db, classroom, review_id)
            now = _now()
            if review.expires_at is None:
                expiry = (
                    min((now + timedelta(minutes=20), limit))
                    if limit
                    else now + timedelta(minutes=20)
                )
                if expiry <= now:
                    raise ClassroomConflict()
                db.execute(
                    "UPDATE reviews SET expires_at=? WHERE id=?", (expiry.isoformat(), review_id)
                )
                return self._current_review(db, classroom, review_id)
            if _stamp(review.expires_at) <= now:
                raise ClassroomConflict()
            return review

    def link_parent(self, review_id, parent_id):
        self._link(review_id, parent_id, None)

    def link_intent(self, review_id, parent_id, intent_id):
        self._link(review_id, parent_id, intent_id)

    def _link(self, review_id, parent_id, intent_id):
        with self._transaction(write=True) as db:
            result = db.execute(
                """UPDATE reviews SET parent_id=?,intent_id=coalesce(intent_id,?)
                   WHERE id=? AND expires_at IS NOT NULL AND (parent_id IS NULL OR parent_id=?)
                   AND (intent_id IS NULL OR intent_id=? OR ? IS NULL)""",
                (parent_id, intent_id, review_id, parent_id, intent_id, intent_id),
            )
            if result.rowcount != 1:
                raise ClassroomConflict()

    @staticmethod
    def _provider_class(db, class_id, account, workspace):
        return db.execute(
            """SELECT * FROM classes WHERE (id,teacher_account,teacher_workspace)=(?,?,?)""",
            (class_id, account, workspace),
        ).fetchone()

    def _exact(self, db, class_id, account, workspace, parent, intent, payload):
        classroom = self._provider_class(db, class_id, account, workspace)
        if classroom is None:
            return None
        self._require_active_course(classroom)
        review_id, _ = worksheet_approval_identity(payload)
        review = self._current_review(db, classroom, review_id)
        if (
            review.payload() != payload
            or review.parent_id != parent
            or review.intent_id != intent
            or review.expires_at is None
        ):
            return None
        return review, classroom

    def current(self, class_id, account, workspace, parent, intent, payload):
        with self._transaction() as db:
            try:
                exact = self._exact(db, class_id, account, workspace, parent, intent, payload)
                return exact[0] if exact else None
            except (ClassroomConflict, ClassroomDenied, ValueError, KeyError):
                return None

    def apply(self, class_id, account, workspace, parent, intent, payload, operation, permit, fact):
        with self._transaction(write=True) as db:
            try:
                exact = self._exact(db, class_id, account, workspace, parent, intent, payload)
                if exact is None:
                    return None
                review, classroom = exact
                if _stamp(review.expires_at) <= _now() or not permit():
                    return None
                self._require_active_course(classroom)
            except (ClassroomConflict, ClassroomDenied, ValueError, KeyError):
                return None
            existing = db.execute(
                "SELECT operation_id, fact FROM shares WHERE review_id=?", (review.id,)
            ).fetchone()
            if existing is not None:
                return existing["fact"] if existing["operation_id"] == operation else None
            receipt = fact()
            db.execute("INSERT INTO shares VALUES(?,?,?)", (operation, review.id, receipt))
            return receipt

    def lookup(self, class_id, account, workspace, parent, intent, payload, operation):
        with self._transaction() as db:
            if self._provider_class(db, class_id, account, workspace) is None:
                return None
            found = db.execute(
                """SELECT s.fact FROM shares s JOIN reviews r ON r.id=s.review_id
                   WHERE (s.operation_id,r.class_id,r.parent_id,r.payload)=(?,?,?,?)
                   AND (? IS NULL OR r.intent_id=?)""",
                (operation, class_id, parent, payload, intent, intent),
            ).fetchone()
            return found["fact"] if found is not None else None
