# Verification, roadmap, and design readiness

Status: static investigation completed as described below; EGM readiness confirmation and independent review pending. No implementation, runtime qualification, or owner approval is claimed.

## Smallest implementation slice proposed for approval later

After design approval, add **one read-only learning comparison in Home and Little Aven**. The agent selects it through a context-mounted presentation tool, the backend validates its data, the existing stream carries draft/final parts, and a native renderer supports local disclosure/filtering. Preserve full text, correct event order, lesson-unit presentation, and reopening from the existing session journal. No task changes, grading writes, general forms, new agent runtime, package installation, or arbitrary HTML are necessary for this slice.

This slice is valuable because comparing related concepts is a real teaching activity and exercises the difficult boundaries without external side effects: model selection, partial arguments, ownership, two renderers, history compaction, text alternatives, and current lesson grounding. The counterargument is that an ordinary markdown table might be enough. The learning evaluation must compare against that baseline; if filtering/disclosure does not help the chosen task, retain the table and do not expand the framework.

## Roadmap with evidence gates

| Stage | Work to authorize | Exit evidence |
| --- | --- | --- |
| 0. Confirm the hypothesis | Owner chooses EGM Goldfish review or clarifies the learning constraints in the working hypothesis. | Explicit checkpoint response; no assumed approval from silence or from the original research request. |
| 1. EGM critique and formal design | Fresh-context Goldfish brainstorm using the installed personas/standards; synthesize raw findings, then use the applicable draft/review process. | Completed reviewer reports, traceability to source, findings resolved or explicitly accepted, owner-reviewed design. A launched reviewer is not completion. |
| 2. Native comparison prototype | One component, one tool, common projection/renderer, Home and Little Aven; preserve `lu1` path and text. | Deterministic validation/replay/ownership checks plus real browser journey. No new generic action subsystem. |
| 3. Real model/learning evaluation | Test representation choice and comparison quality against ordinary text/table on a small fixed task set. | Measured quality, token/retry/latency data, learner comprehension results where available, documented limitations. |
| 4. Add chart or existing question adapter | Only if Stage 3 shows a useful need; reuse Chart.js or current assessment/ask_user machinery. | Exact data provenance and chart-text parity; server question ownership and no answer-key leakage; domain-specific quality checks. |
| 5. Evaluate composition/interoperability | A bounded native versus OpenUI trial for actual layout needs, or A2UI for an actual cross-client requirement. | Same tasks/models/catalog, pinned versions, measured benefit exceeding dependency and maintenance cost. No automatic hybrid adoption. |
| 6. Qualify actionful/sandboxed use cases | Separate design for task/library actions, external MCP Apps, or generated simulations. | Authorization, replay/idempotency, resource/CSP, source ownership, persistence and accessibility evidence specific to that use case. |

No schedule estimate is asserted. The persistence projection and lesson/source identity decisions affect the implementation size materially.

## Minimal acceptance plan

These tests are proposed, **not executed**. Use a focused existing test harness. Do not build a large framework test suite before choosing the integration.

