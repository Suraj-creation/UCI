# Web app

## Overview

Next App Router entry points, layouts and route-local rendering code. Route groups select layout boundaries without contributing URL segments. Dedicated upload routes stream multipart traffic around Proxy body cloning.

## Key files

This contract owns 110 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/app/(admin)/admin/users/page.tsx` | `AdminUsersPage` |
| `web/app/(admin)/layout.tsx` | `AdminLayout` |
| `web/app/(auth)/layout.tsx` | `AuthLayout` |
| `web/app/(auth)/login/page.tsx` | `LoginPage` |
| `web/app/(auth)/register/page.tsx` | `RegisterPage` |
| `web/app/(settings)/layout.tsx` | `SettingsRouteLayout` |
| `web/app/(settings)/settings/[section]/page.tsx` | `SettingsSectionPage` |
| `web/app/(settings)/settings/layout.tsx` | `SettingsLayout` |
| `web/app/(settings)/settings/page.tsx` | `SettingsEntry` |
| `web/app/(utility)/agents/layout.tsx` | `AgentsLayout` |
| `web/app/(utility)/agents/page.tsx` | `AgentsPage` |
| `web/app/(utility)/avatar-preview/page.tsx` | `AvatarPreview` |
| `web/app/(utility)/courses/[courseId]/page.tsx` | `CourseDetailPage` |
| `web/app/(utility)/courses/layout.tsx` | `CoursesLayout` |
| `web/app/(utility)/courses/page.tsx` | `CoursesPage` |
| `web/app/(utility)/knowledge-bases/[kbName]/page.tsx` | `Page` |
| `web/app/(utility)/knowledge-bases/page.tsx` | `Page` |
| `web/app/(utility)/layout.tsx` | `UtilityLayout` |
| `web/app/(utility)/memory/graph/page.tsx` | `MemoryGraphPage` |
| `web/app/(utility)/memory/l1/page.tsx` | `MemoryL1Page` |
| `web/app/(utility)/memory/l2/[surface]/page.tsx` | `MemoryL2WorkbenchPage` |
| `web/app/(utility)/memory/l2/page.tsx` | `MemoryL2Page` |
| `web/app/(utility)/memory/l3/[slot]/page.tsx` | `MemoryL3WorkbenchPage` |
| `web/app/(utility)/memory/l3/page.tsx` | `MemoryL3Page` |
| `web/app/(utility)/memory/layout.tsx` | `MemoryLayout` |
| `web/app/(utility)/memory/page.tsx` | `MemoryPage` |
| `web/app/(utility)/memory/resolve/page.tsx` | `MemoryResolvePage` |
| `web/app/(utility)/notebooks/NotebooksRoute.tsx` | `NotebookPage` |
| `web/app/(utility)/notebooks/[notebookId]/page.tsx` | Re-export facade |
| `web/app/(utility)/notebooks/page.tsx` | Re-export facade |
| `web/app/(utility)/profile/page.tsx` | `ProfilePage` |
| `web/app/(utility)/session-handoff/page.tsx` | `SessionHandoffPage` |
| `web/app/(utility)/settings/progress/page.tsx` | `LearningProgressPage` |
| `web/app/(utility)/space/chat-history/page.tsx` | `SpaceChatHistoryPage` |
| `web/app/(utility)/space/cli-apps/page.tsx` | `SpaceCliAppsPage` |
| `web/app/(utility)/space/journal/page.tsx` | `JournalPage` |
| `web/app/(utility)/space/layout.tsx` | `SpaceLayout` |
| `web/app/(utility)/space/mcp/page.tsx` | `SpaceMcpPage` |
| `web/app/(utility)/space/page.tsx` | `SpaceIndexPage` |
| `web/app/(utility)/space/personas/page.tsx` | `SpacePersonasPage` |
| `web/app/(utility)/space/questions/page.tsx` | `SpaceQuestionsPage` |
| `web/app/(utility)/space/skills/page.tsx` | `SpaceSkillsPage` |
| `web/app/(workspace)/chat/[sessionId]/page.tsx` | `ChatSessionPage` |
| `web/app/(workspace)/chat/page.tsx` | `ChatPage` |
| `web/app/(workspace)/co-writer/[docId]/page.tsx` | `CoWriterPage` |
| `web/app/(workspace)/co-writer/page.tsx` | `CoWriterHomePage` |
| `web/app/(workspace)/co-writer/CoWriterShelf.tsx` | `CoWriterShelf` |
| `web/app/(workspace)/co-writer/sampleTemplate.ts` | `CO_WRITER_SAMPLE_TEMPLATE` |
| `web/app/(workspace)/kanban/page.tsx` | `KanbanPage` |
| `web/app/(workspace)/layout.tsx` | `WorkspaceLayout` |
| `web/app/(workspace)/learning/books/BooksRoute.tsx` | `BookPage` |
| `web/app/(workspace)/learning/books/[bookId]/page.tsx` | Re-export facade |
| `web/app/(workspace)/learning/books/[bookId]/pages/[pageId]/page.tsx` | Re-export facade |
| `web/app/(workspace)/learning/books/components/BookChatPanel.tsx` | `BookChatPanelProps`, `BookChatPanel` |
| `web/app/(workspace)/learning/books/components/BookCreator.tsx` | `BookCreatorProps`, `BookCreator` |
| `web/app/(workspace)/learning/books/components/BookGenerationActivity.tsx` | `BookGenerationActivityProps`, `BookGenerationActivity` |
| `web/app/(workspace)/learning/books/components/BookHealthBanner.tsx` | `BookHealthBannerProps`, `BookHealthBanner` |
| `web/app/(workspace)/learning/books/components/BookLibrary.tsx` | `BookLibraryProps`, `BookLibrary` |
| `web/app/(workspace)/learning/books/components/BookPausedBanner.tsx` | `BookPausedBannerProps`, `BookPausedBanner` |
| `web/app/(workspace)/learning/books/components/BookSidebar.tsx` | `BookSidebarProps`, `BookSidebar` |
| `web/app/(workspace)/learning/books/components/LearningCapturePanel.tsx` | `LearningCapturePanel` |
| `web/app/(workspace)/learning/books/components/PageOutlineNav.tsx` | `PageOutlineNavProps`, `PageOutlineNav` |
| `web/app/(workspace)/learning/books/components/PageReader.tsx` | `PageReaderProps`, `PageReader` |
| `web/app/(workspace)/learning/books/components/SpineEditor.tsx` | `SpineEditorProps`, `SpineEditor` |
| `web/app/(workspace)/learning/books/components/blocks/AnimationBlock.tsx` | `AnimationBlockProps`, `AnimationBlock` |
| `web/app/(workspace)/learning/books/components/blocks/BlockBodyEditor.tsx` | `BlockBodyEditorProps`, `BlockBodyEditor` |
| `web/app/(workspace)/learning/books/components/blocks/BlockRenderer.tsx` | `BlockRendererProps`, `BlockRenderer` |
| `web/app/(workspace)/learning/books/components/blocks/CalloutBlock.tsx` | `CalloutBlockProps`, `CalloutBlock` |
| `web/app/(workspace)/learning/books/components/blocks/CodeBlock.tsx` | `CodeBlockProps`, `CodeBlock` |
| `web/app/(workspace)/learning/books/components/blocks/ConceptGraphBlock.tsx` | `ConceptGraphBlockProps`, `ConceptGraphBlock` |
| `web/app/(workspace)/learning/books/components/blocks/DeepDiveBlock.tsx` | `DeepDiveBlockProps`, `DeepDiveBlock` |
| `web/app/(workspace)/learning/books/components/blocks/FigureBlock.tsx` | `FigureBlockProps`, `FigureBlock` |
| `web/app/(workspace)/learning/books/components/blocks/FlashCardsBlock.tsx` | `FlashCardsBlockProps`, `FlashCardsBlock` |
| `web/app/(workspace)/learning/books/components/blocks/InteractiveBlock.tsx` | `InteractiveBlockProps`, `InteractiveBlock` |
| `web/app/(workspace)/learning/books/components/blocks/PlaceholderBlock.tsx` | `PlaceholderBlockProps`, `PlaceholderBlock` |
| `web/app/(workspace)/learning/books/components/blocks/QuizBlock.tsx` | `QuizAttemptArgs`, `QuizBlockProps`, `QuizBlock` |
| `web/app/(workspace)/learning/books/components/blocks/SectionBlock.tsx` | `SectionBlockProps`, `SectionBlock` |
| `web/app/(workspace)/learning/books/components/blocks/TextBlock.tsx` | `TextBlockProps`, `TextBlock` |
| `web/app/(workspace)/learning/books/components/blocks/TimelineBlock.tsx` | `TimelineBlockProps`, `TimelineBlock` |
| `web/app/(workspace)/learning/books/components/blocks/UserNoteBlock.tsx` | `UserNoteBlockProps`, `UserNoteBlock` |
| `web/app/(workspace)/learning/books/page.tsx` | Re-export facade |
| `web/app/(workspace)/learning/layout.tsx` | `LearningLayout` |
| `web/app/(workspace)/learning/mastery/[pathId]/page.tsx` | `MasteryTopicPage` |
| `web/app/(workspace)/learning/mastery/[pathId]/sessions/[sessionId]/page.tsx` | `MasteryStudySessionPage` |
| `web/app/(workspace)/learning/mastery/[pathId]/sessions/layout.tsx` | `MasteryStudyLayout` |
| `web/app/(workspace)/learning/mastery/[pathId]/sessions/page.tsx` | `MasteryStudyPage` |
| `web/app/(workspace)/learning/mastery/layout.tsx` | `MasteryLayout` |
| `web/app/(workspace)/learning/mastery/page.tsx` | `MasteryPathPage` |
| `web/app/(workspace)/learning/page.tsx` | `LearningPage` |
| `web/app/(workspace)/learning/practice/page.tsx` | `Page` |
| `web/app/(workspace)/learning/reading/[workspaceId]/page.tsx` | `NewImmersiveReadingSessionRoute` |
| `web/app/(workspace)/learning/reading/[workspaceId]/sessions/[sessionId]/page.tsx` | `ImmersiveReadingWorkspaceSessionRoute` |
| `web/app/(workspace)/learning/reading/[workspaceId]/sessions/page.tsx` | `ImmersiveReadingWorkspaceRoute` |
| `web/app/(workspace)/learning/reading/folders/[folderId]/page.tsx` | `ImmersiveReadingFolderRoute` |
| `web/app/(workspace)/learning/reading/layout.tsx` | `ReadingLayout` |
| `web/app/(workspace)/learning/reading/materials/page.tsx` | `ReadingMaterialsRoute` |
| `web/app/(workspace)/learning/reading/page.tsx` | `ImmersiveReadingLibraryRoute` |
| `web/app/(workspace)/learning/watching/[sessionId]/page.tsx` | `WatchingPage` |
| `web/app/(workspace)/learning/watching/page.tsx` | `WatchingPage` |
| `web/app/(workspace)/page.tsx` | `WorkspaceRootPage` |
| `web/app/(workspace)/partners/[partnerId]/page.tsx` | `PartnerDetailPage` |
| `web/app/(workspace)/partners/groups/[groupId]/page.tsx` | `PartnerGroupPage` |
| `web/app/(workspace)/partners/groups/new/page.tsx` | `NewPartnerGroupPage` |
| `web/app/(workspace)/partners/new/page.tsx` | `NewPartnerPage` |
| `web/app/(workspace)/partners/page.tsx` | `PartnersPage` |
| `web/app/(workspace)/whisper/page.tsx` | `WhisperPage` |
| `web/app/api/knowledge-bases/[kbName]/upload/route.ts` | `runtime`, `dynamic`, `POST` |
| `web/app/api/knowledge-bases/route.ts` | `runtime`, `dynamic`, `GET`, `POST` |
| `web/app/globals.css` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/app/handoff/page.tsx` | `HandoffPage` |
| `web/app/layout.tsx` | `metadata`, `RootLayout` |

