import asyncio

import pytest

from deeptutor.app.learning_offer_signals import (
    OfferSourceUnavailable,
    find_signal,
    scan_signals,
)
from deeptutor.learning.models import (
    DeferredObjective,
    KnowledgePoint,
    KnowledgeType,
    LearningEvidence,
    LearningModule,
    LearningProgress,
    PendingQuestion,
    RepetitionState,
    TopicMetadata,
    TopicSource,
    TopicSourceKind,
)
from deeptutor.learning.service import LearningService
from deeptutor.learning.storage import LearningStore
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.storage import PracticeStore
from deeptutor.services.session import get_sqlite_session_store
from deeptutor.services.workspace.context import workspace_context
from tests.services.workspace.test_data_scope import account as account

NOW = 1_700_000_000.0


def seed_mastery():
    store = LearningStore()
    points = [
        KnowledgePoint(id=key, name=title, type=KnowledgeType.MEMORY, module_id="cell")
        for key, title in (
            ("light", "Light reactions"),
            ("later", "Calvin cycle"),
            ("deferred", "Pigment spectra"),
            ("withdrawn", "Experimental setup"),
        )
    ]
    points[-1].topic_source_ids = ["withdrawn-reading"]
    progress = LearningProgress(
        book_id="biology",
        name="Cell biology",
        modules=[
            LearningModule(id="cell", name="Photosynthesis", order=0, knowledge_points=points)
        ],
        knowledge_types={point.id: point.type for point in points},
        repetition_states={
            point.id: RepetitionState(
                next_review_at=NOW + (30 if point.id == "later" else -30),
                last_scheduled_at=NOW - 600,
            )
            for point in points
        },
        deferred_objectives={"deferred": DeferredObjective(knowledge_point_id="deferred")},
        learning_evidence=[
            LearningEvidence(
                evidence_id="first",
                knowledge_point_id="light",
                timestamp=NOW - 600,
                result="incorrect",
            )
        ],
    )
    store.save(progress)
    store.put_topic(
        TopicMetadata(path_id="biology"),
        [
            TopicSource(
                id="withdrawn-reading",
                kind=TopicSourceKind.BOOK,
                label="Unavailable material",
                available=False,
            )
        ],
    )
    return store


def test_missing_native_stores_are_not_created_by_scans(account):
    workspace = account.create_workspace("Empty")["workspace_id"]
    with workspace_context(workspace):
        mastery = LearningStore.default_db_path()
        practice = get_path_service().get_chat_history_db()
        assert scan_signals("mastery", now=NOW) == []
        assert scan_signals("practice", now=NOW) == []
        assert find_signal("mastery", "biology", "light", now=NOW) is None
        assert find_signal("practice", "", "1", now=NOW) is None
        assert not mastery.exists()
        assert not practice.exists()


def test_mastery_checks_due_eligible_objectives_without_changing_learning_records(account):
    with workspace_context(account.create_workspace("Biology")["workspace_id"]):
        store = seed_mastery()
        before = store.load("biology").model_dump()
        (signal,) = scan_signals("mastery", now=NOW)
        assert (signal.resource_id, signal.item_id, signal.objective) == (
            "biology",
            "light",
            ("biology", "light"),
        )
        assert signal.title == "Light reactions"
        assert signal.source_title == "Cell biology"
        assert signal.due_at == NOW - 30
        assert (signal.evidence_id, signal.evidence_at) == ("first", NOW - 600)
        assert find_signal("mastery", "biology", "light", now=NOW) == signal
        assert find_signal("mastery", "biology", "deferred", now=NOW) is None
        assert find_signal("mastery", "biology", "withdrawn", now=NOW) is None
        assert store.load("biology").model_dump() == before

        progress = store.load("biology")
        progress.name = "Renamed biology"
        progress.learning_evidence.append(
            LearningEvidence(
                evidence_id="second",
                knowledge_point_id="light",
                timestamp=NOW,
                result="incorrect",
            )
        )
        store.save(progress)
        updated = find_signal("mastery", "biology", "light", now=NOW)
        assert updated.revision == signal.revision
        assert (updated.evidence_id, updated.evidence_at) == ("second", NOW)
        assert updated.source_title == "Renamed biology"

        progress.repetition_states["light"].next_review_at = NOW + 60
        store.save(progress)
        assert find_signal("mastery", "biology", "light", now=NOW) is None
        next_occurrence = find_signal("mastery", "biology", "light", now=NOW + 60)
        assert next_occurrence.revision != signal.revision


