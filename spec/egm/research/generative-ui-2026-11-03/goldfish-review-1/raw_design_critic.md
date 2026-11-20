# Raw reviewer response: design_critic

Native task ID: `/root/genui_goldfish_synthesis/genui_design_brainstormer`

Role: Architecture & Economics-Brainstormer (dispatch title: Skeptical Architect-Brainstormer). Mode: BRAINSTORM. Completion status: completed; all mandatory documents read. Reported severity count: 0 Blocker, 4 Major, 0 Nit.

The complete native final response follows verbatim.

---

Task status: COMPLETE for the assigned read-only BRAINSTORM architecture lens. All mandatory documents were read completely. This is a concept critique, not implementation approval or a production-readiness assessment. No files were written, packages installed, application code executed, tests run, or network requests made.

Repository baseline verified: `DeepTutor`, branch `explainer`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.

No concept-level architecture Blocker was established. Four Major risks should shape the brief and subsequent draft.

1. **Major — Final-tool validation occurs too late to protect every public event.**

   **Dimension:** Architecture, resource limits, public data boundary.

   **Affected region:** `architecture-proposal.md` lines 35–37, 60–64, 108, 123–130; working hypothesis lines 23 and 57.

   **Reasoning:** The proposal requires complete server validation before accepting/publishing the final UI part. Reusing the existing dispatcher also publishes the tool invocation. In `tool_dispatch.py` lines 192–222, `stream.tool_call` receives the public invocation arguments **before** `_run_one` performs even the required-argument rejection at lines 233–243. Unless the new tool deliberately uses a public projection, rejected extra fields, oversized component data, or inappropriate display data can already enter the public trace and canonical journal. Protecting only `tool_result.metadata.tool_metadata.ui_part` does not protect that earlier path.

   The repository has a useful existing mechanism: the server-owned `ToolEventProjection` can replace displayed invocation arguments, and `ToolResult.public_result` separately controls public result data. This is a source-backed reuse opportunity absent from the proposed end-to-end boundary.

   **Strongest counterargument:** The initial component has no backend actions and its proposed inputs are ordinary comparison text. A strict schema and sensitive-argument marking may appear sufficient.

   **Assessment of counterargument:** Lack of action authority reduces mutation risk, but does not prevent excessive payload publication or bypass of the intended display-data contract. Sensitive-field declarations cannot cover every unknown field the model invents.

   **Recommendation:** State that the approved presentation contract controls **drafts, invocation traces, accepted results, and failure responses**. Use a bounded server-owned invocation projection before `tool_call` publication; expose only approved draft fields; return bounded validation errors rather than echoing rejected payloads. Keep this inside existing dispatch/public-projection mechanisms.

   **Stage impact:** Not a reason to reject the concept. Make it an explicit architectural invariant in the brief, then resolve the exact adapter during drafting before the prototype.

2. **Major — Accepted-payload limits do not bound generation, streaming, storage, or retry cost.**

   **Dimension:** Cost, quota, token economics.

   **Affected region:** `architecture-proposal.md` lines 62, 68, 72–78 and 130; `verification-and-roadmap.md` lines 42–50; `upstream-comparison.md` line 129.

   **Reasoning:** Three accepted parts, 16 KiB per part, and 48 KiB per answer bound the final product. They do not bound attempted presentation calls, argument generation, full-snapshot previews, rejected payloads, repairs, or later model rounds.

   The existing question-draft emitter is throttled by both 24-character growth and a 0.18-second interval, and suppresses unchanged payloads (`ask_user_drafts.py` lines 58–63 and 130–173). This is helpful, but it repeatedly publishes the growing payload, not a constant-size reference. `TurnEventJournal.publish` publishes and buffers every event, with batches of 25 events or 0.25 seconds; terminal flushing persists the stream. The generic dispatcher permits up to 15 calls per assistant-message execution batch, explicitly **not** a whole-turn tool budget.

   For illustration, 50 growing previews averaging 8 KiB consume roughly 400 KiB of payload for a component whose final accepted data is 16 KiB. This is an example of amplification, not a measured workload or forecast.

   Tool use also has a latency/token consequence beyond “no extra router model.” The actual chat loop documents and implements one LLM call plus dispatch per round; a normal presentation-tool round keeps its arguments/results in context and continues to another model round (`agent_loop.py` lines 436–441, 484–497 and 763–787). Compared with a direct text/table answer, that can add a completion and carry the table data into the next request. A short acceptance receipt can avoid gratuitously returning a second full copy as tool-result text, but the originating tool arguments still exist in model context.

   **Strongest counterargument:** Existing loop/provider limits and throttling already prevent infinite work, while the proposed first catalog is small. Production traffic estimates would be invented at this stage.

   **Assessment of counterargument:** Agreed that no fabricated peak QPS, deployment scale, or precise price is needed. Existing global ceilings nevertheless do not establish an appropriate incremental budget for presentation, especially when malformed generation may consume most of a turn before falling back.

   **Recommendation:** Add a concept-level resource policy: bounded presentation attempts/repairs per turn, bounded draft count and cumulative draft bytes, coalesced previews, early oversized-argument rejection, and a text fallback once the presentation budget is exhausted. Reserve accepted-part budgets across parallel calls rather than checking each call independently. Measure total additional model rounds, prompt/output tokens, rejected-output bytes, durable-event bytes, and time to useful explanation against the ordinary table baseline. Exact numeric ceilings can wait for drafting and prototype evidence.

   **Stage impact:** Architectural requirement for drafting; no need for a complete capacity plan before the concept proceeds.

