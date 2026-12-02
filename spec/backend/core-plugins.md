# Plugin manifests, lifecycle and worker boundary

## Overview

Plugins separate declarative manifests, installation/registry state, entry-point discovery, permissions, and isolated worker execution. Runtime adapters turn enabled extension records into tools or turn capabilities; plugin HTTP dispatch remains owned by the API contracts.

On Windows, the plugin installer and worker subprocesses inherit `SystemRoot` so Python can load the operating system components they use.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/plugins/__init__.py](../../deeptutor/plugins/__init__.py) | AVEN plugin package — entry-point discovery lives in ``loader``. |
| [deeptutor/plugins/catalog.json](../../deeptutor/plugins/catalog.json) | Localized prompt or instruction resource. |
| [deeptutor/plugins/catalog.py](../../deeptutor/plugins/catalog.py) | Read and search AVEN's vendored official plugin catalog. |
| [deeptutor/plugins/distribution.py](../../deeptutor/plugins/distribution.py) | Download and install reviewed catalog artifact pins. |
| [deeptutor/plugins/entry_points.py](../../deeptutor/plugins/entry_points.py) | Load an entry-point group without letting one bad plugin take the app down. |
| [deeptutor/plugins/frontend.py](../../deeptutor/plugins/frontend.py) | Validated static frontend page contracts for managed plugins. |
| [deeptutor/plugins/lifecycle.py](../../deeptutor/plugins/lifecycle.py) | Local plugin package lifecycle with isolated environments and rollback. |
| [deeptutor/plugins/loader.py](../../deeptutor/plugins/loader.py) | Neutral plugin discovery for AVEN. |
| [deeptutor/plugins/manifest.py](../../deeptutor/plugins/manifest.py) | Validation model for ``deeptutor.plugin.json``. |
| [deeptutor/plugins/registry.py](../../deeptutor/plugins/registry.py) | Read-only plugin discovery and local enablement state. |
| [deeptutor/plugins/runtime.py](../../deeptutor/plugins/runtime.py) | Typed runtime adapters for managed plugin worker packages. |
| [deeptutor/plugins/transactions.py](../../deeptutor/plugins/transactions.py) | Nonblocking process ownership for plugin lifecycle/state transactions. |

## Interface

