# Raw reviewer response: comprehension

Native task ID: `/root/genui_goldfish_synthesis/genui_comprehension_brainstormer`

Role: UX & Ergonomics-Brainstormer. Mode: BRAINSTORM. Completion status: completed; all required reads complete. Reported severity count: 0 Blocker, 4 Major (one conditional on audio-led/guided modes), 2 Nit.

The complete native final response follows verbatim.

---

1. **Major — The first slice has a component, but not yet a sufficiently specific learning task or representation-choice rule.**

   **Dimension:** UX & Developer Ergonomics.

   **Affected regions:** Working hypothesis §§Learning interaction hypothesis and Key Decisions; architecture-proposal.md:19–20, 106–117; verification-and-roadmap.md:7–9, 31–32, 49–50.

   **Evidence:** The proposal selects comparison for “meaningful contrasts” and tests whether it is “helpful,” while leaving the teaching objective among G1’s unresolved decisions. Its acceptance plan appropriately includes a Markdown-table baseline, but does not identify a concrete contrast task, the misconception it addresses, the useful local operation, or a rubric distinguishing an appropriate component from unnecessary interactivity. The examined upstream `useComponent` implementation supplies registration, description and rendering; it does not supply this pedagogical decision.

   **Usability friction and rationale:** A valid comparison can still be an expensive restatement of a table. Without a declared task, developers cannot tell whether filtering or disclosure improves the explanation, and reviewers cannot consistently score the proposed 18/20 representation-choice threshold. The investigation’s cited generative-UI preference work is explicitly distinguished from learning evidence; it does not fill this gap. The mission also asks for an inspectable selection policy rather than leaving all pedagogical decisions inside a prompt.

   **Strongest counterargument:** This is a hypothesis, and a prototype is how the team discovers which comparisons help. The document already recognizes that ordinary Markdown may be sufficient and avoids claiming educational effectiveness.

   **Recommendation / ergonomic requirement:** Before drafting the first slice, select a small, concrete learning task and state: the intended contrast; what the learner should be able to explain afterward; when text/table is sufficient; what local interaction adds; and when the agent must decline the component. Make this an inspectable policy and evaluation rubric, without adding another classifier model. Mark learning-science rationale as either sourced evidence or a DeepTutor hypothesis.

   **Stage impact:** A concept-definition gap, not a reason to abandon native components. Resolve the first task and decision standard before implementation approval; empirical educational benefit remains a later evaluation gate.

2. **Major, conditional on including audio-led/guided modes — Placement and supported modes need a product decision, not only a G3 wiring solution.**

   **Dimension:** UX & Developer Ergonomics.

   **Affected regions:** Architecture-proposal.md:29, 60–68, 138–140, 151–155; verification-and-roadmap.md:17, 40, 68–70; concepts_brief.md:11–15 and 143–148.

   **Evidence:** The proposal allows explanatory text before and after the display, requires the entire companion text to retain the authoritative lesson-unit path, calls the view supplemental, and also recommends one principal teaching view in guided learning. It adds no new automatic narration target.

   I independently checked the current source:
   
   - `ChatMessageList.tsx:1243–1260` uses `LessonUnits` only when a text block equals the complete message, or when the unsplit body equals it.
   - `QuizFollowupTabBody.tsx:584–625` has its own segmentation and lesson-rendering branches.
   - `explanation.ts:262–272` admits teaching against completed, persisted, displayed receipts with exact target identity; its Home branch requires the `lu1` batch and source revision.

   **Usability friction and rationale:** A learner in Quiet Mode can be shown a visually principal comparison while speech continues teaching the companion prose as the authoritative target. The learner then has to infer whether to follow the table, the current spoken concept, or the surrounding text. Preserving receipts prevents incorrect advancement, but does not by itself make that experience coherent. Chronological interleaving and a single whole-answer lesson presentation also make different demands on the visible arrangement.

   **Strongest counterargument:** G3 explicitly acknowledges the whole-answer issue, and keeping new UI supplemental with no new narration target is a deliberate, smaller first step. Exact layout belongs in the formal design.

   **Recommendation / ergonomic requirement:** Decide the first slice’s supported modes and teaching role. A defensible initial rule is one clearly supplemental comparison adjacent to the intact authoritative concept text, with no implication that the Explainer is teaching the component. If audio-led modes are included, specify what the learner is directed to inspect and test that complete listen–inspect–ask–return journey. Do not inherit previous audio release approval for this new presentation behavior.

   **Stage impact:** Not a blocker to brainstorming or drafting. Supported modes and principal-versus-supplemental behavior are owner scope decisions; exact rendering/receipt mechanics are subsequent design work. Audio-led release is conditional on a coherent journey.

