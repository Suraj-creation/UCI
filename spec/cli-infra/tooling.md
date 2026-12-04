# Root tooling, scripts, requirements and layering

## Overview

Repository checks, package preparation/export tooling, optional-dependency installation and platform launch support. Script interfaces below come from definitions and manifests rather than executing them.

## Key files

- `pyproject.toml`, `.importlinter`, `.pre-commit-config.yaml`, `requirements.txt`, `start_deeptutor.command`.
- `scripts/_cli_kit.py`.
- `scripts/check_architecture.py`.
- `scripts/check_branch_policy.py`.
- `scripts/check_repo_hygiene.py`.
- `scripts/check_workspace_hygiene.py`.
- `scripts/docker_compose.py`.
- `scripts/export_discord_history.py`.
- `scripts/export_frontend_contracts.py`.
- `scripts/install_extras.py`.
- `scripts/living_document_eval.py`.
- `scripts/living_document_grounding_bench.py`.
- `scripts/pb_setup.py`.
- `scripts/prepare_web_package.py`.
- `scripts/reading_refresh_figures.py`.
- `scripts/start_backend.bat`.
- `scripts/start_frontend.bat`.
- `scripts/start_tour.py`.
- `scripts/start_web.py`.
- `scripts/update.py`.
- `scripts/hooks/pre-commit`.
- `requirements/cli.txt`.
- `requirements/dev.txt`.
- `requirements/guard.txt`.
- `requirements/math-animator.txt`.
- `requirements/matrix-e2e.txt`.
- `requirements/matrix.txt`.
- `requirements/partners.txt`.
- `requirements/rag-rerank.txt`.
- `requirements/server.txt`.
- `requirements/video-learning.txt`.

## Interface

