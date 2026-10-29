# DeepTutor EGM package scope

Preparation snapshot: 2026-10-29 (Asia/Calcutta), repository HEAD `a31d82624c27d75f4e771d4fcb78dce16470b383`.

See the [preparation plan](EGM_PREPARATION.md), [existing-contract audit](EGM_EXISTING_AUDIT.md), and [original handoff](CODEX_HANDOFF.md).

## Inventory method and limits

Directory discovery used breadth-first queues and one-level directory listings. Git ignore rules were checked before descending and against listed files. Symlinks, test/fixture trees, test-named files, dependency/build/cache directories, and `.next*` were excluded. There is no repository `.egmignore`. Source files that implement secret handling remain in the metadata inventory; credentials and runtime data were not read.

The selected roots contain **443 listed directories**, **2535 eligible files**, and **2011 files with recognized source extensions**, with maximum directory depth 8 from the repository root. These are discovery counts, before EGM non-code pruning, and exclude root-level manifests, tests, `data/`, and ignored local `docs/`. Asset/config directories are included for scope visibility. File counts and names establish scope only; they do not establish behavior or interfaces.

Only immediate child names were listed in `data/` and ignored local `docs/`; `data/user/` was not entered. Tests were listed for layout/path checks separately. Public `.env.example` variable-name extraction is a later task; its values and local `.env` are outside scope.

## Observed area sizes

| Source area | Listed directories | Eligible files | Source-extension files |
| --- | ---: | ---: | ---: |
| `deeptutor loose files` | 0 | 4 | 4 |
| `deeptutor/agents` | 33 | 106 | 67 |
| `deeptutor/api` | 4 | 59 | 59 |
| `deeptutor/app` | 1 | 6 | 6 |
| `deeptutor/book` | 6 | 72 | 42 |
| `deeptutor/capabilities` | 54 | 103 | 71 |
| `deeptutor/co_writer` | 4 | 8 | 4 |
| `deeptutor/config` | 1 | 2 | 2 |
| `deeptutor/core` | 1 | 10 | 10 |
| `deeptutor/events` | 1 | 2 | 2 |
| `deeptutor/i18n` | 1 | 3 | 3 |
| `deeptutor/knowledge` | 1 | 10 | 10 |
| `deeptutor/learning` | 2 | 27 | 25 |
| `deeptutor/logging` | 3 | 11 | 11 |
| `deeptutor/multi_user` | 1 | 20 | 20 |
| `deeptutor/partners` | 4 | 32 | 32 |
| `deeptutor/plugins` | 1 | 12 | 11 |
| `deeptutor/reading` | 1 | 23 | 23 |
| `deeptutor/runtime` | 6 | 52 | 52 |
| `deeptutor/services` | 75 | 539 | 519 |
| `deeptutor/skills` | 7 | 5 | 0 |
| `deeptutor/textbook_struct` | 1 | 4 | 4 |
| `deeptutor/tools` | 8 | 96 | 38 |
| `deeptutor/utils` | 2 | 11 | 11 |
| `deeptutor/video_learning` | 1 | 8 | 8 |
| `deeptutor/visualizers` | 1 | 8 | 7 |
| `deeptutor_cli` | 1 | 24 | 23 |
| `deeptutor_web` | 1 | 1 | 1 |
| `packaging` | 2 | 2 | 0 |
| `web loose files` | 0 | 15 | 8 |
| `web/app` | 78 | 110 | 109 |
| `web/components` | 39 | 400 | 397 |
| `web/context` | 1 | 5 | 5 |
| `web/contracts` | 4 | 7 | 4 |
| `web/eslint` | 1 | 1 | 1 |
| `web/features` | 30 | 104 | 104 |
| `web/hooks` | 1 | 36 | 36 |
| `web/i18n` | 1 | 5 | 5 |
| `web/lib` | 2 | 205 | 205 |
| `web/locales` | 7 | 10 | 0 |
| `web/public` | 4 | 85 | 0 |
| `web/scripts` | 1 | 14 | 13 |
| `web/shared` | 5 | 22 | 22 |
| `web/types` | 1 | 1 | 1 |
| `web/vendor` | 3 | 17 | 16 |
| `scripts` | 2 | 18 | 17 |
| `requirements` | 1 | 10 | 0 |
| `.github` | 4 | 15 | 0 |
| `docs-for-user` | 1 | 14 | 0 |
| `examples` | 5 | 8 | 3 |
| `assets` | 26 | 173 | 0 |

