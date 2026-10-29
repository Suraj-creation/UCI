# services/prompt

## Overview

Prompt management centralizes YAML lookup, language fallback and caching. Language directives and safe nested-string lookup are separate from model invocation.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/prompt/__init__.py` | Prompt Service ============== |
| `deeptutor/services/prompt/language.py` | Shared language directives for prompt-driven LLM calls. |
| `deeptutor/services/prompt/lookup.py` | Reading one string out of a loaded prompt pack. |
| `deeptutor/services/prompt/manager.py` | Unified Prompt Manager - Single source of truth for all prompt loading. Supports multi-language, caching, and language fallbacks. |

## Interface

`PromptManager.load_prompts` resolves module/language packs and caches them; clear/reload are explicit. `prompt_text` reads a string path or fallback. Language helpers append a consistent reader-facing instruction.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `normalize_language(language: str | None) -> str` — [deeptutor/services/prompt/language.py:normalize_language].
- `is_chinese(language: str | None) -> bool` — [deeptutor/services/prompt/language.py:is_chinese]. Whether reader-facing text for *language* should be written in Chinese.
- `language_label(language: str | None) -> str` — [deeptutor/services/prompt/language.py:language_label].
- `language_directive(language: str | None, *, allow_user_override: bool=False) -> str` — [deeptutor/services/prompt/language.py:language_directive]. Return a reader-facing language instruction for prompts.
- `append_language_directive(system_prompt: str | None, language: str | None, *, allow_user_override: bool=False) -> str` — [deeptutor/services/prompt/language.py:append_language_directive]. Append the language directive to an existing system prompt.
- `prompt_text(prompts: dict[str, Any], path: tuple[str, ...], default: str='') -> str` — [deeptutor/services/prompt/lookup.py:prompt_text]. The string at *path* inside *prompts*, or *default*.
- `PromptManager` — [deeptutor/services/prompt/manager.py:PromptManager]. Unified prompt manager with singleton pattern and global caching.
- `get_prompt_manager() -> PromptManager` — [deeptutor/services/prompt/manager.py:get_prompt_manager]. Get the global PromptManager instance.

### Additional caller-facing methods

- `PromptManager.load_prompts(self, module_name: str, agent_name: str, language: str='zh', subdirectory: str | None=None) -> dict[str, Any]` — [deeptutor/services/prompt/manager.py:PromptManager.load_prompts].
- `PromptManager.get_prompt(self, prompts: dict[str, Any], section: str, field: str | None=None, fallback: str='') -> str` — [deeptutor/services/prompt/manager.py:PromptManager.get_prompt].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.runtime.home`, `deeptutor.services.config`.
- Observed consumers (static absolute imports): `deeptutor/agents/base_agent.py`, `deeptutor/book/language.py`, `deeptutor/i18n/status_i18n.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/prompts.py`, `deeptutor/learning/topic_naming.py`, `deeptutor/reading/quiz.py`, `deeptutor/reading/study_guidance.py`, `deeptutor/reading/vocabulary.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/services/suggestions.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/loop/prompt_blocks.py`, `deeptutor/agents/notebook/analysis_agent.py`, `deeptutor/agents/notebook/summarize_agent.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/book/blocks/_language.py`, `deeptutor/book/blocks/_llm_writer.py`, `deeptutor/book/blocks/_prompts.py`, `deeptutor/capabilities/audio_overview/capability.py`, `deeptutor/capabilities/ima/capability.py`, `deeptutor/capabilities/marginnote4/capability.py`, `deeptutor/capabilities/mastery/loop.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/capabilities/obsidian/capability.py`, `deeptutor/capabilities/setup/capability.py`, `deeptutor/capabilities/solve/loop.py`, `deeptutor/services/config/loader.py`, `deeptutor/services/session/context_builder.py`, `deeptutor/agents/math_animator/agents/concept_analysis_agent.py`, `deeptutor/agents/question/agents/followup_agent.py`.

## Invariants

- Non-string/missing nested values return the supplied default [deeptutor/services/prompt/lookup.py:prompt_text].
- Lookup uses explicit language fallback and legacy/current roots [deeptutor/services/prompt/manager.py:PromptManager._fallback_chain], [deeptutor/services/prompt/manager.py:PromptManager._candidate_prompt_dirs].
- File edits do not automatically invalidate cache [deeptutor/services/prompt/manager.py:PromptManager.clear_cache].

## Side Effects

Reads YAML prompt files and mutates process prompt caches/singleton. String lookup/language helpers are pure; this package does not send model requests.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/prompt`. This command was not run for this documentation task.
