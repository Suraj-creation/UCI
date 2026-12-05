# Web components-learning

## Overview

Learning dashboard/library navigation and spaced-practice import, session and analytics surfaces.

Scoped Practice shows the route back to all workspaces and resolves the active workspace’s authorized display name. A saved study review offers direct access to Practice, with its checks following the questions on phones. The review title opens the pinned revision from Inbox. Citation dialogs identify their source, and the export action and custody note are in the document so the persistent actions leave room to read and answer.

## Key files

This contract owns 12 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/learning/ActivityLibrary.tsx` | `ActivityLibrary` |
| `web/components/learning/LearningCard.tsx` | `LearningCardContent`, `LearningCard` |
| `web/components/learning/LearningDashboard.tsx` | `LearningDashboard` |
| `web/components/learning/LearningShell.tsx` | `LearningShell`, `LearningEmptyState`, `LearningErrorState`, `LearningSkeleton` |
| `web/components/learning/LearningWays.tsx` | `LearningWays` |
| `web/components/learning/LibraryWorkspace.tsx` | `workspaceName`, `WorkspaceLabel`, `useLibraryFilter`, `useCreateRequest`, `useLearningCreation`, `requestedLearningCreation` |
| `web/components/learning/practice/PracticeImport.tsx` | `PracticeImport` |
| `web/components/learning/practice/PracticeInsights.tsx` | `PracticeInsights` |
| `web/components/learning/practice/PracticePage.tsx` | `PracticePage` |
| `web/components/learning/practice/PracticeSession.tsx` | `PracticeSession` |
| `web/components/learning/practice/ReviewHome.tsx` | `ReviewHome` |
| `web/components/learning/surfaces.ts` | `LearningSurface`, `LEARNING_SURFACES`, `learningSurface` |

## Interface

- web/components/learning/ActivityLibrary.tsx: `[web/components/learning/ActivityLibrary.tsx:ActivityLibrary]` — `ActivityLibrary({ kind, onCreate }: { kind: 'practice' | 'watching'; onCreate: () => void })`.
- web/components/learning/LearningCard.tsx: `[web/components/learning/LearningCard.tsx:LearningCardContent]` — `LearningCardContent({ title, subtitle, icon, updatedAt, progress, }: LearningCardContentProps)`; `[web/components/learning/LearningCard.tsx:LearningCard]` — `LearningCard({ href, onClick, ...content }: LearningCardContentProps & { href: string; onClick?: () => void })`.
- web/components/learning/LearningDashboard.tsx: `[web/components/learning/LearningDashboard.tsx:LearningDashboard]` — `LearningDashboard()`.
- web/components/learning/LearningShell.tsx: `[web/components/learning/LearningShell.tsx:LearningShell]` — `LearningShell({ title, subtitle, action, scopeChip, tabs, children, back = true, className = '', scrollRef, onScroll, }: { title: ReactNode subtitle: ReactNode action?: ReactNode scopeChip?: ReactNode tabs?: ReactNode children: ReactNode back?: boolean className?: string scrollRef?: Ref<HTMLElement> onScroll?: UIEventHandler<HTMLElement> })`; `[web/components/learning/LearningShell.tsx:LearningEmptyState]` — `LearningEmptyState({ title, description, action, icon, }: { title: ReactNode description?: ReactNode action?: ReactNode icon?: ReactNode })`; `[web/components/learning/LearningShell.tsx:LearningErrorState]` — `LearningErrorState({ message, onRetry, }: { message: ReactNode onRetry?: () => void })`; `[web/components/learning/LearningShell.tsx:LearningSkeleton]` — `LearningSkeleton({ count = 3 }: { count?: number })`.
- web/components/learning/LearningWays.tsx: `[web/components/learning/LearningWays.tsx:LearningWays]` — `LearningWays()`.
- web/components/learning/LibraryWorkspace.tsx: `[web/components/learning/LibraryWorkspace.tsx:workspaceName]` — `workspaceName(row: LearningOrigin, t: TFunction)`; `[web/components/learning/LibraryWorkspace.tsx:WorkspaceLabel]` — `WorkspaceLabel({ row }: { row: LearningOrigin })`; `[web/components/learning/LibraryWorkspace.tsx:useLibraryFilter]` — `useLibraryFilter<T extends LearningOrigin>(rows: T[])`; `[web/components/learning/LibraryWorkspace.tsx:useCreateRequest]` — `useCreateRequest(open: () => void)`; `[web/components/learning/LibraryWorkspace.tsx:useLearningCreation]` — `useLearningCreation(open: () => void)`; `[web/components/learning/LibraryWorkspace.tsx:requestedLearningCreation]` — `requestedLearningCreation()`.
- web/components/learning/practice/PracticeImport.tsx: `[web/components/learning/practice/PracticeImport.tsx:PracticeImport]` — `PracticeImport({ onClose, onImported, initialTarget, courseId = "", }: { onClose: () => void; onImported: (message: string) => void; initialTarget: "bank" | "mistakes"; courseId?: string; })`.
- web/components/learning/practice/PracticeInsights.tsx: `[web/components/learning/practice/PracticeInsights.tsx:PracticeInsights]` — `PracticeInsights({ courseId, revision, workspaceId }: { courseId: string; revision: number; workspaceId?: string })`.
- web/components/learning/practice/PracticePage.tsx: `[web/components/learning/practice/PracticePage.tsx:PracticePage]` — `PracticePage({ mode = "practice" }: { mode?: "practice" | "library" })`.
- web/components/learning/practice/PracticeSession.tsx: `[web/components/learning/practice/PracticeSession.tsx:PracticeSession]` — `PracticeSession({ ids, questions, onClose, backLabel, }: { ids?: number[] questions?: PracticeRef[] onClose: () => void backLabel?: string })`.
- web/components/learning/practice/ReviewHome.tsx: `[web/components/learning/practice/ReviewHome.tsx:ReviewHome]` — `ReviewHome()`.
- web/components/learning/surfaces.ts: `[web/components/learning/surfaces.ts:LearningSurface]`; `[web/components/learning/surfaces.ts:LEARNING_SURFACES]`; `[web/components/learning/surfaces.ts:learningSurface]`.

## Depends on / used by

External imports: `framer-motion`, `i18next`, `lucide-react`, `next/link`, `next/navigation`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/MarkdownRenderer.tsx`, `web/components/common/Modal.tsx`, `web/components/layout/FeaturePage.tsx`, `web/components/space/SpaceSectionHeader.tsx`, `web/components/space/learning/ProgressRing.tsx`, `web/components/space/question-bank/index.ts`, `web/hooks/useChatWorkspaces.ts`, `web/lib/api.ts`, `web/lib/learning-dashboard.ts`, `web/lib/learning-library.ts`, `web/lib/learning-routes.ts`, `web/lib/mastery-mode.ts`, `web/lib/pending-prompt.ts`, `web/lib/practice-api.ts`, `web/lib/practice-content.ts`, `web/lib/random-uuid.ts`, `web/lib/relative-time.ts`, `web/lib/workspace-scope.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(utility)/space/questions/page.tsx`, `web/app/(workspace)/learning/books/BooksRoute.tsx`, `web/app/(workspace)/learning/books/components/BookLibrary.tsx`, `web/app/(workspace)/learning/mastery/page.tsx`, `web/app/(workspace)/learning/page.tsx`, `web/app/(workspace)/learning/practice/page.tsx`, `web/components/reading/library/LibraryShell.tsx`, `web/components/reading/library/MaterialLibrary.tsx`, `web/components/reading/library/ReadingFolder.tsx`, `web/components/reading/library/ReadingLibrary.tsx`, `web/components/space/learning/TopicAtlas.tsx`, `web/components/space/learning/TopicMapCard.tsx`, `web/components/space/learning/TopicWizardSteps.tsx`, `web/components/watching/WatchingBrowser.tsx`.

## Invariants

- `[web/components/learning/LearningDashboard.tsx:LearningDashboard]` preserves each previously loaded source when that source fails and returns no replacements; the failure banner lists failed surfaces independently of retained content.

- `[web/components/learning/LearningDashboard.tsx:LearningDashboard]` has an explicit failure branch: `throw new Error('Learning index unavailable')`.

## Side Effects

- `[web/components/learning/LearningDashboard.tsx:LearningDashboard]` loads the global learning index with a 20-second abort timeout, avoids concurrent/hidden refreshes, refreshes on focus/visibility and every 30 seconds, and cleans up listeners/interval on unmount.

- `web/components/learning/ActivityLibrary.tsx`: explicit calls to `router.push`.
- `web/components/learning/LearningDashboard.tsx`: explicit calls to `apiFetch`, `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`.
- `web/components/learning/LibraryWorkspace.tsx`: explicit calls to `router.replace`, `router.push`.
- `web/components/learning/practice/PracticeInsights.tsx`: explicit calls to `router.replace`, `window.addEventListener`, `window.removeEventListener`.
- `web/components/learning/practice/PracticePage.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`, `router.replace`.
- `web/components/learning/practice/ReviewHome.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

