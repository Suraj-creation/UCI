"""Learning-account policy resolution and turn enforcement."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from deeptutor.services.responsibility.arbitration import CONTROL, ControlBusy

from .context import get_current_user
from .grants import GrantStorageError, inspect_grant, learner_grant, load_grant
from .models import CurrentUser


def learning_policy_for_user(user_id: str, *, is_admin: bool = False) -> dict[str, Any] | None:
    """Return the sanitized public policy for an account."""
    if is_admin:
        return None
    loaded = load_grant(user_id)
    preset = None
    if loaded.get("learning_policy") is None:
        from .identity import get_user_by_id

        user = get_user_by_id(user_id)
        preset = user[1].get("preset") if user is not None else None
    return _effective_policy(user_id, loaded, preset)


def _effective_policy(user_id: str, grant: dict, preset: str | None) -> dict[str, Any] | None:
    policy = grant.get("learning_policy")
    if policy is None and preset == "learner":
        policy = learner_grant(user_id).get("learning_policy")
    return deepcopy(policy) if isinstance(policy, dict) else None


def inspect_learning_access(user: CurrentUser) -> tuple[dict, dict | None] | None:
    """Sample this ordinary account's current assignment and policy without repairs."""
    from . import identity
    from .paths import plain_file_exists

    try:
        # A request may already hold workspace activity. Never wait here for
        # a writer that may need that lease. The identity reader reenters G.
        with CONTROL.source_update(blocking=False):
            if not plain_file_exists(identity.USERS_FILE):
                return None
            found = identity.read_current_native_record(user.id)
            if found is None:
                return None
            username, record = found
            if (
                username != user.username
                or record["id"] != user.id
                or record["role"] != user.role
                or record["disabled"]
            ):
                return None
            grant = inspect_grant(user.id)
            return grant, _effective_policy(user.id, grant, record["preset"])
    except (ControlBusy, GrantStorageError, identity.NativeIdentityStorageError, OSError):
        return None


def current_learning_policy() -> dict[str, Any] | None:
    user = get_current_user()
    return learning_policy_for_user(user.id, is_admin=user.is_admin)


def apply_learning_policy(payload: dict[str, Any]) -> dict[str, Any]:
    """Apply account policy before a turn is validated or persisted."""
    policy = current_learning_policy()
    if policy is None:
        return payload

    capability = str(payload.get("capability") or "chat")
    allowed = set(policy.get("allowed_capabilities") or [])
    if capability not in allowed:
        raise PermissionError(
            "This learning account cannot use this mode. Please choose an allowed learning mode."
        )
    return {
        **payload,
        "persona": str(policy.get("locked_persona") or ""),
        # Learners never inherit a broad tool surface from a stale session or a
        # crafted payload. Reading's context tools are mounted server-side from
        # the open material and remain available to the reading capability.
        "tools": [],
        "enabled_tools": [],
        "knowledge_bases": [],
        "kb_name": "",
        "enable_rag": False,
        "enable_web_search": False,
        "partner_id": None,
        "bot_id": None,
    }


def assert_learning_surface(surface: str) -> None:
    """Deny a server surface not explicitly exposed to a learning account."""
    policy = current_learning_policy()
    if policy is None:
        return
    if surface not in set(policy.get("allowed_surfaces") or ["chat", "reading"]):
        target = f"{surface} surface" if surface else "requested server surface"
        raise PermissionError(f"This learning account cannot use the {target}.")


def learning_surface_allowed(surface: str) -> bool:
    """Filter aggregate navigation with the same policy as individual routes."""
    try:
        assert_learning_surface(surface)
    except PermissionError:
        return False
    return True


def assert_learning_material(material_id: str, *, upload: bool = False) -> None:
    """Enforce upload and assigned-material policy in the authenticated scope."""
    policy = current_learning_policy()
    if policy is None:
        return
    has_reading = isinstance(policy.get("reading"), dict)
    reading = policy.get("reading") if has_reading else {}
    if upload:
        if has_reading and not bool(reading.get("allow_upload")):
            raise PermissionError("This learning account cannot upload reading materials.")
        return
    assigned = set(reading.get("material_ids") or (["*"] if not has_reading else []))
    if "*" not in assigned and str(material_id or "") not in assigned:
        raise PermissionError("This reading material is not assigned to this learning account.")


def learning_material_allowed(material_id: str) -> bool:
    """Check a material without exposing a revoked source in a prompt or list."""
    try:
        assert_learning_material(material_id)
    except PermissionError:
        return False
    return True


def assert_learning_material_mutation(material_id: str) -> None:
    """Protect administrator-assigned material from learner-side deletion."""
    policy = current_learning_policy()
    if policy is None:
        return
    reading = policy.get("reading") if isinstance(policy.get("reading"), dict) else {}
    if not bool(reading.get("allow_upload")):
        raise PermissionError("This learning account cannot modify assigned reading materials.")
    assert_learning_material(material_id)


def allowed_reading_extensions() -> set[str] | None:
    """None means unrestricted; a set is the learner extension allowlist."""
    policy = current_learning_policy()
    if policy is None:
        return None
    if not isinstance(policy.get("reading"), dict):
        return {"read_aloud", "guided_learning", "vocabulary", "quiz", "translation"}
    return set(policy["reading"].get("extensions") or [])


__all__ = [
    "allowed_reading_extensions",
    "apply_learning_policy",
    "assert_learning_material",
    "assert_learning_material_mutation",
    "assert_learning_surface",
    "current_learning_policy",
    "learning_material_allowed",
    "learning_policy_for_user",
    "learning_surface_allowed",
]
