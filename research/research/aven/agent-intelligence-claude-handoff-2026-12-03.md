# Claude Code handoff · AVEN adaptive learning intelligence

**Remote starting point** — `Suraj-creation/UCI`, branch `work`, at the commit that publishes the [research connection design and implementation plan](research-connection-design-and-plan-2026-12-03.md). The design traces `adf2296d193003b5b90dda3ebd6453aeca6114d1`. The [ten-part investigation](agent-intelligence-investigation-2026-12-02.md) traces the earlier product commit `c868a90480569c7983792dad2afa0230ddb99c46`.

**Current assignment** — Codex completed the research and design in the original session. The owner asked Claude Code to implement the first bounded slice from that plan. Begin with the fixture-backed journey below and return the candidate for review.

## The experience the owner wants

A learner should be able to start from what they understand today, approach any field, and choose how far to take it. Someone learning a concept for the first time might want an everyday example. The same person may already understand the mathematics and want to examine a research paper's assumptions. The system should let them move between those representations, correct its assumptions, and continue later with their questions intact. Prior attainment in one subject is weak evidence about their needs in another.

The owner calls this “always live.” In product terms that means the learner can return to the same goal, work and sources across Chat, Step by step, Quiet and Interactive. Listening in Quiet is evidence that an explanation was delivered. It takes a different observation, such as applying the concept to an unfamiliar example, to support a claim about understanding. A learner asking for greater depth should be able to override an earlier preference immediately.

Consider a learner studying shortest paths who wonders how a navigation system handles roads whose travel times change. A useful intervention is one optional, source-backed connection between the textbook assumption and a real routing study. The learner chooses whether to commission it. While they continue studying, Coworker can hold the accepted task. On return they see the original question, the finding, the supporting passage and the limits of the comparison. They can request the formal treatment, add an edited insight to an existing note, or leave the thread there. This is a proposed journey and a useful acceptance scenario.

## How to read the code

1. Start with the [project guide](../../../AGENT.md), the [existing architecture handoff](personal-agent-architecture-claude-handoff.md) and the [capability status register](implementation-status.md). Record the fetched SHA. Reconcile any newer commits with the audited baseline and distinguish shipped, pilot, fixture, proposed and unverified behavior.
2. Follow a single native turn through [the home mode picker](../../../web/components/chat/home/LearningModePicker.tsx), [turn admission, subscription and cancellation](../../../deeptutor/app/service.py), [execution](../../../deeptutor/services/session/turns/executor.py) and [capability dispatch](../../../deeptutor/runtime/orchestrator.py). Identify the owner of the source message, its revision and the UI return destination in each mode.
3. Trace [research decomposition and report synthesis](../../../deeptutor/agents/research/pipeline.py), [responsibility admission and ownership](../../../deeptutor/services/responsibility/owner.py), [worker handoff](../../../deeptutor/services/responsibility/handoff.py) and the [release qualification](../../../spec/egm/personal-learning-agent/implementation/WORK_MERGE_QUALIFICATION_2026-12-02.md). Distinguish accepting tracking, admitting executable work, generating a draft, verifying evidence and delivering a receipt.
4. Trace the [external backend contract](../../../deeptutor/services/subagent/base.py), [backend registry](../../../deeptutor/services/subagent/registry.py), [turn binding](../../../deeptutor/capabilities/subagent/binding.py) and [native session mapping](../../../deeptutor/services/subagent/sessions.py). Verify which context fields actually reach each runtime. Read the report's provider comparison before proposing account or billing UX.

## Architecture intent that should survive implementation

| Responsibility | Intended owner and reason |
|---|---|
| Immediate assistance | The existing mode's tutor owns the conversation and represents an answer appropriately for text, narration or voice follow-up. |
| Continuity and consent | Personal Agent/Coworker exposes goals, offers, accepted work and original results. The learner can inspect, correct, decline and revoke. Reuse canonical records across surfaces. |
| Orchestration | One small coordination layer reads authorized, revision-bound evidence. It can answer directly, offer help, select a reusable specialist, or assemble a temporary bounded assignment. Deterministic permissions and budgets constrain model decisions. Idle learners should generate no background model inference. |
| Long-running work | The existing responsibility owner admits a versioned task, fences attempts, records cancellation and verifies a result or partial outcome. A vendor session ID is insufficient for recovery. |
| Knowledge | Mastery keeps evidence of demonstrated understanding. Notes hold learner-editable concept explanations and references. Governed memory holds approved durable facts. Carry a scoped view into a task and preserve the authority of each original store. |
| External intelligence | Prefer a native specialist where sufficient. An approved per-user host, supported provider API or qualified gateway can supply another executor. AVEN owns educational context, grants, output schema and return destination. Adapter and prompt versions can evolve independently. |

