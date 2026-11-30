"""Native learner and guardian controls for private Practice suggestions."""

from contextlib import contextmanager
import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from deeptutor.api.routers.auth import require_auth
from deeptutor.api.routers.responsibilities import _capture, _container
from deeptutor.app.learning_offer_signals import OfferSourceUnavailable
from deeptutor.app.learning_offers import LearningOffersUnavailable
from deeptutor.multi_user import identity
from deeptutor.multi_user.entitlements import EntitlementError
from deeptutor.multi_user.grants import GrantStorageError
from deeptutor.services.learning_offer_store import LearningOfferConflict
from deeptutor.services.responsibility.access import AccessError

router = APIRouter(prefix="/api/study-permissions", tags=["study-permissions"])
_PRIVATE = {"Cache-Control": "private, no-store"}


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    expires_at: float
    previous_id: str | None = Field(default=None, max_length=64)
    previous_version: int | None = Field(default=None, ge=1)


class PermissionRevision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    permission_id: Annotated[str, Field(pattern=r"^ent_[0-9a-f]{32}$")]
    version: int = Field(ge=1)


class LearnerChoice(PermissionRevision):
    action: Literal["accept", "decline", "pause", "resume", "stop"]


class Limit(PermissionRevision):
    expires_at: float = Field(allow_inf_nan=False)


class PracticeCheck(PermissionRevision):
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{16,64}$")]


@contextmanager
def _session(request, response, payload):
    response.headers.update(_PRIVATE)
    try:
        proof = _capture(request, payload)
        app = _container(request)
        current = app.responsibility_access.verified_native_account(proof)
        if current["role"] != "user":
            raise AccessError("access_denied")
        # The first guardian permission covers the learner's General workspace.
        if proof.workspace_id:
            raise EntitlementError("general_workspace_required")
        yield app, proof, current["preset"]
    except (AccessError, LearningOffersUnavailable) as exc:
        raise HTTPException(403, "permission_unavailable", headers=_PRIVATE) from exc
    except EntitlementError as exc:
        raise HTTPException(409, exc.code, headers=_PRIVATE) from exc
    except (
        GrantStorageError,
        identity.NativeIdentityStorageError,
        sqlite3.Error,
        OSError,
        OfferSourceUnavailable,
        LearningOfferConflict,
    ) as exc:
        raise HTTPException(503, "permission_check_unavailable", headers=_PRIVATE) from exc


def _learner(preset):
    if preset != "learner":
        raise AccessError("access_denied")


@router.get("/me")
def own_permission(request: Request, response: Response, payload=Depends(require_auth)):
    with _session(request, response, payload) as (app, proof, preset):
        _learner(preset)
        return app.study_permissions.report(proof.principal_id, "", proof.principal_id)


@router.post("/me/choice")
def learner_choice(
    body: LearnerChoice, request: Request, response: Response, payload=Depends(require_auth)
):
    with _session(request, response, payload) as (app, proof, preset):
        _learner(preset)
        app.study_permissions.decide(
            proof.principal_id,
            "",
            proof.principal_id,
            body.permission_id,
            body.version,
            body.action,
        )
        return app.study_permissions.report(proof.principal_id, "", proof.principal_id)


@router.get("/me/result")
def learner_result(
    permission_id: str,
    version: int,
    request_id: str,
    request: Request,
    response: Response,
    payload=Depends(require_auth),
):
    with _session(request, response, payload) as (app, proof, preset):
        _learner(preset)
        return app.learning_offers.learner_practice(
            proof, app.study_permissions, permission_id, version, request_id, prepare=False
        )


@router.post("/me/check")
def learner_check(
    body: PracticeCheck, request: Request, response: Response, payload=Depends(require_auth)
):
    with _session(request, response, payload) as (app, proof, preset):
        _learner(preset)
        return app.learning_offers.learner_practice(
            proof,
            app.study_permissions,
            body.permission_id,
            body.version,
            body.request_id,
            prepare=True,
        )


@router.get("/learners/{learner}")
def guardian_permission(
    learner: str, request: Request, response: Response, payload=Depends(require_auth)
):
    with _session(request, response, payload) as (app, proof, _):
        if learner == proof.principal_id:
            raise AccessError("access_denied")
        return app.study_permissions.report(learner, "", proof.principal_id)


@router.post("/learners/{learner}")
def propose(
    learner: str,
    body: Proposal,
    request: Request,
    response: Response,
    payload=Depends(require_auth),
):
    with _session(request, response, payload) as (app, proof, _):
        app.study_permissions.propose(
            learner,
            "",
            proof.principal_id,
            body.expires_at,
            body.previous_id,
            body.previous_version,
        )
        return app.study_permissions.report(learner, "", proof.principal_id)


@router.post("/learners/{learner}/revoke")
def revoke(
    learner: str,
    body: PermissionRevision,
    request: Request,
    response: Response,
    payload=Depends(require_auth),
):
    with _session(request, response, payload) as (app, proof, _):
        app.study_permissions.decide(
            learner, "", proof.principal_id, body.permission_id, body.version, "revoke"
        )
        return app.study_permissions.report(learner, "", proof.principal_id)


@router.post("/learners/{learner}/limit")
def limit(
    learner: str, body: Limit, request: Request, response: Response, payload=Depends(require_auth)
):
    with _session(request, response, payload) as (app, proof, _):
        app.study_permissions.decide(
            learner,
            "",
            proof.principal_id,
            body.permission_id,
            body.version,
            "limit",
            expires_at=body.expires_at,
        )
        return app.study_permissions.report(learner, "", proof.principal_id)