3. **Major — A bounded part projection can still make reopening a long conversation unbounded.**

   **Dimension:** Database load, network payload, browser memory.

   **Affected region:** `architecture-proposal.md` lines 70–76; `verification-and-roadmap.md` lines 37 and 47–48.

   **Reasoning:** The proposal correctly avoids replaying the entire trace just to restore a card. Its bounds are per answer, however. Current SQLite `_get_messages_sync` loads every message in the session and, for each canonical assistant message, calls the trace-preview query path (`sqlite_store.py` lines 2920–2953). That existing path includes a statistics query and two bounded event selections per turn. PocketBase’s preview path also performs per-turn remote reads, including an additional head query for timing (`pocketbase_store.py` lines 1026–1067).

   Adding a separate UI projection naively to this loop would compound an existing per-message read pattern. At the proposed maximum, 200 UI-bearing answers add about 9.4 MiB of accepted UI data alone; 1,000 add about 46.9 MiB, before text, existing previews, metadata, JSON overhead, parsing, or rendering. These are arithmetic upper-bound examples, not claims about typical sessions.

   “Bounded queries” and a 100 ms event-to-render target do not answer how much work a complete session-detail request performs. A deterministic read model is not automatically an inexpensive one.

   **Strongest counterargument:** Most replies will contain no UI, guided replies normally have one part, and the existing conversation read is already unbounded. Redesigning all chat pagination would unnecessarily expand the first slice.

   **Assessment of counterargument:** A full pagination redesign need not become a prerequisite. The new contract should nevertheless avoid promising immediate full reconstruction of arbitrarily long histories using additional per-message lookups.

   **Recommendation:** Establish a bounded hydration policy for UI parts: batch selection for the visible message window, pagination or lazy loading for historical parts, and explicit on-demand restoration outside that window. Keep the canonical journal authoritative. Include one long-session fixture that measures total response bytes and query/request counts, separately from the existing “more than 200 events in one turn” fixture. Decide how many historical messages are in the initial supported window during drafting.

   **Stage impact:** Design concern before a public prototype claims scalable reopening. It does not require a new runtime or separate history store.

4. **Major — “Supplemental” UI does not yet define which new learning claims it may introduce.**

   **Dimension:** Learning architecture, source continuity, application authority.

   **Affected region:** Working hypothesis lines 27–31 and 55–58; `architecture-proposal.md` lines 19–25, 50, 112, 140 and 151–155.

   **Reasoning:** Preserving the complete raw text, valid `lu1` receipts, explicit Continue, and current explanation coordinator preserves important existing mechanisms. It does not establish that the extra comparison belongs to the same teaching scope.

   The proposed comparison allows up to four subjects and twenty rows with optional row-level source references. A technically valid comparison can introduce prerequisites, facts, qualifications, or concepts absent from the current text while remaining “supplemental.” The source confirms that lesson constraints are prompt instructions: the normal stretch limits new concepts, and the concise prompt prohibits additional top-level concepts outside the stretch. `LessonLoopCapability` contributes a prompt block; it does not inspect a comparison’s semantic content. `lu1` identifies spans in stored Markdown, and `LessonUnits` emits receipts for that authoritative text. Neither is a semantic permission system for additional component claims.

   This matters to the claim that DeepTutor owns teaching rules. A source binding to the originating answer proves lineage, not that every comparison cell is supported by a source or remains inside the active objective. An authorized source ID likewise does not prove that a particular cell follows from it.

   **Strongest counterargument:** The package explicitly says prompt rules are not deterministic guarantees, prohibits synthetic lesson identities, and excludes new automatic chart narration. Educational correctness cannot be solved by a schema.

   **Assessment of counterargument:** Those limits are appropriate. The missing decision is product scope, not a request for an automatic entailment checker.

   **Recommendation:** Resolve whether the initial comparison is:
   - A re-expression of material already established in the current answer/source; or
   - An additional explanatory artifact allowed to introduce new material through an explicit learner request.

   For the first slice, favor a clearly bounded comparison of the current concept and an explicitly requested contrast, with an inspectable basis and no claim that mounting it advances the taught batch. Distinguish source-backed assertions from the model’s explanatory synthesis. Preserve meaningful cell/claim-to-evidence relationships where needed rather than relying only on a broad originating-message reference. Human/model evaluation can assess semantic support; the backend should enforce identity, scope and declared evidence relationships.

   **Stage impact:** The allowed teaching scope is a concept-level owner decision before finalizing the brief. Detailed evidence schema and rendering placement can wait for the draft.

