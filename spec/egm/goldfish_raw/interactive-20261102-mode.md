# Scoped mode/admission review: raw return

Reviewer `/root/interactive_mode_review`, fresh `fork_turns="none"`. Source links
are shortened to repository paths; finding text and read receipt are retained.
This is not the full EGM review macro.

---

Two **Major** defects in the staged candidate. Both are source-derived failure sequences; no tests, builds, provider calls, writes, or fixes were performed.

1. **Major — repeated spoken interruption can assign two retirement identities to the same child submission and block its replacement.**

   Affected plan contract: `interactive_20261102_plan.md:103`, which describes recording observed child work and retaining through the existing I2 ledger.

   Relevant source:

   - `LittleAvenExplanation.ts:393`: entering `capturing` starts `retireQuestions()`.
   - `LittleAvenExplanation.ts:133`: retirement supersedes the current ledger entry.
   - `retained-input.ts:184`: supersession assigns the entry its stable retirement UUID.
   - `LittleAvenExplanation.ts:341`: `retainCaptured()` independently registers the still-streaming turn in `observedTurns`, assigning another random retirement UUID without checking the ledger.
   - `SubmissionSettlementClient.ts:158`: the pump retires superseded ledger entries before dispatching their replacement.
   - `LittleAvenExplanation.ts:67` and `LittleAvenExplanation.ts:113`: replacement dispatch also retires observed turns.
   - `sqlite_store.py:1267`: a different retirement fence for an already retired submission raises a conflict. `sessions.py:130` exposes that as HTTP 409.

   Reproducible sequence:

   1. Admit Little Aven question A through I2; keep its child thread streaming.
   2. Begin spoken question B. `VOICE_ONSET` triggers retirement of ledger A with retirement UUID R1.
   3. Delay A’s cancellation/terminal event or settlement response until B’s STT and routing finish.
   4. `retainCaptured(B)` sees A still streaming and adds the same submission/turn to `observedTurns` with retirement UUID R2.
   5. B’s admission pump settles A using R1. Before starting B, the adapter then calls `retireObserved()`, attempting to settle A with R2.
   6. SQLite rejects R2. `retireObserved()` returns false, so B never reaches `controller.startRetainedMessage`; its delivery becomes unconfirmed and the coordinator fails.

   A remains protected from duplicate execution, but the newest question cannot proceed. The candidate needs one retirement identity per submission shared by ledger and observed-turn retirement. The integrated fixture at `explainer-quiet-pipeline.spec.tsx:201` covers the first Home interruption; it does not exercise this repeated interruption of an I2-owned streaming child.

2. **Major — an obsolete routing result can disarm and discard a newer spoken capture.**

   Affected plan contracts: `interactive_20261102_plan.md:34`, `interactive_20261102_plan.md:46`, and `interactive_20261102_plan.md:93`: newer-input priority, supersession, and recoverable stale text.

   Relevant source:

   - `useInteractiveVoiceInput.ts:122`: a newer onset invalidates and aborts older transcription/routing tasks while retaining the same arm.
   - `InteractiveQuestionRouting.ts:23` and `InteractiveQuestionRouting.ts:26`: routing correctly returns `{accepted:false}` when the old capture loses ownership during preparation or hydration.
   - `useInteractiveVoiceInput.ts:89`: after awaiting retention, the hook checks only arm ownership.
   - `useInteractiveVoiceInput.ts:92`: any refusal unconditionally disarms that arm.
   - `useInteractiveVoiceInput.ts:55`: disarming stops capture and aborts every task.

   Reproducible sequence:

   1. Recognize question A, then hold its asynchronous `prepare()` or `hydrate()` result.
   2. Start question B on the same armed microphone. Its onset invalidates A and begins B’s capture.
   3. Resolve A’s pending routing operation. The router observes A’s stale guard and returns `{accepted:false}`.
   4. `ownsArm(owner)` still succeeds because B uses that same arm.
   5. A’s completion calls `disarm("question_unretained")`, stopping B’s microphone/capture and aborting B’s STT if it has begun.

   B can be lost before any recoverable transcript exists. A late thrown handoff has the same authority problem at `useInteractiveVoiceInput.ts:95`. A stale task must retain its historical text without changing a newer capture’s arm, state, or resources.

