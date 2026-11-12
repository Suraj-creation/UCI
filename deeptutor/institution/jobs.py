"""Background jobs on Procrastinate (IP-D22; SP-1 GO) with context restoration.

Every job payload carries ``tenant_id`` and ``principal``; the worker restores
them before the body runs and refuses the job otherwise (I2, G §5.5). A
refused job fails once and is never retried blindly.

Person-principal jobs (which also need a ``context_ref_id`` and a fresh
membership check) are refused until S3 provides ContextRef validation.
"""

from __future__ import annotations

from collections.abc import Callable
import functools
import logging
from typing import Any

import procrastinate
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from .context import SystemPrincipal, deployment_tenant_id, institution_context
from .mail import TransientMailError

logger = logging.getLogger(__name__)

SYSTEM_JOB_PRINCIPALS = frozenset({"mailer", "provisioner", "departure", "roster"})


class MissingJobContext(Exception):
    """Payload lacks a restorable context: fail closed, no retry."""


def conninfo_from_url(url: str) -> str:
    """SQLAlchemy URL -> libpq conninfo for Procrastinate's psycopg connector."""
    parsed = make_url(url)
    return parsed.set(drivername="postgresql").render_as_string(hide_password=False)


def _restore(payload: dict[str, Any]):
    tenant_id = payload.pop("tenant_id", None)
    principal = payload.pop("principal", None) or {}
    context_ref_id = payload.pop("context_ref_id", None)
    if not tenant_id or tenant_id != deployment_tenant_id():
        raise MissingJobContext("job tenant missing or not this deployment's tenant")
    if principal.get("type") == "system" and principal.get("id") in SYSTEM_JOB_PRINCIPALS:
        return institution_context(SystemPrincipal(principal["id"]))
    if principal.get("type") == "person" and principal.get("id") and context_ref_id:
        # Restore the original immutable session context and re-validate it:
        # an ended membership refuses the job (C6 item 4, CUJ 8).
        from .context import PersonPrincipal, TenantContext
        from .contexts import resolve_context
        from .db import get_engine
        from .errors import InstitutionError

        person = PersonPrincipal(principal["id"], "job")
        try:
            with get_engine().connect() as conn:
                ref = resolve_context(
                    conn, TenantContext(tenant_id, person),
                    person_id=principal["id"], context_ref_id=context_ref_id,
                )
        except InstitutionError as exc:
            raise MissingJobContext(f"job context no longer valid: {exc.code}") from exc
        return institution_context(person, ref)
    raise MissingJobContext("job principal is missing or not restorable")


def person_payload(person_id: str, context_ref_id: str, **payload: Any) -> dict[str, Any]:
    return {
        "tenant_id": deployment_tenant_id(),
        "principal": {"type": "person", "id": person_id},
        "context_ref_id": context_ref_id,
        **payload,
    }


def system_payload(principal_id: str, **payload: Any) -> dict[str, Any]:
    return {"tenant_id": deployment_tenant_id(), "principal": {"type": "system", "id": principal_id}, **payload}


RETRY = procrastinate.RetryStrategy(
    max_attempts=5, wait=30, retry_exceptions={TransientMailError, OperationalError}
)

_app: procrastinate.App | None = None
_mail_runtime: dict[str, Any] = {}


def build_app(conninfo: str) -> procrastinate.App:
    app = procrastinate.App(connector=procrastinate.PsycopgConnector(conninfo=conninfo))

    def context_task(name: str):
        def decorate(fn: Callable[..., Any]):
            @app.task(name=name, retry=RETRY)
            @functools.wraps(fn)
            def wrapper(**payload: Any) -> Any:
                with _restore(payload):
                    return fn(**payload)

            return wrapper

        return decorate

    @context_task("mail.send")
    def mail_send(outbound_id: str) -> str:
        from .db import get_engine
        from .mail.service import send_outbound

        return send_outbound(
            get_engine(), deployment_tenant_id(), outbound_id,
            mailer=_mail_runtime["mailer"], public_base_url=_mail_runtime["public_base_url"],
        )

    @context_task("person.departure")
    def person_departure(departure_id: str) -> str:
        from .db import get_engine
        from .departure import run_departure

        return run_departure(get_engine(), deployment_tenant_id(), departure_id)

    @context_task("submission.evaluate")
    def submission_evaluate(submission_id: str) -> str:
        from .context import TenantContext, current_principal
        from .db import get_engine
        from .evidence import evaluate_submission

        return evaluate_submission(get_engine(), TenantContext(deployment_tenant_id(), current_principal.get()),
                                   submission_id)

    @context_task("roster.purge")
    def roster_purge() -> int:
        from .context import TenantContext
        from .db import get_engine
        from .people.service import purge_roster_pii

        return purge_roster_pii(get_engine(), TenantContext(deployment_tenant_id(), SystemPrincipal("roster")))

    app.mail_send = mail_send  # type: ignore[attr-defined]
    app.person_departure = person_departure  # type: ignore[attr-defined]
    app.roster_purge = roster_purge  # type: ignore[attr-defined]
    app.submission_evaluate = submission_evaluate  # type: ignore[attr-defined]
    app.context_task = context_task  # type: ignore[attr-defined]  # for slices that add tasks
    return app


def configure(app: procrastinate.App | None, *, mailer=None, public_base_url: str = "") -> None:
    global _app
    _app = app
    _mail_runtime.update(mailer=mailer, public_base_url=public_base_url)


def get_app() -> procrastinate.App:
    if _app is None:
        raise RuntimeError("job queue is not configured")
    return _app


def dispatch_mail(outbound_ids: list[str]) -> list[str]:
    """Defer ``mail.send`` for rows committed as ``queued``. Returns ids that failed
    to enqueue; those rows stay ``queued`` and are re-dispatched by
    ``deeptutor inst mail resend-queued`` (observable, never silently lost)."""
    failed: list[str] = []
    for outbound_id in outbound_ids:
        try:
            get_app().mail_send.defer(**system_payload("mailer", outbound_id=outbound_id))
        except Exception as exc:  # enqueue failure must not undo the committed business action
            logger.error("could not enqueue mail %s: %s", outbound_id, type(exc).__name__)
            failed.append(outbound_id)
    return failed


def dispatch_departures(departure_ids: list[str]) -> list[str]:
    """Defer ``person.departure`` for committed ``departure`` rows (D6). Rows whose
    enqueue fails stay ``pending``; ``deeptutor inst departures resend`` retries."""
    failed: list[str] = []
    for departure_id in departure_ids:
        try:
            get_app().person_departure.defer(**system_payload("departure", departure_id=departure_id))
        except Exception as exc:
            logger.error("could not enqueue departure %s: %s", departure_id, type(exc).__name__)
            failed.append(departure_id)
    return failed


def dispatch_evaluations(person_id: str, context_ref_id: str, submission_ids: list[str]) -> list[str]:
    """Defer ``submission.evaluate`` as the learner, in the submission's context.
    A failed enqueue leaves the submission ``pending`` (E7: never claimed done)."""
    failed: list[str] = []
    for submission_id in submission_ids:
        try:
            get_app().submission_evaluate.defer(**person_payload(person_id, context_ref_id,
                                                                 submission_id=submission_id))
        except Exception as exc:
            logger.error("could not enqueue evaluation %s: %s", submission_id, type(exc).__name__)
            failed.append(submission_id)
    return failed
