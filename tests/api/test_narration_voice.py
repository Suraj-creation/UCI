"""Result references, fresh authorization and whole receipts on strict voice."""

from __future__ import annotations

import base64
import hashlib
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import voice


@pytest.fixture
def narration_client(monkeypatch):
    app = FastAPI()
    app.include_router(voice.router, prefix="/api/voice")
    script = "Explain the whole concept. Include the final clause."
    revision = hashlib.sha256(script.encode()).hexdigest()
    calls = []
    authorized = SimpleNamespace(
        script=script, narration_revision=revision, target_revision="target", finish_reason="stop"
    )

    async def result(turn_id, **kwargs):
        calls.append((turn_id, kwargs))
        return authorized

    service = SimpleNamespace(get_narration_result=result)
    monkeypatch.setattr(voice, "_turn_application_service", lambda: service, raising=False)
    envelope = {
        "audio_base64": base64.b64encode(b"validated-audio").decode(),
        "media_type": "audio/wav",
        "receipt": {
            "v": 1,
            "narration_revision": revision,
            "target_revision": "target",
            "raw_script_sha256": revision,
            "raw_script_chars": len(script),
            "prepared_script_sha256": revision,
            "prepared_script_chars": len(script),
            "preparation_policy": "spoken_prose_v1",
            "preparation_version": 1,
            "effective_budget": 3000,
            "coverage": "whole",
            "truncated": False,
            "audio_sha256": hashlib.sha256(b"validated-audio").hexdigest(),
            "media_type": "audio/wav",
        },
    }
    synthesized = []

    async def synthesize(text, **kwargs):
        synthesized.append((text, kwargs))
        return envelope

    monkeypatch.setattr(voice, "synthesize_narration", synthesize, raising=False)
    body = {
        "narration_turn_id": "derived-turn",
        "expected_target_revision": "target",
        "expected_script_revision": revision,
    }
    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            body=body,
            calls=calls,
            synthesized=synthesized,
            service=service,
            envelope=envelope,
            authorized=authorized,
        )


@pytest.mark.parametrize(
    "status,provider_code,expected",
    [
        (429, "insufficient_quota", "tts_quota"),
        (429, "credit_balance_exhausted", "tts_quota"),
        (429, "rate_limit_exceeded", "tts_rate_limit"),
        (404, "DeploymentNotFound", "tts_model"),
        (401, "invalid_api_key", "tts_auth"),
    ],
)
def test_narration_reports_safe_actionable_speech_failure(
    narration_client, monkeypatch, status, provider_code, expected
):
    import json

    from deeptutor.services.voice.base import VoiceProviderHTTPError

    async def failed(*args, **kwargs):
        raise VoiceProviderHTTPError(
            "upstream sk-secret-sample",
            status_code=status,
            body=json.dumps({"error": {"code": provider_code, "message": "sk-secret-sample"}}),
        )

    monkeypatch.setattr(voice, "synthesize_narration", failed)
    response = narration_client.client.post("/api/voice/narration", json=narration_client.body)
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == expected
    assert "sk-secret-sample" not in response.text
    assert "audio_base64" not in response.json()


def test_strict_route_synthesizes_only_authorized_stored_script_and_rechecks_after(
    narration_client,
):
    state = narration_client
    response = state.client.post("/api/voice/narration", json=state.body)
    assert response.status_code == 200
    assert response.json() == state.envelope
    assert response.headers["cache-control"] == "no-store"
    assert len(state.calls) == 2
    assert (
        state.calls[0]
        == state.calls[1]
        == (
            "derived-turn",
            {
                "expected_target_revision": "target",
                "expected_script_revision": state.body["expected_script_revision"],
            },
        )
    )
    assert state.synthesized == [
        (
            state.authorized.script,
            {
                "narration_revision": state.body["expected_script_revision"],
                "target_revision": "target",
            },
        )
    ]


def test_browser_cannot_replace_script_or_add_provider_overrides(narration_client):
    state = narration_client
    for extra in [
        {"script": "Browser replacement"},
        {"text": "Browser replacement"},
        {"voice": "another voice"},
    ]:
        response = state.client.post("/api/voice/narration", json={**state.body, **extra})
        assert response.status_code == 422
    assert state.calls == state.synthesized == []


@pytest.mark.parametrize(
    "failure,status",
    [
        (PermissionError("Grant revoked"), 403),
        (ValueError("Source changed"), 409),
        (KeyError("missing"), 404),
    ],
)
def test_stale_source_or_revoked_grant_during_synthesis_discards_media(
    narration_client, failure, status
):
    state = narration_client
    calls = []

    async def recheck(*args, **kwargs):
        calls.append(None)
        if len(calls) == 2:
            raise failure
        return state.authorized

    state.service.get_narration_result = recheck
    response = state.client.post("/api/voice/narration", json=state.body)
    assert response.status_code == status
    assert "audio_base64" not in response.json()
    assert len(state.synthesized) == 1


def test_unknown_finish_is_rejected_before_synthesis(narration_client):
    state = narration_client
    state.authorized.finish_reason = "unknown"
    response = state.client.post("/api/voice/narration", json=state.body)
    assert response.status_code == 409
    assert state.synthesized == []
