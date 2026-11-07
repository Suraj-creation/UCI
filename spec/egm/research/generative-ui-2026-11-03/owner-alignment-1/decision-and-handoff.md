# Owner alignment and conditional technical handoff

Date: 2026-11-03 (Asia/Calcutta). Branch: `openui`; HEAD: `7addfd359c540fe82609612c9ca025414ced974a`. This records the owner's latest chat decision. It is an ideation-stage decision record and handoff proposal, not a formal design or an instruction to start one.

## Decision now recorded

The owner aligns with the [paper lifecycle](../architecture-walkthrough-1/paper-walkthrough.md), its ownership flow, Q1–Q3 as the first priorities, and the continued unresolved status of Q4–Q7 and all 27 findings. Recursion termination remains a documentation-only architecture case. Markdown remains the default product experience; educational benefit is neither established nor an objective of this case.

The strategic direction is richer, inspectable representations inside the existing learning conversation. DeepTutor retains authority over conversation, sources, ordinary explanations, permissions, persistence and learning state. A representation is a validated, bounded and recoverable extension.

Three owner-aligned requirements govern any later proposal:

1. **Ordinary answer first.** Every essential explanation must remain in the ordinary answer. If a safe supplemental representation cannot accompany it, preserve the answer and omit the view.
2. **Presentation grants no action authority.** Inspecting, focusing and comparing cannot grade, change mastery, advance lessons, execute code or change authoritative learning state.
3. **Need before framework.** No OpenUI Lang, A2UI or CopilotKit selection now. Revisit only a demonstrated requirement that native capabilities cannot meet cleanly; libraries do not transfer DeepTutor's ownership duties.

Alignment approves this direction and paper model. It does not prove mechanisms feasible, close findings or select another EGM stage. Earlier pending-alignment wording remains preserved as history; this record and the [active brief](../concept-refinement-1/concepts_brief.md) supply the current status.

## Proposed next-stage contract — not authorized

**Named objective:** Determine whether Q1–Q3 admit a source-supported technical design within the existing DeepTutor ownership boundaries, without changing Home source/unit semantics. A conclusion of insufficient evidence or infeasibility is an acceptable result.

**Finite scope:** One immutable, supplemental two-subject/three-row comparison in Little Aven ordinary-text/SQLite context, using the existing request, runtime, question, source, journal and history owners. Study only the named owners in the [evidence map](../architecture-walkthrough-1/evidence-and-decisions.md) and directly necessary contracts/call sites. No new service, store or general abstraction is presumed.

**Proposed effort cap:** At most two hours of active repository investigation and drafting in total, including one initial authoring pass and at most one owner-requested revision. Waiting for owner input does not consume that cap. At the cap, report what remains unresolved and stop; additional passes, broad research or fresh reviews need a separate scope decision. This cap is proposed for the future stage, not retroactively applied to previous research.

The three proof dossiers would cover:

| Question | Required paper evidence and decision |
| --- | --- |
| Q1 — complete answer and acceptance | Trace current assembly, unit calculation, message linking, journal flush and terminal publication. Specify the proposed acceptance point and crash/retry/cancellation cases. Show how a failed optional view preserves the complete ordinary answer before source/unit identities settle. Do not assume atomicity across currently separate operations. |
| Q2 — permitted proposal and projection | Compare a narrow presentation-only exception with a bounded answer adapter against the existing selected-text isolation. Identify admission, server binding, semantic checks and safe projection before any public invocation/result/error. Do not treat schema validity, model labels or reader capability as authorization. |
| Q3 — bounded reconstruction | Trace canonical and legacy reads; propose finite query, byte and history windows plus expected-versus-supplied completeness. Recover accepted data independently of trace visibility. A named metadata key or per-preview cap alone does not prove bounded complete history. |

**Proof-oriented output:** A feature-specific future `spec/egm/generative-ui-technical/design_draft.md`, with one dossier per question, source locations, retained owner, proposed mechanism, counterexample/failure analysis, and unresolved assumptions. Label each conclusion as source-supported on paper, conditional, infeasible within scope, or insufficient evidence. Static reasoning cannot establish runtime correctness, performance, security qualification or educational value. No dossier or finding becomes verified merely because it is written in the draft.

Use the [active Generative UI brief](../concept-refinement-1/concepts_brief.md) as explicit intake, together with the paper, evidence map, validation, owner decision and this record. Do not implicitly ingest or overwrite the separate Explainer `spec/egm/concepts_brief.md` or `spec/egm/design_draft.md`. The future output directory/file has not been created. Keep all 27 original IDs and severities in the draft's obligation register; Q4–Q7 remain open dependencies even though they are not this pass's design targets. Feasibility on Q1–Q3 would not establish whole-feature readiness.

## Stop conditions and excluded authority

Stop and return to the owner if the proposed solution needs a new runtime/store, general-purpose composition/action system, changed Home source/unit semantics, relaxed selected-text isolation without a defensible narrow boundary, incomplete ordinary text, or unbounded history reconstruction. The same applies if the effort cap is reached, runtime evidence is necessary to settle a question, or no useful unresolved technical objective remains. Record the limitation rather than inventing a workaround or expanding scope.

No prototype code, dependencies, application/provider model calls, demos, experiments, implementation, RFC, deployment, publication, commit or push is authorized. Audio-led contexts, arbitrary composition, code execution, assessment and lesson-progression changes remain excluded. Product need and later evaluation/implementation retain their separate evidence and approval gates. No new Goldfish review is requested or claimed.

## Separate owner choice

Choose the bounded Q1–Q3 `/egm-draft` above, request a revision to this handoff, or keep the aligned brief for later. No choice is inferred from conditional support. RFC publication remains excluded by the current instructions.

The [EGM Brainstorm workflow](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-brainstorm/SKILL.md), Step 4, requires: “Once approved, present the standardized handoff choices”. The owner also expressly withheld automatic handoff authorization. This document makes the proposed choice reviewable; it does not invoke `/egm-draft`.

The unchanged [27-finding ledger](../concept-refinement-1/finding-dispositions.md), [source/priorities map](../architecture-walkthrough-1/evidence-and-decisions.md), raw reports and frozen evidence retain their original status and severities. [Preservation checks](verification-results.json) cover documentation integrity only.
