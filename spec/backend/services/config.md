# services/config

## Explicit local learning availability (2026-11-02)

All seven lesson flags default true, including Interactive, under the owner's
[local availability amendment](../../egm/interactive_20261102_local_availability.md).
Normalization and explicit false overrides remain respected. Effective policy
also requires the guarded store interfaces. Availability does not claim acoustic
qualification or grant microphone permission. STT and TTS remain separate services;
successful TTS does not establish STT readiness.

## Azure narration binding (2026-11-02)

`TTS_PROVIDERS.azure_realtime` explicitly selects the output-only Azure Realtime
adapter and `gpt-realtime` model hints. The existing `azure_openai` HTTP speech
binding remains unchanged. This is a TTS profile choice, independent of Azure's
chat deployment and all Interactive release gates. Project `.env` credentials
remain intentionally ignored by automatic runtime loading; active selections
are applied through the existing Settings catalog service.

### Supported lesson defaults (2026-11-02)

`lesson_experience` defaults explorations, reader, generation, selection actions,
explainer, Quiet and Interactive to true. Effective availability still requires
the guarded store contracts. The corresponding `DEEPTUTOR_LESSON_EXPLAINER`,
`DEEPTUTOR_LESSON_QUIET` and `DEEPTUTOR_LESSON_INTERACTIVE` process overrides
retain explicit deployment disables. Normalization applies each feature's
default to missing fields and preserves explicit false. Effective request/capability
checks still require the matching store and narration contracts; Interactive
remains unavailable without its later S-VOICE gate. Availability does not start
audio or microphone capture automatically. Per-conversation lesson mode,
explicit Quiet intent and supported host/capability scope still apply.

## Overview

