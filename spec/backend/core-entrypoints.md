# Package entry points

## Overview

The root `deeptutor/__init__.py` is empty. `__version__.py` declares the package version; `python -m deeptutor` imports and calls `deeptutor_cli.main.main`. The response_languages module re-exports the supported-language list and validator from core.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/__init__.py](../../deeptutor/__init__.py) | Package exports/initialization. |
| [deeptutor/__main__.py](../../deeptutor/__main__.py) | Run DeepTutor CLI via ``python -m deeptutor``. |
| [deeptutor/__version__.py](../../deeptutor/__version__.py) | Single source of truth for the DeepTutor version. |
| [deeptutor/response_languages.py](../../deeptutor/response_languages.py) | Public response-language options used by Settings and API adapters. |

## Interface

- `__all__` [deeptutor/__version__.py:__all__].
- `__all__` [deeptutor/response_languages.py:__all__].

### Concrete entry exports

- `__version__ = "1.6.15"` [deeptutor/__version__.py:__version__].
- Supported choices and validator are re-exports of [deeptutor/core/response_languages.py:SUPPORTED_RESPONSE_LANGUAGES] and [deeptutor/core/response_languages.py:validate_reply_language_override].
- Module execution invokes [deeptutor_cli/main.py:main]. The empty root initializer has no declared symbols.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.response_languages`: `deeptutor.core.response_languages`. Import evidence: [deeptutor/response_languages.py](../../deeptutor/response_languages.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/plugins/registry.py](../../deeptutor/plugins/registry.py), [deeptutor/runtime/banner.py](../../deeptutor/runtime/banner.py).

## Invariants

- The Python SDK implementation lives in `deeptutor/app/facade.py`, not a root `app.py`. An empty root initializer declares no facade exports; import the SDK from `deeptutor.app`.

## Side Effects

- Executing the module enters the CLI. The root initializer has no explicit side effects. Executing __main__ imports the CLI and invokes main; its downstream effects belong to the CLI contract.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/__init__.py deeptutor/__main__.py deeptutor/__version__.py deeptutor/response_languages.py`. These commands are documented, not executed here.
