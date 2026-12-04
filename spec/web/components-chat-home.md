# Web components-chat-home

## Staged Interactive presentation boundary (2026-11-02)

The existing shared player uses the actual experience mode for its heading and
Exit label; it remains the single teaching-control surface. Isolated
`InteractiveVoiceControls` adds an explicit listening button, visible/live mic
state, labelled recognized-text fields and deliberate text recovery. Pending
routing, retained and unconfirmed requests cannot be resent through this surface.
`LearningModePicker` provides native radio choices for Chat, Step by step, Quiet
and Interactive in Home. Selecting a choice starts no work; Send and Enter use
the selected path. Unavailable choices remain visible and disabled. The
choices render as a compact, horizontally centered icon group inside the composer;
each retains a localized accessible name and a tooltip with its mode description.
The selected mode hint remains available to screen readers. Existing
non-Home composer callers retain their prior controls. Interactive uses the same
ordinary-recorder exclusion as Quiet, including before its first lesson starts.
Quiet remains microphone-independent and its existing ordinary-recorder exclusion
also protects any staged audio experience using the shared foundation.

## Overview

Chat home/session presentation, composer/resource/model/agent selection, continuation cards, trace/activity panels and nested viewer bridges.

## Key files

This contract owns 47 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/chat/home/AgentSelector.tsx` | `AgentSelector` |
| `web/components/chat/home/AskUserOptions.tsx` | `AskUserOption`, `AskUserQuestion`, `AskUserPayload`, `AskUserAnswer`, `AskUserCardData`, `extractAskUserPayload`, `MessageSegment`, `extractMessageSegments`, `leadingTraceEvents`, `AskUserOptions` |
| `web/components/chat/home/AttachmentProcessingStatus.tsx` | `AttachmentProcessingStatus` |
| `web/components/chat/home/CapabilityConfigCard.tsx` | `ConfigurableCapability` |
| `web/components/chat/home/ChatComposer.module.css` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/components/chat/home/ChatComposer.tsx` | `ChatComposer` |
| `web/components/chat/home/ChatMarkdownNoteTab.tsx` | `ChatMarkdownNoteTab` |
| `web/components/chat/home/ChatViewerBridges.tsx` | `ChatViewerBridges` |
| `web/components/chat/home/ComposerInput.tsx` | `ComposerInputHandle`, `shouldOpenAtPopup`, `stripTrailingAtMention`, `atMentionQuery`, `matchingSlashCommands`, `shouldOpenSlashPopup`, `ComposerInput` |
| `web/components/chat/home/ComposerRail.tsx` | `RailSlot` |
| `web/components/chat/home/ComposerResources.tsx` | `ComposerResourceItem`, `ComposerResources` |
| `web/components/chat/home/ConsultationTabBody.tsx` | `ConsultationTabBody` |
| `web/components/chat/home/ContextBudgetChip.tsx` | `ContextBudgetSegment`, `ContextBudget`, `ContextBudgetChip` |
| `web/components/chat/home/ChatDocumentStage.tsx` | `ChatDocumentStageProps`, `ChatDocumentStage` (default export) |
| `web/components/chat/home/ReadingAskChip.tsx` | `ReadingAskChip` (default export) |
| `web/components/chat/home/ContinueReadingChip.tsx` | `ContinueReadingChip` (default export) |
| `web/components/chat/home/useDocumentContinuity.ts` | `useDocumentContinuity` |
| `web/components/chat/home/ContextReferenceTree.tsx` | `ContextTreeItem`, `ContextReferenceTree` |
| `web/components/chat/home/DocumentPeek.tsx` | `DocumentPeek` (default export) |
| `web/components/chat/home/DocumentPeekRegion.tsx` | `DocumentPeekRegionProps`, `DocumentPeekRegion` (default export) |
| `web/components/chat/home/CourseHandoffCard.tsx` | `CourseHandoffCards` |
| `web/components/chat/home/CoursePill.tsx` | `CoursePill` |
| `web/components/chat/home/KnowledgeSelector.tsx` | `KnowledgeSelector` |
| `web/components/chat/home/LazySessionViewerPanel.tsx` | Re-export facade |
| `web/components/chat/home/MasteryHandoffCard.tsx` | `MasteryHandoffCards` |
| `web/components/chat/home/MasteryQuestionCard.tsx` | `MasteryQuestionCard` |
| `web/components/chat/home/MasterySourcePresentation.tsx` | `MasterySourcePresentation` |
| `web/components/chat/home/ModelSelector.tsx` | `ModelSelector` |
| `web/components/chat/home/PartnerDraftCard.tsx` | `PartnerDraftCard` |
| `web/components/chat/home/PartnerGroupSelector.tsx` | `PartnerGroupSelector` |
| `web/components/chat/home/PartnerSelector.tsx` | `PartnerSelector` |
| `web/components/chat/home/PersonaSelector.tsx` | `PersonaSelector` |
| `web/components/chat/home/ResourceReuse.tsx` | `useResourceReusePolicy`, `ResourceReuseContext`, `useResourceReuse`, `ResourceReuseControl` |
| `web/components/chat/home/ResourceSelector.tsx` | `ResourceSelector` |
| `web/components/chat/home/SelectedResources.tsx` | `SelectedResources` |
| `web/components/chat/home/SessionActivityPanel.tsx` | `ACTIVITY_LABEL`, `ACTIVITY_TILE`, `ACTIVITY_ROW_HOVER`, `ActivityBody` |
| `web/components/chat/home/session-evidence.ts` | `EvidenceRow`, `EvidenceSeen`, `EvidenceEntry`, `ReceiptRow`, `buildEvidenceRows`, `withReceipts`, `fetchReceipts`, `EvidenceResolution`, `resolveEvidence` |
| `web/components/chat/home/SessionLoadingView.tsx` | `SessionLoadingView` |
| `web/components/chat/home/SessionViewerPanel.tsx` | `SessionViewerPanelHandle`, `SessionViewerPanelProps` |
| `web/components/chat/home/SetupCredentialCard.tsx` | `SetupCredentialCard` |
| `web/components/chat/home/StandaloneComposer.tsx` | `StandaloneComposerSubmission` |
| `web/components/chat/home/StarterSuggestions.tsx` | `StarterSuggestions` |
| `web/components/chat/home/SubagentRunTranscript.tsx` | `SubagentRunTranscript` |
| `web/components/chat/home/SubagentTabBody.tsx` | `SubagentTabBody` |
| `web/components/chat/home/ToolbarLabel.tsx` | `ToolbarLabel` |
| `web/components/chat/home/TurnNavigator.tsx` | `TurnNavigator` |
| `web/components/chat/home/composer-field.tsx` | `INPUT_CLS`, `Field`, `CollapsibleConfigSection` |

## Interface

