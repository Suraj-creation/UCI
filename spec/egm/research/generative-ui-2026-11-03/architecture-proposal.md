# Proposed architecture: approved learning components

Status: recommendation for EGM and owner review. Everything described as new below is a proposal, not current behavior or an authorization to implement.

## Decision record G1

**Question:** How can the current agent choose an interactive representation without replacing chat ownership or weakening learning controls?

**Recommendation:** add a small native component registry, server-side presentation validation, and a shared UI-part projection/renderer to the existing turn/message path. Use current `progress` events for bounded read-only drafts and `tool_result` for accepted final specifications. The initial feature needs no new streaming connection, conversation store, external UI service, or framework dependency.

**Why:** DeepTutor already renders ordered question cards and specialized results, supports typed tool schemas, persists sequenced events, and controls learning context. The work missing for this feature is principally its contract and lifecycle. OpenUI can be a later renderer behind this boundary if real composition needs exceed fixed components. An interoperability requirement could instead justify a version-pinned A2UI adapter.

**Cost accepted for review:** DeepTutor would maintain the small registry and its projection. The counterargument is that a framework already handles composition, prompts, and partial parsing. Keep the native contract narrowly about learning parts, not a replacement general UI language; re-evaluate when composition becomes a proven requirement.

## Ownership and learning controls

| Decision | Owner | Required rule |
| --- | --- | --- |
| Whether UI helps this answer | Agent within the server-provided eligible catalog | Text remains the default for simple answers; UI must serve the current question or learning objective. No separate UI-selection model call is required initially. |
| Which components are eligible | DeepTutor policy and active surface/capability | Scope, learning mode, resource access, and rollout eligibility constrain the catalog before the model sees it. Client-advertised eligibility is not authority. |
| Component code, layout, theme, responsive behavior | DeepTutor | The model provides data and a permitted component identifier; no CSS, arbitrary DOM props, HTML, callback names, or executable strings. |
| Local inspection | Component host | Filter, sort, expand, choose a view, or inspect a datum locally. These do not become grades, lessons completed, or backend mutations. |
| New question or changed teaching target | Existing chat/exploration and explanation owners | Carry the verified source/revision into normal submission. New intent invalidates superseded work through current ownership mechanisms. |
| Assessment and mastery | Existing server assessment/capability path | No answer key, hidden solution, or marking rubric in public props/traces. Do not infer mastery from exposure or clicks. |
| Lesson progression | Existing lesson/coordinator | Preserve explicit Continue; a visualization's next-step button cannot silently substitute for it. |
| Task, library, account, or external action | Existing domain service plus explicit action governance | Resolve current grants and resource revision on the server. A visible generated button grants no permission. |
| Restoration | Existing session store and read projection | Restore readable content and permitted local view state. Never auto-submit, auto-query, play audio, acquire microphone, or resume a mutation on mount. |

Use progressive disclosure: one principal teaching view per reply in guided learning, with a clear explanation of what to inspect and a text question route. Keep Stop and return-to-lesson controls accessible. Do not force a knowledge check on every ordinary answer or lock the learner out of asking for help. These recommendations concern learning control without making the conversation a rigid form.

## Proposed component and message contract

### Registry

Each entry declares its identifier/version, model-facing description, full property schema, validator, renderer, allowed local events, optional backend actions, supported surfaces/modes, payload limits, text-alternative generator, and compatibility policy. Backend validation remains authoritative. Generate model schemas and frontend contract artifacts from the same approved definitions using the repository's existing contract workflow. Generate the eligible prompt subset from this registry; do not hand-maintain a separate model component catalog.

For the first slice, a single dedicated presentation tool such as `present_learning_comparison` is sufficient. Its tool schema can use existing `ToolDefinition.raw_parameters`. Tool mounting belongs in the current context/capability composition layer. A generic polymorphic UI tool and a language parser are not prerequisites for one component.

### Accepted UI part

The server creates the identity and envelope after validating the model's proposed component data:

