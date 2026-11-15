"""Studio adapter: authenticated tenant context, bounded forms and existing engine."""
from fastapi import APIRouter, Depends
from pydantic import Field

from deeptutor.api.institution_deps import current_person
from deeptutor.institution import config, get_runtime, studio
from deeptutor.institution.context import TenantContext
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.studio_models import StudioBody, StudioModel

router = APIRouter()


class SaveBody(StudioModel):
    body: StudioBody


class UpdateBody(SaveBody):
    revision: int = Field(ge=1)


class SubmitBody(StudioModel):
    revision: int = Field(ge=1)
    plan_hash: str = Field(max_length=128)


def _ctx(person):
    return TenantContext(get_runtime().tenant_id, person.principal)


@router.get("/studio")
def overview(person: AuthenticatedPerson = Depends(current_person)):
    return studio.overview(get_runtime().engine, _ctx(person))


@router.post("/studio/drafts", status_code=201)
def create(body: SaveBody, person: AuthenticatedPerson = Depends(current_person)):
    return studio.save(get_runtime().engine, _ctx(person), body.body)


@router.get("/studio/drafts/{draft_id}")
def read(draft_id: str, person: AuthenticatedPerson = Depends(current_person)):
    return studio.read(get_runtime().engine, _ctx(person), draft_id)


@router.put("/studio/drafts/{draft_id}")
def update(draft_id: str, body: UpdateBody, person: AuthenticatedPerson = Depends(current_person)):
    return studio.save(get_runtime().engine, _ctx(person), body.body, draft_id=draft_id, revision=body.revision)


@router.post("/studio/drafts/{draft_id}/preview")
def preview(draft_id: str, person: AuthenticatedPerson = Depends(current_person)):
    return studio.preview(get_runtime().engine, _ctx(person), draft_id)


@router.post("/studio/drafts/{draft_id}/submit")
def submit(draft_id: str, body: SubmitBody, person: AuthenticatedPerson = Depends(current_person)):
    return studio.submit(get_runtime().engine, _ctx(person), draft_id, body.revision, body.plan_hash)


@router.post("/releases/{release_id}/apply")
def apply(release_id: str, person: AuthenticatedPerson = Depends(current_person)):
    return {"status": config.apply(get_runtime().engine, _ctx(person), release_id)}


@router.post("/releases/{release_id}/resume")
def resume(release_id: str, person: AuthenticatedPerson = Depends(current_person)):
    return {"status": config.resume(get_runtime().engine, _ctx(person), release_id)}