- web/components/chat/home/AgentSelector.tsx: `[web/components/chat/home/AgentSelector.tsx:AgentSelector]` (default export).
- web/components/chat/home/AskUserOptions.tsx: `[web/components/chat/home/AskUserOptions.tsx:AskUserOption]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserQuestion]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserPayload]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserAnswer]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserCardData]`; `[web/components/chat/home/AskUserOptions.tsx:extractAskUserPayload]` — `extractAskUserPayload(events: StreamEvent[] | undefined, { streaming = false }: { streaming?: boolean } = {}): AskUserCardData | null`; `[web/components/chat/home/AskUserOptions.tsx:MessageSegment]`; `[web/components/chat/home/AskUserOptions.tsx:extractMessageSegments]` — `extractMessageSegments(events: StreamEvent[] | undefined, answerContent = "", { streaming = false, documentPeeks = false }: { streaming?: boolean; documentPeeks?: boolean } = {}): MessageSegment[]`; `[web/components/chat/home/AskUserOptions.tsx:leadingTraceEvents]` — `leadingTraceEvents(events: StreamEvent[] | undefined, segments: MessageSegment[]): StreamEvent[]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserOptions]`.
- web/components/chat/home/AttachmentProcessingStatus.tsx: `[web/components/chat/home/AttachmentProcessingStatus.tsx:AttachmentProcessingStatus]` (default export) — `AttachmentProcessingStatus({ items, }: { items: AttachmentProcessingItem[]; })`.
- web/components/chat/home/CapabilityConfigCard.tsx: `[web/components/chat/home/CapabilityConfigCard.tsx:ConfigurableCapability]`.
- web/components/chat/home/ChatComposer.tsx: `[web/components/chat/home/ChatComposer.tsx:ChatComposer]` (default export).
- web/components/chat/home/ChatMarkdownNoteTab.tsx: `[web/components/chat/home/ChatMarkdownNoteTab.tsx:ChatMarkdownNoteTab]` (default export) — `ChatMarkdownNoteTab({ sessionId, }: { sessionId: string | null; })`.
- web/components/chat/home/ChatViewerBridges.tsx: `[web/components/chat/home/ChatViewerBridges.tsx:ChatViewerBridges]` — `ChatViewerBridges({ viewerPanelRef, }: { viewerPanelRef: React.MutableRefObject<SessionViewerPanelHandle | null>; })`.
- web/components/chat/home/ComposerInput.tsx: `[web/components/chat/home/ComposerInput.tsx:ComposerInputHandle]`; `[web/components/chat/home/ComposerInput.tsx:shouldOpenAtPopup]` — `shouldOpenAtPopup(value: string, cursorPos: number): boolean`; `[web/components/chat/home/ComposerInput.tsx:stripTrailingAtMention]` — `stripTrailingAtMention(value: string): string`; `[web/components/chat/home/ComposerInput.tsx:atMentionQuery]` — `atMentionQuery(value: string, cursorPos: number): string`; `[web/components/chat/home/ComposerInput.tsx:matchingSlashCommands]` — `matchingSlashCommands(value: string, cursorPos: number, enabled: readonly SlashCommand[] = ["persona", "language"]): SlashCommand[]`; `[web/components/chat/home/ComposerInput.tsx:shouldOpenSlashPopup]` — `shouldOpenSlashPopup(value: string, cursorPos: number): boolean`; `[web/components/chat/home/ComposerInput.tsx:ComposerInput]`.
- web/components/chat/home/ComposerRail.tsx: `[web/components/chat/home/ComposerRail.tsx:RailSlot]` — `RailSlot({ children, onClear, clearLabel, }: { children: React.ReactNode; onClear?: () => void; clearLabel?: string; })`.
- web/components/chat/home/ComposerResources.tsx: `[web/components/chat/home/ComposerResources.tsx:ComposerResourceItem]`; `[web/components/chat/home/ComposerResources.tsx:ComposerResources]` (default export) — `ComposerResources({ items, open, onOpenChange, requestedKey, onBack, triggerRef, panelRef, materials, selectedCount = 0, }: { selectedCount?: number; items: ComposerResourceItem[]; open: boolean; onOpenChange: (open: boolean) => void; requestedKey?: string; onBack: () => void; triggerRef: RefObject<HTMLButtonElement | null>; panelRef: RefObject<HTMLDivElement | null>; materials: (query: string) => ReactNode; })`.
- web/components/chat/home/ConsultationTabBody.tsx: `[web/components/chat/home/ConsultationTabBody.tsx:ConsultationTabBody]` (default export) — `ConsultationTabBody({ tabEvents, sessionId, }: { tabEvents: StreamEvent[] sessionId: string | null })`.
- web/components/chat/home/ContextBudgetChip.tsx: `[web/components/chat/home/ContextBudgetChip.tsx:ContextBudgetSegment]`; `[web/components/chat/home/ContextBudgetChip.tsx:ContextBudget]`; `[web/components/chat/home/ContextBudgetChip.tsx:ContextBudgetChip]` (default export) — `ContextBudgetChip({ budget, }: { budget: ContextBudget; })`.
- web/components/chat/home/ContextReferenceTree.tsx: `[web/components/chat/home/ContextReferenceTree.tsx:ContextTreeItem]`; `[web/components/chat/home/ContextReferenceTree.tsx:ContextReferenceTree]` (default export).
- web/components/chat/home/CourseHandoffCard.tsx: `[web/components/chat/home/CourseHandoffCard.tsx:CourseHandoffCards]`.
- web/components/chat/home/CoursePill.tsx: `[web/components/chat/home/CoursePill.tsx:CoursePill]` — `CoursePill({ courses, courseId, onSelect, needsCourse, }: { courses: StudyCourse[]; courseId: string; onSelect: (courseId: string) => void; /** True in Course Study, where an unbound conversation cannot do anything. */ needsCourse: boolean; })`.
- web/components/chat/home/KnowledgeSelector.tsx: `[web/components/chat/home/KnowledgeSelector.tsx:KnowledgeSelector]` (default export) — `KnowledgeSelector({ knowledgeBases, selected, onToggle, placement = "top", pinned = false, embedded = false, }: { knowledgeBases: { id?: string; name: string; provenance_label?: string }[]; selected: string[]; onToggle: (name: string) => void; placement?: "top" | "bottom"; /** Keep the label visible instead of collapsing to the icon at rest. * Set by the composer rail, where there is room for it. */ pinned?: boolean; /** Render the picker contents inside a shared resource panel. */ embedded?: boolean; })`.
- `web/components/chat/home/LazySessionViewerPanel.tsx` forwards `export type { SessionViewerPanelHandle } from "./SessionViewerPanel";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/components/chat/home/SessionViewerPanel.tsx:SessionViewerPanelHandle]`.
- web/components/chat/home/MasteryHandoffCard.tsx: `[web/components/chat/home/MasteryHandoffCard.tsx:MasteryHandoffCards]`.
- web/components/chat/home/MasteryQuestionCard.tsx: `[web/components/chat/home/MasteryQuestionCard.tsx:MasteryQuestionCard]`.
- web/components/chat/home/MasterySourcePresentation.tsx: `[web/components/chat/home/MasterySourcePresentation.tsx:MasterySourcePresentation]` — `MasterySourcePresentation({ events }: { events: StreamEvent[] })`.
- web/components/chat/home/ModelSelector.tsx: `[web/components/chat/home/ModelSelector.tsx:ModelSelector]` (default export).
- web/components/chat/home/PartnerDraftCard.tsx: `[web/components/chat/home/PartnerDraftCard.tsx:PartnerDraftCard]`.
- web/components/chat/home/PartnerGroupSelector.tsx: `[web/components/chat/home/PartnerGroupSelector.tsx:PartnerGroupSelector]` (default export) — `PartnerGroupSelector({ groups, selected, onSelect, error, loading, }: { groups: PartnerGroup[] selected: string | null onSelect: (id: string | null) => void error: boolean loading: boolean })`.
- web/components/chat/home/PartnerSelector.tsx: `[web/components/chat/home/PartnerSelector.tsx:PartnerSelector]` (default export) — `PartnerSelector({ partners, selected, onSelect, loading, error, }: { partners: PartnerInfo[] selected: string | null onSelect: (id: string | null) => void loading: boolean error: boolean })`.
- web/components/chat/home/PersonaSelector.tsx: `[web/components/chat/home/PersonaSelector.tsx:PersonaSelector]` (default export).
- web/components/chat/home/ResourceReuse.tsx: `[web/components/chat/home/ResourceReuse.tsx:useResourceReusePolicy]` — `useResourceReusePolicy(scope: string, continuityKey?: number)`; `[web/components/chat/home/ResourceReuse.tsx:ResourceReuseContext]`; `[web/components/chat/home/ResourceReuse.tsx:useResourceReuse]` — `useResourceReuse()`; `[web/components/chat/home/ResourceReuse.tsx:ResourceReuseControl]` — `ResourceReuseControl({ kind }: { kind: ResourceKind })`.
- web/components/chat/home/ResourceSelector.tsx: `[web/components/chat/home/ResourceSelector.tsx:ResourceSelector]` (default export) — `ResourceSelector({ kind, options, selected, onToggle, placement = "top", pinned = false, embedded = false, }: { kind: "skills" | "mcp"; options: WorkspaceResourceOption[]; selected: string[]; onToggle: (id: string) => void; placement?: "top" | "bottom"; /** Keep the label visible instead of collapsing to the icon at rest. */ pinned?: boolean; /** Render the picker contents inside a shared resource panel. */ embedded?: boolean; })`.
- web/components/chat/home/SelectedResources.tsx: `[web/components/chat/home/SelectedResources.tsx:SelectedResources]` (default export) — `SelectedResources({ items, }: { items: ContextTreeItem[]; })`.
- web/components/chat/home/SessionActivityPanel.tsx: `[web/components/chat/home/SessionActivityPanel.tsx:ACTIVITY_LABEL]`; `[web/components/chat/home/SessionActivityPanel.tsx:ACTIVITY_TILE]`; `[web/components/chat/home/SessionActivityPanel.tsx:ACTIVITY_ROW_HOVER]`; `[web/components/chat/home/SessionActivityPanel.tsx:ActivityBody]` — `ActivityBody({ activity, open, sessionId, onOpenAttachment, onOpenDocument, configSection, }: { activity: SessionActivity; open: boolean; sessionId: string | null; onOpenAttachment: (a: MessageAttachment) => void; onOpenDocument: (peek: ReaderGotoPayload, presentation: "focused" | "workspace") => void; configSection?: ReactNode; })`.
- web/components/chat/home/session-evidence.ts: `[web/components/chat/home/session-evidence.ts:EvidenceRow]`; `[web/components/chat/home/session-evidence.ts:EvidenceSeen]`; `[web/components/chat/home/session-evidence.ts:EvidenceEntry]`; `[web/components/chat/home/session-evidence.ts:ReceiptRow]`; `[web/components/chat/home/session-evidence.ts:buildEvidenceRows]` — `buildEvidenceRows(results: readonly StreamEvent[]): EvidenceRow[]`; `[web/components/chat/home/session-evidence.ts:withReceipts]` — `withReceipts(rows, receipts): EvidenceEntry[]`; `[web/components/chat/home/session-evidence.ts:fetchReceipts]` — `fetchReceipts(sessionId: string): Promise<ReceiptRow[]>`; `[web/components/chat/home/session-evidence.ts:EvidenceResolution]`; `[web/components/chat/home/session-evidence.ts:resolveEvidence]` — `resolveEvidence(row: EvidenceRow): Promise<EvidenceResolution>`. Imported only by `SessionActivityPanel.tsx`.
- `web/components/chat/home/SessionActivityPanel.tsx` forwards `export type {
   AttachmentWithOrigin,
   SessionActivity,
   SpaceReferenceSummary,
   ToolUsage,
 } from "@/lib/session-activity";`; `export { buildSessionActivity } from "@/lib/session-activity";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/lib/session-activity.ts:AttachmentWithOrigin]`, `[web/lib/session-activity.ts:SessionActivity]`, `[web/lib/session-activity.ts:SpaceReferenceSummary]`, `[web/lib/session-activity.ts:ToolUsage]`, `[web/lib/session-activity.ts:buildSessionActivity]`.
