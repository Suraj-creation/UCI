# services/practice

## Overview

Practice layers durable imports, optimistic reviews and spaced repetition over the existing question notebook DB. Bounded CSV/XLSX/JSON imports are parsed without execution; analytics count durable records by calendar day.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/practice/__init__.py` | Practice imports and spaced review over the existing question notebook. |
| `deeptutor/services/practice/analytics.py` | Calendar-day practice metrics, counted from durable source and review records. |
| `deeptutor/services/practice/answers.py` | Conservative objective grading; prose and qualitative work uses self-assessment. |
| `deeptutor/services/practice/importing.py` | Bounded, non-executing parsers for the learner's CSV, XLSX and JSON files. |
| `deeptutor/services/practice/scheduler.py` | Deterministic, daily spaced repetition with adaptive recall intervals. |
| `deeptutor/services/practice/storage.py` | Transactional review history and import staging in the user's notebook DB. |

## Interface

`PracticeStore` stages/commits imports and records reviews. `ReviewConflict` distinguishes changed questions and incompatible submission reuse. The deterministic scheduler is SM-2-style cold start, not a fitted FSRS model. Objective grading and self-assessment are separate paths.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `analytics(conn: sqlite3.Connection, timezone: str, days: int, now: float, scope: str, params: list) -> dict` — [deeptutor/services/practice/analytics.py:analytics].
- `check_answer(entry: dict, answer: str) -> bool | None` — [deeptutor/services/practice/answers.py:check_answer].
- `parse_rows(data: bytes, filename: str) -> list[tuple[int, dict]]` — [deeptutor/services/practice/importing.py:parse_rows].
- `normalize_question(raw: dict) -> dict` — [deeptutor/services/practice/importing.py:normalize_question].
- `preview(data: bytes, filename: str) -> dict` — [deeptutor/services/practice/importing.py:preview].
- `day_bounds(timezone: str, now: float) -> tuple[float, float]` — [deeptutor/services/practice/scheduler.py:day_bounds].
- `schedule(state: dict, rating: Rating, now: float) -> dict` — [deeptutor/services/practice/scheduler.py:schedule].
- `ReviewConflict` (ValueError) — [deeptutor/services/practice/storage.py:ReviewConflict]. A different tab or source changed this question since it was opened.
- `initialize_practice(conn: sqlite3.Connection) -> None` — [deeptutor/services/practice/storage.py:initialize_practice].
- `PracticeStore` — [deeptutor/services/practice/storage.py:PracticeStore].
- `PracticeStore.__init__(self, db_path: Path)` — [deeptutor/services/practice/storage.py:PracticeStore.__init__].

## Depends on / used by

- Direct internal import boundaries: None.
- Observed consumers (static absolute imports): `deeptutor/api/routers/practice.py`, `deeptutor/services/session/sqlite_store.py`.

## Invariants

`PracticeStore.read_due_mistakes` opens the existing workspace notebook database in SQLite read-only mode. It selects current unresolved mistake rows using the same effective due expression as the practice queue. A linked Mastery objective requires an assessment receipt matching the notebook entry, path, and objective. The projection carries labels, identity, dates, and version so the offer reader can recheck an exact question independently of the current queue order.

`PracticeStore.read_study_review_question` reads the current prompt, options, reference answer, and explanation for one pinned notebook entry independently of its due state. An optional linked Mastery pin uses the exact native assessment receipt and verifies the current notebook origin in the same SQLite snapshot. The source resolver compares normalized reference passages and withholds a voided entry, an unavailable origin, or a changed linked reference.

- Imports allow nonempty files up to 5 MB, at most 500 questions and unique column names [deeptutor/services/practice/importing.py:parse_rows].
- Questions/answers and bounded options/tags are validated [deeptutor/services/practice/importing.py:normalize_question].
- Stale review/submission state fails instead of overwriting another tab [deeptutor/services/practice/storage.py:PracticeStore.review].
- Timezones/ratings are validated; analytics permits 7/30/90-day windows [deeptutor/services/practice/scheduler.py:day_bounds], [deeptutor/services/practice/analytics.py:analytics].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if days not in {7, 30, 90}` | `ValueError` — Choose 7, 30 or 90 days | [deeptutor/services/practice/analytics.py:analytics] |
| `if len(text) > MAX_CELL` | `ValueError` — A cell exceeds 20,000 characters | [deeptutor/services/practice/importing.py:_cell] |
| `if not data or len(data) > MAX_BYTES` | `ValueError` — Choose a non-empty file up to 5 MB | [deeptutor/services/practice/importing.py:parse_rows] |
| `except (ZoneInfoNotFoundError, ValueError)` | `ValueError` — Unknown timezone | [deeptutor/services/practice/scheduler.py:day_bounds] |
| `else of rating == 'again'; else of rating == 'hard'; else of rating in {'good', 'easy'}` | `ValueError` — Unknown review rating | [deeptutor/services/practice/scheduler.py:schedule] |
| `if previous; if previous['entry_id'] != entry_id or previous['rating'] != rating or previous['answer'] != answer or (bool(json.loads(previous['outcome_json']).get('self_report')) != self_report)` | `ReviewConflict` — This submission ID was already used for a different answer | [deeptutor/services/practice/storage.py:PracticeStore.review] |
| `if not entry` | `LookupError` — Question not found | [deeptutor/services/practice/storage.py:PracticeStore.review] |

## Side Effects

Reads uploads and writes import staging, question rows and transactional review history to scoped SQLite. No imported question code is executed.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/practice`; use the repository test index to select integration coverage. No application tests were run.
