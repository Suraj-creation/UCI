"""Suspend actual ASGI delivery to inspect the detached stream and disconnects."""

import asyncio
import base64
from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta
import json
import sqlite3
from urllib.parse import urlencode
from uuid import uuid4

import pytest

from tests.responsibility.test_http import PREFIX, error, lifecycle_http_fixture  # noqa: F401
from tests.responsibility.test_owner import admit


class Connection:
    def __init__(self, *, fail_send=False):
        self.out = asyncio.Queue()
        self.release = asyncio.Event()
        self.disconnect = asyncio.Event()
        self.receiving = False
        self.fail_send = fail_send

    async def receive(self):
        assert not self.receiving, "two concurrent consumers of ASGI receive"
        self.receiving = True
        try:
            await self.disconnect.wait()
            return {"type": "http.disconnect"}
        finally:
            self.receiving = False

    async def send(self, message):
        await self.out.put(message)
        if message.get("body"):
            if self.fail_send:
                raise BrokenPipeError("stream peer lost")
            await self.release.wait()
            self.release.clear()

    async def next(self):
        return await asyncio.wait_for(self.out.get(), 5)


@asynccontextmanager
async def stream(s, cursor, *, header=None, spec="2.3", fail_send=False):
    path = PREFIX + "/events"
    headers = {**s.headers[0]}
    if header is not None:
        headers["Last-Event-ID"] = header
    scope = dict(
        type="http",
        http_version="1.1",
        method="GET",
        scheme="http",
        path=path,
        raw_path=path.encode(),
        root_path="",
        query_string=urlencode({"cursor": cursor}).encode(),
        asgi={"version": "3.0", "spec_version": spec},
        headers=[(k.lower().encode(), v.encode()) for k, v in headers.items()],
        client=("127.0.0.1", 5555),
        server=("test", 80),
    )
    wire = Connection(fail_send=fail_send)
    task = asyncio.create_task(s.app(scope, wire.receive, wire.send))
    wire.task = task
    try:
        wire.start = await wire.next()
        yield wire
    finally:
        wire.disconnect.set()
        wire.release.set()
        try:
            await asyncio.wait_for(task, 2)
        finally:
            task.cancel()


async def admit_one(surface):
    return (await surface.client.post("commands", json=admit().model_dump(mode="json"))).json()


@pytest.mark.asyncio
async def test_idle_transport_pulse_does_not_advance_the_cursor():
    from deeptutor.api.routers.responsibilities import _event_frames
    from deeptutor.services.responsibility.models import ChangeBatch

    class Idle:
        async def batches(self, owner, first):
            yield None

    first = ChangeBatch(events=(), next_cursor="unused", head_seq=0, has_more=False)
    chunks = [frame async for frame in _event_frames(None, Idle(), first)]
    assert chunks == [
        ": connected\n\n",
        ": heartbeat\n\nevent: stream_heartbeat\ndata: {}\n\n",
    ]


@pytest.mark.asyncio
async def test_stream_query_header_cursor_precedence(surface):
    snap = (await surface.client.get("snapshot")).json()
    first = await admit_one(surface)
    second = await admit_one(surface)
    async with stream(surface, snap["cursor"], header=first["cursor"]) as wire:
        assert wire.start["status"] == 200
        headers = dict(wire.start["headers"])
        assert headers[b"cache-control"] == b"no-store, no-transform"
        assert (
            headers[b"content-encoding"] == b"identity" and headers[b"x-accel-buffering"] == b"no"
        )
        assert headers[b"content-type"].startswith(b"text/event-stream")
        event = (await wire.next())["body"].decode()
        assert f"id: {second['cursor']}\n" in event and "event: responsibility_changed\n" in event
        payload = json.loads(
            next(line[6:] for line in event.splitlines() if line.startswith("data: "))
        )
        assert payload["seq"] == 2 and payload["record"] == second["record"]
        assert payload["command_id"] == second["command_id"]
    response = await surface.client.get(
        "events", params={"cursor": second["cursor"]}, headers={"Last-Event-ID": first["cursor"]}
    )
    assert error(response, 409, "not_applied") == "snapshot_required"


@pytest.mark.asyncio
async def test_wrong_scope_epoch_ahead_or_malformed_cursor_requires_read_only_repair(surface):
    snap = (await surface.client.get("snapshot")).json()
    data = json.loads(base64.urlsafe_b64decode(snap["cursor"] + "==="))
    for patch, status in [
        ({"account_id": surface.users[1].id}, 403),
        ({"store_epoch": str(uuid4())}, 409),
        ({"seq": 9}, 409),
    ]:
        raw = json.dumps({**data, **patch}, sort_keys=True, separators=(",", ":")).encode()
        value = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        error(await surface.client.get("events", params={"cursor": value}), status, "not_applied")
    for query, header in [("?", snap["cursor"]), (snap["cursor"], "!"), (snap["cursor"], "")]:
        error(
            await surface.client.get(
                "events", params={"cursor": query}, headers={"Last-Event-ID": header}
            ),
            409,
            "not_applied",
        )
    assert (await surface.client.get("snapshot")).json() == snap


@pytest.mark.asyncio
async def test_retained_event_hole_is_unavailable(surface):
    snap = (await surface.client.get("snapshot")).json()
    await admit_one(surface)
    await admit_one(surface)
    with closing(sqlite3.connect(surface.db, isolation_level=None)) as db:
        db.execute("DROP TRIGGER changes_no_delete")
        db.execute("DELETE FROM changes WHERE seq=1")
    assert (
        error(
            await surface.client.get("events", params={"cursor": snap["cursor"]}),
            503,
            "not_applied",
        )
        == "storage_integrity_unavailable"
    )