| Case | Measurable required result | Evidence level |
| --- | --- | --- |
| 1. Text-only answer | A fixed simple question produces no presentation-tool call/UI part; the normal answer remains readable. | Deterministic routing fixture, then real model sample; report nondeterminism rather than imply universal routing accuracy. |
| 2. Meaningful comparison | A fixed contrast question produces one valid comparison when helpful; every cell has a complete text alternative; local controls preserve current question/lesson state. | Schema + reducer tests; browser; model and teaching review against markdown-table baseline. |
| 3. Chart data | Invalid/nonfinite/misaligned data is rejected. In an authorized later chart slice, all accepted points, axis units, and data-kind labels match its table alternative exactly. | Validator fixtures first; browser and real dataset/model trial later. Native comparison Stage 2 does not claim chart delivery. |
| 4. Streaming | With a deliberately split stream, a recognizable read-only preview appears before DONE; stable block identity survives final replacement; no preview callback can submit or advance. | Deterministic event fixture and browser streaming journey. A spinner alone is insufficient proof of partial UI. |
| 5. Malformed/unsupported output | Unknown component/version/prop, missing required field, oversized data, and interrupted final yield safe text/failure state; no unhandled renderer error or hidden answer. | Backend/client fixtures plus one browser fallback case. |
| 6. Unauthorized interaction | Forged account/workspace/source/block/revision/action references are rejected; zero unauthorized domain calls. Stage 2 specifically tests forged presentation scope/source references; later backend actions require their own executable tests. | Scoped backend fixtures; authenticated negative integration test before actionful release. |
| 7. Saved conversation | Reopening restores the same accepted block IDs/data/ordering without opening the trace disclosure; repeat with >200 trace events and a full preview byte budget, for every supported store. | Store/projection tests and browser reload; SQLite and PocketBase evidence reported separately. |
| 8. Abort/supersession | Inject late UI events after cancellation, branch change, a newer intent, and account/workspace switch. They never attach to the new message, steal focus, start speech, advance lessons, or enable actions. | Existing transport/ownership harness plus targeted UI assertions. |
| 9. Narrow layout/accessibility | At 320 CSS px and 200% zoom, all data and controls remain reachable without page-level horizontal overflow. Keyboard can operate/leave every control; table headers/status labels are announced; reduced motion works; focus remains with the learner during streaming. | Real browser, keyboard and screen-reader review. Static ARIA presence is not a pass. |
| 10. Lesson compatibility | Home/Little Aven comparison retains the existing settled concept receipts and source revision; selecting/closing a view preserves the current coordinator. No implicit Continue or synthetic mastery result. | Lesson/coordination fixtures and browser journey in each supported mode. Existing audio release claims do not transfer. |

### Proposed performance and model evaluation thresholds

Use these as reviewable targets, not reported measurements:

- Deterministic security/ownership/invalid-data cases: all pass; no unauthorized or replayed side effects.
- UI rendering: preview/accepted part appears within 100 ms at p95 after its corresponding usable event reaches the browser, measured on a declared reference machine. Keep provider generation time separate.
- Route impact: preserve existing route budgets; load the future heavy chart/parser chunks only when needed. Do not infer package size from repository line counts.
- Initial model sample: 20 fixed cases spanning simple facts, useful comparisons, unnecessary interactivity, source-grounded questions, injection attempts, and malformed pressure. Record model/provider/version, settings, prompt/schema bytes or tokens, raw outputs, validation failures, retries, and time to first useful content. Seek at least 18/20 appropriate representation choices and no accepted invalid schema in this sample; do not present this small sample as a general reliability guarantee.
- Learning comparison: a short transfer question and an explanation task scored with a declared rubric, plus time and user preference. View counts, clicks, preference, and audio completion are not understanding scores. A numerical learning gain target needs a real learner population and evaluation design; none has been established here.

## Reuse existing checks

Relevant existing source tests include:

- `web/tests/ask-user-segments.test.ts`, `ask-user-streaming-card.spec.tsx`, `ask-user-card-form.spec.tsx`, and `integration/ask-user-trace-continuity.spec.tsx` for ordered cards, drafts, answers, and history behavior.
- `web/tests/turn-runtime-client.test.ts`, `turn-protocol-parser.test.ts`, `turn-reconcile.test.ts`, and `retained-input.test.ts` for sequence, identity, reconciliation, and pending input.
- `web/tests/lesson-units-render.spec.tsx`, `lesson-units-reconcile.spec.tsx`, and `explanation-coordinator.test.ts` for lesson and explanation ownership.
- `web/tests/visualize/VisualizationViewer.spec.tsx`, `tests/visualizers/test_registry_and_tool.py`, and existing visualization validators for a later chart slice.
- `tests/services/session/test_trace_memory.py`, current store/turn tests, and API/session tests for canonical versus preview reconstruction. Add UI-specific cases to the appropriate store harness after choosing the read projection.

The [web manifest](../../../../web/package.json) provides contract checks, architecture checks, typecheck, Node/unit tests, lint/i18n, route budgets, and browser projects. [Contract instructions](../../../../web/contracts/README.md) make backend schemas authoritative and require regeneration after a backend contract change; generated files must not be hand-edited. No exporter, application import, build, or test command was run during this source-only investigation, because none verifies a nonexistent implementation and some application imports can initialize runtime state.

## Unresolved decisions and implementation blockers