Configuration separates canonical JSON runtime settings/model catalog from agent/pipeline YAML budgets. Catalog connections/profiles/models normalize provider identity, protocol, capability overrides and service selections; runtime resolvers return typed provider configurations to callers. Readiness/spec/probe helpers are production services, including config/test_runner.py.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/config/__init__.py` | Configuration helpers backed by runtime files under data/user/settings. |
| `deeptutor/services/config/capabilities_settings.py` | Read/write the per-capability tunables surfaced by the Settings UI. |
| `deeptutor/services/config/context_window_detection.py` | Detect or suggest a model context window during settings diagnostics. |
| `deeptutor/services/config/embedding_endpoint.py` | Embedding endpoint URL helpers. |
| `deeptutor/services/config/image_description.py` | Credential-free selection for document image descriptions. |
| `deeptutor/services/config/knowledge_base_config.py` | Defines `_default_payload`, `KnowledgeBaseConfigService`, `get_kb_config_service`. |
| `deeptutor/services/config/launch_settings.py` | Defines `LaunchSettings`, `_load_json_object`, `_coerce_port`, `_normalize_language`, `load_launch_settings`. |
| `deeptutor/services/config/lightrag_roles.py` | Credential-free configuration contracts for native LightRAG roles. |
| `deeptutor/services/config/loader.py` | Configuration Loader ==================== |
| `deeptutor/services/config/model_catalog.py` | Defines `_is_secret_field`, `_redact_secret_value`, `_redact_profile`, `redact_catalog_secrets`, `_restore_secret_value`, `_restore_profile_secrets`, `restore_catalog_secrets`, `_service_shell`, `_search_shell`, `_normalize_model_capabilities`, `_normalize_profile_api_format`, `_connection_base_url_for`. |
| `deeptutor/services/config/origins.py` | Defines `_raw_origin_items`, `normalize_origin`, `normalize_origins`. |
| `deeptutor/services/config/provider_links.py` | Provider references layered over legacy profiles, preserving all model IDs. |
| `deeptutor/services/config/provider_runtime.py` | Nanobot-style normalized runtime configuration for AVEN. |
| `deeptutor/services/config/readiness.py` | Value-free capability readiness matrix for the Settings overview. |
| `deeptutor/services/config/runtime_settings.py` | Defines `_coerce_bool`, `_coerce_int`, `_coerce_clamped_int`, `_coerce_port`, `_coerce_origins`, `_deepcopy_default`, `_json_object`, `_string`, `_host_list`, `_string_or_list`, `RuntimeSettingsService`, `_bool_env`. |
| `deeptutor/services/config/settings_draft.py` | Unapplied settings, held off the runtime path. |
| `deeptutor/services/config/settings_presets.py` | Value-free named Settings presets. |
| `deeptutor/services/config/settings_profile.py` | Value-free Settings profile export and review-only import diff. |
| `deeptutor/services/config/settings_spec.py` | Machine-readable description of what a AVEN install can be told to be. |
| `deeptutor/services/config/test_runner.py` | Defines `_redact`, `_coerce_int`, `_coerce_float`, `TestRun`, `ConfigTestRunner`, `get_config_test_runner`. |

## Interface

RuntimeSettingsService loads/saves normalized system/auth/integration/parser/RAG settings. ModelCatalogService manages connections and service profiles; secret redaction returns masks and restore uses the same profile identity. Typed resolve_*_runtime_config functions select LLM/embedding/search/voice/media configurations. Settings specs/readiness describe value-free status, and ConfigTestRunner executes selected diagnostics. Agent params come from agents.yaml; main.yaml owns runtime behavior. Loader runtime path injection uses PathService instead of editable YAML path values.

`STT_PROVIDERS["gemini"]` selects the native `gemini` adapter, defaults to `gemini-3.5-transcribe` and `https://generativelanguage.googleapis.com/v1beta`, and declares base64 JSON input. Linked Gemini connections resolve through the existing STT catalog/facade path. Settings provider options and connection service targets derive from this registry, so Gemini STT support reaches the existing provider capability UI without a separate registry.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `capabilities_settings_dict() -> dict[str, Any]` — [deeptutor/services/config/capabilities_settings.py:capabilities_settings_dict]. Return the full schema as a JSON-safe dict (defaults merged in).
- `save_capabilities_settings(payload: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/capabilities_settings.py:save_capabilities_settings]. Merge ``payload`` into both YAML files and return the new state.
- `get_visualize_params() -> dict[str, Any]` — [deeptutor/services/config/capabilities_settings.py:get_visualize_params]. Runtime visualize params, read through the same coerce path as the UI.
- `get_solve_params() -> dict[str, Any]` — [deeptutor/services/config/capabilities_settings.py:get_solve_params]. Runtime solve params, read through the same coerce path as the UI.
- `ContextWindowDetectionResult` — [deeptutor/services/config/context_window_detection.py:ContextWindowDetectionResult]. Structured context-window detection output.
- `async detect_context_window(llm_config: LLMConfig, *, on_log: Callable[[str], None] | None=None) -> ContextWindowDetectionResult` — [deeptutor/services/config/context_window_detection.py:detect_context_window]. Detect the current model's context window or fall back to the runtime default.
- `redact_embedding_endpoint_for_display(endpoint: str | None) -> str` — [deeptutor/services/config/embedding_endpoint.py:redact_embedding_endpoint_for_display]. Hide credential-like query values while retaining endpoint diagnostics.
- `gemini_embedding_endpoint(model: str | None) -> str` — [deeptutor/services/config/embedding_endpoint.py:gemini_embedding_endpoint]. Return Gemini's exact native synchronous batch embedding endpoint.
- `is_gemini_embedding2_model(model: str | None) -> bool` — [deeptutor/services/config/embedding_endpoint.py:is_gemini_embedding2_model]. Return whether a model belongs to the Gemini Embedding 2 family.
- `gemini_default_embedding_endpoint(model: str | None) -> str` — [deeptutor/services/config/embedding_endpoint.py:gemini_default_embedding_endpoint]. Return the endpoint a Gemini profile should default to for *model*.
- `is_gemini_native_embedding_endpoint(endpoint: str | None) -> bool` — [deeptutor/services/config/embedding_endpoint.py:is_gemini_native_embedding_endpoint]. Return whether an exact URL has Gemini's native batch endpoint shape.
- `is_dashscope_multimodal_embedding_model(model: str | None) -> bool` — [deeptutor/services/config/embedding_endpoint.py:is_dashscope_multimodal_embedding_model]. Whether a DashScope embedding model uses the multimodal endpoint.
- `dashscope_embedding_endpoint(model: str | None) -> str` — [deeptutor/services/config/embedding_endpoint.py:dashscope_embedding_endpoint]. Return the native DashScope embedding endpoint the SDK will POST to.
- `canonical_embedding_provider_name(name: str | None) -> str` — [deeptutor/services/config/embedding_endpoint.py:canonical_embedding_provider_name].
- `normalize_embedding_endpoint_for_display(provider: str | None, base_url: str | None, model: str | None=None) -> str` — [deeptutor/services/config/embedding_endpoint.py:normalize_embedding_endpoint_for_display]. Return the full endpoint URL that should be shown and saved in Settings.
- `embedding_endpoint_validation_error(provider: str | None, base_url: str | None) -> str | None` — [deeptutor/services/config/embedding_endpoint.py:embedding_endpoint_validation_error]. Validate that known providers use the exact endpoint path shown to users.
- `ImageDescriptionModelSelection` (BaseModel) — [deeptutor/services/config/image_description.py:ImageDescriptionModelSelection]. Reference a configured vision model without changing the chat default.
- `normalize_image_description_model(value: object) -> dict[str, str] | None` — [deeptutor/services/config/image_description.py:normalize_image_description_model].
- `KnowledgeBaseConfigService` — [deeptutor/services/config/knowledge_base_config.py:KnowledgeBaseConfigService].
- `KnowledgeBaseConfigService.__init__(self, config_path: Path | None=None)` — [deeptutor/services/config/knowledge_base_config.py:KnowledgeBaseConfigService.__init__].
- `get_kb_config_service() -> KnowledgeBaseConfigService` — [deeptutor/services/config/knowledge_base_config.py:get_kb_config_service].
- `LaunchSettings` — [deeptutor/services/config/launch_settings.py:LaunchSettings].
- `load_launch_settings(project_root: Path | None=None) -> LaunchSettings` — [deeptutor/services/config/launch_settings.py:load_launch_settings]. Load ports and UI language for launcher-style entry points.
- `LightRagModelSelection` (BaseModel) — [deeptutor/services/config/lightrag_roles.py:LightRagModelSelection]. Identify a catalog model and its optional reasoning selection.
- `LightRagRoleModel` (_LightRagRoleSettings) — [deeptutor/services/config/lightrag_roles.py:LightRagRoleModel]. Configure a text role through base inheritance or an explicit model.
- `LightRagVisionModel` (_LightRagRoleSettings) — [deeptutor/services/config/lightrag_roles.py:LightRagVisionModel]. Configure disabled, inherited, or explicit vision model execution.
- `LightRagRoleModels` (BaseModel) — [deeptutor/services/config/lightrag_roles.py:LightRagRoleModels]. Group the independent base model and its four role overrides.
- `LightRagIndexingVision` (BaseModel) — [deeptutor/services/config/lightrag_roles.py:LightRagIndexingVision]. Represent an explicitly enabled or disabled indexing vision model.
- `LightRagIndexingSelection` (BaseModel) — [deeptutor/services/config/lightrag_roles.py:LightRagIndexingSelection]. Resolved create/rebuild overrides, without mutable engine inheritance.
- `get_runtime_settings_dir(project_root: Path | None=None) -> Path` — [deeptutor/services/config/loader.py:get_runtime_settings_dir]. Return the canonical runtime settings directory under ``data/user/settings``.
- `resolve_config_path(config_file: str, project_root: Path | None=None) -> tuple[Path, bool]` — [deeptutor/services/config/loader.py:resolve_config_path]. Resolve *config_file* inside ``data/user/settings/``.
- `load_config_with_main(config_file: str, project_root: Path | None=None) -> dict[str, Any]` — [deeptutor/services/config/loader.py:load_config_with_main]. Load configuration file, automatically merge with main.yaml common configuration
- `async load_config_with_main_async(config_file: str, project_root: Path | None=None) -> dict[str, Any]` — [deeptutor/services/config/loader.py:load_config_with_main_async]. Async version of load_config_with_main for non-blocking file operations.
- `get_path_from_config(config: dict[str, Any], path_key: str, default: str=None) -> str` — [deeptutor/services/config/loader.py:get_path_from_config]. Get path from configuration.
- `parse_language(language: Any) -> str` — [deeptutor/services/config/loader.py:parse_language]. Unified language configuration parser, supports multiple input formats
- `get_agent_params(module_name: str) -> dict` — [deeptutor/services/config/loader.py:get_agent_params]. Get agent parameters (temperature, max_tokens) for a specific module.
- `get_capability_params(capability: str) -> dict[str, Any]` — [deeptutor/services/config/loader.py:get_capability_params]. Read one capability's per-stage settings from agents.yaml.
- `get_chat_params() -> dict[str, Any]` — [deeptutor/services/config/loader.py:get_chat_params]. Read ``capabilities.chat`` from agents.yaml with deep-merged defaults.
- `redact_catalog_secrets(catalog: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/model_catalog.py:redact_catalog_secrets]. Return an API-safe catalog without mutating stored configuration.
- `restore_catalog_secrets(proposed_catalog: dict[str, Any], current_catalog: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/model_catalog.py:restore_catalog_secrets]. Replace secret placeholders with stored values from the same profile.
- `ModelCatalogService` — [deeptutor/services/config/model_catalog.py:ModelCatalogService].
- `ModelCatalogService.__init__(self, path: Path | None=None)` — [deeptutor/services/config/model_catalog.py:ModelCatalogService.__init__].
- `ModelCatalogService.load(self) -> dict[str, Any]` — [deeptutor/services/config/model_catalog.py:ModelCatalogService.load].
- `ModelCatalogService.save(self, catalog: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/model_catalog.py:ModelCatalogService.save].
- `ModelCatalogService.update(self, mutator: Callable[[dict[str, Any]], None]) -> dict[str, Any]` — [deeptutor/services/config/model_catalog.py:ModelCatalogService.update].
- `get_model_catalog_service() -> ModelCatalogService` — [deeptutor/services/config/model_catalog.py:get_model_catalog_service].
- `normalize_origin(value: Any) -> str` — [deeptutor/services/config/origins.py:normalize_origin]. Normalize a browser Origin value for CORS allowlists.
- `normalize_origins(value: Any) -> list[str]` — [deeptutor/services/config/origins.py:normalize_origins].
- `provider_source(catalog: dict, ref: dict) -> tuple[dict, str | None]` — [deeptutor/services/config/provider_links.py:provider_source].
- `provider_endpoint(url: str, source_service: str | None, service: str, binding: str='custom') -> str` — [deeptutor/services/config/provider_links.py:provider_endpoint]. Keep legacy endpoints exact for their original use; derive only new uses.
- `resolve_profile_provider(catalog: dict, service: str, profile: dict, model: dict | None=None) -> dict` — [deeptutor/services/config/provider_links.py:resolve_profile_provider].
- `referenced_models(catalog: dict, ref: dict) -> list[tuple[str, str, str | None]]` — [deeptutor/services/config/provider_links.py:referenced_models].
- `SearchProviderSpec` — [deeptutor/services/config/provider_runtime.py:SearchProviderSpec]. Single web-search-provider metadata entry.
- `search_provider_spec(provider: str | None) -> SearchProviderSpec | None` — [deeptutor/services/config/provider_runtime.py:search_provider_spec]. Look up a provider's spec, or ``None`` for unknown/deprecated names.
- `supported_search_providers_hint() -> str` — [deeptutor/services/config/provider_runtime.py:supported_search_providers_hint]. Human-readable provider list for error messages and CLI output.
- `EmbeddingProviderSpec` — [deeptutor/services/config/provider_runtime.py:EmbeddingProviderSpec]. Single embedding-provider metadata entry.
- `VoiceProviderSpec` — [deeptutor/services/config/provider_runtime.py:VoiceProviderSpec]. Metadata for one TTS or STT provider entry.
- `GenerationProviderSpec` — [deeptutor/services/config/provider_runtime.py:GenerationProviderSpec]. Metadata for one image- or video-generation provider entry.
- `NormalizedProviderConfig` — [deeptutor/services/config/provider_runtime.py:NormalizedProviderConfig]. Normalized provider configuration input.
- `ResolvedLLMConfig` — [deeptutor/services/config/provider_runtime.py:ResolvedLLMConfig]. Resolved runtime LLM config used by get_llm_config/factory.
- `ResolvedEmbeddingConfig` — [deeptutor/services/config/provider_runtime.py:ResolvedEmbeddingConfig]. Resolved runtime embedding config.
- `ResolvedSearchConfig` — [deeptutor/services/config/provider_runtime.py:ResolvedSearchConfig]. Resolved runtime web-search config.
- `resolve_llm_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None, llm_selection: dict[str, Any] | LLMSelection | None=None, service_name: str='llm') -> ResolvedLLMConfig` — [deeptutor/services/config/provider_runtime.py:resolve_llm_runtime_config]. Resolve active LLM config with TutorBot-style provider matching.
- `resolve_embedding_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> ResolvedEmbeddingConfig` — [deeptutor/services/config/provider_runtime.py:resolve_embedding_runtime_config]. Resolve active embedding config using provider-runtime normalization.
- `resolve_tts_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> TTSConfig` — [deeptutor/services/config/provider_runtime.py:resolve_tts_runtime_config]. Resolve the active text-to-speech config from the model catalog.
- `resolve_stt_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> STTConfig` — [deeptutor/services/config/provider_runtime.py:resolve_stt_runtime_config]. Resolve the active speech-to-text config from the model catalog.
- `resolve_imagegen_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> ImagegenConfig` — [deeptutor/services/config/provider_runtime.py:resolve_imagegen_runtime_config]. Resolve the active text-to-image config from the model catalog.
- `resolve_videogen_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> VideogenConfig` — [deeptutor/services/config/provider_runtime.py:resolve_videogen_runtime_config]. Resolve the active text-to-video config from the model catalog.
- `search_provider_credentials(provider: str, catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> tuple[str, str]` — [deeptutor/services/config/provider_runtime.py:search_provider_credentials]. Return ``(api_key, base_url)`` from the search profile targeting *provider*.
- `search_missing_credential(provider: str, api_key: str, base_url: str) -> str | None` — [deeptutor/services/config/provider_runtime.py:search_missing_credential]. Name the connection field *provider* needs but does not have.
- `search_fallback_candidates(requested: str, catalog: dict[str, Any] | None=None) -> list[str]` — [deeptutor/services/config/provider_runtime.py:search_fallback_candidates]. Ordered providers to try after *requested* fails at runtime.
- `resolve_search_runtime_config(catalog: dict[str, Any] | None=None, *, service: ModelCatalogService | None=None) -> ResolvedSearchConfig` — [deeptutor/services/config/provider_runtime.py:resolve_search_runtime_config]. Resolve active web-search config with TutorBot-style fallback behavior.
- `search_provider_state(provider: str | None) -> str` — [deeptutor/services/config/provider_runtime.py:search_provider_state]. Return provider status class for UI/CLI/system output.
- `readiness_row(row_id: str, section: str, label: str, state: ReadinessState, detail_code: str, *, enabled: bool, available: bool, configured: bool, verified: bool, required: bool=False) -> dict[str, Any]` — [deeptutor/services/config/readiness.py:readiness_row].
- `catalog_service_rows(catalog: dict[str, Any], *, required_services: frozenset[str] | set[str]=REQUIRED_CATALOG_SERVICES) -> list[dict[str, Any]]` — [deeptutor/services/config/readiness.py:catalog_service_rows]. Classify catalog services without returning any configured value.
- `document_parser_rows(entries: list[dict[str, Any]], selected_engine: str, readiness: dict[str, dict[str, Any]], *, selected_remote_reachable: bool | None=None) -> list[dict[str, Any]]` — [deeptutor/services/config/readiness.py:document_parser_rows].
- `knowledge_base_rows(entries: list[dict[str, Any]]) -> list[dict[str, Any]]` — [deeptutor/services/config/readiness.py:knowledge_base_rows].
- `visualizer_rows(entries: list[dict[str, Any]], *, manim_available: bool) -> list[dict[str, Any]]` — [deeptutor/services/config/readiness.py:visualizer_rows].
- `tool_rows(enabled_tools: list[str], dependency_rows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]` — [deeptutor/services/config/readiness.py:tool_rows]. Classify the user-toggleable chat tools against their backing service.
- `video_learning_rows(settings: dict[str, Any]) -> list[dict[str, Any]]` — [deeptutor/services/config/readiness.py:video_learning_rows].
- `coordination_rows(*, backend: str, backend_workers: int, redis_configured: bool, redis_reachable: bool) -> tuple[list[dict[str, Any]], list[dict[str, str]]]` — [deeptutor/services/config/readiness.py:coordination_rows].
- `row_severity(row: dict[str, Any]) -> Severity | None` — [deeptutor/services/config/readiness.py:row_severity]. Grade one row, or return ``None`` when nothing is wrong with it.
- `readiness_snapshot(rows: list[dict[str, Any]], *, extra_notices: list[dict[str, str]] | None=None) -> dict[str, Any]` — [deeptutor/services/config/readiness.py:readiness_snapshot].
- `async build_settings_readiness() -> dict[str, Any]` — [deeptutor/services/config/readiness.py:build_settings_readiness]. Build the current admin-scoped readiness matrix.
- `RuntimeSettingsService` — [deeptutor/services/config/runtime_settings.py:RuntimeSettingsService]. JSON-backed runtime settings rooted in data/user/settings.
- `RuntimeSettingsService.__init__(self, settings_dir: Path, *, process_env: dict[str, str] | None=None) -> None` — [deeptutor/services/config/runtime_settings.py:RuntimeSettingsService.__init__].
- `get_runtime_settings_service() -> RuntimeSettingsService` — [deeptutor/services/config/runtime_settings.py:get_runtime_settings_service].
- `ensure_runtime_settings_files() -> None` — [deeptutor/services/config/runtime_settings.py:ensure_runtime_settings_files]. Create missing JSON settings files using migration/default rules.
- `load_system_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_system_settings].
- `ChatAttachmentLimits` — [deeptutor/services/config/runtime_settings.py:ChatAttachmentLimits]. Effective chat-attachment policy, in enforcement-ready units.
- `get_chat_attachment_limits() -> ChatAttachmentLimits` — [deeptutor/services/config/runtime_settings.py:get_chat_attachment_limits]. Resolve the chat attachment policy from system.json (+ env overrides).
- `compute_ws_max_size(max_total_bytes: int) -> int` — [deeptutor/services/config/runtime_settings.py:compute_ws_max_size]. WebSocket message ceiling that fits a full attachment batch.
- `get_prior_image_reinject_limit() -> int` — [deeptutor/services/config/runtime_settings.py:get_prior_image_reinject_limit]. How many earlier images a later turn re-attaches.
- `get_ws_max_size() -> int` — [deeptutor/services/config/runtime_settings.py:get_ws_max_size]. Frame ceiling for the current settings — wire into every uvicorn launch.
- `load_auth_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_auth_settings].
- `load_integrations_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_integrations_settings].
- `load_mineru_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_mineru_settings].
- `load_llamaindex_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_llamaindex_settings].
- `load_graphrag_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_graphrag_settings].
- `load_query_rewrite_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_query_rewrite_settings].
- `load_lightrag_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_lightrag_settings].
- `load_lightrag_server_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_lightrag_server_settings].
- `load_document_parsing_settings() -> dict[str, Any]` — [deeptutor/services/config/runtime_settings.py:load_document_parsing_settings].
- `export_runtime_settings_to_env(*, overwrite: bool=True) -> dict[str, str]` — [deeptutor/services/config/runtime_settings.py:export_runtime_settings_to_env].
- `SettingsDraftService` — [deeptutor/services/config/settings_draft.py:SettingsDraftService]. Read/write the unapplied settings envelope.
- `SettingsDraftService.__init__(self, path: Path)` — [deeptutor/services/config/settings_draft.py:SettingsDraftService.__init__].
- `SettingsDraftService.load(self) -> dict[str, Any]` — [deeptutor/services/config/settings_draft.py:SettingsDraftService.load].
- `SettingsDraftService.save(self, draft: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/settings_draft.py:SettingsDraftService.save].
- `is_empty_draft(draft: dict[str, Any] | None) -> bool` — [deeptutor/services/config/settings_draft.py:is_empty_draft].
- `redact_draft(draft: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/settings_draft.py:redact_draft]. Return an API-safe envelope.
- `merge_draft_secrets(proposed: dict[str, Any], stored: dict[str, Any], live_catalog: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/config/settings_draft.py:merge_draft_secrets]. Resolve masked credentials in an incoming draft.
- `get_settings_draft_service() -> SettingsDraftService` — [deeptutor/services/config/settings_draft.py:get_settings_draft_service]. Drafts belong to the acting user, including personal UI preferences.
- `SettingsPreset` — [deeptutor/services/config/settings_presets.py:SettingsPreset]. One static preset and the draft payload it can stage.
- `list_settings_presets() -> list[dict[str, Any]]` — [deeptutor/services/config/settings_presets.py:list_settings_presets]. Return the stable, review-only preset catalog.
- `get_settings_preset(preset_id: str) -> SettingsPreset | None` — [deeptutor/services/config/settings_presets.py:get_settings_preset].
- `SettingsProfileError` (ValueError) — [deeptutor/services/config/settings_profile.py:SettingsProfileError]. The submitted profile is not an export produced by this schema.
- `export_settings_profile(*, service: RuntimeSettingsService | None=None, catalog: dict[str, Any] | None=None) -> dict[str, Any]` — [deeptutor/services/config/settings_profile.py:export_settings_profile]. Return the effective, value-free profile for API export.
- `review_settings_profile_import(payload: dict[str, Any], *, service: RuntimeSettingsService | None=None, catalog: dict[str, Any] | None=None) -> dict[str, Any]` — [deeptutor/services/config/settings_profile.py:review_settings_profile_import]. Validate an exported profile and compare it with effective settings.
- `SettingChoice` — [deeptutor/services/config/settings_spec.py:SettingChoice]. One selectable value, shaped so it can be rendered as an ask_user option.
- `ProbeResult` — [deeptutor/services/config/settings_spec.py:ProbeResult]. Outcome of a pre-commit connectivity check.
- `SettingSpec` — [deeptutor/services/config/settings_spec.py:SettingSpec]. One writable knob, self-contained enough that tools stay generic.
- `setting_specs() -> dict[str, SettingSpec]` — [deeptutor/services/config/settings_spec.py:setting_specs]. All writable rows, keyed by ``key``, in stable presentation order.
- `get_setting_spec(key: str) -> SettingSpec | None` — [deeptutor/services/config/settings_spec.py:get_setting_spec].
- `specs_for_area(area: str) -> tuple[SettingSpec, ...]` — [deeptutor/services/config/settings_spec.py:specs_for_area].
- `TestRun` — [deeptutor/services/config/test_runner.py:TestRun].
- `ConfigTestRunner` — [deeptutor/services/config/test_runner.py:ConfigTestRunner].
- `ConfigTestRunner.__init__(self) -> None` — [deeptutor/services/config/test_runner.py:ConfigTestRunner.__init__].
- `ConfigTestRunner.start(self, service: str, catalog: dict[str, Any] | None=None) -> TestRun` — [deeptutor/services/config/test_runner.py:ConfigTestRunner.start].
- `ConfigTestRunner.get(self, run_id: str) -> TestRun` — [deeptutor/services/config/test_runner.py:ConfigTestRunner.get].
- `get_config_test_runner() -> ConfigTestRunner` — [deeptutor/services/config/test_runner.py:get_config_test_runner].


