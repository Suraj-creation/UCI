"""Departure processing (CUJ 9). D6 records the trigger durably; the export
itself is sub-draft E §E14 (slice S7). Until S7 the job marks the row
``failed`` with ``export_unavailable`` and it stays retryable."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from .audit import AuditRepository
from .context import SystemPrincipal, TenantContext
from .db import tables as T
from .db import unit_of_work
from .identity.security import now

EXPORTERS: list = []  # S7 registers the exporter here


def run_departure(engine: Engine, tenant_id: str, departure_id: str) -> str:
    ctx = TenantContext(tenant_id, SystemPrincipal("departure"))
    d = T.departure
    with unit_of_work(engine) as conn:
        row = conn.execute(d.select().where(d.c.tenant_id == tenant_id, d.c.id == departure_id)
                           .with_for_update()).mappings().first()
        if row is None or row["status"] == "exported":
            return row["status"] if row else "missing"
        membership = conn.execute(T.membership.select().where(
            T.membership.c.tenant_id == tenant_id, T.membership.c.id == row["membership_id"])).mappings().first()
        if membership is None or membership["status"] != "ended":
            conn.execute(d.update().where(d.c.id == departure_id).values(
                status="failed", last_error="membership_not_ended", attempts=d.c.attempts + 1, updated_at=now()))
            return "failed"
        if not EXPORTERS:
            conn.execute(d.update().where(d.c.id == departure_id).values(
                status="failed", last_error="export_unavailable", attempts=d.c.attempts + 1, updated_at=now()))
            return "failed"
        try:
            with conn.begin_nested():
                result = EXPORTERS[0](conn, ctx, dict(row), dict(membership))
        except Exception as exc:  # retryable: the row stays visible to `inst departures resend`
            conn.execute(d.update().where(d.c.id == departure_id).values(
                status="failed", last_error=f"export_failed:{type(exc).__name__}"[:100],
                attempts=d.c.attempts + 1, updated_at=now()))
            return "failed"
        conn.execute(d.update().where(d.c.id == departure_id).values(
            status="exported", sha256=result["sha256"], key_id=result["key_id"], exported_at=now(),
            attempts=d.c.attempts + 1, last_error=None, updated_at=now()))
        return "exported"


def pending_departures(engine: Engine, tenant_id: str) -> list[str]:
    d = T.departure
    with engine.connect() as conn:
        return list(conn.execute(sa.select(d.c.id).where(
            d.c.tenant_id == tenant_id, d.c.status.in_(("pending", "failed")))).scalars())


# ------------------------------------------------------------- S7 exporter (E14)

def _signing_key():
    """The deployment's Ed25519 export key (Secrets Manager reference, G §7.2)."""
    import base64

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from . import get_runtime
    from .settings import resolve_ref

    ref = get_runtime().settings.export_signing_key_ref
    if not ref:
        raise RuntimeError("export_signing_key_ref is not configured")
    raw = base64.b64decode(str(resolve_ref(ref, field="export_signing_key_ref")).strip())
    return Ed25519PrivateKey.from_private_bytes(raw)


def public_key() -> dict[str, str]:
    import base64
    import hashlib

    from cryptography.hazmat.primitives import serialization

    pub = _signing_key().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return {"key_id": hashlib.sha256(pub).hexdigest()[:16], "algorithm": "Ed25519",
            "public_key": base64.b64encode(pub).decode()}


def _rows(conn, table, *where):
    return [dict(r) for r in conn.execute(table.select().where(*where)).mappings()]


def export_departure(conn, ctx: TenantContext, departure: dict, membership: dict) -> dict[str, str]:
    """Freeze the learner's institutional records into a signed bundle in their
    personal store (CUJ 9). The one sanctioned institutional-to-personal flow:
    the learner's own, labelled copy (IP-D11, E14)."""
    import base64
    from datetime import date
    import hashlib
    import json

    from .db import tables as TT
    from .org import OrganizationRepository

    tid, person_id = ctx.tenant_id, membership["person_id"]
    sessions = _rows(conn, TT.inst_session, TT.inst_session.c.tenant_id == tid,
                     TT.inst_session.c.person_id == person_id)
    session_ids = [s["id"] for s in sessions]
    messages = _rows(conn, TT.inst_message, TT.inst_message.c.tenant_id == tid,
                     TT.inst_message.c.session_id.in_(session_ids or [""]))
    org = OrganizationRepository(conn).get(ctx)
    body = {
        "schema": "aven.institution-export/v1",
        "source": {"organization": org["display_name"], "tenant_key": org["key"]},
        "exported_at": now().isoformat(),
        "evidence": _rows(conn, TT.evidence, TT.evidence.c.tenant_id == tid, TT.evidence.c.person_id == person_id),
        "submissions": _rows(conn, TT.work_submission, TT.work_submission.c.tenant_id == tid,
                             TT.work_submission.c.person_id == person_id),
        "feedback": _rows(conn, TT.submission_feedback, TT.submission_feedback.c.tenant_id == tid,
                          TT.submission_feedback.c.submission_id.in_(
                              sa.select(TT.work_submission.c.id).where(TT.work_submission.c.person_id == person_id))),
        "conversations": [
            {"title": s["title"], "created_at": s["created_at"],
             "messages": [{"role": m["role"], "content": m["content"], "created_at": m["created_at"]}
                          for m in messages if m["session_id"] == s["id"] and m["superseded_at"] is None]}
            for s in sessions],
    }
    payload = json.dumps(body, sort_keys=True, default=str).encode()
    key = _signing_key()
    meta = public_key()
    bundle = {"payload": json.loads(payload), "signature": {
        "algorithm": "Ed25519", "key_id": meta["key_id"],
        "value": base64.b64encode(key.sign(payload)).decode()}}
    data = json.dumps(bundle, sort_keys=True, default=str, indent=2).encode()
    from deeptutor.multi_user.paths import get_path_service_for_scope, scope_for_user

    root = get_path_service_for_scope(scope_for_user(person_id, is_admin=False)).get_user_root()
    target = root / "imports" / "institution" / f"{org['key']}-{date.today().isoformat()}-{departure['id']}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        tmp = target.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(target)
    AuditRepository(conn).record(ctx, "departure.export", target_type="membership", target_id=membership["id"])
    return {"sha256": hashlib.sha256(data).hexdigest(), "key_id": meta["key_id"]}


def install_exporter() -> None:
    if export_departure not in EXPORTERS:
        EXPORTERS.append(export_departure)
