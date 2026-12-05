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

This contract owns 40 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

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
| `web/components/chat/home/ContextReferenceTree.tsx` | `ContextTreeItem`, `ContextReferenceTree` |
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
- web/components/chat/home/AskUserOptions.tsx: `[web/components/chat/home/AskUserOptions.tsx:AskUserOption]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserQuestion]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserPayload]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserAnswer]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserCardData]`; `[web/components/chat/home/AskUserOptions.tsx:extractAskUserPayload]` — `extractAskUserPayload(events: StreamEvent[] | undefined, { streaming = false }: { streaming?: boolean } = {}): AskUserCardData | null`; `[web/components/chat/home/AskUserOptions.tsx:MessageSegment]`; `[web/components/chat/home/AskUserOptions.tsx:extractMessageSegments]` — `extractMessageSegments(events: StreamEvent[] | undefined, answerContent = "", { streaming = false }: { streaming?: boolean } = {}): MessageSegment[]`; `[web/components/chat/home/AskUserOptions.tsx:leadingTraceEvents]` — `leadingTraceEvents(events: StreamEvent[] | undefined, segments: MessageSegment[]): StreamEvent[]`; `[web/components/chat/home/AskUserOptions.tsx:AskUserOptions]`.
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
- web/components/chat/home/SessionActivityPanel.tsx: `[web/components/chat/home/SessionActivityPanel.tsx:ACTIVITY_LABEL]`; `[web/components/chat/home/SessionActivityPanel.tsx:ACTIVITY_TILE]`; `[web/components/chat/home/SessionActivityPanel.tsx:ACTIVITY_ROW_HOVER]`; `[web/components/chat/home/SessionActivityPanel.tsx:ActivityBody]` — `ActivityBody({ activity, open, onOpenAttachment, configSection, }: { activity: SessionActivity; open: boolean; onOpenAttachment: (a: MessageAttachment) => void; configSection?: ReactNode; })`.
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



## Ordinary editor admission, November 13, 2026

The workspace composer captures its input handle, edit revision, mounted owner and current attachment selection when the user clicks Send or presses Enter. Its keyboard and button paths both wait for the native selected-key admission callback before consuming that editor. Typing, dictation, imperative prefills and restoration advance the edit revision, including an edit back to the same text. Workspace compares its captured session, turn/card and resource selections after asynchronous preparation. A blocked, stale or uncertain submission preserves the current editor. An acknowledged answer may clear only that original unchanged editor. Synchronous standalone composers retain their existing send behavior.

The managed composer restores using the existing draft store and a receipt for the exact account/location. The editor retries transient account status failures and observes the newly confirmed principal. A workspace switch preserves unsaved input while the account is unconfirmed. When the same account returns, the current input keeps the stored draft it already represents exactly once. A pending merge can invalidate an earlier click. When the same editor survives, a skipped or unconfirmed send shows feedback and retains the draft for review. Failed restoration preserves the unread original for a guarded merge on workspace switch. A native draft promotion carries its original local key through BIND. Conditional cleanup may preserve the original saved record when route, ownership, record or editor lifetime changes before the store transaction.


The managed editor retains an in-flight draft cleanup across BIND only for the original key and the exact submission ID consumed by its local claim. A later submission that promotes the same draft retires that cleanup. When an owned put or delete commits, the same lifetime advances its receipt only from the observed predecessor. Typing during transaction completion can refuse the older workspace switch while a fresh switch saves the newer text against the committed revision.


If another submission promotes the original draft, the surviving ordinary editor compares its newly observed receipt with the receipt already represented in that same input handle. A matching receipt preserves the user's current text and attachments exactly once, including edits and removals. Only the portion never restored is merged on a later explicit save. Consuming the original editor retires that evidence. A different observed revision preserves the new stored record as unread.


An editor save can pass its transaction comparison before another submission promotes the draft, then commit after the old lifetime retires. The surviving editor independently reads the store. It can use the predecessor's read-only completion result only for the same staged revision, handle, owner and unconsumed editor, preserving any truly unread portion. Aborts and a replacement revision provide no such match. This does not authorize the retired lifetime to clear, restore or save again.

## I4 explicit Quiet start and displayed-unit evidence

`ChatComposer` has separate actions for Step by step, Quiet and Interactive.
These actions use the same editor claim as ordinary chat in the main workspace
and consume the original unchanged draft at native admission.
Send becomes available once the editor has a resolved session key and principal.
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
