# Web components-knowledge

## Overview

Knowledge-base creation/connections, file management, indexing progress/version/error surfaces, engine model selection and external source configuration.

## Key files

This contract owns 33 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/knowledge/ConnectKiwixModal.tsx` | `ConnectKiwixModal` |
| `web/components/knowledge/CreateKbModal.tsx` | `CreateKbModal` |
| `web/components/knowledge/EmbeddingModelSelector.tsx` | `EmbeddingModelSelector` |
| `web/components/knowledge/FileDropZone.tsx` | `FileDropZone` |
| `web/components/knowledge/ImaConnectionFields.tsx` | `ImaConnectionFields` |
| `web/components/knowledge/IndexingModelSelector.tsx` | `selectionFromLLMOption`, `selectionFromLightRagDefault`, `IndexingModelSelector` |
| `web/components/knowledge/KbDocumentList.tsx` | `KbDocumentList` |
| `web/components/knowledge/KbDocumentsSection.tsx` | `KbDocumentsSection` |
| `web/components/knowledge/KbFilePreview.tsx` | `KbFilePreview` |
| `web/components/knowledge/KbFilesTab.tsx` | `KbFilesTab` |
| `web/components/knowledge/KbGitHubSourcesSection.tsx` | `KbGitHubSourcesSection` |
| `web/components/knowledge/KbIndexFailureBanner.tsx` | `KbIndexFailureBanner` |
| `web/components/knowledge/KbIndexVersionsSection.tsx` | `KbIndexVersionsSection` |
| `web/components/knowledge/KbIndexingRun.tsx` | `KbIndexingRun` |
| `web/components/knowledge/KbKiwixArticlesSection.tsx` | `KbKiwixArticlesSection` |
| `web/components/knowledge/KbLinkedFoldersSection.tsx` | `KbLinkedFoldersSection` |
| `web/components/knowledge/KbMarginNoteDevicesSection.tsx` | `KbMarginNoteDevicesSection` |
| `web/components/knowledge/KbSettingsSection.tsx` | `KbSettingsSection` |
| `web/components/knowledge/KbStatusBadge.tsx` | `KbStatusBadge` |
| `web/components/knowledge/KbTaskLogs.tsx` | `KbTaskLogs` |
| `web/components/knowledge/KbUpdateHistory.tsx` | `KbUpdateHistory` |
| `web/components/knowledge/KbVisualCoverage.tsx` | `KbVisualCoverage` |
| `web/components/knowledge/KbWebSourcesSection.tsx` | `KbWebSourcesSection` |
| `web/components/knowledge/KnowledgeBaseDetail.tsx` | `KnowledgeBaseDetail` |
| `web/components/knowledge/KnowledgeEngineIcon.tsx` | `knowledgeSourceIconId`, `KnowledgeEngineIcon` |
| `web/components/knowledge/KnowledgeHome.tsx` | `KnowledgeHomeSection`, `KnowledgeHome` |
| `web/components/knowledge/KnowledgePage.tsx` | `KnowledgePage` |
| `web/components/knowledge/LightRagEmbeddingWarning.tsx` | `LightRagEmbeddingWarning` |
| `web/components/knowledge/LightRagIndexingProvenance.tsx` | `LightRagIndexingProvenance` |
| `web/components/knowledge/LightRagIndexingSelector.tsx` | `indexingSelectionFromDefaults`, `isCompleteIndexingSelection` |
| `web/components/knowledge/LightRagRoleModelsEditor.tsx` | `inheritedRole`, `newRoleModels`, `roleModelsValidationError`, `resolvedRole`, `LightRagRoleModelsEditor` |
| `web/components/knowledge/LinkFolderModal.tsx` | `LinkFolderModal` |
| `web/components/knowledge/PageIndexSettingsModal.tsx` | `PageIndexConfigForm`, `PageIndexSettingsModal` |

## Interface

- web/components/knowledge/ConnectKiwixModal.tsx: `[web/components/knowledge/ConnectKiwixModal.tsx:ConnectKiwixModal]` (default export) — `ConnectKiwixModal({ onClose, onConnect }: Props)`.
- web/components/knowledge/CreateKbModal.tsx: `[web/components/knowledge/CreateKbModal.tsx:CreateKbModal]` (default export) — `CreateKbModal({ isOpen, onClose, providers, uploadPolicy, onCreate, onConnectLinkedFolder, onConnectObsidian, onConnectLightRagServer, onConnectWeKnora, onConnectMarginNote4, onConnectIma, onConfigureProvider, initialMode = "new", initialSource, }: CreateKbModalProps)`.
- web/components/knowledge/EmbeddingModelSelector.tsx: `[web/components/knowledge/EmbeddingModelSelector.tsx:EmbeddingModelSelector]` (default export) — `EmbeddingModelSelector({ catalog, disabled = false, }: { catalog: ReturnType<typeof useEmbeddingModels>; disabled?: boolean; })`.
- web/components/knowledge/FileDropZone.tsx: `[web/components/knowledge/FileDropZone.tsx:FileDropZone]` (default export) — `FileDropZone({ files, onChange, uploadPolicy, disabled = false, compact = false, hidePolicyHint = false, }: FileDropZoneProps)`.
- web/components/knowledge/ImaConnectionFields.tsx: `[web/components/knowledge/ImaConnectionFields.tsx:ImaConnectionFields]` (default export) — `ImaConnectionFields({ connection, submitting, }: { connection: ImaConnectionController; submitting: boolean; })`.
- web/components/knowledge/IndexingModelSelector.tsx: `[web/components/knowledge/IndexingModelSelector.tsx:selectionFromLLMOption]` — `selectionFromLLMOption(option: LLMOption, reasoningEffort = ""): IndexingLLMSelection`; `[web/components/knowledge/IndexingModelSelector.tsx:selectionFromLightRagDefault]` — `selectionFromLightRagDefault(options: LLMOption[], config: Pick<LightRagConfig, "llm_profile_id" | "llm_model_id">, activeDefault?: { profile_id?: string | null; model_id?: string | null; } | null): IndexingLLMSelection | null`; `[web/components/knowledge/IndexingModelSelector.tsx:IndexingModelSelector]` (default export) — `IndexingModelSelector({ label = "Indexing model", labelClassName = "text-[11px] font-medium uppercase tracking-wide text-[var(--muted-foreground)]", description, showReasoningHint = true, defaultSelection, defaultLabel, lockModel = false, reasoningOnly = false, inheritBaseReasoning, options, selection, loading, error, defaultUnavailable = false, defaultLoadError = false, disabled = false, onChange, }: IndexingModelSelectorProps)`.
- web/components/knowledge/KbDocumentList.tsx: `[web/components/knowledge/KbDocumentList.tsx:KbDocumentList]` (default export) — `KbDocumentList({ kbName, refreshKey = 0, selectedFile, onSelect, collapsed, onToggleCollapsed, }: KbDocumentListProps)`.
- web/components/knowledge/KbDocumentsSection.tsx: `[web/components/knowledge/KbDocumentsSection.tsx:KbDocumentsSection]` (default export) — `KbDocumentsSection({ kb, uploadPolicy, task, history, onClearHistory, onRetry, onUpload, }: KbDocumentsSectionProps)`.
- web/components/knowledge/KbFilePreview.tsx: `[web/components/knowledge/KbFilePreview.tsx:KbFilePreview]` (default export) — `KbFilePreview({ source, metaSuffix, fileListCollapsed, onToggleFileList, }: KbFilePreviewProps)`.
- web/components/knowledge/KbFilesTab.tsx: `[web/components/knowledge/KbFilesTab.tsx:KbFilesTab]` (default export) — `KbFilesTab({ kb, task }: KbFilesTabProps)`.
- web/components/knowledge/KbGitHubSourcesSection.tsx: `[web/components/knowledge/KbGitHubSourcesSection.tsx:KbGitHubSourcesSection]` (default export) — `KbGitHubSourcesSection({ kbName, }: KbGitHubSourcesSectionProps)`.
- web/components/knowledge/KbIndexFailureBanner.tsx: `[web/components/knowledge/KbIndexFailureBanner.tsx:KbIndexFailureBanner]` (default export) — `KbIndexFailureBanner({ kb, action, }: KbIndexFailureBannerProps)`.
- web/components/knowledge/KbIndexVersionsSection.tsx: `[web/components/knowledge/KbIndexVersionsSection.tsx:KbIndexVersionsSection]` (default export) — `KbIndexVersionsSection({ kb, task, onReindex, }: KbIndexVersionsSectionProps)`.
- web/components/knowledge/KbIndexingRun.tsx: `[web/components/knowledge/KbIndexingRun.tsx:KbIndexingRun]` (default export) — `KbIndexingRun({ kbName, readOnly = false }: { kbName: string; readOnly?: boolean })`.
- web/components/knowledge/KbKiwixArticlesSection.tsx: `[web/components/knowledge/KbKiwixArticlesSection.tsx:KbKiwixArticlesSection]` (default export) — `KbKiwixArticlesSection({ kb }: { kb: KnowledgeBase })`.
- web/components/knowledge/KbLinkedFoldersSection.tsx: `[web/components/knowledge/KbLinkedFoldersSection.tsx:KbLinkedFoldersSection]` (default export) — `KbLinkedFoldersSection({ kb, task, onLinkFolder, onUnlinkFolder, onSyncFolder, }: KbLinkedFoldersSectionProps)`.
- web/components/knowledge/KbMarginNoteDevicesSection.tsx: `[web/components/knowledge/KbMarginNoteDevicesSection.tsx:KbMarginNoteDevicesSection]` (default export) — `KbMarginNoteDevicesSection({ kb, }: { kb: KnowledgeBase; })`.
- web/components/knowledge/KbSettingsSection.tsx: `[web/components/knowledge/KbSettingsSection.tsx:KbSettingsSection]` (default export) — `KbSettingsSection({ kb, onSetDefault, onDelete, onMove, }: KbSettingsSectionProps)`.
- web/components/knowledge/KbStatusBadge.tsx: `[web/components/knowledge/KbStatusBadge.tsx:KbStatusBadge]` (default export) — `KbStatusBadge({ kb, isReindexingLocally = false, }: KbStatusBadgeProps)`.
- web/components/knowledge/KbTaskLogs.tsx: `[web/components/knowledge/KbTaskLogs.tsx:KbTaskLogs]` (default export) — `KbTaskLogs({ kb, task, }: { kb: KnowledgeBase; task?: TaskState; })`.
- web/components/knowledge/KbUpdateHistory.tsx: `[web/components/knowledge/KbUpdateHistory.tsx:KbUpdateHistory]` (default export) — `KbUpdateHistory({ entries, onClear, }: KbUpdateHistoryProps)`.
- web/components/knowledge/KbVisualCoverage.tsx: `[web/components/knowledge/KbVisualCoverage.tsx:KbVisualCoverage]` (default export) — `KbVisualCoverage({ kbName, sourcePath, revision }: { kbName: string; sourcePath: string; revision: number })`.
- web/components/knowledge/KbWebSourcesSection.tsx: `[web/components/knowledge/KbWebSourcesSection.tsx:KbWebSourcesSection]` (default export) — `KbWebSourcesSection({ kbName, }: KbWebSourcesSectionProps)`.
- web/components/knowledge/KnowledgeBaseDetail.tsx: `[web/components/knowledge/KnowledgeBaseDetail.tsx:KnowledgeBaseDetail]` (default export) — `KnowledgeBaseDetail({ kb, uploadPolicy, task, history, onCreate, onUpload, onLinkFolder, onUnlinkFolder, onSyncFolder, onReindex, onRetry, onSetDefault, onDelete, onMove, onClearHistory, onBack, }: KnowledgeBaseDetailProps)`.
- web/components/knowledge/KnowledgeEngineIcon.tsx: `[web/components/knowledge/KnowledgeEngineIcon.tsx:knowledgeSourceIconId]` — `knowledgeSourceIconId(input: { provider?: string | null; type?: string | null; }): string`; `[web/components/knowledge/KnowledgeEngineIcon.tsx:KnowledgeEngineIcon]` (default export) — `KnowledgeEngineIcon({ engine, size = 20, className = "", }: { engine?: string | null; size?: number; className?: string; })`.
- web/components/knowledge/KnowledgeHome.tsx: `[web/components/knowledge/KnowledgeHome.tsx:KnowledgeHomeSection]`; `[web/components/knowledge/KnowledgeHome.tsx:KnowledgeHome]` (default export) — `KnowledgeHome({ kbs, providers, onOpenKb, onOpenEngine, onOpenSource, onCreate, activeSection, onSectionChange, }: KnowledgeHomeProps)`.
- web/components/knowledge/KnowledgePage.tsx: `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` (default export) — `KnowledgePage()`.
- web/components/knowledge/LightRagEmbeddingWarning.tsx: `[web/components/knowledge/LightRagEmbeddingWarning.tsx:LightRagEmbeddingWarning]` (default export) — `LightRagEmbeddingWarning({ kb, }: { kb: KnowledgeBase; })`.
- web/components/knowledge/LightRagIndexingProvenance.tsx: `[web/components/knowledge/LightRagIndexingProvenance.tsx:LightRagIndexingProvenance]` (default export) — `LightRagIndexingProvenance({ policy, version, embedding, title, compact = false, }: LightRagIndexingProvenanceProps)`.
- web/components/knowledge/LightRagIndexingSelector.tsx: `[web/components/knowledge/LightRagIndexingSelector.tsx:indexingSelectionFromDefaults]` — `indexingSelectionFromDefaults(options: LLMOption[], config: Pick< LightRagConfig, "llm_profile_id" | "llm_model_id" | "role_models" > & { version?: number }, active?: LLMOptionsResponse["active"]): LightRagIndexingSelection | null`; `[web/components/knowledge/LightRagIndexingSelector.tsx:isCompleteIndexingSelection]` — `isCompleteIndexingSelection(value: LightRagIndexingSelection | null, options?: LLMOption[]): value is LightRagIndexingSelection`.
- web/components/knowledge/LightRagRoleModelsEditor.tsx: `[web/components/knowledge/LightRagRoleModelsEditor.tsx:inheritedRole]`; `[web/components/knowledge/LightRagRoleModelsEditor.tsx:newRoleModels]`; `[web/components/knowledge/LightRagRoleModelsEditor.tsx:roleModelsValidationError]` — `roleModelsValidationError(models: LightRagRoleModels | null, options: LLMOption[]): string | null`; `[web/components/knowledge/LightRagRoleModelsEditor.tsx:resolvedRole]` — `resolvedRole(models: LightRagRoleModels, role: "extract" | "keyword" | "query" | "vlm"): IndexingLLMSelection | null`; `[web/components/knowledge/LightRagRoleModelsEditor.tsx:LightRagRoleModelsEditor]` (default export) — `LightRagRoleModelsEditor({ models, options, initialMaxAsync, loading, error, disabled, onChange, }: { models: LightRagRoleModels | null; options: LLMOption[]; initialMaxAsync?: number; loading: boolean; error: boolean; disabled?: boolean; onChange: (value: LightRagRoleModels) => void; })`.
- web/components/knowledge/LinkFolderModal.tsx: `[web/components/knowledge/LinkFolderModal.tsx:LinkFolderModal]` (default export) — `LinkFolderModal({ isOpen, onClose, onSubmit, }: LinkFolderModalProps)`.
- web/components/knowledge/PageIndexSettingsModal.tsx: `[web/components/knowledge/PageIndexSettingsModal.tsx:PageIndexConfigForm]` — `PageIndexConfigForm({ onChanged, onSubmit, onCancel, onError, onSavingChange, }: PageIndexConfigFormProps)`; `[web/components/knowledge/PageIndexSettingsModal.tsx:PageIndexSettingsModal]` (default export) — `PageIndexSettingsModal({ isOpen, onClose, onSaved, }: PageIndexSettingsModalProps)`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/chat/preview/previewerFor.ts`, `web/components/common/Modal.tsx`, `web/components/common/ProcessLogs.tsx`, `web/components/layout/FeaturePage.tsx`, `web/features/knowledge/api/catalog.ts`, `web/features/knowledge/api/client.ts`, `web/features/knowledge/api/engines.ts`, `web/features/knowledge/api/files.ts`, `web/features/knowledge/api/folders.ts`, `web/features/knowledge/api/sources.ts`, `web/features/knowledge/model/types.ts`, `web/hooks/useCollapsiblePanel.ts`, `web/hooks/useEmbeddingModels.ts`, `web/hooks/useImaConnection.ts`, `web/hooks/useKnowledgeBases.ts`, `web/hooks/useKnowledgeHistory.ts`, `web/hooks/useKnowledgeProgress.ts`, `web/hooks/useLLMOptions.ts`, `web/lib/api.ts`, `web/lib/client-cache.ts`, `web/lib/doc-attachments.ts`, `web/lib/ima-connection.ts`, `web/lib/kb-name.ts`, `web/lib/knowledge-engine-group.ts`, `web/lib/knowledge-helpers.ts`, `web/lib/learning-routes.ts`, `web/lib/llm-options.ts`, `web/lib/marginnote4-api.ts`, `web/lib/reasoning-effort.ts`, `web/lib/resource-routes.ts`, `web/lib/workspaces-api.ts`, `web/shared/api/client.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(utility)/knowledge-bases/[kbName]/page.tsx`, `web/app/(utility)/knowledge-bases/page.tsx`, `web/features/knowledge/components/engines/EngineDetail.tsx`.