| Field | Proposed meaning and authority |
| --- | --- |
| `ui_contract` | `dt-ui/1`; envelope version, validated independently of the component version |
| `block_id` | Server-minted stable ID bound to originating turn/tool call; the model cannot choose another message's block |
| `component` | Exact allowlisted ID, for example `learning.compare.v1` |
| `props` | Complete strictly validated component data; extra properties rejected |
| `revision` | Server-owned monotonically increasing block revision; first accepted final is immutable in the initial slice |
| `source` | Server-resolved originating message/turn, optional existing lesson unit or exploration anchor, and exact source-content revision |
| `state` | Draft, ready, failed, or cancelled, derived from accepted event and turn state rather than a model's success label |
| `action_refs` | Optional server-issued references to actions allowed for this block/context; absent in the first slice |

The authenticated account/workspace and current request identity come from the transport/runtime, not from model arguments. Do not send private scope data to the model merely to have it echo identifiers. The text alternative is deterministically derived from accepted props and native explanatory text; do not persist a second independently generated data representation that can disagree with the visual.

The durable assistant message ID may not exist when the accepted tool result first streams. Live parts are therefore initially bound to the authenticated turn/tool call; the existing terminal persistence path supplies the final message link. An originating selected passage can already have a verified source revision, while the newly written answer's final revision is unavailable until settlement. Do not fabricate either identity. Read-only presentation can proceed; any later source-sensitive action or teaching receipt waits for the required persisted identity and revision.

### Transport and ordered rendering

1. The learner sends a normal message through the existing runtime.
2. The existing agent can answer in text or invoke the mounted presentation tool. It can explain before and after the display; ordinary responses need not produce any UI.
3. Incomplete tool arguments may produce `progress.metadata.ui_part` drafts. The server emits only a bounded, recognizable component preview; it does not expose raw incomplete objects to arbitrary React components. Preview fields and rows are inert and visibly preparing.
4. The final dispatch validates the complete schema, limits, eligibility, source references, and absence of disallowed content. On success, `tool_result.metadata.tool_metadata.ui_part` carries the accepted final specification. These key names are proposed additions within existing event kinds.
5. Shared segment extraction reconciles drafts/finals by turn and tool-call identity. A dedicated UI answer segment keeps its chronological position and is never demoted into the folded process trace merely because it arrived via a tool result.
6. Home and Little Aven use the same UI renderer with surface-specific host ports. Specialized research/visualization branches require explicit integration; a change to the default branch does not cover them automatically.
7. Terminal success/failure/cancellation settles the component lifecycle. Never infer readiness from a disconnected socket or an auto-closed parser tree.

Allow a whole bounded final comparison to render before the turn ends; this still provides incremental response delivery without accepting arbitrary mutation patches. Later protocols can support row-level patches if a measured use case requires them. Do not route raw OpenUI or A2UI text through the normal markdown answer and hope the two parsers agree on lesson boundaries.

## Persistence and replay

Keep the accepted specification in the existing canonical turn journal. Keep ordinary companion text in the existing assistant message. A normal message read should produce a **bounded UI projection from the canonical accepted events**, separate from optional trace disclosure. This is a read model in the same session store, not another UI history database. Avoid persisting rendered React trees, DOM, JavaScript, duplicate datasets, or screenshots as the primary interactive record.

Both SQLite and PocketBase need a way to select final accepted parts independently of a trace tail cutoff. A payload being present in `turn_events` is not enough: the current SQL selector and compactor privilege named card channels, and the byte budget can still omit a card. Updating a metadata-key list alone does not guarantee restoration. The formal design must choose the bounded query/index/read-projection details and prove store parity.

Proposed initial bounds: at most three accepted UI parts per assistant answer, at most 16 KiB UTF-8 per serialized part, and at most 48 KiB total accepted UI data per answer. Guided learning normally shows one principal part. These are reviewable starting limits, not measured optimal values. Check limits before event publication and again at client parsing. Existing trace budgets are not the product's UI-data budget.

