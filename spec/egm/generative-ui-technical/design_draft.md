# Controlled comparison: bounded Q1–Q3 technical feasibility

* **Author:** Codex
* **Date:** 2026-11-03 (Asia/Calcutta)
* **Status:** Overview & Goals, Q1–Q3 Technical Plan and Alternatives Considered approved without revision as documentation; both comparisons remain unresolved/unselected. Q1/Q2 remain conditional, Q3 remains insufficiently established, and all 27 findings remain Open. Q4–Q7 remain mandatory and Open. Work is stopped at the owner's explicit approval boundary; no subsequent section, recommendation or implementation plan is authorized.
* **Source:** `openui`, HEAD `7addfd359c540fe82609612c9ca025414ced974a`; application baseline `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.
* **Authority:** The bounded `/egm-draft` follows the [agreed contract](../research/generative-ui-2026-11-03/owner-alignment-1/decision-and-handoff.md). The [Technical Plan approval](technical-plan-owner-approval.md), its seven requirements and prior section instructions remain unchanged. The latest [Alternatives owner approval](alternatives-owner-approval.md) accepts the unselected comparison and requires administrative recording and stopping only. Historical review requests inside approved bodies record earlier checkpoints; no further approval question, mechanism, stage or executable work is authorized.

## Overview

Determine whether Q1–Q3 can be addressed within DeepTutor's existing ownership boundaries: complete ordinary answers and durable acceptance; permitted proposals and safe public projection; bounded, complete history reconstruction. The useful output is a source-backed feasibility argument or a documented limit before further product investment. This is not a design for an independent teaching system.

Recursion termination supplies one documentation-only architecture case: a learner requests a comparison between an original decrementing function and its matched zero-guard version. Retain two subjects and three inspection rows from the existing paper example. No code is executed. The example assumes a finished, authorized Home source already contains the complete worked material. That is a paper precondition, not a new qualification rule proved by this draft.

The support boundary remains Little Aven ordinary-text conversation with SQLite. Home remains the authoritative source and return surface. Existing conversation, explanation, question, admission, source, journal and session-store owners retain authority. Markdown remains the default product experience. The [validation research](../research/generative-ui-2026-11-03/recursion-validation-1/recommendation.md) establishes neither local baseline failure nor row-focus benefit; this stage does not investigate educational value.

Three requirements are fixed by owner alignment:

1. Preserve the complete ordinary answer. Essential explanation cannot live only in the optional view. If both cannot be produced safely, retain the answer and omit the view.
2. Presentation creates no action authority. Inspect, focus and compare cannot grade, change mastery, advance lessons, execute code or mutate authoritative learning state.
3. Establish architectural need before framework choice. DeepTutor retains its contracts, permissions, persistence and history duties. No OpenUI Lang, A2UI or CopilotKit selection is made.

## The Problem

Existing ownership is reusable, but the repository does not establish a complete accepted-comparison lifecycle. The [paper walkthrough and evidence map](../research/generative-ui-2026-11-03/architecture-walkthrough-1/evidence-and-decisions.md) identify the gaps; these source windows were re-read for this section:

| Question | Demonstrated current behavior | Unresolved technical problem |
| --- | --- | --- |
| Q1 — complete answer and acceptance | [Answer capture](../../../deeptutor/services/session/_turn_runtime_shared.py), 41–48 and 124–135, assembles qualifying ordinary content. [Finalization](../../../deeptutor/services/session/turns/executor.py), 1085–1114 and 1161–1316, calculates units over final text, inserts/links the message, flushes events and publishes terminal identity/status. | Tool-result content is not automatically ordinary answer text. Separate visible operations do not establish an atomic comparison/message/terminal transaction. A validated proposal is not a durably accepted view. |
| Q2 — permitted proposal and projection | [Admission](../../../deeptutor/services/session/turns/request_preparer.py), 181–192, forces selected-text requests to chat with empty requested tools. [Execution](../../../deeptutor/services/session/turns/executor.py), 965–980, supplies empty requested and built-in allowlists. [Dispatch](../../../deeptutor/runtime/agentic/tool_dispatch.py), 192–243, can publish invocation arguments before its later rejection check. | No approved comparison channel or permission follows from renderer capability. A presentation-only exception or bounded answer adapter needs explicit justification; final-result validation alone cannot protect an earlier public invocation. These assignments are source evidence, not a dynamic audit of all tool paths. |
| Q3 — bounded reconstruction | [SQLite reads](../../../deeptutor/services/session/sqlite_store.py), 2816–2876 and 2920–2953, select compact previews but load all session messages and visit linked turns. [Preview policy](../../../deeptutor/services/session/event_preview.py), 14–61, names current question-card channels and bounds each preview. | Per-preview bounds do not bound whole-session query or payload work. No accepted-comparison completeness/read contract independent of trace disclosure is established. Canonical and legacy message histories both remain relevant. |

These are reasons to investigate Q1–Q3, not proof that a new runtime, store, framework or general composition system is needed. A source/unit identity is not proof of semantic entailment; a paper lifecycle is not proof of runtime behavior. The strongest reason to stop is that a safe optional view may require disproportionate changes while ordinary text already serves the case.

## Goals

Produce one paper dossier per question, each with source locations, retained owner, candidate mechanism, failure/counterexample analysis, unresolved assumptions and an explicit conclusion. No mechanism is selected by this Overview & Goals section.

| Dossier | Required argument before a positive paper conclusion |
| --- | --- |
| Q1 | Explain when data becomes accepted, how every substantive comparison fact remains in the ordinary answer before its source/unit identity settles, and how message linkage, journal durability and terminal status agree. Account for partial persistence, retry, cancellation and late completion without changing settled Home text or spans. Do not rely on a model repeating every cell or on unsupported atomicity. |
| Q2 | Compare the bounded proposal-channel choices against selected-text isolation. Trace server-owned eligibility, authenticated source binding, semantic validation and every public form, including invocation and error paths. Demonstrate that optional presentation adds no grading, progression, execution or mutation permission. |
| Q3 | Specify finite query, byte and history windows and expected-versus-supplied accepted-part completeness. Explain visible/current retrieval and explicit older retrieval from existing canonical ownership, preserving legacy readability. A metadata key, a row limit or replaying the full trace is not a sufficient bound. |

Use four conclusion labels: **source-supported on paper** for an argument whose required mechanisms and boundary reasoning are supported; **conditional** when a named assumption remains; **infeasible within scope** when it requires a forbidden change; **insufficient evidence** when static inspection cannot settle it. Describe current capabilities separately from proposed additions under every label. None means implemented, tested, secure, performant or educationally effective.

Carry every finding into an obligation register without closing or regrading it. Keep Q4–Q7 as dependencies. Feasibility on Q1–Q3 alone cannot establish feature readiness. If alternatives have more than one defensible mechanism, leave the architecture choice to the owner through the installed draft workflow.

## Non-Goals

No production or prototype code, pseudocode implementation, dependency installation, application/provider model calls, demos, experiments, tests/builds, runtime/database use, RFC, deployment, publication, commit or push. Static file, reference, hash and Git checks verify documentation only.

Exclude audio-led contexts, other stores/surfaces, arbitrary component composition, code execution, assessment authority, lesson progression and domain mutations. Do not change Home's source/unit semantics, invent unit IDs, rewrite historical evidence, add another conversation store or introduce general action dispatch. Do not qualify a rendering framework or attempt to prove learner benefit. A detailed implementation plan and release authorization are outside this bounded feasibility pass.

## Technical Plan (Architecture)

The owner approved Overview & Goals without revision and authorized this section only. The comparisons below are unselected design candidates, not changes to the application. **Verified** describes inspected source behavior; **proposed** describes a missing mechanism; **conditional** names the assumptions needed for that mechanism. No runtime, model or learner result is inferred.

### Ownership and proposed data flow

Keep the paper's distinct identities: Home source `H`, originating child turn `T`, its ordinary saved answer `A`, and the optional immutable comparison `B`. These letters are illustrative, not IDs supplied to an API. A row is never a Home unit or a learning-state target.

```mermaid
flowchart TD
  H["Existing Home source H"] --> T["Existing Little Aven admission and turn T"]
  T --> F["Existing answer assembly and finalization"]
  F --> A["Existing saved ordinary answer A"]
  A --> M["Existing Markdown reading path"]
  T -. "Q2: optional proposal channel" .-> V["Proposed eligibility and bounded validation"]
  F -. "Q2: possible answer adapter" .-> V
  V -. "Candidate, not ready" .-> C["Q1: proposed acceptance policy"]
  A -. "Exact answer identity and coverage" .-> C
  C -. "Canonical journal plus completion checks" .-> R["Q3: proposed bounded read projection"]
  R -.-> B["Optional native view; Q4-Q7 still open"]
