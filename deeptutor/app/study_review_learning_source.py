"""Resolve one approved native Mastery objective or Practice question."""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from typing import Any
import unicodedata

from deeptutor.app.study_review_source import (
    MAX_STUDY_REVIEW_SOURCE_CHARS,
    StudySourceUnavailable,
)
from deeptutor.learning.storage import LearningStore
from deeptutor.multi_user.context import get_current_user_or_none
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.storage import PracticeStore
from deeptutor.services.responsibility.study_review_errors import StudyReviewMaintenanceError
from deeptutor.services.workspace.context import get_workspace_scope, workspace_context
from deeptutor.services.workspace.models import WorkspaceError

_MAX_SQLITE_ID = (1 << 63) - 1


def _text(value: Any) -> str:
    if value is None:
        return ""
    return unicodedata.normalize("NFC", value.replace("\r\n", "\n").replace("\r", "\n")).strip()


def _label(text: str) -> str:
    return " ".join(text.split())[:160]


def _reference_passages(row: dict) -> list[str]:
    question = _text(row["question"])
    if not question:
        return []
    options = json.loads(row["options_json"] or "{}")
    if not isinstance(options, dict):
        raise ValueError("Invalid reference options")
    choices = [
        f"{label}. {body}"
        for key, value in sorted(options.items())
        if (label := _text(key)) and (body := _text(value))
    ]
    passages = ["\n".join([f"Question: {question}", *choices])]
    if answer := _text(row["correct_answer"]):
        passages.append(f"Reference answer: {answer}")
    if explanation := _text(row["explanation"]):
        passages.append(f"Explanation: {explanation}")
    return passages


def _authorize_reference(row: dict, workspace_id: str) -> None:
    if row.get("session_workspace") not in (None, workspace_id):
        raise StudySourceUnavailable()
    if row["withdrawn"]:
        raise StudySourceUnavailable("withdrawn")


def _mastery_reference(
    workspace_id: str, path_id: str, item_id: str, evidence_id: str
) -> tuple[str, str, list[str]]:
    objective = LearningStore.read_study_review_objective(path_id, item_id, evidence_id)
    if (
        objective is None
        or objective["path_status"] != "active"
        or not objective["sources_available"]
        or (evidence_id and objective["evidence"] is None)
    ):
        raise StudySourceUnavailable("withdrawn")
    name = _text(objective["name"])
    if not name:
        raise StudySourceUnavailable()
    title = _text(objective["path_name"]) or _text(objective["first_module_name"]) or path_id
    passages = [f"Objective: {name}"]
    evidence = objective["evidence"]
    if evidence and evidence["question_id"]:
        store = PracticeStore(get_path_service().get_chat_history_db())
        row = store.read_study_review_question(
            None,
            evidence_id=evidence_id,
            linkage=(path_id, item_id, evidence["source"], evidence["question_id"]),
        )
        if row:
            _authorize_reference(row, workspace_id)
            pinned = _reference_passages(row["receipt"])
            if pinned != _reference_passages(row):
                raise StudySourceUnavailable("withdrawn")
            passages.extend(pinned)
    return title, name, passages


def _practice_reference(
    workspace_id: str, resource_id: str, item_id: str, *, store: PracticeStore
) -> tuple[str, str, list[str]]:
    if resource_id or len(item_id) > 19 or not item_id.isascii() or not item_id.isdecimal():
        raise StudySourceUnavailable()
    entry_id = int(item_id)
    if not 0 < entry_id <= _MAX_SQLITE_ID or str(entry_id) != item_id:
        raise StudySourceUnavailable()
    row = store.read_study_review_question(entry_id)
    if row is None:
        raise StudySourceUnavailable()
    _authorize_reference(row, workspace_id)
    title, label = _text(row["source_title"]), _text(row["question"])
    passages = _reference_passages(row)
    if not passages:
        raise StudySourceUnavailable()
    return title or label, label, passages