## Planned contracts

Every path below is relative to `spec/`. Paths in code formatting are planned outputs, not links to existing files. “Review” means preserve the existing contract and repair it after checking source; “Create” means the contract is absent in this snapshot. Each existing contract is linked in the [audit](EGM_EXISTING_AUDIT.md). Every source file must receive an owner in its area's key-file inventory before that area is accepted.

### Core platform

Create `backend/core-platform-index.md`, linking these package contracts:

| Source boundary | Planned output |
| --- | --- |
| `deeptutor/__init__.py`, `__main__.py`, `__version__.py`, `response_languages.py` | `backend/core-entrypoints.md` |
| `deeptutor/app/` | `backend/core-app.md` |
| `deeptutor/config/` | `backend/core-config.md` |
| `deeptutor/core/` | `backend/core-core.md` |
| `deeptutor/events/` | `backend/core-events.md` |
| `deeptutor/i18n/` | `backend/core-i18n.md` |
| `deeptutor/logging/` | `backend/core-logging.md` |
| `deeptutor/utils/` | `backend/core-utils.md` |
| `deeptutor/plugins/` | `backend/core-plugins.md` |
| `deeptutor/textbook_struct/` | `backend/core-textbook_struct.md` |
| `deeptutor/skills/builtin/` and its shipped assets | `backend/core-skills.md` |
| Loose files in `deeptutor/runtime/` | `backend/runtime.md` |
| `deeptutor/runtime/agentic/` | `backend/runtime-agentic.md` |
| `deeptutor/runtime/bootstrap/` | `backend/runtime-bootstrap.md` |
| `deeptutor/runtime/coordination/` | `backend/runtime-coordination.md` |
| `deeptutor/runtime/providers/` | `backend/runtime-providers.md` |
| `deeptutor/runtime/registry/` | `backend/runtime-registry.md` |

Include logging adapters/stats and utils/network under their parent contract. `deeptutor/app/engine.py` is a compatibility re-export; the implementation owner is `deeptutor/runtime/turn_engine.py`. Do not create a contract for nonexistent `deeptutor/app.py`.

### Agents, tools, capabilities, and domain

| Source package | Action | Planned output |
| --- | --- | --- |
| `deeptutor/agents/_shared/` | Create | `backend/agents-_shared.md` |
| `deeptutor/agents/chat/` | Create | `backend/agents-chat.md` |
| `deeptutor/agents/loop/` | Create | `backend/agents-loop.md` |
| `deeptutor/agents/math_animator/` | Create | `backend/agents-math_animator.md` |
| `deeptutor/agents/notebook/` | Create | `backend/agents-notebook.md` |
| `deeptutor/agents/question/` | Create | `backend/agents-question.md` |
| `deeptutor/agents/research/` | Create | `backend/agents-research.md` |
| `deeptutor/agents/vision_solver/` | Create | `backend/agents-vision_solver.md` |
| `deeptutor/agents/visualize/` | Create | `backend/agents-visualize.md` |
| `deeptutor/tools/builtin/` | Create | `backend/tools-builtin.md` |
| `deeptutor/tools/prompting/` | Create | `backend/tools-prompting.md` |
| `deeptutor/tools/question/` | Create | `backend/tools-question.md` |
| `deeptutor/tools/vision/` | Create | `backend/tools-vision.md` |
| Loose agent/tool modules | Create | `backend/agents-tools-shared.md` |
| `deeptutor/capabilities/ask_questions/` | Create | `backend/capabilities-ask_questions.md` |
| `deeptutor/capabilities/audio_overview/` | Create | `backend/capabilities-audio_overview.md` |
| `deeptutor/capabilities/course_study/` | Create | `backend/capabilities-course_study.md` |
| `deeptutor/capabilities/explore_context/` | Create | `backend/capabilities-explore_context.md` |
| `deeptutor/capabilities/ima/` | Create | `backend/capabilities-ima.md` |
| `deeptutor/capabilities/marginnote4/` | Create | `backend/capabilities-marginnote4.md` |
| `deeptutor/capabilities/mastery/` | Create | `backend/capabilities-mastery.md` |
| `deeptutor/capabilities/obsidian/` | Create | `backend/capabilities-obsidian.md` |
| `deeptutor/capabilities/partner_authoring/` | Create | `backend/capabilities-partner_authoring.md` |
| `deeptutor/capabilities/partner_group/` | Create | `backend/capabilities-partner_group.md` |
| `deeptutor/capabilities/prompts/` | Create | `backend/capabilities-prompts.md` |
| `deeptutor/capabilities/reading/` | Create | `backend/capabilities-reading.md` |
| `deeptutor/capabilities/setup/` | Create | `backend/capabilities-setup.md` |
| `deeptutor/capabilities/solve/` | Create | `backend/capabilities-solve.md` |
| `deeptutor/capabilities/subagent/` | Create | `backend/capabilities-subagent.md` |
| Loose capability modules and registry integration | Create | `backend/capabilities-shared.md` |
| `deeptutor/book/` | Review | `backend/domain-book.md` |
| `deeptutor/co_writer/` | Review | `backend/domain-co_writer.md` |
| `deeptutor/knowledge/` | Create | `backend/domain-knowledge.md` |
| `deeptutor/learning/` | Create | `backend/domain-learning.md` |
| `deeptutor/partners/` | Create | `backend/domain-partners.md` |
| `deeptutor/reading/` | Create | `backend/domain-reading.md` |
| `deeptutor/video_learning/` | Create | `backend/domain-video_learning.md` |
| `deeptutor/visualizers/` | Create | `backend/domain-visualizers.md` |

