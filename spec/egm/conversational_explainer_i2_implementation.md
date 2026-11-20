# Conversational Explainer — I2 implementation and validation

Date: 2026-10-31. Branch: `explainer`. No commit, merge, push or rollout performed.

**Decision:** I2 is implemented and verified after the bounded S-ADMIT proof,
under the owner's explicit chat approval. Both independent review passes are
clear and all listed final checks passed. The audio experience remains disabled.

Sources: [approved design](conversational_explainer_implementation_design_v1.md),
[implementation plan](conversational_explainer_i2_plan.md), and
[S-ADMIT proof/state/test matrix](conversational_explainer_i2_admission_proof.md).
The attachment's proof criteria were adopted; its design-only limit was superseded
by the owner's explicit instruction to prove and then implement I2.

## Resulting behavior

- A scoped retirement transaction fences an obsolete submission before replacement.
  Unknown first starts reserve one empty session/FK atomically. An absent turn ID
  does not claim that a pre-begin lease is free. Settlement requires terminal
  admitted state plus absence of its known-turn lease, including natural completion.
- Guarded admission commits the computed preference/anchor/dependency patch with
  the turn reservation. Replay or rejected admission applies no patch. Deferred
  local dependency writes are protected by the session writer transaction even
  during coordinator lease loss; fresh ownership is checked before execution.
- Client retention captures the whole immutable outgoing DTO before clearing
  input. One latest slot runs; superseded questions remain recoverable. Uncertain
  retries preserve ID and exact payload; intentional recovery uses a new ID.
  Explicit terminal failure proof can authorize a later attempt without claiming
  exactly-once generation or billing.
- Scope/intent/generation/session/turn checks fence settlement, reconnect, outbox,
  replay, receipts and historical reduction. Old events may update their own
  assistant record but cannot stop or mutate a newer runner or its busy state.
- Boolean/async acceptance and draft/resource versions preserve refused input and
  edits made during preparation. First-answer images remain captured until positive
  persistence evidence. Card text stays same-turn with stable uncertain command
  identity; attached card media is visibly refused with the draft intact.
- Durable recovery reports independent local/session fidelity. Full live input is
  retained when persistent quota degrades; stripped recovery requires review.

The I1 workspace host remains **default-disabled and portless**. No Quiet or
Interactive controls, live explanation ports, narration/TTS/microphone behavior,
checkpoint CAS or full return policy is enabled. The new backend capability only
advertises the implemented atomic store operations; unsupported stores fail closed.

## Source changes

| Area | Created or modified files |
| --- | --- |
| Canonical contracts | `deeptutor/core/turn_request.py`, `deeptutor/app/contracts.py`, `deeptutor/api/contracts/turn_protocol.py` |
| Backend admission/storage | `deeptutor/app/service.py`, `deeptutor/services/session/protocol.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/session/turns/request_preparer.py` |
| HTTP/WS | `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/unified_ws.py` |
| Client retention (new) | `web/features/chat/model/retained-input.ts`, `web/features/chat/transport/SubmissionSettlementClient.ts` |
| Persistence/transport/controller | `web/lib/failed-submissions.ts`, `web/features/chat/transport/TurnRuntimeClient.ts`, `web/features/chat/transport/UnifiedTurnClient.ts`, `web/context/QuizFollowupContext.tsx` |
| Acceptance propagation | `web/components/quiz/FollowupChatComposer.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/ComposerInput.tsx` |
| Visible refusal | One translation key each in `web/locales/{en,zh,de,pl}/app.json` |
| Regenerated | `web/contracts/schema/{openapi,turn-protocol}.json`, `web/contracts/generated/{api,turn-protocol}.ts` |

New tests: `tests/services/session/test_explainer_retirement.py`,
`tests/app/test_explainer_admission.py`, `tests/api/test_explainer_sessions.py`,
`web/tests/retained-input.test.ts`, `web/tests/submission-settlement-client.test.ts`,
`web/tests/explainer-followup-admission.spec.tsx`, `web/tests/explainer-input.spec.tsx`,
and `web/tests/explainer-followup-input.spec.tsx`. Existing WS protocol and
runtime-client suites were extended; existing compatibility tests were executed.

Matching contracts updated: backend `api-contracts`, `api-sessions`,
`services/session-stores`, `services/session-turns`; web `features-chat`, `context`,
`contracts`, `components-chat-home`, `components-quiz`, `lib-chat-session`, `tests`.
New EGM artifacts are the three linked I2 files. Earlier I1 changes and historical
Goldfish artifacts are preserved; `ChatWorkspace` has no additional I2 wiring.

## Review findings resolved

