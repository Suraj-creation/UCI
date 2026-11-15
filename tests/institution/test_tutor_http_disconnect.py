"""Exercise the real SSE route's ASGI disconnect cleanup without a live provider."""

import asyncio
from contextlib import contextmanager
import threading
from types import SimpleNamespace

import pytest
from starlette.requests import ClientDisconnect

from deeptutor.api.routers import institution_conversations as routes
from deeptutor.institution import tutor, usage
from deeptutor.institution.org import OrganizationRepository

from .test_tutor_stream_lifecycle import stream_env  # noqa: F401


@pytest.fixture
def http_stream(monkeypatch, stream_env):  # noqa: F811
    class Engine:
        @contextmanager
        def connect(self):
            yield object()

    runtime = SimpleNamespace(engine=Engine(), settings=object(), tenant_id="tenant")
    monkeypatch.setattr(routes, "get_runtime", lambda: runtime)
    monkeypatch.setattr(routes, "store_for", lambda *_: stream_env.store)
    monkeypatch.setattr(OrganizationRepository, "get", lambda *_: {"display_name": "Test institution"})
    monkeypatch.setattr(tutor, "prepare", lambda *_args, **_kwargs: stream_env.prepared)
    source = tutor.stream(runtime.engine, stream_env.prepared)
    monkeypatch.setattr(tutor, "stream", lambda *_: source)
    auth = SimpleNamespace(principal=stream_env.prepared.ctx.principal,
                           person={"primary_email": "learner@example.org"})
    return stream_env, source, auth


@pytest.mark.asyncio
@pytest.mark.parametrize("disconnect_at", ["start", "delta"])
@pytest.mark.parametrize("spec_version", ["2.0", "2.4"])
async def test_asgi_disconnect_terminalizes_the_prepared_turn(http_stream, disconnect_at, spec_version):
    env, source, auth = http_stream
    response = await routes.tutor_turn(routes.TutorTurnBody(content="Explain."),
                                      cohort=(auth, env.prepared.ref))

    disconnected = asyncio.Event()

    async def receive():
        await disconnected.wait()
        return {"type": "http.disconnect"}

    async def send(message):
        if (disconnect_at == "start" and message["type"] == "http.response.start") or (
            disconnect_at == "delta" and message["type"] == "http.response.body"
            and message.get("body", b"").startswith(b"event: delta")
        ):
            if spec_version == "2.4":
                raise OSError("test client disconnected")
            disconnected.set()
            await asyncio.Event().wait()

    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": spec_version},
             "method": "POST", "path": "/api/inst/tutor/turns", "headers": []}
    try:
        if spec_version == "2.4":
            with pytest.raises(ClientDisconnect):
                await response(scope, receive, send)
        else:
            await response(scope, receive, send)
        assert env.store.status == "cancelled"
        assert usage.ledger("tenant").running == 0
        if disconnect_at == "delta":
            assert env.closed
            assert len(env.sink.rows) == 1
        else:
            assert env.calls == 0
            assert env.sink.rows == []
    finally:
        source.close()


@pytest.mark.asyncio
async def test_disconnect_cleanup_is_bounded_even_if_iterator_close_blocks(http_stream, monkeypatch):
    env, source, auth = http_stream
    started, release, finished = threading.Event(), threading.Event(), threading.Event()

    class SlowClose:
        def __iter__(self):
            return self

        def __next__(self):
            return next(source)

        def close(self):
            started.set()
            try:
                release.wait(5)
                source.close()
            finally:
                finished.set()

    monkeypatch.setattr(tutor, "stream", lambda *_: SlowClose())
    response = await routes.tutor_turn(routes.TutorTurnBody(content="Explain."),
                                      cohort=(auth, env.prepared.ref))
    response.cleanup_timeout_seconds = 0.02

    async def receive():
        return {"type": "http.disconnect"}

    async def send(_):
        raise OSError("test client disconnected")

    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
             "method": "POST", "path": "/api/inst/tutor/turns", "headers": []}
    try:
        with pytest.raises(ClientDisconnect):
            await asyncio.wait_for(response(scope, receive, send), timeout=2)
        assert started.is_set()
        assert env.store.status == "cancelled"
    finally:
        release.set()
        if started.is_set():
            assert await asyncio.to_thread(finished.wait, 2)
        source.close()


@pytest.mark.asyncio
async def test_disconnect_does_not_wait_for_the_next_provider_chunk(http_stream, monkeypatch):
    env, source, auth = http_stream
    blocked, release = threading.Event(), threading.Event()
    advanced, drained = threading.Event(), threading.Event()

    def provider(_):
        yield "First delta"
        blocked.set()
        assert release.wait(5), "the test never released the provider"
        yield "Later delta"

    class TrackedSource:
        def __iter__(self):
            return self

        def __next__(self):
            try:
                return next(source)
            finally:
                if blocked.is_set():
                    advanced.set()

        def close(self):
            source.close()
            drained.set()

    tracked = TrackedSource()
    monkeypatch.setattr(tutor, "CLIENT_FACTORY", [lambda _: SimpleNamespace(stream=provider)])
    monkeypatch.setattr(tutor, "stream", lambda *_: tracked)
    response = await routes.tutor_turn(routes.TutorTurnBody(content="Explain."),
                                      cohort=(auth, env.prepared.ref))

    async def receive():
        assert await asyncio.to_thread(blocked.wait, 2)
        return {"type": "http.disconnect"}

    async def send(_):
        pass

    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.0"},
             "method": "POST", "path": "/api/inst/tutor/turns", "headers": []}
    try:
        await asyncio.wait_for(response(scope, receive, send), timeout=2)
        assert env.store.status == "cancelled"
        # Keep the slot while the provider's bounded request is still alive.
        assert usage.ledger("tenant").running == 1
        release.set()
        assert await asyncio.to_thread(drained.wait, 2)
        assert usage.ledger("tenant").running == 0
        assert len(env.sink.rows) == 1
    finally:
        release.set()
        if blocked.is_set():
            await asyncio.to_thread(advanced.wait, 2)
        if not drained.is_set():
            tracked.close()
