# Distribution and packaged-web contracts

## Overview

The main distribution ships backend/CLI and packaged Next.js standalone assets; the separate source CLI distribution excludes packaged web. Version metadata comes from the source version module. Root SKILL.md is an agent-facing CLI usage guide, not a new runtime registry.

## Key files

- `pyproject.toml` — main distribution metadata, extras, scripts and assets.
- `packaging/deeptutor-cli/pyproject.toml`, `packaging/deeptutor-cli/README.md` — CLI-only metadata/readme.
- `deeptutor_web/__init__.py` — packaged web marker.
- `MANIFEST.in` — source-distribution inclusion rules.
- `scripts/prepare_web_package.py` — build/copy standalone assets.
- `SKILL.md` — human/agent CLI setup and usage document.

## Interface

- `[pyproject.toml:requires-python]`: `>=3.11,<3.15`; CLI-only metadata has the same range.
- `[pyproject.toml:deeptutor]`: `deeptutor = deeptutor_cli.main:main`.
- `[pyproject.toml:deeptutor-export-frontend-contracts]`: `deeptutor-export-frontend-contracts = deeptutor.api.contracts.export:main`.
- `[pyproject.toml:deeptutor.reading_extensions]`: reading-extension entry points.
  - `read_aloud` → `deeptutor.reading.read_aloud:ReadAloudExtension`.
  - `guided_learning` → `deeptutor.reading.study_guidance:StudyGuidanceExtension`.
  - `vocabulary` → `deeptutor.reading.vocabulary:VocabularyExtension`.
  - `quiz` → `deeptutor.reading.quiz:ReadingQuizExtension`.
  - `translation` → `deeptutor.reading.translation:TranslationExtension`.

### All source extras

| Extra | Declared dependencies |
| --- | --- |
| `cli` | `psutil>=5.9.0,<8.0.0`; `pywin32; sys_platform == 'win32'`; `packaging>=24.2`; `anthropic>=0.30.0`; `dashscope>=1.14.0`; `perplexityai>=0.1.0`; `oauth-cli-kit>=0.1.1`; `pageindex>=0.2.10,<0.3.0`; `llama-index>=0.14.12`; `bm25s>=0.3.14,<0.4.0`; `llama-index-retrievers-bm25>=0.7.1,<0.8.0; python_version < '3.14'`; `llama-index-vector-stores-faiss>=0.4.0,<1.0.0`; `faiss-cpu>=1.8.0,<2.0.0; python_version < '3.14'`; `faiss-cpu>=1.12.0,<2.0.0; python_version >= '3.14'`; `PyMuPDF>=1.26.0`; `Pillow>=10.0.0`; `numpy>=1.24.0,<3.0.0`; `arxiv>=2.0.0`; `python-docx>=1.1.0`; `openpyxl>=3.1.0`; `python-pptx>=1.0.0`; `pypdf>=4.0.0`; `pdfplumber>=0.11.0`; `reportlab>=4.0.0`; `defusedxml>=0.7.1`; `youtube-transcript-api>=1.2.0,<2.0.0` |
| `codebuddy` | `codebuddy-agent-sdk>=0.3,<0.4` |
| `video-learning` | `youtube-transcript-api>=1.0.0,<2.0.0` |
| `server` | `deeptutor[cli]`; `fastapi>=0.100.0`; `uvicorn[standard]>=0.24.0`; `websockets>=12.0`; `python-multipart>=0.0.6`; `bcrypt>=4.0.0`; `python-jose[cryptography]>=3.3.0`; `pocketbase>=0.12.0`; `redis>=5.0.0,<7.0.0`; `loguru>=0.7.3,<1.0.0`; `json-repair>=0.57.0,<1.0.0`; `croniter>=6.0.0,<7.0.0`; `psutil>=5.9.0,<8.0.0` |
| `partners` | `deeptutor[server]`; `python-telegram-bot[socks]>=22.6,<23.0`; `wecom-aibot-sdk>=1.0.8,<2.0.0`; `lark-oapi>=1.5.0,<2.0.0`; `dingtalk-stream>=0.24.0,<1.0.0`; `slack-sdk>=3.39.0,<4.0.0`; `slackify-markdown>=0.2.0,<1.0.0`; `qq-botpy>=1.2.0,<2.0.0`; `python-socketio>=5.16.0,<6.0.0`; `msgpack>=1.1.0,<2.0.0`; `python-socks[asyncio]>=2.8.0,<3.0.0`; `socksio>=1.0.0,<2.0.0`; `websocket-client>=1.9.0,<2.0.0`; `zulip>=0.8.0,<1.0.0`; `websockets>=12.0`; `aiohttp>=3.10.0,<4.0.0`; `PyJWT[crypto]>=2.8.0,<3.0.0` |
| `parse-markitdown` | `markitdown[all]>=0.1.7` |
| `parse-docling` | `docling[xbrl]>=2.123.1`; `docling-slim[format-iwork,format-opendocument,format-video]>=2.123.1` |
| `parse-pymupdf4llm` | `pymupdf4llm>=1.28.2` |
| `parse-liteparse` | `liteparse>=2.14.2` |
| `parse` | `deeptutor[parse-markitdown]`; `deeptutor[parse-docling]`; `deeptutor[parse-pymupdf4llm]`; `deeptutor[parse-liteparse]` |
| `tutorbot` | `deeptutor[partners]` |
| `matrix` | `matrix-nio>=0.25.2,<1.0.0`; `mistune>=3.0.0,<4.0.0`; `nh3>=0.2.18,<1.0.0` |
| `matrix-e2e` | `deeptutor[matrix]`; `matrix-nio[e2e]>=0.25.2,<1.0.0` |
| `math-animator` | `manim>=0.19.0` |
| `graphrag` | `graphrag>=3.0.1,<4.0.0; python_version < '3.14'` |
| `rag-lightrag` | `lightrag-hku==1.5.7` |
| `rag-rerank` | `sentence-transformers>=3.0.0,<6.0.0; python_version < '3.14'` |
| `guard` | `fastapi-guard>=8.1.1,<9.0.0` |
| `dev` | `deeptutor[server]`; `pytest>=7.0.0`; `pytest-asyncio>=0.23.0`; `pre-commit>=3.0.0`; `safety<3.0.0`; `bandit>=1.8.0`; `import-linter>=2.1.0,<3.0.0`; `python-docx>=1.1.0`; `openpyxl>=3.1.0`; `python-pptx>=1.0.0`; `pypdf>=4.0.0`; `defusedxml>=0.7.1` |
| `all` | `deeptutor[partners]`; `deeptutor[matrix]`; `deeptutor[math-animator]`; `deeptutor[dev]`; `deeptutor[video-learning]` |

