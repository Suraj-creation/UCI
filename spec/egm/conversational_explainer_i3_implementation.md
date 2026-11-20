# Conversational Explainer — I3 implementation and evidence

Date: 2026-10-31. Branch: `explainer`. Scope: owner-authorized I3 only.
No commit, merge, push, deployment or feature enablement performed.

Sources: [approved design](conversational_explainer_implementation_design_v1.md),
[I3 plan](conversational_explainer_i3_plan.md),
[I1 report](conversational_explainer_i1_implementation.md) and
[I2 report](conversational_explainer_i2_implementation.md).

## Implemented behavior

The existing SQLite session preferences own persistence. A bounded dedicated
PATCH uses `expected_revision`; absence is revision zero, accepted CAS increments
once, stale writes return structured 409/current revision. Unknown or invalid
saved versions cannot be silently reset. Explicit exit stores `mode=default`
through CAS. Strict shapes permit 128 ordered current-batch units and 64 KiB
UTF-8 JSON, with identities and four coarse states only.

Generic, guarded-admission, workspace-migration and import-attribution writers
preserve the latest protected namespace. They acquire SQLite's writer transaction
before reading preferences, including across independent store instances.
Unrelated preferences survive; imported or generic snapshots cannot create,
clear or resurrect checkpoints.

The single page coordinator now tracks verified ordered Home targets. Closing
an active clarification or completing its simulated explanation returns to the
first unfinished concept. Completed A survives live return while interrupted B
gets a grounded recap request followed by full teaching; the recap itself cannot
complete B. Missing source identities pause for recovery. No implicit return
requests another batch; Continue remains explicit. Pause, stop, failures,
conflict, mode exit and restoration override automatic teaching.

The injected checkpoint writer serializes one CAS at a time with one latest
snapshot. It checks I1 experience/intent/epoch ownership and I2's canonical
principal/workspace scope key, plus restoration sequence. Successful old commits
can order a newer write without claiming newer progress was saved. Lost/failed
writes report unavailable storage while keeping live state. Conflicts pause,
retain data and require reconciliation; verified restoration supplies the next
revision instead of merging stale completion. Component replacement discards
old callbacks. Mount and restore trigger neither persistence nor teaching.

`EXIT_MODE` revokes local teaching authority as well as saving default mode.
Resume, retained-input admission and Continue cannot restart an exited mode;
explicit activation is required. This avoids a saved/default and live/Quiet
disagreement.

## Exact I3 files

Paths are relative to the repository root. Earlier dirty I1/I2 changes remain.

| Area | Created or modified |
| --- | --- |
| Backend value contract | `deeptutor/services/session/learning_experience.py` (new) |
| Backend implementation | `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/session/protocol.py`, `deeptutor/api/routers/sessions.py` |
| Client model | `web/features/chat/model/explanation.ts`, `web/features/chat/model/explanation-types.ts` (new), `web/features/chat/model/explanation-checkpoint.ts` (new) |
| Client persistence boundary | `web/features/chat/transport/ExplanationCheckpointClient.ts` (new), `web/features/chat/components/ExplanationBridge.tsx`, `web/lib/session-api.ts` |
| Regenerated | `web/contracts/schema/openapi.json`, `web/contracts/generated/api.ts` |
| Database/API tests | `tests/services/session/test_explainer_checkpoint.py` (new), `tests/api/test_explainer_checkpoint.py` (new), `tests/services/session/test_sqlite_store.py` |
| Client tests | `web/tests/explanation-coordinator.test.ts`, `web/tests/explanation-checkpoint-client.spec.ts` (new), `web/tests/explanation-checkpoint-bridge.spec.tsx` (new) |
| Backend specifications | `spec/backend/api-contracts.md`, `spec/backend/api-sessions.md`, `spec/backend/services/session-stores.md` |
| Web specifications | `spec/web/features-chat.md`, `spec/web/lib-chat-session.md`, `spec/web/contracts.md`, `spec/web/tests.md` |
| New task records | `spec/egm/conversational_explainer_i3_plan.md`, this report |

The existing legacy-migration test now closes its SQLite connection explicitly
using `contextlib.closing`. Its Windows failure was reproduced individually:
the old transaction context committed but left the handle open during rename.
Production database-file migration was not changed.

## Acceptance and evidence boundaries

| Requirement | Evidence / disposition |
| --- | --- |
| CAS create/increment, stale and concurrent writes | Real SQLite tests with two instances, barriers and transactions; exactly one concurrent winner |
| Generic/migration/import writer races | Controlled writer ordering preserves revision two and unrelated updates |
| Stale owner and same-owner newer progress | Model and injected writer tests reject stale effects and false saved status |
| Reopen after live completed/unfinished/uncertain concepts | Model tests preserve A and return to unfinished B; recap requests never skip missing full teaching |
| Conflict, unavailable write and recovery | Real transaction rollback plus client failure/retry and verified revision reconciliation |
| Pause/stop/exit/restore/component replacement | Model and rendered bridge tests; no mount/restore writes or playback |
| I1/I2 and existing Home/lesson/exploration compatibility | Selected backend, Node and rendered regressions; exact final results below |
| Actual whole-delivery completion and acoustic behavior | I4 dependency, intentionally not implemented or claimed |

