"""Public planning-handoff read over real native auth, on version 1 and 2 stores."""

import base64
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
import json
from uuid import uuid4

import pytest
import pytest_asyncio

from tests.responsibility.conftest import handoff_registration
from tests.responsibility.test_handoff_ledger import envelope
from tests.responsibility.test_handoff_owner import Clock
from tests.responsibility.test_http import error, evaluation_http
from tests.responsibility.test_owner import admit


@asynccontextmanager
async def handoff_http(tmp_path, write_marker, write_registration, monkeypatch):
    """test_http's surface with a registration written beside the marker."""

    def marker_and_registration(uids):
        marker = write_marker(uids)
        write_registration(marker, handoff_registration(json.loads(marker.read_text())))
        return marker

    async with evaluation_http(tmp_path, marker_and_registration, monkeypatch) as surface:
        surface.owner._monotonic = surface.clock = Clock()
        yield surface


def qualified(require_qualified_storage):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))


@pytest_asyncio.fixture(name="surface")
async def handoff_surface(
    tmp_path, write_marker, write_registration, monkeypatch, require_qualified_storage
):
    qualified(require_qualified_storage)
    async with handoff_http(tmp_path, write_marker, write_registration, monkeypatch) as surface:
        yield surface


async def admitted(surface):
    response = await surface.client.post("commands", json=admit().model_dump(mode="json"))
    assert response.status_code == 200, response.text
    return response.json()["record"]


def handoff_path(rid):
    return f"responsibilities/{rid}/planning-handoff"


async def claimed(surface, rid):
    """Claim the parent's assignment through the owner worker port."""
    from deeptutor.services.responsibility.handoff_models import WorkerProof

    view = (await surface.client.get(handoff_path(rid))).json()
    aid = view["assignments"][0]["assignment_id"]
    hello = await surface.owner.worker_hello("w_alpha")
    proof = WorkerProof(
        worker_id="w_alpha",
        instance_id=hello.instance_id,
        owner_incarnation=hello.owner_incarnation,
        sequence=1,
    )
    result = await surface.owner.worker_command(proof, envelope("claim", aid))
    assert result.outcome == "applied", result
    return aid, result


@pytest.mark.asyncio
async def test_planning_handoff_returns_parent_cut_and_assignments(surface):
    from deeptutor.services.responsibility.handoff_models import PlanningHandoffView

    c = surface.client
    record = await admitted(surface)
    rid = record["responsibility_id"]
    response = await c.get(handoff_path(rid))
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    view = response.json()
    PlanningHandoffView.model_validate(view)
    detail = (await c.get("responsibilities/" + rid)).json()["record"]
    assert view["responsibility_id"] == rid
    assert view["parent"] == {
        key: detail[key]
        for key in (
            "state",
            "blocker",
            "record_version",
            "scope_version",
            "control_version",
            "last_seq",
        )
    }
    assert (view["synthetic_exercise"], view["plan_adopted"], view["min_read_interval_ms"]) == (
        True,
        False,
        2000,
    )
    (assignment,) = view["assignments"]
    assert (assignment["status"], assignment["ownership"], assignment["scope_version"]) == (
        "queued",
        "absent",
        1,
    )
    assert view["handoff_version"] == assignment["handoff_version"] >= 1
    aid, _ = await claimed(surface, rid)
    after = (await c.get(handoff_path(rid))).json()
    current = after["assignments"][0]
    assert (current["assignment_id"], current["status"], current["ownership"]) == (
        aid,
        "active",
        "active",
    )
    assert current["holder_worker_id"] == "w_alpha" and current["attempts"][0]["status"] == "open"
    assert after["handoff_version"] > view["handoff_version"]
    # The parent is unchanged by the handoff.
    assert after["parent"] == view["parent"]
    assert (await c.get("responsibilities/" + rid)).json()["record"] == detail
    error(await c.get(handoff_path("not-a-uuid")), 422, "not_applied")
    assert error(await c.get(handoff_path(str(uuid4()))), 404, "not_applied") == "not_found"


@pytest.mark.asyncio
async def test_planning_handoff_v1_store_is_handoff_unsupported(
    tmp_path, write_marker, monkeypatch, require_qualified_storage
):
    qualified(require_qualified_storage)
    async with evaluation_http(tmp_path, write_marker, monkeypatch) as surface:
        assert not surface.owner.handoff_enabled
        record = await admitted(surface)
        response = await surface.client.get(handoff_path(record["responsibility_id"]))
        assert error(response, 404, "not_applied") == "handoff_unsupported"
        # Every existing route still answers as before.
        assert (
            await surface.client.get("responsibilities/" + record["responsibility_id"])
        ).status_code == 200


