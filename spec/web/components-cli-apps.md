# web/components/cli-apps

## Overview
`CliAppsSection` is the "CLI Apps" page body (`app/(utility)/space/cli-apps/page.tsx`): command-line tools from the CLI-Anything catalog that the chat agent can call once enabled. Two tabs encode two decisions: **Installed** (what this account may use and can toggle for itself) and **Store** (what exists; install/uninstall is admin-only because installing runs a third-party `setup.py` in the application container; non-admins see the store read-only with an explanatory banner).

State/data flow:
- Root loads `getCliApps()` once (effect with empty deps; `t` deliberately excluded — a new `t` identity would cancel the in-flight fetch and spin forever). Error is stored untranslated and rendered as `message || t("Something went wrong.")`.
- Every mutation endpoint returns the full `CliAppState`, which children hand back via `onChanged -> setState`; there is no reload path.
- `Store` keeps `draft` (search input) -> debounced `query`, `category`, `showAll` (include unavailable), cursor pagination (`PAGE_SIZE = 12`). `queryKeyRef` guards a slow "Load more" from appending onto a rebuilt list.
- `EntryDetail` shows catalog fields, trust/pin warnings, install button (admin only), and the install log (`<details>`).

## Key files

- `web/components/cli-apps/CliAppsSection.tsx`.

## Interface

- Local named implementation helpers: `[web/components/cli-apps/CliAppsSection.tsx:Installed]`, `[web/components/cli-apps/CliAppsSection.tsx:Store]`, `[web/components/cli-apps/CliAppsSection.tsx:EntryCard]`, `[web/components/cli-apps/CliAppsSection.tsx:EntryDetail]`. These are private components of the default-exported section, not additional public routes.
- `[web/components/cli-apps/CliAppsSection.tsx:CliAppsSection]()` — tab container, header meta chip "{{count}} available to you" (= apps with `granted && enabled`).
- Internal components (not exported): `Installed`, `Store`, `EntryCard`, `EntryDetail`, `TrustChip`, `Toggle` (role=switch), `Field`, `Banner` (error/warn/info), `Spinner`, `Empty`, `TabButton`, `FilterChip`; helpers `messageOf(error)`, `formatDay(iso, zh)`.
- Tool name shown in chat: `cli_${entry.id}`; install location text `data/cli-apps`.

## Depends on / used by

Depends on: `@/lib/cli-apps-api` (`getCliApps`, `getCliCatalog`, `installCliApp`, `setCliAppEnabled`, `uninstallCliApp`, `CliAppError`, types `CliApp`, `CliAppState`, `CliCatalogEntry`; base path `CLI_APPS_BASE_PATH = "/api/space/cli-apps"`), `@/hooks/useAuthStatus` (`isAdmin`, `loading`), `@/components/common/BrandIcon` (`BrandIcon`, `TrademarkNote`), `@/components/space/SpaceSectionHeader`, `@/components/mcp/styles` (`chipClass`), `@/shared/ui/Tooltip`.
Used by: `app/(utility)/space/cli-apps/page.tsx`.

## Invariants
- Install/uninstall controls render only for admins (`isAdmin`); non-admin UI must never offer an action that 403s. Backend still enforces.
- `Installed` shows an exec-denied warning when `state.access.exec_denied` (account cannot run code, so no CLI app is usable).
- A user can toggle only apps with `app.granted`; ungranted apps show a lock message.
- Do not add `t` to effect dependency arrays in this file (see overview).
- `loadMore` must discard results whose `queryKeyRef` no longer matches the request's key; entries are de-duplicated by `id`.
- Unpinned third-party entries must display the "not pinned to a reviewed revision" warning in the detail view; `TrustChip` shows `Pinned` only for `trust === "first-party"`.

## Side Effects
- Network (via `lib/cli-apps-api.ts`): GET `/api/space/cli-apps/apps`; PUT `/api/space/cli-apps/apps/{id}/enabled`; GET `/api/space/cli-apps/catalog?...`; POST `/api/space/cli-apps/catalog/{id}/install` (long-running, minutes; server builds an environment); DELETE `/api/space/cli-apps/apps/{id}`.
- Timers: 250 ms debounce on the search draft.
- `window.confirm` before uninstall.
- External links open with `target="_blank" rel="noopener noreferrer"`.

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run i18n:check`


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
