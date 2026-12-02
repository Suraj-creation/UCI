# Web features-settings

## Overview

Settings route visibility/navigation, shared staged settings/catalog/UI providers and per-section editors. The central store coordinates saved configuration, editable drafts, diagnostics and service readiness.

Private Practice permission shows the grant state, expiry and last check together. The exact grantor identifier is available under **Granted by**. Only the learner sees the suggested item, and a revoked grant removes it from the view.

Response-language picker data and the canonical `ResponseLanguage` union live in
the dependency-free `web/lib/response-language-options.ts` module.
`app-shell-storage` re-exports the union for existing consumers. `SettingsStore` re-exports the
existing constant and type for compatibility; Chat imports the pure data module
directly so its picker does not eagerly retain Settings providers, diagnostics
and model-catalog editing code. The supported values, labels and order are
unchanged.

## Key files

This contract owns 41 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/settings/components/UsageActivity.tsx` | `UsageActivity` |
| `web/features/settings/navigation/SettingsAccessProvider.tsx` | `SettingsAccessProvider`, `useSettingsAccess` |
| `web/features/settings/navigation/settings-access.ts` | `SettingsAccess`, `PENDING_SETTINGS_ACCESS`, `settingsAccessFromAuthStatus` |
| `web/features/settings/navigation/settings-nav.ts` | `Lang`, `SettingsLeaf`, `SettingsCategory`, `isSettingsLeafVisible`, `isSettingsCategoryVisible`, `visibleSettingsChildren`, `SETTINGS_CATEGORIES`, `SETTINGS_HUB_HREF`, `SETTINGS_ALIASES`, `resolveSettingsKey`, `settingsAnchorHref`, `storagePathFor` |
| `web/features/settings/navigation/settings-pages.ts` | `SETTINGS_PAGE_GROUPS`, `isWideSettingsPage`, `SETTINGS_PAGE_FAMILIES`, `settingsPageFamily`, `visibleSettingsPages`, `settingsPageLabel`, `settingsPageIcon`, `legacySettingsDestination` |
| `web/features/settings/navigation/settings-scroll.ts` | `SETTINGS_ANCHOR_EVENT`, `SettingsAnchorEvent`, `requestSettingsSection`, `scrollToSettingsSection`, `scrollToSettingsElement` |
| `web/features/settings/sections/AboutSettingsSection.tsx` | `AboutSettingsPage` |
| `web/features/settings/sections/AppearanceSettingsSection.tsx` | `AppearanceSettingsPage` |
| `web/features/settings/sections/ArchivedChatsSettingsSection.tsx` | `ArchivedChatsSettingsSection` |
| `web/features/settings/sections/AttachmentsSettingsSection.tsx` | `AttachmentSettingsPage` |
| `web/features/settings/sections/CapabilitiesSettingsSection.tsx` | `CapabilitiesSettingsPage` |
| `web/features/settings/sections/DataMigrationSettingsSection.tsx` | `DataMigrationSettingsSection` |
| `web/features/settings/sections/DocumentParsingSettingsSection.tsx` | `DocumentParsingSettingsPage` |
| `web/features/settings/sections/GuardianSettingsSection.tsx` | `GuardianSettingsPage` |
| `web/features/settings/sections/ImageDescriptionModelSetting.tsx` | `ImageDescriptionModelSetting` |
| `web/features/settings/sections/LearnerProfileSettingsSection.tsx` | `LearnerProfileSettingsPage` |
| `web/features/settings/sections/MemorySettingsSection.tsx` | `MemorySettingsPage` |
| `web/features/settings/sections/NetworkSettingsSection.tsx` | `NetworkSettingsPage` |
| `web/features/settings/sections/StartersSettingsSection.tsx` | `StarterSettingsPage` |
| `web/features/settings/sections/ToolsSettingsSection.tsx` | `ToolsSettingsPage` |
| `web/features/settings/sections/UsageSettingsSection.tsx` | `UsageSettingsSection` |
| `web/features/settings/sections/VideoLearningSettingsSection.tsx` | `VideoLearningSettingsPage` |
| `web/features/settings/sections/WorkspaceSettingsSection.tsx` | `WorkspaceSettingsSection` |
| `web/features/settings/sections/models/ConnectionsSettingsSection.tsx` | `ConnectionsSettingsPage` |
| `web/features/settings/sections/models/EmbeddingSettingsSection.tsx` | `EmbeddingSettingsPage` |
| `web/features/settings/sections/models/ImageSettingsSection.tsx` | `ImageSettingsPage` |
| `web/features/settings/sections/models/LlmSettingsSection.tsx` | `LlmSettingsPage` |
| `web/features/settings/sections/models/MultimodalSettingsSection.tsx` | `MultimodalSettingsPage` |
| `web/features/settings/sections/models/SearchSettingsSection.tsx` | `SearchSettingsPage` |
| `web/features/settings/sections/models/SttSettingsSection.tsx` | `SttSettingsPage` |
| `web/features/settings/sections/models/TaskModelsSettingsSection.tsx` | `TaskModelsSettingsPage` |
| `web/features/settings/sections/models/TtsSettingsSection.tsx` | `TtsSettingsPage` |
| `web/features/settings/sections/models/VideoSettingsSection.tsx` | `VideoSettingsPage` |
| `web/features/settings/sections/models/VoicePlaybackPrefs.tsx` | `VoicePlaybackPrefs` |
| `web/features/settings/sections/models/VoiceSettingsSection.tsx` | `VoiceSettingsPage` |
| `web/features/settings/store/ModelCatalogProvider.tsx` | `ModelCatalogProvider`, `useModelCatalog` |
| `web/features/settings/store/SettingsDraftProvider.tsx` | `SettingsDraftProvider`, `useSettingsDraft` |
| `web/features/settings/store/SettingsStore.tsx` | `UiSettings`, `ResponseLanguageOption`, `RESPONSE_LANGUAGE_OPTIONS`, `syncLoadedCodeBlockSettingsToAppShell`, `persistUiSettingsPatch`, `SystemStatus`, `EmbeddingCapabilities`, `DiagnosticsResult`, `ServiceReadiness`, `DraftState`, `StoredDraft`, `TourStep`, `TOUR_STEPS`, `cloneCatalog`, `voiceService`, `generationService`, `defaultCatalog`, `getActiveProfile`, `getActiveModel`, `serviceConfigured`, `currentDiagnosticsResult`, `serviceReadiness`, `servicePendingApply`, `SettingsExtension`, `SettingsContextValue`, `useSettings`, `SettingsProvider` |
| `web/features/settings/store/UiSettingsProvider.tsx` | `UiSettingsProvider`, `useUiSettings` |
| `web/features/settings/store/index.ts` | Re-export facade |
| `web/features/settings/store/useStagedSettings.ts` | `useStagedSettings` |

## Interface

- web/features/settings/components/UsageActivity.tsx: `[web/features/settings/components/UsageActivity.tsx:UsageActivity]` (default export) — `UsageActivity({ days, year, activeDays, turns, }: { days: readonly DailyUsage[] year: number activeDays: number turns: number })`.
- web/features/settings/navigation/SettingsAccessProvider.tsx: `[web/features/settings/navigation/SettingsAccessProvider.tsx:SettingsAccessProvider]` — `SettingsAccessProvider({ children, }: Readonly<{ children: React.ReactNode }>)`; `[web/features/settings/navigation/SettingsAccessProvider.tsx:useSettingsAccess]` — `useSettingsAccess(): SettingsAccess`.
- web/features/settings/navigation/settings-access.ts: `[web/features/settings/navigation/settings-access.ts:SettingsAccess]`; `[web/features/settings/navigation/settings-access.ts:PENDING_SETTINGS_ACCESS]`; `[web/features/settings/navigation/settings-access.ts:settingsAccessFromAuthStatus]` — `settingsAccessFromAuthStatus(authStatus: AuthStatus | null): SettingsAccess`.
- web/features/settings/navigation/settings-nav.ts: `[web/features/settings/navigation/settings-nav.ts:Lang]`; `[web/features/settings/navigation/settings-nav.ts:SettingsLeaf]`; `[web/features/settings/navigation/settings-nav.ts:SettingsCategory]`; `[web/features/settings/navigation/settings-nav.ts:isSettingsLeafVisible]` — `isSettingsLeafVisible(leaf: SettingsLeaf, access: SettingsAccess): boolean`; `[web/features/settings/navigation/settings-nav.ts:isSettingsCategoryVisible]` — `isSettingsCategoryVisible(category: SettingsCategory, access: SettingsAccess): boolean`; `[web/features/settings/navigation/settings-nav.ts:visibleSettingsChildren]` — `visibleSettingsChildren(categoryKey: string, access: SettingsAccess): SettingsLeaf[]`; `[web/features/settings/navigation/settings-nav.ts:SETTINGS_CATEGORIES]`; `[web/features/settings/navigation/settings-nav.ts:SETTINGS_HUB_HREF]`; `[web/features/settings/navigation/settings-nav.ts:SETTINGS_ALIASES]`; `[web/features/settings/navigation/settings-nav.ts:resolveSettingsKey]` — `resolveSettingsKey(key: string): string`; `[web/features/settings/navigation/settings-nav.ts:settingsAnchorHref]` — `settingsAnchorHref(key: string): string`; `[web/features/settings/navigation/settings-nav.ts:storagePathFor]` — `storagePathFor(pathname: string, activeSection?: string | null): string | null`.
- web/features/settings/navigation/settings-pages.ts: `[web/features/settings/navigation/settings-pages.ts:SETTINGS_PAGE_GROUPS]`; `[web/features/settings/navigation/settings-pages.ts:isWideSettingsPage]` — `isWideSettingsPage(key: string): boolean`; `[web/features/settings/navigation/settings-pages.ts:SETTINGS_PAGE_FAMILIES]`; `[web/features/settings/navigation/settings-pages.ts:settingsPageFamily]` — `settingsPageFamily(key: string): string[]`; `[web/features/settings/navigation/settings-pages.ts:visibleSettingsPages]` — `visibleSettingsPages(access: SettingsAccess): SettingsLeaf[]`; `[web/features/settings/navigation/settings-pages.ts:settingsPageLabel]` — `settingsPageLabel(key: string, fallback: Lang): Lang`; `[web/features/settings/navigation/settings-pages.ts:settingsPageIcon]` — `settingsPageIcon(key: string, fallback: LucideIcon): LucideIcon`; `[web/features/settings/navigation/settings-pages.ts:legacySettingsDestination]` — `legacySettingsDestination(hash: string, search: string): string`.
- web/features/settings/navigation/settings-scroll.ts: `[web/features/settings/navigation/settings-scroll.ts:SETTINGS_ANCHOR_EVENT]`; `[web/features/settings/navigation/settings-scroll.ts:SettingsAnchorEvent]`; `[web/features/settings/navigation/settings-scroll.ts:requestSettingsSection]` — `requestSettingsSection(key: string): void`; `[web/features/settings/navigation/settings-scroll.ts:scrollToSettingsSection]` — `scrollToSettingsSection(key: string, behavior: ScrollBehavior = "smooth"): boolean`; `[web/features/settings/navigation/settings-scroll.ts:scrollToSettingsElement]` — `scrollToSettingsElement(target: HTMLElement | null, behavior: ScrollBehavior = "smooth"): boolean`.
- web/features/settings/sections/AboutSettingsSection.tsx: `[web/features/settings/sections/AboutSettingsSection.tsx:AboutSettingsPage]` (default export) — `AboutSettingsPage()`.
- web/features/settings/sections/AppearanceSettingsSection.tsx: `[web/features/settings/sections/AppearanceSettingsSection.tsx:AppearanceSettingsPage]` (default export) — `AppearanceSettingsPage()`.
- web/features/settings/sections/ArchivedChatsSettingsSection.tsx: `[web/features/settings/sections/ArchivedChatsSettingsSection.tsx:ArchivedChatsSettingsSection]` (default export) — `ArchivedChatsSettingsSection()`.
- web/features/settings/sections/AttachmentsSettingsSection.tsx: `[web/features/settings/sections/AttachmentsSettingsSection.tsx:AttachmentSettingsPage]` (default export) — `AttachmentSettingsPage()`.
- web/features/settings/sections/CapabilitiesSettingsSection.tsx: `[web/features/settings/sections/CapabilitiesSettingsSection.tsx:CapabilitiesSettingsPage]` (default export) — `CapabilitiesSettingsPage()`.
- web/features/settings/sections/DataMigrationSettingsSection.tsx: `[web/features/settings/sections/DataMigrationSettingsSection.tsx:DataMigrationSettingsSection]` (default export) — `DataMigrationSettingsSection()`.
- web/features/settings/sections/DocumentParsingSettingsSection.tsx: `[web/features/settings/sections/DocumentParsingSettingsSection.tsx:DocumentParsingSettingsPage]` (default export) — `DocumentParsingSettingsPage()`.
- web/features/settings/sections/GuardianSettingsSection.tsx: `[web/features/settings/sections/GuardianSettingsSection.tsx:GuardianSettingsPage]` (default export) — `GuardianSettingsPage()`.
- web/features/settings/sections/ImageDescriptionModelSetting.tsx: `[web/features/settings/sections/ImageDescriptionModelSetting.tsx:ImageDescriptionModelSetting]` — `ImageDescriptionModelSetting({ value, disabled, onChange, }: { value: Selection | null disabled: boolean onChange: (selection: Selection | null) => void })`.
- web/features/settings/sections/LearnerProfileSettingsSection.tsx: `[web/features/settings/sections/LearnerProfileSettingsSection.tsx:LearnerProfileSettingsPage]` (default export) — `LearnerProfileSettingsPage()`.
- web/features/settings/sections/MemorySettingsSection.tsx: `[web/features/settings/sections/MemorySettingsSection.tsx:MemorySettingsPage]` (default export) — `MemorySettingsPage()`.
- web/features/settings/sections/NetworkSettingsSection.tsx: `[web/features/settings/sections/NetworkSettingsSection.tsx:NetworkSettingsPage]` (default export) — `NetworkSettingsPage()`.
- web/features/settings/sections/StartersSettingsSection.tsx: `[web/features/settings/sections/StartersSettingsSection.tsx:StarterSettingsPage]` (default export) — `StarterSettingsPage()`.
- web/features/settings/sections/ToolsSettingsSection.tsx: `[web/features/settings/sections/ToolsSettingsSection.tsx:ToolsSettingsPage]` (default export) — `ToolsSettingsPage()`.
- web/features/settings/sections/UsageSettingsSection.tsx: `[web/features/settings/sections/UsageSettingsSection.tsx:UsageSettingsSection]` (default export) — `UsageSettingsSection()`.
- web/features/settings/sections/VideoLearningSettingsSection.tsx: `[web/features/settings/sections/VideoLearningSettingsSection.tsx:VideoLearningSettingsPage]` (default export) — `VideoLearningSettingsPage()`.
- web/features/settings/sections/WorkspaceSettingsSection.tsx: `[web/features/settings/sections/WorkspaceSettingsSection.tsx:WorkspaceSettingsSection]` (default export) — `WorkspaceSettingsSection()`.
- web/features/settings/sections/models/ConnectionsSettingsSection.tsx: `[web/features/settings/sections/models/ConnectionsSettingsSection.tsx:ConnectionsSettingsPage]` (default export) — `ConnectionsSettingsPage()`.
- web/features/settings/sections/models/EmbeddingSettingsSection.tsx: `[web/features/settings/sections/models/EmbeddingSettingsSection.tsx:EmbeddingSettingsPage]` (default export) — `EmbeddingSettingsPage()`.
- web/features/settings/sections/models/ImageSettingsSection.tsx: `[web/features/settings/sections/models/ImageSettingsSection.tsx:ImageSettingsPage]` (default export) — `ImageSettingsPage()`.
- web/features/settings/sections/models/LlmSettingsSection.tsx: `[web/features/settings/sections/models/LlmSettingsSection.tsx:LlmSettingsPage]` (default export) — `LlmSettingsPage()`.
- web/features/settings/sections/models/MultimodalSettingsSection.tsx: `[web/features/settings/sections/models/MultimodalSettingsSection.tsx:MultimodalSettingsPage]` (default export) — `MultimodalSettingsPage()`.
- web/features/settings/sections/models/SearchSettingsSection.tsx: `[web/features/settings/sections/models/SearchSettingsSection.tsx:SearchSettingsPage]` (default export) — `SearchSettingsPage()`.
- web/features/settings/sections/models/SttSettingsSection.tsx: `[web/features/settings/sections/models/SttSettingsSection.tsx:SttSettingsPage]` (default export) — `SttSettingsPage()`.
- web/features/settings/sections/models/TaskModelsSettingsSection.tsx: `[web/features/settings/sections/models/TaskModelsSettingsSection.tsx:TaskModelsSettingsPage]` (default export) — `TaskModelsSettingsPage()`.
- web/features/settings/sections/models/TtsSettingsSection.tsx: `[web/features/settings/sections/models/TtsSettingsSection.tsx:TtsSettingsPage]` (default export) — `TtsSettingsPage()`.
- web/features/settings/sections/models/VideoSettingsSection.tsx: `[web/features/settings/sections/models/VideoSettingsSection.tsx:VideoSettingsPage]` (default export) — `VideoSettingsPage()`.
- web/features/settings/sections/models/VoicePlaybackPrefs.tsx: `[web/features/settings/sections/models/VoicePlaybackPrefs.tsx:VoicePlaybackPrefs]` — `VoicePlaybackPrefs()`.
- web/features/settings/sections/models/VoiceSettingsSection.tsx: `[web/features/settings/sections/models/VoiceSettingsSection.tsx:VoiceSettingsPage]` (default export) — `VoiceSettingsPage()`.
- web/features/settings/store/ModelCatalogProvider.tsx: `[web/features/settings/store/ModelCatalogProvider.tsx:ModelCatalogProvider]` — `ModelCatalogProvider({ children }: { children: ReactNode })`; `[web/features/settings/store/ModelCatalogProvider.tsx:useModelCatalog]` — `useModelCatalog(): ModelCatalogSlice`.
- web/features/settings/store/SettingsDraftProvider.tsx: `[web/features/settings/store/SettingsDraftProvider.tsx:SettingsDraftProvider]` — `SettingsDraftProvider({ children }: { children: ReactNode })`; `[web/features/settings/store/SettingsDraftProvider.tsx:useSettingsDraft]` — `useSettingsDraft(): SettingsDraftSlice`.
- web/features/settings/store/SettingsStore.tsx: `[web/features/settings/store/SettingsStore.tsx:UiSettings]`; `[web/features/settings/store/SettingsStore.tsx:ResponseLanguageOption]`; `[web/features/settings/store/SettingsStore.tsx:RESPONSE_LANGUAGE_OPTIONS]`; `[web/features/settings/store/SettingsStore.tsx:syncLoadedCodeBlockSettingsToAppShell]` — `syncLoadedCodeBlockSettingsToAppShell(ui: Partial<CodeBlockUiSettings>): CodeBlockUiSettings`; `[web/features/settings/store/SettingsStore.tsx:persistUiSettingsPatch]` — `persistUiSettingsPatch(patch: UiSettingsPatch, fetcher: typeof apiFetch = apiFetch): Promise<void>`; `[web/features/settings/store/SettingsStore.tsx:SystemStatus]`; `[web/features/settings/store/SettingsStore.tsx:EmbeddingCapabilities]`; `[web/features/settings/store/SettingsStore.tsx:DiagnosticsResult]`; `[web/features/settings/store/SettingsStore.tsx:ServiceReadiness]`; `[web/features/settings/store/SettingsStore.tsx:DraftState]`; `[web/features/settings/store/SettingsStore.tsx:StoredDraft]`; `[web/features/settings/store/SettingsStore.tsx:TourStep]`; `[web/features/settings/store/SettingsStore.tsx:TOUR_STEPS]`; `[web/features/settings/store/SettingsStore.tsx:cloneCatalog]` — `cloneCatalog(catalog: Catalog): Catalog`; `[web/features/settings/store/SettingsStore.tsx:voiceService]` — `voiceService(service: ServiceName): boolean`; `[web/features/settings/store/SettingsStore.tsx:generationService]` — `generationService(service: ServiceName): boolean`; `[web/features/settings/store/SettingsStore.tsx:defaultCatalog]` — `defaultCatalog(): Catalog`; `[web/features/settings/store/SettingsStore.tsx:getActiveProfile]` — `getActiveProfile(catalog: Catalog, serviceName: ServiceName): CatalogProfile | null`; `[web/features/settings/store/SettingsStore.tsx:getActiveModel]` — `getActiveModel(catalog: Catalog, serviceName: ServiceName): CatalogModel | null`; `[web/features/settings/store/SettingsStore.tsx:serviceConfigured]` — `serviceConfigured(catalog: Catalog, serviceName: ServiceName): boolean`; `[web/features/settings/store/SettingsStore.tsx:currentDiagnosticsResult]` — `currentDiagnosticsResult(catalog: Catalog, serviceName: ServiceName, diagnosticsResults: Partial<Record<ServiceName, DiagnosticsResult>>): DiagnosticsResult | null`; `[web/features/settings/store/SettingsStore.tsx:serviceReadiness]` — `serviceReadiness(catalog: Catalog, serviceName: ServiceName, diagnosticsResults: Partial<Record<ServiceName, DiagnosticsResult>>): ServiceReadiness`; `[web/features/settings/store/SettingsStore.tsx:servicePendingApply]` — `servicePendingApply(catalog: Catalog, draft: Catalog, service: ServiceName): boolean`; `[web/features/settings/store/SettingsStore.tsx:SettingsExtension]`; `[web/features/settings/store/SettingsStore.tsx:SettingsContextValue]`; `[web/features/settings/store/SettingsStore.tsx:useSettings]` — `useSettings(): SettingsContextValue`; `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` — `SettingsProvider({ children }: { children: ReactNode })`.
- `web/features/settings/store/SettingsStore.tsx` forwards `export { CONNECTABLE_SERVICES } from "@/lib/model-catalog-types";`; `export type {
   ProviderRef,
   Discovery,
   ServiceName,
   ModelCapabilities,
   ModelCapabilityKey,
   ApiFormat,
   CatalogModel,
   LlmContextWindowDetection,
   CatalogProfile,
   CatalogService,
   CatalogTaskOverride,
   TaskKindInfo,
   CatalogConnection,
   ConnectionTargetService,
   ConnectionTarget,
   Catalog,
   ProviderOption,
 } from "@/lib/model-catalog-types";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/lib/model-catalog-types.ts:CONNECTABLE_SERVICES]`, `[web/lib/model-catalog-types.ts:ProviderRef]`, `[web/lib/model-catalog-types.ts:Discovery]`, `[web/lib/model-catalog-types.ts:ServiceName]`, `[web/lib/model-catalog-types.ts:ModelCapabilities]`, `[web/lib/model-catalog-types.ts:ModelCapabilityKey]`, `[web/lib/model-catalog-types.ts:ApiFormat]`, `[web/lib/model-catalog-types.ts:CatalogModel]`, `[web/lib/model-catalog-types.ts:LlmContextWindowDetection]`, `[web/lib/model-catalog-types.ts:CatalogProfile]`, `[web/lib/model-catalog-types.ts:CatalogService]`, `[web/lib/model-catalog-types.ts:CatalogTaskOverride]`, `[web/lib/model-catalog-types.ts:TaskKindInfo]`, `[web/lib/model-catalog-types.ts:CatalogConnection]`, `[web/lib/model-catalog-types.ts:ConnectionTargetService]`, `[web/lib/model-catalog-types.ts:ConnectionTarget]`, `[web/lib/model-catalog-types.ts:Catalog]`, `[web/lib/model-catalog-types.ts:ProviderOption]`.
- web/features/settings/store/UiSettingsProvider.tsx: `[web/features/settings/store/UiSettingsProvider.tsx:UiSettingsProvider]` — `UiSettingsProvider({ children }: { children: ReactNode })`; `[web/features/settings/store/UiSettingsProvider.tsx:useUiSettings]` — `useUiSettings(): UiSettingsSlice`.
- `web/features/settings/store/index.ts` forwards `export { SettingsProvider, useSettings } from "./SettingsStore";`; `export * from "./SettingsStore";`; `export { ModelCatalogProvider, useModelCatalog } from "./ModelCatalogProvider";`; `export {
   SettingsDraftProvider,
   useSettingsDraft,
 } from "./SettingsDraftProvider";`; `export { UiSettingsProvider, useUiSettings } from "./UiSettingsProvider";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]`, `[web/features/settings/store/SettingsStore.tsx:useSettings]`, `[web/features/settings/store/SettingsStore.tsx:UiSettings]`, `[web/features/settings/store/SettingsStore.tsx:ResponseLanguageOption]`, `[web/features/settings/store/SettingsStore.tsx:RESPONSE_LANGUAGE_OPTIONS]`, `[web/features/settings/store/SettingsStore.tsx:syncLoadedCodeBlockSettingsToAppShell]`, `[web/features/settings/store/SettingsStore.tsx:persistUiSettingsPatch]`, `[web/features/settings/store/SettingsStore.tsx:SystemStatus]`, `[web/features/settings/store/SettingsStore.tsx:EmbeddingCapabilities]`, `[web/features/settings/store/SettingsStore.tsx:DiagnosticsResult]`, `[web/features/settings/store/SettingsStore.tsx:ServiceReadiness]`, `[web/features/settings/store/SettingsStore.tsx:DraftState]`, `[web/features/settings/store/SettingsStore.tsx:StoredDraft]`, `[web/features/settings/store/SettingsStore.tsx:TourStep]`, `[web/features/settings/store/SettingsStore.tsx:TOUR_STEPS]`, `[web/features/settings/store/SettingsStore.tsx:cloneCatalog]`, `[web/features/settings/store/SettingsStore.tsx:voiceService]`, `[web/features/settings/store/SettingsStore.tsx:generationService]`, `[web/features/settings/store/SettingsStore.tsx:defaultCatalog]`, `[web/features/settings/store/SettingsStore.tsx:getActiveProfile]`, `[web/features/settings/store/SettingsStore.tsx:getActiveModel]`, `[web/features/settings/store/SettingsStore.tsx:serviceConfigured]`, `[web/features/settings/store/SettingsStore.tsx:currentDiagnosticsResult]`, `[web/features/settings/store/SettingsStore.tsx:serviceReadiness]`, `[web/features/settings/store/SettingsStore.tsx:servicePendingApply]`, `[web/features/settings/store/SettingsStore.tsx:SettingsExtension]`, `[web/features/settings/store/SettingsStore.tsx:SettingsContextValue]`, `[web/features/settings/store/ModelCatalogProvider.tsx:ModelCatalogProvider]`, `[web/features/settings/store/ModelCatalogProvider.tsx:useModelCatalog]`, `[web/features/settings/store/SettingsDraftProvider.tsx:SettingsDraftProvider]`, `[web/features/settings/store/SettingsDraftProvider.tsx:useSettingsDraft]`, `[web/features/settings/store/UiSettingsProvider.tsx:UiSettingsProvider]`, `[web/features/settings/store/UiSettingsProvider.tsx:useUiSettings]`.
- web/features/settings/store/useStagedSettings.ts: `[web/features/settings/store/useStagedSettings.ts:useStagedSettings]` — `useStagedSettings<T>(key: string, live: T, setLive: Dispatch<SetStateAction<T>>): [T, Dispatch<SetStateAction<T>>]`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/agents/agent-icons.tsx`, `web/components/common/code-block-themes.ts`, `web/components/settings/ChatResponseTimeoutSection.tsx`, `web/components/settings/MinerUEngineSettings.tsx`, `web/components/settings/ModelsWorkspace.tsx`, `web/components/settings/ProvidersWorkspace.tsx`, `web/components/settings/TaskModelsWorkspace.tsx`, `web/components/settings/ThemePreviewCard.tsx`, `web/components/settings/Toggle.tsx`, `web/components/settings/shared.tsx`, `web/components/space/ArchivedConversations.tsx`, `web/components/ui/Button.tsx`, `web/components/ui/ConfirmDialog.tsx`, `web/components/workspaces/SystemWorkspaceSnapshot.tsx`, `web/components/workspaces/WorkspaceInstructionsField.tsx`, `web/components/workspaces/WorkspaceResourcePicker.tsx`, `web/context/AppShellContext.tsx`, `web/context/app-shell-storage.ts`, `web/features/runtime-status/index.ts`, `web/hooks/useChatWorkspaces.ts`, `web/hooks/useVoiceAutoplay.ts`, `web/hooks/useVoiceMathSpeak.ts`, `web/i18n/init.ts`, `web/lib/api.ts`, `web/lib/app-update.ts`, `web/lib/auth.ts`, `web/lib/guardian-api.ts`, `web/lib/learning-api.ts`, `web/lib/llm-options.ts`, `web/lib/mastery-session.ts`, `web/lib/model-catalog-types.ts`, `web/lib/model-settings.ts`, `web/lib/profile-api.ts`, `web/lib/provider-registry.ts`, `web/lib/reading-workspace-api.ts`, `web/lib/reasoning-effort.ts`, `web/lib/session-api.ts`, `web/lib/session-archive.ts`, `web/lib/session-events.ts`, `web/lib/settings-extensions.ts`, `web/lib/theme.ts`, `web/lib/tool-availability.ts`, `web/lib/usage-statistics.ts`, `web/lib/version.ts`, `web/lib/video-learning-api.ts`, `web/lib/workspace-scope.ts`, `web/lib/workspaces-api.ts`, `web/shared/api/client.ts`, `web/shared/api/errors.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(settings)/settings/layout.tsx`, `web/app/(settings)/settings/page.tsx`, `web/components/settings/ChatResponseTimeoutSection.tsx`, `web/components/settings/CodexOAuthCard.tsx`, `web/components/settings/ConnectionsEditor.tsx`, `web/components/settings/DimensionField.tsx`, `web/components/settings/MinerUEngineSettings.tsx`, `web/components/settings/ModelCapabilityFields.tsx`, `web/components/settings/ModelCards.tsx`, `web/components/settings/ModelTestPanel.tsx`, `web/components/settings/ModelsWorkspace.tsx`, `web/components/settings/ProviderServices.tsx`, `web/components/settings/ProvidersWorkspace.tsx`, `web/components/settings/ServiceConfigEditor.tsx`, `web/components/settings/ServicePreviewPanel.tsx`, `web/components/settings/SettingsLoadStatusBanner.tsx`, `web/components/settings/SettingsMain.tsx`, `web/components/settings/SettingsNav.tsx`, `web/components/settings/SettingsOverview.tsx`, `web/components/settings/SettingsPageContent.tsx`, `web/components/settings/SettingsPresetsPanel.tsx`, `web/components/settings/SettingsReadinessPanel.tsx`, `web/components/settings/SettingsRuntimePage.tsx`, `web/components/settings/SettingsStatusPanel.tsx`, `web/components/settings/SettingsToolbar.tsx`, `web/components/settings/SettingsTourOverlay.tsx`, `web/components/settings/SubagentSettingsEditor.tsx`, `web/components/settings/TaskModelsEditor.tsx`, `web/components/settings/TaskModelsWorkspace.tsx`, `web/components/settings/ThemePreviewCard.tsx`, `web/components/settings/VoiceDiscoveryField.tsx`, `web/components/settings/VoicePreviewPanel.tsx`, `web/components/settings/codex-profile.ts`, `web/components/settings/search-providers.ts`, `web/components/settings/shared.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/lib/settings-readiness.ts`.

