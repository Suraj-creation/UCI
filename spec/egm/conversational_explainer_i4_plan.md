# Conversational Explainer — I4 plan and execution ledger

Date: 2026-10-31. Branch: `explainer`. Authority: owner's explicit I4 request.
Specification: [approved design](conversational_explainer_implementation_design_v1.md),
sections 4–6, policy revocation, T5/T6/T8 and the I4 task row. I1–I3 artifacts
remain historical records; no new conversation store or coordinator is planned.

## Execution order

1. **S-NARRATE proof first.** Implement the smallest admitted derived execution
   through existing reservation/lease/event ownership, using a fake completion
   adapter. Prove no canonical history, ancestry, preference, lesson-marker or
   dependency mutations on success, incomplete completion, failure, cancellation
   and worker-loss recovery. Prove authoritative purpose isolation for direct,
   session, active-turn and failed-turn projection consumers, including reconnect
   without SESSION. Record actual results before Quiet foundation integration.
2. **Strict narration speech.** Add nonlossy spoken-prose preparation, bounded
   whole synthesis, a receipt and an authorized result-reference voice endpoint.
   Preserve ordinary TTS. Only one rewrite is permitted; reject unknown/truncated
   completion and unsupported content rather than synthesizing a cleaned prefix.
3. **Quiet foundation.** Add default-false flags/capabilities, explicit mode on
   ordinary lesson-start requests, concise gated lesson presentation and an
   injected sequential renderer→narration→strict synthesis→playback path using
   the existing coordinator. Shared playback arbitrates ordinary reading and
   teaching, verifies receipt/audio identity and whole played-range coverage.
   Fresh policy checks/revocation pause conservatively. No recorder is created.
4. **Review and verification.** Run targeted real-store/runtime proof, API/strict
   speech, model/bridge/rendered compatibility tests, canonical exports, dependency
   checks, type/lint/localization. Obtain fresh independent review. Report actual
   evidence and unrun live-media/provider gates without enabling a feature.

## Preflight interface scan

| Tasks / shared interface | Producer → consumer | Ruling |
| --- | --- | --- |
| 1 / 2 | Authorized immutable derived RESULT → strict voice route | Agree result/target/script identities before voice adapter integration |
| 1 / 3 | Typed request, durable execution purpose, recovery → web derived consumer | Backend canonical models own wire shape; regenerate, do not hand-edit types |
| 2 / 3 | Receipt envelope → decoded-audio verification and coverage | SHA-256 and exact target/narration identities required before playback |
| 3 / existing I1–I3 | Flags, explicit mode, renderer receipt → one coordinator | Reuse retention, admission, CAS and latest-input authority; no competing loop |
| 1 internal consistency | Real lifecycle plus fake completion proof | No normal executor history/system-seed path may run for derived execution |
| 2 internal consistency | Complete spoken script and strict synthesis | No lossy normalization, segmentation or invented completion receipt |
| 3 internal consistency | Internal gates versus feature enablement | Ruling: implement default-off gated code and fixture evidence; never turn flags on in user settings or environment |
| 4 internal consistency | Deterministic versus physical media evidence | Report separately; no acoustic/provider quality claim from fake audio |

Ruling: continue in the user's existing `explainer` workspace to preserve its
uncommitted prerequisite implementation. Creating a clean checkout would omit
the authorized I1–I3 state. No merge, commit or push is needed for this task.

## Status

- Task 1: complete — 14 initial proof tests independently rerun by root in
  4.26 seconds before foundation integration; expanded adversarial tests and
  independent backend review subsequently passed.
- Tasks 2–3: complete — strict narration and the default-off Home Quiet path,
  with an actual two-concept rendered integration and I1–I3 compatibility.
- Task 4: complete — 698 backend and 1,447 Node tests; 27 rendered/pure suites
  with 241 tests; final focused 6 suites / 25 tests after cleanup; types,
  generated contracts, dependency checks, lint and localization passed.

The [implementation report](conversational_explainer_i4_implementation.md)
records exact changes, commands, review resolutions and unrun live-media gates.

Later cap/thread expansion, floating handoff, microphone/Interactive behavior,
teaching evaluation and rollout remain I5–I8 and are out of scope.