## Interface

### Complete page and route-handler map

The static inventory contains **62 page files** and **2 route-handler files (3 method/path registrations)**. Dynamic names below are literal route params; no catch-all segment was found. Route groups are layout-only.

| URL | Page file / interface | Purpose |
| --- | --- | --- |
| `/` | `[web/app/(workspace)/page.tsx:WorkspaceRootPage]` | Fallback redirect to /chat; next.config normally redirects before render. |
| `/admin/users` | `[web/app/(admin)/admin/users/page.tsx:AdminUsersPage]` | Admin user management, grants, guardians and book permissions. |
| `/agents` | `[web/app/(utility)/agents/page.tsx:AgentsPage]` | Connected and imported agent hub. |
| `/avatar-preview` | `[web/app/(utility)/avatar-preview/page.tsx:AvatarPreview]` | Avatar preview gallery. |
| `/chat` | `[web/app/(workspace)/chat/page.tsx:ChatPage]` | New chat workspace. |
| `/chat/[sessionId]` | `[web/app/(workspace)/chat/[sessionId]/page.tsx:ChatSessionPage]` | Same chat workspace with route-selected session. |
| `/co-writer` | `[web/app/(workspace)/co-writer/page.tsx:CoWriterHomePage]` | The initial route lists drafts and renders the loading shell. The shelf and document actions load after the list settles. The sample template loads when selected. |
| `/co-writer/[docId]` | `[web/app/(workspace)/co-writer/[docId]/page.tsx:CoWriterPage]` | Client CoWriterWorkspace using useParams; array docId takes the first value and absent docId becomes empty. |
| `/courses` | `[web/app/(utility)/courses/page.tsx:CoursesPage]` | Course shelf. |
| `/courses/[courseId]` | `[web/app/(utility)/courses/[courseId]/page.tsx:CourseDetailPage]` | Course detail/resources/syllabus and course-scoped navigation. |
| `/handoff` | `[web/app/handoff/page.tsx:HandoffPage]` | Public one-time session handoff exchange/completion. |
| `/kanban` | `[web/app/(workspace)/kanban/page.tsx:KanbanPage]` | Task board. |
| `/knowledge-bases` | `[web/app/(utility)/knowledge-bases/page.tsx:Page]` | Knowledge library and connection/create entry. |
| `/knowledge-bases/[kbName]` | `[web/app/(utility)/knowledge-bases/[kbName]/page.tsx:Page]` | Knowledge base detail using the shared KnowledgePage. |
| `/learning` | `[web/app/(workspace)/learning/page.tsx:LearningPage]` | Learning dashboard. |
| `/learning/books` | `web/app/(workspace)/learning/books/page.tsx` (re-exports default) | Book library/creation, shared BooksRoute. |
| `/learning/books/[bookId]` | `web/app/(workspace)/learning/books/[bookId]/page.tsx` (re-exports default) | Book workspace, shared BooksRoute. |
| `/learning/books/[bookId]/pages/[pageId]` | `web/app/(workspace)/learning/books/[bookId]/pages/[pageId]/page.tsx` (re-exports default) | Selected book page, shared BooksRoute. |
| `/learning/mastery` | `[web/app/(workspace)/learning/mastery/page.tsx:MasteryPathPage]` | Mastery topics. |
| `/learning/mastery/[pathId]` | `[web/app/(workspace)/learning/mastery/[pathId]/page.tsx:MasteryTopicPage]` | Mastery path map/detail. |
| `/learning/mastery/[pathId]/sessions` | `[web/app/(workspace)/learning/mastery/[pathId]/sessions/page.tsx:MasteryStudyPage]` | New mastery conversation with optional normalized mode/course. |
| `/learning/mastery/[pathId]/sessions/[sessionId]` | `[web/app/(workspace)/learning/mastery/[pathId]/sessions/[sessionId]/page.tsx:MasteryStudySessionPage]` | Existing mastery conversation with path/session/course. |
| `/learning/practice` | `[web/app/(workspace)/learning/practice/page.tsx:Page]` | Spaced-practice page. |
| `/learning/reading` | `[web/app/(workspace)/learning/reading/page.tsx:ImmersiveReadingLibraryRoute]` | Reading library. |
| `/learning/reading/[workspaceId]` | `[web/app/(workspace)/learning/reading/[workspaceId]/page.tsx:NewImmersiveReadingSessionRoute]` | New conversation in reading workspace. |
| `/learning/reading/[workspaceId]/sessions` | `[web/app/(workspace)/learning/reading/[workspaceId]/sessions/page.tsx:ImmersiveReadingWorkspaceRoute]` | Reading workspace conversation entry. |
| `/learning/reading/[workspaceId]/sessions/[sessionId]` | `[web/app/(workspace)/learning/reading/[workspaceId]/sessions/[sessionId]/page.tsx:ImmersiveReadingWorkspaceSessionRoute]` | Existing reading workspace conversation. |
| `/learning/reading/folders/[folderId]` | `[web/app/(workspace)/learning/reading/folders/[folderId]/page.tsx:ImmersiveReadingFolderRoute]` | Decoded reading folder. |
| `/learning/reading/materials` | `[web/app/(workspace)/learning/reading/materials/page.tsx:ReadingMaterialsRoute]` | Reading material library. |
| `/learning/watching` | `[web/app/(workspace)/learning/watching/page.tsx:WatchingPage]` | Legacy redirect to READING_HOME after awaiting searchParams; preserves scalar query entries. |
| `/learning/watching/[sessionId]` | `[web/app/(workspace)/learning/watching/[sessionId]/page.tsx:WatchingPage]` | LegacyWatchingSession bridge to unified reading. |
| `/login` | `[web/app/(auth)/login/page.tsx:LoginPage]` | Cookie-session sign-in with validated return destination. |
| `/memory` | `[web/app/(utility)/memory/page.tsx:MemoryPage]` | Memory layer hub. |
| `/memory/graph` | `[web/app/(utility)/memory/graph/page.tsx:MemoryGraphPage]` | Memory graph. |
| `/memory/l1` | `[web/app/(utility)/memory/l1/page.tsx:MemoryL1Page]` | Snapshot workbench, optional surface/ref deep link. |
| `/memory/l2` | `[web/app/(utility)/memory/l2/page.tsx:MemoryL2Page]` | Layer-2 document workbench. |
| `/memory/l2/[surface]` | `[web/app/(utility)/memory/l2/[surface]/page.tsx:MemoryL2WorkbenchPage]` | Layer-2 document selection; validates surface. |
| `/memory/l3` | `[web/app/(utility)/memory/l3/page.tsx:MemoryL3Page]` | Layer-3 slot workbench. |
| `/memory/l3/[slot]` | `[web/app/(utility)/memory/l3/[slot]/page.tsx:MemoryL3WorkbenchPage]` | Layer-3 slot selection; validates slot. |
| `/memory/resolve` | `[web/app/(utility)/memory/resolve/page.tsx:MemoryResolvePage]` | Resolve memory entry ref into a navigable destination. |
| `/notebooks` | `web/app/(utility)/notebooks/page.tsx` (re-exports default) | Notebook console, optional course scope. |
| `/notebooks/[notebookId]` | `web/app/(utility)/notebooks/[notebookId]/page.tsx` (re-exports default) | Same notebook console with requested notebook. |
| `/partners` | `[web/app/(workspace)/partners/page.tsx:PartnersPage]` | Partner list/lifecycle actions. |
| `/partners/[partnerId]` | `[web/app/(workspace)/partners/[partnerId]/page.tsx:PartnerDetailPage]` | Partner configuration/chat. |
| `/partners/groups/[groupId]` | `[web/app/(workspace)/partners/groups/[groupId]/page.tsx:PartnerGroupPage]` | Partner group discussion. |
| `/partners/groups/new` | `[web/app/(workspace)/partners/groups/new/page.tsx:NewPartnerGroupPage]` | Partner group creation. |
| `/partners/new` | `[web/app/(workspace)/partners/new/page.tsx:NewPartnerPage]` | Partner authoring. |
| `/profile` | `[web/app/(utility)/profile/page.tsx:ProfilePage]` | Current account profile/avatar and credentials. |
| `/register` | `[web/app/(auth)/register/page.tsx:RegisterPage]` | Account registration/first-user flow. |
| `/session-handoff` | `[web/app/(utility)/session-handoff/page.tsx:SessionHandoffPage]` | Session handoff creation/status UI. |
| `/settings` | `[web/app/(settings)/settings/page.tsx:SettingsEntry]` | Client resolution of legacy query/hash settings destination. |
| `/settings/[section]` | `[web/app/(settings)/settings/[section]/page.tsx:SettingsSectionPage]` | SettingsPageContent receives awaited section param. |
| `/settings/progress` | `[web/app/(utility)/settings/progress/page.tsx:LearningProgressPage]` | Learning progress utility surface. |
| `/space` | `[web/app/(utility)/space/page.tsx:SpaceIndexPage]` | Personal-space dashboard. |
| `/space/chat-history` | `[web/app/(utility)/space/chat-history/page.tsx:SpaceChatHistoryPage]` | Imported/current chat history. |
| `/space/cli-apps` | `[web/app/(utility)/space/cli-apps/page.tsx:SpaceCliAppsPage]` | CLI app store/installed grants. |
| `/space/journal` | `[web/app/(utility)/space/journal/page.tsx:JournalPage]` | Learning journal panel. |
| `/space/mcp` | `[web/app/(utility)/space/mcp/page.tsx:SpaceMcpPage]` | MCP store. |
| `/space/personas` | `[web/app/(utility)/space/personas/page.tsx:SpacePersonasPage]` | Persona library. |
| `/space/questions` | `[web/app/(utility)/space/questions/page.tsx:SpaceQuestionsPage]` | Question bank. |
| `/space/skills` | `[web/app/(utility)/space/skills/page.tsx:SpaceSkillsPage]` | Skill library. |
| `/whisper` | `[web/app/(workspace)/whisper/page.tsx:WhisperPage]` | Whisper conversation room. |

