# Web components-space

## Overview

The Learning Space directory groups its destinations into labeled resource lists.
Each link includes its description and, when available, a real count. Missing
counts leave the navigation available. The groups share a row on wide content
containers and stack on narrow ones.

Personal space, skills/personas/MCP/history/import surfaces; nested mastery learning and question-bank interfaces.

## Key files

This contract owns 49 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/space/ArchivedConversations.tsx` | `ArchivedConversations` |
| `web/components/space/ChatHistorySection.tsx` | `ChatHistorySectionProps`, `ChatHistorySection` |
| `web/components/space/EduHubImportModal.tsx` | `EduHubImportModal` |
| `web/components/space/ImportWizard.tsx` | `ImportWizard` |
| `web/components/space/LearningJournalPanel.tsx` | `LearningJournalPanel` |
| `web/components/space/McpStoreSection.tsx` | `McpStoreSection` |
| `web/components/space/MyAgentsSection.tsx` | `MyAgentsSection` |
| `web/components/space/PersonasSection.tsx` | `PersonasSection` |
| `web/components/space/ScopeEditorModal.tsx` | `ScopeEditorModal` |
| `web/components/space/ScopePicker.tsx` | `ScopePickerProps`, `ScopePicker` |
| `web/components/space/SkillLibraryScope.tsx` | `SkillLibraryScope` |
| `web/components/space/SkillsSection.tsx` | `SkillsSection` |
| `web/components/space/SpaceDashboard.tsx` | `visibleGroups`, `SpaceDashboard` |
| `web/components/space/SpaceMain.tsx` | `SpaceMain` |
| `web/components/space/SpaceSectionHeader.tsx` | `SpaceSectionHeader` |
| `web/components/space/learning/ConfirmDialog.tsx` | `ConfirmDialog` |
| `web/components/space/learning/CoverageNotice.tsx` | `CoverageNotice` |
| `web/components/space/learning/CreateTopicWizard.tsx` | `CreateTopicWizard` |
| `web/components/space/learning/EditTopicRouteDialog.tsx` | `EditTopicRouteDialog` |
| `web/components/space/learning/LearnerProfileCard.tsx` | `LearnerProfileCard` |
| `web/components/space/learning/LearningBoard.tsx` | `LearningBoard` |
| `web/components/space/learning/LevelUpCelebration.tsx` | `LevelUpCelebration` |
| `web/components/space/learning/MasteryComposer.tsx` | `MasteryComposer` |
| `web/components/space/learning/MasteryStudy.tsx` | `MasteryStudy` |
| `web/components/space/learning/ModeSwitch.tsx` | `ModeSwitch` |
| `web/components/space/learning/ModuleOutline.tsx` | `ModuleOutline` |
| `web/components/space/learning/ObjectiveDetail.tsx` | `ObjectiveDetail` |
| `web/components/space/learning/PathTitle.tsx` | `PathTitle` |
| `web/components/space/learning/ProgressRing.tsx` | `ProgressRing` |
| `web/components/space/learning/ReviewTrail.tsx` | `ReviewTrail` |
| `web/components/space/learning/RouteDraftEditor.tsx` | `RouteDraftEditor` |
| `web/components/space/learning/SessionCamp.tsx` | `SessionCamp` |
| `web/components/space/learning/StudyOutline.tsx` | `StudyOutline` |
| `web/components/space/learning/TopicAtlas.tsx` | `TopicAtlas` |
| `web/components/space/learning/TopicMapCard.tsx` | `TopicMapCard` |
| `web/components/space/learning/TopicWizardSteps.tsx` | `GoalStep`, `SourcesStep` |
| `web/components/space/learning/format.ts` | `Translate`, `knowledgeTypeLabel`, `topicDisplayName`, `formatRelative`, `formatAbsolute` |
| `web/components/space/learning/mastery-theme.css` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/components/space/learning/next-step-copy.ts` | `TEACH_FIRST_PROFILE_LABEL`, `NEXT_LABELS`, `NEXT_CTA_LABELS` |
| `web/components/space/learning/route-draft.ts` | `RouteDraftIssue`, `normalizeRouteModules`, `moveRouteModule`, `moveRouteWaypoint`, `routeDraftIssues`, `isRouteDraftValid` |
| `web/components/space/question-bank/BankScopeRail.tsx` | `BankScopeRail` |
| `web/components/space/question-bank/BankSelectionBar.tsx` | `BankSelectionBar` |
| `web/components/space/question-bank/BankToolbar.tsx` | `BankToolbar` |
| `web/components/space/question-bank/CategoryManager.tsx` | `CategoryManager` |
| `web/components/space/question-bank/CategoryMenu.tsx` | `CategoryMenu` |
| `web/components/space/question-bank/QuestionBankSection.tsx` | `QuestionBankSection` |
| `web/components/space/question-bank/QuestionCard.tsx` | `QuestionCard` |
| `web/components/space/question-bank/index.ts` | Re-export facade |
| `web/components/space/question-bank/useQuestionBank.ts` | `BankScope`, `BankSort`, `DEFAULT_SCOPE`, `ReviewFilters`, `buildQuestionBankFilter`, `QuestionBankController`, `useQuestionBank` |