- web/components/chat/home/SessionLoadingView.tsx: `[web/components/chat/home/SessionLoadingView.tsx:SessionLoadingView]` (default export) — `SessionLoadingView({ onCancel, failed = false, onRetry, }: SessionLoadingViewProps)`.
- web/components/chat/home/SessionViewerPanel.tsx: `[web/components/chat/home/SessionViewerPanel.tsx:SessionViewerPanelHandle]`; `[web/components/chat/home/SessionViewerPanel.tsx:SessionViewerPanelProps]`.
- web/components/chat/home/SetupCredentialCard.tsx: `[web/components/chat/home/SetupCredentialCard.tsx:SetupCredentialCard]`.
- web/components/chat/home/StandaloneComposer.tsx: `[web/components/chat/home/StandaloneComposer.tsx:StandaloneComposerSubmission]`.
- `web/components/chat/home/StandaloneComposer.tsx` forwards `export type { StandaloneComposerProps };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/components/chat/home/StarterSuggestions.tsx: `[web/components/chat/home/StarterSuggestions.tsx:StarterSuggestions]` (default export) — `StarterSuggestions({ onPick, disabled = false, workspaceId = activeWorkspaceId(), }: { /** Send this text as the learner's message, starting the session. */ onPick: (prompt: string) => void; disabled?: boolean; workspaceId?: string; })`.
- web/components/chat/home/SubagentRunTranscript.tsx: `[web/components/chat/home/SubagentRunTranscript.tsx:SubagentRunTranscript]` (default export) — `SubagentRunTranscript({ events, className = "", }: { events: StreamEvent[]; className?: string; })`.
- web/components/chat/home/SubagentTabBody.tsx: `[web/components/chat/home/SubagentTabBody.tsx:SubagentTabBody]` (default export) — `SubagentTabBody({ tabEvents, sessionId, }: { tabEvents: StreamEvent[]; sessionId: string | null; })`.
- web/components/chat/home/ToolbarLabel.tsx: `[web/components/chat/home/ToolbarLabel.tsx:ToolbarLabel]` (default export) — `ToolbarLabel({ expanded, children, fullWidth = false, }: { expanded: boolean; children: ReactNode; fullWidth?: boolean; })`.
- web/components/chat/home/TurnNavigator.tsx: `[web/components/chat/home/TurnNavigator.tsx:TurnNavigator]` — `TurnNavigator({ entries, scrollRootRef, onJump, onJumpToBottom, }: { entries: ChatOutlineEntry[]; scrollRootRef: React.RefObject<HTMLDivElement | null>; /** Scroll the bubble carrying ''key'' into view and flash it. */ onJump: (key: string) => void; onJumpToBottom: () => void; })`.
- web/components/chat/home/composer-field.tsx: `[web/components/chat/home/composer-field.tsx:INPUT_CLS]`; `[web/components/chat/home/composer-field.tsx:Field]` — `Field({ label, width, children, }: { label: string; width?: string; children: ReactNode; })`; `[web/components/chat/home/composer-field.tsx:CollapsibleConfigSection]` — `CollapsibleConfigSection({ collapsed, summary, onToggleCollapsed, bodyClassName, children, }: { collapsed: boolean; summary?: string; onToggleCollapsed: () => void; bodyClassName?: string; children: ReactNode; })`.

### Selection Tutor reattach (PR1, spec/egm/design_draft.md TP3.2–TP3.5)

`SessionViewerPanel` behaves as below only while `lesson_experience.explorations` is on.
- **Opening a tutor tab.**
  - `openSelectionTutorTab` first looks up a per-session cached `listExplorations`.
  - A matching thread is reopened with `followupSessionId`, so no duplicate child session is created. Otherwise a fresh tab opens.
  - Opening is asynchronous; a failed lookup is not cached.
  - A first-open request delivered through the lazy panel's imperative ref
    survives development StrictMode effect replay. A real unmount fences its
    pending lookup, so late history cannot reopen or send from the old viewer.
- **Open tabs** persist under `dt:chat:viewer-tabs:${sessionId}` (`browserStorage`, inside try/catch). They are restored only for children the server still lists.
- **Anchor state.**
  - For `source_present`, the panel derives `ok` or `off_branch` from the `visibleMessageIds` prop (`buildVisiblePath` in `ChatWorkspace`).
  - The result is passed to the tab as `anchorState`.
- **Session change.** Tabs are wiped when the session changes, except when a draft (`null`) gets its first id.
- **Known limit.** The first reply navigates from `/chat` to `/chat/<id>`, which remounts the page. A tutor tab opened before that, with no message sent yet, is lost. A thread that has messages is recovered.
  A live explicit Quiet start names its first session through native history
  instead, preserving its pending teaching owner and mounted views.

### Lesson units renderer (PR2, spec/egm/design_draft.md TP2.5-TP2.6)

- `[web/components/chat/home/LessonUnits.tsx:LessonUnits]` takes `rawContent`, the display `content`, `lessonUnits`, `streaming`, `onExplore(unit, text, question?)` (a figure's "Ask about this" passes the learner's `question`; the figure gets `onExplore` as `onAsk` only while the unit can be explored) and `exploreDisabledReason`, plus `lessonFigures` (the stored `metadata.lesson_figures`, untrusted) and `figureSource` (present only with the server flag `lesson_experience.figures` and the reader: the chat's explanation coordinator, which stepped figures read). Only for a settled message with authoritative units, a non-empty list and a source, each unit mounts a lazy `FigureForUnit` inside its own `UnitsBoundary` (with a `log` prop, fallback `null`); anything else mounts nothing and loads nothing. `FigureForUnit` (lazy) validates once per list with `validateLessonFigures` and draws the bound figure with `FigureView` (titled SVG, `role="img"`, a generated text version in a `<details>`, `data-selection-ignore` on the root; `process_flow_v1` draws role outlines and a key, `sequence_lanes_v1` draws lanes with lifelines and ordered message arrows, with a participants line before the sentences). A plan with `steps` follows narration: `deriveFigureStep` (`web/lib/figure-steps.ts`) reads the coordinator snapshot through `useSyncExternalStore` and never writes to it; reading mode shows the complete figure. Every figure button, disclosure summary, select and textarea is at least 44 x 44 CSS px (`min-h-11`; buttons also `min-w-11`), as asserted by the `figure-journeys` Playwright project. `SessionViewerPanel.openSelectionTutorTab(selection, language, question?)` sends a figure question on both paths. With the explainer, it goes to the anchored thread. Without it, it goes to the manual thread: the panel waits for the thread lookup and never opens a speculative tab, loads an existing thread first, and shows "still answering" while the thread streams. A thread that cannot be placed, or a refused send, shows the error with Retry, and the question is kept. A question that hits the anchor guard gets the generic "could not open" error, not the advice to ask in text. Spec: `spec/egm/teaching_board_rung0_2/figure_slice_spec.md`.
- **What it renders.**
  - Settled with valid `lesson_units`: one `AssistantResponse` per unit, fed `normalizeMarkdownForDisplay(sliceByCodePoints(raw, start, end))`, in an element with `data-unit-id`, `data-unit-kind`, a roving `tabindex` (ArrowUp/ArrowDown move focus) and `Enter` to explore.
  - Streaming, or a legacy message with no `lesson_units`: provisional units from `lessonUnitsMetadata(raw)`. Display only.
  - Invalid, `fallback` or empty units, a live `<think` block, or a render error (error boundary): the whole message through one `AssistantResponse` on `content`, with a single `console.info` reason.
- **Explore.**
  - There is one hover/focus-revealed button per non-`next` unit.
  - `onExplore` fires only for settled units; while streaming the button is `aria-disabled` with "Available when this part finishes".
- **Reconcile.**
  - Units always use ordinal React keys (ids change as the last unit grows). On a match the DOM is unchanged.
  - On a rebuild (server boundaries differ) the units keep their DOM nodes by position: an unchanged unit keeps its text nodes, so a selection inside it survives, and the browser's scroll anchoring keeps the viewport steady. If focus was in a unit, it moves to the settled unit that now holds that unit's start offset, else to the container. (Changed 2026-10-30: rebuilds used to remount every unit.)
  - No custom scroll restoration beyond browser scroll anchoring; a selection inside a unit whose text changes is lost.

### Opening a tutor tab while the thread lookup is slow (2026-10-30)

- `openTutorTab` waits for the `/explorations` lookup (to reopen an existing thread) for at most `TUTOR_LOOKUP_WAIT_MS` (4 s). After that the tab opens as a new thread without unit fields, so a stalled lookup never swallows the click.
- When the lookup then resolves with an existing thread and nothing has been sent from that tab yet, the tab adopts the existing thread (`followupSessionId`), so no duplicate is created. If the learner already sent a message, the new thread stays.

### Learning actions on a selection (Slice 2, spec/egm/concepts_brief_slice2.md)

I2 (2026-10-31) propagates boolean/async acceptance through `StandaloneComposer`,
`ChatComposer` and `ComposerInput`. Only accepted submissions clear the submitted
text/resources; version checks preserve edits made while preparation or acceptance
was pending. Optional `allowRetainedInput` permits busy capture only when an
explicit retention handler is active. Default lesson/chat busy behavior remains
the existing path. This is an input/admission foundation; new learning modes and
real explanation ports remain disabled.

I1 (2026-10-31) mounts a disabled `ExplanationProvider` and portless bridge over
the shared Home/Little Aven/floating subtree. Existing selection actions,
generation, input and audio paths below remain the current behavior. The new
ownership boundary is documented in
[features-chat](features-chat.md#explanation-ownership-foundation-i1-2026-10-31);
integration of real explanation actions is a later slice.

Mounted by `ChatWorkspace` only while `GET /api/sessions/capabilities` lists `selection_actions`; otherwise the single "Ask Little Aven" button stays as before.
- **`SelectionLearningLayer`** (`web/components/chat/home/SelectionLearningLayer.tsx`), rendered inside `QuizFollowupProvider`:
  - **Menu.** `role="toolbar"` "Learning actions" beside the selection (bottom sheet below 768 px). It shows `selectionActionsFor(text, available)` from `web/lib/selection-actions.ts` (Derive only for a whole `$…$`/`$$…$$` formula, the server's own rule) plus "Ask Little Aven", which calls the existing `openSelectionTutor`. Selecting never sends anything. Buttons keep the selection (`pointerdown` default prevented). With `unavailableReason` (the source reply is live or unsaved) the actions are disabled and linked to the visible reason with `aria-describedby`.
  - **Keys.** Alt+L focuses the first enabled action; ArrowLeft/Right move within the toolbar. Escape, handled in the capture phase before the panel's own listener, closes the menu first (the selection stays), then the answer window.
  - **Run.** An action calls `viewerPanelRef.prepareSelectionTutorTab(selection, language)`, loads a stored thread with `loadFollowupThread`, refuses with a message while the thread is already answering, then `controller.sendMessage({questionKey, sessionId: followupSessionId, content: <server label>, config: buildSelectionTutorConfig(selection, action)})`. "Try another way" reuses the same tab context (no second lookup).
  - **Return.** Closing (Escape, ×, or a press outside) returns focus to the passage's message element without scrolling. The passage is marked with the CSS Custom Highlight `aven-selection-passage` while its answer is open. A session switch closes the window.
- **`SelectionAnswerWindow`** (`SelectionAnswerWindow.tsx`, loaded lazily): a non-modal `role="dialog"` named by the action label. It reads `useFollowupThread(questionKey)`, the same state as the side-panel tab, and renders the thread's latest assistant message with `AssistantThreadMessage` (exported from `QuizFollowupTabBody`). It shows the quoted passage, a loading state, errors with "Try again" (which clears the thread's stale error and stream flag), the other actions (disabled with "One answer at a time" while answering), "Earlier answers in Little Aven: N", and "Continue in Little Aven" (`revealTab`). Desktop: placed below the passage (above when there is more room there), clamped to the viewport, re-measured on scroll and resize from the live range. Phone: a bottom sheet. A polite status region announces loading, ready and failure.
- **Panel handle additions.** `prepareSelectionTutorTab(selection, language)` waits for the thread lookup (no fallback timer, so no duplicate thread), adds the tab without opening the panel (an open tab for the passage keeps its context) and resolves `{tabId, context}`. `revealTab(tabId)` activates it and opens the panel. `LazySessionViewerPanel` queues both like the other calls.
- **Thread loading.** `loadFollowupThread(controller, questionKey, sessionId)` in `QuizFollowupContext` is the one history loader; the tab body uses it too. `SendMessageInput.sessionId` continues a just-loaded stored thread before the thread state catches up.

### Nested tutor tabs (PR2, spec/egm/design_draft.md TP3.3)

- `SessionViewerPanel` opens tutor tabs through an internal `openTutorTab(selection, language, parent?)`. The public `openSelectionTutorTab` handle is unchanged and calls it without `parent`.
- **Nested open.**
  - The tab's `questionKey` is built from `selection.parentSessionId ?? sessionId`, so a nested selection is a child of the tutor thread.
  - The existing-thread lookup uses `listExplorations(selection.parentSessionId)`.
  - The tab's `tutorNesting` is `{depth: existing anchor depth ?? parent depth + 1, crumbs: [...parent crumbs, parent quote], parentTabId, root: parent root}`.
  - A root tab gets `{depth: 1, crumbs: [], parentTabId: null, root: {messageId, unitId}}`; the active context's depth is then replaced by the listed anchor depth when the server lists the thread.
- **Wiring into the body.** `QuizFollowupTabBody` receives `lessonReader` (from the reader capability), `onOpenNested` (only while the explorations flag is on) and `onBack` (only while the parent tab is open).
- **Selection answer heading.** The action label (including Explain) keeps its localized text and uses a restrained message-with-text icon in place of the sparkle mark.
- **Storage.** Only tabs with no `parentTabId` are persisted; nested tabs are not restored on reload.

### Lesson Continue control (PR3, spec/egm/design_draft.md TP4.4)

- `[web/components/chat/home/LessonContinue.tsx:LessonContinue]` takes `{next, disabled?, onContinue}` and renders one button named "Continue" inside `[data-lesson-continue]`. `next` is only the tooltip, because the reply already ends with its own "Next: ..." line.
- `ChatMessageList` decides when it shows (see features-chat PR3). It sits below the message's action row.

### Lesson-start button in the composer (PR3)

- `ChatComposer` takes an optional `onSendLessonStart(content)`. Without it (the Little Aven composer, mastery, reading) nothing renders.
- With it, a secondary icon button named "Teach me this step by step" sits in the action cluster before the voice button.
  - It is disabled when the text is empty or an ordinary turn is streaming.
  - A click uses the same admission checks and the same clear/focus-restore path as Send (`doSend`), then calls `onSendLessonStart`.
  - A per-message ref makes a second click on the same text a no-op. It resets when the learner types again.

## Depends on / used by

External imports: `framer-motion`, `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/activity/index.ts`, `web/components/agents/agent-icons.tsx`, `web/components/chat/HistorySessionPicker.tsx`, `web/components/chat/QuestionBankPicker.tsx`, `web/components/chat/preview/previewerFor.ts`, `web/components/chat/preview/previewers/ImagePreview.tsx`, `web/components/chat/preview/previewers/useBinarySource.ts`, `web/components/chat/space/ChatSpaceMenu.tsx`, `web/components/common/InlineMarkdown.tsx`, `web/components/common/ProviderIcon.tsx`, `web/components/partners/PartnerAvatar.tsx`, `web/components/partners/PartnerChat.tsx`, `web/components/partners/group/PartnerGroupChat.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/components/space/learning/format.ts`, `web/components/tasks/TaskLinkSelector.tsx`, `web/components/tasks/TaskPanelSection.tsx`, `web/components/workspaces/WorkspacePill.tsx`, `web/context/GeogebraTabContext.tsx`, `web/context/QuizFollowupContext.tsx`, `web/features/capabilities/presentation.tsx`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/controllers/pending-attachments.ts`, `web/features/chat/messages/index.ts`, `web/features/chat/model/protocol.ts`, `web/features/chat/selectors/attachment-processing.ts`, `web/features/chat/trace/index.ts`, `web/features/chat/trace/selectors.ts`, `web/features/knowledge/api/catalog.ts`, `web/hooks/use-card-submission.ts`, `web/hooks/use-linger-expand.ts`, `web/hooks/use-outside-click.ts`, `web/hooks/useAuthStatus.ts`, `web/hooks/useComposerResources.ts`, `web/hooks/useVoiceRecorder.ts`, `web/lib/api.ts`, `web/lib/ask-user-state.ts`, `web/lib/attachment-limits.ts`, `web/lib/book-api.ts`, `web/lib/book-references.ts`, `web/lib/book-types.ts`, `web/lib/chat-markdown-note.ts`, `web/lib/chat-outline.ts`, `web/lib/co-writer-api.ts`, `web/lib/co-writer-events.ts`, `web/lib/composer-keyboard.ts`, `web/lib/course-handoff.ts`, `web/lib/courses-api.ts`, `web/lib/doc-attachments.ts`, `web/lib/file-attachments.ts`, `web/lib/knowledge-helpers.ts`, `web/lib/learning-routes.ts`, `web/lib/llm-options.ts`, `web/lib/markdown-display.ts`, `web/lib/mastery-handoff.ts`, `web/lib/mastery-question.ts`, `web/lib/notebook-api.ts`, `web/lib/notebook-selection-types.ts`, `web/lib/partner-draft.ts`, `web/lib/partner-groups-api.ts`, `web/lib/partners-api.ts`, `web/lib/pending-prompt.ts`, `web/lib/personas-api.ts`, `web/lib/picker-origin.ts`, `web/lib/quiz-types.ts`, `web/lib/reading-references.ts`, `web/lib/research-types.ts`, `web/lib/resource-reuse.ts`, `web/lib/selection-tutor.ts`, `web/lib/session-activity.ts`, `web/lib/session-api.ts`, `web/lib/setup-signals.ts`, `web/lib/space-items.ts`, `web/lib/stream.ts`, `web/lib/subagents-api.ts`, `web/lib/task-board-api.ts`, `web/lib/task-board-store.ts`, `web/lib/use-auto-sized-textarea.ts`, `web/lib/use-ime-composing.ts`, `web/lib/visualize-types.ts`, `web/lib/workspace-drafts.ts`, `web/lib/workspace-mode.ts`, `web/lib/workspace-scope.ts`, `web/lib/workspaces-api.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/components/common/PickerHeader.tsx`, `web/components/partners/group/PartnerGroupChat.tsx`, `web/components/quiz/FollowupChatComposer.tsx`, `web/components/quiz/QuizConfigPanel.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/components/reading/workspace/ReadingCompanion.tsx`, `web/components/reading/workspace/ReadingComposer.tsx`, `web/components/research/ResearchConfigPanel.tsx`, `web/components/space/learning/MasteryComposer.tsx`, `web/components/space/learning/MasteryStudy.tsx`, `web/components/visualize/VisualizeConfigPanel.tsx`, `web/components/workspaces/WorkspacePill.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/features/chat/messages/ChatMessageList.tsx`, `web/features/co-writer/components/CoWriterWorkspace.tsx`, `web/hooks/useContextBudget.ts`.

