# Raw reviewer response: structural

Native task ID: `/root/genui_goldfish_resume/genui_structural_retry_brainstormer`

Role: Long-Term Tech Debt & Maintenance Brainstormer. Mode: BRAINSTORM. Completion status: completed on retry 1 of 1; all mandatory documents read. Reported severity count: 0 Blocker, 5 Major, 0 Nit. Original task `/root/genui_goldfish_synthesis/genui_structural_brainstormer` was interrupted/incomplete and returned no report.

The complete native final response follows verbatim.

---

Native task ID: `/root/genui_goldfish_resume/genui_structural_retry_brainstormer`  
Mode: **BRAINSTORM**  
Lens: **Long-Term Tech Debt & Maintenance**

This is a new, independent replacement review. I did not receive, reconstruct, or infer the interrupted reviewer’s report.

The proposal is suitable for continued concept development, with **five Major maintainability risks and no concept-stage Blocker**. Native components remain a defensible first experiment; the evidence does not yet justify treating the registry as a permanent general UI platform. The conditions below concern architectural commitments and support obligations. They do not require final implementation schemas or numerical tuning during brainstorming.

**Read receipt and boundaries**

Repository checks returned branch `explainer` and HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`, matching the requested baseline.

All mandatory documents were read completely:

| Document | Complete ranges read |
|---|---|
| Installed `agents/structural.md` | 1–65 |
| Installed `docs/codex.md` | 1–117 |
| Installed `skills/egm-brainstorm/SKILL.md` | 1–264 |
| Repository `AGENTS.md` | 1–158 |
| Repository `AGENT.md` | 1–32 |
| Repository `CODEX.md` | 1–8 |
| `spec/README.md` | 1–150 |
| `spec/egm/generative_ui_working_hypothesis.md` | 1–65 |
| Frozen packet `README.md` | 1–48 |
| Frozen packet `codebase-readiness.md` | 1–78 |
| Frozen packet `upstream-comparison.md` | 1–132 |
| Frozen packet `architecture-proposal.md` | 1–155 |
| Frozen packet `verification-and-roadmap.md` | 1–106 |
| Existing `spec/egm/concepts_brief.md` | 1–193 |
| `conversational_explainer_owner_amendments.md` | 1–57 |
| `interactive_20261102_gap_analysis.md` | 1–48 |
| Supplied mission attachment | 1–150, 151–350, 351–550, 551–750, 751–910 |

The mandatory repository and mission reading totals 2,140 lines, plus 446 lines of installed review instructions.

Two combined outputs were truncated. I recovered the entire upstream comparison and architecture proposal in separate bounded reads, and recovered the historical brief’s affected middle with a separate 108–150 read. The complete codebase-readiness and verification-roadmap texts were visible in the original result. No mandatory range remains unread.

Additional source reads were deliberately narrow:

- `deeptutor/core/tool_protocol.py`: 1–130.
- `web/contracts/README.md`: complete, 1–15.
- `deeptutor/services/session/event_preview.py`: complete, 1–154.
- `deeptutor/services/session/sqlite_store.py`: 2813–2882.
- `deeptutor/services/session/pocketbase_store.py`: 1005–1054.
- `web/components/chat/home/AskUserOptions.tsx`: 120–157 and 265–339.
- `web/features/chat/messages/ChatMessageList.tsx`: 427–501 and 1210–1275.
- `web/components/quiz/QuizFollowupTabBody.tsx`: 540–634.
- `deeptutor/runtime/agentic/client.py`: 573–629.
- `web/contracts/parse/turn-event.ts`: 1–85.
- Focused `rg` searches located these regions; search hits were discovery evidence rather than claims of complete file reads.

I did not read other reviewer reports, raw review artifacts, or the three prohibited supplementary research documents. No filesystem writes, implementation, dependency changes, application execution, tests/builds, experiments, commits, or pushes occurred.

**Numbered findings**

1. **Original severity: Major. Dimension: Long-Term Tech Debt & Maintainability. A “single registry” needs a precise ownership boundary before it becomes a framework.**

   The proposed entry combines component schema, validation, renderer, surface eligibility, local events, optional backend actions, limits, fallback generation, and compatibility policy. That is a useful inventory, but it spans Python execution, generated contracts, React implementation, and runtime authorization. If “same approved definitions” becomes a shared executable registry or a growing polymorphic dispatcher, the first comparison can create a second plugin system with its own loading, capabilities, versioning, and policy interpretation. See [architecture proposal, lines 35–37](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:35).

   Current source establishes a directional contract: backend wire definitions generate frontend artifacts. `ToolDefinition.raw_parameters` passes a JSON Schema object into the model-facing tool declaration; that operation does not itself implement semantic validation or renderer registration. See [contract ownership](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/contracts/README.md:3) and [schema passthrough](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/core/tool_protocol.py:78).

   **Maintainability requirement:** distinguish a backend-owned, serializable component/data contract from frontend renderer bindings and surface host policy. Generate schemas and types across that boundary; keep authoritative permission decisions in the existing server owners. Renderer modules must not become an alternative policy registry. A dedicated comparison tool and a small static renderer map are enough initially.

   **Strongest opposing argument:** keeping the metadata together reduces drift and makes the catalog understandable. That argument survives if “together” means one authoritative semantic definition with generated artifacts and explicit host bindings. It does not require a cross-language execution framework.

   **Stage impact:** settle the direction of ownership in the concept brief. Exact source files, generator layout, and validator implementation belong in the formal draft. This is a condition before implementation, not a reason to demand a generic registry now.

2. **Original severity: Major. Dimension: Long-Term Tech Debt & Maintainability. The fallback promise needs a component retirement policy independent of keeping every renderer alive.**

   The proposal promises readable unknown-version handling, every comparison cell in its text alternative, deterministic text derivation, and either continued v1 support or an explicit migration. Those promises leave an important lifetime choice unresolved: what happens when the old renderer and its version-specific text generator are deliberately removed, or when a deployment rolls back after accepting newer parts? “Support v1 while saved v1 content is supported” does not define when saved learning content can become text-only. See [fallback and upgrade cases, lines 82–90](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:82) and [comparison completeness requirement, line 112](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:112).

   Preserving ordinary companion prose is helpful, but the proposal does not establish that this prose always contains every accepted row, caveat, or future chart point. A fallback generated only by the missing component version cannot guarantee that completeness.

   **Maintainability requirement:** choose a durable readability policy. Options include an accepted, deterministic text projection retained with the canonical acceptance record, or a stable semantic representation that an intentionally version-independent fallback can render. Such a projection would be derived from the accepted payload, not independently generated competing truth. Define whether historical interactivity is promised indefinitely or may retire into complete text. Require reversible, deterministic data migration if migration is selected.

   **Strongest opposing argument:** one comparison renderer is cheap to retain, and persisting extra fallback material adds storage and consistency concerns. That is credible for the prototype. It becomes less convincing when the catalog, renderer dependencies, and historical versions grow. The concept should choose the support promise before that growth makes retirement politically difficult.

   **Stage impact:** historical readability is a concept commitment. Encoding, migration mechanics, support windows, and rollback fixtures belong in the draft. Do not interpret this as a requirement to build a migration engine for v1.

3. **Original severity: Major. Dimension: Long-Term Tech Debt & Maintainability. A shared renderer will not by itself stop per-component changes from spreading across stores and surfaces.**

   The packet recognizes this risk, and source confirms it. Home separates process, cards, and answer blocks, while Little Aven has a different conditional rendering path. Home only invokes lesson-unit rendering when a text block equals the whole message; Little Aven selects its lesson path separately. See [Home block classification](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:427), [whole-message lesson condition](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1243), and [Little Aven’s branches](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx:584).

   Persistence also has separate selection behavior. SQLite explicitly reserves named card channels before compaction; PocketBase first fetches a bounded event tail. Sharing the final compactor does not make those selectors equivalent. See [SQLite selection](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py:2830) and [PocketBase selection](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/pocketbase_store.py:1026).

   **Maintainability requirement:** make the reusable boundary the accepted semantic part plus one deterministic lifecycle/projection contract. Keep component-specific data out of store selectors and surface-specific ordering logic wherever practical. A new catalog entry should ordinarily add its schema, validator, renderer, and focused cases—not another series of special conditions in every store and chat surface.

   Require a declared support matrix and reusable fixtures that establish agreement on accepted IDs, ordering, terminal state, fallback text, and lesson receipts. Store and surface adapters can differ internally while meeting that contract.

   **Strongest opposing argument:** extracting a universal message reducer before the first component could create more debt than two explicit integrations. That objection is justified. The first slice should identify and consolidate only the shared behavior it actually exercises. The requirement is to avoid repeated per-component branching, not to rewrite the existing message system.

   **Stage impact:** the concept must limit advertised surfaces and stores to those qualified. The formal draft should select the projection boundary and minimal shared fixture set. The packet already marks projection and lesson identity as pre-implementation decisions; this finding reinforces those gates rather than inventing a new gate.

4. **Original severity: Major. Dimension: Long-Term Tech Debt & Maintainability. Final payload limits are insufficient as the resource contract for streaming and replay.**

   The proposed three-part, 16 KiB-per-part and 48 KiB-per-answer limits bound accepted output. They do not alone bound cumulative draft bytes, draft frequency, rejected tool attempts, superseded provisional revisions, parser work, or events accumulated before the final acceptance. The proposal also calls for rate and nesting budgets, but does not yet define one owner for this complete lifecycle. See [payload limits](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:76) and [resource requirement](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:130).

   The existing provider callback can enqueue accumulated tool arguments as preview data; draft delivery is conditional on provider capability. Existing question extraction has separate preview and settled behavior. These are useful seams, not proof of a generic resource contract. See [argument preview callback](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/agentic/client.py:587) and [question preview lifetime](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/AskUserOptions.tsx:313).

   **Maintainability requirement:** assign responsibility for bounding the whole presentation attempt—from raw argument accumulation through draft publication, client reduction, final acceptance, and historical projection. Decide which provisional data is disposable, whether draft updates are coalesced, and how repeated invalid attempts terminate. The read projection must have bounded work as well as bounded response size.

   **Strongest opposing argument:** existing turn/token limits and the tiny component make elaborate quotas unnecessary. That is partly justified. Reuse existing limits and add only missing controls. However, a token ceiling does not necessarily bound the number of accumulated-prefix previews or the cost of replaying them. Avoid treating the final serialized-part limit as the complete answer.

   **Stage impact:** accept the end-to-end resource ownership principle at concept stage. Exact thresholds, coalescing intervals, storage selection, and performance fixtures are draft details. No claim is made here that the present application has a demonstrated resource exploit.

5. **Original severity: Major. Dimension: Long-Term Tech Debt & Maintainability. Native-first needs an explicit stop condition so it does not quietly become a custom composition language.**

   The packet correctly acknowledges that OpenUI already provides component definitions, prompt generation, composition, and partial parsing. It also records the cost of maintaining a native contract. Deferring that dependency reduces immediate coupling, but the opposite debt is real: repeated requests for nested layouts, bindings, expressions, and generic actions could rebuild those facilities piecemeal. See [native cost and counterargument](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:13) and [upstream library/prompt facilities](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/upstream-comparison.md:23).

   A comparison may also fail the simpler markdown-table baseline. In that case, retaining a general presentation platform because its infrastructure has already been written would preserve maintenance cost without demonstrated learner value.

   **Maintainability requirement:** treat the first component as a reversible experiment. Revisit the architecture before adding arbitrary nesting, expression evaluation, generic bindings, or a general action dispatcher. Reuse the same tasks and catalog for a later native-versus-OpenUI comparison. If local disclosure/filtering adds no useful value, retain the table and stop expansion. This follows the packet’s own [baseline challenge](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/verification-and-roadmap.md:9).

   **Strongest opposing argument:** a future parser has real lifecycle, compatibility, and security costs; adopting it preemptively would be wasteful. That argument survives. The requirement is a reconsideration trigger, not dependency adoption or a speculative multi-renderer abstraction.

   **Stage impact:** the owner should accept the experiment’s stop/reconsideration rules now. Actual model, browser, learning, and comparative evidence belongs to later authorized stages. The current review does not authorize those experiments.

**Owner choices that remain material**

The concept can advance without resolving detailed implementation mechanics, but it should make these choices explicit:

- Whether historical content is promised complete readability only, or permanent historical interactivity as well.
- Whether backend-owned semantic schemas and generated artifacts are the sole contract authority, with host renderer bindings kept separate.
- Which initial surface/store combinations will be supported and qualified.
- Whether the first comparison is a disposable learning experiment with a markdown-table baseline, rather than a commitment to a general UI platform.
- Whether richer composition triggers architectural reconsideration before native nesting, bindings, or generic actions are added.

**Surviving strengths**

The proposal avoids the most expensive coupling choices: it preserves the existing turn runtime and journal, excludes backend mutations from the first slice, keeps model-provided data separate from executable component code, and does not import a second chat store or provider. Its explicit draft/final distinction, source identity caution, lack of synthetic lesson IDs, and separate action authority are substantive protections against future state-machine duplication.

The first comparison also exercises difficult boundaries without requiring a chart library, sandbox, assessment rewrite, or general form system. Local view state being disposable initially is a useful reduction in replay obligations.

The Conversational Explainer approval history remains distinct. Its owner-adopted return policy and separate Interactive release dependency are historical constraints, not Generative UI approval or evidence of passing live speech gates.

**Uncertainty and failures**

This review establishes source-supported maintenance risks, not working integration behavior. No runtime, accessibility, provider, learner, or performance result is claimed. Upstream behavior was evaluated from the frozen packet’s pinned evidence; I did not independently re-fetch upstream repositories or verify subsequent releases.

Initial PowerShell reads returned delayed empty sessions and later completed successfully. A read-only `node_repl` fallback failed with “trusted Node process exited unexpectedly; kernel reset”; no successful filesystem read came from that fallback. The review continued through authorized read-only PowerShell calls. Output truncations were recovered as described above.

The five severities above are the original severities of this replacement report. None is a reconstructed severity from the interrupted review.
