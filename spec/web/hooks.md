# Web hooks

## Isolated Interactive input lifecycle (2026-11-02)

Home mounts `useInteractiveVoiceInput` through `InteractiveLessonControls`. Explicit start rechecks
policy before permission; mount, restore, reconnect and healthy refresh never arm.
A separate arm owns permission/resources and per-onset immutable identities own
capture/STT/routing. Pause/Stop/Exit, disable, scope/root/mode replacement,
background transitions including pending permission, offline, device loss and
unmount disarm and fence late callbacks. Completed transient WAV clips use the
existing configured STT endpoint, with a 15 s recovery timeout and safe errors.
No raw audio or permission state enters checkpoints.

Recognized text is kept locally by its original capture. Stale results become
recoverable superseded text; they never call runnable I2 retention. Routing text
is locked while responsibility is uncertain. A final local retention receipt
names its separate submission; Stop during handoff cannot unlock an already
retained request. Old route failure cannot disarm newer speech. Editing/text
recovery is deliberate; uncertain admission remains with existing I2 recovery.

`useQuietFoundation` keeps its existing API name and defaults to Quiet, while an
explicit Interactive host uses the same source, narration, CAS and return
ports. Its voice policy registrations are independent of playback run authority.
The two-second poll/deadline heartbeat revokes owned microphone registrations even
when teaching epochs change or foreground STT checks are cancelled; newer
registrations and newer teaching intents remain fenced. No automatic resume is
added. Quiet's policy/checkpoint recovery and ordinary recorder behavior remain.

## Overview

Shared React lifecycle adapters for auth/resources, responsive media queries, composer/chat scrolling, knowledge progress, reading/mastery, MCP/setup, voice, modal/drag/picker and workspace state.

## Key files

