# web/components/auth

## Overview
Three small sidebar affordances tied to the cookie-session auth feature: profile link, admin link, and sign-out button. All render nothing when auth is disabled on the backend (single-user mode) or the user is not entitled. Each supports an expanded (icon + label row) and a `collapsed` (icon-only, tooltip) variant used by the collapsible sidebar.

Used by: `components/sidebar/WorkspaceSidebar.tsx` and `components/sidebar/UtilitySidebar.tsx` (all three imported in both).

State/data flow:
- `ProfileLink` calls `fetchAuthStatus()` (`GET /api/auth/status`, cached in `lib/auth.ts`) once on mount; shows only if `enabled && authenticated` and `username` exists. Renders `UserAvatar` (`@/components/UserAvatar`).
- `AdminLink` and `LogoutButton` use `useAuthStatus()` hook (`enabled`, `isAdmin`). `AdminLink` shows only if `enabled && isAdmin`.
- `LogoutButton` calls `logout()` (`POST /api/auth/logout`, invalidates the auth status cache, errors swallowed) then `router.replace("/login")`.

## Key files

- `web/components/auth/AdminLink.tsx`.
- `web/components/auth/LogoutButton.tsx`.
- `web/components/auth/ProfileLink.tsx`.

## Interface

- Implementation dependencies: `[web/lib/auth.ts:fetchAuthStatus]`, `[web/hooks/useAuthStatus.ts:useAuthStatus]`; cookie-status caching/auth mode are owned there.
- `[web/components/auth/ProfileLink.tsx:ProfileLink]({collapsed?: boolean})` — link to `/profile`; active when pathname starts with `/profile`.
- `[web/components/auth/AdminLink.tsx:AdminLink]({collapsed?: boolean})` — link to `/admin/users`; active when pathname starts with `/admin`.
- `[web/components/auth/LogoutButton.tsx:LogoutButton]({collapsed?: boolean})` — sign-out button.

## Depends on / used by

Depends on: `@/lib/auth` (`fetchAuthStatus`, `logout`, `AuthStatus`), `@/hooks/useAuthStatus`, `@/components/UserAvatar`, `@/shared/ui/Tooltip`, `next/navigation`, `react-i18next`.
Used by: `components/sidebar/{WorkspaceSidebar,UtilitySidebar}.tsx`.

## Invariants
- Every component returns `null` when auth is not enabled; never render a login-dependent control in no-auth deployments.
- Admin link visibility is a UX hint only; `/admin/*` authorization is enforced server-side.
- Logout always navigates to `/login` via `router.replace` (no back-navigation into authed pages), even if the API call fails (`logout` swallows errors).
- Collapsed variants must keep an `aria-label` (they have no text).

## Side Effects
- Network: GET `/api/auth/status` (via cached `fetchAuthStatus`); POST `/api/auth/logout`.
- Navigation: `router.replace("/login")`.
- No storage written directly (auth cache lives in `lib/auth.ts`).

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run i18n:check` (keys "My profile", "Admin", "Admin — User Management", "Sign out").


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
