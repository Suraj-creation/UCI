# One comparison inside the existing learning conversation

Date: 2026-11-03 (Asia/Calcutta). Branch: `openui`; inspected source `7addfd359c540fe82609612c9ca025414ced974a`. Status: paper walkthrough awaiting owner alignment, not a formal design or working integration.

The owner has retained recursion termination as a **documentation-only architecture case**. Markdown remains the product default. No educational benefit is claimed or evaluated. All existing decisions and 27 Goldfish findings remain in force; [source evidence, gaps and risk priorities](evidence-and-decisions.md) distinguish the categories below.

## Case, assumptions and ownership flow

The illustrative request is: “Why doesn't a recursive function stop when its input reaches zero, even though the input decreases with every call?” Use the [existing paper comparison](../concept-refinement-1/learning-task-analysis.md): original decrementing function, matched zero-guard version, starting input `3`, two subjects and three aligned rows. These are authored examples, not executed code or observed learner data.

For this walk only, assume a finished, authorized Home answer already contains the complete worked material. The learner opens its existing selected-passage Little Aven thread and requests the contrast. This avoids silently inventing new source material. `H` below means that saved Home source, `T` the new child turn, `A` its eventual ordinary answer, and `B` a proposed accepted comparison. These are paper labels, not fabricated runtime IDs.

```mermaid
flowchart TD
  H["Existing: saved Home source H"] --> L["Existing: Little Aven selection and composer"]
  L --> T["Existing: scoped admission and chat turn T"]
  T --> F["Existing: turn finalizer and SQLite message/journal owners"]
  T -.-> P["Proposed: bounded comparison proposal channel"]
  P -.-> V["Proposed: comparison validation and safe public projection"]
  V -.-> F
  F --> M["Existing: complete ordinary answer A and Markdown"]
  F -.-> R["Proposed: bounded accepted-part history projection"]
  R -.-> B["Proposed: native comparison B after durable settlement"]
  B -.-> X["Proposed: local focus/reset; no model call"]
  B -.-> Q["Proposed: explicit new question with captured context"]
  Q -.-> L
```

Solid paths describe existing ownership. Dashed paths require mechanisms that do not exist as a complete comparison lifecycle today. The finalizer's proposed join of comparison and complete ordinary text is itself a gap; the diagram does not imply an existing atomic bundle or another store/service.

## 1. Request and source context

**Existing / owner:** Little Aven's composer builds selection context and its controller sends `start_turn` for `chat`. WebSocket authentication, `TurnApplicationService`, the scoped runtime and request preparer resolve the conversation/workspace and authoritative source. Stored child preferences and exploration anchors retain parent/quote identity; genuine unit identity is checked when present. [E1–E3](evidence-and-decisions.md)

**Proposed:** comparison eligibility additionally requires the verified child/source context, SQLite, supported reader/contract, ordinary text mode and an explicit contrast request. A claimed browser page, model source ID or client feature flag grants no authority. Exact server proof of eligible mode/host and reader support is Q2.

**Failure/recovery:** missing, changed, inaccessible or ungrounded source rejects the optional view. Preserve the learner's question and existing valid text path; do not rebind to a similarly named source or create lesson/progression authority. Home remains the source and return surface.

## 2. Model proposal and backend semantic contract

**Existing / owner:** the current agent loop, backend `ToolDefinition.raw_parameters`, tool composition and backend-generated wire contracts supply reusable mechanisms. Selected-text execution explicitly sets empty requested-tool and built-in allowlists; it also excludes the lesson loop. There is no existing comparison tool/schema/renderer in the inspected pipeline. [E4–E5](evidence-and-decisions.md)

**Illustrative proposal:** trace one data-only presentation call through the existing dispatch seam **only if a future design explicitly justifies a presentation-only exception to that isolation policy**. This exception is not available now. If it is rejected, keep Markdown or separately assess a bounded structured-answer adapter; do not silently widen tools or select another runtime.

