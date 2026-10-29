# services/notebook

## Overview

The notebook manager is shared by CLI, API and turn runtime. It persists notebooks/typed records and resolves selected references before context analysis.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/notebook/__init__.py` | Shared notebook service used by CLI, Web, and runtime. |
| `deeptutor/services/notebook/service.py` | Shared notebook manager. |

## Interface

`NotebookManager` manages `Notebook`/`NotebookRecord`; `RecordType` identifies output kinds. `get_notebook_manager` selects the service and `NotebookCorruptedError` distinguishes broken persistence from an empty notebook.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `RecordType` (str, Enum) — [deeptutor/services/notebook/service.py:RecordType]. Notebook record type.
- `NotebookRecord` (BaseModel) — [deeptutor/services/notebook/service.py:NotebookRecord]. Single record stored in a notebook.
- `Notebook` (BaseModel) — [deeptutor/services/notebook/service.py:Notebook]. Notebook model.
- `NotebookCorruptedError` (RuntimeError) — [deeptutor/services/notebook/service.py:NotebookCorruptedError]. A notebook file exists on disk but its JSON could not be parsed.
- `NotebookCorruptedError.__init__(self, notebook_id: str, path: Path, cause: Exception) -> None` — [deeptutor/services/notebook/service.py:NotebookCorruptedError.__init__].
- `NotebookManager` — [deeptutor/services/notebook/service.py:NotebookManager]. Manage notebook files stored under ``data/user/workspace/notebook``.
- `NotebookManager.__init__(self, base_dir: str | None=None)` — [deeptutor/services/notebook/service.py:NotebookManager.__init__].
- `get_notebook_manager() -> NotebookManager` — [deeptutor/services/notebook/service.py:get_notebook_manager].

### Additional caller-facing methods

- `NotebookManager.get_record(self, notebook_id: str, record_id: str) -> dict | None` — [deeptutor/services/notebook/service.py:NotebookManager.get_record].
- `NotebookManager.get_records_by_references(self, notebook_references: list[dict]) -> list[dict]` — [deeptutor/services/notebook/service.py:NotebookManager.get_records_by_references].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.file_io`, `deeptutor.services.llm`, `deeptutor.services.path_service`.
- Observed consumers (static absolute imports): `deeptutor_cli/notebook.py`, `deeptutor/app/facade.py`, `deeptutor/book/inputs.py`, `deeptutor/learning/topic_materials.py`, `deeptutor/reading/knowledge_capture.py`, `deeptutor/services/courses_state.py`, `deeptutor/tools/list_notebook.py`, `deeptutor/tools/write_note.py`, `deeptutor/video_learning/notes.py`, `deeptutor/video_learning/reading_migration.py`, `deeptutor/agents/_shared/tool_composition.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/api/routers/dashboard.py`, `deeptutor/api/routers/notebook.py`, `deeptutor/api/routers/video_learning.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/capabilities/course_study/tools.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/session/turns/executor.py`.

## Invariants

- Malformed persistence has an explicit corruption error [deeptutor/services/notebook/service.py:NotebookCorruptedError].
- Notebook ids and record ids remain distinct reference components [deeptutor/services/notebook/service.py:NotebookManager].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not target.is_relative_to(base)` | `ValueError` | [deeptutor/services/notebook/service.py:NotebookManager._get_notebook_file] |
| `except Exception` | `NotebookCorruptedError` | [deeptutor/services/notebook/service.py:NotebookManager._load_notebook] |

## Side Effects

Reads/writes notebook indexes and record files, creates directories and mutates/deletes records. LLM analysis of resolved records belongs to the notebook agent, downstream of storage.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/notebook`; use the repository test index to select integration coverage. No application tests were run.
