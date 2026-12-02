from __future__ import annotations

import asyncio
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import json
import logging
import re
import sqlite3
import time
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
import httpx
import pytest

from deeptutor.runtime.turn_engine import TurnEngine
from deeptutor.services.responsibility.access import AccessError
from tests.utils.filesystem import assert_private_file, restrict_fixture_directory

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("binding", ["custom", "llama_cpp"])
async def test_private_completion_resolves_pinned_model_without_chat_tools(monkeypatch, binding):
    from deeptutor.services.llm import factory
    from deeptutor.services.model_selection import runtime
    from deeptutor.services.session.turns import model_selection

    selection = {"profile_id": "pilot-provider", "model_id": "pilot-model"}
    config = SimpleNamespace(binding=binding, provider_name=binding, model="qualification")
    schema = {"type": "object", "properties": {"recap": {"type": "array"}}}
    calls = []
    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", lambda value: value)
    monkeypatch.setattr(runtime, "resolve_llm_config_for_selection", lambda value: config)

    async def complete(resolved, prompt, **kwargs):
        calls.append((resolved, prompt, kwargs))
        return SimpleNamespace(content="{}", finish_reason="stop", usage={})

    monkeypatch.setattr(factory, "complete_with_config_receipt", complete)

    response = await TurnEngine().complete_private_study_review(
        selection, "Selected text only", "Write a source-grounded review", schema
    )

    assert response.content == "{}"
    assert calls == [
        (
            config,
            "Selected text only",
            {
                "system_prompt": "Write a source-grounded review",
                "response_format": (
                    {
                        "type": "json_schema",
                        "json_schema": {"name": "study_review", "schema": schema},
                    }
                    if binding == "llama_cpp"
                    else {"type": "json_object"}
                ),
                "max_retries": 0,
                "max_tokens": 3072,
                "allow_image_fallback": False,
            },
        )
    ]


@pytest.fixture
def execution(tmp_path, monkeypatch, request):
    from deeptutor.app.study_review import StudyReviewService
    from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

    profile_path = tmp_path / "data/system/aven/study-review-pilot.json"
    profile_path.parent.mkdir(parents=True)
    now = datetime.now(timezone.utc)
    selection = {"profile_id": "pilot", "model_id": "qualified"}
    profile = {
        "version": 1,
        "enabled": True,
        "starts_at": (now - timedelta(hours=1)).isoformat(),
        "ends_at": (now + timedelta(hours=1)).isoformat(),
        "retention_days": 7,
        "members": [
            {
                "account_id": "adult",
                "workspace_id": "",
                "adult_confirmed": True,
                **selection,
            }
        ],
    }
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    if getattr(request, "param", "legacy") == "canonical":
        from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger

        StudyReviewLedger(profile_path.with_name("study-reviews-v1.sqlite3"))
        CanonicalStudyReviewLedger.activate(profile_path.parent)
        ledger = CanonicalStudyReviewLedger.open_active(profile_path.parent)
    else:
        ledger = StudyReviewLedger(profile_path.with_suffix(".sqlite3"))

    class Access:
        @contextmanager
        def current_account(self, owner, workspace, *, write):
            assert (owner, workspace) == ("adult", "") and write
            yield

    service = StudyReviewService(
        tmp_path,
        SimpleNamespace(study_review_ledger=lambda: ledger),
        Access(),
        None,
        None,
    )
    source = {
        "session_id": "chat-1",
        "source_title": "Plant Biology",
        "message_ids": [5],
        "branch_id": 5,
        "digest": "c" * 64,
        "older_source": False,
        "messages": [
            {
                "id": 5,
                "role": "assistant",
                "text": "Chlorophyll absorbs light.",
                "created_at": 1,
            }
        ],
    }

    async def read_source(workspace, session_id, **options):
        assert (workspace, session_id) == ("", "chat-1")
        assert options["message_ids"] == [5]
        return source

    monkeypatch.setattr(service, "source", read_source)
    monkeypatch.setattr(service, "assert_model", lambda _: None)
    review = ledger.admit(
        "adult",
        "",
        "7e2dfbbc-94da-4ce9-8d5b-824b8241326c",
        {
            key: source[key]
            for key in ("session_id", "source_title", "message_ids", "branch_id", "digest")
        },
        "Review Plant Biology",
        ["Explain the concept"],
        selection,
        retention_seconds=604800,
    )
    return service, ledger, review, source, profile_path, profile


def _draft(message_id=5):
    cite = [{"message_id": message_id, "quote": "Chlorophyll absorbs light."}]
    return {
        "recap": [{"text": "Chlorophyll absorbs light.", "citations": cite}],
        "worked_example": {
            "text": "For example, light is absorbed by chlorophyll.",
            "citations": cite,
        },
        "questions": [
            {
                "question": f"Explain light absorption ({n}).",
                "answer": "Chlorophyll.",
                "citations": cite,
            }
            for n in range(5)
        ],
    }


def _receipt(value):
    return SimpleNamespace(
        content=json.dumps(value), finish_reason="stop", usage={"output_tokens": 10}
    )


async def test_executor_checks_two_passes_and_projects_only_the_saved_revision(execution):
    service, ledger, review, *_ = execution
    calls = []

    async def complete(selection, text, instructions, schema):
        payload = json.loads(text)
        calls.append((payload, instructions))
        assert [row["id"] for row in payload["messages"]] == [5]
        if "draft" not in payload:
            questions = schema["properties"]["questions"]
            assert questions["minItems"] == questions["maxItems"] == 5
            return _receipt(_draft())
        assert set(schema["required"]) == {"source_supported", "checks"}
        return _receipt(
            {
                "source_supported": True,
                "checks": [{"index": 0, "status": "met", "detail": "The source explains it."}],
            }
        )

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await service._work(ledger.claim({("adult", "")}), ledger)

    saved = ledger.get("adult", "", review["id"], 1)
    assert saved["status"] == "ready"
    assert len(calls) == 2
    assert '"citations": [{"message_id": 17, "quote": "Water evaporates."}]' in calls[0][1]
    assert saved["result"]["usage"]["draft"]["output_tokens"] == 10
    projected = await service.project(saved, detail=True)
    assert projected["revision"] == 1 and len(projected["result"]["questions"]) == 5
    assert "usage" not in projected["result"] and "draft" not in projected
    assert ledger.list("adult", "", session_id="chat-1")[0]["id"] == review["id"]
    assert ledger.list("adult", "", ready_only=True)[0]["revision"] == 1


@pytest.mark.parametrize("change_during_verification", [False, True])
async def test_native_review_checks_numbered_passages_before_publishing(
    execution, monkeypatch, change_during_verification
):
    service, ledger, chat_review, _, _, _ = execution
    ledger.action("adult", "", chat_review["id"], 1, "cancel")
    pin = {
        "kind": "practice",
        "resource_id": "",
        "item_id": "42",
        "evidence_id": "17",
        "source_title": "Practice",
        "digest": "d" * 64,
    }
    review = ledger.admit(
        "adult",
        "",
        str(uuid4()),
        pin,
        "Review chlorophyll",
        ["Use the question"],
        chat_review["model"],
        retention_seconds=604800,
    )
    source = {
        "source_title": "Practice",
        "source_label": "Which pigment absorbs light?",
        "digest": pin["digest"],
        "messages": [{"id": 1, "role": "source", "text": "Chlorophyll absorbs light."}],
    }
    calls = []

    async def read_source(workspace_id, accepted_pin):
        assert workspace_id == "" and accepted_pin == pin
        return source

    async def complete(selection, text, instructions, schema):
        payload = json.loads(text)
        assert payload["messages"] == source["messages"]
        calls.append(instructions)
        if "draft" not in payload:
            draft = _draft(message_id=1)
            draft["questions"] = draft["questions"][:1]
            return _receipt(draft)
        if change_during_verification:
            source["digest"] = "e" * 64
        return _receipt(
            {
                "source_supported": True,
                "checks": [{"index": 0, "status": "met", "detail": "Grounded in the question."}],
            }
        )

    monkeypatch.setattr(service, "learning_source", read_source)
    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await service._work(ledger.claim({("adult", "")}), ledger)
    saved = ledger.get("adult", "", review["id"], 1)
    projected = await service.project(saved, detail=True)
    assert len(calls) == 2 and "numbered passages" in calls[0]
    assert projected["session_id"] is None and projected["source_kind"] == "practice"
    assert "message_ids" not in projected
    if change_during_verification:
        assert saved["status"] == "blocked" and saved["result"] is None
        assert projected["status"] == "withdrawn" and "source_href" not in projected
    else:
        assert projected["status"] == "ready"
        assert projected["source_label"] == source["source_label"]
        assert projected["source_href"] == "/learning/practice?dt_workspace=&question=42"
        assert len(projected["result"]["questions"]) == 1
        async with _custody_client(service, monkeypatch) as client:
            exact = await client.get(_custody_path(review))
            assert exact.status_code == 200
            # One question: nothing to hold back (FIRST_SLICE.md 6.3).
            assert exact.json() == {
                **_custody_proof(review, "available"),
                "review": {**projected, "held_back": 0},
            }
            download = await client.get(f"/api/study-reviews/{review['id']}/download?revision=1")
            assert download.status_code == 200
            assert "Source passage 1: Chlorophyll absorbs light." in download.text


async def test_revocation_during_verification_prevents_publication(execution):
    service, ledger, review, _, profile_path, profile = execution
    verifying = asyncio.Event()
    release = asyncio.Event()

    async def complete(selection, text, instructions, schema):
        if "draft" not in json.loads(text):
            return _receipt(_draft())
        verifying.set()
        await release.wait()
        return _receipt(
            {
                "source_supported": True,
                "checks": [{"index": 0, "status": "met", "detail": "Checked."}],
            }
        )

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    task = asyncio.create_task(service._work(ledger.claim({("adult", "")}), ledger))
    try:
        await asyncio.wait_for(verifying.wait(), 3)
        profile_path.write_text(json.dumps({**profile, "members": []}), encoding="utf-8")
    finally:
        release.set()
        await task
    saved = ledger.get("adult", "", review["id"], 1)
    assert saved["status"] == "blocked" and saved["result"] is None
    assert not ledger.list("adult", "", ready_only=True)


