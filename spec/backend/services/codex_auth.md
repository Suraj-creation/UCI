# services/codex_auth

## Overview

Independent Codex OAuth coordinates owner-private login/callback/storage, token refresh, account/model discovery and managed catalog reconciliation. It does not borrow another application's login store.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/codex_auth/__init__.py` | Independent OpenAI Codex OAuth support for DeepTutor. |
| `deeptutor/services/codex_auth/catalog.py` | Account-scoped live model catalog for Codex OAuth. |
| `deeptutor/services/codex_auth/client_version.py` | Read only the official CLI package metadata, never CLI code or OAuth state. |
| `deeptutor/services/codex_auth/constants.py` | Audited OpenAI Codex compatibility constants. |
| `deeptutor/services/codex_auth/contracts.py` | Data contracts shared by the independent Codex OAuth components. |
| `deeptutor/services/codex_auth/oauth.py` | PKCE, loopback callback, and HTTP operations for Codex OAuth. |
| `deeptutor/services/codex_auth/service.py` | Codex OAuth orchestration and managed model-catalog integration. |
| `deeptutor/services/codex_auth/storage.py` | Private, generation-safe storage for DeepTutor Codex credentials. |

## Interface

CodexOAuthService owns auth/status/catalog lifecycle. Callback parse/delivery and SSH forwarding are explicit boundaries. CatalogSyncResult and reconciliation helpers distinguish managed Codex entries from unrelated profiles.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `parse_models_response(payload: Mapping[str, Any]) -> tuple[CodexModel, ...]` — [deeptutor/services/codex_auth/catalog.py:parse_models_response].
- `CodexModelCatalog` — [deeptutor/services/codex_auth/catalog.py:CodexModelCatalog].
- `CodexModelCatalog.__init__(self, store: CodexCredentialStore, *, http: httpx.AsyncClient, version_http: httpx.AsyncClient | None=None, clock: Callable[[], float]=time.time) -> None` — [deeptutor/services/codex_auth/catalog.py:CodexModelCatalog.__init__].
- `async CodexModelCatalog.get(self, credentials: CodexCredentials, force: bool) -> CatalogSnapshot` — [deeptutor/services/codex_auth/catalog.py:CodexModelCatalog.get]. Read the account catalog; discover CLI metadata only on explicit refresh.
- `async latest_client_version(http: httpx.AsyncClient | None=None) -> str | None` — [deeptutor/services/codex_auth/client_version.py:latest_client_version]. Return a validated stable version, or None when discovery is unavailable.
- `normalize_codex_reasoning_levels(model_slug: str, levels: Iterable[str]) -> tuple[str, ...]` — [deeptutor/services/codex_auth/contracts.py:normalize_codex_reasoning_levels]. Apply the provider compatibility contract to live and stored catalogs.
- `CodexAuthError` (RuntimeError) — [deeptutor/services/codex_auth/contracts.py:CodexAuthError]. An OAuth error whose string form is safe to expose to a user.
- `CodexAuthError.__init__(self, code: str, public_message: str, http_status: int=400) -> None` — [deeptutor/services/codex_auth/contracts.py:CodexAuthError.__init__].
- `TokenClaims` — [deeptutor/services/codex_auth/contracts.py:TokenClaims].
- `CodexCredentials` — [deeptutor/services/codex_auth/contracts.py:CodexCredentials].
- `CodexToken` — [deeptutor/services/codex_auth/contracts.py:CodexToken].
- `CodexModel` — [deeptutor/services/codex_auth/contracts.py:CodexModel].
- `CatalogSnapshot` — [deeptutor/services/codex_auth/contracts.py:CatalogSnapshot]. A catalog plus account-bound version history, retained after auth invalidation.
- `decode_codex_jwt(token: str) -> TokenClaims` — [deeptutor/services/codex_auth/contracts.py:decode_codex_jwt]. Decode the minimal unverified claims needed after a trusted TLS exchange.
- `PkceCodes` — [deeptutor/services/codex_auth/oauth.py:PkceCodes].
- `OAuthCallbackResult` — [deeptutor/services/codex_auth/oauth.py:OAuthCallbackResult].
- `oauth_state_matches(value: str | None, expected: str) -> bool` — [deeptutor/services/codex_auth/oauth.py:oauth_state_matches].
- `generate_pkce() -> PkceCodes` — [deeptutor/services/codex_auth/oauth.py:generate_pkce].
- `build_authorize_url(*, redirect_uri: str, state: str, pkce: PkceCodes) -> str` — [deeptutor/services/codex_auth/oauth.py:build_authorize_url].
- `LoopbackCallback` — [deeptutor/services/codex_auth/oauth.py:LoopbackCallback]. A one-shot OAuth callback listener bound only to loopback addresses.
- `LoopbackCallback.__init__(self, server: asyncio.AbstractServer, result: asyncio.Future[OAuthCallbackResult], port: int) -> None` — [deeptutor/services/codex_auth/oauth.py:LoopbackCallback.__init__].
- `async LoopbackCallback.start(cls, ports: Iterable[int], expected_state: str | None=None) -> LoopbackCallback` — [deeptutor/services/codex_auth/oauth.py:LoopbackCallback.start].
- `CodexOAuthClient` — [deeptutor/services/codex_auth/oauth.py:CodexOAuthClient]. HTTP client for the audited Codex OAuth token endpoints.
- `CodexOAuthClient.__init__(self, http: httpx.AsyncClient) -> None` — [deeptutor/services/codex_auth/oauth.py:CodexOAuthClient.__init__].
- `CatalogSyncResult` — [deeptutor/services/codex_auth/service.py:CatalogSyncResult].
- `parse_oauth_callback_url(raw: str, expected_redirect_uri: str) -> tuple[str | None, str | None, str | None]` — [deeptutor/services/codex_auth/service.py:parse_oauth_callback_url]. Read ``code`` / ``state`` / ``error`` out of a pasted callback address.
- `ssh_forward_command(callback_port: int, forward_port: int) -> str` — [deeptutor/services/codex_auth/service.py:ssh_forward_command].
- `codex_model_id(slug: str) -> str` — [deeptutor/services/codex_auth/service.py:codex_model_id].
- `reconcile_codex_catalog_update(current_catalog: Mapping[str, Any], proposed_catalog: Mapping[str, Any]) -> dict[str, Any]` — [deeptutor/services/codex_auth/service.py:reconcile_codex_catalog_update]. Keep provider-owned Codex metadata authoritative on catalog writes.
- `sync_codex_catalog(catalog_service: ModelCatalogService, snapshot: CatalogSnapshot, *, account_id: str | None=None) -> CatalogSyncResult` — [deeptutor/services/codex_auth/service.py:sync_codex_catalog]. Publish the managed Codex profile into the shared model catalog.
- `remove_codex_catalog(catalog_service: ModelCatalogService) -> dict[str, Any]` — [deeptutor/services/codex_auth/service.py:remove_codex_catalog]. Drop the managed Codex profile and never leave a dangling selection.
- `CodexOAuthService` — [deeptutor/services/codex_auth/service.py:CodexOAuthService]. Coordinate independent Codex login, refresh, catalog sync, and logout.
- `CodexOAuthService.__init__(self, store: CodexCredentialStore, catalog: CodexModelCatalog, model_catalog: ModelCatalogService, *, oauth_client: CodexOAuthClient | None=None, callback_factory: Callable[[str], Awaitable[Any]] | None=None, clock: Callable[[], float]=time.time, callback_forward_port: int=3782) -> None` — [deeptutor/services/codex_auth/service.py:CodexOAuthService.__init__].
- `get_codex_oauth_service() -> CodexOAuthService` — [deeptutor/services/codex_auth/service.py:get_codex_oauth_service].
- `async deliver_codex_oauth_callback(code: str | None, state: str | None, error: str | None) -> None` — [deeptutor/services/codex_auth/service.py:deliver_codex_oauth_callback]. Hand a browser OAuth callback to whichever login is awaiting it.
- `CodexCredentialStore` — [deeptutor/services/codex_auth/storage.py:CodexCredentialStore]. Store credentials only below DeepTutor's explicitly supplied user root.
- `CodexCredentialStore.__init__(self, user_root: Path) -> None` — [deeptutor/services/codex_auth/storage.py:CodexCredentialStore.__init__].


