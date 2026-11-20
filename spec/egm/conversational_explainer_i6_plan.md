# Conversational Explainer — I6 execution plan

Date: 2026-11-01 (Asia/Calcutta). Scope: approved I6 only, on `explainer`.
Status: implementation, focused verification and source review complete; see
[I6 evidence and limitations](conversational_explainer_i6_implementation.md).
References: [approved design](conversational_explainer_implementation_design_v1.md),
[I5 handoff](conversational_explainer_i5_implementation.md).

1. Extend the optional tutor observer with scoped floating activation and explicit
   view handoff/dismissal. Preserve coordinator job/answer/narration/playback and
   checkpoint identity on view changes. Keep source replacement a new intent.
2. Connect the existing selection layer/window to those ports and the same I2
   admission/retirement boundary. Verify readiness after each await; preserve the
   original passage, immediate parent, stored anchor, scope and committed answer.
   Reuse a suitable answer/pending expansion instead of generating on promotion.
3. Supply floating displayed-answer receipts. Carry a unit anchor only when it
   comes from the existing authoritative rendered unit contract. Unverifiable or
   quote-only selections stay readable with an explicit narration limitation.
4. Add a few focused regressions for same-job handoff, stale callbacks/scope,
   duplicate prevention and required retirement; reuse I1–I5 checks and review
   the final slice. Update matching contracts and record actual evidence.

No redesign, new conversation/player owner, anchor migration, Interactive work,
production activation, commit, merge, push or deployment. Full live audio,
teaching quality and rollout evidence remain separate release gates.
