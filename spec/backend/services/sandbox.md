# services/sandbox

## Overview
Sandboxed shell/argv execution for the model-facing `exec` tool and CLI-app runners. The package separates three concerns:
1. **Value types** (`spec.py`) - `ExecRequest`, `ExecResult`, `IsolationLevel`, `ResourceLimits`, `Mount`; dependency-free.
2. **Backends** (`backends.py`) - one class per isolation mechanism: `RunnerSidecarBackend` (HTTP to a separate container, SYSTEM), `BwrapBackend` (Linux bubblewrap namespaces, SYSTEM), `RestrictedSubprocessBackend` (cleaned-env subprocess, APPLICATION; admin opt-in). Backend choice is environment-driven (`config.py:build_backend`).
3. **Facade** (`service.py:SandboxService`) - owns the backend, lazily health-probes it, applies the per-user exec grant backstop and per-user quotas (`quota.py`), then calls `backend.exec`.

`artifacts.py` discovers files an execution produced in a workdir and maps them to public-outputs URLs (or content-workspace `outputs/` paths). `runner/server.py` is the stdlib-only HTTP server that runs inside the runner container; its wire contract mirrors `RunnerSidecarBackend.exec`.

Data flow: `tools/exec_tool.py` builds an `ExecRequest` -> `get_sandbox_service().run(req, user_id=...)` -> quota lease -> backend `exec` -> `ExecResult` (never raises for command failure; sandbox/quota problems land in `ExecResult.error`) -> `ExecResult.render(max_chars)` for the model; afterwards `collect_public_artifact_batch` lists new files.

## Key files
| File | Role |
| --- | --- |
| `spec.py` | Value types and `ExecResult.render` head+tail truncation |
| `config.py` | `SandboxSettings.from_env`, `build_backend` |
| `backends.py` | `SandboxBackend` ABC + three concrete backends, process capture/kill helpers |
| `service.py` | `SandboxService`, singleton accessors, `exec_capability_available` |
| `quota.py` | `UserExecQuota`, `QuotaExceeded` |
| `artifacts.py` | Artifact snapshot/collection/rendering |
| `runner/server.py` | Runner sidecar HTTP server (`GET /health`, `POST /exec`) |
| `__init__.py` | Re-exports public API |

### Complete source ownership

- `deeptutor/services/sandbox/__init__.py`.
- `deeptutor/services/sandbox/artifacts.py`.
- `deeptutor/services/sandbox/backends.py`.
- `deeptutor/services/sandbox/config.py`.
- `deeptutor/services/sandbox/quota.py`.
- `deeptutor/services/sandbox/service.py`.
- `deeptutor/services/sandbox/spec.py`.
- `deeptutor/services/sandbox/runner/__init__.py`.
- `deeptutor/services/sandbox/runner/server.py`.

