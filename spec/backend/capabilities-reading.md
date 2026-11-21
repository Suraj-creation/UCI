# Immersive Reading capability

## Overview

A registered responding mode uses chat plus ReadingCapability to ground document or timed-media conversations in selected material, locator/viewport and annotation context.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/reading/__init__.py](../../deeptutor/capabilities/reading/__init__.py) | Immersive reading loop capability. |
| [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py) | Shared plumbing for the reading tools. |
| [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py) | Immersive-reading loop capability. |
| [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py) | The ``view_figure`` tool: read one stored figure through a vision model. |
| [deeptutor/capabilities/reading/media_notes.py](../../deeptutor/capabilities/reading/media_notes.py) | Render the embedded-image note that ``read_material`` appends to its result. |
| [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py) | Immersive Reading capability — the chat agent loop, reading a document. |
| [deeptutor/capabilities/reading/prompts/en/reading.yaml](../../deeptutor/capabilities/reading/prompts/en/reading.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/reading/prompts/zh/reading.yaml](../../deeptutor/capabilities/reading/prompts/zh/reading.yaml) | Localized prompt or instruction resource. |
| [deeptutor/reading/attachments.py](../../deeptutor/reading/attachments.py) | Chat attachment to material (living document): `ingest_chat_attachment(session_id, attachment_id)`, `latest_pdf_material(session_id)`, `bind_session_pdf(session_id, *, explicit=False) -> material_id or ""` (never raises; honours `lesson_experience.living_document`). Reads files via `LocalDiskAttachmentStore.list_session_files`. |
| [deeptutor/capabilities/reading/tools.py](../../deeptutor/capabilities/reading/tools.py) | Tools the immersive-reading capability mounts on the chat loop. |

## Interface

- `resolve_material_id(context: UnifiedContext) -> str` [deeptutor/capabilities/reading/capability.py:resolve_material_id] — The material the turn is reading, or "" when none is open.
- `resolve_workspace_id(context: UnifiedContext) -> str` [deeptutor/capabilities/reading/capability.py:resolve_workspace_id] — The independent reading table this turn belongs to, if any.
- `resolve_viewport(context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/reading/capability.py:resolve_viewport] — What the user is looking at right now, as reported by the reader.
- `class ReadingCapability()` [deeptutor/capabilities/reading/capability.py:ReadingCapability] — Turn-scoped integration for immersive reading.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/reading/capability.py:ReadingCapability.is_active] — Active with a document open, and also with the mode merely selected. The second half is not cosmetic. Without it, a turn taken in reading mode before any document is open was an ordinary chat turn — so a question like "what does the section on positional encoding say?" was answered from the model...
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/reading/capability.py:ReadingCapability.augment_kwargs] — Bind the open material to this capability's tools, server-side. The model never names a material, so it can neither read a document the user has not opened nor mistype an id.
- `class ViewFigureTool(_ReadingToolBase)` [deeptutor/capabilities/reading/figure_view.py:ViewFigureTool] — Look at one stored figure through a vision model, as text. The chat turn only carries the images on the page the user has open, so any other figure is invisible to a text model. This tool closes that gap by resolving the named image on disk, asking a vision model about it, and returning the *text...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/figure_view.py:ViewFigureTool.execute].
- `render_media_note(store: Any, material_id: str, unit: str, locators: Sequence[int]) -> str` [deeptutor/capabilities/reading/media_notes.py:render_media_note] — List the embedded images that live in the units just read. The reader pane displays these images next to their unit, and the turn already carries the ones on the user's current page — so when the user asks about a figure, the model knows it exists, where it sits, and that the image parts attached...
- `class ImmersiveReadingCapability(TurnCapability)` [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability].
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability.run].
- `class ReadingListTabsTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReadingListTabsTool] — Expose source identities without placing every source body in context.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReadingListTabsTool.execute].
- `class ReadingSwitchTabTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReadingSwitchTabTool] — Rebind this turn and the visible reader to one workspace material.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReadingSwitchTabTool.execute].
- `class MaterialOutlineTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:MaterialOutlineTool] — The map of the open document — always cheaper than reading to find out.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:MaterialOutlineTool.execute].
- `class SearchMaterialTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:SearchMaterialTool] — Locator-addressed search — the retrieval substitute for this mode.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:SearchMaterialTool.execute].
- `class ReadMaterialTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReadMaterialTool] — Verbatim text of specific units — the grounding primitive.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReadMaterialTool.execute].
- `class ReaderGotoTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReaderGotoTool] — Move the user's viewport — refused unless the quote checks out.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReaderGotoTool.execute].
- `class ReaderAnnotateTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReaderAnnotateTool] — Leave a durable mark on the document, exportable with the user's own.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReaderAnnotateTool.execute].