def _resolve(workspace_id: str, pin: dict) -> dict:
    scope = get_workspace_scope()
    user = get_current_user_or_none()
    if (
        scope is None
        or scope.archived
        or scope.workspace_id != workspace_id
        or user is None
        or scope.account_root != user.scope.root
    ):
        raise StudySourceUnavailable()
    kind, resource_id, item_id, evidence_id = (
        pin.get("kind"),
        pin.get("resource_id"),
        pin.get("item_id"),
        pin.get("evidence_id"),
    )
    if (
        kind not in ("mastery", "practice")
        or any(
            not isinstance(value, str) or len(value) > 256
            for value in (resource_id, item_id, evidence_id)
        )
        or not item_id
    ):
        raise StudySourceUnavailable()
    if kind == "mastery":
        title, label, passages = _mastery_reference(workspace_id, resource_id, item_id, evidence_id)
    else:
        store = PracticeStore(get_path_service().get_chat_history_db())
        title, label, passages = _practice_reference(
            workspace_id, resource_id, item_id, store=store
        )
    identity = [
        "learning-review-v1",
        user.id,
        workspace_id,
        kind,
        resource_id,
        item_id,
        evidence_id,
    ]
    return _reference_document(identity, title, label, passages)


def practice_review_copy_digest(
    owner_id: str, workspace_id: str, pin: dict, *, store: PracticeStore
) -> str:
    """Verify a pinned Practice reference in an operator-approved stopped copy."""
    if pin.get("kind") != "practice" or pin.get("resource_id") != "":
        raise StudySourceUnavailable()
    item_id, evidence_id = pin.get("item_id"), pin.get("evidence_id")
    if not isinstance(item_id, str) or evidence_id != "":
        raise StudySourceUnavailable()
    title, label, passages = _practice_reference(workspace_id, "", item_id, store=store)
    identity = ["learning-review-v1", owner_id, workspace_id, "practice", "", item_id, ""]
    return _reference_document(identity, title, label, passages)["digest"]


def current_practice_members(members):
    """Bind declared maintenance members to the current native account and workspace."""
    if not members:
        return {}
    user = get_current_user_or_none()
    verified = {}
    try:
        if user is None or not user.scope.root.is_dir():
            raise StudyReviewMaintenanceError("participant_unavailable")
        for pair, declared in members.items():
            if not isinstance(pair, tuple) or len(pair) != 2:
                raise StudyReviewMaintenanceError("participant_unavailable")
            owner, workspace = pair
            if owner != user.id or not isinstance(workspace, str):
                raise StudyReviewMaintenanceError("participant_unavailable")
            with workspace_context(workspace) as scope:
                if (
                    scope.workspace_id != workspace
                    or scope.account_root != user.scope.root.resolve()
                    or scope.archived
                ):
                    raise StudyReviewMaintenanceError("participant_unavailable")
                current = get_path_service().get_chat_history_db().absolute()
            if Path(declared).absolute() != current:
                raise StudyReviewMaintenanceError("participant_unavailable")
            verified[pair] = current
    except (LookupError, OSError, TypeError, ValueError, WorkspaceError):
        raise StudyReviewMaintenanceError("participant_unavailable") from None
    return verified


def activate_practice_review(directory, practice, *, clock=time.time, before_commit=None):
    from deeptutor.services.responsibility.owner import ResponsibilityOwner

    return ResponsibilityOwner._activate_scoped_review(
        directory,
        lambda: current_practice_members(practice),
        clock=clock,
        before_commit=before_commit,
    )


def _reference_document(identity, title, label, passages) -> dict:
    if sum(len(text) for text in passages) > MAX_STUDY_REVIEW_SOURCE_CHARS:
        raise StudySourceUnavailable()
    messages = [
        {"id": number, "role": "source", "text": text}
        for number, text in enumerate(passages, start=1)
    ]
    signature = json.dumps([identity, messages], ensure_ascii=False, separators=(",", ":")).encode()
    return {
        "source_title": _label(title),
        "source_label": _label(label),
        "digest": hashlib.sha256(signature).hexdigest(),
        "messages": messages,
    }


async def resolve_learning_review_source(workspace_id: str, pin: dict) -> dict:
    """Recheck a server-owned learning pin inside the caller's verified scope."""
    try:
        return await asyncio.to_thread(_resolve, workspace_id, pin)
    except StudySourceUnavailable:
        raise
    except (
        AttributeError,
        KeyError,
        OSError,
        TypeError,
        ValueError,
        sqlite3.Error,
        WorkspaceError,
    ):
        raise StudySourceUnavailable() from None
