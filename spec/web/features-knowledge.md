# Web features-knowledge

## Overview

Knowledge HTTP client, grouped API/type facades and engine settings forms; catalog/files/folders/sources modules re-export focused portions of the owning client.

## Key files

This contract owns 12 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/knowledge/api/catalog.ts` | Re-export facade |
| `web/features/knowledge/api/client.ts` | `EmbeddingModelSelection`, `EmbeddingUsage`, `getEmbeddingUsage`, `IndexingLLMSelection`, `KnowledgeBaseSummary`, `RagProviderSummary`, `PageIndexConfig`, `ImaAccountConfig`, `LlamaIndexConfig`, `GraphRagConfig`, `LightRagRoleModel`, `LightRagRoleModels`, `LightRagIndexingSelection`, `LightRagConfig`, `LightRagServerConfig`, `PreflightCheck`, `EnginePreflight`, `ModelOption`, `ModelKindOptions`, `GraphRagModelCompatibility`, `ModelOptionsByKind`, `KnowledgeUploadPolicy`, `KnowledgeBaseFile`, `listKnowledgeBases`, `listRagProviders`, `getKnowledgeUploadPolicy`, `invalidateKnowledgeCaches`, `getPageIndexConfig`, `updatePageIndexConfig`, `getImaConfig`, `updateImaConfig`, `getLlamaIndexConfig`, `updateLlamaIndexConfig`, `getGraphRagConfig`, `updateGraphRagConfig`, `getLightRagModelOptions`, `getLightRagConfig`, `updateLightRagConfig`, `getLightRagServerConfig`, `updateLightRagServerConfig`, `getEnginePreflight`, `getEngineModelOptions`, `testGraphRagModelCompatibility`, `setEngineActiveModel`, `updateRagProviderMode`, `listKnowledgeBaseFiles`, `knowledgeBaseFilePath`, `knowledgeBaseFilePreviewTextPath`, `KnowledgeTaskResponse`, `readErrorDetail`, `createKnowledgeBase`, `KiwixArticle`, `KiwixArchive`, `listKiwixArchives`, `probeKiwix`, `connectKiwix`, `searchKiwixArticles`, `importKiwixArticle`, `connectObsidianVault`, `connectMarginNote4Library`, `LinkedFolderProbe`, `LinkedFolderInfo`, `SyncFolderResponse`, `probeLinkedFolder`, `connectLinkedFolder`, `listLinkedFolders`, `linkFolder`, `unlinkFolder`, `syncLinkedFolder`, `LightRagServerProbe`, `WeKnoraProbe`, `ImaKnowledgeBasePage`, `ImaProbe`, `listImaKnowledgeBases`, `probeImaKnowledgeBase`, `connectImaKnowledgeBase`, `probeLightRagServer`, `connectLightRagServer`, `probeWeKnora`, `connectWeKnora`, `uploadKnowledgeBaseFiles`, `createKbFolder`, `moveKbFile`, `deleteKbFile`, `setDefaultKnowledgeBase`, `LightRagRebuildConfig`, `getReindexConfig`, `reindexKnowledgeBase`, `retryKnowledgeBase`, `deleteKnowledgeBase`, `GitHubSource`, `AddGitHubSourcePayload`, `GitHubSyncResult`, `listGitHubSources`, `addGitHubSource`, `removeGitHubSource`, `syncGitHubSources`, `BilingualPairing`, `WebSource`, `AddWebSourcePayload`, `WebSyncSourceResult`, `WebSyncResult`, `WebSourceSyncJob`, `WebSourceSchedulePayload`, `listWebSources`, `listWebSourcePairings`, `addWebSource`, `removeWebSource`, `listWebSourceSyncJobs`, `updateWebSourceSchedule`, `cancelWebSourceSync`, `retryWebSourceSync`, `syncWebSources` |
| `web/features/knowledge/api/engines.ts` | Re-export facade |
| `web/features/knowledge/api/files.ts` | Re-export facade |
| `web/features/knowledge/api/folders.ts` | Re-export facade |
| `web/features/knowledge/api/sources.ts` | Re-export facade |
| `web/features/knowledge/components/engines/EngineDetail.tsx` | `EngineDetailProps`, `LlamaIndexForm`, `ImaForm`, `GraphRagForm`, `LightRagForm`, `LightRagModelsForm`, `EngineDetail` |
| `web/features/knowledge/components/engines/GraphRagForm.tsx` | Re-export facade |
| `web/features/knowledge/components/engines/ImaForm.tsx` | Re-export facade |
| `web/features/knowledge/components/engines/LightRagForm.tsx` | Re-export facade |
| `web/features/knowledge/components/engines/LlamaIndexForm.tsx` | Re-export facade |
| `web/features/knowledge/model/types.ts` | Re-export facade |

## Interface

- `web/features/knowledge/api/catalog.ts` forwards `export {
   connectImaKnowledgeBase,
   connectKiwix,
   connectLinkedFolder,
   connectMarginNote4Library,
   connectObsidianVault,
   connectWeKnora,
   createKnowledgeBase,
   deleteKnowledgeBase,
   getKnowledgeUploadPolicy,
   invalidateKnowledgeCaches,
   listImaKnowledgeBases,
   listKnowledgeBases,
   listRagProviders,
   probeImaKnowledgeBase,
   probeKiwix,
   probeLinkedFolder,
   probeWeKnora,
   readErrorDetail,
   reindexKnowledgeBase,
   getReindexConfig,
   type LightRagRebuildConfig,
   retryKnowledgeBase,
   searchKiwixArticles,
   importKiwixArticle,
   listKiwixArchives,
   setDefaultKnowledgeBase,
 } from "./client";`; `export type {
   IndexingLLMSelection,
   LightRagIndexingSelection,
   ImaKnowledgeBasePage,
   ImaProbe,
   KnowledgeBaseSummary,
   KnowledgeTaskResponse,
   KnowledgeUploadPolicy,
   LinkedFolderProbe,
   RagProviderSummary,
   WeKnoraProbe,
 } from "../model/types";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/api/client.ts:connectImaKnowledgeBase]`, `[web/features/knowledge/api/client.ts:connectKiwix]`, `[web/features/knowledge/api/client.ts:connectLinkedFolder]`, `[web/features/knowledge/api/client.ts:connectMarginNote4Library]`, `[web/features/knowledge/api/client.ts:connectObsidianVault]`, `[web/features/knowledge/api/client.ts:connectWeKnora]`, `[web/features/knowledge/api/client.ts:createKnowledgeBase]`, `[web/features/knowledge/api/client.ts:deleteKnowledgeBase]`, `[web/features/knowledge/api/client.ts:getKnowledgeUploadPolicy]`, `[web/features/knowledge/api/client.ts:invalidateKnowledgeCaches]`, `[web/features/knowledge/api/client.ts:listImaKnowledgeBases]`, `[web/features/knowledge/api/client.ts:listKnowledgeBases]`, `[web/features/knowledge/api/client.ts:listRagProviders]`, `[web/features/knowledge/api/client.ts:probeImaKnowledgeBase]`, `[web/features/knowledge/api/client.ts:probeKiwix]`, `[web/features/knowledge/api/client.ts:probeLinkedFolder]`, `[web/features/knowledge/api/client.ts:probeWeKnora]`, `[web/features/knowledge/api/client.ts:readErrorDetail]`, `[web/features/knowledge/api/client.ts:reindexKnowledgeBase]`, `[web/features/knowledge/api/client.ts:getReindexConfig]`, `[web/features/knowledge/api/client.ts:LightRagRebuildConfig]`, `[web/features/knowledge/api/client.ts:retryKnowledgeBase]`, `[web/features/knowledge/api/client.ts:searchKiwixArticles]`, `[web/features/knowledge/api/client.ts:importKiwixArticle]`, `[web/features/knowledge/api/client.ts:listKiwixArchives]`, `[web/features/knowledge/api/client.ts:setDefaultKnowledgeBase]`, `[web/features/knowledge/api/client.ts:IndexingLLMSelection]`, `[web/features/knowledge/api/client.ts:LightRagIndexingSelection]`, `[web/features/knowledge/api/client.ts:ImaKnowledgeBasePage]`, `[web/features/knowledge/api/client.ts:ImaProbe]`, `[web/features/knowledge/api/client.ts:KnowledgeBaseSummary]`, `[web/features/knowledge/api/client.ts:KnowledgeTaskResponse]`, `[web/features/knowledge/api/client.ts:KnowledgeUploadPolicy]`, `[web/features/knowledge/api/client.ts:LinkedFolderProbe]`, `[web/features/knowledge/api/client.ts:RagProviderSummary]`, `[web/features/knowledge/api/client.ts:WeKnoraProbe]`.
- web/features/knowledge/api/client.ts: `[web/features/knowledge/api/client.ts:EmbeddingModelSelection]`; `[web/features/knowledge/api/client.ts:EmbeddingUsage]`; `[web/features/knowledge/api/client.ts:getEmbeddingUsage]` — `getEmbeddingUsage(): Promise<EmbeddingUsage[]>`; `[web/features/knowledge/api/client.ts:IndexingLLMSelection]`; `[web/features/knowledge/api/client.ts:KnowledgeBaseSummary]`; `[web/features/knowledge/api/client.ts:RagProviderSummary]`; `[web/features/knowledge/api/client.ts:PageIndexConfig]`; `[web/features/knowledge/api/client.ts:ImaAccountConfig]`; `[web/features/knowledge/api/client.ts:LlamaIndexConfig]`; `[web/features/knowledge/api/client.ts:GraphRagConfig]`; `[web/features/knowledge/api/client.ts:LightRagRoleModel]`; `[web/features/knowledge/api/client.ts:LightRagRoleModels]`; `[web/features/knowledge/api/client.ts:LightRagIndexingSelection]`; `[web/features/knowledge/api/client.ts:LightRagConfig]`; `[web/features/knowledge/api/client.ts:LightRagServerConfig]`; `[web/features/knowledge/api/client.ts:PreflightCheck]`; `[web/features/knowledge/api/client.ts:EnginePreflight]`; `[web/features/knowledge/api/client.ts:ModelOption]`; `[web/features/knowledge/api/client.ts:ModelKindOptions]`; `[web/features/knowledge/api/client.ts:GraphRagModelCompatibility]`; `[web/features/knowledge/api/client.ts:ModelOptionsByKind]`; `[web/features/knowledge/api/client.ts:KnowledgeUploadPolicy]`; `[web/features/knowledge/api/client.ts:KnowledgeBaseFile]`; `[web/features/knowledge/api/client.ts:listKnowledgeBases]` — `listKnowledgeBases(options?: { force?: boolean; library?: boolean; })`; `[web/features/knowledge/api/client.ts:listRagProviders]` — `listRagProviders(options?: { force?: boolean })`; `[web/features/knowledge/api/client.ts:getKnowledgeUploadPolicy]` — `getKnowledgeUploadPolicy(options?: { force?: boolean })`; `[web/features/knowledge/api/client.ts:invalidateKnowledgeCaches]` — `invalidateKnowledgeCaches()`; `[web/features/knowledge/api/client.ts:getPageIndexConfig]` — `getPageIndexConfig(options?: { force?: boolean; }): Promise<PageIndexConfig>`; `[web/features/knowledge/api/client.ts:updatePageIndexConfig]` — `updatePageIndexConfig(payload: { /** Omit to keep the stored key, "" to clear it, any value to replace it. */ api_key?: string; }): Promise<PageIndexConfig>`; `[web/features/knowledge/api/client.ts:getImaConfig]` — `getImaConfig(options?: { force?: boolean; }): Promise<ImaAccountConfig>`; `[web/features/knowledge/api/client.ts:updateImaConfig]` — `updateImaConfig(payload: { client_id?: string; /** Omit to keep the stored key, "" to clear it, any value to replace it. */ api_key?: string; }): Promise<ImaAccountConfig>`; `[web/features/knowledge/api/client.ts:getLlamaIndexConfig]` — `getLlamaIndexConfig(options?: { force?: boolean; }): Promise<LlamaIndexConfig>`; `[web/features/knowledge/api/client.ts:updateLlamaIndexConfig]` — `updateLlamaIndexConfig(payload: Partial<Omit<LlamaIndexConfig, "version">>): Promise<LlamaIndexConfig>`; `[web/features/knowledge/api/client.ts:getGraphRagConfig]`; `[web/features/knowledge/api/client.ts:updateGraphRagConfig]`; `[web/features/knowledge/api/client.ts:getLightRagModelOptions]` — `getLightRagModelOptions(): Promise< import("@/lib/llm-options").LLMOptionsResponse >`; `[web/features/knowledge/api/client.ts:getLightRagConfig]`; `[web/features/knowledge/api/client.ts:updateLightRagConfig]`; `[web/features/knowledge/api/client.ts:getLightRagServerConfig]`; `[web/features/knowledge/api/client.ts:updateLightRagServerConfig]`; `[web/features/knowledge/api/client.ts:getEnginePreflight]` — `getEnginePreflight(provider: string): Promise<EnginePreflight>`; `[web/features/knowledge/api/client.ts:getEngineModelOptions]` — `getEngineModelOptions(kinds: string[]): Promise<ModelOptionsByKind>`; `[web/features/knowledge/api/client.ts:testGraphRagModelCompatibility]` — `testGraphRagModelCompatibility(profileId: string, modelId: string): Promise<GraphRagModelCompatibility>`; `[web/features/knowledge/api/client.ts:setEngineActiveModel]` — `setEngineActiveModel(kind: string, profileId: string, modelId: string): Promise<ModelKindOptions>`; `[web/features/knowledge/api/client.ts:updateRagProviderMode]` — `updateRagProviderMode(provider: string, mode: string): Promise<{ provider: string; mode: string }>`; `[web/features/knowledge/api/client.ts:listKnowledgeBaseFiles]` — `listKnowledgeBaseFiles(name: string, options?: { force?: boolean }): Promise<KnowledgeBaseFile[]>`; `[web/features/knowledge/api/client.ts:knowledgeBaseFilePath]` — `knowledgeBaseFilePath(kbName: string, filename: string): string`; `[web/features/knowledge/api/client.ts:knowledgeBaseFilePreviewTextPath]` — `knowledgeBaseFilePreviewTextPath(kbName: string, filename: string): string`; `[web/features/knowledge/api/client.ts:KnowledgeTaskResponse]`; `[web/features/knowledge/api/client.ts:readErrorDetail]` — `readErrorDetail(res: Response, fallback: string): Promise<string>`; `[web/features/knowledge/api/client.ts:createKnowledgeBase]` — `createKnowledgeBase(payload: { name: string; provider: string; files: File[]; storageWorkspaceId?: string; pageindexMode?: "flash" | "standard"; searchMode?: string; embeddingModel?: EmbeddingModelSelection; }): Promise<KnowledgeTaskResponse>`; `[web/features/knowledge/api/client.ts:KiwixArticle]`; `[web/features/knowledge/api/client.ts:KiwixArchive]`; `[web/features/knowledge/api/client.ts:listKiwixArchives]` — `listKiwixArchives(serverUrl: string, query = ""): Promise<KiwixArchive[]>`; `[web/features/knowledge/api/client.ts:probeKiwix]` — `probeKiwix(payload: { serverUrl: string; zimName: string; }): Promise<{ ok: boolean; title: string; zim_name: string }>`; `[web/features/knowledge/api/client.ts:connectKiwix]` — `connectKiwix(payload: { name: string; serverUrl: string; zimName: string; }): Promise<void>`; `[web/features/knowledge/api/client.ts:searchKiwixArticles]` — `searchKiwixArticles(kbRef: string, query: string): Promise<KiwixArticle[]>`; `[web/features/knowledge/api/client.ts:importKiwixArticle]` — `importKiwixArticle(payload: { kbRef: string; articlePath: string; title: string; }): Promise<{ workspace: { workspace_id: string } }>`; `[web/features/knowledge/api/client.ts:connectObsidianVault]` — `connectObsidianVault(payload: { name: string; vaultPath: string; }): Promise<{ status: string; name: string; vault_path: string }>`; `[web/features/knowledge/api/client.ts:connectMarginNote4Library]` — `connectMarginNote4Library(payload: { name: string; description?: string; }): Promise<{ status: string; name: string; db_path?: string }>`; `[web/features/knowledge/api/client.ts:LinkedFolderProbe]`; `[web/features/knowledge/api/client.ts:LinkedFolderInfo]`; `[web/features/knowledge/api/client.ts:SyncFolderResponse]`; `[web/features/knowledge/api/client.ts:probeLinkedFolder]` — `probeLinkedFolder(payload: { folderPath: string; provider: string; }): Promise<LinkedFolderProbe>`; `[web/features/knowledge/api/client.ts:connectLinkedFolder]` — `connectLinkedFolder(payload: { name: string; folderPath: string; provider: string; }): Promise<{ status: string; name: string; external_path: string; rag_provider: string; warnings: string[]; }>`; `[web/features/knowledge/api/client.ts:listLinkedFolders]` — `listLinkedFolders(kbName: string, options?: { signal?: AbortSignal }): Promise<LinkedFolderInfo[]>`; `[web/features/knowledge/api/client.ts:linkFolder]` — `linkFolder(kbName: string, folderPath: string): Promise<LinkedFolderInfo>`; `[web/features/knowledge/api/client.ts:unlinkFolder]` — `unlinkFolder(kbName: string, folderId: string): Promise<void>`; `[web/features/knowledge/api/client.ts:syncLinkedFolder]` — `syncLinkedFolder(kbName: string, folderId: string): Promise<SyncFolderResponse>`; `[web/features/knowledge/api/client.ts:LightRagServerProbe]`; `[web/features/knowledge/api/client.ts:WeKnoraProbe]`; `[web/features/knowledge/api/client.ts:ImaKnowledgeBasePage]`; `[web/features/knowledge/api/client.ts:ImaProbe]`; `[web/features/knowledge/api/client.ts:listImaKnowledgeBases]` — `listImaKnowledgeBases(payload: { /** Empty falls back to the account credentials stored on the engine page. */ clientId?: string; apiKey?: string; cursor?: string; limit?: number; }): Promise<ImaKnowledgeBasePage>`; `[web/features/knowledge/api/client.ts:probeImaKnowledgeBase]` — `probeImaKnowledgeBase(payload: { clientId?: string; apiKey?: string; knowledgeBaseId: string; }): Promise<ImaProbe>`; `[web/features/knowledge/api/client.ts:connectImaKnowledgeBase]` — `connectImaKnowledgeBase(payload: { name: string; /** Empty binds the KB to the account credentials instead of pinning a copy. */ clientId?: string; apiKey?: string; knowledgeBaseId: string; }): Promise<{ status: string; name: string; knowledge_base_id: string; rag_provider: string; }>`; `[web/features/knowledge/api/client.ts:probeLightRagServer]` — `probeLightRagServer(payload: { serverUrl: string; apiKey?: string; useSavedApiKey?: boolean; }): Promise<LightRagServerProbe>`; `[web/features/knowledge/api/client.ts:connectLightRagServer]` — `connectLightRagServer(payload: { name: string; serverUrl: string; apiKey?: string; mode?: string; }): Promise<{ status: string; name: string; server_url: string; rag_provider: string; }>`; `[web/features/knowledge/api/client.ts:probeWeKnora]` — `probeWeKnora(payload: { serverUrl: string; apiKey: string; knowledgeBaseId: string; }): Promise<WeKnoraProbe>`; `[web/features/knowledge/api/client.ts:connectWeKnora]` — `connectWeKnora(payload: { name: string; serverUrl: string; apiKey: string; knowledgeBaseId: string; }): Promise<{ status: string; name: string; server_url: string; knowledge_base_id: string; rag_provider: string; }>`; `[web/features/knowledge/api/client.ts:uploadKnowledgeBaseFiles]` — `uploadKnowledgeBaseFiles(name: string, files: File[], options?: { provider?: string; destSubdir?: string }): Promise<KnowledgeTaskResponse>`; `[web/features/knowledge/api/client.ts:createKbFolder]` — `createKbFolder(name: string, path: string): Promise<void>`; `[web/features/knowledge/api/client.ts:moveKbFile]` — `moveKbFile(name: string, source: string, destFolder: string): Promise<void>`; `[web/features/knowledge/api/client.ts:deleteKbFile]` — `deleteKbFile(name: string, filename: string): Promise<{ was_indexed: boolean }>`; `[web/features/knowledge/api/client.ts:setDefaultKnowledgeBase]` — `setDefaultKnowledgeBase(name: string): Promise<void>`; `[web/features/knowledge/api/client.ts:LightRagRebuildConfig]`; `[web/features/knowledge/api/client.ts:getReindexConfig]` — `getReindexConfig(name: string, embeddingModel?: EmbeddingModelSelection): Promise<LightRagRebuildConfig>`; `[web/features/knowledge/api/client.ts:reindexKnowledgeBase]` — `reindexKnowledgeBase(name: string, configFingerprint?: string, embeddingModel?: EmbeddingModelSelection): Promise<KnowledgeTaskResponse>`; `[web/features/knowledge/api/client.ts:retryKnowledgeBase]` — `retryKnowledgeBase(name: string): Promise<KnowledgeTaskResponse>`; `[web/features/knowledge/api/client.ts:deleteKnowledgeBase]` — `deleteKnowledgeBase(name: string): Promise<void>`; `[web/features/knowledge/api/client.ts:GitHubSource]`; `[web/features/knowledge/api/client.ts:AddGitHubSourcePayload]`; `[web/features/knowledge/api/client.ts:GitHubSyncResult]`; `[web/features/knowledge/api/client.ts:listGitHubSources]` — `listGitHubSources(kbName: string): Promise<GitHubSource[]>`; `[web/features/knowledge/api/client.ts:addGitHubSource]` — `addGitHubSource(kbName: string, payload: AddGitHubSourcePayload): Promise<GitHubSource>`; `[web/features/knowledge/api/client.ts:removeGitHubSource]` — `removeGitHubSource(kbName: string, sourceId: string): Promise<void>`; `[web/features/knowledge/api/client.ts:syncGitHubSources]` — `syncGitHubSources(kbName: string): Promise<GitHubSyncResult[]>`; `[web/features/knowledge/api/client.ts:BilingualPairing]`; `[web/features/knowledge/api/client.ts:WebSource]`; `[web/features/knowledge/api/client.ts:AddWebSourcePayload]`; `[web/features/knowledge/api/client.ts:WebSyncSourceResult]`; `[web/features/knowledge/api/client.ts:WebSyncResult]`; `[web/features/knowledge/api/client.ts:WebSourceSyncJob]`; `[web/features/knowledge/api/client.ts:WebSourceSchedulePayload]`; `[web/features/knowledge/api/client.ts:listWebSources]` — `listWebSources(kbName: string, options?: { signal?: AbortSignal }): Promise<WebSource[]>`; `[web/features/knowledge/api/client.ts:listWebSourcePairings]` — `listWebSourcePairings(kbName: string, sourceId: string, options?: { signal?: AbortSignal }): Promise<BilingualPairing[]>`; `[web/features/knowledge/api/client.ts:addWebSource]` — `addWebSource(kbName: string, payload: AddWebSourcePayload): Promise<WebSource>`; `[web/features/knowledge/api/client.ts:removeWebSource]` — `removeWebSource(kbName: string, sourceId: string): Promise<void>`; `[web/features/knowledge/api/client.ts:listWebSourceSyncJobs]` — `listWebSourceSyncJobs(kbName: string, options?: { signal?: AbortSignal }): Promise<WebSourceSyncJob[]>`; `[web/features/knowledge/api/client.ts:updateWebSourceSchedule]` — `updateWebSourceSchedule(kbName: string, sourceId: string, payload: WebSourceSchedulePayload): Promise<WebSource>`; `[web/features/knowledge/api/client.ts:cancelWebSourceSync]` — `cancelWebSourceSync(kbName: string, sourceId: string): Promise<void>`; `[web/features/knowledge/api/client.ts:retryWebSourceSync]` — `retryWebSourceSync(kbName: string, sourceId: string): Promise<void>`; `[web/features/knowledge/api/client.ts:syncWebSources]` — `syncWebSources(kbName: string): Promise<WebSyncResult>`.
- `web/features/knowledge/api/engines.ts` forwards `export {
   getEmbeddingUsage,
   connectLightRagServer,
   getEngineModelOptions,
   getEnginePreflight,
   getGraphRagConfig,
   getImaConfig,
   getLightRagConfig,
   getLightRagModelOptions,
   getLightRagServerConfig,
   getLlamaIndexConfig,
   getPageIndexConfig,
   probeLightRagServer,
   setEngineActiveModel,
   testGraphRagModelCompatibility,
   updateGraphRagConfig,
   updateImaConfig,
   updateLightRagConfig,
   updateLightRagServerConfig,
   updateLlamaIndexConfig,
   updatePageIndexConfig,
   updateRagProviderMode,
 } from "./client";`; `export type {
   EnginePreflight,
   GraphRagConfig,
   GraphRagModelCompatibility,
   ImaAccountConfig,
   LightRagConfig,
   LightRagServerConfig,
   LightRagServerProbe,
   LlamaIndexConfig,
   ModelKindOptions,
   ModelOption,
   ModelOptionsByKind,
   PageIndexConfig,
   PreflightCheck,
   RagProviderSummary,
 } from "../model/types";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/api/client.ts:getEmbeddingUsage]`, `[web/features/knowledge/api/client.ts:connectLightRagServer]`, `[web/features/knowledge/api/client.ts:getEngineModelOptions]`, `[web/features/knowledge/api/client.ts:getEnginePreflight]`, `[web/features/knowledge/api/client.ts:getGraphRagConfig]`, `[web/features/knowledge/api/client.ts:getImaConfig]`, `[web/features/knowledge/api/client.ts:getLightRagConfig]`, `[web/features/knowledge/api/client.ts:getLightRagModelOptions]`, `[web/features/knowledge/api/client.ts:getLightRagServerConfig]`, `[web/features/knowledge/api/client.ts:getLlamaIndexConfig]`, `[web/features/knowledge/api/client.ts:getPageIndexConfig]`, `[web/features/knowledge/api/client.ts:probeLightRagServer]`, `[web/features/knowledge/api/client.ts:setEngineActiveModel]`, `[web/features/knowledge/api/client.ts:testGraphRagModelCompatibility]`, `[web/features/knowledge/api/client.ts:updateGraphRagConfig]`, `[web/features/knowledge/api/client.ts:updateImaConfig]`, `[web/features/knowledge/api/client.ts:updateLightRagConfig]`, `[web/features/knowledge/api/client.ts:updateLightRagServerConfig]`, `[web/features/knowledge/api/client.ts:updateLlamaIndexConfig]`, `[web/features/knowledge/api/client.ts:updatePageIndexConfig]`, `[web/features/knowledge/api/client.ts:updateRagProviderMode]`, `[web/features/knowledge/api/client.ts:EnginePreflight]`, `[web/features/knowledge/api/client.ts:GraphRagConfig]`, `[web/features/knowledge/api/client.ts:GraphRagModelCompatibility]`, `[web/features/knowledge/api/client.ts:ImaAccountConfig]`, `[web/features/knowledge/api/client.ts:LightRagConfig]`, `[web/features/knowledge/api/client.ts:LightRagServerConfig]`, `[web/features/knowledge/api/client.ts:LightRagServerProbe]`, `[web/features/knowledge/api/client.ts:LlamaIndexConfig]`, `[web/features/knowledge/api/client.ts:ModelKindOptions]`, `[web/features/knowledge/api/client.ts:ModelOption]`, `[web/features/knowledge/api/client.ts:ModelOptionsByKind]`, `[web/features/knowledge/api/client.ts:PageIndexConfig]`, `[web/features/knowledge/api/client.ts:PreflightCheck]`, `[web/features/knowledge/api/client.ts:RagProviderSummary]`.
- `web/features/knowledge/api/files.ts` forwards `export {
   createKbFolder,
   deleteKbFile,
   knowledgeBaseFilePath,
   knowledgeBaseFilePreviewTextPath,
   listKnowledgeBaseFiles,
   moveKbFile,
   uploadKnowledgeBaseFiles,
 } from "./client";`; `export type { KnowledgeBaseFile, KnowledgeUploadPolicy } from "../model/types";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/api/client.ts:createKbFolder]`, `[web/features/knowledge/api/client.ts:deleteKbFile]`, `[web/features/knowledge/api/client.ts:knowledgeBaseFilePath]`, `[web/features/knowledge/api/client.ts:knowledgeBaseFilePreviewTextPath]`, `[web/features/knowledge/api/client.ts:listKnowledgeBaseFiles]`, `[web/features/knowledge/api/client.ts:moveKbFile]`, `[web/features/knowledge/api/client.ts:uploadKnowledgeBaseFiles]`, `[web/features/knowledge/api/client.ts:KnowledgeBaseFile]`, `[web/features/knowledge/api/client.ts:KnowledgeUploadPolicy]`.
- `web/features/knowledge/api/folders.ts` forwards `export {
   linkFolder,
   listLinkedFolders,
   syncLinkedFolder,
   unlinkFolder,
 } from "./client";`; `export type { LinkedFolderInfo, SyncFolderResponse } from "../model/types";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/api/client.ts:linkFolder]`, `[web/features/knowledge/api/client.ts:listLinkedFolders]`, `[web/features/knowledge/api/client.ts:syncLinkedFolder]`, `[web/features/knowledge/api/client.ts:unlinkFolder]`, `[web/features/knowledge/api/client.ts:LinkedFolderInfo]`, `[web/features/knowledge/api/client.ts:SyncFolderResponse]`.
- `web/features/knowledge/api/sources.ts` forwards `export {
   addGitHubSource,
   addWebSource,
   linkFolder,
   cancelWebSourceSync,
   listGitHubSources,
   listLinkedFolders,
   listWebSources,
   listWebSourcePairings,
   listWebSourceSyncJobs,
   removeGitHubSource,
   removeWebSource,
   retryWebSourceSync,
   syncGitHubSources,
   syncLinkedFolder,
   syncWebSources,
   unlinkFolder,
   updateWebSourceSchedule,
 } from "./client";`; `export type {
   AddGitHubSourcePayload,
   AddWebSourcePayload,
   BilingualPairing,
   GitHubSource,
   GitHubSyncResult,
   LinkedFolderInfo,
   WebSource,
   WebSourceSchedulePayload,
   WebSourceSyncJob,
   WebSyncResult,
   WebSyncSourceResult,
 } from "../model/types";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/api/client.ts:addGitHubSource]`, `[web/features/knowledge/api/client.ts:addWebSource]`, `[web/features/knowledge/api/client.ts:linkFolder]`, `[web/features/knowledge/api/client.ts:cancelWebSourceSync]`, `[web/features/knowledge/api/client.ts:listGitHubSources]`, `[web/features/knowledge/api/client.ts:listLinkedFolders]`, `[web/features/knowledge/api/client.ts:listWebSources]`, `[web/features/knowledge/api/client.ts:listWebSourcePairings]`, `[web/features/knowledge/api/client.ts:listWebSourceSyncJobs]`, `[web/features/knowledge/api/client.ts:removeGitHubSource]`, `[web/features/knowledge/api/client.ts:removeWebSource]`, `[web/features/knowledge/api/client.ts:retryWebSourceSync]`, `[web/features/knowledge/api/client.ts:syncGitHubSources]`, `[web/features/knowledge/api/client.ts:syncLinkedFolder]`, `[web/features/knowledge/api/client.ts:syncWebSources]`, `[web/features/knowledge/api/client.ts:unlinkFolder]`, `[web/features/knowledge/api/client.ts:updateWebSourceSchedule]`, `[web/features/knowledge/api/client.ts:AddGitHubSourcePayload]`, `[web/features/knowledge/api/client.ts:AddWebSourcePayload]`, `[web/features/knowledge/api/client.ts:BilingualPairing]`, `[web/features/knowledge/api/client.ts:GitHubSource]`, `[web/features/knowledge/api/client.ts:GitHubSyncResult]`, `[web/features/knowledge/api/client.ts:LinkedFolderInfo]`, `[web/features/knowledge/api/client.ts:WebSource]`, `[web/features/knowledge/api/client.ts:WebSourceSchedulePayload]`, `[web/features/knowledge/api/client.ts:WebSourceSyncJob]`, `[web/features/knowledge/api/client.ts:WebSyncResult]`, `[web/features/knowledge/api/client.ts:WebSyncSourceResult]`.
- web/features/knowledge/components/engines/EngineDetail.tsx: `[web/features/knowledge/components/engines/EngineDetail.tsx:EngineDetailProps]`; `[web/features/knowledge/components/engines/EngineDetail.tsx:LlamaIndexForm]` — `LlamaIndexForm({ onChanged, onError, }: { onChanged: () => void; onError: (message: string) => void; })`; `[web/features/knowledge/components/engines/EngineDetail.tsx:ImaForm]` — `ImaForm({ onChanged, onError, }: { onChanged: () => void; onError: (message: string) => void; })`; `[web/features/knowledge/components/engines/EngineDetail.tsx:GraphRagForm]` — `GraphRagForm({ onChanged, onError, }: { onChanged: () => void; onError: (message: string) => void; })`; `[web/features/knowledge/components/engines/EngineDetail.tsx:LightRagForm]` — `LightRagForm({ onChanged, onError, }: { onChanged: () => void; onError: (message: string) => void; })`; `[web/features/knowledge/components/engines/EngineDetail.tsx:LightRagModelsForm]` — `LightRagModelsForm({ onChanged, onError, }: { onChanged: () => void; onError: (message: string) => void; })`; `[web/features/knowledge/components/engines/EngineDetail.tsx:EngineDetail]` (default export) — `EngineDetail({ provider, kbs, onBack, onOpenKb, onSelectMode, onChanged, onError, }: EngineDetailProps)`.
- `web/features/knowledge/components/engines/GraphRagForm.tsx` forwards `export { GraphRagForm as default, GraphRagForm } from "./EngineDetail";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/components/engines/EngineDetail.tsx:GraphRagForm]`.
- `web/features/knowledge/components/engines/ImaForm.tsx` forwards `export { ImaForm as default, ImaForm } from "./EngineDetail";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/components/engines/EngineDetail.tsx:ImaForm]`.
- `web/features/knowledge/components/engines/LightRagForm.tsx` forwards `export { LightRagForm as default, LightRagForm } from "./EngineDetail";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/components/engines/EngineDetail.tsx:LightRagForm]`.
- `web/features/knowledge/components/engines/LlamaIndexForm.tsx` forwards `export { LlamaIndexForm as default, LlamaIndexForm } from "./EngineDetail";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/components/engines/EngineDetail.tsx:LlamaIndexForm]`.
- `web/features/knowledge/model/types.ts` forwards `export type {
   EmbeddingModelSelection,
   EmbeddingUsage,
   AddGitHubSourcePayload,
   AddWebSourcePayload,
   BilingualPairing,
   EnginePreflight,
   GitHubSource,
   GitHubSyncResult,
   GraphRagConfig,
   GraphRagModelCompatibility,
   ImaAccountConfig,
   ImaKnowledgeBasePage,
   ImaProbe,
   IndexingLLMSelection,
   KnowledgeBaseFile,
   KnowledgeBaseSummary,
   KnowledgeTaskResponse,
   KnowledgeUploadPolicy,
   LightRagConfig,
   LightRagRoleModel,
   LightRagRoleModels,
   LightRagIndexingSelection,
   LightRagServerConfig,
   LightRagServerProbe,
   LinkedFolderInfo,
   LinkedFolderProbe,
   LlamaIndexConfig,
   ModelKindOptions,
   ModelOption,
   ModelOptionsByKind,
   PageIndexConfig,
   PreflightCheck,
   RagProviderSummary,
   SyncFolderResponse,
   WebSource,
   WebSourceSchedulePayload,
   WebSourceSyncJob,
   WebSyncResult,
   WebSyncSourceResult,
   WeKnoraProbe,
 } from "../api/client";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/knowledge/api/client.ts:EmbeddingModelSelection]`, `[web/features/knowledge/api/client.ts:EmbeddingUsage]`, `[web/features/knowledge/api/client.ts:AddGitHubSourcePayload]`, `[web/features/knowledge/api/client.ts:AddWebSourcePayload]`, `[web/features/knowledge/api/client.ts:BilingualPairing]`, `[web/features/knowledge/api/client.ts:EnginePreflight]`, `[web/features/knowledge/api/client.ts:GitHubSource]`, `[web/features/knowledge/api/client.ts:GitHubSyncResult]`, `[web/features/knowledge/api/client.ts:GraphRagConfig]`, `[web/features/knowledge/api/client.ts:GraphRagModelCompatibility]`, `[web/features/knowledge/api/client.ts:ImaAccountConfig]`, `[web/features/knowledge/api/client.ts:ImaKnowledgeBasePage]`, `[web/features/knowledge/api/client.ts:ImaProbe]`, `[web/features/knowledge/api/client.ts:IndexingLLMSelection]`, `[web/features/knowledge/api/client.ts:KnowledgeBaseFile]`, `[web/features/knowledge/api/client.ts:KnowledgeBaseSummary]`, `[web/features/knowledge/api/client.ts:KnowledgeTaskResponse]`, `[web/features/knowledge/api/client.ts:KnowledgeUploadPolicy]`, `[web/features/knowledge/api/client.ts:LightRagConfig]`, `[web/features/knowledge/api/client.ts:LightRagRoleModel]`, `[web/features/knowledge/api/client.ts:LightRagRoleModels]`, `[web/features/knowledge/api/client.ts:LightRagIndexingSelection]`, `[web/features/knowledge/api/client.ts:LightRagServerConfig]`, `[web/features/knowledge/api/client.ts:LightRagServerProbe]`, `[web/features/knowledge/api/client.ts:LinkedFolderInfo]`, `[web/features/knowledge/api/client.ts:LinkedFolderProbe]`, `[web/features/knowledge/api/client.ts:LlamaIndexConfig]`, `[web/features/knowledge/api/client.ts:ModelKindOptions]`, `[web/features/knowledge/api/client.ts:ModelOption]`, `[web/features/knowledge/api/client.ts:ModelOptionsByKind]`, `[web/features/knowledge/api/client.ts:PageIndexConfig]`, `[web/features/knowledge/api/client.ts:PreflightCheck]`, `[web/features/knowledge/api/client.ts:RagProviderSummary]`, `[web/features/knowledge/api/client.ts:SyncFolderResponse]`, `[web/features/knowledge/api/client.ts:WebSource]`, `[web/features/knowledge/api/client.ts:WebSourceSchedulePayload]`, `[web/features/knowledge/api/client.ts:WebSourceSyncJob]`, `[web/features/knowledge/api/client.ts:WebSyncResult]`, `[web/features/knowledge/api/client.ts:WebSyncSourceResult]`, `[web/features/knowledge/api/client.ts:WeKnoraProbe]`.

## Depends on / used by

External imports: `lucide-react`, `next/link`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/knowledge/IndexingModelSelector.tsx`, `web/components/knowledge/KnowledgeEngineIcon.tsx`, `web/components/knowledge/LightRagRoleModelsEditor.tsx`, `web/components/knowledge/PageIndexSettingsModal.tsx`, `web/hooks/useAuthStatus.ts`, `web/hooks/useLLMOptions.ts`, `web/lib/api.ts`, `web/lib/client-cache.ts`, `web/lib/clipboard.ts`, `web/lib/graphrag-model-compatibility.ts`, `web/lib/ima-connection.ts`, `web/lib/knowledge-helpers.ts`.
Observed direct importers: `web/components/chat/home/StandaloneComposer.tsx`, `web/components/knowledge/ConnectKiwixModal.tsx`, `web/components/knowledge/CreateKbModal.tsx`, `web/components/knowledge/FileDropZone.tsx`, `web/components/knowledge/IndexingModelSelector.tsx`, `web/components/knowledge/KbDocumentList.tsx`, `web/components/knowledge/KbDocumentsSection.tsx`, `web/components/knowledge/KbFilesTab.tsx`, `web/components/knowledge/KbGitHubSourcesSection.tsx`, `web/components/knowledge/KbIndexVersionsSection.tsx`, `web/components/knowledge/KbKiwixArticlesSection.tsx`, `web/components/knowledge/KbLinkedFoldersSection.tsx`, `web/components/knowledge/KbVisualCoverage.tsx`, `web/components/knowledge/KbWebSourcesSection.tsx`, `web/components/knowledge/KnowledgeBaseDetail.tsx`, `web/components/knowledge/KnowledgeHome.tsx`, `web/components/knowledge/KnowledgePage.tsx`, `web/components/knowledge/LightRagIndexingSelector.tsx`, `web/components/knowledge/LightRagRoleModelsEditor.tsx`, `web/components/knowledge/PageIndexSettingsModal.tsx`, `web/components/partners/AssetPicker.tsx`, `web/components/settings/EmbeddingModelUsage.tsx`, `web/components/space/SpaceDashboard.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/features/co-writer/components/CoWriterWorkspace.tsx`, `web/hooks/useEmbeddingModels.ts`, `web/hooks/useImaConnection.ts`, `web/hooks/useKnowledgeBases.ts`, `web/lib/graphrag-model-compatibility.ts`, `web/lib/marginnote4-api.ts`.

