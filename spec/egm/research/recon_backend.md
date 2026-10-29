# Backend reconnaissance for the lesson experience plan

Paths are relative to `C:/Users/Govin/Desktop/deeptutor/DeepTutor`. V = VERIFIED (read the code). I = INFERRED.
All sections below were reached; items still unchecked are listed at the end.

## 1. Insert paths (`deeptutor/services/session/turns/executor.py`)

- V: Everything lives in `TurnExecutor._run_turn(self, execution: _TurnExecution) -> None` (executor.py:139). Class `TurnExecutor` is at :67.
- V: `assistant_content = ""` is initialised at :149. `_persisted_answer()` (:159-164) returns `_assemble_persisted_answer(content_segments, retracted_call_ids)`, defined at `_turn_runtime_shared.py:124`. It joins the visible segments and calls `clean_thinking_tags` (the think-tag cleaning).
- V, normal path:
  - Metadata dict is `assistant_provider_metadata` (:1068-1077). It holds only `provider_response_state` and `model_turn`, or `None`.
  - Final stored content is `assistant_content` (:1110-1113) = `_repair_chinese_emphasis_for_persistence(_persisted_answer(), str(payload.get("language","en") or "en"))`. The repair is defined at `_turn_runtime_shared.py:257` and only acts when language starts with `zh`. Think-tag cleaning runs first, zh repair second.
  - Four mutually exclusive `self.store.add_message(session_id=, role="assistant", content=assistant_content, capability=capability_name, events=[], attachments=generated_attachments or None, [parent_message_id=], metadata=assistant_provider_metadata)` calls:
    - :1121 (new user row, parent = `new_user_message_id`)
    - :1132 (`branch_parent_explicit`)
    - :1147 (regenerate, parent = `payload["regenerated_from_message_id"]`)
    - :1158 (legacy auto-append)
  - Directly afterwards: `link_turn_message(turn_id, assistant_message_id)` (:1167).
  - `turn_status, turn_error = _resolve_turn_outcome(assistant_events, pending_done_event)` is computed AFTER the insert (:1168-1171). `_resolve_turn_outcome` is at `_turn_runtime_shared.py:63`. A "completed" flag cannot be stamped into insert-time metadata unless this call is hoisted before the insert.
- V, cancel path (`except asyncio.CancelledError`, :1255-1350):
  - Content is `partial_content = _persisted_answer()` (:1293). It has think-cleaning but NO zh repair.
  - The insert runs only if `partial_content or generated_attachments or assistant_events` (:1294). It sits inside `with contextlib.suppress(Exception)` plus `asyncio.shield(self.store.add_message(...))` (:1295-1320).
  - Metadata is an inline dict (:1304-1318) with `provider_response_state` and `model_turn` (guarded by `context and ...`).
  - There is NO parent_message_id on the cancel insert (legacy auto-append).
  - `link_turn_message` follows at :1321-1324, also suppressed.
  - Terminal status here is `terminal_status` = "cancelled" or "failed" (shutdown) (:1261).
  - RISK (V): an exception raised by the splitter or lesson-marker code inside that suppressed block silently drops the whole message. Plan: wrap the splitter in its own try/except returning `{}`/None, and never let it raise.
  - V: `provider_response_state` is only assigned on the normal path (:1065). The cancel path reads the earlier `None` (:150) unless the variable was set before cancel.
- V, third insert path: NONE for the assistant. The `except Exception` branch (:1351-1413) only publishes ERROR and DONE events and calls `_transition_execution`. It does not call `add_message`. Other `add_message` sites in `executor.py`: :542 (system row for quiz follow-up context), :878 (user message, metadata = `_request_snapshot_metadata(...)` plus `"turn_id"`, at :884-904). Outside the executor: `deeptutor/services/cron/executor.py:180,187` and `deeptutor/api/routers/sessions.py:743` (quiz results). `deeptutor/services/session/turns/lifecycle.py` has no `add_message` (grep). A `worker_lost` recovered turn may have no assistant row at all (comment at :900-903).
- V: The Continue user-message metadata is the dict at :884-904. That is the place for the `lesson_continue` exploration summary.

