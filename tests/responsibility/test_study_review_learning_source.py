"""Verify exact, private study sources against the native learning stores."""

from __future__ import annotations

import json
import re

import pytest

from deeptutor.app.study_review_learning_source import resolve_learning_review_source
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.learning.assessment import AssessmentRecord, record_assessment
from deeptutor.learning.models import (
    KnowledgePoint,
    KnowledgeType,
    LearningModule,
    LearningProgress,
    PendingQuestion,
    TopicMetadata,
    TopicSource,
)
from deeptutor.learning.storage import LearningStore
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.storage import PracticeStore
from deeptutor.services.session import get_sqlite_session_store
from deeptutor.services.workspace.context import workspace_context
from tests.services.workspace.test_data_scope import account as account


async def seed_mastery():
    store = LearningStore()
    store.save(
        LearningProgress(
            book_id="biology",
            name="Cell biology",
            modules=[
                LearningModule(
                    id="cells",
                    name="Plant energy",
                    order=1,
                    knowledge_points=[
                        KnowledgePoint(
                            id="light",
                            name="Light reactions",
                            type=KnowledgeType.MEMORY,
                            module_id="cells",
                            topic_source_ids=["book-1"],
                        ),
                        KnowledgePoint(
                            id="unrelated",
                            name="Unrelated secret topic",
                            type=KnowledgeType.MEMORY,
                            module_id="cells",
                        ),
                    ],
                )
            ],
        )
    )
    store.put_topic(
        TopicMetadata(path_id="biology"),
        [
            TopicSource(
                id="book-1",
                kind="book",
                label="Plant science",
                excerpt="Unapproved broad reading excerpt",
            )
        ],
    )
    sessions = get_sqlite_session_store()
    session_id = (await sessions.create_session(title="Plant science"))["id"]
    receipt = await record_assessment(
        AssessmentRecord(
            source="book",
            assessment_type="focus_check",
            session_id=session_id,
            turn_id="first",
            result="incorrect",
            question_id="light-1",
            question="Which pigments capture light?",
            question_type="short",
            correct_answer="Chlorophyll pigments.",
            explanation="Chlorophyll absorbs light for photosynthesis.",
            user_answer="Private learner reply",
            mastery_path_id="biology",
            knowledge_point_id="light",
        )
    )
    assert "linked_retention_updated" in receipt.diagnostics
    return store, sessions, session_id, receipt


def mastery_pin(evidence_id="") -> dict:
    return {
        "kind": "mastery",
        "resource_id": "biology",
        "item_id": "light",
        "evidence_id": evidence_id,
    }


@pytest.mark.asyncio
async def test_exact_mastery_source_has_only_objective_and_trusted_reference(account):
    selected = account.create_workspace("Biology")["workspace_id"]
    with workspace_context(selected):
        store, _, session_id, receipt = await seed_mastery()
        pin = mastery_pin(receipt.attempt_id)
        before = store.load("biology").model_dump()
        source = await resolve_learning_review_source(selected, pin)
        assert source["source_title"] == "Cell biology"
        assert source["source_label"] == "Light reactions"
        assert re.fullmatch("[0-9a-f]{64}", source["digest"])
        messages = source["messages"]
        assert [(item["id"], item["role"]) for item in messages] == [
            (1, "source"),
            (2, "source"),
            (3, "source"),
            (4, "source"),
        ]
        assert [item["text"] for item in messages] == [
            "Objective: Light reactions",
            "Question: Which pigments capture light?",
            "Reference answer: Chlorophyll pigments.",
            "Explanation: Chlorophyll absorbs light for photosynthesis.",
        ]
        safe = json.dumps(source)
        assert "Unapproved broad reading excerpt" not in safe
        assert "Unrelated secret topic" not in safe
        assert "Private learner reply" not in safe
        assert "incorrect" not in safe
        assert store.load("biology").model_dump() == before

        next_receipt = await record_assessment(
            AssessmentRecord(
                source="book",
                assessment_type="focus_check",
                session_id=session_id,
                turn_id="second",
                result="correct",
                question_id="light-2",
                question="Another question from a later assessment",
                question_type="short",
                correct_answer="A different answer",
                user_answer="A different answer",
                mastery_path_id="biology",
                knowledge_point_id="light",
            )
        )
        assert next_receipt.attempt_id != receipt.attempt_id
        progress = store.load("biology")
        progress.name = "Renamed path"
        progress.modules[0].knowledge_points[1].name = "Renamed unrelated objective"
        progress.pending_question = PendingQuestion(
            question_id="pending",
            knowledge_point_id="unrelated",
            prompt="Different unfinished question",
            expected_answer="Private unfinished answer key",
        )
        store.save(progress)
        updated = await resolve_learning_review_source(selected, pin)
        assert updated["source_title"] == "Renamed path"
        assert updated["messages"] == messages
        assert updated["digest"] == source["digest"]

        objective_only = await resolve_learning_review_source(selected, mastery_pin())
        assert objective_only["messages"] == [messages[0]]
        assert objective_only["digest"] != source["digest"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "withdrawal", ["evidence", "question", "key", "required source", "origin", "receipt", "path"]
)
async def test_withdrawn_mastery_pin_loses_access_to_derived_content(account, withdrawal):
    selected = account.create_workspace("Biology")["workspace_id"]
    with workspace_context(selected):
        store, sessions, session_id, receipt = await seed_mastery()
        pin = mastery_pin(receipt.attempt_id)
        await resolve_learning_review_source(selected, pin)
        if withdrawal == "evidence":
            progress = store.load("biology")
            progress.learning_evidence.clear()
            store.save(progress)
        elif withdrawal == "question":
            assert await sessions.delete_notebook_entry(receipt.entry_id)
        elif withdrawal == "key":
            with sessions._connect() as connection:
                connection.execute(
                    "UPDATE notebook_entries SET correct_answer=? WHERE id=?",
                    ("Revised source answer.", receipt.entry_id),
                )
        elif withdrawal == "required source":
            topic = store.get_topic("biology")
            store.put_topic(
                topic.metadata, [topic.sources[0].model_copy(update={"available": False})]
            )
        elif withdrawal == "origin":
            assert await sessions.soft_delete_session(session_id)
        elif withdrawal == "receipt":
            with sessions._connect() as connection:
                connection.execute(
                    "UPDATE assessment_attempts SET result='voided' WHERE attempt_id=?",
                    (receipt.attempt_id,),
                )
        else:
            topic = store.get_topic("biology")
            store.put_topic(topic.metadata.model_copy(update={"status": "archived"}), topic.sources)
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_learning_review_source(selected, pin)
        assert error.value.code == "withdrawn"
        assert "Chlorophyll" not in str(error.value)


