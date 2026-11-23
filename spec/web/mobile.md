# Web mobile delivery

## Overview

Mobile delivery in this checkout is the responsive Next/React web application. The bounded nonignored source/manifest scan described in Verification found no native mobile application manifest/project or web dependency on React Native/Expo/Capacitor/Ionic. This does not establish absence of native code outside the scanned checkout or ignored/generated directories.

## Key files

- `web/hooks/useDevice.ts` — responsive behavioral classification (owned by [hooks](hooks.md)).
- `web/components/layout/AppShell.tsx` — responsive shell (owned by [layout](components-layout.md)).
- `web/app/globals.css`, `web/app/layout.tsx` — visual viewport/global layout (owned by [app](app.md)).
- `web/components/reading/workspace/useReadingPanelLayout.ts`, `web/features/chat/components/ChatWorkspace.tsx` — reading/chat panel consumers (see their owning contracts).
- `web/playwright.config.ts`, `web/package.json`, `web/tailwind.config.js` — configured browser devices/scripts (owned by [tooling](tooling.md)).

## Interface

- `[web/components/reading/workspace/useReadingPanelLayout.ts:readingPanelBounds]` constrains panel widths to retain reader space as the frame narrows; this complements the global device hook.

- `[web/hooks/useDevice.ts:DEVICE_BREAKPOINTS]` and `[web/hooks/useDevice.ts:useDevice]`: mobile width <768, tablet 768–1023, desktop ≥1024; `isCompact` combines mobile/tablet.
- `[web/components/layout/AppShell.tsx:AppShell]` (default export): below md the sidebar is a translated overlay drawer with scrim/top-bar toggle, while desktop keeps flex siblings. The closed mobile drawer is inert. The open drawer is a named modal with a Close button and a contained tab order. Close, Escape and the scrim restore launcher focus. Navigation dismisses the drawer.
- `[web/playwright.config.ts:BASE_URL]` and the default config define `multi-worker-turns-mobile` using iPhone 13 + reduced motion and `epub-reader-webkit` using iPhone 13; desktop counterparts are also configured. These are test configurations, not execution results.

## Depends on / used by

The hook uses shared lazy browser matchMedia queries and React useSyncExternalStore. The shell consumes Next navigation/images, translations and the hook. Workspace/utility layouts use the shell; chat/reading panels consume responsive state. Tailwind md/lg defaults are the matching visual boundaries.

## Invariants

- SSR device snapshot is desktop because server rendering has no viewport. CSS `max-md`/`md` owns first-paint visibility; JS owns stateful behavior and inertness. Changing thresholds requires matching CSS breakpoints.
- AppShell uses `h-dvh` and overflow-contained main/content regions so mobile browser chrome does not push the composer below the visual viewport.
- Co-Writer header controls wrap within the workspace width. Memory workbenches stack their selectors and tools when the remaining shell width cannot support the wider panes.
- A configured iPhone/WebKit project establishes intended mobile-browser testing only; it does not prove tested device compatibility.

## Side Effects

Media-query change listeners trigger subscriber updates; the shell listens for Escape and Tab only while the drawer is open. Drawer state resets during pathname changes. Running Playwright would launch browser sessions and write reports/traces; it was not run here.

## Verification

- Read `useDevice`, AppShell and Playwright config; parsed all eligible frontend source declarations/imports. Searched nonignored source-directory metadata breadth first for pubspec/app config/Podfile/Swift/Gradle/Android manifest/Xcode project names, skipping tests, dependencies, cache/build output, symlinks, all data and local env files. The only `app.json` name matches were the six `web/locales/<language>/app.json` translation bundles, not native application manifests. No native application entry was found. Web dependency names were checked for React Native/Expo/Capacitor/Ionic; none were present. No runtime settings were read.
- A bounded `rg` source/manifest search for `react-native`, `expo-router`, `@capacitor/core`, `@ionic/react` and `package:flutter` in eligible JS/TS/package/pubspec inputs under `web`, `deeptutor_web` and `packaging/deeptutor-cli` returned no matches. Test implementations and ignored dependencies/build output were excluded. This narrows the absence claim to these checked source and manifest inputs.
- Proposed, **not executed** from `web/`: `npm run typecheck`, `npm run test:e2e:multi-worker` and `npm run audit`. `epub-reader-webkit` is a configured project; the package has no dedicated EPUB script.