### Data shapes

- [deeptutor/services/config/context_window_detection.py:ContextWindowDetectionResult]: `context_window: int`; `source: str`; `detail: str`; `detected_at: str`.
- [deeptutor/services/config/launch_settings.py:LaunchSettings]: `backend_port: int`; `frontend_port: int`; `language: str`; `source: str`; `settings_dir: Path`; `interface_json_path: Path`; `system_json_path: Path`.
- [deeptutor/services/config/provider_runtime.py:SearchProviderSpec]: `label: str`; `requires_api_key: bool = False`; `requires_base_url: bool = False`; `soft_fallback: bool = True`; `supports_answer: bool = False`.
- [deeptutor/services/config/provider_runtime.py:EmbeddingProviderSpec]: `label: str`; `default_api_base: str`; `keywords: tuple[str, ...]`; `is_local: bool`; `adapter: str = 'openai_compat'`; `mode: str = 'standard'`; `default_model: str = ''`; `default_dim: int = 0`; `max_batch_items: int = 256`; `multimodal: bool = False`.
- [deeptutor/services/config/provider_runtime.py:VoiceProviderSpec]: `label: str`; `default_api_base: str`; `adapter: str = 'openai_compat'`; `auth_style: str = AUTH_BEARER`; `default_model: str = ''`; `default_voice: str = ''`; `request_style: str = STT_MULTIPART`; `is_local: bool = False`.
- [deeptutor/services/config/provider_runtime.py:GenerationProviderSpec]: `label: str`; `default_api_base: str`; `adapter: str = 'openai_compat'`; `auth_style: str = AUTH_BEARER`; `default_model: str = ''`; `is_local: bool = False`.
- [deeptutor/services/config/provider_runtime.py:NormalizedProviderConfig]: `name: str`; `api_key: str | list[str] = ''`; `api_base: str | None = None`; `api_version: str | None = None`; `extra_headers: dict[str, str] | None = None`.
- [deeptutor/services/config/provider_runtime.py:ResolvedLLMConfig]: `model: str`; `provider_name: str`; `provider_mode: str`; `binding_hint: str | None = None`; `binding: str = 'openai'`; `api_key: str | list[str] = ''`; `base_url: str | None = None`; `effective_url: str | None = None`; `api_version: str | None = None`; `extra_headers: dict[str, str] = field(default_factory=dict)`; `wire_api: str = 'auto'`; `api_format: str = 'auto'`; `reasoning_effort: str | None = None`; `context_window: int | None = None`; `capabilities: dict[str, bool] = field(default_factory=dict)`.
- [deeptutor/services/config/provider_runtime.py:ResolvedEmbeddingConfig]: `model: str`; `provider_name: str`; `provider_mode: str`; `binding_hint: str | None = None`; `binding: str = 'openai'`; `api_key: str | list[str] = ''`; `base_url: str | None = None`; `effective_url: str | None = None`; `api_version: str | None = None`; `extra_headers: dict[str, str] = field(default_factory=dict)`; `dimension: int = 0`; `send_dimensions: bool | None = None`; `request_timeout: int = 60`; `batch_size: int = 10`; `batch_delay: float = 0.0`.
- [deeptutor/services/config/provider_runtime.py:ResolvedSearchConfig]: `provider: str`; `requested_provider: str`; `api_key: str = ''`; `base_url: str = ''`; `max_results: int = 5`; `proxy: str | None = None`; `unsupported_provider: bool = False`; `deprecated_provider: bool = False`; `missing_credentials: bool = False`; `fallback_reason: str | None = None`.
- [deeptutor/services/config/runtime_settings.py:ChatAttachmentLimits]: `max_file_bytes: int`; `max_total_bytes: int`; `max_chars_per_doc: int`; `max_chars_total: int`.
- [deeptutor/services/config/settings_presets.py:SettingsPreset]: `id: str`; `label: str`; `description: str`; `resource_cost: str`; `credentials: tuple[str, ...]`; `prerequisites: tuple[str, ...]`; `unlocked_features: tuple[str, ...]`; `parser_engine: str`; `tools: tuple[str, ...]`.
- [deeptutor/services/config/settings_spec.py:SettingChoice]: `value: str`; `label: str`; `description: str = ''`; `available: bool = True`; `current: bool = False`.
- [deeptutor/services/config/settings_spec.py:ProbeResult]: `ok: bool`; `detail: str = ''`; `elapsed_ms: int = 0`.
- [deeptutor/services/config/settings_spec.py:SettingSpec]: `key: str`; `area: Area`; `scope: Scope`; `effect: Effect`; `label: str`; `summary: str`; `read: Callable[[], str]`; `choices: Callable[[], tuple[SettingChoice, ...]]`; `write: Callable[[str], None]`; `validate: Callable[[str], str | None] | None = None`; `probe: Callable[[str], Awaitable[ProbeResult]] | None = None`; `effect_detail: str = ''`; `metadata: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/config/test_runner.py:TestRun]: `id: str`; `service: str`; `status: str = 'running'`; `events: list[dict[str, Any]] = field(default_factory=list)`; `lock: Lock = field(default_factory=Lock)`; `cancelled: bool = False`; `persist_results: bool = True`.


### Legacy YAML exception

The canonical catalog/runtime-service settings are JSON, but agent budgets and legacy main runtime behavior remain YAML. Memory settings call ConfigManager, whose singleton constructor defaults project_root from its source location and resolves main.yaml beneath that root; it does not follow the active memory PathService override. Its actual load/save path is lock-protected YAML with tempfile/fsync/replace [deeptutor/utils/config_manager.py:ConfigManager.__init__], [deeptutor/utils/config_manager.py:ConfigManager.load_config], [deeptutor/utils/config_manager.py:ConfigManager.save_config].

### Additional caller-facing methods

- `ResolvedSearchConfig.status(self) -> str` — [deeptutor/services/config/provider_runtime.py:ResolvedSearchConfig.status].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.context`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.paths`, `deeptutor.multi_user.personal_models`, `deeptutor.runtime.coordination.redis`, `deeptutor.runtime.home`, `deeptutor.services.embedding.client`, `deeptutor.services.embedding.config`, `deeptutor.services.file_io`, `deeptutor.services.imagegen`, `deeptutor.services.imagegen.config`, `deeptutor.services.keypool`, `deeptutor.services.llm`, `deeptutor.services.llm.capabilities`, `deeptutor.services.llm.config`, `deeptutor.services.llm.context_window`, `deeptutor.services.llm.factory`, `deeptutor.services.llm.openai_http_client`, `deeptutor.services.llm.utils`, `deeptutor.services.model_selection`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.model_selection.tasks`, `deeptutor.services.parsing.engines._install`, `deeptutor.services.parsing.engines.docling.remote`, `deeptutor.services.parsing.engines.factory`, `deeptutor.services.parsing.engines.tika.remote`, `deeptutor.services.path_service`, `deeptutor.services.prompt.language`, `deeptutor.services.provider_registry`, `deeptutor.services.rag.embedding_binding`, `deeptutor.services.rag.factory`, `deeptutor.services.rag.preflight`, `deeptutor.services.settings.interface_settings`, `deeptutor.services.settings.provider_probe`, `deeptutor.services.setup.init`, `deeptutor.services.videogen`, `deeptutor.services.videogen.config`, `deeptutor.services.voice`, `deeptutor.services.voice.config`, `deeptutor.services.voice.options`, `deeptutor.tools.builtin`, `deeptutor.utils.config_manager`, `deeptutor.video_learning`, `deeptutor.visualizers.registry`.
- Observed consumers (static absolute imports): `deeptutor_cli/config_cmd.py`, `deeptutor_cli/init_cmd.py`, `deeptutor_cli/init_wizard.py`, `deeptutor_cli/main.py`, `deeptutor_cli/setup_config.py`, `deeptutor/agents/base_agent.py`, `deeptutor/api/main.py`, `deeptutor/api/run_server.py`, `deeptutor/api/security_guard.py`, `deeptutor/app/container.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/knowledge/manager.py`, `deeptutor/learning/prompts.py`, `deeptutor/logging/config.py`, `deeptutor/multi_user/model_access.py`, `deeptutor/multi_user/personal_models.py`, `deeptutor/reading/captions.py`, `deeptutor/reading/ingestion.py`, `deeptutor/runtime/cache_reset.py`, `deeptutor/runtime/launcher.py`, `deeptutor/services/auth.py`, `deeptutor/services/doctor.py`, `deeptutor/services/pocketbase_client.py`, `deeptutor/tools/brainstorm.py`, `deeptutor/tools/reason.py`, `deeptutor/tools/tex_chunker.py`, `deeptutor/utils/config_manager.py`, `deeptutor/utils/document_extractor.py`, `deeptutor/agents/_shared/tool_runtime.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/capability.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/capability.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/agents/visualize/capability.py`, `deeptutor/api/routers/auth.py`, `deeptutor/api/routers/capabilities_settings.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/multi_user.py`, `deeptutor/api/routers/partners.py`, `deeptutor/api/routers/question.py`, `deeptutor/api/routers/quiz_judge.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/system.py`, `deeptutor/api/routers/tools.py`, `deeptutor/capabilities/audio_overview/pipeline.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/setup/access.py`, `deeptutor/capabilities/setup/apply.py`, `deeptutor/capabilities/setup/binding.py`, `deeptutor/capabilities/setup/jobs.py`, `deeptutor/capabilities/setup/tools.py`, `deeptutor/capabilities/solve/capability.py`, `deeptutor/runtime/agentic/client.py`, `deeptutor/services/codex_auth/service.py`, `deeptutor/services/embedding/client.py`, `deeptutor/services/embedding/config.py`, `deeptutor/services/embedding/request_options.py`, `deeptutor/services/imagegen/__init__.py`, `deeptutor/services/llm/cloud_provider.py`, `deeptutor/services/llm/config.py`, `deeptutor/services/llm/image_description.py`, `deeptutor/services/llm/openai_http_client.py`, `deeptutor/services/model_selection/llm.py`, `deeptutor/services/model_selection/runtime.py`, `deeptutor/services/model_selection/tasks.py`, `deeptutor/services/parsing/service.py`, `deeptutor/services/partners/commands.py`, `deeptutor/services/prompt/manager.py`, `deeptutor/services/rag/embedding_binding.py`, `deeptutor/services/rag/factory.py`, `deeptutor/services/rag/preflight.py`, `deeptutor/services/rag/query_rewrite.py`, `deeptutor/services/search/__init__.py`, `deeptutor/services/search/base.py`, `deeptutor/services/session/__init__.py`, `deeptutor/services/session/attachment_parsing.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/settings/provider_edit.py`, `deeptutor/services/settings/provider_probe.py`, `deeptutor/services/settings/registry_edit.py`, `deeptutor/services/settings/service_preview.py`, `deeptutor/services/setup/init.py`, `deeptutor/services/storage/attachment_store.py`, `deeptutor/services/videogen/__init__.py`, `deeptutor/services/voice/__init__.py`, `deeptutor/services/voice/discovery.py`, `deeptutor/services/voice/preview.py`, `deeptutor/tools/question/question_extractor.py`, `deeptutor/services/embedding/adapters/dashscope_native.py`, `deeptutor/services/embedding/adapters/gemini.py`, `deeptutor/services/parsing/engines/factory.py`, `deeptutor/services/search/providers/__init__.py`, `deeptutor/services/session/turns/request_preparer.py`, `deeptutor/services/parsing/engines/docling/config.py`, `deeptutor/services/parsing/engines/liteparse/config.py`, `deeptutor/services/parsing/engines/markitdown/config.py`, `deeptutor/services/parsing/engines/mineru/config.py`, `deeptutor/services/parsing/engines/pymupdf4llm/config.py`, `deeptutor/services/parsing/engines/tika/config.py`, `deeptutor/services/rag/pipelines/graphrag/compatibility.py`, `deeptutor/services/rag/pipelines/graphrag/config.py`, `deeptutor/services/rag/pipelines/graphrag/provider.py`, `deeptutor/services/rag/pipelines/ima/config.py`, `deeptutor/services/rag/pipelines/lightrag/config.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/roles.py`, `deeptutor/services/rag/pipelines/llamaindex/config.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py`, `deeptutor/services/rag/pipelines/pageindex/client.py`, `deeptutor/services/rag/pipelines/pageindex/config.py`, `deeptutor/services/rag/pipelines/pageindex/pipeline.py`.

