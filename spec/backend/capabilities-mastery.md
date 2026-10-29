# Mastery tutoring capability

## Overview

MasteryPathCapability runs a dedicated loop profile over learning-domain state, contributing mastery tools, history/memory and durable question interaction hooks.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/mastery/__init__.py](../../deeptutor/capabilities/mastery/__init__.py) | Mastery path loop capability. |
| [deeptutor/capabilities/mastery/binding.py](../../deeptutor/capabilities/mastery/binding.py) | Moving a live turn from one mastery path to another. |
| [deeptutor/capabilities/mastery/capability.py](../../deeptutor/capabilities/mastery/capability.py) | Mastery Path capability — mastery-based tutoring on its own agent loop. |
| [deeptutor/capabilities/mastery/choices.py](../../deeptutor/capabilities/mastery/choices.py) | The data contract for multiple-choice mastery questions. |
| [deeptutor/capabilities/mastery/history.py](../../deeptutor/capabilities/mastery/history.py) | Lossless sharing of repeated mastery state inside one model request. |
| [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py) | Mastery path loop-capability hooks. |
| [deeptutor/capabilities/mastery/memory.py](../../deeptutor/capabilities/mastery/memory.py) | Bounded tutoring memory, using the existing branch-aware summary lifecycle. |
| [deeptutor/capabilities/mastery/mode.py](../../deeptutor/capabilities/mastery/mode.py) | What a mastery conversation is doing right now. |
| [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py) | The mastery tutoring loop. |
| [deeptutor/capabilities/mastery/prompts/en/mastery_loop.yaml](../../deeptutor/capabilities/mastery/prompts/en/mastery_loop.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/mastery/prompts/zh/mastery_loop.yaml](../../deeptutor/capabilities/mastery/prompts/zh/mastery_loop.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py) | Mastery Path tools — the seam between the chat-loop tutor and the pure |

## Interface

