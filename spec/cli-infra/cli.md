# DeepTutor CLI command contracts

## Overview

The Typer entry point exposes one-shot durable capability turns, an interactive chat callback, content/resource management and application/server lifecycle commands. Registration is derived from `add_typer`, the imported register functions and nested decorators without importing the CLI or invoking help. `skill` and `skills` address the same Typer object; alias paths are enumerated explicitly.

## Key files

- `deeptutor_cli/__init__.py` — DeepTutor CLI
- `deeptutor_cli/__main__.py` — Allow running as ``python -m deeptutor_cli`` or ``deeptutor``.
- `deeptutor_cli/_tool_result.py` — Tool-result truncation and on-demand expansion buffer for the CLI.
- `deeptutor_cli/book.py` — ``deeptutor book ...`` CLI commands for the new BookEngine.
- `deeptutor_cli/chat.py` — Interactive chat REPL.
- `deeptutor_cli/common.py` — Shared CLI helpers.
- `deeptutor_cli/config_cmd.py` — CLI Config Command
- `deeptutor_cli/doctor.py` — Setup diagnostics for the DeepTutor CLI.
- `deeptutor_cli/init_cmd.py` — Interactive runtime settings initializer.
- `deeptutor_cli/init_wizard.py` — Interactive setup helpers used by ``deeptutor init``.
- `deeptutor_cli/kb.py` — CLI Knowledge Base Command
- `deeptutor_cli/main.py` — CLI entry point for the standalone ``deeptutor-cli`` package.
- `deeptutor_cli/memory.py` — CLI memory commands for the three-layer memory subsystem (v2).
- `deeptutor_cli/notebook.py` — CLI commands for notebook record management.
- `deeptutor_cli/partner.py` — CLI commands for managing partner instances.
- `deeptutor_cli/plugin.py` — CLI Plugin Command
- `deeptutor_cli/provider_cmd.py` — CLI commands for provider auth and access validation.
- `deeptutor_cli/session_cmd.py` — CLI commands for shared session management.
- `deeptutor_cli/setup_config.py` — Validated, non-interactive setup using the shared runtime settings services.
- `deeptutor_cli/skill.py` — CLI Skill Commands
- `deeptutor_cli/skill_login.py` — Browser OAuth login for skill hubs (loopback token capture)
- `deeptutor_cli/skill_prompts.py` — Interactive taxonomy pickers for ``skill publish`` / ``skill update``.
- `deeptutor_cli/workspace_cmd.py` — CLI commands for the active content workspace.

## Interface

- `[deeptutor_cli/main.py:main]` invokes `[deeptutor_cli/main.py:app]`; `[deeptutor_cli/__main__.py:main]` imports and runs it. `pyproject.toml` exposes `deeptutor = deeptutor_cli.main:main`.
- 12 distinct Typer group objects are mounted at 13 named group paths. The inventory contains 76 command paths and 1 group callback entry.

### Group mounts

| Group path | Main Typer object | Registration module |
| --- | --- | --- |
| `deeptutor partner` | `[deeptutor_cli/main.py:partner_app]` | `[deeptutor_cli/partner.py:register]` |
| `deeptutor chat` | `[deeptutor_cli/main.py:chat_app]` | `[deeptutor_cli/chat.py:register]` |
| `deeptutor kb` | `[deeptutor_cli/main.py:kb_app]` | `[deeptutor_cli/kb.py:register]` |
| `deeptutor skill` | `[deeptutor_cli/main.py:skill_app]` | `[deeptutor_cli/skill.py:register]` |
| `deeptutor skills` | `[deeptutor_cli/main.py:skill_app]` | `[deeptutor_cli/skill.py:register]` |
| `deeptutor memory` | `[deeptutor_cli/main.py:memory_app]` | `[deeptutor_cli/memory.py:register]` |
| `deeptutor plugin` | `[deeptutor_cli/main.py:plugin_app]` | `[deeptutor_cli/plugin.py:register]` |
| `deeptutor config` | `[deeptutor_cli/main.py:config_app]` | `[deeptutor_cli/config_cmd.py:register]` |
| `deeptutor session` | `[deeptutor_cli/main.py:session_app]` | `[deeptutor_cli/session_cmd.py:register]` |
| `deeptutor notebook` | `[deeptutor_cli/main.py:notebook_app]` | `[deeptutor_cli/notebook.py:register]` |
| `deeptutor provider` | `[deeptutor_cli/main.py:provider_app]` | `[deeptutor_cli/provider_cmd.py:register]` |
| `deeptutor book` | `[deeptutor_cli/main.py:book_app]` | `[deeptutor_cli/book.py:register]` |
| `deeptutor workspace` | `[deeptutor_cli/main.py:workspace_app]` | `[deeptutor_cli/workspace_cmd.py:register]` |

### Complete command and callback table