```

Solid paths retain existing owners. Dashed paths are proposed; the two routes into validation are alternatives. The diagram does not assert atomic finalization, a completed read API or a selected renderer. No new runtime, service, conversation database or composition language is introduced.

### Q1 dossier — ordinary answer, acceptance and durability

**Verified source capabilities.** [Capture and assembly](../../../deeptutor/services/session/_turn_runtime_shared.py), 41–48 and 124–135, retain qualifying ordinary content, excluding retracted rounds. [Finalization](../../../deeptutor/services/session/turns/executor.py), 1161–1316, applies the existing text repair, calculates units, inserts the assistant message, links it, flushes the prefix, transitions status, then publishes DONE. A tool-result string is not automatically part of `A`.

[SQLite](../../../deeptutor/services/session/sqlite_store.py), 1990–2079, commits an event batch with fencing-token and sequence-conflict checks; replaying matching content at the same sequence is supported. Message insertion (2310–2376), message linking (2127–2145) and terminal transition (1893–1939) have separate transactions. Linking returns a Boolean; the executor's call at 1258 does not inspect it. Message insertion itself has no completion-idempotency key in this inspected method. These facts prevent treating the existing calls as an atomic or universally idempotent finalizer.

[Lifecycle publication](../../../deeptutor/services/session/turns/lifecycle.py), 657–704, calls the coordinator before its local persistence/subscriber steps; 725–797 serializes pending-prefix flushing. The executor pre-flushes before terminal transition, but an arbitrary live proposal or ACK is not a SQLite acceptance receipt. Current [outcome resolution](../../../deeptutor/services/session/_turn_runtime_shared.py), 63–86, can default missing/unknown DONE status to completed. Completed status alone is not a comparison-validity certificate.

**Required acceptance argument.** Both candidates below need a server-owned, immutable acceptance declaration in the existing canonical journal, bound to the exact stored `T`/`A` and source revision. It must distinguish an accepted comparison from a candidate and from no accepted comparison. No event name, DTO or manifest location is selected here.

The declaration cannot substitute for evidence that every displayed claim is complete in `A`. One possible restricted witness is an exact, ordered mapping from the ordinary table's subjects, rows, cells, code and qualifications to the view. Unordered string membership would not establish that mapping: swapping two cells can change the meaning while retaining every word. A bounded recognizer/validator and qualification rules do not exist for this case. This remains an explicit assumption, not a semantic proof. No model-based equivalence checker is introduced.

Use the exact final ordinary text after existing repair. All substantive content must already be present before its identity/spans settle; a verifier may subsequently check frozen `A` but cannot amend it. If coverage cannot be established, omit `B`; do not rewrite `A`, force a poorer explanation, ask the model to repeat missing facts merely for the UI, or append fallback after units settle. The child's answer and the unchanged Home source retain separate identities and provenance.

| Unselected candidate | Mechanism and retained owner | Trade-off and failure condition |
| --- | --- | --- |
| Guarded sequential acceptance | Executor/lifecycle retain their sequence. After `A` is saved and its exact turn link is confirmed, persist the accepted declaration/payload under the current fenced event owner. A proposed reader promotes it only when stored completion, link, revision, coverage and authorization agree in a coherent read. | Reuses separate existing operations and tolerates gaps by withholding the optional view. Requires a precise reader predicate, duplicate-completion handling and crash reconciliation. Fails if a live event, unchecked link result or status default is treated as sufficient, or an optional failure escapes into ordinary-answer finalization. |
| SQLite-owned atomic finalization | A new optional operation inside the existing SQLite store would commit `A`, its turn link, accepted journal records and terminal outcome together, returning actual persisted identity. Executor/lifecycle would still own sequencing and publication. | Reduces partial visibility inside that transaction, but requires a new store capability and coordination with buffered/coordinator event sequence ownership. It is not a transaction obtained by calling the existing async methods together. Fails without fenced/idempotent retry semantics or if an invalid optional payload rolls back the answer without a safe ordinary-only completion path. |

Neither candidate permits mounting to write, repair or finalize history. An atomic candidate does not imply a new store, but its operation, fallback behavior and sequence handoff are unimplemented. The sequential candidate must tolerate an unavailable optional view instead of silently repairing records from the browser.

| Paper failure cut | Required boundary and recovery |
| --- | --- |
| Invalid, incomplete or unsupported comparison | Reject the optional candidate without propagating its exception into the executor's ordinary failure path. Keep the valid ordinary answer path. A storage outage can still prevent ordinary persistence; the view cannot cure that existing failure. |
| `A` saved but link missing, refused or different | Require the exact stored turn/message match. A false link result is not evidence of either success or safe retry. Do not create another answer merely to attach the view. |
| Accepted event prefix present; turn not completed | Keep the view unavailable. Cancellation, failure or lease loss cannot promote it. Existing cancelled-turn partial-text saving remains owned by the executor, not the component. |
| Terminal row saved; durable DONE absent | Define whether the canonical declaration plus stored outcome is sufficient, or require the missing terminal event too. Until that recovery contract is chosen, decline promotion; do not infer success from replay ending. |
| Retry or late result carries different data | Reuse immutable identity and sequence-conflict checks; reject a conflicting payload. Never replace settled text, source spans or an older accepted revision from the renderer. |
| Source/answer changes or access is revoked | Fail the optional binding; retain only text that the existing access policy still permits. Hash equality and a saved part never grant access. |

**Conclusion: conditional.** Existing owners provide relevant persistence and fencing seams. They do not establish the new coverage witness, acceptance declaration, promotion predicate or either completion mechanism. This is enough to describe bounded candidates, not to claim Q1 solved. D4, U4, Z3, M1/M3 and T2/T3 remain open; the remaining findings are not waived.

### Q2 dossier — proposal permission and public projection

**Verified source capabilities.** [Preparation](../../../deeptutor/services/session/turns/request_preparer.py), 181–192, forces selected-text chat with no requested tools; [execution](../../../deeptutor/services/session/turns/executor.py), 965–980, also supplies an empty built-in allowlist. Parent/source resolution and child anchoring remain with preparation (660–755) and the [stored-source resolver](../../../deeptutor/services/session/_turn_runtime_shared.py), 1307–1371.

There are important limits. That resolver uses the authoritative stored path when parent and a positive integer source ID are supplied; its other branch can ground against supplied source text. It returns a source excerpt, not a complete immutable revision contract; hashing that excerpt must not be presented as the full Home source revision. The new view would have to require the authoritative branch and genuinely qualified source context. Quote matching is not a finished-source, ordinary-mode, Home-display or comparison entitlement. Exact policy evidence for those additional conditions remains missing.

The allowlists are also not the entire tool boundary. [Composition](../../../deeptutor/agents/_shared/tool_composition.py), 76–81 and 214–277, retains workspace baseline tools outside the built-in filter; [the pipeline](../../../deeptutor/agents/loop/pipeline.py), 753–814, can append `workspace_export`. This is a verified composition caveat, not a dynamic finding that any specific invocation bypassed authorization. A proposed exception must account for the final effective tool surface, not rely on one empty-list assignment.

[ToolDefinition](../../../deeptutor/core/tool_protocol.py), 78–106, exports schema; it is not a complete semantic validator. [Dispatch](../../../deeptutor/runtime/agentic/tool_dispatch.py), 519–551, parses arguments before augmentation; 192–243 publishes invocation data before its later required-argument check. The server-typed [ToolEventProjection](../../../deeptutor/core/tool_protocol.py), 151–164, and `ToolResult.public_result` (196–208) provide reusable public/private separation. Dispatch 885–928 projects results separately from the private tool message. None supplies the missing comparison validator or raw-input resource bound.

| Unselected candidate | Mechanism and retained owner | Trade-off and failure condition |
| --- | --- | --- |
| Narrow data-only tool exception | Existing admission/composition would permit exactly the bounded presentation operation in an eligible child. Server augmentation/validation would bind source and turn context and supply safe public invocation/result/error forms. The operation would produce candidate data only, with no pause, termination, grade, progression or execution effect. | Supports an explicit model proposal through the existing loop, but requires a justified isolation-policy exception and accounting for effective mounts, parsing and possible extra model rounds. Fails if mounting implies authority, raw arguments are published first, or source/mode eligibility is merely claimed by the model/browser. |
| Ordinary-answer adapter | Keep existing tool isolation. A proposed bounded backend adapter would recognize a permitted comparison already complete in the ordinary answer, preserve its ordered content/qualifications and offer candidate data to Q1. Unsupported or ambiguous text yields no view. | Avoids a new model-visible tool or required extra call. Here the backend derives the representation from the model's ordinary comparison; this is not an existing hidden structured-output channel. Its recognizer, supported grammar, source relation and limits remain unproved. Fails if it parses arbitrary Markdown, changes the answer to fit a view, drops a caveat or guesses cell meaning. |

The existing [workspace presentation wrapper](../../../deeptutor/tools/workspace.py), 156–216, is a concrete native reuse reference: it presents workspace-relative files through the workspace publisher. Its inspected contract is file previews/cards, not an accepted comparison bound to `A`. Reusing its UI ideas would not establish Q1 or Q3. Creating/publishing a workspace artifact is not assumed to be this conversation representation's storage or source contract. No framework insufficiency has been demonstrated.

**Public-boundary proof obligations.** Authenticate and resolve existing conversation/source ownership first; verify the narrowed store/mode/context and explicit comparison request; treat reader capability as compatibility negotiation only. The server supplies final binding identity and checks the known shape/version, bounds, extra fields, ordered subject/row relations and qualifications. Unknown or unavailable policy evidence declines the optional view; it does not widen the ordinary source-access path.

For a tool candidate, pre-publication projection must precede invocation visibility, cover errors and results, and not echo rejected raw payloads. A typed projection object can control display fields but cannot undo earlier parsing, logging or publication. For an adapter, private metadata/raw content must not be exposed through an unfiltered new result/history envelope. Neither path may carry callbacks, tool names, executable content, hidden marking data or grants in props. Local inspection remains state-free presentation; explicit new questions stay with Q4's existing admission owner.

**Failure and recovery.** Invalid data, source mismatch, unavailable ordinary-mode proof or unsupported version omits the view; retain the valid ordinary explanation and permitted question draft. A bounded refusal is not a request to grade, retry generation automatically, enable other tools or resume a waiter. Projection/recognizer errors must remain optional-path failures. Full-attempt limits and diagnostic retention remain Q7 obligations.

**Conclusion: conditional.** Existing owners can host either kind of candidate, but neither a safe exception nor a qualified adapter is established. The authoritative-source branch and server-owned projection are verified capabilities; generalized isolation, semantic correctness and eligibility are not. D1/D4, O3, U4, M4 and T1 remain open. No channel or framework is selected.

### Q3 dossier — bounded complete reconstruction

**Verified current path.** [Little Aven loading](../../../web/context/QuizFollowupContext.tsx), 944–981, calls [getSession](../../../web/lib/session-api.ts), 407–415. The [session route](../../../deeptutor/api/routers/sessions.py), 547–558, calls `get_session_with_messages`; [SQLite](../../../deeptutor/services/session/sqlite_store.py), 3540–3547 and 2920–2953, loads all messages, then queries/compacts canonical previews or parses embedded legacy events. There is no message-window parameter in this inspected loader/route path.

Existing [preview bounds](../../../deeptutor/services/session/event_preview.py), 14–61 and 86–136, constrain returned preview selection; they do not bound prior full-row parsing/copying. The trace endpoint (session route 561–572; SQLite 2147–2210) limits returned rows, but first aggregates the whole turn and can require multiple pages. It is not a complete accepted-part selector independent of trace. The inspected event schema/index (SQLite 364–379) supports unique `(turn_id, seq)` lookup; no dedicated comparison selector/index was found in the scoped index search.

**Required read contract, not an implemented API.** A qualified reader needs a bounded ordinary-message window as well as bounded optional-part lookup. Keeping the full-session fetch and adding a small second request proves only an incremental payload bound. The server must validate the session and requested branch/window, emit explicit continuation/completeness, and separate an expected accepted part from supplied, unavailable, rejected/unsupported and unknown state. Absent historical declarations mean unknown, not a verified zero-part outcome.

The expected declaration must come from Q1's canonical acceptance outcome, independently of whichever body rows happen to survive preview selection. It can declare zero or one accepted part for this slice. A lookup hint in existing message/turn metadata may be an index only; it cannot become another authoritative history or authorize a missing canonical record. Duplicate/conflicting declarations yield unavailable/ambiguous state, not an arbitrary last-wins part.

| Unselected candidate | Mechanism and retained owner | Trade-off and failure condition |
| --- | --- | --- |
| Indexed accepted-event selection | Existing session API/SQLite would select a finite visible message/turn window, then retrieve only canonical acceptance declarations and bounded accepted payloads through a specifically indexed selector. Use the existing read owner, not trace disclosure or another store. | Does not require callers to know journal sequence pointers. Needs an additive selector/index and consistent declaration/body selection; a JSON metadata predicate plus `LIMIT` alone does not bound scanned rows or decoded bytes. Fails on full-trace filtering, absent completeness evidence or whole-session hydration before the query. |
| Canonical declaration with direct sequence lookup | A finite window would yield bounded locators to canonical declarations/payloads; the existing turn/sequence index supports direct retrieval. Any materialized locator must be maintained by the chosen Q1 completion mechanism and verified against the canonical record. | Avoids searching an arbitrary event tail. Adds locator/declaration consistency and missing-pointer recovery obligations. Fails if a stale hint is trusted as acceptance, missing hints are treated as zero, or fallback scans the whole journal to recover interactivity. |

Both require a new read contract inside existing ownership, an authorized coherent snapshot of linkage/status/data, and additive compatibility with canonical and legacy reads. A native rendering branch cannot supply data omitted by those reads. [Current wire parsing](../../../web/contracts/parse/turn-event.ts), 174–216, accepts record metadata on recognized event kinds; that establishes neither component support nor predecessor behavior. Backend ownership of generated contracts remains in the [contract guide](../../../web/contracts/README.md), 1–15. No DTO, endpoint path, index definition or migration is selected or generated.

**Boundedness argument and counterexamples.** A later candidate must assign finite message-window, inspected-row, query, decoded-byte, serialized-byte and per-part limits. With at most one accepted part per selected turn, payload work can be bounded by the selected-window count times its per-part allowance only if lookup/declaration overhead and pre-decode reads are also bounded. No numeric release budgets are adopted here; unset allowances are conditions, not a passed proof.

- One arbitrarily large legacy `events_json` row defeats a row-count-only memory argument: the current loader parses the value before preview compaction. Deep-copying/truncating a preview afterward cannot repair that input bound.
- One very large ordinary answer also defeats a message-count-only byte bound. Truncating its essential explanation is forbidden. This pass does not invent a general text-chunk service or change Home's unit semantics to resolve that case.
- Adding one critical metadata key still permits omission when a bounded preview is exhausted; deriving both expected and returned parts from that same preview cannot expose the omission.
- Reusing the trace pager until a part appears has no fixed total page/work bound for a long turn. Whole-turn aggregate queries and source/branch walks must also be accounted for, not hidden behind a small response.

**Recovery requirements.** An authorized missing/unsupported part returns explicit unavailability and ordinary text, without backfill or regeneration. Partial windows remain visibly partial with explicit older loading. Preserve legacy text and existing access/redaction policy; do not forward all stored private metadata. Failure of a bounded optional lookup must not fall back silently to unbounded history reconstruction. Production disablement must remain separate from historical readability, with renderer retirement and old-reader behavior left open under Q5/Q6.

**Conclusion: insufficient evidence for end-to-end bounded complete reconstruction within this pass.** Point lookup and scoped route/store ownership are verified building blocks; both proposed read shapes are conditional. The current loader is not a qualified bounded foundation. A limited Little Aven window/read change might remain within the same owners, but its hard byte, legacy, source/branch, continuation and completeness contracts are not established. This dossier records the limit instead of designing a broad history replacement or running a query experiment. D3, O2, M2, T3/T4 and Q5/Q7 remain open.

### Candidate impact, coupling and stop boundary

These are ownership seams a later selected proposal could change; they are not an implementation file list or authorization to edit them.

| Existing owner / files | Candidate-only responsibility or interface change |
| --- | --- |
| [Executor](../../../deeptutor/services/session/turns/executor.py), [lifecycle](../../../deeptutor/services/session/turns/lifecycle.py), [SQLite store](../../../deeptutor/services/session/sqlite_store.py) | Q1 acceptance and optional-failure isolation; either guarded sequencing or an optional store-owned finalization capability. Journal sequencing must remain with its current owner. |
| [Request preparer](../../../deeptutor/services/session/turns/request_preparer.py), [shared source resolver](../../../deeptutor/services/session/_turn_runtime_shared.py), [composition](../../../deeptutor/agents/_shared/tool_composition.py), [loop](../../../deeptutor/agents/loop/pipeline.py), [tool protocol](../../../deeptutor/core/tool_protocol.py), [dispatch](../../../deeptutor/runtime/agentic/tool_dispatch.py) | Q2 authoritative eligibility and one bounded validator/projection path. A tool exception and an answer adapter have different placement needs; no new general registry or policy service is presumed. |
| [Session API](../../../deeptutor/api/routers/sessions.py), SQLite, [store interfaces](../../../deeptutor/services/session/protocol.py), [session client](../../../web/lib/session-api.ts), [Little Aven loader](../../../web/context/QuizFollowupContext.tsx) | Q3 bounded window/projection/continuation inside the current session owners. Leave legacy consumers intact; no store parity or Home-loader rewrite is assumed. Exact wire contracts remain undecided. |

The decisions are coupled. A tool candidate can arrive before `A` exists; an adapter can derive only from text it actually recognizes. Both still need Q1 acceptance. Sequential writes make Q3 locator gaps observable; atomic finalization must integrate locators and journal sequencing rather than merely adding a transaction. Neither finalization option eliminates Q3's full-session/legacy input problem.

**Result at this checkpoint:** current building blocks are source-supported; Q1/Q2 candidate mechanisms are conditional; Q3 is insufficiently established end to end. There is no complete, selected feasible architecture and no finding closure. Q4–Q7 remain required dependencies, including explicit question context, rollback, accessible rendering and resource/diagnostic ownership. The product-value gate is unchanged.

Stop technical expansion here for owner review. No new runtime, store, action/composition system, altered Home semantics, framework selection, runtime/model call or experiment is proposed to rescue the gaps. The owner may accept this section as an unresolved comparison, request the single bounded revision, or conclude the feasibility pass. A subsequent section or architecture choice needs its own explicit scope; approval of this section does not select any candidate.

## Alternatives Considered

This section uses the owner's new authorization for Alternatives Considered only. The approved bodies above remain unchanged. Repository verification returned `openui` at `7addfd359c540fe82609612c9ca025414ced974a`; the current approval-boundary receipt records 60 minutes charged and 60 remaining at intake. Earlier stop/approval records remain historical, not rewritten permissions.

The question is which available approaches preserve learning-experience integrity, and what evidence would justify pursuing one. **No winner, implementation architecture or framework is selected.** Q1/Q2 remain conditional; Q3 remains insufficiently established. More interaction receives no presumption of greater value.

### Evidence and comparison boundaries

- **Verified existing capabilities:** Little Aven already renders ordinary Markdown through its native host. [RichMarkdownRenderer](../../../web/components/common/RichMarkdownRenderer.tsx), 384–421 and 657–678, supplies tables, row-hover styling and native disclosure; [the Little Aven branches](../../../web/components/quiz/QuizFollowupTabBody.tsx), 559–634, distinguish text, current question cards and lesson text. [Other tool results](../../../web/components/chat/home/AskUserOptions.tsx), 473–482, become trace material. These are rendering capabilities, not passed accessibility, semantic-correctness or learning tests.
- **Verified source seams, proposed richer lifecycle:** the approved Q1–Q3 dossiers establish the current capture, finalization, projection and read paths, and their limits. Their source files were checked unchanged against current HEAD before reuse. A schema exporter, event batch, valid source ID or common renderer does not establish the missing comparison contract.
- **Missing value evidence:** the [recursion validation](../research/generative-ui-2026-11-03/recursion-validation-1/recommendation.md) distinguishes routing probes and automated explanations from learner observations. Existing explanations expose the stopping-condition distinction; the matched paper table already states it. The exact authored table was not run as a learner treatment. Neither baseline comprehension nor added row-focus benefit is established.
- **Continuing critique:** the [27-finding ledger](../research/generative-ui-2026-11-03/concept-refinement-1/finding-dispositions.md) and original six reports remain authoritative. Historical prototype suggestions and provisional [Alternatives Weighed](../research/generative-ui-2026-11-03/concept-refinement-1/concepts_brief.md) dispositions authorize no prototype, permanent rejection or current selection. The current lifecycle trace uses the actual executor/lifecycle owners identified in the approved Technical Plan.

The five requested entries describe related decisions. **A** describes continuing the current experience; **B** defines a possible fixed presentation boundary; **C** and **D** are alternative ways of supplying B's data. **E** concerns investment in this richer-UI case and can leave A as the experience. They must not be counted as five independent stacks. Sequential versus atomic acceptance and indexed versus direct lookup remain unresolved details from Q1/Q3, not additional product approaches here.

### A. Continue with Markdown and native conversation rendering

**What it is, reuses and changes:** retain ordinary explanations, code, Markdown tables/disclosures and existing passage questions, with the current chat/source/history owners. Introduce no optional comparison component, accepted-part schema or new presentation permission. Continuing unchanged requires no feature deployment; changes to content or existing UI would need their own scope.

**Supported by current evidence, with limits:** the renderer and conversation routes exist, and the inspected explanations cover the missing stopping condition. Essential comparison information would remain in the ordinary answer rather than depending on a new view. Text display does not establish factual correctness or learner understanding. Existing passage grounding does not prove a complete rendered Markdown row is a valid source selection or supply Q4's proposed immutable row-question context.

**Failure, recovery and viability:** current turn, source-access and cancellation behavior remains in use; no new comparison lifecycle is added. The existing full-session/legacy read limits are retained, not fixed. Narrow-screen reading and accessibility remain unqualified. A learner who needs a different inspection operation could remain underserved, but that need is unobserved here. This is a supported current experience and a valid possible final product choice, not a finding that it is universally sufficient.

**Findings and further evidence:** U1/Z1/T5 retain the question of useful incremental value; D3/O2/M2 and Q7's existing-history/work concerns cannot be declared solved by staying with Markdown. All other findings remain Open. Evidence of remaining difficulty after a permitted ordinary explanation could motivate a later product decision; such evidence is not required simply to retain current behavior. Any future technical study or evaluation still needs separate scope/authorization.

### B. A narrowly bounded native supplemental representation

**What it is, reuses and changes:** a proposed application-owned comparison with two subjects and three rows, immutable accepted content, local focus/reset and complete independent ordinary text. Reuse existing admission, source, conversation, journal, SQLite and frontend ownership. The missing work includes a semantic presentation contract, acceptance/read/failure contracts and native host binding. This describes a presentation boundary; it does not choose a producer or create a complete path by itself.

**Conditionally viable boundary; insufficient end-to-end evidence:** fixed data and local inspection can be specified within existing ownership, without a general language or action system. The existing native components and wire direction provide patterns to reuse, not an implemented comparison. No evidence establishes semantic faithfulness, safe acceptance, bounded reconstruction or incremental learning benefit. The proposed ordered witness is not accepted as semantic proof.

**Failure, recovery and viability:** incomplete/unsupported/unsafe data must omit the view while preserving the complete permitted answer. Reordering, misleading alignment, omitted caveats, failed history projection or an unknown reader can make a small component harmful or unavailable. Clear cause-specific recovery, cancellation/late-result handling and retirement remain unproved contracts. A fixed view must preserve paired reading and avoid forcing simultaneous copies or changing Home spans. Any variant needing a new runtime/store, generic composition/actions or altered Home source/unit semantics is infeasible within current scope.

**Findings and further evidence:** all 27 findings apply to this richer boundary and its C/D specializations. Before product pursuit, establish a real need and testable benefit beyond Markdown; before claiming technical feasibility, establish the missing semantic, Q1–Q3 and mandatory Q4–Q7 evidence. A later honestly technical study can remain separate from the product-value gate. Neither design refinement nor a prototype is authorized by this comparison.

### C. A model-proposed, server-validated representation

**What it is, reuses and changes:** a possible producer for B through the existing agent loop, using a narrowly permitted data-only proposal operation and existing server-owned public projection mechanisms. It would require a separately justified selected-text isolation exception, authoritative eligibility/binding and validation before any public invocation, result or error. It is not a new runtime and must acquire no action authority.

**Verified seams; conditional route:** schema export, typed invocation projection and separate public/private result handling exist, as traced in Q2. Selected-text preparation/execution currently clear requested/built-in tool allowances; the final composition also has workspace baseline/append paths. None of that establishes an approved comparison mount. A model choosing a component, producing valid fields or naming authorized sources establishes neither semantic truth nor complete ordinary-answer coverage.

**Failure, recovery and viability:** invocation data can be published before later argument rejection on the current path. Malformed or excessive arguments, repeated attempts, inappropriate claims, source mismatch and extra model rounds can consume resources or leak disallowed data before a final result is rejected. A safe future path would have to contain those failures and return to ordinary text without weakening isolation, retrying indefinitely or making text completeness depend on the tool. Q1 acceptance and Q3 history remain necessary even after validation. This is a conditional producer candidate; its safety/correctness and end-to-end viability are not established.

**Findings and further evidence:** inherit B's full register, especially D1/D2, O3/O4, U4, M4 and T1/T4. Pursuit would need an explicit owner decision on a narrowly bounded isolation exception, evidence for effective mounts and every public boundary, semantic/coverage evidence and full-attempt resource ownership. No exception, generation call, classifier, repair loop or implementation is selected or authorized now.

### D. An ordinary-answer-derived representation

**What it is, reuses and changes:** a possible producer for B that derives candidate data from an already complete ordinary answer through a constrained backend recognizer/adapter. Preserve the existing model-visible tool policy and the exact authoritative answer. Unsupported or ambiguous material produces no optional view. This would add a bounded interpretation/validation path; the Markdown renderer is not already that backend adapter.

**Verified input path; conditional route:** ordinary answer capture and native text rendering exist. Derivation need not introduce a new model-visible tool or require an additional generation round merely to produce the view. That avoids the proposed mount exception, not all eligibility/publication duties. Copying strings, preserving ordered cells or structural resemblance cannot establish semantic correctness, comparability or retention of every material qualification.

**Failure, recovery and viability:** a restricted recognizer can refuse valid but unfamiliar answers; a permissive one can mispair subjects, misread code/escaped syntax or detach qualifications. A very large answer can consume resources before a parser's final-output limit is applied. Safe refusal must leave the answer readable, never rewrite it into a convenient format or regenerate it solely to repair the view. Cancellation, source revisions, accepted identity, predecessor support and complete reconstruction still depend on B and Q1–Q7. This is a conditional producer candidate, with no established safe grammar, semantic rule or input-work bound.

**Findings and further evidence:** inherit B's full register, especially D4, U3/U4, Z3, M3 and T2/T4. Pursuit would require evidence for a genuinely narrow supported input domain, faithful claims/qualifications, pre-decode processing limits and contained failure behavior, plus the common acceptance/history/product gates. Avoiding a tool call is not an educational result or a measured cost advantage. No parser, adapter or mechanism is selected.

### E. Defer or reject richer UI for this current case

**What it is, reuses and changes:** an available owner decision to pause further investment in the recursion comparison, or decline its richer-UI product adoption, while ordinary conversation rendering continues. It changes prioritization rather than inventing another architecture. It can coexist with A and does not reject the long-term controlled-representation vision.

**Supported decision option, with missing value evidence:** U1/Z1's benefit gap, the current Q1/Q2 conditions and Q3's insufficient evidence make deferral a legitimate consideration. They do not prove that richer UI is ineffective, impossible or never worth pursuing. No comparison implementation was produced in this investigation, so choosing to defer this work would not itself require a feature deployment or a claim that a rollback was tested.

**Failure, recovery and viability:** deferral avoids taking on new comparison acceptance, compatibility and support liabilities now, while retaining existing baseline costs/limitations. Its counterargument is delayed access to a potentially useful inspection capability and delayed architectural learning. The available evidence does not quantify that lost opportunity. If the owner later declines this case, its 27 findings remain Open as retained obligations rather than being marked fixed, downgraded or erased.

**Findings and further evidence:** U1/Z1/T5 directly inform this choice; every other finding and Q4–Q7 remains preserved and mandatory for any resumed richer path. A pause does not need proof that the feature would fail. Reopening would need a named useful objective, evidence appropriate to its technical or product purpose, a new explicit scope and available budget. Product evaluation/prototype/implementation/publication approvals would remain separate. No defer/reject decision is made here.

### Same criteria applied to every entry

The table is qualitative and unranked. A–E follow the owner's requested order. C/D inherit B's presentation requirements; E's current runtime can remain A. **Supported** is limited to the stated current capability or decision option, not overall product readiness. Missing evidence is not a passing score.

| Criterion | A — Markdown | B — Fixed native boundary | C — Model proposal | D — Answer adapter | E — Defer current case |
| --- | --- | --- | --- | --- | --- |
| Complete ordinary answer | Existing independent text path; correctness still needs evidence. | Must be complete without the view; not qualified. | Cannot rely on model repetition or tool data alone. | Cannot alter/truncate the answer to fit recognition. | Retains A; no new view-only information. |
| Semantic correctness | Rendering and explanatory coverage do not prove understanding/truth. | Unsupported by schema, IDs or ordered witness alone. | Model choice/valid fields are insufficient. | Matching/copying cells is insufficient. | Makes no new semantic-effectiveness claim. |
| Home/source/unit/conversation ownership | Existing owners retained. | New binding must preserve intact Home and answer identity. | Server binds; model/browser claims grant no source rights. | Frozen answer remains authoritative; derived view is no unit. | Existing owners retained; no new store. |
| Selected-text isolation, permissions and public data | No new exception; no blanket security qualification. | Data-only presentation; extra authority forbidden. | Narrow exception unjustified so far; all public forms need protection. | No new tool exception; adapter output/eligibility still need protection. | No new exception or authority added. |
| Q1 — acceptance, linkage, journal, retry/cancel | Ordinary lifecycle exists; no new comparison acceptance. | Acceptance/coverage/completion remain conditional. | Validated proposal is not durable acceptance. | Derived data is not durable acceptance. | New acceptance liability avoided; findings not fixed. |
| Q2 — eligibility and validation | Existing behavior retained. | Missing comparison eligibility and semantic contract. | Mount, invocation/error/result projection remain conditional. | Supported grammar, eligibility and public output remain conditional. | No new producer qualified. |
| Q3 — input work, reconstruction, legacy/completeness | Current full-history limits remain. | End-to-end bounded reconstruction insufficiently established. | Inherits B; producer choice cannot repair missing history. | Inherits B; deriving data cannot repair missing history. | Existing history limits remain, with no new part lookup. |
| Q4–Q7 — required dependencies | Remain Open; existing questions do not prove new row semantics. | All mandatory and Open. | All mandatory and Open. | All mandatory and Open. | Preserved; mandatory on any richer resumption. |
| Accessibility, density and reading continuity | Tables/disclosure available; quality unqualified. | Paired reading, one useful view and intact text unproved. | Inherits B; generation cannot prove usable placement. | Inherits B; extraction cannot prove usable placement. | Retains A; no accessibility pass inferred. |
| Failure/recovery, disablement, old readers and rollback | Existing behavior; no new component retirement promise. | Safe omission, cause-specific recovery and retirement unproved. | Early leakage/invalid attempts require containment. | Ambiguous syntax/large input require refusal without answer loss. | No new feature retirement from this work; not a rollback test. |
| Operational work, resources and maintenance | Baseline cost remains; no added comparison lifecycle. | Contract/host/history support cost is unmeasured. | Raw accumulation, retries and possible model rounds need bounds. | Input/parsing work and grammar maintenance need bounds. | New comparison burden deferred; existing costs remain. |
| Demonstrated incremental learner value | Explanatory coverage observed; comprehension unknown. | Added focus/context benefit unknown. | Adaptive representation-choice benefit unknown. | Derived-view benefit unknown. | Missing value evidence permits considering a pause, not claiming futility. |

### Requirements, prerequisites and decision limits

All [seven continuing owner requirements](technical-plan-owner-approval.md) remain binding: complete independently understandable ordinary answers; established semantic correctness; no learning/action authority from presentation; bounds on actual input/processing work; existing runtime/store/ownership; a real incremental need and benefit for richer UI; and separation of technical feasibility from educational value/product readiness. No evidence here discharges any of them. The approved finding/obligation register below remains unchanged, including U2's conditional severity and Z4's ungraded reuse conclusion.

Any B/C/D variant that requires new runtime/storage ownership, general composition/actions, altered Home semantics or essential information confined to the view is **infeasible within the approved scope**. This excludes those variants; it does not prove all bounded native approaches impossible. No framework need was established. OpenUI Lang, A2UI and CopilotKit remain unevaluated/unselected in this section; prior frozen research is retained. A demonstrated unmet native architectural requirement would be necessary before a separately authorized framework comparison.

| Possible later owner purpose | Evidence and separate authorization required; no work initiated here |
| --- | --- |
| Continue current A | No new comparison implementation is needed. Any change to ordinary content, rendering or its qualification needs its own scope; baseline limitations cannot be relabeled solved. |
| Continue technical investigation of B/C/D | Name the specific unresolved contract and bounded deliverable, within existing ownership; explicitly authorize that documentation work. Retain Q1/Q2 conditions, Q3 insufficiency and all Q4–Q7 obligations. A technical purpose supplies no educational claim. |
| Prioritize a product intervention | Establish permitted evidence of remaining learner difficulty after ordinary explanation and a plausible incremental operation/outcome. Topic selection, clicks or renderer success cannot supply it. Owner alignment on product need remains separate. |
| Evaluate or implement any richer path | Independently authorize the applicable evaluation/prototype/implementation scope and budgets after the required design/evidence decisions. No code, model/provider call, experiment, dependency, test/build or release permission follows from this section. |
| Defer/decline this current case | Requires an explicit owner prioritization decision. Preserve the investigation and Open findings; any reopening needs a new useful objective and explicit scope, without resetting this budget. |

**Useful conclusion:** the available choices are now distinguishable without implying that any richer path is ready. Current Markdown rendering is supported; the fixed native boundary and its two producer candidates remain conditional, with shared unresolved semantic/acceptance/history obligations. Q3 remains insufficiently established. Missing incremental learner value leaves retaining Markdown and deferring/declining this case available. No winner or implementation recommendation is issued.

Stop at owner review of **Alternatives Considered only**. Approval of its accuracy does not select an approach or authorize another section, architecture selection, implementation planning, prototype or publication. The [current effort receipt](alternatives-receipt.json) and [section verification](alternatives-verification.json) record budget/preservation only, not technical feasibility, security, performance or educational effectiveness.

## Open Questions and Continuing Obligations

Q1–Q3 above remain unresolved. The remaining priorities retain their existing meaning and status:

- **Q4:** explicit new-question context, immutable row/revision/source resolution, originating child/branch, retained draft and active-waiter conflicts.
- **Q5:** predecessor readability, version skew, production disablement, reader retirement and rollback.
- **Q6:** supplemental host rendering, complete text without avoidable duplication, paired accessible reading and raw-text/unit integrity.
- **Q7:** full-attempt resource limits, bounded diagnostics, clocks, usage quality and accountable operational ownership.

The original [finding ledger](../research/generative-ui-2026-11-03/concept-refinement-1/finding-dispositions.md) and [six raw reports](../research/generative-ui-2026-11-03/goldfish-review-1/review_manifest.md) retain the authoritative details. Short labels below are pointers, not replacement findings. Every row remains **Open**; topic selection or paper mitigation resolves none.

| ID | Original severity | Obligation retained | Status |
| --- | --- | --- | --- |
| D1 | Major | Public boundary before publication | Open |
| D2 | Major | Full-attempt and repair budgets | Open |
| D3 | Major | Bounded history hydration | Open |
| D4 | Major | Teaching scope and complete companion answer | Open |
| O1 | Major | Proposal-to-display evidence chain | Open |
| O2 | Major | Reconstruction completeness | Open |
| O3 | Major | Inspectable eligibility and selection policy | Open |
| O4 | Major | Clocks and usage-quality definitions | Open |
| U1 | Major | Learning need and incremental value | Open |
| U2 | Major, conditional on audio-led/guided inclusion | Audio remains excluded; concern retained | Open |
| U3 | Major | Explicit focused-question context | Open |
| U4 | Major | Semantic evidence and qualifications | Open |
| U5 | Nit | Density and paired narrow layout | Open |
| U6 | Nit | Cause-specific recovery | Open |
| Z1 | Major | Simpler baseline and value gate | Open |
| Z2 | Nit | Small fixed contract; no platform prerequisite | Open |
| Z3 | Major | Supplemental placement and span integrity | Open |
| Z4 | Ungraded reuse conclusion | Native reuse; evidence before framework adoption | Open |
| M1 | Major | Predecessor-reader and downgrade proof | Open |
| M2 | Major | Additive canonical and legacy projection | Open |
| M3 | Major | Text, revision and receipt compatibility | Open |
| M4 | Major | Independent mode, surface and store eligibility | Open |
| T1 | Major | Backend semantic contract and binding | Open |
| T2 | Major | Durable ordinary text and renderer retirement | Open |
| T3 | Major | Minimal shared lifecycle and adapters | Open |
| T4 | Major | End-to-end resource ownership | Open |
| T5 | Major | Reversible scope and stopping rules | Open |

Totals remain 27: 23 Major (one conditional), 3 Nit and 1 ungraded reuse conclusion; 0 Blocker. Preserving coverage does not establish readiness. No new Goldfish review is run or claimed.

## Effort Boundary, Stop Conditions and Section Gate

The agreed cap is **120 minutes of active work total**, including intake, source inspection, documentation checks, drafting and at most one owner-requested revision. Waiting for owner input is excluded. The unchanged [Alternatives receipt](alternatives-receipt.json) reports 85 minutes charged and 35 remaining before this approval. The [current approval receipt](alternatives-approval-receipt.json) adds administrative recording/verification only, without resetting the cap. Unspent time authorizes no subsequent work.

Stop at the cap, or if a mechanism needs a new runtime/store, a general-purpose composition/action system, changed Home source/unit semantics, a relaxation of selected-text isolation without a defensible narrow boundary, incomplete ordinary text or unbounded reconstruction. Stop if runtime/model evidence would be necessary, or no useful technical question remains. Report the limit; do not expand scope or run an experiment to rescue a paper conclusion.

The owner approved **Overview & Goals, Q1–Q3 Technical Plan and Alternatives Considered without revision**. The [latest approval record](alternatives-owner-approval.md) accepts the central conclusion that producer choice does not resolve the shared semantic, acceptance, persistence-coherence and history gaps. Q1/Q2 remain conditional and Q3 remains insufficiently established. All candidate mechanisms remain unselected; all 27 findings and Q4–Q7 remain Open and mandatory. The original seven owner requirements and latest reaffirmations remain binding.

Both comparison section gates are satisfied. Record approval and stop at the owner's explicit boundary. No revision is requested or performed; no subsequent approval question is pending. Do not begin another section, architecture recommendation, mechanism selection, implementation plan or executable work. Any future work requires new explicit owner authorization; the goal is the right learning experience, not ensuring Generative UI is built.

## Additional Resources

- Explicit intake: [active Generative UI concept brief](../research/generative-ui-2026-11-03/concept-refinement-1/concepts_brief.md).
- Aligned lifecycle: [paper walkthrough](../research/generative-ui-2026-11-03/architecture-walkthrough-1/paper-walkthrough.md), [capability map and priorities](../research/generative-ui-2026-11-03/architecture-walkthrough-1/evidence-and-decisions.md).
- Scope and authority: [owner alignment/handoff](../research/generative-ui-2026-11-03/owner-alignment-1/decision-and-handoff.md), [prior owner decision brief](../research/generative-ui-2026-11-03/owner-decision-1/decision-brief.md).
- Current section authority: [owner Alternatives instructions](<C:/Users/Govin/.codex/attachments/14b83eaa-4279-44b1-9cba-d81c8daf0d18/Pasted text.txt>), inspected before drafting; its hash is recorded in the current receipt.
- Existing owner contracts: [session turns](../../backend/services/session-turns.md), [session stores](../../backend/services/session-stores.md). Current source windows above establish this section's observations.
- [Initial section verification](overview-verification.json), [Technical Plan verification](technical-plan-verification.json), [approval recording checks](approval-verification.json) and [Alternatives verification](alternatives-verification.json) remain historical. [Latest approval verification](alternatives-approval-verification.json) checks the unchanged approved/obligation bodies, requirements, all 27 findings and prior evidence. The separate Explainer brief/design and frozen research remain unchanged.

*Drafted with EGM. Three sections approved as documentation. Mechanisms unselected; feasibility/value/readiness unresolved. Work stopped; no subsequent stage authorized.*