- `class PathBindingError(RuntimeError)` [deeptutor/capabilities/mastery/binding.py:PathBindingError] — The requested path cannot be entered.
- `async rebind_active_path(*, path_id: str, session_id: str, turn_id: str, bind_turn: PathBinder | None, require_existing: bool=True) -> str` [deeptutor/capabilities/mastery/binding.py:rebind_active_path] — Move this turn (and the conversation) onto ``path_id``. Returns the resolved path id. Raises :class:`PathBindingError` when the target does not exist or is busy in another conversation.
- `async leave_active_path(*, session_id: str, turn_id: str, bind_turn: PathBinder | None) -> str` [deeptutor/capabilities/mastery/binding.py:leave_active_path] — Detach the conversation from any named path. The conversation falls back to the scratch path it owns itself — the same binding a mastery chat that was never pointed at a path would get — so the learner can start something new here without disturbing the course they stepped away from.
- `async remember_mode_on_session(session_id: str, mode: str) -> None` [deeptutor/capabilities/mastery/binding.py:remember_mode_on_session] — Persist the conversation's mode so the next turn resumes in it. The same shape as :func:`_remember_on_session` above, and best-effort for the same reason: the switch has already taken effect for the rest of this turn, and a conversation that forgets it merely resumes where it began — visibly, bec...
- `resolve_mastery_path_id(context: UnifiedContext) -> str` [deeptutor/capabilities/mastery/capability.py:resolve_mastery_path_id] — Resolve which learner-path the turn operates on. Prefers an explicit ``mastery_path_id`` set by the frontend (so the tutor and the build wizard / dashboard agree on one storage key), then a book reference, then the session id for an ad-hoc path built inside a chat.
- `class MasteryPathCapability(TurnCapability)` [deeptutor/capabilities/mastery/capability.py:MasteryPathCapability].
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/capabilities/mastery/capability.py:MasteryPathCapability.run].
- `split_label_and_body(text: str) -> tuple[str, str]` [deeptutor/capabilities/mastery/choices.py:split_label_and_body] — ``"A: body"`` → ``("A", "body")``; text with no label → ``("", text)``.
- `read_option_objects(raw: Any) -> tuple[list[dict[str, str]], list[Any]] | None` [deeptutor/capabilities/mastery/choices.py:read_option_objects] — Read options the model shaped as objects, or ``None`` for plain strings. ``mastery_quiz`` asks for ``{label, body}`` options, but a model working inside one turn also sees ``ask_user`` — a different tool, with a ``{label, description}`` parameter of the same name — and reaches for that shape here...
- `labelled_options(options: list[dict[str, str]]) -> list[dict[str, str]]` [deeptutor/capabilities/mastery/choices.py:labelled_options] — Give every option that came without a label the one its position implies.
- `strip_echoed_options(question: str, options: dict[str, str]) -> tuple[str, bool]` [deeptutor/capabilities/mastery/choices.py:strip_echoed_options] — Remove an option list the model also spelled out inside the question. The card renders ``options`` as its own labelled, clickable list, so a stem that restates them shows every choice twice — once as dead prose, once as the buttons. Models do this readily, and nothing in the contract told them ot...
- `async recover_options_from_turn(store: Any, turn_id: str, question: str) -> dict[str, str]` [deeptutor/capabilities/mastery/choices.py:recover_options_from_turn] — Recover choice bodies from the most recent matching ``ask_user`` card. A compatibility fallback for questions registered by older versions, where ``mastery_quiz`` persisted only ``["A", "B", ...]`` even though the full descriptions were present in the turn's ``ask_user`` event. ``store`` is injec...
- `project_mastery_replay(messages: list[dict[str, Any]]) -> list[dict[str, Any]]` [deeptutor/capabilities/mastery/history.py:project_mastery_replay] — Project past turns; the loop supplies fresh runtime state and evidence. Never interpret an unmarked user quotation as runtime context. Tool pairs, dialogue and unique historical state stay intact until successful condensing.
- `share_mastery_history(messages: list[dict[str, Any]], history_end: int) -> None` [deeptutor/capabilities/mastery/history.py:share_mastery_history] — Share exact repeated state in the owned historical request copy in-place. References point forward to full values, never to another reference. Current messages are anchors only. No messages are added/removed, so turn boundaries and tool protocol remain unchanged. Ambiguous call IDs are not eligible.
- `class MasteryLoopCapability()` [deeptutor/capabilities/mastery/loop.py:MasteryLoopCapability] — Turn-scoped integration for mastery-path tutoring. Reuses the full chat tool surface (rag / ask_user / … under the same user toggles as chat) and adds the mastery engine tools on top, plus its own ``read_source`` mount. ``read_source`` is owned here rather than left to chat's ``explore_context`` ...
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/mastery/loop.py:MasteryLoopCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/mastery/loop.py:MasteryLoopCapability.augment_kwargs].
- `archive_id(group: list[dict[str, Any]]) -> str` [deeptutor/capabilities/mastery/memory.py:archive_id].
- `archive_text(group: list[dict[str, Any]]) -> str` [deeptutor/capabilities/mastery/memory.py:archive_text].
- `class MasteryContextBuilder(ContextBuilder)` [deeptutor/capabilities/mastery/memory.py:MasteryContextBuilder] — A cost-sized history plan, not a percentage of a huge model window.
- `normalize_mode(value: Any) -> str` [deeptutor/capabilities/mastery/mode.py:normalize_mode] — The mode to *show and frame with*, always one of :data:`MODES`. Never raises: an unrecognised mode is a client ahead of or behind this server, and something has to pick a prompt block. That is why this is not the function tool gating uses — see :func:`enforced_mode`.
- `enforced_mode(value: Any) -> str | None` [deeptutor/capabilities/mastery/mode.py:enforced_mode] — The mode to *enforce against*, or ``None`` when none was recorded. Deliberately different from :func:`normalize_mode`. Every mastery conversation that predates modes carries no mode at all, and so do the CLI and SDK entry points, which never pass one. Falling those back to a real mode would retro...
- `tool_is_allowed(tool_name: str, mode: Any) -> bool` [deeptutor/capabilities/mastery/mode.py:tool_is_allowed] — Whether *tool_name* may run in *mode*. Unlisted tools are shared.
- `admission_error(mode: Any, *, has_outline: bool) -> str` [deeptutor/capabilities/mastery/mode.py:admission_error] — Why this mode cannot be entered, or ``""``. Exactly one refusal exists, and it is the only one that can: there is nothing to study until an outline is agreed. Reviewing is deliberately *not* gated on anything being due — a due date is a reminder, not a permission, and a learner may always ask to ...
- `owning_modes(tool_name: str) -> tuple[str, ...]` [deeptutor/capabilities/mastery/mode.py:owning_modes] — The modes *tool_name* belongs to, or ``()`` when it is shared.
- `wrong_mode_message(tool_name: str, mode: Any) -> str` [deeptutor/capabilities/mastery/mode.py:wrong_mode_message] — Why this call was refused, and the one move that fixes it. A refusal that only says "no" is one the model retries verbatim, so this always names ``mastery_mode`` and the mode to switch into.
- `class MasteryPromptAssembler(LoopPromptAssembler)` [deeptutor/capabilities/mastery/pipeline.py:MasteryPromptAssembler] — Open the system prompt with the tutor's protocol, not chat's. The one block that varies is what *this* conversation is for. It sits directly after the tutor's identity and before the loop protocol, because a sitting's purpose is the frame everything below it is read through — "design the outline"...
- `class MasteryLoopPipeline(AgenticLoopPipeline)` [deeptutor/capabilities/mastery/pipeline.py:MasteryLoopPipeline] — Run a mastery tutoring turn as one agent loop. Same engine, same tool surface, different protocol — see the module docstring.
- `async run(self, context: UnifiedContext, stream: Any) -> dict[str, Any]` [deeptutor/capabilities/mastery/pipeline.py:MasteryLoopPipeline.run].
- `class MasteryStatusTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryStatusTool] — Read current state, or refresh a current-turn runtime snapshot.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryStatusTool.execute].
- `class MasteryNoteExplainedTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryNoteExplainedTool] — Record teaching without pretending that explanation is an assessment.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryNoteExplainedTool.execute].
- `class MasteryQuizTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryQuizTool] — Register an objective-type question; the engine holds the answer.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryQuizTool.execute].
- `class MasteryGradeTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryGradeTool] — Grade the learner's answer to the pending question (deterministic).
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryGradeTool.execute].
- `class MasteryAssessTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryAssessTool] — Record the qualitative (CONCEPT / DESIGN) gate from a Feynman check.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryAssessTool.execute].
- `class MasterySkipQuestionTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasterySkipQuestionTool] — Abandon the open question without inventing a graded result.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasterySkipQuestionTool.execute].
- `class MasteryRepairQuestionTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryRepairQuestionTool] — Void or re-key an invalid question so it cannot keep poisoning mastery.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryRepairQuestionTool.execute].
- `class MasteryDeferObjectiveTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryDeferObjectiveTool] — Leave the current objective for later without claiming it is mastered.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryDeferObjectiveTool.execute].
- `class MasteryBuildTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryBuildTool] — Create / extend the skill map from objectives the tutor designed.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryBuildTool.execute].
- `class MasteryModeTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryModeTool] — Move this conversation between designing, learning and reviewing. The mode is what the sitting is *doing*: it picks the tutor's framing and decides which tools will run. It is state on the conversation, not a property of it, so nobody has to open a new one to fix a knowledge point mid-lesson — an...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryModeTool.execute].
- `class MasteryProfileTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryProfileTool] — Record what the learner said about themselves. Intake is not a form and not a moment. The first session asks; later sessions correct — "I've done linear algebra since", "我时间变少了" — and both go through here, merging rather than replacing so one correction never silently wipes the other three answer...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryProfileTool.execute].
- `class MasteryReviseTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryReviseTool] — Reshape one module's knowledge points without moving its goalposts. ``mastery_build`` is the blunt instrument: it replaces the whole outline, which is right when the learner wants a different course and catastrophic when they only dislike one waypoint. This tool is the surgical one, and it is bou...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryReviseTool.execute].
- `class MasteryPathsTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryPathsTool] — List every path the learner owns and which one this turn is on.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryPathsTool.execute].
- `class MasterySwitchTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasterySwitchTool] — Point this conversation at a different mastery path.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasterySwitchTool.execute].
- `class MasteryLeaveTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryLeaveTool] — Detach this conversation from the named path it was following.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryLeaveTool.execute].
- `class MasteryPrepareLessonTool(BaseTool)` [deeptutor/capabilities/mastery/tools.py:MasteryPrepareLessonTool] — Demand-driven preparation; the loop only delivers validated cached pages.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/mastery/tools.py:MasteryPrepareLessonTool.execute].

### Registered turn contract

Name `mastery_path`; aliases `mastery`; declared stages `responding`. Concrete implementation [deeptutor/capabilities/mastery/capability.py:MasteryPathCapability].

Declared tools: `mastery_prepare_lesson`, `mastery_status`, `mastery_quiz`, `mastery_note_explained`, `mastery_grade`, `mastery_skip_question`, `mastery_repair_question`, `mastery_defer_objective`, `mastery_assess`, `mastery_build`, `mastery_mode`, `mastery_profile`, `mastery_revise`, `mastery_paths`, `mastery_switch`, `mastery_leave`, `rag`, `read_source`, `ask_user`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Loop-extension binding

Registry name `mastery`; [deeptutor/capabilities/mastery/loop.py:MasteryLoopCapability]. Activation is implemented by [deeptutor/capabilities/mastery/loop.py:MasteryLoopCapability.is_active]. Return expressions in that implementation: `bool(context.metadata.get('mastery_mode'))`.

Owned tool surface: `(*MASTERY_TOOL_NAMES, 'read_source')`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

### Session mode enforcement

`[deeptutor/capabilities/mastery/mode.py:MODES]` defines outline/study/review. All mastery schemas remain mounted because mode can change within a turn; `[deeptutor/capabilities/mastery/mode.py:tool_is_allowed]` enforces mode at invocation. build/revise require outline; quiz/grade/assess/skip/repair/defer/note_explained require study or review; unlisted tools are shared. Missing legacy mode enforces no restriction even though normalize_mode displays study. Study admission requires an agreed outline; review need not wait for a due date. mastery_mode returns new instructions in its result because the initial system prompt is already assembled.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.loop`: `deeptutor.agents.loop.pipeline`, `deeptutor.agents.loop.prompt_blocks`. Import evidence: [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/mastery/capability.py](../../deeptutor/capabilities/mastery/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/mastery/capability.py](../../deeptutor/capabilities/mastery/capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py).
- `deeptutor.learning.assessment`: `deeptutor.learning.assessment`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.identity`: `deeptutor.learning.identity`. Import evidence: [deeptutor/capabilities/mastery/binding.py](../../deeptutor/capabilities/mastery/binding.py).
- `deeptutor.learning.lesson_evidence`: `deeptutor.learning.lesson_evidence`. Import evidence: [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).
- `deeptutor.learning.models`: `deeptutor.learning.models`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.objective_relations`: `deeptutor.learning.objective_relations`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.outline_revision`: `deeptutor.learning.outline_revision`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.pending`: `deeptutor.learning.pending`. Import evidence: [deeptutor/capabilities/mastery/choices.py](../../deeptutor/capabilities/mastery/choices.py).
- `deeptutor.learning.policy`: `deeptutor.learning.policy`. Import evidence: [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py).
- `deeptutor.learning.question_card`: `deeptutor.learning.question_card`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.scheduler`: `deeptutor.learning.scheduler`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.semantic_assessment`: `deeptutor.learning.semantic_assessment`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.service`: `deeptutor.learning.service`. Import evidence: [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py).
- `deeptutor.learning.storage`: `deeptutor.learning.storage`. Import evidence: [deeptutor/capabilities/mastery/binding.py](../../deeptutor/capabilities/mastery/binding.py).
- `deeptutor.learning.teaching`: `deeptutor.learning.teaching`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.learning.visual_practice`: `deeptutor.learning.visual_practice`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.runtime.providers`: `deeptutor.runtime.providers.view`. Import evidence: [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.deferred_tools`. Import evidence: [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/mastery/capability.py](../../deeptutor/capabilities/mastery/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.image_replay`, `deeptutor.services.llm.types`, `deeptutor.services.llm.config`. Import evidence: [deeptutor/capabilities/mastery/memory.py](../../deeptutor/capabilities/mastery/memory.py).
- `deeptutor.services.mcp`: `deeptutor.services.mcp`. Import evidence: [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.lookup`, `deeptutor.services.prompt`, `deeptutor.services.prompt.language`. Import evidence: [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py).
- `deeptutor.services.session`: `deeptutor.services.session`, `deeptutor.services.session.model_history`, `deeptutor.services.session.context_builder`. Import evidence: [deeptutor/capabilities/mastery/binding.py](../../deeptutor/capabilities/mastery/binding.py).
- `deeptutor.services.settings`: `deeptutor.services.settings.interface_settings`. Import evidence: [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.knowledge`. Import evidence: [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).
- `deeptutor.tools.mastery_nav`: `deeptutor.tools.mastery_nav`. Import evidence: [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/tools/mastery_tool.py](../../deeptutor/tools/mastery_tool.py).

## Invariants

- Per-type mastery gates and durable pending-question state are implemented by learning policy/store rather than model prose. Rebinding tools must execute before same-round dependent calls so writes use the updated target.

## Side Effects

- Reads/mutates scoped learning topics, questions, evidence, attempts and review state; calls source retrieval/model services and emits learner-facing cards/results.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/mastery`. These commands are documented, not executed here.
