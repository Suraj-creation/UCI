# services/mcp

## Overview

MCP integrates deployment server configuration, connection lifecycle and deferred tools. The manager owns sessions/discovery; adapters translate remote definitions/results into the common tool protocol. Catalog and URL safety are distinct boundaries.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/mcp/__init__.py` | MCP integration: deployment-global server registry + deferred tool adapters. |
| `deeptutor/services/mcp/config.py` | MCP configuration ================= |
| `deeptutor/services/mcp/manager.py` | MCP connection manager ====================== |
| `deeptutor/services/mcp/network.py` | Network guards for remote MCP servers (SSRF protection). |
| `deeptutor/services/mcp/oauth.py` | OAuth 2.1 for MCP servers that require it. |
| `deeptutor/services/mcp/secrets.py` | Credentials for a user's own MCP servers. |
| `deeptutor/services/mcp/session_state.py` | Per-session deferred-tool state. |
| `deeptutor/services/mcp/user_config.py` | A user's own MCP servers. |
| `deeptutor/services/mcp/catalog/__init__.py` | The curated MCP catalog: one-click installable MCP services. |
| `deeptutor/services/mcp/catalog/loader.py` | Load, search and paginate the vendored MCP catalog. |
| `deeptutor/services/mcp/catalog/models.py` | Curated MCP catalog: the shape of one installable entry. |

### Shipped supporting assets

- `deeptutor/services/mcp/catalog/vendor/curated.json`.

## Interface

`MCPConnectionManager` opens/closes connections and serves tools; `MCPToolAdapter` wraps remote calls. `probe_server` checks a connection and `describe_connect_failure` renders errors. The curated catalog supplies install/configuration choices.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `MCPServerConfig` (BaseModel) — [deeptutor/services/mcp/config.py:MCPServerConfig]. One MCP server entry.
- `MCPConfig` (BaseModel) — [deeptutor/services/mcp/config.py:MCPConfig].
- `mcp_config_path() -> Path` — [deeptutor/services/mcp/config.py:mcp_config_path].
- `load_mcp_config() -> MCPConfig` — [deeptutor/services/mcp/config.py:load_mcp_config].
- `save_mcp_config(config: MCPConfig) -> None` — [deeptutor/services/mcp/config.py:save_mcp_config]. Persist the config atomically.
- `ConnectionLost` (RuntimeError) — [deeptutor/services/mcp/manager.py:ConnectionLost]. A server's connection task ended while one of its tools was in flight.
- `wrapped_tool_name(server: str, tool: str) -> str` — [deeptutor/services/mcp/manager.py:wrapped_tool_name]. ``mcp_<server>_<tool>`` with non-identifier characters sanitised.
- `MCPToolAdapter` (BaseTool) — [deeptutor/services/mcp/manager.py:MCPToolAdapter]. One MCP server tool exposed as a chat tool (deferred by default).
- `MCPToolAdapter.__init__(self, *, manager: 'MCPConnectionManager', server_name: str, original_name: str, description: str, input_schema: dict[str, Any] | None, tool_timeout: int, owner: str=SHARED_OWNER) -> None` — [deeptutor/services/mcp/manager.py:MCPToolAdapter.__init__].
- `async MCPToolAdapter.execute(self, **kwargs: Any) -> ToolResult` — [deeptutor/services/mcp/manager.py:MCPToolAdapter.execute].
- `MCPConnectionManager` — [deeptutor/services/mcp/manager.py:MCPConnectionManager]. Owns all MCP server connections; one instance per process.
- `MCPConnectionManager.__init__(self) -> None` — [deeptutor/services/mcp/manager.py:MCPConnectionManager.__init__].
- `async probe_server(cfg: MCPServerConfig, *, timeout: int=_CONNECT_TIMEOUT_S, owner: str=SHARED_OWNER) -> dict[str, Any]` — [deeptutor/services/mcp/manager.py:probe_server]. One-off connect + list_tools for a Test button.
- `describe_connect_failure(exc: BaseException) -> str` — [deeptutor/services/mcp/manager.py:describe_connect_failure]. A one-line reason a connection failed, with the real cause in it.
- `get_mcp_manager() -> MCPConnectionManager` — [deeptutor/services/mcp/manager.py:get_mcp_manager].
- `validate_mcp_url(url: str, *, strict: bool=False, trusted_origin: str | None=None) -> tuple[bool, str]` — [deeptutor/services/mcp/network.py:validate_mcp_url]. Validate a remote MCP server URL: scheme, hostname, resolved IPs.
- `async validate_mcp_url_async(url: str, *, strict: bool=False, trusted_origin: str | None=None) -> tuple[bool, str]` — [deeptutor/services/mcp/network.py:validate_mcp_url_async]. :func:`validate_mcp_url` off the event loop.
- `mcp_origin(url: str) -> str` — [deeptutor/services/mcp/network.py:mcp_origin].
- `approved_private_origin(url: str) -> str | None` — [deeptutor/services/mcp/network.py:approved_private_origin]. An admin-owned server approval grants only its exact scheme/host/port.
- `AuthorizationRequired` (RuntimeError) — [deeptutor/services/mcp/oauth.py:AuthorizationRequired]. This server needs a person to authorise it, and nobody is present.
- `AuthorizationRequired.__init__(self, server_name: str) -> None` — [deeptutor/services/mcp/oauth.py:AuthorizationRequired.__init__].
- `OAuthState` — [deeptutor/services/mcp/oauth.py:OAuthState]. What the UI needs to know about one server's authorization.
- `forget(owner_id: str, server: str) -> None` — [deeptutor/services/mcp/oauth.py:forget]. Drop this server's tokens and client registration.
- `oauth_state(owner_id: str, server: str) -> OAuthState` — [deeptutor/services/mcp/oauth.py:oauth_state]. Whether *server* is authorized for *owner_id*. Never returns a token.
- `OwnerTokenStorage` — [deeptutor/services/mcp/oauth.py:OwnerTokenStorage]. :class:`mcp.client.auth.TokenStorage` over one owner's secrets tree.
- `OwnerTokenStorage.__init__(self, owner_id: str, server: str) -> None` — [deeptutor/services/mcp/oauth.py:OwnerTokenStorage.__init__].
- `oauth_redirect_uri(origin: str='') -> str` — [deeptutor/services/mcp/oauth.py:oauth_redirect_uri]. The redirect URI to register and to expect the browser back on.
- `client_metadata(redirect_uri: str) -> 'Any'` — [deeptutor/services/mcp/oauth.py:client_metadata]. How DeepTutor registers itself with an authorization server.
- `build_auth(*, server_url: str, server_name: str, owner_id: str, redirect_uri: str, redirect_handler: Any=None, callback_handler: Any=None) -> 'httpx.Auth'` — [deeptutor/services/mcp/oauth.py:build_auth]. An ``httpx.Auth`` that authenticates MCP requests to *server_url*.
- `refusing_handlers(server_name: str) -> tuple[Any, Any]` — [deeptutor/services/mcp/oauth.py:refusing_handlers]. The handler pair a *non-interactive* caller gets.
- `async begin_authorization(*, server_url: str, server_name: str, owner_id: str, redirect_uri: str) -> str` — [deeptutor/services/mcp/oauth.py:begin_authorization]. Start a consent flow and return the URL to send the person to.
- `complete_authorization(state: str, code: str) -> bool` — [deeptutor/services/mcp/oauth.py:complete_authorization]. Hand a redirect's ``code`` to the flow that started it.
- `secret_reference(server: str, field: str) -> str` — [deeptutor/services/mcp/secrets.py:secret_reference]. The reference a config stores in place of a credential value.
- `store_secrets(owner_id: str, server: str, values: dict[str, str]) -> None` — [deeptutor/services/mcp/secrets.py:store_secrets]. Merge *values* into this server's stored credentials.
- `configured_fields(owner_id: str, server: str) -> set[str]` — [deeptutor/services/mcp/secrets.py:configured_fields]. Field names that have a stored value. Never returns the values.
- `delete_secrets(owner_id: str, server: str) -> None` — [deeptutor/services/mcp/secrets.py:delete_secrets].
- `resolve_references(owner_id: str, payload: Any) -> Any` — [deeptutor/services/mcp/secrets.py:resolve_references]. Return *payload* with every secret reference replaced by its value.
- `resolve_url_references(owner_id: str, url: str) -> str` — [deeptutor/services/mcp/secrets.py:resolve_url_references]. Resolve secret references that sit in a URL's query values.
- `load_loaded_tools(session_id: str) -> set[str]` — [deeptutor/services/mcp/session_state.py:load_loaded_tools].
- `record_loaded_tools(session_id: str, names: set[str]) -> None` — [deeptutor/services/mcp/session_state.py:record_loaded_tools].
- `UserMcpError` (ValueError) — [deeptutor/services/mcp/user_config.py:UserMcpError]. A user-supplied server definition that must be refused with a reason.
- `UserMcpError.__init__(self, code: str, message: str) -> None` — [deeptutor/services/mcp/user_config.py:UserMcpError.__init__].
- `RejectedServer` — [deeptutor/services/mcp/user_config.py:RejectedServer]. A stored entry that will not be connected, and why.
- `user_mcp_path(owner_id: str) -> Path` — [deeptutor/services/mcp/user_config.py:user_mcp_path].
- `load_user_mcp_config(owner_id: str) -> tuple[MCPConfig, list[RejectedServer]]` — [deeptutor/services/mcp/user_config.py:load_user_mcp_config]. Read *owner_id*'s servers, dropping any that must not be connected.
- `save_user_server(owner_id: str, name: str, cfg: MCPServerConfig) -> MCPConfig` — [deeptutor/services/mcp/user_config.py:save_user_server]. Upsert one server. Read-modify-write, so a save cannot drop the others.
- `delete_user_server(owner_id: str, name: str) -> MCPConfig` — [deeptutor/services/mcp/user_config.py:delete_user_server].
- `assert_name_available(name: str, *, shared_names: set[str]) -> None` — [deeptutor/services/mcp/user_config.py:assert_name_available]. Refuse a name that collides with a deployment server, rather than resolving it.
- `CatalogPage` (NamedTuple) — [deeptutor/services/mcp/catalog/loader.py:CatalogPage].
- `load_catalog() -> tuple[McpCatalogEntry, ...]` — [deeptutor/services/mcp/catalog/loader.py:load_catalog]. Every valid vendored entry, in stable display order.
- `reset_catalog_cache() -> None` — [deeptutor/services/mcp/catalog/loader.py:reset_catalog_cache]. Drop the parsed catalog; for tests that swap the vendored file.
- `get_entry(entry_id: str) -> McpCatalogEntry | None` — [deeptutor/services/mcp/catalog/loader.py:get_entry].
- `category_counts(*, q: str='', tier: str='', self_service_only: bool=False) -> dict[str, int]` — [deeptutor/services/mcp/catalog/loader.py:category_counts]. Match count per category under the *same* filters as the listing.
- `search_catalog(*, q: str='', category: str='', tier: str='', cursor: str='', limit: int=DEFAULT_PAGE_SIZE, self_service_only: bool=False) -> CatalogPage` — [deeptutor/services/mcp/catalog/loader.py:search_catalog]. Filter the catalog and return one page of it.
- `normalize_transport(value: str) -> Transport` — [deeptutor/services/mcp/catalog/models.py:normalize_transport]. Canonicalise a transport spelling; raise on anything unknown.
- `localized_text(texts: dict[str, str], lang: str='en') -> str` — [deeptutor/services/mcp/catalog/models.py:localized_text]. Pick *lang* from an i18n map, degrading to base language then English.
- `CredentialField` — [deeptutor/services/mcp/catalog/models.py:CredentialField]. One value the installer must supply, and where it has to end up.
- `McpCatalogEntry` — [deeptutor/services/mcp/catalog/models.py:McpCatalogEntry]. One installable service in the store.
- `BuiltServer` (NamedTuple) — [deeptutor/services/mcp/catalog/models.py:BuiltServer]. A ready-to-persist config plus the credential values to store beside it.
- `build_server_config(entry: McpCatalogEntry, values: dict[str, str]) -> BuiltServer` — [deeptutor/services/mcp/catalog/models.py:build_server_config]. Materialise *entry* into a server config, injecting *values* at their targets.


### Data shapes

- [deeptutor/services/mcp/manager.py:_ServerConnection]: `name: str`; `config: MCPServerConfig`; `signature: str`; `owner: str = SHARED_OWNER`; `status: str = 'connecting'`; `error: str = ''`; `adapters: list[MCPToolAdapter] = field(default_factory=list)`; `session: Any = None`; `task: asyncio.Task | None = None`; `shutdown: asyncio.Event = field(default_factory=asyncio.Event)`; `retry_at: float = 0.0`; `retry_delay: float = _RETRY_BACKOFF_START_S`.
- [deeptutor/services/mcp/oauth.py:OAuthState]: `authorized: bool`; `scope: str = ''`.
- [deeptutor/services/mcp/oauth.py:_PendingFlow]: `owner_id: str`; `server: str`; `result: 'asyncio.Future[tuple[str, str | None]]'`; `authorize_url: str = ''`; `task: 'asyncio.Task[None] | None' = None`.
- [deeptutor/services/mcp/user_config.py:RejectedServer]: `name: str`; `reason: str`.
- [deeptutor/services/mcp/catalog/models.py:CredentialField]: `key: str`; `label_i18n: dict[str, str]`; `target: tuple[CredentialTarget, str]`; `secret: bool = True`; `required: bool = True`; `placeholder: str = ''`; `value_template: str = '{value}'`.
- [deeptutor/services/mcp/catalog/models.py:McpCatalogEntry]: `id: str`; `display_name: str`; `description_i18n: dict[str, str]`; `category: CatalogCategory`; `tier: CatalogTier`; `transport: Transport`; `server_template: MCPServerConfig`; `fields: tuple[CredentialField, ...] = ()`; `homepage: str = ''`; `docs_url: str = ''`; `requires_i18n: dict[str, str] = field(default_factory=dict)`; `logo_url: str = ''`; `trust: CatalogTrust = 'verified'`; `self_service: bool = True`.


### Configuration and trust boundaries

Deployment registry is admin settings/mcp.json; user-owned servers reuse MCPServerConfig in a separate store. Transport type resolves explicit type, then command→stdio, URL /sse→sse, otherwise streamableHttp. Tool blocklists take precedence over allowlists, and empty allowlist defaults to wildcard. Connection fingerprints exclude catalog provenance so stamping metadata does not reconnect a live server. Malformed/missing config loads empty; saves fsync and replace a temporary file [deeptutor/services/mcp/config.py:MCPServerConfig.resolved_type], [deeptutor/services/mcp/config.py:MCPServerConfig.tool_allowed], [deeptutor/services/mcp/config.py:MCPServerConfig.connection_signature], [deeptutor/services/mcp/config.py:load_mcp_config], [deeptutor/services/mcp/config.py:save_mcp_config].

Deployment endpoints allow legitimate local/LAN servers but block metadata/link-local ranges. Strict self-service validation additionally blocks loopback/private ranges; only exact admin-approved scheme/host/port origins can admit RFC1918, while metadata/loopback stay blocked. Validation resolves all addresses again at connect time; async validation moves blocking DNS off the loop [deeptutor/services/mcp/network.py:validate_mcp_url], [deeptutor/services/mcp/network.py:approved_private_origin], [deeptutor/services/mcp/network.py:validate_mcp_url_async].

### Additional caller-facing methods

- `async MCPConnectionManager.reload(self) -> None` — [deeptutor/services/mcp/manager.py:MCPConnectionManager.reload].
- `MCPConnectionManager.status(self, owner: str=SHARED_OWNER) -> list[dict[str, Any]]` — [deeptutor/services/mcp/manager.py:MCPConnectionManager.status].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.tool_protocol`, `deeptutor.multi_user.paths`, `deeptutor.runtime.registry.tool_registry`, `deeptutor.services.path_service`.
- Observed consumers (static absolute imports): `deeptutor/api/main.py`, `deeptutor/api/routers/mcp_settings.py`, `deeptutor/api/routers/space_mcp.py`, `deeptutor/api/utils/tool_options.py`, `deeptutor/capabilities/mastery/pipeline.py`, `deeptutor/runtime/providers/view.py`, `deeptutor/runtime/registry/deferred_tools.py`, `deeptutor/services/research/primitives.py`, `deeptutor/services/workspace/resources.py`, `deeptutor/services/rag/pipelines/weknora/client.py`, `deeptutor/services/rag/pipelines/weknora/probe.py`.

