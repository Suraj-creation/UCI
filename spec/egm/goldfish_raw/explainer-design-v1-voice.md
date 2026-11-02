Conditionally ready for a bounded narration design. Interactive remains release-blocked pending live evidence. The principal unresolved issue is generation of the richer script within an admitted, cancellable, accounted operation that does not append another canonical chat answer.

Existing behavior is established by static inspection only. The voice facade cleans and bounds speech input; cleaning can silently retain a prefix. The source default is 4,096 characters, while deployed settings were not inspected. [Voice facade](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/__init__.py:55), [truncation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py:253), [default](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/config.py:23). The reply player already provides ownership, aborts and generation guards, but exposes no pause/resume or narration-coverage receipt. [Player](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1389).

**Proposed contract**

Choose one bounded whole narration per concept or rendered answer, rather than per batch. Initially cap prepared text at `min(3000, positive configured max_input_chars)`. This is a proposed product budget. Prepare without truncation, then reject over-budget or empty output before synthesis. One bounded rewrite may shorten an over-budget script; another failure retains text and offers recovery. Segmentation adds ordering, partial-failure and coverage machinery that this initial boundary does not require. Reconsider it only if evaluated teaching cannot fit.

Add an opt-in strict preparation contract to the existing TTS endpoint; preserve its ordinary request behavior. Return audio with a versioned receipt binding:

- Exact target/content revision, narration revision and raw-script digest.
- Preparation-policy version, complete prepared-text digest/count and effective budget.
- `coverage="whole"`, `truncated=false`, audio digest and media type.

Resolve preparation settings once per request and synthesize that exact prepared text. A receipt proves what was submitted for synthesis; it does not prove faithful pronunciation or provider delivery of every word. Supported-provider evaluation must include an audible end-of-script check. The current endpoint returns only audio bytes. [Router](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py:40).

The richer script requires a concrete generation extension. Final canonical text is assembled and repaired before server unit metadata is computed. [Executor](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/executor.py:1154). All normal insertion branches still append an assistant message, and cancellation can persist partial assistant output; `persist_user_message=false` alone cannot produce hidden narration. [Insertion](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/executor.py:1204), [cancellation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/executor.py:1374).

Propose an application-managed derived-narration operation: validate access and exact stored target revision; admit it through existing turn ownership; bypass canonical message/history writes explicitly on success, failure and cancellation; generate only from permitted target/source context, without tools or global memory; persist an immutable script sidecar. Reuse the admitted resolved model configuration and configured-completion factory. The existing audio-overview generator demonstrates that call pattern. [Model selection](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/executor.py:554), [precedent](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/audio_overview/pipeline.py:363).

This needs a typed completion-result extension: the current factory returns text and discards non-error finish reasons. Also establish an explicit `TurnUsage/current_usage` lifetime for this operation; the ordinary orchestrator resets its collector during finalization. Reject incomplete or token-limited scripts and account for retries/cancellation without claiming provider billing stopped. [Factory](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/llm/factory.py:398), [usage lifetime](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/orchestrator.py:135). A one-engineer-day integration spike should prove this branch before initial audio implementation is declared unconditionally ready.

Extract the existing player ownership mechanism into one shared arbiter. Every preparation response, play promise, error, `ended` callback and progression effect must match the current intent, target revision, narration revision and playback attempt. Supersession stops audio immediately, aborts pending browser requests and invalidates callbacks; backend cancellation remains separate. Floating promotion preserves the same task and audio instance.

Pause preserves in-memory playback position and suspends automatic sequencing. Stop discards that position and disables automatic teaching until explicit restart. Both override panel-close return. Retry reuses the retained script and target; it must not regenerate canonical answers.

Progress is versioned by batch, concept and narration:

- `not_started`: no playback began.
- `started`: playback began; complete coverage is unconfirmed.
- `completed`: a matching whole receipt plus uninterrupted/resumed playback covering the entire audio, with natural end and no skipped ranges.
- `uncertain`: evidence is missing, stale or invalid.

Preparation, queuing, successful `play()`, recap and text continuation never establish completed narration. After clarification or panel close, an active audio-led experience returns to the first unfinished Home concept. Restart that concept at its beginning when finer evidence is unavailable; retain earlier completion. For uncertainty, recap the last verifiable concept before the supported boundary. Unverifiable source, failed/blocked audio, explicit pause/stop and restoration require an explicit recovery action. Restore mode/context silently. Continue alone obtains another batch.