## 2. TurnRequest and contract generation

- V: `class TurnRequest(BaseModel)` at `deeptutor/core/turn_request.py:127`, `model_config = ConfigDict(extra="forbid")` (:135). Unknown fields are REJECTED. New fields must be declared here. `to_payload()` (:245-248) is `model_dump(mode="python", exclude_unset=True)`.
- V: The selection tutor context has NO model. It is `selection_tutor_context: dict[str, Any] | None = None` (:206). The schema is `additionalProperties: true` (`web/contracts/schema/turn-protocol.json:1218-1230`). New keys inside it do not change the schema.
- V, HIDDEN WHITELIST: `_extract_selection_tutor_context(config) -> dict | None` (`_turn_runtime_shared.py:1165-1194`) rebuilds the dict from only `selected_text`, `parent_session_id`, `source_message_id`, `source_message_text`, `source_message_role`. It is called twice: `request_preparer.py:643` and `executor.py:262`. `unit_contract`, `unit_id` and `unit_hash` WILL BE DROPPED unless this function is extended. Also add a size clip (use `_clip_text`).
- V: How workspace modes flow:
  - There is no `mastery_mode` or `immersive_reading_mode` field on `TurnRequest`. The request carries `workspace_mode: str | None` (:170), `mastery_session_mode` (:179) and the `reading_*` fields.
  - Constants: `workspace_preferences.py:12-14` define `WORKSPACE_MODE_READING = "immersive_reading"`, `WORKSPACE_MODE_MASTERY = "mastery_path"`, `WORKSPACE_MODES`.
  - `_workspace_mode(value, *, capability="")` is at `_turn_runtime_shared.py:451`. It is called at executor.py:143.
  - They become booleans in `UnifiedContext.metadata`: `"mastery_mode": workspace_mode == WORKSPACE_MODE_MASTERY` (executor.py:973) and `"immersive_reading_mode": workspace_mode == WORKSPACE_MODE_READING` (:999). The `metadata={...}` dict spans :954-~1010. `UnifiedContext` is created at :919. `selection_tutor_context` goes in as `selection_tutor_context or {}` (:962).
  - Pattern for `lesson_mode`: read `payload.get("lesson_mode")` and add `"lesson_mode": bool(...)` to that metadata dict.
- V: Replay and regenerate: `_REPLAY_SNAPSHOT_FIELDS` (`request_preparer.py:51-77`) maps payload keys to snapshot keys. `_request_snapshot_metadata` (`_turn_runtime_shared.py:872-960`) copies selected payload keys into the user-message snapshot. The regenerate payload is built at `request_preparer.py:~1050-1130`, and :1157 re-validates through `TurnRequest.model_validate`. If a regenerate should keep `lesson_mode`, add it to these three places. I: otherwise a regenerated reply silently loses lesson mode.
- V: Validation entry: `request_preparer.py:153-155` `TurnRequest.model_validate(...).to_payload()`. Other validators: `app/service.py:38,117`, `unified_ws.py:213`.
- V, contract chain:
  - `deeptutor/api/contracts/turn_protocol.py:69` `class StartTurnCommand(TurnRequest)` inherits all fields.
  - `deeptutor/api/contracts/export.py` `render_contracts()` builds `openapi.json` (from `app.openapi()` plus `TurnRequest` and other models) and `turn-protocol.json`. Output dir is `web/contracts/schema/`.
  - `web/scripts/generate-contracts.mjs` turns the schemas into `web/contracts/generated/api.ts` and `turn-protocol.ts`. Hand parsers are `web/contracts/parse/turn-command.ts` and `turn-event.ts`.
  - Regenerate (`web/contracts/README.md`): `python scripts/export_frontend_contracts.py` (wrapper for `deeptutor.api.contracts.export:main`), then `cd web && npm run contracts:generate`.
  - Check: `python scripts/export_frontend_contracts.py --check` and `cd web && npm run contracts:check` (`web/package.json:17-18`; `contracts:check` is part of `check:fast`, :19).
  - Test: `tests/api/test_frontend_contract_export.py`.
  - A new `TurnRequest` field AND a new endpoint (`/explorations`) both change `openapi.json`. Both artifacts must be regenerated.

