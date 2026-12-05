"""Admit, recover and stop one research connection without any search or model call.

Every case runs on a real SQLite conversation store and the canonical review ledger through the
real router. The research client and the completion engine count their calls and fail them.
"""

from __future__ import annotations

from contextlib import asynccontextmanager, closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import re
import shutil
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
import pytest
import pytest_asyncio

from deeptutor.api.routers import study_reviews
from deeptutor.app import research_connection as research
from deeptutor.app.study_review import PilotUnavailable, StudyReviewService, _Pilot
from deeptutor.app.study_review_source import resolve_study_review_source
from deeptutor.services.responsibility import ledger as ledger_module
from deeptutor.services.responsibility import research_connection_ledger
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewConflict,
    StudyReviewNotFound,
)
from deeptutor.services.responsibility.study_review_ledger import (
    _RETIRED_FINGERPRINT,
    StudyReviewLedger,
)
from tests.multi_user.conftest import mu_isolated_root  # noqa: F401
from tests.responsibility.research_connection_fixture import (
    IDENTITY,
    OWNER,
    READY_ABSTRACT,
    READY_ARXIV_FEED,
    READY_ARXIV_ID,
    READY_IRRELEVANT_QUOTE,
    READY_SUPPORTED_QUOTE,
    SELECTION,
    WORKSPACE,
    CountingEngine,
    CountingResearchClient,
    chat_session,
    chat_turn,
    profile_document,
    regenerate,
    research_app,
    research_service,
    stored_rows,
    stored_state,
)
from tests.responsibility.test_canonical_study_review_restore import (
    fingerprint,
    recovery,  # noqa: F401
)
from tests.responsibility.test_study_review_native_check import (
    account,  # noqa: F401
    port_env,  # noqa: F401
)

pytestmark = pytest.mark.asyncio

ENDPOINT = "/api/study-reviews/research-connections"
REVIEWS = "/api/study-reviews"
UNAVAILABLE = "This review is unavailable."
TEMPORARY = "Study review is temporarily unavailable."
GENERIC_CONFLICT = "The request or review version changed. Refresh and check the current status."
CAPACITY_REACHED = {
    "code": "capacity_reached",
    "message": (
        "You already have 3 research connections in progress. "
        "Stop one or wait for one to finish, then try again."
    ),
}
QUERY = "time dependent A* potentials road routing"
ZERO = "0" * 64


@asynccontextmanager
async def open_world(tmp_path, monkeypatch, **service_options):
    """A research service, a completed home Chat pair and an HTTP client over the router."""
    service, ledger, store, profile, access = research_service(
        tmp_path, monkeypatch, **service_options
    )
    session_id = await chat_session(store)
    question_id, answer_id = await chat_turn(
        store, session_id, "Why do changing travel times matter?", "They change the best route."
    )
    app = research_app(service, monkeypatch)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://synthetic") as client:
        yield SimpleNamespace(
            service=service,
            ledger=ledger,
            store=store,
            profile=profile,
            access=access,
            sid=session_id,
            qid=question_id,
            aid=answer_id,
            client=client,
            app=app,
            research=service.research_client,
            engine=service.engine,
        )


@pytest_asyncio.fixture
async def world(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch) as opened:
        yield opened


def request_body(w, **changes):
    return {
        "session_id": w.sid,
        "answer_message_id": w.aid,
        "public_query": QUERY,
        "goal": "",
        "depth": "overview",
        **changes,
    }


def admission_body(w, command_id, digest, **changes):
    return {**request_body(w, **changes), "command_id": command_id, "proposal_digest": digest}


async def preview(w, **changes):
    return await w.client.post(ENDPOINT + "/preview", json=request_body(w, **changes))


async def admit(w, *, command_id=None, digest=None, **changes):
    """Preview, then approve exactly that preview. Returns `(response, command_id, digest)`."""
    if digest is None:
        digest = (await preview(w, **changes)).json()["proposal_digest"]
    command_id = command_id or str(uuid4())
    response = await w.client.post(ENDPOINT, json=admission_body(w, command_id, digest, **changes))
    return response, command_id, digest


def no_outbound_calls(w):
    assert w.research.calls == [] and w.engine.calls == []


def synthetic_pin(query=QUERY):
    return research.research_pin(
        {
            "session_id": "session-1",
            "message_ids": [11, 12],
            "branch_id": 12,
            "digest": "a" * 64,
            "mode": "chat",
        },
        {"public_query": query, "goal": "", "depth": "overview"},
        IDENTITY,
        "b" * 64,
    )


async def review_pin(w):
    source = await resolve_study_review_source(
        w.store, WORKSPACE, w.sid, branch_id=w.aid, message_ids=[w.qid, w.aid]
    )
    return {
        "session_id": source["session_id"],
        "source_title": source["source_title"],
        "message_ids": source["message_ids"],
        "branch_id": source["message_ids"][-1],
        "requested_branch_id": w.aid,
        "digest": source["digest"],
    }


async def admit_review(w, command_id=None):
    return w.ledger.admit(
        OWNER,
        WORKSPACE,
        command_id or str(uuid4()),
        await review_pin(w),
        "Review the chapter",
        ["Explain the concept"],
        SELECTION,
        retention_seconds=86400,
    )


async def test_preview_returns_digest_and_writes_nothing(world):
    before = stored_state(world.ledger)
    response = await preview(world)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    proposal = response.json()
    expected = await resolve_study_review_source(
        world.store, WORKSPACE, world.sid, branch_id=world.aid, message_ids=[world.qid, world.aid]
    )
    assert proposal["origin"] == {
        "workspace_id": WORKSPACE,
        "session_id": world.sid,
        "question_message_id": world.qid,
        "answer_message_id": world.aid,
        "branch_id": world.aid,
        "mode": "chat",
        "source_digest": expected["digest"],
        "older_source": False,
    }
    assert proposal["source_title"] == "Private chapter"
    assert proposal["request"] == {"public_query": QUERY, "goal": "", "depth": "overview"}
    assert proposal["destinations"] == [
        {
            "kind": "arxiv",
            "host": "export.arxiv.org",
            "provider": "",
            "model": "",
            "sends": ["public_query"],
        },
        {
            "kind": "model",
            "host": IDENTITY["host"],
            "provider": IDENTITY["provider"],
            "model": IDENTITY["model"],
            "sends": ["public_query", "goal", "depth", "public_evidence"],
        },
    ]
    assert proposal["limits"] == {
        "deadline_seconds": 300,
        "retention_days": 7,  # the pilot keeps 30 days; research is capped at 7
        "max_attempts": 3,
        "arxiv_queries_per_attempt": 1,
        "max_papers": 3,
        "model_dispatches": 2,
        "max_output_tokens_per_dispatch": 3072,
        "max_evidence_bytes": 24576,
        "max_abstract_chars": 6000,
    }
    assert re.fullmatch(r"[0-9a-f]{64}", proposal["proposal_digest"])
    assert (await preview(world)).json() == proposal
    assert stored_state(world.ledger) == before
    no_outbound_calls(world)


