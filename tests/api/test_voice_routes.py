"""Voice router tests — /tts and /stt request/response contracts."""

from __future__ import annotations

import io
from typing import Any
import wave

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import voice as voice_router
from deeptutor.services.voice import VoiceProviderError
from deeptutor.services.voice.base import VoiceProviderTimeout
from tests.api import test_settings_router as settings_tests
from tests.api.test_settings_router import (
    _OPTIONS,
    _account_headers,
    _companion_catalog,
    _grant_chat,
)

companion_http = settings_tests.companion_http
as_user = settings_tests.as_user
make_user = settings_tests.make_user
mu_isolated_root = settings_tests.mu_isolated_root


@pytest.mark.parametrize(
    "text,cap", [("x" * 201, 200), ("$x^2$", 8)], ids=["raw-cap", "math-expansion"]
)
def test_guarded_tts_real_facade_refuses_prepared_limit_before_adapter(
    companion_http, monkeypatch, text, cap
):
    from deeptutor.api.routers import auth
    from deeptutor.services import voice
    from deeptutor.services.config import provider_runtime
    from deeptutor.services.voice.config import TTSConfig

    http, _path = companion_http
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    proof = http.get(_OPTIONS, params={"companion_workspace": ""}).json()["companion"]
    calls, acquired = [], []

    class Adapter:
        async def synthesize(self, text, config):
            calls.append(text)
            return b"audio", "audio/mpeg"

    monkeypatch.setattr(
        provider_runtime,
        "resolve_tts_runtime_config",
        lambda **_: TTSConfig(model="synthetic", max_input_chars=cap),
    )
    monkeypatch.setattr(voice, "_math_speak_from_settings", lambda: True)
    monkeypatch.setattr(
        voice, "get_tts_adapter", lambda name: (acquired.append(name), Adapter())[1]
    )
    response = http.post(
        "/api/voice/tts", json={"text": text}, headers={"X-DeepTutor-Voice-Selection": proof["tts"]}
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "voice_input_too_long"}
    assert calls == [] and acquired == []


def test_guarded_tts_real_facade_boundary_uses_exact_checked_catalog_once(
    companion_http, monkeypatch
):
    from deeptutor.api.routers import auth
    from deeptutor.services import voice
    from deeptutor.services.config import provider_runtime
    from deeptutor.services.config.model_catalog import ModelCatalogService
    from deeptutor.services.voice.config import TTSConfig

    http, _path = companion_http
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    proof = http.get(_OPTIONS, params={"companion_workspace": ""}).json()["companion"]
    snapshots, resolved, spoken = [], [], []
    read = ModelCatalogService.read_selection_snapshot

    def snapshot(service):
        value = read(service)
        snapshots.append(value)
        return value

    def resolve(*, catalog):
        resolved.append(catalog)
        return TTSConfig(model="synthetic", max_input_chars=200)

    class Adapter:
        async def synthesize(self, text, config):
            spoken.append(text)
            return b"audio", "audio/mpeg"

    monkeypatch.setattr(ModelCatalogService, "read_selection_snapshot", snapshot)
    monkeypatch.setattr(provider_runtime, "resolve_tts_runtime_config", resolve)
    monkeypatch.setattr(voice, "get_tts_adapter", lambda _: Adapter())
    response = http.post(
        "/api/voice/tts",
        json={"text": "x" * 200},
        headers={"X-DeepTutor-Voice-Selection": proof["tts"]},
    )
    assert response.status_code == 200 and response.content == b"audio"
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["cache-control"] == "no-store"
    assert len(resolved) == len(snapshots) == 1 and resolved[0] is snapshots[0]
    assert spoken == ["x" * 200]


