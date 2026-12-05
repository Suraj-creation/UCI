"""Seed real assessment history for the isolated packaged study suggestions audit."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import time


def pilot_configuration(account_id, workspace_id):
    # The product resolves holdout membership from the signed-in scope. Keep
    # the normal 20% holdout and choose a seed that enrolls this test account.
    holdout_percent = 20
    for index in range(100):
        seed = f"native-qa-{index}"
        ballot = sha256(f"{seed}\0{account_id}\0{workspace_id}".encode()).digest()[:8]
        if int.from_bytes(ballot, "big") % 100 >= holdout_percent:
            break
    else:
        raise RuntimeError("Could not enroll the synthetic workspace in the visible group")
    now = datetime.now(UTC)
    return {
        "version": 1,
        "mode": "visible",
        "starts_at": (now - timedelta(minutes=1)).isoformat(),
        "ends_at": (now + timedelta(hours=2)).isoformat(),
        "seed": seed,
        "holdout_percent": holdout_percent,
        "members": [
            {"account_id": account_id, "workspace_id": workspace_id, "adult_confirmed": True}
        ],
    }


def _layout_question(question):
    return (
        question + "\n\n"
        "Read the **whole prompt** before answering. Let $n = 1$ for this example.\n\n"
        "- Use your own understanding.\n"
        "- The item label is `photosynthesisPracticeQuestionWithAnUnbrokenLayoutTestIdentifier`."
    )


async def seed_learning_records(workspace_id, *, layout_questions=False):
    from deeptutor.learning.assessment import AssessmentRecord, record_assessment
    from deeptutor.learning.models import (
        KnowledgePoint,
        KnowledgeType,
        LearningModule,
        TopicMetadata,
        TopicSource,
    )
    from deeptutor.learning.policy import due_reviews
    from deeptutor.learning.service import LearningService
    from deeptutor.learning.storage import LearningStore
    from deeptutor.services.practice.storage import PracticeStore
    from deeptutor.services.session.sqlite_store import get_sqlite_session_store
    from deeptutor.services.workspace.context import workspace_context

    now = time.time()
    day = 86400
    path_id = "topic_qa_plant_energy"
    topic_title = "Plant energy conversion"
    module_id = "plant_energy"
    objectives = [
        ("chlorophyll", "Match chlorophyll to the wavelengths it absorbs", "Red and blue"),
        ("calvin_cycle", "Explain how the Calvin cycle uses energy", "ATP and NADPH"),
    ]
    questions = [
        ("gas", "Which gas is released during photosynthesis?", "Oxygen"),
        ("inputs", "Which molecule supplies carbon for photosynthesis?", "Carbon dioxide"),
    ]
    if layout_questions:
        key, question, answer = questions[0]
        questions[0] = (key, _layout_question(question), answer)
    with workspace_context(workspace_id):
        learning = LearningStore()
        path = LearningService(learning).create_topic(
            path_id,
            name=topic_title,
            modules=[
                LearningModule(
                    id=module_id,
                    name="Photosynthesis",
                    order=0,
                    knowledge_points=[
                        KnowledgePoint(
                            id=key, name=title, type=KnowledgeType.CONCEPT, module_id=module_id
                        )
                        for key, title, _ in objectives
                    ],
                )
            ],
            metadata=TopicMetadata(path_id=path_id, goal="Review how plants make and use sugars."),
            sources=[TopicSource(id="plant_goal", kind="goal", label=topic_title)],
        )
        sessions = get_sqlite_session_store()
        session = await sessions.create_session(
            title="Plant science notebook", session_id="plant_science_qa"
        )
        mastery = []
        for index, (key, title, answer) in enumerate(objectives):
            objective = path.modules[0].knowledge_points[index]
            assessed_at = now - (25 - 15 * index) * day
            result = await record_assessment(
                AssessmentRecord(
                    source="book",
                    assessment_type="focus_check",
                    result="correct",
                    session_id=session["id"],
                    turn_id=f"book_{key}",
                    question_id=key,
                    question=title,
                    question_type="short",
                    user_answer=answer,
                    correct_answer=answer,
                    mastery_path_id=path_id,
                    knowledge_point_id=objective.id,
                    created_at=assessed_at,
                    updated_at=assessed_at,
                )
            )
            if not result.attempt_recorded or "linked_retention_updated" not in result.diagnostics:
                raise RuntimeError("Seeded assessment did not schedule a real Mastery review")
            mastery.append({"id": objective.id, "title": title})

        practice = PracticeStore(sessions.db_path)
        mistakes = []
        for index, (key, question, answer) in enumerate(questions):
            assessed_at = now - (17 - 15 * index) * day
            result = await record_assessment(
                AssessmentRecord(
                    source="deep_question",
                    assessment_type="quiz",
                    result="incorrect",
                    session_id=session["id"],
                    turn_id=f"quiz_{key}",
                    question_id=key,
                    question=question,
                    question_type="single_choice",
                    options={"A": "Nitrogen", "B": answer},
                    user_answer="A",
                    correct_answer="B",
                    created_at=assessed_at,
                    updated_at=assessed_at,
                )
            )
            if result.entry_id is None or not result.attempt_recorded:
                raise RuntimeError("Seeded Practice question did not record a real assessment")
            entry_id = result.entry_id
            for lapse in range(2):
                practice.review(
                    entry_id,
                    f"aven_qa_repeated_mistake_{key}_{lapse}",
                    practice.state(entry_id)["version"],
                    "again",
                    "A",
                    now=assessed_at + (lapse + 1) * 660,
                )
            if practice.state(entry_id)["lapses"] != 2:
                raise RuntimeError("Seeded Practice assessment did not record both mistakes")
            mistakes.append({"id": entry_id, "title": question})

        saved = learning.load(path_id)
        if saved is None or {row.knowledge_point_id for row in due_reviews(saved, now=now)} != {
            row["id"] for row in mastery
        }:
            raise RuntimeError("The seeded objectives are not both due for review")
        if practice.queue("UTC", now=now) != [row["id"] for row in mistakes]:
            raise RuntimeError("The seeded Practice questions are not both due")
    return {
        "workspace": workspace_id,
        "path_id": path_id,
        "path_title": topic_title,
        "mastery": mastery,
        "practice": mistakes,
    }


def offer_review_completion(observations, seeded, model_pair, *, layout_questions=False):
    """Stub the provider while keeping the worker, citation checker, and ledger real."""
    from deeptutor.services.llm.factory import CompletionReceipt

    labels = {kind: seeded[kind][0]["title"].splitlines()[0] for kind in ("mastery", "practice")}
    other_labels = {seeded[kind][1]["title"] for kind in labels}
    recall = {
        "mastery": (
            "Which colors of visible light does chlorophyll absorb strongly?",
            "Red and blue",
        ),
        "practice": ("What gas do plants release during photosynthesis?", "Oxygen"),
    }

    async def complete(_engine, selection, content, instructions, schema=None):
        try:
            payload = json.loads(content)
            verifying = "draft" in payload
            expected = {"messages", "criteria", "note"} | ({"draft"} if verifying else set())
            messages = payload["messages"]
            criteria = payload["criteria"]
            if (
                selection != model_pair
                or set(payload) != expected
                or payload["note"] != ""
                or not isinstance(criteria, list)
                or not criteria
                or not all(isinstance(criterion, str) and criterion for criterion in criteria)
                or not messages
                or any(
                    set(row) != {"id", "role", "text"}
                    or row["role"] != "source"
                    or type(row["id"]) is not int
                    or row["id"] <= 0
                    or not isinstance(row["text"], str)
                    for row in messages
                )
                or len({row["id"] for row in messages}) != len(messages)
            ):
                raise ValueError
            visible_text = "\n".join(row["text"] for row in messages)
            matches = [(kind, label) for kind, label in labels.items() if label in visible_text]
            if len(matches) != 1 or any(label in visible_text for label in other_labels):
                raise ValueError
            kind, label = matches[0]
            passage = next(row for row in messages if label in row["text"])
            citations = [dict(message_id=passage["id"], quote=label)]
            question, answer = recall[kind]
            reference = next(row for row in messages if answer in row["text"])
            guided_questions = [
                dict(
                    question=question,
                    answer=answer,
                    citations=[dict(message_id=reference["id"], quote=answer)],
                )
            ]
            if layout_questions and kind == "practice":
                guided_questions[0] = {
                    **guided_questions[0],
                    "question": _layout_question(question),
                    "answer": f"**{answer}**",
                }
                guided_questions.append(
                    {
                        **guided_questions[0],
                        "question": "What answer did you choose for the gas released by plants?",
                    }
                )
            draft = {
                "recap": [dict(text="Pinned study source: " + label, citations=citations)],
                "questions": guided_questions,
                "worked_example": dict(text="Start by restating: " + label, citations=citations),
            }
            if verifying and (
                "Independently verify" not in instructions or payload["draft"] != draft
            ):
                raise ValueError
        except (TypeError, KeyError, IndexError, ValueError, StopIteration):
            observations.stage("invalid_offer_review_payload")
            raise RuntimeError(
                "The offer review fixture did not receive one exact native source"
            ) from None

        if verifying:
            observations.stage(kind + ":verifying")
            result = {
                "source_supported": True,
                "checks": [
                    dict(index=index, status="met", detail="Checked against the selected source.")
                    for index, _ in enumerate(criteria)
                ],
            }
            observations.stage(kind + ":verified")
        else:
            result = draft
            observations.stage(kind + ":draft")
        return CompletionReceipt(
            content=json.dumps(result, ensure_ascii=False),
            finish_reason="stop",
            usage={"input_tokens": 150, "output_tokens": 100, "total_tokens": 250},
        )

    return complete