@pytest.mark.asyncio
async def test_practice_pin_reads_reference_fields_independently_of_review_state(account):
    selected = account.create_workspace("Biology")["workspace_id"]
    foreign = account.create_workspace("Foreign")["workspace_id"]
    with workspace_context(selected):
        sessions = get_sqlite_session_store()
        session_id = (await sessions.create_session(title="Practice notes"))["id"]
        await sessions.upsert_notebook_entries(
            session_id,
            [
                {
                    "question_id": "gas",
                    "question": "Which gas is released?",
                    "options": {"B": "Oxygen", "A": "Nitrogen"},
                    "question_type": "single_choice",
                    "correct_answer": "B",
                    "explanation": "Water splitting releases oxygen.",
                    "user_answer": "Private answer",
                    "result": "incorrect",
                    "is_correct": False,
                }
            ],
        )
        entry = await sessions.find_notebook_entry(session_id, "gas")
        pin = {
            "kind": "practice",
            "resource_id": "",
            "item_id": str(entry["id"]),
            "evidence_id": "",
        }
        source = await resolve_learning_review_source(selected, pin)
        assert source["source_title"] == "Practice notes"
        assert source["source_label"] == "Which gas is released?"
        assert [item["text"] for item in source["messages"]] == [
            "Question: Which gas is released?\nA. Nitrogen\nB. Oxygen",
            "Reference answer: B",
            "Explanation: Water splitting releases oxygen.",
        ]
        assert "Private answer" not in json.dumps(source)
        repo = PracticeStore(sessions.db_path)
        repo.review(entry["id"], "native-review", 0, "good", "B")
        assert await sessions.update_notebook_entry(entry["id"], {"resolved": True})
        assert (await resolve_learning_review_source(selected, pin))["digest"] == source["digest"]

        with sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET explanation=? WHERE id=?",
                ("An edited explanation.", entry["id"]),
            )
        assert (await resolve_learning_review_source(selected, pin))["digest"] != source["digest"]
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_learning_review_source(foreign, pin)
        assert error.value.code == "unavailable"
        assert await sessions.update_session_preferences(session_id, {"workspace_id": foreign})
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_learning_review_source(selected, pin)
        assert error.value.code == "unavailable"
        assert await sessions.update_session_preferences(session_id, {"workspace_id": selected})
        with sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET result='voided' WHERE id=?", (entry["id"],)
            )
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_learning_review_source(selected, pin)
        assert error.value.code == "withdrawn"


@pytest.mark.asyncio
async def test_missing_native_databases_are_unavailable_and_never_initialized(account):
    selected = account.create_workspace("Empty")["workspace_id"]
    with workspace_context(selected):
        for pin in (
            mastery_pin(),
            {"kind": "practice", "resource_id": "", "item_id": "1", "evidence_id": ""},
        ):
            with pytest.raises(StudySourceUnavailable) as error:
                await resolve_learning_review_source(selected, pin)
            assert error.value.code == "unavailable"
        assert not LearningStore.default_db_path().exists()
        assert not get_path_service().get_chat_history_db().exists()