| Method / URL | Handler | Behavior |
| --- | --- | --- |
| GET `/api/knowledge-bases` | `[web/app/api/knowledge-bases/route.ts:GET]` | Node/force-dynamic streaming backend forwarding; GET carries no body. |
| POST `/api/knowledge-bases` | `[web/app/api/knowledge-bases/route.ts:POST]` | Node/force-dynamic knowledge creation/upload forwarding. |
| POST `/api/knowledge-bases/[kbName]/upload` | `[web/app/api/knowledge-bases/[kbName]/upload/route.ts:POST]` | Node/force-dynamic per-base streaming upload forwarding. |

### Layout, compatibility and proxy boundaries

- `(workspace)` mounts task sync, capability access, Suspense, keyed workspace runtime, chat runtime, reading provider and workspace sidebar/AppShell. `(utility)` mounts capability access and UtilitySidebar/AppShell. `(settings)` has capability gating and an independent settings provider/navigation subtree. `(auth)` centers its children; `(admin)` supplies only the visual shell. These layout names do not imply backend authorization.
- Workspace switches wait for draft persistence and any composer transfer. A scope change within the fresh `/chat` page adds the destination URL to browser history and lets `WorkspaceRuntimeBoundary` recreate the scoped clients from the new query. Switches to a different page use the App Router.
- `[web/next.config.js:nextConfig]` declares `/` → `/chat` temporary redirect; `/mastery/:pathId/study` and `/mastery/:pathId/study/:sessionId` → learning mastery sessions with 301; each legacy `/books/:path*`, `/mastery/:path*`, `/reading/:path*`, `/watching/:path*` maps to `/learning/<surface>/:path*` with 301. The root page retains a fallback redirect.
- `[web/lib/proxy-policy.ts:isRetiredPagePath]` returns true for exact `/partners/groups`, which Proxy answers 404 before `[partnerId]` can consume `groups`. `/auth/callback` rewrites to `/api/auth/openai-codex/callback` preserving search.
- `[web/proxy.ts:proxy]` rewrites backend paths before checking page cookies. Invalid cookie redirects preserve pathname/query as `next` and delete a present invalid cookie; fragments are restored by the client safe-return helpers because the server cannot read them.
- Next matcher excludes `_next/static`, `_next/image`, favicon and the dedicated knowledge-base multipart endpoints. Static public asset extensions are auth-exempt; this is separate from backend authorization.

