# Tool prompt hints

## Overview

The loader reads tool-specific localized YAML hints into ToolPromptHints; English/Chinese hint assets are explicitly inventoried. Hints supplement a schema and do not register or authorize a tool.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/tools/prompting/__init__.py](../../deeptutor/tools/prompting/__init__.py) | Prompt hint loading and rendering helpers for tools. |
| [deeptutor/tools/prompting/hints/en/ask_user.yaml](../../deeptutor/tools/prompting/hints/en/ask_user.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/brainstorm.yaml](../../deeptutor/tools/prompting/hints/en/brainstorm.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/exec.yaml](../../deeptutor/tools/prompting/hints/en/exec.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/geogebra_analysis.yaml](../../deeptutor/tools/prompting/hints/en/geogebra_analysis.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/github.yaml](../../deeptutor/tools/prompting/hints/en/github.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/imagegen.yaml](../../deeptutor/tools/prompting/hints/en/imagegen.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/kb_files.yaml](../../deeptutor/tools/prompting/hints/en/kb_files.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/knowledge_frontier.yaml](../../deeptutor/tools/prompting/hints/en/knowledge_frontier.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/learning_status.yaml](../../deeptutor/tools/prompting/hints/en/learning_status.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/learning_update.yaml](../../deeptutor/tools/prompting/hints/en/learning_update.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/list_notebook.yaml](../../deeptutor/tools/prompting/hints/en/list_notebook.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/load_tools.yaml](../../deeptutor/tools/prompting/hints/en/load_tools.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/mastery_new_session.yaml](../../deeptutor/tools/prompting/hints/en/mastery_new_session.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/mastery_open_session.yaml](../../deeptutor/tools/prompting/hints/en/mastery_open_session.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/mastery_sessions.yaml](../../deeptutor/tools/prompting/hints/en/mastery_sessions.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/mastery_topics.yaml](../../deeptutor/tools/prompting/hints/en/mastery_topics.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/paper_search.yaml](../../deeptutor/tools/prompting/hints/en/paper_search.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/question_bank.yaml](../../deeptutor/tools/prompting/hints/en/question_bank.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/rag.yaml](../../deeptutor/tools/prompting/hints/en/rag.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/read_memory.yaml](../../deeptutor/tools/prompting/hints/en/read_memory.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/read_skill.yaml](../../deeptutor/tools/prompting/hints/en/read_skill.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/read_source.yaml](../../deeptutor/tools/prompting/hints/en/read_source.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/reason.yaml](../../deeptutor/tools/prompting/hints/en/reason.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/videogen.yaml](../../deeptutor/tools/prompting/hints/en/videogen.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/web_fetch.yaml](../../deeptutor/tools/prompting/hints/en/web_fetch.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/web_search.yaml](../../deeptutor/tools/prompting/hints/en/web_search.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/write_memory.yaml](../../deeptutor/tools/prompting/hints/en/write_memory.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/write_note.yaml](../../deeptutor/tools/prompting/hints/en/write_note.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/en/zotero_search.yaml](../../deeptutor/tools/prompting/hints/en/zotero_search.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/ask_user.yaml](../../deeptutor/tools/prompting/hints/zh/ask_user.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/brainstorm.yaml](../../deeptutor/tools/prompting/hints/zh/brainstorm.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/exec.yaml](../../deeptutor/tools/prompting/hints/zh/exec.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/geogebra_analysis.yaml](../../deeptutor/tools/prompting/hints/zh/geogebra_analysis.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/github.yaml](../../deeptutor/tools/prompting/hints/zh/github.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/imagegen.yaml](../../deeptutor/tools/prompting/hints/zh/imagegen.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/kb_files.yaml](../../deeptutor/tools/prompting/hints/zh/kb_files.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/knowledge_frontier.yaml](../../deeptutor/tools/prompting/hints/zh/knowledge_frontier.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/learning_status.yaml](../../deeptutor/tools/prompting/hints/zh/learning_status.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/learning_update.yaml](../../deeptutor/tools/prompting/hints/zh/learning_update.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/list_notebook.yaml](../../deeptutor/tools/prompting/hints/zh/list_notebook.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/load_tools.yaml](../../deeptutor/tools/prompting/hints/zh/load_tools.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/mastery_new_session.yaml](../../deeptutor/tools/prompting/hints/zh/mastery_new_session.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/mastery_open_session.yaml](../../deeptutor/tools/prompting/hints/zh/mastery_open_session.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/mastery_sessions.yaml](../../deeptutor/tools/prompting/hints/zh/mastery_sessions.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/mastery_topics.yaml](../../deeptutor/tools/prompting/hints/zh/mastery_topics.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/paper_search.yaml](../../deeptutor/tools/prompting/hints/zh/paper_search.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/question_bank.yaml](../../deeptutor/tools/prompting/hints/zh/question_bank.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/rag.yaml](../../deeptutor/tools/prompting/hints/zh/rag.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/read_memory.yaml](../../deeptutor/tools/prompting/hints/zh/read_memory.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/read_skill.yaml](../../deeptutor/tools/prompting/hints/zh/read_skill.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/read_source.yaml](../../deeptutor/tools/prompting/hints/zh/read_source.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/reason.yaml](../../deeptutor/tools/prompting/hints/zh/reason.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/videogen.yaml](../../deeptutor/tools/prompting/hints/zh/videogen.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/web_fetch.yaml](../../deeptutor/tools/prompting/hints/zh/web_fetch.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/web_search.yaml](../../deeptutor/tools/prompting/hints/zh/web_search.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/write_memory.yaml](../../deeptutor/tools/prompting/hints/zh/write_memory.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/write_note.yaml](../../deeptutor/tools/prompting/hints/zh/write_note.yaml) | Localized prompt or instruction resource. |
| [deeptutor/tools/prompting/hints/zh/zotero_search.yaml](../../deeptutor/tools/prompting/hints/zh/zotero_search.yaml) | Localized prompt or instruction resource. |