## 3. Child-session creation

- V: In `TurnRequestPreparer.start_turn` (`request_preparer.py:139`), the selection-tutor block is :641-692:
  - :641-648 extract the context, then :649-654 `_resolve_selection_tutor_context`, then :655 `payload["selection_tutor_context"] = ...`.
  - :656 `parent_session_id`. :657-658 reject a self-parent. :661-671 `validate_parent_assignment`. :672-688 inherit the parent's workspace and course.
  - :689-692 (`preference_update.update({...})`) set `parent_session_id`, `session_kind: "selection_tutor"`, `course_id`.
  - Preferences are written at ~:741 `await self.store.update_session_preferences(session["id"], preference_update)` (skipped when `payload.get("preserve_session_preferences")`).
  - `exploration_anchor` goes into `preference_update` in this block, from the cleaned context. It is persisted to `preferences_json` via `update_session_preferences` (SQLite `sqlite_store.py:3217` -> `_update_session_preferences_sync` :3191-3213: V, shallow merge `{**existing, **new}` then `upgrade_workspace_preferences`; a nested `exploration_anchor` dict REPLACES any prior value wholesale).
- V: `_selection_is_grounded(source_text: str, selected_text: str) -> bool` is at `_turn_runtime_shared.py:1272`.
- V: `async def _resolve_selection_tutor_context(store: Any, context: dict[str, Any]) -> dict[str, Any]` is at `_turn_runtime_shared.py:1290`. It:
  - copies the dict, and only when `parent_session_id` is set and `source_message_id` is an int > 0 it loads the parent's messages via `store.get_messages_for_context(parent_session_id, source_message_id)`;
  - sets `source_message_text` and `source_message_role` from the authoritative row;
  - raises `ValueError` if the selection is not grounded;
  - replaces the text with `_selection_source_excerpt(...)` (:1197, 12k char limit).
  - It builds on the whitelisted dict, so it too passes new keys only if `_extract_...` keeps them.
  - `source_message_id` must be an int > 0. PocketBase string ids are NOT supported for grounding (I, from the isinstance check).
- V: Related: `_format_selection_tutor_context` (`_turn_runtime_shared.py:1499`) renders the sidebar prompt. The executor calls it at executor.py:527-531.
- V: Existing tests: `tests/services/session/test_turn_runtime.py:309` `TestSelectionTutorContext`; `tests/services/session/test_turn_runtime_subscribe.py:403` and :485.

## 4. LoopExtension

- V: `class LoopExtension(Protocol)` at `deeptutor/capabilities/protocol.py:38-135`. Required surface: `name: str`, `owned_tools: tuple[str, ...]` (:108-112) and:
  - `def is_active(self, context: UnifiedContext) -> bool` (:114)
  - `def system_block(self, context: UnifiedContext, *, language: str, prompts: dict[str, Any]) -> PromptBlock | None` (:117-124)
  - `def augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` (:126)
  - `def pre_loop_seed(self, context: UnifiedContext) -> str` (:134)
  - Optional via getattr: `pre_loop`, `rebinding_tools`, `finish_instruction`, `skip_kb_seed`, and others.
  - `PromptBlock` is a frozen dataclass `(name: str, content: str)` (:30-35).
  - The pipeline calls `cap.pre_loop_seed(context)` and `cap.augment_kwargs` unconditionally (`pipeline.py:875-880`), so a new extension MUST define all five methods. `tests/capabilities/test_loop_registry.py:30-40` shows a minimal `_DemoLoop`.
