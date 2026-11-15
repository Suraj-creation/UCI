"""Owner launch controls; only safe metadata reaches the browser."""
from fastapi import APIRouter, Depends
from pydantic import Field

from deeptutor.api.institution_deps import current_person
from deeptutor.institution import get_runtime, tutor_readiness
from deeptutor.institution.context import TenantContext
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.studio_models import StudioModel

router = APIRouter()


class QuotasBody(StudioModel):
    learner_daily_tokens: int = Field(ge=1, le=1_000_000, strict=True)
    org_monthly_cost: float = Field(ge=0.01, le=1000, allow_inf_nan=False)
    concurrent_turns: int = Field(ge=1, le=10, strict=True)


class ApprovalBody(StudioModel):
    confirmed: bool = Field(strict=True)
    quotas: QuotasBody


def _ctx(person):
    return TenantContext(get_runtime().tenant_id, person.principal)


@router.get("/studio/tutor")
def status(person: AuthenticatedPerson = Depends(current_person)):
    rt = get_runtime()
    return tutor_readiness.status(rt.engine, _ctx(person), rt.settings)


@router.post("/studio/tutor/approve-demo")
def approve_demo(body: ApprovalBody, person: AuthenticatedPerson = Depends(current_person)):
    rt = get_runtime()
    return tutor_readiness.approve(rt.engine, _ctx(person), rt.settings, confirmed=body.confirmed,
                                  quotas=body.quotas.model_dump(), demo=True)


@router.post("/studio/tutor/approve")
def approve(body: ApprovalBody, person: AuthenticatedPerson = Depends(current_person)):
    rt = get_runtime()
    return tutor_readiness.approve(rt.engine, _ctx(person), rt.settings, confirmed=body.confirmed,
                                  quotas=body.quotas.model_dump(), demo=False)


@router.get("/runs/{run_key}/readiness")
def readiness(run_key: str, person: AuthenticatedPerson = Depends(current_person)):
    rt = get_runtime()
    return tutor_readiness.readiness(rt.engine, _ctx(person), rt.settings, run_key)


@router.post("/runs/{run_key}/activate")
def activate(run_key: str, person: AuthenticatedPerson = Depends(current_person)):
    rt = get_runtime()
    return tutor_readiness.activate(rt.engine, _ctx(person), rt.settings, run_key)