async def test_admit_pins_origin_and_replays_original(world):
    response, command_id, digest = await admit(world)

    assert response.status_code == 201
    created = response.json()
    assert (created["status"], created["phase"], created["revision"]) == ("queued", "queued", 1)
    assert created["result"] is None and created["source_withdrawn"] is False
    assert created["expires_at"] - created["created_at"] == pytest.approx(7 * 86400)
    assert created["deadline_at"] == created["created_at"] + 300
    assert created["origin"]["question_message_id"] == world.qid
    pin = world.ledger.get(OWNER, WORKSPACE, created["id"], 1, kind="research")["source"]
    assert set(pin) == research_connection_ledger._PIN_KEYS
    assert pin["proposal_digest"] == digest
    assert pin["message_ids"] == [world.qid, world.aid] and pin["branch_id"] == world.aid
    assert "Private chapter" not in str(pin) and "changing travel times" not in str(pin)

    replay, _, _ = await admit(world, command_id=command_id, digest=digest)
    assert replay.status_code == 201
    assert (replay.json()["id"], replay.json()["revision"]) == (created["id"], 1)
    assert stored_rows(world.ledger, "SELECT action FROM study_review_receipts") == [
        ("research:admit",)
    ]
    changed, _, _ = await admit(world, command_id=command_id, digest=digest, goal="Explain simply")
    assert changed.status_code == 409
    assert changed.json()["detail"] == GENERIC_CONFLICT
    assert stored_state(world.ledger) == (1, 1, 2)
    no_outbound_calls(world)


@pytest.mark.parametrize(
    "change",
    [
        "query",
        "goal",
        "depth",
        "answer_text",
        "model_id",
        "identity_host",
        "endpoint_scheme",
        "endpoint_port",
        "endpoint_path",
        "retention_days",
    ],
)
async def test_changed_inputs_reject_admission(world, change):
    approved = (await preview(world)).json()["proposal_digest"]
    changes = {}
    if change == "query":
        changes["public_query"] = "contraction hierarchies"
    elif change == "goal":
        changes["goal"] = "Explain it simply"
    elif change == "depth":
        changes["depth"] = "methods"
    elif change == "answer_text":
        with closing(sqlite3.connect(world.store.db_path)) as connection, connection:
            connection.execute(
                "UPDATE messages SET content='An edited reply' WHERE id=?", (world.aid,)
            )
    elif change == "model_id":
        world.profile.members[0].model_id = "another-model"
    elif change == "identity_host":
        world.service.identity["host"] = "another.fixture.invalid"
    elif change.startswith("endpoint_"):
        # The same host, as the learner was shown it, with another scheme, port or path.
        world.service.identity["endpoint"] = {
            "endpoint_scheme": "http://model.fixture.invalid:443/v1",
            "endpoint_port": "https://model.fixture.invalid:8443/v1",
            "endpoint_path": "https://model.fixture.invalid:443/v2",
        }[change]
    else:
        world.profile.retention_days = 3
    before = stored_state(world.ledger)

    response, _, _ = await admit(world, digest=approved, **changes)

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "proposal_changed"
    assert stored_state(world.ledger) == before
    no_outbound_calls(world)


@pytest.mark.parametrize("change", ["member", "retention"])
async def test_profile_change_during_admission_is_refused(world, change):
    """The digest matched, then the profile changed before the write."""
    approved = (await preview(world)).json()["proposal_digest"]
    resolve = world.service.research_origin

    async def change_profile_after_resolving(*args):
        resolved = await resolve(*args)
        if change == "member":
            world.profile.members[0].model_id = "another-model"
        else:
            world.profile.retention_days = 3
        return resolved

    world.service.research_origin = change_profile_after_resolving
    before = stored_state(world.ledger)

    response, _, _ = await admit(world, digest=approved)

    assert response.status_code == 409
    if change == "member":  # a different member selection is the ordinary version conflict
        assert response.json()["detail"] == GENERIC_CONFLICT
    else:
        assert response.json()["detail"]["code"] == "proposal_changed"
    assert stored_state(world.ledger) == before
    no_outbound_calls(world)


@pytest.mark.parametrize(
    "case",
    [
        "running_turn",
        "failed_turn",
        "question_row",
        "workspace_mode",
        "other_capability",
        "imported",
        "exploration",
        "selection_tutor_child",
        "child_session",
        "reading_session",
        "lesson_continue",
        "no_snapshot",
        "no_turn_id",
        "unlinked_reply",
        "no_question",
    ],
)
async def test_origin_requires_completed_home_chat_pair(world, case):
    store = world.store
    options = {}
    if case == "imported":
        options["preferences"] = {"import": {"source": "partner"}}
    elif case == "exploration":
        options["preferences"] = {"exploration_anchor": {"parent_session_id": "parent"}}
    elif case == "selection_tutor_child":
        # A Selection Tutor thread with the explorations flag off carries no anchor.
        options["preferences"] = {
            "parent_session_id": world.sid,
            "session_kind": "selection_tutor",
            "course_id": "",
        }
    elif case == "child_session":
        options["preferences"] = {"parent_session_id": world.sid}
    elif case == "reading_session":
        options["preferences"] = {"session_kind": "immersive_reading"}
    sid = await chat_session(store, **options)
    if case == "running_turn":
        _, answer = await chat_turn(store, sid, "Q", "A", status="running")
    elif case == "failed_turn":
        _, answer = await chat_turn(store, sid, "Q", "A", status="failed")
    elif case == "question_row":
        answer, _ = await chat_turn(store, sid, "Q", "A")
    elif case == "workspace_mode":
        _, answer = await chat_turn(store, sid, "Q", "A", snapshot={"workspaceMode": "mastery"})
    elif case == "other_capability":
        _, answer = await chat_turn(store, sid, "Q", "A", capability="deep_research")
    elif case == "lesson_continue":
        _, answer = await chat_turn(
            store, sid, "Q", "A", snapshot={"lessonContinue": {"stretch_message_id": 7}}
        )
    elif case == "no_snapshot":
        _, answer = await chat_turn(store, sid, "Q", "A", snapshot=False)
    elif case == "no_turn_id":
        question = await store.add_message(sid, "user", "Q", metadata={})
        turn = (await store.begin_turn(sid, "chat"))["id"]
        answer = await store.add_message(sid, "assistant", "A", parent_message_id=question)
        assert await store.link_turn_message(turn, answer)
        assert await store.transition_turn(turn, "completed", expected_status="running")
    elif case == "unlinked_reply":
        question = await store.add_message(
            sid, "user", "Q", metadata={"turn_id": "t", "request_snapshot": {"capability": "chat"}}
        )
        answer = await store.add_message(sid, "assistant", "A", parent_message_id=question)
    elif case == "no_question":
        turn = (await store.begin_turn(sid, "chat"))["id"]
        answer = await store.add_message(sid, "assistant", "An orphan reply")
        assert await store.link_turn_message(turn, answer)
        assert await store.transition_turn(turn, "completed", expected_status="running")
    else:  # a settled pair in a session that is not the home conversation
        assert case in {
            "imported",
            "exploration",
            "selection_tutor_child",
            "child_session",
            "reading_session",
        }
        _, answer = await chat_turn(store, sid, "Q", "A")
    before = stored_state(world.ledger)
    selected = {"session_id": sid, "answer_message_id": answer}

    shown = await preview(world, **selected)
    assert (shown.status_code, shown.json()["detail"]) == (404, UNAVAILABLE)
    approved = await world.client.post(
        ENDPOINT, json=admission_body(world, str(uuid4()), ZERO, **selected)
    )
    assert (approved.status_code, approved.json()["detail"]["code"]) == (409, "source_changed")
    assert stored_state(world.ledger) == before
    no_outbound_calls(world)


