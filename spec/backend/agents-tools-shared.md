# Loose agent and tool implementations

## Overview

BaseAgent supplies prompt/model/statistics behavior reused across agent packages. Loose tool modules implement search, retrieval, execution, files, workspace, memory, scheduling, research, mastery navigation, question-bank and media behavior behind the registry wrappers.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/__init__.py](../../deeptutor/agents/__init__.py) | Agents Module - Unified agent system for OpenTutor. |
| [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py) | Unified BaseAgent - Base class for all module agents. |
| [deeptutor/tools/__init__.py](../../deeptutor/tools/__init__.py) | Public entry points for the tool layer. |
| [deeptutor/tools/ask_user.py](../../deeptutor/tools/ask_user.py) | Build the payload for the ``ask_user`` tool. |
| [deeptutor/tools/brainstorm.py](../../deeptutor/tools/brainstorm.py) | Brainstorm tool - stateless breadth-first idea exploration. |
| [deeptutor/tools/builtin_specs.py](../../deeptutor/tools/builtin_specs.py) | Import-cheap catalog for DeepTutor's built-in tools. |
| [deeptutor/tools/cron_tool.py](../../deeptutor/tools/cron_tool.py) | Implementation behind the built-in ``cron`` tool. |
| [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py) | The single sandboxed execution tool exposed to DeepTutor agents. |
| [deeptutor/tools/file_tools.py](../../deeptutor/tools/file_tools.py) | Workspace file tools for chat skill/script workflows. |
| [deeptutor/tools/github_query.py](../../deeptutor/tools/github_query.py) | Read-only GitHub queries via the ``gh`` CLI. |
| [deeptutor/tools/knowledge_frontier.py](../../deeptutor/tools/knowledge_frontier.py) | AI-assisted frontier discovery for an existing knowledge base. |
| [deeptutor/tools/learning_journal_tools.py](../../deeptutor/tools/learning_journal_tools.py) | Chat tools for the soft learning journal (#740). |
| [deeptutor/tools/list_notebook.py](../../deeptutor/tools/list_notebook.py) | List the user's notebooks or the records inside a single notebook. |
| [deeptutor/tools/mastery_nav.py](../../deeptutor/tools/mastery_nav.py) | Navigating the learner's mastery topics from an ordinary chat. |
| [deeptutor/tools/mastery_tool.py](../../deeptutor/tools/mastery_tool.py) | Compatibility exports for mastery path tools. |
| [deeptutor/tools/media_gen_tool.py](../../deeptutor/tools/media_gen_tool.py) | Image- and video-generation chat tools. |
| [deeptutor/tools/paper_search_tool.py](../../deeptutor/tools/paper_search_tool.py) | ArXiv search tool for preprint discovery. |
| [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py) | Partner-only memory + history tools. |
| [deeptutor/tools/question_bank.py](../../deeptutor/tools/question_bank.py) | Read, organise, and record the learner's question bank from the chat agent. |
| [deeptutor/tools/rag_tool.py](../../deeptutor/tools/rag_tool.py) | RAG query tool — thin wrapper around :class:`RAGService`. |
| [deeptutor/tools/reason.py](../../deeptutor/tools/reason.py) | Reason tool — stateless LLM deep-reasoning call. |
| [deeptutor/tools/research_tools.py](../../deeptutor/tools/research_tools.py) | Context-gated scientific research tools with inspectable source provenance. |
| [deeptutor/tools/solve_tool.py](../../deeptutor/tools/solve_tool.py) | Compatibility exports for solve loop-plugin tools. |
| [deeptutor/tools/tex_chunker.py](../../deeptutor/tools/tex_chunker.py) | TeX Chunker - LaTeX text chunking tool |
| [deeptutor/tools/tex_downloader.py](../../deeptutor/tools/tex_downloader.py) | TeX Downloader - LaTeX source code download tool |
| [deeptutor/tools/web_fetch.py](../../deeptutor/tools/web_fetch.py) | HTTP fetch + readable-content extraction for the chat ``web_fetch`` tool. |
| [deeptutor/tools/web_search.py](../../deeptutor/tools/web_search.py) | Web Search Tool - Simple entry point for agents |
| [deeptutor/tools/workspace.py](../../deeptutor/tools/workspace.py) | Universal tools for inspecting and presenting the active content workspace. |
| [deeptutor/tools/write_note.py](../../deeptutor/tools/write_note.py) | Create or edit a single notebook record from the chat agent. |
| [deeptutor/tools/zotero_search.py](../../deeptutor/tools/zotero_search.py) | Zotero Web API v3 lookup for a user's public or authorized library. |

## Interface

- `class BaseAgent(ABC)` [deeptutor/agents/base_agent.py:BaseAgent] — Unified base class for all module agents. This class provides: - LLM configuration management (api_key, base_url, model) - Agent parameters (temperature, max_tokens) from agents.yaml - Prompt loading via PromptManager - Unified LLM call interface - Token tracking (supports TokenTracker, LLMStats,...
- `async process(self, *args, **kwargs) -> Any` [deeptutor/agents/base_agent.py:BaseAgent.process] — Main processing logic of Agent (must be implemented by subclasses). Returns: Processing result
- `class AskUserOption()` [deeptutor/tools/ask_user.py:AskUserOption] — One clickable choice: short label + optional explanation.
- `class AskUserQuestion()` [deeptutor/tools/ask_user.py:AskUserQuestion] — A single question rendered as one tab on the ask_user card.
- `class AskUserPayload()` [deeptutor/tools/ask_user.py:AskUserPayload] — Structured payload that travels alongside the tool result. Mirrored on the frontend by ``AskUserOptions.tsx`` which reads the same field names off ``tool_result.metadata.ask_user``.
- `build_ask_user_payload(*, questions: Any=None, intro: Any=None, question: Any=None, options: Any=None) -> tuple[AskUserPayload | None, str | None]` [deeptutor/tools/ask_user.py:build_ask_user_payload] — Validate + normalise the LLM-provided arguments. Accepts either the v2 ``{questions: [...], intro?}`` shape or the legacy ``{question, options?}`` shape (which is wrapped into a one-element list). Returns ``(payload, None)`` on success, or ``(None, error_message)`` if arguments cannot be honoured...
- `build_ask_user_preview(raw_arguments: str) -> dict[str, Any] | None` [deeptutor/tools/ask_user.py:build_ask_user_preview] — Draw what an ``ask_user`` call looks like so far, mid-stream. The model writes this tool's arguments as one JSON object, and a card with three explained options is several seconds of generation. Nothing used to leave the backend until that object was closed, so the reader watched a silent gap and...
- `async brainstorm(topic: str, context: str='', api_key: str | None=None, base_url: str | None=None, model: str | None=None, max_tokens: int | None=None, temperature: float | None=None) -> dict[str, Any]` [deeptutor/tools/brainstorm.py:brainstorm] — Generate breadth-first ideas for a topic via one LLM call.
- `class BuiltinToolSpec()` [deeptutor/tools/builtin_specs.py:BuiltinToolSpec].
- `create(self) -> BaseTool` [deeptutor/tools/builtin_specs.py:BuiltinToolSpec.create].
- `class LazyBuiltinToolTypes(Sequence[type[BaseTool]])` [deeptutor/tools/builtin_specs.py:LazyBuiltinToolTypes] — Compatibility sequence that imports a class only when it is iterated.
- `class CronActionOutcome()` [deeptutor/tools/cron_tool.py:CronActionOutcome].
- `run_cron_action(kwargs: dict[str, Any]) -> CronActionOutcome` [deeptutor/tools/cron_tool.py:run_cron_action].
- `class ExecTool(BaseTool)` [deeptutor/tools/exec_tool.py:ExecTool] — Run source code or a shell script through one sandbox contract.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/exec_tool.py:ExecTool.execute].
- `class ReadFileTool(_WorkspaceTool)` [deeptutor/tools/file_tools.py:ReadFileTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/file_tools.py:ReadFileTool.execute].
- `class WriteFileTool(_WorkspaceTool)` [deeptutor/tools/file_tools.py:WriteFileTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/file_tools.py:WriteFileTool.execute].
- `class EditFileTool(_WorkspaceTool)` [deeptutor/tools/file_tools.py:EditFileTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/file_tools.py:EditFileTool.execute].
- `class ListDirTool(_WorkspaceTool)` [deeptutor/tools/file_tools.py:ListDirTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/file_tools.py:ListDirTool.execute].
- `class GithubOutcome()` [deeptutor/tools/github_query.py:GithubOutcome] — Result of one ``gh`` invocation.
- `async run_github_query(*, query_type: str, target: str, timeout_s: float=DEFAULT_TIMEOUT_S, command_runner: CommandRunner | None=None, gh_available: Callable[[], bool] | None=None) -> GithubOutcome` [deeptutor/tools/github_query.py:run_github_query] — Run one read-only ``gh`` command and return its output. Arguments --------- query_type : "pr" | "issue" | "run" | "repo" | "api" Determines which read-only template to use. target : str ``owner/repo[#number]`` or full URL for ``pr`` / ``issue``; ``owner/repo`` for ``run`` and ``repo``; raw ``gh a...
- `async discover_frontier(*, kb_name: str, manifest: Any, focus: str='', max_papers: int=DEFAULT_MAX_PAPERS, years_limit: int | None=DEFAULT_YEARS_LIMIT, **llm_kwargs: Any) -> dict[str, Any]` [deeptutor/tools/knowledge_frontier.py:discover_frontier] — Summarise a KB, derive arXiv queries, and collect deduplicated papers. The caller performs the KB access check and supplies its manifest. The method is deliberately resilient: if query generation fails, document names and the user's focus still produce useful fallback searches.
- `class LearningStatusTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/learning_journal_tools.py:LearningStatusTool] — Read the learner's mission / last-session handoff / recent records.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/learning_journal_tools.py:LearningStatusTool.execute].
- `class LearningUpdateTool(_PromptHintsMixin, BaseTool)` [deeptutor/tools/learning_journal_tools.py:LearningUpdateTool] — Write mission / session notes / learning records into the journal.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/learning_journal_tools.py:LearningUpdateTool.execute].
- `class ListOutcome()` [deeptutor/tools/list_notebook.py:ListOutcome] — Result of one ``list_notebook`` invocation.
- `list_notebooks_or_records(*, notebook_id: str='', notebook_manager: Any=None) -> ListOutcome` [deeptutor/tools/list_notebook.py:list_notebooks_or_records] — Run the list operation. Empty ``notebook_id`` → index mode. Errors out cleanly as ``ListOutcome(ok=False, error=...)`` instead of raising — the chat loop converts errors back into LLM-visible tool results, not exceptions.
- `class MasteryTopicsTool(_NavTool)` [deeptutor/tools/mastery_nav.py:MasteryTopicsTool] — The learner's mastery topics, with lesson outlines.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/mastery_nav.py:MasteryTopicsTool.execute].
- `class MasterySessionsTool(_NavTool)` [deeptutor/tools/mastery_nav.py:MasterySessionsTool] — The study conversations held on one mastery topic.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/mastery_nav.py:MasterySessionsTool.execute].
- `class MasteryOpenSessionTool(_NavTool)` [deeptutor/tools/mastery_nav.py:MasteryOpenSessionTool] — Offer the learner a way back into one existing study conversation.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/mastery_nav.py:MasteryOpenSessionTool.execute].
- `class MasteryNewSessionTool(_NavTool)` [deeptutor/tools/mastery_nav.py:MasteryNewSessionTool] — Offer the learner a fresh study conversation on a topic.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/mastery_nav.py:MasteryNewSessionTool.execute].
- `class ImagegenTool(BaseTool)` [deeptutor/tools/media_gen_tool.py:ImagegenTool] — Generate images from a text prompt via the configured imagegen model.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/media_gen_tool.py:ImagegenTool.execute].
- `class VideogenTool(BaseTool)` [deeptutor/tools/media_gen_tool.py:VideogenTool] — Generate a video from a text prompt via the configured videogen model.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/media_gen_tool.py:VideogenTool.execute].
- `class ArxivSearchTool()` [deeptutor/tools/paper_search_tool.py:ArxivSearchTool] — Search arXiv preprints and return normalized metadata.
- `async main()` [deeptutor/tools/paper_search_tool.py:main] — Test function
- `class PartnerReadTool(BaseTool)` [deeptutor/tools/partner_memory.py:PartnerReadTool] — Read the partner's combined memory: the owner's shared L3 + the partner's own L3. Partner-only; force-mounted by the partner runtime.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/partner_memory.py:PartnerReadTool.execute].
- `class PartnerMemorizeTool(BaseTool)` [deeptutor/tools/partner_memory.py:PartnerMemorizeTool] — Persist a note into the partner's OWN ``preferences`` doc. Never touches the owner's memory. Partner-only; force-mounted by the partner runtime.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/partner_memory.py:PartnerMemorizeTool.execute].
- `class PartnerSearchTool(BaseTool)` [deeptutor/tools/partner_memory.py:PartnerSearchTool] — Keyword-search the partner's own past conversations (all sessions). Partner-only; force-mounted by the partner runtime.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/partner_memory.py:PartnerSearchTool.execute].
- `class QuestionBankOutcome()` [deeptutor/tools/question_bank.py:QuestionBankOutcome] — Result of one ``question_bank`` invocation.
- `async run_question_bank(*, action: str='overview', filter_mode: str='all', category: str='', search: str='', entry_ids: Any=None, bookmarked: bool=True, limit: int=DEFAULT_LIST_LIMIT, question: str='', user_answer: str='', correct_answer: str='', explanation: str='', question_type: str='', is_correct: bool=False, store: Any=None) -> QuestionBankOutcome` [deeptutor/tools/question_bank.py:run_question_bank] — Run one question-bank action. Never raises — errors come back typed.
- `async rag_search(query: str, kb_name: str, provider: Optional[str]=None, kb_base_dir: Optional[str]=None, event_sink=None, **kwargs) -> dict` [deeptutor/tools/rag_tool.py:rag_search] — Retrieve passages from ``kb_name`` and synthesise an answer. ``kb_name`` must match a knowledge base the current user can access; multi-user routing is delegated to :func:`resolve_for_rag` when no explicit ``kb_base_dir`` is given.
- `async initialize_rag(kb_name: str, documents: List[str], provider: Optional[str]=None, kb_base_dir: Optional[str]=None, **kwargs) -> bool` [deeptutor/tools/rag_tool.py:initialize_rag] — Index ``documents`` into ``kb_name`` using the configured RAG pipeline.
- `async delete_rag(kb_name: str, provider: Optional[str]=None, kb_base_dir: Optional[str]=None) -> bool` [deeptutor/tools/rag_tool.py:delete_rag] — Delete the knowledge base ``kb_name``.
- `get_available_providers() -> List[Dict]` [deeptutor/tools/rag_tool.py:get_available_providers].
- `get_current_provider() -> str` [deeptutor/tools/rag_tool.py:get_current_provider].
- `async reason(query: str, context: str='', api_key: str | None=None, base_url: str | None=None, model: str | None=None, max_tokens: int | None=None, temperature: float | None=None) -> dict[str, Any]` [deeptutor/tools/reason.py:reason] — Perform deep reasoning via a single stateless LLM call. Args: query: The reasoning focus — what needs to be analysed or derived. context: Optional surrounding context (original question, plan, prior observations) assembled by the caller. api_key: LLM API key (falls back to global config). base_ur...
- `scientific_context(message: str, capability: str='', enabled_tools=()) -> bool` [deeptutor/tools/research_tools.py:scientific_context].
- `class PreprintTool(BaseTool)` [deeptutor/tools/research_tools.py:PreprintTool].
- `async execute(self, **kwargs)` [deeptutor/tools/research_tools.py:PreprintTool.execute].
- `class ResearchAuditTool(BaseTool)` [deeptutor/tools/research_tools.py:ResearchAuditTool].
- `async execute(self, **kwargs)` [deeptutor/tools/research_tools.py:ResearchAuditTool.execute].
- `class ResearchLiteratureTool(BaseTool)` [deeptutor/tools/research_tools.py:ResearchLiteratureTool].
- `async execute(self, **kwargs)` [deeptutor/tools/research_tools.py:ResearchLiteratureTool.execute].
- `scientific_mcp_tool(tool) -> bool` [deeptutor/tools/research_tools.py:scientific_mcp_tool].
- `class TexChunker()` [deeptutor/tools/tex_chunker.py:TexChunker] — LaTeX text chunking tool
- `class TexDownloadResult()` [deeptutor/tools/tex_downloader.py:TexDownloadResult] — LaTeX download result
- `class TexDownloader()` [deeptutor/tools/tex_downloader.py:TexDownloader] — LaTeX source code download tool
- `read_tex_file(tex_path: str) -> str` [deeptutor/tools/tex_downloader.py:read_tex_file] — Read tex file content (convenience function) Args: tex_path: tex file path Returns: tex content
- `class FetchOutcome()` [deeptutor/tools/web_fetch.py:FetchOutcome] — Result of a single ``web_fetch`` invocation. ``ok=True`` paths populate ``markdown`` and ``url`` (the final resolved URL after redirects). ``ok=False`` paths populate ``error`` with a one-line description suitable to surface back to the model.
- `async fetch_url_as_markdown(url: str, *, max_chars: int=DEFAULT_MAX_CHARS, timeout_s: float=DEFAULT_TIMEOUT_S, user_agent: str=DEFAULT_USER_AGENT, client_factory: Any=None, host_validator: Any=None) -> FetchOutcome` [deeptutor/tools/web_fetch.py:fetch_url_as_markdown] — Fetch ``url`` and extract readable text. ``client_factory`` accepts a no-arg callable returning an ``httpx.AsyncClient``-compatible context manager. ``host_validator`` is a ``(host: str) -> bool`` that returns ``True`` iff the host should be **rejected** as private/loopback — defaults to :py:func...
- `class WorkspaceListTool(BaseTool)` [deeptutor/tools/workspace.py:WorkspaceListTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/workspace.py:WorkspaceListTool.execute].
- `class WorkspaceReadTool(BaseTool)` [deeptutor/tools/workspace.py:WorkspaceReadTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/workspace.py:WorkspaceReadTool.execute].
- `class WorkspaceSearchTool(BaseTool)` [deeptutor/tools/workspace.py:WorkspaceSearchTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/workspace.py:WorkspaceSearchTool.execute].
- `class WorkspacePresentTool(BaseTool)` [deeptutor/tools/workspace.py:WorkspacePresentTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/workspace.py:WorkspacePresentTool.execute].
- `class WorkspaceExportTool(BaseTool)` [deeptutor/tools/workspace.py:WorkspaceExportTool] — Request one explicit user-authorized copy outside ``outputs/``.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/tools/workspace.py:WorkspaceExportTool.execute].
- `class WriteOutcome()` [deeptutor/tools/write_note.py:WriteOutcome] — Result of a single ``write_note`` invocation.
- `write_note(*, mode: str, notebook_id: str, record_id: str='', title: str='', content: str='', turns_to_include: Any=DEFAULT_TURNS_TO_INCLUDE, note: str='', conversation_history: Iterable[dict[str, Any]] | None=None, current_user_message: str='', notebook_manager: Any=None) -> WriteOutcome` [deeptutor/tools/write_note.py:write_note] — Dispatch on ``mode`` and forward to the append / edit helpers. Errors are returned as ``WriteOutcome(ok=False, error=...)`` rather than raising — the chat loop converts the result back into an LLM-visible tool result.
- `class ZoteroSearchError(Exception)` [deeptutor/tools/zotero_search.py:ZoteroSearchError] — A normalized failure that can be presented without exposing secrets.
- `class ZoteroSearchClient()` [deeptutor/tools/zotero_search.py:ZoteroSearchClient] — Query top-level Zotero items and return normalized reference metadata.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.mastery`: `deeptutor.capabilities.mastery.tools`. Import evidence: [deeptutor/tools/mastery_tool.py](../../deeptutor/tools/mastery_tool.py).
- `deeptutor.capabilities.solve`: `deeptutor.capabilities.solve.tools`. Import evidence: [deeptutor/tools/solve_tool.py](../../deeptutor/tools/solve_tool.py).
- `deeptutor.config.settings`: `deeptutor.config.settings`. Import evidence: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/tools/builtin_specs.py](../../deeptutor/tools/builtin_specs.py).
- `deeptutor.learning`: `deeptutor.learning`. Import evidence: [deeptutor/tools/mastery_nav.py](../../deeptutor/tools/mastery_nav.py).
- `deeptutor.logging`: `deeptutor.logging`. Import evidence: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py).
- `deeptutor.multi_user.context`: `deeptutor.multi_user.context`. Import evidence: [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/tools/rag_tool.py](../../deeptutor/tools/rag_tool.py).
- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py).
- `deeptutor.partners.config`: `deeptutor.partners.config.paths`. Import evidence: [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py).
- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py).
- `deeptutor.services.cron`: `deeptutor.services.cron`. Import evidence: [deeptutor/tools/cron_tool.py](../../deeptutor/tools/cron_tool.py).
- `deeptutor.services.github_source`: `deeptutor.services.github_source.client`. Import evidence: [deeptutor/tools/research_tools.py](../../deeptutor/tools/research_tools.py).
- `deeptutor.services.i18n`: `deeptutor.services.i18n`. Import evidence: [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py).
- `deeptutor.services.imagegen`: `deeptutor.services.imagegen`. Import evidence: [deeptutor/tools/media_gen_tool.py](../../deeptutor/tools/media_gen_tool.py).
- `deeptutor.services.learning_journal`: `deeptutor.services.learning_journal`. Import evidence: [deeptutor/tools/learning_journal_tools.py](../../deeptutor/tools/learning_journal_tools.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`, `deeptutor.services.llm.config`. Import evidence: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py).
- `deeptutor.services.memory`: `deeptutor.services.memory`, `deeptutor.services.memory.trace`. Import evidence: [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook`, `deeptutor.services.notebook.service`. Import evidence: [deeptutor/tools/list_notebook.py](../../deeptutor/tools/list_notebook.py).
- `deeptutor.services.partners`: `deeptutor.services.partners.scope`, `deeptutor.services.partners.interaction`, `deeptutor.services.partners.sessions`. Import evidence: [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt`. Import evidence: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.service`. Import evidence: [deeptutor/tools/rag_tool.py](../../deeptutor/tools/rag_tool.py).
- `deeptutor.services.research`: `deeptutor.services.research.primitives`. Import evidence: [deeptutor/tools/research_tools.py](../../deeptutor/tools/research_tools.py).
- `deeptutor.services.sandbox`: `deeptutor.services.sandbox`, `deeptutor.services.sandbox.artifacts`. Import evidence: [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py).
- `deeptutor.services.search`: `deeptutor.services.search`. Import evidence: [deeptutor/tools/web_search.py](../../deeptutor/tools/web_search.py).
- `deeptutor.services.session`: `deeptutor.services.session`. Import evidence: [deeptutor/tools/question_bank.py](../../deeptutor/tools/question_bank.py).
- `deeptutor.services.videogen`: `deeptutor.services.videogen`. Import evidence: [deeptutor/tools/media_gen_tool.py](../../deeptutor/tools/media_gen_tool.py).
- `deeptutor.services.web_source`: `deeptutor.services.web_source.html_extractor`. Import evidence: [deeptutor/tools/web_fetch.py](../../deeptutor/tools/web_fetch.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.execution`, `deeptutor.services.workspace`. Import evidence: [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py).
- `deeptutor.tools.prompting`: `deeptutor.tools.prompting`. Import evidence: [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py).
- `deeptutor.utils.text_display`: `deeptutor.utils.text_display`. Import evidence: [deeptutor/tools/ask_user.py](../../deeptutor/tools/ask_user.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/loop/ask_user_drafts.py](../../deeptutor/agents/loop/ask_user_drafts.py), [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/math_animator/agents/code_generator_agent.py](../../deeptutor/agents/math_animator/agents/code_generator_agent.py), [deeptutor/agents/math_animator/agents/concept_analysis_agent.py](../../deeptutor/agents/math_animator/agents/concept_analysis_agent.py), [deeptutor/agents/math_animator/agents/concept_design_agent.py](../../deeptutor/agents/math_animator/agents/concept_design_agent.py), [deeptutor/agents/math_animator/agents/summary_agent.py](../../deeptutor/agents/math_animator/agents/summary_agent.py), [deeptutor/agents/math_animator/agents/visual_review_agent.py](../../deeptutor/agents/math_animator/agents/visual_review_agent.py), [deeptutor/agents/question/agents/followup_agent.py](../../deeptutor/agents/question/agents/followup_agent.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/agents/vision_solver/vision_solver_agent.py](../../deeptutor/agents/vision_solver/vision_solver_agent.py), [deeptutor/agents/visualize/agents/analysis_agent.py](../../deeptutor/agents/visualize/agents/analysis_agent.py), [deeptutor/agents/visualize/agents/code_generator_agent.py](../../deeptutor/agents/visualize/agents/code_generator_agent.py). 13 additional direct importers exist in this analyzed scope; this list is representative, not an ownership list.

## Invariants

- The descriptor catalog maps public names to implementation classes; user selection cannot bypass server-injected scope/owner kwargs or capability gates.
- workspace tool public paths and artifact references resolve through runtime workspace services. exec is the single source/shell execution surface, subject to sandbox configuration and per-turn mounting.

## Side Effects

- Calls LLM/search/RAG/GitHub/Zotero/media providers, reads and mutates scoped workspace/memory/notebook/learning/session stores, schedules cron jobs and executes sandbox work through the relevant services. These effects occur only in invoked implementations.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/__init__.py deeptutor/agents/base_agent.py deeptutor/tools/__init__.py deeptutor/tools/ask_user.py deeptutor/tools/brainstorm.py deeptutor/tools/builtin_specs.py deeptutor/tools/cron_tool.py deeptutor/tools/exec_tool.py deeptutor/tools/file_tools.py deeptutor/tools/github_query.py deeptutor/tools/knowledge_frontier.py deeptutor/tools/learning_journal_tools.py deeptutor/tools/list_notebook.py deeptutor/tools/mastery_nav.py deeptutor/tools/mastery_tool.py deeptutor/tools/media_gen_tool.py deeptutor/tools/paper_search_tool.py deeptutor/tools/partner_memory.py deeptutor/tools/question_bank.py deeptutor/tools/rag_tool.py deeptutor/tools/reason.py deeptutor/tools/research_tools.py deeptutor/tools/solve_tool.py deeptutor/tools/tex_chunker.py deeptutor/tools/tex_downloader.py deeptutor/tools/web_fetch.py deeptutor/tools/web_search.py deeptutor/tools/workspace.py deeptutor/tools/write_note.py deeptutor/tools/zotero_search.py`. These commands are documented, not executed here.