- V, mastery: `MasteryLoopCapability`, `name = "mastery"` (`capabilities/mastery/loop.py:204,226`). `is_active` = `bool(context.metadata.get("mastery_mode"))` (:243). `system_block` is at :246.
- V, reading: `ReadingCapability`, `name = "immersive_reading"` (`capabilities/reading/capability.py:112-115`). `MODE_KEY = "immersive_reading_mode"` (:62). `is_active` is at :118 and `system_block` at :135. Prompts are YAML loaded with `importlib.resources` from `reading/prompts/{en,zh}/reading.yaml` (`_load_prompts` ~:75).
- V, registration: `deeptutor/capabilities/registry.py:46-87` `BUILTIN_LOOP_CAPABILITY_SPECS: tuple[LoopCapabilitySpec, ...]`. Each entry is `LoopCapabilitySpec(name, "module:Class")`; mastery at :48, immersive_reading at :66-69. `LoopCapabilitySpec.create()` (:27-35) raises if the instance `name` differs from the spec name. Registry functions:
  - `all_loop_capabilities()` (~:177) registers each spec into `get_capability_catalog()` with kind `"loop_extension"` and then creates it.
  - `active_loop_capabilities(context)` (~:191) filters on `is_active`.
  - Plugin entry points are discovered from groups `deeptutor.extensions` and the legacy `deeptutor.loop_capabilities` (:21-22, :134-155). Builtins shadow plugins.
- V: `deeptutor/runtime/bootstrap/builtin_capabilities.py` is the registry of TURN capabilities (the composer modes: `BUILTIN_CAPABILITY_CLASSES` at ~:43-45 and specs at ~:168+). It is NOT where loop extensions are registered. A lesson extension needs no entry there unless it is also a composer mode. It does not need one, since it is a flag on a chat turn.
- V: The chat pipeline collects extensions in `deeptutor/agents/loop/pipeline.py:830-831` `_active_loop_capabilities(self, context) -> tuple[LoopExtension, ...]` (calls `active_loop_capabilities`). The system blocks are gathered in `_capability_system_blocks(self, context)` (:863-873), which calls `cap.system_block(context, language=self.language, prompts=self._prompts)`. The tool names are `_capability_owned_tools` (:843-848).
- V: Import-cycle caveat: `capabilities/course_study/__init__.py` docstring says some modes must be lazy-loaded to avoid an interpreter-start cycle with the chat pipeline. Executor uses function-local imports of `deeptutor.capabilities.mastery.*` (`context_assembler.py:19`, `learning_adapter.py:152,283`, `request_preparer.py:463`). The lesson package should do the same: keep `capabilities/lesson/__init__.py` light, and have executor import it inside the function.
- V: Partner and cron turns do not go through the executor. They build their own `UnifiedContext` (`services/partners/runtime.py:812`, `services/cron/executor.py:151`). I: `lesson_mode` is absent from their metadata, so `is_active` is False for them without extra work. Still gate explicitly against `mastery_mode` / `immersive_reading_mode` and partner flags (`context.metadata.get("partner_group")`, `is_partner_authoring_turn` in `capabilities/partner_authoring/binding.py:92`).
- V: `capabilities/__init__.py` re-exports `active_loop_capabilities` and `all_loop_capabilities`. `spec/README.md:9` states "14 loop extensions", which becomes 15.

## 5. Sessions router and store