3. **Major — Local inspection and the next question need an explicit handoff of visible context.**

   **Dimension:** UX & Developer Ergonomics.

   **Affected regions:** Architecture-proposal.md:22–23, 78, 82, 96–100, 112; codebase-readiness.md:55.

   **Evidence:** Filters, expansion and subject focus are local and initially disposable. Conversation continuation can ask about a selected row, but the proposal does not say what immutable selection accompanies that submission. The examined native explanation coordinator identifies verified text/source targets and revisions; the examined message renderers do not establish a generic comparison-row target contract. The research itself notes that persisting a UI click does not automatically make subsequent turns understand it.

   **Usability friction and rationale:** After focusing one subject or filtering to one row, “Why does this happen?” naturally refers to what the learner sees. A model receiving only the original question and complete comparison can answer about a different relationship. Requiring the learner to retype row labels defeats the promised reduction in cognitive effort. Persisting every filter operation would create needless history and is unnecessary.

   **Strongest counterargument:** The initial slice contains no server actions, and learners can use ordinary explicit questions. A richer row-question affordance can be deferred.

   **Recommendation / ergonomic requirement:** Define a bounded context capture **when the learner submits a question**: originating block/revision, relevant approved row/subject IDs and their readable labels, plus the learner’s retained text. Resolve it through the existing authenticated conversation/explanation path. No model request or durable event is needed for each filter. If contextual row questions are deferred, make that limitation explicit and do not imply that local focus is automatically understood.

   **Stage impact:** Resolve the intended follow-up behavior in the concept brief. Exact submission fields belong in design. This does not justify a generic UI action API or a new runtime.

4. **Major — “Source-grounded comparison” needs a semantic evidence rule beyond authorized reference resolution.**

   **Dimension:** UX & Developer Ergonomics.

   **Affected regions:** Architecture-proposal.md:50, 63, 108–114; verification-and-roadmap.md:32, 49–50; working hypothesis:21, 27 and 55.

   **Evidence:** Comparison rows have optional `source_refs`, while multiple subjects’ cells share the row. The server checks references and scope, but neither the proposed schema nor the evaluation description specifies which source supports which assertion, or when a comparison is an illustrative synthesis. The later chart entry does explicitly distinguish observed from illustrative data.

   **Usability friction and rationale:** Aligned cells invite the reader to treat entries as directly comparable and equally evidenced. A row-level citation can ambiguously cover an accurately quoted cell, an inferred contrast and an unsupported generalization. Valid, authorized source IDs do not establish those relationships. This matters for the proposed first use of comparing concepts grounded in a lesson or selected passage.

   **Strongest counterargument:** Many ordinary educational comparisons need no per-cell citation, and row-level references can be adequate. Schema validation cannot prove factual entailment; imposing fine-grained references everywhere could overwhelm both the model and learner.

   **Recommendation / ergonomic requirement:** State a semantic rule proportionate to the task: distinguish source statements from teaching synthesis or illustrative examples; retain relevant qualifications; and make it possible to identify which assertions a reference supports when subjects use different evidence. Assess this in the teaching rubric. Do not present reference resolution or schema acceptance as factual verification, and do not require citation clutter for every general explanatory cell.

   **Stage impact:** A concept-level grounding requirement for the first source-based comparison. Precise schema granularity can be chosen during drafting; factual quality requires expert/model/learner evaluation rather than validator claims.

