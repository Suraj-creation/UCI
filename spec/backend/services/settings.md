# services/settings

## Overview

Settings helpers expose per-user interface preferences and provider probes. Interface persistence is JSON; response language is separate from UI language and optional tools pass both runtime catalog and admin grants.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/settings/__init__.py` | User interface (UI) settings helpers. |
| `deeptutor/services/settings/interface_settings.py` | Interface (UI) settings reader. |
| `deeptutor/services/settings/provider_edit.py` | Apply one provider editor without migrating or replacing the catalog. |
| `deeptutor/services/settings/provider_probe.py` | Read-only provider connectivity and model discovery, without a model invocation. |
| `deeptutor/services/settings/registry_edit.py` | Scoped provider/model edits over the existing, lossless model catalog. |
| `deeptutor/services/settings/service_preview.py` | Draft-only functional checks, with real results and bounded lifetimes. |
| `deeptutor/services/settings/starter_settings.py` | Starter-suggestion settings. |

## Interface

`get_ui_settings` supplies defaults; `atomic_update` serializes read/mutate/replace. Patch/replace/single-field APIs retain separate semantics. `sanitize_enabled_tools` and `get_enabled_optional_tools` normalize names/enforce grants. Probe helpers make provider calls.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `resolve_languages(saved: Mapping[str, Any]) -> dict[str, str]` — [deeptutor/services/settings/interface_settings.py:resolve_languages]. Normalize the two language fields out of a raw ``interface.json`` dict.
- `get_ui_settings() -> dict[str, Any]` — [deeptutor/services/settings/interface_settings.py:get_ui_settings]. Read UI settings from interface.json with defaults.
- `sanitize_enabled_tools(value: Any) -> list[str]` — [deeptutor/services/settings/interface_settings.py:sanitize_enabled_tools]. Normalize saved optional-tool names against the runtime catalog.
- `get_enabled_optional_tools() -> list[str]` — [deeptutor/services/settings/interface_settings.py:get_enabled_optional_tools]. Read the current user's enabled tools and apply the admin grant.
- `atomic_update(settings_file: Path, mutate: Callable[[dict[str, Any]], Mapping[str, Any]]) -> dict[str, Any]` — [deeptutor/services/settings/interface_settings.py:atomic_update]. Read, mutate and replace a settings file as one indivisible step.
- `update_ui_settings(patch: Mapping[str, Any]) -> dict[str, Any]` — [deeptutor/services/settings/interface_settings.py:update_ui_settings]. Merge ``patch`` into the stored settings, leaving every other field intact.
- `replace_ui_settings(settings: Mapping[str, Any]) -> dict[str, Any]` — [deeptutor/services/settings/interface_settings.py:replace_ui_settings]. Replace the stored settings wholesale (reset, and full-document saves).
- `set_ui_setting(key: str, value: Any) -> dict[str, Any]` — [deeptutor/services/settings/interface_settings.py:set_ui_setting]. Persist one field, leaving every other field intact.
- `get_ui_language(default: str='en') -> str` — [deeptutor/services/settings/interface_settings.py:get_ui_language]. Get current UI language.
- `get_response_language(default: str='en') -> str` — [deeptutor/services/settings/interface_settings.py:get_response_language]. Get the preferred reader-facing model output language.
- `merge_provider_edit(current: dict[str, Any], service: str, profile: dict[str, Any], *, connection: dict[str, Any] | None=None, active_model_id: str | None=None, activate: bool=False, stored_draft: dict[str, Any] | None=None) -> dict[str, Any]` — [deeptutor/services/settings/provider_edit.py:merge_provider_edit]. Keep existing IDs, other providers, defaults, and extension fields.
- `model_services(item: dict) -> list[str]` — [deeptutor/services/settings/provider_probe.py:model_services]. Classify explicit metadata, never a model name or a vision input alone.
- `detect_capabilities(items: list) -> list[dict]` — [deeptutor/services/settings/provider_probe.py:detect_capabilities].
- `discovery_request(binding: str, base_url: str, api_version: str='') -> tuple[str, dict]` — [deeptutor/services/settings/provider_probe.py:discovery_request]. Use vendor metadata on the configured host only; never infer another region.
- `test_search_access(binding: str, base_url: str, api_key: str | None, *, proxy: str='', max_results: int=1, require_results: bool=True, query: str='DeepTutor configuration health check')` — [deeptutor/services/settings/provider_probe.py:test_search_access]. Test exactly one search adapter, never a fallback or live credentials.
- `async probe_search_provider(binding: str, base_url: str, api_key: str | None, *, proxy: str='') -> dict` — [deeptutor/services/settings/provider_probe.py:probe_search_provider].
- `async probe_provider(binding: str, base_url: str, api_key: str | None=None, api_format: str='auto', extra_headers: dict[str, str] | None=None, api_version: str='') -> dict` — [deeptutor/services/settings/provider_probe.py:probe_provider]. A successful, recognized listing verifies access to that endpoint only.
- `merge_registry_edit(current, edit, *, stored_draft=None)` — [deeptutor/services/settings/registry_edit.py:merge_registry_edit]. Only the addressed entity changes. Models never submit credentials.
- `validate_input(service: str, text: str, audio: str, content_type: str) -> bytes` — [deeptutor/services/settings/service_preview.py:validate_input].
- `media_result(raw: bytes, content_type: str, kind: str) -> dict` — [deeptutor/services/settings/service_preview.py:media_result].
- `async preview_events(catalog: dict, service: str, profile_id: str, model_id: str | None, text: str, audio: bytes=b'', content_type: str='') -> AsyncIterator[dict]` — [deeptutor/services/settings/service_preview.py:preview_events].
- `get_starter_settings() -> dict[str, Any]` — [deeptutor/services/settings/starter_settings.py:get_starter_settings]. Current settings, with defaults filled in. Never raises.
- `save_starter_settings(settings: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/settings/starter_settings.py:save_starter_settings]. Persist *settings* (clamped) and return what was written.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.tool_access`, `deeptutor.response_languages`, `deeptutor.services.config.model_catalog`, `deeptutor.services.config.provider_links`, `deeptutor.services.config.provider_runtime`, `deeptutor.services.file_io`, `deeptutor.services.imagegen`, `deeptutor.services.llm.cloud_provider`, `deeptutor.services.llm.utils`, `deeptutor.services.model_selection.llm`, `deeptutor.services.model_selection.tasks`, `deeptutor.services.path_service`, `deeptutor.services.search.providers`, `deeptutor.services.search.providers.searxng`, `deeptutor.services.videogen`, `deeptutor.services.voice`, `deeptutor.services.voice.discovery`, `deeptutor.tools.builtin`.
- Observed consumers (static absolute imports): `deeptutor/learning/topic_naming.py`, `deeptutor/runtime/banner.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/i18n.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/services/suggestions.py`, `deeptutor/agents/question/coordinator.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/question.py`, `deeptutor/api/routers/quiz_judge.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/tools.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/capabilities/setup/binding.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/config/settings_spec.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/voice/__init__.py`, `deeptutor/services/workspace/service.py`, `deeptutor/services/session/turns/request_preparer.py`.

## Invariants

- Partial updates preserve unrelated fields [deeptutor/services/settings/interface_settings.py:atomic_update], [deeptutor/services/settings/interface_settings.py:update_ui_settings].
- Optional tools pass catalog and grant filtering [deeptutor/services/settings/interface_settings.py:sanitize_enabled_tools], [deeptutor/services/settings/interface_settings.py:get_enabled_optional_tools].
- UI and response languages normalize independently [deeptutor/services/settings/interface_settings.py:resolve_languages].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(profile_id, str) or not profile_id` | `ValueError` — A provider ID is required. | [deeptutor/services/settings/provider_edit.py:merge_provider_edit] |
| `if connection is not None; if not connection_id or connection_id != profile.get('connection_id')` | `ValueError` — The connection must belong to the provider being saved. | [deeptutor/services/settings/provider_edit.py:merge_provider_edit] |
| `if not spec or binding == 'none'` | `ValueError` — Choose a supported search provider. | [deeptutor/services/settings/provider_probe.py:test_search_access] |
| `if missing` | `ValueError` | [deeptutor/services/settings/provider_probe.py:test_search_access] |
| `if mode == 'reference'; if not selection` | `ValueError` — Choose a configured task model. | [deeptutor/services/settings/registry_edit.py:_task_choice] |
| `if mode == 'profiles'; if not profile or not any((m.get('id') == choice.get('active_model_id') for m in profile.get('models', [])))` | `ValueError` — Choose a configured task model. | [deeptutor/services/settings/registry_edit.py:_task_choice] |
| `if service not in {'search', 'stt', 'imagegen', 'videogen'}` | `ValueError` — Unsupported preview service. | [deeptutor/services/settings/service_preview.py:validate_input] |
| `if service != 'stt'; if not text.strip() or len(text) > 2000` | `ValueError` — Enter between 1 and 2000 characters. | [deeptutor/services/settings/service_preview.py:validate_input] |

## Side Effects

Reads/atomically replaces interface JSON, manages read/runtime caches, and makes outbound requests during explicit provider probes. Saving a setting and probing it are separate effects.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/settings`; use the repository test index to select integration coverage. No application tests were run.