Create `backend/agents-tools-index.md`, `backend/capabilities-index.md`, and `backend/domain-index.md`. Include every explicit tool registration, user-toggle name, mount gate, capability registration, and IM channel implementation. Prompt and built-in skill assets are explicit handoff exceptions to EGM's non-code pruning; link real assets rather than inventing child READMEs.

### API and multi-user

Create `backend/api-index.md`, `backend/api-main.md`, `backend/api-contracts.md`, `backend/api-utils.md`, and `backend/multi-user.md`. The API main contract owns startup/shutdown ordering, middleware, static mounts, direct app routes, router mounting, and server entry points. The index owns the consolidated HTTP/WebSocket route table; router contracts own handler/auth detail.

Create one `backend/api-<module>.md` per router module in this observed list. Helper/initialization modules have no routes unless source explicitly registers them; cover those in the API main or contracts owner.

`agent_config`, `attachments`, `auth`, `book`, `capabilities`, `capabilities_settings`, `co_writer`, `courses`, `dashboard`, `file_library`, `file_preview`, `imports`, `knowledge`, `learning_journal`, `marginnote4`, `mastery_path`, `mcp_settings`, `memory`, `multi_user`, `notebook`, `outputs`, `partner_groups`, `partners`, `personas`, `plugins`, `practice`, `question`, `question_notebook`, `quiz_judge`, `reading`, `reading_extensions`, `sessions`, `settings`, `skills`, `space_cli_apps`, `space_mcp`, `subagents`, `system`, `task_board`, `tools`, `unified_ws`, `video_learning`, `visualizers`, `voice`, `workspace`.

### Services

Create `backend/services/index-a.md` (cli_apps through llm), `backend/services/index-b.md` (mcp through rag), and `backend/services/index-c.md` (research through workspace, plus loose modules). Use explicit links in all three indexes. Each service is owned exactly once; cross-link shared interfaces.