| Command path | Kind | Handler | Arguments/options (declared type/default) |
| --- | --- | --- | --- |
| `deeptutor book health` | command | `[deeptutor_cli/book.py:register.health]` | `<book_id>` str default `...` |
| `deeptutor book list` | command | `[deeptutor_cli/book.py:register.list_books]` | None |
| `deeptutor book refresh-fingerprints` | command | `[deeptutor_cli/book.py:register.refresh_fingerprints]` | `<book_id>` str default `...` |
| `deeptutor chat` | callback | `[deeptutor_cli/chat.py:register.chat]` | `--session` str \| None default `None`; `--workspace` str \| None default `None`; `--tool/-t` list[str] default `[]`; `--capability/-c` str default `'chat'`; `--kb` list[str] default `[]`; `--notebook-ref` list[str] default `[]`; `--history-ref` list[str] default `[]`; `--language/-l` str default `'en'`; `--config` list[str] default `[]`; `--config-json` str \| None default `None` |
| `deeptutor config apply` | command | `[deeptutor_cli/config_cmd.py:register.config_apply]` | `<file>` Path default `...`; `--home` Path \| None default `None`; `--check` bool default `False` |
| `deeptutor config providers` | command | `[deeptutor_cli/config_cmd.py:register.config_providers]` | None |
| `deeptutor config show` | command | `[deeptutor_cli/config_cmd.py:register.config_show]` | `--home` Path \| None default `None` |
| `deeptutor doctor` | command | `[deeptutor_cli/doctor.py:register.doctor]` | `<target>` str \| None default `None`; `--online` bool default `False`; `--format/-f` str default `'rich'` |
| `deeptutor init` | command | `[deeptutor_cli/init_cmd.py:register.init_command]` | `--cli` bool default `False`; `--home` Path \| None default `None`; `--non-interactive` bool default `False` |
| `deeptutor kb add` | command | `[deeptutor_cli/kb.py:register.kb_add]` | `<name>` str default `...`; `--doc/-d` list[str] default `[]`; `--docs-dir` Optional[str] default `None` |
| `deeptutor kb add-github-source` | command | `[deeptutor_cli/kb.py:register.kb_add_github_source]` | `<name>` str default `...`; `--repo/-r` str default `...`; `--branch/-b` str default `'main'`; `--path/-p` str default `''`; `--glob/-g` str default `'*.md'` |
| `deeptutor kb add-web-source` | command | `[deeptutor_cli/kb.py:register.kb_add_web_source]` | `<name>` str default `...`; `--url/-u` str default `...`; `--max-depth` int default `3`; `--max-pages` int default `200` |
| `deeptutor kb connect-kiwix` | command | `[deeptutor_cli/kb.py:register.kb_connect_kiwix]` | `<name>` str default `...`; `--server-url` str default `...`; `--zim-name` str default `...` |
| `deeptutor kb create` | command | `[deeptutor_cli/kb.py:register.kb_create]` | `<name>` str default `...`; `--doc/-d` list[str] default `[]`; `--docs-dir` Optional[str] default `None` |
| `deeptutor kb delete` | command | `[deeptutor_cli/kb.py:register.kb_delete]` | `<name>` str default `...`; `--force/-f` bool default `False` |
| `deeptutor kb eval` | command | `[deeptutor_cli/kb.py:register.kb_eval]` | `<name>` str default `...`; `--dataset/-d` str default `...`; `--top-k/-k` int default `5`; `--mode` Optional[str] default `None`; `--limit` Optional[int] default `None`; `--min-ratio` float default `0.5`; `--save` Optional[str] default `None`; `--format/-f` str default `'rich'`; `--rewrite` Optional[str] default `None` |
| `deeptutor kb eval-diff` | command | `[deeptutor_cli/kb.py:register.kb_eval_diff]` | `<baseline>` str default `...`; `<candidate>` str default `...`; `--format/-f` str default `'rich'` |
| `deeptutor kb info` | command | `[deeptutor_cli/kb.py:register.kb_info]` | `<name>` str default `...` |
| `deeptutor kb list` | command | `[deeptutor_cli/kb.py:register.kb_list]` | `--format/-f` str default `'rich'` |
| `deeptutor kb list-sources` | command | `[deeptutor_cli/kb.py:register.kb_list_sources]` | `<name>` str default `...` |
| `deeptutor kb remove-github-source` | command | `[deeptutor_cli/kb.py:register.kb_remove_github_source]` | `<name>` str default `...`; `--source-id/-s` str default `...` |
| `deeptutor kb remove-web-source` | command | `[deeptutor_cli/kb.py:register.kb_remove_web_source]` | `<name>` str default `...`; `--source-id/-s` str default `...` |
| `deeptutor kb search` | command | `[deeptutor_cli/kb.py:register.kb_search]` | `<name>` str default `...`; `<query>` str default `...`; `--mode` str default `'hybrid'`; `--format/-f` str default `'rich'` |
| `deeptutor kb set-default` | command | `[deeptutor_cli/kb.py:register.kb_set_default]` | `<name>` str default `...` |
| `deeptutor kb sync` | command | `[deeptutor_cli/kb.py:register.kb_sync]` | `<name>` str default `...` |
| `deeptutor memory clear` | command | `[deeptutor_cli/memory.py:register.memory_clear]` | `<target>` str default `'all'`; `--force/-f` bool default `False` |
| `deeptutor memory show` | command | `[deeptutor_cli/memory.py:register.memory_show]` | `<target>` str default `'L3'` |
| `deeptutor notebook add-md` | command | `[deeptutor_cli/notebook.py:register.add_md]` | `<notebook_id>` str default `...`; `<file_path>` str default `...`; `--title` str default `''`; `--type` str default `'chat'` |
| `deeptutor notebook create` | command | `[deeptutor_cli/notebook.py:register.create_notebook]` | `<name>` str default `...`; `--description` str default `''` |
| `deeptutor notebook list` | command | `[deeptutor_cli/notebook.py:register.list_notebooks]` | None |
| `deeptutor notebook remove-record` | command | `[deeptutor_cli/notebook.py:register.remove_record]` | `<notebook_id>` str default `...`; `<record_id>` str default `...` |
| `deeptutor notebook replace-md` | command | `[deeptutor_cli/notebook.py:register.replace_md]` | `<notebook_id>` str default `...`; `<record_id>` str default `...`; `<file_path>` str default `...` |
| `deeptutor notebook show` | command | `[deeptutor_cli/notebook.py:register.show_notebook]` | `<notebook_id>` str default `...`; `--format` str default `'rich'` |
| `deeptutor partner create` | command | `[deeptutor_cli/partner.py:register.partner_create]` | `<name>` str default `...`; `--name/-n` str default `''`; `--soul/-s` str default `''`; `--model/-m` str default `''` |
| `deeptutor partner list` | command | `[deeptutor_cli/partner.py:register.partner_list]` | None |
| `deeptutor partner start` | command | `[deeptutor_cli/partner.py:register.partner_start]` | `<name>` str default `...` |
| `deeptutor partner stop` | command | `[deeptutor_cli/partner.py:register.partner_stop]` | `<name>` str default `...` |
| `deeptutor plugin approve` | command | `[deeptutor_cli/plugin.py:register.plugin_approve]` | `<plugin_id>` str default `...` |
| `deeptutor plugin disable` | command | `[deeptutor_cli/plugin.py:register.plugin_disable]` | `<plugin_id>` str default `...` |
| `deeptutor plugin enable` | command | `[deeptutor_cli/plugin.py:register.plugin_enable]` | `<plugin_id>` str default `...` |
| `deeptutor plugin info` | command | `[deeptutor_cli/plugin.py:register.plugin_info]` | `<name>` str default `...` |
| `deeptutor plugin install` | command | `[deeptutor_cli/plugin.py:register.plugin_install]` | `<artifact>` str default `...`; `--sha256` str default `''`; `--version` str default `'latest'`; `--allow-deprecated` bool default `False`; `--timeout` float default `60.0` |
| `deeptutor plugin list` | command | `[deeptutor_cli/plugin.py:register.plugin_list]` | None |
| `deeptutor plugin rollback` | command | `[deeptutor_cli/plugin.py:register.plugin_rollback]` | `<plugin_id>` str default `...` |
| `deeptutor plugin search` | command | `[deeptutor_cli/plugin.py:register.plugin_search]` | `<query>` str default `''` |
| `deeptutor plugin show` | command | `[deeptutor_cli/plugin.py:register.plugin_show]` | `<plugin_id>` str default `...` |
| `deeptutor plugin state` | command | `[deeptutor_cli/plugin.py:register.plugin_state]` | None |
| `deeptutor plugin uninstall` | command | `[deeptutor_cli/plugin.py:register.plugin_uninstall]` | `<plugin_id>` str default `...` |
| `deeptutor provider login` | command | `[deeptutor_cli/provider_cmd.py:register.provider_login]` | `<provider>` str default `...` |
| `deeptutor run` | command | `[deeptutor_cli/main.py:run_capability]` | `<capability>` str default `...`; `<message>` str default `...`; `--session` str \| None default `None`; `--workspace` str \| None default `None`; `--tool/-t` list[str] default `[]`; `--kb` list[str] default `[]`; `--notebook-ref` list[str] default `[]`; `--history-ref` list[str] default `[]`; `--language/-l` str default `'en'`; `--config` list[str] default `[]`; `--config-json` str \| None default `None`; `--format/-f` str default `'rich'` |
| `deeptutor serve` | command | `[deeptutor_cli/main.py:serve]` | `--host` str default `'0.0.0.0'`; `--port` int \| None default `None`; `--reload` bool default `False` |
| `deeptutor session delete` | command | `[deeptutor_cli/session_cmd.py:register.delete_session]` | `<session_id>` str default `...` |
| `deeptutor session list` | command | `[deeptutor_cli/session_cmd.py:register.list_sessions]` | `--limit` int default `20` |
| `deeptutor session open` | command | `[deeptutor_cli/session_cmd.py:register.open_session]` | `<session_id>` str default `...` |
| `deeptutor session rename` | command | `[deeptutor_cli/session_cmd.py:register.rename_session]` | `<session_id>` str default `...`; `--title` str default `...` |
| `deeptutor session show` | command | `[deeptutor_cli/session_cmd.py:register.show_session]` | `<session_id>` str default `...`; `--format` str default `'rich'` |
| `deeptutor skill install` | command | `[deeptutor_cli/skill.py:register.skill_install]` | `<ref>` str default `...`; `--name` str \| None default `None`; `--force` bool default `False`; `--allow-unverified` bool default `False` |
| `deeptutor skill list` | command | `[deeptutor_cli/skill.py:register.skill_list]` | None |
| `deeptutor skill login` | command | `[deeptutor_cli/skill.py:register.skill_login]` | `<provider>` str \| None default `None`; `--hub` str \| None default `None`; `--no-browser` bool default `False` |
| `deeptutor skill logout` | command | `[deeptutor_cli/skill.py:register.skill_logout]` | `--hub` str \| None default `None` |
| `deeptutor skill publish` | command | `[deeptutor_cli/skill.py:register.skill_publish]` | `<directory>` str default `...`; `--version` str \| None default `None`; `--slug` str \| None default `None`; `--track` str \| None default `None`; `--hub` str \| None default `None`; `--token` str \| None default `None`; `--yes/-y` bool default `False` |
| `deeptutor skill remove` | command | `[deeptutor_cli/skill.py:register.skill_remove]` | `<name>` str default `...` |
| `deeptutor skill search` | command | `[deeptutor_cli/skill.py:register.skill_search]` | `<query>` str default `...`; `--hub` str \| None default `None`; `--limit` int default `10` |
| `deeptutor skill update` | command | `[deeptutor_cli/skill.py:register.skill_update]` | `<directory>` str \| None default `None`; `--hub` str \| None default `None`; `--token` str \| None default `None` |
| `deeptutor skills install` | command | `[deeptutor_cli/skill.py:register.skill_install]` | `<ref>` str default `...`; `--name` str \| None default `None`; `--force` bool default `False`; `--allow-unverified` bool default `False` |
| `deeptutor skills list` | command | `[deeptutor_cli/skill.py:register.skill_list]` | None |
| `deeptutor skills login` | command | `[deeptutor_cli/skill.py:register.skill_login]` | `<provider>` str \| None default `None`; `--hub` str \| None default `None`; `--no-browser` bool default `False` |
| `deeptutor skills logout` | command | `[deeptutor_cli/skill.py:register.skill_logout]` | `--hub` str \| None default `None` |
| `deeptutor skills publish` | command | `[deeptutor_cli/skill.py:register.skill_publish]` | `<directory>` str default `...`; `--version` str \| None default `None`; `--slug` str \| None default `None`; `--track` str \| None default `None`; `--hub` str \| None default `None`; `--token` str \| None default `None`; `--yes/-y` bool default `False` |
| `deeptutor skills remove` | command | `[deeptutor_cli/skill.py:register.skill_remove]` | `<name>` str default `...` |
| `deeptutor skills search` | command | `[deeptutor_cli/skill.py:register.skill_search]` | `<query>` str default `...`; `--hub` str \| None default `None`; `--limit` int default `10` |
| `deeptutor skills update` | command | `[deeptutor_cli/skill.py:register.skill_update]` | `<directory>` str \| None default `None`; `--hub` str \| None default `None`; `--token` str \| None default `None` |
| `deeptutor start` | command | `[deeptutor_cli/main.py:start]` | `--home` Path \| None default `None`; `--dev` bool default `False`; `--detach` bool default `False`; `--open-browser/--no-browser` bool default `True` |
| `deeptutor stop` | command | `[deeptutor_cli/main.py:stop]` | `--home` Path \| None default `None` |
| `deeptutor workspace reset` | command | `[deeptutor_cli/workspace_cmd.py:register.reset]` | None |
| `deeptutor workspace set` | command | `[deeptutor_cli/workspace_cmd.py:register.set_workspace]` | `<folder>` Path default `...` |
| `deeptutor workspace show` | command | `[deeptutor_cli/workspace_cmd.py:register.show]` | None |

