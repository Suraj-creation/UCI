"""API surface tests for /api/capabilities/registered.

The endpoint exists so a page can ask whether the capability it is about to
send actually exists here (#963): Whisper ships its pages in this repository
but its ``whisper_visitor`` / ``whisper_trainee`` capability comes from an
out-of-tree plugin, and a stock install used to offer the room anyway.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event, Timer

import pytest

try:
    from fastapi import FastAPI, WebSocket
    from fastapi.testclient import TestClient
except Exception:  # pragma: no cover
    FastAPI = None
    TestClient = None

pytestmark = pytest.mark.skipif(
    FastAPI is None or TestClient is None, reason="fastapi not installed"
)


@pytest.fixture
def client() -> TestClient:
    from deeptutor.api.routers import capabilities

    app = FastAPI()
    app.include_router(capabilities.router, prefix="/api/capabilities")
    return TestClient(app)


def test_registered_lists_the_builtin_capabilities(client) -> None:
    """The backend-owned descriptors are sorted and complete."""
    from deeptutor.runtime.bootstrap.builtin_capabilities import BUILTIN_CAPABILITY_CLASSES

    body = client.get("/api/capabilities/registered").json()
    descriptors = body["capabilities"]
    names = [item["id"] for item in descriptors]

    assert names == sorted(names)
    assert set(BUILTIN_CAPABILITY_CLASSES) <= set(names)
    assert "mastery_path" in names
    assert all(
        set(item) == {"id", "kind", "available", "manifest", "config_schema"}
        for item in descriptors
    )
    assert all(item["available"] is True for item in descriptors)


def test_a_stock_install_reports_whisper_missing(client) -> None:
    """#963: without the psych-academy plugin the seats are not startable.

    The page gates its entry on exactly this answer, so if Whisper ever moves
    in-tree this test failing is the signal to drop the gate — not to loosen
    the assertion.
    """
    descriptors = client.get("/api/capabilities/registered").json()["capabilities"]
    names = [item["id"] for item in descriptors]

    assert "whisper_visitor" not in names
    assert "whisper_trainee" not in names


def test_plugin_capabilities_are_reported(client, monkeypatch) -> None:
    """A registered plugin capability is visible, which is what un-gates a page."""
    from deeptutor.runtime.registry import capability_registry as registry_module

    registry = registry_module.get_capability_registry()
    original = registry.get_manifests
    monkeypatch.setattr(
        registry,
        "get_manifests",
        lambda: [
            *original(),
            {
                "name": "whisper_visitor",
                "kind": "turn",
                "description": "Practice room",
                "request_schema": {"type": "object"},
            },
        ],
    )

    descriptors = client.get("/api/capabilities/registered").json()["capabilities"]
    names = [item["id"] for item in descriptors]

    assert "whisper_visitor" in names
    descriptor = next(item for item in descriptors if item["id"] == "whisper_visitor")
    assert descriptor["config_schema"] == {"type": "object"}


def test_slow_capability_discovery_does_not_block_websocket_accept(monkeypatch) -> None:
    """Plugin filesystem discovery must not starve unrelated turn connections."""
    from deeptutor.api.routers import capabilities
    from deeptutor.runtime.registry import capability_registry as registry_module

    entered = Event()
    released = Event()

    def slow_manifests():
        entered.set()
        # A watchdog makes the broken event-loop-blocking implementation finish.
        assert released.wait(10), "discovery was not released"
        return []

    monkeypatch.setattr(
        registry_module.get_capability_registry(), "get_manifests", slow_manifests
    )
    app = FastAPI()
    app.include_router(capabilities.router, prefix="/api/capabilities")

    @app.websocket("/ws")
    async def socket(ws: WebSocket) -> None:
        await ws.accept()
        await ws.send_json({"discovery_pending": not released.is_set()})
        await ws.close()

    with TestClient(app) as client, ThreadPoolExecutor(max_workers=1) as requests:
        discovery = requests.submit(client.get, "/api/capabilities/registered")
        assert entered.wait(10), "capability discovery did not start"
        watchdog = Timer(3, released.set)
        watchdog.start()
        try:
            with client.websocket_connect("/ws") as ws:
                assert ws.receive_json() == {"discovery_pending": True}
        finally:
            released.set()
            watchdog.cancel()
        assert discovery.result(timeout=10).json() == {"capabilities": []}
