# services/search

## Overview
Web-search service. A single synchronous entry point, `web_search(...)`, resolves the active Search profile from the config service, picks a provider from a decorator-populated registry, runs it with an ordered fallback chain, post-filters the references through a safety/source policy, optionally consolidates raw SERP results into an answer (Jinja2 template or LLM), and returns a legacy-compatible dict (`WebSearchResponse.to_dict`).

Layers:
- `providers/` - 14 `BaseSearchProvider` subclasses, each registered with `@register_provider(name)`; metadata (label, `requires_api_key`, `supports_answer`) is stamped from `SEARCH_PROVIDERS` in `deeptutor.services.config`, which is the single source of truth. Names absent from that table never enter the registry.
- `types.py` - `Citation`, `SearchResult`, `WebSearchResponse` dataclasses.
- `source_filter.py` - post-provider reference policy (URL hygiene -> domain allow/block -> content heuristics -> optional OpenAI Moderation -> optional Google Web Risk).
- `consolidation.py` - `AnswerConsolidator` for providers with `supports_answer=False`.
- `__init__.py` - orchestration: config lookup, credentials per provider, fallback attempts, source filter, consolidation, optional JSON dump.

Data flow: `tools/web_search.py` (and `api/routers/system.py`, `services/settings/provider_probe.py`, `services/config/provider_runtime.py`) -> `web_search()` -> `resolve_search_runtime_config()` -> `get_provider(...)` -> provider `search()` (HTTP via `requests`, or `ddgs` / `perplexity` SDK) -> `filter_web_search_response` -> `AnswerConsolidator.consolidate` -> dict.

## Key files
| File | Role |
| --- | --- |
| `__init__.py` | `web_search`, `get_current_config`, orchestration helpers |
| `base.py` | `BaseSearchProvider` ABC, `SEARCH_API_KEY_ENV` |
| `types.py` | Response dataclasses |
| `source_filter.py` | Reference safety policy |
| `consolidation.py` | Template/LLM answer synthesis, `PROVIDER_TEMPLATES` |
| `providers/__init__.py` | Registry (`register_provider`, `get_provider`, ...) |
| `providers/*.py` | aliyun_iqs, bocha, brave, doubao, duckduckgo, firecrawl, jina, perplexity, qianfan, searxng, serper (+scholar), serply (+scholar), tavily, zhipu |

### Complete source ownership

- `deeptutor/services/search/__init__.py`.
- `deeptutor/services/search/base.py`.
- `deeptutor/services/search/consolidation.py`.
- `deeptutor/services/search/source_filter.py`.
- `deeptutor/services/search/types.py`.
- `deeptutor/services/search/providers/__init__.py`.
- `deeptutor/services/search/providers/aliyun_iqs.py`.
- `deeptutor/services/search/providers/bocha.py`.
- `deeptutor/services/search/providers/brave.py`.
- `deeptutor/services/search/providers/doubao.py`.
- `deeptutor/services/search/providers/duckduckgo.py`.
- `deeptutor/services/search/providers/firecrawl.py`.
- `deeptutor/services/search/providers/jina.py`.
- `deeptutor/services/search/providers/perplexity.py`.
- `deeptutor/services/search/providers/qianfan.py`.
- `deeptutor/services/search/providers/searxng.py`.
- `deeptutor/services/search/providers/serper.py`.
- `deeptutor/services/search/providers/serply.py`.
- `deeptutor/services/search/providers/tavily.py`.
- `deeptutor/services/search/providers/zhipu.py`.

