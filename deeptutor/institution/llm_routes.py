"""Approved LLM routes (sub-draft E §E9, IP-D28, Q-B).

The operator lists approved routes in deployment settings. There is no
default: an empty list means no institutional call can run. An institutional
call is always built from a route, with the deployment credential; a learner's
own model selection, profiles or keys are never consulted.
"""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .errors import InstitutionConfigError, InstitutionError

PURPOSES = ("chat", "evaluation", "embedding")


class RouteUnapproved(InstitutionError):
    status, code = 503, "llm.route_unapproved"


class Price(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str = Field(min_length=3, max_length=3)
    input_per_mtok: float = Field(ge=0)
    output_per_mtok: float = Field(ge=0)
    price_version: str = Field(min_length=1, max_length=40)


class LlmRoute(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    route_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,62}$")
    purpose: Literal["chat", "evaluation", "embedding"]
    provider: str = Field(min_length=1, max_length=60)
    model: str = Field(min_length=1, max_length=200)
    base_url: str = Field(default="", max_length=500)  # https, OpenAI-compatible; empty = provider default
    api_version: str = Field(default="", max_length=60)
    api_format: Literal["auto", "openai_chat", "openai_responses"] = "openai_chat"
    request_timeout_seconds: float = Field(default=120, gt=0, le=600)
    max_output_tokens: int = Field(default=2048, ge=1, le=8192)
    region: str = Field(min_length=1, max_length=60)
    data_classes: tuple[str, ...]
    zero_data_retention: bool
    price: Price
    credential_ref: str = Field(min_length=4, repr=False)

    @field_validator("credential_ref")
    @classmethod
    def _secret_reference(cls, value: str) -> str:
        kind, _, target = value.partition(":")
        if kind not in {"env", "file"} or not target:
            raise ValueError("credential_ref must be an env: or file: reference")
        return value

    @field_validator("base_url")
    @classmethod
    def _https(cls, value: str) -> str:
        if value and not value.startswith("https://"):
            raise ValueError("base_url must be an https URL")
        return value

    @field_validator("data_classes")
    @classmethod
    def _institutional(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if "institutional_conversation" not in value:
            raise ValueError("an institutional route must allow data class institutional_conversation")
        return value

    def cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        return round(prompt_tokens / 1e6 * self.price.input_per_mtok
                     + completion_tokens / 1e6 * self.price.output_per_mtok, 6)


def parse_routes(raw: Any) -> tuple[LlmRoute, ...]:
    if raw in (None, []):
        return ()
    if not isinstance(raw, list):
        raise InstitutionConfigError("llm_routes must be a list")
    try:
        routes = tuple(LlmRoute.model_validate(item) for item in raw)
    except ValueError as exc:
        raise InstitutionConfigError(f"llm_routes: {exc}") from exc
    ids = [r.route_id for r in routes]
    if len(ids) != len(set(ids)):
        raise InstitutionConfigError("llm_routes: route_id values must be unique")
    return routes


def route_for(routes: tuple[LlmRoute, ...], purpose: str) -> LlmRoute:
    for route in routes:
        if route.purpose == purpose:
            return route
    raise RouteUnapproved("The tutor is not configured yet. Your institution has been told.")


@dataclass(frozen=True)
class ActiveRoute:
    """The route a call in progress was built from (provenance and usage)."""

    route: LlmRoute
    purpose: str
    session_id: str = ""
    turn_id: str = ""
    submission_id: str = ""


#: Set by the route factory around an institutional call; read by the guard
#: and the usage sink. A call made in institutional context without it is refused.
active_route: ContextVar[ActiveRoute | None] = ContextVar("aven_active_route", default=None)
