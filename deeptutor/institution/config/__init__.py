"""Configuration release flow (B4): plan -> submit -> approve -> apply -> resume.

- ``plan`` runs the executor in a transaction that is rolled back.
- ``submit`` stores the release with its plan and hash (authorized owner/admin or operator).
- ``decide`` approves or rejects (owner/admin Person only; never an operator
  or AI actor — I8).
- ``apply`` re-runs the executor for real; a different change-list hash means
  the database moved since approval, so the release is marked ``stale`` and
  nothing is written. All database work is one transaction with its audit rows
  (I7); asynchronous work becomes ``provisioning_item`` rows.
- ``resume`` retries failed provisioning items; each is idempotent by
  ``(release_id, item_key)``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from pydantic import ValidationError
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import OperatorPrincipal, TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import ConfigInvalid, Conflict, Denied, NotFound
from deeptutor.institution.identity.security import now
from deeptutor.institution.ids import new_id

from .executor import Executor, parse_operations
from .ops import ConfigFile
from .templates import Template, load_template, sync_catalog

logger = logging.getLogger(__name__)

#: kind -> handler(engine, ctx, payload). Registered by slices that add async work (S5).
PROVISIONERS: dict[str, Callable[[Engine, TenantContext, dict[str, Any]], None]] = {}
EXTRA_TEMPLATE_DIRS: list[Path] = []  # tests add fixture templates (e.g. k12-board)


class ReleaseStale(Conflict):
    code = "release.stale"


class ReleaseState(Conflict):
    code = "release.state"


@dataclass
class Plan:
    template: Template
    config: dict[str, Any]
    changes: list[dict[str, Any]]
    impact: dict[str, int]
    items: list[dict[str, Any]] = field(default_factory=list)

    summary: dict[str, Any] = field(default_factory=dict)

    @property
    def plan_hash(self) -> str:
        body = json.dumps({"template": self.template.ref, "content": self.template.content_hash,
                           "changes": self.changes}, sort_keys=True, default=str)
        return hashlib.sha256(body.encode()).hexdigest()

    def as_json(self) -> dict[str, Any]:
        return {"template": self.template.ref, "changes": self.changes, "impact": self.impact,
                "provisioning_items": [i["item_key"] for i in self.items], "plan_hash": self.plan_hash, "summary": self.summary}

    def text(self) -> str:
        symbol = {"create": "+", "update": "~", "publish": "!", "upgrade": "^"}
        lines = [f"Plan for {self.config['tenant']} using {self.template.ref}:"]
        lines += [f"  {symbol.get(c['action'], '*')} {c['action']:<8} {c['kind']:<20} {c['key']}" for c in self.changes]
        if not self.changes:
            lines.append("  (no changes)")
        lines.append("Impact: " + ", ".join(f"{k}={v}" for k, v in self.impact.items()))
        lines.append(f"Plan hash: {self.plan_hash}")
        return "\n".join(lines)


def _require_operator(ctx: TenantContext) -> None:
    if not isinstance(ctx.principal, OperatorPrincipal):
        raise Denied("Only an operator can run this command.", audit_reason="operator command")


def require_executor(engine: Engine, ctx: TenantContext, permission: str) -> None:
    """CLI operators retain access; web authors must have an active owner/admin role."""
    if not isinstance(ctx.principal, OperatorPrincipal):
        authorize(engine, ctx, permission)


def _validate_file(conn, ctx: TenantContext, raw: dict[str, Any]) -> tuple[ConfigFile, Template, list]:
    try:
        config = ConfigFile.model_validate(raw)
    except ValidationError as exc:
        raise ConfigInvalid("The configuration file is invalid.", details=[
            {"code": "file.invalid", "operation_index": None, "key": None,
             "message": f"{'.'.join(map(str, e['loc']))}: {e['msg']}"} for e in exc.errors()]) from exc
    org_key = conn.execute(sa.select(T.organization.c.key).where(T.organization.c.id == ctx.tenant_id)).scalar_one()
    errors: list[dict[str, Any]] = []
    if config.tenant != org_key:
        errors.append({"code": "tenant.mismatch", "operation_index": None, "key": config.tenant,
                       "message": "tenant must equal this deployment's organisation key"})
    template = load_template(config.template, extra_dirs=tuple(EXTRA_TEMPLATE_DIRS))
    operations, op_errors = parse_operations(config.operations)
    errors += op_errors
    # Readiness facts (B5) and policy rules (B3).
    known = {r[0] for r in conn.execute(sa.select(T.readiness_fact.c.fact_key).where(
        T.readiness_fact.c.tenant_id == ctx.tenant_id))}
    for fact in template.facts_for("apply"):
        if fact not in config.facts and fact not in known:
            errors.append({"code": "fact.missing", "operation_index": None, "key": fact,
                           "message": f"readiness fact {fact!r} is required before apply"})
    unknown_facts = set(config.facts) - set(template.facts)
    for fact in sorted(unknown_facts):
        errors.append({"code": "fact.unknown", "operation_index": None, "key": fact,
                       "message": f"{template.ref} declares no fact {fact!r}"})
    if "age_policy" in config.facts and config.facts["age_policy"] != "adult_only":
        errors.append({"code": "policy.minors", "operation_index": None, "key": "age_policy",
                       "message": "only adult_only is allowed until a consent flow exists (IP-D07)"})
    if errors:
        raise ConfigInvalid("The configuration file is invalid.", details=errors)
    return config, template, operations


def _execute(conn, ctx: TenantContext, raw: dict[str, Any], *, release_id: str | None, audit: bool) -> Plan:
    config, template, operations = _validate_file(conn, ctx, raw)
    executor = Executor(conn, ctx, template, release_id=release_id, audit=audit)
    executor.run(operations)
    if executor.errors:
        raise ConfigInvalid("The configuration does not apply cleanly.", details=executor.errors)
    return Plan(template, config.model_dump(by_alias=True, mode="json"), executor.changes,
                executor.impact(), executor.items)


def plan(engine: Engine, ctx: TenantContext, raw: dict[str, Any]) -> Plan:
    """Dry run: same executor, transaction rolled back. Nothing is written."""
    with engine.connect() as conn:
        tx = conn.begin()
        try:
            return _execute(conn, ctx, raw, release_id=None, audit=False)
        finally:
            tx.rollback()


def submit(engine: Engine, ctx: TenantContext, raw: dict[str, Any]) -> tuple[str, Plan]:
    require_executor(engine, ctx, "config.write")
    result = plan(engine, ctx, raw)
    if not result.changes:
        raise Conflict("Nothing to change: the configuration is already applied.", code="release.empty")
    release_id = new_id()
    with unit_of_work(engine) as conn:
        record_submission(conn, ctx, result, release_id)
    return release_id, result


def record_submission(conn, ctx: TenantContext, result: Plan, release_id: str) -> None:
    """Persist an already authorized plan in the caller's transaction."""
    sync_catalog(conn, result.template)
    conn.execute(T.release.insert().values(
        id=release_id, tenant_id=ctx.tenant_id, config_payload=result.config,
        template_id=result.template.template_id, template_version=result.template.version,
        plan=result.as_json(), plan_hash=result.plan_hash, status="pending_approval",
        submitted_by=f"{ctx.actor_type}:{ctx.actor_id}",
    ))
    AuditRepository(conn).record(ctx, "release.submit", target_type="release", target_id=release_id,
                                 detail={"changes": len(result.changes)})