### Data shapes

- [deeptutor/services/codex_auth/contracts.py:TokenClaims]: `expires_at: int | None`; `account_id: str | None`.
- [deeptutor/services/codex_auth/contracts.py:CodexCredentials]: `schema_version: int`; `access_token: str = field(repr=False)`; `refresh_token: str = field(repr=False)`; `id_token: str = field(repr=False)`; `account_id: str`; `expires_at: int`; `generation: int`.
- [deeptutor/services/codex_auth/contracts.py:CodexToken]: `access_token: str = field(repr=False)`; `account_id: str`; `expires_at: int`; `generation: int`.
- [deeptutor/services/codex_auth/contracts.py:CodexModel]: `slug: str`; `display_name: str`; `priority: int`; `visibility: str`; `default_reasoning_level: str | None`; `supported_reasoning_levels: tuple[str, ...]`; `supports_reasoning_summary: bool`; `supports_parallel_tool_calls: bool`; `use_responses_lite: bool`; `context_window: int | None = None`; `max_context_window: int | None = None`.
- [deeptutor/services/codex_auth/contracts.py:CatalogSnapshot]: `models: tuple[CodexModel, ...]`; `source: CatalogSource`; `fetched_at: int`; `etag: str | None`; `generation: int`; `account_hash: str`; `client_version: str | None = None`; `models_valid: bool = True`.
- [deeptutor/services/codex_auth/oauth.py:PkceCodes]: `verifier: str`; `challenge: str`.
- [deeptutor/services/codex_auth/oauth.py:OAuthCallbackResult]: `code: str | None`; `state: str | None`; `error: str | None`.
- [deeptutor/services/codex_auth/service.py:CatalogSyncResult]: `catalog: dict[str, Any]`; `activated: bool`.
- [deeptutor/services/codex_auth/service.py:_LoginOperation]: `operation_id: str`; `state_secret: str`; `pkce: PkceCodes`; `callback: Any`; `redirect_uri: str`; `authorize_url: str`; `deadline: float`; `expected_generation: int`; `operation_state: str = 'waiting'`; `error_code: str | None = None`; `activated: bool = False`; `task: asyncio.Task[None] | None = None`.