- V: Router file `deeptutor/api/routers/sessions.py`; `router = APIRouter()` (:28). It is mounted at `deeptutor/api/main.py:679` `app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"], dependencies=_auth)`. `_auth = [Depends(require_learning_surface)]` (main.py:600). Auth is therefore router-level, and no per-route dependency is declared.
- V: Declaration pattern: `@router.get("/{session_id}/ask-hint")` at :474-480; `@router.get("/{session_id}")` at :446-457 does `store = get_session_store()` then `store.get_session_with_messages(session_id)`, 404 via `HTTPException(status_code=404, detail="Session not found")`. `get_message_events` at :460-471 shows a Query-param pattern. `get_session_store` is imported at :17 from `deeptutor.services.session`. Static routes (`/capabilities` :46, `/search`, `/recycle-bin`) are declared before `/{session_id}`. The new `/{session_id}/explorations` has a distinct suffix, so there is no conflict.
- V, NO store method lists children. The brief's lines point at the workspace-filtered branch of `list_sessions` that EXCLUDES children: SQLite `sqlite_store.py:3005-3009` (`COALESCE(json_extract(s.preferences_json,'$.parent_session_id'),'') = ''`) and PocketBase `pocketbase_store.py:595-599`. The existing pattern for finding children is in Python: `list_all_sessions_snapshot(store, *, page_size=200)` (`services/session/organization.py:9`) then filter on `row["preferences"]["parent_session_id"]` (used at `sessions.py:610-615` and :625-638). Summary rows key the id as `session_id` (organization.py / sessions.py:631); `get_session()` rows use `id` (organization.py:~44 reads both).
- V, signatures:
  - SQLite `async def list_sessions(self, limit: int = 50, offset: int = 0, *, workspace_id: str | None = None) -> list[dict]` (`sqlite_store.py:3025`).
  - PocketBase `async def list_sessions(self, limit=50, offset=0, *, workspace_id=None)` (`pocketbase_store.py:570-576`). It silently returns `[]` on error (:623-625).
  - Protocol `services/session/protocol.py:230`.
  - Without `workspace_id` both return all non-deleted native sessions including children (`_WHERE_NATIVE`, `sqlite_store.py:2956`).
- V: `get_message_path(self, session_id: str, leaf_message_id: int) -> list[dict]` exists only in SQLite (`sqlite_store.py:2770`; sync worker :2738). It is absent from PocketBase and from `protocol.py` (grep: no match). `services/session/source_inventory.py:661-700` has a portable replacement: it uses `get_messages` plus a Python parent-chain walk and works on both stores. Reuse that pattern or its helper.
- V, completed turn mapping:
  - Turn status values `ACTIVE_TURN_STATUSES` and `TERMINAL_TURN_STATUSES = {"completed","failed","cancelled"}` (`sqlite_store.py:130`).
  - The link is `turns.assistant_message_id` (SQLite column :341, index :624-625), set via `link_turn_message(turn_id, assistant_message_id)` (:1937).
  - `get_turn(turn_id)` returns a dict with `status`, `assistant_message_id`, `failure_code` (`sqlite_store.py:150-185`, `Turn.to_dict`; `get_turn` :1609; protocol :97/:168; PocketBase :1334).
  - Serialized messages do NOT carry turn id or status (`_serialize_message`, :2577-2597). `get_message_trace(session_id, message_id, ...)` returns `turn_id` (SQLite ~:1943-1975).
  - SQLite has an internal lookup `SELECT id, status FROM turns WHERE session_id=? AND assistant_message_id=?` (:2400-2410), not exposed.
  - PocketBase's `turns` records have `assistant_message_id` (:1115) and `status` (:1279).
  - I: `/explorations` needs either (a) a small new store method `get_turn_status_for_message` on both stores, or (b) a metadata stamp at insert time (needs the `_resolve_turn_outcome` hoist from section 1), or (c) treat "has a non-empty assistant message" as complete. The Continue summary must be deterministic, so (a) or (b) is cleaner.
- V: Existing endpoint `GET /api/sessions/capabilities` (`sessions.py:42-53`, model `SessionStoreCapabilities`) is the only session-scoped capability endpoint the web app reads (`web/lib/session-api.ts:12-17`).

## 6. Token estimate

- V: `deeptutor/services/llm/usage_estimation.py` exposes only `estimate_prompt_tokens(messages: Any) -> int` (:15), chars/3.5 over a message structure, plus `ESTIMATED_IMAGE_TOKENS = 1024`. Calling it with a plain string works (`str(messages)`) but is a message-list estimator.
- V, text-level alternatives:
  - `deeptutor/services/session/context_builder.py:103` `count_tokens(text: str) -> int` (tiktoken cl100k_base, fallback `len//4`; tiktoken import is function-local). This is the one the session layer already uses.
  - `deeptutor/logging/stats/llm_stats.py:59` `estimate_tokens(text: str) -> int` (1.3 per whitespace-separated word; poor for CJK). Re-exported by `deeptutor/logging/__init__.py`.