@pytest.mark.parametrize(
    "preferences",
    [None, {"session_kind": "chat"}, {"session_kind": ""}, {"archived": True}],
    ids=["plain", "kind_chat", "kind_empty", "archived"],
)
async def test_a_valid_pair_is_the_control_for_the_origin_cases(world, preferences):
    """The same helpers on a settled pair are accepted, so the cases above fail for their reason.

    An archived home conversation keeps the private access of the review source: archiving
    adds no refusal.
    """
    sid = await chat_session(world.store, preferences=preferences)
    _, answer = await chat_turn(world.store, sid, "Q", "A")
    assert (await preview(world, session_id=sid, answer_message_id=answer)).status_code == 200
    created, _, _ = await admit(world, session_id=sid, answer_message_id=answer)
    assert created.status_code == 201


@pytest.mark.parametrize(
    ("snapshot", "mode"),
    [
        ({}, "chat"),
        ({"lessonStart": True}, "lesson"),
        ({"learningMode": "quiet"}, "quiet"),
        ({"learningMode": "interactive"}, "interactive"),
    ],
)
async def test_mode_is_server_derived(world, snapshot, mode):
    sid = await chat_session(world.store)
    _, answer = await chat_turn(world.store, sid, "Q", "A", snapshot=snapshot)

    shown = await preview(world, session_id=sid, answer_message_id=answer)
    assert shown.status_code == 200 and shown.json()["origin"]["mode"] == mode
    created, _, _ = await admit(world, session_id=sid, answer_message_id=answer)
    assert created.status_code == 201 and created.json()["origin"]["mode"] == mode
    stored = world.ledger.get(OWNER, WORKSPACE, created.json()["id"], 1, kind="research")
    assert stored["source"]["mode"] == mode


@pytest.mark.parametrize("field", ["mode", "question_message_id", "branch_id", "workspace_id"])
async def test_learner_supplied_origin_fields_are_refused(world, field):
    value = "quiet" if field == "mode" else WORKSPACE if field == "workspace_id" else world.qid
    extra = {**request_body(world), field: value}
    before = stored_state(world.ledger)

    assert (await world.client.post(ENDPOINT + "/preview", json=extra)).status_code == 422
    admission = {**extra, "command_id": str(uuid4()), "proposal_digest": ZERO}
    assert (await world.client.post(ENDPOINT, json=admission)).status_code == 422
    assert stored_state(world.ledger) == before


async def test_sibling_reply_is_older_source_with_stable_digest(world):
    first = world.aid
    second = await regenerate(world.store, world.sid, world.qid, "A different reply.")
    expected = await resolve_study_review_source(
        world.store, WORKSPACE, world.sid, branch_id=first, message_ids=[world.qid, first]
    )

    shown = (await preview(world)).json()
    assert shown["origin"]["older_source"] is True
    assert shown["origin"]["source_digest"] == expected["digest"]
    newest = (await preview(world, answer_message_id=second)).json()
    assert newest["origin"]["older_source"] is False
    assert newest["origin"]["answer_message_id"] == second

    created, _, _ = await admit(world, digest=shown["proposal_digest"])
    assert created.status_code == 201 and created.json()["origin"]["older_source"] is True
    await chat_turn(world.store, world.sid, "An unrelated follow-up", "Its answer.")
    reread = await world.client.get(f"{ENDPOINT}/{created.json()['id']}", params={"revision": 1})
    assert reread.status_code == 200
    assert reread.json()["source_withdrawn"] is False
    assert reread.json()["origin"]["answer_message_id"] == first
    assert reread.json()["origin"]["source_digest"] == expected["digest"]


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"public_query": "  graph \t search "}, "graph search"),
        ({"public_query": "x" * 160}, "x" * 160),
        ({"public_query": "école"}, "école"),
        ({"public_query": "a\r\nb"}, "a b"),
    ],
)
async def test_query_is_normalized_once_on_the_server(world, changes, expected):
    shown = await preview(world, **changes)
    assert shown.status_code == 200
    assert shown.json()["request"]["public_query"] == expected
    created, _, _ = await admit(world, **changes)
    assert created.status_code == 201
    assert created.json()["request"]["public_query"] == expected


@pytest.mark.parametrize(
    "changes",
    [
        {"public_query": "x" * 161},
        {"public_query": ""},
        {"public_query": "   "},
        {"public_query": "\x07"},
        {"public_query": "a​b"},
        {"public_query": "a" * 1001},
        {"goal": "g" * 401},
        {"goal": "a‮b"},
        {"depth": "deep"},
    ],
)
async def test_query_goal_normalization(world, changes):
    before = stored_state(world.ledger)
    assert (await preview(world, **changes)).status_code == 422
    assert stored_state(world.ledger) == before


async def test_goal_is_optional_and_collapsed(world):
    shown = await preview(world, goal="first\nsecond \t third")
    assert shown.status_code == 200
    assert shown.json()["request"]["goal"] == "first second third"
    assert (await preview(world, goal="")).json()["request"]["goal"] == ""
    missing = request_body(world)
    del missing["goal"]
    optional = await world.client.post(ENDPOINT + "/preview", json=missing)
    assert optional.status_code == 200 and optional.json()["request"]["goal"] == ""