@pytest.mark.asyncio
async def test_sse_yield_holds_no_g_db_or_activity_lease(surface):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.responsibility.arbitration import CONTROL
    from deeptutor.services.workspace.activity import data_activity

    snap = (await surface.client.get("snapshot")).json()
    await admit_one(surface)
    async with stream(surface, snap["cursor"]) as wire:
        assert b"event: responsibility_changed" in (await wire.next())["body"]
        with (
            CONTROL.source_update(blocking=False),
            user_context(surface.users[0]),
            data_activity(exclusive=True),
        ):
            with closing(sqlite3.connect(surface.db, timeout=0)) as db:
                assert db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] == 0
        assert (await admit_one(surface))["last_seq"] == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("access_cut", ["grant_revoke", "profile_out_of_window"])
async def test_permission_expiry_or_revoke_stops_next_batch(surface, access_cut):
    from deeptutor.multi_user import grants

    snap = (await surface.client.get("snapshot")).json()
    await admit_one(surface)
    async with stream(surface, snap["cursor"]) as wire:
        assert b"responsibility_changed" in (await wire.next())["body"]
        await admit_one(surface)
        uid = surface.users[0].id
        if access_cut == "grant_revoke":
            grants.save_grant(uid, grants.learner_grant(uid))
        else:
            # Stage an actual out-of-window marker while its previous authorized
            # batch is detached. The native clock/admission checks stay active.
            path = surface.db.with_name("evaluation.json")
            marker = json.loads(path.read_text())
            for key in ("issued_at", "evaluation_expires_at", "inspection_until"):
                marker[key] = (datetime.fromisoformat(marker[key]) - timedelta(hours=3)).isoformat()
            path.write_text(json.dumps(marker))
        wire.release.set()
        body = (await wire.next())["body"]
        assert body.startswith(b"event: access_lost\n")
        assert uid.encode() not in body and b"responsibility_changed" not in body
        wire.release.set()
        assert (await wire.next())["body"] == b""


@pytest.mark.asyncio
async def test_shutdown_releases_subscription_with_backpressured_send(surface):
    snap = (await surface.client.get("snapshot")).json()
    await admit_one(surface)
    async with stream(surface, snap["cursor"]) as wire:
        assert b"responsibility_changed" in (await wire.next())["body"]
        surface.app.state.responsibility_streams.close()
        # The previous body send remains suspended. A closing registry must
        # interrupt that network wait without waiting for the 5-minute limit.
        assert (await wire.next())["body"] == b""
    assert (await surface.client.get("snapshot")).json()["last_seq"] == 1


@pytest.mark.asyncio
async def test_stream_capacity_and_disconnect_cleanup_do_not_cancel_parent(surface):
    record = await admit_one(surface)
    cursor = record["cursor"]
    async with stream(surface, cursor) as first:
        assert first.start["status"] == 200
        async with stream(surface, cursor) as second:
            assert second.start["status"] == 200
            assert (
                error(
                    await surface.client.get("events", params={"cursor": cursor}),
                    503,
                    "not_applied",
                )
                == "stream_capacity"
            )
        async with stream(surface, cursor) as replacement:
            assert replacement.start["status"] == 200
    assert (await surface.client.get("snapshot")).json()["records"] == [record["record"]]


@pytest.mark.asyncio
@pytest.mark.parametrize("spec", ["2.3", "2.4"])
async def test_idle_disconnect_before_heartbeat_releases_capacity(surface, spec):
    snapshot = (await surface.client.get("snapshot")).json()
    cursor = snapshot["cursor"]
    async with stream(surface, cursor, spec=spec):
        async with stream(surface, cursor, spec=spec) as lost:
            assert (await lost.next())["body"] == b": connected\n\n"
            lost.disconnect.set()
            await asyncio.wait_for(asyncio.shield(lost.task), 1)
            assert lost.out.empty()
        async with stream(surface, cursor, spec=spec) as replacement:
            assert replacement.start["status"] == 200
    assert (await surface.client.get("snapshot")).json() == snapshot


@pytest.mark.asyncio
async def test_failed_sse_send_releases_capacity(surface):
    from starlette.requests import ClientDisconnect

    cursor = (await surface.client.get("snapshot")).json()["cursor"]
    record = await admit_one(surface)
    async with stream(surface, record["cursor"]) as live:
        assert live.start["status"] == 200
        with pytest.raises((BrokenPipeError, ClientDisconnect)):
            async with stream(surface, cursor, spec="2.4", fail_send=True) as gone:
                assert (await gone.next())["body"].startswith(b"event: responsibility_changed")
        async with stream(surface, record["cursor"]) as replacement:
            assert replacement.start["status"] == 200
    assert (await surface.client.get("snapshot")).json()["records"] == [record["record"]]


@pytest.mark.asyncio
async def test_no_queue_or_retry_op_can_issue_effect(surface):
    item = admit().model_dump(mode="json")
    for operation in ("retry", "execute", "queue", "complete", "claim"):
        item["command"]["operation"] = operation
        error(await surface.client.post("commands", json=item), 422, "not_applied")
    assert (await surface.client.get("snapshot")).json()["last_seq"] == 0