- web/app/(admin)/admin/users/page.tsx: `[web/app/(admin)/admin/users/page.tsx:AdminUsersPage]` (default export) — `AdminUsersPage()`.
- web/app/(admin)/layout.tsx: `[web/app/(admin)/layout.tsx:AdminLayout]` (default export) — `AdminLayout({ children, }: { children: React.ReactNode; })`.
- web/app/(auth)/layout.tsx: `[web/app/(auth)/layout.tsx:AuthLayout]` (default export) — `AuthLayout({ children, }: { children: React.ReactNode; })`.
- web/app/(auth)/login/page.tsx: `[web/app/(auth)/login/page.tsx:LoginPage]` (default export) — `LoginPage()`.
- web/app/(auth)/register/page.tsx: `[web/app/(auth)/register/page.tsx:RegisterPage]` (default export) — `RegisterPage()`.
- web/app/(settings)/layout.tsx: `[web/app/(settings)/layout.tsx:SettingsRouteLayout]` (default export) — `SettingsRouteLayout({ children, }: { children: React.ReactNode; })`.
- web/app/(settings)/settings/[section]/page.tsx: `[web/app/(settings)/settings/[section]/page.tsx:SettingsSectionPage]` (default export) — `SettingsSectionPage({ params, }: { params: Promise<{ section: string }>; })`.
- web/app/(settings)/settings/layout.tsx: `[web/app/(settings)/settings/layout.tsx:SettingsLayout]` (default export) — `SettingsLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.
- web/app/(settings)/settings/page.tsx: `[web/app/(settings)/settings/page.tsx:SettingsEntry]` (default export) — `SettingsEntry()`.
- web/app/(utility)/agents/layout.tsx: `[web/app/(utility)/agents/layout.tsx:AgentsLayout]` (default export) — `AgentsLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.
- web/app/(utility)/agents/page.tsx: `[web/app/(utility)/agents/page.tsx:AgentsPage]` (default export) — `AgentsPage()`.
- web/app/(utility)/avatar-preview/page.tsx: `[web/app/(utility)/avatar-preview/page.tsx:AvatarPreview]` (default export) — `AvatarPreview()`.
- web/app/(utility)/courses/[courseId]/page.tsx: `[web/app/(utility)/courses/[courseId]/page.tsx:CourseDetailPage]` (default export) — `CourseDetailPage()`.
- web/app/(utility)/courses/layout.tsx: `[web/app/(utility)/courses/layout.tsx:CoursesLayout]` (default export) — `CoursesLayout({ children, }: Readonly<{ children: React.ReactNode }>)`.
- web/app/(utility)/courses/page.tsx: `[web/app/(utility)/courses/page.tsx:CoursesPage]` (default export) — `CoursesPage()`.
- web/app/(utility)/knowledge-bases/[kbName]/page.tsx: `[web/app/(utility)/knowledge-bases/[kbName]/page.tsx:Page]` (default export) — `Page()`.
- web/app/(utility)/knowledge-bases/page.tsx: `[web/app/(utility)/knowledge-bases/page.tsx:Page]` (default export) — `Page()`.
- web/app/(utility)/layout.tsx: `[web/app/(utility)/layout.tsx:UtilityLayout]` (default export) — `UtilityLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.
- web/app/(utility)/memory/graph/page.tsx: `[web/app/(utility)/memory/graph/page.tsx:MemoryGraphPage]` (default export) — `MemoryGraphPage()`.
- web/app/(utility)/memory/l1/page.tsx: `[web/app/(utility)/memory/l1/page.tsx:MemoryL1Page]` (default export) — `MemoryL1Page()`.
- web/app/(utility)/memory/l2/[surface]/page.tsx: `[web/app/(utility)/memory/l2/[surface]/page.tsx:MemoryL2WorkbenchPage]` (default export) — `MemoryL2WorkbenchPage()`.
- web/app/(utility)/memory/l2/page.tsx: `[web/app/(utility)/memory/l2/page.tsx:MemoryL2Page]` (default export) — `MemoryL2Page()`.
- web/app/(utility)/memory/l3/[slot]/page.tsx: `[web/app/(utility)/memory/l3/[slot]/page.tsx:MemoryL3WorkbenchPage]` (default export) — `MemoryL3WorkbenchPage()`.
- web/app/(utility)/memory/l3/page.tsx: `[web/app/(utility)/memory/l3/page.tsx:MemoryL3Page]` (default export) — `MemoryL3Page()`.
- web/app/(utility)/memory/layout.tsx: `[web/app/(utility)/memory/layout.tsx:MemoryLayout]` (default export) — `MemoryLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.
- web/app/(utility)/memory/page.tsx: `[web/app/(utility)/memory/page.tsx:MemoryPage]` (default export) — `MemoryPage()`.
- web/app/(utility)/memory/resolve/page.tsx: `[web/app/(utility)/memory/resolve/page.tsx:MemoryResolvePage]` (default export) — `MemoryResolvePage()`.
- web/app/(utility)/notebooks/NotebooksRoute.tsx: `[web/app/(utility)/notebooks/NotebooksRoute.tsx:NotebookPage]` (default export) — `NotebookPage()`.
- `web/app/(utility)/notebooks/[notebookId]/page.tsx` forwards `export { default } from "../NotebooksRoute";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/app/(utility)/notebooks/NotebooksRoute.tsx:NotebookPage]`.
- `web/app/(utility)/notebooks/page.tsx` forwards `export { default } from "./NotebooksRoute";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/app/(utility)/notebooks/NotebooksRoute.tsx:NotebookPage]`.
- web/app/(utility)/profile/page.tsx: `[web/app/(utility)/profile/page.tsx:ProfilePage]` (default export) — `ProfilePage()`.
- web/app/(utility)/session-handoff/page.tsx: `[web/app/(utility)/session-handoff/page.tsx:SessionHandoffPage]` (default export) — `SessionHandoffPage()`.
- web/app/(utility)/settings/progress/page.tsx: `[web/app/(utility)/settings/progress/page.tsx:LearningProgressPage]` (default export) — `LearningProgressPage()`.
- web/app/(utility)/space/chat-history/page.tsx: `[web/app/(utility)/space/chat-history/page.tsx:SpaceChatHistoryPage]` (default export) — `SpaceChatHistoryPage()`.
- web/app/(utility)/space/cli-apps/page.tsx: `[web/app/(utility)/space/cli-apps/page.tsx:SpaceCliAppsPage]` (default export) — `SpaceCliAppsPage()`.
- web/app/(utility)/space/journal/page.tsx: `[web/app/(utility)/space/journal/page.tsx:JournalPage]` (default export) — `JournalPage()`.
- web/app/(utility)/space/layout.tsx: `[web/app/(utility)/space/layout.tsx:SpaceLayout]` (default export) — `SpaceLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.
- web/app/(utility)/space/mcp/page.tsx: `[web/app/(utility)/space/mcp/page.tsx:SpaceMcpPage]` (default export) — `SpaceMcpPage()`.
- web/app/(utility)/space/page.tsx: `[web/app/(utility)/space/page.tsx:SpaceIndexPage]` (default export) — `SpaceIndexPage()`.
- web/app/(utility)/space/personas/page.tsx: `[web/app/(utility)/space/personas/page.tsx:SpacePersonasPage]` (default export) — `SpacePersonasPage()`.
- web/app/(utility)/space/questions/page.tsx: `[web/app/(utility)/space/questions/page.tsx:SpaceQuestionsPage]` (default export) — `SpaceQuestionsPage()`.
- web/app/(utility)/space/skills/page.tsx: `[web/app/(utility)/space/skills/page.tsx:SpaceSkillsPage]` (default export) — `SpaceSkillsPage()`.
- web/app/(workspace)/chat/[sessionId]/page.tsx: `[web/app/(workspace)/chat/[sessionId]/page.tsx:ChatSessionPage]` (default export) — `ChatSessionPage()`.
- web/app/(workspace)/chat/page.tsx: `[web/app/(workspace)/chat/page.tsx:ChatPage]` (default export) — `ChatPage()`.
- web/app/(workspace)/co-writer/[docId]/page.tsx: `[web/app/(workspace)/co-writer/[docId]/page.tsx:CoWriterPage]` (default export) — `CoWriterPage()`.
- web/app/(workspace)/co-writer/page.tsx: `[web/app/(workspace)/co-writer/page.tsx:CoWriterHomePage]` (default export) — `CoWriterHomePage()`.
- web/app/(workspace)/co-writer/sampleTemplate.ts: `[web/app/(workspace)/co-writer/sampleTemplate.ts:CO_WRITER_SAMPLE_TEMPLATE]`.
- web/app/(workspace)/kanban/page.tsx: `[web/app/(workspace)/kanban/page.tsx:KanbanPage]` (default export) — `KanbanPage()`.
- web/app/(workspace)/layout.tsx: `[web/app/(workspace)/layout.tsx:WorkspaceLayout]` (default export) — `WorkspaceLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.
- web/app/(workspace)/learning/books/BooksRoute.tsx: `[web/app/(workspace)/learning/books/BooksRoute.tsx:BookPage]` (default export) — `BookPage()`.
- `web/app/(workspace)/learning/books/[bookId]/page.tsx` forwards `export { default } from "../BooksRoute";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/app/(workspace)/learning/books/BooksRoute.tsx:BookPage]`.
- `web/app/(workspace)/learning/books/[bookId]/pages/[pageId]/page.tsx` forwards `export { default } from "../../../BooksRoute";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/app/(workspace)/learning/books/BooksRoute.tsx:BookPage]`.
- web/app/(workspace)/learning/books/components/BookChatPanel.tsx: `[web/app/(workspace)/learning/books/components/BookChatPanel.tsx:BookChatPanelProps]`; `[web/app/(workspace)/learning/books/components/BookChatPanel.tsx:BookChatPanel]` (default export) — `BookChatPanel({ book, page, open, onClose, initialSessionId = null, onSessionResolved, }: BookChatPanelProps)`.
- web/app/(workspace)/learning/books/components/BookCreator.tsx: `[web/app/(workspace)/learning/books/components/BookCreator.tsx:BookCreatorProps]`; `[web/app/(workspace)/learning/books/components/BookCreator.tsx:BookCreator]` (default export) — `BookCreator({ back, onCreate, loading = false, book = null, proposal = null, onConfirmProposal, confirmLoading = false, }: BookCreatorProps)`.
- web/app/(workspace)/learning/books/components/BookGenerationActivity.tsx: `[web/app/(workspace)/learning/books/components/BookGenerationActivity.tsx:BookGenerationActivityProps]`; `[web/app/(workspace)/learning/books/components/BookGenerationActivity.tsx:BookGenerationActivity]` (default export) — `BookGenerationActivity({ book, pages, spine, generation, progress, onOpenPage, onPause, onResume, pausing = false, resuming = false, className = "", }: BookGenerationActivityProps)`.
- web/app/(workspace)/learning/books/components/BookHealthBanner.tsx: `[web/app/(workspace)/learning/books/components/BookHealthBanner.tsx:BookHealthBannerProps]`; `[web/app/(workspace)/learning/books/components/BookHealthBanner.tsx:BookHealthBanner]` (default export) — `BookHealthBanner({ bookId, refreshKey, expectedRevision, onRevisionChange, onRecompile, explorationFailed = false, }: BookHealthBannerProps)`.
- web/app/(workspace)/learning/books/components/BookLibrary.tsx: `[web/app/(workspace)/learning/books/components/BookLibrary.tsx:BookLibraryProps]`; `[web/app/(workspace)/learning/books/components/BookLibrary.tsx:BookLibrary]` (default export) — `BookLibrary({ books: allBooks, loading, error, onRetry, canCreate, onNewBook, onSelectBook, onDeleteBook, }: BookLibraryProps)`.
- web/app/(workspace)/learning/books/components/BookPausedBanner.tsx: `[web/app/(workspace)/learning/books/components/BookPausedBanner.tsx:BookPausedBannerProps]`; `[web/app/(workspace)/learning/books/components/BookPausedBanner.tsx:BookPausedBanner]` (default export) — `BookPausedBanner({ book, onResume, resuming = false, }: BookPausedBannerProps)`.
- web/app/(workspace)/learning/books/components/BookSidebar.tsx: `[web/app/(workspace)/learning/books/components/BookSidebar.tsx:BookSidebarProps]`; `[web/app/(workspace)/learning/books/components/BookSidebar.tsx:BookSidebar]` (default export) — `BookSidebar({ book, onBackToLibrary, pages = [], selectedPageId = null, onSelectPage, onRebuild, rebuilding = false, visitedPageIds, bookmarkedPageIds, }: BookSidebarProps)`.
- web/app/(workspace)/learning/books/components/LearningCapturePanel.tsx: `[web/app/(workspace)/learning/books/components/LearningCapturePanel.tsx:LearningCapturePanel]` (default export) — `LearningCapturePanel({ captures, loading, onApprove, onReject, }: LearningCapturePanelProps)`.
- web/app/(workspace)/learning/books/components/PageOutlineNav.tsx: `[web/app/(workspace)/learning/books/components/PageOutlineNav.tsx:PageOutlineNavProps]`; `[web/app/(workspace)/learning/books/components/PageOutlineNav.tsx:PageOutlineNav]` (default export) — `PageOutlineNav({ blocks, scrollContainer, language: _language, collapsed, onCollapsedChange, }: PageOutlineNavProps)`.
- web/app/(workspace)/learning/books/components/PageReader.tsx: `[web/app/(workspace)/learning/books/components/PageReader.tsx:PageReaderProps]`; `[web/app/(workspace)/learning/books/components/PageReader.tsx:PageReader]` (default export) — `PageReader({ page, onRegenerateBlock, onDeleteBlock, onMoveBlock, onChangeBlockType, onInsertBlock, onDeepDive, onOpenPage, onQuizAttempt, onRequestSupplement, supplementingBlockId, onUpdateBody, attempts, onRecompile, pendingDeepDiveTopic, loading = false, bookId, bookLanguage, previousPage, nextPage, onNavigate, bookmarked = false, onToggleBookmark, onCaptureSelection, }: PageReaderProps)`.
- web/app/(workspace)/learning/books/components/SpineEditor.tsx: `[web/app/(workspace)/learning/books/components/SpineEditor.tsx:SpineEditorProps]`; `[web/app/(workspace)/learning/books/components/SpineEditor.tsx:SpineEditor]` (default export) — `SpineEditor({ spine, onConfirm, loading = false, depth = "standard", initialBlockTypes, }: SpineEditorProps)`.
- web/app/(workspace)/learning/books/components/blocks/AnimationBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/AnimationBlock.tsx:AnimationBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/AnimationBlock.tsx:AnimationBlock]` (default export) — `AnimationBlock({ block }: AnimationBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/BlockBodyEditor.tsx: `[web/app/(workspace)/learning/books/components/blocks/BlockBodyEditor.tsx:BlockBodyEditorProps]`; `[web/app/(workspace)/learning/books/components/blocks/BlockBodyEditor.tsx:BlockBodyEditor]` (default export) — `BlockBodyEditor({ initialValue, onSave, onCancel, }: BlockBodyEditorProps)`.
- web/app/(workspace)/learning/books/components/blocks/BlockRenderer.tsx: `[web/app/(workspace)/learning/books/components/blocks/BlockRenderer.tsx:BlockRendererProps]`; `[web/app/(workspace)/learning/books/components/blocks/BlockRenderer.tsx:BlockRenderer]` (default export) — `BlockRenderer({ block, onRegenerate, onDelete, onMove, onChangeType, onDeepDive, onOpenPage, onQuizAttempt, onRequestSupplement, supplementing = false, attempts, onUpdateBody, pendingDeepDiveTopic, bookId, currentPageId, bookLanguage, }: BlockRendererProps)`.
- web/app/(workspace)/learning/books/components/blocks/CalloutBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/CalloutBlock.tsx:CalloutBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/CalloutBlock.tsx:CalloutBlock]` (default export) — `CalloutBlock({ block }: CalloutBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/CodeBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/CodeBlock.tsx:CodeBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/CodeBlock.tsx:CodeBlock]` (default export) — `CodeBlock({ block }: CodeBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/ConceptGraphBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/ConceptGraphBlock.tsx:ConceptGraphBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/ConceptGraphBlock.tsx:ConceptGraphBlock]` (default export) — `ConceptGraphBlock({ block, bookId, currentPageId: _currentPageId, language: _language, }: ConceptGraphBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/DeepDiveBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/DeepDiveBlock.tsx:DeepDiveBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/DeepDiveBlock.tsx:DeepDiveBlock]` (default export) — `DeepDiveBlock({ block, onDeepDive, onOpenPage, pendingTopic, }: DeepDiveBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/FigureBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/FigureBlock.tsx:FigureBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/FigureBlock.tsx:FigureBlock]` (default export) — `FigureBlock({ block }: FigureBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/FlashCardsBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/FlashCardsBlock.tsx:FlashCardsBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/FlashCardsBlock.tsx:FlashCardsBlock]` (default export) — `FlashCardsBlock({ block }: FlashCardsBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/InteractiveBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/InteractiveBlock.tsx:InteractiveBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/InteractiveBlock.tsx:InteractiveBlock]` (default export) — `InteractiveBlock({ block }: InteractiveBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/PlaceholderBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/PlaceholderBlock.tsx:PlaceholderBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/PlaceholderBlock.tsx:PlaceholderBlock]` (default export) — `PlaceholderBlock({ block }: PlaceholderBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/QuizBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/QuizBlock.tsx:QuizAttemptArgs]`; `[web/app/(workspace)/learning/books/components/blocks/QuizBlock.tsx:QuizBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/QuizBlock.tsx:QuizBlock]` (default export) — `QuizBlock({ block, onAttempt, attempts, onRequestSupplement, supplementing = false, }: QuizBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/SectionBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/SectionBlock.tsx:SectionBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/SectionBlock.tsx:SectionBlock]` (default export) — `SectionBlock({ block }: SectionBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/TextBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/TextBlock.tsx:TextBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/TextBlock.tsx:TextBlock]` (default export) — `TextBlock({ block }: TextBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/TimelineBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/TimelineBlock.tsx:TimelineBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/TimelineBlock.tsx:TimelineBlock]` (default export) — `TimelineBlock({ block }: TimelineBlockProps)`.
- web/app/(workspace)/learning/books/components/blocks/UserNoteBlock.tsx: `[web/app/(workspace)/learning/books/components/blocks/UserNoteBlock.tsx:UserNoteBlockProps]`; `[web/app/(workspace)/learning/books/components/blocks/UserNoteBlock.tsx:UserNoteBlock]` (default export) — `UserNoteBlock({ block, onSave, autoEdit = false, }: UserNoteBlockProps)`.
- `web/app/(workspace)/learning/books/page.tsx` forwards `export { default } from "./BooksRoute";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/app/(workspace)/learning/books/BooksRoute.tsx:BookPage]`.
- web/app/(workspace)/learning/layout.tsx: `[web/app/(workspace)/learning/layout.tsx:LearningLayout]` (default export) — `LearningLayout({ children }: Readonly<{ children: React.ReactNode }>)`.
- web/app/(workspace)/learning/mastery/[pathId]/page.tsx: `[web/app/(workspace)/learning/mastery/[pathId]/page.tsx:MasteryTopicPage]` (default export) — `MasteryTopicPage()`.
- web/app/(workspace)/learning/mastery/[pathId]/sessions/[sessionId]/page.tsx: `[web/app/(workspace)/learning/mastery/[pathId]/sessions/[sessionId]/page.tsx:MasteryStudySessionPage]` (default export) — `MasteryStudySessionPage()`.
- web/app/(workspace)/learning/mastery/[pathId]/sessions/layout.tsx: `[web/app/(workspace)/learning/mastery/[pathId]/sessions/layout.tsx:MasteryStudyLayout]` (default export) — `MasteryStudyLayout({ children }: Readonly<{ children: React.ReactNode }>)`.
- web/app/(workspace)/learning/mastery/[pathId]/sessions/page.tsx: `[web/app/(workspace)/learning/mastery/[pathId]/sessions/page.tsx:MasteryStudyPage]` (default export) — `MasteryStudyPage()`.
- web/app/(workspace)/learning/mastery/layout.tsx: `[web/app/(workspace)/learning/mastery/layout.tsx:MasteryLayout]` (default export) — `MasteryLayout({ children }: Readonly<{ children: React.ReactNode }>)`.
- web/app/(workspace)/learning/mastery/page.tsx: `[web/app/(workspace)/learning/mastery/page.tsx:MasteryPathPage]` (default export) — `MasteryPathPage()`.
- web/app/(workspace)/learning/page.tsx: `[web/app/(workspace)/learning/page.tsx:LearningPage]` (default export) — `LearningPage()`.
- web/app/(workspace)/learning/practice/page.tsx: `[web/app/(workspace)/learning/practice/page.tsx:Page]` (default export) — `Page()`.
- web/app/(workspace)/learning/reading/[workspaceId]/page.tsx: `[web/app/(workspace)/learning/reading/[workspaceId]/page.tsx:NewImmersiveReadingSessionRoute]` (default export) — `NewImmersiveReadingSessionRoute()`.
- web/app/(workspace)/learning/reading/[workspaceId]/sessions/[sessionId]/page.tsx: `[web/app/(workspace)/learning/reading/[workspaceId]/sessions/[sessionId]/page.tsx:ImmersiveReadingWorkspaceSessionRoute]` (default export) — `ImmersiveReadingWorkspaceSessionRoute()`.
- web/app/(workspace)/learning/reading/[workspaceId]/sessions/page.tsx: `[web/app/(workspace)/learning/reading/[workspaceId]/sessions/page.tsx:ImmersiveReadingWorkspaceRoute]` (default export) — `ImmersiveReadingWorkspaceRoute()`.
- web/app/(workspace)/learning/reading/folders/[folderId]/page.tsx: `[web/app/(workspace)/learning/reading/folders/[folderId]/page.tsx:ImmersiveReadingFolderRoute]` (default export) — `ImmersiveReadingFolderRoute({ params, }: { params: Promise<{ folderId: string }>; })`.
- web/app/(workspace)/learning/reading/layout.tsx: `[web/app/(workspace)/learning/reading/layout.tsx:ReadingLayout]` (default export) — `ReadingLayout({ children, }: Readonly<{ children: React.ReactNode }>)`.
- web/app/(workspace)/learning/reading/materials/page.tsx: `[web/app/(workspace)/learning/reading/materials/page.tsx:ReadingMaterialsRoute]` (default export) — `ReadingMaterialsRoute()`.
- web/app/(workspace)/learning/reading/page.tsx: `[web/app/(workspace)/learning/reading/page.tsx:ImmersiveReadingLibraryRoute]` (default export) — `ImmersiveReadingLibraryRoute()`.
- web/app/(workspace)/learning/watching/[sessionId]/page.tsx: `[web/app/(workspace)/learning/watching/[sessionId]/page.tsx:WatchingPage]` (default export) — `WatchingPage({ params }: { params: Promise<{ sessionId: string }> })`.
- web/app/(workspace)/learning/watching/page.tsx: `[web/app/(workspace)/learning/watching/page.tsx:WatchingPage]` (default export) — `WatchingPage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> })`.
- web/app/(workspace)/page.tsx: `[web/app/(workspace)/page.tsx:WorkspaceRootPage]` (default export) — `WorkspaceRootPage()`.
- web/app/(workspace)/partners/[partnerId]/page.tsx: `[web/app/(workspace)/partners/[partnerId]/page.tsx:PartnerDetailPage]` (default export) — `PartnerDetailPage()`.
- web/app/(workspace)/partners/groups/[groupId]/page.tsx: `[web/app/(workspace)/partners/groups/[groupId]/page.tsx:PartnerGroupPage]` (default export) — `PartnerGroupPage()`.
- web/app/(workspace)/partners/groups/new/page.tsx: `[web/app/(workspace)/partners/groups/new/page.tsx:NewPartnerGroupPage]` (default export) — `NewPartnerGroupPage()`.
- web/app/(workspace)/partners/new/page.tsx: `[web/app/(workspace)/partners/new/page.tsx:NewPartnerPage]` (default export) — `NewPartnerPage()`.
- web/app/(workspace)/partners/page.tsx: `[web/app/(workspace)/partners/page.tsx:PartnersPage]` (default export) — `PartnersPage()`.
- web/app/(workspace)/whisper/page.tsx: `[web/app/(workspace)/whisper/page.tsx:WhisperPage]` (default export) — `WhisperPage()`.
- web/app/api/knowledge-bases/[kbName]/upload/route.ts: `[web/app/api/knowledge-bases/[kbName]/upload/route.ts:runtime]`; `[web/app/api/knowledge-bases/[kbName]/upload/route.ts:dynamic]`; `[web/app/api/knowledge-bases/[kbName]/upload/route.ts:POST]` — `POST(request: Request): Promise<Response>`.
- web/app/api/knowledge-bases/route.ts: `[web/app/api/knowledge-bases/route.ts:runtime]`; `[web/app/api/knowledge-bases/route.ts:dynamic]`; `[web/app/api/knowledge-bases/route.ts:GET]` — `GET(request: Request): Promise<Response>`; `[web/app/api/knowledge-bases/route.ts:POST]` — `POST(request: Request): Promise<Response>`.
- web/app/handoff/page.tsx: `[web/app/handoff/page.tsx:HandoffPage]` (default export) — `HandoffPage()`.
- web/app/layout.tsx: `[web/app/layout.tsx:metadata]`; `[web/app/layout.tsx:RootLayout]` (default export) — `RootLayout({ children, }: Readonly<{ children: React.ReactNode; }>)`.

## Depends on / used by

External imports: `lucide-react`, `next`, `next/font/google`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/ThemeScript.tsx`, `web/components/UserAvatar.tsx`, `web/components/access/CapabilityAccessContext.tsx`, `web/components/access/CapabilityGate.tsx`, `web/components/activity/index.ts`, `web/components/agents/AgentsHub.tsx`, `web/components/cli-apps/CliAppsSection.tsx`, `web/components/common/AssistantResponse.tsx`, `web/components/common/MarkdownRenderer.tsx`, `web/components/common/MotionProvider.tsx`, `web/components/common/ToastViewport.tsx`, `web/components/courses/CourseConventions.tsx`, `web/components/courses/CourseDialog.tsx`, `web/components/courses/CourseNextStep.tsx`, `web/components/courses/CourseProgress.tsx`, `web/components/courses/CourseResources.tsx`, `web/components/courses/CourseScope.tsx`, `web/components/courses/CourseSyllabus.tsx`, `web/components/courses/CoursesShelf.tsx`, `web/components/courses/OrganizedSessionList.tsx`, `web/components/knowledge/KnowledgePage.tsx`, `web/components/layout/AppShell.tsx`, `web/components/layout/FeaturePage.tsx`, `web/components/learning/LearningCard.tsx`, `web/components/learning/LearningDashboard.tsx`, `web/components/learning/LearningShell.tsx`, `web/components/learning/LibraryWorkspace.tsx`, `web/components/learning/practice/PracticePage.tsx`, `web/components/memory/MemoryGraph.tsx`, `web/components/memory/MemoryHub.tsx`, `web/components/memory/MemoryL1Workbench.tsx`, `web/components/memory/MemoryWorkbench.tsx`, `web/components/notebook/NotebookConsole.tsx`, `web/components/notebook/SaveToNotebookModal.tsx`, `web/components/partners/AssetPicker.tsx`, `web/components/partners/ChannelIcon.tsx`, `web/components/partners/FaceEditor.tsx`, `web/components/partners/PartnerArchives.tsx`, `web/components/partners/PartnerAvatar.tsx`, `web/components/partners/PartnerChannels.tsx`, `web/components/partners/PartnerChat.tsx`, `web/components/partners/PartnerConfigure.tsx`, `web/components/partners/PartnerLinkModal.tsx`, `web/components/partners/PartnerModelPicker.tsx`, `web/components/partners/PartnerModelSelect.tsx`, `web/components/partners/PartnerWorkspacePicker.tsx`, `web/components/partners/SoulPicker.tsx`, `web/components/partners/ToolPicker.tsx`, `web/components/partners/group/DiscussionModePicker.tsx`, `web/components/partners/group/GroupSessionPicker.tsx`, `web/components/partners/group/PartnerGroupChat.tsx`, `web/components/reading/library/MaterialLibrary.tsx`, `web/components/reading/library/ReadingFolder.tsx`, `web/components/reading/library/ReadingLibrary.tsx`, `web/components/reading/workspace/LegacyWatchingSession.tsx`, `web/components/reading/workspace/ReadingWorkspace.tsx`, `web/components/settings/SettingsMain.tsx`, `web/components/settings/SettingsPageContent.tsx`, `web/components/settings/SettingsReturnTracker.tsx`, `web/components/settings/SettingsTourOverlay.tsx`, `web/components/sidebar/SessionAvatar.tsx`, `web/components/sidebar/UtilitySidebar.tsx`, `web/components/sidebar/WorkspaceSidebar.tsx`, `web/components/space/ChatHistorySection.tsx`, `web/components/space/LearningJournalPanel.tsx`, `web/components/space/McpStoreSection.tsx`, `web/components/space/PersonasSection.tsx`, `web/components/space/SkillsSection.tsx`, `web/components/space/SpaceDashboard.tsx`, `web/components/space/SpaceMain.tsx`, `web/components/space/SpaceSectionHeader.tsx`, `web/components/space/learning/ConfirmDialog.tsx`, `web/components/space/learning/CreateTopicWizard.tsx`, `web/components/space/learning/EditTopicRouteDialog.tsx`, `web/components/space/learning/LearnerProfileCard.tsx`, `web/components/space/learning/LearningBoard.tsx`, `web/components/space/learning/MasteryStudy.tsx`, `web/components/space/learning/ModuleOutline.tsx`, `web/components/space/learning/PathTitle.tsx`, `web/components/space/learning/ReviewTrail.tsx`, `web/components/space/learning/SessionCamp.tsx`, `web/components/space/learning/TopicAtlas.tsx`, `web/components/space/learning/TopicWizardSteps.tsx`, `web/components/space/learning/format.ts`, `web/components/space/learning/next-step-copy.ts`, `web/components/tasks/TaskBoardRuntime.tsx`, `web/components/tasks/TaskColorPicker.tsx`, `web/components/ui/ConfirmDialog.tsx`, `web/components/visualize/VisualizationViewer.tsx`, `web/components/whisper/WhisperComposer.tsx`, `web/components/whisper/WhisperMessageList.tsx`, `web/components/whisper/WhisperRoomChip.tsx`, `web/components/workspaces/WorkspaceNavigation.tsx`, `web/components/workspaces/WorkspaceRuntimeBoundary.tsx`, `web/context/AppShellContext.tsx`, `web/context/GeogebraTabContext.tsx`, `web/context/QuizFollowupContext.tsx`, `web/context/ReadingContext.tsx`, `web/features/capabilities/useCapabilityCatalog.ts`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/features/chat/index.ts`, `web/features/chat/model/protocol.ts`, `web/features/chat/transport/UnifiedTurnClient.ts`, `web/features/co-writer/components/CoWriterWorkspace.tsx`, `web/features/multi-user/components/BookPermissionEditor.tsx`, `web/features/multi-user/components/GrantEditor.tsx`, `web/features/multi-user/components/GuardianRelationshipsEditor.tsx`, `web/features/multi-user/components/LearnerProfileEditor.tsx`, `web/features/settings/navigation/SettingsAccessProvider.tsx`, `web/features/settings/navigation/settings-pages.ts`, `web/features/settings/navigation/settings-scroll.ts`, `web/features/settings/store/index.ts`, `web/hooks/useAuthStatus.ts`, `web/hooks/useChatWorkspaces.ts`, `web/hooks/useMasteryPathActivity.ts`, `web/hooks/useTopicSourceLibrary.ts`, `web/i18n/I18nClientBridge.tsx`, `web/lib/account-role.ts`, `web/lib/admin-api.ts`, `web/lib/admin-users.ts`, `web/lib/api.ts`, `web/lib/attachment-limits.ts`, `web/lib/auth.ts`, `web/lib/avatar.ts`, `web/lib/book-activity.ts`, `web/lib/book-api.ts`, `web/lib/book-errors.ts`, `web/lib/book-progress.ts`, `web/lib/book-reader-navigation.ts`, `web/lib/book-types.ts`, `web/lib/chat-export.ts`, `web/lib/clipboard.ts`, `web/lib/co-writer-api.ts`, `web/lib/co-writer-events.ts`, `web/lib/composer-keyboard.ts`, `web/lib/concept-graph.ts`, `web/lib/courses-api.ts`, `web/lib/datetime.ts`, `web/lib/doc-attachments.ts`, `web/lib/file-attachments.ts`, `web/lib/learning-api.ts`, `web/lib/learning-library.ts`, `web/lib/learning-records-api.ts`, `web/lib/learning-routes.ts`, `web/lib/llm-options.ts`, `web/lib/mastery-mode.ts`, `web/lib/notifications.ts`, `web/lib/partner-group-export.ts`, `web/lib/partner-groups-api.ts`, `web/lib/partner-session.ts`, `web/lib/partners-api.ts`, `web/lib/pending-prompt.ts`, `web/lib/profile-api.ts`, `web/lib/quiz-question-type.ts`, `web/lib/random-uuid.ts`, `web/lib/reading-workspace-api.ts`, `web/lib/relative-time.ts`, `web/lib/send-retry.ts`, `web/lib/session-api.ts`, `web/lib/session-handoff-api.ts`, `web/lib/stream.ts`, `web/lib/streaming-upload-proxy.ts`, `web/lib/task-board-api.ts`, `web/lib/task-board-store.ts`, `web/lib/use-book-stream.ts`, `web/lib/use-ime-composing.ts`, `web/lib/visualize-types.ts`, `web/lib/whisper-transcript.ts`, `web/lib/workspace-scope.ts`, `web/shared/auth/return-url.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/features/co-writer/components/CoWriterWorkspace.tsx`.

## Invariants

- `/login` and `/register` keep an alert region within each form. A failed submission updates the alert with the same error shown inline.

- `[web/app/layout.tsx:RootLayout]` installs app-shell state, workspace navigation, motion/i18n bridges and toast viewport around children.
- `[web/proxy.ts:proxy]` handles Codex callback rewrite, retired-page 404 and backend forwarding before page auth. Backend requests rely on backend authentication.
- `[web/proxy.ts:config]` excludes knowledge-base create/upload paths from Proxy so dedicated Node route handlers can stream bodies.
- `[web/app/(utility)/profile/page.tsx:cropToSquareBlob]` has an explicit failure branch: `throw new Error("Could not decode image");`.
- `[web/app/(utility)/profile/page.tsx:cropToSquareBlob]` has an explicit failure branch: `throw new Error("Could not decode image");`.
- `[web/app/(utility)/profile/page.tsx:cropToSquareBlob]` has an explicit failure branch: `throw new Error("Could not encode image");`.
- `[web/app/(utility)/profile/page.tsx:ProfilePage]` has an explicit failure branch: `throw new Error(t("Image is too large"));`.
- `[web/app/(workspace)/learning/books/BooksRoute.tsx:BookPageInner]` has an explicit failure branch: `throw err`.
- `[web/app/(workspace)/learning/books/BooksRoute.tsx:BookPageInner]` has an explicit failure branch: `throw err`.

## Side Effects

- `[web/proxy.ts:proxy]` rewrites `/api` and `/ws` requests to the backend, sanitizes forwarding headers, and redirects invalid/missing cookies to login when auth is enabled.
- `[web/app/api/knowledge-bases/route.ts:POST]` forwards the request body to the backend upload proxy.
- `web/app/(admin)/admin/users/page.tsx`: explicit calls to `router.replace`.
- `web/app/(auth)/login/page.tsx`: explicit calls to `router.replace`.
- `web/app/(auth)/register/page.tsx`: explicit calls to `router.replace`.
- `web/app/(settings)/settings/page.tsx`: explicit calls to `router.replace`, `window.addEventListener`, `window.removeEventListener`.
- `web/app/(utility)/courses/[courseId]/page.tsx`: explicit calls to `window.confirm`, `router.push`.
- `web/app/(utility)/memory/l2/[surface]/page.tsx`: explicit calls to `notFound`.
- `web/app/(utility)/memory/l3/[slot]/page.tsx`: explicit calls to `notFound`.
- `web/app/(utility)/memory/resolve/page.tsx`: explicit calls to `apiFetch`, `router.replace`.
- `web/app/(utility)/profile/page.tsx`: explicit calls to `URL.createObjectURL`, `URL.revokeObjectURL`, `source.close`, `router.replace`.
- `web/app/(utility)/session-handoff/page.tsx`: explicit calls to `router.replace`.
- `web/app/(workspace)/co-writer/page.tsx`: explicit calls to `router.push`.
- `web/app/(workspace)/learning/books/BooksRoute.tsx`: explicit calls to `setTimeout`, `router.push`, `router.replace`.
- `web/app/(workspace)/learning/books/components/BookChatPanel.tsx`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`, `client.send`, `setTimeout`.
- `web/app/(workspace)/learning/books/components/BookGenerationActivity.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/app/(workspace)/learning/books/components/BookSidebar.tsx`: explicit calls to `setTimeout`.
- `web/app/(workspace)/learning/books/components/PageReader.tsx`: explicit calls to `browserStorage.writeRaw`, `browserStorage.readRaw`, `browserStorage.removeRaw`, `scrollContainer.addEventListener`, `scrollContainer.removeEventListener`, `window.addEventListener`, `window.removeEventListener`.
- `web/app/(workspace)/learning/books/components/SpineEditor.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/app/(workspace)/learning/books/components/blocks/BlockRenderer.tsx`: explicit calls to `setTimeout`.
- `web/app/(workspace)/learning/mastery/[pathId]/page.tsx`: explicit calls to `router.replace`, `router.push`.
- `web/app/(workspace)/learning/mastery/page.tsx`: explicit calls to `router.push`.
- `web/app/(workspace)/learning/watching/page.tsx`: explicit calls to `redirect`.
- `web/app/(workspace)/page.tsx`: explicit calls to `redirect`.
- `web/app/(workspace)/partners/[partnerId]/page.tsx`: explicit calls to `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`, `setTimeout`, `window.confirm`, `router.push`.
- `web/app/(workspace)/partners/groups/[groupId]/page.tsx`: explicit calls to `router.push`.
- `web/app/(workspace)/partners/groups/new/page.tsx`: explicit calls to `router.push`.
- `web/app/(workspace)/partners/new/page.tsx`: explicit calls to `router.push`.
- `web/app/(workspace)/whisper/page.tsx`: explicit calls to `client.send`, `setTimeout`.
- `web/app/api/knowledge-bases/[kbName]/upload/route.ts`: explicit calls to `forwardBackendUpload`.
- `web/app/api/knowledge-bases/route.ts`: explicit calls to `forwardBackendUpload`.
- `web/app/handoff/page.tsx`: explicit calls to `router.replace`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