This contract owns 36 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/hooks/use-card-submission.ts` | `UserReplyPayload`, `SubmitUserReply`, `useCardSubmission` |
| `web/hooks/use-linger-expand.ts` | `useLingerExpand` |
| `web/hooks/use-outside-click.ts` | `useOutsideClick` |
| `web/hooks/useAuthStatus.ts` | `LearningPolicyState`, `AuthStatusState`, `useAuthStatus` |
| `web/hooks/useChatAutoScroll.ts` | `useChatAutoScroll` |
| `web/hooks/useChatWorkspaces.ts` | `useChatWorkspaces` |
| `web/hooks/useCollapsiblePanel.ts` | `useCollapsiblePanel` |
| `web/hooks/useComposerResources.ts` | `ComposerResourceCatalog`, `useComposerResources` |
| `web/hooks/useConnectedAgentKinds.ts` | `useConnectedAgentKinds` |
| `web/hooks/useConsultationReference.ts` | `useConsultationReference` |
| `web/hooks/useContextBudget.ts` | `readContextBudget`, `useContextBudget` |
| `web/hooks/useDevice.ts` | `DEVICE_BREAKPOINTS`, `DeviceClass`, `DeviceState`, `useDevice` |
| `web/hooks/useDragSort.ts` | `DragSortOptions`, `DragItemProps`, `DragSort`, `useDragSort` |
| `web/hooks/useEmbeddingModels.ts` | `useEmbeddingModels` |
| `web/hooks/useImaConnection.ts` | `ImaConnectionController`, `useImaConnection` |
| `web/hooks/useKnowledgeBases.ts` | `useKnowledgeBases`, `UseKnowledgeBasesReturn` |
| `web/hooks/useKnowledgeHistory.ts` | `HistoryEntry`, `useKnowledgeHistory`, `UseKnowledgeHistoryReturn` |
| `web/hooks/useKnowledgeProgress.ts` | `TaskKind`, `TaskState`, `appendTaskLog`, `taskStateAfterProgress`, `useKnowledgeProgress` |
| `web/hooks/useLLMOptions.ts` | `useLLMOptions` |
| `web/hooks/useMasteryOpening.ts` | `useMasteryOpening` |
| `web/hooks/useMasteryPathActivity.ts` | `MasteryConnectionState`, `MasteryPathActivity`, `ActivityFeed`, `EMPTY_FEED`, `mergeEventBatch`, `mergeSocketEnvelope`, `latestRevision`, `useMasteryPathActivity` |
| `web/hooks/useMasteryStudySession.ts` | `useMasteryStudySession` |
| `web/hooks/useMcpServers.ts` | `useMcpServers` |
| `web/hooks/useMeasuredHeight.ts` | `useMeasuredHeight` |
| `web/hooks/useModalDialog.ts` | `useModalDialog` |
| `web/hooks/usePickerOpen.ts` | `usePickerOpen` |
| `web/hooks/useResearchOutlineContinuation.ts` | `useResearchOutlineContinuation` |
| `web/hooks/useSetupSync.ts` | `useSetupSync` |
| `web/hooks/useSidebarResize.ts` | `useSidebarResize` |
| `web/hooks/useSmoothStreamText.ts` | `revealStep`, `revealGapMs`, `useSmoothStreamText` |
| `web/hooks/useTopicSourceLibrary.ts` | `SourceCandidateKind`, `SourceContainerKind`, `SourceCandidate`, `SourceLibrary`, `SourceChildren`, `KnowledgeBaseFiles`, `useTopicSourceLibrary`, `toggleSourceSelection`, `hydrateTopicSource`, `sourceRequest` |
| `web/hooks/useVoiceAutoplay.ts` | `useVoiceAutoplayPreference`, `useVoiceAutoplay` |
| `web/hooks/useVoiceMathSpeak.ts` | `useVoiceMathSpeakPreference` |
| `web/hooks/useVoiceRecorder.ts` | `RecorderState`, `useVoiceRecorder` |
| `web/hooks/useWorkspaceBinding.ts` | `useWorkspaceBinding` |
| `web/hooks/useWorkspaceChatActions.ts` | `useWorkspaceChatActions` |

## Interface

- web/hooks/use-card-submission.ts: `[web/hooks/use-card-submission.ts:UserReplyPayload]`; `[web/hooks/use-card-submission.ts:SubmitUserReply]`; `[web/hooks/use-card-submission.ts:useCardSubmission]` — `useCardSubmission(onSubmit: SubmitUserReply, rejectionKey?: string, acknowledgementKey?: string)`.
- web/hooks/use-linger-expand.ts: `[web/hooks/use-linger-expand.ts:useLingerExpand]` — `useLingerExpand(open: boolean, lingerMs = 1200, pinned = false)`.
- web/hooks/use-outside-click.ts: `[web/hooks/use-outside-click.ts:useOutsideClick]` — `useOutsideClick(ref: RefObject<HTMLElement | null>, enabled: boolean, onOutside: () => void): void`.
- web/hooks/useAuthStatus.ts: `[web/hooks/useAuthStatus.ts:LearningPolicyState]`; `[web/hooks/useAuthStatus.ts:AuthStatusState]`; `[web/hooks/useAuthStatus.ts:useAuthStatus]` — `useAuthStatus(): AuthStatusState`.
- web/hooks/useChatAutoScroll.ts: `[web/hooks/useChatAutoScroll.ts:useChatAutoScroll]` — `useChatAutoScroll({ hasMessages, isStreaming, composerHeight, messageCount, lastMessageContent, lastEventCount, }: AutoScrollOptions)`.
- web/hooks/useChatWorkspaces.ts: `[web/hooks/useChatWorkspaces.ts:useChatWorkspaces]` — `useChatWorkspaces()`.
- web/hooks/useCollapsiblePanel.ts: `[web/hooks/useCollapsiblePanel.ts:useCollapsiblePanel]` — `useCollapsiblePanel(storageKey: string, defaultCollapsed = false)`.
- web/hooks/useComposerResources.ts: `[web/hooks/useComposerResources.ts:ComposerResourceCatalog]`; `[web/hooks/useComposerResources.ts:useComposerResources]` — `useComposerResources(workspaceId: string | null, workspaces: ChatWorkspaceRegistration[]): ComposerResourceCatalog`.
- web/hooks/useConnectedAgentKinds.ts: `[web/hooks/useConnectedAgentKinds.ts:useConnectedAgentKinds]` — `useConnectedAgentKinds(): Record<string, string>`.
- web/hooks/useConsultationReference.ts: `[web/hooks/useConsultationReference.ts:useConsultationReference]` — `useConsultationReference(config?: Record<string, unknown>)`.
- web/hooks/useContextBudget.ts: `[web/hooks/useContextBudget.ts:readContextBudget]` — `readContextBudget(events: StreamEvent[] | undefined): ContextBudget | null`; `[web/hooks/useContextBudget.ts:useContextBudget]` — `useContextBudget(messages: readonly MessageItem[]): ContextBudget | null`.
- web/hooks/useDevice.ts: `[web/hooks/useDevice.ts:DEVICE_BREAKPOINTS]`; `[web/hooks/useDevice.ts:DeviceClass]`; `[web/hooks/useDevice.ts:DeviceState]`; `[web/hooks/useDevice.ts:useDevice]` — `useDevice(): DeviceState`.
- web/hooks/useDragSort.ts: `[web/hooks/useDragSort.ts:DragSortOptions]`; `[web/hooks/useDragSort.ts:DragItemProps]`; `[web/hooks/useDragSort.ts:DragSort]`; `[web/hooks/useDragSort.ts:useDragSort]` — `useDragSort({ ids, onReorder, disabled = false, scrollRef, }: DragSortOptions): DragSort`.
- web/hooks/useEmbeddingModels.ts: `[web/hooks/useEmbeddingModels.ts:useEmbeddingModels]` — `useEmbeddingModels(preferred?: EmbeddingModelSelection, enabled = true)`.
- web/hooks/useImaConnection.ts: `[web/hooks/useImaConnection.ts:ImaConnectionController]`; `[web/hooks/useImaConnection.ts:useImaConnection]` — `useImaConnection({ name, onNameChange, onError, active, }: UseImaConnectionOptions): ImaConnectionController`.
- web/hooks/useKnowledgeBases.ts: `[web/hooks/useKnowledgeBases.ts:useKnowledgeBases]` — `useKnowledgeBases()`; `[web/hooks/useKnowledgeBases.ts:UseKnowledgeBasesReturn]`.
- web/hooks/useKnowledgeHistory.ts: `[web/hooks/useKnowledgeHistory.ts:HistoryEntry]`; `[web/hooks/useKnowledgeHistory.ts:useKnowledgeHistory]` — `useKnowledgeHistory()`; `[web/hooks/useKnowledgeHistory.ts:UseKnowledgeHistoryReturn]`.
- web/hooks/useKnowledgeProgress.ts: `[web/hooks/useKnowledgeProgress.ts:TaskKind]`; `[web/hooks/useKnowledgeProgress.ts:TaskState]`; `[web/hooks/useKnowledgeProgress.ts:appendTaskLog]` — `appendTaskLog(logs: string[], message?: string): string[]`; `[web/hooks/useKnowledgeProgress.ts:taskStateAfterProgress]` — `taskStateAfterProgress(current: TaskState, expectedTaskId: string | undefined, progress: ProgressInfo, t: (key: string, options?: Record<string, unknown>) => string = (key) => key): TaskState`; `[web/hooks/useKnowledgeProgress.ts:useKnowledgeProgress]` — `useKnowledgeProgress(options?: UseKnowledgeProgressOptions)`.
- web/hooks/useLLMOptions.ts: `[web/hooks/useLLMOptions.ts:useLLMOptions]` — `useLLMOptions(loader = listLLMOptions)`.
- web/hooks/useMasteryOpening.ts: `[web/hooks/useMasteryOpening.ts:useMasteryOpening]` — `useMasteryOpening({ pathId, topicReady, hasMessages, sessionLoading, sessionError, sessionMode, isStreaming, submit, }: { pathId: string; topicReady: boolean; hasMessages: boolean; sessionLoading: boolean; sessionError: string | null; sessionMode: MasteryMode; isStreaming: boolean; submit: (content: string) => boolean; })`.
- web/hooks/useMasteryPathActivity.ts: `[web/hooks/useMasteryPathActivity.ts:MasteryConnectionState]`; `[web/hooks/useMasteryPathActivity.ts:MasteryPathActivity]`; `[web/hooks/useMasteryPathActivity.ts:ActivityFeed]`; `[web/hooks/useMasteryPathActivity.ts:EMPTY_FEED]`; `[web/hooks/useMasteryPathActivity.ts:mergeEventBatch]` — `mergeEventBatch(previous: ActivityFeed, pathId: string, since: number, batch: MasteryEvent[], headRevision?: number): ActivityFeed`; `[web/hooks/useMasteryPathActivity.ts:mergeSocketEnvelope]` — `mergeSocketEnvelope(previous: ActivityFeed, pathId: string, envelope: MasterySocketEnvelope): ActivityFeed`; `[web/hooks/useMasteryPathActivity.ts:latestRevision]` — `latestRevision(since: number, batch: MasteryEvent[]): number`; `[web/hooks/useMasteryPathActivity.ts:useMasteryPathActivity]` — `useMasteryPathActivity(pathId: string | null): MasteryPathActivity`.
- web/hooks/useMasteryStudySession.ts: `[web/hooks/useMasteryStudySession.ts:useMasteryStudySession]` — `useMasteryStudySession(pathId: string, routeSessionId?: string, courseId = "", requestedMode: MasteryMode = "study")`.
- web/hooks/useMcpServers.ts: `[web/hooks/useMcpServers.ts:useMcpServers]` — `useMcpServers(surface: McpSurface)`.
- web/hooks/useMeasuredHeight.ts: `[web/hooks/useMeasuredHeight.ts:useMeasuredHeight]` — `useMeasuredHeight<T extends HTMLElement>()`.
- web/hooks/useModalDialog.ts: `[web/hooks/useModalDialog.ts:useModalDialog]` — `useModalDialog(onClose: () => void, closeDisabled = false, returnFocusRef?: RefObject<HTMLElement | null>): RefObject<HTMLDivElement | null>`.
- web/hooks/usePickerOpen.ts: `[web/hooks/usePickerOpen.ts:usePickerOpen]` — `usePickerOpen(): boolean`.
- web/hooks/useResearchOutlineContinuation.ts: `[web/hooks/useResearchOutlineContinuation.ts:useResearchOutlineContinuation]` — `useResearchOutlineContinuation()`.
- web/hooks/useSetupSync.ts: `[web/hooks/useSetupSync.ts:useSetupSync]` — `useSetupSync(messages: ReadonlyArray<{ events?: StreamEvent[] }> | undefined): void`.
- `web/hooks/useSetupSync.ts` forwards `export type { AppLanguage };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/hooks/useSidebarResize.ts: `[web/hooks/useSidebarResize.ts:useSidebarResize]` — `useSidebarResize(disabled: boolean)`.
- web/hooks/useSmoothStreamText.ts: `[web/hooks/useSmoothStreamText.ts:revealStep]` — `revealStep(current: number, target: number, { maxCharsPerFrame = 120, minCharsPerFrame = 2, catchUpDivisor = 5, }: SmoothStreamOptions = {}): number`; `[web/hooks/useSmoothStreamText.ts:revealGapMs]` — `revealGapMs(length: number, { revealGapCharsPerMs = 100, maxRevealGapMs = 120 }: SmoothStreamOptions = {}): number`; `[web/hooks/useSmoothStreamText.ts:useSmoothStreamText]` — `useSmoothStreamText(content: string, isStreaming: boolean, options: SmoothStreamOptions = {}): string`.
- web/hooks/useTopicSourceLibrary.ts: `[web/hooks/useTopicSourceLibrary.ts:SourceCandidateKind]`; `[web/hooks/useTopicSourceLibrary.ts:SourceContainerKind]`; `[web/hooks/useTopicSourceLibrary.ts:SourceCandidate]`; `[web/hooks/useTopicSourceLibrary.ts:SourceLibrary]`; `[web/hooks/useTopicSourceLibrary.ts:SourceChildren]`; `[web/hooks/useTopicSourceLibrary.ts:KnowledgeBaseFiles]`; `[web/hooks/useTopicSourceLibrary.ts:useTopicSourceLibrary]` — `useTopicSourceLibrary(tr: Translate)`; `[web/hooks/useTopicSourceLibrary.ts:toggleSourceSelection]` — `toggleSourceSelection(selected: Set<string>, key: string, candidates: readonly SourceCandidate[]): Set<string>`; `[web/hooks/useTopicSourceLibrary.ts:hydrateTopicSource]` — `hydrateTopicSource(candidate: SourceCandidate): Promise<TopicSourceInput>`; `[web/hooks/useTopicSourceLibrary.ts:sourceRequest]` — `sourceRequest<T>(path: string, workspaceId = ''): Promise<T>`.
- web/hooks/useVoiceAutoplay.ts: `[web/hooks/useVoiceAutoplay.ts:useVoiceAutoplayPreference]` — `useVoiceAutoplayPreference()`; `[web/hooks/useVoiceAutoplay.ts:useVoiceAutoplay]` — `useVoiceAutoplay(scopeKey?: string)`.
- web/hooks/useVoiceMathSpeak.ts: `[web/hooks/useVoiceMathSpeak.ts:useVoiceMathSpeakPreference]` — `useVoiceMathSpeakPreference()`.
- web/hooks/useVoiceRecorder.ts: `[web/hooks/useVoiceRecorder.ts:RecorderState]`; `[web/hooks/useVoiceRecorder.ts:useVoiceRecorder]` — `useVoiceRecorder(onTranscript: (text: string) => void, options: { enabled?: boolean } = {})`; returns state/error and `toggle`, `start`, `stop`, `cancel`.
- web/hooks/useWorkspaceBinding.ts: `[web/hooks/useWorkspaceBinding.ts:useWorkspaceBinding]` — `useWorkspaceBinding(state: BindingState, configureSession: (patch: { workspaceId: string | null }, key: string) => void)`.
- web/hooks/useWorkspaceChatActions.ts: `[web/hooks/useWorkspaceChatActions.ts:useWorkspaceChatActions]` — `useWorkspaceChatActions(options: { pinnedCapability?: string } = {})`.

