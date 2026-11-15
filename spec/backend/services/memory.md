# services/memory

## Overview
`deeptutor/services/memory` is the three-layer, per-user long-term memory subsystem
([deeptutor/services/memory/__init__.py] docstring). It replaced the v1 two-file `MemoryService`; every caller goes
through [deeptutor/services/memory/store.py:get_memory_store] and the [deeptutor/services/memory/store.py:MemoryStore] facade.

The canonical memory root is `PathService.workspace_root / "memory"` (default `data/memory`, scoped roots can differ), not the legacy `data/user/workspace/memory`. `PathService.ensure_memory_dir` migrates the old Markdown once; path lookup itself stays non-mutating [deeptutor/services/path_service.py:PathService.get_memory_dir], [deeptutor/services/path_service.py:PathService.ensure_memory_dir].

Layers (all file-based, rooted at `PathService.get_memory_dir()`, resolved lazily per call via
[deeptutor/services/memory/paths.py:memory_root] so multi-user context is honoured):

| Layer | Content | Location | Writer |
|---|---|---|---|
| L1 trace | append-only events, one JSONL per surface per UTC day | `trace/<surface>/<YYYY-MM-DD>.jsonl` | [deeptutor/services/memory/trace.py:append] |
| L1 snapshot | current workspace entities per surface + diff log | `snapshot/<surface>/state.json`, `changes.jsonl` | [deeptutor/services/memory/snapshot/__init__.py:refresh_snapshot] |
| L2 | per-surface markdown summaries (7 surfaces) | `L2/<surface>.md` (+ `.meta.json`) | consolidator `update`/`audit`/`dedup`/`merge` |
| L3 | cross-surface synthesis, 4 slots | `L3/<recent\|profile\|scope\|preferences>.md` (+ `.meta.json`) | consolidator; `preferences` only via `write_preference` |

Documents are markdown with footnote citations (see [deeptutor/services/memory/document.py] module docstring): `- text [^1], [^2] <!--m_ULID-->`
plus a `---` footnote block mapping labels to refs (`chat:<ULID>` trace ids, snapshot refs `surface:entity_id`, or bare
surface names for L3). Legacy `[^m_xxx]` entry-keyed footnotes still parse and migrate on next serialize.

Data flow: surfaces emit `TraceEvent`s (L1) and the workspace is read by *snapshot adapters* ->
`consolidator.run_update` chunks new entities (L2) / new L2 entries (L3), asks the LLM to extract facts with refs,
validates refs against the chunk's allowed pool, appends via `ops.AddOp` -> optional `run_dedup` -> optional `run_merge`.
`audit` re-checks existing lines against raw evidence. `RunManager` wraps consolidator runs for the API (SSE-style
replay buffer + undo). Reading back "what happened lately" is [deeptutor/services/memory/recall.py] (stamps-only, no content).

Neighbours: `services.llm` (LLM streaming), `services.model_selection.runtime` (scoped LLM selection per run),
`services.path_service` / `multi_user.paths` (roots), `services.workspace` (custom-workspace chat DBs),
`services.file_io.atomic_write_text` (atomic writes). Partner runtime installs the owner's memory via
`memory_path_service_override` ([deeptutor/services/memory/paths.py]).

## Key files