## Invariants

- `[web/features/settings/store/SettingsStore.tsx:DraftState]` distinguishes clean (matches applied), unsaved (edited) and saved (stored draft, unapplied). `[web/features/settings/store/StoredDraft]` separates redacted catalog from extension payloads.
- `[web/features/settings/store/SettingsStore.tsx:currentDiagnosticsResult]` accepts diagnostics only when its profile/model identity equals the active service selection. `[web/features/settings/store/SettingsStore.tsx:serviceReadiness]` is not_configured/untested/passed/failed based on configuration and matching diagnostics; changing selection cannot inherit a stale success.
- `[web/features/settings/store/useStagedSettings.ts:useStagedSettings]` reads provider-retained pending payload before local live data. It retains edited values across editor unmounts and does not compare a restored payload against a not-yet-fetched placeholder to discard it. The extension save calls the mapped API then updates live state.
- `[web/features/settings/navigation/settings-access.ts:settingsAccessFromAuthStatus]` starts unresolved/admin-hidden, treats missing auth data conservatively, and distinguishes learner-only from standard/custom guardian pages. These are frontend visibility rules, with backend authorization separate.
- `[web/features/settings/navigation/settings-pages.ts:legacySettingsDestination]` resolves aliases, validates known section keys and preserves query parameters, including historical query text after a hash. Unknown sections fall back to general.
- Catalog/UI/draft slice hooks require their matching providers and throw outside them. The layout owns those providers and the cross-route guided tour.

