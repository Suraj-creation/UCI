"""Workspace-local Institute hierarchy, source editions, and chapter checkpoints."""

from __future__ import annotations

from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from deeptutor.multi_user.learning_access import (
    allowed_reading_extensions,
    assert_learning_material,
)
from deeptutor.services.institute_coverage import coverage_rows
from deeptutor.services.institute_history import (
    clear_unavailable_topics,
    hide_unavailable_records,
    unavailable_sources,
)
from deeptutor.services.institute_progression import next_position
from deeptutor.services.institute_sources import (
    InstituteError,
    fingerprint,
    index_source,
    outline_for,
    prerequisite_hints,
    refresh_outline,
    set_topic_locations,
    source_status,
)
from deeptutor.services.path_service import get_path_service
from deeptutor.services.session import selection_actions


def ident():
    return uuid4().hex


def named(rows, title):
    return next((row for row in rows if row["title"].casefold() == title.casefold()), None)


def by_id(rows, key):
    result = next((row for row in rows if row["id"] == key), None)
    if result is None:
        raise InstituteError("The requested Institute record could not be found.", 404)
    return result


def public_material(source):
    return {
        **{k: v for k, v in source.items() if k != "outline"},
        "status": source_status(source),
    }


def public_subject(subject):
    clear_unavailable_topics(subject, unavailable_sources(subject))
    return {
        **subject,
        "materials": [
            public_material(source)
            for source in subject["materials"]
            if source["role"] != "detached"
        ],
    }


def public_session(session):
    result = {k: v for k, v in session.items() if k not in {"receipts", "part_plans"}}
    result["blocks"] = [
        {k: v for k, v in block.items() if k != "part_plan_id"} for block in session["blocks"]
    ]
    if result["pending_check"]:
        result["pending_check"] = {
            k: v for k, v in result["pending_check"].items() if k not in {"key", "solution"}
        }
    return result


