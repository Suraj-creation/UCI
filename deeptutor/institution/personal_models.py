"""Opt-in deployment defaults for admitted Persons' personal chat grants.

This policy initializes a missing grant, never changes an existing one, and
never authorizes institutional conversations. Credentials stay in the deployment
catalog; grants and status responses contain logical model identifiers only.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

from deeptutor.multi_user import grants
from deeptutor.multi_user.model_access import admin_catalog, is_owner_bound
from deeptutor.services.config.provider_links import resolve_profile_provider
from deeptutor.services.file_io import atomic_write_text

from .context import PersonPrincipal, TenantContext, require_context_ref, require_principal
from .errors import ContextInvalid, InstitutionConfigError
from .identity import AuthenticatedPerson
from .identity.pg import MembershipRepository
from .identity.security import now

_LOGICAL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$")


@dataclass(frozen=True)
class PersonalChatModel:
    profile_id: str
    model_id: str


def parse_personal_chat_models(raw: Any) -> tuple[PersonalChatModel, ...]:
    """Accept explicit logical selections; never echo invalid secret material."""
    if raw is None:
        return ()
    message = "personal_chat_models must be a list of unique logical profile_id/model_id pairs"
    if not isinstance(raw, list):
        raise InstitutionConfigError(message)
    selections = []
    for item in raw:
        if not isinstance(item, dict) or set(item) != {"profile_id", "model_id"}:
            raise InstitutionConfigError(message)
        if any(
            not isinstance(value, str) or not _LOGICAL_ID.fullmatch(value)
            for value in item.values()
        ):
            raise InstitutionConfigError(message)
        selection = PersonalChatModel(item["profile_id"], item["model_id"])
        if selection in selections:
            raise InstitutionConfigError(message)
        selections.append(selection)
    return tuple(selections)


def _shareable_models(settings, catalog: dict[str, Any]) -> list[PersonalChatModel]:
    profiles = {
        str(profile.get("id") or ""): profile
        for profile in catalog.get("services", {}).get("llm", {}).get("profiles", [])
    }
    available = []
    for selection in settings.personal_chat_models:
        profile = profiles.get(selection.profile_id)
        if not profile or is_owner_bound(profile):
            continue
        model = next(
            (
                item
                for item in profile.get("models", [])
                if item.get("id") == selection.model_id and item.get("model")
            ),
            None,
        )
        if model is None:
            continue
        try:
            effective = resolve_profile_provider(catalog, "llm", profile, model)
        except ValueError:
            continue
        if not is_owner_bound(effective):
            available.append(selection)
    return available


def personal_chat_model_status(settings, catalog: dict[str, Any] | None = None) -> dict[str, Any]:
    """Safe catalog readiness metadata; this does not claim provider connectivity."""
    configured = len(settings.personal_chat_models)
    available = (
        len(_shareable_models(settings, catalog if catalog is not None else admin_catalog()))
        if configured
        else 0
    )
    return {
        "configured": bool(configured),
        "available": bool(available),
        "configured_model_count": configured,
        "available_model_count": available,
    }


def ensure_personal_chat_models(auth: AuthenticatedPerson, runtime) -> bool:
    """Initialize the authenticated active member's absent personal grant once.

    The PostgreSQL Person/session is the identity authority here. This path does
    not create or consult a users.json account, nor install any administrator
    scope. It shares the existing grant writer's lock so a concurrent explicit
    grant/revocation always wins over this default.
    """
    if not runtime.settings.personal_chat_models:
        return False
    principal, ref = require_principal(), require_context_ref()
    if ref.zone != "personal":
        return False
    person_id = auth.principal.person_id
    if (
        not isinstance(principal, PersonPrincipal)
        or principal != auth.principal
        or ref.person_id != person_id
        or ref.tenant_id != runtime.tenant_id
        or auth.person.get("id") != person_id
    ):
        raise ContextInvalid(
            "Personal model defaults require the authenticated Person's own context."
        )
    if auth.person.get("status") != "active" or not auth.person.get("email_verified_at"):
        return False
    path = grants.grant_path(person_id)
    if path.exists():
        return False
    with runtime.engine.connect() as conn:
        memberships = MembershipRepository(conn).list_for_person(
            TenantContext(runtime.tenant_id, principal), person_id
        )
    stamp = now()
    if not any(
        item["status"] == "active"
        and (item.get("valid_from") is None or item["valid_from"] <= stamp)
        and (item.get("valid_to") is None or item["valid_to"] > stamp)
        for item in memberships
    ):
        return False
    selections = _shareable_models(runtime.settings, admin_catalog())
    if not selections:
        return False
    by_profile: dict[str, list[str]] = {}
    for selection in selections:
        by_profile.setdefault(selection.profile_id, []).append(selection.model_id)
    grant = grants.empty_grant(person_id)
    grant["models"]["llm"] = [
        {"profile_id": profile_id, "model_ids": model_ids}
        for profile_id, model_ids in by_profile.items()
    ]
    grants.validate_grant(grant)
    with grants._grant_write_lock(path):
        if path.exists():
            return False
        atomic_write_text(path, json.dumps(grant, indent=2, ensure_ascii=False))
    return True
