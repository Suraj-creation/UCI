# Question extraction and exam mimic

## Overview

Function-based extraction and mimic wrappers provide document question extraction and exam-style generation used by higher-level question workflows. They are distinct from the saved question_bank tool’s store operations.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/tools/question/__init__.py](../../deeptutor/tools/question/__init__.py) | Question Tools - Question generation system toolset |
| [deeptutor/tools/question/exam_mimic.py](../../deeptutor/tools/question/exam_mimic.py) | Thin mimic entrypoint. |
| [deeptutor/tools/question/question_extractor.py](../../deeptutor/tools/question/question_extractor.py) | Extract question information from MinerU-parsed exam papers |

## Interface

- `async mimic_exam_questions(*args, **kwargs)` [deeptutor/tools/question/__init__.py:mimic_exam_questions] — Lazy wrapper to avoid circular imports with question coordinator.
- `async mimic_exam_questions(pdf_path: str | None=None, paper_dir: str | None=None, kb_name: str | None=None, output_dir: str | None=None, max_questions: int | None=None, ws_callback: WsCallback | None=None) -> dict[str, Any]` [deeptutor/tools/question/exam_mimic.py:mimic_exam_questions] — Backward utility wrapper that delegates to the new coordinator pipeline.
- `load_parsed_paper(paper_dir: Path) -> tuple[str | None, list[dict] | None, Path]` [deeptutor/tools/question/question_extractor.py:load_parsed_paper] — Load MinerU-parsed exam paper files Args: paper_dir: MinerU output directory (e.g., reference_papers/paper_name_20241129/) Returns: (markdown_content, content_list, images_dir)
- `extract_questions_with_llm(markdown_content: str, content_list: list[dict] | None, images_dir: Path, api_key: str, base_url: str, model: str, api_version: str | None=None, binding: str | None=None) -> list[dict[str, Any]]` [deeptutor/tools/question/question_extractor.py:extract_questions_with_llm] — Use LLM to analyze markdown content and extract questions Args: markdown_content: Document content in Markdown format content_list: MinerU-generated content_list (optional) images_dir: Image directory path api_key: OpenAI API key base_url: API endpoint URL model: Model name api_version: API versi...
- `save_questions_json(questions: list[dict[str, Any]], output_dir: Path, paper_name: str) -> Path` [deeptutor/tools/question/question_extractor.py:save_questions_json] — Save question information as JSON file Args: questions: Question list output_dir: Output directory paper_name: Paper name Returns: Saved file path
- `extract_questions_from_paper(paper_dir: str, output_dir: str | None=None) -> bool` [deeptutor/tools/question/question_extractor.py:extract_questions_from_paper] — Extract questions from parsed exam paper Args: paper_dir: MinerU-parsed directory path output_dir: Output directory (default: paper_dir) Returns: Whether extraction was successful
- `main()` [deeptutor/tools/question/question_extractor.py:main] — Main function

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.question`: `deeptutor.agents.question`. Import evidence: [deeptutor/tools/question/exam_mimic.py](../../deeptutor/tools/question/exam_mimic.py).
- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/tools/question/question_extractor.py](../../deeptutor/tools/question/question_extractor.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.config`, `deeptutor.services.llm`, `deeptutor.services.llm.capabilities`. Import evidence: [deeptutor/tools/question/exam_mimic.py](../../deeptutor/tools/question/exam_mimic.py).
- `deeptutor.services.parsing`: `deeptutor.services.parsing.engines.mineru.backend`, `deeptutor.services.parsing.engines.mineru.config`, `deeptutor.services.parsing.engines.mineru.local`. Import evidence: [deeptutor/tools/question/__init__.py](../../deeptutor/tools/question/__init__.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/tools/question/question_extractor.py](../../deeptutor/tools/question/question_extractor.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/question/mimic_source.py](../../deeptutor/agents/question/mimic_source.py).

## Invariants

- mimic_exam_questions requires exactly one of pdf_path or paper_dir and returns success=False with an error otherwise. It delegates to AgentCoordinator.generate_from_exam and projects summary/results into generated_questions and failed_questions. load_parsed_paper reads MinerU Markdown/content_list artifacts before model extraction. [deeptutor/tools/question/exam_mimic.py:mimic_exam_questions] [deeptutor/tools/question/question_extractor.py:load_parsed_paper]

## Side Effects

- Reads source documents, uses parsing/model services and writes requested intermediate/output files through the concrete extraction/mimic operations.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/tools/question`. These commands are documented, not executed here.