async def test_normalizers_reject_control_and_invisible_characters():
    assert research.normalize_goal("") == ""
    assert research.normalize_query("a\r\nb") == "a b"
    for value in ("\x00", "a‍b", "ab", "a\ud800b", "a͸b"):
        with pytest.raises(ValueError):
            research.normalize_query(value)
    with pytest.raises(ValueError):
        research.normalize_query(7)


async def every_route(w, *, work_id, command_id, headers=None, workspace=None, digest=ZERO):
    """One call to each research route from one request context. Returns the responses by name."""
    scope = {} if workspace is None else {"dt_workspace": workspace}
    calls = {
        "preview": ("POST", ENDPOINT + "/preview", {}, request_body(w)),
        "admit": ("POST", ENDPOINT, {}, admission_body(w, str(uuid4()), digest)),
        "list": ("GET", ENDPOINT, {}, None),
        "command": ("GET", f"{ENDPOINT}/commands/{command_id}", {}, None),
        "detail": ("GET", f"{ENDPOINT}/{work_id}", {"revision": 1}, None),
        "stop": (
            "POST",
            f"{ENDPOINT}/{work_id}/stop",
            {},
            {"revision": 1, "command_id": str(uuid4())},
        ),
    }
    return {
        name: await w.client.request(
            method, url, params={**scope, **params}, json=body, headers=headers
        )
        for name, (method, url, params, body) in calls.items()
    }


@pytest.mark.usefixtures("mu_isolated_root")
async def test_native_device_and_restricted_account_cannot_use_research_routes(
    tmp_path, monkeypatch
):
    from deeptutor.api.routers import auth as auth_router
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.multi_user import identity
    from deeptutor.multi_user.device_credentials import issue_device_credential
    from deeptutor.services import auth
    from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "POCKETBASE_ENABLED", False)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-research-test")
    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    identity.save_user("research-admin", "fixture", role="admin")
    username = "research-owner"
    uid = identity.save_user(username, "fixture")["id"]
    token = auth.create_token(username, "user", uid)

    members = [{"account_id": uid, "workspace_id": "", "adult_confirmed": True, **SELECTION}]
    service, ledger, store, _, _ = research_service(
        tmp_path, monkeypatch, profile_overrides={"members": members}
    )
    service.access = NativeResponsibilityAccess()
    sid = await chat_session(store, workspace="")
    _, aid = await chat_turn(store, sid, "Synthetic private question", "Synthetic private answer")
    app = FastAPI()
    app.state.application_container = SimpleNamespace(
        study_reviews=service, responsibility_access=service.access
    )
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(study_reviews.router)
    headers = {"Authorization": "Bearer " + token}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://synthetic", headers=headers
    ) as client:
        w = SimpleNamespace(sid=sid, aid=aid, client=client)
        created, command, digest = await admit(w)
        assert created.status_code == 201
        target = created.json()["id"]
        assert (await client.get(f"{ENDPOINT}/{target}?revision=1")).json()["id"] == target
        baseline = stored_state(ledger)
        assert identity.set_preset(username, "learner", expected_user_id=uid)
        _, code, pin = issue_device_credential(
            user_id=uid,
            device_name="Fixture tablet",
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            daily_limit_minutes=30,
        )
        device = auth.authenticate_device(code, pin)
        assert device is not None
        device_token = auth.create_token(
            username,
            "user",
            uid,
            device_credential_id=device.device_credential_id,
            device_session_nonce=device.device_session_nonce,
        )
        assert auth.decode_token(device_token) == device
        for credential in (device_token, token):
            responses = await every_route(
                w,
                work_id=target,
                command_id=command,
                digest=digest,
                headers={"Authorization": "Bearer " + credential},
            )
            for response in responses.values():
                assert response.status_code == 404
                assert response.json() == {"detail": UNAVAILABLE}
                assert response.headers["cache-control"] == "private, no-store"
            assert stored_state(ledger) == baseline
            assert ledger.get(uid, "", target, 1, kind="research")["status"] == "queued"
            assert not service.research_client.calls and not service.engine.calls


@pytest.mark.parametrize("route", ["preview", "list"])
async def test_research_switch_off_during_projected_read_hides_content(world, monkeypatch, route):
    created, _, _ = await admit(world)
    assert created.status_code == 201
    reader = "research_origin" if route == "preview" else "projection_source"
    original = getattr(world.service, reader)

    async def disable_after_read(*args):
        source = await original(*args)
        world.profile.research_enabled = False
        return source

    monkeypatch.setattr(world.service, reader, disable_after_read)
    response = await preview(world) if route == "preview" else await world.client.get(ENDPOINT)
    assert response.status_code == 404
    assert response.json() == {"detail": UNAVAILABLE}
    no_outbound_calls(world)


async def test_scope_isolation_leaks_nothing(world):
    created, command_id, _ = await admit(world)
    work_id = created.json()["id"]
    baseline = stored_state(world.ledger)
    scoped = {"work_id": work_id, "command_id": command_id}

    def assert_private(responses, statuses):
        assert {name: response.status_code for name, response in responses.items()} == statuses
        for response in responses.values():
            assert response.headers["cache-control"] == "private, no-store"
            for secret in (world.sid, "Private chapter", QUERY, "changing travel times", work_id):
                assert secret not in response.text
        assert stored_state(world.ledger) == baseline

    # Another account and another workspace do not see this work, its receipt or its source. An
    # origin the caller cannot read is the ordinary `source_changed` refusal at admission.
    unseen = {"preview": 404, "admit": 409, "list": 200, "command": 404, "detail": 404, "stop": 404}
    for options in ({"headers": {"x-fixture-user": "second"}}, {"workspace": "other"}):
        responses = await every_route(world, **options, **scoped)
        assert_private(responses, unseen)
        assert responses["list"].json() == {"items": []}
        assert responses["command"].json()["detail"]["code"] == "receipt_missing"
        assert responses["admit"].json()["detail"]["code"] == "source_changed"

    refused = dict.fromkeys(unseen, 404)
    world.access.deny = AccessError("authentication_required")
    assert_private(await every_route(world, **scoped), refused)
    world.access.deny = None
    world.access.archived = True
    assert_private(await every_route(world, **scoped), refused)
    world.access.archived = False
    world.service._age_refused = lambda _: True
    assert_private(await every_route(world, **scoped), refused)
    world.service._age_refused = lambda _: False

    # Nothing above changed the owner's own view.
    own = await world.client.get(f"{ENDPOINT}/{work_id}", params={"revision": 1})
    assert own.status_code == 200
    no_outbound_calls(world)


