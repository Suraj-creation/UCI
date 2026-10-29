# components/mcp

## Overview
UI kit for managing MCP (Model Context Protocol) servers. It is built around a `McpSurface` descriptor object so the same form/list/row components serve two differently-shaped backends without `isAdmin` conditionals:
- `ADMIN_MCP_SURFACE`: deployment-global registry at `/api/settings/mcp` (`MCP_ADMIN_BASE_PATH`), stdio allowed, whole-map PUT (`writes: "registry"`).
- `SPACE_MCP_SURFACE`: per-user servers at `/api/space/mcp` (`MCP_SPACE_BASE_PATH`), remote transports only (never stdio), per-server PUT/DELETE (`writes: "per-server"`).

Pages: the package is hosted on `/space/mcp` through `web/components/space/McpStoreSection.tsx`, which composes `McpCatalogBrowser`, `McpServerList`, `McpServerForm`, `McpDeploymentList` and, for admins, `McpAdminRegistry`. `web/components/space/SpaceDashboard.tsx` imports `SPACE_MCP_SURFACE` + `loadMcpSurface` to show an MCP count. `web/components/cli-apps/CliAppsSection.tsx` reuses only `chipClass`. The hook `web/hooks/useMcpServers.ts` consumes the `surface.ts` helpers.

State/data flow: `useMcpServers(surface)` (hook outside this package) owns `servers`, `statusRows`, `userView`, `expanded`, `editingKey`. It loads via `loadMcpSurface`, mutates by expressing the desired whole map and calling `writeMcpSurface(surface, previous, next)` / `deleteMcpSurfaceServer`, and adopts the returned `McpStoreState` (servers + status + user) with `applyState`. Components here are controlled (data + callbacks). `McpCatalogBrowser` is the exception: it self-fetches the catalog and reports installs through `onInstalled(state)`.

## Key files

- `web/components/mcp/KeyValueEditor.tsx`.
- `web/components/mcp/McpAdminRegistry.tsx`.
- `web/components/mcp/McpCatalogBrowser.tsx`.
- `web/components/mcp/McpDeploymentList.tsx`.
- `web/components/mcp/McpServerForm.tsx`.
- `web/components/mcp/McpServerList.tsx`.
- `web/components/mcp/McpServerRow.tsx`.
- `web/components/mcp/McpStatusBadge.tsx`.
- `web/components/mcp/McpToolList.tsx`.
- `web/components/mcp/styles.ts`.
- `web/components/mcp/surface.ts`.

