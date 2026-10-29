# services/partner_groups

## Overview

Partner Groups persist shared discussions and coordinate participant turns through group membership/mention routing. The manager snapshots participant/routing state instead of treating a group as one unscoped assistant.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/partner_groups/__init__.py` | First-class Partner Group services. |
| `deeptutor/services/partner_groups/consultation.py` | The idle boundary between a live Group discussion and DeepTutor's answer. |
| `deeptutor/services/partner_groups/manager.py` | Application service coordinating Group storage, routing and Partner turns. |
| `deeptutor/services/partner_groups/memory.py` | Extensible shared-memory registry; the first implementation is a whiteboard. |
| `deeptutor/services/partner_groups/models.py` | Domain models for first-class groups of DeepTutor Partners. |
| `deeptutor/services/partner_groups/modes.py` | Discussion-mode protocol and built-in Partner Group implementations. |
| `deeptutor/services/partner_groups/store.py` | User-scoped atomic storage for Partner Groups and speaker-aware transcripts. |

## Interface

`PartnerGroupManager` owns group storage/routing/execution coordination. `LiveGroupTurn` tracks live work; `GroupMemberSnapshot` and `MentionResolution` capture routing inputs. `get_partner_group_manager` supplies the service.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `ConsultationWindow` — [deeptutor/services/partner_groups/consultation.py:ConsultationWindow].
- `LiveGroupTurn` — [deeptutor/services/partner_groups/manager.py:LiveGroupTurn]. A public Group turn that survives its initiating WebSocket.
- `GroupMemberSnapshot` — [deeptutor/services/partner_groups/manager.py:GroupMemberSnapshot]. One turn's immutable view of member configs and mention aliases.
- `MentionResolution` — [deeptutor/services/partner_groups/manager.py:MentionResolution].
- `PartnerGroupManager` — [deeptutor/services/partner_groups/manager.py:PartnerGroupManager].
- `PartnerGroupManager.__init__(self) -> None` — [deeptutor/services/partner_groups/manager.py:PartnerGroupManager.__init__].
- `get_partner_group_manager() -> PartnerGroupManager` — [deeptutor/services/partner_groups/manager.py:get_partner_group_manager]. Return the process scheduler; request context remains the security boundary.
- `GroupSharedMemory` (Protocol) — [deeptutor/services/partner_groups/memory.py:GroupSharedMemory].
- `SharedMemoryRegistry` — [deeptutor/services/partner_groups/memory.py:SharedMemoryRegistry].
- `SharedMemoryRegistry.__init__(self) -> None` — [deeptutor/services/partner_groups/memory.py:SharedMemoryRegistry.__init__].
- `SharedMemoryRegistry.create(self, name: str, group_dir: Path) -> GroupSharedMemory` — [deeptutor/services/partner_groups/memory.py:SharedMemoryRegistry.create].
- `WhiteboardMemory` — [deeptutor/services/partner_groups/memory.py:WhiteboardMemory]. Append-only register of explicitly curated public transcript messages.
- `utc_now() -> str` — [deeptutor/services/partner_groups/models.py:utc_now].
- `PartnerGroupConfig` — [deeptutor/services/partner_groups/models.py:PartnerGroupConfig].
- `GroupMessage` — [deeptutor/services/partner_groups/models.py:GroupMessage].
- `GroupTurnResult` — [deeptutor/services/partner_groups/models.py:GroupTurnResult].
- `GroupSessionSummary` — [deeptutor/services/partner_groups/models.py:GroupSessionSummary].
- `PartnerInvocation` — [deeptutor/services/partner_groups/models.py:PartnerInvocation]. Durable approval state for one proposed Partner-to-Partner question.
- `GroupResponder` (Protocol) — [deeptutor/services/partner_groups/modes.py:GroupResponder].
- `DiscussionContext` — [deeptutor/services/partner_groups/modes.py:DiscussionContext].
- `DiscussionMode` (Protocol) — [deeptutor/services/partner_groups/modes.py:DiscussionMode].
- `async DiscussionMode.run(self, context: DiscussionContext) -> list[GroupMessage]` — [deeptutor/services/partner_groups/modes.py:DiscussionMode.run].
- `DiscussionModeRegistry` — [deeptutor/services/partner_groups/modes.py:DiscussionModeRegistry].
- `DiscussionModeRegistry.__init__(self) -> None` — [deeptutor/services/partner_groups/modes.py:DiscussionModeRegistry.__init__].
- `DiscussionModeRegistry.get(self, name: str) -> DiscussionMode` — [deeptutor/services/partner_groups/modes.py:DiscussionModeRegistry.get].
- `PanelParallelMode` — [deeptutor/services/partner_groups/modes.py:PanelParallelMode]. All selected Partners reason independently over the same public snapshot.
- `async PanelParallelMode.run(self, context: DiscussionContext) -> list[GroupMessage]` — [deeptutor/services/partner_groups/modes.py:PanelParallelMode.run].
- `SequentialMode` — [deeptutor/services/partner_groups/modes.py:SequentialMode]. Partners build on completed contributions in the configured member order.
- `async SequentialMode.run(self, context: DiscussionContext) -> list[GroupMessage]` — [deeptutor/services/partner_groups/modes.py:SequentialMode.run].
- `DebateMode` — [deeptutor/services/partner_groups/modes.py:DebateMode]. Two parallel rounds: independent openings followed by an informed clash.
- `async DebateMode.run(self, context: DiscussionContext) -> list[GroupMessage]` — [deeptutor/services/partner_groups/modes.py:DebateMode.run].
- `render_recent_lines(lines: list[str], *, max_chars: int, separator: str) -> str` — [deeptutor/services/partner_groups/store.py:render_recent_lines]. Keep the newest line and fill backwards without crossing a hard cap.
- `PartnerGroupStore` — [deeptutor/services/partner_groups/store.py:PartnerGroupStore].
- `PartnerGroupStore.list(self) -> list[PartnerGroupConfig]` — [deeptutor/services/partner_groups/store.py:PartnerGroupStore.list].
- `PartnerGroupStore.get(self, group_id: str) -> PartnerGroupConfig | None` — [deeptutor/services/partner_groups/store.py:PartnerGroupStore.get].
- `PartnerGroupStore.save(self, group: PartnerGroupConfig) -> None` — [deeptutor/services/partner_groups/store.py:PartnerGroupStore.save].
- `PartnerGroupStore.delete(self, group_id: str) -> bool` — [deeptutor/services/partner_groups/store.py:PartnerGroupStore.delete].
- `GroupTranscriptStore` — [deeptutor/services/partner_groups/store.py:GroupTranscriptStore].
- `GroupTranscriptStore.__init__(self, group_dir: Path) -> None` — [deeptutor/services/partner_groups/store.py:GroupTranscriptStore.__init__].
- `PartnerInvocationStore` — [deeptutor/services/partner_groups/store.py:PartnerInvocationStore]. Atomic per-proposal state under a user-scoped Group directory.
- `PartnerInvocationStore.__init__(self, group_dir: Path) -> None` — [deeptutor/services/partner_groups/store.py:PartnerInvocationStore.__init__].
- `PartnerInvocationStore.save(self, invocation: PartnerInvocation) -> None` — [deeptutor/services/partner_groups/store.py:PartnerInvocationStore.save].
- `PartnerInvocationStore.get(self, invocation_id: str) -> PartnerInvocation | None` — [deeptutor/services/partner_groups/store.py:PartnerInvocationStore.get].
- `PartnerInvocationStore.list(self, session_key: str | None=None, *, limit: int=200) -> list[PartnerInvocation]` — [deeptutor/services/partner_groups/store.py:PartnerInvocationStore.list].


### Data shapes

- [deeptutor/services/partner_groups/consultation.py:ConsultationWindow]: `last_activity: float = field(default_factory=time.monotonic)`; `idle_since: float | None = None`; `revision: object = None`; `drafts: dict[str, tuple[bool, float]] = field(default_factory=dict)`.
- [deeptutor/services/partner_groups/manager.py:LiveGroupTurn]: `content: str = ''`; `mentions: tuple[str, ...] | None = None`; `operation: str = 'message'`; `invocation_id: str = ''`; `turn_id: str = ''`; `partner_id: str = ''`; `frames: list[dict[str, Any]] = field(default_factory=list)`; `subscribers: set[asyncio.Queue] = field(default_factory=set, repr=False)`; `done: bool = False`; `task: asyncio.Task | None = field(default=None, repr=False)`; `started_at: float = field(default_factory=time.monotonic)`.
- [deeptutor/services/partner_groups/manager.py:GroupMemberSnapshot]: `members: tuple[dict[str, str], ...]`; `configs: dict[str, Any]`; `aliases: dict[str, str]`.
- [deeptutor/services/partner_groups/manager.py:MentionResolution]: `targets: tuple[str, ...]`; `unknown_mentions: tuple[str, ...]`.
- [deeptutor/services/partner_groups/memory.py:WhiteboardMemory]: `group_dir: Path`.
- [deeptutor/services/partner_groups/models.py:PartnerGroupConfig]: `group_id: str`; `owner_id: str`; `name: str`; `description: str = ''`; `member_ids: list[str] = field(default_factory=list)`; `discussion_mode: str = 'panel_parallel'`; `shared_memory: str = 'whiteboard'`; `emoji: str = '👥'`; `color: str = '#6366f1'`; `created_at: str = ''`; `updated_at: str = ''`; `version: int = 1`.
- [deeptutor/services/partner_groups/models.py:GroupMessage]: `event_id: str`; `turn_id: str`; `session_key: str`; `role: str`; `content: str`; `author_id: str`; `author_name: str`; `created_at: str`; `mentions: list[str] = field(default_factory=list)`; `error: bool = False`; `kind: str = 'message'`; `events: list[dict[str, Any]] = field(default_factory=list)`; `invocation_id: str = ''`; `invocation: dict[str, Any] | None = None`.
- [deeptutor/services/partner_groups/models.py:GroupTurnResult]: `turn_id: str`; `targets: list[str]`; `user_message: GroupMessage`; `replies: list[GroupMessage]`; `unknown_mentions: list[str] = field(default_factory=list)`.
- [deeptutor/services/partner_groups/models.py:GroupSessionSummary]: `session_key: str`; `title: str`; `message_count: int`; `updated_at: str`; `created_at: str`.
- [deeptutor/services/partner_groups/models.py:PartnerInvocation]: `invocation_id: str`; `group_id: str`; `session_key: str`; `parent_turn_id: str`; `requester_partner_id: str`; `requester_partner_name: str`; `target_partner_id: str`; `target_partner_name: str`; `question: str`; `status: str = 'pending'`; `created_at: str = ''`; `updated_at: str = ''`; `question_event_id: str = ''`; `reply_event_id: str = ''`; `error: str = ''`.
- [deeptutor/services/partner_groups/modes.py:DiscussionContext]: `group: PartnerGroupConfig`; `targets: list[str]`; `respond: GroupResponder`; `emit: GroupEmitter`.

### Additional caller-facing methods

- `PartnerGroupManager.start_live_turn(self, group_id: str, *, content: str, session_key: str, mentions: list[str] | None=None) -> LiveGroupTurn` — [deeptutor/services/partner_groups/manager.py:PartnerGroupManager.start_live_turn].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.stream`, `deeptutor.multi_user.context`, `deeptutor.multi_user.partner_access`, `deeptutor.multi_user.paths`, `deeptutor.services.partners`.
- Observed consumers (static absolute imports): `deeptutor/api/routers/partner_groups.py`, `deeptutor/capabilities/subagent/binding.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/subagent/partner_group.py`.