## Invariants

- `[web/components/knowledge/KbIndexFailureBanner.tsx:KbIndexFailureBanner]` renders nothing without a resolved failure. Model-settings links appear only when `requiresModelChange`; supplied action remains a caller-owned node.

- `[web/components/knowledge/KbIndexingRun.tsx:KbIndexingRun]` has an explicit failure branch: `throw new Error(String(response.status));`.
- `[web/components/knowledge/KbIndexingRun.tsx:KbIndexingRun]` has an explicit failure branch: `throw new Error(String(response.status));`.
- `[web/components/knowledge/KbVisualCoverage.tsx:KbVisualCoverage]` has an explicit failure branch: `throw new Error(String(response.status));`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.
- `[web/components/knowledge/KnowledgePage.tsx:KnowledgePage]` has an explicit failure branch: `throw err;`.

## Side Effects

- `[web/components/knowledge/KbIndexFailureBanner.tsx:KbIndexFailureBanner]` delegates failure classification to `[web/lib/knowledge-helpers.ts:resolveKnowledgeIndexFailure]`; the banner itself does not retry indexing.

- `web/components/knowledge/CreateKbModal.tsx`: explicit calls to `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`.
- `web/components/knowledge/KbFilePreview.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`, `setTimeout`.
- `web/components/knowledge/KbIndexingRun.tsx`: explicit calls to `apiFetch`, `setTimeout`.
- `web/components/knowledge/KbKiwixArticlesSection.tsx`: explicit calls to `router.push`.
- `web/components/knowledge/KbLinkedFoldersSection.tsx`: explicit calls to `window.confirm`.
- `web/components/knowledge/KbVisualCoverage.tsx`: explicit calls to `apiFetch`.
- `web/components/knowledge/KbWebSourcesSection.tsx`: explicit calls to `setTimeout`, `setInterval`.
- `web/components/knowledge/KnowledgePage.tsx`: explicit calls to `apiFetch`, `router.replace`, `window.confirm`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