Unresolved owner decisions:

- Which specific learner confusion and interaction justify the first comparison over the existing Markdown table? The current example class is plausible, but “local filtering or expansion” is not yet a defined useful learner operation.
- What result would stop the work after the first experiment? The roadmap acknowledges the table baseline; the owner should endorse a concrete stopping rule if interaction offers no useful clarity/control benefit at acceptable latency.
- Are ordinary Home and Little Aven the initial rollout surfaces, with Quiet/Interactive compatibility tested as preservation only, or is generated UI inside an active audio-led stretch an initial product requirement? Those have different teaching-scope consequences.
- Is the comparison limited to re-expressing established material, or may it introduce new explanatory content? This is the concept-level issue in finding 4.
- What incremental generation/latency budget is acceptable for a visual answer compared with text? Numerical engineering limits can follow, but the preference affects whether a presentation tool round is suitable.
- Is durable restoration of all historic UI immediately required, or is bounded initial hydration with on-demand older content acceptable?
- OpenUI composition and A2UI interoperability remain later conditional decisions. No present source evidence establishes that either is necessary for one controlled comparison.

Useful surviving strengths:

- The source supports reusing the existing runtime. The inspected CopilotKit `useFrontendTool` requires CopilotKit context and maintains its own registration lifecycle; it is not a direct consumer of DeepTutor’s existing messages.
- The OpenUI distinction is substantive: the inspected React renderer accepts a library, raw response, streaming state, initial state and optional tool provider. Its state hook creates a query manager, and its validation implementation/tests leave some cases unchecked. Keeping host authority and independent complete validation is justified.
- The proposal identifies the real history problem rather than confusing canonical event persistence with session-detail reconstruction. SQLite and PocketBase source substantiate the differing current selection paths.
- The whole-answer lesson-unit hazard is real. `ChatMessageList.tsx` lines 1243–1260 restrict lesson-unit rendering to text equal to the complete message.
- Local inspection without a model call is an effective cost and continuity boundary. Excluding backend mutations from the initial slice also keeps action-contract complexity from swallowing the experiment.
- Deferring richer composition is defensible **conditionally**. A native catalog must stay small; otherwise DeepTutor could gradually rebuild the parser, prompt generator and composition lifecycle already offered upstream. The proposed measured reconsideration gate should remain explicit.
- The documents consistently distinguish source inspection, proposals, runtime verification, accessibility evidence and learning outcomes. None of my findings should be read as requiring runtime or learner experiments during this authorized research milestone.

Read receipt:

**Complete mandatory reads**

- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/design_critic.md` — complete, including universal mandates and BRAINSTORM lens.
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-brainstorm/SKILL.md` — complete.
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md` — complete, including final ChatGPT section.
- `C:/Users/Govin/.codex/attachments/46a87a27-b306-4af8-90a0-697817cf69b9/Pasted text.txt` — lines 1–910. Truncated middle output was recovered with lines 351–626.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md` — lines 1–158.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md` — lines 1–32.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md` — lines 1–8.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/generative_ui_working_hypothesis.md` — lines 1–65.
- Research directory `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/`:
  - `README.md` — lines 1–48.
  - `codebase-readiness.md` — lines 1–78.
  - `upstream-comparison.md` — lines 1–132.
  - `architecture-proposal.md` — lines 1–155; truncated lifecycle/action region recovered with lines 80–106.
  - `verification-and-roadmap.md` — lines 1–106.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md` — lines 1–193; truncated middle recovered with lines 71–181 and remaining staging rows reread.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_owner_amendments.md` — lines 1–57.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/interactive_20261102_gap_analysis.md` — lines 1–48.

**Additional project guidance/contracts**

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md` — lines 1–150.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/contracts/README.md` — complete generated-contract workflow.

**DeepTutor implementation examined**

Paths below are relative to `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`.