- `[web/features/settings/sections/ArchivedChatsSettingsSection.tsx:ArchivedChatsSettingsSection]` has an explicit failure branch: `throw new Error("Partial deletion");`.
- `[web/features/settings/sections/AttachmentsSettingsSection.tsx:AttachmentSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? data.detail : t("Failed to load attachment settings."), );`.
- `[web/features/settings/sections/AttachmentsSettingsSection.tsx:AttachmentSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? String(data.detail) : t("Failed to save attachment settings."), );`.
- `[web/features/settings/sections/AttachmentsSettingsSection.tsx:AttachmentSettingsPage]` has an explicit failure branch: `throw err;`.
- `[web/features/settings/sections/CapabilitiesSettingsSection.tsx:CapabilitiesSettingsPage]` has an explicit failure branch: `throw new Error( t("Failed to save capability settings (HTTP {{status}})", { status: res.status, }), );`.
- `[web/features/settings/sections/CapabilitiesSettingsSection.tsx:CapabilitiesSettingsPage]` has an explicit failure branch: `throw new Error(t("Backend returned an unexpected payload after save."));`.
- `[web/features/settings/sections/DataMigrationSettingsSection.tsx:request]` has an explicit failure branch: `throw new Error(value.detail || 'Request failed (${response.status})')`.
- `[web/features/settings/sections/DocumentParsingSettingsSection.tsx:DocumentParsingSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in payload && payload.detail ? payload.detail : t("Failed to load document parsing settings."), );`.
- `[web/features/settings/sections/MemorySettingsSection.tsx:MemorySettingsPage]` has an explicit failure branch: `throw new Error('HTTP ${res.status}');`.
- `[web/features/settings/sections/MemorySettingsSection.tsx:MemorySettingsPage]` has an explicit failure branch: `throw new Error('HTTP ${res.status}');`.
- `[web/features/settings/sections/NetworkSettingsSection.tsx:NetworkSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? data.detail : t("Failed to load network settings."), );`.
- `[web/features/settings/sections/NetworkSettingsSection.tsx:NetworkSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? data.detail : t("Failed to save network settings."), );`.
- `[web/features/settings/sections/NetworkSettingsSection.tsx:NetworkSettingsPage]` has an explicit failure branch: `throw err;`.
- `[web/features/settings/sections/StartersSettingsSection.tsx:StarterSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? String(data.detail) : t("Failed to load starter settings."), );`.
- `[web/features/settings/sections/StartersSettingsSection.tsx:StarterSettingsPage]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? String(data.detail) : t("Failed to save starter settings."), );`.
- `[web/features/settings/sections/StartersSettingsSection.tsx:StarterSettingsPage]` has an explicit failure branch: `throw err;`.
- `[web/features/settings/sections/ToolsSettingsSection.tsx:ToolsSettingsPage]` has an explicit failure branch: `throw new Error('HTTP ${res.status}');`.
- `[web/features/settings/store/ModelCatalogProvider.tsx:useModelCatalog]` has an explicit failure branch: `throw new Error("useModelCatalog must be used inside ModelCatalogProvider");`.
- `[web/features/settings/store/SettingsDraftProvider.tsx:useSettingsDraft]` has an explicit failure branch: `throw new Error( "useSettingsDraft must be used inside SettingsDraftProvider", );`.
- `[web/features/settings/store/SettingsStore.tsx:useSettings]` has an explicit failure branch: `throw new Error("useSettings must be used inside <SettingsProvider>");`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error( 'Settings fetch failed: HTTP ${settingsResponse.status}', );`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error( typeof payload.detail === "string" ? payload.detail : 'HTTP ${response.status}', );`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error( typeof payload.detail === "string" ? payload.detail : 'HTTP ${response.status}', );`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error(t("Enter a model ID before applying changes."));`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error("Missing catalog in apply response");`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.
- `[web/features/settings/store/SettingsStore.tsx:SettingsProvider]` has an explicit failure branch: `throw new Error( typeof payload.detail === "string" ? payload.detail : t("Could not start diagnostics."), );`.
- `[web/features/settings/store/UiSettingsProvider.tsx:useUiSettings]` has an explicit failure branch: `throw new Error("useUiSettings must be used inside UiSettingsProvider");`.

## Side Effects

- `[web/features/settings/store/SettingsStore.tsx:persistUiSettingsPatch]` sends a JSON PUT to `/api/settings/ui`; loaded code-block preferences are normalized into browser app-shell keys. Catalog mutations and extension applies remain distinct from immediate appearance/language preference updates.

- `web/features/settings/navigation/settings-scroll.ts`: explicit calls to `requestAnimationFrame`.
- `web/features/settings/sections/AboutSettingsSection.tsx`: explicit calls to `setTimeout`.
- `web/features/settings/sections/ArchivedChatsSettingsSection.tsx`: explicit calls to `window.confirm`.
- `web/features/settings/sections/AttachmentsSettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/CapabilitiesSettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/DataMigrationSettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/DocumentParsingSettingsSection.tsx`: explicit calls to `apiFetch`, `setInterval`.
- `web/features/settings/sections/MemorySettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/NetworkSettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/StartersSettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/ToolsSettingsSection.tsx`: explicit calls to `apiFetch`.
- `web/features/settings/sections/UsageSettingsSection.tsx`: explicit calls to `router.push`.
- `web/features/settings/store/SettingsStore.tsx`: explicit calls to `browserStorage.readRaw`, `apiFetch`, `eventSourceRef.current?.close`, `setTimeout`, `browserStorage.writeRaw`, `router.push`, `window.addEventListener`, `window.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