class InstituteStore:
    def __init__(self, root: Path | None = None):
        base = root if root is not None else get_path_service().get_workspace_dir() / "institute"
        base.mkdir(parents=True, exist_ok=True)
        self.path = base / "institute.sqlite3"
        with closing(sqlite3.connect(self.path, timeout=15)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS institutions(id TEXT PRIMARY KEY, name TEXT, kind TEXT,
                    UNIQUE(name COLLATE NOCASE,kind));
                CREATE TABLE IF NOT EXISTS cohorts(id TEXT PRIMARY KEY, institution TEXT, name TEXT,
                    curriculum TEXT, programme TEXT, active INTEGER,
                    UNIQUE(institution,name COLLATE NOCASE,curriculum,programme));
                CREATE UNIQUE INDEX IF NOT EXISTS active_cohort ON cohorts(active) WHERE active=1;
                CREATE TABLE IF NOT EXISTS subjects(id TEXT PRIMARY KEY, cohort TEXT, name TEXT,
                    payload TEXT, UNIQUE(cohort,name COLLATE NOCASE));
                CREATE TABLE IF NOT EXISTS sessions(chapter TEXT PRIMARY KEY, subject TEXT, payload TEXT);
                CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5(
                    source_id UNINDEXED, locator UNINDEXED, start UNINDEXED, text);
            """)

    @contextmanager
    def connect(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            with db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db

    def index(self):
        with self.connect() as db:
            institutions = [dict(r, cohorts=[]) for r in db.execute("SELECT * FROM institutions")]
            active = None
            for institution in institutions:
                for row in db.execute(
                    "SELECT * FROM cohorts WHERE institution=?", (institution["id"],)
                ):
                    cohort = dict(row, subjects=[])
                    if row["active"]:
                        active = row["id"]
                    for subject_row in db.execute(
                        "SELECT payload FROM subjects WHERE cohort=?", (row["id"],)
                    ):
                        subject = json.loads(subject_row[0])
                        try:
                            cohort["subjects"].append(public_subject(subject))
                        except PermissionError:
                            continue
                    institution["cohorts"].append(cohort)
            return {"institutions": institutions, "active_cohort_id": active}

    def setup(self, data):
        with self.connect(write=True) as db:
            values = (data["name"], data["kind"])
            db.execute("INSERT OR IGNORE INTO institutions VALUES(?,?,?)", (ident(), *values))
            iid = db.execute(
                "SELECT id FROM institutions WHERE name=? COLLATE NOCASE AND kind=?",
                values,
            ).fetchone()[0]
            fields = (iid, data["cohort"], data["curriculum"], data["programme"])
            db.execute("INSERT OR IGNORE INTO cohorts VALUES(?,?,?,?,?,0)", (ident(), *fields))
            cid = db.execute(
                "SELECT id FROM cohorts WHERE institution=? AND name=? COLLATE NOCASE "
                "AND curriculum=? AND programme=?",
                fields,
            ).fetchone()[0]
            self._activate(db, cid)
            for name in data["subjects"]:
                self._add(db, cid, name, "")
        return self.index()

    @staticmethod
    def _activate(db, cid):
        if not db.execute("SELECT 1 FROM cohorts WHERE id=?", (cid,)).fetchone():
            raise InstituteError("Cohort not found.", 404)
        db.execute("UPDATE cohorts SET active=0 WHERE active=1")
        db.execute("UPDATE cohorts SET active=1 WHERE id=?", (cid,))

    def activate(self, cid):
        with self.connect(write=True) as db:
            self._activate(db, cid)
        return self.index()

    @staticmethod
    def _add(db, cid, name, goal):
        if not db.execute("SELECT 1 FROM cohorts WHERE id=?", (cid,)).fetchone():
            raise InstituteError("Cohort not found.", 404)
        subject = {
            "id": ident(),
            "name": name,
            "goal": goal,
            "cohort_id": cid,
            "materials": [],
            "chapters": [],
            "last_chapter_id": None,
        }
        db.execute(
            "INSERT OR IGNORE INTO subjects VALUES(?,?,?,?)",
            (subject["id"], cid, name, json.dumps(subject)),
        )
        return json.loads(
            db.execute(
                "SELECT payload FROM subjects WHERE cohort=? AND name=? COLLATE NOCASE",
                (cid, name),
            ).fetchone()[0]
        )

    def add_subject(self, cid, data):
        with self.connect(write=True) as db:
            return {"subject": public_subject(self._add(db, cid, data["name"], data["goal"]))}

    @staticmethod
    def subject(db, sid):
        row = db.execute("SELECT payload FROM subjects WHERE id=?", (sid,)).fetchone()
        if not row:
            raise InstituteError("Subject not found.", 404)
        subject = json.loads(row[0])
        for src in subject["materials"]:
            assert_learning_material(src["material_id"] or src["id"])
        clear_unavailable_topics(subject, unavailable_sources(subject))
        return subject

    @staticmethod
    def save_subject(db, subject):
        db.execute(
            "UPDATE subjects SET payload=? WHERE id=?",
            (json.dumps(subject), subject["id"]),
        )

    def get(self, sid):
        with self.connect() as db:
            return {"subject": public_subject(self.subject(db, sid))}

    def attach(self, sid, data):
        with self.connect(write=True) as db:
            subject = self.subject(db, sid)
            mid = data.get("material_id", "")
            if mid:
                assert_learning_material(mid)
            else:
                assert_learning_material("", upload=True)
            role = data["role"]
            skey = fingerprint(
                json.dumps([sid, role, data["title"], data["edition"], mid, data["text"]])
            )
            assert_learning_material(mid or skey)
            source = next((s for s in subject["materials"] if s["id"] == skey), None)
            if (
                source
                and source.get("indexed")
                and source_status(source) == "ready"
                and source["role"] == role
            ):
                return {"subject": public_subject(subject)}
            if source is None:
                source = {"id": skey, "indexed": False, "revision": 0}
                subject["materials"].append(source)
            source.update(
                {key: data[key] for key in ("role", "title", "edition", "url", "material_id")}
            )
            db.execute("DELETE FROM passages WHERE source_id=?", (skey,))
            index_source(db, source, data["text"])
            if role == "core":
                for prior in subject["materials"]:
                    if prior["id"] != skey and prior["role"] == "core":
                        prior["role"] = "previous_core"
            self.save_subject(db, subject)
            return {"subject": public_subject(subject)}

    def detach(self, sid, source_id):
        with self.connect(write=True) as db:
            subject = self.subject(db, sid)
            source = by_id(subject["materials"], source_id)
            if source["role"] == "core":
                raise InstituteError(
                    "Attach a replacement core book before removing this edition.", 409
                )
            source["role"] = "detached"
            self.save_subject(db, subject)
            return {"subject": public_subject(subject)}

    def ready_sources(self, db, subject):
        for source in subject["materials"]:
            if (
                source["role"] in {"core", "reference", "syllabus"}
                and source["material_id"]
                and not source["indexed"]
                and source_status(source) == "ready"
            ):
                index_source(db, source, "")
                self.save_subject(db, subject)

    def coverage(self, sid):
        with self.connect(write=True) as db:
            subject = self.subject(db, sid)
            self.ready_sources(db, subject)
            return coverage_rows(db, subject)

    def outline(self, sid):
        with self.connect(write=True) as db:
            subject = self.subject(db, sid)
            core = next((s for s in subject["materials"] if s["role"] == "core"), None)
            if not core:
                raise InstituteError("Attach a core book first.", 409)
            self.ready_sources(db, subject)
            if source_status(core) != "ready":
                raise InstituteError("The core book needs readable text or edition review.", 409)
            if refresh_outline(db, core):
                index = subject["materials"].index(core)
                db.execute(
                    "UPDATE subjects SET payload=json_set(payload, ?, json(?)) WHERE id=?",
                    (f"$.materials[{index}].outline", json.dumps(core["outline"]), sid),
                )
            rows = outline_for(core)
            prerequisite_hints(db, rows, core, subject["materials"])
            for row in rows:
                old = named(subject["chapters"], row["title"])
                if not old or (old.get("core_id"), old.get("source_revision")) != (
                    core["id"],
                    core["revision"],
                ):
                    continue
                row["id"] = old["id"]
                for label in row["topics"]:
                    prior = named(old["topics"], label)
                    if prior and prior["prerequisites"]:
                        mapping = row["topic_prerequisites"]
                        mapping[label] = list(
                            dict.fromkeys(
                                [
                                    *(p["title"] for p in prior["prerequisites"]),
                                    *mapping.get(label, row["prerequisites"]),
                                ]
                            )
                        )[:50]
            return {
                "chapters": rows,
                "source_revision": f"{core['id']}:{core['revision']}",
            }

    def chapters(self, sid, rows, source_revision=None):
        with self.connect(write=True) as db:
            subject = self.subject(db, sid)
            core = next((s for s in subject["materials"] if s["role"] == "core"), {})
            if (
                source_revision is not None
                and str(source_revision) != f"{core.get('id')}:{core.get('revision')}"
            ) or (core and source_status(core) == "stale"):
                raise InstituteError("The core edition changed. Review the current outline.", 409)
            ordered = []
            for number, row in enumerate(rows, 1):
                title = row["title"]
                old = (
                    by_id(subject["chapters"], row["id"])
                    if row.get("id")
                    else named(subject["chapters"], title)
                )
                chapter = old or {"id": ident(), "topics": []}
                if any(
                    c["id"] == chapter["id"] or c["title"].casefold() == title.casefold()
                    for c in ordered
                ):
                    raise InstituteError("Each chapter in this outline needs a distinct title.")
                topics = []
                for label in dict.fromkeys(row["topics"] or [title]):
                    topic = named(chapter["topics"], label) or {
                        "id": ident(),
                        "title": label,
                        "status": "upcoming",
                        "prerequisites": [],
                    }
                    per_topic = row.get("topic_prerequisites", {})
                    if label in per_topic:
                        keep = {value.casefold() for value in per_topic[label]}
                        topic["prerequisites"] = [
                            p for p in topic["prerequisites"] if p["title"].casefold() in keep
                        ]
                    for pre in per_topic.get(label, row["prerequisites"]):
                        if not named(topic["prerequisites"], pre):
                            topic["prerequisites"].append(
                                {"id": ident(), "title": pre, "status": "untested"}
                            )
                    topics.append(topic)
                saved = db.execute(
                    "SELECT payload FROM sessions WHERE chapter=? AND subject=?",
                    (chapter["id"], sid),
                ).fetchone()
                session = json.loads(saved[0]) if saved else {}
                referenced = {
                    item.get("topic_id")
                    for field in ("blocks", "notes", "questions", "evidence")
                    for item in session.get(field, [])
                }
                if session.get("pending_check"):
                    referenced.add(session["pending_check"]["topic_id"])
                for prior in chapter["topics"]:
                    if prior not in topics and (
                        prior["status"] != "upcoming"
                        or prior["id"] in referenced
                        or any(p["status"] != "untested" for p in prior["prerequisites"])
                    ):
                        topics.append(prior)
                edition_changed = old and (
                    old.get("core_id"),
                    old.get("source_revision"),
                ) != (
                    core.get("id"),
                    core.get("revision"),
                )
                if edition_changed:
                    for topic in topics:
                        topic["covered"] = False
                        if topic["status"] == "covered":
                            topic["status"] = "upcoming"
                chapter.update(
                    title=title,
                    topics=topics,
                    anchor=row["anchor"] or str(number),
                    core_id=core.get("id"),
                    source_revision=core.get("revision"),
                )
                if saved:
                    completed = all(t.get("covered", False) for t in topics)
                    check = session["pending_check"]
                    invalid_check = False
                    if check:
                        objective = next(
                            (topic for topic in topics if topic["id"] == check["topic_id"]),
                            None,
                        )
                        invalid_check = objective is None or (
                            check.get("prerequisite_id") is not None
                            and all(
                                p["id"] != check["prerequisite_id"]
                                for p in objective["prerequisites"]
                            )
                        )
                    if session["completed"] != completed or edition_changed or invalid_check:
                        session["completed"] = completed
                        session["revision"] += 1
                        if edition_changed or invalid_check:
                            session["pending_check"] = None
                        self.save_session(db, sid, session)
                ordered.append(chapter)
            ordered.extend(c for c in subject["chapters"] if c not in ordered)
            set_topic_locations(db, core, ordered)
            subject["chapters"] = ordered
            self.save_subject(db, subject)
            return {"subject": public_subject(subject)}

    @staticmethod
    def session(db, sid, cid):
        row = db.execute(
            "SELECT payload FROM sessions WHERE subject=? AND chapter=?", (sid, cid)
        ).fetchone()
        if row:
            return json.loads(row[0])
        return {
            "id": ident(),
            "chapter_id": cid,
            "revision": 0,
            "mode": "chat",
            "block_index": 0,
            "completed": False,
            "blocks": [],
            "notes": [],
            "questions": [],
            "evidence": [],
            "pending_check": None,
            "receipts": {},
        }

    @staticmethod
    def save_session(db, sid, session):
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?) ON CONFLICT(chapter) DO UPDATE SET payload=excluded.payload",
            (session["chapter_id"], sid, json.dumps(session)),
        )

    def open(self, sid, cid):
        with self.connect(write=True) as db:
            subject = self.subject(db, sid)
            by_id(subject["chapters"], cid)
            session = self.session(db, sid, cid)
            self.ready_sources(db, subject)
            if subject["last_chapter_id"] != cid:
                subject["open_generation"] = ident()
            subject["last_chapter_id"] = cid
            self.save_subject(db, subject)
            self.save_session(db, sid, session)
            return self.result(subject, session)

    @staticmethod
    def result(subject, session):
        hide_unavailable_records(subject, session, unavailable_sources(subject))
        chapter = by_id(subject["chapters"], session["chapter_id"])
        allowed = allowed_reading_extensions()
        guided = allowed is None or "guided_learning" in allowed
        return {
            "subject": public_subject(subject),
            "session": public_session(session),
            "guided_learning": guided,
            "can_continue": guided
            and not session["pending_check"]
            and next_position(chapter, session) is not None,
            "selection_actions": selection_actions.available_selection_actions() if guided else [],
        }