### Additional caller-facing methods

- `async CodexOAuthService.logout(self) -> dict[str, Any]` — [deeptutor/services/codex_auth/service.py:CodexOAuthService.logout].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.paths`, `deeptutor.multi_user.personal_models`, `deeptutor.services.config.model_catalog`, `deeptutor.services.config.runtime_settings`.
- Observed consumers (static absolute imports): `deeptutor_cli/provider_cmd.py`, `deeptutor/multi_user/personal_models.py`, `deeptutor/services/github_copilot_storage.py`, `deeptutor/api/routers/auth.py`, `deeptutor/api/routers/settings.py`, `deeptutor/runtime/agentic/client.py`, `deeptutor/services/llm/provider_core/openai_codex_provider.py`.

## Invariants

- Callback/model identifiers pass normalization [deeptutor/services/codex_auth/service.py:parse_oauth_callback_url], [deeptutor/services/codex_auth/service.py:codex_model_id].
- Receiving a token and syncing catalog entries are separate lifecycle operations.
- Owner-private integration storage is authoritative; LLM execution belongs to provider adapters.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(raw_models, list)` | `CodexAuthError` — catalog_invalid | [deeptutor/services/codex_auth/catalog.py:parse_models_response] |
| `if len(raw_models) > CODEX_MAX_MODELS` | `CodexAuthError` — catalog_too_large | [deeptutor/services/codex_auth/catalog.py:parse_models_response] |
| `except (KeyError, TypeError, ValueError)` | `CodexAuthError` — credential_corrupt | [deeptutor/services/codex_auth/contracts.py:CodexCredentials.from_dict] |
| `if not isinstance(reasoning_levels, list)` | `TypeError` | [deeptutor/services/codex_auth/contracts.py:CodexModel.from_dict] |
| `if server is None or not server.sockets` | `CodexAuthError` — callback_unavailable | [deeptutor/services/codex_auth/oauth.py:LoopbackCallback.start] |
| `if not self._accepting or self._result.done()` | `CodexAuthError` — login_not_active | [deeptutor/services/codex_auth/oauth.py:LoopbackCallback.submit] |
| `except ValueError` | `_fail` — That does not look like a callback address. | [deeptutor/services/codex_auth/service.py:parse_oauth_callback_url] |
| `if not pasted.scheme or not pasted.netloc` | `_fail` — Paste the whole address, including http://. | [deeptutor/services/codex_auth/service.py:parse_oauth_callback_url] |
| `if path.is_symlink() or _is_reparse_point(path)` | `_unsafe_path` | [deeptutor/services/codex_auth/storage.py:_assert_safe_directory] |
| `if path.exists() and (not path.is_dir())` | `_unsafe_path` | [deeptutor/services/codex_auth/storage.py:_assert_safe_directory] |

## Side Effects

Starts browser/device/callback flows, performs token/account/model requests, writes private credential state and updates managed catalog entries. No stored credential contents were inspected in this analysis.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/codex_auth`. This command was not run for this documentation task.

## Companion inspection

`inspect_profile_matches_current_account(profile)` checks a managed personal model against the current owner's account binding without constructing an OAuth client. It validates the lexical ancestry of the protected store before reading. An existing protected store takes precedence, including after sign-out. A safe legacy-only store can supply the binding while relocation is unsettled. The reader checks protected precedence and the settled marker again after the legacy read.

`CodexCredentialStore.inspect_current_account_id()` reads the generation, parses the local credential record with the existing validator, then checks the generation again. A missing state file retains the native generation-zero semantics. The reader accepts a stable, matching generation and returns only its account ID to the internal binding check. It does not acquire a writable file lock or create, relocate, chmod or refresh a store. The check samples the existing atomic writer protocol and supplies local configuration evidence for the current read.
