"""Institutional conversations, sharing, break-glass, submissions, evidence,
usage and export keys (sub-draft E §E5, §E7, §E8, §E10, §E12, §E14).

Thin: authorize (in the services), call, map. Conversation routes require the
``X-AVEN-Context`` header, and a session's ContextRef must equal it (I3).
"""

from __future__ import annotations

import asyncio
import csv
import io
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from deeptutor.api.institution_deps import current_person, person_and_context
from deeptutor.institution import departure, evidence, get_runtime, usage
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import TenantContext
from deeptutor.institution.conversations import service as conv
from deeptutor.institution.conversations.store import store_for
from deeptutor.institution.errors import Denied, InstitutionError, NotFound
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.people.service import run_by_key

router = APIRouter()


def _ctx(person: AuthenticatedPerson) -> TenantContext:
    return TenantContext(get_runtime().tenant_id, person.principal)


async def _cohort(request: Request):
    """Person plus a validated institutional Run context (from the header)."""
    auth, ref = await person_and_context(request)
    if ref.zone != "institutional" or not ref.run_id:
        raise Denied("Open a cohort first.", code="context.invalid")
    return auth, ref


def _audited_get(x_aven_request: str | None) -> None:
    """Audited reads need a custom header, so a cross-site navigation cannot cause one (F15)."""
    if x_aven_request != "1":
        raise InstitutionError("This request needs the X-AVEN-Request header.", code="csrf.header_required", status=403)


# --------------------------------------------------------------- conversations


@router.get("/conversations")
async def conversations(cohort=Depends(_cohort)) -> list[dict]:
    _, ref = cohort
    return await store_for(get_runtime().engine, ref).list_sessions(limit=100)


@router.get("/conversations/{session_id}")
async def conversation(session_id: str, cohort=Depends(_cohort)) -> dict:
    _, ref = cohort
    found = await store_for(get_runtime().engine, ref).get_session_with_messages(session_id)
    if found is None or found["deleted_at"] is not None:
        raise NotFound()
    return found


class RenameBody(BaseModel):
    title: str = Field(min_length=1, max_length=100)


@router.patch("/conversations/{session_id}", status_code=204)
async def rename(session_id: str, body: RenameBody, cohort=Depends(_cohort)) -> Response:
    _, ref = cohort
    if not await store_for(get_runtime().engine, ref).update_session_title(session_id, body.title):
        raise NotFound()
    return Response(status_code=204)


@router.delete("/conversations/{session_id}", status_code=204)
async def soft_delete(session_id: str, cohort=Depends(_cohort)) -> Response:
    _, ref = cohort
    if not await store_for(get_runtime().engine, ref).soft_delete_session(session_id):
        raise NotFound()
    return Response(status_code=204)


@router.post("/conversations/{session_id}/share", status_code=201)
async def share(session_id: str, cohort=Depends(_cohort)) -> dict:
    auth, ref = cohort
    return await asyncio.to_thread(conv.share, get_runtime().engine, _ctx(auth), session_id, context_ref_id=ref.id)


@router.delete("/conversations/{session_id}/share", status_code=204)
async def unshare(session_id: str, cohort=Depends(_cohort)) -> Response:
    auth, ref = cohort
    await asyncio.to_thread(conv.unshare, get_runtime().engine, _ctx(auth), session_id, context_ref_id=ref.id)
    return Response(status_code=204)