Local filters and expansion are disposable initially and need not generate durable events. Meaningful submitted choices, assessment results, and domain-action outcomes need stable IDs and semantic records in the originating conversation. Later-turn context should receive a bounded description of those accepted outcomes, analogous to existing ask_user clarification reconstruction; hovers and animation frames should not enter model context.

| Lifecycle case | Proposed handling |
| --- | --- |
| Refresh / reopen | Reconstruct the same block ID, version, props, text, and accepted result; no automatic execution. Local view state can reset. |
| Unknown contract/component/version | Preserve the answer's text and a visible unavailable-view explanation. Do not guess a renderer or fetch code by name. |
| Invalid/incomplete final | Preserve valid text; show failure and ordinary follow-up/retry. Do not keep an apparently interactive half-card after the turn settles. |
| Failed/cancelled run | Keep already accepted read-only content visibly associated with the failed/cancelled turn. Do not accept late final parts or activate actions. |
| Regeneration or edited branch | New turn/block identities; old blocks remain historical and do not target the new branch. |
| Duplicate/out-of-order event | Reuse existing sequence handling plus idempotent block reduction. The same final revision is one block, not another appended card. |
| Deleted/expired source | Show the saved readable snapshot with unavailable/stale provenance. Disable source-dependent actions; never silently rebind to a similarly named document. |
| Concurrent interaction | Local view operations are independent. Server actions require expected revision and idempotency; stale writes are rejected without merging another learner's outcome. |
| Component upgrade | Keep v1 renderer/data support while saved v1 content is supported, or apply an explicit deterministic data migration. No silent reinterpretation under a changed schema. |

## Action model

There are three materially different interactions:

1. **Local display events:** view expansion, sorting, filtering, series selection. They execute no backend tool and do not change learning progress.
2. **Conversation intent:** a learner explicitly requests another explanation or asks about a selected row. Use current Home/Little Aven submission and source preparation, retaining the typed question. Re-check source and scope after asynchronous work. A new explicit intent can use an old read-only comparison as context, but must resolve its historical status rather than mutate the original turn.
3. **Backend action:** submitting an assessment, saving content, updating a task, or approving external work. This requires a separately designed authenticated action contract and the existing domain governance.

`submit_user_reply` is appropriate only when a current `ask_user` waiter owns that answer. Do not overload it for an arbitrary old component or a completed turn. The existing command ACK confirms acceptance into command handling; it does not prove domain completion or grading success.

For later backend actions, the formal design must specify a command containing an action/idempotency ID, originating session/turn/message/block, component and expected revision, a bounded registered action name, payload, and a server-issued action reference. The server resolves the authenticated scope and stored block, checks branch/turn ownership, current grants, source revision and action eligibility, deduplicates the command, invokes the existing domain operation, and records the outcome. Never accept a URL, backend tool name, or permission assertion supplied by a model as an action capability.

A proposal can be reviewed after its generating turn completed, but execution then belongs to an explicit new authorized intent. It cannot resume a nonexistent waiter or apply against a newly selected conversation by accident. Approval/commit separation needs a durable reference to the exact proposed change, rather than a Boolean `approved` prop.

## Initial catalog proposal

Common rules for every entry: exact versioned identifier; strict extra-property rejection; plain text/limited native math content only; bounded strings/arrays; no raw HTML, CSS, arbitrary URLs, executable callbacks, or secrets; approved source references only. Drafts are read-only; failed/cancelled states retain meaningful text; final validation failure gives a text fallback. Per-component React error boundaries must preserve the surrounding answer. These are application guarantees to build, not guarantees supplied by JSON Schema alone.