- I: use `context_builder.count_tokens` for the unit-size budget. A splitter parity fixture must pin one estimator. Avoid tiktoken in a splitter shared with TypeScript (tokenizer mismatch); prefer a character count.

## 7. Feature flags

- V: There is no feature-flag module. Server booleans are keys in `DEFAULT_SYSTEM_SETTINGS` (`deeptutor/services/config/runtime_settings.py:16-92`), persisted in `data/user/settings/system.json` (not read).
- V, example `capability_routing_enabled`:
  - Default `False` (:40).
  - Normalised in `RuntimeSettingsService._normalize_system` (:1349; entry :1385-1387) with `_coerce_bool` (:442).
  - Env override `DEEPTUTOR_CAPABILITY_ROUTING_ENABLED` in `_apply_system_process_overrides` (:901, line :930-931).
  - Read: `load_system_settings()` (:1512) then `.get("capability_routing_enabled")` (`request_preparer.py:167-173`), at call time with no restart.
  - Listed in the admin-only export `_SYSTEM_FIELDS` (`services/config/settings_profile.py:46-57`, served by `GET /api/settings/profile`, `routers/settings.py:1304-1309`, admin-only).
  - A dotted `lesson_experience.enabled` would be a nested dict (the `security_guard` pattern, :74-92, normalised at :1369-1400): add `"lesson_experience": {"enabled": False}` to the defaults, normalise it in `_normalize_system`, add an env override, and optionally add it to `_SYSTEM_FIELDS`.
- V: The web app does not read these flags. A web grep for `capability_routing_enabled`, `version_check_enabled` and `sandbox_allow_subprocess` returned no hits. `GET /api/settings` (settings.py:922-940) returns only `ui` for non-admins. I: the flag must be exposed through a new field on `/api/sessions/capabilities` (`SessionStoreCapabilities`, sessions.py:42-53) or a dedicated route. Note `web/lib/session-api.ts:12-17` parses it as a boolean-only reader of `submission_replacement`, and the result is cached by `withClientCache`.
- V: Server-side gating of `lesson_mode`/`lesson_continue` belongs in `request_preparer.start_turn` near :167 (where `load_system_settings` is already used) or in the extension's `is_active`.

## 8. Logging

- V: Logger convention is stdlib `logger = logging.getLogger(__name__)` (executor.py:64). There is no structlog.
- V: Context binding is `bind_log_context(**fields)` (a contextmanager, `deeptutor/logging/context.py`) over a `ContextVar`. Allowed fields are `LOG_CONTEXT_FIELDS = ("request_id","turn_id","session_id","task_id","capability","stage","sink")` (context.py:12-20). `ContextFilter` (`logging/formatters.py:13-23`) copies the context onto records. `JsonlFormatter` (formatters.py:26-39) emits `{"timestamp","level","logger","message","context",["exception"]}`.
- V: Only those 7 keys get into `context`. Arbitrary `extra={...}` fields (such as `unit_count`) are dropped by `JsonlFormatter`. To log lesson fields structurally, either extend `LOG_CONTEXT_FIELDS` (plus `logging/__init__.py`, `tests/logging/test_formatters.py`, `spec/backend/core-logging.md`) or embed them in the message as `key=value`.
- V: Only two production uses of `bind_log_context`: `api/routers/question.py:276,459` and `api/utils/task_log_stream.py:355`. Example: `with bind_log_context(task_id=task_id, capability="deep_question", sink="ui")`. The executor does not bind a context and uses printf-style messages (`logger.warning("Session title generation failed for turn %s", turn_id, exc_info=True)`, executor.py:1241). `logger.error("Turn %s failed: %s", turn_id, exc, exc_info=True)` is at :1378.
- I: Match the executor style: `logger.info("lesson_units split session=%s turn=%s units=%d", ...)`, with `logger = logging.getLogger(__name__)`. Do not log content (privacy).