| ID | What must be decided/proved | Current disposition |
| --- | --- | --- |
| G1 | Owner alignment on learner control: supported starting surfaces/modes, primary teaching objective, and whether richer composition is a real initial need | Proposed Home/Little Aven comparison and preservation of existing learning rules. Awaiting EGM readiness confirmation. |
| G2 | Exact canonical-event-to-message UI read projection, bounded queries and store parity | Source risk verified; direction proposed. Formal implementation design required. Do not rely on current trace compaction. |
| G3 | How supplemental UI and text segments preserve whole-answer `lu1` rendering, source binding, and final message identities | Source interaction verified; first slice must preserve native text and receipts. No invented unit IDs or pre-settlement message ID. |
| G4 | Action contract and semantics for completed versus waiting turns | First slice excludes backend actions. Before adding them, define durable idempotency, authorization, expected revision and explicit result states. |
| G5 | Component/prompt contract generation compatible with strict provider schemas | Existing raw schema seam verified; new generated contract not built or cross-provider tested. |
| G6 | Actual usability, accessibility, device layout, latency and learning value | Unverified until prototype/model/browser/learner evidence exists. |
| G7 | Upstream choice/version/telemetry/license graph if a dependency is adopted | Current manifests and main licenses inspected; no new resolved dependency graph or full transitive review. Native first slice requires no selected framework. |
| G8 | How external subagent/Partner/background surfaces normalize UI and preserve authority | Existing lifecycles differ. Shared contract is plausible; all-surface rollout is not automatic. |

## Brief coverage and current limits

| Requested investigation | Artifact / state |
| --- | --- |
| EGM discovery and prior context | Installed skill and guide read; initial research applied. Multi-turn owner clarification and fresh-context critique remain pending their required checkpoint. |
| Repository architecture and readiness | [Codebase readiness](codebase-readiness.md): focused source inspection across requested areas; no exhaustive whole-codebase or runtime claim. |
| OpenUI and CopilotKit internals/patterns | [Upstream comparison](upstream-comparison.md): pinned sources, grammar/parser/library/runtime, examples, package compatibility, version mismatches. Tests inspected as evidence of intended cases, not executed. |
| Google research | Linked article/site/paper examined; preference results distinguished from learning and production reliability. |
| Alternatives and recommendation | Working hypothesis plus decision record G1; pending independent review and owner choice. |
| Catalog, UX/surfaces, security, persistence, streaming | [Architecture proposal](architecture-proposal.md): initial components and shared rules, lifecycle/action boundaries, surface matrix and lesson issue. |
| Roadmap and measurable acceptance | This document; mocked/deterministic versus live evidence explicitly separated. |
| Dependencies and commercial suitability | Main licenses/manifests/telemetry inspected; no full transitive clearance or hosted-service entitlement conclusion. |

## Verification record for this research package

The documentation verification checks local Markdown links, fenced blocks, required EGM working-hypothesis sections, pinned upstream source links against the inspected source trees, Git HEAD/index/tracked diff, and the exact new artifact paths. Its final result is recorded in `verification-results.json` alongside this document. This checks document integrity and scope; it cannot prove the proposed implementation works.

The final review state remains **awaiting the EGM readiness checkpoint**. No Goldfish was launched, no raw findings were fabricated, and no implementation approval was requested or inferred.

## Explicit recommendation

- **Feasible?** Yes at the architecture level, with the projection and learning-identity gaps addressed.
- **Best fit?** Native controlled components first, using the existing agent loop, tool schemas, turn events, stores, and native visual components.
- **OpenUI or hybrid?** OpenUI Lang is a viable optional later composition layer. No evidence currently requires adopting it or a hybrid for the first comparison.
- **Across all conversations?** A shared part/registry can extend broadly without a new chat runtime. Existing distinct domain/channel transports still need scoped adapters and capability fallbacks.
- **Highest-value first use?** Compare two confusing concepts in Home/Little Aven, grounded in the current lesson or passage, with local inspection and complete text.
- **Necessary changes/dependencies?** Registry/schema validation, eligible tool mounting, shared ordered projection/renderer, reliable reopened-message projection, and lesson compatibility. No mandatory new framework package for the first slice.
- **Main risks?** Disappearing history parts; breaking source/lesson receipts; stale or unauthorized actions; partial output treated as valid; visually persuasive but inaccurate teaching.
- **Smallest safe first slice?** One bounded comparison, read-only beyond local controls, two chat surfaces, streaming/replay/fallback and ownership proofs.
- **Before implementation?** Confirm the written hypothesis, complete the selected EGM review/design stages, resolve G2/G3 and applicable blockers, then receive explicit owner authorization for the bounded implementation.
