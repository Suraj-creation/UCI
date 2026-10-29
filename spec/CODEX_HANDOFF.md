# Codex handoff: finish the DeepTutor EGM spec

Paste the prompt below into Codex, with the working directory set to `C:\Users\Govin\Desktop\deeptutor\DeepTutor`.

---

## Prompt

You are finishing a documentation-only architecture analysis of the DeepTutor repository (Python backend `deeptutor/`, Next.js frontend `web/`, CLI `deeptutor_cli/`). All output goes under `spec/`. Do NOT modify any source code, do NOT run git add/commit, do NOT read `.env`, secrets, or `data/user/**`.

Method: Elephant-Goldfish Model (Google, github.com/google/elephant-goldfish-model), bootstrap flavour.
- Read the contract template at `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0\skills\egm-bootstrap\references\templates.md`. If that path is missing, clone https://github.com/google/elephant-goldfish-model into a scratch folder and read `skills/egm-bootstrap/`.
- Every contract has: Overview, Interface (exact `[file:symbol]` citations), Invariants, Side Effects, Verification, plus "Key files", "Depends on / used by".
- Never infer from file or directory names alone. Write "None" when the code has no explicit item. Ignore `tests`, `__pycache__`, `node_modules`, `.next`, `.venv`.
- Use fresh read-only sub-agents ("goldfish scouts") per package group if you can, parallel, one output file per package.
- Reference style: look at the existing files in `spec/` (for example `spec/backend/services/memory.md`, `spec/web/components-layout.md`) and match them.

### Step 0: Verify the files already written
Existing: `spec/backend/domain-book.md`, `domain-co_writer.md`; `spec/backend/services/{cli_apps,memory,model_selection,research,sandbox,search}.md`; `spec/web/components-{access,activity,agents,auth,cli-apps,layout,math-animator,mcp,memory}.md`.
Work was interrupted, so the last file in each group may be truncated. Re-open each; any file that does not end with a complete Verification section must be regenerated.

### Step 1: Write the missing contracts
Backend, under `spec/backend/` (index: `core-platform-index.md`):
- `deeptutor/` core platform: app, config, core, events, i18n, logging (adapters, stats), utils (network), runtime (agentic, bootstrap, coordination, providers, registry; several files), plugins, skills/builtin, textbook_struct, top-level `__init__/__main__/__version__/response_languages.py`.
- agents: `_shared, chat, loop, math_animator, notebook, question, research, vision_solver, visualize` as `agents-<name>.md`; tools: `builtin, prompting, question, vision` as `tools-<name>.md` (include the full tool registry, the user-toggle list `USER_TOGGLEABLE_TOOL_NAMES` and mount rules in `deeptutor/agents/_shared/tool_composition.py`). Index: `agents-tools-index.md`.
- capabilities: `ask_questions, audio_overview, course_study, explore_context, ima, marginnote4, mastery, obsidian, partner_authoring, partner_group, prompts, reading, setup, solve, subagent`, plus the CapabilityRegistry mechanism, as `capabilities-<name>.md`. Index: `capabilities-index.md`.
- api and multi_user: `api-<name>.md` and `multi-user.md`, including a COMPLETE table of every HTTP route and WebSocket endpoint (method, path, handler, auth) and the lifespan startup sequence. Index: `api-index.md`.
- domain: `book` (done), `co_writer` (done), plus `knowledge, learning, partners (document each IM channel), reading, video_learning, visualizers` as `domain-<name>.md`. Index: `domain-index.md`.
- services (`spec/backend/services/<name>.md`): done are cli_apps, memory, model_selection, research, sandbox, search. Missing: codex_auth, config, cron, embedding, github_source, imagegen, learning_journal, llm (thorough), mcp, notebook, parsing, partner_groups, partners, persona, practice, prompt, rag (split: pipeline, indexing, retrieval, storage), session (turn store, thorough), settings, setup, skill, storage, subagent, videogen, voice, web_source, workspace, plus top-level files in `services/`. Indexes: `index-a.md`, `index-b.md`, `index-c.md`.

Web, under `spec/web/` (check `web/package.json` for scripts):
- Components still missing: `chat` (split into several files), common, courses, knowledge, learning, notebook, partners, quiz, reading, research, settings, sidebar, space, tasks, ui, visualize, watching, whisper, workspaces, loose files in `components/`. Indexes: `components-index-a.md`, `components-index-b.md`.
- `app` with a COMPLETE route map (URL, page file, purpose; route groups `(admin) (auth) (settings) (utility) (workspace)`, `api`, `handoff`); `features/*` (capabilities, chat incl. the WebSocket turn-streaming client protocol, co-writer, knowledge, multi-user, runtime-status, settings); `contracts`, `shared`, `context`, `hooks`, `i18n` + `locales`, `types`, `vendor/thinking-orbs`. Index: `app-features-index.md`.
- `lib` (205 files, split by subject), tooling (`web/scripts`, next/tailwind/postcss/eslint/tsconfig/vitest/playwright configs, `.dependency-cruiser.cjs`, `proxy.ts`, `public/`) as `tooling.md`, test layout as `tests.md`. Index: `lib-tooling-index.md`.
- State explicitly how mobile is handled: there is no native mobile app; confirm by grep and cite the responsive/viewport code and the playwright mobile projects.

CLI, infra and tests, under `spec/cli-infra/` and `spec/tests/`:
- `deeptutor_cli` (every Typer command group and subcommand), `deeptutor_web`, `packaging/deeptutor-cli`, root `SKILL.md`.
- Dockerfile, Dockerfile.runner, compose files, `.github/workflows/*` (triggers and jobs), `.importlinter` layering contracts, `.pre-commit-config.yaml`, `scripts/*`, `requirements/`, `pyproject.toml` (extras, entry points), `.env.example` variable NAMES only, `data/` layout (structure only), `docs/`, `docs-for-user/`, `examples/`. Index: `spec/cli-infra/index.md`. Backend tests structure: `spec/tests/backend-tests.md`.

### Step 2: Root blueprint
Write `spec/README.md` (EGM Repository Root / "Hay" template): system overview; ASCII or mermaid architecture diagram (entry points CLI/WebSocket/SDK, then TurnApplicationService, TurnEngine, ChatOrchestrator, ToolRegistry and CapabilityRegistry, services, storage); end-to-end flows (a chat turn from the web UI to the backend and back, knowledge-base indexing and RAG, partners/IM channels); layering rules from `.importlinter` and `web/.dependency-cruiser.cjs`; global invariants and side effects (settings in `data/user/settings/*.json`, `.env` intentionally ignored); backend / frontend / website / mobile / CLI / infra summaries; system verification commands. Every area index and contract must be linked with relative links.
Use `AGENTS.md`, `README.md`, `pyproject.toml` and the generated area indexes as inputs, and cite code, not prose, for claims.

### Step 3: Verify
- Read every created file. Check: all relative links resolve, headings and tables are valid markdown, every Interface item cites a real `[file:symbol]` (spot-check at least 5 per file with grep), no speculative claims.
- Optional: run an EGM drift report over `spec/`: for each documented route, enum, table or invariant, confirm it exists in source, and list discrepancies in `spec/DRIFT_REPORT.md`.
- Finally reply with a list of files written and any gaps.