## Invariants

- Live participant snapshots are separate from durable membership/discussion state [deeptutor/services/partner_groups/manager.py:GroupMemberSnapshot].
- Participant execution delegates to Partner services and retains companion/owner identity [deeptutor/services/partner_groups/manager.py:PartnerGroupManager].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not group.name` | `ValueError` — A Partner Group needs a name. | [deeptutor/services/partner_groups/manager.py:PartnerGroupManager.create_group] |
| `if 'name' in changes; if not name` | `ValueError` — A Partner Group needs a name. | [deeptutor/services/partner_groups/manager.py:PartnerGroupManager.update_group] |
| `if memory_type.name in self._types` | `ValueError` | [deeptutor/services/partner_groups/memory.py:SharedMemoryRegistry.register] |
| `if name not in self._types` | `ValueError` | [deeptutor/services/partner_groups/memory.py:SharedMemoryRegistry.validate] |
| `if mode.name in self._modes` | `ValueError` | [deeptutor/services/partner_groups/modes.py:DiscussionModeRegistry.register] |
| `if mode is None` | `ValueError` | [deeptutor/services/partner_groups/modes.py:DiscussionModeRegistry.get] |
| `if group.owner_id != get_current_user().id` | `PermissionError` — Partner Group belongs to another user. | [deeptutor/services/partner_groups/store.py:PartnerGroupStore.save] |
| `if not _SAFE_ID.fullmatch(normalized)` | `ValueError` — Invalid Partner Group id. | [deeptutor/services/partner_groups/store.py:PartnerGroupStore.group_dir] |

## Side Effects

Writes group discussions/membership, launches/cancels participant turns and publishes group events. Partner execution can call LLMs/tools/channels; in-memory live-turn objects do not survive restart.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/partner_groups`. This command was not run for this documentation task.
