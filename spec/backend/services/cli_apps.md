# services/cli_apps

## Overview
Lets an administrator install third-party command-line tools (a vendored snapshot of the CLI-Anything registries) and lets the chat agent call them as *deferred tools* (`cli_<app id>`). The package is layered innermost-first: `models` (catalog entry + install-command parser) -> `catalog` (vendored JSON, searchable) -> `paths` (disk layout) -> `state` (installed vs. per-account opt-out) -> `installer` (admin-only, the only code that runs outside the sandbox) -> `runner` (executes one app through the sandbox service) -> `provider` (wraps installed apps as `BaseTool`s). Only the four leaves (`models`, `catalog`) are re-exported from `__init__` so API listing code does not import the sandbox or tool registry.

Data flow: registry `install_cmd` strings are never executed; `plan_install` parses them into an `InstallPlan` and the installer builds its own argv. At turn time `authorized_apps` applies three filters (installed -> granted -> enabled) and `build_app_tools` produces `CliAppTool`s whose `execute` calls `run_app`, which builds an `ExecRequest.of_argv` and hands it to `get_sandbox_service().run`.

## Key files
| File | Role |
|---|---|
| `models.py` | `CliAppEntry`, `InstallPlan`, `InstallKind`, `AppTrust`, `AppRuntime`, `plan_install` |
| `catalog.py` | Loads/searches `vendor/catalog.json` |
| `paths.py` | `data/cli-apps` layout, `abi_stamp` |
| `state.py` | `InstalledApp`, installed state file and per-owner disabled list |
| `installer.py` | `install_app` / `uninstall_app` (pip/npm in per-app env) |
| `runner.py` | `run_app` via sandbox |
| `provider.py` | `authorized_apps`, `build_app_tools`, `CliAppTool` |
| `vendor/build_snapshot.py` | Offline script that trims upstream registries and stamps `PIN` |

### Complete source ownership

- `deeptutor/services/cli_apps/__init__.py`.
- `deeptutor/services/cli_apps/catalog.py`.
- `deeptutor/services/cli_apps/installer.py`.
- `deeptutor/services/cli_apps/models.py`.
- `deeptutor/services/cli_apps/paths.py`.
- `deeptutor/services/cli_apps/provider.py`.
- `deeptutor/services/cli_apps/runner.py`.
- `deeptutor/services/cli_apps/state.py`.
- `deeptutor/services/cli_apps/vendor/build_snapshot.py`.

### Shipped supporting assets

- `deeptutor/services/cli_apps/vendor/catalog.json`.

## Interface
- Re-exports `[deeptutor/services/cli_apps/__init__.py:__all__]`: `AppRuntime, AppTrust, CatalogPage, CliAppEntry, InstallKind, InstallPlan, catalog_pin, categories, category_counts, get_entry, load_catalog, search_catalog`.
- Models `[deeptutor/services/cli_apps/models.py]`: `InstallKind` (`PINNED_HARNESS`, `PIP_GIT`, `PIP`, `NPM`, `UNSUPPORTED`), `AppTrust` (`FIRST_PARTY`, `THIRD_PARTY`), `AppRuntime` (`PYTHON`, `NODE`, `NONE`), `InstallPlan` (`.installable`, `.pinned`), `CliAppEntry` (`.trust`), `plan_install`, regexes `APP_ID_RE`, `ENTRY_POINT_RE`, `HARNESS_REPO`, `TOOL_PREFIX = "cli_"`.
- Catalog `[deeptutor/services/cli_apps/catalog.py]`: `load_catalog`, `catalog_pin`, `get_entry`, `categories`, `category_counts`, `search_catalog` (opaque offset cursor; `MAX_PAGE_SIZE = 60`), `installable_kinds`, `CATALOG_PATH`.
- Paths `[deeptutor/services/cli_apps/paths.py]`: `cli_apps_root` (= `ADMIN_WORKSPACE_ROOT/cli-apps`), `state_path`, `app_dir`, `runtime_dir`, `bin_dir`, `venv_python`, `executable_path`, `install_log_path`, `ensure_root`, `abi_stamp`. On Windows `bin_dir` is the venv's `Scripts` (Python) or the npm prefix root (Node), `venv_python` is `Scripts/python.exe`, and `executable_path` appends `.exe` (Python) or `.cmd` (Node); elsewhere it is `bin/<entry_point>`. The installer's cleaned environment also keeps `SYSTEMROOT`, `TEMP` and `TMP`, which Windows needs for sockets and temporary files.
- State `[deeptutor/services/cli_apps/state.py]`: `InstalledApp` (`to_json/from_json`), `load_installed`, `record_install`, `forget_install`, `now_stamp`, `prefs_path`, `disabled_apps`, `set_app_enabled`.
- Installer `[deeptutor/services/cli_apps/installer.py]`: `install_app(entry) -> InstallOutcome`, `uninstall_app(app_id)`, `INSTALL_TIMEOUT_S` (env `DEEPTUTOR_CLI_APP_INSTALL_TIMEOUT_S`, default 900).
- Runner `[deeptutor/services/cli_apps/runner.py]`: `run_app(app, args, *, user_id, workdir, mounts, env, timeout_s) -> ExecResult`, `DEFAULT_TIMEOUT_S=120`, `MAX_TIMEOUT_S=600`, `MAX_OUTPUT_CHARS=20000`.
- Provider `[deeptutor/services/cli_apps/provider.py]`: `authorized_apps(*, owner_id, is_partner, granted, exec_allowed) -> AppAccess`, `build_app_tools`, `CliAppTool` (`deferred = True`, `provider_kind = "cli"`, args `{args: [str], timeout_s}`).

