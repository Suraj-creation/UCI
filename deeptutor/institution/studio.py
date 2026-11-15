"""Owner-authored setup, compiled through the same reviewed configuration engine."""
from datetime import date
import hashlib
import json

from . import config, education
from .audit import AuditRepository
from .authz import authorize
from .context import TenantContext
from .db import tables as T
from .db import unit_of_work
from .errors import ConfigInvalid, Conflict, NotFound
from .identity.security import now
from .ids import new_id
from .org import OrganizationRepository
from .studio_models import StudioBody

TEMPLATE = "professional-programme@1.1.0"


def _view(row) -> dict:
    return {k: (str(row[k]) if k == "updated_at" else row[k])
            for k in ("id", "revision", "status", "release_id", "updated_at", "body")}


def _owned(conn, ctx, draft_id, *, lock=False):
    table = T.studio_draft
    statement = table.select().where(table.c.tenant_id == ctx.tenant_id,
                                   table.c.author_id == ctx.principal.person_id,
                                   table.c.id == draft_id)
    if lock:
        statement = statement.with_for_update()
    row = conn.execute(statement).mappings().first()
    if row is None:
        raise NotFound()
    return row


def overview(engine, ctx: TenantContext) -> dict:
    authorize(engine, ctx, "config.write")
    with engine.connect() as conn:
        org = OrganizationRepository(conn).get(ctx)
        policy = (org.get("settings") or {}).get("policy") or {}
        columns = (policy.get("roster") or {}).get("columns") or {}
        drafts = conn.execute(T.studio_draft.select().where(
            T.studio_draft.c.tenant_id == ctx.tenant_id,
            T.studio_draft.c.author_id == ctx.principal.person_id,
        ).order_by(T.studio_draft.c.updated_at.desc()).limit(50)).mappings()
        return {"organization": {k: org[k] for k in ("key", "display_name", "category")},
                "programmes": education.list_programmes(conn, ctx), "roster_columns": columns,
                "drafts": [_view(row) for row in drafts]}


def save(engine, ctx: TenantContext, body: StudioBody, *, draft_id=None, revision=None) -> dict:
    authorize(engine, ctx, "config.write")
    draft_id = draft_id or new_id()
    payload = body.model_dump()
    payload["programme"]["key"] = payload["programme"]["key"] or f"programme-{draft_id.lower()}"
    payload["cohort"]["key"] = payload["cohort"]["key"] or f"cohort-{draft_id.lower()}"
    used = {session["key"] for session in payload["programme"]["sessions"] if session["key"]}
    next_number = 1
    for session in payload["programme"]["sessions"]:
        if not session["key"]:
            while f"session-{next_number}" in used:
                next_number += 1
            session["key"] = f"session-{next_number}"
            used.add(session["key"])
    table = T.studio_draft
    with unit_of_work(engine) as conn:
        if revision is None:
            conn.execute(table.insert().values(id=draft_id, tenant_id=ctx.tenant_id,
                                              author_id=ctx.principal.person_id, body=payload))
        else:
            row = _owned(conn, ctx, draft_id, lock=True)
            if row["revision"] != revision or row["status"] != "draft":
                raise Conflict("This draft changed or has already been submitted. Reload it before editing.", code="studio.stale")
            conn.execute(table.update().where(table.c.tenant_id == ctx.tenant_id, table.c.id == draft_id)
                         .values(body=payload, revision=revision + 1, updated_at=now()))
        AuditRepository(conn).record(ctx, "studio.draft.save", target_type="studio_draft", target_id=draft_id)
        result = _view(_owned(conn, ctx, draft_id))
    return result


def read(engine, ctx: TenantContext, draft_id: str) -> dict:
    authorize(engine, ctx, "config.write")
    with engine.connect() as conn:
        return _view(_owned(conn, ctx, draft_id))


