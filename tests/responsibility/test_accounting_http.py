"""Public accounting read over real native auth, on level 1, 2 and 3 stores.

Level 3 stores are the only ones that answer; the read never names a payer,
another account or another responsibility, so a user sharing a payer learns
only that shared capacity is in use.
"""

import base64
from contextlib import asynccontextmanager
import json
from uuid import uuid4

import pytest
import pytest_asyncio

from tests.responsibility.conftest import accounting_file, handoff_registration
from tests.responsibility.test_accounting_ledger import w_checkpoint, w_env, w_release
from tests.responsibility.test_handoff_compat import store_writer
from tests.responsibility.test_handoff_http import qualified
from tests.responsibility.test_handoff_owner import Clock
from tests.responsibility.test_http import error, evaluation_http
from tests.responsibility.test_owner import admit

VIEW_KEYS = {
    "protocol_version",
    "responsibility_id",
    "observed_at",
    "synthetic_exercise",
    "parent",
    "accounting_revision",
    "units",
    "attempts",
    "waiting",
    "constraint",
    "uncertain_resolution",
}


@asynccontextmanager
async def accounting_http(
    tmp_path, write_marker, write_registration, write_accounting, monkeypatch
):
    """test_http's surface on a level 3 store: both users are members of one payer with one slot."""

    def marker_registration_and_accounting(uids):
        marker = write_marker(uids)
        values = json.loads(marker.read_text())
        registration = handoff_registration(values)
        write_registration(marker, registration)
        write_accounting(marker, accounting_file(values, registration))
        return marker

    async with evaluation_http(
        tmp_path, marker_registration_and_accounting, monkeypatch
    ) as surface:
        surface.owner._monotonic = surface.clock = Clock()
        yield surface


@pytest_asyncio.fixture(name="surface")
async def level3_surface(
    tmp_path,
    write_marker,
    write_registration,
    write_accounting,
    monkeypatch,
    require_qualified_storage,
):
    qualified(require_qualified_storage)
    async with accounting_http(
        tmp_path, write_marker, write_registration, write_accounting, monkeypatch
    ) as surface:
        assert surface.owner.accounting_enabled
        yield surface


def accounting_path(rid):
    return f"responsibilities/{rid}/accounting"


async def admitted(surface, user=0):
    response = await surface.client.post(
        "commands", json=admit().model_dump(mode="json"), headers=surface.headers[user]
    )
    assert response.status_code == 200, response.text
    rid = response.json()["record"]["responsibility_id"]
    handoff = (
        await surface.client.get(
            f"responsibilities/{rid}/planning-handoff", headers=surface.headers[user]
        )
    ).json()
    return rid, handoff["assignments"][0]["assignment_id"]


async def worker(surface):
    from deeptutor.services.responsibility.handoff_models import WorkerProof

    hello = await surface.owner.worker_hello("w_alpha")
    return WorkerProof(
        worker_id="w_alpha",
        instance_id=hello.instance_id,
        owner_incarnation=hello.owner_incarnation,
        sequence=1,
    )


async def claimed(surface, proof, aid):
    result = await surface.owner.worker_command(proof, w_env("claim", aid))
    assert (result.outcome, result.reason) == ("applied", "claimed"), result
    return result


@pytest.mark.asyncio
async def test_second_user_cannot_read_another_users_accounting(surface):
    from deeptutor.services.responsibility.accounting_models import ResponsibilityAccountingView

    c = surface.client
    rid, aid = await admitted(surface)
    proof = await worker(surface)
    first = await claimed(surface, proof, aid)
    await surface.owner.worker_command(proof, w_checkpoint(aid, 1, first.fence, 1, 1))
    response = await c.get(accounting_path(rid))
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    view = response.json()
    ResponsibilityAccountingView.model_validate(view)
    detail = (await c.get("responsibilities/" + rid)).json()["record"]
    assert set(view) == VIEW_KEYS and view["responsibility_id"] == rid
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
    units = {unit["unit"]: unit for unit in view["units"]}
    assert (units["attempts"]["in_use_now"], units["fixture_units"]["in_use_now"]) == (1, 16)
    assert [(a["attempt_no"], a["state"]) for a in view["attempts"]] == [(1, "open")]
    # Never writes: a second read changes nothing but its own timestamp.
    before = surface.owner._ledger._connection.total_changes
    assert {**(await c.get(accounting_path(rid))).json(), "observed_at": None} == {
        **view,
        "observed_at": None,
    }
    assert surface.owner._ledger._connection.total_changes == before

    other = surface.headers[1]
    denied = await c.get(accounting_path(rid), headers=other)
    reference = await c.get("responsibilities/" + rid, headers=other)
    assert error(denied, 404, "not_applied") == "not_found"
    assert (denied.status_code, denied.json()) == (reference.status_code, reference.json())
    assert rid not in denied.text and aid not in denied.text and "w_alpha" not in denied.text
    # Unauthenticated and invalid tokens are refused exactly as for detail.
    for headers in ({"Authorization": ""}, {"Authorization": "Bearer expired"}):
        c.headers.pop("authorization", None)
        refused = await c.get(accounting_path(rid), headers=headers)
        same = await c.get("responsibilities/" + rid, headers=headers)
        assert error(refused, 401, "not_applied") == "authentication_required"
        assert (refused.status_code, refused.json()) == (same.status_code, same.json())
    # The reviewed-context header is a deny-only equality check, as for detail.
    c.headers.update(surface.headers[0])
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
    reviewed = await c.get(accounting_path(rid), headers={header: encode(fields)})
    assert reviewed.status_code == 200 and {**reviewed.json(), "observed_at": None} == {
        **view,
        "observed_at": None,
    }
    for supplied in (
        [(header, encode([*fields[:4], str(uuid4())]))],
        [(header, "")],
        [(header, encode(fields)), (header, encode(fields))],
    ):
        refused = await c.get(accounting_path(rid), headers=supplied)
        same = await c.get("responsibilities/" + rid, headers=supplied)
        assert error(refused, 403, "not_applied") == "scope_denied"
        assert refused.json() == same.json()
    path = "/api/responsibilities/v1/responsibilities/{id}/accounting"
    operation = surface.app.openapi()["paths"][path]["get"]
    assert operation["operationId"] == "responsibility_v1_accounting_get"
    assert header in {p["name"] for p in operation["parameters"]}
    error(await c.get(accounting_path("not-a-uuid")), 422, "not_applied")
    assert error(await c.get(accounting_path(str(uuid4()))), 404, "not_applied") == "not_found"


