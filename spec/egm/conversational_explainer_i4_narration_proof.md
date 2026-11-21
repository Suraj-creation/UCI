# S-NARRATE proof — I4

2026-10-31, branch `explainer`. Fake completion only; no live model, speech,
microphone or feature activation. Existing I1–I3 changes remain in place.

## Executed gate

`python -m pytest tests/services/session/test_explainer_narration.py -q
--no-header --tb=short`: **14 passed in 4.31 seconds**. Each child process set
`DEEPTUTOR_HOME` to a fresh temporary directory before Python imports.

The first run failed five cases because the derived branch did not exist.
An expanded run then found a real session projection leak (1 failed, 8 passed):
the session's `active_turn_id` exposed the derived job. Filtering the stored
capability in ordinary session projections fixed that failure.

The proof uses real SQLite, TurnApplicationService, TurnRuntimeManager,
request preparation, derived executor, MemoryCoordinator, event persistence,
cancellation and recovery. Only the completion adapter and read-only model
resolution are replaced with deterministic fixtures.

- Success, length-limited, unknown finish reason, provider failure and
  cancellation leave raw `messages` and `sessions` rows byte-for-byte unchanged.
  This includes parent links, preferences, lesson units/markers and title.
- The derived branch runs before normal preference/dependency admission and
  before history/system seed, memory injection and normal orchestration.
  No normal user/assistant linkage executes. Tools are absent from generation.
- Completion produces one immutable RESULT; incomplete outcomes produce none.
  DONE carries the explicit TurnUsage summary; the complete event sequence is
  durable before terminal delivery and the lease is released.
- Stable submission replay returns the existing job without a user row.
- Ordinary direct subscriptions, session subscriptions, active-turn queries,
  session/list projections and failed-turn synthesis exclude derived output.
- Recovery ERROR/DONE and synthesized DONE are normalized from stored capability
  even when the subscriber never saw SESSION. This remains unconditional.
- A simulated ownership loss after RESULT flush preserves reported result usage;
  recovery fails the job and the authorized result helper refuses it.
- Typed completion preserves provider finish reason/usage and filters duplicated
  hidden reasoning. Existing string completion still returns strings.
- The authorized result helper rejects source revision changes after completion.

This satisfies the deterministic S-NARRATE gate for integrating the default-off
Quiet foundation. Strict speech, existing exploration-answer target validation,
policy revocation, wire export verification and independent review follow this
gate; this record does not claim those later checks passed. Real worker process
termination, Redis deployment, model grants against live accounts and provider
delivery quality remain outside this fixture proof.

## Post-gate integration and review

The default-off Quiet policy is now checked at source resolution, before each
completion attempt (including the single rewrite), after completion, and in the
authorized result helper. Tests establish a real CAS Quiet record and replace
flags only inside the test process. Existing exploration answers now validate
their parent's exact immutable anchor, source branch/unit and their own completed
canonical answer turn/message/revision; no child is created.

Independent backend review found ownership and model-validation issues, each
reproduced and repaired:

- Startup could lose its lease between insertion and execution. It now renews
  throughout startup, shields and drains store admission/flush, and verifies
  ownership before handoff, provider execution and result publication.
- Repeated cancellation could escape the first drain attempt. The drain now
  continues until the underlying task completes despite repeated cancellation;
  the controlled double-cancel test observes ownership until the real commit.
- A drained startup insert could lose its local return value to cancellation and
  leave a running orphan. Cleanup now re-reads only its newly generated turn ID,
  verifies owner/fencing token and current lease, and durably emits cancellation
  ERROR/DONE before releasing ownership. The test also admits an immediate next
  turn. A replay row or a row under a newer owner is never finalized this way.
- Admin default models needed their configured active catalog IDs pinned, and
  completed submission replay needed the originally admitted model grant checked
  again. Both paths have regressions.

The independent reviewer reran the 30-case narration suite successfully and
reported no remaining confirmed backend finding at that point. Subsequent local
checks cover rewrite usage aggregation, revocation before a second completion,
and existing reasoning-effort model binding.

Executed post-gate checks before the final adapter regression pass:

- Focused app service, narration and typed provider-evidence fixtures:
  **61 passed in 46.28 seconds**.
- WebSocket protocol suite including derived invalid/start rejection identity:
  **7 passed in 2.92 seconds**. Existing ordinary error and active-observation
  dictionary shapes remain compatible.
- Existing admission and LLM factory cases passed in a focused run whose sole
  failure was the subsequently corrected ordinary active-observation shape.
- Targeted Ruff check on all owned source/test files: **passed**.

Provider evidence deliberately does not inherit legacy synthesized `stop`.
OpenAI-compatible chat/chunks, Anthropic and native OpenAI/Azure Responses
preserve real terminal evidence. Missing/unknown/length outcomes fail strict
narration. Codex and CodeBuddy have no strict terminal evidence seam yet and are
unavailable for narration; ordinary completion remains unchanged.

All provider tests use deterministic objects/streams. No live model/TTS call,
user setting activation, `.env` read, commit or deployment occurred.

Additional executed regression passes: **157 passed in 29.43 seconds** across
narration, typed evidence and existing Azure/Responses/Anthropic/OpenAI parsing
tests; **64 passed in 13.54 seconds** across narration, evidence and the existing
factory suite. The expanded final 104-case run had **103 passed**, with only a
fixture's 60ms real-time lease deadline failing on a busy scheduler. That fixture
now keeps the real coordinator and short renewal cadence but gives expiry a
30-second margin, asserting that the stored lease deadline advances during
blocked admission. Actual lost-lease rejection remains covered separately.
The full final narration suite then passed: **35 passed in 8.59 seconds**.
Admission uses the existing `begin_explainer_turn(preference_patch=None)` seam,
so even direct runtime callers cannot bypass the durable reservation or scope
check. All owned source/test files passed the final targeted Ruff check and
`git diff --check` (line-ending notices only).
The packaging audit moved narration prompts to the existing packaged
`capabilities/lesson/prompts/{en,zh}/narration.md` convention and uses
`importlib.resources`; the final rerun was **35 passed in 8.85 seconds**, followed
by another clean targeted Ruff check.

## Hydration/replay interoperability ruling

Approved Quiet user snapshots now preserve camel-case `learningMode` and
`explanationIntent` for frontend hydration. Only server-approved `_learning_mode`
plus a validated intent can write these markers. Legacy Resend/Regenerate must
not pass the historical intent through guarded admission: it reuses a user row,
while I2 guarded intent requires a new logical user submission. No I2 rule was
relaxed. The regeneration mode is resolved from the authoritative saved row and
the current matching Quiet root CAS; an explicit exit wins over historical
markers and yields ordinary presentation. New-question retained retries keep
their immutable fields unchanged.

The initial snapshot assertions and a real app/runtime/store integration test
both failed with missing `learningMode` before implementation. The integration
test now exercises both Resend and ordinary Regenerate, verifies a single
unchanged logical user row and original submission receipt, retains concise
mode only while the current CAS is Quiet, then verifies ordinary mode after exit.
Focused follow-up verification: **44 passed in 52.30 seconds** across lesson
mode scope, Quiet policy, application/runtime regeneration and I2 admission.
No canonical schema changed in this interoperability fix.
