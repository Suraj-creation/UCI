from __future__ import annotations

import asyncio
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import json
import re
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
import httpx
import pytest

from deeptutor.runtime.turn_engine import TurnEngine

pytestmark = pytest.mark.asyncio


async def test_private_completion_resolves_pinned_model_without_chat_tools(monkeypatch):
    from deeptutor.services.llm import factory
    from deeptutor.services.model_selection import runtime
    from deeptutor.services.session.turns import model_selection

    selection = {"profile_id": "pilot-provider", "model_id": "pilot-model"}
    config = object()
    calls = []
    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", lambda value: value)
    monkeypatch.setattr(runtime, "resolve_llm_config_for_selection", lambda value: config)

    async def complete(resolved, prompt, **kwargs):
        calls.append((resolved, prompt, kwargs))
        return SimpleNamespace(content="{}", finish_reason="stop", usage={})

    monkeypatch.setattr(factory, "complete_with_config_receipt", complete)

    response = await TurnEngine().complete_private_study_review(
        selection, "Selected text only", "Write a source-grounded review"
    )

    assert response.content == "{}"
    assert calls == [
        (
            config,
            "Selected text only",
            {
                "system_prompt": "Write a source-grounded review",
                "max_retries": 0,
                "max_tokens": 3072,
                "allow_image_fallback": False,
            },
        )
    ]


@pytest.fixture
def execution(tmp_path, monkeypatch):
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

    async def complete(selection, text, instructions):
        payload = json.loads(text)
        calls.append((payload, instructions))
        assert [row["id"] for row in payload["messages"]] == [5]
        if "draft" not in payload:
            return _receipt(_draft())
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
        "adult", "", str(uuid4()), pin, "Review chlorophyll", ["Use the question"],
        chat_review["model"], retention_seconds=604800,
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

    async def complete(selection, text, instructions):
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
            assert exact.json() == {**_custody_proof(review, "available"), "review": projected}
            download = await client.get(f"/api/study-reviews/{review['id']}/download?revision=1")
            assert download.status_code == 200
            assert "Source passage 1: Chlorophyll absorbs light." in download.text


async def test_revocation_during_verification_prevents_publication(execution):
    service, ledger, review, _, profile_path, profile = execution
    verifying = asyncio.Event()
    release = asyncio.Event()

    async def complete(selection, text, instructions):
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

    async def complete(selection, text, instructions):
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

    async def complete(selection, text, instructions):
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

    async def complete(selection, text, instructions):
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
            assert plain.json()["result"] == result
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
