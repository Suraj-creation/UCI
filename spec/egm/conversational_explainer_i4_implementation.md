# Conversational Explainer — I4 implementation and validation

Date: 2026-10-31. Branch: `explainer`. Owner authorization: S-NARRATE proof,
then the Quiet Mode foundation. No commit, merge, push or activation performed.

References: [approved design](conversational_explainer_implementation_design_v1.md),
[I4 execution plan](conversational_explainer_i4_plan.md),
[S-NARRATE proof and review evidence](conversational_explainer_i4_narration_proof.md),
and [I3 prerequisite report](conversational_explainer_i3_implementation.md).

## Resulting behavior

Derived narration uses the existing scoped session reservation, guarded
admission, lease, cancellation and event journal. It branches before normal
history/system-seed, memory, tool, preference and dependency writes. It adds no
canonical message, branch, lesson marker or conversation store. Stored turn
capability controls purpose isolation, including live/replayed/synthesized
ERROR/DONE without SESSION, active-turn observation and failed-turn projection.

The immutable result contains the complete accepted script, exact source/target
and narration revisions, delivery role, language, prompt version, resolved model
binding, finish reason and usage. Server requests revalidate stored source,
branch/anchor, current mode/policy and model grants; completed replay rechecks
the stored binding. Startup renews ownership and drains real database work even
under repeated cancellation, then records a fenced terminal result before
releasing ownership. Cancelled startup does not leave a running orphan.

Typed completion records **reported** provider terminal evidence independently
of ordinary legacy `stop` defaults. Empty, unknown, length-limited, hidden-only
or tool-call results fail closed. One bounded whole-script rewrite may repair
format/budget, with both calls accounted and fresh checks before the second.
Normal string-returning LLM APIs retain their behavior.

Strict speech accepts already spoken prose and permits only NFC, line-ending
and equivalent whitespace normalization. It rejects substantive markup, raw
formula/code/table structures and unsupported constructs without deleting them.
The budget is `min(3000, positive configured limit)`; invalid limits fail. The
new voice endpoint accepts an authorized stored-result reference, never a
browser script, and revalidates after synthesis. Its JSON envelope binds raw
and prepared script hashes/counts, exact revisions, policy/budget and audio hash.
It bounds decoded output to 20 MiB and validates complete usable media.

An extremely generous duration floor of `max(0.05 seconds, prepared Unicode
characters / 100)` rejects absurdly short output. This is an engineering guard,
not a pronunciation or teaching-quality measurement. The strict path fails
safely for Gemini instructions that would be appended to the script. Ordinary
`/tts` keeps its existing cleanup and preference behavior.

The Home foundation has a gated explicit Quiet lesson action. The accepted
normal request carries `learning_mode=quiet`, `lesson_start` and I2's existing
intent. Server-approved snapshots preserve rendering identity for hydration;
legacy regeneration never replays an old admission identity or reactivates an
exited mode. Current CAS/history controls its presentation.

Only completed persisted **actually displayed** units can enter teaching.
The existing coordinator sequences renderer verification → saved checkpoint →
derived narration → strict synthesis → verified decoded audio → playback.
Only current full-role, zero-start, unskipped natural completion with continuous
observed ranges can complete a Home concept. Recap and clarification never
substitute for missing full teaching. Continue alone requests another batch.

Typed input takes local control immediately, then drains the old derived
submission through I2 retirement before dispatch. Superseded input, scope/chat
changes, delayed renderer hashes and historical batch callbacks cannot retake
control. Source-changing edit/retry/delete/branch operations are unavailable
while Quiet owns teaching. Re-selecting Quiet and Continue require confirmed
retirement; refused normal Continue admission fails the current run, with late
failure fenced to its original owner. Restored/default checkpoints stay paused, keep the correct revision
and never play on mount. Saved completion needs independent current narration
verification; identity-only or unverified entries remain uncertain.

