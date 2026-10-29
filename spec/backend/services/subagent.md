# services/subagent

## Overview

Subagent drivers connect to authorized local agent CLIs/remote agents. Registry/model declarations are separate from connectors and retained sessions; each backend converts its native stream into common events/results.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/subagent/__init__.py` | Subagent driver layer — drive a user's local agent CLI as a subagent. |
| `deeptutor/services/subagent/antigravity.py` | Antigravity CLI backend — drive the local ``agy`` CLI in headless mode. |
| `deeptutor/services/subagent/base.py` | The backend contract: drive one connected agent as a subagent. |
| `deeptutor/services/subagent/claude_code.py` | Claude Code backend — drive the local ``claude`` CLI in headless print mode. |
| `deeptutor/services/subagent/claude_models.py` | Sync Claude Code's model catalog by scraping its ``/model`` TUI. |
| `deeptutor/services/subagent/codex.py` | Codex backend — drive the local ``codex`` CLI non-interactively. |
| `deeptutor/services/subagent/config.py` | Subagent settings — the consult budget and per-backend permission knobs. |
| `deeptutor/services/subagent/deepseek_harness.py` | DeepSeek Harness backend with SDK streaming and headless CLI fallback. |
| `deeptutor/services/subagent/grok.py` | Drive xAI's Grok CLI using its native ``streaming-json`` headless protocol. |
| `deeptutor/services/subagent/hermes.py` | Hermes Agent backend — drive ``hermes chat`` through its quiet contract. |
| `deeptutor/services/subagent/hermes_remote.py` | Connected Agents backend for a remote Hermes Agent gateway. |
| `deeptutor/services/subagent/hermes_remote_client.py` | Small authenticated HTTP/SSE client for a Hermes Agent gateway. |
| `deeptutor/services/subagent/hermes_remote_events.py` | Map Hermes gateway lifecycle events onto DeepTutor event channels. |
| `deeptutor/services/subagent/images.py` | Materialize image attachments to files so a subagent CLI can ingest them. |
| `deeptutor/services/subagent/kimi.py` | Kimi CLI backend — drive the local ``kimi`` CLI in headless print mode. |
| `deeptutor/services/subagent/models.py` | Backend option discovery — the synced model + reasoning-effort lists. |
| `deeptutor/services/subagent/openclaw.py` | OpenClaw backend — run one persistent Gateway-backed agent turn. |
| `deeptutor/services/subagent/opencode_family.py` | opencode-family backends — opencode and its fork MiMo-Code, over serve+SSE. |
| `deeptutor/services/subagent/opencode_server.py` | Managed ``opencode serve`` instances — one live server per (CLI, workdir). |
| `deeptutor/services/subagent/partner.py` | Partner backend — consult one of the user's own partners as a subagent. |
| `deeptutor/services/subagent/partner_group.py` | Bridge chat consultation to the native, approval-aware Group session. |
| `deeptutor/services/subagent/process.py` | Stream a child process's stdout/stderr line-by-line as it runs. |
| `deeptutor/services/subagent/registry.py` | Backend registry — the single place that knows which subagents exist. |
| `deeptutor/services/subagent/sessions.py` | Persistent subagent session ids — continuity across DeepTutor turns. |
| `deeptutor/services/subagent/types.py` | Value types for the subagent driver layer. |

## Interface

The facade exposes registered driver/model selection. Backend modules listed below implement concrete transport/auth/session formats, including Grok native streaming-json. Tool/capability layers decide when to consult agents; this package runs that decision.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `AntigravityBackend` (SubagentBackend) — [deeptutor/services/subagent/antigravity.py:AntigravityBackend]. Consult Google's Antigravity CLI (``agy``) as a subagent.
- `SubagentBackend` (ABC) — [deeptutor/services/subagent/base.py:SubagentBackend]. Drive one subagent through a local CLI, remote API, or Partner.
- `ClaudeCodeBackend` (SubagentBackend) — [deeptutor/services/subagent/claude_code.py:ClaudeCodeBackend].
- `load_cached_claude_models() -> tuple[list[dict[str, str]], str]` — [deeptutor/services/subagent/claude_models.py:load_cached_claude_models]. Return ``(models, fetched_at)`` from the cache, or ``([], "")`` if none.
- `async sync_claude_models() -> tuple[list[dict[str, str]], str]` — [deeptutor/services/subagent/claude_models.py:sync_claude_models]. Scrape ``/model`` live, cache the result, and return ``(models, fetched_at)``.
- `CodexBackend` (SubagentBackend) — [deeptutor/services/subagent/codex.py:CodexBackend].
- `BackendConfig` — [deeptutor/services/subagent/config.py:BackendConfig].
- `SubagentSettings` — [deeptutor/services/subagent/config.py:SubagentSettings].
- `default_backend_config(kind: str) -> BackendConfig` — [deeptutor/services/subagent/config.py:default_backend_config]. Backend-specific defaults without changing existing CLI permissions.
- `settings_from_dict(raw: Any) -> SubagentSettings` — [deeptutor/services/subagent/config.py:settings_from_dict]. Coerce an arbitrary payload (file contents or an API body) into settings.
- `load_subagent_settings() -> SubagentSettings` — [deeptutor/services/subagent/config.py:load_subagent_settings]. Read ``subagent.json``, falling back to defaults on any problem.
- `save_subagent_settings(settings: SubagentSettings) -> None` — [deeptutor/services/subagent/config.py:save_subagent_settings].
- `get_consult_budget() -> int` — [deeptutor/services/subagent/config.py:get_consult_budget].
- `DeepSeekHarnessBackend` (SubagentBackend) — [deeptutor/services/subagent/deepseek_harness.py:DeepSeekHarnessBackend].
- `GrokBackend` (SubagentBackend) — [deeptutor/services/subagent/grok.py:GrokBackend]. Consult a locally installed, authenticated xAI Grok CLI.
- `HermesBackend` (SubagentBackend) — [deeptutor/services/subagent/hermes.py:HermesBackend].
- `HermesRemoteBackend` (SubagentBackend) — [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend]. Drive the Hermes gateway's authenticated ``/v1/runs`` API.
- `HermesRemoteBackend.__init__(self, config: BackendConfig | None=None, *, transport: httpx.AsyncBaseTransport | None=None) -> None` — [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend.__init__].
- `HermesRemoteHTTPError` (Exception) — [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteHTTPError]. An HTTP response outside the successful range.
- `HermesRemoteHTTPError.__init__(self, status_code: int) -> None` — [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteHTTPError.__init__].
- `HermesRemoteProtocolError` (Exception) — [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteProtocolError]. A successful response did not follow the gateway JSON/SSE contract.
- `HermesRemoteProtocolError.__init__(self, code: str) -> None` — [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteProtocolError.__init__].
- `HermesRemoteClient` — [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteClient]. Own one authenticated connection pool to a Hermes gateway.
- `HermesRemoteClient.__init__(self, base_url: str, api_key: str, *, transport: httpx.AsyncBaseTransport | None=None) -> None` — [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteClient.__init__].
- `HermesRemoteEventMapper` — [deeptutor/services/subagent/hermes_remote_events.py:HermesRemoteEventMapper]. Translate one run's SSE events while preserving cumulative answer text.
- `HermesRemoteEventMapper.__init__(self, client: HermesRemoteClient, run_id: str, result: ConsultResult, emit: Any, *, auto_approve: bool) -> None` — [deeptutor/services/subagent/hermes_remote_events.py:HermesRemoteEventMapper.__init__].
- `materialize_images(attachments: list[Any], dest_dir: Path) -> list[str]` — [deeptutor/services/subagent/images.py:materialize_images]. Write each image attachment into *dest_dir*, returning the file paths.
- `KimiBackend` (SubagentBackend) — [deeptutor/services/subagent/kimi.py:KimiBackend].
- `ModelOption` — [deeptutor/services/subagent/models.py:ModelOption].
- `BackendOptions` — [deeptutor/services/subagent/models.py:BackendOptions].
- `async list_backend_options() -> list[BackendOptions]` — [deeptutor/services/subagent/models.py:list_backend_options]. Synced model/effort options for every backend (the /settings sync source).
- `async sync_backend_options(kind: str) -> BackendOptions` — [deeptutor/services/subagent/models.py:sync_backend_options]. Refresh and return one backend's options (the /settings "sync" action).
- `OpenClawBackend` (SubagentBackend) — [deeptutor/services/subagent/openclaw.py:OpenClawBackend].
- `OpencodeFamilyBackend` (SubagentBackend) — [deeptutor/services/subagent/opencode_family.py:OpencodeFamilyBackend]. Shared driver for the opencode lineage; subclasses name the CLI.
- `OpencodeBackend` (OpencodeFamilyBackend) — [deeptutor/services/subagent/opencode_family.py:OpencodeBackend].
- `MimoBackend` (OpencodeFamilyBackend) — [deeptutor/services/subagent/opencode_family.py:MimoBackend].
- `ServerHandle` — [deeptutor/services/subagent/opencode_server.py:ServerHandle]. One live ``<cli> serve`` process and how to talk to it.
- `async acquire_server(cli_command: str, *, cwd: str, env_prefix: str, username: str) -> ServerHandle` — [deeptutor/services/subagent/opencode_server.py:acquire_server]. A reachable server for this CLI + workdir — reused, or spawned fresh.
- `async shutdown_servers() -> None` — [deeptutor/services/subagent/opencode_server.py:shutdown_servers]. Terminate every managed server and wait briefly (tests, app shutdown).
- `PartnerBackend` (SubagentBackend) — [deeptutor/services/subagent/partner.py:PartnerBackend]. Consult one of the user's partners as a delegate, in-process.
- `PartnerGroupBackend` (PartnerBackend) — [deeptutor/services/subagent/partner_group.py:PartnerGroupBackend].
- `resolve_cli_command(cmd: Sequence[str], *, path: str | None=None) -> list[str]` — [deeptutor/services/subagent/process.py:resolve_cli_command]. Resolve ``cmd[0]`` to a full path via PATH/PATHEXT before spawning.
- `async stream_process_lines(cmd: Sequence[str], *, cwd: str | None=None, env: Mapping[str, str] | None=None) -> AsyncIterator[ProcessLine]` — [deeptutor/services/subagent/process.py:stream_process_lines]. Yield ``(channel, line)`` for each stdout/stderr line until the process exits.
- `not_found_detail(probe_text: str, fallback: str) -> str` — [deeptutor/services/subagent/process.py:not_found_detail]. What to show a reader when a CLI probe failed.
- `async probe_version(cmd: Sequence[str], *, timeout: float=8.0) -> tuple[bool, str]` — [deeptutor/services/subagent/process.py:probe_version]. Run a fast ``--version``-style probe; return ``(ok, stdout-or-error)``.
- `truncate_field(text: str) -> str` — [deeptutor/services/subagent/process.py:truncate_field]. Trim one trace field to :data:`MAX_FIELD_CHARS`, marking the cut.
- `compact_field(obj: Any) -> str` — [deeptutor/services/subagent/process.py:compact_field]. Render an arbitrary event value as one bounded, single-line string.
- `list_backend_kinds() -> list[str]` — [deeptutor/services/subagent/registry.py:list_backend_kinds]. Return the keys of the CLI/remote `_BACKENDS` registry (11 entries in this snapshot); Partner and Partner Group adapters are separate from this list.
- `get_backend(kind: str) -> SubagentBackend | None` — [deeptutor/services/subagent/registry.py:get_backend].
- `async detect_all() -> list[DetectResult]` — [deeptutor/services/subagent/registry.py:detect_all]. Probe local CLIs and configured remote backends.
- `session_key(chat_session_id: str, connection: str) -> str` — [deeptutor/services/subagent/sessions.py:session_key]. The registry key for one (chat session, connection) pair.
- `get_session(key: str) -> str | None` — [deeptutor/services/subagent/sessions.py:get_session]. The remembered backend session id for *key*, or None.
- `remember_session(key: str, session_id: str, *, kind: str='', cwd: str='') -> None` — [deeptutor/services/subagent/sessions.py:remember_session]. Persist the backend session id so the next turn resumes the same session.
- `forget_connection(connection: str) -> None` — [deeptutor/services/subagent/sessions.py:forget_connection]. Drop every remembered session for a connection (on disconnect).
- `SubagentEvent` — [deeptutor/services/subagent/types.py:SubagentEvent]. One native event captured from a subagent's streamed output.
- `ConsultResult` — [deeptutor/services/subagent/types.py:ConsultResult]. Outcome of one consult — one question put to the subagent.
- `DetectResult` — [deeptutor/services/subagent/types.py:DetectResult]. Whether a subagent backend is currently usable.


### Data shapes

- [deeptutor/services/subagent/config.py:BackendConfig]: `enabled: bool = True`; `model: str = ''`; `effort: str = ''`; `system_prompt: str = ''`; `permission_mode: str = 'bypassPermissions'`; `sandbox: str = 'workspace-write'`; `approval: str = 'never'`; `network_access: bool = False`; `ephemeral: bool = False`; `auto_approve: bool = True`; `thinking: bool = True`; `forward_images: bool = False`; `extra_args: list[str] = field(default_factory=list)`; `base_url: str = ''`; `api_key_env: str = 'DEEPTUTOR_HERMES_REMOTE_API_KEY'`; `profile: str = ''`; `idle_timeout_seconds: int = 600`.
- [deeptutor/services/subagent/config.py:SubagentSettings]: `consult_budget: int = DEFAULT_CONSULT_BUDGET`; `backends: dict[str, BackendConfig] = field(default_factory=dict)`.
- [deeptutor/services/subagent/grok.py:_StreamState]: `ended: bool = False`; `text: str = ''`; `text_index: int = 0`; `new_text_block: bool = True`; `tools: dict[str, dict[str, Any]] = field(default_factory=dict)`.
- [deeptutor/services/subagent/models.py:ModelOption]: `slug: str`; `display_name: str`; `default_effort: str = ''`; `efforts: list[str] = field(default_factory=list)`.
- [deeptutor/services/subagent/models.py:BackendOptions]: `kind: str`; `display_name: str`; `available: bool`; `version: str = ''`; `default_model: str = ''`; `models: list[ModelOption] = field(default_factory=list)`; `efforts: list[str] = field(default_factory=list)`; `allow_custom_model: bool = False`; `synced_at: str = ''`; `detail: str = ''`.
- [deeptutor/services/subagent/opencode_server.py:ServerHandle]: `base_url: str`; `username: str`; `password: str`; `process: asyncio.subprocess.Process`; `last_used: float = field(default_factory=time.monotonic)`.
- [deeptutor/services/subagent/types.py:SubagentEvent]: `kind: str`; `text: str = ''`; `raw: dict[str, Any] = field(default_factory=dict)`; `meta: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/subagent/types.py:ConsultResult]: `final_text: str = ''`; `session_id: str | None = None`; `success: bool = True`; `error: str = ''`; `event_count: int = 0`.
- [deeptutor/services/subagent/types.py:DetectResult]: `kind: str`; `display_name: str`; `available: bool`; `version: str = ''`; `detail: str = ''`.