Add `web/app/(workspace)/responsibilities/page.tsx` → ResponsibilitiesPage. `/responsibilities?dt_workspace=<workspace>&responsibility=<optional UUID>` retains authorized workspace and selected parent through list/detail navigation. Feature availability is resolved before lifecycle data/feed; direct unavailable routes display honest state and no command/data leakage. It uses the existing workspace shell; [feature contract](features-responsibilities.md).


## Companion hosts and workspace panel — 2026-11-13 (C5)

The preceding snapshot is unchanged. This dated addition describes the companion continuation's route ownership; controlled browser qualification belongs to C6.

`web/app/(workspace)/layout.tsx` passes `CompanionConversation` as the only child of `CompanionHost mode="workspace"` in the AppShell floating slot, inside the existing `ChatRuntimeProvider`, `WorkspaceRuntimeBoundary` and `ReadingProvider`. The utility and settings layouts keep the same host in handoff mode with no adapter or runtime. Root, authentication, admin and public handoff trees mount no host. There is one launcher and one dialog per eligible shell.

| Surface | Behavior |
| --- | --- |
| `/chat` and `/chat/<id>` | The panel shows the editor only for the session the chat page itself published as route-ready, with matching pathname, raw workspace and selected key. Before that it offers an "Open conversation" link and no private text. |
| Other workspace pages | The already selected ordinary conversation may be used under its displayed title. The current page's content is never attached, and Send does not navigate. |
| Reading, mastery, a non-chat capability, a failed or unknown submission | The panel names the destination and links to the native conversation. It takes over no native control and does not start a second turn. |
| Utility and Settings | Handoff dialog only. "Open conversation" navigates to `scopedUrl("/chat?companion=open", rawWorkspace)`. |