One shared lazy arbiter owns ordinary reading and teaching. Quiet suppresses
ordinary fresh-reply autoplay and consumes that concise reply, so exit cannot
backfill speech; a genuinely new ordinary reply again follows the existing
global/session preference hierarchy. Quiet requests no microphone and revokes
pending ordinary recording permission. Fresh policy checks guard boundaries;
2-second polling plus a 2-second request deadline revokes on false/unknown/error
without automatic resume. This timing evidence uses controlled clocks, not an
audible cutoff measurement.

## Scope and remaining gates

All new flags default false. Interactive capabilities remain false without the
later S-VOICE gate. This work did not change user runtime settings or activate
environment overrides. The production host now has an inert gated I4 path;
I3's historical portless host description remains accurate for that earlier slice.

I5 automatic cap/thread expansion, I6 floating handoff, I7 conversational
microphone behavior and I8 evaluation/rollout are outside this authorization.
No full Quiet product journey through those later surfaces is claimed.

Strict terminal evidence currently supports the covered OpenAI-compatible
chat/chunk, Anthropic, and native OpenAI/Azure Responses paths. Codex/CodeBuddy
lack that evidence seam and fail strict narration closed; ordinary use remains
unchanged. Compressed media validation requires the existing local FFmpeg
decoder; missing decoding support is recoverable, not assumed usable.

No production build, entire rendered-suite run, browser fixture-stack journey,
live provider call, acoustic test or teaching-quality evaluation ran. The
two-concept rendered integration uses real client/runtime/retention/receipt
code with fake WebSocket, HTTP, media and policy adapters. The SQLite/backend
lifecycle proof uses a fake completion adapter. Neither proves real audio quality.

## Exact I4 source inventory

Paths below are relative to the repository root; I1–I3 dirty work is preserved.

