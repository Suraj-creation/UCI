"""Nonlossy spoken-prose preparation and receipts for derived narration only."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import hashlib
import io
import re
from typing import Literal
import unicodedata
import wave

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .audio import _pcm16_to_wav
from .base import VoiceProviderError

MAX_NARRATION_AUDIO_BYTES = 20 * 1024 * 1024
_SHA256 = r"^[0-9a-f]{64}$"


class NarrationPreparationError(ValueError):
    """A recoverable whole-script failure; never a request to delete syntax."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class NarrationSpeechReceipt(BaseModel):
    """Evidence for accepted synthesis input, without an acoustic quality claim."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    v: Literal[1] = 1
    narration_revision: str = Field(pattern=_SHA256)
    target_revision: str = Field(min_length=1, max_length=256)
    raw_script_sha256: str = Field(pattern=_SHA256)
    raw_script_chars: int = Field(gt=0)
    prepared_script_sha256: str = Field(pattern=_SHA256)
    prepared_script_chars: int = Field(gt=0, le=3000)
    preparation_policy: Literal["spoken_prose_v1"] = "spoken_prose_v1"
    preparation_version: Literal[1] = 1
    effective_budget: int = Field(gt=0, le=3000)
    coverage: Literal["whole"] = "whole"
    truncated: Literal[False] = False
    audio_sha256: str = Field(pattern=_SHA256)
    media_type: str = Field(min_length=1, max_length=100)

    @model_validator(mode="before")
    @classmethod
    def strict_literal_types(cls, value):
        if isinstance(value, dict):
            for key in ("v", "preparation_version"):
                if key in value and type(value[key]) is not int:
                    raise ValueError(f"{key} must be integer one.")
            if "truncated" in value and type(value["truncated"]) is not bool:
                raise ValueError("truncated must be boolean false.")
        return value

    @model_validator(mode="after")
    def consistent_coverage(self):
        if self.raw_script_sha256 != self.narration_revision:
            raise ValueError("Narration revision must match the accepted raw script digest.")
        if self.prepared_script_chars > self.effective_budget:
            raise ValueError("Whole narration exceeds the effective budget.")
        if self.media_type not in {
            "audio/wav",
            "audio/mpeg",
            "audio/ogg",
            "audio/opus",
            "audio/flac",
            "audio/aac",
            "audio/mp4",
            "audio/webm",
        }:
            raise ValueError("Unsupported narration media type.")
        return self


class NarrationAudioEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    audio_base64: str
    media_type: str
    receipt: NarrationSpeechReceipt


@dataclass(frozen=True, slots=True)
class PreparedNarration:
    text: str
    raw_script_sha256: str
    raw_script_chars: int
    prepared_script_sha256: str
    prepared_script_chars: int
    effective_budget: int


def narration_budget(configured_max_input_chars: int) -> int:
    if type(configured_max_input_chars) is not int or configured_max_input_chars <= 0:
        raise NarrationPreparationError(
            "invalid_budget", "Configure a positive whole-number speech input limit."
        )
    return min(3000, configured_max_input_chars)


def prepare_narration(text: str, *, configured_max_input_chars: int) -> PreparedNarration:
    """Reject substantive syntax; normalize only NFC and equivalent whitespace.

    Counts are Unicode code points and hashes cover UTF-8. No ordinary Markdown
    cleaner or math verbalizer participates in this path.
    """
    budget = narration_budget(configured_max_input_chars)
    normalized = unicodedata.normalize("NFC", text.replace("\r\n", "\n"))
    unsupported = any(
        (unicodedata.category(char).startswith("C") and char not in "\n\t")
        or unicodedata.category(char) in {"Sm", "Nl", "No"}
        or "\U0001d400" <= char <= "\U0001d7ff"
        for char in normalized
    )
    unsupported = unsupported or bool(
        re.search(r"[`|\\$^_*={}<>\[\]#]", normalized)
        or re.search(r"(?m)^(?: {4}|\t)\S|^\s{0,3}(?:#{1,6}|>|[-+]|\d+[.)])\s", normalized)
        or re.search(r"&(?:#\w+|[A-Za-z]+);", normalized)
    )
    if unsupported:
        raise NarrationPreparationError(
            "unsupported_format",
            "Rewrite the complete explanation as spoken prose, including every reasoning step.",
        )
    prepared = re.sub(r"[^\S\n]+", " ", normalized).strip()
    if not prepared:
        raise NarrationPreparationError("empty_script", "The narration script is empty.")
    if len(prepared) > budget:
        raise NarrationPreparationError(
            "over_budget", f"The complete narration exceeds its {budget}-character speech budget."
        )
    return PreparedNarration(
        prepared,
        hashlib.sha256(text.encode("utf-8")).hexdigest(),
        len(text),
        hashlib.sha256(prepared.encode("utf-8")).hexdigest(),
        len(prepared),
        budget,
    )


def _validate_wav(audio: bytes) -> float:
    try:
        if (
            audio[:4] != b"RIFF"
            or audio[8:12] != b"WAVE"
            or int.from_bytes(audio[4:8], "little") != len(audio) - 8
        ):
            raise ValueError("Invalid WAV container")
        with wave.open(io.BytesIO(audio), "rb") as stream:
            frames = stream.getnframes()
            frame_bytes = stream.getnchannels() * stream.getsampwidth()
            sample_rate = stream.getframerate()
            if (
                frames <= 0
                or frame_bytes <= 0
                or sample_rate <= 0
                or len(stream.readframes(frames)) != frames * frame_bytes
            ):
                raise ValueError("No complete WAV frames")
            cursor, data_sizes = 12, []
            while cursor < len(audio):
                if cursor + 8 > len(audio):
                    raise ValueError("Incomplete WAV chunk")
                size = int.from_bytes(audio[cursor + 4 : cursor + 8], "little")
                end = cursor + 8 + size
                if end > len(audio):
                    raise ValueError("Incomplete WAV chunk")
                if audio[cursor : cursor + 4] == b"data":
                    data_sizes.append(size)
                cursor = end + size % 2
            if cursor != len(audio) or data_sizes != [frames * frame_bytes]:
                raise ValueError("Incomplete WAV frame or extra data")
            return frames / sample_rate
    except (wave.Error, EOFError, ValueError) as exc:
        raise VoiceProviderError("The speech provider returned unusable WAV audio.") from exc


async def _validate_compressed_audio(audio: bytes) -> float:
    """Decode the entire bounded result without retaining decoded audio or logs."""
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "pipe",
            "-threads",
            "1",
            "-i",
            "pipe:0",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
            "-progress",
            "pipe:1",
            "-stats_period",
            "60",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
    except OSError as exc:
        raise VoiceProviderError(
            "Install FFmpeg to validate this narration audio format, or choose WAV speech output."
        ) from exc
    try:
        progress, _ = await asyncio.wait_for(process.communicate(audio), timeout=15)
    except (TimeoutError, asyncio.CancelledError) as exc:
        if process.returncode is None:
            process.kill()
        await process.wait()
        if isinstance(exc, asyncio.CancelledError):
            raise
        raise VoiceProviderError(
            "Narration audio validation timed out. Try WAV speech output."
        ) from exc
    durations = [
        int(line[12:])
        for line in progress.splitlines()
        if line.startswith(b"out_time_us=") and line[12:].isdigit()
    ]
    if (
        process.returncode
        or len(progress) > 8192
        or not durations
        or durations[-1] <= 0
        or not progress.rstrip().endswith(b"progress=end")
    ):
        raise VoiceProviderError("The speech provider returned unusable audio.")
    return durations[-1] / 1_000_000


async def validate_narration_audio(
    audio: bytes, media_type: str, *, prepared_script_chars: int
) -> tuple[bytes, str]:
    """Fail closed before issuing a receipt; PCM is wrapped for browser playback."""
    if not isinstance(audio, bytes) or not audio or len(audio) > MAX_NARRATION_AUDIO_BYTES:
        raise VoiceProviderError("Narration audio must be nonempty and no larger than 20 MiB.")
    if not isinstance(media_type, str):
        raise VoiceProviderError("The speech provider returned no usable audio media type.")
    if type(prepared_script_chars) is not int or prepared_script_chars <= 0:
        raise VoiceProviderError("Narration audio validation requires the prepared script length.")
    # Engineering rejection of absurdly short results, not a speech-quality
    # measurement: even 100 Unicode code points per second is allowed.
    minimum_duration = max(0.05, prepared_script_chars / 100)
    mime = media_type.split(";", 1)[0].strip().lower()
    if mime == "audio/l16":
        raise VoiceProviderError("Choose explicitly supported PCM16 little-endian speech output.")
    if mime in {"audio/pcm", "audio/x-pcm"}:
        parameters = {}
        try:
            for item in media_type.split(";")[1:]:
                key, value = item.strip().split("=", 1)
                if key in parameters:
                    raise ValueError("Duplicate PCM parameter")
                parameters[key] = int(value)
            rate, channels = parameters["rate"], parameters["channels"]
        except (KeyError, ValueError) as exc:
            raise VoiceProviderError(
                "The speech provider returned ambiguous PCM audio parameters."
            ) from exc
        if not 8000 <= rate <= 192000 or channels not in {1, 2} or len(audio) % (2 * channels):
            raise VoiceProviderError("The speech provider returned invalid PCM audio.")
        audio = _pcm16_to_wav(audio, sample_rate=rate, channels=channels)
        mime = "audio/wav"
    if len(audio) > MAX_NARRATION_AUDIO_BYTES:
        raise VoiceProviderError("Narration audio exceeds 20 MiB after browser preparation.")
    if mime in {"audio/wav", "audio/x-wav", "audio/wave"}:
        if _validate_wav(audio) < minimum_duration:
            raise VoiceProviderError("The narration audio is too short for the complete script.")
        return audio, "audio/wav"
    signatures = {
        "audio/mpeg": audio.startswith(b"ID3") or audio[:1] == b"\xff",
        "audio/ogg": audio.startswith(b"OggS"),
        "audio/opus": audio.startswith(b"OggS"),
        "audio/flac": audio.startswith(b"fLaC"),
        "audio/aac": audio[:1] == b"\xff",
        "audio/mp4": audio[4:8] == b"ftyp",
        "audio/webm": audio.startswith(b"\x1aE\xdf\xa3"),
    }
    if not signatures.get(mime, False):
        raise VoiceProviderError(
            "The speech provider returned an unsupported or invalid audio format."
        )
    if await _validate_compressed_audio(audio) < minimum_duration:
        raise VoiceProviderError("The narration audio is too short for the complete script.")
    return audio, mime
