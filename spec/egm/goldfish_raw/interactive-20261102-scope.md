# Raw scoped Goldfish review

Reviewer: `/root/interactive_scope_review`, fresh `fork_turns="none"`.
This is the complete returned review, not the full EGM review macro.

---

The two documents preserve the S-VOICE release hold, but do not yet meet the implementation-readiness standard. Five Major findings follow. These are plan deficiencies, not findings that proposed APIs or files are missing.

1. **Major — The PCM detector candidate is not specified sufficiently to implement reproducibly.**
   Affected scope: `interactive_20261102_plan.md:37`, lines 37–42; `interactive_20261102_gap_analysis.md:28`, lines 28–34.

   The three duration constants do not determine an onset/endpoint algorithm. The plan leaves the implementer to choose the signal measure, threshold/calibration, speech attack or minimum duration, release/hysteresis, channel handling, sample-rate handling, and whether the utterance bound includes pre-roll and trailing silence. It also does not define how to round sample boundaries or encode the resulting WAV. These decisions materially determine silence/noise behavior and the meaning of the requested “exact pre-roll” tests.

   Existing `useVoiceRecorder.ts:78`, lines 78–124, uses MediaRecorder and uploads its completed encoded clip; it provides no existing PCM algorithm or WAV contract to inherit. The approved design, lines 614–632, intentionally leaves this as an experiment.

   **Required resolution:** Specify and label one experimental detector algorithm, its constants, PCM/WAV contract, sample-boundary rules, duration behavior, and expected outputs for fixed fixtures. Keep real mechanism qualification separate from deterministic correctness.

2. **Major — Onset ownership and recovery need an explicit contract separate from I2 retention.**
   Affected scope: `interactive_20261102_plan.md:30`, lines 30–36 and 43–48.

   The plan requires a capture intent, newer-input/control priority, and editable recoverable superseded transcripts, but defines neither the record schema nor the transition/acceptance rules. This cannot safely be inferred from I2. Existing `retained-input.ts:199`, lines 199–242, assigns sequence at retention time, supersedes the current latest record, and makes the newly retained request runnable. Therefore, retaining an old capture’s late transcript through that API would make it newer than a typed question that arrived during STT. Existing `explanation.ts:407`, lines 407–416, likewise accepts the higher input sequence and immediately creates admission work.

   The capture record also needs to distinguish the explicit microphone-arm/permission attempt from each later detected utterance. Otherwise it is unclear which identity owns permission resolution before an onset exists.

   **Required resolution:** Define the arm generation, immutable per-onset fields, synchronous `VOICE_ONSET` transition, result-matching tuple, superseding events, and recognized-text recovery operations. State explicitly how stale recognized text is stored without calling runnable `ledger.retain`, how editing/recovery creates a fresh submission, and what happens after empty/failed STT or explicit cancellation. Include a delayed-STT-A → typed-B → late-A case that proves B remains authoritative.

3. **Major — The claimed Home source boundary has no defined route into the current Little Aven seam.**
   Affected scope: `interactive_20261102_gap_analysis.md:15`; `interactive_20261102_plan.md:49`, lines 49–54.

   The gap analysis includes both Home renderer receipts and Little Aven selections, while Task 4 only says to extend the existing adapter. Existing `LittleAvenExplanation.ts:300`, lines 300–311, rejects retention unless an already-selected matching Little Aven context with `tutorSelection` exists. It derives the target from that mutable selection and hard-codes `learning_mode: "quiet"`. Existing `useQuietFoundation.ts:128`, lines 128–140, supplies Home targets and narration requests, not a prepared child question context or capture-to-I2 request builder.

   Consequently, a fresh implementer must decide how a Home utterance resolves/reuses a child thread, obtains the question key, captures request settings, and avoids re-reading a later selection. Reusing ordinary `retain` directly also leaves a Quiet alias risk that the gap analysis explicitly excludes.

   **Required resolution:** Define the proposed seam’s parameters, ownership checks, frozen request-template fields, routing preparation, and refusal behavior. If this isolated pass only supports an already-prepared Little Aven selection, explicitly defer Home routing. Public Interactive activation can remain deferred in either case.

4. **Major — Independent microphone policy monitoring needs ownership rules that survive coordinator epoch changes.**
   Affected scope: `interactive_20261102_plan.md:49`, lines 49–54.

   The current monitor polls only while `runAuthorized` is true, as the gap analysis correctly states. However, removing that polling condition or adding callback registration alone is insufficient. Existing `explanation-policy.ts:18`, lines 18–39, discards both denial and failure results when the coordinator epoch changes. Existing `explanation.ts:489`, lines 489–493, changes that epoch on Pause/Stop; proposed repeated onset will also invalidate teaching ownership. A still-live capture can therefore outlive the identity against which its policy request was issued.

   The plan does not decide whether those events immediately revoke capture, or whether capture has an independent generation against which an in-flight denial remains applicable. Without that decision, the declared four-second revocation bound is not established across control/onset races.

   **Required resolution:** Specify capture registration ownership, release/disposal behavior, authorization and revocation callbacks, and which events disarm capture versus merely invalidate teaching. Define stale-policy handling separately for teaching and each capture registration. Add a case that changes the coordinator epoch while a policy request is pending and proves the still-owned microphone is revoked within the bound without affecting a replacement registration.

5. **Major — Complete the file/action inventory and concrete verification mapping.**
   Affected scope: `interactive_20261102_plan.md:37`, lines 37–59 and 63–67.

   Several implementation surfaces remain unnamed: “its pure detector helper,” its detector/browser-port tests, “the existing Little Aven adapter,” and “matching web contracts.” Existing policy and Little Aven suites are relevant but are only covered by general verification language. This does not meet the standard’s explicit file/action inventory and per-file actionable-step requirements.

   **Required resolution:** Add one exact Create/Modify inventory covering helper, capture tests, controller, policy tests, integration tests, and affected contract files. Map each task to its specific test cases and stable checkpoint. Replace “as applicable” checks with the checks required for this pass and the explicit condition for any deferred build/route checks. This is one inventory finding; proposed file absence is not a separate defect.

Gate disposition: The current plan explicitly keeps the hook unmounted in public UI and prohibits public enablement without real S-VOICE evidence. That is consistent with an isolated feasibility candidate. The older I7 plan, lines 21–23, and approved F21 inventory, line 769, still gate the application adapter on mechanism evidence; creating an isolated prototype must not be reported as completed F21 production integration or a passed I7 gate.

Read receipt: Read the requested Codebase Details persona and implementation-readiness standard; root `AGENTS.md`, `AGENT.md`, and `CODEX.md`; both complete target documents; implementation-design lines 1–341, 475–733, and 739–826; complete I7 plan, voice-spike report, Gemini validation supplement, and November 2 Quiet verification report. Read the complete permitted production files: `explanation.ts`, `explanation-types.ts`, `retained-input.ts`, `LittleAvenExplanation.ts`, `useQuietFoundation.ts`, `useVoiceRecorder.ts`, and `explanation-policy.ts`; inspected both permitted test files, including their fixtures and injected ports.

`VOICE_ONSET`, capture-to-I2, the Interactive hook/capture port, and `registerCapture` were treated as proposed APIs. At inspection time, `explainer-policy.spec.ts` already referenced proposed `registerCapture`, while the production monitor returned only `authorize` and `dispose`. No tests, builds, provider calls, or writes were performed. Server capability and public UI advertisement claims were not independently source-verified because those files were outside the permitted reading list.