async def test_unselected_citation_fails_without_calling_verifier(execution):
    service, ledger, review, *_ = execution
    calls = []

    async def complete(selection, text, instructions, schema):
        calls.append(text)
        return _receipt(_draft(message_id=18))

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await service._work(ledger.claim({("adult", "")}), ledger)
    saved = ledger.get("adult", "", review["id"], 1)
    assert saved["status"] == "failed" and saved["result"] is None
    assert len(calls) == 1


async def test_bare_citation_ids_cannot_publish_as_exact_source_quotes(execution):
    service, ledger, review, *_ = execution
    malformed = _draft()
    malformed["recap"][0]["citations"] = [5]
    calls = []

    async def complete(*args):
        calls.append(args)
        return _receipt(malformed)

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    for status in ("queued", "queued", "failed"):
        record = ledger.claim({("adult", "")})
        assert record is not None
        await service._work(record, ledger)
        saved = ledger.get("adult", "", review["id"], 1)
        assert saved["status"] == status and saved["result"] is None
    assert len(calls) == 3
    assert ledger.claim({("adult", "")}) is None


async def test_malformed_verifier_reply_retries_from_the_checked_draft(execution):
    service, ledger, review, *_ = execution
    stages = []

    async def complete(selection, text, instructions, schema):
        payload = json.loads(text)
        if "draft" not in payload:
            stages.append("draft")
            return _receipt(_draft())
        stages.append("verification")
        if stages.count("verification") == 1:
            return _receipt({"source_supported": True, "checks": [0]})
        return _receipt(
            {
                "source_supported": True,
                "checks": [{"index": 0, "status": "met", "detail": "Checked."}],
            }
        )

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await service._work(ledger.claim({("adult", "")}), ledger)
    initial = ledger.get("adult", "", review["id"], 1)
    assert initial["status"] == "queued" and initial["result"] is None
    assert initial["draft"]["document"] == _draft()
    await service._work(ledger.claim({("adult", "")}), ledger)
    final = ledger.get("adult", "", review["id"], 1)
    assert final["status"] == "ready" and final["result"]
    assert stages == ["draft", "verification", "verification"]


async def test_revoked_scope_after_source_read_never_reaches_provider(execution, monkeypatch):
    service, ledger, review, source, profile_path, profile = execution
    calls = []

    async def read_source(*args, **kwargs):
        profile_path.write_text(json.dumps({**profile, "members": []}), encoding="utf-8")
        return source

    async def complete(*args):
        calls.append(args)
        return _receipt(_draft())

    monkeypatch.setattr(service, "source", read_source)
    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await service._work(ledger.claim({("adult", "")}), ledger)
    saved = ledger.get("adult", "", review["id"], 1)
    assert saved["status"] == "blocked" and not calls


def _review_app(service, monkeypatch):
    from deeptutor.api.routers import study_reviews

    @contextmanager
    def current(proof, *, write):
        yield SimpleNamespace(archived=False)

    monkeypatch.setattr(service.access, "current", current, raising=False)
    monkeypatch.setattr(
        study_reviews,
        "_capture",
        lambda request, _: SimpleNamespace(
            principal_id=request.headers["X-Fixture-Actor"],
            workspace_id=request.headers.get("X-Fixture-Workspace", ""),
        ),
    )
    app = FastAPI()
    app.state.application_container = SimpleNamespace(study_reviews=service)
    app.dependency_overrides[study_reviews.require_auth] = lambda: None
    app.include_router(study_reviews.router)
    return app


async def test_api_replays_one_original_and_refuses_a_foreign_reader(execution, monkeypatch):
    from deeptutor.api.routers import study_reviews

    service, *_ = execution
    app = _review_app(service, monkeypatch)
    path = "/api/study-reviews"
    command = str(uuid4())
    selected = {"session_id": "chat-1", "branch_id": 9, "message_ids": [5]}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Fixture-Actor": "adult"},
    ) as client:
        unknown = await client.get(path + "/commands/" + command)
        assert unknown.status_code == 404
        assert unknown.json()["detail"]["code"] == "receipt_missing"

        preview = await client.post(path + "/preview", json=selected)
        assert preview.status_code == 200 and preview.json()["message_count"] == 1
        body = {
            **selected,
            "command_id": command,
            "source_revision": preview.json()["source_revision"],
            "title": preview.json()["title"],
            "criteria": preview.json()["criteria"],
        }
        first = await client.post(path, json=body)
        replay = await client.post(path, json=body)
        assert first.status_code == replay.status_code == 201
        assert first.json() == replay.json()
        assert first.headers["Cache-Control"] == "private, no-store"
        recovered = await client.get(path + "/commands/" + command)
        assert recovered.json()["id"] == first.json()["id"]
        assert recovered.json()["revision"] == 1
        conflict = await client.post(path, json={**body, "title": "A changed title"})
        assert conflict.status_code == 409
        detail = path + "/" + first.json()["id"] + "?revision=1"
        authorized = await client.get(detail)
        assert authorized.json()["branch_id"] == 5
        assert authorized.json()["source_revision"] == body["source_revision"]
        foreign = await client.get(detail, headers={"X-Fixture-Actor": "other"})
        assert foreign.status_code == 404 and first.json()["title"] not in foreign.text

        async def unreadable(*args, **kwargs):
            raise study_reviews.StudySourceUnavailable("unavailable")

        monkeypatch.setattr(service, "source", unreadable)
        cancel_id = str(uuid4())
        cancelled = await client.post(
            path + "/" + first.json()["id"] + "/action",
            json={"revision": 1, "action": "cancel", "command_id": cancel_id},
        )
        assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
        assert first.json()["title"] not in cancelled.text
        recovery = await client.get(path + "/commands/" + cancel_id)
        assert recovery.json() == cancelled.json()


async def test_authorized_download_preserves_literal_source_and_review_text(
    execution, monkeypatch, tmp_path
):
    service, ledger, review, source, _, _ = execution
    quote = "Source example:\n~~~~\n[Lesson notes](https://example.invalid/notes)"
    source["messages"][0]["text"] += "\n" + quote
    draft = _draft()
    recap = "Review example:\n~~~\n## Practice reminder"
    example = "<em>A lesson example</em> may appear in notes."
    question = "What does the title [Lesson notes] refer to?"
    answer = "It names the lesson at https://example.invalid/notes."
    draft["recap"][0] = {"text": recap, "citations": [{"message_id": 5, "quote": quote}]}
    draft["worked_example"]["text"] = example
    draft["questions"][0].update(question=question, answer=answer)

    async def complete(selection, text, instructions, schema):
        if "draft" not in json.loads(text):
            return _receipt(draft)
        return _receipt(
            {
                "source_supported": True,
                "checks": [{"index": 0, "status": "met", "detail": "Source checked."}],
            }
        )

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await service._work(ledger.claim({("adult", "")}), ledger)
    app = _review_app(service, monkeypatch)
    path = f"/api/study-reviews/{review['id']}/download?revision=1"
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Fixture-Actor": "adult"},
    ) as client:
        response = await client.get(path)
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "private, no-store"
        assert response.headers["Content-Disposition"].endswith('-r1.md"')
        assert response.text.startswith("# Study review\n")
        assert "Revision 1" in response.text
        fences = re.findall(r"^(~{3,})\n(.*?)\n\1$", response.text, flags=re.M | re.S)
        content = [block for _, block in fences]
        assert review["title"] in content
        assert recap in content
        assert example in content
        assert f"{question}\n\nAnswer: {answer}" in content
        source_block = next(block for block in content if quote in block)
        assert source_block.startswith("Message 5: ")
        assert len(next(fence for fence, block in fences if block == source_block)) >= 5
        (tmp_path / "review-export.md").write_bytes(response.content)

        denied = await client.get(path, headers={"X-Fixture-Actor": "other"})
        assert denied.status_code == 404 and recap not in denied.text

        source["digest"] = "d" * 64
        withdrawn = await client.get(path)
        assert withdrawn.status_code == 404 and quote not in withdrawn.text


def _publish_custody_fixture(ledger):
    record = ledger.claim({("adult", "")})
    result = {**_draft(), "checks": []}
    assert ledger.finish(
        record["id"], record["revision"], record["lease_id"], state="ready", result=result
    )
    return result


def _custody_client(service, monkeypatch):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_review_app(service, monkeypatch)),
        base_url="http://test",
        headers={"X-Fixture-Actor": "adult"},
    )


def _custody_path(review, revision=1):
    return f"/api/study-reviews/{review['id']}?revision={revision}&include_custody=true"


def _custody_proof(review, state, revision=1):
    return {
        "id": review["id"],
        "revision": revision,
        "custody": {"state": state, "expires_at": review["expires_at"]},
        "review": None,
    }