def get_release(conn, ctx: TenantContext, release_id: str) -> dict[str, Any]:
    r = T.release
    row = conn.execute(r.select().where(r.c.tenant_id == ctx.tenant_id, r.c.id == release_id)).mappings().first()
    if row is None:
        raise NotFound()
    return dict(row)


def list_releases(conn, ctx: TenantContext, status: str | None = None) -> list[dict[str, Any]]:
    r = T.release
    stmt = r.select().where(r.c.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(r.c.status == status)
    return [dict(x) for x in conn.execute(stmt.order_by(r.c.created_at.desc()).limit(100)).mappings()]


def decide(engine: Engine, ctx: TenantContext, release_id: str, *, approve: bool, comment: str = "") -> str:
    """Human approval in the Institution UI: owner/admin Persons only (B4, I8)."""
    authorize(engine, ctx, "config.approve", Resource("release", release_id, tenant_id=ctx.tenant_id))
    status = "approved" if approve else "rejected"
    with unit_of_work(engine) as conn:
        r = T.release
        row = conn.execute(r.select().where(r.c.tenant_id == ctx.tenant_id, r.c.id == release_id)
                           .with_for_update()).mappings().first()
        if row is None:
            raise NotFound()
        if row["status"] != "pending_approval":
            raise ReleaseState(f"Release is {row['status']}, not awaiting approval.")
        conn.execute(r.update().where(r.c.tenant_id == ctx.tenant_id, r.c.id == release_id).values(
            status=status, approved_by=f"{ctx.actor_type}:{ctx.actor_id}", approved_at=now(),
            approval_comment=(comment or "")[:2000]))
        AuditRepository(conn).record(ctx, f"release.{status}", target_type="release", target_id=release_id)
    return status


def _set_status(engine: Engine, ctx: TenantContext, release_id: str, **values: Any) -> None:
    with unit_of_work(engine) as conn:
        r = T.release
        conn.execute(r.update().where(r.c.tenant_id == ctx.tenant_id, r.c.id == release_id).values(**values))
        AuditRepository(conn).record(ctx, f"release.{values.get('status', 'update')}", target_type="release",
                                     target_id=release_id, reason=values.get("last_error"))


def apply(engine: Engine, ctx: TenantContext, release_id: str) -> str:
    """Authorized human/operator application of an explicitly approved release."""
    require_executor(engine, ctx, "config.apply")
    with engine.connect() as conn:
        release = get_release(conn, ctx, release_id)
    if release["status"] in {"applied", "complete", "degraded"}:
        return release["status"]  # idempotent: applying twice is a no-op
    if release["status"] != "approved":
        raise ReleaseState(f"Release is {release['status']}; only an approved release can be applied.")
    stale = False
    try:
        with unit_of_work(engine) as conn:
            locked = conn.execute(T.release.select().where(
                T.release.c.tenant_id == ctx.tenant_id, T.release.c.id == release_id).with_for_update()
            ).mappings().one()
            if locked["status"] != "approved":
                raise ReleaseState(f"Release is {locked['status']}.")
            result = _execute(conn, ctx, release["config_payload"], release_id=release_id, audit=True)
            if result.plan_hash != release["plan_hash"]:
                stale = True
                raise ReleaseStale("The database changed since this plan was approved; re-plan and resubmit.")
            submitted_by = release["submitted_by"]
            for fact, value in result.config.get("facts", {}).items():
                conn.execute(pg_insert(T.readiness_fact).values(
                    id=new_id(), tenant_id=ctx.tenant_id, fact_key=fact, value=value,
                    stated_by=submitted_by, stated_at=now(),
                ).on_conflict_do_update(index_elements=["tenant_id", "fact_key"],
                                        set_={"value": value, "stated_by": submitted_by, "stated_at": now()}))
            for item in result.items:
                conn.execute(T.provisioning_item.insert().values(
                    id=new_id(), tenant_id=ctx.tenant_id, release_id=release_id, item_key=item["item_key"],
                    kind=item["kind"], payload=item["payload"], status="pending", updated_at=now()))
            conn.execute(T.release.update().where(
                T.release.c.tenant_id == ctx.tenant_id, T.release.c.id == release_id).values(
                status="applied", applied_by=f"{ctx.actor_type}:{ctx.actor_id}", applied_at=now()))
            AuditRepository(conn).record(ctx, "release.apply", target_type="release", target_id=release_id,
                                         detail={"changes": len(result.changes), "items": len(result.items)})
    except ReleaseStale:
        _set_status(engine, ctx, release_id, status="stale", last_error="plan hash mismatch")
        raise
    except ConfigInvalid as exc:
        if not stale:
            _set_status(engine, ctx, release_id, status="failed", last_error=exc.message[:500])
        raise
    return run_provisioning(engine, ctx, release_id)


def run_provisioning(engine: Engine, ctx: TenantContext, release_id: str) -> str:
    """Run pending/failed items once each; release becomes complete or degraded."""
    p = T.provisioning_item
    with engine.connect() as conn:
        items = [dict(x) for x in conn.execute(p.select().where(
            p.c.tenant_id == ctx.tenant_id, p.c.release_id == release_id, p.c.status != "done")
            .order_by(p.c.item_key)).mappings()]
    for item in items:
        handler = PROVISIONERS.get(item["kind"])
        try:
            if handler is None:
                raise RuntimeError(f"no provisioner for {item['kind']!r}")
            handler(engine, ctx, item["payload"])
            values = {"status": "done", "last_error": None}
        except Exception as exc:  # recorded per item, never swallowed: the release becomes degraded
            logger.warning("provisioning item %s failed: %s", item["item_key"], type(exc).__name__)
            values = {"status": "failed", "last_error": f"{type(exc).__name__}: {exc}"[:500]}
        with unit_of_work(engine) as conn:
            conn.execute(p.update().where(p.c.tenant_id == ctx.tenant_id, p.c.id == item["id"]).values(
                attempts=p.c.attempts + 1, updated_at=now(), **values))
    with engine.connect() as conn:
        failed = conn.execute(sa.select(sa.func.count()).select_from(p).where(
            p.c.tenant_id == ctx.tenant_id, p.c.release_id == release_id, p.c.status != "done")).scalar_one()
    status = "degraded" if failed else "complete"
    _set_status(engine, ctx, release_id, status=status)
    return status


def resume(engine: Engine, ctx: TenantContext, release_id: str) -> str:
    require_executor(engine, ctx, "config.apply")
    with engine.connect() as conn:
        release = get_release(conn, ctx, release_id)
    if release["status"] == "complete":
        return "complete"  # nothing left to provision
    if release["status"] not in {"applied", "degraded"}:
        raise ReleaseState(f"Release is {release['status']}; only applied or degraded releases resume.")
    return run_provisioning(engine, ctx, release_id)


def go_live_missing(conn, ctx: TenantContext, template: Template) -> list[str]:
    """Facts that must be stated before the first Run opens (B5)."""
    known = {r[0] for r in conn.execute(sa.select(T.readiness_fact.c.fact_key).where(
        T.readiness_fact.c.tenant_id == ctx.tenant_id))}
    return [fact for fact in template.facts_for("go_live") if fact not in known]