5. **Nit — Complete text availability should not become simultaneous duplication, and narrow layouts should preserve the comparison task.**

   **Dimension:** UX & Developer Ergonomics.

   **Affected regions:** Architecture-proposal.md:29, 54, 76 and 112; verification-and-roadmap.md:39.

   **Evidence:** The proposal requires complete companion text and a derived text alternative containing every cell, while allowing up to 20 comparison rows and proposing stacked subject sections at narrow widths. It already favors progressive disclosure and one principal teaching view.

   **Usability friction and rationale:** Displaying prose, a comparison and its complete linear alternative together can repeat the same material several times. Stacking complete subject sections can also separate the two cells the learner is trying to contrast, increasing scrolling and memory demands.

   **Strongest counterargument:** The progressive-disclosure rule already permits a sensible implementation; no final design has selected simultaneous duplication or a particular mobile layout.

   **Recommendation / ergonomic requirement:** Preserve all information in the accepted record and accessible alternative, while choosing one default presentation. On narrow screens, test dimension-by-dimension paired comparisons rather than assuming subject-by-subject stacking preserves usefulness. Test locating a particular difference and qualification, not only overflow and control reachability.

   **Stage impact:** Drafting/prototype acceptance detail. No concept blocker and no need to expand the component catalog.

6. **Nit — Failure states need distinct, actionable learner and developer recovery contracts.**

   **Dimension:** UX & Developer Ergonomics.

   **Affected regions:** Architecture-proposal.md:80–90 and 108; upstream-comparison.md:15–17 and 25; verification-and-roadmap.md:35.

   **Evidence:** The proposal requires a visible unavailable-view explanation, safe text and ordinary follow-up/retry. It does not distinguish what retry means for invalid generated data, an unavailable renderer version, an expired source, or a cancelled turn. Independently checked OpenUI `Renderer.tsx:90–137` retains last successfully rendered children on error, while `170–179` returns no node for an unknown renderer—confirming that host-owned terminal error behavior is necessary.

   **Usability friction and rationale:** A generic Retry can suggest that a cancelled or historically completed lesson will resume, or regenerate an entire answer when only the view failed. Conversely, raw schema paths and parser diagnostics make poor learner messages.

   **Strongest counterargument:** Exact microcopy and error codes are implementation details; the proposal already requires visible failure and preservation of text.

   **Recommendation / ergonomic requirement:** In the formal design, distinguish “read the saved text,” “ask for another explanation,” source recovery and a permitted regeneration. State which operation a retry performs and preserve the learner’s question and lesson position. Developers need structured, bounded validation diagnostics; learners need the consequence and next action. Keep hidden answers and private metadata out of both public props and disclosure traces.

   **Stage impact:** Drafting requirement, not a reason to delay this brainstorm.

**Owner decisions to carry forward**

- The concrete first comparison task and criterion for preferring an ordinary Markdown table.
- Supported initial modes, and whether the comparison is supplemental or itself a teaching target.
- Whether the first slice supports follow-up questions grounded in locally focused rows/subjects.
- The visible distinction between source-supported assertions and illustrative teaching synthesis.

These decisions do not require selecting a larger framework or authorizing implementation now.

**Surviving strengths**

- A native comparison can test the relevant UX without importing a second chat runtime. The inspected upstream sources support borrowing registration and lifecycle patterns while retaining DeepTutor’s host authority.
- Keeping local inspection separate from assessment, Continue and backend mutations reduces both learner ambiguity and developer complexity.
- Canonical-history restoration, complete readable alternatives and accurate source/lesson identity are treated as product requirements rather than optional trace features.
- The roadmap explicitly compares against Markdown, separates preference from understanding and avoids claiming current educational effectiveness.
- Deferring composition and interoperability until an actual unmet task exists is justified for this first slice. None of the findings establishes an immediate need for OpenUI, A2UI or CopilotKit runtime adoption.

**Read receipt and limits**

Roots used below:

- `D = C:/Users/Govin/Desktop/deeptutor/DeepTutor`
- `P = C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0`
- `O = C:/Users/Govin/Desktop/deeptutor/.tmp/genui-openui-20261103`
- `U = C:/Users/Govin/Desktop/deeptutor/.tmp/genui-upstream-20261103`

Required files read completely:

- `P/agents/comprehension.md` — full file, read first.
- `P/skills/egm-brainstorm/SKILL.md` — full file.
- `P/docs/codex.md` — full file.
- `C:/Users/Govin/.codex/attachments/46a87a27-b306-4af8-90a0-697817cf69b9/Pasted text.txt` — lines 1–910, completed through bounded rereads.
- `D/AGENTS.md` — 1–158.
- `D/AGENT.md` — 1–32.
- `D/CODEX.md` — 1–8.
- `D/spec/README.md` — 1–150.
- `D/spec/egm/generative_ui_working_hypothesis.md` — 1–65.
- `D/spec/egm/research/generative-ui-2026-11-03/README.md` — 1–48.
- `D/spec/egm/research/generative-ui-2026-11-03/codebase-readiness.md` — 1–78.
- `D/spec/egm/research/generative-ui-2026-11-03/upstream-comparison.md` — 1–132.
- `D/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md` — 1–155.
- `D/spec/egm/research/generative-ui-2026-11-03/verification-and-roadmap.md` — 1–106.
- `D/spec/egm/concepts_brief.md` — 1–193.
- `D/spec/egm/research/conversational_explainer_owner_amendments.md` — 1–57.
- `D/spec/egm/interactive_20261102_gap_analysis.md` — 1–48.

Focused primary source actually read:

- `D/web/features/chat/messages/ChatMessageList.tsx` — 415–525, 940–1000, 1190–1275, plus symbol/search matches for block construction, `LessonUnits`, segment extraction and specialized branches.
- `D/web/components/quiz/QuizFollowupTabBody.tsx` — 550–634, plus lesson/segment symbol matches.
- `D/web/features/chat/model/explanation.ts` — 237–295, plus source/receipt/intent/Continue symbol matches.
- `D/web/components/chat/home/AskUserOptions.tsx` — symbol/search matches around `extractMessageSegments`; not a complete implementation read.
- `D/web/components/chat/home/LessonUnits.tsx` and `D/web/lib/lesson-units.ts` — search matches for settled receipts, raw code-point indexing and `lu1`; not full files.
- `D/deeptutor/agents/_shared/tool_composition.py` — search matches covering mounting flags, context gates, whitelist behavior and `ask_user`; not a full file.
- `O/packages/react-lang/src/Renderer.tsx` — 80–190, plus renderer API/streaming/tool-provider symbol matches.
- `O/packages/lang-core/src/library.ts` — `defineComponent`, `createLibrary`, registry/root/collision and description-generation search matches; not a full file.
- `U/CopilotKit/packages/react-core/src/v2/hooks/use-component.tsx` — 1–92, full file.

Independent checks completed:

- Repository branch is `explainer`; HEAD is `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.
- The Home whole-message lesson rendering condition exists.
- Little Aven shares extraction but has separate rendering branches.
- The explanation coordinator requires exact completed/persisted/displayed receipt identity.
- OpenUI can omit unknown renderers and preserve last-good children.
- CopilotKit `useComponent` forwards inferred/cast arguments into a registered component; this wrapper is not an independent application validation boundary.

Failed/truncated reads:

- The initial aggregate document output was truncated; all mandatory documents were subsequently read fully in bounded outputs.
- The first attempted CopilotKit hook path under `.tmp/genui-copilotkit-20261103/packages/...` did not exist. That directory contains the guide, not the monorepo. The actual hook was located under `U/CopilotKit` and read fully.
- No mandatory read remains incomplete.

**Completion status:** Complete for the delegated BRAINSTORM UX/developer-ergonomics lens. No concept Blocker found. Runtime behavior, accessibility, learning benefit, current online upstream changes, full persistence implementation and upstream snapshot byte-to-commit identity were not independently qualified. No files were written; no application, install, network request or test was executed; no memory/history or other reviewers’ findings were retrieved.