async def test_exact_custody_keeps_admission_deadline_through_revision_and_cleanup(
    execution, monkeypatch
):
    from deeptutor.services.responsibility import study_review_ledger

    service, ledger, review, _, profile_path, profile = execution
    clock = SimpleNamespace(now=review["created_at"])
    monkeypatch.setattr(ledger, "_clock", lambda: clock.now)
    result = _publish_custody_fixture(ledger)
    action = ledger.action(
        "adult",
        "",
        review["id"],
        1,
        "request_changes",
        note="Private change request",
        command_id=str(uuid4()),
    )
    assert action["revision"] == 2
    _publish_custody_fixture(ledger)
    profile_path.write_text(json.dumps({**profile, "retention_days": 2}), encoding="utf-8")
    path = _custody_path(review)
    legacy = path.split("&")[0]
    download = legacy.replace("?revision", "/download?revision")
    clock.now = review["expires_at"] - 0.001
    async with _custody_client(service, monkeypatch) as client:
        for revision in (1, 2):
            live_path = _custody_path(review, revision)
            plain = await client.get(live_path.split("&")[0])
            live = await client.get(live_path)
            assert live.status_code == plain.status_code == 200
            assert live.headers["Cache-Control"] == "private, no-store"
            assert live.json() == {
                **_custody_proof(review, "available", revision),
                "review": plain.json(),
            }
            # The generated check question stays out of the result until the check is done.
            assert plain.json()["held_back"] == 1
            assert plain.json()["result"] == {**result, "questions": result["questions"][:-1]}
            assert plain.json()["latest_revision"] == 2
        assert (await client.get(download)).status_code == 200

        async def no_source(*args, **kwargs):
            pytest.fail("Expired reads must not look up a source")

        monkeypatch.setattr(service, "source", no_source)
        clock.now = review["expires_at"]
        miss = await client.get(_custody_path({"id": str(uuid4())}))
        for denied in (
            legacy,
            download,
            f"/api/study-reviews/commands/{'7e2dfbbc-94da-4ce9-8d5b-824b8241326c'}",
        ):
            response = await client.get(denied)
            assert response.status_code == miss.status_code == 404
            assert response.headers["Cache-Control"] == "private, no-store"
            assert "Chlorophyll" not in response.text
        assert (await client.get("/api/study-reviews?ready_only=true")).json() == {"items": []}
        assert (await client.get("/api/study-reviews/commands")).json() == {"items": []}
        assert (await client.get(path)).json() == _custody_proof(review, "expired_cleanup_pending")

        monkeypatch.setattr(study_review_ledger, "_RETIRE_BATCH", 1)
        assert ledger.retire_expired() == 2  # shared parent and first revision
        for revision in (1, 2):
            assert (await client.get(_custody_path(review, revision))).json() == _custody_proof(
                review, "expired_cleanup_pending", revision
            )
        assert ledger.retire_expired() == 1
        assert ledger.retire_expired() == 0
        reopened = study_review_ledger.StudyReviewLedger(ledger.path, clock=lambda: clock.now)
        monkeypatch.setattr(service.owner, "study_review_ledger", lambda: reopened)
        for revision in (1, 2):
            removed = await client.get(_custody_path(review, revision))
            assert removed.headers["Cache-Control"] == "private, no-store"
            assert removed.json() == _custody_proof(review, "expired_removed", revision)
        assert (await client.get(legacy)).status_code == 404
        assert (await client.get(download)).status_code == 404
        with closing(sqlite3.connect(ledger.path)) as raw:
            assert raw.execute(
                "SELECT expires_at, title, session_id, source, criteria, model "
                "FROM study_review_items WHERE id=?",
                (review["id"],),
            ).fetchone() == (review["expires_at"], "", "", "{}", "[]", "{}")
            assert (
                raw.execute(
                    "SELECT note, reason, draft, result FROM study_review_revisions WHERE id=?",
                    (review["id"],),
                ).fetchall()
                == [("", "", None, None)] * 2
            )


@pytest.mark.parametrize("mode", ["custody", "legacy", "download"])
async def test_exact_read_rechecks_expiry_after_awaited_source(execution, monkeypatch, mode):
    service, ledger, review, source, _, _ = execution
    _publish_custody_fixture(ledger)
    clock = SimpleNamespace(now=review["expires_at"] - 1)
    monkeypatch.setattr(ledger, "_clock", lambda: clock.now)
    checking, release = asyncio.Event(), asyncio.Event()

    async def read_source(*args, **kwargs):
        checking.set()
        await release.wait()
        return source

    monkeypatch.setattr(service, "source", read_source)
    path = _custody_path(review)
    if mode != "custody":
        path = path.split("&")[0]
    if mode == "download":
        path = path.replace("?revision", "/download?revision")
    async with _custody_client(service, monkeypatch) as client:
        pending = asyncio.create_task(client.get(path))
        await asyncio.wait_for(checking.wait(), timeout=5)
        clock.now = review["expires_at"]
        release.set()
        response = await pending
        assert response.headers["Cache-Control"] == "private, no-store"
        assert "Chlorophyll" not in response.text
        if mode == "custody":
            assert response.status_code == 200
            assert response.json() == _custody_proof(review, "expired_cleanup_pending")
        else:
            assert response.status_code == 404
            assert response.json() == {"detail": "This review is unavailable."}


async def test_custody_distinguishes_confirmed_withdrawal_and_conceals_denials(
    execution, monkeypatch
):
    from deeptutor.app.study_review_source import StudySourceUnavailable

    service, ledger, review, source, profile_path, profile = execution
    _publish_custody_fixture(ledger)
    member = profile["members"][0]
    profile_path.write_text(
        json.dumps({**profile, "members": [member, {**member, "account_id": "other"}]}),
        encoding="utf-8",
    )
    path = _custody_path(review)
    async with _custody_client(service, monkeypatch) as client:
        miss = await client.get(_custody_path({"id": str(uuid4())}))
        assert miss.status_code == 404
        for response in (
            await client.get(_custody_path(review, 2)),
            await client.get(_custody_path(review, 2**63)),
            await client.get(path, headers={"X-Fixture-Actor": "other"}),
            await client.get(path, headers={"X-Fixture-Workspace": "foreign"}),
        ):
            assert response.status_code == miss.status_code
            assert response.json() == miss.json()
            assert response.headers["Cache-Control"] == "private, no-store"
        missing_revision = await client.get(path.split("?")[0], params={"include_custody": "true"})
        assert missing_revision.status_code == 422 and "custody" not in missing_revision.json()

        source["digest"] = "d" * 64
        drift = await client.get(path)
        assert drift.json() == _custody_proof(review, "source_withdrawn")
        legacy = await client.get(path.split("&")[0])
        assert legacy.json()["status"] == "withdrawn"
        assert legacy.json()["title"] == review["title"]
        assert legacy.json()["result"] is None

        async def withdrawn(*args, **kwargs):
            raise StudySourceUnavailable("withdrawn")

        monkeypatch.setattr(service, "source", withdrawn)
        assert (await client.get(path)).json() == drift.json()

        async def unavailable(*args, **kwargs):
            raise StudySourceUnavailable("unavailable")

        monkeypatch.setattr(service, "source", unavailable)
        neutral = await client.get(path)
        assert neutral.status_code == miss.status_code
        assert neutral.json() == miss.json()

        source["digest"] = "c" * 64
        checking, release = asyncio.Event(), asyncio.Event()

        async def read_source(*args, **kwargs):
            checking.set()
            await release.wait()
            return source

        monkeypatch.setattr(service, "source", read_source)
        pending = asyncio.create_task(client.get(path))
        await asyncio.wait_for(checking.wait(), timeout=5)
        profile_path.write_text(json.dumps({**profile, "members": []}), encoding="utf-8")
        release.set()
        for response in (await pending, await client.get(path)):
            assert response.status_code == miss.status_code
            assert response.json() == miss.json()
            assert response.headers["Cache-Control"] == "private, no-store"


@pytest.mark.parametrize("sweep", [False, True], ids=["at-deadline", "after-sweep"])
@pytest.mark.parametrize("projection", ["ready", "recent", "receipt"])
async def test_metadata_projection_checks_lifetime_after_last_source(
    execution, monkeypatch, projection, sweep
):
    service, ledger, review, source, _, _ = execution
    clock = SimpleNamespace(now=review["created_at"] - 3)
    monkeypatch.setattr(ledger, "_clock", lambda: clock.now)
    survivors = []
    for session in ("older-live-chat", "newer-live-chat"):
        survivors.append(
            ledger.admit(
                "adult",
                "",
                str(uuid4()),
                {**review["source"], "session_id": session},
                session,
                review["criteria"],
                review["model"],
                retention_seconds=10 * 86400,
            )
        )
        clock.now += 1
    for _ in range(3):
        clock.now += 1
        _publish_custody_fixture(ledger)

    checked, release = asyncio.Event(), asyncio.Event()
    sessions = []
    pause_session = "chat-1" if projection == "receipt" else "newer-live-chat"

    async def read_source(workspace, session, **options):
        sessions.append(session)
        if session == pause_session:
            checked.set()
            await release.wait()
        return source

    monkeypatch.setattr(service, "source", read_source)
    paths = {
        "ready": "/api/study-reviews?ready_only=true",
        "recent": "/api/study-reviews/commands",
        "receipt": "/api/study-reviews/commands/7e2dfbbc-94da-4ce9-8d5b-824b8241326c",
    }
    async with _custody_client(service, monkeypatch) as client:
        path = paths[projection]
        pending = asyncio.create_task(client.get(path))
        await asyncio.wait_for(checked.wait(), timeout=5)
        try:
            assert sessions[0] == "chat-1"
            clock.now = review["expires_at"]
            if sweep:
                assert ledger.retire_expired() == 2
        finally:
            release.set()
        received = await pending
        fresh = await client.get(path)
        assert received.headers["Cache-Control"] == "private, no-store"
        assert (received.status_code, received.json()) == (fresh.status_code, fresh.json())
        if projection == "receipt":
            assert received.status_code == 404
            assert received.json() == {
                "detail": {
                    "code": "receipt_missing",
                    "message": "No saved review was found for this request.",
                }
            }
        else:
            assert received.status_code == 200
            assert [item["id"] for item in received.json()["items"]] == [
                row["id"] for row in reversed(survivors)
            ]