## Interface
- `[deeptutor/services/search/__init__.py:web_search]` `(query, output_dir=None, verbose=False, provider=None, consolidation_custom_template=None, consolidation_llm_model=None, **provider_kwargs) -> dict`. Disabled / unconfigured cases return a dict with `error_code` (`web_search_disabled`, `search_provider_not_configured`) via `_disabled_result`.
- `[deeptutor/services/search/__init__.py:get_current_config]` - effective config for UI/CLI (strips Moderation / Web Risk keys, exposes `*_configured` booleans).
- Helpers: `_get_web_search_config` (reads `tools.web_search` from `main.yaml`), `_get_source_filter_settings` (reads `web_search_source_filtering` from system settings), `_credentials_for`, `_assert_provider_supported`, `_run_provider`, `_save_results`.
- Re-exports in `__all__`: `get_provider`, `list_providers`, `get_available_providers`, `get_default_provider`, `get_providers_info`, `WebSearchResponse`, `Citation`, `SearchResult`, `AnswerConsolidator`, `filter_web_search_response`, `PROVIDER_TEMPLATES`, `BaseSearchProvider`, `SearchProvider` (alias), `SEARCH_API_KEY_ENV`.
- `[deeptutor/services/search/base.py:BaseSearchProvider]` - class attrs `name, display_name, description, requires_api_key, supports_answer, BASE_URL, API_KEY_ENV_VARS`; `__init__(api_key=None, **kwargs)` (sets `api_key`, `config`, `proxy`); `_get_api_key()` (via `search_provider_credentials(self.name)`; raises `ValueError` if key required and missing); abstract `search(query, **kwargs)`; `is_available()`.
- `[deeptutor/services/search/providers/__init__.py:register_provider]`, `get_provider`, `list_providers`, `get_available_providers`, `get_providers_info`, `get_default_provider`, `_DEPRECATED_UNSUPPORTED`, `_register_builtin_providers`.
- Provider classes (name -> endpoint): `[deeptutor/services/search/providers/aliyun_iqs.py:AliyunIQSProvider]` (cloud-iqs.aliyuncs.com), `[deeptutor/services/search/providers/bocha.py:BochaProvider]` (api.bochaai.com), `[deeptutor/services/search/providers/brave.py:BraveProvider]` (api.search.brave.com), `[deeptutor/services/search/providers/doubao.py:DoubaoProvider]` (ark responses API), `[deeptutor/services/search/providers/duckduckgo.py:DuckDuckGoProvider]` (`ddgs`, no key), `[deeptutor/services/search/providers/firecrawl.py:FirecrawlProvider]`, `[deeptutor/services/search/providers/jina.py:JinaProvider]` (s.jina.ai), `[deeptutor/services/search/providers/perplexity.py:PerplexityProvider]` (SDK), `[deeptutor/services/search/providers/qianfan.py:QianfanProvider]`, `[deeptutor/services/search/providers/searxng.py:SearxngProvider]` (user `base_url`, `SearxngResponseError`), `[deeptutor/services/search/providers/serper.py:SerperProvider]` (`SerperAPIError`), `[deeptutor/services/search/providers/serply.py:SerplyProvider]`, `[deeptutor/services/search/providers/tavily.py:TavilyProvider]`, `[deeptutor/services/search/providers/zhipu.py:ZhipuProvider]`.
- `[deeptutor/services/search/types.py:Citation]`, `[deeptutor/services/search/types.py:SearchResult]`, `[deeptutor/services/search/types.py:WebSearchResponse]` (`to_dict()` merges `metadata` keys except `finish_reason`).
- `[deeptutor/services/search/source_filter.py:filter_web_search_response]` (stages: `_rejection_reason`, `_content_rejection_reason`, `_moderation_rejections`, `_web_risk_rejections`); `settings_from_config`, `resolve_moderation_api_key`, `resolve_web_risk_api_key`, `EDUCATIONAL_TRUSTED_DOMAINS`.
- `[deeptutor/services/search/consolidation.py:AnswerConsolidator]` (`consolidate`, `PROVIDER_TEMPLATE_MAP`: serper, jina, serper_scholar, serply_scholar) and `PROVIDER_TEMPLATES`.


### Data shapes