The inspected production hold remains intact: `learning_mode.py:12` is a non-configurable false predicate, server capabilities use the gated policy, `session-api.ts:53` suppresses Interactive discovery, and the public workspace does not mount the candidate hook. These findings concern staged ownership/admission behavior; they neither establish a production-enablement bypass nor qualify real-media S-VOICE behavior.

**Read receipt:** Read the supplied Goldfish persona and implementation-readiness standard; repository `AGENTS.md`, `AGENT.md`, and `CODEX.md`; the complete target plan, gap analysis, and owner amendments; implementation-design identity/admission references and sections 7, 8, and policy/release gates. Read complete candidate model/router, Little Aven adapter, retained-input ledger, explanation coordinator, both foundation/input hooks, bridge, player, and start-turn types. Inspected the mode/request/snapshot/capability/continuation portions of the supplied backend files, `ChatWorkspace.tsx`, `ChatStateAdapter.tsx`, and `session-api.ts`. Read all supplied test files, including their shared fixtures and synthetic pipeline setup. Followed concrete dependencies into `SubmissionSettlementClient.ts`, relevant `QuizFollowupContext.tsx` admission/hydration/event handling, `SessionViewerPanel.tsx` strict preparation, `app/service.py` settlement, and SQLite retirement-fence validation. No broader repository audit was performed.

---

## Bounded rereview: raw return

No unresolved defect found in this bounded rereview. Both original findings are resolved by current source inspection; this is not a claim that tests passed.

1. **Original Major finding: conflicting retirement identities — resolved.**

   `LittleAvenExplanation.ts:343` obtains the owning ledger before inspecting the streaming child. At line 354, an active submission already owned by that ledger is removed from `observedTurns` instead of receiving another retirement identity.

   The observation path also handles ownership centrally: `LittleAvenExplanation.ts:114` skips a matching ledger-owned submission, including uncertain admission with an unknown session or turn binding. All three `retireObserved()` call sites now pass their corresponding ledger: lines 67, 147, and 381.

   The ledger still creates and reuses one retirement UUID at `retained-input.ts:184`, and its admission pump settles obsolete submissions before replacement dispatch at `SubmissionSettlementClient.ts:158`. Therefore the original A→spoken B sequence no longer reaches SQLite with R1 and R2 from these two owners.

   The added regression at `explainer-little-aven.spec.tsx:119` uses a settlement fake that rejects differing retirement IDs, then asserts that B starts and A has one unique retirement ID. I read this test but did not run it.

2. **Original Major finding: obsolete routing result disarms newer capture — resolved.**

   `useInteractiveVoiceInput.ts:93` records the historical retention result independently of microphone authority. Before changing the arm or current state, line 96 now checks arm ownership, task validity, and task cancellation. Refusal disarms only when the original capture remains current at line 97.

   The thrown-handoff path has equivalent guards at `useInteractiveVoiceInput.ts:100`. A newer onset invalidates and aborts the old task at line 130, so an old refusal or rejection can update its own historical question without stopping the newer recording.

   The regressions at `interactive-voice.spec.tsx:141` cover both refused and thrown old routes while B is capturing. The additional case at line 153 checks that a late accepted I2 receipt remains locked after Stop. I read these tests but did not run them.

Production release qualification remains separate. `learning_mode.py:12` still returns false for mechanism qualification, and `session-api.ts:53` still suppresses public Interactive discovery. This rereview supplies no physical-media, provider-latency, acoustic-cutoff, echo, or S-VOICE evidence.

**Read receipt:** Re-read current `LittleAvenExplanation.ts`, `useInteractiveVoiceInput.ts`, and `InteractiveQuestionRouting.ts`; relevant supersession, dispatch, transition, and retirement portions of `retained-input.ts` and `SubmissionSettlementClient.ts`; the Little Aven fixture, new repeated-interruption regression, and existing observed-turn retirement cases; complete `interactive-voice.spec.tsx` and `interactive-question-routing.spec.ts`; plan lines 88–122; and current server qualification, client discovery, and SQLite retirement-conflict checks. No tests, builds, media operations, provider calls, writes, or fixes were performed.
