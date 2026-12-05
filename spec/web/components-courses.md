# Web components-courses

## Overview

Course shelves, course resources/conventions/syllabus, progress and next-step presentations, and organized session lists.

An active course shows its authorized classroom worksheet and course feed before the general progress and syllabus panels. When no course resources are attached, **Add material** links to the Materials heading. Shared worksheets remain available independently of attached resources.

## Key files

This contract owns 9 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/courses/CourseConventions.tsx` | `CourseConventions` |
| `web/components/courses/CourseDialog.tsx` | `CourseDialog` |
| `web/components/courses/CourseNextStep.tsx` | `CourseNextStep` |
| `web/components/courses/CourseProgress.tsx` | `CourseProgress` |
| `web/components/courses/CourseResources.tsx` | `CourseResources` |
| `web/components/courses/CourseScope.tsx` | `CourseScope`, `useCourseScope`, `CourseScopeChip` |
| `web/components/courses/CourseSyllabus.tsx` | `CourseSyllabus` |
| `web/components/courses/CoursesShelf.tsx` | `CoursesShelf` |
| `web/components/courses/OrganizedSessionList.tsx` | `OrganizedSessionList` |

## Interface

- web/components/courses/CourseConventions.tsx: `[web/components/courses/CourseConventions.tsx:CourseConventions]` (default export) — `CourseConventions({ instructions, agentNotes, onSave, }: { instructions: string; agentNotes: string; onSave: (instructions: string) => Promise<void>; })`.
- web/components/courses/CourseDialog.tsx: `[web/components/courses/CourseDialog.tsx:CourseDialog]` (default export) — `CourseDialog({ open, course, onClose, onSave, }: CourseDialogProps)`.
- web/components/courses/CourseNextStep.tsx: `[web/components/courses/CourseNextStep.tsx:CourseNextStep]` (default export) — `CourseNextStep({ state, courseId, }: { state: CourseState | null; courseId: string; })`.
- web/components/courses/CourseProgress.tsx: `[web/components/courses/CourseProgress.tsx:CourseProgress]` (default export) — `CourseProgress({ state, courseId, }: { state: CourseState | null; courseId: string; })`.
- web/components/courses/CourseResources.tsx: `[web/components/courses/CourseResources.tsx:CourseResources]` (default export) — `CourseResources({ courseId, resources, onAttach, onDetach, }: { courseId: string; resources: CourseResourceState[]; onAttach: (input: { kind: CourseResourceKind; ref_id: string; label: string; }) => Promise<void>; onDetach: (resourceId: string) => Promise<void>; })`.
- web/components/courses/CourseScope.tsx: `[web/components/courses/CourseScope.tsx:CourseScope]`; `[web/components/courses/CourseScope.tsx:useCourseScope]` — `useCourseScope(): CourseScope | null`; `[web/components/courses/CourseScope.tsx:CourseScopeChip]` — `CourseScopeChip({ scope }: { scope: CourseScope })`.
- web/components/courses/CourseSyllabus.tsx: `[web/components/courses/CourseSyllabus.tsx:CourseSyllabus]` (default export) — `CourseSyllabus({ state, onSave, onToggle, }: { state: CourseState | null; onSave: ( units: { id?: string; title: string; topics: string[] }[], ) => Promise<void>; onToggle: (unitId: string, covered: boolean) => Promise<void>; })`.
- web/components/courses/CoursesShelf.tsx: `[web/components/courses/CoursesShelf.tsx:CoursesShelf]` (default export) — `CoursesShelf()`.
- web/components/courses/OrganizedSessionList.tsx: `[web/components/courses/OrganizedSessionList.tsx:OrganizedSessionList]` (default export) — `OrganizedSessionList({ sessions, courses, workspaces = [], groupWorkspaces = false, onNewWorkspaceChat, masteryTopics = [], readingCollections = [], activeSessionId, liveSessionIds, emptyLabel, nested = true, onSelect, onRename, onDelete, onOrganize, manualOrder, onReorder, onResetOrder, scrollRef, }: OrganizedSessionListProps)`.

## Depends on / used by

External imports: `lucide-react`, `next/link`, `next/navigation`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/Modal.tsx`, `web/components/layout/FeaturePage.tsx`, `web/components/sidebar/SessionAvatar.tsx`, `web/hooks/useDragSort.ts`, `web/lib/courses-api.ts`, `web/lib/floating-menu.ts`, `web/lib/learning-api.ts`, `web/lib/learning-routes.ts`, `web/lib/notifications.ts`, `web/lib/pending-prompt.ts`, `web/lib/reading-workspace-api.ts`, `web/lib/relative-time.ts`, `web/lib/session-api.ts`, `web/lib/session-organization.ts`, `web/lib/session-title.ts`, `web/lib/session-unread.ts`, `web/lib/sidebar-entries.ts`, `web/lib/sidebar-layout.ts`, `web/lib/task-board-api.ts`, `web/lib/task-board-store.ts`, `web/lib/workspaces-api.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(utility)/courses/[courseId]/page.tsx`, `web/app/(utility)/courses/page.tsx`, `web/app/(workspace)/learning/mastery/page.tsx`, `web/components/reading/library/ReadingLibrary.tsx`, `web/components/space/ChatHistorySection.tsx`, `web/components/workspaces/WorkspaceChatGroups.tsx`.

## Search result rows

OrganizedSessionList's optional search mode uses the supplied ordering and flat
matching rows. The primary button exposes plain text evidence and source
context. Management callbacks in this mode carry the selected workspace's row
when identical IDs exist in separate workspaces. Ordinary list and sidebar
callers keep the existing callback signatures, grouping and navigation.

## Invariants

- Conversation action menus opened inside a modal render within that modal. Keyboard activation focuses the first action, and Escape closes the menu and restores focus to its trigger before the enclosing modal can dismiss.
- `[web/components/courses/CourseScope.tsx:useCourseScope]` reads `?course=<id>`, returns null without it, resolves only the matching course and re-reads after successful attach. Resource creation is independent: failed courtesy attachment is swallowed; unresolved course labels still retain the id.


## Side Effects

- `[web/components/courses/CourseScope.tsx:CourseScopeChip]` removes course scope by replacing the pathname, while its link opens the matching course.

- `web/components/courses/CourseNextStep.tsx`: explicit calls to `router.push`.
- `web/components/courses/CourseScope.tsx`: explicit calls to `router.replace`.
- `web/components/courses/OrganizedSessionList.tsx`: explicit calls to `document.addEventListener`, `window.addEventListener`, `document.removeEventListener`, `window.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