## Interface
- `[deeptutor/services/sandbox/spec.py:IsolationLevel]` - enum `SYSTEM|APPLICATION|OFF`, `rank()` 2/1/0.
- `[deeptutor/services/sandbox/spec.py:ResourceLimits]` - frozen; defaults `timeout_s=30, memory_mb=512, max_output_chars=10_000, cpu_seconds=30`.
- `[deeptutor/services/sandbox/spec.py:Mount]` - `host_path`, `sandbox_path`, `read_only=True`.
- `[deeptutor/services/sandbox/spec.py:ExecRequest]` - `command`, `workdir`, `mounts`, `env`, `limits`, `argv`; `__post_init__` raises `ValueError` if `argv` and `command != shlex.join(argv)`; constructor `ExecRequest.of_argv(argv, **kw)`.
- `[deeptutor/services/sandbox/spec.py:ExecResult]` - `stdout, stderr, exit_code, timed_out, error`; `.ok`, `.render(max_chars)`.
- `[deeptutor/services/sandbox/config.py:SandboxSettings]` / `.from_env()`; `[deeptutor/services/sandbox/config.py:build_backend]`; constants `RUNNER_URL_ENV`, `ALLOW_SUBPROCESS_ENV`, `MAX_CONCURRENT_ENV`, `MAX_PER_MINUTE_ENV`.
- `[deeptutor/services/sandbox/backends.py:SandboxBackend]` (`level`, `exec`, `health`); `[deeptutor/services/sandbox/backends.py:RunnerSidecarBackend]`, `[deeptutor/services/sandbox/backends.py:BwrapBackend]`, `[deeptutor/services/sandbox/backends.py:RestrictedSubprocessBackend]`.
- Internal helpers: `[deeptutor/services/sandbox/backends.py:_communicate]`, `_capture_limited`, `_terminate_process_tree`, `_decode_process_output`, `_active_python_prefix`.
- `[deeptutor/services/sandbox/service.py:SandboxService]` - `settings`, `isolation_level()`, `available()`, `run(request, *, user_id)`; `[deeptutor/services/sandbox/service.py:get_sandbox_service]`, `[deeptutor/services/sandbox/service.py:reset_sandbox_service]`, `[deeptutor/services/sandbox/service.py:exec_capability_available]`.
- `[deeptutor/services/sandbox/quota.py:UserExecQuota]` - `acquire(user_id, now=None)` returns async-context lease; `[deeptutor/services/sandbox/quota.py:QuotaExceeded]`.
- `[deeptutor/services/sandbox/artifacts.py]`: `snapshot_public_artifact_files`, `collect_public_artifacts`, `collect_public_artifact_batch`, `render_artifacts_for_tool`, dataclasses `SandboxArtifact` (`to_dict`), `SandboxArtifactBatch` (`truncated`).
- Runner wire API `[deeptutor/services/sandbox/runner/server.py:_Handler]`: `GET /health` (200 `ok`), `POST /exec` (JSON as documented in module docstring); `[deeptutor/services/sandbox/runner/server.py:execute]`, `[deeptutor/services/sandbox/runner/server.py:main]` (binds `0.0.0.0:$RUNNER_PORT`, default 8900).


### Data shapes

- [deeptutor/services/sandbox/artifacts.py:SandboxArtifact]: `filename: str`; `path: str`; `relative_path: str`; `url: str`; `size_bytes: int`; `mime_type: str`.
- [deeptutor/services/sandbox/artifacts.py:SandboxArtifactBatch]: `artifacts: tuple[SandboxArtifact, ...]`; `total_count: int`.
- [deeptutor/services/sandbox/config.py:SandboxSettings]: `runner_url: str = ''`; `allow_subprocess: bool = False`; `default_limits: ResourceLimits = ResourceLimits()`; `max_concurrent_per_user: int = 2`; `max_runs_per_minute_per_user: int = 20`.
- [deeptutor/services/sandbox/spec.py:ResourceLimits]: `timeout_s: int = 30`; `memory_mb: int = 512`; `max_output_chars: int = 10000`; `cpu_seconds: int = 30`.
- [deeptutor/services/sandbox/spec.py:Mount]: `host_path: str`; `sandbox_path: str`; `read_only: bool = True`.
- [deeptutor/services/sandbox/spec.py:ExecRequest]: `command: str`; `workdir: str = ''`; `mounts: tuple[Mount, ...] = ()`; `env: dict[str, str] = field(default_factory=dict)`; `limits: ResourceLimits = field(default_factory=ResourceLimits)`; `argv: tuple[str, ...] = ()`.
- [deeptutor/services/sandbox/spec.py:ExecResult]: `stdout: str = ''`; `stderr: str = ''`; `exit_code: int = 0`; `timed_out: bool = False`; `error: str = ''`.

## Depends on / used by
- Depends on: `deeptutor.services.i18n.t`, `deeptutor.multi_user.tool_access.exec_override` (lazy), `deeptutor.services.path_service` (`PathService`, `get_path_service`), `deeptutor.services.workspace` (`get_content_workspace_service`, `workspace.context.workspace_url`; lazy in artifacts), `httpx`.
- Used by: `deeptutor/tools/exec_tool.py`, `deeptutor/tools/media_gen_tool.py`, `deeptutor/agents/{loop,question,research}/pipeline.py`, `deeptutor/agents/_shared/tool_runtime.py`, `deeptutor/services/cli_apps/{provider,runner}.py`, `deeptutor/services/skill/service.py` (skill `requires.sandbox`), `deeptutor/services/workspace/service.py`.

