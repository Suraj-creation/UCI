# Builtin tool wrappers

## Overview

Built-in wrappers implement BaseTool schemas, validate/normalize model arguments and delegate work to focused tool/service modules. Metadata catalogs keep process bootstrap import-cheap. The complete descriptor table below includes capability-owned and partner-only tools, not just composer toggles.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py) | Built-in tool implementations and metadata. |

## Interface

- `class BrainstormTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:BrainstormTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:BrainstormTool.execute].
- `class RAGTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:RAGTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:RAGTool.execute].
- `class KbFilesTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:KbFilesTool] — Enumerate what a knowledge base holds — the query ``rag`` cannot serve. Retrieval returns passages; it cannot report how many documents a KB holds or whether a named file is in it. The chat system prompt carries a truncated inventory for exactly this reason; this tool serves the full list and nam...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:KbFilesTool.execute].
- `class KnowledgeFrontierTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:KnowledgeFrontierTool] — Discover recent research that extends an attached knowledge base.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:KnowledgeFrontierTool.execute].
- `class WebSearchTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:WebSearchTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:WebSearchTool.execute].
- `class ReasonTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:ReasonTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:ReasonTool.execute].
- `class PaperSearchToolWrapper(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:PaperSearchToolWrapper].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:PaperSearchToolWrapper.execute].
- `class ZoteroSearchToolWrapper(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:ZoteroSearchToolWrapper] — Search the user-supplied Zotero library through the public Web API.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:ZoteroSearchToolWrapper.execute].
- `class GeoGebraAnalysisTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:GeoGebraAnalysisTool] — Analyze a math-problem image and generate GeoGebra visualization commands.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:GeoGebraAnalysisTool.execute].
- `class ReadSourceTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:ReadSourceTool] — Load the full text of an attached Space source by its manifest id. The chat pipeline auto-enables this tool whenever a turn has any non-image attached source (notebook record, book reference, reading unit, history session, question-bank entry, or document attachment). The per-turn full-text paylo...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:ReadSourceTool.execute].
- `class ReadMemoryTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:ReadMemoryTool] — Read the current user's L3 cross-surface Memory. Returns the concatenation of the four L3 markdown documents (recent / profile / scope / preferences). Multi-user-safe: paths resolve to the active user via the runtime's ContextVars.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:ReadMemoryTool.execute].
- `class WriteMemoryTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:WriteMemoryTool] — Persist an explicit user preference into the L3 ``preferences.md``. The only chat-mode write into memory. Other memory docs are updated through the Memory workbench by the user manually. This tool is for moments when the user *explicitly* states a preference — speak it back to them only if natura...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:WriteMemoryTool.execute].
- `class WebFetchTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:WebFetchTool] — Fetch a specific URL and return readable markdown. The actual fetch / extract / safety logic lives in ``deeptutor.tools.web_fetch`` so this wrapper stays free of network code — easier to unit-test the BaseTool boilerplate without spinning up an httpx mock.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:WebFetchTool.execute].
- `class ListNotebookTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:ListNotebookTool] — List the user's notebooks, or list the records inside one notebook. Two-mode discovery tool. Auto-mounted by the chat pipeline iff the user has at least one notebook. The tool itself is stateless; the chat pipeline supplies no extra context — list calls go straight against the per-user notebook m...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:ListNotebookTool.execute].
- `class QuestionBankTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:QuestionBankTool] — Read and organise the learner's question bank. The bank (Learning Space → Question Bank) holds every graded quiz question the learner has answered. It is a different store from the notebooks ``write_note`` writes to; without this tool the agent had no writable handle on it, so "file my wrong answ...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:QuestionBankTool.execute].
- `class WriteNoteTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:WriteNoteTool] — Create OR edit a notebook record from the chat agent. Two modes mirror what a human sees in the notebook UI: * ``append`` — create a new record in a notebook (the model picks a title; the body defaults to the actual chat transcript built from injected conversation history, or to an agent-authored...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:WriteNoteTool.execute].
- `class GithubTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:GithubTool] — Read-only GitHub queries via `gh`. Always auto-mounted; the underlying call gracefully reports "gh unavailable" when the CLI isn't installed on the server.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:GithubTool.execute].
- `class AskUserTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:AskUserTool] — Pause the turn mid-loop to ask the user a clarifying question. Returns ``pause_for_user`` carrying the structured question payload. The chat pipeline halts the agentic loop after this call, surfaces the question + options as a card in the chat UI, and **waits for the user's reply on the same turn...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:AskUserTool.execute].
- `class ReadSkillTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:ReadSkillTool] — Read a skill package's SKILL.md or one of its reference files. The system prompt carries only a one-line manifest per skill; this tool is how the model pulls the full playbook on demand (progressive disclosure). Multi-user-safe: skills resolve via the active user's workspace (user layer shadows b...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:ReadSkillTool.execute].
- `class LoadToolsTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:LoadToolsTool] — Load deferred (Extended) tools' schemas into the current session. The ``_tool_loader`` kwarg is injected server-side by the chat pipeline (a per-turn :class:`DeferredToolLoader`); the LLM only supplies ``names``.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:LoadToolsTool.execute].
- `class CronTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/builtin/__init__.py:CronTool] — Schedule, list, and cancel timed tasks for the current conversation. Mirrors nanobot's cron tool. Jobs belong to the conversation that created them: a chat job re-runs as a turn appended to that session; a partner job is injected into the partner's message bus so the reply rides the original IM c...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/builtin/__init__.py:CronTool.execute].

### Complete lazy builtin registry

The descriptors in `[deeptutor/tools/builtin_specs.py:BUILTIN_TOOL_SPECS]` are listed below. The registry loads implementations lazily, and per-turn composition chooses what mounts.

| Tool name | Concrete implementation |
| --- | --- |
| `exec` | [deeptutor/tools/exec_tool.py:ExecTool] |
| `submit_visualization` | [deeptutor/visualizers/tool.py:SubmitVisualizationTool] |
| `imagegen` | [deeptutor/tools/media_gen_tool.py:ImagegenTool] |
| `videogen` | [deeptutor/tools/media_gen_tool.py:VideogenTool] |
| `consult_subagent` | [deeptutor/capabilities/subagent/tools.py:ConsultSubagentTool] |
| `propose_partner` | [deeptutor/capabilities/partner_authoring/tools.py:ProposePartnerTool] |
| `invoke_other` | [deeptutor/capabilities/partner_group/tools.py:InvokeOtherTool] |
| `brainstorm` | [deeptutor/tools/builtin/__init__.py:BrainstormTool] |
| `rag` | [deeptutor/tools/builtin/__init__.py:RAGTool] |
| `kb_files` | [deeptutor/tools/builtin/__init__.py:KbFilesTool] |
| `knowledge_frontier` | [deeptutor/tools/builtin/__init__.py:KnowledgeFrontierTool] |
| `web_search` | [deeptutor/tools/builtin/__init__.py:WebSearchTool] |
| `reason` | [deeptutor/tools/builtin/__init__.py:ReasonTool] |
| `paper_search` | [deeptutor/tools/builtin/__init__.py:PaperSearchToolWrapper] |
| `zotero_search` | [deeptutor/tools/builtin/__init__.py:ZoteroSearchToolWrapper] |
| `read_source` | [deeptutor/tools/builtin/__init__.py:ReadSourceTool] |
| `read_memory` | [deeptutor/tools/builtin/__init__.py:ReadMemoryTool] |
| `write_memory` | [deeptutor/tools/builtin/__init__.py:WriteMemoryTool] |
| `read_skill` | [deeptutor/tools/builtin/__init__.py:ReadSkillTool] |
| `load_tools` | [deeptutor/tools/builtin/__init__.py:LoadToolsTool] |
| `web_fetch` | [deeptutor/tools/builtin/__init__.py:WebFetchTool] |
| `list_notebook` | [deeptutor/tools/builtin/__init__.py:ListNotebookTool] |
| `write_note` | [deeptutor/tools/builtin/__init__.py:WriteNoteTool] |
| `question_bank` | [deeptutor/tools/builtin/__init__.py:QuestionBankTool] |
| `github` | [deeptutor/tools/builtin/__init__.py:GithubTool] |
| `ask_user` | [deeptutor/tools/builtin/__init__.py:AskUserTool] |
| `cron` | [deeptutor/tools/builtin/__init__.py:CronTool] |
| `geogebra_analysis` | [deeptutor/tools/builtin/__init__.py:GeoGebraAnalysisTool] |
| `learning_status` | [deeptutor/tools/learning_journal_tools.py:LearningStatusTool] |
| `learning_update` | [deeptutor/tools/learning_journal_tools.py:LearningUpdateTool] |
| `preprint` | [deeptutor/tools/research_tools.py:PreprintTool] |
| `research_audit` | [deeptutor/tools/research_tools.py:ResearchAuditTool] |
| `research_lit` | [deeptutor/tools/research_tools.py:ResearchLiteratureTool] |
| `workspace_list` | [deeptutor/tools/workspace.py:WorkspaceListTool] |
| `workspace_read` | [deeptutor/tools/workspace.py:WorkspaceReadTool] |
| `workspace_search` | [deeptutor/tools/workspace.py:WorkspaceSearchTool] |
| `workspace_present` | [deeptutor/tools/workspace.py:WorkspacePresentTool] |
| `workspace_export` | [deeptutor/tools/workspace.py:WorkspaceExportTool] |
| `mastery_topics` | [deeptutor/tools/mastery_nav.py:MasteryTopicsTool] |
| `mastery_sessions` | [deeptutor/tools/mastery_nav.py:MasterySessionsTool] |
| `mastery_open_session` | [deeptutor/tools/mastery_nav.py:MasteryOpenSessionTool] |
| `mastery_new_session` | [deeptutor/tools/mastery_nav.py:MasteryNewSessionTool] |
| `mastery_status` | [deeptutor/capabilities/mastery/tools.py:MasteryStatusTool] |
| `mastery_prepare_lesson` | [deeptutor/capabilities/mastery/tools.py:MasteryPrepareLessonTool] |
| `mastery_quiz` | [deeptutor/capabilities/mastery/tools.py:MasteryQuizTool] |
| `mastery_note_explained` | [deeptutor/capabilities/mastery/tools.py:MasteryNoteExplainedTool] |
| `mastery_grade` | [deeptutor/capabilities/mastery/tools.py:MasteryGradeTool] |
| `mastery_skip_question` | [deeptutor/capabilities/mastery/tools.py:MasterySkipQuestionTool] |
| `mastery_repair_question` | [deeptutor/capabilities/mastery/tools.py:MasteryRepairQuestionTool] |
| `mastery_defer_objective` | [deeptutor/capabilities/mastery/tools.py:MasteryDeferObjectiveTool] |
| `mastery_assess` | [deeptutor/capabilities/mastery/tools.py:MasteryAssessTool] |
| `mastery_build` | [deeptutor/capabilities/mastery/tools.py:MasteryBuildTool] |
| `mastery_mode` | [deeptutor/capabilities/mastery/tools.py:MasteryModeTool] |
| `mastery_profile` | [deeptutor/capabilities/mastery/tools.py:MasteryProfileTool] |
| `mastery_revise` | [deeptutor/capabilities/mastery/tools.py:MasteryReviseTool] |
| `mastery_paths` | [deeptutor/capabilities/mastery/tools.py:MasteryPathsTool] |
| `mastery_switch` | [deeptutor/capabilities/mastery/tools.py:MasterySwitchTool] |
| `mastery_leave` | [deeptutor/capabilities/mastery/tools.py:MasteryLeaveTool] |
| `solve_plan` | [deeptutor/capabilities/solve/tools.py:SolvePlanTool] |
| `solve_finish_step` | [deeptutor/capabilities/solve/tools.py:SolveFinishStepTool] |
| `solve_replan` | [deeptutor/capabilities/solve/tools.py:SolveReplanTool] |
| `obsidian_search` | [deeptutor/capabilities/obsidian/tools.py:ObsidianSearchTool] |
| `obsidian_read` | [deeptutor/capabilities/obsidian/tools.py:ObsidianReadTool] |
| `obsidian_list` | [deeptutor/capabilities/obsidian/tools.py:ObsidianListTool] |
| `obsidian_backlinks` | [deeptutor/capabilities/obsidian/tools.py:ObsidianBacklinksTool] |
| `obsidian_links` | [deeptutor/capabilities/obsidian/tools.py:ObsidianLinksTool] |
| `obsidian_tags` | [deeptutor/capabilities/obsidian/tools.py:ObsidianTagsTool] |
| `obsidian_create_note` | [deeptutor/capabilities/obsidian/tools.py:ObsidianCreateNoteTool] |
| `obsidian_append` | [deeptutor/capabilities/obsidian/tools.py:ObsidianAppendTool] |
| `obsidian_set_property` | [deeptutor/capabilities/obsidian/tools.py:ObsidianSetPropertyTool] |
| `marginnote_search` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteSearchTool] |
| `marginnote_read` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteReadTool] |
| `marginnote_list` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteListTool] |
| `marginnote_documents` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteDocumentsTool] |
| `marginnote_links` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteLinksTool] |
| `marginnote_tags` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteTagsTool] |
| `marginnote_cards` | [deeptutor/capabilities/marginnote4/tools.py:MarginNoteCardsTool] |
| `ima_list` | [deeptutor/capabilities/ima/tools.py:ImaListTool] |
| `ima_read` | [deeptutor/capabilities/ima/tools.py:ImaReadTool] |
| `ima_note_search` | [deeptutor/capabilities/ima/tools.py:ImaNoteSearchTool] |
| `ima_add_url` | [deeptutor/capabilities/ima/tools.py:ImaAddUrlTool] |
| `ima_write_note` | [deeptutor/capabilities/ima/tools.py:ImaWriteNoteTool] |
| `reading_list_tabs` | [deeptutor/capabilities/reading/tools.py:ReadingListTabsTool] |
| `reading_switch_tab` | [deeptutor/capabilities/reading/tools.py:ReadingSwitchTabTool] |
| `material_outline` | [deeptutor/capabilities/reading/tools.py:MaterialOutlineTool] |
| `search_material` | [deeptutor/capabilities/reading/tools.py:SearchMaterialTool] |
| `read_material` | [deeptutor/capabilities/reading/tools.py:ReadMaterialTool] |
| `view_figure` | [deeptutor/capabilities/reading/tools.py:ViewFigureTool] |
| `reader_goto` | [deeptutor/capabilities/reading/tools.py:ReaderGotoTool] |
| `reader_annotate` | [deeptutor/capabilities/reading/tools.py:ReaderAnnotateTool] |
| `reader_compare` | [deeptutor/capabilities/reading/compare.py:ReaderCompareTool] |
| `reader_present` | [deeptutor/capabilities/reading/tools.py:ReaderPresentTool] |
| `inspect_setup` | [deeptutor/capabilities/setup/tools.py:InspectSetupTool] |
| `apply_setting` | [deeptutor/capabilities/setup/tools.py:ApplySettingTool] |
| `request_credential` | [deeptutor/capabilities/setup/tools.py:RequestCredentialTool] |
| `run_setup_job` | [deeptutor/capabilities/setup/tools.py:RunSetupJobTool] |
| `course_overview` | [deeptutor/capabilities/course_study/tools.py:CourseOverviewTool] |
| `course_material` | [deeptutor/capabilities/course_study/tools.py:CourseMaterialTool] |
| `course_edit` | [deeptutor/capabilities/course_study/tools.py:CourseEditTool] |
| `course_handoff` | [deeptutor/capabilities/course_study/tools.py:CourseHandoffTool] |
| `partner_read` | [deeptutor/tools/partner_memory.py:PartnerReadTool] |
| `partner_memorize` | [deeptutor/tools/partner_memory.py:PartnerMemorizeTool] |
| `partner_search` | [deeptutor/tools/partner_memory.py:PartnerSearchTool] |

Aliases in `[deeptutor/tools/builtin_specs.py:TOOL_ALIASES]`: `pdf → read_source`; `rag_hybrid → rag` with `mode=hybrid`; `rag_naive → rag` with `mode=naive`; `rag_search → rag` without extra defaults. `COMING_SOON_TOOL_TYPES` is empty in this snapshot.

### USER_TOGGLEABLE_TOOL_NAMES

Authoritative tuple [deeptutor/tools/builtin/__init__.py:USER_TOGGLEABLE_TOOL_NAMES] (8 names, in display order):

`brainstorm`, `web_search`, `paper_search`, `zotero_search`, `reason`, `geogebra_analysis`, `imagegen`, `videogen`.

### CONFIGURABLE_BUILTIN_TOOL_NAMES

Authoritative tuple [deeptutor/tools/builtin/__init__.py:CONFIGURABLE_BUILTIN_TOOL_NAMES] (25 names, in display order):

`preprint`, `research_audit`, `research_lit`, `rag`, `kb_files`, `knowledge_frontier`, `read_source`, `read_memory`, `write_memory`, `learning_status`, `learning_update`, `read_skill`, `list_notebook`, `write_note`, `question_bank`, `web_fetch`, `github`, `exec`, `load_tools`, `cron`, `ask_user`, `mastery_topics`, `mastery_sessions`, `mastery_open_session`, `mastery_new_session`.

The toggle tuple includes **zotero_search**. AGENTS.md’s seven-tool prose/table is stale; this contract uses the eight literal tuple entries. Partner-only forced tools are `partner_read`, `partner_memorize`, `partner_search`. See [composition policy](agents-_shared.md).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.vision_solver`: `deeptutor.agents.vision_solver.vision_solver_agent`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.knowledge.manifest`: `deeptutor.knowledge.manifest`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.learning.service`: `deeptutor.learning.service`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.config`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.services.memory`: `deeptutor.services.memory`, `deeptutor.services.memory.trace`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.kb_paths`, `deeptutor.services.rag.source_visuals`, `deeptutor.services.rag.visual_assets`, `deeptutor.services.rag.source_pages`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.services.skill`: `deeptutor.services.skill.service`, `deeptutor.services.skill.runtime`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.context`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.ask_user`: `deeptutor.tools.ask_user`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.brainstorm`: `deeptutor.tools.brainstorm`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.builtin_specs`: `deeptutor.tools.builtin_specs`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.cron_tool`: `deeptutor.tools.cron_tool`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.github_query`: `deeptutor.tools.github_query`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.knowledge_frontier`: `deeptutor.tools.knowledge_frontier`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.list_notebook`: `deeptutor.tools.list_notebook`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.paper_search_tool`: `deeptutor.tools.paper_search_tool`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.prompting`: `deeptutor.tools.prompting`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.question_bank`: `deeptutor.tools.question_bank`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.rag_tool`: `deeptutor.tools.rag_tool`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.reason`: `deeptutor.tools.reason`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.web_fetch`: `deeptutor.tools.web_fetch`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.web_search`: `deeptutor.tools.web_search`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.write_note`: `deeptutor.tools.write_note`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).
- `deeptutor.tools.zotero_search`: `deeptutor.tools.zotero_search`. Import evidence: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py), [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).

## Invariants

- A root Chat turn with Living Document sources supplies the workspace tools with a private document scope. `workspace_list` and `workspace_search` omit its protected PDFs before returning names or excerpts. `workspace_read` and `workspace_present` refuse matching paths. The scope covers stored attachment aliases and content-identical copies, while other workspace files retain their ordinary behavior.

- The user-toggle list and configurable builtin list are separate authoritative tuples; registry membership alone does not make a tool callable in every turn.
- ask_user returns a pause payload rather than completing a round independently; load_tools needs the server-injected deferred loader. read_skill resolves only runtime-visible services.

## Side Effects

- Delegates retrieval, model, search, memory/notebook, scheduling, file and external-provider operations. Individual execute methods expose success/content/sources/metadata through ToolResult.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/tools/builtin`. These commands are documented, not executed here.