@pytest.mark.parametrize("sweep", [False, True], ids=["at-deadline", "after-sweep"])
@pytest.mark.parametrize("pause_at", ["review-source", "work-inbox"])
async def test_continue_projection_checks_review_lifetime_after_work(
    execution, monkeypatch, tmp_path, pause_at, sweep
):
    from deeptutor.api.routers import continue_targets, study_reviews
    from deeptutor.services.session.resume_places import ResumePlaces

    service, ledger, review, source, _, _ = execution
    clock = SimpleNamespace(now=review["created_at"])
    monkeypatch.setattr(ledger, "_clock", lambda: clock.now)
    _publish_custody_fixture(ledger)
    places = ResumePlaces(tmp_path / "continue.sqlite3")
    places.keep("review", review["id"], revision=1, section="recap")
    checked, release = asyncio.Event(), asyncio.Event()

    async def read_source(*_args, **_options):
        if pause_at == "review-source":
            checked.set()
            await release.wait()
        return source

    async def list_sessions(**_options):
        return [
            {
                "id": "unrelated-chat",
                "title": "Unrelated chat",
                "updated_at": review["created_at"] - 2,
                "preferences": {"workspace_id": ""},
            }
        ]

    async def snapshot(_actor):
        return SimpleNamespace(
            records=[
                SimpleNamespace(
                    responsibility_id="unrelated-work",
                    title="Unrelated work",
                    state="queued",
                    updated_at=review["created_at"] - 1,
                )
            ]
        )

    async def inbox(*_args):
        if pause_at == "work-inbox":
            checked.set()
            await release.wait()
        return SimpleNamespace(items=[])

    app = _review_app(service, monkeypatch)
    app.include_router(continue_targets.router)
    app.dependency_overrides[study_reviews.require_auth] = lambda: SimpleNamespace(
        device_credential_id=None
    )
    app.state.application_container.responsibility_owner = SimpleNamespace(
        profile=object(), snapshot=snapshot, inbox=inbox
    )
    monkeypatch.setattr(continue_targets, "_capture", study_reviews._capture)
    monkeypatch.setattr(continue_targets, "_places", lambda: places)
    monkeypatch.setattr(continue_targets, "current_workspace_id", lambda: "")
    monkeypatch.setattr(
        continue_targets, "get_session_store", lambda: SimpleNamespace(list_sessions=list_sessions)
    )
    monkeypatch.setattr(service, "source", read_source)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Fixture-Actor": "adult"},
    ) as client:
        pending = asyncio.create_task(client.get("/api/continue"))
        await asyncio.wait_for(checked.wait(), timeout=5)
        try:
            clock.now = review["expires_at"]
            if sweep:
                assert ledger.retire_expired() == 2
        finally:
            release.set()
        received = await pending
        fresh = await client.get("/api/continue")
        assert received.headers["Cache-Control"] == "private, no-store"
        assert received.status_code == fresh.status_code == 200
        assert received.json() == fresh.json()
        assert [item["id"] for item in received.json()["items"]] == [
            "unrelated-work",
            "unrelated-chat",
        ]


# -- T7: heartbeat, restart closure, timeouts, budget, store lock, pilot keys, sweeps --


def _attempts(ledger, review_id):
    with closing(sqlite3.connect(ledger.path)) as raw:
        raw.row_factory = sqlite3.Row
        return [
            dict(row)
            for row in raw.execute(
                "SELECT * FROM study_review_attempts WHERE id=? ORDER BY started_at, rowid",
                (review_id,),
            ).fetchall()
        ]


def _usage(ledger):
    with closing(sqlite3.connect(ledger.path)) as raw:
        raw.row_factory = sqlite3.Row
        return [dict(row) for row in raw.execute("SELECT * FROM study_review_usage").fetchall()]


def _verification():
    return _receipt(
        {
            "source_supported": True,
            "checks": [{"index": 0, "status": "met", "detail": "Checked."}],
        }
    )


def _synthetic(ledger, monkeypatch, start):
    clock = SimpleNamespace(now=start)
    monkeypatch.setattr(ledger, "_clock", lambda: clock.now)
    return clock


async def _until(condition, seconds=5):
    async with asyncio.timeout(seconds):
        while not condition():
            await asyncio.sleep(0.005)


async def test_budget_constants_mirror_the_ledgers_od17_ceiling():
    """The app keeps no ceiling of its own: only the stage size is mirrored for its counters."""
    from deeptutor.app import study_review
    from deeptutor.services.responsibility import study_review_ledger

    assert study_review_ledger._MEMBER_TOKEN_CEILING == 61_440
    assert study_review._STAGE_TOKENS == study_review_ledger._MAX_STAGE_OUTPUT_TOKENS
    assert not hasattr(study_review, "_MEMBER_TOKEN_CEILING")  # one source of truth


async def test_heartbeat_renews_the_lease_through_a_200_second_draft_call(execution, monkeypatch):
    """AC-11: a call longer than the 180 s lease keeps its lease and finishes `ready`."""
    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    service._heartbeat_seconds = 0.01
    renewals, expiries = [], []
    real_renew = ledger.renew

    def renew(*args, **kwargs):
        clock.now += 60  # one synthetic heartbeat minute
        outcome = real_renew(*args, **kwargs)
        renewals.append(outcome)
        expiries.append(ledger.get("adult", "", review["id"], 1)["lease_expires_at"])
        return outcome

    monkeypatch.setattr(ledger, "renew", renew)
    entered, release = asyncio.Event(), asyncio.Event()

    async def complete(selection, text, instructions, schema):
        if "draft" in json.loads(text):
            return _verification()
        entered.set()
        await release.wait()
        return _receipt(_draft())

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    record = ledger.claim({("adult", "")})
    task = asyncio.create_task(service._work(record, ledger))
    await asyncio.wait_for(entered.wait(), 3)
    await _until(lambda: len(renewals) >= 3)
    assert ledger.claim({("adult", "")}) is None  # no second claim while the lease is live
    clock.now = record["created_at"] + 200
    release.set()
    await task
    assert renewals[:3] == ["renewed"] * 3 and expiries[0] < expiries[1] < expiries[2]
    assert ledger.get("adult", "", review["id"], 1)["status"] == "ready"
    assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == ["finished"]


async def test_a_busy_renewal_is_retried_at_the_next_tick_and_is_not_a_lost_lease(
    execution, monkeypatch, caplog
):
    """AC-60: `renew` raising a locked-database error once does not cancel the stage."""
    service, ledger, review, *_ = execution
    service._heartbeat_seconds = 0.01
    seen = []
    real_renew = ledger.renew

    def renew(*args, **kwargs):
        if not seen:
            seen.append("busy")
            raise sqlite3.OperationalError("database is locked")
        seen.append(real_renew(*args, **kwargs))
        return seen[-1]

    monkeypatch.setattr(ledger, "renew", renew)
    release = asyncio.Event()

    async def complete(selection, text, instructions, schema):
        if "draft" in json.loads(text):
            return _verification()
        await _until(lambda: len(seen) >= 3)
        await release.wait()
        return _receipt(_draft())

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    task = asyncio.create_task(service._work(ledger.claim({("adult", "")}), ledger))
    with caplog.at_level(logging.WARNING):
        await _until(lambda: len(seen) >= 3)
        release.set()
        await task
    assert seen[0] == "busy" and set(seen[1:]) == {"renewed"}
    assert ledger.get("adult", "", review["id"], 1)["status"] == "ready"
    assert not [r for r in caplog.records if getattr(r, "event", "") == "study_review.lease_lost"]


async def test_a_lost_lease_cancels_the_stage_writes_nothing_and_keeps_the_loop_polling(
    execution, monkeypatch, caplog
):
    """AC-40: `lost` cancels the stage; `_run` survives and claims the next review."""
    service, ledger, review, *_ = execution
    service._heartbeat_seconds = 0.01
    first_lease = {}
    real_renew = ledger.renew

    def renew(review_id, revision, lease_id, **kwargs):
        if review_id == review["id"]:
            first_lease.setdefault("id", lease_id)
            return "lost"
        return real_renew(review_id, revision, lease_id, **kwargs)

    monkeypatch.setattr(ledger, "renew", renew)
    calls = []

    async def complete(selection, text, instructions, schema):
        calls.append("draft" if "draft" not in json.loads(text) else "verify")
        if len(calls) == 1:
            await asyncio.Event().wait()  # the lost stage hangs until it is cancelled
        return _draft_or_check(text)

    def _draft_or_check(text):
        return _verification() if "draft" in json.loads(text) else _receipt(_draft())

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    with caplog.at_level(logging.WARNING):
        # Directly: `_work` returns normally, nothing is finished, checkpointed or settled.
        await asyncio.wait_for(service._work(ledger.claim({("adult", "")}), ledger), 3)
    assert [
        r.review_id for r in caplog.records if getattr(r, "event", "") == "study_review.lease_lost"
    ] == [review["id"]]
    held = ledger.get("adult", "", review["id"], 1)
    assert held["status"] == "working" and held["phase"] == "drafting"
    assert [a["ended_at"] for a in _attempts(ledger, review["id"])] == [None]
    assert [u["usage"] for u in _usage(ledger)] == [None]

    # Through the loop: a second queued review is claimed while the first lease stays held.
    second = ledger.admit(
        "adult",
        "",
        str(uuid4()),
        {k: review["source"][k] for k in review["source"]},
        "Second review",
        ["Explain the concept"],
        review["model"],
        retention_seconds=604800,
    )
    monkeypatch.setattr("deeptutor.app.study_review._POLL_SECONDS", 0.01)
    runner = asyncio.create_task(service._run())
    try:
        await _until(lambda: ledger.get("adult", "", second["id"], 1)["status"] == "ready")
        assert not runner.done()
    finally:
        runner.cancel()
        await asyncio.gather(runner, return_exceptions=True)


async def test_cancel_stops_the_heartbeat_and_closes_stopped_when_the_call_returns(
    execution, monkeypatch
):
    """AC-41 (first half): `stopping` ends renewal without cancelling; the return closes `stopped`."""
    service, ledger, review, *_ = execution
    service._heartbeat_seconds = 0.01
    outcomes = []
    real_renew = ledger.renew

    def renew(*args, **kwargs):
        outcomes.append(real_renew(*args, **kwargs))
        return outcomes[-1]

    monkeypatch.setattr(ledger, "renew", renew)
    entered, release, beat_ended = asyncio.Event(), asyncio.Event(), asyncio.Event()
    real_heartbeat = service._heartbeat

    async def heartbeat(*args):
        await real_heartbeat(*args)
        beat_ended.set()  # only a normal return gets here; a cancel or error would skip it

    monkeypatch.setattr(service, "_heartbeat", heartbeat)

    async def complete(selection, text, instructions, schema):
        entered.set()
        await release.wait()
        return _receipt(_draft())

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    task = asyncio.create_task(service._work(ledger.claim({("adult", "")}), ledger))
    await asyncio.wait_for(entered.wait(), 3)
    await _until(lambda: outcomes)
    assert ledger.action("adult", "", review["id"], 1, "cancel")["status"] == "stopping"
    await asyncio.wait_for(beat_ended.wait(), 3)  # the heartbeat saw `stopping` and returned
    assert outcomes.count("stopping") == 1 and outcomes[-1] == "stopping"  # no renewal after it
    assert not task.done()  # and the stage was not cancelled
    release.set()
    await task
    assert ledger.get("adult", "", review["id"], 1)["status"] == "cancelled"
    assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == ["stopped"]