## Invariants
- Backend selection order: runner URL env > Linux with `bwrap` on PATH > restricted subprocess only if `DEEPTUTOR_SANDBOX_ALLOW_SUBPROCESS` in `{1,true,yes}` > `None` (exec disabled).
- A down runner sidecar is never replaced by local execution; only `BwrapBackend` may fall back to `RestrictedSubprocessBackend`, and only when `allow_subprocess` is set (`SandboxService._try_subprocess_fallback`).
- Health is probed once and cached (`_healthy`), guarded by `_health_lock`; `run` returns `ExecResult(error=...)` if unhealthy/no backend.
- `ExecRequest.command` and `.argv` must always describe the same execution; backends with `argv` run without a shell. Both are always sent to the runner for rolling-deploy compatibility.
- `exec_override() is False` (per-user exec grant) denies execution even if the tool layer was bypassed.
- Quota: per-user semaphore (default 2 concurrent) and 60 s sliding window (default 20/min); keyed by `user_id`; in-process only.
- Timeouts return `ExecResult(timed_out=True, exit_code=124)` and kill the process tree (`killpg` on POSIX, `taskkill /T /F` on Windows).
- Output is bounded head+tail per stream (`_capture_limited`); runner truncates similarly.
- Bwrap: python venv is mounted read-only; request-supplied env cannot redirect `VIRTUAL_ENV`/`PATH` venv entry; `--unshare-all`, `--die-with-parent`.
- Runner: `workdir` must realpath inside `DEEPTUTOR_RUNNER_ALLOWED_WORKDIRS` (default `/workspace/outputs`); request body <= 4 MiB; `mounts` are validated but not applied.
- Artifacts: hidden (dot) entries and symlinks are skipped; only files inside the public outputs root (or content workspace `outputs/`) are exposed; default cap 50 files with `total_count` preserved.
- `ExecResult.error` is set only for sandbox-level failure, never for non-zero exit.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if len(window) >= self._max_per_minute` | `QuotaExceeded` | [deeptutor/services/sandbox/quota.py:UserExecQuota._check_rate] |
| `if sem.locked() and sem._value <= 0` | `QuotaExceeded` | [deeptutor/services/sandbox/quota.py:UserExecQuota.acquire] |
| `if self.argv and self.command != shlex.join(self.argv)` | `ValueError` — ExecRequest.argv and .command disagree; build argv requests with ExecRequest.of_argv() | [deeptutor/services/sandbox/spec.py:ExecRequest.__post_init__] |
| `if not items` | `ValueError` — ExecRequest.of_argv needs at least one argument | [deeptutor/services/sandbox/spec.py:ExecRequest.of_argv] |
| `if not isinstance(payload, dict)` | `ValueError` — request body must be a JSON object | [deeptutor/services/sandbox/runner/server.py:_Handler.do_POST] |

## Side Effects
- Spawns subprocesses (`bwrap`, `powershell`/`pwsh` on Windows, `/bin/sh`); runner uses `subprocess.run(shell=not argv)` with `RLIMIT_AS/CPU/NOFILE` via `preexec_fn`.
- Network: HTTP `POST {runner_url}/exec`, `GET {runner_url}/health` (httpx; timeout = command timeout + 15 s).
- Env: reads `DEEPTUTOR_SANDBOX_RUNNER_URL`, `DEEPTUTOR_SANDBOX_ALLOW_SUBPROCESS`, `DEEPTUTOR_SANDBOX_MAX_CONCURRENT`, `DEEPTUTOR_SANDBOX_MAX_PER_MINUTE`; runner reads `RUNNER_PORT`, `DEEPTUTOR_RUNNER_ALLOWED_WORKDIRS`.
- Disk: artifact scan reads (`os.scandir`, `stat`) under workdir; no writes in this package (commands write to workdir).
- Module singleton `_service` (reset via `reset_sandbox_service`); logs unhealthy backend warnings.

## Verification

- Source selectors/ownership and target existence were checked statically; no application imports or tests were run.
- Run: `pytest tests/services/sandbox`
