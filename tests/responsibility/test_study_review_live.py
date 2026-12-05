"""Opt-in live provider check for one synthetic private study review.

Set AVEN_STUDY_REVIEW_LIVE_BASE_URL and AVEN_STUDY_REVIEW_LIVE_MODEL, and
optionally set AVEN_STUDY_REVIEW_LIVE_API_KEY_ENV to the name of a token
environment variable. Use a fresh empty DEEPTUTOR_HOME on qualified storage.
Set AVEN_STUDY_REVIEW_LIVE_BINDING to llama_cpp or azure_openai for those providers.
Azure accepts AVEN_STUDY_REVIEW_LIVE_API_VERSION. Other OpenAI-compatible endpoints
use the default custom binding.
Run with a qualified Python from the checkout root using:

    python -m pytest --confcutdir=tests/responsibility -q -s \
        tests/responsibility/test_study_review_live.py
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
import ipaddress
import json
import os
from pathlib import Path
from secrets import token_urlsafe
from urllib.parse import urlsplit
from uuid import uuid4

import pytest

BASE_URL_ENV = "AVEN_STUDY_REVIEW_LIVE_BASE_URL"
MODEL_ENV = "AVEN_STUDY_REVIEW_LIVE_MODEL"
API_KEY_ENV = "AVEN_STUDY_REVIEW_LIVE_API_KEY_ENV"
TEST_ENV = (BASE_URL_ENV, MODEL_ENV, API_KEY_ENV)
REVIEWS = "/api/study-reviews"
MODEL_SELECTION = {"profile_id": "live-study-review", "model_id": "qualification-model"}
SOURCE_QUESTION = "What is a square number?"
SOURCE_ANSWER = (
    "A square number is a whole number multiplied by itself. One squared is 1. "
    "Two squared is 4. Three squared is 9. Four squared is 16. Five squared is 25."
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not any(os.getenv(name) for name in TEST_ENV), reason="No opt-in study review provider"
    ),
    pytest.mark.asyncio,
]


def _provider_environment():
    base_url = os.getenv(BASE_URL_ENV, "").strip().rstrip("/")
    model = os.getenv(MODEL_ENV, "").strip()
    token_env = os.getenv(API_KEY_ENV, "").strip()
    if not base_url or not model:
        pytest.fail("Set both the live review endpoint and model", pytrace=False)
    try:
        endpoint = urlsplit(base_url)
        hostname = endpoint.hostname
        port = endpoint.port
        try:
            loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            loopback = hostname == "localhost"
    except ValueError:
        pytest.fail("Invalid live review endpoint", pytrace=False)
    if (
        not hostname
        or port == 0
        or endpoint.username is not None
        or endpoint.query
        or endpoint.fragment
        or (endpoint.scheme != "https" and not (loopback and endpoint.scheme == "http"))
    ):
        pytest.fail("Use an HTTPS or loopback HTTP base URL without credentials", pytrace=False)
    if token_env and not os.getenv(token_env, "").strip():
        pytest.fail("The live review token environment variable is empty", pytrace=False)
    return base_url, model, token_env


def _configure_provider(monkeypatch, base_url, model, token_env):
    from deeptutor.services.config import get_model_catalog_service
    from deeptutor.services.provider_registry import api_format_for_provider

    catalog = get_model_catalog_service()
    binding = os.getenv("AVEN_STUDY_REVIEW_LIVE_BINDING") or "custom"
    catalog.save(
        {
            "services": {
                "llm": {
                    "active_profile_id": MODEL_SELECTION["profile_id"],
                    "active_model_id": MODEL_SELECTION["model_id"],
                    "profiles": [
                        {
                            "id": MODEL_SELECTION["profile_id"],
                            "name": "Study review qualification",
                            "binding": binding,
                            "api_format": api_format_for_provider("openai_chat", binding),
                            "api_version": os.getenv("AVEN_STUDY_REVIEW_LIVE_API_VERSION", ""),
                            "base_url": base_url,
                            "models": [{"id": MODEL_SELECTION["model_id"], "model": model}],
                        }
                    ],
                }
            }
        }
    )
    if token_env:
        load = catalog.load

        def load_with_token():
            configured = load()
            configured["services"]["llm"]["profiles"][0]["api_key"] = os.environ[token_env]
            return configured

        # Supply only the fixture credential in memory, using the normal provider resolution.
        monkeypatch.setattr(catalog, "load", load_with_token)


@asynccontextmanager
async def _surface():
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient

    from deeptutor.api.routers import auth, study_reviews
    from deeptutor.app.container import ApplicationContainer
    from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware

    container = ApplicationContainer.build()
    app = FastAPI()
    app.state.application_container = container
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(study_reviews.router)
    await container.start()
    try:
        container.study_reviews.start()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, container
    finally:
        await container.close()


async def _json(client, method, path, *, status=200, **kwargs):
    # An ASGI request gets its own context, just as it does under Uvicorn.
    response = await asyncio.create_task(client.request(method, path, **kwargs))
    assert response.status_code == status, f"{method} {path} returned HTTP {response.status_code}"
    return response.json()


@pytest.fixture
def review_owner(monkeypatch):
    provider = _provider_environment()
    home = Path(os.environ["DEEPTUTOR_HOME"]).resolve(strict=True)
    if any(home.iterdir()):
        pytest.fail("Use a fresh empty DEEPTUTOR_HOME for the live review check", pytrace=False)
    settings = home / "data/user/settings"
    settings.mkdir(parents=True)
    (settings / "auth.json").write_text('{"enabled":true,"cookie_secure":false}', encoding="utf-8")

    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.grants import save_grant
    from deeptutor.services import auth
    from tests.responsibility.evaluation_app import private_file

    assert auth.AUTH_ENABLED and not auth.POCKETBASE_ENABLED and auth.is_first_user()
    _configure_provider(monkeypatch, *provider)
    auth.add_user("live-review-bootstrap", token_urlsafe(24), role="admin")
    password = token_urlsafe(24)
    username = "live-review-owner"
    auth.add_user(username, password)
    user = user_from_token_payload(auth.authenticate(username, password))
    assert user.username == username and user.role == "user"
    save_grant(
        user.id,
        {
            "models": {
                "llm": [
                    {
                        "profile_id": MODEL_SELECTION["profile_id"],
                        "model_ids": [MODEL_SELECTION["model_id"]],
                    }
                ]
            }
        },
    )

    profile = home / "data/system/aven/study-review-pilot.json"
    profile.parent.mkdir(parents=True)
    now = datetime.now(UTC)
    private_file(
        profile,
        {
            "version": 1,
            "enabled": True,
            "starts_at": (now - timedelta(minutes=1)).isoformat(),
            "ends_at": (now + timedelta(minutes=10)).isoformat(),
            "retention_days": 1,
            "members": [
                {
                    "account_id": user.id,
                    "workspace_id": "",
                    "adult_confirmed": True,
                    **MODEL_SELECTION,
                }
            ],
        },
    )
    return user, {"username": username, "password": password}


async def _source(container, user):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.workspace.context import workspace_context

    with user_context(user), workspace_context(""):
        store = container.store_provider.get()
        session = await store.create_session(title="Square numbers")
        session_id = session["id"]
        turn_id = (await store.begin_turn(session_id, "chat"))["id"]
        question_id = await store.add_message(
            session_id, "user", SOURCE_QUESTION, metadata={"turn_id": turn_id}
        )
        answer_id = await store.add_message(
            session_id,
            "assistant",
            SOURCE_ANSWER,
            parent_message_id=question_id,
        )
        assert await store.link_turn_message(turn_id, answer_id)
        assert await store.transition_turn(turn_id, "completed", expected_status="running")
    return {
        "session_id": session_id,
        "branch_id": answer_id,
        "message_ids": [question_id, answer_id],
    }


async def test_live_provider_review_survives_reopen_in_chat_and_inbox(review_owner):
    user, login = review_owner
    async with _surface() as (client, container):
        await _json(client, "POST", "/api/auth/login", json=login)
        assert await _json(client, "GET", REVIEWS + "/availability") == {
            "enabled": True,
            "can_prepare": True,
            "reason": "",
        }
        selected = await _source(container, user)
        preview = await _json(client, "POST", REVIEWS + "/preview", json=selected)
        admitted = await _json(
            client,
            "POST",
            REVIEWS,
            status=201,
            json={
                **selected,
                "command_id": str(uuid4()),
                "title": preview["title"],
                "source_revision": preview["source_revision"],
                "criteria": ["Include five questions and answers based on the selected text."],
            },
        )
        review_id, revision = admitted["id"], admitted["revision"]
        assert revision == 1
        detail_path = f"{REVIEWS}/{review_id}?revision={revision}"
        async with asyncio.timeout(140):
            while True:
                ready = await _json(client, "GET", detail_path)
                if ready["status"] not in {"queued", "working"}:
                    break
                await asyncio.sleep(1)
        assert ready["status"] == "ready", f"Review ended {ready['status']}: {ready['reason']}"
        assert ready["source_revision"] == preview["source_revision"]
        assert ready["message_ids"] == selected["message_ids"]
        assert ready["held_back"] == 1 and len(ready["result"]["questions"]) == 4
        assert "usage" not in ready["result"]

    async with _surface() as (client, container):
        await _json(client, "POST", "/api/auth/login", json=login)
        chat = await _json(client, "GET", REVIEWS, params={"session_id": selected["session_id"]})
        inbox = await _json(client, "GET", REVIEWS, params={"ready_only": "true"})
        assert chat["items"] == inbox["items"]
        assert [(card["id"], card["revision"], card["status"]) for card in inbox["items"]] == [
            (review_id, revision, "ready")
        ]
        assert await _json(client, "GET", detail_path) == ready
        stored = container.study_reviews.ledger().get(user.id, "", review_id, revision)
        result = stored["result"]
        questions = result["questions"]
        assert len(questions) == len({item["question"].casefold() for item in questions}) == 5
        assert all(item["answer"].strip() for item in questions)
        assert ready["result"]["questions"] == questions[:-1]
        assert result["recap"] and result["worked_example"]["text"].strip()
        sources = dict(zip(selected["message_ids"], (SOURCE_QUESTION, SOURCE_ANSWER), strict=True))
        citation_count = 0
        for section in [*result["recap"], *questions, result["worked_example"]]:
            assert section["citations"]
            for citation in section["citations"]:
                assert citation["message_id"] in sources
                assert citation["quote"] and citation["quote"] in sources[citation["message_id"]]
                citation_count += 1
        assert [check["status"] for check in result["checks"]] == ["met"]
        usage = result["usage"]
        assert set(usage) == {"draft", "verification"}
        output_tokens = {
            stage: metrics.get("completion_tokens", metrics.get("output_tokens"))
            for stage, metrics in usage.items()
        }
        assert all(type(value) is int and value > 0 for value in output_tokens.values())

    print(
        json.dumps(
            {
                "id": review_id,
                "revision": revision,
                "status": "ready",
                "cited_answers": len(questions),
                "checked_citations": citation_count,
                "output_tokens": output_tokens,
            }
        ),
        flush=True,
    )