## Invariants

- `[web/features/knowledge/api/client.ts:invalidateKnowledgeCaches]` invalidates the knowledge prefix after configuration/model/provider changes. Engine config reads use no-store HTTP plus a15second client-cache TTL; forced reads bypass the client cache.
- Engine configuration API key patches distinguish omitted (keep), empty (clear) and replacement values in their declared payloads. Non-OK responses use `[web/features/knowledge/api/client.ts:readErrorDetail]` to prefer backend failure detail.
- The grouped catalog/engines/files/folders/sources modules are facades over client.ts; do not treat those re-exports as independent network/cache implementations.

- `[web/features/knowledge/api/client.ts:getEmbeddingUsage]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to load embedding model usage"), );`.
- `[web/features/knowledge/api/client.ts:listKnowledgeBases]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, "Failed to list knowledge bases"), );`.
- `[web/features/knowledge/api/client.ts:listRagProviders]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, "Failed to list RAG providers"), );`.
- `[web/features/knowledge/api/client.ts:getKnowledgeUploadPolicy]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, "Failed to load upload policy"), );`.
- `[web/features/knowledge/api/client.ts:getPageIndexConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, "Failed to read PageIndex config"), );`.
- `[web/features/knowledge/api/client.ts:updatePageIndexConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to update PageIndex config"), );`.
- `[web/features/knowledge/api/client.ts:getImaConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, "Failed to read Tencent IMA config"), );`.
- `[web/features/knowledge/api/client.ts:updateImaConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to update Tencent IMA config"), );`.
- `[web/features/knowledge/api/client.ts:getLlamaIndexConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, "Failed to read LlamaIndex config"), );`.
- `[web/features/knowledge/api/client.ts:updateLlamaIndexConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to update LlamaIndex config"), );`.
- `[web/features/knowledge/api/client.ts:getEngineConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(response, 'Failed to read ${provider} config'), );`.
- `[web/features/knowledge/api/client.ts:updateEngineConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to update ${provider} config'), );`.
- `[web/features/knowledge/api/client.ts:getLightRagModelOptions]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to load LightRAG models"), );`.
- `[web/features/knowledge/api/client.ts:getEnginePreflight]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to check environment"));`.
- `[web/features/knowledge/api/client.ts:getEngineModelOptions]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to read model options"));`.
- `[web/features/knowledge/api/client.ts:testGraphRagModelCompatibility]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to test GraphRAG compatibility"), );`.
- `[web/features/knowledge/api/client.ts:setEngineActiveModel]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to switch model"));`.
- `[web/features/knowledge/api/client.ts:updateRagProviderMode]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to update retrieval mode"), );`.
- `[web/features/knowledge/api/client.ts:listKnowledgeBaseFiles]` has an explicit failure branch: `throw new Error( withDockerUpgradeHint( detail, response.status, "Knowledge file listing", ), );`.
- `[web/features/knowledge/api/client.ts:createKnowledgeBase]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to create knowledge base"), );`.
- `[web/features/knowledge/api/client.ts:listKiwixArchives]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Could not browse Kiwix archives"));`.
- `[web/features/knowledge/api/client.ts:probeKiwix]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Could not reach Kiwix archive"));`.
- `[web/features/knowledge/api/client.ts:connectKiwix]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Could not connect Kiwix archive"));`.
- `[web/features/knowledge/api/client.ts:searchKiwixArticles]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Kiwix search failed"));`.
- `[web/features/knowledge/api/client.ts:importKiwixArticle]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Could not open Kiwix article"));`.
- `[web/features/knowledge/api/client.ts:connectObsidianVault]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to connect Obsidian vault"), );`.
- `[web/features/knowledge/api/client.ts:connectMarginNote4Library]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to connect MarginNote 4 library"), );`.
- `[web/features/knowledge/api/client.ts:probeLinkedFolder]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to inspect folder"));`.
- `[web/features/knowledge/api/client.ts:connectLinkedFolder]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to link folder"));`.
- `[web/features/knowledge/api/client.ts:listLinkedFolders]` has an explicit failure branch: `throw new Error( await readErrorDetail( res, 'Failed to list linked folders (${res.status})', ), );`.
- `[web/features/knowledge/api/client.ts:linkFolder]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to link folder (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:unlinkFolder]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to unlink folder (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:syncLinkedFolder]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to sync linked folder (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:listImaKnowledgeBases]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to read Tencent IMA knowledge bases"), );`.
- `[web/features/knowledge/api/client.ts:probeImaKnowledgeBase]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to verify Tencent IMA knowledge base"), );`.
- `[web/features/knowledge/api/client.ts:connectImaKnowledgeBase]` has an explicit failure branch: `throw new Error( await readErrorDetail( res, "Failed to connect Tencent IMA knowledge base", ), );`.
- `[web/features/knowledge/api/client.ts:probeLightRagServer]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to reach LightRAG server"), );`.
- `[web/features/knowledge/api/client.ts:connectLightRagServer]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to connect LightRAG server"), );`.
- `[web/features/knowledge/api/client.ts:probeWeKnora]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to reach WeKnora"));`.
- `[web/features/knowledge/api/client.ts:connectWeKnora]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to connect WeKnora"));`.
- `[web/features/knowledge/api/client.ts:uploadKnowledgeBaseFiles]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to upload files"));`.
- `[web/features/knowledge/api/client.ts:createKbFolder]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to create folder"));`.
- `[web/features/knowledge/api/client.ts:moveKbFile]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to move file"));`.
- `[web/features/knowledge/api/client.ts:deleteKbFile]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to delete file"));`.
- `[web/features/knowledge/api/client.ts:setDefaultKnowledgeBase]` has an explicit failure branch: `throw new Error(await readErrorDetail(res, "Failed to set default"));`.
- `[web/features/knowledge/api/client.ts:getReindexConfig]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, "Failed to load rebuild configuration"), );`.
- `[web/features/knowledge/api/client.ts:reindexKnowledgeBase]` has an explicit failure branch: `throw new Error( withDockerUpgradeHint(detail, res.status, "Knowledge re-index"), );`.
- `[web/features/knowledge/api/client.ts:retryKnowledgeBase]` has an explicit failure branch: `throw new Error( withDockerUpgradeHint(detail, res.status, "Knowledge retry"), );`.
- `[web/features/knowledge/api/client.ts:deleteKnowledgeBase]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Delete failed (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:listGitHubSources]` has an explicit failure branch: `throw new Error( await readErrorDetail( res, 'Failed to list GitHub sources (${res.status})', ), );`.
- `[web/features/knowledge/api/client.ts:addGitHubSource]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to add GitHub source (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:removeGitHubSource]` has an explicit failure branch: `throw new Error( await readErrorDetail( res, 'Failed to remove GitHub source (${res.status})', ), );`.
- `[web/features/knowledge/api/client.ts:syncGitHubSources]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'GitHub sync failed (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:listWebSources]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to list web sources (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:listWebSourcePairings]` has an explicit failure branch: `throw new Error( await readErrorDetail( res, 'Failed to list web source pairings (${res.status})', ), );`.
- `[web/features/knowledge/api/client.ts:addWebSource]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to add web source (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:removeWebSource]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to remove web source (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:listWebSourceSyncJobs]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to list sync jobs (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:updateWebSourceSchedule]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to update sync schedule (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:cancelWebSourceSync]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to cancel sync (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:retryWebSourceSync]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Failed to retry sync (${res.status})'), );`.
- `[web/features/knowledge/api/client.ts:syncWebSources]` has an explicit failure branch: `throw new Error( await readErrorDetail(res, 'Web sync failed (${res.status})'), );`.

## Side Effects

- `web/features/knowledge/api/client.ts`: explicit calls to `apiFetch`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
