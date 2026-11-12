import json
import os
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_main_startup_failure_drains_started_owner(monkeypatch):
    from deeptutor.api import main
    from deeptutor.app import container
    from deeptutor.services import auth
    from tests.responsibility.conftest import evaluation_marker

    root = Path(os.environ["DEEPTUTOR_HOME"]) / "data/system/aven"
    root.mkdir(parents=True, exist_ok=True)
    marker = root / "evaluation.json"
    marker.write_text(json.dumps(evaluation_marker([str(uuid4())])), encoding="utf-8")
    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-startup-test")
    settings = {
        **container.load_system_settings(),
        "responsibility_lifecycle": {"mode": "evaluation", "profile": "evaluation-v1"},
    }
    monkeypatch.setattr(container, "load_system_settings", lambda: settings)
    active = container.ApplicationContainer.build()
    monkeypatch.setattr(main.app.state, "application_container", active, raising=False)

    async def fail_after_owner_start():
        assert json.loads(marker.read_text())["initialization"] == "ready"
        raise RuntimeError("cut after canonical owner start")

    monkeypatch.setattr(active, "run_startup_data_migrations", fail_after_owner_start)
    successor = container.ApplicationContainer.build()
    try:
        with pytest.raises(RuntimeError, match="cut after canonical owner start"):
            async with main.app.router.lifespan_context(main.app):
                pytest.fail("cut must stop startup")
        assert not main.app.state.ready
        await successor.start()
        assert (
            await successor.responsibility_owner.availability(None)
        ).reason == "authentication_required"
    finally:
        await active.close()
        await successor.close()


def test_exported_schema_preserves_turn_and_covers_stream_only_events():
    from deeptutor.api.contracts.export import render_contracts
    from deeptutor.api.contracts.turn_protocol import TurnProtocolDocument
    from deeptutor.api.main import app

    assert "CommandEnvelope" in app.openapi()["components"]["schemas"]
    rendered = render_contracts()
    openapi = json.loads(rendered["openapi.json"])
    assert json.loads(rendered["turn-protocol.json"]) == TurnProtocolDocument.model_json_schema()
    assert openapi["x-deeptutor-web-protocol-version"] == "2.0"
    schemas = openapi["components"]["schemas"]
    assert {
        "ResponsibilityProtocolDocument",
        "ChangeEnvelope",
        "CommandEnvelope",
        "ResponsibilityTransportError",
        "AccessLost",
    } <= schemas.keys()
    prefix = "/api/responsibilities/v1"
    ops = {
        op["operationId"]
        for path, entry in openapi["paths"].items()
        if path.startswith(prefix)
        for op in entry.values()
    }
    assert ops == {
        f"responsibility_v1_{suffix}"
        for suffix in (
            "availability",
            "commands_post",
            "command_get",
            "snapshot_get",
            "detail_get",
            "events_get",
        )
    }
    post = openapi["paths"][prefix + "/commands"]["post"]
    assert {"dt_workspace", "x-deeptutor-workspace"} <= {p["name"] for p in post["parameters"]}
    detail = openapi["paths"][prefix + "/responsibilities/{id}"]["get"]
    history_limit = next(p["schema"] for p in detail["parameters"] if p["name"] == "history_limit")
    assert (history_limit["minimum"], history_limit["maximum"]) == (1, 100)
    assert post["requestBody"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/CommandEnvelope"
    )
    assert (
        "text/event-stream"
        in openapi["paths"][prefix + "/events"]["get"]["responses"]["200"]["content"]
    )