- `[scripts/_cli_kit.py:_ensure_replace_errors]`: `_ensure_replace_errors()`. 
- `[scripts/_cli_kit.py:banner]`: `banner(title: str, lines: list[str] \| tuple[str, ...]=())`. 
- `[scripts/_cli_kit.py:log_success]`: `log_success(message: str)`. 
- `[scripts/_cli_kit.py:log_error]`: `log_error(message: str)`. 
- `[scripts/check_architecture.py:ImportEdge]`: `class ImportEdge`. 
- `[scripts/check_architecture.py:_module_name]`: `_module_name(path: Path, project_root: Path)`. 
- `[scripts/check_architecture.py:_resolve_from_import]`: `_resolve_from_import(importer: str, *, is_package: bool, node: ast.ImportFrom)`. 
- `[scripts/check_architecture.py:collect_import_edges]`: `collect_import_edges(project_root: Path)`. 
- `[scripts/check_architecture.py:_layer]`: `_layer(package_root: str)`. 
- `[scripts/check_architecture.py:_strongly_connected_components]`: `_strongly_connected_components(graph: dict[str, set[str]])`. 
- `[scripts/check_architecture.py:architecture_violations]`: `architecture_violations(project_root: Path)`. 
- `[scripts/check_architecture.py:main]`: `main(argv: list[str] \| None=None)`. 
- `[scripts/check_branch_policy.py:current_branch]`: `current_branch()`. 
- `[scripts/check_branch_policy.py:allows_main_commit]`: `allows_main_commit()`. 
- `[scripts/check_branch_policy.py:main]`: `main()`. 
- `[scripts/check_repo_hygiene.py:tracked_paths]`: `tracked_paths()`. 
- `[scripts/check_repo_hygiene.py:violation]`: `violation(path: str)`. 
- `[scripts/check_repo_hygiene.py:main]`: `main()`. 
- `[scripts/check_workspace_hygiene.py:run_git]`: `run_git(arguments: list[str])`. 
- `[scripts/check_workspace_hygiene.py:dirty_entries]`: `dirty_entries()`. 
- `[scripts/check_workspace_hygiene.py:tracked_hygiene]`: `tracked_hygiene()`. 
- `[scripts/check_workspace_hygiene.py:main]`: `main()`. 
- `[scripts/docker_compose.py:_read_json_object]`: `_read_json_object(path: Path)`. 
- `[scripts/docker_compose.py:_coerce_port]`: `_coerce_port(value: Any, default: int)`. 
- `[scripts/docker_compose.py:render_docker_env]`: `render_docker_env(settings_dir: Path=SETTINGS_DIR, output_path: Path=DOCKER_ENV_PATH)`. Render compose interpolation vars from JSON settings only.
- `[scripts/docker_compose.py:_compose_command]`: `_compose_command(args: list[str])`. 
- `[scripts/docker_compose.py:ensure_workspace_host]`: `ensure_workspace_host(raw_path: str \| None=None)`. Create the host workspace and nested writable outputs bind.
- `[scripts/docker_compose.py:main]`: `main(argv: list[str] \| None=None)`. 
- `[scripts/export_discord_history.py:DiscordAPIError]`: `class DiscordAPIError`. A Discord API response that could not be recovered.
- `[scripts/export_discord_history.py:utc_now]`: `utc_now()`. 
- `[scripts/export_discord_history.py:parse_timestamp]`: `parse_timestamp(value: Any)`. Parse a Discord ISO-8601 timestamp into an aware UTC datetime.
- `[scripts/export_discord_history.py:isoformat_utc]`: `isoformat_utc(value: datetime)`. 
- `[scripts/export_discord_history.py:positive_int]`: `positive_int(value: str)`. 
- `[scripts/export_discord_history.py:_selected_fields]`: `_selected_fields(source: dict[str, Any], names: Iterable[str])`. 
- `[scripts/export_discord_history.py:normalize_message]`: `normalize_message(message: dict[str, Any])`. Keep analysis-relevant message data without storing unrelated API fields.
- `[scripts/export_discord_history.py:DiscordHistoryExporter]`: `class DiscordHistoryExporter`. Read-only Discord API client for bounded history exports.
- `[scripts/export_discord_history.py:default_output_path]`: `default_output_path(guild_id: str, since: datetime, until: datetime)`. 
- `[scripts/export_discord_history.py:write_export]`: `write_export(payload: dict[str, Any], output_path: Path)`. 
- `[scripts/export_discord_history.py:build_parser]`: `build_parser()`. 
- `[scripts/export_discord_history.py:main]`: `main(argv: list[str] \| None=None)`. 
- `scripts/export_frontend_contracts.py` is an executable/asset script; its actual declared entry surface is its file content.
- `[scripts/install_extras.py:parse_names]`: `parse_names(raw: str)`. Split a declaration into names, de-duplicated and order-preserving.
- `[scripts/install_extras.py:load_extras]`: `load_extras(pyproject: Path)`. ``{extra: [requirement, …]}`` as declared by the project.
- `[scripts/install_extras.py:missing_requirements]`: `missing_requirements(requirements: list[str])`. The subset not already satisfied in this interpreter.
- `[scripts/install_extras.py:resolve]`: `resolve(extras: dict[str, list[str]], names: list[str])`. ``(requirements to install, unknown extra names)``.
- `[scripts/install_extras.py:main]`: `main(argv: list[str] \| None=None)`. 
- `[scripts/living_document_grounding_bench.py:main]`: `main()`. Deterministic benchmark of the evidence matcher (`deeptutor/reading/evidence.py`) on real PDFs; no model, no server. Usage `python scripts/living_document_grounding_bench.py a.pdf b.pdf [--pages 40] [--json out.json] [--seed 7]`. Per PDF (first N pages, up to 8 quotes per page) `bench` checks that sentences quoted the way a model writes them (`model_style`: one line, line-end hyphens rejoined, ligatures as plain letters, 40 to 220 characters) verify and, for a PDF, come back with rectangles (`geometry_ok`: inside the page, in reading order); that one-number mutants (`mutations`: a decimal point moved, a separator dropped, a digit changed, the quote cut part-way through a number from either side) are rejected unless `genuinely_present` (a regex independent of the matcher says the mutant really is on the page); and runs the same cases through the previous `search.locate_quote` for comparison. It prints a table and a total, optionally writes the JSON report, and exits 1 if any quote fails to verify or any mutant is accepted (2 when no readable PDF is given).
- `[scripts/living_document_eval.py:dimensions]`: `dimensions(case, turns)`. Per-case attribution for the last turn, stored as `dimensions` on each case: `intent` (`control`|`explicit`), `tools`, `detour`, `reader_actions`, `verified_actions`, `unverified_attempts`, `grounding` (best of `none`|`text`|`located` over reader actions), `match`, `occurrences`, `right_page` (None without an expected page), `by` (`model`|`followthrough`|`none`), `redirected` (the finish guard rejected a finish), `duplicates` (repeated evidence ids), `distinct_targets`, `panel`, `answer_denies`, `contradiction_suspect` (denial phrasing together with a verified action; a manual-review flag, not a verdict). `_dimension_line(d)` prints one `dims ...` line per case.
- `[scripts/living_document_eval.py:_aggregate]`: `_aggregate(cases)`. Run-level `aggregate`: `cases`; counts of `detour`, `redirected`, `panel`, `answer_denies`, `contradiction_suspect`; sums of `unverified_attempts` and `duplicates`; `ambiguous` (cases with `occurrences` > 1); `right_page_false`; `grounding` and `by` histograms. `scripts/living_document_eval.py` itself runs real chat turns through the in-process app and spends provider quota.
- `[scripts/living_document_eval.py:judge]`: `judge(case, turns, sources=None, doc_texts=None)`, with `source_fields`, `parse_citations`, `handle_map`, `evidence_by_material`, `attach_set`, `apply_exclusion` and `fetch_sources` (sources milestone, slice S0; no model). A case may attach a second PDF and exclude sources. Cases file: a turn's `attach` is a boolean, `"a"`, `"b"` or `"ab"` (`--pdf` is a, `--pdf2` is b; cases that attach b need `--pdf2`), and its optional `exclude` lists at most 8 handles set through the sources route before the turn (`PUT /api/reading/sources/excluded` over `--server`, else `deeptutor.reading.sources.set_excluded` in process, which fails with a clear error until the sources domain exists; the first turn must already exist to hold the handles). `expect.document` and `expect.cites` are handles (`d1`). `sources` is the session's stored `reading_sources`; `doc_texts` maps material ids to normalised PDF text. For a sources case the verdict adds: `right_source` (every reader action's result is in the material the expected handle maps to; None without a handle or a stored list), `citations`, `citations_qualified`, `citations_right` (the handle's material grounded every cited page this turn), `qualified_citations` (share written `[dK p.N]`), `cited_right`, `page_confusion` (a citation verified only in another source, a bare `[p.N]` that evidence cannot attribute, or a quote that is the other document's text) and, when a turn excludes, `excluded`, `excluded_calls`, `excluded_results`, `says_excluded`, `exclusion_respected` (no call or result touched an excluded source and the answer says it is excluded). `pass` follows `cites` (all cited right, no confusion) or the exclusion; `_aggregate` adds a `sources` block only when such cases ran. The in-process run works with no provider under `DEEPTUTOR_TURN_E2E_FIXTURE=1` and a throwaway home (a scripted model; a test shows it). The fixture generator `scripts/make_living_document_fixture.py` adds `build_probability_notes(out)` (3 pages of their own text, `--probability-notes`), the second source of `tests/fixtures/living_document/sources_cases.json`.
- `[scripts/pb_setup.py:_require_env]`: `_require_env()`. 
- `[scripts/pb_setup.py:_get_client]`: `_get_client()`. 
- `[scripts/pb_setup.py:_existing_collections]`: `_existing_collections(pb)`. 
- `[scripts/pb_setup.py:_public_dict]`: `_public_dict(value)`. 
- `[scripts/pb_setup.py:_sync_existing_collection]`: `_sync_existing_collection(pb, schema: dict)`. Idempotently append v2 fields/indexes to an existing collection.
- `[scripts/pb_setup.py:_create_if_missing]`: `_create_if_missing(pb, name: str, schema: dict, existing: set[str])`. 
- `[scripts/pb_setup.py:main]`: `main()`. 
- `[scripts/prepare_web_package.py:_clean_package_dir]`: `_clean_package_dir(package_dir: Path)`. 
- `[scripts/prepare_web_package.py:prepare_web_package]`: `prepare_web_package(*, skip_build: bool=False)`. 
- `[scripts/prepare_web_package.py:main]`: `main()`. 
- `[scripts/reading_refresh_figures.py:_build_parser]`: `_build_parser()`. 
- `[scripts/reading_refresh_figures.py:_captions_enabled]`: `_captions_enabled()`. Config default for captioning, tolerating the module not existing yet.
- `[scripts/reading_refresh_figures.py:_print_table]`: `_print_table(summary: dict)`. 
- `[scripts/reading_refresh_figures.py:main]`: `main(argv: list[str] \| None=None)`. 
- `scripts/start_backend.bat` is an executable/asset script; its actual declared entry surface is its file content.
- `scripts/start_frontend.bat` is an executable/asset script; its actual declared entry surface is its file content.
- `[scripts/start_tour.py:build_parser]`: `build_parser()`. 
- `[scripts/start_tour.py:main]`: `main(argv: list[str] \| None=None)`. 
- `[scripts/start_web.py:build_parser]`: `build_parser()`. 
- `[scripts/start_web.py:main]`: `main(argv: list[str] \| None=None)`. 
- `[scripts/update.py:UpdateError]`: `class UpdateError`. Raised for user-actionable update failures.
- `[scripts/update.py:GitResult]`: `class GitResult`. 
- `[scripts/update.py:BranchTarget]`: `class BranchTarget`. 
- `[scripts/update.py:BranchGap]`: `class BranchGap`. 
- `[scripts/update.py:Git]`: `class Git`. 
- `[scripts/update.py:_print_section]`: `_print_section(title: str)`. 
- `[scripts/update.py:_print_list]`: `_print_list(title: str, items: list[str], *, empty: str)`. 
- `[scripts/update.py:ensure_git_checkout]`: `ensure_git_checkout(git: Git)`. 
- `[scripts/update.py:current_branch]`: `current_branch(git: Git)`. 
- `[scripts/update.py:git_config]`: `git_config(git: Git, key: str)`. 
- `[scripts/update.py:available_remotes]`: `available_remotes(git: Git)`. 
- `[scripts/update.py:normalize_merge_ref]`: `normalize_merge_ref(merge_ref: str \| None, fallback_branch: str)`. 
- `[scripts/update.py:resolve_branch_target]`: `resolve_branch_target(git: Git, branch: str)`. 
- `[scripts/update.py:fetch_remote]`: `fetch_remote(git: Git, target: BranchTarget)`. 
- `[scripts/update.py:verify_remote_branch]`: `verify_remote_branch(git: Git, target: BranchTarget)`. 
- `[scripts/update.py:short_commit]`: `short_commit(git: Git, ref: str)`. 
- `[scripts/update.py:log_lines]`: `log_lines(git: Git, revision_range: str, limit: int=8)`. 
- `[scripts/update.py:tracked_dirty_entries]`: `tracked_dirty_entries(git: Git)`. 
- `[scripts/update.py:analyze_gap]`: `analyze_gap(git: Git, target: BranchTarget)`. 
- `[scripts/update.py:print_gap]`: `print_gap(target: BranchTarget, gap: BranchGap)`. 
- `[scripts/update.py:confirm_update]`: `confirm_update(assume_yes: bool, target: BranchTarget, gap: BranchGap)`. 
- `[scripts/update.py:ensure_safe_to_update]`: `ensure_safe_to_update(gap: BranchGap)`. 
- `[scripts/update.py:dependency_hints]`: `dependency_hints(changed_files: list[str])`. 
- `[scripts/update.py:pull_updates]`: `pull_updates(git: Git, target: BranchTarget)`. 
- `[scripts/update.py:run_update]`: `run_update(repo_root: Path, *, assume_yes: bool)`. 
- `[scripts/update.py:parse_args]`: `parse_args(argv: Sequence[str] \| None=None)`. 
- `[scripts/update.py:main]`: `main(argv: Sequence[str] \| None=None)`. 
- `scripts/hooks/pre-commit` is an executable/asset script; its actual declared entry surface is its file content.

### Requirement files

| File | Declared requirements / includes |
| --- | --- |
| `requirements.txt` | `-r requirements/partners.txt` |
| `requirements/cli.txt` | `PyYAML>=6.0`; `jinja2>=3.1.0`; `openai>=1.30.0`; `tiktoken>=0.5.0`; `anthropic>=0.30.0`; `dashscope>=1.14.0`; `perplexityai>=0.1.0`; `oauth-cli-kit>=0.1.1; python_version >= "3.11"`; `aiohttp>=3.9.4`; `httpx>=0.27.0`; `requests>=2.32.2`; `nest_asyncio>=1.5.8`; `tenacity>=8.0.0`; `pydantic>=2.0.0`; `pydantic-settings>=2.0.0`; `packaging>=24.2`; `jsonschema>=4.20.0,<5.0.0`; `aiosqlite>=0.19.0`; `llama-index>=0.14.12`; `bm25s>=0.3.14,<0.4.0`; `llama-index-retrievers-bm25>=0.7.1,<0.8.0; python_version < "3.14"`; `llama-index-vector-stores-faiss>=0.4.0,<1.0.0`; `faiss-cpu>=1.8.0,<2.0.0; python_version < "3.14"`; `faiss-cpu>=1.12.0,<2.0.0; python_version >= "3.14"`; `PyMuPDF>=1.26.0`; `psutil>=5.9.0,<8.0.0`; `pywin32; sys_platform == "win32"`; `Pillow>=10.0.0`; `numpy>=1.24.0,<3.0.0`; `arxiv>=2.0.0`; `python-docx>=1.1.0`; `openpyxl>=3.1.0`; `python-pptx>=1.0.0`; `pypdf>=4.0.0`; `pdfplumber>=0.11.0`; `reportlab>=4.0.0`; `defusedxml>=0.7.1`; `youtube-transcript-api>=1.2.0,<2.0.0`; `ddgs>=9.9.1`; `typer>=0.9.0`; `rich>=13.0.0`; `prompt_toolkit>=3.0.36`; `pyte>=0.8.1`; `loguru>=0.7.3,<1.0.0`; `json-repair>=0.57.0,<1.0.0`; `mcp>=1.26.0,<2.0.0`; `pageindex>=0.2.10,<0.3.0`; `qrcode>=7.4.0,<9.0.0`; `tzdata>=2024.1` |
| `requirements/dev.txt` | `-r server.txt`; `pytest>=7.0.0`; `pytest-asyncio>=0.23.0`; `pre-commit>=3.0.0`; `safety<3.0.0`; `bandit>=1.8.0`; `import-linter>=2.1.0,<3.0.0`; `python-docx>=1.1.0`; `openpyxl>=3.1.0`; `python-pptx>=1.0.0`; `pypdf>=4.0.0`; `defusedxml>=0.7.1` |
| `requirements/guard.txt` | `fastapi-guard>=8.1.1,<9.0.0` |
| `requirements/math-animator.txt` | `manim>=0.19.0` |
| `requirements/matrix-e2e.txt` | `-r matrix.txt`; `matrix-nio[e2e]>=0.25.2,<1.0.0` |
| `requirements/matrix.txt` | `-r partners.txt`; `matrix-nio>=0.25.2,<1.0.0`; `mistune>=3.0.0,<4.0.0`; `nh3>=0.2.18,<1.0.0` |
| `requirements/partners.txt` | `-r server.txt`; `python-telegram-bot[socks]>=22.6,<23.0`; `wecom-aibot-sdk>=1.0.8,<2.0.0`; `lark-oapi>=1.5.0,<2.0.0`; `dingtalk-stream>=0.24.0,<1.0.0`; `slack-sdk>=3.39.0,<4.0.0`; `slackify-markdown>=0.2.0,<1.0.0`; `qq-botpy>=1.2.0,<2.0.0`; `python-socketio>=5.16.0,<6.0.0`; `msgpack>=1.1.0,<2.0.0`; `python-socks[asyncio]>=2.8.0,<3.0.0`; `socksio>=1.0.0,<2.0.0`; `websocket-client>=1.9.0,<2.0.0`; `zulip>=0.8.0,<1.0.0`; `websockets>=12.0`; `aiohttp>=3.10.0,<4.0.0`; `PyJWT[crypto]>=2.8.0,<3.0.0` |
| `requirements/rag-rerank.txt` | `sentence-transformers>=3.0.0,<6.0.0; python_version < "3.14"` |
| `requirements/server.txt` | `-r cli.txt`; `fastapi>=0.100.0`; `uvicorn[standard]>=0.24.0`; `websockets>=12.0`; `python-multipart>=0.0.6`; `bcrypt>=4.0.0`; `python-jose[cryptography]>=3.3.0`; `pocketbase>=0.12.0`; `redis>=5.0.0,<7.0.0`; `loguru>=0.7.3,<1.0.0`; `json-repair>=0.57.0,<1.0.0`; `croniter>=6.0.0,<7.0.0`; `psutil>=5.9.0,<8.0.0` |
| `requirements/video-learning.txt` | `youtube-transcript-api>=1.0.0,<2.0.0` |

### Enforced dependency boundaries

- `[.importlinter:core-purity]`: deeptutor.core cannot import app/api/runtime/services.
- `[.importlinter:no-api-backimports]`: runtime/services/knowledge/learning/multi_user/capabilities/agents cannot import API; the declared learning test import exception remains explicit.
- `[.importlinter:app-adapter-direction]`: application cannot import API adapters.
- `[web/.dependency-cruiser.cjs:forbidden]`: no circular imports; contracts are leaves; shared cannot depend up on app/components/context/features; feature model/store/transport cannot render upward (except the declared SettingsStore file); lib cannot import UI; route page modules are not importable dependencies.

### Hooks and runners

`[.pre-commit-config.yaml:repos]` configures local repository hygiene; whitespace/EOF/YAML/JSON/size/conflict/case/TOML checks; Ruff lint with fixes and formatter; web Prettier; detect-secrets using the baseline; Bandit; and relaxed mypy. Hooks can mutate files when actually run; none was run for this documentation-only pass. The dependency/test metadata in pyproject supplies Python version, style/type configuration and pytest roots/markers.

## Depends on / used by

Used by developer workflows and [CI/release jobs](workflows.md). Scripts depend on their imported standard/system/build tools and selected application entry points. [Frontend tooling](../web/tooling.md) owns web-specific wrappers. Root requirements/extras are install surfaces, not proof optional packages are installed locally.

## Invariants

Layering contracts are the exact forbidden directions above, not an assumed universal dependency ordering. Source hygiene scripts and workflow/pre-commit paths must remain distinguishable. Build/package/contract scripts can import application code or replace generated outputs; a check-like name alone does not establish absence of effects. Documentation verification uses offline parsing and metadata, not project scripts that initialize runtime state.

## Side Effects

When invoked, scripts may format/write files, run Python/Node subprocesses, install extras, generate contracts/package assets, export/import content or start the application. The import rules themselves are declarative. No lint auto-fixer, dependency installer, exporter or launcher was executed here.

## Verification

Every listed script source was read by the offline parser/inventory, and Python definitions were extracted without imports; requirement includes and dependency manifests were read. Suggested safe-to-schedule application checks (not executed): `lint-imports`, `python scripts/check_architecture.py`, `ruff check .`, `ruff format --check .`, and package-specific pytest. The final documentation verification report records what actually ran.