async def test_cancel_with_a_call_that_times_out_closes_fenced_no_effect_and_holds_spend(
    execution, monkeypatch
):
    """AC-41 (second half) and AC-48: a timeout never leaves `stop_not_confirmed`."""
    service, ledger, review, *_ = execution
    monkeypatch.setattr("deeptutor.app.study_review._PROVIDER_SECONDS", 0.05)
    service._heartbeat_seconds = 0.01
    entered = asyncio.Event()

    async def complete(selection, text, instructions, schema):
        entered.set()
        await asyncio.Event().wait()

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    task = asyncio.create_task(service._work(ledger.claim({("adult", "")}), ledger))
    await asyncio.wait_for(entered.wait(), 3)
    ledger.action("adult", "", review["id"], 1, "cancel")
    await task
    assert ledger.get("adult", "", review["id"], 1)["status"] == "cancelled"
    (attempt,) = _attempts(ledger, review["id"])
    assert attempt["close_basis"] == "fenced_no_effect"
    assert [u["settled_at"] for u in _usage(ledger)] == [None]  # held, not settled


async def test_a_lease_that_lapses_under_a_live_stopping_call_is_stop_not_confirmed(
    execution, monkeypatch
):
    """AC-41: `stop_not_confirmed` only when the lease lapses while the executor has not returned."""
    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    service._heartbeat_seconds = 0.01
    entered, release = asyncio.Event(), asyncio.Event()

    async def complete(selection, text, instructions, schema):
        entered.set()
        await release.wait()
        return _receipt(_draft())

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    task = asyncio.create_task(service._work(ledger.claim({("adult", "")}), ledger))
    await asyncio.wait_for(entered.wait(), 3)
    ledger.action("adult", "", review["id"], 1, "cancel")
    clock.now += 181  # the lease lapses; a stopping lease is never renewed
    assert ledger.get("adult", "", review["id"], 1)["status"] == "stop_not_confirmed"
    release.set()
    await task


async def test_a_provider_timeout_fences_no_effect_holds_spend_and_the_next_claim_proceeds(
    execution, monkeypatch, caplog
):
    """AC-48: timeout means `queued/provider_unavailable`, never `stop_not_confirmed`."""
    service, ledger, review, *_ = execution
    monkeypatch.setattr("deeptutor.app.study_review._PROVIDER_SECONDS", 0.05)
    calls = []

    async def complete(selection, text, instructions, schema):
        calls.append(text)
        if len(calls) == 1:
            await asyncio.Event().wait()
        return _receipt(_draft()) if "draft" not in json.loads(text) else _verification()

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    with caplog.at_level(logging.INFO):
        await service._work(ledger.claim({("adult", "")}), ledger)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"]) == ("queued", "provider_unavailable")
    (attempt,) = _attempts(ledger, review["id"])
    assert attempt["close_basis"] == "fenced_no_effect" and attempt["ended_at"] is not None
    assert [u["settled_at"] for u in _usage(ledger)] == [None]
    closed = [r for r in caplog.records if getattr(r, "event", "") == "study_review.attempt_closed"]
    assert len(closed) == 1 and closed[0].close_basis == "fenced_no_effect"
    assert closed[0].failure_class == "provider_unavailable" and closed[0].stage == "draft"
    assert closed[0].reserved_tokens == 3072 and closed[0].settled_tokens == 0
    assert closed[0].review_id == review["id"] and closed[0].incarnation is None
    await service._work(ledger.claim({("adult", "")}), ledger)  # the next claim proceeds
    assert ledger.get("adult", "", review["id"], 1)["status"] == "ready"
    assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == [
        "fenced_no_effect",
        "finished",
    ]


async def test_restart_closes_the_old_attempt_and_the_next_claim_stamps_the_new_incarnation(
    execution, monkeypatch
):
    """AC-12 (loop): a new service closes the dead owner's attempt, holds spend, then finishes."""
    service, ledger, review, source, *_ = execution
    entered = asyncio.Event()

    async def hang(selection, text, instructions, schema):
        entered.set()
        await asyncio.Event().wait()

    service.engine = SimpleNamespace(complete_private_study_review=hang)
    await service.poll_once()
    assert service._incarnation == 1
    await asyncio.wait_for(entered.wait(), 3)
    service._running.cancel()  # the process dies mid-call: nothing is finished
    await asyncio.gather(service._running, return_exceptions=True)
    assert [a["owner_incarnation"] for a in _attempts(ledger, review["id"])] == [1]

    async def complete(selection, text, instructions, schema):
        return _verification() if "draft" in json.loads(text) else _receipt(_draft())

    restarted = type(service)(
        service._profile_path.parents[3],
        service.owner,
        service.access,
        None,
        SimpleNamespace(complete_private_study_review=complete),
    )
    monkeypatch.setattr(restarted, "source", service.source)
    monkeypatch.setattr(restarted, "assert_model", lambda _: None)
    await restarted.poll_once()
    assert restarted._incarnation == 2
    first, second = _attempts(ledger, review["id"])
    assert (first["close_basis"], first["owner_incarnation"]) == ("owner_restart", 1)
    assert second["owner_incarnation"] == 2
    assert [u["settled_at"] for u in _usage(ledger)][0] is None  # the dead attempt's spend is held
    await restarted._running
    assert ledger.get("adult", "", review["id"], 1)["status"] == "ready"


async def test_account_budget_stops_at_the_od17_ceiling_for_24_hours(
    execution, monkeypatch, caplog
):
    """AC-54: reservations stop at 61,440 tokens; the refused attempt is `failed/budget_exhausted`."""
    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    calls = []

    async def fail(selection, text, instructions, schema):
        calls.append(text)
        raise RuntimeError("provider down")

    service.engine = SimpleNamespace(complete_private_study_review=fail)

    async def attempt():
        record = ledger.claim({("adult", "")})
        assert record is not None
        await service._work(record, ledger)
        clock.now += 1
        return ledger.get("adult", "", review["id"], 1)

    for cycle in range(7):
        for _ in range(3):
            saved = await attempt()
            if saved["status"] == "failed" and saved["reason"] == "budget_exhausted":
                break
            if saved["status"] == "failed":
                break
        if saved["reason"] == "budget_exhausted":
            break
        assert ledger.action("adult", "", review["id"], 1, "retry")["status"] == "queued"
    assert (saved["status"], saved["reason"]) == ("failed", "budget_exhausted")
    assert len(calls) == 20 and ledger.reserved_tokens_24h("adult", "") == 61_440
    with caplog.at_level(logging.INFO):
        ledger.action("adult", "", review["id"], 1, "retry")
        saved = await attempt()
    assert saved["reason"] == "budget_exhausted" and len(calls) == 20
    refused = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.budget_exhausted"
    ]
    assert refused and refused[0].reserved_24h == 61_440
    assert "adult" not in refused[0].owner_hash and len(refused[0].owner_hash) == 16
    clock.now += 86_400  # the allowance renews
    ledger.action("adult", "", review["id"], 1, "retry")
    saved = await attempt()
    assert len(calls) == 21 and saved["reason"] != "budget_exhausted"


def _two_services(tmp_path, ledger, engine):
    from deeptutor.app.study_review import StudyReviewService

    class Access:
        def enabled(self):
            return True

        @contextmanager
        def current_account(self, owner, workspace, *, write):
            yield

    return [
        StudyReviewService(
            tmp_path,
            SimpleNamespace(study_review_ledger=lambda: ledger),
            Access(),
            None,
            engine,
        )
        for _ in range(2)
    ]


async def test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology(
    execution, monkeypatch, tmp_path, caplog
):
    """AC-53: the store lock keeps a second API process from stealing live leases."""
    service, ledger, review, *_ = execution
    monkeypatch.setattr("deeptutor.app.study_review._POLL_SECONDS", 0.01)
    entered, release, calls = asyncio.Event(), asyncio.Event(), []

    async def complete(selection, text, instructions, schema):
        calls.append(text)
        entered.set()
        await release.wait()
        return _verification() if "draft" in json.loads(text) else _receipt(_draft())

    engine = SimpleNamespace(complete_private_study_review=complete)
    first, second = _two_services(tmp_path, ledger, engine)
    for each in (first, second):
        monkeypatch.setattr(each, "source", service.source)
        monkeypatch.setattr(each, "assert_model", lambda _: None)
    polls = [0]
    real_poll = first.poll_once

    async def counted_poll():
        await real_poll()
        polls[0] += 1

    monkeypatch.setattr(first, "poll_once", counted_poll)
    first.start()
    try:
        await asyncio.wait_for(entered.wait(), 3)
        with caplog.at_level(logging.WARNING):
            second.start()
            second.start()
        assert second._worker is None
        assert [
            r for r in caplog.records if getattr(r, "event", "") == "study_review.store_locked"
        ].__len__() == 1
        assert second.availability_reason() == "unsupported_topology"
        assert first.availability_reason() == ""
        mark = polls[0]
        await _until(lambda: polls[0] >= mark + 2)  # whole polls of the lock holder pass
        assert len(calls) == 1  # no second draft call
        (attempt,) = _attempts(ledger, review["id"])
        assert attempt["ended_at"] is None
    finally:
        release.set()
        await first.close()
        await second.close()
    # Closing releases the lock: a later start takes it.
    third = _two_services(tmp_path, ledger, engine)[0]
    third.start()
    assert third._worker is not None and third._locked_out is False
    await third.close()


