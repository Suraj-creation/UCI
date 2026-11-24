# Companion execution amendment 05 — guarded speech without clipping

Date: 2026-11-13. The C3 independent gate is closed. This source-reviewed C4 correction preserves the approved plan's 4,096-character client limit and its no-automatic-truncation rule.

The existing native speech facade silently clips prepared speech to the selected model's cap. Two supported Groq Orpheus presets use 200 characters. Math Speak can also expand a short input beyond its provider cap. A client input check alone therefore cannot ensure that a permitted reply is submitted in full.

Add a defaulted keyword-only option such as `allow_truncation=True` to the existing facade. Ordinary omitted callers keep their current clipping/normalization behavior. Guarded TTS opts out: resolve its checked config once, select Math Speak once, prepare once without clipping, then refuse an over-limit prepared string before adapter acquisition or dispatch. A narrow application-authored ValueError subtype maps only that condition to the existing HTTP400 body detail `voice_input_too_long`. The client maps it to the planned localized playback-limit explanation. It never clips, splits, retries, changes model/provider or silently lowers every client's ceiling to 200. Markdown-to-speech projection remains native behavior; provider completeness/quality/billing remain unqualified.

Two global modification paths are added for C4:

- `deeptutor/services/voice/__init__.py`
- `tests/services/test_voice.py`

Four completed C1 paths additionally participate in C4, with their current before-bytes captured separately:

- `deeptutor/api/routers/voice.py`
- `tests/api/test_voice_routes.py`
- `spec/backend/services/voice.md`
- `spec/backend/api-voice.md`

Effective inventory becomes 73 paths: 11 creates, 60 modifications and two regenerations. C4 owns 17. The original47/design/plan/approval bytes and all prior receipts stay immutable. This introduces no provider, endpoint, request/success/schema field, database, persistent companion state or canonical authority. The same exact checked catalog must reach the facade; the TTS-only keyword must never leak to STT or unguarded callers.

Pre-edit approval and deterministic cases are retained in `media-input-preflight-report.md` in the execution workspace. Required tests cover prepared boundary, math expansion, raw-no-markdown strict mode, empty output, default clipping compatibility, guarded real-facade HTTP refusal with zero adapter dispatch, one exact successful call, and stale client errors. No live provider or hardware is needed.

Ruling: enforce the known prepared-input cap at the one local point where both text and target config are available. Cost: a local check and refusal for text that old behavior would shorten. It guarantees application-side non-clipping under known native limits, not remote speech quality, completeness, stop or billing settlement. Production/full AVEN/device/provider gates retain their status.

## Chat owner delegation note

A9 independently approves a dated append to the already-global spec/web/features-chat.md, adding C4 task ownership only. The historical direct request/object-URL side-effect scan remains intact; the current note supersedes that playback attribution with delegation to useSpeechPlayback, preserving PlayAudioButton props, native autoplay and C3 suppression/recovery behavior. Parent pinned the completed-C3 document before release and preserved the initial17-path C4 manifest. Global paths remain73; C4owns18. Cost: one owning-contract clarification, no production/API/behavior change. Pre-edit review: playback-owner-doc-review.md in the execution workspace.

