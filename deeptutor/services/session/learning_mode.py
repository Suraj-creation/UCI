"""Read-only audio-mode policy; activation and checkpoint writes stay explicit."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from deeptutor.services.session.learning_experience import LearningExperienceCheckpoint


def audio_policy_enabled(
    store: Any,
    mode: str,
    *,
    flags: dict[str, bool] | None = None,
) -> bool:
    """Check audio-mode availability against a fresh settings read or a request snapshot."""
    try:
        if mode not in ("quiet", "interactive"):
            return False
        if flags is None:
            from deeptutor.services.config.runtime_settings import lesson_flags

            flags = lesson_flags()
        return all(
            flags.get(key) is True
            for key in (
                "explorations",
                "reader",
                "generation",
                "selection_actions",
                "explainer",
                mode,
            )
        ) and all(
            callable(getattr(store, key, None))
            for key in (
                "retire_submission",
                "begin_explainer_turn",
                "run_explainer_admission_effect",
                "compare_and_swap_learning_experience",
                "get_message_path",
            )
        )
    except Exception:
        return False


def quiet_policy_enabled(store: Any) -> bool:
    return audio_policy_enabled(store, "quiet")


def interactive_policy_enabled(store: Any) -> bool:
    return audio_policy_enabled(store, "interactive")


def _in_scope(session: dict[str, Any]) -> bool:
    from deeptutor.services.workspace.context import get_workspace_scope

    scope = get_workspace_scope()
    return not session.get("deleted_at") and (
        scope is None
        or (
            not scope.archived
            and str((session.get("preferences") or {}).get("workspace_id") or "")
            == scope.workspace_id
        )
    )


async def _root(store: Any, session: dict[str, Any], payload: dict[str, Any] | None = None):
    if not _in_scope(session):
        return None
    preferences = session.get("preferences") or {}
    anchor = preferences.get("exploration_anchor") or {}
    root_id = anchor.get("root_session_id")
    # Called after the preparer resolves the selection against stored content.
    # For a first child turn its immutable anchor has not been committed yet.
    context = (payload or {}).get("selection_tutor_context") or {}
    if context.get("parent_session_id"):
        parent = await store.get_session(context["parent_session_id"])
        if not parent or not _in_scope(parent):
            return None
        proposed_root_id = ((parent.get("preferences") or {}).get("exploration_anchor") or {}).get(
            "root_session_id"
        ) or parent["id"]
        if root_id and root_id != proposed_root_id:
            return None
        root_id = proposed_root_id
    root = await store.get_session(root_id) if root_id and root_id != session["id"] else session
    return root if root and _in_scope(root) else None


def _checkpoint(root: dict[str, Any] | None) -> LearningExperienceCheckpoint | None:
    if root is None:
        return None
    try:
        saved = LearningExperienceCheckpoint.model_validate(
            (root.get("preferences") or {}).get("learning_experience")
        )
        return saved if saved.mode in ("quiet", "interactive") else None
    except (ValidationError, TypeError, ValueError):
        return None


async def resolve_learning_mode(
    store: Any, session: dict[str, Any], payload: dict[str, Any]
) -> str | None:
    """Return trusted mode for a guarded learner turn without writing preferences.

    Legacy turns remain ordinary even if an old checkpoint exists. Initial
    selection authorizes concise generation, then the bound client persists the
    same experience through CAS before requesting derived speech.
    """
    if payload.get("regenerate") and not payload.get("persist_user_message", True):
        # Resend/Regenerate repeats an existing logical user row. Its original
        # admission identity is never sent through the new-question gate again.
        # Only persisted server-approved history AND the current CAS can retain
        # concise presentation; an explicit mode exit wins over old history.
        from deeptutor.core.turn_request import ExplanationIntent

        if (
            not _in_scope(session)
            or payload.get("workspace_mode")
            or (payload.get("capability") or "chat") != "chat"
        ):
            return None
        user_id = payload.get("regenerated_from_message_id")
        row = next(
            (
                m
                for m in await store.get_messages(session["id"])
                if m.get("id") == user_id and m.get("role") == "user"
            ),
            None,
        )
        snapshot = ((row or {}).get("metadata") or {}).get("request_snapshot") or {}
        mode = snapshot.get("learningMode") if isinstance(snapshot, dict) else None
        if mode not in ("quiet", "interactive") or not audio_policy_enabled(store, mode):
            return None
        try:
            historical_intent = ExplanationIntent.model_validate(snapshot.get("explanationIntent"))
        except ValueError:
            return None
        saved = _checkpoint(await _root(store, session, payload))
        return (
            mode
            if saved
            and saved.mode == mode
            and saved.experience_id == historical_intent.experience_id
            else None
        )

    explicit = payload.get("learning_mode")
    intent = payload.get("explanation_intent") or {}
    experience_id = intent.get("experience_id") if isinstance(intent, dict) else None
    if explicit is None and not experience_id:
        return None
    if explicit not in (None, "quiet", "interactive"):
        raise RuntimeError("This learning mode is not supported.")
    saved = _checkpoint(await _root(store, session, payload))
    mode = explicit or (saved.mode if saved else "quiet")
    allowed = audio_policy_enabled(store, mode) and _in_scope(session)
    if explicit is not None and (
        not allowed
        or not experience_id
        or payload.get("workspace_mode")
        or (payload.get("capability") or "chat") != "chat"
    ):
        raise RuntimeError("Audio learning is unavailable for this request.")
    if not allowed:
        return None
    if (
        explicit is not None
        and payload.get("lesson_start")
        and not payload.get("selection_tutor_context")
    ):
        return mode
    if saved and saved.mode == mode and saved.experience_id == experience_id:
        return mode
    if explicit is not None:
        raise RuntimeError(
            "Audio learning requires an explicit start or a matching saved experience."
        )
    return None


async def require_narration_policy(store: Any, session: dict[str, Any]) -> None:
    """Recheck at admission, generation and synthesis boundaries; fail closed."""
    saved = _checkpoint(await _root(store, session))
    if saved is None or not audio_policy_enabled(store, saved.mode):
        raise PermissionError("Narration is unavailable or its learning experience is inactive.")