@pytest.mark.parametrize("kind", ["tts", "stt"])
def test_guarded_voice_checks_current_scope_and_executes_exact_snapshot(
    companion_http,
    monkeypatch,
    as_user,
    kind,
):
    import json

    from deeptutor.multi_user.grants import save_grant
    from deeptutor.services.config.model_catalog import ModelCatalogService
    from deeptutor.services.workspace import get_content_workspace_service

    http, path = companion_http
    alice, bob = _account_headers("alice"), _account_headers("bob")
    for uid in ("alice", "bob"):
        _grant_chat(uid)
    with as_user("alice"):
        second = get_content_workspace_service().create_workspace("Other")["workspace_id"]
    proof = http.get(_OPTIONS, params={"companion_workspace": ""}, headers=alice).json()[
        "companion"
    ]
    calls = []
    snapshots = []
    read = ModelCatalogService.read_selection_snapshot

    def observe_read(service):
        snapshot = read(service)
        snapshots.append(snapshot)
        return snapshot

    async def facade(*args, **kwargs):
        if kind == "tts":
            assert kwargs["allow_truncation"] is False
        else:
            assert "allow_truncation" not in kwargs
        calls.append(kwargs["catalog"])
        return (b"audio", "audio/mpeg") if kind == "tts" else "transcript"

    monkeypatch.setattr(ModelCatalogService, "read_selection_snapshot", observe_read)
    monkeypatch.setattr(
        voice_router, "synthesize_speech" if kind == "tts" else "transcribe_audio", facade
    )

    def post(marker, account=alice, workspace=""):
        body = (
            {"json": {"text": "reply"}}
            if kind == "tts"
            else {
                "files": {"file": ("clip.webm", b"clip", "audio/webm")},
            }
        )
        return http.post(
            f"/api/voice/{kind}",
            params={"dt_workspace": workspace},
            headers={**account, "X-DeepTutor-Voice-Selection": marker},
            **body,
        )

    assert post(proof[kind]).status_code == 200
    assert len(calls) == 1 and calls[0] is snapshots[0]
    calls.clear()
    assert post("", alice).status_code == 409
    assert post("forged", alice).status_code == 409
    assert post(proof[kind], bob).status_code == 409
    assert post(proof[kind], workspace=second).status_code == 409
    assert post(proof["stt" if kind == "tts" else "tts"]).status_code == 409
    catalog = _companion_catalog()
    target = catalog["services"][kind]["profiles"][1]
    target["models"][0]["model"] = "changed"
    path.write_text(json.dumps(catalog), encoding="utf-8")
    assert post(proof[kind]).status_code == 409
    target.update(binding="openai", base_url="https://example.invalid/v1", api_key="")
    path.write_text(json.dumps(catalog), encoding="utf-8")
    assert post(proof[kind]).status_code == 409
    path.write_text(json.dumps(_companion_catalog()), encoding="utf-8")
    save_grant("alice", {})
    assert post(proof[kind]).status_code == 409
    _grant_chat("alice", {"allowed_surfaces": ["chat"], "allowed_capabilities": ["chat"]})
    assert post(proof[kind]).status_code == 403
    assert calls == []


@pytest.mark.parametrize("kind", ["stt", "tts"])
def test_guarded_provider_failure_exposes_only_stable_category(companion_http, monkeypatch, kind):
    from deeptutor.api.routers import auth

    http, _path = companion_http
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    proof = http.get(_OPTIONS, params={"companion_workspace": ""}).json()["companion"]

    async def rejected(*args, **kwargs):
        raise VoiceProviderError("fixture-private-upstream-detail")

    monkeypatch.setattr(
        voice_router, "synthesize_speech" if kind == "tts" else "transcribe_audio", rejected
    )
    body = (
        {"json": {"text": "hello"}}
        if kind == "tts"
        else {"files": {"file": ("test.webm", b"clip")}}
    )
    result = http.post(
        f"/api/voice/{kind}", headers={"X-DeepTutor-Voice-Selection": proof[kind]}, **body
    )
    assert result.status_code == 502
    assert result.json()["detail"] == "voice_provider_error"


def test_supplied_empty_voice_guard_never_dispatches(client, monkeypatch):
    calls = []

    async def synth(*args, **kwargs):
        calls.append(args)
        return b"audio", "audio/mpeg"

    monkeypatch.setattr(voice_router, "synthesize_speech", synth)
    response = client.post(
        "/api/voice/tts", json={"text": "reply"}, headers={"X-DeepTutor-Voice-Selection": ""}
    )
    assert response.status_code == 409
    assert calls == []