def _compile(conn, ctx, body: StudioBody) -> tuple[dict, dict]:
    """Create only supported operations. Student PII never enters a configuration."""
    errors = []
    if not body.organization.display_name.strip():
        errors.append("Enter your institution name.")
    if not body.cohort.label.strip():
        errors.append("Enter the cohort name.")
    try:
        starts, ends = date.fromisoformat(body.cohort.starts_on), date.fromisoformat(body.cohort.ends_on)
        if ends < starts:
            errors.append("The cohort end date must be on or after its start date.")
    except ValueError:
        errors.append("Enter valid cohort start and end dates.")
    if body.facts.age_policy != "adult_only":
        errors.append("Explicitly confirm that this cohort admits adults only.")
    if not body.facts.content_rights_attested_by.strip():
        errors.append("Record who attests the institution's right to use the learning materials.")
    p = body.programme
    if not p.existing_key and (not p.title.strip() or not p.sessions or any(not s.title.strip() for s in p.sessions)):
        errors.append("Enter a programme title and at least one named session.")
    if errors:
        raise ConfigInvalid("Review the highlighted setup requirements.", details=[
            {"code": "studio.invalid", "operation_index": None, "key": None, "message": message} for message in errors])
    org = OrganizationRepository(conn).get(ctx)
    operations = [{"op": "set_org_profile", "display_name": body.organization.display_name.strip(),
                   "category": body.organization.category}]
    if p.existing_key:
        programmes = {row["key"]: row for row in education.list_programmes(conn, ctx)}
        programme = programmes.get(p.existing_key)
        if not programme or not programme["published_version"]:
            raise ConfigInvalid("Choose an existing published programme.")
        definition, version = p.existing_key, programme["published_version"]
        node = T.definition_node
        v = T.definition_version
        d = T.definition
        rows = conn.execute(node.select().join(v, node.c.version_id == v.c.id)
                            .join(d, v.c.definition_id == d.c.id).where(
                                node.c.tenant_id == ctx.tenant_id, d.c.tenant_id == ctx.tenant_id,
                                d.c.key == definition, v.c.version == version)
                            .order_by(node.c.position, node.c.key)).mappings().all()
        session_summary = [{"key": row["key"], "title": row["title"]} for row in rows if row["node_label"] == "session"]
        sessions = [row["key"] for row in session_summary]
        programme_title = programme["title"]
    else:
        definition, version = p.key, 1
        programme_title = p.title.strip()
        session_summary = [{"key": session.key, "title": session.title.strip(), "activity": session.activity} for session in p.sessions]
        operations.append({"op": "create_definition", "key": definition, "title": p.title.strip(), "kind_label": "programme"})
        sessions = []
        for index, session in enumerate(p.sessions):
            sessions.append(session.key)
            operations.extend([
                {"op": "add_node", "definition": definition, "key": session.key,
                 "title": session.title.strip(), "node_label": "session", "position": index},
                {"op": "add_activity_slot", "definition": definition, "node": session.key,
                 "key": f"{session.key[:50]}-activity", "slot_kind": session.activity},
            ])
        operations.append({"op": "publish_definition_version", "definition": definition, "version": 1})
    operations.append({"op": "create_run", "key": body.cohort.key, "definition": definition,
                       "version": version, "display_label": body.cohort.label.strip(),
                       "starts_on": body.cohort.starts_on, "ends_on": body.cohort.ends_on})
    for key in sessions:
        operations.append({"op": "set_run_schedule", "run": body.cohort.key, "node": key,
                           "release_at": body.cohort.starts_on + "T00:00:00Z"})
    operations.append({"op": "set_policy", "age_policy": "adult_only"})
    raw = {"schema": "aven.config/v1", "tenant": org["key"], "template": TEMPLATE,
           "facts": body.facts.model_dump(), "operations": operations}
    summary = {"organization_name": body.organization.display_name.strip(), "programme_title": programme_title,
               "programme_key": definition, "cohort_label": body.cohort.label.strip(),
               "starts_on": body.cohort.starts_on, "ends_on": body.cohort.ends_on, "sessions": session_summary}
    return raw, summary


def _plan(engine, ctx, draft):
    body = StudioBody.model_validate(draft["body"])
    with engine.connect() as conn:
        raw, summary = _compile(conn, ctx, body)
    result = config.plan(engine, ctx, raw)
    result.summary = summary
    # Bind the UI confirmation to all values, not just the operation names.
    digest = hashlib.sha256((result.plan_hash + json.dumps(raw, sort_keys=True)).encode()).hexdigest()
    return result, digest, body


def preview(engine, ctx: TenantContext, draft_id: str) -> dict:
    draft = read(engine, ctx, draft_id)
    if draft["status"] != "draft":
        raise Conflict("This draft has already been submitted.", code="studio.submitted")
    result, digest, body = _plan(engine, ctx, draft)
    return {**result.as_json(), "plan_hash": digest, "draft_id": draft_id, "revision": draft["revision"],
            "cohort_key": body.cohort.key, "programme_key": body.programme.existing_key or body.programme.key,
            "configuration_summary": result.summary}


def submit(engine, ctx: TenantContext, draft_id: str, revision: int, plan_hash: str) -> dict:
    draft = read(engine, ctx, draft_id)
    if draft["revision"] != revision:
        raise Conflict("This draft changed. Preview it again before submitting.", code="studio.stale")
    if draft["status"] == "submitted":
        return {"release_id": draft["release_id"], "status": "pending_approval"}
    result, digest, _ = _plan(engine, ctx, draft)
    if digest != plan_hash:
        raise Conflict("The preview has changed. Review a fresh preview before submitting.", code="studio.stale")
    if not result.changes:
        raise Conflict("There are no changes to submit.", code="release.empty")
    with unit_of_work(engine) as conn:
        locked = _owned(conn, ctx, draft_id, lock=True)
        if locked["revision"] != revision:
            raise Conflict("This draft changed. Preview it again.", code="studio.stale")
        if locked["status"] == "submitted":
            return {"release_id": locked["release_id"], "status": "pending_approval"}
        release_id = new_id()
        config.record_submission(conn, ctx, result, release_id)
        conn.execute(T.studio_draft.update().where(T.studio_draft.c.tenant_id == ctx.tenant_id,
                                                  T.studio_draft.c.id == draft_id)
                     .values(status="submitted", release_id=release_id, updated_at=now()))
        AuditRepository(conn).record(ctx, "studio.draft.submit", target_type="studio_draft", target_id=draft_id)
    return {"release_id": release_id, "status": "pending_approval"}
