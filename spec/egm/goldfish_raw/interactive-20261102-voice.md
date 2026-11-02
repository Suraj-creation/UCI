# Scoped voice review: raw return

Reviewer `/root/interactive_voice_review`, initially fresh `fork_turns="none"`.
An initial model-capacity error interrupted the review; the same reviewer resumed
and returned the completed report below. Source links are shortened to repository
paths; finding text and read receipt are retained. This is not the full EGM macro.

---

Two **Major** findings in the isolated candidate:

1. **A superseded handoff can stop a newer spoken question.** Affected code: `useInteractiveVoiceInput.ts:89`, especially lines 89–98 and onset cancellation at lines 122–123.

   Concrete sequence: question A finishes transcription and awaits `retain()`, which is still preparing or hydrating its route. A new onset B invalidates A’s task and begins capturing B under the same arm. When A’s guarded route subsequently returns `{accepted:false}`, the hook checks only `ownsArm(owner)` and unconditionally calls `disarm("question_unretained")`. That aborts B and stops its microphone. An aborted A handoff that throws follows the same path through `handoffStarted`, marks A unconfirmed, and disarms B.

   The arm remains current while individual captures are superseded, so arm ownership cannot authorize these failure effects. Gate disarming and foreground state changes on A still owning the current capture/task; preserve obsolete A’s recovery text independently. Add delayed-retention refusal and cancellation-error cases after B’s onset. This violates the newer-input priority required by `interactive_20261102_plan.md:34` and its ownership contract at lines 88–99.

2. **Backgrounding during authorization or permission acquisition can be missed, allowing capture after restoration without another explicit start.** Affected code: `useInteractiveVoiceInput.ts:136`, lines 136–150, and `interactive-voice-capture.ts:44`, lines 44–60.

   Concrete sequence: the learner starts listening while visible, then hides and restores the tab while the initial fresh-policy request is pending. The hook observes `offline` and `pagehide`, but never `visibilitychange`. The browser capture port has not yet been invoked, so its visibility listener does not exist. When authorization completes, `ownsArm()` still succeeds and the port acquires the microphone without a new start. The equivalent hidden→visible transition while `getUserMedia()` is pending is also forgotten because the port installs its listener only after that promise resolves. Its later visibility snapshot cannot detect the intervening transition.

   Observe background transitions for the entire arm lifetime, beginning before asynchronous authorization/permission work, and invalidate that arm permanently on the transition. Test both pending-policy and pending-permission hidden→visible sequences. This contradicts the candidate requirement that backgrounding disarms capture and restoration never rearms it: `interactive_20261102_plan.md:94`.

Read receipt: fully read the supplied Goldfish persona and implementation-readiness standard; repository-root `AGENTS.md`, `AGENT.md`, and `CODEX.md`; the complete target plan and gap analysis; and every permitted production/test file listed below. From `conversational_explainer_implementation_design_v1.md`, read section 8 (600–632), evaluation/revocation gates (645–738), and implementation/release gates (773–827).

All following paths are under `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`:

- `web/features/chat/model/interactive-voice.ts`, `explanation.ts`, `explanation-types.ts`
- `web/hooks/useInteractiveVoiceInput.ts`
- `web/lib/interactive-voice-detector.ts`, `interactive-voice-capture.ts`, `explanation-policy.ts`
- `web/public/voice/interactive-capture-worklet.js`
- `web/features/chat/components/InteractiveVoiceControls.tsx`
- `web/tests/interactive-voice-intent.spec.ts`, `interactive-voice-capture.spec.ts`, `interactive-browser-capture.spec.ts`, `interactive-voice.spec.tsx`, `interactive-voice-controls.spec.tsx`, `explainer-policy.spec.ts`

Review was strictly read-only. No tests, builds, provider calls, microphone access, or writes occurred. The findings concern candidate lifecycle/concurrency correctness. Acoustic cutoff, speech classification, echo rejection, provider latency, and the S-VOICE acceptance matrix remain unverified; this review makes no public-enablement or release-pass claim.

---

## Bounded rereview: raw return

Both original Major findings are addressed by the current source. No new Blocker or Major issue was found in this bounded rereview. One nonblocking Nit remains.

1. **Original finding: superseded handoff disarms newer speech — resolved by inspection.** `useInteractiveVoiceInput.ts:96` now checks task validity and cancellation before applying refusal effects. The exception path at lines 100–105 similarly prevents an obsolete task from disarming a newer onset. Late receipts can update the original question without rearming capture. Added regression cases cover old refusal/throw after a newer onset and a late accepted receipt after Stop: `interactive-voice.spec.tsx:141`. These tests were read, not executed.

2. **Original finding: background transition missed during authorization/permission — resolved by inspection.** The mounted hook now observes visibility transitions throughout the authorization interval: `useInteractiveVoiceInput.ts:153`. The browser port also installs its visibility/pagehide listeners before awaiting permission: `interactive-voice-capture.ts:44`. Backgrounding closes the owner, so returning before late permission resolves cannot restore it. Added cases cover pending permission at hook and port levels: `interactive-voice.spec.tsx:75`, `interactive-browser-capture.spec.ts:31`.

3. **Nit: a stale definite refusal can leave “Preparing question” displayed indefinitely.** Affected code: `useInteractiveVoiceInput.ts:97`.

   Concrete sequence: spoken A enters `routing` and awaits retention; newer typed input advances the coordinator intent without invalidating A’s transcription task; A’s routing guard subsequently returns `{accepted:false}`. The question correctly becomes `superseded`, but line 97 returns without changing the hook’s `routing` state. `finally` removes the task and clears its timeout, leaving “Preparing question” displayed with no pending voice route. Capture remains usable, so this does not recreate the original cancellation defect.

   When a definite refusal belongs to a superseded capture and the same arm/task still owns the voice state, settle its routing indicator to listening. Add a delayed-refusal case superseded by typed input; the current new-onset cases do not cover this branch.

Read receipt: reread the complete current versions of the target plan and all permitted production/test files under `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`:

- `web/features/chat/model/interactive-voice.ts`, `explanation.ts`, `explanation-types.ts`
- `web/hooks/useInteractiveVoiceInput.ts`
- `web/lib/interactive-voice-detector.ts`, `interactive-voice-capture.ts`, `explanation-policy.ts`
- `web/public/voice/interactive-capture-worklet.js`
- `web/features/chat/components/InteractiveVoiceControls.tsx`
- `web/tests/interactive-voice-intent.spec.ts`, `interactive-voice-capture.spec.ts`, `interactive-browser-capture.spec.ts`, `interactive-voice.spec.tsx`, `interactive-voice-controls.spec.tsx`, `explainer-policy.spec.ts`

The previously read persona, standard, repository instructions, gap analysis, and design section 8/release gates remained the review basis. No writes, tests, builds, media access, or provider calls occurred. This source review does not establish acoustic qualification, S-VOICE acceptance, or public release readiness.