### Registered backends and consultation protocol

| Kind | Label | Transport/discovery | Implementation |
| --- | --- | --- | --- |
| `antigravity` | Antigravity CLI | Local CLI; detectable | [deeptutor/services/subagent/antigravity.py:AntigravityBackend] |
| `claude_code` | Claude Code | Local CLI; detectable | [deeptutor/services/subagent/claude_code.py:ClaudeCodeBackend] |
| `codex` | Codex | Local CLI; detectable | [deeptutor/services/subagent/codex.py:CodexBackend] |
| `deepseek_harness` | DeepSeek Harness | Local CLI; detectable | [deeptutor/services/subagent/deepseek_harness.py:DeepSeekHarnessBackend] |
| `grok` | Grok CLI | Local CLI; detectable | [deeptutor/services/subagent/grok.py:GrokBackend] |
| `hermes` | Hermes Agent | Local CLI; detectable | [deeptutor/services/subagent/hermes.py:HermesBackend] |
| `hermes_remote` | Hermes Agent (remote) | Remote HTTP/SSE; detectable | [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend] |
| `kimi` | Kimi CLI | Local CLI; detectable | [deeptutor/services/subagent/kimi.py:KimiBackend] |
| `openclaw` | OpenClaw | Local CLI; detectable | [deeptutor/services/subagent/openclaw.py:OpenClawBackend] |
| `opencode` | opencode | Local CLI; detectable | [deeptutor/services/subagent/opencode_family.py:OpencodeBackend] |
| `mimo` | MiMo Code | Local CLI; detectable | [deeptutor/services/subagent/opencode_family.py:MimoBackend] |

