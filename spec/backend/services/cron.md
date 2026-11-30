# services/cron

## Overview

The scheduler separates shared durable jobs from a leader-owned in-process timer. Jobs carry an at/every/cron schedule, owner and message; execution re-enters the owner's chat or partner conversation. SQLite WAL persistence lets other workers mutate jobs while the leader refreshes its snapshot.


Background-path exception: chat reminders call `get_turn_engine().execute` directly with a manually built `UnifiedContext`, explicitly use the SQLite session store, and append user/assistant rows after a nonempty chat RESULT. They do not enter durable application-service admission/event replay and do not select the configured PocketBase backend. Partner reminders call `PartnerRunner.process_message` and publish an outbound message only when delivery was not already streamed. macOS desktop notification is best effort and limited to local/web delivery [deeptutor/services/cron/executor.py:_execute_chat_job], [deeptutor/services/cron/executor.py:_execute_partner_job], [deeptutor/services/cron/executor.py:_maybe_send_desktop_notification].

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/cron/__init__.py` | Built-in cron — scheduled tasks for chat and partners. |
| `deeptutor/services/cron/executor.py` | Run a due cron job for its owner (chat session or partner conversation). |
| `deeptutor/services/cron/repository.py` | Process-safe SQLite persistence for scheduled jobs. |
| `deeptutor/services/cron/service.py` | Built-in cron service — scheduled tasks for chat and partners. |

## Interface

`CronService` owns scheduler lifecycle, add/cancel/reload and callback dispatch. `CronRepository` is the persistence seam; `execute_job` switches to the recorded owner and returns `(status, error)` with ok/error/skipped.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `async execute_job(job: CronJob) -> tuple[str, str | None]` — [deeptutor/services/cron/executor.py:execute_job]. Returns ``(status, error)`` — status is ok/error/skipped.
- `CronRepository` (Protocol) — [deeptutor/services/cron/repository.py:CronRepository]. Narrow persistence contract used by :class:`CronService`.
- `CronRepository.delete(self, job_id: str, *, owner_key: str | None=None) -> bool` — [deeptutor/services/cron/repository.py:CronRepository.delete].
- `SQLiteCronRepository` — [deeptutor/services/cron/repository.py:SQLiteCronRepository]. WAL-backed cron repository shared by all backend workers.
- `SQLiteCronRepository.__init__(self, path: Path, *, legacy_path: Path | None=None) -> None` — [deeptutor/services/cron/repository.py:SQLiteCronRepository.__init__].
- `SQLiteCronRepository.delete(self, job_id: str, *, owner_key: str | None=None) -> bool` — [deeptutor/services/cron/repository.py:SQLiteCronRepository.delete].
- `CronSchedule` — [deeptutor/services/cron/service.py:CronSchedule]. When a job runs: one-shot, fixed interval, or cron expression.
- `CronOwner` — [deeptutor/services/cron/service.py:CronOwner]. Who scheduled the job and where its output goes.
- `CronRunRecord` — [deeptutor/services/cron/service.py:CronRunRecord].
- `CronJobState` — [deeptutor/services/cron/service.py:CronJobState].
- `CronJob` — [deeptutor/services/cron/service.py:CronJob].
- `compute_next_run(schedule: CronSchedule, now_ms: int) -> int | None` — [deeptutor/services/cron/service.py:compute_next_run]. Next due time in epoch ms, or ``None`` for never/expired.
- `validate_schedule(schedule: CronSchedule) -> None` — [deeptutor/services/cron/service.py:validate_schedule]. Reject schedules that could never run (raises ValueError).
- `CronService` — [deeptutor/services/cron/service.py:CronService]. Shared job store plus the leader-owned in-process scheduler.
- `CronService.__init__(self, store_path: Path | None=None, on_job: Callable[[CronJob], Awaitable[tuple[str, str | None]]] | None=None, *, repository: CronRepository | None=None, legacy_store_path: Path | None=None, change_notifier: Callable[[], None] | None=None) -> None` — [deeptutor/services/cron/service.py:CronService.__init__]. ``on_job`` returns ``(status, error)`` with status ok/error/skipped.
- `async CronService.start(self) -> None` — [deeptutor/services/cron/service.py:CronService.start].
- `async CronService.stop(self) -> None` — [deeptutor/services/cron/service.py:CronService.stop].
- `get_cron_service() -> CronService` — [deeptutor/services/cron/service.py:get_cron_service]. Process-wide cron service, anchored at the admin workspace.


### Data shapes

- [deeptutor/services/cron/service.py:CronSchedule]: `kind: str`; `at_ms: int | None = None`; `every_seconds: int | None = None`; `expr: str | None = None`; `tz: str | None = None`.
- [deeptutor/services/cron/service.py:CronOwner]: `kind: str`; `user_id: str = ''`; `is_admin: bool = True`; `session_id: str = ''`; `language: str = 'en'`; `partner_id: str = ''`; `channel: str = ''`; `chat_id: str = ''`; `session_key: str = ''`; `channel_meta: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/cron/service.py:CronRunRecord]: `run_at_ms: int`; `status: str`; `duration_ms: int = 0`; `error: str | None = None`.
- [deeptutor/services/cron/service.py:CronJobState]: `next_run_at_ms: int | None = None`; `last_run_at_ms: int | None = None`; `last_status: str | None = None`; `last_error: str | None = None`; `run_history: list[CronRunRecord] = field(default_factory=list)`.
- [deeptutor/services/cron/service.py:CronJob]: `id: str`; `name: str`; `message: str`; `schedule: CronSchedule`; `owner: CronOwner`; `enabled: bool = True`; `delete_after_run: bool = False`; `created_at_ms: int = 0`; `state: CronJobState = field(default_factory=CronJobState)`.