def test_guard_declines_automatic_openrouter_tts_fallback(companion_http, monkeypatch):
    import json

    from deeptutor.api.routers import auth

    client, path = companion_http
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    catalog = _companion_catalog()
    local = client.get(_OPTIONS, params={"companion_workspace": ""}).json()["companion"]
    catalog["services"]["tts"]["profiles"][1].update(
        binding="openrouter", base_url="https://example.invalid/v1", api_key="fixture-only"
    )
    path.write_text(json.dumps(catalog), encoding="utf-8")
    current = client.get(_OPTIONS, params={"companion_workspace": ""}).json()["companion"]
    assert current["tts"] is None and current["stt"] == local["stt"]

    async def no_speech(*args, **kwargs):
        pytest.fail("Companion dispatched to an adapter with automatic provider fallback")

    monkeypatch.setattr(voice_router, "synthesize_speech", no_speech)
    response = client.post(
        "/api/voice/tts",
        json={"text": "reply"},
        headers={"X-DeepTutor-Voice-Selection": local["tts"]},
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        "registry-loopback",
        "registry-custom",
        "missing-linked-url",
        "malformed-profile-ref",
        "malformed-model-ref",
        "malformed-connection-id",
        "minimax-format",
        "volcengine-format",
        "gemini-model",
    ],
)
def test_inspection_declines_invalid_target_at_read_and_dispatch(
    companion_http, monkeypatch, change
):
    import json

    from deeptutor.api.routers import auth

    client, path = companion_http
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    catalog = _companion_catalog()
    profile = catalog["services"]["tts"]["profiles"][1]
    model = profile["models"][0]
    local = profile["base_url"]
    connection = {"id": "conn", "provider": "vllm", "base_url": local}
    if change.startswith("registry"):
        if change == "registry-custom":
            connection.update(
                provider="custom", base_url="https://voice.invalid/v1", api_key="fixture-only"
            )
        catalog["connections"] = [connection]
        model["provider_ref"] = {
            "connection_id": "conn",
            "default_base_url": connection["base_url"],
        }
    elif change == "missing-linked-url":
        catalog["connections"] = [connection]
        profile["connection_id"] = "conn"
    elif change.endswith("-format"):
        profile.update(
            binding="minimax" if change == "minimax-format" else "volcengine",
            api_key="fixture-only",
            base_url="",
        )
        model.update(voice="sample-speaker", response_format="mp3")
    elif change == "gemini-model":
        profile.update(binding="gemini", api_key="fixture-only", base_url="")
        model.update(model="models/gemini-tts", voice="Kore", response_format="wav")

    def inspect():
        path.write_text(json.dumps(catalog), encoding="utf-8")
        result = client.get(_OPTIONS, params={"companion_workspace": ""})
        assert result.status_code == 200
        return result.json()["companion"]

    good = inspect()
    assert good["tts"] and good["stt"]
    if change in ("registry-loopback", "registry-custom", "missing-linked-url"):
        connection["base_url"] = ""
    elif change == "malformed-model-ref":
        model["provider_ref"] = []
    elif change == "malformed-profile-ref":
        profile["provider_ref"] = {}
    elif change == "malformed-connection-id":
        profile["connection_id"] = []
    elif change.endswith("-format"):
        model["response_format"] = "MP3"
    else:
        model["model"] = "/"
    invalid = inspect()
    assert invalid["tts"] is None and invalid["stt"] == good["stt"]

    async def no_dispatch(*args, **kwargs):
        pytest.fail("Invalid configuration reached the speech facade")

    monkeypatch.setattr(voice_router, "synthesize_speech", no_dispatch)
    refused = client.post(
        "/api/voice/tts",
        json={"text": "review"},
        headers={"X-DeepTutor-Voice-Selection": good["tts"]},
    )
    assert refused.status_code == 409


def test_inspection_preserves_explicit_service_overrides_and_hosted_defaults(
    companion_http, monkeypatch
):
    import json

    from deeptutor.api.routers import auth

    client, path = companion_http
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    catalog = _companion_catalog()
    source = catalog["services"]["llm"]["profiles"][1]
    target = catalog["services"]["tts"]["profiles"][1]
    source.update(binding="custom", base_url="")
    target["provider_ref"] = {
        "service": "llm",
        "profile_id": "chosen",
        "default_base_url": "http://localhost:9000/v1",
    }

    def marker():
        path.write_text(json.dumps(catalog), encoding="utf-8")
        return client.get(_OPTIONS, params={"companion_workspace": ""}).json()["companion"]["tts"]

    assert marker() is None
    override = {"enabled": True, "base_url": "http://localhost:9000/v1"}
    source["service_overrides"] = {"tts": override}
    assert marker()
    override["enabled"] = False
    assert marker() is None
    source.update(binding="openai", api_key="fixture-only")
    del target["provider_ref"]["default_base_url"]
    assert marker()


@pytest.fixture()
def client() -> TestClient:
    app = FastAPI()
    app.include_router(voice_router.router, prefix="/api/voice")
    return TestClient(app)