## Invariants
- The registry's `install_cmd` is never executed; only an argv built from an `InstallPlan` runs `[deeptutor/services/cli_apps/models.py:plan_install]`. Unrecognised commands become `InstallKind.UNSUPPORTED` with a reason.
- First-party harness installs are pinned to the commit in the snapshot (`catalog_pin`); other upstreams are labelled `AppTrust.THIRD_PARTY`.
- `entry_point` and app id are validated by `ENTRY_POINT_RE` / `APP_ID_RE` before becoming paths or argv.
- `data/cli-apps` is mounted read-only into the sandbox runner; installs happen only in the main app. It must not live under `data/system` (not mounted) or `data/user(s)` (writable mount) `[deeptutor/services/cli_apps/paths.py]`.
- Preferences live under `data/system/user-cli-apps/<owner>.json` (never visible to the sandbox); stored as an opt-out list so new apps are usable immediately `[deeptutor/services/cli_apps/state.py]`. `prefs_path` rejects owner ids containing `/`, `\` or a leading `.`.
- Authorization order is installed -> the caller-provided `granted` filter -> account enabled (`granted=None` allows all installed apps; an empty set denies all; callers supply account-grant policy); `exec_allowed=False` removes everything; partners get no apps `[deeptutor/services/cli_apps/provider.py:authorized_apps]`.
- Arguments are passed as an argv, never a shell string; npm `ignore_scripts` is forced on; install env is a minimal allowlist (`_clean_env`) so provider keys never reach `setup.py`.
- A failed update restores the previous environment at the same path (venv scripts hard-code the interpreter path).
- `run_app` never raises; it returns an `ExecResult` (including ABI mismatch via `abi_stamp`, missing executable).
- One install at a time per app id **within one process** (`asyncio.Lock` per id); an in-process concurrent attempt returns code `cli.install_in_progress`. Separate backend workers can race the same environment; atomic state-file writes do not make installation mutually exclusive across processes. [deeptutor/services/cli_apps/installer.py:_locks]



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if code != 0` | `_StepFailed` | [deeptutor/services/cli_apps/installer.py:_install_blocking] |
| `if not executable.exists()` | `_StepFailed` | [deeptutor/services/cli_apps/installer.py:_install_blocking] |
| `if APP_ID_RE.match(self.id) is None` | `ValueError` | [deeptutor/services/cli_apps/models.py:CliAppEntry.__post_init__] |
| `if not self.display_name.strip()` | `ValueError` | [deeptutor/services/cli_apps/models.py:CliAppEntry.__post_init__] |
| `if ENTRY_POINT_RE.match(entry_point) is None` | `ValueError` | [deeptutor/services/cli_apps/paths.py:executable_path] |
| `if not owner_id or '/' in owner_id or '\\' in owner_id or owner_id.startswith('.')` | `ValueError` | [deeptutor/services/cli_apps/state.py:prefs_path] |

## Side Effects
- Disk: `data/cli-apps/state.json`, `data/cli-apps/apps/<id>/{venv|node}/...`, `install.log`; `data/system/user-cli-apps/<owner>.json`; chmod 0700 on the root.
- Subprocess: `pip` / `npm` installs (default 900 s timeout) in the application container (outside the sandbox).
- Network: package indexes / git (install only); catalog is vendored, no runtime fetch.
- Sandbox exec via `get_sandbox_service().run` with a read-only mount of the app tree.
- Reads installed package guide files matching `_GUIDE_PATTERNS` for `load_tools` disclosure `[deeptutor/services/cli_apps/provider.py:_read_guide]`.


### Data shapes

- [deeptutor/services/cli_apps/catalog.py:CatalogPage]: `entries: tuple[CliAppEntry, ...]`; `next_cursor: str`; `total: int`.
- [deeptutor/services/cli_apps/installer.py:InstallOutcome]: `ok: bool`; `app_id: str`; `code: str = ''`; `message: str = ''`; `log: str = ''`; `app: InstalledApp | None = None`.
- [deeptutor/services/cli_apps/models.py:InstallPlan]: `kind: InstallKind`; `runtime: AppRuntime`; `trust: AppTrust`; `target: str = ''`; `reason: str = ''`.
- [deeptutor/services/cli_apps/models.py:CliAppEntry]: `id: str`; `display_name: str`; `description: str`; `category: str`; `origin: AppOrigin`; `entry_point: str`; `install: InstallPlan`; `version: str = ''`; `requires: str = ''`; `homepage: str = ''`; `source_url: str = ''`; `doc_ref: str = ''`; `install_notes: str = ''`.
- [deeptutor/services/cli_apps/provider.py:AppAccess]: `apps: tuple[InstalledApp, ...]`; `blocked_reason: str = ''`.
- [deeptutor/services/cli_apps/state.py:InstalledApp]: `id: str`; `entry_point: str`; `runtime: AppRuntime`; `kind: InstallKind`; `target: str`; `pin: str`; `abi: str`; `installed_at: str`; `version: str = ''`.

## Depends on / used by
- Depends on: `deeptutor.multi_user.paths`, `deeptutor.core.tool_protocol`, `deeptutor.runtime.providers.text`, `deeptutor.services.sandbox` (+ `.artifacts`, `.spec`), `deeptutor.services.workspace.execution`, `deeptutor.services.i18n`.
- Used by: tool composition (deferred CLI tools), API admin/catalog routes, chat turn setup (callers of `authorized_apps`).

## Verification

- Source selectors/ownership and target existence were checked statically; no application imports or tests were run.
- Run: `pytest tests/services/cli_apps` (target exists; not run in this documentation task).