Hundreds of specialties can be useful as searchable, tested definitions. A temporary specialist inherits a narrow objective, selected evidence, the parent's remaining budget, permitted tools, output contract and deadline. Add a child only when the question warrants the work. A successful definition can be reviewed and promoted. Duplication of the learner's private memory, standing permissions or always-running processes would undermine this design.

## Claude Code implementation assignment

Implement **one learner-requested research connection from any of the four home learning modes, with exact return after the initiating client closes**. Use the [implementation order and acceptance cases](research-connection-design-and-plan-2026-12-03.md#implementation-order). Start a candidate branch or the cloud session's task branch from the handoff commit. Record the base and candidate SHAs so the owner can review the diff against `work`.

- Reuse the scoped conversation source, private responsibility owner, original receipt and exact-revision return. Keep one explicit approval with editable public keywords, optional goal, explanation depth and displayed destinations. A fresh browser must recover the same job and focus the original question on the approved branch.
- Use the native scientific research primitive for one bounded abstract lookup and the existing tool-free model port for draft and verification. Give each published material claim a versioned paper, a verified excerpt and a limitation. Enforce the origin, permission, time, dispatch and retention contracts at the owner boundary.
- Use synthetic accounts and fixture providers for implementation and packaged tests. Demonstrate all four modes, denied scope, unchanged legacy behavior, idempotent recovery, worker loss, source withdrawal, cancellation, and valid citations with both weak and conflicting evidence. Record exact passing, failing and unrun cases. Report local or cloud limitations by their actual host, storage, browser and provider.
- Keep the pilot flag off by default. The approved implementation scope is manual, adult-pilot-capable and fixture-backed. The [owner decisions](research-connection-design-and-plan-2026-12-03.md#pilot-defaults-and-owner-decisions) govern real learner data, provider spend and broader rollout. The personal CLI adapters and remote Hermes belong to a later qualification.
- Return the candidate commit and evidence for independent review against `work`. Integration follows that review. Update the matched contracts with the implemented behavior and leave broader B5, cross-store governance and device qualifications at their evidenced status.

### Paste into Claude Code

> Implement the first Research connection slice for AVEN in `Suraj-creation/UCI`. Start your candidate branch from the `work` commit containing this updated handoff. Read `AGENT.md`, this handoff and `research/research/aven/research-connection-design-and-plan-2026-12-03.md`. Follow the implementation order and acceptance matrix. Work with synthetic accounts and fixture providers. Return the candidate SHA, tests run, evidence and remaining gaps for review against `work`.

## Sequence after the first implementation

1. Review the fixture-backed native research candidate and exact return. Then qualify a named live source under the owner's approved account and data scope. A wrong source or missing locator must produce a visible incomplete result.
2. Add editable concept-note revisions with source lineage, deduplication and learner correction. Resolve cross-store withdrawal and restore for every retained copy.
3. Add per-concept representation choices grounded in explicit preferences and demonstrated evidence. Evaluate accessibility, mistaken inferences and delayed transfer with consenting learners.
4. Qualify one authorized external runtime against the same task contract. Include logout, expiry, stop, timeout, late results, lost host and provider-version changes.
5. Broaden the specialist catalog after measuring when delegation beats a simple tutor answer. Bound concurrency, recursion and aggregate spending independently of catalog size.

## Evidence to carry forward

The design checkpoint includes 165 passing responsibility tests with 3 skips and 18 passing native research primitive tests with their normal fixtures. These are baseline checks. The earlier investigation records 210 focused local regression checks and 79 adapter checks with overlapping coverage. The configured Azure study review has separate live evidence on synthetic material. Four-worker Chat replay, the single-owner responsibility pilot, a same-host managed worker and physical Windows handback are distinct qualifications. S6.1 handback on the required Windows build was open at the audited revision. Check current receipts before changing any status. The [longer roadmap](agent-intelligence-investigation-2026-12-02.md#roadmap) remains the reference for the wider vision.
