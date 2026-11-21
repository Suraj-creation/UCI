# Web components-settings

## Overview

Settings page shell/navigation, provider/model/service configuration, authentication setup, readiness diagnostics and staged model editors.

## Key files

This contract owns 45 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/settings/AddProviderPanel.tsx` | `ProviderCatalogOption`, `CustomProviderInput`, `ProviderProtocol`, `AddProviderPanel` |
| `web/components/settings/AgentSetupHelp.tsx` | `AgentSetupHelp` |
| `web/components/settings/ChatResponseTimeoutSection.tsx` | `ChatResponseTimeoutSection` |
| `web/components/settings/CodeBuddyAuthCard.tsx` | `CodeBuddyAuthCard` |
| `web/components/settings/CodexOAuthCard.tsx` | `CodexOAuthCard` |
| `web/components/settings/ConnectionsEditor.tsx` | `ConnectionsEditor` |
| `web/components/settings/DimensionField.tsx` | `DimensionField` |
| `web/components/settings/EmbeddingModelUsage.tsx` | `EmbeddingModelUsage` |
| `web/components/settings/MemoryUsageItem.tsx` | `MemoryUsageItem` |
| `web/components/settings/MinerUEngineSettings.tsx` | `MinerUEngineSettings` |
| `web/components/settings/ModelCapabilityFields.tsx` | `ModelCapabilityFields` |
| `web/components/settings/ModelCards.tsx` | `SectionHead`, `CardAction`, `CardGrid`, `AddCard`, `UseRow`, `ProfileCard`, `ModelCard` |
| `web/components/settings/ModelTestPanel.tsx` | `ModelTestPanel` |
| `web/components/settings/ModelsWorkspace.tsx` | `ModelsWorkspace` |
| `web/components/settings/ProviderModelDiscovery.tsx` | `ProviderProbeInput`, `ProviderModelDiscovery` |
| `web/components/settings/ProviderServices.tsx` | `ProviderServices` |
| `web/components/settings/ProvidersWorkspace.tsx` | `ProvidersWorkspace` |
| `web/components/settings/RegistryControls.tsx` | `registryButton`, `registryDanger`, `registryPrimary`, `EditableRegistryName`, `RegistryProbe`, `RegistryField`, `RegistryModelIdField` |
| `web/components/settings/ServiceConfigEditor.tsx` | `ServiceConfigEditor` |
| `web/components/settings/ServicePreviewPanel.tsx` | `ServicePreviewPanel` |
| `web/components/settings/SettingsLoadStatusBanner.tsx` | `SettingsLoadStatusBanner` |
| `web/components/settings/SettingsMain.tsx` | `SettingsMain` |
| `web/components/settings/SettingsNav.tsx` | `SettingsNav` |
| `web/components/settings/SettingsOverview.tsx` | `SettingsOverview` |
| `web/components/settings/SettingsPageContent.tsx` | `SettingsPageContent` |
| `web/components/settings/SettingsPresetsPanel.tsx` | `SettingsPresetsPanel` |
| `web/components/settings/SettingsReadinessPanel.tsx` | `SettingsReadinessPanel` |
| `web/components/settings/SettingsReturnTracker.tsx` | `SETTINGS_RETURN_KEY`, `SettingsReturnTracker` |
| `web/components/settings/SettingsRuntimePage.tsx` | `SettingsRuntimePage` |
| `web/components/settings/SettingsStatusPanel.tsx` | `SettingsStatusPanel` |
| `web/components/settings/SettingsToolbar.tsx` | `SettingsToolbar` |
| `web/components/settings/SettingsTourOverlay.tsx` | `SettingsTourOverlay` |
| `web/components/settings/SubagentSettingsEditor.tsx` | `SubagentSettingsEditor` |
| `web/components/settings/TaskModelsEditor.tsx` | `TaskModelsEditor` |
| `web/components/settings/TaskModelsWorkspace.tsx` | `TaskModelsWorkspace` |
| `web/components/settings/ThemePreviewCard.tsx` | `ThemePreviewCard` |
| `web/components/settings/Toggle.tsx` | `Toggle` |
| `web/components/settings/VoiceDiscoveryField.tsx` | `VoiceDiscoveryField` |
| `web/components/settings/VoiceModelFields.tsx` | `VoiceModelFields` |
| `web/components/settings/VoicePreviewPanel.tsx` | `VoicePreviewPanel` |
| `web/components/settings/WorkspaceShell.tsx` | `workspaceCardClass`, `WorkspaceSplit`, `WorkspaceRail`, `WorkspaceDetailEmpty`, `WorkspaceFieldGroup` |
| `web/components/settings/codex-profile.ts` | `CODEX_MANAGED_BY`, `isManagedCodexProfile`, `isBoundManagedCodexProfile`, `isCodexOAuthProfile` |
| `web/components/settings/profile-naming.ts` | `nextProfileName` |
| `web/components/settings/search-providers.ts` | `SearchProviderFieldSpec`, `searchProviderFields` |
| `web/components/settings/shared.tsx` | `fieldControlClass`, `inputClass`, `nativeSelectClass`, `selectClass`, `selectOptionClass`, `subPanelClass`, `stringifyExtraHeaders`, `statusDotClass`, `StatusStripDivider`, `formatContextWindowSource`, `formatContextWindowUpdatedAt`, `activeProfileDetail`, `activeModelDetail`, `labelClass`, `SettingRow`, `SettingSection`, `SettingsPageHeader` |

## Interface

- web/components/settings/AddProviderPanel.tsx: `[web/components/settings/AddProviderPanel.tsx:ProviderCatalogOption]`; `[web/components/settings/AddProviderPanel.tsx:CustomProviderInput]`; `[web/components/settings/AddProviderPanel.tsx:ProviderProtocol]` — `ProviderProtocol({ value, onChange, allowAuto = true, formats, }: { value: ApiFormat onChange: (value: ApiFormat) => void allowAuto?: boolean formats?: readonly string[] })`; `[web/components/settings/AddProviderPanel.tsx:AddProviderPanel]` — `AddProviderPanel({ options, vendor, onVendor, onCreate, onCancel, }: { options: ProviderCatalogOption[] vendor: string onVendor: (value: string) => void onCreate: (custom?: CustomProviderInput) => void onCancel: () => void })`.
- web/components/settings/AgentSetupHelp.tsx: `[web/components/settings/AgentSetupHelp.tsx:AgentSetupHelp]` (default export) — `AgentSetupHelp()`.
- web/components/settings/ChatResponseTimeoutSection.tsx: `[web/components/settings/ChatResponseTimeoutSection.tsx:ChatResponseTimeoutSection]` (default export) — `ChatResponseTimeoutSection()`.
- web/components/settings/CodeBuddyAuthCard.tsx: `[web/components/settings/CodeBuddyAuthCard.tsx:CodeBuddyAuthCard]` — `CodeBuddyAuthCard()`.
- web/components/settings/CodexOAuthCard.tsx: `[web/components/settings/CodexOAuthCard.tsx:CodexOAuthCard]` — `CodexOAuthCard()`.
- web/components/settings/ConnectionsEditor.tsx: `[web/components/settings/ConnectionsEditor.tsx:ConnectionsEditor]` — `ConnectionsEditor()`.
- web/components/settings/DimensionField.tsx: `[web/components/settings/DimensionField.tsx:DimensionField]` — `DimensionField({ activeModel, activeBinding, capabilities, embeddingDefaultDim, inputClass, onChangeDimension, }: { activeModel: CatalogModel; activeBinding?: string; capabilities: EmbeddingCapabilities | null; embeddingDefaultDim: (binding?: string) => string; inputClass: string; onChangeDimension: (value: string) => void; })`.
- web/components/settings/EmbeddingModelUsage.tsx: `[web/components/settings/EmbeddingModelUsage.tsx:EmbeddingModelUsage]` (default export) — `EmbeddingModelUsage({ profileId, modelId, }: { profileId: string; modelId: string; })`.
- web/components/settings/MemoryUsageItem.tsx: `[web/components/settings/MemoryUsageItem.tsx:MemoryUsageItem]` (default export) — `MemoryUsageItem()`.
- web/components/settings/MinerUEngineSettings.tsx: `[web/components/settings/MinerUEngineSettings.tsx:MinerUEngineSettings]` — `MinerUEngineSettings()`.
- web/components/settings/ModelCapabilityFields.tsx: `[web/components/settings/ModelCapabilityFields.tsx:ModelCapabilityFields]` — `ModelCapabilityFields({ binding, model, reasoningKnown, onChange, }: { binding: string | undefined; model: CatalogModel; reasoningKnown: boolean; onChange: (key: ModelCapabilityKey, value: boolean | null) => void; })`.
- web/components/settings/ModelCards.tsx: `[web/components/settings/ModelCards.tsx:SectionHead]` — `SectionHead({ title, action, }: { title: string; action?: React.ReactNode; })`; `[web/components/settings/ModelCards.tsx:CardAction]` — `CardAction({ onClick, disabled, children, }: { onClick: () => void; disabled?: boolean; children: React.ReactNode; })`; `[web/components/settings/ModelCards.tsx:CardGrid]` — `CardGrid({ children }: { children: React.ReactNode })`; `[web/components/settings/ModelCards.tsx:AddCard]` — `AddCard({ label, onClick, }: { label: string; onClick: () => void; })`; `[web/components/settings/ModelCards.tsx:UseRow]` — `UseRow({ inUse, onUse, detail, selectLabel, selectedLabel, }: { inUse: boolean; selectLabel?: string; selectedLabel?: string; onUse: () => void; detail?: string; })`; `[web/components/settings/ModelCards.tsx:ProfileCard]` — `ProfileCard({ profile, service, inUse, open, renaming, renameValue, onRenameChange, onRenameCommit, onRenameCancel, onRenameStart, onOpen, onUse, }: { profile: CatalogProfile; service: ServiceName; inUse: boolean; /** Whether this provider's connection fields and models are expanded. */ open: boolean; renaming: boolean; renameValue: string; onRenameChange: (value: string) => void; onRenameCommit: () => void; onRenameCancel: () => void; onRenameStart: () => void; onOpen: () => void; onUse: () => void; })`; `[web/components/settings/ModelCards.tsx:ModelCard]`.
- web/components/settings/ModelTestPanel.tsx: `[web/components/settings/ModelTestPanel.tsx:ModelTestPanel]` — `ModelTestPanel({ service, profile, model, }: { service: ServiceName profile: CatalogProfile model?: CatalogModel | null })`.
- web/components/settings/ModelsWorkspace.tsx: `[web/components/settings/ModelsWorkspace.tsx:ModelsWorkspace]` — `ModelsWorkspace({ page, initialService, }: { page: ModelPage; initialService?: ServiceName; })`.
- web/components/settings/ProviderModelDiscovery.tsx: `[web/components/settings/ProviderModelDiscovery.tsx:ProviderProbeInput]`; `[web/components/settings/ProviderModelDiscovery.tsx:ProviderModelDiscovery]` — `ProviderModelDiscovery(props: DiscoveryProps)`.
- web/components/settings/ProviderServices.tsx: `[web/components/settings/ProviderServices.tsx:ProviderServices]` — `ProviderServices({ source, onChange, }: { source: ProviderSource onChange: (value: ProviderServiceOverrides) => void })`.
- web/components/settings/ProvidersWorkspace.tsx: `[web/components/settings/ProvidersWorkspace.tsx:ProvidersWorkspace]` — `ProvidersWorkspace()`.
- web/components/settings/RegistryControls.tsx: `[web/components/settings/RegistryControls.tsx:registryButton]`; `[web/components/settings/RegistryControls.tsx:registryDanger]`; `[web/components/settings/RegistryControls.tsx:registryPrimary]`; `[web/components/settings/RegistryControls.tsx:EditableRegistryName]` — `EditableRegistryName({ name, onChange, label, }: { name: string; onChange: (value: string) => void; label: string; })`; `[web/components/settings/RegistryControls.tsx:RegistryProbe]` — `RegistryProbe({ input, discovery, onResult, listing = false, hints = [], showCapabilities = true, }: { input: ProviderProbeInput; discovery?: Discovery; onResult: (result: Discovery) => void; listing?: boolean; hints?: string[]; showCapabilities?: boolean; })`; `[web/components/settings/RegistryControls.tsx:RegistryField]` — `RegistryField({ label, value, onChange, placeholder, type = "text", disabled = false, }: { label: string; value: string; onChange: (value: string) => void; placeholder?: string; type?: string; disabled?: boolean; })`; `[web/components/settings/RegistryControls.tsx:RegistryModelIdField]` — `RegistryModelIdField({ label, value, options, onChange, placeholder, disabled = false, }: { label: string; value: string; options: string[]; onChange: (value: string) => void; placeholder?: string; disabled?: boolean; })`.
- web/components/settings/ServiceConfigEditor.tsx: `[web/components/settings/ServiceConfigEditor.tsx:ServiceConfigEditor]` — `ServiceConfigEditor({ service, profileId, embedded = false, }: { service: ServiceName; profileId?: string; embedded?: boolean; })`.
- web/components/settings/ServicePreviewPanel.tsx: `[web/components/settings/ServicePreviewPanel.tsx:ServicePreviewPanel]` — `ServicePreviewPanel(props: Props)`.
- web/components/settings/SettingsLoadStatusBanner.tsx: `[web/components/settings/SettingsLoadStatusBanner.tsx:SettingsLoadStatusBanner]` — `SettingsLoadStatusBanner()`.
- web/components/settings/SettingsMain.tsx: `[web/components/settings/SettingsMain.tsx:SettingsMain]` (default export) — `SettingsMain({ children }: { children: React.ReactNode })`.
- web/components/settings/SettingsNav.tsx: `[web/components/settings/SettingsNav.tsx:SettingsNav]` (default export) — `SettingsNav({ onNavigate }: { onNavigate?: () => void })`.
- web/components/settings/SettingsOverview.tsx: `[web/components/settings/SettingsOverview.tsx:SettingsOverview]` (default export) — `SettingsOverview()`.
- web/components/settings/SettingsPageContent.tsx: `[web/components/settings/SettingsPageContent.tsx:SettingsPageContent]` (default export) — `SettingsPageContent({ section }: { section: string })`.
- web/components/settings/SettingsPresetsPanel.tsx: `[web/components/settings/SettingsPresetsPanel.tsx:SettingsPresetsPanel]` (default export) — `SettingsPresetsPanel({ enabled }: { enabled: boolean })`.
- web/components/settings/SettingsReadinessPanel.tsx: `[web/components/settings/SettingsReadinessPanel.tsx:SettingsReadinessPanel]` (default export) — `SettingsReadinessPanel({ enabled, }: { enabled: boolean; })`.
- web/components/settings/SettingsReturnTracker.tsx: `[web/components/settings/SettingsReturnTracker.tsx:SETTINGS_RETURN_KEY]`; `[web/components/settings/SettingsReturnTracker.tsx:SettingsReturnTracker]` (default export) — `SettingsReturnTracker()`.
- web/components/settings/SettingsRuntimePage.tsx: `[web/components/settings/SettingsRuntimePage.tsx:SettingsRuntimePage]` (default export) — `SettingsRuntimePage()`.
- web/components/settings/SettingsStatusPanel.tsx: `[web/components/settings/SettingsStatusPanel.tsx:SettingsStatusPanel]` (default export) — `SettingsStatusPanel()`.
- web/components/settings/SettingsToolbar.tsx: `[web/components/settings/SettingsToolbar.tsx:SettingsToolbar]` — `SettingsToolbar()`.
- web/components/settings/SettingsTourOverlay.tsx: `[web/components/settings/SettingsTourOverlay.tsx:SettingsTourOverlay]` — `SettingsTourOverlay()`.
- web/components/settings/SubagentSettingsEditor.tsx: `[web/components/settings/SubagentSettingsEditor.tsx:SubagentSettingsEditor]` — `SubagentSettingsEditor({ kind }: { kind: string })`.
- web/components/settings/TaskModelsEditor.tsx: `[web/components/settings/TaskModelsEditor.tsx:TaskModelsEditor]` — `TaskModelsEditor()`.
- web/components/settings/TaskModelsWorkspace.tsx: `[web/components/settings/TaskModelsWorkspace.tsx:TaskModelsWorkspace]` — `TaskModelsWorkspace()`.
- web/components/settings/ThemePreviewCard.tsx: `[web/components/settings/ThemePreviewCard.tsx:ThemePreviewCard]` — `ThemePreviewCard({ theme, label, selected, onSelect, }: { theme: Theme; label: string; selected: boolean; onSelect: (theme: Theme) => void; })`.
- web/components/settings/Toggle.tsx: `[web/components/settings/Toggle.tsx:Toggle]` — `Toggle({ checked, onChange, disabled, }: { checked: boolean; onChange: (next: boolean) => void; disabled?: boolean; })`.
- web/components/settings/VoiceDiscoveryField.tsx: `[web/components/settings/VoiceDiscoveryField.tsx:VoiceDiscoveryField]` — `VoiceDiscoveryField({ profileId, modelId, value, update, disabled, }: { profileId: string modelId: string value: string update: (value: string) => void disabled: boolean })`.
- web/components/settings/VoiceModelFields.tsx: `[web/components/settings/VoiceModelFields.tsx:VoiceModelFields]` — `VoiceModelFields({ service, provider, model, options, preset, update, disabled, }: { service: 'tts' | 'stt' provider: string model: CatalogModel options?: VoiceOptions preset?: VoiceModelOption update: (field: keyof CatalogModel, value: string) => void disabled: boolean })`.
- web/components/settings/VoicePreviewPanel.tsx: `[web/components/settings/VoicePreviewPanel.tsx:VoicePreviewPanel]` — `VoicePreviewPanel({ profileId, modelId, maxChars = 500, }: { profileId: string modelId: string maxChars?: number })`.
- web/components/settings/WorkspaceShell.tsx: `[web/components/settings/WorkspaceShell.tsx:workspaceCardClass]` — `workspaceCardClass(active: boolean): string`; `[web/components/settings/WorkspaceShell.tsx:WorkspaceSplit]` — `WorkspaceSplit({ rail, detail, }: { rail: ReactNode; detail: ReactNode; })`; `[web/components/settings/WorkspaceShell.tsx:WorkspaceRail]` — `WorkspaceRail({ action, search, filter, children, empty, }: { action?: ReactNode; search: { label: string; value: string; onChange: (value: string) => void; placeholder: string; }; filter?: ReactNode; children: ReactNode; /** Shown in place of the list when it has nothing to show. */ empty?: ReactNode; })`; `[web/components/settings/WorkspaceShell.tsx:WorkspaceDetailEmpty]` — `WorkspaceDetailEmpty({ icon, title, hint, }: { icon: ReactNode; title: string; hint?: string; })`; `[web/components/settings/WorkspaceShell.tsx:WorkspaceFieldGroup]` — `WorkspaceFieldGroup({ title, action, children, className = "", }: { title: string; action?: ReactNode; children: ReactNode; className?: string; })`.
- web/components/settings/codex-profile.ts: `[web/components/settings/codex-profile.ts:CODEX_MANAGED_BY]`; `[web/components/settings/codex-profile.ts:isManagedCodexProfile]` — `isManagedCodexProfile(profile: Pick<CatalogProfile, "managed_by"> | null | undefined): boolean`; `[web/components/settings/codex-profile.ts:isBoundManagedCodexProfile]` — `isBoundManagedCodexProfile(profile: | Pick<CatalogProfile, "managed_by" | "codex_account_binding"> | null | undefined): boolean`; `[web/components/settings/codex-profile.ts:isCodexOAuthProfile]` — `isCodexOAuthProfile(service: ServiceName, providerValue: string, providerOption: Pick<ProviderOption, "auth_mode"> | undefined, profile: Pick<CatalogProfile, "managed_by"> | null | undefined): boolean`.
- web/components/settings/profile-naming.ts: `[web/components/settings/profile-naming.ts:nextProfileName]` — `nextProfileName(currentName: string, previousProviderLabel: string, nextProviderLabel: string): string`.
- web/components/settings/search-providers.ts: `[web/components/settings/search-providers.ts:SearchProviderFieldSpec]`; `[web/components/settings/search-providers.ts:searchProviderFields]` — `searchProviderFields(provider: string | null | undefined, option?: ProviderOption | null): SearchProviderFieldSpec`.
- web/components/settings/shared.tsx: `[web/components/settings/shared.tsx:fieldControlClass]`; `[web/components/settings/shared.tsx:inputClass]`; `[web/components/settings/shared.tsx:nativeSelectClass]`; `[web/components/settings/shared.tsx:selectClass]`; `[web/components/settings/shared.tsx:selectOptionClass]`; `[web/components/settings/shared.tsx:subPanelClass]`; `[web/components/settings/shared.tsx:stringifyExtraHeaders]` — `stringifyExtraHeaders(value: CatalogProfile["extra_headers"]): string`; `[web/components/settings/shared.tsx:statusDotClass]` — `statusDotClass(configured: boolean, hasError: boolean): string`; `[web/components/settings/shared.tsx:StatusStripDivider]` — `StatusStripDivider()`; `[web/components/settings/shared.tsx:formatContextWindowSource]` — `formatContextWindowSource(source: string | undefined, t: (key: string) => string): string`; `[web/components/settings/shared.tsx:formatContextWindowUpdatedAt]` — `formatContextWindowUpdatedAt(value: string | undefined, language: AppLanguage): string`; `[web/components/settings/shared.tsx:activeProfileDetail]` — `activeProfileDetail(profile: CatalogProfile | null, service: ServiceName, t: (key: string) => string): string`; `[web/components/settings/shared.tsx:activeModelDetail]` — `activeModelDetail(profile: CatalogProfile | null, model: { model?: string; name?: string } | null, service: ServiceName, t: (key: string) => string): string`; `[web/components/settings/shared.tsx:labelClass]` — `labelClass(size: "sm" | "md" | "lg", language: AppLanguage): string`; `[web/components/settings/shared.tsx:SettingRow]` — `SettingRow({ title, description, control, }: { title: string; description?: string; control: React.ReactNode; })`; `[web/components/settings/shared.tsx:SettingSection]` — `SettingSection({ title, description, children, }: { title: string; description?: string; children: React.ReactNode; })`; `[web/components/settings/shared.tsx:SettingsPageHeader]` — `SettingsPageHeader({ title, description, actions, }: { title: string; description?: string; // The page's primary action belongs on the title row. Workspace pages used to // repeat a second description line just to have somewhere to hang the button, // which left a dead band between the heading and the content. actions?: React.ReactNode; })`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/agents/agent-icons.tsx`, `web/components/common/Modal.tsx`, `web/components/common/ProviderIcon.tsx`, `web/components/layout/FeaturePage.tsx`, `web/components/ui/Button.tsx`, `web/components/ui/ConfirmDialog.tsx`, `web/context/app-shell-storage.ts`, `web/features/knowledge/api/engines.ts`, `web/features/knowledge/model/types.ts`, `web/features/runtime-status/index.ts`, `web/features/settings/navigation/SettingsAccessProvider.tsx`, `web/features/settings/navigation/settings-nav.ts`, `web/features/settings/navigation/settings-pages.ts`, `web/features/settings/navigation/settings-scroll.ts`, `web/features/settings/store/SettingsStore.tsx`, `web/features/settings/store/index.ts`, `web/features/settings/store/useStagedSettings.ts`, `web/hooks/use-outside-click.ts`, `web/i18n/init.ts`, `web/lib/api.ts`, `web/lib/clipboard.ts`, `web/lib/codebuddy-auth.ts`, `web/lib/codex-oauth.ts`, `web/lib/datetime.ts`, `web/lib/llm-options.ts`, `web/lib/model-catalog-types.ts`, `web/lib/model-settings.ts`, `web/lib/provider-branding.ts`, `web/lib/provider-registry.ts`, `web/lib/random-uuid.ts`, `web/lib/reasoning-effort.ts`, `web/lib/settings-presets.ts`, `web/lib/settings-readiness.ts`, `web/lib/subagents-api.ts`, `web/lib/voice-settings.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(settings)/settings/[section]/page.tsx`, `web/app/(settings)/settings/layout.tsx`, `web/app/layout.tsx`, `web/components/workspaces/WorkspaceInstructionsField.tsx`, `web/features/settings/sections/AboutSettingsSection.tsx`, `web/features/settings/sections/AppearanceSettingsSection.tsx`, `web/features/settings/sections/ArchivedChatsSettingsSection.tsx`, `web/features/settings/sections/AttachmentsSettingsSection.tsx`, `web/features/settings/sections/CapabilitiesSettingsSection.tsx`, `web/features/settings/sections/DocumentParsingSettingsSection.tsx`, `web/features/settings/sections/ImageDescriptionModelSetting.tsx`, `web/features/settings/sections/MemorySettingsSection.tsx`, `web/features/settings/sections/NetworkSettingsSection.tsx`, `web/features/settings/sections/StartersSettingsSection.tsx`, `web/features/settings/sections/ToolsSettingsSection.tsx`, `web/features/settings/sections/UsageSettingsSection.tsx`, `web/features/settings/sections/VideoLearningSettingsSection.tsx`, `web/features/settings/sections/WorkspaceSettingsSection.tsx`, `web/features/settings/sections/models/ConnectionsSettingsSection.tsx`, `web/features/settings/sections/models/EmbeddingSettingsSection.tsx`, `web/features/settings/sections/models/ImageSettingsSection.tsx`, `web/features/settings/sections/models/LlmSettingsSection.tsx`, `web/features/settings/sections/models/MultimodalSettingsSection.tsx`, `web/features/settings/sections/models/SearchSettingsSection.tsx`, `web/features/settings/sections/models/SttSettingsSection.tsx`, `web/features/settings/sections/models/TaskModelsSettingsSection.tsx`, `web/features/settings/sections/models/TtsSettingsSection.tsx`, `web/features/settings/sections/models/VideoSettingsSection.tsx`, `web/features/settings/sections/models/VoiceSettingsSection.tsx`.

## Invariants

- The subagent settings editor shows the shared-server reason and disables local model sync when catalog discovery reports `blocked_reason: shared_server`.

- `[web/components/settings/SettingsReturnTracker.tsx:SettingsReturnTracker]` skips settings/login/register paths and stores pathname+query+fragment for other pages; failure to access browser storage is tolerated.

- `[web/components/settings/ChatResponseTimeoutSection.tsx:ChatResponseTimeoutSection]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.
- `[web/components/settings/ChatResponseTimeoutSection.tsx:ChatResponseTimeoutSection]` has an explicit failure branch: `throw new Error(t("Failed to save."));`.
- `[web/components/settings/ChatResponseTimeoutSection.tsx:ChatResponseTimeoutSection]` has an explicit failure branch: `throw err;`.
- `[web/components/settings/MinerUEngineSettings.tsx:MinerUEngineSettings]` has an explicit failure branch: `throw new Error( "detail" in data && data.detail ? data.detail : t("Failed to load MinerU settings."), );`.
- `[web/components/settings/MinerUEngineSettings.tsx:MinerUEngineSettings]` has an explicit failure branch: `throw new Error(data.detail || t("Connection test failed."));`.
- `[web/components/settings/ProviderModelDiscovery.tsx:DiscoveryForm]` has an explicit failure branch: `throw new Error( typeof payload.detail === "string" ? payload.detail : t("Could not reach provider."), );`.
- `[web/components/settings/ServiceConfigEditor.tsx:ServiceConfigEditor]` has an explicit failure branch: `throw new Error(payload.detail || 'HTTP ${response.status}');`.
- `[web/components/settings/ServiceConfigEditor.tsx:ServiceConfigEditor]` has an explicit failure branch: `throw new Error(t("No models returned"));`.
- `[web/components/settings/ServicePreviewPanel.tsx:Preview]` has an explicit failure branch: `throw new Error('request')`.
- `[web/components/settings/ServicePreviewPanel.tsx:Preview]` has an explicit failure branch: `throw new Error('size')`.
- `[web/components/settings/ServicePreviewPanel.tsx:Preview]` has an explicit failure branch: `throw new Error('incomplete')`.
- `[web/components/settings/VoiceDiscoveryField.tsx:VoiceLookup]` has an explicit failure branch: `throw new Error('Voice lookup failed')`.
- `[web/components/settings/VoiceDiscoveryField.tsx:VoiceLookup]` has an explicit failure branch: `throw new Error('Invalid voice response')`.
- `[web/components/settings/VoicePreviewPanel.tsx:PreviewRequest]` has an explicit failure branch: `throw new Error( typeof payload.detail === 'string' && payload.detail.trim() ? payload.detail : t('Voice preview failed (HTTP {{status}}).', { status: response.status }) )`.
- `[web/components/settings/VoicePreviewPanel.tsx:PreviewRequest]` has an explicit failure branch: `throw new Error('The provider returned no playable audio.')`.

## Side Effects

- `[web/components/settings/CodexOAuthCard.tsx:CodexOAuthCard]` reads provider login status and uses a monotonically increasing status-request sequence plus effect cancellation predicates to discard stale responses. Pending operations poll every1s using pollTick, including after a failed status request. Terminal operation status clears callback/login state. Sign-in/logout/model refresh invalidates model-option caches even when catalog reload is deferred because hasUnsavedChanges; otherwise reloadSettings refreshes the catalog, with completed-operation IDs guarding repeated synchronization. Cleanup invalidates status generations/clears polling timers; it does not claim to abort every underlying HTTP request. Popup/browser navigation and login actions remain explicit user-triggered effects.
- `[web/components/settings/CodeBuddyAuthCard.tsx:CodeBuddyAuthCard]` independently polls through a1s interval while shouldPollCodeBuddyAuth permits it and clears that interval on effect cleanup; it does not share Codex's generation/pollTick implementation.

- It writes session-only `deeptutor:settings-return` through browserStorage; it does not mutate persisted backend settings.

- `web/components/settings/ChatResponseTimeoutSection.tsx`: explicit calls to `apiFetch`.
- `web/components/settings/CodeBuddyAuthCard.tsx`: explicit calls to `window.open`, `popup?.close`.
- `web/components/settings/CodexOAuthCard.tsx`: explicit calls to `window.open`, `authWindow?.close`.
- `web/components/settings/MemoryUsageItem.tsx`: explicit calls to `apiFetch`, `setTimeout`, `document.addEventListener`, `document.removeEventListener`.
- `web/components/settings/MinerUEngineSettings.tsx`: explicit calls to `apiFetch`, `setInterval`.
- `web/components/settings/ModelCapabilityFields.tsx`: explicit calls to `apiFetch`.
- `web/components/settings/ModelsWorkspace.tsx`: explicit calls to `requestAnimationFrame`.
- `web/components/settings/ProviderModelDiscovery.tsx`: explicit calls to `apiFetch`.
- `web/components/settings/ProvidersWorkspace.tsx`: explicit calls to `requestAnimationFrame`.
- `web/components/settings/RegistryControls.tsx`: explicit calls to `setTimeout`, `apiFetch`.
- `web/components/settings/ServiceConfigEditor.tsx`: explicit calls to `apiFetch`.
- `web/components/settings/ServicePreviewPanel.tsx`: explicit calls to `URL.revokeObjectURL`, `URL.createObjectURL`, `setTimeout`, `apiFetch`.
- `web/components/settings/SettingsMain.tsx`: explicit calls to `browserStorage.readRaw`, `router.push`.
- `web/components/settings/SettingsPageContent.tsx`: explicit calls to `router.replace`.
- `web/components/settings/SettingsReturnTracker.tsx`: explicit calls to `browserStorage.writeRaw`.
- `web/components/settings/SettingsTourOverlay.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.
- `web/components/settings/VoiceDiscoveryField.tsx`: explicit calls to `setTimeout`, `apiFetch`.
- `web/components/settings/VoicePreviewPanel.tsx`: explicit calls to `URL.revokeObjectURL`, `setTimeout`, `apiFetch`, `URL.createObjectURL`.
- `web/components/settings/WorkspaceShell.tsx`: explicit calls to `requestAnimationFrame`, `target.addEventListener`, `window.addEventListener`, `cancelAnimationFrame`, `target.removeEventListener`, `window.removeEventListener`, `query.addEventListener`, `query.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

## Companion Settings slot delta — 2026-11-12 (C2 / A6)

`SettingsMain({children, floating?: ReactNode})` accepts an optional presentation slot in its existing fixed Settings shell. The nested Settings layout supplies the single handoff-mode `CompanionHost`, below the existing Settings provider ordering and inside the outer group's unchanged `CapabilityGate`. Settings receives no AppShell, chat adapter or additional runtime/provider. The group layout itself has no host mount.

The slot is a separate shrinking-disabled row after `SettingsToolbar` in the shell's own flex flow, with bottom safe-area padding. The content scroller keeps the remaining height, and the toolbar can wrap independently. A missing slot adds no wrapper or spacing; a supplied host that renders null leaves an `empty:hidden` row with no painted rail. A ReactNode alone conveys no eligibility. SettingsMain immediately unmounts the slot while its mobile sections modal or leave-confirmation modal is active; an unmounted pending handoff cannot navigate later. Closing those modals may restore a freshly eligible launcher, with its prior dialog closed. Existing Settings modal focus behavior, refs, section changes, validated return navigation and save/apply/discard behavior are retained.

The companion remains handoff-only: Open conversation explicitly navigates to the scoped chat presentation hint, with no session/draft/media payload, provider call or setting mutation. C2 component tests compose the actual group, nested layout and SettingsMain with controlled access/store inputs, exercise both owned modals and no-slot behavior, and run existing Settings draft/toolbar regressions. C6 still owns actual desktop/mobile nonoverlap checks for clean/toast and unsaved/saved wrapping toolbar variants, safe areas, short viewport and focus visibility. DOM assertions alone do not qualify that geometry.

### C2 review fix 1 — 2026-11-12

The companion does not infer section permission from a `/settings` prefix. It waits for the existing SettingsAccessProvider to resolve, checks the actual section against native `visibleSettingsPages` / `resolveSettingsKey`, and requires the same visibility from its fresh runtime auth read via `settingsAccessFromAuthStatus`. Ordinary accounts on admin-only Attachments, unknown sections and unresolved owners have no launcher even with a valid chat grant. An eligible admin counterpart and permitted ordinary sections remain eligible. Exact `/settings/progress` is utility-owned and does not acquire this standalone Settings owner. The page's visibility owner, providers, toolbar and unavailable/pending presentation are unchanged; integration tests now use the real SettingsAccessProvider and visibility predicates. Native Settings-owned modals still synchronously unmount the slot, while the host's foreign-modal guard additionally retires a pending presentation operation and preserves the other dialog's focus.