| File | Role |
|---|---|
| [deeptutor/services/memory/store.py] | `MemoryStore` facade, `DocOverview`, v1 + `tutorbot`->`partner` migrations, singleton |
| [deeptutor/services/memory/paths.py] | `Surface`/`L3Slot` literals, path helpers, `memory_path_service_override` ContextVar |
| [deeptutor/services/memory/document.py] | Pure parse/serialize of footnoted markdown (`Document`, `Entry`) |
| [deeptutor/services/memory/ops.py] | Pure atomic batch applier (`AddOp`/`EditOp`/`DeleteOp`, `apply`) |
| [deeptutor/services/memory/ids.py] | ULID-style ids + ref validators |
| [deeptutor/services/memory/trace.py] | L1 JSONL append/iter (`TraceEvent`) |
| [deeptutor/services/memory/settings.py] | `memory:` settings subtree (`MemorySettings`), clamping |
| [deeptutor/services/memory/recall.py] | `recent`, `recent_queries`, `RecallHit` |
| [deeptutor/services/memory/snapshot/adapters.py] | Per-surface workspace -> `Entity`/`EntityStamp` readers |
| [deeptutor/services/memory/snapshot/store.py], [deeptutor/services/memory/snapshot/diff.py], [deeptutor/services/memory/snapshot/entity.py] | state/changes persistence, fingerprint diff, dataclasses |
| [deeptutor/services/memory/consolidator/modes/update.py] | chunked fact extraction L2/L3 |
| [deeptutor/services/memory/consolidator/modes/audit.py] | line edits vs raw evidence |
| [deeptutor/services/memory/consolidator/modes/dedup.py] | iterative dedup |
| [deeptutor/services/memory/consolidator/modes/merge.py] | no-LLM footnote consolidation + L3 legacy ref migration |
| [deeptutor/services/memory/consolidator/runs.py] | `RunManager`, undo stack |
| [deeptutor/services/memory/consolidator/line_doc.py], [deeptutor/services/memory/consolidator/chunker.py], [deeptutor/services/memory/consolidator/references.py], [deeptutor/services/memory/consolidator/guards.py], [deeptutor/services/memory/consolidator/parse.py], [deeptutor/services/memory/consolidator/meta.py] | support pieces |
| [consolidator/prompts/{en,zh}/*.yaml] | `update_l2/l3`, `audit_l2/l3`, `dedup`, `_meta` |

### Complete source ownership

- `deeptutor/services/memory/__init__.py`.
- `deeptutor/services/memory/document.py`.
- `deeptutor/services/memory/ids.py`.
- `deeptutor/services/memory/ops.py`.
- `deeptutor/services/memory/paths.py`.
- `deeptutor/services/memory/recall.py`.
- `deeptutor/services/memory/settings.py`.
- `deeptutor/services/memory/store.py`.
- `deeptutor/services/memory/trace.py`.
- `deeptutor/services/memory/consolidator/__init__.py`.
- `deeptutor/services/memory/consolidator/chunker.py`.
- `deeptutor/services/memory/consolidator/guards.py`.
- `deeptutor/services/memory/consolidator/line_doc.py`.
- `deeptutor/services/memory/consolidator/meta.py`.
- `deeptutor/services/memory/consolidator/parse.py`.
- `deeptutor/services/memory/consolidator/references.py`.
- `deeptutor/services/memory/consolidator/runs.py`.
- `deeptutor/services/memory/snapshot/__init__.py`.
- `deeptutor/services/memory/snapshot/adapters.py`.
- `deeptutor/services/memory/snapshot/diff.py`.
- `deeptutor/services/memory/snapshot/entity.py`.
- `deeptutor/services/memory/snapshot/store.py`.
- `deeptutor/services/memory/consolidator/modes/__init__.py`.
- `deeptutor/services/memory/consolidator/modes/_runtime.py`.
- `deeptutor/services/memory/consolidator/modes/_shims.py`.
- `deeptutor/services/memory/consolidator/modes/audit.py`.
- `deeptutor/services/memory/consolidator/modes/dedup.py`.
- `deeptutor/services/memory/consolidator/modes/merge.py`.
- `deeptutor/services/memory/consolidator/modes/update.py`.

### Shipped supporting assets

- `deeptutor/services/memory/prompts/en.yaml`.
- `deeptutor/services/memory/prompts/zh.yaml`.
- `deeptutor/services/memory/consolidator/prompts/en/_meta.yaml`.
- `deeptutor/services/memory/consolidator/prompts/en/audit_l2.yaml`.
- `deeptutor/services/memory/consolidator/prompts/en/audit_l3.yaml`.
- `deeptutor/services/memory/consolidator/prompts/en/dedup.yaml`.
- `deeptutor/services/memory/consolidator/prompts/en/update_l2.yaml`.
- `deeptutor/services/memory/consolidator/prompts/en/update_l3.yaml`.
- `deeptutor/services/memory/consolidator/prompts/zh/_meta.yaml`.
- `deeptutor/services/memory/consolidator/prompts/zh/audit_l2.yaml`.
- `deeptutor/services/memory/consolidator/prompts/zh/audit_l3.yaml`.
- `deeptutor/services/memory/consolidator/prompts/zh/dedup.yaml`.
- `deeptutor/services/memory/consolidator/prompts/zh/update_l2.yaml`.
- `deeptutor/services/memory/consolidator/prompts/zh/update_l3.yaml`.

## Interface
Package exports ([deeptutor/services/memory/__init__.py:__all__]): `DocOverview`, `L3_SLOTS`, `L3Slot`, `MemoryStore`, `SURFACES`,
`Surface`, `TraceEvent`, `get_memory_store`, `is_entry_id`, `is_trace_id`, `memory_path_service_override`,
`migrate_partner_surface_if_needed`, `migrate_v1_if_needed`, `new_entry_id`, `new_trace_id`.

**Paths / types** ([deeptutor/services/memory/paths.py])
- `Surface = Literal["chat","notebook","quiz","kb","book","partner","cowriter"]`; `L3Slot = Literal["recent","profile","scope","preferences"]`.
- `memory_root`, `trace_dir`, `trace_file`, `l2_dir`, `l2_file`, `l3_dir`, `l3_file`, `backup_root`, `ensure_dirs`.
- `memory_path_service_override(service)` context manager ([deeptutor/services/memory/paths.py:memory_path_service_override]).

**MemoryStore** ([deeptutor/services/memory/store.py:MemoryStore])
- `emit(event)` -> `trace.append`.
- `read_doc(layer,key)`, `read_raw(layer,key)`, `read_l3_concat()` (returns `_NO_MEMORY` text when all L3 empty).
- `overwrite_doc(layer,key,md)` (workbench editor save), `delete_entry(layer,key,entry_id)`.
- `update_l2(surface,...)`, `update_l3(slot,...)` -> `consolidator.consolidate_l2/l3` under per-path lock; `update_l3("preferences")` raises `ValueError`.
- `apply_ops_payload(layer,key,ops_payload)` -> `ApplyReport` (preview -> apply flow).
- `write_preference(op="add"|"edit", text, target_id, reason, trace_id)` -> writes `L3/preferences.md`, section `"Preferences"`; duplicate `add` is a no-op returning the existing id with `detail="duplicate"` (see [deeptutor/services/memory/store.py:_find_duplicate_preference]).
- `overview()` -> `list[DocOverview]` (`layer,key,exists,updated_at,entry_count,backlog`).
- `migrate_v1_if_needed()` -> backup dir path or `None`; `migrate_partner_surface_if_needed()` -> bool.

**Document / ops** ([deeptutor/services/memory/document.py:parse], [deeptutor/services/memory/document.py:serialize], [deeptutor/services/memory/document.py:Document], [deeptutor/services/memory/document.py:Entry]; [deeptutor/services/memory/ops.py:apply], [deeptutor/services/memory/ops.py:ApplyReport], [deeptutor/services/memory/ops.py:OpResult], [deeptutor/services/memory/ops.py:OpValidationError]).

**Ids** ([deeptutor/services/memory/ids.py]): `new_ulid`, `new_entry_id` (`m_<ULID>`), `new_trace_id(surface)` (`<surface>:<ULID>`), `is_entry_id`, `is_trace_id`, `is_snapshot_ref`, `is_shortname_ref`, `is_valid_ref`.

**Trace** ([deeptutor/services/memory/trace.py]): `TraceEvent` (+ `.new`), `append` (never raises), `iter_since`, `iter_by_ids`, `count_since`, `latest_ts`.

**Settings** ([deeptutor/services/memory/settings.py]): `load_memory_settings`, `save_memory_settings`, `memory_settings_dict`; dataclasses `UpdateSettings`, `AuditSettings`, `DedupSettings`, `MergeSettings`, `ChunkingSettings`, `ReferenceSettings`, `MemorySettings`. Stored in the `memory:` subtree of the main config via `ConfigManager`.

**Recall** ([deeptutor/services/memory/recall.py]): `recent(days=7,limit=20,surfaces=None)`, `recent_queries(days,limit)` (trace kind `"query"` on `kb`), `days_ago`, `RecallHit` (`surface,label,ts,days_ago`, `to_dict`).

**Snapshot** ([deeptutor/services/memory/snapshot/__init__.py]): `read_snapshot`, `read_stamps`, `pending_changes` (read-only diff), `refresh_snapshot` (writes state + changes), `read_changes(limit<=1000, offset)`, `current_state`, `clear_changes`. Adapters: [deeptutor/services/memory/snapshot/adapters.py:read_entities], `read_stamps`, `SUPPORTED_SURFACES`; per-surface `read_{notebook,cowriter,book,partner,kb,chat,quiz}_entities`; only `chat` has a probe (`probe_chat_entities`). Chat/quiz read the chat-history SQLite DB read-only (`mode=ro`) across the default workspace plus each registered binding (qualifier `ws:<workspace_id>:`, [deeptutor/services/memory/snapshot/adapters.py:_iter_chat_dbs]).

**Consolidator** ([deeptutor/services/memory/consolidator/__init__.py:__all__]): `consolidate_l2`, `consolidate_l3`, `run_update`, `run_audit`, `run_dedup`, `run_merge`, `ConsolidateResult`, `OnEvent`, `_parse_ops_response`, `_filter_banned`, `_has_banned`.
- `run_update(layer,key,*,language,user_label,budget,llm_selection,on_event)` -> `UpdateResult` ([deeptutor/services/memory/consolidator/modes/update.py:run_update]); `run_audit` -> `AuditResult`; `run_dedup(...,iterations)` -> `DedupResult`; `run_merge` -> `MergeResult`.
- `RunManager.start/cancel/undo_last/wait_for_events/get/active_for/list_for`, `get_run_manager`, `current_run`, `push_undo_checkpoint`, `RunBusyError`, `RunEvent`, `UndoCheckpoint`, `Run` ([deeptutor/services/memory/consolidator/runs.py]).
- Line editing: `render_view`, `apply_edits`, `parse_edits_payload`, `ReplaceLineOp`, `DeleteLinesOp`, `InsertAfterOp` ([deeptutor/services/memory/consolidator/line_doc.py]).
- `chunk_with_boundary` -> `ChunkSpan` ([deeptutor/services/memory/consolidator/chunker.py]); `parse_action`/`ParsedAction` ([deeptutor/services/memory/consolidator/parse.py]).
- Ref pool: `refs_in_chunk_l2/l3`, `refs_in_span_l2/l3`, `validate_fact_refs`, `render_traces_for_concat`, `annotate_l2/l3_line_with_evidence`, `ExtractedFact` ([deeptutor/services/memory/consolidator/references.py]).
- Guards: `BANNED_PHRASES`, `ToolBudgets` ([deeptutor/services/memory/consolidator/guards.py]).
- Meta: `L2Meta`/`L3Meta`, `load_l2_meta`, `save_l2_meta`, `load_l3_meta`, `save_l3_meta` ([deeptutor/services/memory/consolidator/meta.py]).

## Invariants
- Surfaces are a closed set; adding one requires updating `Surface`, `_SHORTNAME_REFS` in [deeptutor/services/memory/ids.py] (comment says to mirror `paths.SURFACES`), and `adapters._READERS`.
- Ops batches are atomic: [deeptutor/services/memory/ops.py:apply] validates the whole batch first; any invalid op or edit/delete conflict on one id rejects everything and leaves `doc` untouched. Text <= 240 chars, section <= 80, refs non-empty and valid, delete reasons limited to `contradicted|superseded|stale|low-signal`.
- `serialize(parse(x))` is idempotent for docs produced by `serialize`; empty sections are omitted; footnote labels are integers in first-appearance order and shared across entries.
- Entry ids (`m_<ULID>`) survive round-trips through the trailing `<!--m_...-->` anchor.
- Trace capture must never break the producer: [deeptutor/services/memory/trace.py:append] swallows and logs all exceptions; writes serialised per surface with an `asyncio.Lock`.
- Per-path write locks in `MemoryStore._lock_for`; consolidator updates for a path run under that lock. Doc writes use `atomic_write_text`.
- `L3/preferences.md` is never auto-consolidated (`update_l3` raises; `_run_update_l3` raises).
- Update is id-diff based (meta `seen_entity_refs` / `seen_l2_entry_ids`), not mtime based; a no-new-input run still refreshes meta and runs merge.
- Facts must cite refs from the current chunk's allowed pool when `reference.enforce_required`; invalid refs dropped when `drop_invalid_refs` ([deeptutor/services/memory/consolidator/references.py:validate_fact_refs]).
- L3 text objectivity: ops containing `BANNED_PHRASES` outside quoted spans are dropped ([deeptutor/services/memory/consolidator/guards.py:_has_banned]).
- At most one active consolidator run per `(layer,key)`; a second start raises `RunBusyError`. Runs are in-memory (lost on restart), capped at `_MAX_EVENTS_PER_RUN=2000`, `_MAX_HISTORY=200`; `undo_last` is refused while a run is active.
- Snapshot adapters are read-only and fail soft: `read_entities` returns `[]` on error, and a failing probe falls back to the full reader. This fallback reduces one failure mode but does not guarantee that read failure is distinguishable from an empty surface: a failing full reader still yields no entities, which snapshot diff/refresh can interpret and persist as deletions. [deeptutor/services/memory/snapshot/adapters.py:read_entities], [deeptutor/services/memory/snapshot/adapters.py:read_stamps], [deeptutor/services/memory/snapshot/__init__.py:refresh_snapshot]. `recall.recent` drops items without a usable timestamp and thus excludes KBs.
- Partner snapshots resolve the current identity first, then return no entities in the institutional fail-closed profile, whose legacy deployment-wide Partner store is unavailable. They never probe the forbidden admin workspace for an authenticated Person. Missing identity still raises in the reader and retains the existing dispatcher warning and fallback counter; personal deployments keep administrator and assigned per-user Partner session behavior.
- Settings values are clamped (budget 1..200, dedup iterations 1..20, overlap 0..0.5, chunk chars 200..64000); malformed YAML falls back to defaults.
- `paths.memory_root` honours the `_memory_path_service` override ContextVar first, then the active user's `PathService`.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if isinstance(op, AddOp); if not op.text or len(op.text) > _MAX_TEXT_LEN` | `OpValidationError` | [deeptutor/services/memory/ops.py:_validate] |
| `if isinstance(op, AddOp); if not op.section or len(op.section) > _MAX_SECTION_LEN` | `OpValidationError` | [deeptutor/services/memory/ops.py:_validate] |
| `if not is_dataclass(cls)` | `TypeError` | [deeptutor/services/memory/settings.py:_from_dict] |
| `if slot == 'preferences'` | `ValueError` — preferences.md is not auto-consolidated | [deeptutor/services/memory/store.py:MemoryStore.update_l3] |
| `if layer == 'L2'; if key not in paths.SURFACES` | `ValueError` | [deeptutor/services/memory/store.py:MemoryStore._path] |
| `if line is None` | `_Reject` | [deeptutor/services/memory/consolidator/line_doc.py:_apply_replace] |
| `if line.kind != 'bullet' or not line.entry_id` | `_Reject` | [deeptutor/services/memory/consolidator/line_doc.py:_apply_replace] |
| `if self.active_for(layer, key) is not None` | `RunBusyError` | [deeptutor/services/memory/consolidator/runs.py:RunManager.start] |
| `if run is None` | `KeyError` | [deeptutor/services/memory/consolidator/runs.py:RunManager.undo_last] |
| `if not isinstance(data, dict) or 'system' not in data or 'user' not in data` | `RuntimeError` | [deeptutor/services/memory/consolidator/modes/_runtime.py:load_prompt] |
| `if slot == 'preferences'` | `ValueError` — preferences.md is not auto-consolidated | [deeptutor/services/memory/consolidator/modes/_shims.py:consolidate_l3] |
| `if slot == 'preferences'` | `ValueError` — preferences.md is not audited automatically | [deeptutor/services/memory/consolidator/modes/audit.py:_run_audit_l3] |
| `if slot == 'preferences'` | `ValueError` — preferences.md is not auto-consolidated | [deeptutor/services/memory/consolidator/modes/update.py:_run_update_l3] |

## Side Effects
- Disk (under memory root): `trace/<surface>/*.jsonl` (append), `snapshot/<surface>/state.json` (tmp + `os.replace`) and `changes.jsonl` (append), `L2/<surface>.md`, `L2/<surface>.meta.json`, `L3/<slot>.md`, `L3/<slot>.meta.json`, `backup/<UTC ts>/` (v1 migration moves loose files; v1 markers `PROFILE.md`, `SOUL.md`, `SUMMARY.md`). Directory creation via `ensure_private_directory`.
- `migrate_partner_surface_if_needed` rewrites/renames `tutorbot`-named L2 md/meta, snapshot and trace dirs and L3 meta keys.
- Reads: chat-history SQLite DBs (read-only URI), notebook index/files, co-writer docs dir, book dir, `kb_config.json`, Partner sessions from the admin root: admins use `<partner>/sessions/*.jsonl`, regular users use `<partner>/users/<uid>/sessions/*.jsonl` only for currently assigned Partners [deeptutor/services/memory/snapshot/adapters.py:read_partner_entities].
- Network: LLM calls via `services.llm` (`llm_stream`, fallback `llm_complete`) in [deeptutor/services/memory/consolidator/modes/_runtime.py:call_llm]; default `temperature=0.2`, `max_tokens=1500`.
- Process state: module-level singleton `MemoryStore`, singleton `RunManager`, prompt YAML caches, per-surface trace locks.
- Config: `load_memory_settings`/`save_memory_settings` delegate to the legacy process-singleton `ConfigManager`. Its actual constructor uses `get_runtime_settings_dir(project_root) / "main.yaml"`, with default project_root resolved from its source location, and writes YAML with tempfile + fsync + os.replace [deeptutor/utils/config_manager.py:ConfigManager.__init__], [deeptutor/utils/config_manager.py:ConfigManager.save_config]. This path does not follow the active memory root or memory_path_service_override; per-user memory content scoping does not imply per-user settings scoping.
- Scoped LLM selection: `activate_llm_selection` / `reset_llm_selection` wrap each run.


### Data shapes

- [deeptutor/services/memory/document.py:Entry]: `id: str`; `section: str`; `text: str`; `refs: list[str] = field(default_factory=list)`.
- [deeptutor/services/memory/document.py:Document]: `title: str = ''`; `sections: list[tuple[str, list[Entry]]] = field(default_factory=list)`.
- [deeptutor/services/memory/ops.py:AddOp]: `section: str`; `text: str`; `refs: list[str]`; `op: Literal['add'] = 'add'`.
- [deeptutor/services/memory/ops.py:EditOp]: `target_id: str`; `new_text: str`; `new_refs: list[str]`; `op: Literal['edit'] = 'edit'`.
- [deeptutor/services/memory/ops.py:DeleteOp]: `target_id: str`; `reason: str`; `op: Literal['delete'] = 'delete'`.
- [deeptutor/services/memory/ops.py:OpResult]: `op: Op`; `status: Literal['applied']`; `entry_id: str | None = None`; `detail: str = ''`.
- [deeptutor/services/memory/ops.py:ApplyReport]: `accepted: bool`; `results: list[OpResult] = field(default_factory=list)`; `reason: str = ''`.
- [deeptutor/services/memory/recall.py:RecallHit]: `surface: str`; `label: str`; `ts: str`; `days_ago: int | None`.
- [deeptutor/services/memory/settings.py:UpdateSettings]: `l2_budget: int = 20`; `l3_budget: int = 10`.
- [deeptutor/services/memory/settings.py:AuditSettings]: `l2_budget: int = 20`; `l3_budget: int = 10`.
- [deeptutor/services/memory/settings.py:DedupSettings]: `iterations: int = 3`; `auto_after_update: bool = True`.
- [deeptutor/services/memory/settings.py:MergeSettings]: `auto_after_update: bool = True`; `auto_after_audit: bool = True`; `auto_after_dedup: bool = True`.
- [deeptutor/services/memory/settings.py:ChunkingSettings]: `overlap_ratio: float = 0.1`; `boundary: Literal['paragraph', 'sentence'] = 'paragraph'`; `min_chunk_chars: int = 1000`; `max_chunk_chars: int = 64000`.
- [deeptutor/services/memory/settings.py:ReferenceSettings]: `enforce_required: bool = True`; `drop_invalid_refs: bool = True`.
- [deeptutor/services/memory/settings.py:MemorySettings]: `update: UpdateSettings = field(default_factory=UpdateSettings)`; `audit: AuditSettings = field(default_factory=AuditSettings)`; `dedup: DedupSettings = field(default_factory=DedupSettings)`; `merge: MergeSettings = field(default_factory=MergeSettings)`; `chunking: ChunkingSettings = field(default_factory=ChunkingSettings)`; `reference: ReferenceSettings = field(default_factory=ReferenceSettings)`.
- [deeptutor/services/memory/store.py:DocOverview]: `layer: Layer`; `key: str`; `exists: bool`; `updated_at: str | None`; `entry_count: int`; `backlog: int`.
- [deeptutor/services/memory/trace.py:TraceEvent]: `id: str`; `ts: str`; `surface: Surface`; `kind: str`; `payload: dict[str, Any]`; `session_id: str | None = None`; `turn_id: str | None = None`.
- [deeptutor/services/memory/consolidator/chunker.py:ChunkSpan]: `index: int`; `start: int`; `end: int`; `text: str`.
- [deeptutor/services/memory/consolidator/guards.py:ToolBudgets]: `read_entity: int = 30`; `search: int = 20`; `list_pending: int = 50`; `list_sections: int = 50`; `recent_changes: int = 3`; `add_entry: int = 12`; `edit_entry: int = 12`; `delete_entry: int = 12`; `note: int = 8`.
- [deeptutor/services/memory/consolidator/line_doc.py:Line]: `number: int`; `kind: LineKind`; `text: str`; `entry_id: str | None = None`; `section: str | None = None`.
- [deeptutor/services/memory/consolidator/line_doc.py:LineView]: `lines: list[Line]`; `entry_by_id: dict[str, Entry]`; `entries_in_order: list[Entry]`.
- [deeptutor/services/memory/consolidator/line_doc.py:ReplaceLineOp]: `line: int`; `new_text: str`; `refs: list[str]`; `reason: str = ''`; `op: Literal['replace'] = 'replace'`.
- [deeptutor/services/memory/consolidator/line_doc.py:DeleteLinesOp]: `line_start: int`; `line_end: int`; `reason: str = ''`; `op: Literal['delete'] = 'delete'`.
- [deeptutor/services/memory/consolidator/line_doc.py:InsertAfterOp]: `after_line: int`; `text: str`; `refs: list[str]`; `section: str | None = None`; `reason: str = ''`; `op: Literal['insert'] = 'insert'`.
- [deeptutor/services/memory/consolidator/line_doc.py:EditResult]: `op: Edit`; `status: Literal['applied', 'rejected']`; `detail: str = ''`.
- [deeptutor/services/memory/consolidator/line_doc.py:EditReport]: `applied: list[EditResult] = field(default_factory=list)`; `rejected: list[EditResult] = field(default_factory=list)`.
- [deeptutor/services/memory/consolidator/meta.py:L2Meta]: `last_update_at: str | None = None`; `seen_entity_refs: set[str] = field(default_factory=set)`.
- [deeptutor/services/memory/consolidator/meta.py:L3Meta]: `last_update_at: str | None = None`; `seen_l2_entry_ids: dict[str, set[str]] = field(default_factory=dict)`.
- [deeptutor/services/memory/consolidator/parse.py:ParsedAction]: `name: str`; `args: dict[str, Any]`; `thought: str = ''`.
- [deeptutor/services/memory/consolidator/references.py:ExtractedFact]: `text: str`; `refs: list[str]`; `section: str = ''`.
- [deeptutor/services/memory/consolidator/runs.py:RunEvent]: `seq: int`; `ts: str`; `payload: dict[str, Any]`.
- [deeptutor/services/memory/consolidator/runs.py:UndoCheckpoint]: `id: str`; `ts: str`; `layer: str`; `key: str`; `path: str`; `existed: bool`; `previous_content: str`; `action: str`; `turn: int | None = None`; `label: str | None = None`.
- [deeptutor/services/memory/consolidator/runs.py:Run]: `id: str`; `layer: str`; `key: str`; `mode: RunMode`; `params: dict[str, Any]`; `language: str`; `user_label: str`; `status: RunStatus = 'queued'`; `started_at: str = ''`; `ended_at: str | None = None`; `error: str | None = None`; `events: list[RunEvent] = field(default_factory=list)`; `undo_stack: list[UndoCheckpoint] = field(default_factory=list)`.
- [deeptutor/services/memory/snapshot/entity.py:Entity]: `id: str`; `label: str`; `ts: str`; `content: str`; `metadata: dict[str, Any] = field(default_factory=dict)`; `fingerprint: str = ''`.
- [deeptutor/services/memory/snapshot/entity.py:EntityStamp]: `id: str`; `label: str`; `fingerprint: str`; `ts: str = ''`.
- [deeptutor/services/memory/snapshot/entity.py:ChangeEntry]: `ts: str`; `kind: ChangeKind`; `entity_id: str`; `label: str`; `prev_fingerprint: str | None = None`; `new_fingerprint: str | None = None`.
- [deeptutor/services/memory/consolidator/modes/_shims.py:ConsolidateResult]: `report: ApplyReport`; `backlog_count: int`; `proposed_ops: list[Op] = field(default_factory=list)`.
- [deeptutor/services/memory/consolidator/modes/audit.py:AuditResult]: `layer: str`; `key: str`; `chunks_processed: int`; `edits_applied: int = 0`; `edits_rejected: int = 0`; `no_doc: bool = False`.
- [deeptutor/services/memory/consolidator/modes/dedup.py:DedupResult]: `layer: str`; `key: str`; `iterations_run: int`; `edits_applied: int`; `converged_early: bool`.
- [deeptutor/services/memory/consolidator/modes/merge.py:MergeResult]: `layer: str`; `key: str`; `footnote_rows_before: int`; `footnote_rows_after: int`; `rewrote: bool`; `legacy_l3_refs_migrated: int = 0`.
- [deeptutor/services/memory/consolidator/modes/update.py:UpdateResult]: `layer: Layer`; `key: str`; `chunks_processed: int`; `facts_added: int`; `refs_dropped: int`; `new_entry_ids: list[str] = field(default_factory=list)`; `no_new_input: bool = False`.

## Depends on / used by
Depends on: `services.llm`, `services.model_selection.runtime`, `services.path_service`, `services.file_io`, `services.workspace(.context/.models)`, `multi_user.paths`, `multi_user.context`, `multi_user.partner_access`, `utils.secret_files`, `utils.config_manager`.

Used by: `api/main.py`, `api/routers/memory.py`, `agents/_shared/tool_composition.py`, `tools/builtin/__init__.py`, `tools/partner_memory.py`, `services/rag/service.py`, `services/session/turns/executor.py`, `services/suggestions.py`, `deeptutor_cli/memory.py`, `runtime/coordination`.

## Verification

- Source selectors/ownership and target existence were checked statically; no application imports or tests were run.
- Run: `pytest tests/services/memory`