## Interface

- web/components/space/ArchivedConversations.tsx: `[web/components/space/ArchivedConversations.tsx:ArchivedConversations]` (default export) — `ArchivedConversations({ buckets, restoringKey = null, deletingKey = null, disabled = false, onDelete, onOpen, onRestore, }: ArchivedConversationsProps)`. Open, Unarchive and Delete pass `(sessionId, selected)` with the exact row; busy state and row keys use `archivedRowKey` (workspace plus session ID).
- web/components/space/ChatHistorySection.tsx: `[web/components/space/ChatHistorySection.tsx:ChatHistorySectionProps]`; `[web/components/space/ChatHistorySection.tsx:ChatHistorySection]` (default export) — `ChatHistorySection({ icon, title, description, }: ChatHistorySectionProps = {})`.
- web/components/space/EduHubImportModal.tsx: `[web/components/space/EduHubImportModal.tsx:EduHubImportModal]` (default export) — `EduHubImportModal({ onClose, onInstalled, installedNames, }: { onClose: () => void; onInstalled: () => void; /** Names of skills already installed locally — shown as "已导入". */ installedNames?: Set<string>; })`.
- web/components/space/ImportWizard.tsx: `[web/components/space/ImportWizard.tsx:ImportWizard]` (default export) — `ImportWizard({ onClose, onImported, }: ImportWizardProps)`.
- web/components/space/LearningJournalPanel.tsx: `[web/components/space/LearningJournalPanel.tsx:LearningJournalPanel]` (default export) — `LearningJournalPanel()`.
- web/components/space/McpStoreSection.tsx: `[web/components/space/McpStoreSection.tsx:McpStoreSection]` (default export) — `McpStoreSection()`.
- web/components/space/MyAgentsSection.tsx: `[web/components/space/MyAgentsSection.tsx:MyAgentsSection]` (default export) — `MyAgentsSection()`.
- web/components/space/PersonasSection.tsx: `[web/components/space/PersonasSection.tsx:PersonasSection]` (default export) — `PersonasSection()`.
- web/components/space/ScopeEditorModal.tsx: `[web/components/space/ScopeEditorModal.tsx:ScopeEditorModal]` (default export) — `ScopeEditorModal({ agent, ownedSessions, onClose, onSaved, }: ScopeEditorModalProps)`.
- web/components/space/ScopePicker.tsx: `[web/components/space/ScopePicker.tsx:ScopePickerProps]`; `[web/components/space/ScopePicker.tsx:ScopePicker]` (default export) — `ScopePicker({ groups, unit, selected, onToggle, onSelectAll, onClearAll, lang, }: ScopePickerProps)`.
- web/components/space/SkillLibraryScope.tsx: `[web/components/space/SkillLibraryScope.tsx:SkillLibraryScope]` — `SkillLibraryScope()`.
- web/components/space/SkillsSection.tsx: `[web/components/space/SkillsSection.tsx:SkillsSection]` (default export) — `SkillsSection()`.
- web/components/space/SpaceDashboard.tsx: `[web/components/space/SpaceDashboard.tsx:visibleGroups]` — `visibleGroups(groups: DashboardGroup[], isAvailable: ((name: string) => boolean) | null): DashboardGroup[]`; `[web/components/space/SpaceDashboard.tsx:SpaceDashboard]` (default export) — `SpaceDashboard()`.
- `web/components/space/SpaceDashboard.tsx` forwards `export { GROUPS as DASHBOARD_GROUPS };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/components/space/SpaceMain.tsx: `[web/components/space/SpaceMain.tsx:SpaceMain]` (default export) — `SpaceMain({ children, }: Readonly<{ children: React.ReactNode }>)`.
- web/components/space/SpaceSectionHeader.tsx: `[web/components/space/SpaceSectionHeader.tsx:SpaceSectionHeader]` (default export) — `SpaceSectionHeader({ title, description, action, meta, level, }: SpaceSectionHeaderProps)`.
- web/components/space/learning/ConfirmDialog.tsx: `[web/components/space/learning/ConfirmDialog.tsx:ConfirmDialog]` — `ConfirmDialog({ title, description, confirmLabel, cancelLabel, destructive = false, busy = false, onConfirm, onClose, returnFocusRef, }: { title: string; description: string; confirmLabel: string; cancelLabel: string; destructive?: boolean; busy?: boolean; onConfirm: () => void; onClose: () => void; returnFocusRef: RefObject<HTMLElement | null>; })`.
- web/components/space/learning/CoverageNotice.tsx: `[web/components/space/learning/CoverageNotice.tsx:CoverageNotice]` — `CoverageNotice({ coverage, busy, onCover, }: { coverage: TopicCoverage | undefined; busy: boolean; onCover: (documents: string[]) => void; })`.
- web/components/space/learning/CreateTopicWizard.tsx: `[web/components/space/learning/CreateTopicWizard.tsx:CreateTopicWizard]` — `CreateTopicWizard({ onClose, onCreated, returnFocusRef, }: { onClose: () => void; onCreated: (topic: MasteryTopic) => void; returnFocusRef: RefObject<HTMLElement | null>; })`.
- web/components/space/learning/EditTopicRouteDialog.tsx: `[web/components/space/learning/EditTopicRouteDialog.tsx:EditTopicRouteDialog]` — `EditTopicRouteDialog({ topic, onClose, onSaved, returnFocusRef, }: { topic: MasteryTopic; onClose: () => void; onSaved: (topic: MasteryTopic) => void; returnFocusRef: RefObject<HTMLElement | null>; })`.
- web/components/space/learning/LearnerProfileCard.tsx: `[web/components/space/learning/LearnerProfileCard.tsx:LearnerProfileCard]` — `LearnerProfileCard({ profile }: { profile: LearnerProfile | null })`.
- web/components/space/learning/LearningBoard.tsx: `[web/components/space/learning/LearningBoard.tsx:LearningBoard]` — `LearningBoard({ pathId, modules, revision, zh, onStartTutoring, }: { pathId: string; modules: BoardModule[]; revision: number; zh: boolean; onStartTutoring: (knowledgePointName: string) => void; })`.
- web/components/space/learning/LevelUpCelebration.tsx: `[web/components/space/learning/LevelUpCelebration.tsx:LevelUpCelebration]` — `LevelUpCelebration({ onDone }: { onDone: () => void })`.
- web/components/space/learning/MasteryComposer.tsx: `[web/components/space/learning/MasteryComposer.tsx:MasteryComposer]` — `MasteryComposer({ placeholder, askHint, disabled, prefillInputRef, }: { placeholder: string; /** A question the tutor suggests asking here; Tab takes it. "" for none. */ askHint?: string; /** The session is still opening — nothing can be sent yet. */ disabled?: boolean; /** Lets the screen drop a handed-off opening line into the textarea. */ prefillInputRef?: React.MutableRefObject<((text: string) => void) | null>; })`.
- web/components/space/learning/MasteryStudy.tsx: `[web/components/space/learning/MasteryStudy.tsx:MasteryStudy]` — `MasteryStudy({ pathId, routeSessionId, courseId = "", requestedMode = "study", }: { pathId: string; routeSessionId?: string; courseId?: string; /** What a conversation opened here is for; ignored for an existing one. */ requestedMode?: MasteryMode; })`.
- web/components/space/learning/ModeSwitch.tsx: `[web/components/space/learning/ModeSwitch.tsx:ModeSwitch]` — `ModeSwitch({ mode, onSelect, disabled = false, className = "", }: { mode: MasteryMode; onSelect: (next: MasteryMode) => void; /** A turn is live: its tool surface was decided when it started. */ disabled?: boolean; className?: string; })`.
- web/components/space/learning/ModuleOutline.tsx: `[web/components/space/learning/ModuleOutline.tsx:ModuleOutline]` — `ModuleOutline({ topic, revision, selectedId, zh, onSelect, onOverride, }: { topic: MasteryTopic; revision: number; selectedId: string | null; zh: boolean; onSelect: (id: string | null) => void; onOverride: ( objectiveId: string, mastered: boolean, note: string, ) => Promise<void>; })`.
- web/components/space/learning/ObjectiveDetail.tsx: `[web/components/space/learning/ObjectiveDetail.tsx:ObjectiveDetail]` — `ObjectiveDetail({ report, zh, }: { report: ObjectiveReport; zh: boolean; })`.
- web/components/space/learning/PathTitle.tsx: `[web/components/space/learning/PathTitle.tsx:PathTitle]` — `PathTitle({ displayName, storedName, onRename, }: { /** What the learner sees — may be derived when the path has no name yet. */ displayName: string; /** * What is actually stored, which is what the editor opens with. Seeding the * field with a derived label would let "save" pin that placeholder as the * real name and quietly cost the path its fallback. */ storedName: string; /** Resolves once the new name is committed; may reject. */ onRename: (name: string) => Promise<void>; })`.
- web/components/space/learning/ProgressRing.tsx: `[web/components/space/learning/ProgressRing.tsx:ProgressRing]` — `ProgressRing({ value, size = 32, stroke = 1.75, showLabel = true, }: { /** Completion in 0..1. */ value: number; size?: number; stroke?: number; showLabel?: boolean; })`.
- web/components/space/learning/ReviewTrail.tsx: `[web/components/space/learning/ReviewTrail.tsx:ReviewTrail]` — `ReviewTrail({ reviews, desiredRetention, retentionBusy, retentionError, onRetentionChange, zh, onSelect, onStartReview, }: { reviews: TopicReview[]; desiredRetention: number; retentionBusy: boolean; retentionError: string | null; onRetentionChange: (value: number) => void; zh: boolean; onSelect: (objectiveId: string) => void; onStartReview: (objectiveId: string, name: string) => void; })`.
- web/components/space/learning/RouteDraftEditor.tsx: `[web/components/space/learning/RouteDraftEditor.tsx:RouteDraftEditor]` — `RouteDraftEditor({ draft, onChange, compact = false, showDescription = true, moduleLimit, }: { draft: TopicDraft; onChange: (draft: TopicDraft) => void; compact?: boolean; showDescription?: boolean; /** From the draft the server generated; falls back to the classic cap. */ moduleLimit?: number; })`.
- web/components/space/learning/SessionCamp.tsx: `[web/components/space/learning/SessionCamp.tsx:SessionCamp]` — `SessionCamp({ pathId, sessions, loading, stale = false, onRetry, zh, }: { pathId: string; sessions: TopicSession[]; loading: boolean; /** The last fetch failed; whatever is listed may be out of date. */ stale?: boolean; onRetry?: () => void; zh: boolean; })`.
- web/components/space/learning/StudyOutline.tsx: `[web/components/space/learning/StudyOutline.tsx:StudyOutline]` — `StudyOutline({ topic, currentPointId, justMasteredId, collapsed, onToggleCollapsed, }: { topic: MasteryTopic; /** The waypoint the tutor is on — highlighted, never a link. */ currentPointId: string; /** Knowledge point that just cleared its gate, for the arrival animation. */ justMasteredId?: string | null; collapsed: boolean; onToggleCollapsed: () => void; })`.
- web/components/space/learning/TopicAtlas.tsx: `[web/components/space/learning/TopicAtlas.tsx:TopicAtlas]` — `TopicAtlas({ topics: allTopics, loading, error, onCreate, onRetry, scopeChip, }: { topics: MasteryTopic[] loading: boolean error: string | null onCreate: (trigger: HTMLButtonElement) => void onRetry: () => void /** Rendered beside the eyebrow when this visit belongs to one course. */ scopeChip?: React.ReactNode })`.
- web/components/space/learning/TopicMapCard.tsx: `[web/components/space/learning/TopicMapCard.tsx:TopicMapCard]` — `TopicMapCard({ topic }: { topic: MasteryTopic })`.
- web/components/space/learning/TopicWizardSteps.tsx: `[web/components/space/learning/TopicWizardSteps.tsx:GoalStep]` — `GoalStep({ goal, emoji, onGoal, onEmoji, }: { goal: string emoji: string onGoal: (value: string) => void onEmoji: (value: string) => void })`; `[web/components/space/learning/TopicWizardSteps.tsx:SourcesStep]` — `SourcesStep({ library, loading, selected, onToggle, childLists, onExpand, }: { library: SourceLibrary loading: boolean selected: Set<string> onToggle: (key: string) => void /** Child lists per opened row, fetched on demand. */ childLists: Record<string, SourceChildren> onExpand: (candidate: SourceCandidate) => void })`.
- web/components/space/learning/format.ts: `[web/components/space/learning/format.ts:Translate]`; `[web/components/space/learning/format.ts:knowledgeTypeLabel]` — `knowledgeTypeLabel(type: string, t: Translate): string`; `[web/components/space/learning/format.ts:topicDisplayName]` — `topicDisplayName(topic: { name: string; path_id: string }, t: Translate): string`; `[web/components/space/learning/format.ts:formatRelative]` — `formatRelative(epochSeconds: number, zh: boolean): string`; `[web/components/space/learning/format.ts:formatAbsolute]` — `formatAbsolute(epochSeconds: number, zh: boolean): string`.
- web/components/space/learning/next-step-copy.ts: `[web/components/space/learning/next-step-copy.ts:TEACH_FIRST_PROFILE_LABEL]`; `[web/components/space/learning/next-step-copy.ts:NEXT_LABELS]`; `[web/components/space/learning/next-step-copy.ts:NEXT_CTA_LABELS]`.
- web/components/space/learning/route-draft.ts: `[web/components/space/learning/route-draft.ts:RouteDraftIssue]`; `[web/components/space/learning/route-draft.ts:normalizeRouteModules]` — `normalizeRouteModules(modules: ModuleInit[]): ModuleInit[]`; `[web/components/space/learning/route-draft.ts:moveRouteModule]` — `moveRouteModule(draft: TopicDraft, from: number, to: number): TopicDraft`; `[web/components/space/learning/route-draft.ts:moveRouteWaypoint]` — `moveRouteWaypoint(draft: TopicDraft, moduleIndex: number, from: number, to: number): TopicDraft`; `[web/components/space/learning/route-draft.ts:routeDraftIssues]` — `routeDraftIssues(draft: TopicDraft): RouteDraftIssue[]`; `[web/components/space/learning/route-draft.ts:isRouteDraftValid]` — `isRouteDraftValid(draft: TopicDraft): boolean`.
- web/components/space/question-bank/BankScopeRail.tsx: `[web/components/space/question-bank/BankScopeRail.tsx:BankScopeRail]` (default export) — `BankScopeRail({ collectionMode = false, scope, stats, categories, onSelect, }: BankScopeRailProps)`.
- web/components/space/question-bank/BankSelectionBar.tsx: `[web/components/space/question-bank/BankSelectionBar.tsx:BankSelectionBar]` (default export) — `BankSelectionBar({ count, visibleCount, scope, categories, onSelectAll, onClear, onFile, onCreateAndFile, onUnfileFromCurrent, }: BankSelectionBarProps)`.
- web/components/space/question-bank/BankToolbar.tsx: `[web/components/space/question-bank/BankToolbar.tsx:BankToolbar]` (default export) — `BankToolbar({ search, sort, refreshing, managerOpen, filters, materials, onSearchChange, onSortChange, onToggleManager, onFiltersChange, }: BankToolbarProps)`.
- web/components/space/question-bank/CategoryManager.tsx: `[web/components/space/question-bank/CategoryManager.tsx:CategoryManager]` (default export) — `CategoryManager({ categories, onCreate, onRename, onDelete, }: CategoryManagerProps)`.
- web/components/space/question-bank/CategoryMenu.tsx: `[web/components/space/question-bank/CategoryMenu.tsx:CategoryMenu]` (default export) — `CategoryMenu({ categories, activeIds = [], disabled = false, label, align = "right", direction = "down", variant = "ghost", onPick, onUnpick, onCreate, }: CategoryMenuProps)`.
- web/components/space/question-bank/QuestionBankSection.tsx: `[web/components/space/question-bank/QuestionBankSection.tsx:QuestionBankSection]` (default export) — `QuestionBankSection({ embedded = false, mistakesOnly = false, onPractice, onChanged, }: { embedded?: boolean; mistakesOnly?: boolean; onPractice?: (ids: number[]) => void; onChanged?: () => void; })`.
- web/components/space/question-bank/QuestionCard.tsx: `[web/components/space/question-bank/QuestionCard.tsx:QuestionCard]` (default export) — `QuestionCard({ entry, mistakesOnly = false, collapseAnswers = false, categories, selected, disabled, onToggleSelected, onToggleBookmark, onToggleResolved, onDelete, onFile, onUnfile, onCreateAndFile, }: QuestionCardProps)`.
- `web/components/space/question-bank/index.ts` forwards `export { default as QuestionBankSection } from "./QuestionBankSection";`; `export { default as CategoryMenu } from "./CategoryMenu";`; `export { useQuestionBank } from "./useQuestionBank";`; `export type { BankScope, BankSort } from "./useQuestionBank";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/components/space/question-bank/QuestionBankSection.tsx:QuestionBankSection]`, `[web/components/space/question-bank/CategoryMenu.tsx:CategoryMenu]`, `[web/components/space/question-bank/useQuestionBank.ts:useQuestionBank]`, `[web/components/space/question-bank/useQuestionBank.ts:BankScope]`, `[web/components/space/question-bank/useQuestionBank.ts:BankSort]`.
- web/components/space/question-bank/useQuestionBank.ts: `[web/components/space/question-bank/useQuestionBank.ts:BankScope]`; `[web/components/space/question-bank/useQuestionBank.ts:BankSort]`; `[web/components/space/question-bank/useQuestionBank.ts:DEFAULT_SCOPE]`; `[web/components/space/question-bank/useQuestionBank.ts:ReviewFilters]`; `[web/components/space/question-bank/useQuestionBank.ts:buildQuestionBankFilter]` — `buildQuestionBankFilter(scope: BankScope, filters: ReviewFilters, search: string, sort: BankSort, courseId = "")`; `[web/components/space/question-bank/useQuestionBank.ts:QuestionBankController]`; `[web/components/space/question-bank/useQuestionBank.ts:useQuestionBank]` — `useQuestionBank(options: { courseId?: string; mistakesOnly?: boolean } = {}): QuestionBankController`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/SessionList.tsx`, `web/components/activity/index.ts`, `web/components/agents/agent-icons.tsx`, `web/components/chat/home/ChatViewerBridges.tsx`, `web/components/chat/home/LazySessionViewerPanel.tsx`, `web/components/chat/home/SessionActivityPanel.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/components/chat/home/TurnNavigator.tsx`, `web/components/common/MarkdownRenderer.tsx`, `web/components/common/Modal.tsx`, `web/components/courses/OrganizedSessionList.tsx`, `web/components/layout/FeaturePage.tsx`, `web/components/learning/LearningCard.tsx`, `web/components/learning/LearningShell.tsx`, `web/components/learning/LibraryWorkspace.tsx`, `web/components/mcp/McpAdminRegistry.tsx`, `web/components/mcp/McpCatalogBrowser.tsx`, `web/components/mcp/McpDeploymentList.tsx`, `web/components/mcp/McpServerForm.tsx`, `web/components/mcp/McpServerList.tsx`, `web/components/mcp/surface.ts`, `web/components/ui/Button.tsx`, `web/context/AppShellContext.tsx`, `web/features/capabilities/presentation.tsx`, `web/features/capabilities/useCapabilityCatalog.ts`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/messages/index.ts`, `web/features/chat/transport/command-delivery.ts`, `web/features/knowledge/api/catalog.ts`, `web/hooks/useAuthStatus.ts`, `web/hooks/useChatAutoScroll.ts`, `web/hooks/useChatWorkspaces.ts`, `web/hooks/useComposerResources.ts`, `web/hooks/useContextBudget.ts`, `web/hooks/useMasteryOpening.ts`, `web/hooks/useMasteryStudySession.ts`, `web/hooks/useMcpServers.ts`, `web/hooks/useMeasuredHeight.ts`, `web/hooks/useModalDialog.ts`, `web/hooks/useResearchOutlineContinuation.ts`, `web/hooks/useTopicSourceLibrary.ts`, `web/hooks/useWorkspaceChatActions.ts`, `web/lib/ask-user-state.ts`, `web/lib/chat-import/agent-store.ts`, `web/lib/chat-import/attribution.ts`, `web/lib/chat-import/index.ts`, `web/lib/chat-outline.ts`, `web/lib/cli-apps-api.ts`, `web/lib/clipboard.ts`, `web/lib/conversation-notebook-save.ts`, `web/lib/courses-api.ts`, `web/lib/imports-api.ts`, `web/lib/learning-api.ts`, `web/lib/learning-journal-api.ts`, `web/lib/learning-library.ts`, `web/lib/learning-routes.ts`, `web/lib/mastery-mode.ts`, `web/lib/mastery-session.ts`, `web/lib/mcp-api.ts`, `web/lib/notebook-api.ts`, `web/lib/notifications.ts`, `web/lib/pending-prompt.ts`, `web/lib/personas-api.ts`, `web/lib/practice-content.ts`, `web/lib/question-bank-answers.ts`, `web/lib/random-uuid.ts`, `web/lib/reading-workspace-api.ts`, `web/lib/relative-time.ts`, `web/lib/session-api.ts`, `web/lib/session-archive.ts`, `web/lib/session-events.ts`, `web/lib/session-title.ts`, `web/lib/skill-slug.ts`, `web/lib/skills-api.ts`, `web/lib/workspace-mode.ts`, `web/lib/workspace-scope.ts`, `web/lib/workspaces-api.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(utility)/space/chat-history/page.tsx`, `web/app/(utility)/space/journal/page.tsx`, `web/app/(utility)/space/layout.tsx`, `web/app/(utility)/space/mcp/page.tsx`, `web/app/(utility)/space/page.tsx`, `web/app/(utility)/space/personas/page.tsx`, `web/app/(utility)/space/skills/page.tsx`, `web/app/(workspace)/kanban/page.tsx`, `web/app/(workspace)/learning/books/components/BookCreator.tsx`, `web/app/(workspace)/learning/mastery/[pathId]/page.tsx`, `web/app/(workspace)/learning/mastery/[pathId]/sessions/[sessionId]/page.tsx`, `web/app/(workspace)/learning/mastery/[pathId]/sessions/page.tsx`, `web/app/(workspace)/learning/mastery/page.tsx`, `web/components/agents/AgentsHub.tsx`, `web/components/agents/ConnectedAgents.tsx`, `web/components/chat/home/MasteryHandoffCard.tsx`, `web/components/cli-apps/CliAppsSection.tsx`, `web/components/learning/LearningCard.tsx`, `web/components/learning/practice/PracticePage.tsx`, `web/components/memory/MemorySection.tsx`, `web/components/quiz/QuizViewer.tsx`, `web/features/settings/sections/ArchivedChatsSettingsSection.tsx`.

## Chat History search

Chat History preserves filter and archive management alongside its scoped
search matches. The active and mixed lists use a flat list in search order.
A match shows title, source workspace, speaker or title match, and a bounded
literal excerpt when available. A supported native Chat result reuses the
existing exact-message restore path. Reader and other learning conversations
retain their own routes. A failed workspace leaves independent results visible
and exposes Retry. Result scope includes workspace plus session. Under the
Archived filter, opening, Unarchive and its in-flight state act on the exact
row, so of two archived conversations that share a session ID in different
workspaces only the clicked one is restored and shows as busy. The Settings
archive (`ArchivedChatsSettingsSection`) opens, restores and deletes, one row
or all, the same way.

`web/tests/e2e/history-search.audit.ts` checks this section in a real browser
against the real local backend and packaged Next app, with synthetic accounts
and conversations. The runner's `history-search-browser` phase runs it on a
1280 px desktop project and a 360 px phone project. Alice's two workspaces
hold conversations that share one session ID. Each appears as its own
result, with a literal excerpt that keeps `<b>` and `[link](x)` as text, plus
its speaker and workspace. A click and a keyboard Enter each open native Chat
in the row's workspace with its stored message ID, and the message is
focused and visible. An archived match is absent from Active and listed with
Unarchive under Archived. Each project then searches its own archived
same-ID pair, one per workspace, under Archived and clicks Unarchive on
the row listed second, the one an ID-only lookup would miss. The held
`PATCH` must carry that row's workspace, and only that row may be disabled
while it is in flight. Afterwards it leaves Archived and shows under Active,
while its twin stays archived. The session detail read and the search API
confirm the same state in each workspace. The runner requires each project's
`HISTORY_SEARCH` line to report `restored: exact-same-id-row`. A conversation deleted from the result menu
disappears and its detail read returns `404`. For the partial-workspace case, the audit takes the
second workspace's `chat_history.db` in the owned evaluation home offline
(renamed aside, with an empty directory at its path), so the server's own
SQLite open fails; no reply is intercepted. While it is offline, the UI reply
and a direct API search must report exactly that workspace in
`unavailable_workspaces`, the warning must show, and the first workspace's row
must keep its title, session, workspace ID and name, matched message and
excerpt and open the exact message in its `dt_workspace`. After the store is
restored, Retry must clear the warning and return both rows, and the API must
report no unavailable workspace. The runner requires `partialRetry:
real-store-failure`, the backend `OperationalError`, and the restored store. Bob, signed in to a
separate context, gets no results in the UI or API. His reads of Alice's
workspace session or scoped search return `404`, and the exact Chat URL does
not render her message. An unauthenticated search returns `401`. Pages must
have no horizontal overflow, and off-origin requests are blocked and must
total zero. Ranking quality and linked-surface search are not covered.

## Invariants

A Mastery topic link can name an `objective` in its query. The topic page validates the ID in the current scoped map, expands the existing objective report, and focuses the selected outline row. An unavailable objective shows the evidence recovery notice. Activity refreshes preserve a learner's manual collapse.

- `[web/components/space/LearningJournalPanel.tsx:LearningJournalPanel]` keys displayed journal data by URL workspace plus reload revision, so an old store response cannot render as the current result. AbortController gates completion after cleanup; request failure renders an explicit preserved-data error instead of empty fabricated journal content.


## Side Effects

- Journal refresh fetches getLearningJournal and increments local revision on the refresh button. Space import/persona/skills/MCP/question-bank/mastery interfaces delegate their backend writes to the named imported API/store modules; their explicit local HTTP/storage/socket sites are inventoried below.


- `web/components/space/ChatHistorySection.tsx`: explicit calls to `window.confirm`.
- `web/components/space/EduHubImportModal.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.
- `web/components/space/MyAgentsSection.tsx`: explicit calls to `router.push`, `window.confirm`, `document.addEventListener`, `document.removeEventListener`.
- `web/components/space/PersonasSection.tsx`: explicit calls to `window.confirm`.
- `web/components/space/ScopeEditorModal.tsx`: explicit calls to `window.confirm`.
- `web/components/space/SkillsSection.tsx`: explicit calls to `window.confirm`.
- `web/components/space/learning/LevelUpCelebration.tsx`: explicit calls to `setTimeout`, `window.addEventListener`, `requestAnimationFrame`, `cancelAnimationFrame`, `window.removeEventListener`.
- `web/components/space/learning/MasteryStudy.tsx`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`.
- `web/components/space/learning/SessionCamp.tsx`: explicit calls to `router.push`.
- `web/components/space/question-bank/CategoryManager.tsx`: explicit calls to `window.confirm`.
- `web/components/space/question-bank/CategoryMenu.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/space/question-bank/QuestionBankSection.tsx`: explicit calls to `router.replace`, `window.confirm`.
- `web/components/space/question-bank/useQuestionBank.ts`: explicit calls to `setTimeout`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