## Invariants

- `[web/components/chat/home/ComposerResources.tsx:ComposerResources]` positions from the trigger before paint, clamps to a 12px viewport margin, uses viewport-minus24 width below768 and336px otherwise, and keeps header anchoring while filtering/navigating. It resets selection/query on close and guards interrupted Back animation with a navigation generation.
- `[web/components/chat/home/ChatViewerBridges.tsx:ChatViewerBridges]` registers quiz/GeoGebra tab-opening handlers on the shared contexts and unregisters each handler on cleanup; the bridge returns null rather than rendering another viewer.

- `[web/components/chat/home/StarterSuggestions.tsx:StarterSuggestions]` has an explicit failure branch: `throw new Error('Suggestion refresh failed');`.

## Side Effects

- ComposerResources owns local selected-resource/query/position state, animation controls, focus/scroll writes and resize/capture-scroll listeners while open; listeners and animations clean up. Escape either returns from a nested resource or closes/refocuses the trigger, and Tab cycles within the resource panel.
- ChatViewerBridges mutates context callback registrations so in-message actions target the current viewer ref. Resource/model/agent selections flow through caller callbacks into chat state.


- `web/components/chat/home/AgentSelector.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/chat/home/AskUserOptions.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.
- `web/components/chat/home/ComposerInput.tsx`: explicit calls to `requestAnimationFrame`, `document.addEventListener`, `document.removeEventListener`.
- `web/components/chat/home/ComposerResources.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.
- `web/components/chat/home/ContextBudgetChip.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/chat/home/CourseHandoffCard.tsx`: explicit calls to `router.push`.
- `web/components/chat/home/CoursePill.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/chat/home/MasteryHandoffCard.tsx`: explicit calls to `router.push`.
- `web/components/chat/home/PartnerDraftCard.tsx`: explicit calls to `router.push`.
- `web/components/chat/home/PersonaSelector.tsx`: explicit calls to `requestAnimationFrame`, `cancelAnimationFrame`, `document.addEventListener`, `document.removeEventListener`.
- `web/components/chat/home/SessionLoadingView.tsx`: explicit calls to `setTimeout`.
- `web/components/chat/home/SessionViewerPanel.tsx`: explicit calls to `browserStorage.readRaw`, `requestAnimationFrame`, `cancelAnimationFrame`, `window.removeEventListener`, `browserStorage.writeRaw`, `window.addEventListener`, `document.addEventListener`, `document.removeEventListener`, `URL.createObjectURL`, `window.open`.
- `web/components/chat/home/SetupCredentialCard.tsx`: explicit calls to `router.push`.
- `web/components/chat/home/StandaloneComposer.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`, `setTimeout`.
- `web/components/chat/home/StarterSuggestions.tsx`: explicit calls to `apiFetch`, `setTimeout`.
- `web/components/chat/home/SubagentTabBody.tsx`: explicit calls to `setTimeout`.
- `web/components/chat/home/TurnNavigator.tsx`: explicit calls to `requestAnimationFrame`, `container.addEventListener`, `container.removeEventListener`, `cancelAnimationFrame`, `window.addEventListener`, `window.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.


## I4 explicit Quiet start and displayed-unit evidence

`ChatComposer` has an optional separate `onSendQuietLesson` action. It uses the
existing versioned draft acceptance path and clears only an accepted unchanged
draft. The existing graduation-cap action retains ordinary lesson semantics.
`quietMode` hides capture and disables the recorder hook, including stale
permission results, without acquiring permission.

`LessonUnits.onDisplayed` runs only after a successful committed authoritative
settled render, reporting ordered non-`next` concepts. Provisional, invalid or
fallback content remains readable and produces no teaching receipt. Home forwards
the persisted message/question/turn identities with those rendered units to its
coordinator boundary; this callback itself grants neither source authorization
nor speech-completion credit.

## I5 verified cap activation

`SessionViewerPanel.prepareSelectionTutorTab` returns `resolved_existing`,
`resolved_absent`, `failed` or `unsupported`. Real lookup failure cannot become
an empty result. Nested preparation queries the immediate tutor parent. Results
are fenced by account/workspace/session; lazy queued preparations resolve failed
when their scope is dropped instead of hanging.

Explicit cap opening coalesces pending activation, hydrates stored history before
deciding to send, reuses finished or pending answers, and otherwise sends one
server-owned `explain` action. Automatic expansion requires the default-off
Explainer flag, reader, explorations, grounding and advertised `explain`; policy
is refreshed again before a new send. Unknown capabilities permit no speculative
tab. Only a known legacy-off capability permits the old passive timeout/failure
fallback. Failures show Retry without speculative generation; unsupported sources
retain manual text with a reason. Existing unit/500-character thread matching,
immutable anchors and depth-three restrictions are preserved.

Panel dismissal, active-tab closure, Back and Activity navigation supply explicit
destinations to the optional observer. Restore/reopen/mount never creates a new
generation intent. `StandaloneComposer` forwards Quiet capture exclusion to the
shared composer; selecting or revoking Quiet cannot request a microphone.

## I6 floating presentation lifecycle

The non-modal floating answer receives initial focus only after its desktop
placement has committed visibly; the mobile sheet is ready at mount. Focus
depends on that readiness transition, so scroll/resize placement changes and
answer updates do not reclaim focus after the learner leaves. Mobile layout also
retains safe placement coordinates, keeping visibility/readiness monotonic across
the desktop breakpoint and preserving both inside and outside focus. StrictMode
effect replay remains safe; dismissal still returns focus through SelectionLearningLayer.

`SelectionLearningLayer` captures passage, immediate parent, source/unit context,
authenticated scope and explicit activation before asynchronous preparation. It
checks ownership after lookup and hydration, coalesces duplicate delivery, and
reuses a matching audio-mode answer/pending request. A different action is not
silently relabeled as the old answer. Default ordinary actions retain their path.

`SelectionAnswerWindow` reads the existing provider thread and reports committed
answers to the optional observer. Narration limitations/errors do not hide valid
text. Promotion uses the activation's view handoff before revealing the already
prepared tab; closing for promotion is distinct from dismissal. Dismissal returns
through the coordinator; supersession/scope changes do not return an obsolete view
Home. Unmount invalidates pending preparation and dismisses only its current view.
Deferred results cannot hydrate/send/reveal across scopes. Unsupported preparation
still offers the existing text tutor path with a reason. Unconfirmed retained
requests are not blindly resent by the floating Retry button.

Home selection carries unit context only when both DOM endpoints belong to the
same validated authoritative rendered unit. The selected quote stays separate
from its containing unit. Cross-unit, missing or provisional contracts remain
quotes; original stored exploration anchors and existing matching rules are not
migrated. Floating ownership does not add a second history or media engine.

## Living document stage (Phase 1)

Gated by `lesson_experience.living_document`; design in `spec/egm/living_document_design_v1.md` (TP4).

- `SessionViewerPanel` owns the one chat document session (`features/chat/model/document-session.ts`) with `useReducer`, so `/chat` carries none of it. Handle methods: `documentAction(payload)` (live `goto`/`present`, forwarded by `ChatWorkspace` from `dt:reader-action` unless `visible === false`), `openDocumentPeek(peek, presentation)` and `openDocumentAttachment(sessionId, attachment)` (posts `from-attachment`; on any failure opens the attachment's ordinary file tab). `LazySessionViewerPanel` queues them like its other methods; across the first-session remount it carries still-queued calls, and the panel its document session, to the next same-scope mount within 2 s (see `features-chat.md`, reader actions).
- The `document` tab is derived from the session (focused, workspace or minimised), not stored in `tabs`. Its body (`ChatDocumentStage`, `next/dynamic`) stays mounted while the tab exists and is made invisible (not `display:none`, so the reader keeps its measured size) when another tab is active, so changing tab or presentation never reloads the file or loses position. A session `reveal` bump (agent or user asking for focused/workspace) activates the tab and opens the panel; a peek goto updates an open panel without re-revealing it. Minimised closes the panel if it was showing the document; closing the panel (X, Esc, the minimise action) over a shown document minimises it, and so does closing it from outside (the chat header's panel button only flips `open`: the panel's `open` effect turns a true-to-false change while the session is focused or workspace into a user `present minimized`); reopening the panel on a minimised document returns it to focused, and so does selecting a minimised document's tab; closing the tab closes the session. All of these `present` dispatches are user acts (they set or clear the session's `userHidden`, see `features-chat.md`). The reopen effect also runs when an agent `reveal` opens the panel, but the reducer never bumps `reveal` while `userHidden`, so the agent cannot clear it that way (`session-viewer-panel-control.spec.tsx`). Workspace writes a wide `--viewer-width` from `workspaceLayout(available)` (`available` = window width less the chat shell's left edge, i.e. excluding the app sidebar): min(available − 400 − inset, 72% of available), leaving the chat at least 400 px; when that would be no wider than the 520 px focused panel it covers the chat shell as a sheet (`html[data-viewer-sheet]` removes the squeeze). It never persists `dt:viewer-width` and restores the user's width on leaving; below `md` the panel is the existing full-screen sheet. Tab actions: wide view / back to side panel, minimise.
- `ChatDocumentStage` mounts its own `ReadingProvider` and the Reading workspace's `ReaderPane` (`sessionId={null}`, `ownAnnotationList={false}`, `guided`), mapping the session target to `externalJump` and user input to `user_navigated`. It passes the held target as `guided.held` (`{page, count, unit?}`). `page` is the printed label from the open document's `page_label_runs` when the held target is on the open document and the unit is a page, otherwise the PDF page (`pending.locator`). A target held for another source (`pendingSource`) always shows its PDF page, because the open document's labels are not its own. `count` is `heldCount` (at least 1). `unit` is set when the open document is not paged. `held` is null when nothing is held.
- `extractMessageSegments(..., { documentPeeks: true })` turns a `reader_goto` or `reader_annotate` tool_result that names a document and page into a `document_peek` segment (`{event, locator}`) placed like a card (its `assistant_content_offset` is honoured on replay; its result row is not repeated in the trace). Without the option the layout is unchanged (Reading companion, flag off).
- Peek de-duplication in `extractMessageSegments`: one peek per `anchor.id` per message (a later event with the same id replaces the earlier one in place, keeping its position). A verified peek replaces an earlier unverified one on the same material and locator, and an unverified peek after a verified one on that passage is skipped. A peek whose result has no `assistant_content_offset` takes the offset of its `tool_call` (same call id); with neither, `layOutAnswerContent` keeps it in sequence, so the answer trails after it, where a card with no offset would take all prior text above it.
- `DocumentPeek` (dynamic from the message list, with a page-label-plus-quote fallback if its chunk fails) validates the stored event with `readerPeekFrom`, shows title, page label, a grounding line, the quote (the text equivalent), "Open document" (focused) and "Wide view" (workspace). Unverified: no emphasis, no grounding line, and "The passage could not be pinpointed on this page." Rendering never opens or moves anything.
- `DocumentPeek` reads the anchor with `anchorFrom` only when `verified` is not false. The grounding line (shown only with an anchor, and for a PDF only once the page has painted; see draw receipts below) joins with " · " one of "Found on this page" or "{{occurrence}} of {{occurrences}} matches on this page" (when `occurrences` > 1), plus "continues on page {{page}}" when the anchor has a continuation. The blockquote is visually hidden (`sr-only`, still read by assistive technology) when a PDF peek has an anchor and the region has not failed (`pictured`), so the passage is not said twice; otherwise it is shown. `located` (anchor rects) is passed to `DocumentPeekRegion`.
- `DocumentPeekRegion` passes `PdfPage.onRenderError` to its `onUnavailable` path, so a page that opens but whose canvas fails to draw (even when its text layer was built) falls back to the visible quote. It keeps its loading placeholder over the page until `PdfPage.onRendered` reports the canvas painted, and the emphasis is drawn only after that paint (`PdfPage`), so the card never shows highlight boxes on a blank sheet. The card's buttons are `min-h-9`, `max-md:min-h-11` (44 px on small screens); the slice has a hover brightness transition, off under reduced motion.
- `DocumentPeek` reads `page_label` / `page_label_also` and `quote_given` from the tool metadata in its own lazy chunk: with a label the header reads "Page 548" with a muted "PDF page 276" (one accessible name); a repeated printed number adds "printed page 548 appears more than once in this file" to the grounding line; the "could not be pinpointed" line appears only when a quote was given (`quote_given !== false`, so stored events keep it). `ReaderPane`'s page indicator shows "p. 548 · 276 / 540" when the material detail's `page_label_runs` (`lib/reading-page-labels.ts`) cover the page.
- "Ask about this" (added 2026-12-01, slice B2): `SessionViewerPanel` passes its `sessionId` to `ChatDocumentStage`, which passes `onAsk` to `ReaderPane`, so the toolbar's Ask never dispatches `dt:reader-ask` in chat. `onAsk` fills the asked passage (`setReadingAsk`) only when the conversation has a session id and the document is open: `{sessionId, page, fields: {reading_material_id, reading_material_revision?, reading_viewport: {locator?, selection}}}`. `selection` is the reader's question text (`selection.text || selection.quote`), trimmed, never rewritten; `page` is the printed label from `page_label_runs` for a paged document (else the PDF page) and is for display only. The stage clears the passage when its `sessionId` changes and on unmount (next to `setReadingMaterial(null)`). The chat document tab opens only from `ChatWorkspace` (the sole caller of `documentAction`, `openDocumentPeek` and `openDocumentAttachment`), so under `ReadingCompanion` and `MasteryStudy` the stage never mounts and their Ask paths are unchanged.
- `ReadingAskChip({ask})` (lazy, rendered by `ChatWorkspace` through the composer's `inputHeader`) draws the passage with the shared `QuotedPassage` (`components/reading/QuotedPassage.tsx`: the rule-and-words look of the sent bubble, "p. {{page}}" when known, "Remove quoted passage"; no new strings). Its root carries `data-reading-ask-chip` and `data-page`. Each new `ask` object focuses the composer's own textarea (found from the chip's parent box) with the caret at the end, keeping what the user typed; remove calls `setReadingAsk(null)` (`tests/reading-ask-chip.spec.tsx`).
- The document session restored as a chip (added 2026-12-04, slice C2; design in `spec/egm/living_document_visible_control_milestone.md`, "Slice C design"):
  - **Writing.** `SessionViewerPanel` calls `useDocumentContinuity(sessionId, documentSession)` (a hook in its lazy chunk). It writes `PUT /api/sessions/{id}/document-session` (`updateDocumentSession`) only for the user's own state, debounced 1.2 s with the last write winning: the session's `userPage` (locator and the material's revision) and `userPresentation`. `ChatDocumentStage` passes `ReaderPane` an `onLocatorChange` that dispatches `viewed {materialId, locator, revision}` for the loaded material; the reducer makes that page the user's only while follow is off, so a page the agent put on screen is never written, and the revision is recorded either way. A user close (`present closed`) clears it at once (`document: null`) and cancels a write that was waiting. An agent close, a conversation switch (the panel's `reset`) and an account change do not clear it. A write waiting for one conversation is sent to it when another conversation's write starts, on `visibilitychange` hidden, `pagehide` and unmount (`keepalive`); a draft writes nothing until it has its first id. A failed write is forgotten and never shown. The same hook publishes whether this conversation's document tab (shown or minimised) exists, for the chip (`setDocumentOpen`).
  - **The chip.** `ContinueReadingChip({sessionId, stored, onOpen})` (lazy, `next/dynamic` in `ChatWorkspace`, `ssr: false`) is rendered through the composer's `inputHeader` when the Ask chip is not, the conversation has a session id and a stored document (`state.documentSession`, the raw `preferences.document_session` the adapter carries; the chip validates it with `parseStoredDocument`) and no workspace mode. It reads the material with `getMaterial` and shows "Continue reading {{title}} · p. {{page}}" (the printed label from `page_label_runs` for a paged document, else the PDF page; no number for an unpaged one or when the document was re-ingested since or is shorter than the stored page, which then reopens at its start). Nothing is shown while the read is pending, for a material the read refuses (no longer there or not the user's) or for one with `text_extractable` false (image-only). It is hidden while a document tab is open and once the user closed the document in this visit (what this page wrote, `getContinuity(...).written`, overrides what loaded). Root: `data-continue-reading-chip`, `data-material-id`, `data-page`.
  - **Click and dismiss.** Click calls `onOpen` (`ChatWorkspace` passes the panel's `openDocumentPeek`) with `{reader_action: "goto", material_id, locator, verified: false, material}` and the stored size (a minimised document reopens focused). That is the reducer's `open`, a user open: it follows, records the page and size as the user's, and nothing is searched or marked (`verified: false`, no quote). Nothing opens without the click. Dismiss (the X, "Dismiss") hides the chip for this visit only and writes nothing: the stored place stays, so the next visit offers it again.
  - New strings: "Continue reading {{title}} · p. {{page}}" and "Continue reading {{title}}" in all six locales (`tests/continue-reading-chip.spec.tsx`, `tests/chat-document-continuity-stage.spec.tsx`).
- Evidence in this conversation (added 2026-12-04, slice C3; design in `spec/egm/living_document_visible_control_milestone.md`, "Slice C design: continuity"): the Activity home lists what the agent showed, between "Tools used" and the other groups (so before "Attachments"), openable. A read model over what exists; nothing is stored and there is no new route.
  - **Source and budget.** `buildSessionActivity` (eager) only collects the conversation's `tool_result` events that carry a `target_id` into `SessionActivity.readerResults`, oldest first and unparsed (one `typeof` check per result; `lib/tool-event` is already eager). Everything else lives in `components/chat/home/session-evidence.ts`, imported only by `SessionActivityPanel.tsx`, so it ships in the panel's lazy chunk. `ActivityBody` takes `sessionId` and `onOpenDocument`; `SessionViewerPanel` passes its own `openDocumentPeek`, so a row opens through the same `open` action as "Open document".
  - **Rows.** `buildEvidenceRows(results)`: one row per `target_id` (`material@revision#page[:start-end]`, parsed with the server's grammar), newest first; a passage shown again moves to the top and takes the latest showing's `origin`. Only `reader_goto`/`reader_annotate` results (`readerActionFrom`) with a well-formed id count. A row carries the source title (`material.title`, else filename, else "Document"), the PDF page, the printed `page_label`, `passage_kind`, `section`, whether the id names a range, the emphasis and the `material` summary. The line under the title reads "p. 548 (PDF 276)" when the printed label differs from the PDF page, "p. 276" otherwise, then the kind (Statement, Definition, Heading, Worked example, Contents entry; plain prose says nothing) and the section, joined with " · ". A follow-through result (`origin: "followthrough"`, the user asked to be shown) is marked "On request".
  - **State.** `GET /api/reading/receipts?session_id=` (`fetchReceipts`) is read when the Activity home is shown with a session id, and again when a new passage joins the list; `withReceipts` sets each row: **Seen** when any receipt for the id is `visible` or has `ever_visible` (sticky across surfaces and turns, as on the server), **Not seen** when receipts exist and none says visible (held, hidden, failed, or drawn out of view), **Unconfirmed** with no receipt. A failed read means no receipts, so every row is Unconfirmed: the state is never inferred from the answer or the row. Another conversation's receipts are never shown while this one's load. Each state has a `title` hint.
  - **Opening a row.** `resolveEvidence(row)` calls `GET /api/reading/anchors/{id}` (the id encoded whole, so `#` travels as `%23`). `current`: the document opens focused (as a user `open`, so follow turns on and held targets clear) with the server's text as the quote and its rectangles as the anchor, keyed by the evidence id so the panel's draw receipt lands on that id; a bare page opens with no mark. `stale`: the row says "The document has changed since this was shown." and offers "Open page {{page}}", which opens the PDF page with no mark and no old range. A 404 is `not_found`: "This passage is no longer in the document." Any other failure: "Could not open this passage. Try again."; a second click retries. A lookup that finishes after another row was clicked, or after the view was left, opens nothing.
  - **Known limit.** A conversation reloaded from the session list carries each turn's bounded trace preview (200 events or 128 KB per message), so a very long turn's earliest targets can be missing from the list.
  - New strings, flat English keys in all six locales next to "Tools used": "Evidence in this conversation", the five kinds, "p. {{label}} (PDF {{page}})", "Seen", "Not seen", "Unconfirmed", their three hints, "On request", "Shown because you asked to see it.", "The document has changed since this was shown.", "Open page {{page}}", "This passage is no longer in the document.", "Could not open this passage. Try again.", "Opening this passage…" (`tests/session-evidence.spec.ts`, `tests/session-evidence-panel.spec.tsx`).