@pytest.mark.asyncio
async def test_shared_contention_exposes_only_the_permitted_contention_fact(surface):
    c, other = surface.client, surface.headers[1]
    alice, a_aid = await admitted(surface, 0)
    bob, b_aid = await admitted(surface, 1)
    proof = await worker(surface)

    async def bob_view():
        response = await c.get(accounting_path(bob), headers=other)
        assert response.status_code == 200, response.text
        return response

    idle = (await bob_view()).json()
    assert (idle["waiting"], idle["constraint"]) == ([], None)
    # Alice's work takes the payer's only slot; Bob learns only that shared capacity is in use.
    held = await claimed(surface, proof, a_aid)
    await surface.owner.worker_command(proof, w_checkpoint(a_aid, 1, held.fence, 1, 1))
    blocked = await bob_view()
    view = blocked.json()
    assert set(view) == VIEW_KEYS
    assert (view["waiting"], view["constraint"]) == (["shared_capacity_in_use"], "shared")
    assert view["responsibility_id"] == bob and view["attempts"] == []
    assert all(
        (u["used"], u["in_use_now"], u["uncertain"], u["overrun"]) == (0, 0, 0, 0)
        for u in view["units"]
    )
    assert [u["remaining"] for u in view["units"]] == [u["remaining"] for u in idle["units"]]
    # Nothing but the permitted fact: no payer, no account, no worker, no other parent or attempt.
    for forbidden in ("p_shared", "payer", alice, a_aid, "w_alpha", surface.users[0].id):
        assert forbidden not in blocked.text, forbidden
    names = key_names(view)
    assert not [key for key in names if "payer" in key or "worker" in key or "member" in key]
    assert "account_id" not in names
    # Bob's claim is refused with the same collapsed reason; nothing more about Alice is learned.
    refusal = await surface.owner.worker_command(proof, w_env("claim", b_aid))
    assert (refusal.outcome, refusal.reason) == ("rejected", "payer_open_attempts_in_use")
    # Alice finishes: the signal clears, and her usage is still not Bob's.
    released = await surface.owner.worker_command(proof, w_release(a_aid, 1, held.fence, 1))
    assert released.reason == "released"
    cleared = (await bob_view()).json()
    assert (cleared["waiting"], cleared["constraint"]) == ([], None)
    assert [u["used"] for u in cleared["units"]] == [0, 0, 0]
    own = (await c.get(accounting_path(alice))).json()
    assert [u["used"] for u in own["units"]][2] == 1


def key_names(value):
    """Every key name in a decoded body."""
    if isinstance(value, dict):
        return [name for key, item in value.items() for name in (key, *key_names(item))]
    if isinstance(value, list):
        return [name for item in value for name in key_names(item)]
    return []


@pytest.mark.asyncio
async def test_accounting_read_on_level2_store_is_unsupported(
    tmp_path, monkeypatch, require_qualified_storage
):
    qualified(require_qualified_storage)
    for name, handoff in (("v2", True), ("v1", False)):
        home = tmp_path / name
        home.mkdir()
        async with evaluation_http(
            home, store_writer(home, handoff=handoff), monkeypatch
        ) as surface:
            assert surface.owner.handoff_enabled is handoff and not surface.owner.accounting_enabled
            admitted_ = await surface.client.post("commands", json=admit().model_dump(mode="json"))
            rid = admitted_.json()["record"]["responsibility_id"]
            response = await surface.client.get(accounting_path(rid))
            assert error(response, 404, "not_applied") == "accounting_unsupported"
            # The store-level fact does not depend on who asks or whether the id exists.
            for path, headers in (
                (accounting_path(rid), surface.headers[1]),
                (accounting_path(str(uuid4())), None),
            ):
                reply = await surface.client.get(path, **({"headers": headers} if headers else {}))
                assert error(reply, 404, "not_applied") == "accounting_unsupported"
            # Every existing read answers as before.
            assert (await surface.client.get("responsibilities/" + rid)).status_code == 200
            expected = 200 if handoff else 404
            assert (
                await surface.client.get(f"responsibilities/{rid}/planning-handoff")
            ).status_code == expected