These eleven entries are the literal registry instances, not every backend class in the package [deeptutor/services/subagent/registry.py:_BACKENDS]. Partner and Partner Group backends are separate in-process adapters selected by their connection flows and sit out machine-local discovery [deeptutor/services/subagent/partner.py:PartnerBackend], [deeptutor/services/subagent/partner_group.py:PartnerGroupBackend].

The common consult contract awaits every on_event callback for backpressure and returns a backend session id for the next consultation. It waits for backend completion rather than imposing a generic consultation timeout. Partner session_id is a Partner session key, minted once then retained against chat/connection identity, and access is rechecked each consult. Remote Hermes validates its capability contract, obtains the key from a validated environment-variable name, streams SSE and distinguishes unauthorized/unreachable/incompatible results [deeptutor/services/subagent/base.py:SubagentBackend.consult], [deeptutor/services/subagent/partner.py:PartnerBackend.consult], [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend.detect], [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend.consult].

### Additional caller-facing methods

- `async AntigravityBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/antigravity.py:AntigravityBackend.detect].
- `async AntigravityBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/antigravity.py:AntigravityBackend.consult].
- `async SubagentBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/base.py:SubagentBackend.detect].
- `async ClaudeCodeBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/claude_code.py:ClaudeCodeBackend.detect].
- `async ClaudeCodeBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/claude_code.py:ClaudeCodeBackend.consult].
- `async CodexBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/codex.py:CodexBackend.detect].
- `async CodexBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/codex.py:CodexBackend.consult].
- `async DeepSeekHarnessBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/deepseek_harness.py:DeepSeekHarnessBackend.detect].
- `async DeepSeekHarnessBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/deepseek_harness.py:DeepSeekHarnessBackend.consult].
- `async GrokBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/grok.py:GrokBackend.detect].
- `async GrokBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/grok.py:GrokBackend.consult].
- `async HermesBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/hermes.py:HermesBackend.detect].
- `async HermesBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/hermes.py:HermesBackend.consult].
- `async KimiBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/kimi.py:KimiBackend.detect].
- `async KimiBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/kimi.py:KimiBackend.consult].
- `async OpenClawBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/openclaw.py:OpenClawBackend.detect].
- `async OpenClawBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/openclaw.py:OpenClawBackend.consult].
- `async OpencodeFamilyBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/opencode_family.py:OpencodeFamilyBackend.detect].
- `async OpencodeFamilyBackend.consult(self, question: str, *, on_event: OnEvent, cwd: str | None=None, session_id: str | None=None, config: BackendConfig | None=None, images: list[str] | None=None, partner_id: str | None=None) -> ConsultResult` — [deeptutor/services/subagent/opencode_family.py:OpencodeFamilyBackend.consult].
- `async PartnerBackend.detect(self) -> DetectResult` — [deeptutor/services/subagent/partner.py:PartnerBackend.detect].
- `async PartnerGroupBackend.consult(self, question, *, on_event, cwd=None, session_id=None, config=None, images=None, partner_id=None) -> ConsultResult` — [deeptutor/services/subagent/partner_group.py:PartnerGroupBackend.consult].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.stream`, `deeptutor.multi_user.partner_access`, `deeptutor.services.partner_groups.manager`, `deeptutor.services.partners`, `deeptutor.services.path_service`, `deeptutor.services.storage`.
- Observed consumers (static absolute imports): `deeptutor/api/routers/partners.py`, `deeptutor/api/routers/subagents.py`, `deeptutor/capabilities/subagent/capability.py`, `deeptutor/capabilities/subagent/tools.py`.

## Invariants

- Backend registration and model options must agree; runtime driver lookup uses the registry.
- Backend session identifiers remain distinct from durable DeepTutor turn ids.
- Cancellation/process errors retain their connector boundary instead of making every process exit a successful answer.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(run_id, str) or not HermesRemoteBackend._valid_remote_id(run_id)` | `HermesRemoteProtocolError` — missing_run_id | [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend._run_id] |
| `if not isinstance(session_id, str) or not HermesRemoteBackend._valid_remote_id(session_id)` | `HermesRemoteProtocolError` — invalid_session_id | [deeptutor/services/subagent/hermes_remote.py:HermesRemoteBackend._result_session_id] |
| `except ValueError` | `HermesRemoteProtocolError` — invalid_base_url | [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteClient.validate_base_url] |
| `if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment` | `HermesRemoteProtocolError` — invalid_base_url | [deeptutor/services/subagent/hermes_remote_client.py:HermesRemoteClient.validate_base_url] |
| `if not sid` | `RuntimeError` — server created a session without an id | [deeptutor/services/subagent/opencode_family.py:OpencodeFamilyBackend._create_session] |
| `if listener in done` | `exc if exc else RuntimeError('event stream closed before attaching')` | [deeptutor/services/subagent/opencode_family.py:_wait_attached] |
| `if not handle.alive` | `RuntimeError` | [deeptutor/services/subagent/opencode_server.py:_wait_ready] |
| `except httpx.HTTPError; if time.monotonic() >= deadline` | `RuntimeError` — server did not become ready in time | [deeptutor/services/subagent/opencode_server.py:_wait_ready] |
| `if existing is not None and existing.task is not None; if asyncio.current_task().cancelling()` | `asyncio.CancelledError` | [deeptutor/services/subagent/partner.py:PartnerBackend.consult] |

## Side Effects

Spawns agent CLIs or HTTP connections, reads authorized auth state through dedicated services, streams output and retains backend sessions. Cleanup/cancellation affect external sessions; backend tools may write generated files.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/subagent`; use the repository test index to select integration coverage. No application tests were run.