async def test_feature_gates_and_store_errors(tmp_path, monkeypatch):
    async def routes(label, **options):
        async with open_world(tmp_path / label, monkeypatch, **options) as w:
            responses = await every_route(w, work_id=str(uuid4()), command_id=str(uuid4()))
            return responses, (await w.client.get(f"{REVIEWS}/availability")).json()

    responses, status = await routes("open")
    assert status == {"enabled": True, "can_prepare": True, "reason": "", "research_enabled": True}
    assert (responses["preview"].status_code, responses["list"].status_code) == (200, 200)

    closed = {
        "flag_off": {"profile_overrides": {"research_enabled": False}},
        "no_client": {"client": None},
        "standalone": {"canonical": False},
    }
    for label, options in closed.items():
        responses, status = await routes(label, **options)
        for name in ("preview", "admit", "list"):
            assert responses[name].status_code == 404, (label, name)
            assert responses[name].json()["detail"] == UNAVAILABLE, (label, name)
        assert status["enabled"] is True and "research_enabled" not in status, label

    failures = {
        "incompatible": StudyReviewConflict("Incompatible canonical review schema"),
        "owner_closed": OwnerError("owner_closed"),
    }
    for label, failure in failures.items():
        async with open_world(tmp_path / label, monkeypatch) as w:
            w.service.owner.fail = failure
            responses = await every_route(w, work_id=str(uuid4()), command_id=str(uuid4()))
            for name in ("preview", "admit", "list"):
                assert responses[name].status_code == 503, (label, name)
                assert responses[name].json()["detail"] == TEMPORARY, (label, name)
            status = (await w.client.get(f"{REVIEWS}/availability")).json()
            assert status["enabled"] is False and "research_enabled" not in status, label


async def test_lost_response_recovers_original_command(world):
    created, command_id, _ = await admit(world)
    original = created.json()
    del created  # the browser never sees this response
    await admit_review(world)

    async with AsyncClient(
        transport=ASGITransport(app=world.app), base_url="http://synthetic"
    ) as fresh:
        recovered = await fresh.get(f"{ENDPOINT}/commands/{command_id}")
        assert recovered.status_code == 200
        item = recovered.json()
        assert (item["id"], item["revision"], item["status"]) == (original["id"], 1, "queued")
        assert "result" not in item and item["origin"] == original["origin"]

        unknown = await fresh.get(f"{ENDPOINT}/commands/{uuid4()}")
        assert unknown.status_code == 404 and unknown.json()["detail"]["code"] == "receipt_missing"
        # The review lookup never recognises a research command.
        wrong_route = await fresh.get(f"{REVIEWS}/commands/{command_id}")
        assert wrong_route.status_code == 404
        assert wrong_route.json()["detail"]["code"] == "receipt_missing"
        listed = (await fresh.get(f"{REVIEWS}/commands")).json()["items"]
        assert [row["title"] for row in listed] == ["Review the chapter"]
    no_outbound_calls(world)


async def test_review_routes_reject_research_ids(tmp_path, monkeypatch):
    async with open_world(
        tmp_path, monkeypatch, profile_overrides={"brief_enabled": True}
    ) as world:
        created, command_id, _ = await admit(world)
        work_id = created.json()["id"]
        await admit_review(world)
        revision = {"params": {"revision": 1}}
        guided = {"json": {"revision": 1, "version": 0, "action": "help"}}
        calls = (
            ("GET", f"{REVIEWS}/{work_id}", revision),
            ("GET", f"{REVIEWS}/{work_id}", {"params": {"revision": 1, "include_custody": True}}),
            ("GET", f"{REVIEWS}/{work_id}/guided", revision),
            ("POST", f"{REVIEWS}/{work_id}/guided", guided),
            (
                "POST",
                f"{REVIEWS}/{work_id}/guided/open",
                {"json": {"revision": 1, "command_id": str(uuid4()), "entry": "direct"}},
            ),
            ("POST", f"{REVIEWS}/{work_id}/action", {"json": {"revision": 1, "action": "cancel"}}),
            (
                "POST",
                f"{REVIEWS}/{work_id}/brief-answer",
                {
                    "json": {
                        "revision": 1,
                        "command_id": str(uuid4()),
                        "blocker_id": str(uuid4()),
                        "focus": "explain",
                    }
                },
            ),
            ("GET", f"{REVIEWS}/{work_id}/download", revision),
        )
        for method, path, options in calls:
            response = await world.client.request(method, path, **options)
            assert response.status_code == 404, (method, path, response.text)
        listed = (await world.client.get(REVIEWS)).json()["items"]
        assert [row["title"] for row in listed] == ["Review the chapter"]
        assert work_id not in str(listed)
        target = (OWNER, WORKSPACE, work_id, 1)
        assert world.ledger.get(*target) is None and world.ledger.retention(*target) is None
        assert world.ledger.command(OWNER, WORKSPACE, command_id) is None
        assert world.ledger.receipt(OWNER, WORKSPACE, command_id) is None
        assert [row["action"] for row in world.ledger.list_commands(OWNER, WORKSPACE)] == ["admit"]
        with pytest.raises(StudyReviewNotFound):
            world.ledger.action(OWNER, WORKSPACE, work_id, 1, "cancel")
        # The research row is untouched and still readable through its own route.
        assert world.ledger.get(*target, kind="research")["status"] == "queued"
        assert (await world.client.get(f"{ENDPOINT}/{work_id}", **revision)).status_code == 200


async def test_research_routes_reject_review_ids(world):
    review = await admit_review(world, str(uuid4()))
    command = world.ledger.list_commands(OWNER, WORKSPACE)[0]["command_id"]

    detail = await world.client.get(f"{ENDPOINT}/{review['id']}", params={"revision": 1})
    assert detail.status_code == 404
    stop = await world.client.post(
        f"{ENDPOINT}/{review['id']}/stop", json={"revision": 1, "command_id": str(uuid4())}
    )
    assert stop.status_code == 404
    lookup = await world.client.get(f"{ENDPOINT}/commands/{command}")
    assert lookup.status_code == 404 and lookup.json()["detail"]["code"] == "receipt_missing"
    assert (await world.client.get(ENDPOINT)).json() == {"items": []}
    assert world.ledger.get(OWNER, WORKSPACE, review["id"], 1, kind="research") is None
    assert world.ledger.get(OWNER, WORKSPACE, review["id"], 1)["status"] == "queued"
    with pytest.raises(StudyReviewNotFound):
        world.ledger.stop_research(OWNER, WORKSPACE, review["id"], 1, str(uuid4()))