async def test_pilot_keys_default_to_the_safe_values_and_a_changed_file_is_logged_by_digest_only(
    execution, caplog
):
    """OD-6, FIRST_SLICE.md 5.5: `native_check` off, `due_notices` shadow, digest on change."""
    service, _, _, _, profile_path, profile = execution
    with caplog.at_level(logging.INFO):
        loaded = service.profile()
        assert (loaded.native_check, loaded.due_notices) == (False, "shadow")
        service.profile()  # unchanged: not logged again
        profile_path.write_text(
            json.dumps({**profile, "native_check": True, "due_notices": "visible"}),
            encoding="utf-8",
        )
        changed = service.profile()
    assert (changed.native_check, changed.due_notices) == (True, "visible")
    records = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.profile_loaded"
    ]
    assert [(r.native_check, r.due_notices, r.members) for r in records] == [
        (False, "shadow", 1),
        (True, "visible", 1),
    ]
    assert records[0].digest != records[1].digest and len(records[1].digest) == 64
    assert all("adult" not in r.getMessage() and "adult" not in str(r.__dict__) for r in records)
    for invalid in ({"native_check": "yes"}, {"due_notices": "loud"}, {"extra": 1}):
        profile_path.write_text(json.dumps({**profile, **invalid}), encoding="utf-8")
        assert service.profile() is None


def _controlled_access():
    class Access:
        denied: dict = {}

        def enabled(self):
            return True

        @contextmanager
        def current_account(self, owner, workspace, *, write):
            if code := self.denied.get((owner, workspace)):
                raise AccessError(code)
            yield

    return Access()


def _admit_second(ledger, review):
    return ledger.admit(
        "adult",
        "",
        str(uuid4()),
        review["source"],
        "Second review",
        ["Explain the concept"],
        review["model"],
        retention_seconds=604800,
    )


@pytest.mark.parametrize(
    "cause, access_code, expected",
    [
        ("profile_removed", None, "profile_removed"),
        ("account_disabled", "access_denied", "access_denied"),
        ("learning_policy_applied", "access_denied", "access_denied"),
        ("workspace_archived", "access_denied", "access_denied"),
    ],
)
async def test_the_poll_that_observes_a_revocation_fences_without_an_attempt_row(
    execution, caplog, cause, access_code, expected
):
    """AC-8 (loop): no attempt row, no `attempts` increment, `revocation_observed` logged."""
    service, ledger, review, _, profile_path, profile = execution
    service.access = _controlled_access()
    ledger.action("adult", "", review["id"], 1, "cancel")
    await service.poll_once()  # baseline: the member is listed and allowed
    queued = _admit_second(ledger, review)
    if access_code is None:
        profile_path.write_text(json.dumps({**profile, "members": []}), encoding="utf-8")
    else:
        service.access.denied = {("adult", ""): access_code}
    with caplog.at_level(logging.INFO):
        await service.poll_once()
    fenced = ledger.get("adult", "", queued["id"], 1)
    assert fenced["status"] == "blocked" and fenced["attempts"] == 0
    assert _attempts(ledger, queued["id"]) == []
    observed = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.revocation_observed"
    ]
    assert [r.cause for r in observed] == [expected]
    assert observed[0].observed_at > 0 and len(observed[0].owner_hash) == 16
    assert "adult" not in observed[0].owner_hash
    await service.poll_once()  # the same denial is not logged twice
    assert (
        len(
            [
                r
                for r in caplog.records
                if getattr(r, "event", "") == "study_review.revocation_observed"
            ]
        )
        == 1
    )


async def test_a_transient_access_error_excludes_the_claim_but_does_not_fence(execution):
    service, ledger, review, *_ = execution
    service.access = _controlled_access()
    service.access.denied = {("adult", ""): "native_source_unavailable"}
    await service.poll_once()
    held = ledger.get("adult", "", review["id"], 1)
    assert held["status"] == "queued" and held["attempts"] == 0
    assert _attempts(ledger, review["id"]) == []


async def test_a_recorded_minor_is_refused_by_the_actor_the_work_and_the_loop(
    execution, monkeypatch, caplog
):
    """AC-50 (loop), OD-22: age below 18 is refused everywhere; no age is admitted."""
    from deeptutor.app.study_review import PilotUnavailable

    service, ledger, review, *_ = execution
    service.access = _controlled_access()
    proof = SimpleNamespace(principal_id="adult", workspace_id="")
    monkeypatch.setattr(service.access, "current", lambda proof, *, write: _scope(), raising=False)

    @contextmanager
    def _scope():
        yield SimpleNamespace(archived=False)

    service._age_refused = lambda account: account == "adult"
    with pytest.raises(PilotUnavailable), service.actor(proof):
        pytest.fail("A recorded minor must not enter")
    with (
        pytest.raises(PilotUnavailable),
        service._current({"owner_id": "adult", "workspace_id": "", "model": review["model"]}),
    ):
        pytest.fail("In-flight work of a recorded minor must stop")
    with caplog.at_level(logging.INFO):
        await service.poll_once()
    fenced = ledger.get("adult", "", review["id"], 1)
    assert fenced["status"] == "blocked" and fenced["attempts"] == 0
    assert _attempts(ledger, review["id"]) == []
    observed = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.revocation_observed"
    ]
    assert [r.cause for r in observed] == ["age_refused"]
    # With the recorded age removed the member is admitted again (attestation is an operator step).
    service._age_refused = lambda account: False
    with service.actor(proof) as (_, member):
        assert member.account_id == "adult"


async def test_the_default_age_check_refuses_a_recorded_minor_and_admits_a_missing_age(monkeypatch):
    from deeptutor.app.learning_offers import recorded_age_refused
    from deeptutor.multi_user import identity

    records = {
        "minor": {"learner_profile": {"age": 16}},
        "adult": {"learner_profile": {"age": 18}},
        "unrecorded": {"learner_profile": {"grade_level": "10"}},
        "no-profile": {},
        "malformed": {"learner_profile": {"age": "17"}},
        "flag": {"learner_profile": {"age": True}},
    }
    monkeypatch.setattr(
        identity,
        "read_current_native_record",
        lambda account: (account, records[account]) if account in records else None,
    )
    refused = {name: recorded_age_refused(name) for name in (*records, "absent")}
    assert refused == {
        "minor": True,
        "adult": False,
        "unrecorded": False,
        "no-profile": False,
        "malformed": True,
        "flag": True,
        "absent": False,
    }

    def unreadable(account):
        raise identity.NativeIdentityStorageError("native_identity_unavailable")

    monkeypatch.setattr(identity, "read_current_native_record", unreadable)
    assert recorded_age_refused("minor") is False  # access.current fails closed on the same record


async def test_a_failing_step_is_logged_and_does_not_stop_the_other_steps_or_the_claim(
    execution, monkeypatch, caplog
):
    service, ledger, review, *_ = execution
    service.access = _controlled_access()
    service.engine = SimpleNamespace(
        complete_private_study_review=lambda *a: pytest.fail("not reached")
    )
    calls = []

    def broken(*args, **kwargs):
        calls.append("release")
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(ledger, "release_due_notices", broken)
    monkeypatch.setattr(ledger, "retire_expired", lambda **kwargs: calls.append("retire") or 0)
    with caplog.at_level(logging.WARNING):
        await service.poll_once()
    assert calls == ["retire", "release"]
    assert any("step release failed" in r.getMessage() for r in caplog.records)
    assert service._running is not None  # the claim still happened
    service._running.cancel()
    await asyncio.gather(service._running, return_exceptions=True)
    assert len(_attempts(ledger, review["id"])) == 1


async def test_availability_reasons_are_reported_once_per_change_and_never_swallowed(
    execution, caplog
):
    """FIRST_SLICE.md 6.6: the loop logs the reason instead of swallowing `ProfileError`."""
    from deeptutor.services.responsibility.config import ProfileError
    from deeptutor.services.responsibility.study_review_errors import (
        StudyReviewConflict,
        StudyReviewUnavailable,
    )

    service, ledger, *_ = execution
    service.access = _controlled_access()
    failure = {"error": ProfileError("unsupported_topology")}

    def study_review_ledger():
        if failure["error"] is not None:
            raise failure["error"]
        return ledger

    service.owner = SimpleNamespace(study_review_ledger=study_review_ledger)
    expected = [
        (ProfileError("unsupported_topology"), "unsupported_topology"),
        (ProfileError("unsupported_sqlite_runtime"), "unsupported_sqlite_runtime"),
        (ProfileError("unsupported_storage_path"), "unsupported_storage"),
        (StudyReviewConflict("Incompatible study review store"), "store_incompatible"),
        (StudyReviewUnavailable("store_busy"), "store_busy"),
        (StudyReviewUnavailable("upgrade_copy_failed"), "store_busy"),
    ]
    with caplog.at_level(logging.WARNING):
        for error, reason in expected:
            failure["error"] = error
            assert service.availability_reason() == reason
            await service.poll_once()
            await service.poll_once()  # unchanged: logged once
    logged = [
        r.reason for r in caplog.records if getattr(r, "event", "") == "study_review.availability"
    ]
    assert logged == [
        "unsupported_topology",
        "unsupported_sqlite_runtime",
        "unsupported_storage",
        "store_incompatible",
        "store_busy",
    ]
    failure["error"] = None
    assert service.availability_reason() == ""
    service.access.enabled = lambda: False
    assert service.availability_reason() == "auth_disabled"