| Source package | Action | Planned output |
| --- | --- | --- |
| `deeptutor/services/cli_apps/` | Review | `backend/services/cli_apps.md` |
| `deeptutor/services/codex_auth/` | Create | `backend/services/codex_auth.md` |
| `deeptutor/services/config/` | Create | `backend/services/config.md` |
| `deeptutor/services/cron/` | Create | `backend/services/cron.md` |
| `deeptutor/services/embedding/` | Create | `backend/services/embedding.md` |
| `deeptutor/services/github_source/` | Create | `backend/services/github_source.md` |
| `deeptutor/services/imagegen/` | Create | `backend/services/imagegen.md` |
| `deeptutor/services/learning_journal/` | Create | `backend/services/learning_journal.md` |
| `deeptutor/services/llm/` | Create | `backend/services/llm.md`, `backend/services/llm-providers.md`, `backend/services/llm-streaming-usage.md` |
| `deeptutor/services/mcp/` | Create | `backend/services/mcp.md` |
| `deeptutor/services/memory/` | Review | `backend/services/memory.md` |
| `deeptutor/services/model_selection/` | Review | `backend/services/model_selection.md` |
| `deeptutor/services/notebook/` | Create | `backend/services/notebook.md` |
| `deeptutor/services/parsing/` | Create | `backend/services/parsing.md` |
| `deeptutor/services/partner_groups/` | Create | `backend/services/partner_groups.md` |
| `deeptutor/services/partners/` | Create | `backend/services/partners.md` |
| `deeptutor/services/persona/` | Create | `backend/services/persona.md` |
| `deeptutor/services/practice/` | Create | `backend/services/practice.md` |
| `deeptutor/services/prompt/` | Create | `backend/services/prompt.md` |
| `deeptutor/services/rag/` | Create | `backend/services/rag-pipeline.md`, `backend/services/rag-indexing.md`, `backend/services/rag-retrieval.md`, `backend/services/rag-storage.md` |
| `deeptutor/services/research/` | Review | `backend/services/research.md` |
| `deeptutor/services/sandbox/` | Review | `backend/services/sandbox.md` |
| `deeptutor/services/search/` | Review | `backend/services/search.md` |
| `deeptutor/services/session/` | Create | `backend/services/session.md`, `backend/services/session-turns.md`, `backend/services/session-stores.md` |
| `deeptutor/services/settings/` | Create | `backend/services/settings.md` |
| `deeptutor/services/setup/` | Create | `backend/services/setup.md` |
| `deeptutor/services/skill/` | Create | `backend/services/skill.md` |
| `deeptutor/services/storage/` | Create | `backend/services/storage.md` |
| `deeptutor/services/subagent/` | Create | `backend/services/subagent.md` |
| `deeptutor/services/videogen/` | Create | `backend/services/videogen.md` |
| `deeptutor/services/voice/` | Create | `backend/services/voice.md` |
| `deeptutor/services/web_source/` | Create | `backend/services/web_source.md` |
| `deeptutor/services/workspace/` | Create | `backend/services/workspace.md` |
| Loose files in `deeptutor/services/` | Create | `backend/services/shared.md` |

The RAG split owns provider/pipeline selection, indexing and recovery, query/retrieval, and persistence/binding respectively. The session split owns public facade/context, durable turn execution/replay, and store protocols/backends respectively. LLM splits own public API/config, provider implementations/compatibility, and streaming/usage/caches/limits respectively. Confirm exact file ownership by reading definitions and imports before writing claims; these labels define work allocation only.

### Web components

Create `web/components-index-a.md` (access through memory) and `web/components-index-b.md` (notebook through workspaces plus loose components). Preserve and repair the nine existing contracts.

| Source package | Action | Planned output |
| --- | --- | --- |
| `web/components/access/` | Review | `web/components-access.md` |
| `web/components/activity/` | Review | `web/components-activity.md` |
| `web/components/agents/` | Review | `web/components-agents.md` |
| `web/components/auth/` | Review | `web/components-auth.md` |
| `web/components/chat/` | Create | `web/components-chat.md`, `web/components-chat-home.md`, `web/components-chat-preview.md` |
| `web/components/cli-apps/` | Review | `web/components-cli-apps.md` |
| `web/components/common/` | Create | `web/components-common.md` |
| `web/components/courses/` | Create | `web/components-courses.md` |
| `web/components/knowledge/` | Create | `web/components-knowledge.md` |
| `web/components/layout/` | Review | `web/components-layout.md` |
| `web/components/learning/` | Create | `web/components-learning.md` |
| `web/components/math-animator/` | Review | `web/components-math-animator.md` |
| `web/components/mcp/` | Review | `web/components-mcp.md` |
| `web/components/memory/` | Review | `web/components-memory.md` |
| `web/components/notebook/` | Create | `web/components-notebook.md` |
| `web/components/partners/` | Create | `web/components-partners.md` |
| `web/components/quiz/` | Create | `web/components-quiz.md` |
| `web/components/reading/` | Create | `web/components-reading.md` |
| `web/components/research/` | Create | `web/components-research.md` |
| `web/components/settings/` | Create | `web/components-settings.md` |
| `web/components/sidebar/` | Create | `web/components-sidebar.md` |
| `web/components/space/` | Create | `web/components-space.md` |
| `web/components/tasks/` | Create | `web/components-tasks.md` |
| `web/components/ui/` | Create | `web/components-ui.md` |
| `web/components/visualize/` | Create | `web/components-visualize.md` |
| `web/components/watching/` | Create | `web/components-watching.md` |
| `web/components/whisper/` | Create | `web/components-whisper.md` |
| `web/components/workspaces/` | Create | `web/components-workspaces.md` |
| Loose `web/components/` files | Create | `web/components-common-root.md` |