| ID / model description | Typed properties and validation | Interaction and permission | Persistence | Accessibility, narrow layout, failure |
| --- | --- | --- | --- | --- |
| `learning.compare.v1`: compare a small set of ideas along explicit teaching dimensions | `title:string<=120`; `subjects:{id,label}[]` length 2–4; `rows:{id,label,cells:string[],source_refs?:string[]}[]` length 1–20. Unique IDs; exactly one cell per subject; each cell <=1000 characters; authorized refs; total part budget applies. | Local expand/filter/subject focus. No server action in first slice. Source access inherited from the originating answer; expanded explanation later uses an explicit conversation intent. | Accepted props and source binding in canonical event; no filter history required. | Native table with caption and headers; keyboard buttons; stacked subject sections at narrow width without changing row relationships. Derived text contains every cell. Missing final data => readable fallback; failed draft never becomes actionable. |
| `learning.chart.v1`: inspect a quantitative relationship with units and provenance | `title:string<=120`; `kind:line\|bar\|scatter`; labeled x/y axes with units; `series:{id,label,points:{x:number\|string,y:number}[]}[]` length 1–4; <=200 points total; `source_refs:string[]`; `data_kind:observed\|illustrative`; optional bounded explanation. All numbers finite; no arbitrary Chart.js options/plugins/functions; scalar types consistent; each plotted value must be represented in the text/table alternative. | Local series toggle and point inspection; no data fetch, grading, or external write. Illustrative data visibly identified. | Accepted dataset/source revision only; deterministic view configuration derived by renderer. | Native Chart.js wrapper plus an equivalent labeled table; no color-only distinction; keyboard-accessible series controls; responsive aspect ratio. If canvas fails, table remains complete. |
| `learning.evidence.v1`: inspect the sources supporting an explanation or comparison | `title:string<=120`; `claims:{id,text,source_refs:string[],qualification?:string}[]` length 1–12. Claims <=1000 characters; unique IDs; references resolve against approved source IDs and authorized resources. No model-provided arbitrary links or invented confidence percentage. | Local disclosure and native source viewer opening through resource authorization. No task or library mutation. | Accepted claim/ref relations; source expiration distinguished from saved claim text. | Semantic list, readable link labels, keyboard disclosure, single-column narrow layout. Missing sources display unavailable evidence and preserve qualification, not a false verified label. |
| `learning.check.v1`: ask for a learner response when a check serves the active objective | Adapter to existing server question/ask_user contracts rather than a second question schema. Public prompt, option IDs/labels, allowed free text, source/objective refs; current waiter identity required. Marking answers remain server-side. | Submit/skip through current question owner and structured reply route. No automatic mastery award; result governed by assessment service. | Existing accepted answers/results, plus exact question/block binding and semantic context. | Reuse native labeled inputs, draft read-only state, retained answers and explicit failure/retry. Narrow choices stack; focus and status announcements tested. Unsupported waiter => read-only saved Q&A. |

Sequence/step explanations should initially reuse the existing lesson units and Continue. Evidence cards can reuse citation/file primitives. Task summaries should reuse Task Board and activity models. Diagrams/concept maps, timelines, general forms, simulators, approval cards, and arbitrary nesting are deferred until there is a specific learning or task need and a complete interaction contract. This catalog proposal is not a request to implement all four entries now.

## Security and resource boundaries