Mode speech authorization must be separate from ordinary autoplay, whose session override currently wins over the global preference. Suppress ordinary automatic reply speech while the learning coordinator owns teaching; retain manual playback through the arbiter. [Autoplay](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts:154). Quiet Mode never initializes microphone capture.

**Interactive feasibility spike**

Current recording starts on command and posts a completed clip after stop; it has no hands-free onset detection or stale-transcript epoch. [Recorder](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:29). Use existing configured STT/TTS first; select no new provider.

Bound the live spike to two engineer-days. Proposed initial support is foreground Windows desktop Chrome and Edge, HTTPS/localhost, with a wired headset. Record exact versions. Evaluate speakers separately before enabling speaker support; other environments remain unclaimed.

Prototype local voice-activity detection, 200 ms PCM pre-roll, immediate arbiter cutoff, 700 ms silence endpointing and a 15-second utterance bound. Capture must retain initial syllables and produce a decodable clip. Bind permission requests, capture, STT and submission to intent/target epochs; exit or reconnect disarms capture. Route transcripts through the same retained-input/exploration path.

Proposed gates, per supported browser: 100 interruptions spanning generation and playback; onset-to-actual-audible-cutoff p95 ≤250 ms, maximum 400 ms; endpoint-to-transcript p95 ≤2 seconds; endpoint-to-visible-answer p95 ≤10 seconds; completed answer-to-audible richer speech p95 ≤8 seconds. Require ≥95% usable intended transcripts, 100% correct exploration routing, zero stale control, and zero autonomous submissions during ten minutes of TTS-only/silence. Include repeated interruptions, mixed typed/spoken input, delayed STT, echo, denial, disconnect and provider failures. Measure audible cutoff externally, not merely a `pause()` timestamp. Failure retains text access and keeps Interactive disabled. No spike ran here.

**Consequential hazards and falsifiable tests**

1. **Blocker — derived generation:** cancel narration while its LLM call is pending; assert zero canonical message changes, preserved target text, released execution ownership and accounted usage.
2. **Major — false completeness:** expand math beyond the budget, return empty/shortened audio, or seek past material; completion and advancement must remain impossible.
3. **Major — stale authority:** delay TTS body, play resolution/rejection, microphone permission and STT; choose a new target, then release each old callback. None may speak, submit or advance.
4. **Major — return/control regression:** complete A, interrupt B, fail clarification speech, close and reload. Preserve A/B evidence, honor pause/stop, restore silently, and never request another batch.
5. **Interactive Blocker — unsupported interruption claim:** fail any live gate above; leave Interactive gated independently of Quiet.

**Exact proposed paths**

Create:

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/narration.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/preparation.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/speech-playback.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useExplainerPlayback.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useInteractiveVoiceInput.ts`

Modify the existing executor, LLM factory, voice facade/router, chat message player and recorder paths cited above; update `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/backend/services/voice.md` and `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/backend/api-voice.md`. The derived request discriminator/admission schema must be coordinated with the transport design. Keep the reading hook’s browser-speech fallback outside the initial Explainer coverage contract; its boolean return is not completion evidence.

**Actual read receipts**

Full reads completed: dispatch; assigned persona, feature standard and EGM Codex integration; repository `AGENTS.md`, `AGENT.md`, `CODEX.md`, architecture index; concept brief (193 lines), owner amendments (57), supplied mission (289); all assigned voice hooks/services/router/contracts except the intentionally targeted chat list. Also fully read existing chat/reading playback tests, voice-route tests, deterministic turn fixture, lesson extension, chat bindings, usage tracker and result helper.

Targeted reads/searches: chat list 1370–1575 and 2560–2625; voice-service tests 142–164, 772–793, 846–895; lesson journeys 1–141 and 479–541; fixture startup 1–92; generation, executor, LLM factory/metrics and orchestrator excerpts cited above; frontend dependency rules and adapter-bound searches. Branch/HEAD independently read as `explainer` / `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`. No required input remains unread. No writes, tests, application imports, provider calls, secrets, stored conversations, memory or other new reviewer findings were accessed.
