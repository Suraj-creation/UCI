from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event, Timer, get_ident
from types import SimpleNamespace

from fastapi import WebSocket
import pytest

from deeptutor.api.routers import settings as settings_router
from deeptutor.api.routers import tools as tools_router
from deeptutor.services.settings import interface_settings
from deeptutor.tools.builtin import (
    BUILTIN_TOOL_NAMES,
    COMING_SOON_TOOL_NAMES,
    USER_TOGGLEABLE_TOOL_NAMES,
)


def test_nullable_request_schema_does_not_corrupt_public_tool_metadata():
    from deeptutor.core.tool_protocol import ToolDefinition, ToolParameter

    definition = ToolDefinition(
        name="source_view",
        description="Synthetic source presentation",
        parameters=[
            ToolParameter(
                name="presentation",
                type="string",
                required=False,
                enum=["inspect", "teaching", "reveal"],
            )
        ],
    )
    request = definition.to_openai_schema()["function"]["parameters"]
    request["properties"]["presentation"]["enum"].append(None)
    _, _, metadata = tools_router._serialise_definition(definition)
    assert metadata[0].enum == ["inspect", "teaching", "reveal"]
    assert (
        definition.to_openai_schema()["function"]["parameters"]["properties"]["presentation"][
            "enum"
        ]
        == metadata[0].enum
    )


def test_rag_definition_can_be_serialised_for_tools_ui():
    from deeptutor.tools.builtin import RAGTool

    definition = RAGTool().get_definition()
    name, _, parameters = tools_router._serialise_definition(definition)
    assert name == "rag"
    presentation = next(parameter for parameter in parameters if parameter.name == "presentation")
    assert presentation.enum == ["inspect", "teaching", "reveal"]