### Lesson experience flags (spec/egm/design_draft.md TP12)

- **Setting.** `DEFAULT_SYSTEM_SETTINGS["lesson_experience"]` defaults `explorations`, `reader`, `generation`, `selection_actions`, `explainer`, `quiet` and `interactive` to `True` (see "Supported lesson defaults" above) and `figures` to `False`, normalised per key with `_coerce_bool` in `_normalize_system`, so a settings file that lacks a key takes that key's default. `selection_actions` (Slice 2, learning actions on a selection) takes effect only together with `explorations`. `figures` (typed lesson figures, contract `fig1`) is opt-in; `/api/sessions/capabilities` reports it only while `reader` is on.
- **Env overrides:** `DEEPTUTOR_LESSON_EXPLORATIONS`, `DEEPTUTOR_LESSON_READER`, `DEEPTUTOR_LESSON_GENERATION`, `DEEPTUTOR_LESSON_SELECTION_ACTIONS`, `DEEPTUTOR_LESSON_EXPLAINER`, `DEEPTUTOR_LESSON_QUIET`, `DEEPTUTOR_LESSON_INTERACTIVE` and `DEEPTUTOR_LESSON_FIGURES`.
- **Reader.** `[deeptutor/services/config/runtime_settings.py:lesson_flags]` reads the booleans at call time, so no restart is needed.
- **Admin view.** `lesson_experience` is listed in `settings_profile._SYSTEM_FIELDS`.