def test_mastery_hides_a_path_with_an_unanswered_question_or_archive(account):
    with workspace_context(account.create_workspace("Biology")["workspace_id"]):
        store = seed_mastery()
        original = store.get_topic("biology")
        assert original is not None
        store.put_topic(TopicMetadata(path_id="biology", status="archived"), original.sources)
        assert scan_signals("mastery", now=NOW) == []
        assert find_signal("mastery", "biology", "light", now=NOW) is None
        store.put_topic(original.metadata, original.sources)
        LearningService(store).register_question(
            "biology",
            PendingQuestion(
                question_id="waiting",
                knowledge_point_id="later",
                module_id="cell",
                prompt="Define carbon fixation.",
                expected_answer="Private key",
            ),
            session_id="study-session",
            turn_id="study-turn",
        )
        assert scan_signals("mastery", now=NOW) == []
        assert find_signal("mastery", "biology", "light", now=NOW) is None


def test_practice_reads_due_unresolved_mistakes_and_proves_overlap(account):
    selected = account.create_workspace("Biology")["workspace_id"]
    other = account.create_workspace("Elsewhere")["workspace_id"]
    with workspace_context(selected):
        store = get_sqlite_session_store()
        practice = PracticeStore(store.db_path)
        asyncio.run(store.ensure_notebook_session("lesson", "Cell biology"))
        body = {
            "question": "Which process drives oxygen release?",
            "question_type": "single_choice",
            "options": {"A": "Wrong", "B": "Light reactions"},
            "correct_answer": "B",
            "user_answer": "A",
            "is_correct": False,
            "source": "mastery_path",
            "assessment_type": "quiz",
            "result": "incorrect",
            "mastery_path_id": "biology",
            "knowledge_point_id": "light",
        }
        for key in ("tracked", "resolved", "later", "unproven"):
            item = {**body, "question_id": key}
            if key == "tracked":
                asyncio.run(
                    store.record_assessment(
                        "lesson",
                        item,
                        {
                            **item,
                            "attempt_id": "assigned-trusted-assessment",
                            "session_id": "lesson",
                            "occurred_at": NOW - 50,
                        },
                    )
                )
            else:
                asyncio.run(store.upsert_notebook_entries("lesson", [item]))
        entries = {
            key: asyncio.run(store.find_notebook_entry("lesson", key))["id"]
            for key in ("tracked", "resolved", "later", "unproven")
        }
        with practice.connect() as conn:
            conn.execute(
                "UPDATE practice_review_state SET first_wrong_at=?, due_at=?", (NOW - 50, NOW - 5)
            )
            conn.execute(
                "UPDATE practice_review_state SET due_at=? WHERE entry_id=?",
                (NOW + 1, entries["later"]),
            )
        asyncio.run(store.update_notebook_entry(entries["resolved"], {"resolved": True}))
        tracked, unproven = scan_signals("practice", now=NOW)
        assert (tracked.resource_id, tracked.item_id, tracked.objective) == (
            "",
            str(entries["tracked"]),
            ("biology", "light"),
        )
        assert tracked.title == body["question"]
        assert tracked.source_title == "Cell biology"
        assert tracked.evidence_at == NOW - 50
        assert (unproven.item_id, unproven.objective) == (str(entries["unproven"]), None)
        assert find_signal("practice", "biology", tracked.item_id, now=NOW) is None
        assert find_signal("practice", "", "0" + tracked.item_id, now=NOW) is None
        assert find_signal("practice", "", "9223372036854775808", now=NOW) is None
        assert find_signal("practice", "", tracked.item_id, now=NOW) == tracked
        before = practice.state(entries["tracked"])
        assert scan_signals("practice", now=NOW) == [tracked, unproven]
        assert practice.state(entries["tracked"]) == before
        practice.review(entries["tracked"], "review-1", before["version"], "good", "B", now=NOW)
        assert find_signal("practice", "", tracked.item_id, now=NOW) is None
        assert (
            find_signal("practice", "", tracked.item_id, now=NOW + 3 * 86400).revision
            != tracked.revision
        )
        asyncio.run(store.soft_delete_session("lesson"))
        assert scan_signals("practice", now=NOW) == []
    with workspace_context(other):
        assert scan_signals("practice", now=NOW) == []
        assert find_signal("practice", "", tracked.item_id, now=NOW) is None


@pytest.mark.parametrize("kind", ["mastery", "practice"])
def test_existing_unreadable_source_is_distinct_from_empty(account, kind):
    with workspace_context(account.create_workspace("Biology")["workspace_id"]):
        path = (
            LearningStore.default_db_path()
            if kind == "mastery"
            else get_path_service().get_chat_history_db()
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"unreadable")
        with pytest.raises(OfferSourceUnavailable):
            scan_signals(kind, now=NOW)
        assert path.read_bytes() == b"unreadable"