### Behavior, delegation and failure surface

- `[deeptutor_cli/book.py:register.health]`: Inspect KB drift + log.md health for a book. Direct operation calls: `engine.kb_drift_report`, `engine.log_health`, `get_book_engine`, `json.dumps`.
- `[deeptutor_cli/book.py:register.list_books]`: List all books in the local workspace. Direct operation calls: `engine.list_books`, `get_book_engine`.
- `[deeptutor_cli/book.py:register.refresh_fingerprints]`: Re-snapshot KB fingerprints; clears the stale-page list. Direct operation calls: `engine.refresh_kb_fingerprints`, `get_book_engine`, `json.dumps`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/chat.py:register.chat]`: Enter interactive chat REPL. Use `deeptutor run` for single-turn execution. Direct operation calls: `ChatState`, `_chat_repl`, `_parse_notebook_refs`, `initial_config.update`, `item.strip`, `maybe_run`, `parse_config_items`, `parse_json_object`, `typer.BadParameter`. Explicit failures: `typer.BadParameter(str(exc))`.
- `[deeptutor_cli/config_cmd.py:register.config_apply]`: Apply LLM, embedding, search, and port configuration without prompts. Direct operation calls: `'.'.join`, `SetupConfig.model_validate`, `apply_setup`, `exc.errors`, `file.read_text`, `getattr`, `json.dumps`, `json.loads`, `map`, `prepare_profiles`, `prepare_system`, `select_runtime_home`, `typer.Exit`. Explicit failures: `typer.Exit(code=2)`.
- `[deeptutor_cli/config_cmd.py:register.config_providers]`: List supported setup providers and their defaults as JSON. Direct operation calls: `json.dumps`, `provider_options`.
- `[deeptutor_cli/config_cmd.py:register.config_show]`: Show current configuration. Direct operation calls: `json.dumps`, `load_config_with_main`, `load_system_settings`, `main_cfg.get`, `main_cfg.get('system', {}).get`, `main_cfg.get('tools', {}).keys`, `resolve_embedding_runtime_config`, `resolve_llm_runtime_config`, `resolve_search_runtime_config`, `select_runtime_home`.
- `[deeptutor_cli/doctor.py:register.doctor]`: Check whether DeepTutor is ready to start a session. Direct operation calls: `_render_rich`, `asyncio.run`, `json.dumps`, `report.to_dict`, `run_diagnostics`, `run_runtime_diagnostics`, `typer.BadParameter`, `typer.Exit`. Explicit failures: `typer.BadParameter("must be 'rich' or 'json'", param_hint='--format')`; `typer.BadParameter("must be 'runtime'", param_hint='target')`; `typer.Exit(code=1)`.
- `[deeptutor_cli/init_cmd.py:register.init_command]`: Create or update data/user/settings for this workspace. Direct operation calls: `run_init`.
- `[deeptutor_cli/kb.py:register.kb_add]`: Add documents to an existing knowledge base. Direct operation calls: `_collect_documents`, `_get_kb_manager`, `add_documents`, `asyncio.run`, `mgr.list_knowledge_bases`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_add_github_source]`: Add a GitHub repo as a Markdown document source for a KB. Direct operation calls: `_get_kb_manager`, `json.dumps`, `mgr.add_github_source`, `mgr.list_knowledge_bases`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_add_web_source]`: Add a documentation site URL as a source for a KB. Direct operation calls: `_get_kb_manager`, `json.dumps`, `mgr.add_web_source`, `mgr.list_knowledge_bases`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_connect_kiwix]`: Connect an existing ZIM archive without copying or indexing it. Direct operation calls: `KiwixClient`, `_get_kb_manager`, `_get_kb_manager().register_kiwix_kb`, `asyncio.run`, `client.probe`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_create]`: Initialize a new knowledge base from documents. Direct operation calls: `_collect_documents`, `_get_kb_manager`, `asyncio.run`, `initialize_knowledge_base`, `mgr.list_knowledge_bases`, `typer.Exit`, `validate_knowledge_base_name`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_delete]`: Delete a knowledge base. Direct operation calls: `_get_kb_manager`, `mgr.delete_knowledge_base`, `typer.Abort`, `typer.Exit`, `typer.confirm`. Explicit failures: `typer.Abort()`; `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_eval]`: Score a knowledge base's retrieval quality against a QA set. Direct operation calls: `MatchPolicy`, `RetrievalEvaluator`, `_build_eval_progress`, `_get_kb_manager`, `_load_eval_dataset`, `_parse_rewrite_flag`, `_render_eval_report`, `_resolve_eval_provider`, `_save_eval_report`, `asyncio.run`, `eval_set.limited`, `evaluator.evaluate`, `mgr.list_knowledge_bases`, `report.to_json`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_eval_diff]`: Diff two `kb eval` reports to quantify a retrieval change. Direct operation calls: `_load_eval_report`, `diff.summary_lines`, `diff.to_dict`, `diff_reports`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`; `typer.Exit(code=2)`.
- `[deeptutor_cli/kb.py:register.kb_info]`: Show details of a knowledge base. Direct operation calls: `_get_kb_manager`, `json.dumps`, `mgr.get_info`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_list]`: List all knowledge bases. Direct operation calls: `Table`, `_get_kb_manager`, `info.get`, `items.append`, `json.dumps`, `metadata.get`, `mgr.get_info`, `mgr.list_knowledge_bases`, `stats.get`.
- `[deeptutor_cli/kb.py:register.kb_list_sources]`: List GitHub and web sources for a KB. Direct operation calls: `Table`, `_get_kb_manager`, `mgr.get_github_sources`, `mgr.get_web_sources`, `mgr.list_knowledge_bases`, `source.get`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_remove_github_source]`: Remove a GitHub source from a KB. Direct operation calls: `_get_kb_manager`, `mgr.remove_github_source`.
- `[deeptutor_cli/kb.py:register.kb_remove_web_source]`: Remove a web source from a KB. Direct operation calls: `_get_kb_manager`, `mgr.remove_web_source`.
- `[deeptutor_cli/kb.py:register.kb_search]`: Search a knowledge base. Direct operation calls: `_get_kb_manager`, `asyncio.run`, `json.dumps`, `mgr.list_knowledge_bases`, `rag_search`, `read_pageindex_with_agent`, `resolve_bound_provider`, `result.get`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_set_default]`: Set the default knowledge base. Direct operation calls: `_get_kb_manager`, `mgr.set_default`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/kb.py:register.kb_sync]`: Immediately sync all GitHub and web sources for a KB. Direct operation calls: `_get_kb_manager`, `asyncio.run`, `gh_sync`, `mgr.get_github_sources`, `mgr.get_web_sources`, `mgr.list_knowledge_bases`, `source.get`, `src.get`, `typer.Exit`, `web_sync`. Explicit failures: `typer.Exit(code=0)`; `typer.Exit(code=1)`.
- `[deeptutor_cli/memory.py:register.memory_clear]`: Clear memory (use 'all' for a full reset, or a surface name for L1 only). Direct operation calls: `child.is_file`, `child.unlink`, `entry.is_dir`, `entry.is_file`, `entry.rglob`, `entry.unlink`, `f.unlink`, `paths.memory_root`, `paths.trace_dir`, `paths.trace_dir(surface).glob`, `paths.trace_dir(target).glob`, `root.exists`, `root.iterdir`, `typer.Abort`, `typer.Exit`, `typer.confirm`. Explicit failures: `typer.Abort()`; `typer.Exit(1)`.
- `[deeptutor_cli/memory.py:register.memory_show]`: Display memory document content. Direct operation calls: `', '.join`, `Markdown`, `Panel`, `content.strip`, `get_memory_store`, `store.read_l3_concat`, `store.read_raw`, `typer.Exit`. Explicit failures: `typer.Exit(1)`.
- `[deeptutor_cli/notebook.py:register.add_md]`: Add a markdown file as a record to a notebook. Direct operation calls: `DeepTutorApp`, `client.add_record`, `path.exists`, `path.read_text`, `record.get`, `result.get`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/notebook.py:register.create_notebook]`: Create a notebook. Direct operation calls: `DeepTutorApp`, `client.create_notebook`, `json.dumps`.
- `[deeptutor_cli/notebook.py:register.list_notebooks]`: List notebooks. Direct operation calls: `DeepTutorApp`, `client.list_notebooks`, `print_notebook_table`.
- `[deeptutor_cli/notebook.py:register.remove_record]`: Delete a notebook record. Direct operation calls: `DeepTutorApp`, `client.remove_record`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/notebook.py:register.replace_md]`: Replace a notebook record's output with content from a markdown file. Direct operation calls: `DeepTutorApp`, `client.update_record`, `path.exists`, `path.read_text`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/notebook.py:register.show_notebook]`: Show a notebook and its records. Direct operation calls: `DeepTutorApp`, `client.get_notebook`, `json.dumps`, `notebook.get`, `record.get`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/partner.py:register.partner_create]`: Create a new partner configuration and start it. Direct operation calls: `PartnerConfig`, `asyncio.run`, `get_partner_manager`, `mgr.save_config`, `mgr.start_partner`, `typer.Exit`, `write_soul`. Explicit failures: `typer.Exit(1)`.
- `[deeptutor_cli/partner.py:register.partner_list]`: List all partners. Direct operation calls: `', '.join`, `Table`, `get_partner_manager`, `get_partner_manager().list_partners`, `p.get`, `selection.get`.
- `[deeptutor_cli/partner.py:register.partner_start]`: Start a partner. Direct operation calls: `asyncio.run`, `get_partner_manager`, `mgr.start_partner`, `typer.Exit`. Explicit failures: `typer.Exit(1)`.
- `[deeptutor_cli/partner.py:register.partner_stop]`: Stop a running partner. Direct operation calls: `asyncio.run`, `get_partner_manager`, `mgr.stop_partner`.
- `[deeptutor_cli/plugin.py:register.plugin_approve]`: Approve the exact permissions declared by an installed plugin. Direct operation calls: `get_plugin_registry`, `get_plugin_registry().approve`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_disable]`: Record an installed plugin package as disabled. Direct operation calls: `get_plugin_registry`, `get_plugin_registry().set_enabled`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_enable]`: Record an installed plugin package as enabled. Direct operation calls: `get_plugin_registry`, `get_plugin_registry().set_enabled`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_info]`: Show details of a tool, capability, or plugin package. Direct operation calls: `DeepTutorApp`, `DeepTutorApp().get_capability_availability`, `asdict`, `definition.to_openai_schema`, `get_capability_registry`, `get_capability_registry().get`, `get_plugin_registry`, `get_plugin_registry().get_plugin`, `get_tool_registry`, `get_tool_registry().get`, `json.dumps`, `record.to_dict`, `tool.get_definition`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_install]`: Install a local or catalog-pinned wheel in an isolated environment. Direct operation calls: `CatalogInstallManager`, `CatalogInstallManager().install`, `PluginLifecycleManager`, `PluginLifecycleManager().install`, `artifact.lower`, `artifact.lower().endswith`, `json_module.dumps`, `local_artifact.exists`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_list]`: List registered tools, capabilities, and plugin packages. Direct operation calls: `Table`, `get_capability_registry`, `get_capability_registry().get_manifests`, `get_plugin_registry`, `get_plugin_registry().list_plugins`, `get_tool_registry`, `get_tool_registry().get_definitions`.
- `[deeptutor_cli/plugin.py:register.plugin_rollback]`: Restore the previous managed plugin version. Direct operation calls: `PluginLifecycleManager`, `PluginLifecycleManager().rollback`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_search]`: Search the vendored official plugin catalog. Direct operation calls: `Table`, `entry.description_i18n.get`, `search_catalog`.
- `[deeptutor_cli/plugin.py:register.plugin_show]`: Show full plugin package metadata. Direct operation calls: `PluginRecord`, `get_catalog_entry`, `get_plugin_registry`, `get_plugin_registry().get_plugin`, `json.dumps`, `record.to_dict`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/plugin.py:register.plugin_state]`: Show installed, catalog, approval, and compatibility state. Direct operation calls: `Table`, `get_plugin_registry`, `get_plugin_registry().list_plugins`.
- `[deeptutor_cli/plugin.py:register.plugin_uninstall]`: Remove a managed plugin, its environments, artifacts, and state. Direct operation calls: `PluginLifecycleManager`, `PluginLifecycleManager().uninstall`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/provider_cmd.py:register.provider_login]`: Authenticate or validate provider access. Direct operation calls: `_login_codebuddy`, `_login_github_copilot`, `_login_openai_codex`, `maybe_run`, `provider.strip`, `provider.strip().lower`, `provider.strip().lower().replace`, `typer.BadParameter`. Explicit failures: `typer.BadParameter(f'Unknown provider `{provider}`. Supported: openai-codex, github-copilot, codebuddy')`.
- `[deeptutor_cli/main.py:run_capability]`: Run any capability in a single turn (agent-first entry point). Direct operation calls: `DeepTutorApp`, `build_turn_request`, `maybe_run`, `run_turn_and_render`.
- `[deeptutor_cli/main.py:serve]`: Start the DeepTutor API server. Direct operation calls: `asyncio.WindowsProactorEventLoopPolicy`, `asyncio.set_event_loop_policy`, `get_backend_port`, `get_ws_max_size`, `load_system_settings`, `load_system_settings().get`, `max`, `set_mode`, `typer.Exit`, `uvicorn.run`. Explicit failures: `typer.Exit(code=1)`; `typer.Exit(code=2)`. With `DEEPTUTOR_TURN_E2E_FIXTURE=1` it exits unless `--host` is loopback (`refuse_unsafe_bind`, [testing](../backend/testing.md)).
- `[deeptutor_cli/session_cmd.py:register.delete_session]`: Move a session to the recycle bin (soft delete, recoverable). Direct operation calls: `_delete_session`, `maybe_run`.
- `[deeptutor_cli/session_cmd.py:register.list_sessions]`: List existing sessions. Direct operation calls: `_list_sessions`, `maybe_run`.
- `[deeptutor_cli/session_cmd.py:register.open_session]`: Enter the interactive chat REPL with an existing session. Direct operation calls: `ChatState`, `_chat_repl`, `maybe_run`.
- `[deeptutor_cli/session_cmd.py:register.rename_session]`: Rename a session. Direct operation calls: `_rename_session`, `maybe_run`.
- `[deeptutor_cli/session_cmd.py:register.show_session]`: Show a session and its persisted messages. Direct operation calls: `_show_session`, `maybe_run`.
- `[deeptutor_cli/skill.py:register.skill_install]`: Install a skill from a hub into the local skill library. Direct operation calls: `', '.join`, `get_skill_service`, `install_from_hub`, `service.summary_entries`, `typer.Exit`, `{'ok': 'green', 'suspicious': 'red'}.get`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/skill.py:register.skill_list]`: List local skills, including hub provenance. Direct operation calls: `Table`, `get_skill_service`, `origin.get`, `service.hub_origin`, `service.list_skills`, `str(origin.get('version') or '').strip`.
- `[deeptutor_cli/skill.py:register.skill_login]`: 浏览器授权登录到 skill hub，令牌保存在本地供 publish / update 使用。 Direct operation calls: `(hub or default_hub()).strip`, `(hub or default_hub()).strip().lower`, `(provider or '').strip`, `(provider or '').strip().lower`, `Option`, `credentials.store_token`, `default_hub`, `get_hub_provider`, `getattr`, `hub_origin_from_base`, `run_login`, `select_one`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/skill.py:register.skill_logout]`: 清除本地保存的某个 hub 登录令牌。 Direct operation calls: `(hub or default_hub()).strip`, `(hub or default_hub()).strip().lower`, `credentials.clear_token`, `default_hub`.
- `[deeptutor_cli/skill.py:register.skill_publish]`: Publish a skill: interactively tag it (track + facets), then upload. Direct operation calls: `(hub or default_hub()).strip`, `(hub or default_hub()).strip().lower`, `(version or str(fm.get('version') or '')).strip`, `_resolve_token`, `_summary_table`, `collect_classification`, `default_hub`, `fm.get`, `preflight_skill_dir`, `publish_to_hub`, `read_skill_metadata`, `resolve_publish_identity`, `sys.stdin.isatty`, `typer.Exit`, `typer.confirm`, `typer.prompt`, `typer.prompt('\n版本号 version (semver)', default='1.0.0').strip`. Explicit failures: `typer.Exit(code=0)`; `typer.Exit(code=1)`.
- `[deeptutor_cli/skill.py:register.skill_remove]`: Remove a user-layer skill (builtin skills are read-only). Direct operation calls: `get_skill_service`, `get_skill_service().delete`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/skill.py:register.skill_search]`: Search a skill hub. Direct operation calls: `', '.join`, `(hub or default_hub()).strip`, `(hub or default_hub()).strip().lower`, `Table`, `default_hub`, `get_hub_provider`, `get_hub_provider(target).search`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/skill.py:register.skill_update]`: 维护已发布技能：列出我的技能 → 选一个 → 回退旧版本，或发布新版本。 Direct operation calls: `(hub or default_hub()).strip`, `(hub or default_hub()).strip().lower`, `Option`, `_resolve_token`, `_summary_table`, `callable`, `chosen.get`, `collect_classification`, `default_hub`, `get_hub_provider`, `getattr`, `lister`, `next`, `preflight_skill_dir`, `publish_to_hub`, `s.get`, `select_one`, `sys.stdin.isatty`, `tag_setter`, `typer.Exit`, `typer.confirm`, `typer.prompt`, `typer.prompt('新版本的 skill 目录路径').strip`, `typer.prompt(f"\n新版本号 version (semver，当前 latest = {current or '-'})").strip`. Explicit failures: `typer.Exit(code=0)`; `typer.Exit(code=1)`.
- `[deeptutor_cli/main.py:start]`: Launch backend + frontend together. Source installs default to production. Direct operation calls: `start_web`.
- `[deeptutor_cli/main.py:stop]`: Stop a DeepTutor launcher started with ``--detach``. Direct operation calls: `stop_web`, `typer.Exit`. Explicit failures: `typer.Exit(code=1)`.
- `[deeptutor_cli/workspace_cmd.py:register.reset]`: Return to DeepTutor's default content workspace. Direct operation calls: `get_content_workspace_service`, `get_content_workspace_service().set_workspace`, `typer.BadParameter`, `typer.echo`. Explicit failures: `typer.BadParameter(str(exc))`.
- `[deeptutor_cli/workspace_cmd.py:register.set_workspace]`: Use FOLDER as the active content workspace. Direct operation calls: `get_content_workspace_service`, `get_content_workspace_service().set_workspace`, `typer.BadParameter`, `typer.echo`. Explicit failures: `typer.BadParameter(str(exc))`.
- `[deeptutor_cli/workspace_cmd.py:register.show]`: Show the active content workspace. Direct operation calls: `get_content_workspace_service`, `get_content_workspace_service().describe_current`, `typer.echo`.

