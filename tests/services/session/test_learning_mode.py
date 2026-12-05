"""I4 server-owned Quiet mode and prompt gating; no provider calls."""

from threading import get_ident
from types import SimpleNamespace

import pytest

from deeptutor.services.config import runtime_settings


def test_supported_audio_flags_default_on_and_normalize_process_overrides(tmp_path):
    defaults = runtime_settings.RuntimeSettingsService(tmp_path, process_env={}).load_system()[
        "lesson_experience"
    ]
    assert defaults["explainer"] is True and defaults["quiet"] is True
    assert defaults["interactive"] is True
    overrides = runtime_settings.RuntimeSettingsService(
        tmp_path,
        process_env={
            "DEEPTUTOR_LESSON_EXPLAINER": "0",
            "DEEPTUTOR_LESSON_QUIET": "false",
            "DEEPTUTOR_LESSON_INTERACTIVE": "0",
        },
    ).load_system()["lesson_experience"]
    assert overrides["explainer"] is False and overrides["quiet"] is False
    assert overrides["interactive"] is False


@pytest.fixture
def policy(monkeypatch):
    flags = {
        key: True
        for key in (
            "explorations",
            "reader",
            "generation",
            "selection_actions",
            "explainer",
            "quiet",
        )
    }
    flags["interactive"] = False
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    return flags


class Store:
    async def get_session(self, sid):
        return self.sessions.get(sid)

    def __init__(self):
        self.sessions = {}
        for name in (
            "retire_submission",
            "begin_explainer_turn",
            "run_explainer_admission_effect",
            "compare_and_swap_learning_experience",
            "get_message_path",
        ):
            setattr(self, name, lambda: None)


def experience(mode="quiet", version=1):
    return {
        "v": version,
        "revision": 1,
        "mode": mode,
        "experience_id": "experience",
        "batch": None,
        "return_unit": None,
        "units": [],
    }


@pytest.mark.asyncio
async def test_regeneration_requires_matching_stored_approved_snapshot(policy):
    from deeptutor.services.session.learning_mode import resolve_learning_mode

    store = Store()
    session = {"id": "home", "preferences": {"learning_experience": experience()}}
    snapshot = {
        "learningMode": "quiet",
        "explanationIntent": {"experience_id": "experience", "intent_id": "old", "epoch": 1},
    }
    row = {"id": 7, "role": "user", "metadata": {"request_snapshot": snapshot}}

    async def messages(_sid):
        return [row]

    store.get_messages = messages
    payload = {
        "regenerate": True,
        "persist_user_message": False,
        "regenerated_from_message_id": 7,
        "learning_mode": "quiet",
        "lesson_start": True,
    }
    assert await resolve_learning_mode(store, session, payload) == "quiet"
    for invalid in (
        {},
        {"learningMode": "quiet"},
        {
            **snapshot,
            "explanationIntent": {"experience_id": "other", "intent_id": "old", "epoch": 1},
        },
    ):
        row["metadata"]["request_snapshot"] = invalid
        assert await resolve_learning_mode(store, session, payload) is None
    row["metadata"]["request_snapshot"] = snapshot
    assert (
        await resolve_learning_mode(store, session, {**payload, "regenerated_from_message_id": 99})
        is None
    )
    policy["quiet"] = False
    assert await resolve_learning_mode(store, session, payload) is None


@pytest.mark.asyncio
async def test_explicit_quiet_start_requires_intent_and_supported_policy(policy):
    from deeptutor.services.session.learning_mode import resolve_learning_mode

    store = Store()
    session = {"id": "home", "preferences": {}}
    payload = {
        "learning_mode": "quiet",
        "lesson_start": True,
        "explanation_intent": {"experience_id": "experience"},
    }
    assert await resolve_learning_mode(store, session, payload) == "quiet"
    assert await resolve_learning_mode(store, session, {}) is None
    for patch in (
        {"explanation_intent": None},
        {"lesson_start": False},
        {"learning_mode": "interactive"},
        {"workspace_mode": "mastery_path"},
    ):
        with pytest.raises(RuntimeError):
            await resolve_learning_mode(store, session, {**payload, **patch})
    policy["quiet"] = False
    with pytest.raises(RuntimeError):
        await resolve_learning_mode(store, session, payload)
    policy["quiet"] = True
    with pytest.raises(RuntimeError):
        await resolve_learning_mode(SimpleNamespace(), session, payload)


@pytest.mark.asyncio
async def test_guarded_continuation_uses_valid_root_checkpoint_not_browser_mode(policy):
    from deeptutor.services.session.learning_mode import resolve_learning_mode

    store = Store()
    root = {"id": "home", "preferences": {"lesson_mode": True, "learning_experience": experience()}}
    child = {"id": "child", "preferences": {"exploration_anchor": {"root_session_id": "home"}}}
    store.sessions["home"] = root
    payload = {"explanation_intent": {"experience_id": "experience"}}
    assert await resolve_learning_mode(store, root, payload) == "quiet"
    assert await resolve_learning_mode(store, child, payload) == "quiet"
    assert await resolve_learning_mode(store, root, {}) is None  # Legacy turns stay ordinary.
    assert (
        await resolve_learning_mode(store, root, {"explanation_intent": {"experience_id": "other"}})
        is None
    )
    for saved in (experience("default"), experience(version=99), {"v": 1}):
        root["preferences"]["learning_experience"] = saved
        assert await resolve_learning_mode(store, child, payload) is None