async def test_stop_queued_is_immediate_and_replays(world):
    created, _, _ = await admit(world)
    work_id = created.json()["id"]
    stop = {"revision": 1, "command_id": str(uuid4())}

    stopped = await world.client.post(f"{ENDPOINT}/{work_id}/stop", json=stop)
    assert stopped.status_code == 200
    item = stopped.json()
    assert (item["id"], item["status"], item["reason"]) == (work_id, "cancelled", "owner_cancelled")
    assert "result" not in item
    replay = await world.client.post(f"{ENDPOINT}/{work_id}/stop", json=stop)
    assert (replay.status_code, replay.json()) == (200, item)
    fresh = await world.client.post(
        f"{ENDPOINT}/{work_id}/stop", json={"revision": 1, "command_id": str(uuid4())}
    )
    assert fresh.status_code == 409  # already stopped
    assert sorted(stored_rows(world.ledger, "SELECT action FROM study_review_receipts")) == [
        ("research:admit",),
        ("research:cancel",),
    ]
    reread = await world.client.get(f"{ENDPOINT}/{work_id}", params={"revision": 1})
    assert reread.json()["status"] == "cancelled"

    again, _, _ = await admit(world)
    stale = await world.client.post(
        f"{ENDPOINT}/{again.json()['id']}/stop", json={"revision": 2, "command_id": str(uuid4())}
    )
    assert stale.status_code == 409
    untouched = await world.client.get(f"{ENDPOINT}/{again.json()['id']}", params={"revision": 1})
    assert untouched.json()["status"] == "queued"
    no_outbound_calls(world)


async def test_routes_registered_before_dynamic_review_route(world):
    paths = [route.path for route in study_reviews.router.routes]
    dynamic = paths.index("/api/study-reviews/{review_id}")
    research_routes = [i for i, path in enumerate(paths) if "/research-connections" in path]
    assert len(research_routes) == 6 and max(research_routes) < dynamic

    listed = await world.client.get(ENDPOINT)
    assert (listed.status_code, listed.json()) == (200, {"items": []})
    lookup = await world.client.get(f"{ENDPOINT}/commands/{uuid4()}")
    assert lookup.status_code == 404 and lookup.json()["detail"]["code"] == "receipt_missing"


@pytest.mark.parametrize("first", ["reviews", "research"])
async def test_capacity_is_per_kind(world, first):
    async def reviews(count):
        return [await admit_review(world) for _ in range(count)]

    async def research_rows(count):
        return [(await admit(world))[0] for _ in range(count)]

    if first == "reviews":
        await reviews(3)
        admitted = await research_rows(3)
    else:
        admitted = await research_rows(3)
        await reviews(3)
    assert [response.status_code for response in admitted] == [201, 201, 201]

    fourth, _, _ = await admit(world)
    assert fourth.status_code == 409
    assert fourth.json()["detail"] == CAPACITY_REACHED
    assert fourth.headers["cache-control"] == "private, no-store"
    with pytest.raises(StudyReviewConflict, match="capacity"):
        await admit_review(world)

    # Stopping one research row frees research capacity only.
    stop = await world.client.post(
        f"{ENDPOINT}/{admitted[0].json()['id']}/stop",
        json={"revision": 1, "command_id": str(uuid4())},
    )
    assert stop.status_code == 200
    assert (await admit(world))[0].status_code == 201
    with pytest.raises(StudyReviewConflict, match="capacity"):
        await admit_review(world)
    assert len((await world.client.get(ENDPOINT)).json()["items"]) == 4


async def test_capacity_is_coded_for_research_and_unchanged_for_reviews(world):
    for _ in range(3):
        assert (await admit(world))[0].status_code == 201
    for _ in range(3):
        await admit_review(world)
    before = stored_state(world.ledger)

    refused, command_id, _ = await admit(world)
    assert (refused.status_code, refused.json()) == (409, {"detail": CAPACITY_REACHED})
    assert stored_state(world.ledger) == before
    assert world.ledger.command(OWNER, WORKSPACE, command_id, kind="research") is None
    # The same body is a new explicit approval once a slot is free: nothing was stored for it.
    stop = await world.client.post(
        f"{ENDPOINT}/{(await world.client.get(ENDPOINT)).json()['items'][0]['id']}/stop",
        json={"revision": 1, "command_id": str(uuid4())},
    )
    assert stop.status_code == 200
    retry, _, _ = await admit(world)
    assert retry.status_code == 201

    # A review at its own capacity is still the plain version conflict, with no code.
    source = await review_pin(world)
    review = await world.client.post(
        REVIEWS,
        json={
            "session_id": world.sid,
            "branch_id": world.aid,
            "message_ids": [world.qid, world.aid],
            "command_id": str(uuid4()),
            "source_revision": source["digest"],
            "title": "One more",
            "criteria": ["Explain the concept"],
        },
    )
    assert (review.status_code, review.json()["detail"]) == (409, GENERIC_CONFLICT)


async def test_withdrawn_origin_redacts_reads(world):
    created, command_id, digest = await admit(world)
    work_id = created.json()["id"]
    assert await world.store.soft_delete_session(world.sid)

    detail = await world.client.get(f"{ENDPOINT}/{work_id}", params={"revision": 1})
    listed = await world.client.get(ENDPOINT, params={"session_id": world.sid})
    recovered = await world.client.get(f"{ENDPOINT}/commands/{command_id}")
    replayed, _, _ = await admit(world, command_id=command_id, digest=digest)
    for item in (detail.json(), listed.json()["items"][0], recovered.json(), replayed.json()):
        assert item["source_withdrawn"] is True
        assert item["origin"] is None and item["request"] is None and item["source_title"] is None
        assert (item["id"], item["status"], item["revision"]) == (work_id, "queued", 1)
        assert item["created_at"] and item["expires_at"] and item["deadline_at"]
    assert detail.json()["result"] is None and replayed.json()["result"] is None
    for text in (detail.text, listed.text, recovered.text, replayed.text):
        assert QUERY not in text and world.sid not in text and "Private chapter" not in text

    stopped = await world.client.post(
        f"{ENDPOINT}/{work_id}/stop", json={"revision": 1, "command_id": str(uuid4())}
    )
    assert stopped.status_code == 200
    assert stopped.json()["status"] == "cancelled" and stopped.json()["origin"] is None


async def test_kind_constant_matches():
    assert research.RESEARCH_KIND == research_connection_ledger.RESEARCH_WORK_KIND
    assert research.POLICY_VERSION == research_connection_ledger.RESEARCH_POLICY
    assert research.MAX_RETENTION_DAYS * 86400 == research_connection_ledger.MAX_RETENTION_SECONDS


async def test_pilot_flag_defaults_off():
    document = profile_document()
    del document["research_enabled"]
    assert _Pilot.model_validate(document).research_enabled is False
    assert _Pilot.model_validate(profile_document()).research_enabled is True
    with pytest.raises(ValidationError):
        _Pilot.model_validate({**profile_document(), "research_enabled_typo": True})


