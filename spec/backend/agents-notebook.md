# Notebook synthesis agents

## Overview

NotebookAnalysisAgent and NotebookSummarizeAgent are standalone service adapters for notebook analysis and summarization; they call the LLM service directly rather than subclassing BaseAgent. Local prompt bundles and text helpers provide grounded inputs; notebook persistence remains in services/notebook.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/notebook/__init__.py](../../deeptutor/agents/notebook/__init__.py) | Notebook agents. |
| [deeptutor/agents/notebook/_text.py](../../deeptutor/agents/notebook/_text.py) | Shared text shaping for the notebook agents. |
| [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py) | Notebook analysis agent for cross-record grounding. |
| [deeptutor/agents/notebook/prompts/en/analysis_agent.yaml](../../deeptutor/agents/notebook/prompts/en/analysis_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/notebook/prompts/en/summarize_agent.yaml](../../deeptutor/agents/notebook/prompts/en/summarize_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/notebook/prompts/zh/analysis_agent.yaml](../../deeptutor/agents/notebook/prompts/zh/analysis_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/notebook/prompts/zh/summarize_agent.yaml](../../deeptutor/agents/notebook/prompts/zh/summarize_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/notebook/summarize_agent.py](../../deeptutor/agents/notebook/summarize_agent.py) | Notebook summarization agent. |

## Interface

- `clip_text(value: str, limit: int) -> str` [deeptutor/agents/notebook/_text.py:clip_text] — Trim prose to *limit* characters, saying so when anything was cut.
- `class NotebookAnalysisAgent()` [deeptutor/agents/notebook/analysis_agent.py:NotebookAnalysisAgent] — Analyze selected notebook records before the main capability runs.
- `class NotebookSummarizeAgent()` [deeptutor/agents/notebook/summarize_agent.py:NotebookSummarizeAgent] — Generate concise summaries for notebook records.

### Supporting local interfaces

- Additional local boundary: [deeptutor/agents/notebook/analysis_agent.py:NotebookAnalysisAgent.__init__] — `__init__(self, language: str='en') -> None`.
- Additional local boundary: [deeptutor/agents/notebook/analysis_agent.py:NotebookAnalysisAgent.analyze] — `async analyze(self, *, user_question: str, records: list[dict[str, Any]], emit: EventSink | None=None) -> str`.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.stream`: `deeptutor.core.stream`. Import evidence: [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`. Import evidence: [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.manager`. Import evidence: [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/book/inputs.py](../../deeptutor/book/inputs.py).

## Invariants

- Agent instances receive the turn language/context; prompt files are explicit package assets and are resolved by the prompt service or package resource loader.

## Side Effects

- Reads localized prompt packs, calls configured LLM services and optionally emits analysis trace events through the supplied callback. These classes return analysis/summary text; notebook persistence belongs to the notebook service.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/notebook`. These commands are documented, not executed here.
