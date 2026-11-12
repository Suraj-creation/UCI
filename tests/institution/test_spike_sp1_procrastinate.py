"""SP-1 spike: Procrastinate with one worker, a migration-applied schema,
retries, and context restoration (G §4.3).

Kept as a regression test: it pins the Procrastinate behaviours the
institutional job wrapper (``deeptutor.institution.jobs``) relies on.
"""

from __future__ import annotations

import asyncio
from contextvars import ContextVar

import psycopg
import pytest

procrastinate = pytest.importorskip("procrastinate")

pytestmark = pytest.mark.pg_integration

_current: ContextVar[str | None] = ContextVar("sp1_context", default=None)


class Transient(Exception):
    pass


class MissingContext(Exception):
    pass


def _build_app(conninfo: str, seen: list, calls: dict):
    app = procrastinate.App(connector=procrastinate.PsycopgConnector(conninfo=conninfo))

    def context_task(**task_kwargs):
        def decorate(fn):
            @app.task(**task_kwargs)
            async def wrapper(*, context_ref_id: str | None = None, **payload):
                if not context_ref_id:
                    raise MissingContext("job enqueued without context_ref_id")
                token = _current.set(context_ref_id)
                try:
                    return await fn(**payload)
                finally:
                    _current.reset(token)

            return wrapper

        return decorate

    retry = procrastinate.RetryStrategy(max_attempts=3, wait=0, retry_exceptions={Transient})

    @context_task(name="sp1.flaky", retry=retry)
    async def flaky(n: int) -> None:
        calls["flaky"] = calls.get("flaky", 0) + 1
        seen.append(_current.get())
        if calls["flaky"] < 2:
            raise Transient("first attempt fails")

    @context_task(name="sp1.no_ctx", retry=retry)
    async def no_ctx() -> None:  # pragma: no cover - must never run
        calls["no_ctx"] = calls.get("no_ctx", 0) + 1

    return app, flaky, no_ctx


def test_sp1_procrastinate_retry_schema_and_context(scratch_database) -> None:
    seen: list = []
    calls: dict = {}
    app, flaky, no_ctx = _build_app(scratch_database["admin"], seen, calls)

    async def scenario() -> list[dict]:
        async with app.open_async():
            # Schema is plain SQL, so the Alembic migration can execute it.
            schema_sql = app.schema_manager.get_schema()
            assert "procrastinate_jobs" in schema_sql
            async with await psycopg.AsyncConnection.connect(
                scratch_database["admin"], autocommit=True
            ) as conn:
                await conn.execute(schema_sql)
            await flaky.defer_async(context_ref_id="ctx-123", n=1)
            await no_ctx.defer_async()
            await app.run_worker_async(
                wait=False, install_signal_handlers=False, listen_notify=False
            )
            return [
                {"task": job.task_name, "status": job.status, "attempts": job.attempts}
                for job in await app.job_manager.list_jobs_async()
            ]

    jobs = asyncio.run(scenario())
    by_task = {job["task"]: job for job in jobs}

    # Retry: the transient failure is retried once and then succeeds.
    assert calls["flaky"] == 2
    assert by_task["sp1.flaky"]["status"] == "succeeded"
    # Context restoration: both attempts ran under the enqueued context.
    assert seen == ["ctx-123", "ctx-123"]
    # Fail closed: a job without context fails, is not retried, never runs the body.
    assert "no_ctx" not in calls
    assert by_task["sp1.no_ctx"]["status"] == "failed"
    assert by_task["sp1.no_ctx"]["attempts"] == 1