async def test_owner_hash_is_a_keyed_stable_pseudonym_and_the_key_is_private(tmp_path):
    from deeptutor.app.study_review import StudyReviewService

    service = StudyReviewService(tmp_path, None, None, None, None)
    restrict_fixture_directory(service._key_path.parent)
    digest = service.owner_hash("adult")
    assert len(digest) == 16 and int(digest, 16) >= 0 and "adult" not in digest
    assert service.owner_hash("adult") == digest != service.owner_hash("neighbor")
    key = service._key_path
    assert len(key.read_bytes()) == 32
    assert_private_file(key)
    again = StudyReviewService(tmp_path, service.owner, service.access, None, None)
    assert again.owner_hash("adult") == digest  # stable across restarts
    elsewhere = StudyReviewService(tmp_path / "other", service.owner, service.access, None, None)
    assert elsewhere.owner_hash("adult") == elsewhere.owner_hash("adult") != digest


def _admit_for(ledger, owner, review):
    return ledger.admit(
        owner,
        "",
        str(uuid4()),
        review["source"],
        f"Review for {owner}",
        ["Explain the concept"],
        review["model"],
        retention_seconds=604800,
    )


async def test_erasure_waits_for_two_observations_a_day_apart_and_logs_a_pseudonym(
    execution, monkeypatch, caplog
):
    """AC-58 (loop): an owner is erased on the first sweep 24 h after it first vanished."""
    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    service._clock = lambda: clock.now
    accounts = {"adult", "neighbor", "third"}
    for owner in ("neighbor", "third"):
        _admit_for(ledger, owner, review)
    service._native_record = lambda owner: (owner, {}) if owner in accounts else None
    assert await service.erasure_sweep(ledger) == []

    accounts.discard("neighbor")
    assert await service.erasure_sweep(ledger) == []  # first absence only records
    clock.now += 86_400 - 1
    assert await service.erasure_sweep(ledger) == []
    clock.now += 1
    with caplog.at_level(logging.INFO):
        assert await service.erasure_sweep(ledger) == ["neighbor"]
    assert ledger.known_owners() == ["adult", "third"]
    erased = [r for r in caplog.records if getattr(r, "event", "") == "study_review.erased"]
    assert len(erased) == 1 and erased[0].rows > 0
    assert erased[0].owner_hash == service.owner_hash("neighbor")
    assert "neighbor" not in str(erased[0].__dict__) and "neighbor" not in erased[0].getMessage()


async def test_a_users_file_replaced_by_an_empty_one_suspends_erasure(
    execution, monkeypatch, caplog
):
    """AC-58 (loop): too many owners vanishing at once erases nothing and logs at ERROR."""
    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    for owner in ("neighbor", "third"):
        _admit_for(ledger, owner, review)
    service._native_record = lambda owner: None  # `{}` after a misdirected home
    for _ in range(2):
        with caplog.at_level(logging.ERROR):
            assert await service.erasure_sweep(ledger) == []
        clock.now += 86_401
    assert ledger.known_owners() == ["adult", "neighbor", "third"]
    suspended = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.erasure_suspended"
    ]
    assert len(suspended) == 2
    assert (suspended[0].absent_owners, suspended[0].known_owners) == (3, 3)
    # Suspension recorded nothing: once the file is right again, no owner is a candidate.
    service._native_record = lambda owner: (owner, {})
    assert await service.erasure_sweep(ledger) == []
    with closing(sqlite3.connect(ledger.path)) as raw:
        assert (
            raw.execute("SELECT count(*) FROM study_review_erasure_candidates").fetchone()[0] == 0
        )


async def test_an_unreadable_account_store_is_no_observation_for_erasure(execution, monkeypatch):
    from deeptutor.multi_user import identity

    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    _admit_for(ledger, "neighbor", review)

    def unreadable(owner):
        raise identity.NativeIdentityStorageError("native_identity_unavailable")

    service._native_record = unreadable
    for _ in range(3):
        assert await service.erasure_sweep(ledger) == []
        clock.now += 86_401
    assert ledger.known_owners() == ["adult", "neighbor"]


async def test_owners_already_seen_absent_do_not_keep_suspending_later_erasure(
    execution, monkeypatch, caplog
):
    """The suspension rule counts owners that became absent in this sweep (FIRST_SLICE.md 8.6)."""
    service, ledger, review, *_ = execution
    clock = _synthetic(ledger, monkeypatch, review["created_at"] + 1)
    owners = [f"owner-{n:02d}" for n in range(25)]
    for owner in owners:
        _admit_for(ledger, owner, review)
    accounts = {"adult", *owners}
    service._native_record = lambda owner: (owner, {}) if owner in accounts else None

    async def sweep_all():
        erased = []
        for _ in range(2):  # 26 owners: two pages of at most 32 are one pass
            erased += await service.erasure_sweep(ledger)
        return erased

    accounts -= {"owner-01", "owner-02"}  # two vanish together: not above max(2, 10 %)
    assert await sweep_all() == []
    clock.now += 86_401
    accounts -= {"owner-03", "owner-04"}  # two more, a day later; the first two stay absent
    with caplog.at_level(logging.ERROR):
        erased = await sweep_all()
    assert sorted(set(erased)) == ["owner-01", "owner-02"]
    assert not [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.erasure_suspended"
    ]
    clock.now += 86_401
    assert sorted(set(await sweep_all())) == ["owner-03", "owner-04"]


async def test_expiry_calls_retire_expired_without_a_native_event_callback(execution, monkeypatch):
    """B3 review M1 / AC-64: expiry never looks at Practice itself; the resolver does."""
    service, ledger, *_ = execution
    seen = []
    monkeypatch.setattr(ledger, "retire_expired", lambda **kwargs: seen.append(kwargs) or 0)
    assert await service._retire_expired(ledger) == 0
    assert seen == [{}]


def test_no_product_code_passes_a_native_event_callback_to_the_ledger():
    """FINAL F5: the ledger's callback path is test-only; products settle through the port (AC-64)."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    users = [
        path.relative_to(root).as_posix()
        for package in ("deeptutor", "deeptutor_cli")
        for path in (root / package).rglob("*.py")
        if path.name != "study_review_ledger.py"  # the definition and its docstring
        and "native_event=" in path.read_text(encoding="utf-8")
    ]
    assert users == []


async def test_the_crash_hook_is_a_no_op_by_default(execution):
    service, *_ = execution
    assert [service._crash(label) for label in ("after_tx1", "after_practice", "after_tx2")] == [
        None,
        None,
        None,
    ]


# -- AC-48 (amended): bounded automatic requeue after a provider timeout --


def _withdrawn(*_args, **_kwargs):
    from deeptutor.app.study_review_source import StudySourceUnavailable

    raise StudySourceUnavailable("withdrawn")


async def _poll_and_finish(service):
    """One poll, then wait for the stage it started (a poll never waits for provider work)."""
    await service.poll_once()
    if service._running is not None:
        await service._running


async def _first_timeout(service, ledger, review, monkeypatch):
    monkeypatch.setattr("deeptutor.app.study_review._PROVIDER_SECONDS", 0.05)
    calls = []

    async def hang(selection, text, instructions, schema):
        calls.append(text)
        await asyncio.Event().wait()

    service.engine = SimpleNamespace(complete_private_study_review=hang)
    await _poll_and_finish(service)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"]) == ("queued", "provider_unavailable")
    return calls


async def test_provider_timeouts_requeue_below_three_attempts_then_fail_retryably(
    execution, monkeypatch, caplog
):
    """AC-48 (a): attempts 1, 2 and 3 of one cycle, then an explicit learner retry."""
    service, ledger, review, *_ = execution
    monkeypatch.setattr("deeptutor.app.study_review._PROVIDER_SECONDS", 0.05)
    calls = []

    async def hang(selection, text, instructions, schema):
        calls.append(text)
        await asyncio.Event().wait()

    service.engine = SimpleNamespace(complete_private_study_review=hang)
    states = []
    with caplog.at_level(logging.INFO):
        for _ in range(3):
            await _poll_and_finish(service)  # each poll rechecks access, then claims and times out
            saved = ledger.get("adult", "", review["id"], 1)
            states.append((saved["status"], saved["reason"], saved["attempts"]))
    assert states == [
        ("queued", "provider_unavailable", 1),
        ("queued", "provider_unavailable", 2),
        ("failed", "provider_unavailable", 3),
    ]
    attempts = _attempts(ledger, review["id"])
    assert [a["close_basis"] for a in attempts] == ["fenced_no_effect"] * 3
    assert [u["settled_at"] for u in _usage(ledger)] == [None, None, None]  # held, not settled
    assert len(calls) == 3
    await service.poll_once()  # no automatic claim after attempt 3
    assert service._running is None and len(calls) == 3
    assert ledger.get("adult", "", review["id"], 1)["status"] == "failed"

    # The learner's explicit retry starts a new cycle; held usage still counts toward the ceiling.
    assert ledger.action("adult", "", review["id"], 1, "retry")["status"] == "queued"

    async def complete(selection, text, instructions, schema):
        return _verification() if "draft" in json.loads(text) else _receipt(_draft())

    service.engine = SimpleNamespace(complete_private_study_review=complete)
    await _poll_and_finish(service)
    assert ledger.get("adult", "", review["id"], 1)["status"] == "ready"
    assert ledger.reserved_tokens_24h("adult") == 5 * 3072  # three held plus the two new stages
    said = " ".join(
        r.getMessage() + " ".join(str(v) for v in vars(r).values()) for r in caplog.records
    )
    assert "billed" not in said and "provider stopped" not in said


async def test_a_stop_after_a_timeout_bars_the_next_attempt(execution, monkeypatch):
    """AC-48 (b), stop: the requeued revision becomes `cancelled` and no attempt starts."""
    service, ledger, review, *_ = execution
    calls = await _first_timeout(service, ledger, review, monkeypatch)
    assert ledger.action("adult", "", review["id"], 1, "cancel")["status"] == "cancelled"
    await _poll_and_finish(service)
    assert service._running is None and len(calls) == 1
    assert len(_attempts(ledger, review["id"])) == 1
    assert [u["settled_at"] for u in _usage(ledger)] == [None]  # held stays held


@pytest.mark.parametrize("execution", ["legacy", "canonical"], indirect=True)
async def test_a_denial_after_a_timeout_fences_without_a_new_attempt_row(execution, monkeypatch):
    """AC-48 (b), denial: the poll's access recheck fences before any claim."""
    service, ledger, review, *_ = execution
    calls = await _first_timeout(service, ledger, review, monkeypatch)
    service.access = _controlled_access()
    service.access.denied = {("adult", ""): "access_denied"}
    await _poll_and_finish(service)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["attempts"]) == ("blocked", 1)
    assert len(_attempts(ledger, review["id"])) == 1 and len(calls) == 1
    assert [u["settled_at"] for u in _usage(ledger)] == [None]


