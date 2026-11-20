# Interactive voice prototype implementation plan

**Latest owner steering:** [local availability amendment](interactive_20261102_local_availability.md)
supersedes this plan's candidate-only public visibility hold. Finish the shared
Home integration, explicit listening, source-preserving text recovery and final
verification. Physical S-VOICE and historical I8 qualification remain unpassed.

> For agentic workers: execute inline against the existing checkout. Preserve all
> prior uncommitted work. Follow test-driven development and fresh scoped review.

**Goal:** Build the isolated hands-free candidate and its source-bound input
boundary, while preserving the public S-VOICE release hold.

**Architecture:** The existing explanation coordinator and player remain the only
teaching authority. A capture intent records source and scope at onset; final
recognized text is separate from the immutable I2 request. A browser capture
port feeds finite PCM to the configured completed-clip STT endpoint.

**Tech stack:** Existing TypeScript/React, Web Audio/AudioWorklet, Vitest and I2.

**Spec:** `conversational_explainer_implementation_design_v1.md`, section 8;
`interactive_20261102_gap_analysis.md` defines this pass's isolated boundary.

## Global constraints

- 200 ms pre-roll; 700 ms silence endpoint; 15-second utterance bound.
- One coordinator, one player, one Little Aven history and existing I2 ledger.
- No microphone acquisition on mount, restore, reconnect or policy refresh.
- Fresh policy before capture; 2 s poll and 2 s deadline; no automatic resume.
- Local visibility/default-on use follows the latest owner amendment; availability
  does not establish physical S-VOICE qualification.
- Run frontend tests serially; preserve provider settings/history and secrets.

## Tasks

- [x] **1. Onset and recognized-input ownership.** Create
  `web/features/chat/model/interactive-voice.ts` and
  `web/tests/interactive-voice-intent.spec.ts`. Extend `explanation.ts` with
  `VOICE_ONSET` to synchronously stop teaching and preserve run permission.
  Write and run failing cases for source/scope freezing, onset before STT,
  newer input/control priority and recoverable superseded transcripts. The
  capture intent is never an I2 submission and contains no placeholder text.
- [x] **2. Bounded PCM candidate.** Create `web/lib/interactive-voice-capture.ts`,
  its pure detector helper and `web/public/voice/interactive-capture-worklet.js`.
  Feed real PCM through the same candidate used by the browser port; test exact
  pre-roll, endpoint, duration, silence/noise, cancellation and device teardown.
  The browser port exposes `stop()` and emits complete WAV clips; it owns no
  teaching, transcript history, provider choice or admission.
- [x] **3. Lifecycle hook.** Create `web/hooks/useInteractiveVoiceInput.ts` and
  `web/tests/interactive-voice.spec.tsx`. Require explicit `start()` and injected
  capture/admission ports; bind each permission/STT result to its captured
  source. Test late permission, slow/failed STT, supersession, disconnect,
  unmount, controls and repeated onset. Keep recognized text editable/recoverable;
  no raw microphone persistence. The owner amendment mounts it through Home's
  explicit listening controls.
- [x] **4. Policy and retention integration.** Extend
  `web/lib/explanation-policy.ts` to monitor registered microphone authority
  independently of playback. Extend the existing Little Aven adapter with a
  source-bound capture-to-I2 seam, using actual frozen requests and unchanged
  settlement/answer/narration/return ports in deterministic tests. Verify Quiet
  and ordinary dictation compatibility, explicit activation and silent restore.
- [x] **5. Review, contracts and evidence.** Update matching web contracts;
  run serial targeted tests, type/lint/architecture/contracts/locales/build/route
  checks as applicable. Obtain an isolated scoped Goldfish code review, preserve
  raw output and resolve verified defects. Record actual results and remaining
  production-mode/provider/physical acceptance prerequisites in a dated report.

## Verification commands

