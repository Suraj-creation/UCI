"""Keep a chapter's graded check in the active workspace's question bank."""

from __future__ import annotations

from contextlib import closing
from functools import lru_cache
import json
import sqlite3
import time

from deeptutor.multi_user.learning_access import allowed_reading_extensions, assert_learning_surface
from deeptutor.services.path_service import get_path_service


def register_institute_visibility(conn, notebook_path):
    """Resolve protected origins on reads, including a later material or grant withdrawal."""

    @lru_cache(maxsize=128)
    def visible(origin):
        from deeptutor.services.institute_sources import source_status

        try:
            _, sid, cid, check_id = origin.split(":")
            paths = get_path_service()
            if paths.get_chat_history_db().resolve() != notebook_path.resolve():
                return False
            assert_learning_surface("reading")
            extensions = allowed_reading_extensions()
            if extensions is not None and "quiz" not in extensions:
                return False
            path = paths.get_workspace_dir() / "institute" / "institute.sqlite3"
            with closing(
                sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
            ) as db:
                row = db.execute(
                    "SELECT s.payload,l.payload FROM subjects s JOIN sessions l ON l.subject=s.id "
                    "WHERE s.id=? AND l.chapter=?",
                    (sid, cid),
                ).fetchone()
            if row is None:
                return False
            materials = {s["id"]: s for s in json.loads(row[0])["materials"]}
            evidence = next(
                e for e in json.loads(row[1])["evidence"] if e.get("check_id") == check_id
            )
            return bool(evidence["citations"]) and all(
                (source := materials[c["source_id"]])["role"] == c["role"]
                and source["revision"] == c["revision"]
                and source_status(source) == "ready"
                for c in evidence["citations"]
            )
        except (PermissionError, OSError, sqlite3.Error, ValueError, KeyError, StopIteration):
            return False

    conn.create_function("institute_visible", 1, visible)


def save_answer(db, sid, cid, chapter_title, target_title, check, answer, correct):
    from deeptutor.services.session import get_sqlite_session_store

    notebook = get_sqlite_session_store()
    db.execute("ATTACH DATABASE ? AS practice_bank", (str(notebook.db_path),))
    options = dict(zip("ABCD", check["choices"]))
    key = next((k for k, value in options.items() if value == check["key"]), check["key"])
    selected = next(
        (k for k, value in options.items() if value.casefold() == answer.casefold()), answer
    )
    origin = f"institute:{sid}:{cid}:{check['id']}"
    now = time.time()
    db.execute(
        """INSERT INTO practice_bank.notebook_entries(
            origin_type,origin_ref,question_id,question,question_type,options_json,correct_answer,
            explanation,user_answer,source,material_id,material_title,section_id,section_title,
            assessment_type,result,is_correct,resolved,created_at,updated_at
        ) VALUES('document_analysis',?,?,?,?,?,?,?,?,'book',?,?,?,?, 'quiz',?,?,?,?,?)
        ON CONFLICT(origin_type,origin_ref,turn_id,question_id) DO NOTHING""",
        (
            origin,
            check["id"],
            check["prompt"],
            "single_choice" if options else "short_answer",
            json.dumps(options, ensure_ascii=False),
            key,
            check.get("solution", ""),
            selected,
            sid,
            chapter_title,
            check.get("block_id") or "",
            target_title,
            "correct" if correct else "incorrect",
            int(correct),
            int(correct),
            now,
            now,
        ),
    )
    return db.execute(
        "SELECT id FROM practice_bank.notebook_entries WHERE origin_type='document_analysis' "
        "AND origin_ref=? AND turn_id='' AND question_id=?",
        (origin, check["id"]),
    ).fetchone()[0]