@pytest.mark.asyncio
async def test_list_builtin_tools_marks_toggleable_set(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """The /api/tools response must clearly separate user-toggleable
    tools from locked-on (auto-mounted) tools so the /settings/tools UI
    can render the right control per row."""
    settings_file = tmp_path / "interface.json"
    monkeypatch.setattr(settings_router, "_settings_file", lambda: settings_file)
    monkeypatch.setattr(interface_settings, "_interface_settings_file", lambda: settings_file)

    response = await tools_router.list_builtin_tools()
    by_name = {tool.name: tool for tool in response.tools}

    # Every registered tool + every coming-soon placeholder shows up.
    assert set(by_name) == set(BUILTIN_TOOL_NAMES) | set(COMING_SOON_TOOL_NAMES)

    # Coming-soon entries are NOT toggleable and report enabled=False so
    # the UI can lock the toggle and badge them appropriately.
    for name in COMING_SOON_TOOL_NAMES:
        assert by_name[name].coming_soon is True, name
        assert by_name[name].toggleable is False, name
        assert by_name[name].enabled is False, name

    # Exactly the documented set is toggleable. Pinning the literal here
    # (in addition to the constant) is intentional — this list is the
    # product contract for the /settings/tools "体验增强" section.
    toggleable_names = {name for name, tool in by_name.items() if tool.toggleable}
    assert toggleable_names == set(USER_TOGGLEABLE_TOOL_NAMES)
    assert toggleable_names == {
        "brainstorm",
        "web_search",
        "paper_search",
        "zotero_search",
        "reason",
        "geogebra_analysis",
        "imagegen",
        "videogen",
    }

    # Locked-on (non-toggleable, non-coming-soon) tools always report
    # enabled=True.
    for name, tool in by_name.items():
        if not tool.toggleable and not tool.coming_soon:
            assert tool.enabled is True, name

    # On a fresh settings file the default toggleable set is "all on".
    assert set(response.enabled_optional_tools) == set(USER_TOGGLEABLE_TOOL_NAMES)
    for name in USER_TOGGLEABLE_TOOL_NAMES:
        assert by_name[name].enabled is True


@pytest.mark.asyncio
async def test_list_builtin_tools_marks_capability_owned_tools(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """Capability-owned tools (solve_*, mastery_*) report their owning
    capability so the /settings/tools UI groups them below the built-ins;
    plain system built-ins report ``capability=None``."""
    settings_file = tmp_path / "interface.json"
    monkeypatch.setattr(settings_router, "_settings_file", lambda: settings_file)

    response = await tools_router.list_builtin_tools()
    by_name = {tool.name: tool for tool in response.tools}

    assert by_name["solve_plan"].capability == "solve"
    assert by_name["mastery_status"].capability == "mastery"
    assert by_name["web_fetch"].capability is None
    # Capability tools stay locked-on (not user-toggleable).
    assert by_name["solve_plan"].toggleable is False
    assert by_name["solve_plan"].enabled is True


@pytest.mark.asyncio
async def test_list_builtin_tools_reflects_user_toggle(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    settings_file = tmp_path / "interface.json"
    monkeypatch.setattr(settings_router, "_settings_file", lambda: settings_file)
    monkeypatch.setattr(interface_settings, "_interface_settings_file", lambda: settings_file)

    # User disables a subset of toggleable tools.
    await settings_router.update_enabled_tools(
        settings_router.EnabledToolsUpdate(enabled_tools=["web_search", "reason"])
    )

    response = await tools_router.list_builtin_tools()
    by_name = {tool.name: tool for tool in response.tools}

    assert response.enabled_optional_tools == ["reason", "web_search"]
    assert by_name["web_search"].enabled is True
    assert by_name["reason"].enabled is True
    assert by_name["brainstorm"].enabled is False
    assert by_name["paper_search"].enabled is False
    # Locked-on tools stay on regardless (exec is auto-mounted,
    # gated by sandbox availability rather than a user toggle).
    assert by_name["exec"].enabled is True
    assert "code_execution" not in by_name
    exec_parameters = {parameter.name: parameter for parameter in by_name["exec"].parameters}
    assert set(exec_parameters) == {"code", "language", "stdin", "timeout"}
    assert exec_parameters["code"].required is True
    assert exec_parameters["language"].enum == ["python", "c", "cpp", "shell"]
    assert exec_parameters["language"].default == "python"
    assert by_name["rag"].enabled is True
    assert by_name["web_fetch"].enabled is True


@pytest.mark.asyncio
async def test_web_search_reports_enabled_but_not_configured(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    settings_file = tmp_path / "interface.json"
    monkeypatch.setattr(settings_router, "_settings_file", lambda: settings_file)
    monkeypatch.setattr(
        tools_router,
        "resolve_search_runtime_config",
        lambda: SimpleNamespace(
            provider="none",
            requested_provider="none",
            unsupported_provider=False,
            deprecated_provider=False,
            missing_credentials=False,
        ),
    )

    response = await tools_router.list_builtin_tools()
    web_search = next(tool for tool in response.tools if tool.name == "web_search")

    assert web_search.enabled is True  # saved composer preference
    assert web_search.available is False  # runtime can actually execute it
    assert web_search.unavailable_reason == "search_provider_not_configured"


def test_slow_tool_payload_does_not_block_websocket_and_retains_request_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    from deeptutor import capabilities
    from deeptutor.core.tool_protocol import ToolDefinition, ToolPromptHints
    from deeptutor.multi_user import tool_access
    from deeptutor.multi_user.context import get_current_user, reset_current_user, set_current_user
    from deeptutor.multi_user.models import CurrentUser, UserScope
    from deeptutor.services.workspace.context import (
        WorkspaceScope,
        current_workspace_id,
        workspace_context,
    )

    entered, released = Event(), Event()
    worker_threads: list[int] = []
    user = CurrentUser(
        "fixture-user", "fixture", "user", UserScope("user", "fixture-user", tmp_path)
    )
    scope = WorkspaceScope("fixture-workspace", tmp_path, tmp_path / "content")

    def assert_scope() -> None:
        worker_threads.append(get_ident())
        assert get_current_user() == user
        assert current_workspace_id() == scope.workspace_id

    def enabled_tools():
        assert_scope()
        return ["web_search", "reason"]

    def allowed_tools():
        assert_scope()
        return {"web_search"}

    class SlowTool:
        name = "web_search"

        def __init__(self) -> None:
            assert_scope()

        def get_definition(self):
            assert_scope()
            return ToolDefinition(name=self.name, description="Search fixture")

        def get_prompt_hints(self, language="en"):
            assert_scope()
            entered.set()
            assert released.wait(10), "tool hints were not released"
            return ToolPromptHints(short_description=f"fixture-{language}")

    class RestrictedTool(SlowTool):
        name = "reason"

    monkeypatch.setattr(tools_router, "BUILTIN_TOOL_TYPES", [SlowTool, RestrictedTool])
    monkeypatch.setattr(tools_router, "COMING_SOON_TOOL_TYPES", [])
    monkeypatch.setattr(tools_router, "get_enabled_optional_tools", enabled_tools)
    monkeypatch.setattr(tool_access, "allowed_optional_tools", allowed_tools)
    monkeypatch.setattr(capabilities, "capability_tool_owners", lambda: {"web_search": "fixture"})
    monkeypatch.setattr(
        tools_router, "tool_description_i18n", lambda _name, text: {"en": text, "zh": text}
    )
    monkeypatch.setattr(
        tools_router, "resolve_search_runtime_config", lambda: SimpleNamespace(provider="none")
    )

    async def request_scope():
        token = set_current_user(user)
        try:
            with workspace_context(scope):
                yield
        finally:
            reset_current_user(token)

    app = FastAPI()
    app.include_router(
        tools_router.router, prefix="/api/tools", dependencies=[Depends(request_scope)]
    )

    @app.websocket("/ws")
    async def socket(ws: WebSocket) -> None:
        await ws.accept()
        await ws.send_json({"listing_pending": not released.is_set(), "loop_thread": get_ident()})
        await ws.close()

    with TestClient(app) as client, ThreadPoolExecutor(max_workers=1) as requests:
        listing = requests.submit(client.get, "/api/tools")
        assert entered.wait(10), "tool payload did not start"
        watchdog = Timer(3, released.set)
        watchdog.start()
        try:
            with client.websocket_connect("/ws") as ws:
                heartbeat = ws.receive_json()
                assert heartbeat["listing_pending"] is True
                assert worker_threads and all(
                    thread != heartbeat["loop_thread"] for thread in worker_threads
                )
        finally:
            released.set()
            watchdog.cancel()
        response = listing.result(timeout=10)

    assert response.status_code == 200
    body = response.json()
    assert body["enabled_optional_tools"] == ["reason", "web_search"]
    assert len(body["tools"]) == 1
    assert body["tools"][0] == {
        "name": "web_search",
        "description": "Search fixture",
        "description_i18n": {"en": "Search fixture", "zh": "Search fixture"},
        "parameters": [],
        "hints": {
            language: {
                "short_description": f"fixture-{language}",
                "when_to_use": "",
                "input_format": "",
                "guideline": "",
                "note": "",
                "phase": "",
                "aliases": [],
            }
            for language in ("en", "zh")
        },
        "aliases": tools_router._collect_aliases_for("web_search"),
        "toggleable": True,
        "enabled": True,
        "coming_soon": False,
        "capability": "fixture",
        "available": False,
        "unavailable_reason": "search_provider_not_configured",
    }