- [deeptutor/services/search/types.py:Citation]: `id: int`; `reference: str`; `url: str`; `title: str = ''`; `snippet: str = ''`; `date: str = ''`; `source: str = ''`; `content: str = ''`; `type: str = 'web'`; `icon: str = ''`; `website: str = ''`; `web_anchor: str = ''`.
- [deeptutor/services/search/types.py:SearchResult]: `title: str`; `url: str`; `snippet: str`; `date: str = ''`; `source: str = ''`; `content: str = ''`; `score: float = 0.0`; `sitelinks: list[dict[str, str]] = field(default_factory=list)`; `attributes: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/search/types.py:WebSearchResponse]: `query: str`; `answer: str`; `provider: str`; `timestamp: str = field(default_factory=lambda: datetime.now().isoformat())`; `model: str = ''`; `citations: list[Citation] = field(default_factory=list)`; `search_results: list[SearchResult] = field(default_factory=list)`; `usage: dict[str, Any] = field(default_factory=dict)`; `metadata: dict[str, Any] = field(default_factory=dict)`.

## Depends on / used by
- Depends on: `deeptutor.services.config` (`resolve_search_runtime_config`, `search_provider_credentials`, `search_provider_spec`, `search_missing_credential`, `search_fallback_candidates`, `SUPPORTED_SEARCH_PROVIDERS`, `DEPRECATED_SEARCH_PROVIDERS`, `SEARCH_FALLBACK_PROVIDER`, `load_config_with_main`, `load_system_settings`, `PROJECT_ROOT`), `deeptutor.services.llm.get_llm_client` (LLM consolidation), `jinja2`, `requests`, `ddgs`, `perplexity` SDK.
- Used by: `deeptutor/tools/web_search.py`, `deeptutor/api/routers/system.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/settings/provider_probe.py`, `deeptutor/services/__init__.py`.

## Invariants
- Providers never read credentials from project `.env`; keys come only from the provider's own Search profile (`search_provider_credentials(self.name)`), so a non-active provider never borrows another vendor's key (`_credentials_for`).
- Provider selection order: explicit `provider` arg > resolved active provider; deprecated/unknown names raise `ValueError`; `"none"` returns a disabled result rather than raising.
- Missing credential: providers with `soft_fallback` fall back to `SEARCH_FALLBACK_PROVIDER` (DuckDuckGo); otherwise `ValueError`.
- Runtime failure walks `[provider, *search_fallback_candidates(provider)]`; the used fallback is recorded in `response.metadata["search_fallback"]`; if all fail, raises `Exception("web search failed: ...")`.
- Source filter always runs after the provider and before consolidation. When any citation is dropped: provider prose answer is blanked (`answer_invalidated`), retained citations renumbered `[1..k]`, and consolidation is forced even for `supports_answer=True` providers.
- URL policy: only http/https, ports 80/443, no userinfo, no non-global IPs, no localhost / single-label / `.local|.internal|.lan|.home.arpa` hosts; trusted-domain list (if set) acts as allow-list.
- Moderation / Web Risk keys are read from process env only when the matching `use_*` flag is on, and are never returned by `get_current_config`.
- `max_results` always defaulted from the resolved config; consolidation uses `autoescape=True` Jinja2.
- A provider class must be decorated and listed in `_register_builtin_providers` to be selectable.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if provider_name in _DEPRECATED_UNSUPPORTED` | `ValueError` | [deeptutor/services/search/__init__.py:_assert_provider_supported] |
| `if provider_name not in SUPPORTED_SEARCH_PROVIDERS` | `ValueError` | [deeptutor/services/search/__init__.py:_assert_provider_supported] |
| `if self.requires_api_key and (not key)` | `ValueError` | [deeptutor/services/search/base.py:BaseSearchProvider._get_api_key] |
| `if not isinstance(flagged, (list, tuple)) or len(flagged) != len(payloads)` | `ValueError` — Moderation returned an unexpected result count | [deeptutor/services/search/source_filter.py:_moderation_rejections] |
| `if not isinstance(results, list) or len(results) != len(texts)` | `ValueError` — Moderation returned an unexpected result count | [deeptutor/services/search/source_filter.py:_request_openai_moderation] |
| `if name not in _PROVIDERS; if name in _DEPRECATED_UNSUPPORTED` | `ValueError` | [deeptutor/services/search/providers/__init__.py:get_provider] |
| `if name not in _PROVIDERS` | `ValueError` | [deeptutor/services/search/providers/__init__.py:get_provider] |
| `if time_range not in _TIME_RANGE` | `ValueError` | [deeptutor/services/search/providers/aliyun_iqs.py:AliyunIQSProvider.search] |
| `if industry is not None and industry not in _INDUSTRY` | `ValueError` | [deeptutor/services/search/providers/aliyun_iqs.py:AliyunIQSProvider.search] |
| `if freshness not in _FRESHNESS and (not freshness[:1].isdigit())` | `ValueError` | [deeptutor/services/search/providers/bocha.py:BochaProvider.search] |
| `if resp.status_code != 200` | `Exception` | [deeptutor/services/search/providers/bocha.py:BochaProvider.search] |
| `if resp.status_code != 200` | `Exception` | [deeptutor/services/search/providers/brave.py:BraveProvider.search] |
| `if source not in _SOURCES` | `ValueError` | [deeptutor/services/search/providers/doubao.py:DoubaoProvider.search] |
| `if resp.status_code != 200` | `Exception` | [deeptutor/services/search/providers/doubao.py:DoubaoProvider.search] |
| `if category not in _CATEGORIES` | `ValueError` | [deeptutor/services/search/providers/firecrawl.py:FirecrawlProvider.search] |
| `if resp.status_code != 200` | `Exception` | [deeptutor/services/search/providers/firecrawl.py:FirecrawlProvider.search] |
| `if response.status_code != 200` | `Exception` | [deeptutor/services/search/providers/jina.py:JinaProvider.search] |
| `if self._client is None; except ImportError` | `ImportError` — perplexityai module is not installed. To use Perplexity search, please install: pip install perplexityai | [deeptutor/services/search/providers/perplexity.py:PerplexityProvider.client] |

## Side Effects
- Network: provider endpoints above; optional `https://api.openai.com/v1/moderations` (8 s timeout) and `https://webrisk.googleapis.com/v1/uris:search` (5 s per request, 5.5 s batch, 15 min in-process cache of <=1024 entries, <=32 in flight).
- Optional LLM call during consolidation (`consolidation_llm_model`).
- Disk: `_save_results` writes `search_<provider>_<timestamp>.json` into `output_dir` when given; reads `main.yaml` and system settings JSON.
- Env: `OPENAI_API_KEY` / `DEEPTUTOR_OPENAI_API_KEY`, `GOOGLE_WEB_RISK_API_KEY` / `WEB_RISK_API_KEY`.
- Module-global provider registry `_PROVIDERS`; Web Risk result cache.

## Verification

- Source selectors/ownership and target existence were checked statically; no application imports or tests were run.
- Run: `pytest tests/services/search`