@router.get("/runs/{run_key}/shared-conversations")
def shared_conversations(run_key: str, person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    return conv.shared_list(runtime.engine, ctx, run["id"])


@router.get("/shared-conversations/{share_id}")
def shared_conversation(share_id: str, person: AuthenticatedPerson = Depends(current_person),
                        x_aven_request: str | None = Header(default=None)) -> dict:
    _audited_get(x_aven_request)
    return conv.read_shared(get_runtime().engine, _ctx(person), share_id)


# ----------------------------------------------------------------- break-glass


class BreakGlassBody(BaseModel):
    learner_membership_id: str = Field(max_length=26)
    run: str = Field(max_length=63)
    reason_code: str = Field(max_length=40)
    reason: str = Field(min_length=20, max_length=1000)
    hours: int = Field(ge=1, le=168)


@router.post("/break-glass", status_code=201)
def break_glass_request(body: BreakGlassBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    request_id = conv.request_break_glass(
        get_runtime().engine, _ctx(person), learner_membership_id=body.learner_membership_id, run_key=body.run,
        reason_code=body.reason_code, reason=body.reason, hours=body.hours)
    return {"break_glass_id": request_id}


@router.get("/break-glass")
def break_glass_list(status: str | None = Query(default=None, max_length=20),
                     person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    return conv.list_break_glass(get_runtime().engine, _ctx(person), status)


@router.post("/break-glass/{request_id}/{decision}")
def break_glass_decide(request_id: str, decision: Literal["approve", "deny", "revoke"],
                       person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    if decision == "revoke":
        conv.revoke_break_glass(runtime.engine, ctx, request_id)
        return {"status": "revoked"}
    return {"status": conv.decide_break_glass(runtime.engine, ctx, request_id, approve=decision == "approve")}


@router.get("/break-glass/{request_id}/conversations")
def break_glass_sessions(request_id: str, person: AuthenticatedPerson = Depends(current_person),
                         x_aven_request: str | None = Header(default=None)) -> list[dict]:
    _audited_get(x_aven_request)
    return conv.break_glass_sessions(get_runtime().engine, _ctx(person), request_id)


@router.get("/break-glass/{request_id}/conversations/{session_id}")
def break_glass_read(request_id: str, session_id: str, person: AuthenticatedPerson = Depends(current_person),
                     x_aven_request: str | None = Header(default=None)) -> dict:
    _audited_get(x_aven_request)
    return conv.break_glass_read(get_runtime().engine, _ctx(person), request_id, session_id)


@router.get("/me/break-glass")
def my_break_glass(person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime = get_runtime()
    with runtime.engine.connect() as conn:
        return conv.my_break_glass(conn, _ctx(person))


# --------------------------------------------------------- visibility, memory


class MemoryBody(BaseModel):
    enabled: bool


@router.put("/memberships/{membership_id}/personal-memory", status_code=204)
def personal_memory(membership_id: str, body: MemoryBody, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    conv.set_personal_memory(get_runtime().engine, _ctx(person), membership_id, body.enabled)
    return Response(status_code=204)


@router.get("/visibility")
def visibility(membership: str = Query(max_length=26), person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime = get_runtime()
    with runtime.engine.connect() as conn:
        return conv.visibility_for(conn, _ctx(person), membership)


# --------------------------------------------------------- submissions, evidence


class SubmissionBody(BaseModel):
    text: str | None = Field(default=None, max_length=evidence.MAX_TEXT)
    link: str | None = Field(default=None, max_length=500)


@router.post("/runs/{run_key}/nodes/{node_key}/slots/{slot_key}/submissions", status_code=201)
async def submit(run_key: str, node_key: str, slot_key: str, body: SubmissionBody, cohort=Depends(_cohort)) -> dict:
    auth, ref = cohort
    runtime = get_runtime()
    result = await asyncio.to_thread(evidence.submit, runtime.engine, _ctx(auth), ref, run_key=run_key,
                                     node_key=node_key, slot_key=slot_key, text=body.text, link=body.link)
    from deeptutor.institution.jobs import dispatch_evaluations

    dispatch_evaluations(auth.principal.person_id, ref.id, [result["submission_id"]])
    return result


def _my_run(person: AuthenticatedPerson, run_key: str):
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    authorize(runtime.engine, ctx, "programme.read", Resource("run", run["id"], run_id=run["id"]))
    return runtime, ctx, run


@router.get("/me/evidence")
def my_evidence(run: str = Query(max_length=63), person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx, run_row = _my_run(person, run)
    with runtime.engine.connect() as conn:
        return evidence.records(conn, ctx, run_id=run_row["id"], person_id=person.principal.person_id)


@router.get("/me/submissions")
def my_submissions(run: str = Query(max_length=63), person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx, run_row = _my_run(person, run)
    with runtime.engine.connect() as conn:
        return evidence.submissions_for(conn, ctx, run_id=run_row["id"], person_id=person.principal.person_id)


def _learner_level(runtime, ctx, run, granted) -> bool:
    role = granted.membership["role_key"]
    if role == "instructor":
        return True
    with runtime.engine.connect() as conn:
        return role in conv.visibility(conn, ctx)["evidence_learner_level"]


@router.get("/runs/{run_key}/evidence")
def run_evidence(run_key: str, view: Literal["session", "outcome", "learner"] = "session",
                 learner: str | None = Query(default=None, max_length=26),
                 person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    granted = authorize(runtime.engine, ctx, "evidence.read.run", Resource("run", run["id"], run_id=run["id"]))
    with runtime.engine.connect() as conn:
        if not _learner_level(runtime, ctx, run, granted):
            return {"level": "aggregate", "aggregates": evidence.aggregates(conn, ctx, run["id"])}
        return {"level": "learner", "view": view,
                "records": evidence.records(conn, ctx, run_id=run["id"], person_id=learner)}


@router.get("/runs/{run_key}/submissions/{submission_id}")
def run_submission(run_key: str, submission_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    authorize(runtime.engine, ctx, "submission.read.run", Resource("run", run["id"], run_id=run["id"]))
    with runtime.engine.connect() as conn:
        found = [s for s in evidence.submissions_for(conn, ctx, run_id=run["id"]) if s["submission_id"] == submission_id]
    if not found:
        raise NotFound()
    return found[0]


class JudgementBody(BaseModel):
    band: str = Field(max_length=20)
    confirms: bool
    comment: str | None = Field(default=None, max_length=1000)


@router.post("/evidence/{evidence_id}/judgements", status_code=201)
def judge(evidence_id: str, body: JudgementBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    return {"evidence_id": evidence.judge(get_runtime().engine, _ctx(person), evidence_id, band=body.band,
                                          confirms=body.confirms, comment=body.comment)}


def _csv_cell(value) -> str:
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in {"=", "+", "-", "@", "\t", "\r"} else text  # formula guard (D7)


@router.get("/runs/{run_key}/evidence.csv")
def evidence_csv(run_key: str, person: AuthenticatedPerson = Depends(current_person),
                 x_aven_request: str | None = Header(default=None)) -> StreamingResponse:
    _audited_get(x_aven_request)
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    granted = authorize(runtime.engine, ctx, "evidence.read.run", Resource("run", run["id"], run_id=run["id"]))
    with runtime.engine.connect() as conn:
        allowed = conv.visibility(conn, ctx)["evidence_export"]
        if granted.membership["role_key"] not in allowed:
            raise Denied("Your institution does not allow evidence export for your role.")
        rows = evidence.records(conn, ctx, run_id=run["id"])
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["evidence_id", "person_id", "session", "activity", "kind", "advisory", "band", "created_at"])
    for r in rows:
        writer.writerow([_csv_cell(v) for v in (r["evidence_id"], r["person_id"], r["node_key"], r["slot_key"],
                                                r["kind"], r["advisory"], (r["result"] or {}).get("band"),
                                                r["created_at"])])
    return StreamingResponse(iter([buffer.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{run_key}-evidence.csv"'})


# ---------------------------------------------------------------- usage, keys


@router.get("/usage")
def usage_report(month: str = Query(pattern=r"^\d{4}-\d{2}$"), person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "usage.read")
    with runtime.engine.connect() as conn:
        policy = conv.policy(conn, ctx)
    return usage.month_report(runtime.engine, runtime.tenant_id, month, policy)


@router.get("/export-keys")
def export_keys() -> dict:
    """Public: lets a learner verify a departure export's signature (E14)."""
    try:
        return departure.public_key()
    except RuntimeError as exc:
        raise NotFound("No export key is configured.") from exc


# ---------------------------------------------------------------- cohort tutor


class TutorTurnBody(BaseModel):
    content: str = Field(min_length=1, max_length=8000)
    session_id: str | None = Field(default=None, max_length=26)
    node_key: str | None = Field(default=None, max_length=63)


@router.post("/tutor/turns")
async def tutor_turn(body: TutorTurnBody, cohort=Depends(_cohort)) -> StreamingResponse:
    """One cohort-tutor turn, streamed as server-sent events (E3, E4, E11).

    Every refusal (gate, quota, release, context) is an HTTP error before the
    stream starts; only the model's answer is streamed.
    """
    from deeptutor.institution import tutor
    from deeptutor.institution.org import OrganizationRepository

    auth, ref = cohort
    runtime = get_runtime()
    ctx = _ctx(auth)

    def _prepare():
        with runtime.engine.connect() as conn:
            org_name = OrganizationRepository(conn).get(ctx)["display_name"]
        return tutor.prepare(runtime.engine, runtime.settings, ctx, ref, content=body.content,
                             session_id=body.session_id, node_key=body.node_key, org_name=org_name,
                             email=auth.person["primary_email"])

    prepared = await asyncio.to_thread(_prepare)
    from deeptutor.api.institution_streaming import InstitutionStreamingResponse

    def _cancel_unfinished():
        tutor._finish_turn(store_for(runtime.engine, ref), prepared.turn_id, "cancelled", "client_disconnected")

    return InstitutionStreamingResponse(tutor.stream(runtime.engine, prepared), on_closed=_cancel_unfinished,
                                        media_type="text/event-stream",
                                        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"})
