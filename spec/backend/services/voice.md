# services/voice

## Isolated Interactive capture candidate (2026-11-02)

The browser prototype supplies finite WAV bytes to the unchanged configured STT
facade. It does not add streaming recognition, change providers or bypass strict
whole-narration synthesis. Browser signal/HTTP cancellation does not prove provider
or server retirement. Live provider/microphone/acoustic validation is explicitly
deferred; no latency or echo qualification follows from deterministic PCM tests.

## Overview

Voice normalizes TTS/STT provider calls. Math verbalization is a TTS input projection; cue transcription preserves native alignment when the selected adapter supports it. Providers without timing fall back to explicitly untimed text cues rather than manufacturing timestamps.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/voice/__init__.py` | Voice services — text-to-speech and speech-to-text. |
| `deeptutor/services/voice/audio.py` | Audio containers and bounded normalization shared by native speech adapters. |
| `deeptutor/services/voice/base.py` | Base abstractions and shared helpers for voice providers. |
| `deeptutor/services/voice/config.py` | Resolved runtime configuration for voice (TTS / STT) providers. |
| `deeptutor/services/voice/discovery.py` | Live voice discovery. No bundled voice IDs, guessed endpoints or static fallback. |
| `deeptutor/services/voice/options.py` | Speech parameter hints, shared by settings and runtime defaults. |
| `deeptutor/services/voice/preview.py` | A transient TTS audition: explicit draft selection and no runtime writes. |
| `deeptutor/services/voice/selection.py` | Read-only inspection of explicit companion speech selections and current chat eligibility. |
| `deeptutor/services/voice/preparation.py` | Strict spoken-prose preparation, immutable coverage receipt, bounded audio validation for derived narration. |
| `deeptutor/services/voice/speech_text.py` | LaTeX/math verbalizer for the TTS pre-layer. |
| `deeptutor/services/voice/adapters/__init__.py` | Voice adapter registry. |
| `deeptutor/services/voice/adapters/azure_realtime.py` | Finite Azure text-input narration with verified transcripts and one WAV result. |
| `deeptutor/services/voice/adapters/dashscope.py` | Native Aliyun DashScope voice adapters. |
| `deeptutor/services/voice/adapters/gemini.py` | Native Gemini speech synthesis and completed-clip transcription through ``generateContent``. |
| `deeptutor/services/voice/adapters/mimo.py` | MiMo preset speech through chat completions, with base64 audio output. |
| `deeptutor/services/voice/adapters/minimax.py` | Native MiniMax synchronous speech synthesis with hex-encoded audio. |
| `deeptutor/services/voice/adapters/openai_compat.py` | OpenAI-compatible HTTP adapters for TTS and STT. |
| `deeptutor/services/voice/adapters/volcengine.py` | Doubao Speech HTTP v3, separate from Volcengine Ark. |

## Interface

`configured_voice_selection(catalog, kind, principal, workspace)` reads a detached catalog with linked connections resolved in memory. It requires exactly one explicit active profile and model in that service, a selectable profile, a recognized binding/adapter, and an HTTP(S) endpoint. Hosted configurations require a configured credential. Recognized local or custom keyless targets require an explicit loopback endpoint. Unresolved or ambiguous targets, unregistered adapters and endpoints carrying userinfo, query or fragment yield a null selection.

The SHA-256 validator binds the version, principal, normalized workspace, service, profile/model IDs, resolved provider, model name, provider source identity and endpoint origin/path. Keys and extra headers are excluded. Inspection reads configuration locally and produces no provider, billing or connectivity observation. Guarded calls share this inspected catalog with the native facade.

The native OpenRouter TTS adapter can automatically issue a second provider POST after an unsuccessful speech request. Companion TTS therefore yields null for that adapter. OpenRouter STT is evaluated independently, and ordinary voice requests retain their existing adapter behavior.

For keyless local and custom bindings, inspection checks that the effective endpoint comes from an installed source URL or enabled service override. A registry default alone supplies no such evidence. Present malformed provider or connection references withhold that service's validator. Deterministic adapter constraints include native case-sensitive MiniMax and Volcengine formats and Gemini's model-ID parser.

The explicit `azure_realtime` TTS binding supports the deployed `gpt-realtime`
model through Azure's GA `/openai/v1/realtime` WebSocket surface. It sends only
text messages and audio-output configuration, never microphone data, capture
requests or STT configuration. The existing synthesis timeout/cancellation
boundary owns the connection and closes it on cancellation or failure.

The adapter segments input into bounded responses without dropping characters.
Each response must finish successfully, contain valid nonempty PCM and report
a matching transcript before its audio may join the single 24 kHz mono WAV.
Paraphrased, partial, invalid or over-budget output fails without returning
partial media. Existing strict source/narration hashes, speech receipts and
browser whole-delivery verification remain required. This provider does not
enable Interactive Mode or create another conversation store/player.

Protocol reference: [Azure text-in/audio-out Realtime API](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/realtime-audio-websockets).

`preview.narration_failure_detail` classifies strict speech failures using HTTP
status and only known quota identifiers from structured provider JSON. It emits
fixed recovery codes and application-authored copy, without echoing upstream
text. Both `insufficient_quota` and `credit_balance_exhausted` identify exhausted
credit rather than a retryable rate limit. Existing ordinary TTS/STT adapters,
provider selection and strict whole-narration validation remain authoritative.

`synthesize_narration(script: str, *, narration_revision: str, target_revision: str) -> NarrationAudioEnvelope` is the additive strict facade. It resolves TTS configuration once, calls `prepare_narration`, verifies the raw UTF-8 script digest against the accepted revision, and sends the exact prepared text directly through the adapter timeout wrapper. It never calls the ordinary Markdown cleaner or math verbalizer. Gemini with nonempty instructions is rejected because its adapter prepends those instructions to spoken input. Other ordinary TTS behavior is unchanged.

`prepare_narration(text: str, *, configured_max_input_chars: int) -> PreparedNarration` accepts `spoken_prose_v1`: paragraphs explaining all code, tables and mathematics in words. It rejects code markup/indentation, pipes, images, links/HTML, TeX, unsupported mathematical notation and non-whitespace control/format characters. Permitted transformations are NFC, CRLF to LF, equivalent horizontal whitespace collapse and outer trimming. Newline paragraphs remain intact. Hashes use UTF-8 and character counts use Unicode code points. `narration_budget` is `min(3000, configured positive integer limit)`; invalid/nonpositive limits fail recoverably. Nothing is truncated or silently removed. The narration generator owns at most one whole-script rewrite; the voice service never segments or rewrites.

`NarrationSpeechReceipt` fields are `v=1`, `narration_revision`, `target_revision`, raw/prepared script SHA-256 and character counts, `preparation_policy=spoken_prose_v1`, `preparation_version=1`, `effective_budget`, `coverage=whole`, `truncated=false`, audio SHA-256 and media type. `NarrationAudioEnvelope` contains `audio_base64`, `media_type` and `receipt`. The receipt proves accepted synthesis-input coverage, not pronunciation or teaching quality.

`validate_narration_audio` requires `prepared_script_chars` and rejects empty, oversized (20 MiB decoded maximum), unsupported or unusable output. Complete PCM WAV containers are parsed and frame/chunk lengths checked; explicit PCM16 little-endian parameters are validated and wrapped as WAV before hashing. Compressed containers require a full bounded FFmpeg decode to null output, with a 15-second timeout, discarded stderr and bounded progress output; missing FFmpeg is a recoverable provider error. The complete WAV frame duration or final successful FFmpeg decoded duration must reach `max(0.05, prepared_script_chars / 100)` seconds, using Unicode code-point counts. This extremely generous 100-character-per-second floor is an engineering guard against absurdly short results, not a measured provider limit, speech-quality assessment or proof that every clause was audible. No audio is truncated to fit the guard, and receipt fields remain unchanged. The application route revalidates source/model policy after this await before returning media.

`synthesize_speech`, `transcribe_audio` and `transcribe_audio_cues` resolve configuration and dispatch separate TTS/STT adapter registries. `verbalize_latex_for_speech` prepares reader-facing speech without changing source documents.

`GeminiSTTAdapter` uses the dedicated `gemini-3.5-transcribe` model through native `generateContent` for completed clips. It sends base64 `inlineData` with MIME parameters removed, explicitly requests `audioTranscriptionConfig.mode: VERBATIM`, and supplies an optional language hint as `languageCodes`. It sends no instruction text. Native Google connections use `x-goog-api-key`; gateways retain the existing Gemini Bearer convention and `/openai` suffix normalization. Successful results require a `STOP` candidate and string `audioTranscription.text` or ordinary non-thought `text` parts, joined in order. An explicit empty string is valid silence; missing/malformed transcription, thought parts, and unknown or truncated completion are provider errors. This adapter adds no live stream, onset detection, timing, or retries; cue calls retain the base untimed fallback. Protocol: [Google audio transcription](https://ai.google.dev/gemini-api/docs/generate-content/transcribe).

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `async synthesize_speech(text: str, *, catalog: dict[str, Any] | None=None, voice: str | None=None, response_format: str | None=None, strip_markdown: bool=True, math_speak: bool | None=None) -> tuple[bytes, str]` — [deeptutor/services/voice/__init__.py:synthesize_speech]. Synthesize ``text`` using the active TTS catalog selection.
- `async transcribe_audio(audio: bytes, *, catalog: dict[str, Any] | None=None, filename: str='audio.webm', content_type: str='application/octet-stream', language: str | None=None) -> str` — [deeptutor/services/voice/__init__.py:transcribe_audio]. Transcribe ``audio`` using the active STT catalog selection.
- `async transcribe_audio_cues(audio: bytes, *, catalog: dict[str, Any] | None=None, filename: str='audio.webm', content_type: str='application/octet-stream', language: str | None=None) -> list[TranscriptCue]` — [deeptutor/services/voice/__init__.py:transcribe_audio_cues]. Transcribe ``audio`` into cue records using the active STT selection. Timing is adapter-dependent: `[deeptutor/services/voice/base.py:BaseSTTAdapter.transcribe_cues]` falls back to one `(0.0, 0.0, text, timed=False)` cue, or an empty list for blank text; zero timestamps on this fallback do not imply measured alignment.
- `pcm_to_wav(audio: bytes, sample_rate: int=24000) -> bytes` — [deeptutor/services/voice/audio.py:pcm_to_wav].
- `async normalize_wav(audio: bytes) -> bytes` — [deeptutor/services/voice/audio.py:normalize_wav]. 16 kHz mono signed PCM WAV; ffmpeg handles browser WebM/Opus too.
- `VoiceProviderError` (RuntimeError) — [deeptutor/services/voice/base.py:VoiceProviderError]. Raised when a TTS/STT provider request fails or is misconfigured.
- `VoiceProviderError.__init__(self, message: str, *, public_message: str | None=None) -> None` — [deeptutor/services/voice/base.py:VoiceProviderError.__init__].
- `VoiceProviderTimeout` (VoiceProviderError) — [deeptutor/services/voice/base.py:VoiceProviderTimeout]. A synthesis deadline or transport timeout, with safe actionable copy.
- `VoiceProviderTimeout.__init__(self) -> None` — [deeptutor/services/voice/base.py:VoiceProviderTimeout.__init__].
- `VoiceProviderHTTPError` (VoiceProviderError) — [deeptutor/services/voice/base.py:VoiceProviderHTTPError]. Provider returned a non-2xx HTTP response.
- `VoiceProviderHTTPError.__init__(self, message: str, *, status_code: int, body: str='', public_message: str | None=None) -> None` — [deeptutor/services/voice/base.py:VoiceProviderHTTPError.__init__].
- `BaseTTSAdapter` (ABC) — [deeptutor/services/voice/base.py:BaseTTSAdapter]. Abstract text-to-speech adapter.
- `async BaseTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/base.py:BaseTTSAdapter.synthesize]. Synthesize ``text`` to audio.
- `async synthesize_with_timeout(adapter: BaseTTSAdapter, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/base.py:synthesize_with_timeout]. One deadline covers synthesis, streams and audio downloads in every entry point.
- `TranscriptCue` — [deeptutor/services/voice/base.py:TranscriptCue]. One timed span of recognised speech, relative to the clip's own start.
- `BaseSTTAdapter` (ABC) — [deeptutor/services/voice/base.py:BaseSTTAdapter]. Abstract speech-to-text adapter.
- `async BaseSTTAdapter.transcribe(self, audio: bytes, config: STTConfig, *, filename: str='audio.webm', content_type: str='application/octet-stream') -> str` — [deeptutor/services/voice/base.py:BaseSTTAdapter.transcribe]. Transcribe ``audio`` bytes to text.
- `build_auth_headers(auth_style: str, api_key: str) -> dict[str, str]` — [deeptutor/services/voice/base.py:build_auth_headers]. Map an ``auth_style`` + key onto request headers.
- `normalize_stt_content_type(content_type: str | None) -> str` — [deeptutor/services/voice/base.py:normalize_stt_content_type]. Strip MIME parameters that STT APIs reject.
- `join_audio_path(base_url: str, suffix: str) -> str` — [deeptutor/services/voice/base.py:join_audio_path]. Append a speech API path to a configured base URL.
- `strip_markdown_for_speech(text: str, *, max_chars: int=0, math_speak: bool=True) -> str` — [deeptutor/services/voice/base.py:strip_markdown_for_speech]. Reduce Markdown to plain prose suitable for TTS.
- `resolve_tts_request_timeout(value: object) -> int` — [deeptutor/services/voice/config.py:resolve_tts_request_timeout]. An unset catalog field keeps the historical default; invalid edits fail loudly.
- `TTSConfig` — [deeptutor/services/voice/config.py:TTSConfig]. Resolved text-to-speech configuration for one synthesis call.
- `STTConfig` — [deeptutor/services/voice/config.py:STTConfig]. Resolved speech-to-text configuration for one transcription call.
- `VoiceDiscoveryError` (ValueError) — [deeptutor/services/voice/discovery.py:VoiceDiscoveryError]. A public, credential-free failure message.
- `selected_catalog(catalog: dict, service: str, profile_id: str, model_id: str | None) -> dict` — [deeptutor/services/voice/discovery.py:selected_catalog].
- `discovery_url(base: str, provider: str) -> str` — [deeptutor/services/voice/discovery.py:discovery_url].
- `async discover_voices(catalog: dict, profile_id: str, model_id: str) -> dict` — [deeptutor/services/voice/discovery.py:discover_voices].
- `choices(values: list[str]) -> list[dict]` — [deeptutor/services/voice/options.py:choices].
- `is_qwen_audio_tts(model: str) -> bool` — [deeptutor/services/voice/options.py:is_qwen_audio_tts]. Qwen-Audio TTS uses SpeechSynthesizer, unlike Qwen3's multimodal API.
- `preset(model: str, *, languages=None, formats=None, **kwargs) -> dict` — [deeptutor/services/voice/options.py:preset].
- `voice_options(provider: str, service: str) -> dict` — [deeptutor/services/voice/options.py:voice_options].
- `voice_model_options(provider: str, service: str, model: str) -> dict` — [deeptutor/services/voice/options.py:voice_model_options].
- `preview_failure_message(error: VoiceProviderError) -> str` — [deeptutor/services/voice/preview.py:preview_failure_message]. Give an actionable diagnosis without echoing upstream text or secrets.
- `async synthesize_preview(catalog: dict, profile_id: str, model_id: str, text: str)` — [deeptutor/services/voice/preview.py:synthesize_preview].
- `verbalize_latex_for_speech(text: str, *, math_speak: bool=True, prose_transform: Callable[[str], str] | None=None) -> str` — [deeptutor/services/voice/speech_text.py:verbalize_latex_for_speech]. Replace math islands with speakable prose, or just unwrap delimiters.
- `get_tts_adapter(name: str) -> BaseTTSAdapter` — [deeptutor/services/voice/adapters/__init__.py:get_tts_adapter].
- `get_stt_adapter(name: str) -> BaseSTTAdapter` — [deeptutor/services/voice/adapters/__init__.py:get_stt_adapter].
- `DashScopeTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/dashscope.py:DashScopeTTSAdapter]. Generate speech with Qwen TTS and download the returned audio URL.
- `async DashScopeTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/dashscope.py:DashScopeTTSAdapter.synthesize].
- `DashScopeSTTAdapter` (BaseSTTAdapter) — [deeptutor/services/voice/adapters/dashscope.py:DashScopeSTTAdapter]. Transcribe local audio over DashScope's native recognition WebSocket.
- `async DashScopeSTTAdapter.transcribe(self, audio: bytes, config: STTConfig, *, filename: str='audio.webm', content_type: str='application/octet-stream') -> str` — [deeptutor/services/voice/adapters/dashscope.py:DashScopeSTTAdapter.transcribe].
- `GeminiTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/gemini.py:GeminiTTSAdapter]. Synthesize Google prebuilt voices through native ``generateContent``.
- `async GeminiTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/gemini.py:GeminiTTSAdapter.synthesize]. Return WAV-wrapped (or raw) PCM16 24 kHz audio from the audio modality.
- `GeminiSTTAdapter` (BaseSTTAdapter) — [deeptutor/services/voice/adapters/gemini.py:GeminiSTTAdapter]. Transcribe a completed clip with native Gemini transcription.
- `async GeminiSTTAdapter.transcribe(self, audio: bytes, config: STTConfig, *, filename: str='audio.webm', content_type: str='application/octet-stream') -> str` — [deeptutor/services/voice/adapters/gemini.py:GeminiSTTAdapter.transcribe].
- `MiMoTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/mimo.py:MiMoTTSAdapter]. Synthesize MiMo preset voices using non-streaming chat audio output.
- `async MiMoTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/mimo.py:MiMoTTSAdapter.synthesize]. Return decoded WAV or 24 kHz mono PCM16 audio.
- `MiniMaxTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/minimax.py:MiniMaxTTSAdapter]. Synthesize audio through the MiniMax text-to-audio HTTP API.
- `async MiniMaxTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/minimax.py:MiniMaxTTSAdapter.synthesize]. Return decoded audio only after successful, complete synthesis.
- `OpenAICompatTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/openai_compat.py:OpenAICompatTTSAdapter]. POST ``{base}/audio/speech`` with a JSON body, returning raw audio bytes.
- `async OpenAICompatTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/openai_compat.py:OpenAICompatTTSAdapter.synthesize].
- `OpenRouterTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/openai_compat.py:OpenRouterTTSAdapter]. OpenRouter TTS with fallback for streaming chat-audio models.
- `OpenRouterTTSAdapter.__init__(self) -> None` — [deeptutor/services/voice/adapters/openai_compat.py:OpenRouterTTSAdapter.__init__].
- `async OpenRouterTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/openai_compat.py:OpenRouterTTSAdapter.synthesize].
- `OpenAICompatSTTAdapter` (BaseSTTAdapter) — [deeptutor/services/voice/adapters/openai_compat.py:OpenAICompatSTTAdapter]. POST ``{base}/audio/transcriptions``.
- `async OpenAICompatSTTAdapter.transcribe(self, audio: bytes, config: STTConfig, *, filename: str='audio.webm', content_type: str='application/octet-stream') -> str` — [deeptutor/services/voice/adapters/openai_compat.py:OpenAICompatSTTAdapter.transcribe].
- `VolcengineTTSAdapter` (BaseTTSAdapter) — [deeptutor/services/voice/adapters/volcengine.py:VolcengineTTSAdapter].
- `async VolcengineTTSAdapter.synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]` — [deeptutor/services/voice/adapters/volcengine.py:VolcengineTTSAdapter.synthesize].
- `VolcengineSTTAdapter` (BaseSTTAdapter) — [deeptutor/services/voice/adapters/volcengine.py:VolcengineSTTAdapter].
- `async VolcengineSTTAdapter.transcribe(self, audio: bytes, config: STTConfig, *, filename='audio.webm', content_type='application/octet-stream') -> str` — [deeptutor/services/voice/adapters/volcengine.py:VolcengineSTTAdapter.transcribe].


### Data shapes

- [deeptutor/services/voice/base.py:TranscriptCue]: `start_seconds: float`; `end_seconds: float`; `text: str`; `timed: bool = True`.
- [deeptutor/services/voice/config.py:TTSConfig]: `model: str`; `provider_name: str = 'openai'`; `adapter: str = 'openai_compat'`; `auth_style: str = AUTH_BEARER`; `api_key: str = ''`; `app_id: str = ''`; `resource_id: str = ''`; `base_url: str = ''`; `api_version: str | None = None`; `extra_headers: dict[str, str] = field(default_factory=dict)`; `voice: str = ''`; `response_format: str = 'mp3'`; `speed: float | None = None`; `language: str | None = None`; `sample_rate: int = 24000`; `instructions: str = ''`; `max_input_chars: int = DEFAULT_MAX_INPUT_CHARS`; `request_timeout: int = DEFAULT_TTS_REQUEST_TIMEOUT`.
- [deeptutor/services/voice/config.py:STTConfig]: `model: str`; `provider_name: str = 'openai'`; `adapter: str = 'openai_compat'`; `request_style: str = STT_MULTIPART`; `auth_style: str = AUTH_BEARER`; `api_key: str = ''`; `app_id: str = ''`; `resource_id: str = ''`; `base_url: str = ''`; `api_version: str | None = None`; `extra_headers: dict[str, str] = field(default_factory=dict)`; `language: str | None = None`; `request_timeout: int = 120`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.config.provider_runtime`, `deeptutor.services.settings.interface_settings`.
- Observed consumers (static absolute imports): `deeptutor/reading/ingestion.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/voice.py`, `deeptutor/capabilities/audio_overview/pipeline.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/settings/service_preview.py`.