The `companion=open` hint carries no session, draft, model or voice data. The workspace child consumes it once, only on `/chat` and only after the page's own route-ready publication, by replacing the URL without that parameter and asking the host to verify access and open. A foreign modal or failed verification spends the hint without opening.

The editor is in memory only, one per principal, raw and normalized workspace and selected conversation. Minimize keeps a typed draft in the same host and scope, and unmounts the recorder, speaker and availability subviews. Send dispatches only what is displayed: the draft revision and model shown at the click must be unchanged after access verification, or nothing is sent. At dispatch the sent revision leaves the editor; a refusal before the write gives the text back ahead of anything typed meanwhile. A Send that was dispatched continues through minimize; it stops on a changed account, workspace or conversation, or a retired host. A changed account, workspace, pathname or selected conversation drops the draft, model choice, errors and tracked reply. Nothing is written to browser storage.

Own-BIND promotion is the single exception to retirement on a path change. When the panel is open on `/chat` and the adapter binds this editor's own submission (same original local key and submission ID) to a server session, the child stages one transient record in the host instance: owner tuple, destination `/chat/<id>`, original key, submission ID and the current draft. The first host mounted afterwards adopts it only at that exact destination with the same owner tuple, after the page publishes readiness, the adapter still shows the same bound submission, and a fresh access verification succeeds. Explicit close, a foreign modal, an account boundary, window refocus or tab return, a changed owner tuple (principal, raw or normalized workspace, learning restriction) and a move to any path other than the destination retire the record, including a path where access is denied and no host mounts. A later host cannot adopt it and a late BIND cannot recreate it. Not separately detected: a capability or settings-visibility flip that ends in a fresh positive proof for the same owner at the destination; the fresh verification and the adapter's bound-submission check still apply.