async def test_canonical_format_marks_on_first_research_admission(world):
    assert stored_state(world.ledger) == (0, 0, 1)
    await admit_review(world)
    assert stored_state(world.ledger) == (1, 1, 1)  # a review does not change the format

    created, _, _ = await admit(world)
    assert created.status_code == 201
    assert stored_state(world.ledger) == (2, 2, 2)
    reopened = CanonicalStudyReviewLedger.open_active(world.ledger.path.parent)
    assert reopened.generation == world.ledger.generation
    assert len(reopened.list(OWNER, WORKSPACE)) == 1
    assert len(reopened.list(OWNER, WORKSPACE, kind="research")) == 1
    listed = (await world.client.get(REVIEWS)).json()["items"]
    assert [row["title"] for row in listed] == ["Review the chapter"]


async def test_failed_research_admission_rolls_back_format(world, monkeypatch):
    def refuse(*args, **options):
        raise StudyReviewConflict("Study review capacity reached")

    assert stored_state(world.ledger) == (0, 0, 1)
    with monkeypatch.context() as patch:
        patch.setattr(CanonicalStudyReviewLedger, "_capacity", staticmethod(refuse))
        with pytest.raises(StudyReviewConflict):
            world.ledger.admit_research(
                OWNER, WORKSPACE, str(uuid4()), synthetic_pin(), SELECTION, retention_seconds=86400
            )
        assert stored_state(world.ledger) == (0, 0, 1)
    world.ledger.admit_research(
        OWNER, WORKSPACE, str(uuid4()), synthetic_pin(), SELECTION, retention_seconds=86400
    )
    assert stored_state(world.ledger) == (1, 1, 2)


async def test_old_reader_refuses_format_two(world, monkeypatch):
    directory = world.ledger.path.parent
    created, _, _ = await admit(world)
    assert created.status_code == 201 and stored_state(world.ledger)[2] == 2

    # A reader that predates format 2 accepts only format 1.
    with monkeypatch.context() as patch:
        patch.setattr(ledger_module, "_REVIEW_FORMATS", frozenset({1}))
        with pytest.raises(StudyReviewConflict, match="Incompatible canonical review schema"):
            CanonicalStudyReviewLedger.open_active(directory)
        with pytest.raises(StudyReviewConflict, match="Incompatible canonical review schema"):
            world.ledger.list(OWNER, WORKSPACE)
        # A new process of the old reader opens the store on every request and serves nothing.
        patch.setattr(
            world.service.owner,
            "study_review_ledger",
            lambda: CanonicalStudyReviewLedger.open_active(directory),
        )
        for path in (REVIEWS, ENDPOINT):
            refused = await world.client.get(path)
            assert (refused.status_code, refused.json()["detail"]) == (503, TEMPORARY), path

    # This reader refuses a format newer than it knows, and accepts the one it wrote.
    with closing(sqlite3.connect(world.ledger.path)) as connection:
        connection.execute("PRAGMA user_version=3")
    with pytest.raises(StudyReviewConflict, match="Incompatible canonical review schema"):
        CanonicalStudyReviewLedger.open_active(directory)
    with closing(sqlite3.connect(world.ledger.path)) as connection:
        connection.execute("PRAGMA user_version=2")
    assert CanonicalStudyReviewLedger.open_active(directory) is not None
    assert (await world.client.get(ENDPOINT)).status_code == 200