Chat root owns its `space/` child unless source review establishes a separate public boundary. The preview contract covers `preview/previewers/`; home covers `home/`.

### Web application and libraries

Create `web/app-features-index.md` and `web/lib-tooling-index.md`.

| Source boundary | Planned output |
| --- | --- |
| `web/app/` including all route groups, API handlers and handoff | `web/app.md` with complete route map |
| `web/features/capabilities/` | `web/features-capabilities.md` |
| `web/features/chat/` | `web/features-chat.md` |
| `web/features/co-writer/` | `web/features-co-writer.md` |
| `web/features/knowledge/` | `web/features-knowledge.md` |
| `web/features/multi-user/` | `web/features-multi-user.md` |
| `web/features/runtime-status/` | `web/features-runtime-status.md` |
| `web/features/settings/` | `web/features-settings.md` |
| `web/contracts/` | `web/contracts.md` |
| `web/shared/` | `web/shared.md` |
| `web/context/` | `web/context.md` |
| `web/hooks/` | `web/hooks.md` |
| `web/types/` | `web/types.md` |
| `web/i18n/`, `web/locales/` | `web/i18n-locales.md` |
| `web/vendor/`, including thinking-orbs | `web/vendor.md` |
| `web/lib/`: transport/auth/proxy | `web/lib-transport-auth.md` |
| `web/lib/`: chat/turn/stream/session/recovery/import | `web/lib-chat-session.md` |
| `web/lib/`: knowledge/reading/media/courses/mastery/practice | `web/lib-learning-content.md` |
| `web/lib/`: provider/setup/settings/tool/MCP/workspace/partners | `web/lib-settings-workspaces.md` |
| `web/lib/`: rendering/formatting/general helpers | `web/lib-rendering-utilities.md` |
| Web build/lint/typecheck/test configs, scripts, eslint helpers, proxy, public assets | `web/tooling.md` |
| Test layout and configured runners | `web/tests.md` |
| Responsive and viewport behavior plus native-app evidence check | `web/mobile.md` |

The five lib subjects are provisional ownership buckets. Enumerate all 205 files exactly once in their Key files sections, then adjust boundaries from exports/imports. A filename match alone cannot justify a behavioral claim. Route groups observed: `(admin)`, `(auth)`, `(settings)`, `(utility)`, `(workspace)`, plus `api` and `handoff`. Strip group names from URL paths only after inspecting actual route files, dynamic segments, and proxy behavior.

### CLI, infrastructure, tests, and root

| Source boundary | Planned output |
| --- | --- |
| All 23 Python CLI files, command mounting, aliases, nested commands | `cli-infra/cli.md` |
| `deeptutor_web/`, `packaging/deeptutor-cli/`, root `SKILL.md` | `cli-infra/packaging.md` |
| Dockerfiles and all five compose variants | `cli-infra/containers.md` |
| Four `.github/workflows/` files, triggers and jobs | `cli-infra/workflows.md` |
| Root scripts, launcher script, requirements, pyproject, import/pre-commit rules | `cli-infra/tooling.md` |
| Public `.env.example` variable names only | `cli-infra/environment.md` |
| `data/` structure only, docs/docs-for-user/examples and supporting assets | `cli-infra/content-layout.md` |
| Backend test layout/configuration only | `tests/backend-tests.md` |
| CLI/infrastructure area index | `cli-infra/index.md` |
| Verified roll-up blueprint, written last | `README.md` |

Compose variants observed: `compose.yaml`, `compose.codex-oauth.yaml`, `docker-compose.yml`, `docker-compose.dev.yml`, and `docker-compose.ghcr.yml`. Workflow files observed: `docker-release.yml`, `pypi-release.yml`, `repository-hygiene.yml`, and `tests.yml`. Triggers/jobs have not been analyzed in this preparation snapshot.

Local `docs/` is ignored by Git. Record its local status and review only explicitly relevant nonsensitive documentation when executing; do not treat local documents as source-of-truth code. `data/` immediate directories observed: `cron/`, `knowledge_bases/`, `memory/`, `partners/`, `system/`, and `user/`; this is structure only, with no persistence-content claims.

## Verification

Preparation checks: this inventory was derived from live directory/file metadata at the recorded HEAD; future output paths above are intentionally unlinked. The preparation plan defines the source-reading and acceptance gates. Full package contracts, route tables, behavior verification, and drift review remain execution work.