Independent backend review reproduced expiry during a native task-link write:
old A was settled, C completed, and releasing A overwrote C's links. A session DB
writer gate over **both** TaskBoard and Reading callbacks, followed by a fresh
ownership check, now orders those writes before replacement admission. The exact
failure and the callback-completion expiry edge received red-to-green tests.

Independent client review drove contradictory binding checks, one-shot binding
after an authorized retry loses its second receipt, revalidation of recovered
retirement evidence, termination of unexpected `unadmitted` start outcomes,
scope-fenced notebook retries, optimistic-row reuse and visible card-media refusal.
Root integration also verified delayed-connect/outbox/probe scope changes and
ordinary clients' legacy busy error code. Both final review rereads reported no
remaining critical or important findings, conditional on the final check gate.

## Executed verification

| Check | Actual result |
| --- | --- |
| Backend S-ADMIT/store + selected existing compatibility | **63 passed**, 2 existing warnings; 18 application proof cases, 21 store cases and 24 compatibility cases |
| API/request/WS/export tests, isolated runtime home | **29 passed** |
| Backend AST dependency checker | **Architecture boundaries: OK** |
| Full Node suite | **1,433 passed**; includes final retention, retry, scope and runtime regressions |
| Full frontend typecheck | Passed; required event timestamp corrected in a new test fixture before final pass |
| Generated contract check | Passed; canonical exports regenerated in an isolated child runtime home |
| Frontend dependency checker | Passed: 925 modules / 2,923 dependencies, no violations |
| Repository-wide lint | Passed: 0 errors / 51 existing warnings |
| Localization parity/audit | Passed; en/zh/de/pl 4,056/4,056 used keys, existing fallback/advisory notices |
| Final single-worker UI regression run | **13 files / 150 passed**, including new input/admission cases and existing Home, lesson, follow-up, recovery and read-aloud checks |
| Documentation/scope checks | 3 I2 artifacts / 13 local links verified; no unfinished checkboxes; whitespace check passed; approved design hash unchanged |

Commands (repository root unless noted):

```text
python -m pytest tests/app/test_explainer_admission.py tests/services/session/test_explainer_retirement.py tests/services/session/test_turn_admission_lease.py tests/app/test_turn_application_service.py tests/app/test_lost_ack_resend_reuses_session.py tests/app/test_multiworker_turn_application.py -q
python -m pytest tests/api/test_explainer_sessions.py tests/api/test_unified_ws_protocol.py tests/api/test_frontend_contract_export.py -q
python scripts/check_architecture.py
python scripts/export_frontend_contracts.py
node web/scripts/generate-contracts.mjs
cd web
npm run typecheck
npm run contracts:check
npm run architecture:check
npm run lint
npm run i18n:check
npm run test:node
node ./node_modules/vitest/vitest.mjs run --maxWorkers=1 tests/explanation-bridge.spec.tsx tests/explainer-followup-admission.spec.tsx tests/explainer-input.spec.tsx tests/explainer-followup-input.spec.tsx tests/composer-keyboard-admission.spec.tsx tests/quiz-followup-writeback.spec.tsx tests/chat/ChatWorkspace.smoke.spec.tsx tests/lesson-start.spec.tsx tests/lesson-continue.spec.tsx tests/selection-learning-layer.spec.tsx tests/chat-read-aloud-playback.spec.tsx tests/chat-failed-submission-recovery.spec.tsx tests/failed-submission-account-isolation.spec.ts
```

The local `.venv/Scripts/python.exe` ran the Python commands. API/export checks
used `DEEPTUTOR_HOME` inside a verified temporary directory; the exporter ran in
a child process so Windows closed temporary log handles before cleanup. No live
provider was called, and no runtime user settings, conversation data or keys were
manually inspected. The first full Node sweep
found the injected API adapter's private `fetch` call name in the raw-fetch rule;
it was renamed `request`, preserving the shared `apiFetch` boundary, and the full
1,433-case rerun passed. No architecture rule was weakened.

## Limits and next slice

- A bounded local dependency callback holds a session writer transaction. If local
  storage hangs, replacement can wait; unconditional liveness and cross-store
  rollback are not promised.
- Empty reservations cannot be garbage-collected while their tombstones are
  needed. No automatic cleanup guarantee was added.
- Full live capture is not durable recovery after browser loss when quota allowed
  only stripped or no persistence. Such recovery stays paused for review.
- No production build, full rendered UI sweep, live model/provider run or
  physical voice/audio E2E gate is claimed. New audio modes remain off.

The next approved-design task is **I3: coarse progress, checkpoint CAS and return**.
I4–I8 narration, experience integration, voice feasibility and rollout remain gated.