async def test_standalone_store_has_no_research_and_stays_v3(tmp_path):
    directory = tmp_path / "standalone"
    directory.mkdir()
    standalone = StudyReviewLedger(directory / "study-reviews-v1.sqlite3")

    assert not hasattr(standalone, "admit_research") and not hasattr(standalone, "stop_research")
    assert getattr(standalone, "supports_research_connections", False) is False
    with closing(sqlite3.connect(standalone.path)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
    with pytest.raises(ValueError, match="kind"):
        standalone.admit(
            OWNER,
            WORKSPACE,
            str(uuid4()),
            synthetic_pin(),
            "t",
            ["c"],
            SELECTION,
            retention_seconds=60,
        )
    with closing(sqlite3.connect(standalone.path)) as connection:
        assert connection.execute("SELECT count(*) FROM study_review_items").fetchone() == (0,)
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3


async def test_kind_guards_hold_in_the_canonical_store(world):
    pin = synthetic_pin()
    # Research can enter only through its own entry point, with its own action.
    with pytest.raises(ValueError, match="kind"):
        world.ledger.admit(
            OWNER, WORKSPACE, str(uuid4()), pin, "Sneaky", ["c"], SELECTION, retention_seconds=60
        )
    with pytest.raises(ValueError, match="kind"):
        with world.ledger._transaction(write=True) as connection:
            world.ledger._admit(
                connection,
                OWNER,
                WORKSPACE,
                str(uuid4()),
                await review_pin(world),
                "t",
                ["c"],
                SELECTION,
                retention_seconds=60,
                action="research:admit",
            )
    for bad in (
        {**pin, "extra": 1},
        {key: value for key, value in pin.items() if key != "mode"},
        {**pin, "work_kind": "study_brief"},
    ):
        with pytest.raises(ValueError):
            world.ledger.admit_research(
                OWNER, WORKSPACE, str(uuid4()), bad, SELECTION, retention_seconds=60
            )
    for seconds in (0, -1, 7 * 86400 + 1):
        with pytest.raises(ValueError):
            world.ledger.admit_research(
                OWNER, WORKSPACE, str(uuid4()), pin, SELECTION, retention_seconds=seconds
            )
    assert stored_state(world.ledger) == (0, 0, 1)


async def test_canonical_restore_refuses_unretired_research(recovery):  # noqa: F811
    from deeptutor_cli import study_review_cmd as operator

    cut, live, manifest, authority, staging, queued = recovery
    (scope,) = authority.allowed
    now = queued["created_at"] + 1
    canonical = CanonicalStudyReviewLedger.open_active(live, clock=lambda: now)
    canonical.admit_research(
        *scope, str(uuid4()), synthetic_pin(), SELECTION, retention_seconds=3600
    )
    name = "responsibilities.sqlite3"
    shutil.copyfile(live / name, cut / name)
    manifest = replace(manifest, files={**manifest.files, name: fingerprint(cut / name)})

    with pytest.raises(operator.Refused, match="^source_custody_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    assert not staging.exists()

    # Once it has retired, only its scrubbed shell and its receipt remain, and restore proceeds.
    later = CanonicalStudyReviewLedger.open_active(live, clock=lambda: now + 8 * 86400)
    assert later.retire_expired() > 0
    rows = stored_rows(
        later,
        "SELECT source, title, session_id FROM study_review_items WHERE retired_at IS NOT NULL",
    )
    assert ("{}", "", "") in rows
    assert ("research:admit",) in stored_rows(later, "SELECT action FROM study_review_receipts")
    shutil.copyfile(live / name, cut / name)
    manifest = replace(manifest, files={**manifest.files, name: fingerprint(cut / name)})
    receipt = operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    assert receipt.eligible


async def test_retired_research_is_hidden_from_review_custody(tmp_path, monkeypatch):
    now = [1_800_000_000.0]
    _, ledger, _, _, _ = research_service(tmp_path, monkeypatch, clock=lambda: now[0])
    command_id = str(uuid4())
    created = ledger.admit_research(
        OWNER, WORKSPACE, command_id, synthetic_pin(), SELECTION, retention_seconds=3 * 86400
    )
    target = (OWNER, WORKSPACE, created["id"], 1)
    assert ledger.retention(*target) is None  # a live research row is not review custody
    assert ledger.retention(*target, kind="research").state == "live"

    now[0] += 3 * 86400 + 1
    assert ledger.retention(*target) is None
    assert ledger.retention(*target, kind="research").state == "expired_cleanup_pending"
    assert ledger.retire_expired() > 0

    assert stored_rows(ledger, "SELECT source FROM study_review_items") == [("{}",)]
    assert ledger.retention(*target) is None  # the scrubbed row is still not a review
    assert ledger.retention(*target, kind="research").state == "expired_removed"
    assert ledger.get(*target) is None and ledger.get(*target, kind="research") is None
    assert ledger.list(OWNER, WORKSPACE) == []
    assert ledger.list(OWNER, WORKSPACE, kind="research") == []
    assert ledger.list_commands(OWNER, WORKSPACE) == []
    assert stored_rows(ledger, "SELECT action, fingerprint FROM study_review_receipts") == [
        ("research:admit", _RETIRED_FINGERPRINT)
    ]
    assert ledger.receipt(OWNER, WORKSPACE, command_id) is None  # a review lookup never sees it
    assert ledger.receipt(OWNER, WORKSPACE, command_id, kind="research")["id"] == created["id"]


async def test_worker_blocks_when_research_is_switched_off(world):
    created, _, _ = await admit(world)
    world.service._incarnation = world.ledger.start_incarnation()
    record = world.ledger.claim({(OWNER, WORKSPACE)}, incarnation=world.service._incarnation)
    world.profile.research_enabled = False

    await world.service._work_body(record, world.ledger)

    finished = world.ledger.get(OWNER, WORKSPACE, created.json()["id"], 1, kind="research")
    assert (finished["status"], finished["reason"]) == ("blocked", "access_changed")
    no_outbound_calls(world)


async def test_model_identity_resolves_provider_and_host(monkeypatch):
    from deeptutor.services.model_selection import runtime
    from deeptutor.services.session.turns import model_selection

    config = SimpleNamespace(
        provider_name="",
        binding="custom",
        model="qualified",
        base_url="https://Model.Example:8443/v1",
    )
    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", lambda value: value)
    monkeypatch.setattr(runtime, "resolve_llm_config_for_selection", lambda value: config)
    identity = StudyReviewService.research_model_identity(SELECTION)
    assert identity == {
        "provider": "custom",
        "model": "qualified",
        "host": "model.example",
        "endpoint": "https://model.example:8443/v1",
    }

    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", lambda value: None)
    with pytest.raises(PilotUnavailable):
        StudyReviewService.research_model_identity(SELECTION)

    def broken(value):
        raise RuntimeError("no such profile")

    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", broken)
    with pytest.raises(PilotUnavailable):
        StudyReviewService.research_model_identity(SELECTION)


@pytest.mark.parametrize(
    ("configured", "normalized"),
    [
        ("https://Model.Example/v1", "https://model.example:443/v1"),
        ("https://model.example:443/v1/", "https://model.example:443/v1"),
        ("http://model.example/v1", "http://model.example:80/v1"),
        ("https://model.example:8443/v1", "https://model.example:8443/v1"),
        ("https://user:secret@model.example/v1?key=token#top", "https://model.example:443/v1"),
        ("https://model.example", "https://model.example:443"),
        ("http://[::1]:11434/v1", "http://[::1]:11434/v1"),
        ("", ""),
    ],
)
async def test_endpoint_is_normalized_without_credentials(configured, normalized):
    assert research.normalize_endpoint(configured) == normalized
    assert "secret" not in normalized and "token" not in normalized


@pytest.mark.parametrize(
    "unreadable",
    [
        "model.example/v1",
        "localhost:11434/v1",
        "ftp://model.example/v1",
        "https:///v1",
        "https://m:99999/v1",
    ],
)
async def test_unreadable_endpoint_is_never_approvable(unreadable, monkeypatch):
    from deeptutor.services.model_selection import runtime
    from deeptutor.services.session.turns import model_selection

    config = SimpleNamespace(provider_name="custom", binding="", model="m", base_url=unreadable)
    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", lambda value: value)
    monkeypatch.setattr(runtime, "resolve_llm_config_for_selection", lambda value: config)
    with pytest.raises(ValueError):
        research.normalize_endpoint(unreadable)
    with pytest.raises(PilotUnavailable):
        StudyReviewService.research_model_identity(SELECTION)


async def test_endpoint_alone_changes_the_digest_and_shows_the_same_host(world):
    first = (await preview(world)).json()
    for endpoint in (
        "http://model.fixture.invalid:443/v1",
        "https://model.fixture.invalid:8443/v1",
        "https://model.fixture.invalid:443/v2",
    ):
        world.service.identity["endpoint"] = endpoint
        other = (await preview(world)).json()
        assert other["proposal_digest"] != first["proposal_digest"]
        assert other["destinations"] == first["destinations"]  # the learner sees the host only
    world.service.identity["endpoint"] = IDENTITY["endpoint"]
    assert (await preview(world)).json() == first
    created, _, _ = await admit(world)
    pin = world.ledger.get(OWNER, WORKSPACE, created.json()["id"], 1, kind="research")["source"]
    assert pin["model_identity"] == IDENTITY
    assert "endpoint" not in created.text and "model.fixture.invalid:443" not in created.text


async def test_ready_fixture_is_the_real_arxiv_record():
    from deeptutor.services.research.primitives import parse_feed

    (record,) = parse_feed(READY_ARXIV_FEED)
    assert record["arxiv_id"] == READY_ARXIV_ID
    assert record["authors"] == ["Nils Werner", "Tim Zeitz"]
    assert record["published"] == "2022-07-01T12:40:14Z"
    assert record["abstract"] == READY_ABSTRACT
    assert READY_SUPPORTED_QUOTE in record["abstract"]
    assert READY_IRRELEVANT_QUOTE in record["abstract"]
    assert CountingResearchClient().calls == [] and CountingEngine().calls == []
