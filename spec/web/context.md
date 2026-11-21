# Web context

## Staged Interactive ports (2026-11-02)

No additional conversation or explanation context is created. The existing bridge
registers source/retention ports from the one Little Aven adapter into the shared
foundation and removes them with its normal lifecycle. QuizFollowupContext still
owns canonical messages/runners and imports no explanation coordinator. Transient
voice state does not grant conversation, media or checkpoint ownership.

## Overview

Cross-surface app-shell preferences/session identity, reading state, GeoGebra tab dispatch and independent quiz follow-up threads.

`app-shell-storage` imports and re-exports the canonical `ResponseLanguage` type
from the pure `lib/response-language-options` module; storage validation and its
existing public type import path remain compatible.

I1 adds `ExplanationProvider`, which supplies the workspace-owned pure
coordinator without constructing another controller or subscribing all children
to its state. `useExplanationCoordinator` requires the provider;
`useExplanationSnapshot` uses `useSyncExternalStore` with stable coordinator
methods. The context imports only React and the pure model's type. It imports
neither `QuizFollowupContext` nor the bridge. The production workspace mounts
the default-disabled coordinator without ports; see
[the chat ownership contract](features-chat.md#explanation-ownership-foundation-i1-2026-10-31).

### Retained follow-up delivery (I2, 2026-10-31)

`QuizFollowupController.sendMessage` returns local acceptance. Without an input
retention handler it follows the ordinary send path and refuses busy input.
`setInputRetentionHandler` receives the complete built start request and may
accept while the older thread is busy; a rejected capture preserves the draft.
It is not registered by the default-disabled I1 host.

`startRetainedMessage` is the later admission port: it retires only the replaced
local runner/outbox, pins scope and expected submission, and resolves only on its
matching SESSION receipt. Socket send success is not admission. Timeout/abort
leaves an unconfirmed result. Principal/workspace changes invalidate guarded
delivery; asynchronous notebook retries must honor the originating scope.

Messages/runners carry page-local run identity and authoritative turn identity.
Old CONTENT/ERROR/DONE can affect their own historical assistant record but not
the current busy state, focus or runner. Same-ID busy retry reuses its optimistic
user row. A card answer stays a same-turn command, reusing its stable command ID
when delivery is uncertain instead of creating a new question.

## Key files

This contract owns 6 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/context/ExplanationContext.tsx` | `ExplanationProvider`, `useExplanationCoordinator`, `useExplanationSnapshot` |
| `web/context/AppShellContext.tsx` | `AppShellProvider`, `useAppShell` |
| `web/context/GeogebraTabContext.tsx` | `GeogebraTabPayload`, `GeogebraTabController`, `GeogebraTabProvider`, `useGeogebraTabOpener` |
| `web/context/QuizFollowupContext.tsx` | `FollowupMessage`, `FollowupThreadState`, `createEmptyThreadState`, `QuizFollowupTabContext`, `SendMessageInput`, `HydratedFollowupMessage`, `QuizFollowupController`, `QuizFollowupProvider`, `useQuizFollowupController`, `useFollowupThread`, `useAllFollowupThreads` |
| `web/context/ReadingContext.tsx` | `ReadingContextValue`, `ReadingProvider`, `useReading` |
| `web/context/app-shell-storage.ts` | `ResponseLanguage`, `isResponseLanguage`, `ACTIVE_SESSION_STORAGE_KEY`, `LANGUAGE_STORAGE_KEY`, `RESPONSE_LANGUAGE_STORAGE_KEY`, `SIDEBAR_COLLAPSED_STORAGE_KEY`, `CHAT_RESPONSE_TIMEOUT_STORAGE_KEY`, `CODE_BLOCK_THEME_STORAGE_KEY`, `CODE_BLOCK_SHOW_LINE_NUMBERS_STORAGE_KEY`, `CODE_BLOCK_WRAP_LONG_LINES_STORAGE_KEY`, `DEFAULT_CHAT_RESPONSE_TIMEOUT_SECONDS`, `MIN_CHAT_RESPONSE_TIMEOUT_SECONDS`, `MAX_CHAT_RESPONSE_TIMEOUT_SECONDS`, `clampChatResponseTimeout`, `readStoredChatResponseTimeout`, `writeStoredChatResponseTimeout`, `ACTIVE_SESSION_EVENT`, `LANGUAGE_EVENT`, `RESPONSE_LANGUAGE_EVENT`, `SIDEBAR_COLLAPSED_EVENT`, `CODE_BLOCK_SETTINGS_EVENT`, `normalizeLanguage`, `resolveResponseLanguage`, `readStoredLanguage`, `hasStoredLanguage`, `writeStoredLanguage`, `hasStoredResponseLanguage`, `readStoredResponseLanguage`, `writeStoredResponseLanguage`, `readStoredActiveSessionId`, `writeStoredActiveSessionId`, `readStoredSidebarCollapsed`, `writeStoredSidebarCollapsed`, `DEFAULT_CODE_BLOCK_THEME`, `DEFAULT_CODE_BLOCK_SHOW_LINE_NUMBERS`, `DEFAULT_CODE_BLOCK_WRAP_LONG_LINES`, `normalizeCodeBlockTheme`, `readStoredCodeBlockTheme`, `writeStoredCodeBlockTheme`, `normalizeCodeBlockShowLineNumbers`, `readStoredCodeBlockShowLineNumbers`, `writeStoredCodeBlockShowLineNumbers`, `normalizeCodeBlockWrapLongLines`, `readStoredCodeBlockWrapLongLines`, `writeStoredCodeBlockWrapLongLines` |

## Interface

- web/context/AppShellContext.tsx: `[web/context/AppShellContext.tsx:AppShellProvider]` — `AppShellProvider({ children }: { children: React.ReactNode })`; `[web/context/AppShellContext.tsx:useAppShell]` — `useAppShell()`.
- web/context/GeogebraTabContext.tsx: `[web/context/GeogebraTabContext.tsx:GeogebraTabPayload]`; `[web/context/GeogebraTabContext.tsx:GeogebraTabController]`; `[web/context/GeogebraTabContext.tsx:GeogebraTabProvider]` — `GeogebraTabProvider({ children }: { children: ReactNode })`; `[web/context/GeogebraTabContext.tsx:useGeogebraTabOpener]` — `useGeogebraTabOpener(): GeogebraTabController | null`.
- web/context/QuizFollowupContext.tsx: `[web/context/QuizFollowupContext.tsx:FollowupMessage]`; `[web/context/QuizFollowupContext.tsx:FollowupThreadState]`; `[web/context/QuizFollowupContext.tsx:createEmptyThreadState]` — `createEmptyThreadState(): FollowupThreadState`; `[web/context/QuizFollowupContext.tsx:QuizFollowupTabContext]`; `[web/context/QuizFollowupContext.tsx:SendMessageInput]`; `[web/context/QuizFollowupContext.tsx:HydratedFollowupMessage]`; `[web/context/QuizFollowupContext.tsx:QuizFollowupController]`; `[web/context/QuizFollowupContext.tsx:QuizFollowupProvider]` — `QuizFollowupProvider({ children }: ProviderProps)`; `[web/context/QuizFollowupContext.tsx:useQuizFollowupController]` — `useQuizFollowupController(): QuizFollowupController`; `[web/context/QuizFollowupContext.tsx:useFollowupThread]` — `useFollowupThread(questionKey: string): FollowupThreadState`; `[web/context/QuizFollowupContext.tsx:useAllFollowupThreads]` — `useAllFollowupThreads(): Record<string, FollowupThreadState>`.
- web/context/ReadingContext.tsx: `[web/context/ReadingContext.tsx:ReadingContextValue]`; `[web/context/ReadingContext.tsx:ReadingProvider]` — `ReadingProvider({ children }: { children: ReactNode })`; `[web/context/ReadingContext.tsx:useReading]` — `useReading(): ReadingContextValue`.
- web/context/app-shell-storage.ts: `[web/context/app-shell-storage.ts:ResponseLanguage]`; `[web/context/app-shell-storage.ts:isResponseLanguage]` — `isResponseLanguage(value: unknown): value is ResponseLanguage`; `[web/context/app-shell-storage.ts:ACTIVE_SESSION_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:LANGUAGE_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:RESPONSE_LANGUAGE_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:SIDEBAR_COLLAPSED_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:CHAT_RESPONSE_TIMEOUT_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:CODE_BLOCK_THEME_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:CODE_BLOCK_SHOW_LINE_NUMBERS_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:CODE_BLOCK_WRAP_LONG_LINES_STORAGE_KEY]`; `[web/context/app-shell-storage.ts:DEFAULT_CHAT_RESPONSE_TIMEOUT_SECONDS]`; `[web/context/app-shell-storage.ts:MIN_CHAT_RESPONSE_TIMEOUT_SECONDS]`; `[web/context/app-shell-storage.ts:MAX_CHAT_RESPONSE_TIMEOUT_SECONDS]`; `[web/context/app-shell-storage.ts:clampChatResponseTimeout]` — `clampChatResponseTimeout(seconds: number): number`; `[web/context/app-shell-storage.ts:readStoredChatResponseTimeout]` — `readStoredChatResponseTimeout(): number`; `[web/context/app-shell-storage.ts:writeStoredChatResponseTimeout]` — `writeStoredChatResponseTimeout(seconds: number): void`; `[web/context/app-shell-storage.ts:ACTIVE_SESSION_EVENT]`; `[web/context/app-shell-storage.ts:LANGUAGE_EVENT]`; `[web/context/app-shell-storage.ts:RESPONSE_LANGUAGE_EVENT]`; `[web/context/app-shell-storage.ts:SIDEBAR_COLLAPSED_EVENT]`; `[web/context/app-shell-storage.ts:CODE_BLOCK_SETTINGS_EVENT]`; `[web/context/app-shell-storage.ts:normalizeLanguage]` — `normalizeLanguage(value: string | null | undefined): AppLanguage`; `[web/context/app-shell-storage.ts:resolveResponseLanguage]` — `resolveResponseLanguage(value: string | null | undefined, legacyLanguage: string | null | undefined = "en"): ResponseLanguage`; `[web/context/app-shell-storage.ts:readStoredLanguage]` — `readStoredLanguage(): AppLanguage`; `[web/context/app-shell-storage.ts:hasStoredLanguage]` — `hasStoredLanguage(): boolean`; `[web/context/app-shell-storage.ts:writeStoredLanguage]` — `writeStoredLanguage(language: AppLanguage): void`; `[web/context/app-shell-storage.ts:hasStoredResponseLanguage]` — `hasStoredResponseLanguage(): boolean`; `[web/context/app-shell-storage.ts:readStoredResponseLanguage]` — `readStoredResponseLanguage(): ResponseLanguage`; `[web/context/app-shell-storage.ts:writeStoredResponseLanguage]` — `writeStoredResponseLanguage(language: ResponseLanguage): void`; `[web/context/app-shell-storage.ts:readStoredActiveSessionId]` — `readStoredActiveSessionId(): string | null`; `[web/context/app-shell-storage.ts:writeStoredActiveSessionId]` — `writeStoredActiveSessionId(sessionId: string | null): void`; `[web/context/app-shell-storage.ts:readStoredSidebarCollapsed]` — `readStoredSidebarCollapsed(): boolean`; `[web/context/app-shell-storage.ts:writeStoredSidebarCollapsed]` — `writeStoredSidebarCollapsed(collapsed: boolean): void`; `[web/context/app-shell-storage.ts:DEFAULT_CODE_BLOCK_THEME]`; `[web/context/app-shell-storage.ts:DEFAULT_CODE_BLOCK_SHOW_LINE_NUMBERS]`; `[web/context/app-shell-storage.ts:DEFAULT_CODE_BLOCK_WRAP_LONG_LINES]`; `[web/context/app-shell-storage.ts:normalizeCodeBlockTheme]` — `normalizeCodeBlockTheme(value: string | null | undefined): string`; `[web/context/app-shell-storage.ts:readStoredCodeBlockTheme]` — `readStoredCodeBlockTheme(): string`; `[web/context/app-shell-storage.ts:writeStoredCodeBlockTheme]` — `writeStoredCodeBlockTheme(theme: string): void`; `[web/context/app-shell-storage.ts:normalizeCodeBlockShowLineNumbers]` — `normalizeCodeBlockShowLineNumbers(value: string | null | undefined): boolean`; `[web/context/app-shell-storage.ts:readStoredCodeBlockShowLineNumbers]` — `readStoredCodeBlockShowLineNumbers(): boolean`; `[web/context/app-shell-storage.ts:writeStoredCodeBlockShowLineNumbers]` — `writeStoredCodeBlockShowLineNumbers(show: boolean): void`; `[web/context/app-shell-storage.ts:normalizeCodeBlockWrapLongLines]` — `normalizeCodeBlockWrapLongLines(value: string | null | undefined): boolean`; `[web/context/app-shell-storage.ts:readStoredCodeBlockWrapLongLines]` — `readStoredCodeBlockWrapLongLines(): boolean`; `[web/context/app-shell-storage.ts:writeStoredCodeBlockWrapLongLines]` — `writeStoredCodeBlockWrapLongLines(wrap: boolean): void`.
- `web/context/app-shell-storage.ts` forwards `export type { AppLanguage } from "@/i18n/languages";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/i18n/languages.ts:AppLanguage]`.

## Depends on / used by

External imports: `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/features/chat/model/protocol.ts`, `web/features/chat/transport/UnifiedTurnClient.ts`, `web/i18n/languages.ts`, `web/lib/api.ts`, `web/lib/ask-user-state.ts`, `web/lib/notebook-api.ts`, `web/lib/quiz-types.ts`, `web/lib/reading-api.ts`, `web/lib/reading-turn-state.ts`, `web/lib/selection-tutor.ts`, `web/lib/send-retry.ts`, `web/lib/stream.ts`, `web/lib/theme.ts`, `web/lib/workspace-scope.ts`, `web/shared/storage/index.ts`.
Observed direct importers: `web/app/(workspace)/layout.tsx`, `web/app/(workspace)/learning/books/components/BookChatPanel.tsx`, `web/app/(workspace)/learning/books/components/BookCreator.tsx`, `web/app/(workspace)/learning/mastery/[pathId]/sessions/layout.tsx`, `web/app/(workspace)/learning/reading/layout.tsx`, `web/app/layout.tsx`, `web/components/chat/home/ChatViewerBridges.tsx`, `web/components/chat/home/SessionViewerPanel.tsx`, `web/components/common/AssistantResponse.tsx`, `web/components/common/GeogebraOpenCTA.tsx`, `web/components/common/RichCodeBlock.tsx`, `web/components/quiz/FollowupChatComposer.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/components/quiz/QuizViewer.tsx`, `web/components/reading/ReaderPane.tsx`, `web/components/reading/workspace/MediaReadingStage.tsx`, `web/components/reading/workspace/SourceNavigator.tsx`, `web/components/reading/workspace/useReadingWorkspace.ts`, `web/components/settings/ChatResponseTimeoutSection.tsx`, `web/components/sidebar/SidebarShell.tsx`, `web/components/sidebar/UtilitySidebar.tsx`, `web/components/space/ChatHistorySection.tsx`, `web/components/space/MyAgentsSection.tsx`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/features/settings/sections/ArchivedChatsSettingsSection.tsx`, `web/features/settings/store/SettingsStore.tsx`, `web/hooks/useSetupSync.ts`, `web/i18n/I18nClientBridge.tsx`.