## Invariants

- Runtime settings live below the active user's settings directory; use get_model_catalog_service instead of the import-time fallback catalog path [deeptutor/services/config/model_catalog.py:get_model_catalog_service].
- Secret placeholders restore values only from matching connection/profile ids [deeptutor/services/config/model_catalog.py:restore_catalog_secrets].
- api_format and legacy wire_api are normalized together [deeptutor/services/config/model_catalog.py:_normalize_profile_api_format].
- Search is not a connectable model service and cannot inherit another provider namespace's credentials [deeptutor/services/config/model_catalog.py:CONNECTABLE_SERVICES].
- agents.yaml owns temperature/token budgets, main.yaml runtime caps/timeouts/modes; unknown stage keys are filtered [deeptutor/services/config/loader.py:get_capability_params].
- Legacy MinerU settings migrate into document_parsing.json without changing the selected engine; fresh installs use text_only [deeptutor/services/config/runtime_settings.py:RuntimeSettingsService].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if (self.mode == 'model') != (self.selection is not None)` | `ValueError` — Only an explicit model role requires a model selection. | [deeptutor/services/config/lightrag_roles.py:_LightRagRoleSettings.check_selection] |
| `if self.selection is not None and self.selection.reasoning_effort is not None` | `ValueError` — Set role reasoning_effort on the role, not its model selection. | [deeptutor/services/config/lightrag_roles.py:_LightRagRoleSettings.check_selection] |
| `if not path.exists()` | `FileNotFoundError` | [deeptutor/services/config/loader.py:get_agent_params] |
| `if service_name == 'task' and llm_selection is None; if task.get('mode') == 'reference'; if not llm_selection` | `ValueError` — Choose a task model from a configured provider. | [deeptutor/services/config/provider_runtime.py:resolve_llm_runtime_config] |
| `if not resolved_model` | `ValueError` — No active embedding model is configured. Set it in Settings > Embedding models. | [deeptutor/services/config/provider_runtime.py:resolve_embedding_runtime_config] |
| `if path.exists(); if not isinstance(loaded, dict)` | `ValueError` — LightRAG settings must be an object. | [deeptutor/services/config/runtime_settings.py:RuntimeSettingsService.load_lightrag] |
| `if type(version) is not int or version not in {1, 2}` | `ValueError` — Unsupported LightRAG settings version. | [deeptutor/services/config/runtime_settings.py:RuntimeSettingsService._normalize_lightrag] |
| `if not isinstance(payload, dict)` | `SettingsProfileError` — profile payload must be an object | [deeptutor/services/config/settings_profile.py:review_settings_profile_import] |
| `if payload.get('schema_version') != PROFILE_SCHEMA_VERSION` | `SettingsProfileError` | [deeptutor/services/config/settings_profile.py:review_settings_profile_import] |
| `else of service == 'llm'; else of service == 'task'; else of service == 'embedding'; else of service == 'search'; else of service == 'tts'; else of service == 'stt'; else of service == 'imagegen'; else of service == 'videogen'` | `ValueError` | [deeptutor/services/config/test_runner.py:ConfigTestRunner._run_sync] |
| `if not snippet` | `ValueError` — LLM returned an empty response. | [deeptutor/services/config/test_runner.py:ConfigTestRunner._test_llm] |

## Side Effects

Reads/writes/migrates JSON/YAML settings and model catalog with atomic replacement; exports selected settings into process environment for SDK compatibility, invalidates runtime caches and performs explicit provider diagnostics. Readiness is value-free but probes may make network calls. Module constants/service caches retain process state; reading config modules can initialize scoped paths.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/config`. This command was not run for this documentation task.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`deeptutor/services/config/runtime_settings.py` adds closed `responsibility_lifecycle`: default `{mode: off, profile: null}`, or explicit inspection/evaluation with evaluation-v1. It is restart-bound, not an environment authority override. No missing marker/default may synthesize admission identity or expiry. Exact operator marker at `<DEEPTUTOR_HOME>/data/system/aven/evaluation.json` binds synthetic UIDs, store/instance, issued/evaluation/inspection times, qualified-local storage and full caps.2 h writes plus 30 min inspection; restart/revision cannot extend them. Native auth, one worker/no reload, strict SQLite floor and local filesystem qualification must pass. [Responsibility config owner](responsibility.md) describes refusal and initialization; no production activation by this setting.

## Read-only selection snapshots — 2026-11-12

`ModelCatalogService.read_selection_snapshot()` reads the installed JSON under the catalog instance lock and returns detached data. Missing, empty, unreadable or unparseable catalogs produce an empty snapshot. The read preserves explicit active profile/model IDs. The separate LLM picker projection normalizes a detached copy of the LLM service and its referenced provider sources and uses the same stable legacy IDs as the subsequent persisted load. Picker normalization applies the ordinary loader's connection overrides before grant filtering. Explicit voice evidence stays in the original snapshot.

`resolve_connections(catalog, *, exact=False)` mirrors linked credentials into detached profiles. The selection snapshot uses `exact=True` to mirror only identified, unambiguous installed connections and preserve dangling or ambiguous references for rejection. Existing draft and runtime callers keep the default resolution behavior. The voice selection service checks the snapshot's explicit target against its native adapter and passes the checked snapshot to guarded execution.