@pytest.mark.parametrize("execution", ["legacy", "canonical"], indirect=True)
async def test_a_withdrawn_source_after_a_timeout_starts_no_provider_attempt(
    execution, monkeypatch
):
    """AC-48 (b), withdrawal: the source check precedes any reservation and any provider call."""
    service, ledger, review, *_ = execution
    calls = await _first_timeout(service, ledger, review, monkeypatch)
    monkeypatch.setattr(service, "source", _withdrawn)
    await _poll_and_finish(service)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"]) == ("blocked", "access_changed")
    assert len(calls) == 1 and len(_usage(ledger)) == 1  # no call, no new reservation
    # H1: the already-created local claim closes `fenced`, never `finished` (completed work)
    assert saved["attempts"] == 2
    assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == [
        "fenced_no_effect",
        "fenced",
    ]


def _digest_changed(source):
    async def read_source(workspace, session_id, **options):
        return {**source, "digest": "d" * 64}

    return read_source


def _unreadable(*_args, **_kwargs):
    from deeptutor.app.study_review_source import StudySourceUnavailable

    raise StudySourceUnavailable("unavailable")


@pytest.mark.parametrize("change", ["withdrawn", "digest_changed"])
async def test_a_withdrawn_source_closes_the_claim_blocked_and_is_never_claimed_again(
    execution, monkeypatch, caplog, change
):
    """AC-48 (b), H1: zero new dispatches and reservations once a withdrawal is detected; the
    claim closes `fenced`, publishes nothing, is reported apart from provider attempts and
    usage, and neither later polls nor the learner's `retry` re-claim the withdrawn source."""
    service, ledger, review, source, *_ = execution
    calls = await _first_timeout(service, ledger, review, monkeypatch)
    caplog.clear()  # Assertions below concern the claim following the timeout.
    monkeypatch.setattr(
        service, "source", _withdrawn if change == "withdrawn" else _digest_changed(source)
    )
    reservations = []
    real_reserve = ledger.reserve_usage_result
    monkeypatch.setattr(
        ledger,
        "reserve_usage_result",
        lambda *args, **kwargs: reservations.append(args) or real_reserve(*args, **kwargs),
    )
    with caplog.at_level(logging.INFO):
        await _poll_and_finish(service)
        for _ in range(3):  # later polls do not re-claim the withdrawn source
            await _poll_and_finish(service)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"], saved["attempts"]) == ("blocked", "access_changed", 2)
    assert saved.get("result") is None  # no result published
    assert reservations == [] and len(calls) == 1 and len(_usage(ledger)) == 1
    assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == [
        "fenced_no_effect",
        "fenced",
    ]
    closed = [r for r in caplog.records if getattr(r, "event", "") == "study_review.attempt_closed"]
    assert [(r.close_basis, r.reserved_tokens) for r in closed] == [("fenced", 0)]
    # The learner's retry is refused while the withdrawal stands, and nothing is claimed.
    async with _custody_client(service, monkeypatch) as client:
        retry = await client.post(
            f"/api/study-reviews/{review['id']}/action", json={"revision": 1, "action": "retry"}
        )
    assert retry.status_code == 404
    await _poll_and_finish(service)
    assert len(_attempts(ledger, review["id"])) == 2 and len(calls) == 1
    # Reported apart: the claim made no provider dispatch; the timed-out attempt holds usage.
    executor = ledger.operator_counts(0, time.time() + 60)["executor"]
    assert executor["claims_closed_without_provider_dispatch"] == 1
    assert executor["provider_attempts"] == 1
    assert (
        executor["reserved_output_tokens_settled"],
        executor["reserved_output_tokens_held"],
    ) == (
        0,
        3072,
    )
    assert executor["attempts_by_close_basis"] == {"fenced_no_effect": 1, "fenced": 1}


async def test_an_unreadable_source_is_no_withdrawal_and_keeps_its_disposition(
    execution, monkeypatch
):
    """AC-48 (b): a source read that fails without a definitive withdrawal dispatches nothing
    and keeps its S1 disposition; it is not closed or reported as a withdrawal."""
    service, ledger, review, *_ = execution
    calls = await _first_timeout(service, ledger, review, monkeypatch)
    monkeypatch.setattr(service, "source", _unreadable)
    await _poll_and_finish(service)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"]) == ("blocked", "access_changed")
    assert len(calls) == 1 and len(_usage(ledger)) == 1
    assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == [
        "fenced_no_effect",
        "finished",
    ]
    executor = ledger.operator_counts(0, time.time() + 60)["executor"]
    assert executor["claims_closed_without_provider_dispatch"] == 1  # keyed on no reservation


async def test_an_exhausted_allowance_after_a_timeout_fails_budget_exhausted_without_a_call(
    execution, monkeypatch, caplog
):
    """AC-48 (b), allowance: the held reservation of the timeout counts toward the ceiling."""
    service, ledger, review, *_ = execution
    from deeptutor.services.responsibility import study_review_ledger

    monkeypatch.setattr(study_review_ledger, "_MEMBER_TOKEN_CEILING", 3072)
    calls = await _first_timeout(service, ledger, review, monkeypatch)
    with caplog.at_level(logging.INFO):
        await _poll_and_finish(service)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"]) == ("failed", "budget_exhausted")
    assert len(calls) == 1 and len(_usage(ledger)) == 1
    assert [r for r in caplog.records if getattr(r, "event", "") == "study_review.budget_exhausted"]


# -- AC-65 (loop part): one account-wide allowance, refusal reasons kept apart --


def _account_profile(execution, monkeypatch, members):
    service, ledger, review, source, profile_path, profile = execution
    selection = {"profile_id": "pilot", "model_id": "qualified"}
    rows = [
        {"account_id": a, "workspace_id": w, "adult_confirmed": True, **selection}
        for a, w in members
    ]
    profile_path.write_text(json.dumps({**profile, "members": rows}), encoding="utf-8")
    service.access = _controlled_access()

    async def read_source(workspace, session_id, **options):
        return source

    monkeypatch.setattr(service, "source", read_source)
    reviews = {}
    for account, workspace in members:
        reviews[(account, workspace)] = ledger.admit(
            account,
            workspace,
            str(uuid4()),
            review["source"],
            f"Review {account} {workspace}",
            ["Explain the concept"],
            review["model"],
            retention_seconds=604800,
        )
    return reviews


async def test_two_workspaces_of_one_account_share_one_allowance_in_the_loop(
    execution, monkeypatch, caplog
):
    """AC-65: the refused attempt fails `budget_exhausted` in the workspace that reserved."""
    service, ledger, first, *_ = execution
    from deeptutor.services.responsibility import study_review_ledger

    ledger.action("adult", "", first["id"], 1, "cancel")
    monkeypatch.setattr(study_review_ledger, "_MEMBER_TOKEN_CEILING", 2 * 3072)
    reviews = _account_profile(
        execution, monkeypatch, [("adult", "ws-a"), ("adult", "ws-b"), ("other", "ws-c")]
    )
    calls = []

    async def fail(selection, text, instructions, schema):
        calls.append(text)
        raise RuntimeError("provider down")

    service.engine = SimpleNamespace(complete_private_study_review=fail)

    async def run(scope):
        record = ledger.claim({scope})
        assert record is not None
        await service._work(record, ledger)
        saved = ledger.get(*scope, reviews[scope]["id"], 1)
        return saved["status"], saved["reason"]

    a, b, other = ("adult", "ws-a"), ("adult", "ws-b"), ("other", "ws-c")
    assert await run(a) == ("queued", "provider_unavailable")
    assert await run(b) == ("queued", "provider_unavailable")  # the second stage, other workspace
    assert ledger.reserved_tokens_24h("adult") == 2 * 3072  # one allowance, two workspaces
    with caplog.at_level(logging.INFO):
        assert await run(a) == ("failed", "budget_exhausted")  # in the workspace that asked
    assert len(calls) == 2  # the refused attempt never reached the provider
    refused = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.budget_exhausted"
    ]
    assert len(refused) == 1 and refused[0].reserved_24h == 2 * 3072
    assert await run(b) == ("failed", "budget_exhausted")  # the same account in any workspace
    assert ledger.get(*b, reviews[b]["id"], 1)["workspace_id"] == "ws-b"  # data stays per workspace
    assert ledger.get("adult", "ws-a", reviews[b]["id"], 1) is None
    assert await run(other) == ("queued", "provider_unavailable")  # another account is independent
    assert len(calls) == 3
    assert {u["settled_at"] for u in _usage(ledger)} == {None}  # held reservations all count


@pytest.mark.parametrize("reason", ["lost", "duplicate"])
async def test_a_lost_lease_or_duplicate_reservation_is_a_fence_never_a_budget_refusal(
    execution, monkeypatch, caplog, reason
):
    """AC-65: near the ceiling, `lost` and `duplicate` end `blocked/run_fenced` without the log."""
    service, ledger, review, *_ = execution
    from deeptutor.services.responsibility import study_review_ledger

    monkeypatch.setattr(study_review_ledger, "_MEMBER_TOKEN_CEILING", 3072)
    monkeypatch.setattr(ledger, "reserve_usage_result", lambda *args: reason)
    service.engine = SimpleNamespace(
        complete_private_study_review=lambda *a: pytest.fail("a refused lease must not call")
    )
    with caplog.at_level(logging.INFO):
        await service._work(ledger.claim({("adult", "")}), ledger)
    saved = ledger.get("adult", "", review["id"], 1)
    assert (saved["status"], saved["reason"]) == ("blocked", "run_fenced")
    assert not [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.budget_exhausted"
    ]