The backend-owned semantic definition would allow only a known component/version, bounded subject/row/cell text, qualifications and approved source relations. The server supplies turn/block/source bindings. Native render code stays application-owned. No executable props, arbitrary callbacks/URLs, tool names, grading data or model-issued permissions. No general registry language or composition parser is necessary for these rows. Channel and schema/export choices remain Q2, not a chosen production DTO.

## 3. Validation and safe public data

**Existing / owner:** dispatch publishes `tool_call` arguments before its later argument check. Typed server-owned `ToolEventProjection` can constrain invocation data; `ToolResult.public_result` independently constrains result content/metadata. Exporting a schema does not enforce the new semantic rules. [E5–E6](evidence-and-decisions.md)

**Proposed:** recheck eligibility/access and validate all public forms before publication: argument/size handling, a bounded invocation summary, complete component data and bounded errors. Reject extra fields and unsupported versions; never echo a rejected raw payload. No component drafts or patches in this case. Validation establishes permitted shape/source binding, not factual truth or teaching adequacy.

**Failure/recovery:** reject the optional proposal within a finite attempt budget and preserve useful ordinary text. A rejected call must not already have leaked private data into the public trace/journal. Q2/Q7 remain open.

## 4. Completed answer, source identity and durable acceptance

**Existing / owner:** `TurnExecutor` captures ordinary content separately from tool results, computes units over final answer text, saves the assistant message, links it to the turn and publishes persisted IDs with terminal status after flushing. `TurnLifecycle` and SQLite own canonical event persistence and fencing. These operations do not implement an accepted comparison/text bundle. [E7–E9](evidence-and-decisions.md)

**Proposed sequence:** validated proposal data is not yet a renderable accepted part. Before `B` becomes ready, the same turn's complete ordinary answer `A` must contain every substantive comparison fact; source/answer/block identity must be bound and the successful outcome durably distinguishable from a merely validated candidate. Then the supported reader may render `B` after settlement. Until then, ordinary text remains the experience.

Q1 must decide how this join and acceptance outcome fit the existing finalization/journal operations. A tool-result string does **not** automatically become assistant text. Do not rely solely on the model to repeat every cell, append fallback after unit spans settle, invent an early persisted message ID, or claim message insertion/event batches are already one atomic transaction. If safe completion cannot be established, omit the optional comparison and retain the existing answer/failure behavior.

`H` keeps its original identity; `A` has its own identity; `B` is bound to `T` and `A`, never a synthetic `lu1` unit. A new representation confers no narration, assessment or Continue authority.

## 5. Bounded history and rendering

**Existing / owner:** session reads and `loadFollowupThread` reconstruct stored child history. SQLite bounds each trace preview but loads all session messages and applies per-turn selection; the compactor privileges named question cards. Current segment extraction sends other tool results to trace, and Little Aven has no generic comparison branch. [E10–E12](evidence-and-decisions.md)

**Proposed:** derive a bounded accepted-part read projection from the same canonical journal, independent of optional trace disclosure. Reconstruct current/visible parts by authenticated origin; load older interactivity on explicit request. Distinguish expected parts from unavailable/rejected/missing parts. Choose finite selection/query/byte limits in Q3 without a new history database or an assumed whole-chat rewrite.

A version-aware native renderer would receive only settled validated data and preserve the complete text route. Keep `A` intact, with one supplemental view rather than arbitrary interleaving; preserve paired rows and focus/scroll. Avoid simultaneous duplicate tables/linear alternatives. Exact display/materialization and error-boundary behavior remain Q6. Existing Markdown is a functional baseline, not a demonstrated accessibility pass.

## 6. Local inspection and an explicit follow-up

**Existing / owner:** passage questions and typed follow-ups already use the current controller/source preparation. A composer can route typed input to an active `ask_user` waiter; that is not a generic new-question endpoint. [E1, E13](evidence-and-decisions.md)

**Proposed:** focus the “At zero” row locally, retaining both subjects/caveats; Reset is disposable view state. No model request, saved filter event, score, progress change or code execution occurs. On explicit new-question submission, show and retain the typed question plus bounded `B`/revision/row/subject context. Submit a new turn in the same originating child conversation, keeping its Home anchor. Do not replace that anchor or manufacture a new parent/thread from a row selection. Server resolution against the accepted snapshot supplies the actual context; labels alone are not authorization.