- `deeptutor/runtime/coordination/journal.py` — complete, lines 1–97.
- `deeptutor/agents/loop/ask_user_drafts.py` — complete, lines 1–193.
- `deeptutor/services/session/event_preview.py` — complete, lines 1–154.
- `deeptutor/capabilities/lesson/loop.py` — complete, lines 1–101.
- `deeptutor/capabilities/lesson/prompts/en/stretch.md` — complete, lines 1–4.
- `deeptutor/capabilities/lesson/prompts/en/concise.md` — complete, lines 1–10.
- `deeptutor/capabilities/lesson/units.py` — lines 1–150.
- `web/lib/lesson-units.ts` — lines 1–165.
- `web/components/chat/home/LessonUnits.tsx` — lines 1–190.
- `deeptutor/core/tool_protocol.py` — lines 145–220 and search excerpts identifying raw schema support around lines 82–96.
- `deeptutor/runtime/agentic/tool_dispatch.py` — lines 1–125, 175–275, 350–450 and 850–950.
- `deeptutor/agents/loop/agent_loop.py` — lines 405–515, 755–840, 1210–1265 and 1375–1415; bounded search excerpts for loop, draft and dispatch locations.
- `deeptutor/runtime/agentic/loop.py` — lines 175–260.
- `deeptutor/services/session/sqlite_store.py` — lines 2820–2880 and 2915–3045; additional search excerpts locating event limits/preview selection.
- `deeptutor/services/session/pocketbase_store.py` — lines 1000–1075; additional search excerpts locating event limits/preview paths.
- `web/features/chat/messages/ChatMessageList.tsx` — lines 970–1010 and 1215–1270; additional search excerpts locating lesson rendering.
- `web/components/chat/home/AskUserOptions.tsx` — search excerpts only for draft and final metadata locations.
- `web/features/chat/model/explanation.ts` — search excerpts only for content revision, current batch and receipt-related identity.
- Other discovery searches returned bounded matching lines in `deeptutor/runtime/agentic/client.py`, `labeled_step.py`, `tool_arg_guard.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/tools/ask_user.py`, and chat prompt files. These were discovery excerpts, not full-file reviews or independent grounds for findings.

**Upstream examined**

- `C:/Users/Govin/Desktop/deeptutor/.tmp/genui-openui-20261103/` — Git HEAD verified as `9f01894faedefe9dc1ea6a04d60a174255fcff34`.
  - `packages/react-lang/package.json` — complete.
  - `packages/lang-core/package.json` — complete.
  - `packages/react-lang/src/Renderer.tsx` — targeted search excerpts covering renderer inputs, tool provider and state-hook invocation.
  - `packages/react-lang/src/hooks/useOpenUIState.ts` — targeted search excerpts covering parsing, blocked state, hydration, query manager, mutations and retry handling.
  - `packages/lang-core/src/library.ts` — targeted option/description excerpts.
  - `packages/lang-core/src/parser/validation.ts` — targeted validation/default/pruning/unchecked-schema excerpts.
  - `packages/lang-core/src/parser/__tests__/materialize.validation.test.ts` — targeted unchecked composite, array, integer and partial-validation cases.
- `C:/Users/Govin/Desktop/deeptutor/.tmp/genui-upstream-20261103/CopilotKit/`:
  - `packages/react-core/src/v2/hooks/use-component.tsx` — complete.
  - `packages/react-core/src/v2/hooks/use-frontend-tool.tsx` — complete, lines 1–57.
  - `packages/a2ui-renderer/src/react-renderer/create-catalog.tsx` — complete.
- Supplied source-directory names were inventoried under the three specified scratch roots. No upstream application was run.

**Failed/incomplete reads and limitations**

- One read-only process launch failed with Windows error 1450, insufficient system resources. The required brief and architecture-map reads were subsequently completed successfully.
- Several combined outputs were truncated. All mandatory document gaps were reread as listed above; none remain incomplete.
- CopilotKit `git rev-parse HEAD` failed because the supplied source directory lacks Git metadata. The accompanying `CopilotKit-tree.json` envelope displayed SHA `085dfe3fc005db219743548733e7811ae5f0794f`; its single-line tree was unexpectedly huge and tool-truncated. I did **not** read the full tree or independently verify every retrieved blob against it.
- An attempted `README.md` read inside that CopilotKit source directory failed because that file is absent. It was optional discovery, not a mandatory document.
- No claim here verifies the research package’s complete upstream capability matrix, current online documentation, licenses, telemetry behavior, executable compatibility, production security, accessibility, or learning effectiveness. Upstream checks were limited to the relevant local source seams above.
- No prohibited `data/`, `.env`, credentials, unrelated untracked contents, parent conversation, memory, or other reviewers’ findings were read.
