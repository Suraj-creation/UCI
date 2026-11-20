"""Strict narration preserves whole accepted scripts; it never cleans a prefix."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import importlib
import io
import wave

import pytest

import deeptutor.services.voice as voice
from deeptutor.services.voice.config import TTSConfig


def _preparation():
    assert importlib.util.find_spec("deeptutor.services.voice.preparation"), (
        "Strict narration preparation must exist independently of ordinary lossy TTS"
    )
    return importlib.import_module("deeptutor.services.voice.preparation")


def _wav(frames: int = 24000) -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(24000)
        audio.writeframes(b"\x01\x00" * frames)
    return output.getvalue()


def test_preparation_changes_only_equivalent_whitespace_and_nfc():
    raw = "  Cafe\u0301\r\n\r\nExplain  every\tstep. The final clause stays.  "
    prepared = _preparation().prepare_narration(raw, configured_max_input_chars=4096)
    assert prepared.text == "Café\n\nExplain every step. The final clause stays."
    assert prepared.raw_script_sha256 == hashlib.sha256(raw.encode()).hexdigest()
    assert prepared.prepared_script_sha256 == hashlib.sha256(prepared.text.encode()).hexdigest()
    assert prepared.raw_script_chars == len(raw)
    assert prepared.prepared_script_chars == len(prepared.text)
    assert prepared.effective_budget == 3000


@pytest.mark.parametrize(
    "reasoning",
    [
        "The key step is `return answer`.",
        "The key step is:\n```python\nreturn answer\n```",
        "The key step is:\n| cause | result |\n| force | acceleration |",
        r"The key step is $x^2$.",
        r"The key step is \unknownformula{answer}.",
        "The key step is x = 2.",
        "The key step is a × b.",
        "The key step is x².",
        "The key step is ![force diagram](diagram.png).",
        "The key step is [this reference](https://example.test).",
        "The key step is <em>the conclusion</em>.",
        "The key step is:\n    return answer",
        "## The final reasoning",
        "The essential **reasoning** is here.",
    ],
)
def test_substantive_unsupported_syntax_never_becomes_valid_prefix(reasoning):
    module = _preparation()
    with pytest.raises(module.NarrationPreparationError) as failure:
        module.prepare_narration(
            "A valid introduction. " + reasoning, configured_max_input_chars=3000
        )
    assert failure.value.code == "unsupported_format"


@pytest.mark.parametrize("budget", [0, -1, None, "3000", True])
def test_invalid_configured_budget_fails_closed(budget):
    module = _preparation()
    with pytest.raises(module.NarrationPreparationError) as failure:
        module.prepare_narration("A complete explanation.", configured_max_input_chars=budget)
    assert failure.value.code == "invalid_budget"


def test_budget_is_applied_after_permitted_preparation_without_truncation():
    module = _preparation()
    assert module.prepare_narration("  Whole.  ", configured_max_input_chars=6).text == "Whole."
    with pytest.raises(module.NarrationPreparationError) as failure:
        module.prepare_narration("The conclusion must remain.", configured_max_input_chars=12)
    assert failure.value.code == "over_budget"


def test_empty_script_is_recoverable():
    module = _preparation()
    with pytest.raises(module.NarrationPreparationError) as failure:
        module.prepare_narration(" \r\n\t ", configured_max_input_chars=3000)
    assert failure.value.code == "empty_script"


def test_receipt_rejects_inconsistent_script_identity_or_budget():
    from pydantic import ValidationError

    module = _preparation()
    receipt = dict(
        narration_revision="0" * 64,
        target_revision="target",
        raw_script_sha256="0" * 64,
        raw_script_chars=10,
        prepared_script_sha256="0" * 64,
        prepared_script_chars=10,
        effective_budget=10,
        audio_sha256="0" * 64,
        media_type="audio/wav",
    )
    for changed in [
        {"raw_script_sha256": "1" * 64},
        {"effective_budget": 9},
        {"media_type": "text/html"},
        {"v": True},
        {"v": 1.0},
        {"preparation_version": True},
        {"truncated": 0},
    ]:
        with pytest.raises(ValidationError):
            module.NarrationSpeechReceipt(**{**receipt, **changed})


@pytest.mark.asyncio
async def test_strict_synthesis_sends_exact_final_clause_once_and_hashes_audio(monkeypatch):
    _preparation()
    assert hasattr(voice, "synthesize_narration")
    captured = []
    config = TTSConfig(model="fake", max_input_chars=200)
    resolutions = []

    def resolve(**kwargs):
        resolutions.append(kwargs)
        return config

    class Adapter:
        async def synthesize(self, text, selected):
            captured.append((text, selected))
            return _wav(), "audio/wav"

    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config", resolve
    )
    monkeypatch.setattr(voice, "get_tts_adapter", lambda name: Adapter())
    monkeypatch.setattr(
        voice, "strip_markdown_for_speech", lambda *a, **k: pytest.fail("Lossy cleaner called")
    )
    script = "Every step is spoken. The final clause remains intact."
    result = await voice.synthesize_narration(
        script,
        narration_revision=hashlib.sha256(script.encode()).hexdigest(),
        target_revision="target",
    )
    assert captured == [(script, config)]
    assert len(resolutions) == 1
    audio = base64.b64decode(result.audio_base64, validate=True)
    assert audio == _wav()
    assert result.receipt.audio_sha256 == hashlib.sha256(audio).hexdigest()
    assert result.receipt.coverage == "whole"
    assert result.receipt.truncated is False
    assert result.receipt.raw_script_sha256 == result.receipt.narration_revision
    assert result.receipt.prepared_script_chars == len(script)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "audio,media_type",
    [
        (b"", "audio/wav"),
        (b"RIFFgarbage", "audio/wav"),
        (b"not audio", "audio/mpeg"),
        (_wav(), "text/html"),
        (b"x" * (20 * 1024 * 1024 + 1), "audio/wav"),
    ],
    ids=["empty", "bad-wav", "bad-mp3", "bad-mime", "oversized"],
)
async def test_unusable_empty_or_oversized_media_gets_no_whole_receipt(
    monkeypatch, audio, media_type
):
    _preparation()
    assert hasattr(voice, "synthesize_narration")
    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config",
        lambda **k: TTSConfig(model="fake"),
    )

    class Adapter:
        async def synthesize(self, *_args):
            return audio, media_type

    monkeypatch.setattr(voice, "get_tts_adapter", lambda name: Adapter())
    script = "A whole explanation."
    with pytest.raises(voice.VoiceProviderError):
        await voice.synthesize_narration(
            script,
            narration_revision=hashlib.sha256(script.encode()).hexdigest(),
            target_revision="target",
        )


@pytest.mark.asyncio
async def test_gemini_appended_instructions_fail_before_provider_call(monkeypatch):
    _preparation()
    assert hasattr(voice, "synthesize_narration")
    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config",
        lambda **k: TTSConfig(model="fake", adapter="gemini", instructions="Read dramatically"),
    )
    monkeypatch.setattr(voice, "get_tts_adapter", lambda name: pytest.fail("Unsafe provider input"))
    script = "A whole explanation."
    with pytest.raises(voice.VoiceProviderError):
        await voice.synthesize_narration(
            script,
            narration_revision=hashlib.sha256(script.encode()).hexdigest(),
            target_revision="target",
        )


@pytest.mark.asyncio
async def test_changed_script_cannot_receive_an_old_revision_receipt(monkeypatch):
    _preparation()
    assert hasattr(voice, "synthesize_narration")
    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config",
        lambda **k: TTSConfig(model="fake"),
    )
    monkeypatch.setattr(
        voice, "get_tts_adapter", lambda name: pytest.fail("Changed script reached provider")
    )
    with pytest.raises(ValueError):
        await voice.synthesize_narration(
            "A replacement script.", narration_revision="0" * 64, target_revision="target"
        )


@pytest.mark.asyncio
async def test_truncated_wav_is_not_usable_even_when_riff_size_matches():
    module = _preparation()
    audio = _wav()[:-1]
    audio = audio[:4] + (len(audio) - 8).to_bytes(4, "little") + audio[8:]
    with pytest.raises(voice.VoiceProviderError):
        await module.validate_narration_audio(audio, "audio/wav", prepared_script_chars=1)


@pytest.mark.asyncio
async def test_pcm_is_wrapped_and_hashable_as_the_actual_returned_wav():
    module = _preparation()
    audio, mime = await module.validate_narration_audio(
        b"\x01\x00" * 1200, "audio/pcm;rate=24000;channels=1", prepared_script_chars=1
    )
    assert mime == "audio/wav"
    with wave.open(io.BytesIO(audio), "rb") as stream:
        assert stream.getnframes() == 1200


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "media_type",
    [
        "audio/pcm;rate=oops;channels=1",
        "audio/pcm;rate=0;channels=1",
        "audio/pcm;rate=24000;channels=oops",
        "audio/l16;rate=24000;channels=1",
    ],
)
async def test_malformed_or_ambiguous_pcm_never_uses_a_guessed_format(media_type):
    with pytest.raises(voice.VoiceProviderError):
        await _preparation().validate_narration_audio(
            b"\x01\x00" * 30, media_type, prepared_script_chars=1
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["missing", "decoder-failure", "empty", "timeout"])
async def test_compressed_decode_fails_closed_and_does_not_keep_provider_logs(monkeypatch, outcome):
    module = _preparation()
    calls = []

    class Decoder:
        returncode = 1 if outcome == "decoder-failure" else 0
        killed = False

        async def communicate(self, audio):
            assert audio == b"ID3fake"
            if outcome == "timeout":
                self.returncode = None
                raise TimeoutError()
            return b"out_time_us=0\n" if outcome == "empty" else b"out_time_us=1000\n", None

        def kill(self):
            self.killed = True

        async def wait(self):
            return 0

    decoder = Decoder()

    async def create(*args, **kwargs):
        calls.append((args, kwargs))
        if outcome == "missing":
            raise FileNotFoundError()
        return decoder

    monkeypatch.setattr(module.asyncio, "create_subprocess_exec", create)
    with pytest.raises(voice.VoiceProviderError):
        await module.validate_narration_audio(b"ID3fake", "audio/mpeg", prepared_script_chars=1)
    assert calls[0][1]["stderr"] == asyncio.subprocess.DEVNULL
    assert decoder.killed is (outcome == "timeout")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "frames,script", [(1, "A whole explanation."), (24000, "Long explanation. " * 30)]
)
async def test_absurdly_short_provider_audio_cannot_receive_whole_receipt(
    monkeypatch, frames, script
):
    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config",
        lambda **k: TTSConfig(model="fake"),
    )

    class Adapter:
        async def synthesize(self, *_args):
            return _wav(frames), "audio/wav"

    monkeypatch.setattr(voice, "get_tts_adapter", lambda name: Adapter())
    with pytest.raises(voice.VoiceProviderError, match="short"):
        await voice.synthesize_narration(
            script,
            narration_revision=hashlib.sha256(script.encode()).hexdigest(),
            target_revision="target",
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "duration_us,chars,accepted",
    [(41, 1, False), (50000, 1, True), (1000000, 101, False), (1000000, 100, True)],
)
async def test_full_compressed_decode_duration_obeys_same_conservative_floor(
    monkeypatch, duration_us, chars, accepted
):
    module = _preparation()

    class Decoder:
        returncode = 0

        async def communicate(self, audio):
            assert audio == b"ID3fake"
            return f"out_time_us={duration_us}\nprogress=end\n".encode(), None

    async def create(*_args, **_kwargs):
        return Decoder()

    monkeypatch.setattr(module.asyncio, "create_subprocess_exec", create)
    if accepted:
        assert await module.validate_narration_audio(
            b"ID3fake", "audio/mpeg", prepared_script_chars=chars
        ) == (b"ID3fake", "audio/mpeg")
    else:
        with pytest.raises(voice.VoiceProviderError, match="short"):
            await module.validate_narration_audio(
                b"ID3fake", "audio/mpeg", prepared_script_chars=chars
            )
