"""Job worker with context restoration on the migrated schema (G §5.5, CUJ 8).

Runs a real Procrastinate worker as ``aven_app`` against the 0003 schema.
"""

from __future__ import annotations

import asyncio

import pytest

from deeptutor.institution import jobs
from deeptutor.institution.context import OperatorPrincipal, TenantContext
from deeptutor.institution.db import tables, unit_of_work
from deeptutor.institution.invites import create_invite

pytestmark = pytest.mark.pg_integration


def _run_worker() -> list[dict]:
    app = jobs.get_app()

    async def go():
        async with app.open_async():
            await app.run_worker_async(wait=False, install_signal_handlers=False, listen_notify=False)
            return [
                {"task": j.task_name, "status": j.status, "attempts": j.attempts}
                for j in await app.job_manager.list_jobs_async()
            ]

    return asyncio.run(go())


def test_dispatched_mail_is_sent_by_the_worker(inst_runtime) -> None:
    with unit_of_work(inst_runtime.engine) as conn:
        _, outbound = create_invite(
            conn, TenantContext(inst_runtime.tenant_id, OperatorPrincipal("op", "cli")),
            email="worker@example.org", role_key="learner",
        )
    assert jobs.dispatch_mail([outbound]) == []
    result = _run_worker()
    assert [j["status"] for j in result] == ["succeeded"]
    assert inst_runtime.mailer.sent[-1].to == "worker@example.org"
    with inst_runtime.engine.connect() as conn:
        status = conn.execute(
            tables.outbound_email.select().where(tables.outbound_email.c.id == outbound)
        ).mappings().one()["status"]
    assert status == "sent"


MAILER = {"type": "system", "id": "mailer"}
BAD_PAYLOADS = {
    "nothing": lambda tenant: {},
    "no_tenant": lambda tenant: {"principal": MAILER},
    "foreign_tenant": lambda tenant: {"tenant_id": "01OTHERTENANT0000000000000", "principal": MAILER},
    "no_principal": lambda tenant: {"tenant_id": tenant},
    "person_without_context": lambda tenant: {"tenant_id": tenant, "principal": {"type": "person", "id": "p"}},
    "unknown_system": lambda tenant: {"tenant_id": tenant, "principal": {"type": "system", "id": "root"}},
}


@pytest.mark.parametrize("case", sorted(BAD_PAYLOADS))
def test_job_without_restorable_context_fails_closed(inst_runtime, case) -> None:
    payload = BAD_PAYLOADS[case](inst_runtime.tenant_id)
    jobs.get_app().mail_send.defer(outbound_id="none", **payload)
    (result,) = _run_worker()
    assert result == {"task": "mail.send", "status": "failed", "attempts": 1}
    assert inst_runtime.mailer.sent == []


def test_enqueue_failure_is_reported_not_swallowed(inst_runtime, monkeypatch) -> None:
    def boom(**_):
        raise ConnectionError("queue down")

    monkeypatch.setattr(jobs.get_app().mail_send, "defer", boom)
    assert jobs.dispatch_mail(["row-1", "row-2"]) == ["row-1", "row-2"]