@pytest.mark.asyncio
async def test_second_user_cannot_read_handoff_view(surface):
    c = surface.client
    rid = (await admitted(surface))["responsibility_id"]
    await claimed(surface, rid)
    other = surface.headers[1]
    denied = await c.get(handoff_path(rid), headers=other)
    detail = await c.get("responsibilities/" + rid, headers=other)
    assert error(denied, 404, "not_applied") == "not_found"
    assert (denied.status_code, denied.json()) == (detail.status_code, detail.json())
    assert rid not in denied.text and "w_alpha" not in denied.text
    # Unauthenticated and invalid tokens are refused exactly as for detail.
    for headers in ({"Authorization": ""}, {"Authorization": "Bearer expired"}):
        c.headers.pop("authorization", None)
        refused = await c.get(handoff_path(rid), headers=headers)
        reference = await c.get("responsibilities/" + rid, headers=headers)
        assert error(refused, 401, "not_applied") == "authentication_required"
        assert (refused.status_code, refused.json()) == (reference.status_code, reference.json())


@pytest.mark.asyncio
async def test_handoff_view_shows_expired_before_closure_without_write(surface, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    c = surface.client
    rid = (await admitted(surface))["responsibility_id"]
    await claimed(surface, rid)
    # Suspend the sweep's write so the read shows the lapse before any closure.
    monkeypatch.setattr(SQLiteLedger, "sweep_expired", lambda self, *a, **k: frozenset())
    surface.clock.offset += 31
    before = surface.owner._ledger._connection.total_changes
    first = (await c.get(handoff_path(rid))).json()
    second = (await c.get(handoff_path(rid))).json()
    assert surface.owner._ledger._connection.total_changes == before
    for view in (first, second):
        current = view["assignments"][0]
        assert (current["status"], current["ownership"]) == ("active", "expired")
        assert (
            current["attempts"][0]["status"] == "open"
            and current["attempts"][0]["close_basis"] is None
        )
    assert first["handoff_version"] == second["handoff_version"]


@pytest.mark.asyncio
async def test_handoff_view_unknown_after_window_closes(surface, monkeypatch):
    from deeptutor.services.responsibility import config

    c = surface.client
    rid = (await admitted(surface))["responsibility_id"]
    await claimed(surface, rid)
    assert (await c.get(handoff_path(rid))).json()["assignments"][0]["ownership"] == "active"
    expires = datetime.fromisoformat(surface.owner.profile.authority.evaluation_expires_at)

    class Later(datetime):
        @classmethod
        def now(cls, tz=None):
            return expires + timedelta(minutes=1)

    monkeypatch.setattr(config, "datetime", Later)
    assert (await c.get("availability")).json()["read_only"] is True
    before = surface.owner._ledger._connection.total_changes
    view = (await c.get(handoff_path(rid))).json()
    assert surface.owner._ledger._connection.total_changes == before
    current = view["assignments"][0]
    assert (current["status"], current["ownership"]) == ("active", "unknown")
    assert current["attempts"][0]["status"] == "open"


@pytest.mark.asyncio
async def test_reviewed_context_applies_to_handoff_read(surface):
    c = surface.client
    rid = (await admitted(surface))["responsibility_id"]
    context = (await c.get("availability")).json()
    fields = [
        1,
        context["principal_id"],
        context["workspace_id"],
        context["instance_id"],
        context["store_epoch"],
    ]

    def encode(values):
        data = json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode()
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    header = "X-Responsibility-Context"
    plain = (await c.get(handoff_path(rid))).json()
    reviewed = await c.get(handoff_path(rid), headers={header: encode(fields)})
    assert reviewed.status_code == 200
    assert {**reviewed.json(), "observed_at": None} == {**plain, "observed_at": None}
    for supplied in (
        [(header, encode([*fields[:4], str(uuid4())]))],
        [(header, "")],
        [(header, encode(fields)), (header, encode(fields))],
    ):
        refused = await c.get(handoff_path(rid), headers=supplied)
        reference = await c.get("responsibilities/" + rid, headers=supplied)
        assert error(refused, 403, "not_applied") == "scope_denied"
        assert refused.json() == reference.json()
    parameters = surface.app.openapi()["paths"][
        "/api/responsibilities/v1/responsibilities/{id}/planning-handoff"
    ]["get"]["parameters"]
    assert "X-Responsibility-Context" in {p["name"] for p in parameters}
