# services/learning_journal

## Overview

The learning journal stores soft teaching continuity: a mission, latest session handoff and durable learning records. It complements memory preferences and mastery gates; a rendered slice enters ordinary turn context.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/learning_journal/__init__.py` | Stateful learning journal — soft multi-session teaching state (#740). |
| `deeptutor/services/learning_journal/models.py` | Dataclasses for the learning journal aggregate. |
| `deeptutor/services/learning_journal/store.py` | File-backed learning journal store (atomic JSON under workspace). |

## Interface

`LearningJournalStore` resolves its path through the active PathService. Models separate mission/session note/learning record/aggregate. `overview` exposes the injected slice; `injection_markdown` renders resumable prompt context.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `LearningMission` — [deeptutor/services/learning_journal/models.py:LearningMission]. Why the learner is studying — grounds subsequent sessions.
- `LearningSessionNote` — [deeptutor/services/learning_journal/models.py:LearningSessionNote]. Handoff between sessions: what happened and what to do next.
- `LearningRecord` — [deeptutor/services/learning_journal/models.py:LearningRecord]. One durable insight (ADR-style) that shapes the next lesson.
- `LearningJournal` — [deeptutor/services/learning_journal/models.py:LearningJournal]. Per-user soft learning state (mission + session + records).
- `JournalWriteResult` — [deeptutor/services/learning_journal/store.py:JournalWriteResult].
- `LearningJournalStore` — [deeptutor/services/learning_journal/store.py:LearningJournalStore]. Stateless facade; path resolves via the active PathService. Cross-process writes take a `.lock` file lock: `fcntl.flock` on POSIX, and on Windows an `msvcrt` byte-range lock at offset 2^30 (past EOF, so readers of the file are never blocked), polled every 10 ms for at most 60 s (`_WIN_LOCK_TIMEOUT_S`), after which it raises `TimeoutError`.
- `LearningJournalStore.__init__(self) -> None` — [deeptutor/services/learning_journal/store.py:LearningJournalStore.__init__].
- `LearningJournalStore.load(self) -> LearningJournal` — [deeptutor/services/learning_journal/store.py:LearningJournalStore.load].
- `get_learning_journal_store() -> LearningJournalStore` — [deeptutor/services/learning_journal/store.py:get_learning_journal_store].


### Data shapes

- [deeptutor/services/learning_journal/models.py:LearningMission]: `topic: str = ''`; `why: str = ''`; `level: str = ''`; `updated_at: str = ''`.
- [deeptutor/services/learning_journal/models.py:LearningSessionNote]: `summary: str = ''`; `next_focus: str = ''`; `updated_at: str = ''`.
- [deeptutor/services/learning_journal/models.py:LearningRecord]: `id: str`; `title: str`; `insight: str`; `created_at: str = ''`.
- [deeptutor/services/learning_journal/models.py:LearningJournal]: `version: int = 1`; `updated_at: str = ''`; `mission: LearningMission = field(default_factory=LearningMission)`; `last_session: LearningSessionNote = field(default_factory=LearningSessionNote)`; `records: list[LearningRecord] = field(default_factory=list)`.
- [deeptutor/services/learning_journal/store.py:JournalWriteResult]: `accepted: bool`; `message: str`; `journal: LearningJournal`; `record_id: str | None = None`; `deduplicated: bool = False`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.file_io`, `deeptutor.services.path_service`.
- Observed consumers (static absolute imports): `deeptutor/tools/learning_journal_tools.py`, `deeptutor/api/routers/learning_journal.py`, `deeptutor/services/session/turns/executor.py`.

## Invariants

- Unsupported/malformed journal structures raise while preserving the original file [deeptutor/services/learning_journal/store.py:LearningJournalStore.load].
- Paths resolve at use time through the active scope [deeptutor/services/learning_journal/store.py:LearningJournalStore].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(raw, dict) or raw.get('version', 1) != JOURNAL_VERSION` | `ValueError` — Invalid or unsupported learning journal; original file preserved | [deeptutor/services/learning_journal/store.py:LearningJournalStore.load] |
| `if not isinstance(raw.get('records', []), list)` | `ValueError` — Invalid learning journal records; original file preserved | [deeptutor/services/learning_journal/store.py:LearningJournalStore.load] |

## Side Effects

Reads/atomically writes journal JSON in the active workspace. Rendering is local. Session execution reads once per turn and catches OSError/ValueError so an invalid journal does not erase the file or abort all chat.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/learning_journal`. This command was not run for this documentation task.