## Interface
- `[web/components/mcp/surface.ts:McpSurface]` `{ basePath, transports, writes }`; `[web/components/mcp/surface.ts:McpWriteStyle]` = `"registry" | "per-server"`.
- `[web/components/mcp/surface.ts:ADMIN_MCP_SURFACE]`, `[web/components/mcp/surface.ts:SPACE_MCP_SURFACE]`, `[web/components/mcp/surface.ts:surfaceAllows]`.
- `[web/components/mcp/surface.ts:loadMcpSurface]` (registry -> `getMcpSettings`; per-server -> `getSpaceMcpState`), `[web/components/mcp/surface.ts:writeMcpSurface]` (registry -> `updateMcpSettings`; per-server -> diff, upserts first then deletes), `[web/components/mcp/surface.ts:deleteMcpSurfaceServer]` (per-server only; throws otherwise), `[web/components/mcp/surface.ts:testMcpSurfaceServer]` (per-server -> `testSpaceMcpServer` with `name.trim() || "_draft"`; registry -> `testMcpServer`).
- `[web/components/mcp/McpServerForm.tsx:McpServerForm]` props `{ surface, originalName, initialName, initialConfig, existingNames, saving, onCancel, onSave(originalName,name,cfg)=>Promise<boolean> }`. Validates name with `isValidMcpServerName` + uniqueness, requires `resolveMcpTransport(cfg) !== null`; Test button calls `testMcpSurfaceServer`.
- `[web/components/mcp/McpServerList.tsx:McpServerList]` props `{ surface, servers, names, statusByName, configuredSecrets?, oauth?, expanded, editingName, saving, onToggleExpanded, onToggleEnabled, onEdit, onAuthorize?, onCancelEdit, onDelete, onSave }`; renders `McpServerRow`, inline `McpServerForm` when editing (`editingName === ""` means "add"), and `McpToolList` when expanded.
- `[web/components/mcp/McpServerRow.tsx:McpServerRow]` props `{ name, cfg, status, secretFields?, oauthAuthorized?, isExpanded, saving, onToggleExpanded, onToggleEnabled, onEdit, onDelete, onAuthorize? }`; brand mark from `brandIconFor("mcp", cfg.catalog_entry || name)`; status from `mcpRowStatus`.
- `[web/components/mcp/McpStatusBadge.tsx:McpStatusBadge]` `{ status: McpServerStatus, error? }`; statuses `connected | connecting | error | needs_auth | disabled`; error text shown in a `Tooltip`.
- `[web/components/mcp/McpToolList.tsx:McpToolList]` `{ tools: McpTool[] }`.
- `[web/components/mcp/McpDeploymentList.tsx:McpDeploymentList]` `{ names, statusRows }`, read-only list of admin-registry servers (returns null when empty).
- `[web/components/mcp/McpAdminRegistry.tsx:McpAdminRegistry]` no props; collapsed-by-default admin panel using `useMcpServers(ADMIN_MCP_SURFACE)`; caller must gate on `isAdmin`.
- `[web/components/mcp/McpCatalogBrowser.tsx:McpCatalogBrowser]` props `{ surface, installedServers: Record|null, atCapacity, onInstalled(state) }`; debounced (250 ms) search, category and tier filters, paginated "load more" via `appendCatalogPage`, detail view with credential fields (`missingRequiredFields` / `canInstallEntry` / `filledCredentials`), install, and an automatic post-install probe.
- `[web/components/mcp/KeyValueEditor.tsx:KeyValueEditor]` `{ label, pairs, onChange, keyPlaceholder, valuePlaceholder }` (masked values); `[web/components/mcp/KeyValueEditor.tsx:isStoredCredential]` detects `${secret:...}` placeholders.
- `[web/components/mcp/styles.ts:inputClass], [web/components/mcp/styles.ts:selectClass], [web/components/mcp/styles.ts:labelClass], [web/components/mcp/styles.ts:chipClass]` shared 13px field classes (intentionally local, not reused from settings).

## Invariants
- Surfaces differ only by `McpSurface` data; add a new surface as a new constant, not a branch.
- A per-user surface must never offer stdio (host command execution); `surfaceAllows` governs the form's transport picker and `showStdio`.
- Credentials never reach the client: stored values appear as `${secret:server/field}` and are shown only as "configured" markers; `KeyValueEditor` masks values.
- Per-server writes run upserts before deletions so a rename fails closed (a refused add never deletes the old server).
- Unnamed draft tests use the reserved name `_draft` (the backend name rule forbids a leading underscore), so they cannot touch another server's stored credentials.
- `McpCatalogBrowser` guards against out-of-order responses with `queryKeyRef`; catalog rows carry no connection template, so Test is only possible after install (the probe runs right after install).
- Every mutation answers with a fresh `McpStoreState`; callers apply it rather than re-reading.

## Side Effects
- HTTP (all via `@/lib/mcp-api`, base paths above): `GET {base}/catalog`, `POST {base}/catalog/{id}/install`, per-server `PUT/DELETE {base}/servers/{name}`, `POST {base}/servers/{name}/test`, registry `PUT {base}` and test; OAuth authorize via `authorizeSpaceMcpServer` (in the hook).
- `setTimeout` debounce (250 ms) in `McpCatalogBrowser`.
- No direct storage use.

## Depends on / used by
- Depends on: `@/lib/mcp-api`, `@/lib/mcp-store`, `@/lib/brand-icons`, `@/shared/ui/Tooltip`, `@/components/common/BrandIcon`, `@/hooks/useMcpServers`, `react-i18next`.
- Used by: `components/space/McpStoreSection.tsx`, `components/space/SpaceDashboard.tsx`, `components/cli-apps/CliAppsSection.tsx`, `hooks/useMcpServers.ts`.

## Verification
- Run: `npm run test:node` (`tests/mcp-store.test.ts`, `tests/mcp-space-surface.test.ts`) and `npm run test:unit` (`tests/mcp-private-origin.spec.tsx`)
- Run: `npm run typecheck && npm run lint && npm run i18n:check && npm run architecture:check`


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