## Invariants

- Unsupported adapters fail at the registry [deeptutor/services/voice/adapters/__init__.py:get_tts_adapter], [deeptutor/services/voice/adapters/__init__.py:get_stt_adapter].
- Text and cue transcription retain distinct return shapes; speech normalization is a projection [deeptutor/services/voice/speech_text.py:verbalize_latex_for_speech].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not prepared` | `VoiceProviderError` — Nothing to speak after cleaning the text. | [deeptutor/services/voice/__init__.py:synthesize_speech] |
| `except OSError` | `VoiceProviderError` | [deeptutor/services/voice/audio.py:normalize_wav] |
| `except (TimeoutError, asyncio.CancelledError); if isinstance(exc, TimeoutError)` | `VoiceProviderError` — Audio conversion timed out. | [deeptutor/services/voice/audio.py:normalize_wav] |
| `except (TimeoutError, httpx.TimeoutException)` | `VoiceProviderTimeout` | [deeptutor/services/voice/base.py:synthesize_with_timeout] |
| `except VoiceProviderError; if isinstance(exc.__cause__, (TimeoutError, httpx.TimeoutException))` | `VoiceProviderTimeout` | [deeptutor/services/voice/base.py:synthesize_with_timeout] |
| `if not TTS_REQUEST_TIMEOUT_MIN <= timeout <= TTS_REQUEST_TIMEOUT_MAX` | `ValueError` | [deeptutor/services/voice/config.py:resolve_tts_request_timeout] |
| `if profile is None or (service != 'search' and (not any((m.get('id') == model_id for m in profile.get('models', [])))))` | `ValueError` — The selected service configuration no longer exists. | [deeptutor/services/voice/discovery.py:selected_catalog] |
| `if parsed.scheme not in {'https', 'http'} or not parsed.hostname or parsed.username or parsed.password` | `VoiceDiscoveryError` — Check the provider URL before fetching voices. | [deeptutor/services/voice/discovery.py:discovery_url] |
| `if not text or len(text) > 500` | `ValueError` — Enter between 1 and 500 characters of preview text. | [deeptutor/services/voice/preview.py:synthesize_preview] |
| `if profile is None or not any((m.get('id') == model_id for m in profile.get('models', [])))` | `ValueError` — The selected speech model no longer exists. | [deeptutor/services/voice/preview.py:synthesize_preview] |
| `if adapter is None` | `VoiceProviderError` | [deeptutor/services/voice/adapters/__init__.py:get_tts_adapter] |
| `if adapter is None` | `VoiceProviderError` | [deeptutor/services/voice/adapters/__init__.py:get_stt_adapter] |
| `if data.get('code') not in (None, '', 0, '0') or data.get('success') is False` | `VoiceProviderError` | [deeptutor/services/voice/adapters/dashscope.py:_dashscope_error] |
| `if parsed.scheme not in {'http', 'https'} or not parsed.hostname` | `ValueError` — Speech synthesis requires an HTTP or HTTPS provider URL. | [deeptutor/services/voice/adapters/dashscope.py:_tts_url] |
| `if not stripped` | `VoiceProviderError` — Enter a Gemini TTS model such as gemini-2.5-flash-preview-tts. | [deeptutor/services/voice/adapters/gemini.py:_model_id] |
| `if not voice` | `VoiceProviderError` — Choose a Google prebuilt voice name such as Kore or Puck for Gemini TTS. | [deeptutor/services/voice/adapters/gemini.py:GeminiTTSAdapter.synthesize] |
| `if config.model != 'mimo-v2.5-tts'` | `VoiceProviderError` — The MiMo preset speech adapter requires mimo-v2.5-tts. | [deeptutor/services/voice/adapters/mimo.py:MiMoTTSAdapter.synthesize] |
| `if audio_format not in {'wav', 'pcm16'}` | `VoiceProviderError` — MiMo TTS supports WAV or PCM16 in this adapter. | [deeptutor/services/voice/adapters/mimo.py:MiMoTTSAdapter.synthesize] |

## Side Effects

Sends audio/text to configured providers, receives/materializes audio and may use temporary/conversion resources in adapters. Adapter caches are process state; downstream API/UI owns playback.

## Verification

- Native Gemini regression coverage in `tests/services/test_gemini_voice.py` includes linked catalog-to-facade dispatch, actual auth/MIME/language/VERBATIM request shape, split transcription parts, explicit silence, HTTP/timeout failures and incomplete/malformed result rejection. These checks mock transport and do not establish live microphone quality.

- I4 fixtures in `tests/services/test_narration_preparation.py` verify exact final-clause input, one config resolution, no lossy normalization, unsupported essential reasoning in code/table/math, invalid budgets, script revision mismatch and unusable audio. Provider adapters have no new live or audible end-clause qualification; fake adapter input assertions do not establish acoustic delivery.

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/voice`; use the repository test index to select integration coverage. No application tests were run.