From `web/`, use `node node_modules/vitest/vitest.mjs run --maxWorkers=1` with
the new Interactive suites plus explanation bridge, policy, Little Aven, Quiet
pipeline, recorder exclusion and ordinary recorder suites. Run `npm run
typecheck`, `npm run architecture:check`, `npm run contracts:check`, affected
ESLint, `npm run i18n:check`, and build/route budgets when runtime code is stable.
Do not change existing timeouts or thresholds to obtain a pass. Store live
criteria as unverified, never extrapolate them from simulated tests.

## Candidate contracts and review resolutions

This section resolves the five initial scoped review findings preserved in
`goldfish_raw/interactive-20261102-scope.md`. These are experimental choices
within the approved section 8 spike, not a qualified production mechanism.

1. **PCM candidate:** average input channels to mono, transfer Float32 PCM in
   rounded 20 ms frames at the actual AudioContext sample rate. The main-thread
   detector measures RMS; three consecutive frames at RMS >= 0.015 establish
   onset (60 ms), and 35 below-threshold frames end the utterance (700 ms).
   Keep 13 history frames so a primed ring includes 200 ms before those three
   onset frames. Short startup has only the samples actually captured; no zeros
   are invented as pre-roll. At least 120 ms of above-threshold frames is needed
   for an STT clip. Fifteen seconds counts from the first onset frame and includes
   pauses, excludes pre-roll, and blocks re-triggering until 700 ms silence.
   WAV is complete mono little-endian PCM16 at the original rate. This energy
   candidate does not establish speech classification or TTS echo rejection.
2. **Ownership:** a unique arm object owns policy/permission/resources; a separate
   immutable capture stores random ID, teaching epoch, experience/root/scope,
   exact target, source selection, language and a JSON request-template snapshot.
   VOICE_ONSET checks the old epoch and target revision, increments intent, emits
   synchronous stop/abort, preserves run authorization and creates no request.
   Recognized stale text goes only into the hook's recoverable list, not I2.
   Pause/Stop/Exit, mode/root/scope changes, policy failure, background, offline,
   device loss and unmount disarm. Reconnect/restore/healthy refresh never arm.
   A final question gets a new submission UUID through I2. The local receipt
   contains that UUID and an exact request-owner predicate; it is not admission.
   Definite routing refusal keeps editable text. Unknown handoff locks resending
   and preserves text for the existing thread recovery boundary.
3. **Home routing:** `captureVoiceSource()` reads the exact settled renderer map;
   an exploration reads the existing selected source. The router calls the
   existing strict prepare port, hydrates a resolved existing thread, checks the
   onset guard after every await, and calls `retainCaptured`. That adapter checks
   scope/experience/epoch/source, records any observed child work for retirement,
   builds the final original-source DTO and retains it in the existing ledger.
   Reveal uses the new retained-request authority, not the superseded onset
   epoch. Failed/unsupported lookup sends nothing. No automatic cap expansion is
   started before the learner's spoken question.
4. **Policy:** each capture registration has a unique token independent of
   teaching epochs. An in-flight denial/failure revokes only captured tokens
   still registered, even after a new onset; a replacement is unaffected.
   Capture heartbeats cannot be postponed by cancelled foreground STT checks.
   Unchanged registrations have one background check; new registrations get a
   bounded check. Released obsolete registrations abort their empty background
   owner. The existing 2 s poll / 2 s deadline and explicit recovery remain.
5. **Mode and release:** canonical schemas recognize Interactive distinctly;
   trusted mode resolution, concise prompts, narration policy, request snapshots,
   shared foundation/checkpoints/Continue and Little Aven retain the actual mode.
   `interactive_mechanism_qualified()` remains a non-configurable false gate.
   Raw flags cannot enable the API. Public client discovery and mode selection
   stay unavailable. Hook/controls are mounted only in isolated test/preview
   hosts. No production F21 completion or S-VOICE pass is claimed.

## Exact create/modify/regenerate inventory

Repository-relative paths; no deletion, commit or runtime-settings write.

