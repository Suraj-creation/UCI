# Conversational Explainer — I5 execution plan

Date: 2026-11-01 (Asia/Calcutta). Scope: approved roadmap I5 only.
Continue on `explainer`; preserve I1–I4 and all earlier EGM artifacts. No commit,
push, deployment, runtime-setting change or production enablement is authorized.

References: [approved design](conversational_explainer_implementation_design_v1.md),
[I4 handoff](conversational_explainer_i4_implementation.md).

1. Make automatic Little Aven lookup distinguish existing, absent, unsupported
   and failed results. Fail closed on real lookup/hydration errors, use the
   immediate tutor parent for nested lookup, and fence delayed work on scope,
   session, activation and navigation changes. Preserve passive legacy opening.
2. On explicit gated cap activation, hydrate and reuse existing history or an
   ongoing/finished answer; otherwise submit one server-owned `explain` action.
   Coalesce repeated activation. Never generate from mount, restore or reopen.
3. Wire audio-experience questions through I2 retention/retirement/admission and
   the shared coordinator. Register exact displayed persisted answer receipts
   with I4 narration/playback. Keep default expansion textual and Quiet mic-free.
4. Wire explicit panel/back/tab destinations to supported return. Preserve
   pause, failure, current batch progress and Continue-only batch generation.
5. Run a small set of critical integration regressions and relevant existing
   checks; fresh focused source review, fixes, matching contracts and report.

I6 floating handoff, I7 Interactive/S-VOICE and I8 live teaching/audio/release
evaluation remain separate. Deterministic adapters cannot establish real audio,
microphone, teaching quality or production readiness.