The initial paper path allows that follow-up only with a settled origin and no conflicting active turn/waiter. Otherwise retain the draft and use existing explicit completion/cancellation controls; never submit it as an answer to another question, silently cancel a run or resume the completed turn. Whole rendered-row selection is not already guaranteed by plain-text grounding. New typed context/admission, stale-branch checks and missing-source recovery remain Q4.

## 7. Older readers, interruption and rollback

**Existing / owner:** recognized events can carry unknown metadata while older renderers ignore/fold it into trace. Transport sequencing/replay and runtime cancellation exist, but are not a component reducer or compatibility policy. [E12–E14](evidence-and-decisions.md)

| Case | Required paper behavior, not an existing UI guarantee |
| --- | --- |
| Old client / unknown component | `A` remains complete in the ordinary message path. A new-aware client may explain view unavailability; an old reader must not need new props to recover the explanation. |
| Cancel/failure before settlement | Do not promote the candidate to ready. Retain authorized text/status according to existing runtime behavior; late data cannot reactivate the part. |
| Disconnect / closed panel | Do not equate socket/view closure with cancellation or start a replacement turn. Resume/reconcile the existing turn; never reopen/focus the panel or start audio automatically. |
| Duplicate/out-of-order events | Reuse sequence handling plus a proposed idempotent part identity/reducer. Duplicate delivery is not another card or a new permission. |
| Source/branch/access changed | Revalidate reads and new questions; show unavailable provenance as appropriate. Saved text follows existing access policy; fallback never grants revoked access. |
| Generation disabled / deployment rollback | Separate production eligibility from historical readability. Retain complete ordinary text and supported readers, or explicitly retire interactivity into text. Never delete journal history or rewrite settled lesson spans to make downgrade work. |

Q1/Q3/Q4/Q5 must specify the remaining completion, recovery and compatibility mechanics. These requirements remain application-owned under any future rendering library.

## Proposed EGM handoff and boundary

**Recommended next handoff, after alignment and a separate explicit choice: `/egm-draft` for a bounded technical-feasibility design.** First answer Q1–Q3: completion/text identity, scoped proposal/publication policy, and bounded reconstruction. Carry Q4–Q7 and all 27 findings into its acceptance and proof plan; do not treat them as already solved.

Prerequisites: owner alignment on this paper path, a named technical objective/effort boundary, and explicit choice of the EGM handoff. Supply the active Generative UI brief as the explicit context file, with this walkthrough, evidence map and original finding ledger as its reading packet. Use a feature-specific future output such as `spec/egm/generative-ui-technical/design_draft.md`; never overwrite or implicitly ingest the separate Explainer `spec/egm/concepts_brief.md` / `design_draft.md`. The draft skill's intake/output rules were read only to check this recommendation; no draft or output directory was created. No learner-benefit evidence is needed for an honestly technical design, and no product claim follows.

Stop and return to the owner if the next proposal needs a new runtime/store, general action/composition system, altered Home unit semantics, audio/progression authority, or cannot preserve complete text and bounded history. If source investigation reveals no useful unresolved technical objective, keep the illustration and conclude brainstorming rather than manufacturing work.

No OpenUI Lang, A2UI or CopilotKit selection is made. The observed gaps are application contract/policy gaps, not evidence that native rendering is insufficient. Revisit frameworks only for a concrete unmet representation/composition/interoperability or measured maintenance need.

Product design still needs unmet-need evidence; prototypes/experiments need separate approved scope; implementation/release require their own approvals. No code, dependencies, demos, experiments, RFC, deployment, commit or push occurred here.

**Owner alignment:** Do you align with this paper lifecycle and its unresolved priorities, before choosing any separate EGM handoff? An affirmative answer aligns this research artifact only; it does not start the recommended stage.

[Preservation and document verification](verification-results.json) establishes document integrity only, not implementation feasibility or correctness.