## 9. Tests

- Executor insert paths: V that no test drives `_run_turn` end to end against a real store. `tests/services/session/test_turn_runtime.py` covers only helpers: `TestAssemblePersistedAnswer` (:128; the zh-repair test :129), `TestSelectionTutorContext` (:309), `TestRetractedRoundCallId` (:71). I: use a fake `store` (the file's `FakeStore` classes at :330, :362, :391, :413 are for other tests) or `SQLiteSessionStore(tmp_path / "x.db")`, as `tests/services/session/test_turn_runtime_subscribe.py` does. Files that import `_run_turn`/`TurnExecutor`: `tests/services/session/test_capability_routing.py`, `test_reply_language_override.py`, `test_turn_runtime_subscribe.py`, `tests/reading/test_turn_wiring.py`, `tests/video_learning/test_turn_wiring.py`, `tests/multi_user/test_learning_reading_turns.py`, `tests/app/test_turn_application_service.py`. A cancel-path test must be new (`tests/api/test_mastery_path_turn_cancellation.py` only covers lease cancellation).
- Regenerate: `tests/services/session/test_regenerate.py` (`TestRegenerateLastTurn` :190, `_FakeStartTurnRecorder` :122; e2e :592).
- Selection tutor start and persistence: `test_turn_runtime_subscribe.py:403` (`test_start_turn_preserves_selection_tutor_runtime_context`, uses `TurnRuntimeManager(store)` with `_run_turn` monkeypatched to a no-op and asserts `runtime._executions[turn["id"]].payload["selection_tutor_context"]`) and :485 (`test_selection_tutor_inherits_parent_course`). The best base for the `exploration_anchor` test.
- Sessions router API: the pattern in `tests/api/test_sessions_trace.py:1-45` is `SQLiteSessionStore(tmp_path/"chat.db")`, `monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)`, a `FastAPI()` with `include_router(sessions_router.router, prefix="/api/sessions")`, and `TestClient`. Also `tests/api/test_session_organization.py` (`_ReorderingStore` fake with `list_sessions(*, limit, offset)`), `test_sessions_truncation.py`, `test_sessions_recycle.py`, `test_sessions_permanent_delete.py`.
- PocketBase fake: `tests/services/session/test_pocketbase_store_fallbacks.py` (`_Record`, `_Collection` with an in-memory equality-filter matcher at :68-110, `PocketBaseSessionStore()` at :225) and `test_pocketbase_isolation.py`. The fake `_matches` only understands a few filter forms (workspace, role pair, `content~`, equality clauses), so a new child-listing filter needs a matcher extension.
- LoopExtension tests: `tests/capabilities/test_loop_registry.py` (registry plus `_DemoLoop`), `test_mastery_capability.py`, `test_mastery_loop_pipeline.py`, `test_course_study.py`, `test_partner_group_capability.py`, `test_partner_authoring_capability.py`. Reading: `tests/reading/` (`test_turn_wiring.py`). I: no dedicated reading-capability `is_active` test was opened.
- Parity: `tests/core/test_answer_call_kinds.py` shares NO data. It parses the TS source by regex (`web/lib/stream.ts`, `index("export function shouldAppendEventContent")`, `re.findall(r'meta\.call_kind === "([a-z_]+)"', ...)`) and compares against the Python constant `ANSWER_BEARING_CALL_KINDS`. There is no JSON fixture mechanism. `tests/fixtures/` holds `ci_model_catalog.json`, `lightrag_bridge`, `web/vector_article.html`; no file under `web/` references `tests/fixtures` (grep). I: for splitter parity, create a shared JSON fixture (for example `tests/fixtures/lesson_split_cases.json`) read by pytest and by a vitest file in `web/tests` via `../../tests/fixtures/...`. That is new infrastructure, so confirm the vitest root allows reading outside `web/`.
- Contract and architecture tests: `tests/api/test_frontend_contract_export.py`, `tests/architecture/test_import_boundaries.py` (runs `scripts/check_architecture.py`), `tests/logging/test_formatters.py`.
- Settings tests: `tests/api/test_settings_router.py`, `tests/config/`.

## 10. Spec contracts under `spec/backend/` that need updating

All are V as existing files (ls); the mapping is I (not every file was read).
- `session-turns.md` and `session.md` (under `spec/backend/services/`): executor insert paths, request_preparer, selection tutor context, `_turn_runtime_shared`.
- `session-stores.md`: if a store method is added (child lookup or turn status for a message), and the PocketBase gap for `get_message_path`.
- `api-sessions.md`: the new `GET /api/sessions/{session_id}/explorations` and any change to `/capabilities`.
- `api-contracts.md`: the `TurnRequest` fields `lesson_mode` and `lesson_continue`, regenerated artifacts.
- `core-core.md`: `deeptutor/core/turn_request.py` fields.
- `agents-loop.md`: pipeline collecting a new extension.
- `capabilities-index.md` plus a new `capabilities-lesson.md`: the new package. Also `capabilities-shared.md` if the protocol or registry is touched, and `capabilities-prompts.md` if the prompts are added.
- `services/config.md` and `services/settings.md` and, if touched, `api-settings.md`: `lesson_experience.enabled` in `DEFAULT_SYSTEM_SETTINGS`.
- `core-logging.md`: only if `LOG_CONTEXT_FIELDS` changes.
- `spec/README.md:9` (loop extension count 14 to 15), `spec/tests/backend-tests.md` for new tests, and `spec/web/` for web-side files (out of scope here).
- AGENT.md rule: update the matching contract in the same change.

## 11. Layering

- V: `.importlinter` has only three contracts (37 lines):
  - `core-purity` (`deeptutor.core` may not import app, api, runtime, services);
  - `no-api-backimports` (runtime, services, knowledge, learning, multi_user, capabilities, agents may not import `deeptutor.api`; ignore `learning.tests.**`);
  - `app-adapter-direction` (app may not import api).
- V: `scripts/check_architecture.py` (AST, includes function-local imports) enforces the same edges plus: domain/runtime code may not import `deeptutor.app` (:`source not in {"", "api", "app"} and target == "app"`), and the four layers (core, domain_runtime, application, adapter) may not form a cycle. `_layer()` puts everything except core, app and api into one `domain_runtime` layer, so edges between `services`, `capabilities` and `agents` are unconstrained.
- V: Answer: executor (`services/session`) to `capabilities.lesson` is allowed, with no rule against it. `no-api-backimports` and `check_architecture` only forbid the `api` and `app` targets. Precedent: `services/session/turns/{request_preparer,learning_adapter,context_assembler}.py` already import `deeptutor.capabilities.mastery.*` lazily. `agents/loop` to `capabilities.lesson` is allowed (it already imports `capabilities.registry`).
- Constraints to respect:
  - `capabilities/lesson/` must not import `deeptutor.api` or `deeptutor.app`.
  - `deeptutor.core` (for example `core/turn_request.py`) must not import `capabilities.lesson`. Put shared pure types or constants in `core` or keep the splitter free of core imports.
  - I: the splitter used by the executor is pure Python and should not import `services.session` back (avoids an intra-layer cycle that no tool checks, but it is an interpreter-start hazard, see section 4).
  - `web/.dependency-cruiser.cjs` governs the web side (not read).

## Unchecked or weak points

- I: PocketBase `update_session_preferences` merge semantics (SQLite is V: shallow merge).
- I: whether `get_session_with_messages` exposes any per-message turn status (a `trace` object appears on assistant rows; its fields were not read).
- Not read: `web/.dependency-cruiser.cjs`, vitest config, `tests/capabilities/test_course_study.py` internals, `tests/config/`, and `settings.json` data (forbidden).