## Invariants

- Wrapped tool names retain server identity [deeptutor/services/mcp/manager.py:wrapped_tool_name].
- Connection loss has a separate `ConnectionLost` failure [deeptutor/services/mcp/manager.py:ConnectionLost].
- Remote endpoint validation includes DNS/IP checks [deeptutor/services/mcp/network.py:validate_mcp_url_async].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not _SERVER_NAME_RE.match(name)` | `ValueError` | [deeptutor/services/mcp/config.py:MCPConfig._validate_names] |
| `if transport == 'stdio'; if self_service` | `ValueError` — stdio MCP servers are administrator-only | [deeptutor/services/mcp/manager.py:MCPConnectionManager._open_transport] |
| `if self_service and cfg.allow_private_network and (trusted_origin is None)` | `ValueError` — Private-network MCP origin is not approved by an administrator | [deeptutor/services/mcp/manager.py:MCPConnectionManager._open_transport] |
| `if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password` | `ValueError` — A trusted MCP origin must be an http(s) server without embedded credentials | [deeptutor/services/mcp/network.py:mcp_origin] |
| `if not _SAFE_NAME_RE.match(server)` | `ValueError` | [deeptutor/services/mcp/oauth.py:_store_path] |
| `if not _SAFE_NAME_RE.match(server)` | `ValueError` | [deeptutor/services/mcp/secrets.py:_secrets_file] |
| `if name not in stored.servers and len(stored.servers) >= MAX_SERVERS_PER_OWNER` | `UserMcpError` — mcp.too_many_servers | [deeptutor/services/mcp/user_config.py:save_user_server] |
| `if name in shared_names` | `UserMcpError` — mcp.name_reserved | [deeptutor/services/mcp/user_config.py:assert_name_available] |
| `if not isinstance(row, dict)` | `TypeError` — entry must be an object | [deeptutor/services/mcp/catalog/loader.py:_parse_entry] |
| `if not isinstance(server, dict)` | `TypeError` — entry needs a server template object | [deeptutor/services/mcp/catalog/loader.py:_parse_entry] |
| `if normalized is None` | `ValueError` | [deeptutor/services/mcp/catalog/models.py:normalize_transport] |
| `if not self.key.strip()` | `ValueError` — Credential field key must not be empty | [deeptutor/services/mcp/catalog/models.py:CredentialField.__post_init__] |

## Side Effects

Starts MCP subprocess/SSE/HTTP transports, connects remote sessions, discovers and calls tools, and retains process connections. Registry changes persist configuration. Remote tool calls may cause their own external mutations.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/mcp`. This command was not run for this documentation task.