- `class CatalogValidationError(ValueError)` [deeptutor/plugins/catalog.py:CatalogValidationError] — Raised when a catalog row cannot be modeled.
- `class CatalogResolutionError(ValueError)` [deeptutor/plugins/catalog.py:CatalogResolutionError] — Raised when a reviewed catalog version cannot be selected.
- `class CatalogArtifact()` [deeptutor/plugins/catalog.py:CatalogArtifact].
- `class CatalogEntry()` [deeptutor/plugins/catalog.py:CatalogEntry].
- `load_catalog(path: Path=CATALOG_PATH) -> tuple[CatalogEntry, ...]` [deeptutor/plugins/catalog.py:load_catalog] — Return every valid non-hidden catalog row in deterministic ID order.
- `reset_catalog_cache() -> None` [deeptutor/plugins/catalog.py:reset_catalog_cache].
- `search_catalog(query: str='', *, path: Path=CATALOG_PATH) -> tuple[CatalogEntry, ...]` [deeptutor/plugins/catalog.py:search_catalog].
- `get_catalog_entry(entry_id: str, *, path: Path=CATALOG_PATH) -> CatalogEntry | None` [deeptutor/plugins/catalog.py:get_catalog_entry].
- `resolve_catalog_entry(plugin_id: str, version: str='latest', *, allow_deprecated: bool=False, allow_prerelease: bool=False, path: Path=CATALOG_PATH) -> CatalogEntry` [deeptutor/plugins/catalog.py:resolve_catalog_entry] — Resolve one browsable catalog row without consulting remote state.
- `parse_catalog_entry(raw: Any, *, schema_version: str=CATALOG_SCHEMA_VERSION) -> CatalogEntry` [deeptutor/plugins/catalog.py:parse_catalog_entry].
- `class PluginDistributionError(ValueError)` [deeptutor/plugins/distribution.py:PluginDistributionError] — Raised when a reviewed artifact cannot be downloaded safely.
- `class CatalogDownloadResult()` [deeptutor/plugins/distribution.py:CatalogDownloadResult].
- `class CatalogInstallResult()` [deeptutor/plugins/distribution.py:CatalogInstallResult].
- `class CatalogArtifactDownloader()` [deeptutor/plugins/distribution.py:CatalogArtifactDownloader] — Stream a catalog-pinned wheel into a temporary local file.
- `class CatalogInstallManager()` [deeptutor/plugins/distribution.py:CatalogInstallManager] — Resolve a reviewed row, download its exact wheel, then run local lifecycle.
- `load_entry_point_group(group: str, coerce: Callable[[str, Any], T | None], *, log: logging.Logger | None=None) -> list[T]` [deeptutor/plugins/entry_points.py:load_entry_point_group] — Return every ``group`` entry point that imports and coerces cleanly. ``coerce`` receives ``(entry_point_name, loaded_object)`` and returns the value to keep, or ``None`` to reject it — a rejection is the coercer's own judgement, so it is expected to say why. Anything raised while importing or coe...
- `class FrontendPageError(ValueError)` [deeptutor/plugins/frontend.py:FrontendPageError] — Raised when a packaged frontend page is invalid or unsafe.
- `class FrontendPageManifest()` [deeptutor/plugins/frontend.py:FrontendPageManifest].
- `parse_frontend_page_manifest(raw: Any) -> FrontendPageManifest` [deeptutor/plugins/frontend.py:parse_frontend_page_manifest].
- `load_frontend_page_manifest(path: Path) -> FrontendPageManifest` [deeptutor/plugins/frontend.py:load_frontend_page_manifest].
- `resolve_frontend_page_asset(page: FrontendPageManifest, package_root: Path, requested: str) -> Path` [deeptutor/plugins/frontend.py:resolve_frontend_page_asset].
- `class PluginLifecycleError(ValueError)` [deeptutor/plugins/lifecycle.py:PluginLifecycleError] — Raised when a package cannot be installed, upgraded, or rolled back.
- `class LifecycleResult()` [deeptutor/plugins/lifecycle.py:LifecycleResult].
- `class PluginLifecycleManager()` [deeptutor/plugins/lifecycle.py:PluginLifecycleManager] — Install wheel packages without importing plugin code into this process. Manifest dependencies are an explicit, isolated closure. They are installed with ``--no-deps`` so pip cannot silently mutate the host environment or resolve a different transitive graph later.
- `class PluginManifest()` [deeptutor/plugins/loader.py:PluginManifest] — Static metadata for a discovered plugin.
- `discover_plugins() -> list[PluginManifest]` [deeptutor/plugins/loader.py:discover_plugins] — Discover plugins registered via ``deeptutor.plugins`` entry points.
- `load_plugin_capability(manifest: PluginManifest) -> TurnCapability | None` [deeptutor/plugins/loader.py:load_plugin_capability] — Instantiate a capability plugin from *manifest*, or return ``None``.
- `class ManifestValidationError(ValueError)` [deeptutor/plugins/manifest.py:ManifestValidationError] — Raised when a plugin manifest cannot be modeled.
- `class PluginCompatibility()` [deeptutor/plugins/manifest.py:PluginCompatibility].
- `class PluginPermissions()` [deeptutor/plugins/manifest.py:PluginPermissions].
- `class PluginExtension()` [deeptutor/plugins/manifest.py:PluginExtension].
- `class PluginManifestData()` [deeptutor/plugins/manifest.py:PluginManifestData].
- `parse_manifest(raw: Mapping[str, Any] | None) -> PluginManifestData` [deeptutor/plugins/manifest.py:parse_manifest] — Validate and normalize one root manifest. Unknown top-level fields are rejected rather than silently ignored. This is the compatibility contract third-party packages will build against, so a typo such as ``entryPoints`` must fail during review instead of changing behavior between AVEN releases.
- `version_matches(version: Version, requirement: str | SpecifierSet) -> bool` [deeptutor/plugins/manifest.py:version_matches].
- `is_sha256(value: str) -> bool` [deeptutor/plugins/manifest.py:is_sha256].
- `permission_digest(permissions: PluginPermissions) -> str` [deeptutor/plugins/manifest.py:permission_digest] — Return a stable digest of the exact permission grant a user approved.
- `approval_digest(manifest: PluginManifestData, artifact_identity: str='') -> str` [deeptutor/plugins/manifest.py:approval_digest].
- `class PluginStateError(ValueError)` [deeptutor/plugins/registry.py:PluginStateError] — Raised when a plugin state transition is not safe.
- `class PluginRecord()` [deeptutor/plugins/registry.py:PluginRecord].
- `class PluginInstallation()` [deeptutor/plugins/registry.py:PluginInstallation] — A managed, dependency-isolated plugin installation.
- `class PluginApproval()` [deeptutor/plugins/registry.py:PluginApproval] — The exact permission snapshot accepted by a user.
- `class PluginRegistry()` [deeptutor/plugins/registry.py:PluginRegistry] — Discover installed manifests and catalog entries without importing them.
- `get_plugin_registry() -> PluginRegistry` [deeptutor/plugins/registry.py:get_plugin_registry].
- `reset_plugin_registry_cache() -> None` [deeptutor/plugins/registry.py:reset_plugin_registry_cache].
- `class PluginRuntimeError(RuntimeError)` [deeptutor/plugins/runtime.py:PluginRuntimeError] — Raised when an enabled worker violates the plugin runtime contract.
- `class PluginHttpResponse()` [deeptutor/plugins/runtime.py:PluginHttpResponse].
- `class PluginWorkerTool(BaseTool)` [deeptutor/plugins/runtime.py:PluginWorkerTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/plugins/runtime.py:PluginWorkerTool.execute].
- `class PluginWorkerHttpRoute()` [deeptutor/plugins/runtime.py:PluginWorkerHttpRoute].
- `class PluginWorkerCapability(TurnCapability)` [deeptutor/plugins/runtime.py:PluginWorkerCapability].
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/plugins/runtime.py:PluginWorkerCapability.run].
- `load_enabled_workers(registry: PluginRegistry | None=None) -> tuple[BaseTool | TurnCapability, ...]` [deeptutor/plugins/runtime.py:load_enabled_workers] — Build tool/capability adapters only for approved managed installations.
- `load_enabled_tools(registry: PluginRegistry | None=None) -> tuple[BaseTool, ...]` [deeptutor/plugins/runtime.py:load_enabled_tools].
- `load_enabled_capabilities(registry: PluginRegistry | None=None) -> tuple[TurnCapability, ...]` [deeptutor/plugins/runtime.py:load_enabled_capabilities].
- `entry_point_allowed(registry: PluginRegistry, *, extension_type: str, entry_point: str) -> bool` [deeptutor/plugins/runtime.py:entry_point_allowed] — Gate only packages that declare this extension in a root manifest. Existing built-in and pre-v1 extension points keep working during the migration window. Once a package ships a root manifest, its exact extension, compatibility, approval digest, and local enablement state must all match before th...
- `entry_point_can_load(ep, group: str) -> bool` [deeptutor/plugins/runtime.py:entry_point_can_load].
- `guard_entry_point_loaded(ep, group, loaded)` [deeptutor/plugins/runtime.py:guard_entry_point_loaded] — Keep cached objects revocable and bound to the reviewed generation.
- `runtime_plugin_records(registry=None)` [deeptutor/plugins/runtime.py:runtime_plugin_records].
- `serialized(method)` [deeptutor/plugins/transactions.py:serialized].
- `transaction(registry)` [deeptutor/plugins/transactions.py:transaction].

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.__version__`: `deeptutor.__version__`. Import evidence: [deeptutor/plugins/registry.py](../../deeptutor/plugins/registry.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/plugins/loader.py](../../deeptutor/plugins/loader.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/plugins/runtime.py](../../deeptutor/plugins/runtime.py).
- `deeptutor.core.stream`: `deeptutor.core.stream`. Import evidence: [deeptutor/plugins/runtime.py](../../deeptutor/plugins/runtime.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/plugins/runtime.py](../../deeptutor/plugins/runtime.py).
- `deeptutor.services.file_io`: `deeptutor.services.file_io`. Import evidence: [deeptutor/plugins/registry.py](../../deeptutor/plugins/registry.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/plugins/lifecycle.py](../../deeptutor/plugins/lifecycle.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/capabilities/registry.py](../../deeptutor/capabilities/registry.py), [deeptutor/reading/extensions.py](../../deeptutor/reading/extensions.py), [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py), [deeptutor/runtime/registry/tool_registry.py](../../deeptutor/runtime/registry/tool_registry.py).

## Invariants

- Only enabled runtime records expose extensions. Entry-point acceptance validates loaded objects and protects built-in names from ordinary extension shadowing.
- Plugin enablement/revocation is checked at use/discovery boundaries, so a cached descriptor alone is not an authorization grant.

## Side Effects

- Reads installed plugin manifests and registry data; installation/registry methods mutate plugin state. Worker adapters start subprocesses and exchange serialized requests/results; enabled plugins can perform effects allowed by their runtime/permissions.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/plugins/__init__.py deeptutor/plugins/catalog.json deeptutor/plugins/catalog.py deeptutor/plugins/distribution.py deeptutor/plugins/entry_points.py deeptutor/plugins/frontend.py deeptutor/plugins/lifecycle.py deeptutor/plugins/loader.py deeptutor/plugins/manifest.py deeptutor/plugins/registry.py deeptutor/plugins/runtime.py deeptutor/plugins/transactions.py`. These commands are documented, not executed here.