| Action | Files | Responsibility |
| --- | --- | --- |
| Create | `web/features/chat/model/interactive-voice.ts` | Capture/template and final local-retention identities |
| Create | `web/features/chat/controllers/InteractiveQuestionRouting.ts` | Guarded strict preparation/hydration/retention/reveal |
| Create | `web/lib/interactive-voice-detector.ts`, `web/lib/interactive-voice-capture.ts`, `web/public/voice/interactive-capture-worklet.js` | Candidate PCM, WAV and browser resource lifecycle |
| Create | `web/hooks/useInteractiveVoiceInput.ts`, `web/features/chat/components/InteractiveVoiceControls.tsx` | Explicit arm, STT, editable recovery, accessible controls |
| Modify | `web/features/chat/model/explanation.ts`, `web/lib/explanation-policy.ts` | Onset fencing and independent capture policy |
| Modify | `web/hooks/useQuietFoundation.ts`, `web/features/chat/controllers/LittleAvenExplanation.ts`, `web/features/chat/components/LittleAvenExplanationBridge.tsx` | Shared mode/source and I2 ports |
| Modify | `web/features/chat/components/ChatWorkspace.tsx`, `web/features/chat/components/QuietLessonPlayer.tsx`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/model/start-turn.ts` | Preserve actual mode in continuation, labels and snapshots |
| Modify | `deeptutor/core/turn_request.py`, `deeptutor/services/session/learning_mode.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/capabilities/lesson/loop.py`, `deeptutor/services/session/_turn_runtime_shared.py` | Gated canonical mode, root authority and shared prompts |
| Modify | `web/locales/en/app.json`, `web/locales/zh/app.json`, `web/locales/de/app.json`, `web/locales/pl/app.json`, `web/locales/fr/app.json`, `web/locales/uk/app.json` | Control/error/recovery translations |
| Regenerate | `web/contracts/schema/openapi.json`, `web/contracts/schema/turn-protocol.json`, `web/contracts/generated/api.ts`, `web/contracts/generated/turn-protocol.ts` | Canonical exporter, then existing generator |
| Create tests | `web/tests/interactive-voice-intent.spec.ts`, `interactive-voice-capture.spec.ts`, `interactive-browser-capture.spec.ts`, `interactive-voice.spec.tsx`, `interactive-question-routing.spec.ts`, `interactive-voice-controls.spec.tsx` under `web/tests/`; `tests/api/test_interactive_request_contract.py` | Respective intent, PCM, resource, hook, routing, UI and schema regressions |
| Modify tests | `web/tests/explainer-policy.spec.ts`, `web/tests/explainer-little-aven.spec.tsx`, `web/tests/explainer-quiet-foundation.spec.tsx`, `web/tests/explainer-quiet-pipeline.spec.tsx`, `web/tests/quiet-lesson-player.spec.tsx`, `tests/services/session/test_learning_mode.py` | Race, compatibility, distinct mode and integrated synthetic journey |
| Modify contracts | `spec/backend/api-contracts.md`, `api-sessions.md`, `api-unified_ws.md`, `capabilities-lesson.md`, `services/session-turns.md`; `spec/web/contracts.md`, `features-chat.md`, `components-chat-home.md`, `context.md`, `hooks.md`, `lib-chat-session.md`, `tests.md` | Same-change contract updates for each modified owner |
| Create evidence | `spec/egm/interactive_20261102_gap_analysis.md`, this plan, dated implementation/release/review reports and raw reviews | Actual outcomes, no rewritten historical I7/I8 passes |

Stable verification checkpoints: intent/policy suites after Task 1; PCM/browser
suites after Task 2; hook/controls suites after Task 3; real client/ledger/player
synthetic journey plus mode/schema tests after Task 4. Task 5 requires all these,
Quiet/ordinary recorder and autoplay compatibility, typecheck, affected lint,
architecture, schema drift, i18n, production build and unchanged route budgets.
If a build cannot complete under available memory, record the actual failure;
do not call it optional or lower a budget. Physical/provider checks remain
explicitly deferred by the owner and are never replaced with synthetic results.