## Depends on / used by

Imports application facade/contracts, runtime launcher/mode/logging, knowledge/RAG, Partner, model/provider/setup, memory/session/notebook/skill services, Typer/Rich and prompt-toolkit helpers. Full and CLI-only distributions share the `deeptutor` entry point; [packaging](packaging.md) owns installation boundaries. API/server behavior is documented in [API lifecycle](../backend/api-main.md).

## Invariants

- `[deeptutor_cli/main.py:run_capability]` constructs a normalized TurnRequest and submits through DeepTutorApp; `--tool` is subject to the runtime toggle/context/account gates, not arbitrary tool loading.
- `[deeptutor_cli/chat.py:register]` installs `invoke_without_command=True`; the callback exits early when a subcommand was invoked. Existing-session preferences restore capability/tools/KB/language; slash-command handling changes REPL state or explicitly regenerates the previous turn. Chat is not a single decorated command on the root.
- `[deeptutor_cli/main.py:serve]` rejects reload with more than one backend worker (exit 2); missing server dependencies exit 1. It configures policy-derived WebSocket limits/keep-alive and disables proxy-header trust.
- `[deeptutor_cli/doctor.py:register]` permits rich/json and optional target runtime; failed required diagnostics exit 1. Online mode can spend provider usage and is opt-in.
- `[deeptutor_cli/kb.py:_resolve_eval_provider]` rejects PageIndex Cloud/OSS for ranked-chunk evaluation because reasoning retrieval belongs inside an agent loop.
- `[deeptutor_cli/common.py:build_turn_request]` and parser helpers reject malformed config/reference input before dispatch. Every individual command's explicit failures and direct operations are listed above; aliases share implementation and policy.

## Side Effects

Actual command execution can initialize runtime settings, create/update/delete resources, run model/network requests, spawn connector/runtime processes, start/stop servers, launch OAuth/browser interactions, stream terminal output and write exports. The command table is documentation of those interfaces, not execution of them. The module main initializes CLI mode/logging when imported; no CLI import or help invocation occurred in this analysis.

## Verification

All 23 Python modules were parsed in full; group mounts, imported register calls, command/callback decorators, explicit and inferred names, both skill alias paths and declared options/defaults were reconciled. Command handler bodies were inspected through source/AST operation and failure extraction. Suggested application checks (not executed): `python -m pytest tests/cli tests/app` from repository root. Runtime credential/provider/server behavior is not asserted by this static inventory.
