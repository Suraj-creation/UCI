# services/partners

## Overview

Partner services own companion configuration/lifecycle, workspace/soul/session state and execution from IM/group messages. The manager tracks live instances/turns; owner/synthetic scopes isolate execution. QR channel onboarding is short-lived process state.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/partners/__init__.py` | Partner services — lifecycle, runtime, workspace, and sessions. |
| `deeptutor/services/partners/channel_onboarding.py` | Short-lived QR onboarding for Feishu/Lark and WeCom partner channels. |
| `deeptutor/services/partners/channel_state_migration.py` | One-shot rehoming of channel state that used to be shared by all partners. |
| `deeptutor/services/partners/commands.py` | Slash commands for partner chat surfaces. |
| `deeptutor/services/partners/drafts.py` | User-scoped Partner profile drafts produced by the chat engine. |
| `deeptutor/services/partners/interaction.py` | Request-local ownership for a human's interaction with a Partner. |
| `deeptutor/services/partners/links.py` | Linking a chat-channel account to a DeepTutor account. |
| `deeptutor/services/partners/manager.py` | Partner Manager — create / start / stop / manage in-process partners. |
| `deeptutor/services/partners/model_runtime.py` | Helpers for resolving per-partner LLM model selection. |
| `deeptutor/services/partners/runtime.py` | Partner agent runtime — drives the chat agent loop from IM messages. |
| `deeptutor/services/partners/runtime_status.py` | Shared, credential-free Partner runtime status. |
| `deeptutor/services/partners/scope.py` | Synthetic user scope for partner runtimes. |
| `deeptutor/services/partners/sessions.py` | Lightweight JSONL conversation store for partner sessions. |
| `deeptutor/services/partners/web_continuity.py` | Opt-in active web conversation shared by one account's browsers. |
| `deeptutor/services/partners/weixin_onboarding.py` | Run the personal-WeChat QR login from the web app instead of the terminal. |
| `deeptutor/services/partners/workspace.py` | Partner workspace layout + asset provisioning. |
| `deeptutor/services/partners/workspace_binding.py` | A Partner may use one of its owner's registered content workspaces. |

## Interface

`PartnerManager` creates/starts/stops instances and coordinates live turns (`PartnerInstance`, `LiveTurn`). `PartnerRunner` executes with `PartnerTurnOptions`. Busy and stale-session failures are distinct. `[deeptutor/services/partners/runtime.py:PartnerRunner.process_message]` serializes the session/actor lane and `[deeptutor/services/partners/runtime.py:PartnerRunner._execute_turn]` invokes TurnEngine directly, bypassing TurnApplicationService admission/journaling. With `options.persist`, process_message appends user and nonempty assistant results after execution to `[deeptutor/services/partners/sessions.py:PartnerSessionStore]` (separate JSONL/index plus captured event/model/artifact metadata). This path does not inherit the interactive session-store receipt/replay guarantees. `ChannelOnboardingManager` handles Feishu/Lark and WeCom QR sessions; actual IM transport adapters live outside this package.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `ChannelOnboardingError` (Exception) — [deeptutor/services/partners/channel_onboarding.py:ChannelOnboardingError]. An onboarding request could not be started, polled, or applied.
- `ChannelOnboardingError.__init__(self, message: str, *, status_code: int=400) -> None` — [deeptutor/services/partners/channel_onboarding.py:ChannelOnboardingError.__init__].
- `OnboardingSession` — [deeptutor/services/partners/channel_onboarding.py:OnboardingSession].
- `ChannelOnboardingManager` — [deeptutor/services/partners/channel_onboarding.py:ChannelOnboardingManager]. Manage in-memory scan sessions and apply completed credentials.
- `ChannelOnboardingManager.__init__(self, *, client_factory: Callable[[], httpx.AsyncClient] | None=None, now: Callable[[], float]=time.monotonic) -> None` — [deeptutor/services/partners/channel_onboarding.py:ChannelOnboardingManager.__init__].
- `async ChannelOnboardingManager.start(self, partner_id: str, channel: ChannelName) -> dict[str, Any]` — [deeptutor/services/partners/channel_onboarding.py:ChannelOnboardingManager.start].
- `get_channel_onboarding_manager() -> ChannelOnboardingManager` — [deeptutor/services/partners/channel_onboarding.py:get_channel_onboarding_manager].
- `reset_channel_onboarding_manager_for_tests() -> None` — [deeptutor/services/partners/channel_onboarding.py:reset_channel_onboarding_manager_for_tests].
- `rehome_shared_channel_state(candidates: Mapping[str, Mapping[str, Any]]) -> None` — [deeptutor/services/partners/channel_state_migration.py:rehome_shared_channel_state]. Copy each legacy shared channel state dir to the partner that owns it.
- `PartnerCommandSpec` — [deeptutor/services/partners/commands.py:PartnerCommandSpec].
- `PartnerCommandResult` — [deeptutor/services/partners/commands.py:PartnerCommandResult].
- `partner_command_palette() -> list[dict[str, str]]` — [deeptutor/services/partners/commands.py:partner_command_palette].
- `build_partner_help_text() -> str` — [deeptutor/services/partners/commands.py:build_partner_help_text].
- `looks_like_partner_command(text: str) -> bool` — [deeptutor/services/partners/commands.py:looks_like_partner_command].
- `PartnerCommandHandler` — [deeptutor/services/partners/commands.py:PartnerCommandHandler].
- `PartnerCommandHandler.__init__(self, *, partner_id: str, config: Any, store: PartnerSessionStore, save_config: Callable[[str, Any], None] | None=None) -> None` — [deeptutor/services/partners/commands.py:PartnerCommandHandler.__init__].
- `PartnerDraft` — [deeptutor/services/partners/drafts.py:PartnerDraft].
- `PartnerDraftStore` — [deeptutor/services/partners/drafts.py:PartnerDraftStore]. Small atomic JSON store rooted in the current human user's workspace.
- `PartnerDraftStore.create(self, profile: dict[str, Any]) -> PartnerDraft` — [deeptutor/services/partners/drafts.py:PartnerDraftStore.create].
- `PartnerDraftStore.get(self, draft_id: str) -> PartnerDraft | None` — [deeptutor/services/partners/drafts.py:PartnerDraftStore.get].
- `PartnerDraftStore.save(self, draft: PartnerDraft) -> None` — [deeptutor/services/partners/drafts.py:PartnerDraftStore.save].
- `actor_for_account(user_id: str) -> CurrentUser | None` — [deeptutor/services/partners/interaction.py:actor_for_account]. Rebuild the ``CurrentUser`` for a stored account id, or None if it is gone.
- `personal_actor_id(actor: CurrentUser | None) -> str | None` — [deeptutor/services/partners/interaction.py:personal_actor_id]. Account id requiring private Partner state, or ``None`` for legacy scope.
- `session_sessions_dir(partner_id: str, actor: CurrentUser | None) -> Path` — [deeptutor/services/partners/interaction.py:session_sessions_dir]. Where *actor*'s conversations with *partner_id* live.
- `session_store_for(partner_id: str, actor: CurrentUser | None) -> PartnerSessionStore` — [deeptutor/services/partners/interaction.py:session_store_for]. The single store that owns *actor*'s conversations with *partner_id*.
- `forget_partner_stores(partner_id: str) -> None` — [deeptutor/services/partners/interaction.py:forget_partner_stores]. Drop cached stores for a deleted partner.
- `PartnerTurnContext` — [deeptutor/services/partners/interaction.py:PartnerTurnContext].
- `build_partner_turn_context(partner_id: str, actor: CurrentUser | None, store: PartnerSessionStore, *, legacy_own_memory: PathService, partner_name: str='') -> PartnerTurnContext` — [deeptutor/services/partners/interaction.py:build_partner_turn_context].
- `get_partner_turn_context() -> PartnerTurnContext | None` — [deeptutor/services/partners/interaction.py:get_partner_turn_context].
- `partner_turn_context(context: PartnerTurnContext) -> Iterator[None]` — [deeptutor/services/partners/interaction.py:partner_turn_context].
- `LinkCode` — [deeptutor/services/partners/links.py:LinkCode].
- `link_key(channel: str, sender_id: str) -> str` — [deeptutor/services/partners/links.py:link_key]. The stable identifier for one account on one channel.
- `issue_link_code(partner_id: str, user_id: str) -> LinkCode` — [deeptutor/services/partners/links.py:issue_link_code]. Mint a single-use code for *user_id*, replacing any code they still hold.
- `redeem_link_code(partner_id: str, code: str, *, channel: str, sender_id: str) -> str | None` — [deeptutor/services/partners/links.py:redeem_link_code]. Bind *channel*/*sender_id* to whoever holds *code*; the account id, or None.
- `linked_user_id(partner_id: str, channel: str, sender_id: str) -> str | None` — [deeptutor/services/partners/links.py:linked_user_id]. The account behind a channel sender, or None when it is unlinked.
- `list_links(partner_id: str, user_id: str) -> list[dict[str, Any]]` — [deeptutor/services/partners/links.py:list_links]. Every channel account *user_id* has linked to this partner.
- `remove_link(partner_id: str, user_id: str, key: str) -> bool` — [deeptutor/services/partners/links.py:remove_link]. Unlink one channel account. Only its own owner may.
- `forget_partner_links(partner_id: str) -> None` — [deeptutor/services/partners/links.py:forget_partner_links]. Drop the cached lock for a deleted partner (its file goes with it).
- `PartnerTurnBusyError` (RuntimeError) — [deeptutor/services/partners/manager.py:PartnerTurnBusyError]. A new message cannot take over an in-flight web conversation.
- `PartnerStaleSessionError` (RuntimeError) — [deeptutor/services/partners/manager.py:PartnerStaleSessionError]. A browser submitted a key that is no longer selected for its account.
- `PartnerStaleSessionError.__init__(self, active_session_key: str) -> None` — [deeptutor/services/partners/manager.py:PartnerStaleSessionError.__init__].
- `mask_channel_secrets(channels: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/partners/manager.py:mask_channel_secrets]. Deep-copy ``channels`` and replace any secret-looking string field with ``***``.
- `strip_legacy_global_delivery(channels: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/partners/manager.py:strip_legacy_global_delivery]. Remove deprecated top-level delivery switches from channel config.
- `slugify_partner_id(name: str) -> str` — [deeptutor/services/partners/manager.py:slugify_partner_id]. ASCII/URL-safe partner id derived from a display name (see :func:`_slugify_id`); pure-CJK names get a stable ``partner-<hash>`` id.
- `slugify_soul_id(name: str) -> str` — [deeptutor/services/partners/manager.py:slugify_soul_id]. ASCII/URL-safe soul-library id. Soul ids ride in ``/souls/<id>`` URLs exactly like partner ids, so they get the same treatment (see :func:`_slugify_id`); pure-CJK names get a stable ``soul-<hash>`` id.
- `PartnerConfig` — [deeptutor/services/partners/manager.py:PartnerConfig]. Configuration for a single partner.
- `LiveTurn` — [deeptutor/services/partners/manager.py:LiveTurn]. A web turn decoupled from any single WebSocket connection.
- `PartnerActivityFeed` — [deeptutor/services/partners/manager.py:PartnerActivityFeed]. Per-account broadcast feed for turns arriving from external channels.
- `PartnerGroupTurnResponse` — [deeptutor/services/partners/manager.py:PartnerGroupTurnResponse]. Private execution result returned only to the Group orchestrator.
- `PartnerInstance` — [deeptutor/services/partners/manager.py:PartnerInstance]. A running partner and its runtime objects.
- `PartnerManager` — [deeptutor/services/partners/manager.py:PartnerManager]. Manage partner instances running in-process.
- `PartnerManager.__init__(self) -> None` — [deeptutor/services/partners/manager.py:PartnerManager.__init__].
- `get_partner_manager() -> PartnerManager` — [deeptutor/services/partners/manager.py:get_partner_manager].
- `normalize_partner_llm_selection(value: Any) -> dict[str, str] | None` — [deeptutor/services/partners/model_runtime.py:normalize_partner_llm_selection]. Return a validated selection dict, or ``None`` for system default.
- `resolve_partner_llm_config(partner_config: Any) -> LLMConfig` — [deeptutor/services/partners/model_runtime.py:resolve_partner_llm_config]. Resolve the effective LLM config for a partner config object.
- `PartnerTurnOptions` — [deeptutor/services/partners/runtime.py:PartnerTurnOptions]. Turn-local overrides used by orchestrators such as Partner Groups.
- `PartnerRunner` — [deeptutor/services/partners/runtime.py:PartnerRunner]. Consume a partner's inbound bus and answer with the chat agent loop.
- `PartnerRunner.__init__(self, partner_id: str, config: Any, bus: MessageBus, save_config: Callable[[str, Any], None] | None=None, on_channel_activity: ChannelActivityCallback | None=None) -> None` — [deeptutor/services/partners/runtime.py:PartnerRunner.__init__].
- `async PartnerRunner.run(self) -> None` — [deeptutor/services/partners/runtime.py:PartnerRunner.run]. Long-running consumer: one task per message, serialised per session.
- `PartnerRuntimeStatusRepository` — [deeptutor/services/partners/runtime_status.py:PartnerRuntimeStatusRepository]. WAL SQLite projection written by the leader and read by every worker.
- `PartnerRuntimeStatusRepository.__init__(self, path: Path | None=None) -> None` — [deeptutor/services/partners/runtime_status.py:PartnerRuntimeStatusRepository.__init__].
- `PartnerRuntimeStatusRepository.get(self, partner_id: str) -> dict[str, Any] | None` — [deeptutor/services/partners/runtime_status.py:PartnerRuntimeStatusRepository.get].
- `PartnerRuntimeStatusRepository.list(self) -> dict[str, dict[str, Any]]` — [deeptutor/services/partners/runtime_status.py:PartnerRuntimeStatusRepository.list].
- `PartnerRuntimeStatusRepository.delete(self, partner_id: str) -> None` — [deeptutor/services/partners/runtime_status.py:PartnerRuntimeStatusRepository.delete].
- `get_partner_runtime_status_repository() -> PartnerRuntimeStatusRepository` — [deeptutor/services/partners/runtime_status.py:get_partner_runtime_status_repository].
- `partner_user_id(partner_id: str) -> str` — [deeptutor/services/partners/scope.py:partner_user_id].
- `is_partner_user_id(user_id: str) -> bool` — [deeptutor/services/partners/scope.py:is_partner_user_id]. Whether *user_id* names a synthetic partner scope rather than a person.
- `partner_scope(partner_id: str) -> UserScope` — [deeptutor/services/partners/scope.py:partner_scope].
- `partner_user(partner_id: str, *, name: str='') -> CurrentUser` — [deeptutor/services/partners/scope.py:partner_user].
- `conversation_scope(channel: str, chat_type: str) -> str` — [deeptutor/services/partners/sessions.py:conversation_scope]. Whether a conversation is a ``group`` chat, a ``direct`` one, or unknown.
- `PartnerSessionStore` — [deeptutor/services/partners/sessions.py:PartnerSessionStore]. Append-only JSONL persistence for one partner's conversations.
- `PartnerSessionStore.__init__(self, sessions_dir: Path) -> None` — [deeptutor/services/partners/sessions.py:PartnerSessionStore.__init__].
- `validate_session_key(session_key: str) -> str` — [deeptutor/services/partners/web_continuity.py:validate_session_key]. Return the session-store stem used by history and the session list.
- `get_web_continuity(partner_id: str, account_id: str) -> dict[str, str | bool | None]` — [deeptutor/services/partners/web_continuity.py:get_web_continuity].
- `set_web_continuity(partner_id: str, account_id: str, *, enabled: bool, session_key: str | None=None, idle_lock: Callable[[str], ContextManager[None]] | None=None) -> dict[str, str | bool | None]` — [deeptutor/services/partners/web_continuity.py:set_web_continuity].
- `move_active_web_session(partner_id: str, account_id: str, *, session_key: str, new_session_key: str, only_if_current: bool=True, idle_lock: Callable[[str], ContextManager[None]] | None=None) -> str | None` — [deeptutor/services/partners/web_continuity.py:move_active_web_session]. Update a selected key after archive/delete/branch/resume while enabled.
- `fresh_web_session_key() -> str` — [deeptutor/services/partners/web_continuity.py:fresh_web_session_key].
- `render_qr_svg(payload: str) -> str` — [deeptutor/services/partners/weixin_onboarding.py:render_qr_svg]. The code as an inline SVG, or ``""`` when it cannot be drawn here.
- `async start_login(partner_id: str) -> dict[str, Any]` — [deeptutor/services/partners/weixin_onboarding.py:start_login]. Issue a QR code for this partner and return what the browser must draw.
- `async poll_login(partner_id: str, session_id: str) -> dict[str, Any]` — [deeptutor/services/partners/weixin_onboarding.py:poll_login]. Advance one attempt and report its state.
- `current_scan_payload(partner_id: str, session_id: str) -> str` — [deeptutor/services/partners/weixin_onboarding.py:current_scan_payload]. What to draw right now — it changes when an expired code is re-issued.
- `forget(session_id: str) -> None` — [deeptutor/services/partners/weixin_onboarding.py:forget].
- `ensure_partner_workspace(partner_id: str) -> Path` — [deeptutor/services/partners/workspace.py:ensure_partner_workspace]. Create the full chat-format workspace tree; returns the scope root.
- `strip_frontmatter(text: str) -> str` — [deeptutor/services/partners/workspace.py:strip_frontmatter]. Drop a leading YAML frontmatter block (``---`` … ``---``) if present.
- `soul_path(partner_id: str) -> Path` — [deeptutor/services/partners/workspace.py:soul_path].
- `read_soul(partner_id: str) -> str` — [deeptutor/services/partners/workspace.py:read_soul].
- `write_soul(partner_id: str, content: str) -> None` — [deeptutor/services/partners/workspace.py:write_soul].
- `provision_assets(partner_id: str, *, knowledge_bases: list[str] | None=None, skills: list[str] | None=None, notebooks: list[str] | None=None) -> dict[str, Any]` — [deeptutor/services/partners/workspace.py:provision_assets]. Copy the requested assets into the partner workspace.
- `list_assets(partner_id: str) -> dict[str, list[dict[str, Any]]]` — [deeptutor/services/partners/workspace.py:list_assets].
- `remove_asset(partner_id: str, asset_type: str, name: str) -> bool` — [deeptutor/services/partners/workspace.py:remove_asset].
- `workspace_owner(owner_id: str)` — [deeptutor/services/partners/workspace_binding.py:workspace_owner].
- `validate_partner_workspace(workspace_id: str, owner_id: str) -> str` — [deeptutor/services/partners/workspace_binding.py:validate_partner_workspace].
- `partner_content_context(partner_id: str, config)` — [deeptutor/services/partners/workspace_binding.py:partner_content_context].


### Data shapes

- [deeptutor/services/partners/channel_onboarding.py:OnboardingSession]: `session_id: str`; `partner_id: str`; `channel: ChannelName`; `status: OnboardingStatus`; `qr_payload: str`; `fallback_url: str`; `poll_interval_seconds: int`; `deadline_monotonic: float`; `expires_at: datetime`; `feishu_device_code: str | None = None`; `feishu_domain: str = 'feishu'`; `wecom_scode: str | None = None`; `credentials: dict[str, str] = field(default_factory=dict)`; `error_code: str | None = None`; `terminal_at: float | None = None`; `lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)`.
- [deeptutor/services/partners/commands.py:PartnerCommandSpec]: `command: str`; `description: str`; `arg_hint: str = ''`.
- [deeptutor/services/partners/commands.py:PartnerCommandResult]: `content: str`; `metadata: dict[str, Any] | None = None`.
- [deeptutor/services/partners/drafts.py:PartnerDraft]: `draft_id: str`; `owner_id: str`; `name: str`; `description: str`; `soul: str`; `language: str = ''`; `emoji: str = ''`; `color: str = ''`; `enabled_tools: list[str] | None = None`; `builtin_tools: list[str] | None = None`; `mcp_tools: list[str] | None = field(default_factory=list)`; `status: str = 'pending'`; `created_at: str = ''`; `created_partner_id: str = ''`; `version: int = 1`.
- [deeptutor/services/partners/interaction.py:PartnerTurnContext]: `partner_id: str`; `actor: CurrentUser | None`; `store: PartnerSessionStore`; `own_memory: PathService`; `shared_memory: PathService`; `partner_name: str = ''`.
- [deeptutor/services/partners/links.py:LinkCode]: `code: str`; `expires_at: str`.
- [deeptutor/services/partners/manager.py:PartnerConfig]: `name: str`; `description: str = ''`; `owner_id: str = ''`; `workspace_id: str = ''`; `channels: dict[str, Any] = field(default_factory=dict)`; `llm_selection: dict[str, str] | None = None`; `backup_llm_selection: dict[str, str] | None = None`; `model: str | None = None`; `language: str = ''`; `emoji: str = ''`; `color: str = ''`; `avatar: str = ''`; `soul_origin: dict[str, str] = field(default_factory=dict)`; `enabled_tools: list[str] | None = None`; `builtin_tools: list[str] | None = None`; `mcp_tools: list[str] | None = field(default_factory=list)`.
- [deeptutor/services/partners/manager.py:LiveTurn]: `user_content: str = ''`; `events: list[dict[str, Any]] = field(default_factory=list)`; `terminal: list[dict[str, Any]] = field(default_factory=list)`; `done: bool = False`; `subscribers: set[asyncio.Queue] = field(default_factory=set, repr=False)`; `task: asyncio.Task | None = field(default=None, repr=False)`; `turn_lock: BinaryIO | None = field(default=None, repr=False)`.
- [deeptutor/services/partners/manager.py:PartnerActivityFeed]: `max_recent: int = 32`.
- [deeptutor/services/partners/manager.py:PartnerGroupTurnResponse]: `content: str`; `events: list[dict[str, Any]] = field(default_factory=list)`; `invocation: dict[str, Any] | None = None`.
- [deeptutor/services/partners/manager.py:PartnerInstance]: `partner_id: str`; `config: PartnerConfig`; `started_at: datetime = field(default_factory=datetime.now)`; `tasks: list[asyncio.Task] = field(default_factory=list, repr=False)`; `runner: PartnerRunner | None = None`; `channel_manager: Any = None`; `activity_feed: PartnerActivityFeed = field(default_factory=PartnerActivityFeed)`; `channel_bindings: dict[str, str] = field(default_factory=dict)`; `reload_lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)`; `last_reload_error: str | None = None`; `live_turns: dict[str, LiveTurn] = field(default_factory=dict, repr=False)`.
- [deeptutor/services/partners/runtime.py:PartnerTurnOptions]: `conversation_history: list[dict[str, Any]] | None = None`; `shared_context: str = ''`; `group_id: str = ''`; `group_name: str = ''`; `group_members: tuple[dict[str, str], ...] = ()`; `allow_invoke_other: bool = False`; `persist: bool = True`; `allow_commands: bool = True`; `capture_events: bool = True`.
- [deeptutor/services/partners/weixin_onboarding.py:_Attempt]: `partner_id: str`; `qrcode_id: str`; `scan_payload: str`; `poll_base_url: str`; `route_tag: str`; `client_version: int`; `created_at: float`; `status: str = 'waiting'`; `error: str = ''`; `refreshes: int = 0`.

### Additional caller-facing methods

- `async ChannelOnboardingManager.status(self, partner_id: str, session_id: str) -> dict[str, Any]` — [deeptutor/services/partners/channel_onboarding.py:ChannelOnboardingManager.status].
- `async PartnerRunner.process_message(self, msg: InboundMessage, *, on_event: EventCallback | None=None, delivery_meta: dict[str, Any] | None=None, options: PartnerTurnOptions | None=None) -> str` — [deeptutor/services/partners/runtime.py:PartnerRunner.process_message].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.agents._shared.tool_composition`, `deeptutor.core.context`, `deeptutor.core.stream`, `deeptutor.events.event_bus`, `deeptutor.knowledge.kb_types`, `deeptutor.knowledge.manager`, `deeptutor.multi_user.context`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.model_access`, `deeptutor.multi_user.models`, `deeptutor.multi_user.partner_access`, `deeptutor.multi_user.paths`, `deeptutor.multi_user.skill_access`, `deeptutor.partners.bus.events`, `deeptutor.partners.bus.queue`, `deeptutor.partners.channels.manager`, `deeptutor.partners.channels.weixin`, `deeptutor.partners.channels.weixin_qr`, `deeptutor.partners.config.paths`, `deeptutor.partners.config.schema`, `deeptutor.partners.helpers`, `deeptutor.runtime.turn_engine`, `deeptutor.services.config`, `deeptutor.services.cron`, `deeptutor.services.file_io`, `deeptutor.services.llm.config`, `deeptutor.services.model_selection`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.path_service`, `deeptutor.services.session.artifact_attachments`, `deeptutor.services.session.model_history`, `deeptutor.services.session.provider_response_state`, `deeptutor.services.session.source_inventory`, `deeptutor.services.skill.runtime`, `deeptutor.services.skill.service`, `deeptutor.services.workspace`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.utils.document_extractor`.
- Observed consumers (static absolute imports): `deeptutor_cli/partner.py`, `deeptutor/api/main.py`, `deeptutor/multi_user/partner_access.py`, `deeptutor/multi_user/paths.py`, `deeptutor/services/courses_state.py`, `deeptutor/tools/partner_memory.py`, `deeptutor/tools/question_bank.py`, `deeptutor/agents/_shared/tool_composition.py`, `deeptutor/api/routers/_partners_channel_schema.py`, `deeptutor/api/routers/multi_user.py`, `deeptutor/api/routers/outputs.py`, `deeptutor/api/routers/partners.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/workspace.py`, `deeptutor/capabilities/partner_authoring/tools.py`, `deeptutor/capabilities/setup/access.py`, `deeptutor/partners/channels/telegram.py`, `deeptutor/services/cron/executor.py`, `deeptutor/services/partner_groups/manager.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/skill/service.py`, `deeptutor/services/subagent/partner.py`, `deeptutor/services/session/turns/request_preparer.py`.

## Invariants

- Public channel configuration masks secrets and partner identifiers are slug-normalized [deeptutor/services/partners/manager.py:mask_channel_secrets], [deeptutor/services/partners/manager.py:slugify_partner_id].
- Busy and stale-session admission have typed errors [deeptutor/services/partners/manager.py:PartnerTurnBusyError], [deeptutor/services/partners/manager.py:PartnerStaleSessionError].
- Companion execution carries owner/synthetic scope [deeptutor/services/partners/runtime.py:PartnerRunner].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `except ValueError` | `ChannelOnboardingError` — Provider returned a non-JSON response | [deeptutor/services/partners/channel_onboarding.py:_json_body] |
| `if not isinstance(body, dict)` | `ChannelOnboardingError` — Provider returned an unexpected response | [deeptutor/services/partners/channel_onboarding.py:_json_body] |
| `if not draft.name` | `ValueError` — A Partner draft needs a name. | [deeptutor/services/partners/drafts.py:PartnerDraftStore.create] |
| `if not draft.soul` | `ValueError` — A Partner draft needs a non-empty soul profile. | [deeptutor/services/partners/drafts.py:PartnerDraftStore.create] |
| `except OSError; if exc.errno in {errno.EACCES, errno.EAGAIN}` | `PartnerTurnBusyError` — This conversation is already replying. Please wait. | [deeptutor/services/partners/manager.py:_acquire_web_turn_lock] |
| `if not instance or not instance.running or (not instance.runner)` | `RuntimeError` | [deeptutor/services/partners/manager.py:PartnerManager.send_message] |
| `if not _KEY_RE.fullmatch(key)` | `ValueError` — Invalid Partner session key | [deeptutor/services/partners/web_continuity.py:validate_session_key] |
| `if not stem or stem != key.replace(':', '_')` | `ValueError` — Invalid Partner session key | [deeptutor/services/partners/web_continuity.py:validate_session_key] |
| `if existing is None` | `RuntimeError` — Partner not found | [deeptutor/services/partners/weixin_onboarding.py:_persist_token] |
| `if kind in NON_RETRIEVABLE_KB_TYPES` | `ValueError` | [deeptutor/services/partners/workspace.py:_copy_knowledge_base] |
| `if not src.is_dir()` | `FileNotFoundError` | [deeptutor/services/partners/workspace.py:_copy_knowledge_base] |
| `if owner is None` | `WorkspaceError` — The partner's workspace owner is unavailable. | [deeptutor/services/partners/workspace_binding.py:workspace_owner] |

## Side Effects

Writes configuration/workspace/session transcripts, starts/stops channel/runtime tasks, publishes activity/group events and sends channel output. QR onboarding performs network calls. Turn execution calls LLM/tools and installs scoped owner memory.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/partners`. This command was not run for this documentation task.