### Packaging assets and exclusions

- main package discovery: `{"find": {"where": ["."], "include": ["deeptutor*", "deeptutor_cli*"]}}`; package-data: `{"deeptutor": ["**/*.yaml", "**/*.yml", "**/*.md", "**/*.json", "**/*.sh", "**/*.j2", "**/*.jinja"], "deeptutor_cli": ["**/*.md"], "deeptutor_web": ["**/*", ".next/**/*"]}`.
- CLI-only package discovery: `{"find": {"where": ["../.."], "include": ["deeptutor*", "deeptutor_cli*"], "exclude": ["deeptutor_web*"]}}`; package-data: `{"deeptutor": ["**/*.yaml", "**/*.yml", "**/*.md", "**/*.json", "**/*.sh", "**/*.j2", "**/*.jinja"], "deeptutor_cli": ["**/*.md"]}`.
- `[scripts/prepare_web_package.py:_clean_package_dir]`: `_clean_package_dir(package_dir: Path)`. 
- `[scripts/prepare_web_package.py:prepare_web_package]`: `prepare_web_package(*, skip_build: bool=False)`. 
- `[scripts/prepare_web_package.py:main]`: `main()`. 

## Depends on / used by

Setuptools/wheel, Python >=3.11,<3.15, Node/frontend build tooling and the runtime launcher's packaged/source fallback. The [release workflow](workflows.md) builds the full app wheel; CLI-only is installed from its source directory rather than published by that workflow.

## Invariants

- `[pyproject.toml:version]` and CLI-only dynamic version resolve `deeptutor.__version__.__version__`.
- `[packaging/deeptutor-cli/pyproject.toml:exclude]` excludes deeptutor_web; shared agent prompt/config assets remain included.
- `[scripts/prepare_web_package.py:main]` is the asset preparation entry point; source checkouts do not prove packaged assets have been built. `[deeptutor_web/__init__.py:__all__]` is empty; the package docstring describes the standalone server/static/public payload.
- Root `[SKILL.md:deeptutor-cli]` usage prose is not authoritative for current toggles/commands: the source registries and [CLI command inventory](cli.md) own those lists. Its seven-tool prose omits the source's zotero_search toggle.

## Side Effects

Install/build operations resolve dependencies and generate wheels/assets; prepare_web_package runs frontend tooling and replaces generated package payloads. Runtime entry points can start the application. No package build, install or asset preparation was executed in this documentation pass.

## Verification

Both TOML manifests were parsed and every script/extra/entry-point/asset rule above reconciled. Suggested checks (not executed): `python -m pytest tests/test_packaging_metadata.py tests/test_release_workflow_guards.py` from repository root. Release-pipeline behavior was verified against workflow source, not by publishing.
