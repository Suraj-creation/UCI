"""Private native pilot settings, suggestions and versioned user decisions."""

import asyncio
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import Field, StringConstraints

from deeptutor.api.routers.auth import require_auth
from deeptutor.api.routers.responsibilities import _capture, _container
from deeptutor.app.learning_offer_signals import OfferSourceUnavailable
from deeptutor.app.learning_offers import (
    LearningOfferCommand,
    LearningOfferDisposition,
    LearningOffersUnavailable,
    LearningOfferView,
)
from deeptutor.services.learning_offer_store import LearningOfferConflict, LearningOfferPreferences
from deeptutor.services.responsibility.access import AccessError

router = APIRouter(prefix="/api/learning-offers", tags=["learning-offers"])
_PRIVATE = {"Cache-Control": "private, no-store"}


class LearningOfferPreferencesWrite(LearningOfferPreferences):
    revision: int = Field(ge=0)


async def _call(request, response, payload, operation, *args, **kwargs):
    response.headers.update(_PRIVATE)
    try:
        owner = _container(request).learning_offers
        proof = _capture(request, payload)
        return await asyncio.to_thread(getattr(owner, operation), proof, *args, **kwargs)
    except (AccessError, LearningOffersUnavailable) as exc:
        raise HTTPException(404, "Study suggestions are unavailable.", headers=_PRIVATE) from exc
    except LearningOfferConflict as exc:
        raise HTTPException(
            409, "Study suggestions changed. Check the latest status.", headers=_PRIVATE
        ) from exc
    except (OfferSourceUnavailable, sqlite3.Error, OSError) as exc:
        raise HTTPException(
            503, "Study suggestions could not be checked.", headers=_PRIVATE
        ) from exc


@router.get("", response_model=LearningOfferView)
async def view(
    request: Request, response: Response, summary: bool = False, payload=Depends(require_auth)
):
    return await _call(request, response, payload, "view", summary=summary)


@router.put("/preferences", response_model=LearningOfferView)
async def preferences(
    request: Request,
    response: Response,
    body: LearningOfferPreferencesWrite,
    payload=Depends(require_auth),
):
    result = await _call(request, response, payload, "save_preferences", body)
    _container(request).learning_offers.notify()
    return result


@router.post("/{offer_id}/action", response_model=LearningOfferDisposition)
async def action(
    request: Request,
    response: Response,
    offer_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")],
    body: LearningOfferCommand,
    payload=Depends(require_auth),
):
    result = await _call(request, response, payload, "action", offer_id, body)
    _container(request).learning_offers.notify()
    return result