## 2026-11-13 companion C4: complete prepared speech

`synthesize_speech` adds keyword-only `allow_truncation: bool = True`.
The omitted default preserves native Markdown clipping and the historical
unclipped `strip_markdown=False` path. With `allow_truncation=False`, the facade
resolves the supplied catalog once, chooses Math Speak once and prepares once
with `max_chars=0` (or strips raw text when Markdown cleaning is disabled).
Empty prepared text keeps the native `VoiceProviderError`. A complete prepared
string above a positive resolved `max_input_chars` raises the local
`SpeechInputLimitError(ValueError)` with `voice_input_too_long`, before adapter
acquisition or dispatch. Exact boundaries and nonpositive uncapped limits
dispatch the complete projection once. This performs no splitting, retry,
fallback, catalog mutation or provider observation. The known server cap is
distinct from the companion client's 4,096 raw-character ceiling.

## N4 import-safety correction — 2026-11-16

The native N4 evaluation exposed a Windows subprocess during a lazy pure-configuration import: `provider_runtime.py` imports `voice.config`, while the voice package eagerly imported its concrete adapter registry, loading DashScope/aiohttp; aiohttp's platform-name check could invoke CPython's Windows version-command fallback. The process oracle retained this failure and its bounded call-site evidence; it was not filtered, pre-warmed away or exempted.

The facade's `get_tts_adapter(name)` and `get_stt_adapter(name)` now forward lazily to the unchanged registry only when actual speech selection requests an adapter. Public `__all__`, config/base/facade methods, argument/error behavior, registry singleton objects and facade monkeypatch points are preserved. Speech preparation/input-cap validation still precedes adapter acquisition. Explicit speech execution/preview can load its normal adapters; no process-free claim is made for those unrelated paths.

`tests/responsibility/test_effects_import_boundary.py` starts a fresh minimal-environment interpreter and rejects voice adapter/aiohttp imports plus process/socket actions while importing normalized provider configuration. Its deterministic RED reproduces the actual eager dependency and its GREEN proves the import separation. Existing voice/config/API regressions pass185 cases; complete final native/browser qualification remains separately recorded in [N4 results](../../egm/persistent-personal-agent/implementation/slice_04_results.md). No provider configuration, selection, call, dependency or credential is added by this correction.