I3's storage, ownership and coarse return foundation is implemented. This is
**not an unconditional whole-audio or complete product acceptance claim**.
I4 has not supplied verifiable narration/delivery receipts: saved completed and
started entries therefore become uncertain on reload, even when narration
identity metadata matches. Current source verification is required and restoration
stays paused. Live synthetic coverage tests exercise I1's port contract; they do
not prove provider synthesis, real playback coverage or understanding. The
conservative fallback is the approved boundary, not a substitute receipt.

Every I3 criterion is **not yet proven through the production audio journey**.
The scoped database and deterministic local-state criteria pass; restoration
that preserves verified completed delivery awaits I4, and production panel/audio
journeys await the later integration slices. Those dependencies remain explicit
rather than being reported as end-to-end acceptance.

The production `ChatWorkspace` remains its original I1 lazy default-disabled
coordinator and `<ExplanationBridge />` without ports. No Quiet/Interactive
controls, live narration, TTS, microphone, autoplay changes, I5/I6 expansion or
rollout were added. UI evidence is injected bridge/composer regression evidence,
not a connected audio experience or physical-media E2E journey.

## Review

Independent fresh-context review found and verified fixes for a microtask-window
save that could be stranded, account/workspace reuse of an old experience, and
mode exit that persisted default while leaving local Resume authority. Root
integration also fixed older same-intent acknowledgements falsely marking newer
progress saved and cached revision reuse after restoration. Deterministic
regressions accompanied these fixes. Final reviewer reread and four independent
read-only probes reported no remaining actionable finding.

## Executed validation

No entire rendered suite, production build, live provider, microphone or
real-media gate is claimed.

- Backend final selected run: **176 passed**, two existing warnings.
- Full Node runner: **1,447 passed**, no failed/skipped tests.
- Isolated final coordinator compile and Node tests: **29 passed**.
- Backend architecture checker: passed.
- Generated contracts: isolated exporter + generator + `contracts:check` passed.
- Frontend dependency checker: passed, 928 modules / 2,933 dependencies.
- Frontend typecheck: final post-integration rerun passed.
- Rendered targeted regression: **15 files / 165 passed**, single worker.
- Repository lint: passed, **0 errors / 51 existing warnings**.
- Localization parity/audit: passed with existing advisory notices.
- Final whitespace check: passed.
- Historical preservation: all **82** preexisting `spec/egm` files byte-identical;
  approved design SHA-256 remains
  `AFD830FE3628BE8F593AF974EE3A9BA8D3877FD8CADF168F2F6A53C8CDBCF8A1`.

Backend commands used `.venv/Scripts/python.exe`; tests/export ran in child
processes with `DEEPTUTOR_HOME` set to a verified fresh temporary directory.
No runtime user settings, conversation data, credentials or live provider calls
were needed.

Commands (repository root unless `cd web` is shown):

```text
python -m pytest tests/services/session/test_explainer_checkpoint.py tests/api/test_explainer_checkpoint.py tests/services/session/test_sqlite_store.py tests/services/session/test_import_session.py tests/app/test_explainer_admission.py tests/services/session/test_explainer_retirement.py tests/services/session/test_turn_admission_lease.py tests/app/test_turn_application_service.py tests/app/test_lost_ack_resend_reuses_session.py tests/app/test_multiworker_turn_application.py tests/api/test_explainer_sessions.py tests/api/test_unified_ws_protocol.py tests/api/test_frontend_contract_export.py -q
python scripts/check_architecture.py
python scripts/export_frontend_contracts.py
node web/scripts/generate-contracts.mjs
git diff --check
cd web
npm run test:node
npm run typecheck
npm run contracts:check
npm run architecture:check
npm run lint
npm run i18n:check
node ./node_modules/vitest/vitest.mjs run --maxWorkers=1 tests/explanation-checkpoint-client.spec.ts tests/explanation-checkpoint-bridge.spec.tsx tests/explanation-bridge.spec.tsx tests/explainer-followup-admission.spec.tsx tests/explainer-input.spec.tsx tests/explainer-followup-input.spec.tsx tests/composer-keyboard-admission.spec.tsx tests/quiz-followup-writeback.spec.tsx tests/chat/ChatWorkspace.smoke.spec.tsx tests/lesson-start.spec.tsx tests/lesson-continue.spec.tsx tests/selection-learning-layer.spec.tsx tests/chat-read-aloud-playback.spec.tsx tests/chat-failed-submission-recovery.spec.tsx tests/failed-submission-account-isolation.spec.ts
```

Development failures were observed before their fixes: missing I3 interfaces,
an oversized-state test fixture error, Windows legacy-test handle retention,
stale same-intent saved status, a stranded microtask enqueue, account/workspace
reuse and mode-exit authority. These were resolved and rerun; they are not counted
as passing runs. No failing application test is knowingly left unresolved.