## Interface

- `load_prompt_hints(tool_name: str, language: str='en') -> ToolPromptHints` [deeptutor/tools/prompting/__init__.py:load_prompt_hints] — Load per-tool prompt hints from YAML with zh/en fallback.
- `class ToolPromptComposer()` [deeptutor/tools/prompting/__init__.py:ToolPromptComposer] — Render prompt metadata into reusable prompt fragments.
- `compose_prompt_text(hints: list[ToolHintEntry], *, format: str='list', language: str='en', **opts: Any) -> str` [deeptutor/tools/prompting/__init__.py:compose_prompt_text] — Render *hints* in the named format. Lives here rather than on a registry so every registry — the process-wide one and any scoped view over it — renders a tool list identically instead of each owning a copy of the format dispatch.

### Supporting local interfaces

- Additional local boundary: [deeptutor/tools/prompting/__init__.py:ToolPromptComposer.__init__] — `__init__(self, language: str='en') -> None`.
- Additional local boundary: [deeptutor/tools/prompting/__init__.py:ToolPromptComposer.format_list] — `format_list(self, hints: list[ToolHintEntry]) -> str`.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/tools/prompting/__init__.py](../../deeptutor/tools/prompting/__init__.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py), [deeptutor/runtime/registry/scoped_registry.py](../../deeptutor/runtime/registry/scoped_registry.py), [deeptutor/runtime/registry/tool_registry.py](../../deeptutor/runtime/registry/tool_registry.py), [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py), [deeptutor/tools/exec_tool.py](../../deeptutor/tools/exec_tool.py), [deeptutor/tools/file_tools.py](../../deeptutor/tools/file_tools.py), [deeptutor/tools/learning_journal_tools.py](../../deeptutor/tools/learning_journal_tools.py), [deeptutor/tools/mastery_nav.py](../../deeptutor/tools/mastery_nav.py), [deeptutor/tools/media_gen_tool.py](../../deeptutor/tools/media_gen_tool.py).

## Invariants

- Language prefixes zh/en normalize to those folders; non-English loads try English second. Missing files produce an empty ToolPromptHints. Existing YAML parse errors are not swallowed here. compose_prompt_text supports list, list_with_usage, table, aliases and phased; another format raises ValueError. [deeptutor/tools/prompting/__init__.py:load_prompt_hints] [deeptutor/tools/prompting/__init__.py:compose_prompt_text]

## Side Effects

- Reads package YAML resources on each load; no cache is declared in load_prompt_hints. Composer operations build text in memory.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/tools/prompting`. These commands are documented, not executed here.