## Depends on / used by

External imports: `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/chat/home/ContextBudgetChip.tsx`, `web/components/mcp/surface.ts`, `web/context/app-shell-storage.ts`, `web/features/capabilities/presentation.tsx`, `web/features/capabilities/useCapabilityCatalog.ts`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/model/protocol.ts`, `web/features/chat/transport/command-delivery.ts`, `web/features/knowledge/api/catalog.ts`, `web/features/knowledge/api/engines.ts`, `web/features/knowledge/api/files.ts`, `web/features/knowledge/api/folders.ts`, `web/features/knowledge/model/types.ts`, `web/i18n/languages.ts`, `web/lib/api.ts`, `web/lib/auth.ts`, `web/lib/course-session-scope.ts`, `web/lib/ima-connection.ts`, `web/lib/knowledge-helpers.ts`, `web/lib/learning-api.ts`, `web/lib/learning-library.ts`, `web/lib/learning-routes.ts`, `web/lib/llm-options-state.ts`, `web/lib/llm-options.ts`, `web/lib/mastery-mode.ts`, `web/lib/mastery-study-route.ts`, `web/lib/mastery-ws.ts`, `web/lib/mcp-api.ts`, `web/lib/mcp-store.ts`, `web/lib/notebook-api.ts`, `web/lib/partner-groups-api.ts`, `web/lib/partners-api.ts`, `web/lib/pending-prompt.ts`, `web/lib/research-types.ts`, `web/lib/session-api.ts`, `web/lib/session-events.ts`, `web/lib/setup-signals.ts`, `web/lib/sidebar-layout.ts`, `web/lib/single-flight.ts`, `web/lib/subagents-api.ts`, `web/lib/theme.ts`, `web/lib/tools-settings.ts`, `web/lib/voice-mime.ts`, `web/lib/workspace-drafts.ts`, `web/lib/workspace-mode.ts`, `web/lib/workspace-scope.ts`, `web/lib/workspaces-api.ts`, `web/shared/storage/index.ts`.
Observed direct importers: `web/app/(workspace)/kanban/page.tsx`, `web/app/(workspace)/learning/books/components/BookCreator.tsx`, `web/app/(workspace)/learning/mastery/[pathId]/page.tsx`, `web/app/(workspace)/partners/[partnerId]/page.tsx`, `web/components/activity/ActivityOrb.tsx`, `web/components/auth/AdminLink.tsx`, `web/components/auth/LogoutButton.tsx`, `web/components/chat/home/AgentSelector.tsx`, `web/components/chat/home/AskUserOptions.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/ChatMarkdownNoteTab.tsx`, `web/components/chat/home/ComposerResources.tsx`, `web/components/chat/home/KnowledgeSelector.tsx`, `web/components/chat/home/MasteryQuestionCard.tsx`, `web/components/chat/home/ModelSelector.tsx`, `web/components/chat/home/PersonaSelector.tsx`, `web/components/chat/home/ResourceSelector.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/components/cli-apps/CliAppsSection.tsx`, `web/components/common/AssistantResponse.tsx`, `web/components/courses/OrganizedSessionList.tsx`, `web/components/knowledge/CreateKbModal.tsx`, `web/components/knowledge/EmbeddingModelSelector.tsx`, `web/components/knowledge/ImaConnectionFields.tsx`, `web/components/knowledge/KbDocumentsSection.tsx`, `web/components/knowledge/KbFilesTab.tsx`, `web/components/knowledge/KbIndexVersionsSection.tsx`, `web/components/knowledge/KbLinkedFoldersSection.tsx`, `web/components/knowledge/KbTaskLogs.tsx`, `web/components/knowledge/KbUpdateHistory.tsx`, `web/components/knowledge/KnowledgeBaseDetail.tsx`, `web/components/knowledge/KnowledgePage.tsx`, `web/components/layout/AppShell.tsx`, `web/components/learning/LibraryWorkspace.tsx`, `web/components/learning/practice/ReviewHome.tsx`, `web/components/mcp/McpAdminRegistry.tsx`, `web/components/partners/PartnerChat.tsx`, `web/components/partners/SoulPicker.tsx`, `web/components/partners/group/PartnerGroupChat.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/components/reading/AnnotationPopover.tsx`, `web/components/reading/library/FolderDialog.tsx`, `web/components/reading/library/ReadingFolder.tsx`, `web/components/reading/workspace/ReadingCompanion.tsx`, `web/components/reading/workspace/ReadingComposer.tsx`, `web/components/settings/RegistryControls.tsx`, `web/components/sidebar/SidebarNav.tsx`, `web/components/sidebar/SidebarShell.tsx`, `web/components/space/McpStoreSection.tsx`, `web/components/space/learning/ConfirmDialog.tsx`, `web/components/space/learning/CreateTopicWizard.tsx`, `web/components/space/learning/EditTopicRouteDialog.tsx`, `web/components/space/learning/MasteryComposer.tsx`, `web/components/space/learning/MasteryStudy.tsx`, `web/components/space/learning/TopicWizardSteps.tsx`, `web/components/tasks/TaskColorPicker.tsx`, `web/components/watching/WatchingBrowser.tsx`, `web/components/workspaces/WorkspacePill.tsx`, `web/components/workspaces/WorkspaceSwitcher.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/features/chat/messages/ChatMessageList.tsx`, `web/features/co-writer/components/CoWriterWorkspace.tsx`, `web/features/knowledge/components/engines/EngineDetail.tsx`, `web/features/settings/sections/DataMigrationSettingsSection.tsx`, `web/features/settings/sections/models/VoicePlaybackPrefs.tsx`.

## Invariants

- `[web/hooks/useDevice.ts:DEVICE_BREAKPOINTS]` defines mobile below 768, tablet 768–1023 and desktop at least 1024; shared lazy MediaQueryList objects back `useSyncExternalStore`. SSR returns desktop; CSS owns initial visual branching. See [mobile evidence](mobile.md).
- Hook names/declarations in Interface enumerate shared entry points; individual network/storage lifecycles below remain explicit call sites rather than a claim that all hooks have one cache or cancellation policy.

- `[web/hooks/useMasteryStudySession.ts:useMasteryStudySession]` has an explicit failure branch: `throw new Error( t( "This session belongs to a different topic. Open a session from this topic instead.", ), );`.
- `[web/hooks/useMcpServers.ts:useMcpServers]` has an explicit failure branch: `throw new Error("no authorization URL");`.
- `[web/hooks/useTopicSourceLibrary.ts:sourceRequest]` has an explicit failure branch: `throw new Error('Could not load source (${response.status})')`.
- `[web/hooks/useVoiceRecorder.ts:useVoiceRecorder]` has an explicit failure branch: `throw new Error( detail?.detail || 'Transcription failed (HTTP ${resp.status}).', );`.

## Side Effects

- `[web/hooks/useVoiceRecorder.ts:useVoiceRecorder]` requests microphone permission through getUserMedia, owns MediaRecorder plus its MediaStream tracks, buffers nonempty audio chunks and posts multipart audio to /api/voice/stt after ordinary Stop. It releases tracks, updates recording/transcribing/error state and invokes the latest transcript callback on nonempty text for the current capture generation. Cancel, disable and unmount invalidate that generation, abort STT, detach callbacks before stopping and discard the clip. Late permission streams are released, and obsolete response/error/finally callbacks cannot change a newer attempt. No automatic capture or Interactive activation is provided.
- `[web/hooks/useKnowledgeProgress.ts:useKnowledgeProgress]` owns per-KB progress WebSockets alongside credentials-enabled task EventSource streams. Current-socket/source and task-ID checks discard stale events; terminal progress settles task state and closes the active transports. WebSocket retry grows from500ms to a5s cap and resets on open; EventSource reconnects itself while the progress socket remains the terminal-state fallback. Starting/resuming binds the current task, dismissal/KB cleanup closes corresponding transports, and unmount closes all sockets/EventSources plus retry timers. Task/progress/log/callback state is updated on those guarded event branches rather than merely registering listeners.

- `web/hooks/use-linger-expand.ts`: explicit calls to `setTimeout`.
- `web/hooks/use-outside-click.ts`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/hooks/useChatAutoScroll.ts`: explicit calls to `requestAnimationFrame`, `container.addEventListener`, `container.removeEventListener`, `cancelAnimationFrame`.
- `web/hooks/useCollapsiblePanel.ts`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`.
- `web/hooks/useDevice.ts`: explicit calls to `q.addEventListener`, `q.removeEventListener`.
- `web/hooks/useDragSort.ts`: explicit calls to `requestAnimationFrame`, `cancelAnimationFrame`, `document.removeEventListener`, `document.addEventListener`.
- `web/hooks/useKnowledgeHistory.ts`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`, `window.addEventListener`, `window.removeEventListener`.
- `web/hooks/useKnowledgeProgress.ts`: explicit calls to `socket?.close`, `sourcesRef.current[kbName]?.close`, `s.close`, `previous?.close`, `socket.close`, `setTimeout`, `source.addEventListener`.
- `web/hooks/useMasteryPathActivity.ts`: explicit calls to `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`.
- `web/hooks/useMasteryStudySession.ts`: explicit calls to `router.replace`.
- `web/hooks/useMcpServers.ts`: explicit calls to `window.confirm`, `window.open`.
- `web/hooks/useModalDialog.ts`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/hooks/useSetupSync.ts`: explicit calls to `apiFetch`.
- `web/hooks/useSidebarResize.ts`: explicit calls to `browserStorage.readRaw`, `window.addEventListener`, `window.removeEventListener`, `browserStorage.writeRaw`.
- `web/hooks/useSmoothStreamText.ts`: explicit calls to `cancelAnimationFrame`, `requestAnimationFrame`.
- `web/hooks/useTopicSourceLibrary.ts`: explicit calls to `apiFetch`.
- `web/hooks/useVoiceAutoplay.ts`: explicit calls to `apiFetch`, `browserStorage.readRaw`, `browserStorage.writeRaw`, `window.addEventListener`, `window.removeEventListener`.
- `web/hooks/useVoiceMathSpeak.ts`: explicit calls to `apiFetch`, `window.addEventListener`, `window.removeEventListener`.
- `web/hooks/useVoiceRecorder.ts`: explicit calls to `apiFetch`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

## I4 speech and active policy boundaries

`lib/speech-playback.ts` is the one lazy speech arbiter used by manual ordinary
reading, fresh ordinary autoplay and explanation playback. It owns each audio
object, object URL, request abort and attempt; replacement fences delayed request
bodies and play promises. Teaching holds suppress ordinary playback without
changing saved autoplay preferences. Fresh concise replies encountered during a
hold are consumed, so releasing the hold cannot backfill old speech.

`useExplainerPlayback` creates media only for a current verified PLAY effect. It
issues whole-delivery evidence only for an unskipped natural end whose continuous
played ranges cover zero through duration; the minimum duration guard is an
engineering rejection of absurdly short results, not an acoustic quality claim.

`useQuietFoundation` supplies Home renderer/narration/speech/persistence ports to
the existing coordinator. It keeps explicit pending mode and source maps local,
restores known checkpoints paused, and uses the same serialized bridge CAS writer.
`createExplanationPolicyMonitor` polls every two seconds while an experience has
run authority, skipping polls while an authorization is pending. Each uncached
request has a two-second deadline; false, unknown or failed policy stops local
media within the declared four-second foreground bound. Definite denial disables
the feature. Temporary failure publishes `policy_unavailable`, cancels work and
keeps the last confirmed capability and target for explicit Retry. Obsolete
epochs and disposed/aborted owners cannot change a newer intent.
Fresh affirmative checks are also required before generation, synthesis and
playback. A later successful refresh never grants automatic Resume.

Checkpoint persistence failure is separately classified as
`checkpoint_unavailable`; it cannot masquerade as policy denial. Retry still
requires a saved checkpoint before fresh policy and provider/media checks.

`useVoiceRecorder` retains its ordinary default behavior. Its optional `enabled`
revocation guard prevents a pending old permission result from constructing a
recorder after Quiet begins; Quiet hides the ordinary capture control. No Quiet
path requests microphone permission or creates a recorder.

## I5 shared child retirement

`useQuietFoundation` accepts one registered question-retirement port from the
Little Aven bridge. Mode reselection, Home input and REQUEST_BATCH await this
port as well as derived narration retirement; unconfirmed drain refuses the new
request. Input fences include coordinator epoch while recognizing only their own
pending-start policy transition. A cap can cancel an armed, unbound Quiet start.

Displayed exploration answer requests register beside Home source receipts in
the same map and use the existing narration client and playback arbiter. The
answer child session owns the derived turn; the immutable source parent remains
separate. Quote-only or unverifiable anchors remain text-only, with a message.

## I7 ordinary recorder cancellation seam

`useVoiceRecorder` adds explicit `cancel()` while retaining `idle`, `recording`
and `transcribing` and ordinary Stop-to-transcribe behavior. Cancel, disable and
unmount invalidate the capture generation, abort pending STT, detach recorder
callbacks before stopping, discard unsent chunks and release tracks. Late
permission streams are released; obsolete media, transcript, failure and final
state callbacks cannot affect a newer attempt. A pending permission also blocks
duplicate Start calls. Permission/device/STT failure requires explicit retry.

This is F22 lifecycle plumbing, not hands-free input or an Interactive state
machine. HTTP abort is best effort and does not prove provider-side retirement.
No transcript is automatically admitted as an Explainer question. F21 and its
onset-bound routing/retirement remain blocked until the separate real S-VOICE
spike selects a viable mechanism. No VAD dependency or mode activation is added.