## Invariants

- `[web/context/ReadingContext.tsx:ReadingProvider]` lives above the changing chat page. Monotonic open tokens discard stale document/annotation loads and closing invalidates pending opens. Save/delete optimistically update annotations and roll back failures only within the original document scope.
- Reading viewport/selection is written to `[web/lib/reading-turn-state.ts:setReadingViewport]` rather than React state, so scroll ticks do not rerender the transcript. Material identity/revision is mirrored separately.
- Default reading context methods are safe no-ops/false; the provider exposes load error and dismissal explicitly.

- `[web/context/AppShellContext.tsx:useAppShell]` has an explicit failure branch: `throw new Error("useAppShell must be used inside AppShellProvider");`.
- `[web/context/QuizFollowupContext.tsx:useQuizFollowupController]` has an explicit failure branch: `throw new Error( "useQuizFollowupController must be used inside a QuizFollowupProvider", );`.

## Side Effects

- `web/context/AppShellContext.tsx`: explicit calls to `setTimeout`, `apiFetch`, `window.addEventListener`, `window.removeEventListener`.
- `web/context/QuizFollowupContext.tsx`: explicit calls to `runner.client.send`.
- `web/context/app-shell-storage.ts`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`, `browserStorage.removeRaw`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

## I5 follow-up observations and hydration

`QuizFollowupContext` exposes optional `TutorExplanationObserver` registration;
it imports neither the coordinator nor its bridge. Controller snapshots update
synchronously before notifying React, so immediate post-hydration reuse checks
cannot generate a duplicate child answer. Translation changes do not replace the
controller or its active runner callbacks.

`loadFollowupThread` accepts an activation fence and checks the captured principal
and workspace after reading, before hydration. Hydrated messages preserve turn ID
from canonical `trace.turn_id`, with compatible legacy metadata-only stamps;
conflicting or malformed identities stay unavailable for narration. Active
assistant projections matching either explicit turn link are withheld so journal
replay remains their authority. Terminal status remains server metadata. A
persisted canonical running turn is observed through the
existing subscription protocol, rather than starting a new expansion; its partial
assistant projection is replaced by journal replay. Derived jobs are excluded.
Replay SESSION binds its own run's user row to the authoritative turn/submission;
the observer cannot infer that binding from the newest optimistic user bubble.
Mounting historical text alone never authorizes narration.

## I6 optional presentation ports

`TutorExplanationActivation` separates current lookup callbacks from continuing
view ownership, with explicit `handoff` and `dismiss`. The observer can begin in
panel/floating presentation and supplies committed answer observations. These
ports reference the existing coordinator only through the feature bridge; the
follow-up context still imports no coordinator/bridge authority.

`SendMessageInput.explanationView` selects the local retention presentation and
is not sent to the server. Legacy two-argument handlers retain their invocation
shape. `ExplanationContext` exposes an optional coordinator accessor so the
floating view can discard superseded presentation without creating state.
