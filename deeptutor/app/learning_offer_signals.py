"""Read the existing Mastery and Practice schedules in an authorized workspace."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import sqlite3
from typing import Literal

from deeptutor.learning.policy import path_display_name
from deeptutor.learning.scheduler import SpacedRepetitionScheduler, review_sort_key
from deeptutor.learning.storage import LearningStore
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.storage import PracticeStore
from deeptutor.services.workspace.models import WorkspaceError

SignalKind = Literal["mastery", "practice"]
_SIGNAL_LIMIT = 64


class OfferSourceUnavailable(RuntimeError):
    """The scoped native source could not be checked."""


@dataclass(frozen=True)
class OfferSignal:
    kind: SignalKind
    resource_id: str
    item_id: str
    revision: str
    title: str
    source_title: str
    due_at: float
    evidence_id: str = ""
    evidence_at: float | None = None
    objective: tuple[str, str] | None = None


def _revision(*parts: float | int | None) -> str:
    encoded = json.dumps(parts, allow_nan=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _label(value: str) -> str:
    return " ".join(value.split())[:160]


def _mastery_signals(
    now: float, path_id: str | None, objective_id: str | None
) -> list[OfferSignal]:
    scheduler = SpacedRepetitionScheduler()
    ranked = []
    for progress, available_sources in LearningStore.read_due_review_snapshots(
        now=now, path_id=path_id
    ):
        points = {
            point.id: point
            for module in progress.modules
            for point in module.knowledge_points
            if (objective_id is None or point.id == objective_id)
            and point.id not in progress.deferred_objectives
            and available_sources.issuperset(point.topic_source_ids)
        }
        # The scheduler can hydrate the detached native snapshot. It never
        # writes here, and it only needs to rank the eligible due states.
        progress.repetition_states = {
            key: state
            for key, state in progress.repetition_states.items()
            if key in points and state.next_review_at <= now
        }
        latest = {item.knowledge_point_id: item for item in progress.learning_evidence}
        for task in scheduler.build_review_queue(progress, now=now):
            point = points[task.knowledge_point_id]
            evidence = latest.get(point.id)
            signal = OfferSignal(
                kind="mastery",
                resource_id=progress.book_id,
                item_id=point.id,
                revision=_revision(task.due_at, task.state.last_scheduled_at),
                title=_label(point.name),
                source_title=_label(path_display_name(progress)),
                due_at=task.due_at,
                evidence_id=task.evidence_id,
                evidence_at=evidence.timestamp if evidence else task.state.last_scheduled_at,
                objective=(progress.book_id, point.id),
            )
            ranked.append((review_sort_key(task, now=now), signal))
    ranked.sort(key=lambda row: (row[0], row[1].resource_id, row[1].item_id))
    return [signal for _, signal in ranked[:_SIGNAL_LIMIT]]


def _practice_signals(now: float, entry_id: int | None) -> list[OfferSignal]:
    store = PracticeStore(get_path_service().get_chat_history_db())
    signals = []
    for row in store.read_due_mistakes(now=now, entry_id=entry_id, limit=_SIGNAL_LIMIT):
        first_wrong = row["first_wrong_at"]
        reviewed = row["last_review_at"]
        if reviewed is not None and reviewed >= first_wrong:
            evidence_id, evidence_at = f"review:{row['review_count']}", reviewed
        else:
            evidence_id, evidence_at = "mistake:" + float(first_wrong).hex(), first_wrong
        objective = (row["mastery_path_id"], row["knowledge_point_id"])
        signals.append(
            OfferSignal(
                kind="practice",
                resource_id="",
                item_id=str(row["id"]),
                revision=_revision(row["effective_due_at"], row["version"]),
                title=_label(row["title"]),
                source_title=_label(row["source_title"]),
                due_at=row["effective_due_at"],
                evidence_id=evidence_id,
                evidence_at=evidence_at,
                objective=objective if all(objective) and row["verified_objective"] else None,
            )
        )
    return signals


def _read_signals(
    kind: SignalKind, now: float, resource_id: str | None = None, item_id: str | None = None
) -> list[OfferSignal]:
    try:
        if kind == "mastery":
            return _mastery_signals(now, resource_id, item_id)
        if kind == "practice":
            if item_id is None:
                return _practice_signals(now, None)
            if (
                resource_id != ""
                or len(item_id) > 19
                or not item_id.isascii()
                or not item_id.isdecimal()
            ):
                return []
            entry_id = int(item_id)
            if not 0 < entry_id < 2**63 or str(entry_id) != item_id:
                return []
            return _practice_signals(now, entry_id)
    except (OSError, sqlite3.Error, ValueError, WorkspaceError) as exc:
        raise OfferSourceUnavailable(f"{kind} source unavailable") from exc
    return []


def scan_signals(kind: SignalKind, *, now: float) -> list[OfferSignal]:
    """List bounded due signals for the current account and content workspace."""
    return _read_signals(kind, now)


def find_signal(
    kind: SignalKind, resource_id: str, item_id: str, *, now: float
) -> OfferSignal | None:
    """Recheck one source directly, regardless of its current discovery rank."""
    if not item_id or (kind == "mastery" and not resource_id):
        return None
    signals = _read_signals(kind, now, resource_id, item_id)
    return signals[0] if signals else None
