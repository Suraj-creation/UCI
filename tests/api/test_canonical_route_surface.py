from types import SimpleNamespace

import pytest

from deeptutor.api.main import app, health_live, health_ready
from tests.api.route_introspection import iter_effective_route_paths


def test_only_canonical_transport_and_resource_routes_are_registered() -> None:
    paths = set(iter_effective_route_paths(app))

    required = {
        "/api/books",
        "/api/documents",
        "/api/knowledge-bases",
        "/api/mastery-paths/topics",
        "/api/notebooks",
        "/api/personas",
        "/api/responsibilities/v1/availability",
        "/api/responsibilities/v1/commands",
        "/api/responsibilities/v1/commands/{command_id}",
        "/api/responsibilities/v1/snapshot",
        "/api/responsibilities/v1/inbox",
        "/api/responsibilities/v1/responsibilities/{id}",
        "/api/responsibilities/v1/responsibilities/{id}/planning-handoff",
        "/api/responsibilities/v1/responsibilities/{id}/accounting",
        "/api/responsibilities/v1/responsibilities/{id}/effects",
        "/api/responsibilities/v1/responsibilities/{id}/effects/{intent_id}",
        "/api/responsibilities/v1/responsibilities/{id}/effect-commands",
        "/api/responsibilities/v1/responsibilities/{id}/effect-commands/{command_id}",
        "/api/responsibilities/v1/events",
        "/api/sessions",
        "/api/system/runtime",
        "/files/attachments/{session_id}/{attachment_id}/{filename:path}",
        "/files/outputs/{output_path:path}",
        "/ws",
        "/ws/books",
    }
    assert required <= paths

    retired_prefixes = (
        "/api/v1",
        "/api/attachments",
        "/api/book",
        "/api/chat",
        "/api/co_writer",
        "/api/knowledge",
        "/api/learning",
        "/api/notebook",
        "/api/outputs",
    )
    assert not {
        path
        for path in paths
        if any(path == prefix or path.startswith(prefix + "/") for prefix in retired_prefixes)
    }
    assert "/api/system/runtime-topology" not in paths
    # The planner-worker listener is a separate loopback app, never public.
    assert not {path for path in paths if path.startswith("/aven-handoff")}
    assert not {path for path in paths if path.startswith("/aven-effects")}


class _Coordinator:
    def __init__(self, healthy: bool) -> None:
        self.healthy = healthy

    async def health(self) -> bool:
        return self.healthy


@pytest.mark.asyncio
async def test_health_endpoints_distinguish_liveness_and_readiness() -> None:
    assert await health_live() == {"status": "alive"}
    state = SimpleNamespace(ready=False)
    request = SimpleNamespace(app=SimpleNamespace(state=state))

    not_started = await health_ready(request)
    assert not_started.status_code == 503

    state.ready = True
    state.application_container = SimpleNamespace(coordinator=_Coordinator(False))
    unavailable = await health_ready(request)
    assert unavailable.status_code == 503

    state.application_container.coordinator = _Coordinator(True)
    assert await health_ready(request) == {"status": "ready"}