| Area | Files |
| --- | --- |
| Canonical requests/results | `deeptutor/core/turn_request.py`, `deeptutor/app/contracts.py`, `deeptutor/api/contracts/turn_protocol.py` |
| Application and API | `deeptutor/app/service.py`, `deeptutor/api/routers/unified_ws.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/voice.py` |
| Session foundation | `deeptutor/services/session/learning_mode.py` (new), `deeptutor/services/session/learning_experience.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/session/_turn_runtime_shared.py` |
| Derived runtime | `deeptutor/services/session/turns/narration.py` (new), `deeptutor/services/session/turns/model_selection.py` (new), `deeptutor/services/session/turns/request_preparer.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/lifecycle.py` |
| Lesson and flags | `deeptutor/capabilities/lesson/loop.py`, `deeptutor/capabilities/lesson/explainer.py` (new), `deeptutor/capabilities/lesson/prompts/{en,zh}/{concise,narration}.md` (four new files), `deeptutor/services/config/runtime_settings.py` |
| Completion evidence | `deeptutor/services/llm/factory.py`, `deeptutor/services/llm/provider_core/{base,anthropic_provider,azure_openai_provider,openai_compat_provider}.py`, `deeptutor/services/llm/provider_core/openai_responses/parsing.py` |
| Strict speech | `deeptutor/services/voice/preparation.py` (new), `deeptutor/services/voice/__init__.py` |
| New client foundation | `web/features/chat/model/explanation-delivery.ts`, `web/features/chat/transport/ExplanationNarrationClient.ts`, `web/hooks/useExplainerPlayback.ts`, `web/hooks/useQuietFoundation.ts`, `web/lib/speech-playback.ts`, `web/lib/narration-audio.ts`, `web/lib/explanation-policy.ts` |
| Existing client boundaries | `web/features/chat/model/{explanation,explanation-types,explanation-checkpoint,start-turn}.ts`, `web/features/chat/transport/{ExplanationCheckpointClient,TurnRuntimeClient,UnifiedTurnClient}.ts`, `web/features/chat/components/{ExplanationBridge,ChatWorkspace}.tsx`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/controllers/buildStartTurnInput.ts` |
| Home/media presentation | `web/components/chat/home/{ChatComposer,LessonUnits}.tsx`, `web/features/chat/messages/ChatMessageList.tsx`, `web/hooks/useVoiceRecorder.ts`, `web/lib/session-api.ts`, `web/locales/{en,zh,de,pl}/app.json` |
| Generated | `web/contracts/schema/{openapi,turn-protocol}.json`, `web/contracts/generated/{api,turn-protocol}.ts` |

New backend tests: `tests/services/session/test_explainer_narration.py`,
`test_learning_mode.py`, `test_explainer_checkpoint_delivery.py`;
`tests/services/llm/test_narration_completion_evidence.py`;
`tests/services/test_narration_preparation.py`; `tests/api/test_narration_voice.py`.
Extended backend tests: `tests/app/test_turn_application_service.py`,
`tests/api/test_unified_ws_protocol.py`,
`tests/services/session/{test_explorations,test_lesson_mode_scope}.py`.

New web tests under `web/tests/`: `explainer-speech-playback.spec.ts`,
`explainer-narration-audio.spec.ts`, `explainer-delivery-proof.spec.ts`,
`explainer-policy.spec.ts`, `explainer-purpose.spec.ts`,
`explainer-render-ready.spec.tsx`, `explainer-quiet-foundation.spec.tsx`,
`explainer-quiet-pipeline.spec.tsx`, `explainer-autoplay-compatibility.spec.tsx`,
`explainer-recorder-exclusion.spec.tsx`, `explainer-checkpoint-owner.spec.tsx`,
`explainer-checkpoint-budget.spec.ts`, and `fixtures/explanation-proof.ts`.
Extended strict fixtures: `explanation-coordinator.test.ts`,
`explanation-bridge.spec.tsx`, `explanation-checkpoint-client.spec.ts`.
`chat-resend-failed-turn.test.ts` now checks the intentional Quiet safety guard.

Matching backend contracts: `api-contracts`, `api-sessions`, `api-voice`,
`capabilities-lesson`, `core-app`, `services/{config,llm,session-stores,session-turns,voice}`.
Matching web contracts: `contracts`, `features-chat`, `hooks`, `lib-chat-session`,
`components-chat-home`, `tests`. New EGM records: the I4 plan, proof and this report.

## Review and executed evidence

The initial S-NARRATE gate passed **14 tests**, independently rerun by root
before integrating the foundation. Fresh backend and frontend reviews exposed
real lease, cancellation, replay-grant, short-media, historical-renderer,
retirement, input-ordering, checkpoint-ownership and coverage gaps. Controlled
regressions reproduced them and the fixes were rereviewed. Final source reviews
reported no remaining high-confidence blockers within the default-off I4 scope.

| Final check | Actual result |
| --- | --- |
| Backend selected regression, final snapshot/replay code | **698 passed**, 5 warnings |
| Full Node runner | **1,447 passed**, no failed/skipped tests |
| Selected rendered/pure Vitest regression | **27 files / 241 passed**, single worker; **6 files / 25 passed** after final callback cleanup and the additional Continue-refusal regression |
| Full frontend typecheck | Passed, final post-test-edit run |
| Canonical export and generated files | Exported in isolated child runtime home; final generated contract check passed |
| Backend architecture / targeted Ruff | Passed |
| Web dependency boundaries | Passed, 935 modules / 2,973 dependencies |
| Repository lint | Passed: **0 errors / 51 unchanged baseline warnings** |
| Localization | Passed parity/audit: **4,061/4,061** used keys for en/zh/de/pl; existing partial-locale fallback notices remain |
| Historical preservation and whitespace | All 84 preexisting EGM files unchanged; final whitespace check passed |

Initial development failures were not counted as passing evidence: missing
interfaces, session-purpose leakage, startup lease/drain/terminal gaps, stale
grant replay, unknown completion evidence, media/proof/permission gaps and Home
ownership races were fixed with regressions. The first Node sweep found a legacy
source-wiring assertion that needed the new Quiet resend guard. The first client
matrix used a raw event rather than the actual preference setter; its corrected
test still checks all 24 combinations and genuinely new-reply behavior. A tiny
real-time lease-expiry fixture was made scheduler-tolerant while keeping real
lease renewal and explicit lost-ownership cases.
Final lint also found a test-harness render-side assignment and four new
dependency notices. The harness now publishes its controls in a layout effect;
callbacks depend on exact methods/values and recorder invalidation reads its
current generation through a stable callback. A final Continue refusal test
reproduced a dropped admission result; the host now returns and awaits it.
The final localization audit also found a missing Resume label, which was added
to all four strict locales before the successful rerun.

Python tests and schema export ran with `.venv/Scripts/python.exe`, in child
processes whose `DEEPTUTOR_HOME` was a verified fresh temporary directory before
imports. Temporary log handles closed before cleanup on Windows. No user
settings, conversation data or credentials were inspected. A declared dependency
availability check found `json-repair` already installed; no dependency was added.

Actual final backend regression command (within that isolated child):

```text
python -m pytest tests/services/session/test_explainer_narration.py tests/services/llm/test_narration_completion_evidence.py tests/services/test_narration_preparation.py tests/api/test_narration_voice.py tests/api/test_voice_routes.py tests/services/test_voice.py tests/services/config/test_runtime_settings.py tests/services/session/test_learning_mode.py tests/services/session/test_explainer_checkpoint_delivery.py tests/services/session/test_lesson_mode_scope.py tests/services/session/test_explorations.py tests/capabilities/test_lesson_loop.py tests/capabilities/test_lesson_units.py tests/services/session/test_turn_runtime.py tests/services/session/test_turn_runtime_subscribe.py tests/services/model_selection/test_llm_selection.py tests/services/session/test_explainer_checkpoint.py tests/api/test_explainer_checkpoint.py tests/services/session/test_sqlite_store.py tests/services/session/test_import_session.py tests/app/test_explainer_admission.py tests/services/session/test_explainer_retirement.py tests/services/session/test_turn_admission_lease.py tests/app/test_turn_application_service.py tests/app/test_lost_ack_resend_reuses_session.py tests/app/test_multiworker_turn_application.py tests/api/test_explainer_sessions.py tests/api/test_unified_ws_protocol.py tests/api/test_frontend_contract_export.py tests/services/llm/test_azure_openai_provider.py tests/services/llm/test_anthropic_provider_fixes.py tests/services/llm/test_openai_responses_parsing.py tests/services/llm/test_openai_compat_responses_fallback.py -q
python scripts/check_architecture.py
python scripts/export_frontend_contracts.py
node web/scripts/generate-contracts.mjs
git diff --check
```

Web commands ran from `web/` (`npm.cmd` on this Windows machine):

```powershell
npm run test:node
npm run typecheck
npm run contracts:check
npm run architecture:check
npm run lint
npm run i18n:check
$i4Specs = Get-ChildItem -LiteralPath tests -File | Where-Object { $_.Name -like 'explainer-*.spec.ts' -or $_.Name -like 'explainer-*.spec.tsx' } | ForEach-Object { 'tests/' + $_.Name }
node ./node_modules/vitest/vitest.mjs run --maxWorkers=1 @i4Specs tests/explanation-bridge.spec.tsx tests/explanation-checkpoint-client.spec.ts tests/explanation-checkpoint-bridge.spec.tsx tests/chat/ChatWorkspace.smoke.spec.tsx tests/chat-read-aloud-playback.spec.tsx tests/lesson-start.spec.tsx tests/lesson-continue.spec.tsx tests/selection-learning-layer.spec.tsx tests/chat-failed-submission-recovery.spec.tsx tests/composer-keyboard-admission.spec.tsx tests/quiz-followup-writeback.spec.tsx tests/failed-submission-account-isolation.spec.ts
```

I4 acceptance is established for the deterministic default-off foundation:
S-NARRATE isolation, typed completion, strict input/audio identity, continuous
whole-delivery progress, concise sequential Home teaching and compatibility/
revocation fixtures. Production/media release acceptance is **not** established;
the explicit later integration, acoustic/provider, teaching and rollout gates
above remain unrun. No full product release gate is implied.
