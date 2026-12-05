# Formal drafting intake and Overview & Goals checkpoint

Date: 2026-11-03 (Asia/Calcutta). Working branch: `work`. Intake HEAD: `690f71941c2723f718c84eb7d5e7d5e95bc2adc2`.

## Authorization and authoritative input

The owner selected Option 2, `egm-draft`, explicitly authorized formal-design drafting, and identified the conceptual baseline as commit `5f8616af0faa0cd411be270742f2790b50ab01e6` with SHA256 `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db`. The current [brief](../concepts_brief.md) matches that hash and the commit's exact bytes. The [alignment receipt](../owner_alignment.md) remains unchanged.

The owner's current message supplies EGM Step 1 consensus to ingest this exact predecessor and start drafting. Asking the same entry question again is unnecessary. It does not supply approval for each unwritten section or an architecture choice. This record supersedes the earlier workflow's pending handoff choice for current drafting state; it does not rewrite the historical receipt or evidence packet.

The approved direction remains AVEN as a coherent personal coworker with five pillars, one UCI responsibility authority, bounded specialist/capability execution, governed proactivity and trustworthy results. U2 remains the initial evaluation. A-G and GF-01 through GF-12 retain their existing evidence and closure status.

## Installed workflow and required artifacts

The installed `skills/egm-draft/SKILL.md`, its `references/design_doc.md`, Codex integration and shared execution instructions were inspected under `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0`. Actual file hashes are recorded in [verification](overview_validation.json); no installation update or native plugin qualification is claimed. Project instructions set `EGM artifact directory: spec/egm`, so the draft is [spec/egm/design_draft.md](../../design_draft.md). No file existed there before this step.

| Step | Required content or action | Current state |
| --- | --- | --- |
| 1 | Ingest explicit predecessor, verify state and obtain entry consensus | Complete from exact artifact verification and current owner authorization |
| 2 | Draft Overview, The Problem, Goals and Non-Goals using the actual template | Written; Overview & Goals owner approval pending |
| 3 | Draft Technical Plan, supported by repository investigation and owner architecture choices | Not started; requires Step 2 approval |
| 4 | Draft Alternatives Considered from the predecessor and actual decisions/evidence | Not started; no alternative is currently declared rejected or selected |
| 5 | Detailed Implementation Plan naming every intended file and rationale, without production code | Not started; this will be design documentation, not implementation authorization |
| 6 | Reconcile with predecessor, obtain any divergence/destination decisions, finalize and hand off to `egm-review` | Not started; no finalization or fresh-context formal review claimed |

The template also calls for open questions, critical user journeys, critical non-functional requirements and verification planning as the design is constructed. This initial section retains open questions; later sections will add their concrete contracts and journeys after the applicable gates. Future headings are not populated with placeholder implementations.

The skill requires section approval after each of Steps 2-5. It also requires the owner to choose when architecture has multiple defensible answers. This drafting stage therefore cannot produce a complete approved technical plan in one uninterrupted turn. The current stopping condition is review of Overview & Goals. Owner authorization to enter this workflow is honored without treating it as blanket approval of future sections.

## Repository observations and reuse candidates

This is an initial source map for framing the problem, not a selected architecture, exhaustive code audit or implementation inventory. Paths below are existing files; their read ranges and hashes are recorded in verification. Existing [architecture](../../../README.md), [verification](../../../VERIFICATION_REPORT.md) and [drift](../../../DRIFT_REPORT.md) are historical contracts, not newly passing runtime evidence.

| Existing seam and inspected scope | What can be carried into design investigation | Gap or qualification still required |
| --- | --- | --- |
| [Application service](../../../../deeptutor/app/service.py), `start_turn`, lines 112-162 | Scoped interactive admission and conditional submission reservation | Parent responsibility admission and cross-store guarantees are distinct; no store parity assumed |
| [Turn recovery](../../../../deeptutor/runtime/coordination/recovery.py), lines 45-101 | Turn/event persistence and worker-loss handling | Current path fails the turn; it does not itself safely resume an outcome across attempts |
| [MCP manager](../../../../deeptutor/services/mcp/manager.py), selected execute/retry/content branches; [ToolResult](../../../../deeptutor/core/tool_protocol.py), defaults | Existing provider adapters and tool mounting boundaries | Effect certainty, retry qualification and error mapping need explicit responsibility-level treatment |
| [Partner runner](../../../../deeptutor/services/partners/runtime.py), lines 378-418 and engine import; [cron executor](../../../../deeptutor/services/cron/executor.py), selected dispatch/history branches | Existing channels, owner restoration, schedules and direct-engine execution | Preserve primary/backup attempts; integrate every supported admission path; separate occurrence, attempt and delivery |
| [Subagent contract](../../../../deeptutor/services/subagent/base.py), `consult` | Backend invocation, session continuity and streamed contributions | This interface alone does not establish inherited authority, parent budget or output verification |
| [Memory store](../../../../deeptutor/services/memory/store.py), `_lock_for`, lines 319-325 | Existing scoped memory and per-process write exclusion seam | Background writers need a qualified concurrency/correction/deletion discipline, not a task ledger in memory |
| [Sandbox configuration](../../../../deeptutor/services/sandbox/config.py), full file | Existing sidecar/bwrap/subprocess selection and declared isolation distinctions | Configuration or local shell availability does not qualify a persistent computer, enforcement or tenant isolation |
| [Task Board router](../../../../deeptutor/api/routers/task_board.py), overview/read handler | Existing independent planning surface with account/workspace/conversation associations | Manual card state cannot become external-result certification or silently activate old work |

Reuse is a candidate supported by existing interfaces, not a claim these components already satisfy the approved contracts unchanged. New logical responsibility/assignment/attempt/effect/assurance records and enforcement behavior are required by the concept; whether they extend existing storage/runtime or justify new infrastructure remains an owner decision after technical investigation. No new service, database, queue, execution vendor or host topology is selected here.

## Evidence classification and preserved obligations

- **Confirmed owner decisions:** exact concept approval, Option 2 drafting selection, UCI authority, five pillars, retained foundations, U2 and A-G, and design-only scope.
- **Fresh source observations:** the bounded local branches above, checked against current files; static only. No application imports, builds, workload effects or deployments are used for this intake.
- **Retained evidence:** [source study](../source_study.md), pinned upstream metadata and the two focused refinement reviews at their recorded input versions. This step does not repeat upstream research or represent those reviews as new checks of the formal draft.
- **Proposed contracts:** lifecycle, inherited envelopes, qualified execution, durable dispatch/reconciliation, proactivity, assurance and interfaces from the approved brief and supporting requirements; acceptance does not establish current implementation.
- **Open decisions:** U1-U7 and the three alternatives remain explicit. No comparative runtime result establishes a winner. The skill's Alternatives section will record actual outcomes, not fabricate rejection reasons for options still under evaluation.

[Traceability](../requirements_traceability.md) retains all ten capability groups, five refinements/pillars and twelve summarized historical GF obligations. The reported six historical reviewers, 37 Major findings and four/two split remain qualified historical evidence; raw historical reports remain unavailable. Current focused review dispositions are not independent closure of those findings. All [A-G](../acceptance_plan.md) scenarios and twenty [LOCAL-W checks](../u2_workload_decision.md) remain specified rather than executed.

## Next gate

Review [Overview & Goals](../../design_draft.md). Approval permits moving to Technical Plan drafting and its necessary owner decision gates; it does not select storage, topology or an execution alternative and does not authorize implementation. Requested revisions stay in Step 2. The approved concept and earlier packet remain byte-identical, with this new drafting record carrying current workflow state.
