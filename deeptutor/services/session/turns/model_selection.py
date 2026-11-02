"""Read-only model grant and catalog validation shared by turn purposes."""

from deeptutor.services.session._turn_runtime_shared import _llm_selection_dict


def resolve_turn_model_selection(raw_llm_selection):
    from deeptutor.multi_user.context import get_current_user

    try:
        llm_selection = _llm_selection_dict(raw_llm_selection)
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc
    if llm_selection:
        try:
            from deeptutor.multi_user.model_access import apply_allowed_llm_selection

            llm_selection = apply_allowed_llm_selection(llm_selection) or {}
        except PermissionError as exc:
            raise RuntimeError(str(exc)) from exc
    else:
        # Non-admin users MUST end up with a concrete llm_selection so we
        # never silently fall through to the global LLM client (which is
        # configured from admin runtime settings). Admin keeps the existing behavior
        # (None llm_selection → default config from admin scope).
        from deeptutor.multi_user.context import get_current_user
        from deeptutor.multi_user.model_access import (
            has_capability_access,
            redacted_model_access,
        )

        current_user = get_current_user()
        if not current_user.is_admin:
            # Single gate, shared with the frontend lock and any HTTP
            # surface: no usable LLM grant → a clear terminal error here
            # instead of a silent fall-through to the global client.
            if not has_capability_access("llm"):
                raise RuntimeError(
                    "No LLM model is assigned to your account. Please contact an administrator."
                )
            # Pin the first granted-and-available model as the selection.
            assigned_llms = [
                item
                for item in redacted_model_access(current_user.id).get("llm", [])
                if item.get("available")
            ]
            llm_selection = {
                "profile_id": assigned_llms[0].get("profile_id"),
                "model_id": assigned_llms[0].get("model_id"),
            }
    if llm_selection:
        from deeptutor.multi_user.personal_models import merge_personal_llm_profiles
        from deeptutor.services.config import get_model_catalog_service
        from deeptutor.services.model_selection import (
            LLMSelection,
            apply_llm_selection_to_catalog,
        )

        try:
            # Personal (owner-bound) profiles live in the user's own
            # catalog, so validating against the shared one alone would
            # reject a Codex model the user signed in for themselves —
            # the same merge the resolution path performs (#781).
            apply_llm_selection_to_catalog(
                merge_personal_llm_profiles(get_model_catalog_service().load()),
                LLMSelection.from_payload(llm_selection),
            )
        except ValueError as exc:
            raise RuntimeError(str(exc)) from exc
    return llm_selection