| Threat | Required control and verification |
| --- | --- |
| Untrusted model output / unknown components | Server allowlist + strict full schema validation + per-component constraints; independent client parsing as defense in depth. Fail visibly to text. |
| HTML, scripts, XSS, unsafe URLs | Never inject generated code into the main DOM. Plain text and owned renderers. Resolve approved source links through existing policies; reject dangerous URL schemes and arbitrary event props. Existing raw markdown support is not the new UI execution route. |
| Data leakage through props | Only minimum authorized display data. Strip private tool/provider metadata and marking answers before publication. Do not pass raw query responses, access tokens, filesystem paths, or hidden solutions as UI props. |
| Unauthorized UI-triggered tools | Only registered actions with stored block/source ownership and current grants. No browser-supplied function maps or generic MCP proxy. Display is not execution authority. |
| Cross-user state and stale turns | Scope caches, IDs, callbacks and projections by authenticated account/workspace/session/turn/block/revision. Invalidate pending work on scope/intent change. Check again after awaits. |
| Replay / duplicate submission | Durable idempotency IDs and expected revisions for backend actions; replay reconstructs display only. An event repeated after reconnect must not repeat its side effect. |
| Prompt injection from sources or workers | Retrieved content and external agent output are data. They cannot extend the catalog, grant permissions, change source ownership, or request hidden tool exposure. Parent/server validation still applies. |
| Excessive payload / computation | Enforce serialized-byte, string, row/point, total part, nesting and rate budgets before publication; bound client reduction and render work. No unbounded graph traversal or model-chosen live polling. |
| External assets | Native first slice loads no model-selected third-party assets. Later sandbox work needs explicit origin/CSP and data-transfer policy, not arbitrary CDN imports. |
| MCP Apps / open HTML | Separate reviewed host with iframe isolation, origin/source/channel checks, capability restrictions, resource expiration, CSP/network limits and timeout/CPU recovery. Preserve keyboard/focus exit. Do not advertise these paths through the initial catalog. |

## Surface applicability

| Surface | Useful example | Placement and return path | Boundary |
| --- | --- | --- | --- |
| Home chat | Compare mitosis/meiosis, recursive/iterative solutions, or two derivations | Compact inline comparison with complete prose/text; expansion remains in answer or opens existing viewer | Same turn, branches and message projection; no automatic lesson start |
| Little Aven / selection tutor | Compare the selected concept with a confusing prerequisite | Compact inline part in the existing exploration; preserve quote, parent, source revision, Back and return-to-lesson | Same thread history and explanation coordinator; no new floating tutor runtime |
| Guided / Quiet / Interactive learning | Inspect one relationship within the active concept | One principal view with adjacent native concept text; further views disclose progressively | Preserve `lu1`, explicit Continue, cancellation, and current audio authority. Initial UI adds no new automatic narration target. |
| Research and synthesis | Evidence matrix or bounded dataset chart | Inline summary; larger evidence/data view in existing expandable viewer | Existing outline confirmation and report identity remain authoritative; source permissions rechecked |
| Task Board | Proposed task breakdown or factual run summary | Native task references/preview in chat; board remains the operational workspace | Existing account-level board revision/SSE; mutations use domain APIs and explicit authorized intent |
| Persistent agent activity | Show a result, changed artifact, or pending decision | Existing activity disclosure plus a stable artifact/viewer link | Background activity cannot steal focus, speak, or submit as the learner; per-run permission/source checks |
| Library / documents | Compare passages, view extracted data with citations | Existing reading companion or document viewer; small source cards inline | Original content workspace, document revision and viewer access; no duplicate document storage |
| Multi-agent delegation | Compare worker findings, show evidence and differences | Parent-normalized summary in chat, raw progress in the existing transcript | External worker output cannot register components or acquire parent action authority |
| Reports / generated artifacts | Native chart summary linked to exported report | Inline insight plus existing artifact/file viewer | Store authorized artifact reference; export does not preserve interactivity unless explicitly supported |
| Partners / other channels | Text alternative or supported attachment | Adapter-specific representation | Shared logical contract is possible; not every channel can render React or inherits interactive application-service replay semantics |

The reusable unit is the approved semantic part plus renderer/host policy. It is not a requirement to funnel every existing transport through a new runtime.

## Lesson compatibility issue to resolve first

Home currently enables LessonUnits for a whole-message answer block. A presentation tool can introduce additional segments, so a naive generic UI segment could drop concept receipts even if the chart itself looks correct. The first slice must render the current complete companion text through the existing authoritative lesson-unit path and place the comparison as supplemental content, without changing raw stored-text spans. The formal design must specify exactly how text interleaving preserves that path.

A new component does not receive a synthetic `lu1` ID. Bind it to an existing verified source unit only when that relationship is available. Before any later automatic chart teaching, extend and verify the existing rendered-source receipt contract with an exact semantic representation and content revision. Rendering success, visual attention, completed narration, and measured understanding remain separate facts.
