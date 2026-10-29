# services/setup

## Overview

Setup creates missing user directories/essential files, resolves frontend/backend ports and checks container data-volume writability before startup.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/setup/__init__.py` | Setup Service ============= |
| `deeptutor/services/setup/data_volume.py` | Probe whether the runtime data volume is writable by the app user. |
| `deeptutor/services/setup/init.py` | System Setup and Initialization Combines user directory initialization and port configuration management. |

## Interface

`init_user_directories` initializes storage; port getters read runtime settings. Container helpers resolve non-root UID/GID and raise DataVolumePermissionError with mount ownership details.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `DataVolumePermissionError` (PermissionError) — [deeptutor/services/setup/data_volume.py:DataVolumePermissionError]. The data volume cannot be written by the process that will run the app.
- `current_process_ids() -> tuple[int, int]` — [deeptutor/services/setup/data_volume.py:current_process_ids]. Return effective UID/GID, or -1 where POSIX process ids are unavailable.
- `parse_id(value: str | None, *, default: int, name: str) -> int` — [deeptutor/services/setup/data_volume.py:parse_id]. Parse a PUID/PGID-style identifier, rejecting root and non-integers.
- `resolve_runtime_ids(*, puid: str | None=None, pgid: str | None=None, euid: int | None=None, egid: int | None=None) -> tuple[int, int]` — [deeptutor/services/setup/data_volume.py:resolve_runtime_ids]. Return the UID/GID the app processes should run as.
- `describe_path_ownership(path: Path) -> str` — [deeptutor/services/setup/data_volume.py:describe_path_ownership]. Human-readable owner/mode for *path*, or ``unreadable``.
- `format_data_volume_permission_error(path: Path, *, uid: int | None=None, gid: int | None=None, cause: BaseException | None=None) -> str` — [deeptutor/services/setup/data_volume.py:format_data_volume_permission_error]. Explain a UID mismatch in terms operators can act on (PUID/PGID).
- `ensure_data_volume_writable(path: Path | str, *, uid: int | None=None, gid: int | None=None) -> None` — [deeptutor/services/setup/data_volume.py:ensure_data_volume_writable]. Create *path* if needed and fail if the runtime user cannot write it.
- `check_container_data_volume(data_root: Path | str | None=None) -> None` — [deeptutor/services/setup/data_volume.py:check_container_data_volume]. Entrypoint fail-fast: ``/app/data`` and ``knowledge_bases`` must be writable.
- `init_user_directories(project_root: Path | None=None) -> None` — [deeptutor/services/setup/init.py:init_user_directories]. Initialize essential user data files if they don't exist.
- `get_backend_port(project_root: Path | None=None) -> int` — [deeptutor/services/setup/init.py:get_backend_port]. Get backend port from runtime settings.
- `get_frontend_port(project_root: Path | None=None) -> int` — [deeptutor/services/setup/init.py:get_frontend_port]. Get frontend port from runtime settings.
- `get_ports(project_root: Path | None=None) -> tuple[int, int]` — [deeptutor/services/setup/init.py:get_ports]. Get both backend and frontend ports from configuration.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.paths`, `deeptutor.services.config`, `deeptutor.services.config.launch_settings`, `deeptutor.services.config.loader`, `deeptutor.services.path_service`, `deeptutor.services.persona.service`.
- Observed consumers (static absolute imports): `deeptutor_cli/init_cmd.py`, `deeptutor_cli/main.py`, `deeptutor/api/main.py`, `deeptutor/api/run_server.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/runtime/launcher.py`, `deeptutor/services/config/loader.py`.

## Invariants

- UID/GID values are integers greater than zero [deeptutor/services/setup/data_volume.py:parse_id].
- Startup checks the data root and knowledge-bases child [deeptutor/services/setup/data_volume.py:check_container_data_volume].
- Initialization creates missing essentials [deeptutor/services/setup/init.py:init_user_directories].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `except ValueError` | `ValueError` | [deeptutor/services/setup/data_volume.py:parse_id] |
| `if parsed <= 0` | `ValueError` | [deeptutor/services/setup/data_volume.py:parse_id] |

## Side Effects

Creates directories/starter files, performs temporary write probes and reads process/file ownership. Port getters do not bind sockets.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/setup`. This command was not run for this documentation task.