"View tracked responsibilities" appears only inside the open workspace panel for a native account without a learning policy while the existing availability owner reports the same principal and workspace as qualified. It opens no stream, sends no command and shows no count.

## Companion loads after hydration — 2026-11-14 (final fixes, amendment A12)

The preceding snapshot is unchanged. The three layouts that mount a companion host (`(workspace)/layout.tsx`, `(utility)/layout.tsx`, `(settings)/settings/layout.tsx`) now import `CompanionHost` and `CompanionConversation` from `web/features/companion/lazy.tsx`, a client-only `next/dynamic` module with server rendering off. The element tree, the modes and the single-host rule are as described above; only the loading changes.

Reason and effect: the companion draws nothing until its client-side access proof succeeds, so none of its code is needed for the first paint. Imported statically it added about 115 KB of script to every workspace page and failed the route budgets. Loaded this way it is absent from each page's initial scripts and is fetched once after hydration; later navigations reuse the loaded module. Route budgets in `web/scripts/route_budgets.mjs` are unchanged.

Measured on a Linux production build with offline fonts (not the Windows qualification): `/chat` 1000 KB (budget 1020), `/co-writer` 317 KB (320), `/co-writer/[docId]` 420 KB (515), mastery session 970 KB (980). The reading session route measures 1199 KB against 1160 KB; it measured 1172 KB at the commit before the companion and is not brought under budget by this change.

## Companion load failure — 2026-11-14 (whole-review fix)

`web/features/companion/lazy.tsx` resolves a failed import of the host or the conversation to a component that renders nothing (`orAbsent`). A chunk that cannot be fetched after hydration therefore leaves the page without a companion and never reaches the page's error boundary. A click on the launcher during the short interval before the conversation module has arrived shows the panel when it arrives.

## Conversation panel load failure offers the conversation — 2026-11-15

If the conversation module cannot be fetched, `lazy.tsx` falls back to `ConversationUnavailable` from the already loaded host module instead of to nothing. When the launcher is pressed it shows the host's small dialog with the handoff description and an "Open conversation" button that navigates to `scopedUrl("/chat", activeWorkspaceId())`, carrying no draft, session or page content. If the host module itself cannot be fetched, the page still simply has no companion.

Addition (same day): on `/chat` or `/chat/<id>` the fallback's "Open conversation" stays on the current conversation path (scoped); elsewhere it goes to `/chat`.
