# LLM retry settings

## Overview

`deeptutor/config/settings.py` defines Pydantic LLMRetryConfig and BaseSettings Settings, then constructs the module-global settings value. It is a separate retry configuration surface from JSON runtime provider settings in services/config. The package initializer is empty.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/config/__init__.py](../../deeptutor/config/__init__.py) | Package exports/initialization. |
| [deeptutor/config/settings.py](../../deeptutor/config/settings.py) | Configuration Settings for DeepTutor |

## Interface

- `class LLMRetryConfig(BaseModel)` [deeptutor/config/settings.py:LLMRetryConfig].
- `class Settings(BaseSettings)` [deeptutor/config/settings.py:Settings].

### Supporting local interfaces

- Additional local boundary: [deeptutor/config/settings.py:Settings.llm_retry] — `llm_retry(self)`.

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py).

## Invariants

- Runtime defaults are max_retries=8, base_delay=5.0 and exponential_backoff=True, despite the stale module docstring describing 3/1.0. Environment keys use prefix LLM_ and nested delimiter __. The llm_retry property warns and delegates to retry. [deeptutor/config/settings.py:LLMRetryConfig] [deeptutor/config/settings.py:Settings]

## Side Effects

- Constructing the global settings value reads process environment through pydantic-settings. No dotenv file is configured by this SettingsConfigDict; llm_retry emits a DeprecationWarning.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/config/__init__.py deeptutor/config/settings.py`. These commands are documented, not executed here.
