# services/workspace

## Overview

Content workspaces bind sessions/services to user-selected roots. The service resolves/confines paths, instructions and artifact URLs. Scoped resource selection and activity tracking are separate from recoverable data migration.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/workspace/__init__.py` | User-selected content workspace. |
| `deeptutor/services/workspace/activity.py` | Cross-process maintenance exclusion for requests and detached data writers. |
| `deeptutor/services/workspace/catalog.py` | Workspace identities, built-in roots, configuration snapshots and migration. |
| `deeptutor/services/workspace/context.py` | Immutable content scope, independent of authentication and account settings. |
| `deeptutor/services/workspace/data_migration.py` | Discover, preview, export and migrate workspace data with recoverable copies. |
| `deeptutor/services/workspace/dependencies.py` | Feature-level dependency closure over durable learning references. |
| `deeptutor/services/workspace/execution.py` | Workspace-local environment for model-authored programs. |
| `deeptutor/services/workspace/kb_move.py` | Move one owned knowledge base between account-local storage roots. |
| `deeptutor/services/workspace/knowledge.py` | Stable references to knowledge catalogs without copying existing indexes. |
| `deeptutor/services/workspace/migration.py` | Copy, verify and activate workspace locations without deleting source data. |
| `deeptutor/services/workspace/models.py` | Stable workspace and immutable presentation value objects. |
| `deeptutor/services/workspace/navigation.py` | Account navigation across content stores, without changing their isolation. |
| `deeptutor/services/workspace/references.py` | Rebind persisted local download URLs while preserving resource identifiers. |
| `deeptutor/services/workspace/resources.py` | Workspace resource selections. Missing/null selections preserve legacy access. |
| `deeptutor/services/workspace/service.py` | Resolution, confinement, and publication for a user's content workspace. |
| `deeptutor/services/workspace/session_move.py` | Move conversations with the same verified, recoverable data migration path. |
| `deeptutor/services/workspace/session_transfer.py` | Lossless SQLite conversation transfer; all numeric references are preserved. |
| `deeptutor/services/workspace/snapshot.py` | Allowlisted, non-authoritative configuration snapshots for the system workspace. |

## Interface

ContentWorkspaceService owns bindings/session/runtime context. workspace_writer/activity coordinate mutation with migration; turn_resource_selection narrows skills/MCP. Migration exposes discover/preview/export/migrate/list/recover operations.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `acquire_activity(*, exclusive: bool=False)` — [deeptutor/services/workspace/activity.py:acquire_activity].
- `data_activity(*, exclusive: bool=False)` — [deeptutor/services/workspace/activity.py:data_activity].
- `workspace_writer(function)` — [deeptutor/services/workspace/activity.py:workspace_writer]. A detached task owns its lock independently of its initiating request.
- `WorkspaceActivityMiddleware` — [deeptutor/services/workspace/activity.py:WorkspaceActivityMiddleware]. Hold an authenticated request's lock through its ASGI/background lifetime.
- `WorkspaceActivityMiddleware.__init__(self, app)` — [deeptutor/services/workspace/activity.py:WorkspaceActivityMiddleware.__init__].
- `WorkspaceCatalogMixin` — [deeptutor/services/workspace/catalog.py:WorkspaceCatalogMixin].
- `WorkspaceScope` — [deeptutor/services/workspace/context.py:WorkspaceScope].
- `get_workspace_scope() -> WorkspaceScope | None` — [deeptutor/services/workspace/context.py:get_workspace_scope].
- `account_workspace_context(account_root: Path)` — [deeptutor/services/workspace/context.py:account_workspace_context]. Changing authenticated users drops an inherited content scope.
- `current_workspace_id() -> str` — [deeptutor/services/workspace/context.py:current_workspace_id].
- `workspace_url(url: str) -> str` — [deeptutor/services/workspace/context.py:workspace_url]. Pin a local resource URL to its originating data scope.
- `resolve_workspace_scope(workspace_id: str | None=None) -> WorkspaceScope` — [deeptutor/services/workspace/context.py:resolve_workspace_scope].
- `install_workspace_scope(workspace_id: str | None=None) -> WorkspaceScope` — [deeptutor/services/workspace/context.py:install_workspace_scope].
- `workspace_context(workspace_id: str | WorkspaceScope | None=None) -> Iterator[WorkspaceScope]` — [deeptutor/services/workspace/context.py:workspace_context].
- `WorkspacePathService` (PathService) — [deeptutor/services/workspace/context.py:WorkspacePathService]. Data paths are workspace-local; credentials, memory and catalog stay global.
- `WorkspacePathService.__init__(self, account: PathService, scope: WorkspaceScope)` — [deeptutor/services/workspace/context.py:WorkspacePathService.__init__].
- `scoped_path_service(account: PathService) -> PathService` — [deeptutor/services/workspace/context.py:scoped_path_service].
- `discover(workspace_id: str='') -> dict` — [deeptutor/services/workspace/data_migration.py:discover].
- `preview(source_id: str, target_id: str, features: list[str], *, session_ids: set[str] | None=None) -> dict` — [deeptutor/services/workspace/data_migration.py:preview].
- `export_data(source_id: str, features: list[str], *, include_historical: bool=False) -> dict` — [deeptutor/services/workspace/data_migration.py:export_data].
- `migrate_data(source_id: str, target_id: str, features: list[str], *, session_ids: set[str] | None=None) -> dict` — [deeptutor/services/workspace/data_migration.py:migrate_data].
- `operations() -> list[dict]` — [deeptutor/services/workspace/data_migration.py:operations].
- `assert_no_pending_recovery(*, reject_unreadable: bool=False) -> None` — [deeptutor/services/workspace/data_migration.py:assert_no_pending_recovery]. Fail when a recovery may be pending.
- `recover_operation(operation_id: str) -> dict` — [deeptutor/services/workspace/data_migration.py:recover_operation]. Finish committed cleanup, or restore an interrupted precommit transfer.
- `export_path(operation_id: str) -> Path` — [deeptutor/services/workspace/data_migration.py:export_path].
- `dependency_closure(paths, sessions: list[dict], features: list[str], *, session_ids: set[str] | None=None, warnings: list[str] | None=None) -> tuple[set[str], set[str]]` — [deeptutor/services/workspace/dependencies.py:dependency_closure]. Move connected stores together so sources left behind keep valid links.
- `logicalize_workspace_text(value: str, workspace_root: str | Path | None) -> str` — [deeptutor/services/workspace/execution.py:logicalize_workspace_text]. Render workspace paths with forward slashes in model-facing output, including quoted Windows paths with spaces. Surrounding text retains its original spelling.
- `logical_workspace_path(path: str | Path, workspace_root: str | Path | None) -> str` — [deeptutor/services/workspace/execution.py:logical_workspace_path]. Return a POSIX workspace-relative path without leaking a host prefix.
- `prepare_workspace_execution_env(turn_output_dir: str | Path, *, workspace_root: str | Path | None=None) -> dict[str, str]` — [deeptutor/services/workspace/execution.py:prepare_workspace_execution_env]. Return one shared execution environment for a turn.
- `preview_kb_move(source_id: str, target_workspace_id: str) -> dict` — [deeptutor/services/workspace/kb_move.py:preview_kb_move]. Return a collision and assignment preview without changing either store.
- `move_kb(source_id: str, target_workspace_id: str) -> dict` — [deeptutor/services/workspace/kb_move.py:move_kb]. Publish one verified KB copy and preserve qualified saved references.
- `qualified_kb_id(name: str, workspace_id: str='') -> str` — [deeptutor/services/workspace/knowledge.py:qualified_kb_id].
- `workspace_id_for_kb_base_dir(base_dir: str | Path) -> str | None` — [deeptutor/services/workspace/knowledge.py:workspace_id_for_kb_base_dir]. Find the owned storage scope for a KB directory used by a background job.
- `parse_kb_id(value: str) -> tuple[str, str] | None` — [deeptutor/services/workspace/knowledge.py:parse_kb_id].
- `move_aliases() -> dict[str, str]` — [deeptutor/services/workspace/knowledge.py:move_aliases]. Old qualified IDs remain valid in saved sessions and learning sources.
- `canonical_kb_id(value: str) -> str` — [deeptutor/services/workspace/knowledge.py:canonical_kb_id].
- `resolve_qualified(kb_ref: str, *, require_write=False)` — [deeptutor/services/workspace/knowledge.py:resolve_qualified].
- `knowledge_catalog() -> list[dict]` — [deeptutor/services/workspace/knowledge.py:knowledge_catalog].
- `resolve_selected(kb_ref: str, selected: list[str], *, require_write=False)` — [deeptutor/services/workspace/knowledge.py:resolve_selected].
- `learning_source_access(refs)` — [deeptutor/services/workspace/knowledge.py:learning_source_access].
- `migrate_locations(service: Any, moves: list[tuple[dict, Path]], *, new_root: Path | None=None) -> None` — [deeptutor/services/workspace/migration.py:migrate_locations].
- `WorkspaceError` (ValueError) — [deeptutor/services/workspace/models.py:WorkspaceError]. A workspace path, binding, or operation is not allowed.
- `WorkspaceBinding` — [deeptutor/services/workspace/models.py:WorkspaceBinding].
- `WorkspaceItem` — [deeptutor/services/workspace/models.py:WorkspaceItem].
- `async read_workspace_indexes(reader: Callable[[], Awaitable[list[dict[str, Any]]]]) -> tuple[list[dict[str, Any]], list[str]]` — [deeptutor/services/workspace/navigation.py:read_workspace_indexes].
- `async session_index(limit: int, offset: int, query: str | None=None) -> dict[str, Any]` — [deeptutor/services/workspace/navigation.py:session_index].
- `rebind_local_urls(text: str, workspace_id: str) -> str` — [deeptutor/services/workspace/references.py:rebind_local_urls].
- `WorkspaceResources` (BaseModel) — [deeptutor/services/workspace/resources.py:WorkspaceResources].
- `turn_resource_selection(*, skills: list[str] | None=None, mcp: list[str] | None=None) -> Iterator[None]` — [deeptutor/services/workspace/resources.py:turn_resource_selection]. Narrow the running turn to the skills and MCP servers it selected.
- `current_resources() -> WorkspaceResources` — [deeptutor/services/workspace/resources.py:current_resources].
- `validate_resources(value, *, previous=None, workspace_id='') -> dict` — [deeptutor/services/workspace/resources.py:validate_resources].
- `resource_catalog(*, workspace_id: str='') -> dict` — [deeptutor/services/workspace/resources.py:resource_catalog].
- `resource_usage(kind: str, resource_id: str, *, skill_workspace: str='') -> list[dict]` — [deeptutor/services/workspace/resources.py:resource_usage]. Account-local impact preview for library edits and deletion.
- `knowledge_migration_blockers(source_id: str) -> list[str]` — [deeptutor/services/workspace/resources.py:knowledge_migration_blockers]. Folder moves preserve identity; aggregate KB moves need unbound references.
- `ContentWorkspaceService` (WorkspaceCatalogMixin) — [deeptutor/services/workspace/service.py:ContentWorkspaceService]. Resolve system, general and custom content workspaces.
- `ContentWorkspaceService.resolve(self, binding: WorkspaceBinding, relative_path: str, *, write: bool=False) -> Path` — [deeptutor/services/workspace/service.py:ContentWorkspaceService.resolve].
- `ContentWorkspaceService.search(self, binding: WorkspaceBinding, query: str, *, path: str='.', limit: int=50) -> list[dict[str, Any]]` — [deeptutor/services/workspace/service.py:ContentWorkspaceService.search].
- `get_content_workspace_service() -> ContentWorkspaceService` — [deeptutor/services/workspace/service.py:get_content_workspace_service].
- `move_chat(session_id: str, target_id: str) -> dict` — [deeptutor/services/workspace/session_move.py:move_chat].
- `migrate_legacy_bindings() -> int` — [deeptutor/services/workspace/session_move.py:migrate_legacy_bindings]. Adopt pre-isolation history in the default workspace, without moving files.
- `transfer_sessions(source: Path, destination: Path, session_ids: Iterable[str], workspace_id: str) -> int` — [deeptutor/services/workspace/session_transfer.py:transfer_sessions].
- `build_snapshot(settings: Path, *, mcp_paths: list[Path] | None=None) -> dict` — [deeptutor/services/workspace/snapshot.py:build_snapshot].
- `write_snapshot(root: Path, settings: Path, *, mcp_paths: list[Path] | None=None) -> dict` — [deeptutor/services/workspace/snapshot.py:write_snapshot].


### Data shapes

- [deeptutor/services/workspace/context.py:WorkspaceScope]: `workspace_id: str`; `account_root: Path`; `content_root: Path`; `archived: bool = False`.
- [deeptutor/services/workspace/models.py:WorkspaceBinding]: `workspace_id: str`; `root: Path`; `display_name: str`; `is_default: bool = False`; `locked: bool = False`.
- [deeptutor/services/workspace/models.py:WorkspaceItem]: `workspace_id: str`; `workspace_item_id: str`; `relative_path: str`; `filename: str`; `mime_type: str`; `size_bytes: int`; `sha256: str`; `url: str`; `title: str = ''`; `caption: str = ''`; `generated: bool = False`; `data_workspace_id: str = ''`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.context`, `deeptutor.knowledge.kb_types`, `deeptutor.learning`, `deeptutor.multi_user.book_permission`, `deeptutor.multi_user.context`, `deeptutor.multi_user.grants`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.paths`, `deeptutor.multi_user.tool_access`, `deeptutor.services.auth`, `deeptutor.services.file_io`, `deeptutor.services.mcp.config`, `deeptutor.services.mcp.manager`, `deeptutor.services.mcp.user_config`, `deeptutor.services.path_service`, `deeptutor.services.pocketbase_client`, `deeptutor.services.rag.factory`, `deeptutor.services.sandbox.config`, `deeptutor.services.sandbox.spec`, `deeptutor.services.session`, `deeptutor.services.session.pocketbase_store`, `deeptutor.services.session.sqlite_store`, `deeptutor.services.settings.interface_settings`, `deeptutor.services.skill.runtime`, `deeptutor.services.storage`, `deeptutor.services.storage.attachment_store`, `deeptutor.services.task_board`, `deeptutor.utils.secret_files`.
- Observed consumers (static absolute imports): `deeptutor_cli/workspace_cmd.py`, `deeptutor/api/main.py`, `deeptutor/app/container.py`, `deeptutor/app/facade.py`, `deeptutor/app/service.py`, `deeptutor/book/engine.py`, `deeptutor/knowledge/manager.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/semantic_assessment.py`, `deeptutor/learning/topic_generation.py`, `deeptutor/learning/topic_materials.py`, `deeptutor/multi_user/knowledge_access.py`, `deeptutor/multi_user/paths.py`, `deeptutor/reading/ingestion.py`, `deeptutor/reading/store.py`, `deeptutor/services/task_board.py`, `deeptutor/tools/exec_tool.py`, `deeptutor/tools/media_gen_tool.py`, `deeptutor/tools/workspace.py`, `deeptutor/video_learning/service.py`, `deeptutor/agents/_shared/tool_runtime.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/math_animator/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/api/routers/auth.py`, `deeptutor/api/routers/book.py`, `deeptutor/api/routers/dashboard.py`, `deeptutor/api/routers/file_preview.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/outputs.py`, `deeptutor/api/routers/partners.py`, `deeptutor/api/routers/practice.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/task_board.py`, `deeptutor/api/routers/unified_ws.py`, `deeptutor/api/routers/workspace.py`, `deeptutor/capabilities/audio_overview/pipeline.py`, `deeptutor/capabilities/mastery/pipeline.py`, `deeptutor/services/cli_apps/provider.py`, `deeptutor/services/partners/runtime.py`, `deeptutor/services/partners/workspace_binding.py`, `deeptutor/services/rag/source_visuals.py`, `deeptutor/services/sandbox/artifacts.py`, `deeptutor/services/session/artifact_attachments.py`, `deeptutor/services/session/legacy_migration.py`, `deeptutor/services/session/pocketbase_store.py`, `deeptutor/services/session/scope.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/skill/runtime.py`, `deeptutor/services/skill/service.py`, `deeptutor/services/storage/attachment_store.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/services/memory/snapshot/adapters.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/request_preparer.py`.

## Conversation search availability

The account-wide session index reads the requested prefix through each authorized
workspace. If any page of one workspace fails, that workspace contributes neither
rows nor a count. Other workspaces keep their ordering and provenance.
The response lists unavailable workspace IDs separately from the matches.

## Invariants

- The workspace listing, search, text read and publication methods accept the tool runtime's optional file filter. Filtering occurs before reading, presenting or returning the file. Directory traversal still counts omitted files against the scan budget.

- Turn admission freezes workspace identity; archived workspaces reject new conversation work.
- Path/publication confinement is owned by the service [deeptutor/services/workspace/service.py:ContentWorkspaceService].
- Pending recovery gates changes and exposes explicit recovery [deeptutor/services/workspace/data_migration.py:assert_no_pending_recovery], [deeptutor/services/workspace/data_migration.py:recover_operation].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `except sqlite3.OperationalError` | `WorkspaceError` — Workspace data is busy. Wait for active requests and tasks before retrying. | [deeptutor/services/workspace/activity.py:acquire_activity] |
| `if scope is not None and resolve_workspace_scope(scope.workspace_id).archived` | `WorkspaceError` — Restore this workspace before changing its data. | [deeptutor/services/workspace/activity.py:workspace_writer.guarded] |
| `except (sqlite3.Error, ValueError)` | `WorkspaceError` — The workspace registry could not be read. | [deeptutor/services/workspace/catalog.py:WorkspaceCatalogMixin._catalog] |
| `if existing; if saved.get('owner_id') != row['owner_id']` | `WorkspaceError` — Workspace identity belongs to another user. | [deeptutor/services/workspace/catalog.py:WorkspaceCatalogMixin._save_registration] |
| `if row['kind'] != 'workspace'` | `WorkspaceError` — This workspace cannot contain learning data. | [deeptutor/services/workspace/context.py:resolve_workspace_scope] |
| `if candidate.is_symlink()` | `WorkspaceError` — Workspace data directories cannot be symbolic links. | [deeptutor/services/workspace/context.py:WorkspacePathService.__init__] |
| `if root.is_symlink()` | `WorkspaceError` | [deeptutor/services/workspace/data_migration.py:_files] |
| `if child.is_symlink()` | `WorkspaceError` | [deeptutor/services/workspace/data_migration.py:_files] |
| `if cursor.is_symlink()` | `ValueError` — Workspace execution state cannot contain symbolic links. | [deeptutor/services/workspace/execution.py:prepare_workspace_execution_env] |
| `if path.is_symlink()` | `WorkspaceError` — Knowledge configuration cannot be a symbolic link. | [deeptutor/services/workspace/kb_move.py:_config] |
| `if not isinstance(value, dict) or not isinstance(value.get('knowledge_bases'), dict)` | `WorkspaceError` — Knowledge configuration is damaged. | [deeptutor/services/workspace/kb_move.py:_config] |
| `if value.startswith('workspace:')` | `HTTPException` | [deeptutor/services/workspace/knowledge.py:parse_kb_id] |
| `if not isinstance(value, dict)` | `ValueError` — Knowledge move aliases are damaged. | [deeptutor/services/workspace/knowledge.py:move_aliases] |
| `else of path.is_symlink(); else of path.is_file(); else of path.is_dir()` | `ValueError` | [deeptutor/services/workspace/migration.py:_manifest] |
| `if not source.is_dir()` | `WorkspaceError` — The source workspace folder does not exist. | [deeptutor/services/workspace/migration.py:migrate_locations] |
| `if any((not value.strip() or len(value) > 512 for value in values))` | `ValueError` — Resource IDs must contain 1 to 512 characters. | [deeptutor/services/workspace/resources.py:WorkspaceResources.clean_ids] |
| `if row is None; if scope.workspace_id` | `WorkspaceError` — Workspace not found. | [deeptutor/services/workspace/resources.py:current_resources] |
| `if not raw or candidate.is_absolute() or '\x00' in raw` | `WorkspaceError` — Workspace paths must be non-empty relative paths. | [deeptutor/services/workspace/service.py:_normalise_relative] |

## Side Effects

Creates bindings/roots/instructions/outputs, scans/copies/exports/migrates files/databases and writes recovery manifests. Locks/activity leases coordinate writers; ContextVars carry workspace/resource identity.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/workspace`. This command was not run for this documentation task.
