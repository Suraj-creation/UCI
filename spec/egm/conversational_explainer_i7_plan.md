# Conversational Explainer — I7 execution plan

Date: 2026-11-01 (Asia/Calcutta). Scope: approved I7 only, on `explainer`.
Reference: [approved design, section 8 and I7](conversational_explainer_implementation_design_v1.md),
[completed I6](conversational_explainer_i6_implementation.md).
Status: prerequisite investigation and bounded F22 complete; F21/Interactive
integration blocked by the unpassed S-VOICE gate. See [actual implementation
evidence](conversational_explainer_i7_implementation.md) and
[live prerequisite results](conversational_explainer_i7_voice_spike.md).

1. Inspect existing voice transport, shared ownership/admission/retirement and
   release gates. Probe actual OS/device inventory and installed candidate browser
   API availability without requesting capture, changing providers or flags.
2. Record S-VOICE evidence separately from simulated tests. Physical headset,
   learner speech, configured provider and output/loopback measurements are
   prerequisites for the live matrix. API presence cannot pass this gate.
3. Complete the independently verifiable F22 cancellation seam in the existing
   ordinary recorder: cancel permission/capture/transcription, release resources,
   suppress obsolete callbacks and preserve explicit retry and ordinary dictation.
   Add only focused lifecycle regressions and reuse the existing gate/Quiet tests.
4. Implement F21 onset/capture integration only after S-VOICE selects a mechanism
   with passing real evidence. Until then, leave the adapter, Interactive UI and
   activation unavailable. Do not add a VAD dependency or another tutor/player.
5. Review the bounded changes, update matching contracts and report actual checks,
   unverified requirements and the gate status. Preserve historical EGM artifacts.

No I8 work, production activation, provider replacement, commit, merge, push or
deployment. A blocked live gate means I7 remains partial, not release-ready.