@pytest.mark.asyncio
async def test_mode_lookup_cannot_cross_workspace(policy, monkeypatch):
    from deeptutor.services.session.learning_mode import resolve_learning_mode
    from deeptutor.services.workspace import context

    monkeypatch.setattr(
        context,
        "get_workspace_scope",
        lambda: SimpleNamespace(workspace_id="current", archived=False),
    )
    store = Store()
    store.sessions["home"] = {
        "id": "home",
        "preferences": {
            "workspace_id": "another",
            "lesson_mode": True,
            "learning_experience": experience(),
        },
    }
    child = {
        "id": "child",
        "preferences": {
            "workspace_id": "current",
            "exploration_anchor": {"root_session_id": "home"},
        },
    }
    assert (
        await resolve_learning_mode(
            store, child, {"explanation_intent": {"experience_id": "experience"}}
        )
        is None
    )


def test_audio_concise_fragment_is_separate_from_ordinary_stretch(policy):
    from deeptutor.capabilities.lesson.loop import LessonLoopCapability
    from deeptutor.core.context import UnifiedContext

    cap = LessonLoopCapability()

    def block(mode=None, language="en"):
        context = UnifiedContext(
            user_message="Teach recursion",
            metadata={"lesson": {"mode": True, "start": True, "learning_mode": mode}},
        )
        return cap.system_block(context, language=language, prompts={}).content

    ordinary = block()
    quiet = block("quiet")
    assert "spoken explanation" in quiet and "concise" in quiet
    assert quiet != ordinary and "spoken explanation" not in ordinary
    assert "语音" in block("quiet", "zh")
    policy["quiet"] = False
    assert block("quiet") == ordinary


def test_tutor_concise_context_uses_server_mode_and_fresh_policy(policy):
    from deeptutor.services.session._turn_runtime_shared import _format_selection_tutor_context

    source = {"selected_text": "energy", "parent_session_id": "home", "learning_mode": "quiet"}
    ordinary = _format_selection_tutor_context(source)
    assert "spoken explanation" not in ordinary
    assert "spoken explanation" in _format_selection_tutor_context(source, learning_mode="quiet")
    policy["quiet"] = False
    assert _format_selection_tutor_context(source, learning_mode="quiet") == ordinary


@pytest.mark.asyncio
async def test_audio_capabilities_follow_fresh_flags_and_supported_store(
    policy, tmp_path, monkeypatch
):
    from fastapi import Response

    from deeptutor.api.routers import sessions
    from deeptutor.services.session.sqlite_store import SQLiteSessionStore

    store = SQLiteSessionStore(tmp_path / "mode.db")
    monkeypatch.setattr(sessions, "get_session_store", lambda: store)
    policy_reads = []
    loop_thread = get_ident()

    def load_policy():
        policy_reads.append(get_ident())
        return policy.copy()

    monkeypatch.setattr(runtime_settings, "lesson_flags", load_policy)
    policy["interactive"] = True
    response = Response()
    caps = await sessions.session_store_capabilities(response)
    assert caps.explanation_narration is True and caps.strict_narration is True
    assert caps.lesson_experience.quiet is True
    assert caps.lesson_experience.interactive is True
    assert caps.selection_actions
    assert len(policy_reads) == 1 and policy_reads[0] != loop_thread
    assert response.headers["Cache-Control"] == "no-store"
    policy["quiet"] = False
    caps = await sessions.session_store_capabilities()
    assert caps.lesson_experience.quiet is False
    assert caps.lesson_experience.interactive is True
    policy["selection_actions"] = False
    caps = await sessions.session_store_capabilities()
    assert caps.lesson_experience.interactive is False
    assert caps.selection_actions == []
    monkeypatch.setattr(sessions, "get_session_store", lambda: SimpleNamespace())
    caps = await sessions.session_store_capabilities()
    assert caps.explanation_narration is False and caps.strict_narration is False
    assert caps.lesson_experience.interactive is False
    assert len(policy_reads) == 4 and loop_thread not in policy_reads


@pytest.mark.asyncio
async def test_qualified_interactive_uses_the_same_root_checkpoint_and_keeps_its_own_mode(
    policy, monkeypatch
):
    from deeptutor.services.session import learning_mode

    policy["interactive"] = True
    store = Store()
    root = {"id": "home", "preferences": {"learning_experience": experience("interactive")}}
    child = {"id": "child", "preferences": {"exploration_anchor": {"root_session_id": "home"}}}
    store.sessions["home"] = root
    intent = {"experience_id": "experience", "intent_id": "voice", "epoch": 2}
    assert (
        await learning_mode.resolve_learning_mode(
            store,
            root,
            {
                "learning_mode": "interactive",
                "lesson_start": True,
                "explanation_intent": intent,
            },
        )
        == "interactive"
    )
    assert (
        await learning_mode.resolve_learning_mode(
            store,
            child,
            {
                "learning_mode": "interactive",
                "explanation_intent": intent,
            },
        )
        == "interactive"
    )
    await learning_mode.require_narration_policy(store, child)
    with pytest.raises(RuntimeError):
        await learning_mode.resolve_learning_mode(
            store, child, {"learning_mode": "quiet", "explanation_intent": intent}
        )
    policy["interactive"] = False
    with pytest.raises(PermissionError):
        await learning_mode.require_narration_policy(store, child)


def test_qualified_interactive_and_quiet_share_the_concise_teaching_prompt(policy, monkeypatch):
    from deeptutor.capabilities.lesson.loop import LessonLoopCapability
    from deeptutor.core.context import UnifiedContext
    from deeptutor.services.session._turn_runtime_shared import _format_selection_tutor_context

    policy["interactive"] = True
    cap = LessonLoopCapability()

    def block(mode):
        context = UnifiedContext(
            user_message="Teach B",
            metadata={"lesson": {"mode": True, "start": True, "learning_mode": mode}},
        )
        return cap.system_block(context, language="en", prompts={}).content

    assert block("interactive") == block("quiet")
    assert "spoken explanation" in _format_selection_tutor_context(
        {"selected_text": "B"}, learning_mode="interactive"
    )