def test_tts_returns_audio_bytes(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    async def fake_synth(text: str, *, voice=None, response_format=None, **kwargs: Any):
        assert "allow_truncation" not in kwargs
        captured["text"] = text
        captured["voice"] = voice
        captured["format"] = response_format
        return b"audio-bytes", "audio/mpeg"

    monkeypatch.setattr(voice_router, "synthesize_speech", fake_synth)
    resp = client.post("/api/voice/tts", json={"text": "hello", "voice": "nova"})
    assert resp.status_code == 200
    assert resp.content == b"audio-bytes"
    assert resp.headers["content-type"] == "audio/mpeg"
    assert captured == {"text": "hello", "voice": "nova", "format": None}


def test_tts_wraps_pcm_bytes_as_browser_playable_wav(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pcm = b"\x00\x00\x01\x00" * 12

    async def fake_synth(text: str, *, voice=None, response_format=None, **_: Any):
        return pcm, "audio/pcm;rate=24000;channels=1"

    monkeypatch.setattr(voice_router, "synthesize_speech", fake_synth)
    resp = client.post("/api/voice/tts", json={"text": "hello"})

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "audio/wav"
    assert resp.content.startswith(b"RIFF")
    with wave.open(io.BytesIO(resp.content), "rb") as wav:
        assert wav.getframerate() == 24000
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.readframes(wav.getnframes()) == pcm


def test_tts_rejects_empty_text(client: TestClient) -> None:
    resp = client.post("/api/voice/tts", json={"text": ""})
    assert resp.status_code == 422  # pydantic min_length


def test_tts_provider_error_is_502(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(*_: Any, **__: Any):
        raise VoiceProviderError("upstream down")

    monkeypatch.setattr(voice_router, "synthesize_speech", boom)
    resp = client.post("/api/voice/tts", json={"text": "hi"})
    assert resp.status_code == 502
    assert "upstream down" in resp.json()["detail"]


def test_tts_missing_config_is_400(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def no_config(*_: Any, **__: Any):
        raise ValueError("No active TTS model is configured.")

    monkeypatch.setattr(voice_router, "synthesize_speech", no_config)
    resp = client.post("/api/voice/tts", json={"text": "hi"})
    assert resp.status_code == 400


def test_tts_timeout_is_504_with_an_actionable_setting(client, monkeypatch) -> None:
    async def timeout(*args, **kwargs):
        raise VoiceProviderTimeout()

    monkeypatch.setattr(voice_router, "synthesize_speech", timeout)
    resp = client.post("/api/voice/tts", json={"text": "hello"})
    assert resp.status_code == 504
    assert "Request timeout (seconds)" in resp.json()["detail"]


def test_stt_returns_text(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    async def fake_transcribe(audio: bytes, *, filename: str, content_type: str, language=None):
        captured["bytes"] = len(audio)
        captured["filename"] = filename
        captured["content_type"] = content_type
        return "hello world"

    monkeypatch.setattr(voice_router, "transcribe_audio", fake_transcribe)
    resp = client.post(
        "/api/voice/stt",
        files={"file": ("clip.webm", b"audiobytes", "audio/webm")},
    )
    assert resp.status_code == 200
    assert resp.json() == {"text": "hello world"}
    assert captured["filename"] == "clip.webm"
    assert captured["bytes"] == 10
    assert captured["content_type"] == "audio/webm"


def test_stt_forwards_the_browser_reported_mime_verbatim(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The route reports what the client sent; the adapter owns wire shaping.

    Stripping the codec parameter happens once, at the boundary that puts the
    value on the wire (``OpenAICompatSTTAdapter._post_multipart``), so the route
    must not normalize it a second time.
    """
    captured: dict[str, Any] = {}

    async def fake_transcribe(audio: bytes, *, filename: str, content_type: str, language=None):
        captured["content_type"] = content_type
        return "hello"

    monkeypatch.setattr(voice_router, "transcribe_audio", fake_transcribe)
    resp = client.post(
        "/api/voice/stt",
        files={"file": ("recording.webm", b"audiobytes", "audio/webm;codecs=opus")},
    )
    assert resp.status_code == 200
    assert captured["content_type"] == "audio/webm;codecs=opus"


def test_stt_rejects_empty_upload(client: TestClient) -> None:
    resp = client.post(
        "/api/voice/stt",
        files={"file": ("empty.webm", b"", "audio/webm")},
    )
    assert resp.status_code == 400


@pytest.mark.parametrize("kind", ["tts", "stt"])
def test_guarded_voice_reports_unreadable_policy_as_unavailable_not_changed(
    companion_http, monkeypatch, kind
):
    """A busy or unreadable account policy is a 503, never the 409 that means the selection changed."""
    http, _path = companion_http
    alice = _account_headers("alice")
    _grant_chat("alice")
    calls = []

    async def facade(*args, **kwargs):
        calls.append(kwargs)
        return (b"audio", "audio/mpeg") if kind == "tts" else "transcript"

    monkeypatch.setattr(voice_router, "synthesize_speech", facade)
    monkeypatch.setattr(voice_router, "transcribe_audio", facade, raising=False)
    from deeptutor.services.voice import selection as selection_module

    monkeypatch.setattr(selection_module, "inspect_learning_access", lambda user: None)
    headers = {**alice, "X-DeepTutor-Voice-Selection": "0" * 64}
    if kind == "tts":
        response = http.post("/api/voice/tts", json={"text": "reply"}, headers=headers)
    else:
        response = http.post(
            "/api/voice/stt", files={"file": ("a.webm", b"abc", "audio/webm")}, headers=headers
        )
    assert response.status_code == 503
    assert response.json()["detail"] == "voice_access_unavailable"
    assert calls == []