- `SessionViewerPanel.openDocumentPeek` passes the peek's `anchor` in the `open` action; `ChatDocumentStage` maps the session target's `rects`, `continuation` and `evidenceId` (as `targetId`) onto the `externalJump` `JumpRequest`, and forwards `onDraw` to `ReaderPane`.
- Draw receipts, panel surface (changed 2026-11-28; `lib/reading-draw-receipts.ts`): `SessionViewerPanel` keeps the reader's latest `DrawReport` and calls `usePanelDrawReceipts` on its root (`ref`) with its `sessionId` (null on a brand-new chat: nothing posted), the session `target` and held `pending` (each as `{id: evidenceId, nonce}`, only while a document tab exists, so a peek-only goto never reports a panel state) and `shown` = panel visible (`data-open`), the document tab active and a focused/workspace presentation. States: `hidden` when not shown, `held` for the held target, `failed` for a failed or fallback paint or an unopenable document, otherwise `visible`/`drawn` from the spans' geometry within the scroller, the panel and the viewport. Posted without `turn_id` (the server resolves it). The target id on the panel is the anchor id (`evidenceId`): the eager parser does not carry `target_id`, and the two are equal for a verified passage.
- Draw receipts, peek surface: `DocumentPeek` reads `target_id` from the tool metadata (else `anchor.id`), `turn_id` and `session_id` from the stored event. Only a PDF peek with an anchor (a located passage) has a target; text grounding posts nothing. The card root (`figure`) carries `data-peek-target-id` and, for a PDF, `data-peek-state`: `drawing` until the page paints, `drawn` after a canvas paint, `not-drawn` on a render error, a fallback paint (until the canvas really paints), an unopenable document or a region chunk that failed to load. The caption follows it: with an anchor, "Loading…" while drawing (no check mark), the grounding line once drawn, and "This page could not be rendered." or "This document could not be opened." when not drawn (existing keys: `locales/en/app.json` is in the eager bundle, so no key was added). `DocumentPeekRegion` takes `targetId` (passed to `PdfPage.flashTargetId`) and `onPaint(paint)` (`canvas`, `fallback`, or `failed` before `onUnavailable` on a render error). `usePeekDrawReceipt` posts with surface `peek` and `turn_id`.
- `DocumentPeekRegion` (separate chunk) shares one refcounted pdf.js document per material across peeks (released 30 s after the last unmounts), renders the page with `PdfPage` in a window sized by `peekFrame` (`lib/reading-peek-frame.ts`: the page drawn wider so the passage's text block fills the box, height from the passage plus two lines of context, 120 to 300 px, 200 px with nothing to frame, edges softened with a mask where the page is cut). The prop `located` carries the server's rectangles and is drawn as given; only when it is absent (a stored event from before anchors) does it search the text layer (bounded retries, `prefix: false`) and draw the emphasis if the quote is found. The box is a button over the picture (`aria-hidden`) that opens the document. A document that cannot load leaves the text-only peek.
- `ContextTreeItem.action` adds a small secondary text button. With the flag on, a sent PDF attachment that has an id or a stored `/files/attachments/{session}/{id}/{file}` URL opens the document view when its chip is clicked (the panel falls back to the file tab), and its "Preview" action keeps the old file tab. `openDocumentAttachment` derives the id from that URL when `id` is absent.