### Additional caller-facing methods

- `CronService.reload(self) -> None` — [deeptutor/services/cron/service.py:CronService.reload].
- `CronService.add_job(self, *, name: str, message: str, schedule: CronSchedule, owner: CronOwner, delete_after_run: bool | None=None) -> CronJob` — [deeptutor/services/cron/service.py:CronService.add_job].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.context`, `deeptutor.core.stream`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.partners.bus.events`, `deeptutor.runtime.turn_engine`, `deeptutor.services.partners`, `deeptutor.services.session`.
- Observed consumers (static absolute imports): `deeptutor_cli/chat.py`, `deeptutor/api/main.py`, `deeptutor/tools/cron_tool.py`, `deeptutor/services/partners/manager.py`.

## Invariants

- Validation rejects past one-shot times, unknown kinds and intervals below 30 seconds; expressions require croniter [deeptutor/services/cron/service.py:validate_schedule].
- Cancellation accepts an owner key [deeptutor/services/cron/service.py:CronService.cancel_job].
- The process service is rooted in the admin workspace, but job dispatch restores the recorded owner [deeptutor/services/cron/service.py:get_cron_service], [deeptutor/services/cron/executor.py:execute_job].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(jobs, list)` | `ValueError` — legacy cron jobs must be a list | [deeptutor/services/cron/repository.py:SQLiteCronRepository._prepare_legacy_file] |
| `if not job_id` | `ValueError` — cron job id is required | [deeptutor/services/cron/repository.py:SQLiteCronRepository._upsert_row] |
| `if schedule.kind == 'cron' and schedule.expr; except ImportError` | `ValueError` — cron expressions need the 'croniter' package — use an 'every' or 'at' schedule instead | [deeptutor/services/cron/service.py:compute_next_run] |
| `if schedule.kind == 'cron' and schedule.expr; except Exception` | `ValueError` | [deeptutor/services/cron/service.py:compute_next_run] |

## Side Effects

Creates/updates SQLite jobs, migrates legacy files, starts/cancels scheduler tasks and invokes callbacks. Executed jobs can start LLM/IM turns; durable rows and live timer tasks have separate lifetimes.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/cron`. This command was not run for this documentation task.

## S1 learner-owner skip and cancel race (OD-7, 2026-11-26)

- **Learner jobs are skipped, never run, and their record is kept.** `execute_job` returns `("skipped", "learning_policy")` without any turn-engine call for a chat job whose account is a learner preset or has a learning policy; an account that cannot be verified (a transient identity or grant read failure) is `("skipped", "owner_unverified")` (`deeptutor/services/cron/executor.py:16-44`). Admin and partner jobs have no account policy and run as before; the cron-run chat turn records `learning_policy: False` (`:197`). `CronService._run_job` keeps the row under both skip reasons (`_KEPT_SKIPS`, `deeptutor/services/cron/service.py:35`, `:396-411`): a recurring job is re-armed and skipped again each period (run history stays bounded), a one-shot with `learning_policy` keeps its row with `next_run_at_ms = None` (so the start-up drop of expired one-shots keeps it), and a one-shot with `owner_unverified` is re-armed 60 s later. `_tick` skips a job that was removed from memory by an earlier job of the same tick.
- **`update_if_present(payload) -> bool`** (`deeptutor/services/cron/repository.py:24`, `:214`) is an `UPDATE ... WHERE id = ?` that bumps the revision only when it changed a row. `_run_job` re-arms through it and drops the in-memory job when it returns `False`, so a job cancelled while it ran stays gone and never runs again (`service.py:409`, `:419`). A cancellation by another worker mid-tick is still seen at the next reload.
- The `cron` tool itself is unmounted for Coworker sends and learning-policy accounts ([shared agent policies](agents-_shared.md)).