### Registered turn contract

Name `immersive_reading`; aliases `reading`, `read`; declared stages `responding`. Concrete implementation [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability].

Declared tools: `reading_list_tabs`, `reading_switch_tab`, `material_outline`, `search_material`, `read_material`, `view_figure`, `reader_goto`, `reader_annotate`, `reader_present`, `web_search`, `exec`, `reason`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Loop-extension binding

Registry name `immersive_reading`; [deeptutor/capabilities/reading/capability.py:ReadingCapability]. Activation is implemented by [deeptutor/capabilities/reading/capability.py:ReadingCapability.is_active]. Return expressions in that implementation: `bool((context.metadata or {}).get(MODE_KEY))`; `True`.

Owned tool surface: `()`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.chat`: `deeptutor.agents.chat.agentic_pipeline`. Import evidence: [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.multi_user.learning_access`: `deeptutor.multi_user.learning_access`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.reading`: `deeptutor.reading`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.reading.page_render`: `deeptutor.reading.page_render`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.client`. Import evidence: [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.llamaindex.config`. Import evidence: [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py).
- `deeptutor.tools.prompting`: `deeptutor.tools.prompting`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.utils.document_images`: `deeptutor.utils.document_images`. Import evidence: [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Reading tools are bound server-side to authorized reading state. read/search/outline and reader navigation reuse the reading engine; claimed quotes are checked before locator navigation.

### Living document (chat attachments)

- Turn binding: in `TurnExecutor` (after attachments are persisted), a plain chat turn (capability chat, not immersive mode) with no explicit `reading_material_id`/`reading_workspace_id` binds the session's most recent PDF attachment via `bind_session_pdf`, sets context metadata `reading_bound_from_attachment`, and the reading tools mount. Ingest failure is logged and the turn continues without them. Flag: `lesson_experience.living_document` (default on, env `DEEPTUTOR_LESSON_LIVING_DOCUMENT`).
- Single owner per document: when a chat turn carries a `reading_material_id` (bound or explicit), `TurnExecutor` drops the session's PDF attachments whose bytes hash to that material (`material_attachment_ids(session_id, material_id)` in `deeptutor/reading/attachments.py`, `SourceInventory.discard`) from the attached-sources inventory before `render_manifest`. The reading tools are then the only path to the file: the explore_context pre-pass does not brief it and the `[Attached Sources]` "never call a file/PDF tool to reopen" header does not list it. Other attachments are unaffected.
- Prompt: when `reading_bound_from_attachment` is set and immersive mode is not, `system_block` uses the `attachment_playbook` prompt (open only when useful, default `peek`, never claim a highlight unless verified, separate author from interpretation).
- `reader_goto(locator, quote?, emphasis?, zoom?, presentation?)`: enums `emphasis` highlight|underline|outline (default highlight), `zoom` fit_width|fit_page|passage, `presentation` peek|focused|workspace|minimized|closed; unknown values fail the tool. Metadata adds `verified: bool`, `emphasis`, `material: {title, filename, kind, unit_count}`, and `zoom`/`presentation` only when given. The text result states whether the quote was verified.
- `reader_annotate` additionally accepts optional `presentation` (same enum, validated) and optional `emphasis` highlight|underline (stored as the annotation `kind`; other values fail the tool), and its metadata gains `verified: true`, `emphasis` (the stored kind), `material` and `presentation` (only when given); existing keys (`annotation`, `locator`, `quote`, `material_id`, `reader_action`) are unchanged. Both prompts require `reader_goto` when the user asks to see/find/point/open/highlight; the attachment playbook names `emphasis: "underline"` for underline requests and does not mention `read_source` (not on the answer loop).
- `read_material` result ends with a follow-up line. In the reader it says to call `reader_goto` now; on a chat-attached material (`ReadingCapability.augment_kwargs` sets private kwarg `_reading_chat_attached` when `reading_bound_from_attachment` is set and immersive mode is not) it says to call `reader_goto` only if the user asked to see/find/point, otherwise cite without opening.
- Both playbooks (en, zh) scope the show/point rule and the "never claim highlighted unless verified" rule to the current turn: an earlier turn's verified result does not satisfy a new request.
- Chat context is a property of the turn, not of how the material was bound. `_chat_attached(context)` is true when a material is bound, `immersive_reading_mode` is not set and no `reading_workspace_id` is bound. A chat turn that names the material itself (the chat document stage, or a regenerate replaying `request_snapshot.readingMaterialId`, which the executor writes after binding) therefore gets the same behaviour as one bound from an attachment: the attachment playbook, contents map, no search pre-pass, the chat hints and the `peek` default. Reader mode always sets `immersive_reading_mode`, both from `workspace_mode` and from `ImmersiveReadingCapability.run`.
- Document follow-through (`deeptutor/capabilities/reading/followthrough.py`, `ReadingCapability.post_loop`). It runs once after the answer loop, only when all of these hold:
  - the turn is in chat context
  - `lesson_experience.living_document` is on (reused; there is no sub-flag, because adding one would change the settings contract the web reads)
  - the loop result is `completed`
  - the per-turn binding has no `shown_verified`
- The intent call (1 below) starts early. `ReadingCapability.loop_starting` starts it as a background task when the loop starts, under the same gates except `completed`, and stores it as `intent_task` on the `reading` extension. `post_loop` reuses its reply (waiting up to 8 s if it is still running; on timeout or failure it asks again in-line) and always cancels a task it does not need.
- Finish guard (`ReadingCapability.finish_instruction`, advisory: `finish_instruction_advisory = True`, so the pipeline asks it only after hard guards declined and only for the turn's first instruction; see agents-loop). On a non-empty tool-less finish in chat context, when the intent task finished cleanly with an action other than `none`, the binding has no `shown_verified`, and the guard has not fired yet this turn (`redirected` on the extension), it returns an instruction that first says the reply above was withdrawn and the user has not seen it as the answer (the withdrawn round stays in the model's messages), then asks it to find the passage with `search_material`/`read_material` and call `reader_goto` (`emphasis: "underline"` for underline) or `reader_annotate` (annotate) before answering. The loop withdraws that round and runs one more. The guard fires at most once per turn (its `redirected` flag is set only when it returns text) and never for an empty finish, so it cannot fail a turn. The early intent call is traced as `loop_start_document_request`. An intent still in flight counts as no request.
- It makes two forced single-function calls:
  1. `document_request(request_words, action none|highlight|underline|annotate)`. Its only context is the user's latest message. An action is kept only when `request_words` is non-empty and appears in the message (normalised); otherwise it is `none` and nothing else happens.
  2. `document_passage(locator, quote, presentation?)`, given the request, the clipped answer, the contents map and the text of the pages the turn read. If the turn read none, the top search hits for the message are used instead, up to 3 pages of 2500 chars.
- The quote is checked with `verify_quote` before anything is shown. A failed check is retried once, with the verifier's message fed back. If it still fails, nothing is dispatched.
- A verified action runs the real `reader_goto`, or `reader_annotate` for `annotate`, through the pipeline dispatcher. `underline` becomes `emphasis: "underline"`. The private kwarg `_reading_origin` adds `origin: "followthrough"` to the metadata.
- The events land after the answer text (`assistant_content_offset` = answer length) and before DONE, and are persisted with the message.
- Failures are logged, never raised.
- The `_guard` wrapper of every reading tool records `read_locators` (from `read_material`) and `shown_verified` on the per-turn binding dict. The follow-through reads both.
- The `_guard` wrapper also appends one record per `goto`/`annotate`/`present` result to `reader_actions` on the binding: `{tool, action, origin ("model" or the private origin), locator, verified, emphasis, grounding, evidence (anchor id), repeat}`. `repeat` is true when the same non-empty evidence id was already shown this turn with the same action and emphasis; the tool result metadata then also carries `repeat: true`. No document text is recorded.
- At the end of every `post_loop`, the turn ledger `{intent, redirected, actions, followthrough}` is stored on the `reading` extension as `ledger` and logged once as `document turn {...}`. `intent` is the requested action, `none`, or `unknown` when no intent reply is known; an `unverified` follow-through outcome carries the action as `requested`.
- Restraint in chat (chat-attached material, no reader mode). There is no locate pre-pass: `pre_loop` returns `None`, because it ran on every message and handed the model a locator plus a snippet. Instead the system block appends a contents map: the outline (`render_outline`, clipped to 1500 chars), or the first line of each unit, up to 12. With no `presentation`, `reader_goto`/`reader_annotate` default it to `peek` server-side. `search_material`'s trailing hint, like `read_material`'s, suggests `reader_goto` only if the user asked to see the passage. In the reader, all of these behave as before.
- `reader_goto`'s description no longer says to call it whenever a passage is referenced; that policy lives in the immersive `playbook`. Its `presentation` description says `focused`/`workspace` open a panel and are only for when the user asked to see or open the document.
- Workspace search note (`ReadingCapability.tool_result_note`). On a chat-context turn with `living_document` on and `learning_material_allowed`, a `workspace_search` call with a non-empty `query` gets the attached document's own result appended: one `search_material(query, limit=3)` in a worker thread, no provider call. With hits: `Attached document "<display_title>" (use search_material / read_material / reader_goto for it — it is not a workspace file)[ (loose term match — verify before citing)]:` then `- <locator_phrase(unit, locator, page_labels.label(locator))>: <snippet clipped to 160>` per hit. With none: `Attached document "<display_title>" was searched too (it is not a workspace file): no match for these exact words. Try other words with search_material, or material_outline to see what it covers.` Silent in reader mode, with a reading workspace, for other tools, and on any failure. The workspace tools stay mounted; the attachment is a binary file to them, so the first search was otherwise always empty (measured: 3 `workspace_search` calls before `search_material` on a textbook, and one answer that denied a sentence the document has).
- `ReadingCapability.owned_tools_for(context)` drops `reading_list_tabs`/`reading_switch_tab` when no `reading_workspace_id` is bound; without one they can only fail.
- Evidence grounding (`reader_goto`, `reader_annotate`; anchors from `deeptutor/reading/evidence.py`, see domain-reading). Metadata of both gains `grounding`: `located` (words found and rectangles computed), `text` (words found, no page geometry) or `none` (nothing verified); when verified it also carries `anchor` = `EvidenceAnchor.to_metadata()` plus `id` = `"{material_id[:12]}:{revision}:{locator}:{start}-{end}"` ([deeptutor/capabilities/reading/tools.py:_grounding]). `quote` in the metadata is the document's own wording (`anchor.display_text`), not the model's; an unverified goto keeps `quote: ""`. `reader_annotate` metadata also gains `material_revision` (`reader_goto` carries it too).
- Printed page numbers (`deeptutor/reading/page_labels.py`, see domain-reading). The locator stays the key for metadata, anchors, annotations and `[p.N]` citations; a printed number is a display and input alias. `read_material` headers, `search_material` hit lines and `reader_goto`/`reader_annotate` result text name it with `locator_phrase` ("page 276 (printed page 548)"); documents without labels read byte-for-byte as before. `read_material` and `reader_goto` take optional `printed_page` (integer; `locator` is then not required): one match is used; several use the one nearest to the last page read this turn and the result says which others carry the number; none fails with the printed ranges; when it disagrees with a given `locator`, `printed_page` wins and the result says so. Goto/annotate metadata gains `page_label` (printed number of the final locator, omitted when unknown) and `page_label_also` (other locators with the same number, omitted when none) ([deeptutor/capabilities/reading/_tool_base.py:_label_metadata]). `material.title` in metadata is `display_title`.
- Goto metadata also carries `quote_given` (whether a quote was passed at all), so a bare jump to a page is not shown as a passage that failed to verify. A `reader_goto` called with `printed_page` that lands on a labelled page sets `shown_verified` on the binding: the user named a page, and reaching it fulfils the request, so the advisory finish guard does not send the loop back for a quote ([deeptutor/capabilities/reading/_tool_base.py:_note_turn]).
- The chat contents block uses `outline_for`: chapters and sections with printed pages where known ("page 259 (printed 531): Chapter 13: PROBABILITY"), trimmed shallow-first to `CONTENTS_CHARS`; the first line of each page remains the fallback for a document with no detectable headings. Both playbooks (en, zh) add one rule: say the printed page to the user, keep `[p.N]` and `locator` on the PDF page, pass a page the user names as `printed_page`.
- Result text (`_ambiguity_note`): says when the wording appears N times on the unit and the first is marked, when it is also on other units (`also_on`, up to 6 listed), and when it runs on to the next unit. An unverified `reader_goto` appends how the unit actually reads (`near`: matched head and continuation, clipped to 120 and 90 characters).
- `_save_mark`: an agent mark is saved with the anchor's `rects`, its own words as `quote` and both selectors (`TextQuoteSelector`, `TextPositionSelector`); if the store rejects the selectors it falls back to rects only. Marking the same range with the same kind again returns the existing assistant annotation and the text says "Already marked".
- `reader_present(state)`: `state` in the presentation enum; metadata `{material_id, reader_action: "present", presentation}`; does not navigate.

## Side Effects

- Reads catalog/material units and figures, mutates annotations/positions via explicit tools, emits navigation/UI metadata and uses the shared chat model loop.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/reading`. These commands are documented, not executed here.
