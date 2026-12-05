"""Native auth, original lookup, pause and restart against qualified level-5 storage."""

import base64
from contextlib import contextmanager
import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import io
import json
from uuid import uuid4

import pytest
import pytest_asyncio

from deeptutor.services.responsibility import config as responsibility_config
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.effects import canonical_json
from deeptutor.services.responsibility.handoff_models import WorkerProof
from deeptutor.services.responsibility.ledger import LedgerError, SQLiteLedger
from deeptutor.services.responsibility.owner import OwnerError, ResponsibilityOwner
from deeptutor.services.responsibility.u2_config import PARENT_ATTEMPTS_LIMIT, operator_values
from deeptutor.services.responsibility.u2_models import U2WorkerCheckpoint
from deeptutor.u2_fixture.identity import WORKER_STAGES
from deeptutor.u2_fixture.workload import evaluate_assignment
from tests.responsibility.conftest import accounting_file, effects_file, handoff_registration
from tests.responsibility.evaluation_app import private_file
from tests.responsibility.test_effects_http import command, cut
from tests.responsibility.test_handoff_http import qualified
from tests.responsibility.test_handoff_owner import Clock
from tests.responsibility.test_http import error, evaluation_http
from tests.responsibility.test_owner import admit


@pytest_asyncio.fixture
async def surface(
    tmp_path,
    write_marker,
    write_registration,
    write_accounting,
    write_effects,
    monkeypatch,
    require_qualified_storage,
    request,
):
    qualified(require_qualified_storage)

    def write(uids):
        path = write_marker(uids)
        marker = json.loads(path.read_text(encoding="utf-8"))
        registration = handoff_registration(marker, workers=("w_alpha", *WORKER_STAGES))
        registration["limits"]["registered_workers_max"] = 6
        accounting = accounting_file(marker, registration)
        accounting["parent"]["attempts"] = getattr(request, "param", PARENT_ATTEMPTS_LIMIT)
        accounting["payers"][0]["ceilings"]["open_attempts"] = 2
        effects = effects_file(marker, registration, accounting)
        effects["preparer_worker_ids"] = ["w_alpha"]
        write_registration(path, registration)
        write_accounting(path, accounting)
        write_effects(effects)
        directory = tmp_path / "data/system/aven-u2"
        directory.mkdir(mode=0o700)
        private_file(
            directory / "u2.json",
            operator_values(
                marker["store_id"],
                marker["instance_id"],
                sha256(canonical_json(effects)).hexdigest(),
            ),
        )
        return path

    async with evaluation_http(tmp_path, write, monkeypatch) as result:
        assert result.owner.effects_enabled, (await result.client.get("availability")).text
        result.clock = Clock()
        result.owner._monotonic = result.clock
        yield result


async def reviewed(client, headers=None):
    response = await client.get("availability", headers=headers)
    assert response.status_code == 200, response.text
    value = response.json()
    fields = [
        1,
        *(value[key] for key in ("principal_id", "workspace_id", "instance_id", "store_epoch")),
    ]
    encoded = base64.urlsafe_b64encode(canonical_json(fields)).rstrip(b"=").decode("ascii")
    return {**(headers or {}), "X-Responsibility-Context": encoded}


async def admitted(client, headers=None):
    item = admit().model_dump(mode="json")
    item["command"]["scope"].update(
        title="Python API learning resources",
        outcome="Compare three resources and make a study plan",
    )
    response = await client.post("commands", json=item, headers=headers)
    assert response.status_code == 200, response.text
    record = response.json()["record"]
    parent = "responsibilities/" + record["responsibility_id"]
    start = dict(
        command_id=str(uuid4()),
        expected_scope_version=record["scope_version"],
        expected_control_version=record["control_version"],
    )
    return record, parent, start


async def read(client, path, headers):
    response = await client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    return response.json()


async def specialist(owner, stage):
    worker_id = "w_u2-" + stage if stage != "planner" else "w_alpha"
    hello = await owner.worker_hello(worker_id)
    return WorkerProof(
        worker_id=worker_id,
        instance_id=hello.instance_id,
        owner_incarnation=hello.owner_incarnation,
        sequence=1,
    )


async def checkpoint(owner, holder, assignment, *, output=None):
    if output is None:
        output = evaluate_assignment(assignment["stage"], assignment["payload"])
    submission = U2WorkerCheckpoint(
        run_id=assignment["run_id"],
        attempt_no=assignment["attempt_no"],
        fence=assignment["fence"],
        output=output,
    )
    await owner.worker_u2_checkpoint(holder, submission)


async def finish_stages(owner, *stages):
    for stage in stages:
        holder = await specialist(owner, stage)
        assignment = await owner.worker_u2_claim(holder)
        if assignment is not None:
            await checkpoint(owner, holder, assignment)


async def control(client, record, operation, headers):
    response = await client.post(
        "commands",
        json=command(operation, responsibility_id=record["responsibility_id"], **cut(record)),
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["record"]


@pytest.mark.asyncio
async def test_restart_preserves_first_track_and_publishes_verified_owner_only_package(
    surface, tmp_path
):
    client = surface.client
    headers = await reviewed(client)
    record, parent, payload = await admitted(client)
    path = parent + "/u2"
    commands = path + "/commands"
    original_path = commands + "/" + payload["command_id"]
    assert (await read(client, path, headers))["status"] == "not_started"
    assert error(await client.get(path), 403, "not_applied") == "scope_denied"
    assert (
        error(await client.get(original_path, headers=headers), 503, "unknown")
        == "original_unresolved"
    )
    assert (
        error(
            await client.post(
                commands, headers=headers, content=b'{"command_id":1,"command_id":2}'
            ),
            422,
            "not_applied",
        )
        == "invalid_request"
    )
    response = await client.post(commands, headers=headers, json=payload)
    assert response.status_code == 200, response.text
    receipt = response.json()
    assert receipt == await read(client, original_path, headers)
    assert (await client.post(commands, headers=headers, json=payload)).json() == receipt
    assert (
        error(
            await client.post(
                commands, headers=headers, json={**payload, "expected_control_version": 99}
            ),
            409,
            "not_applied",
        )
        == "command_conflict"
    )
    assert (
        error(
            await client.post(
                commands, headers=headers, json={**payload, "command_id": str(uuid4())}
            ),
            409,
            "not_applied",
        )
        == "u2_already_started"
    )

    owner = surface.owner
    learner, accessor = await specialist(owner, "learning"), await specialist(owner, "access")
    learning = await owner.worker_u2_claim(learner)
    accessibility = await owner.worker_u2_claim(accessor)
    assert learning["run_id"] == accessibility["run_id"] == receipt["run_id"]
    assert learning["fence"] != accessibility["fence"]
    concurrent = await read(client, path, headers)
    assert {(attempt["stage"], attempt["status"]) for attempt in concurrent["attempts"]} == {
        ("learning", "running"),
        ("access", "running"),
    }
    reserved = (await read(client, parent + "/accounting", headers))["attribution"][-1]["units"]
    assert next(unit["reserved"] for unit in reserved if unit["unit"] == "execution_slots") == "2"
    synth = await specialist(owner, "synthesis")
    assert await owner.worker_u2_claim(synth) is None
    with pytest.raises(OwnerError, match="worker_credential_required"):
        await owner.worker_discover(learner)
    planner = await specialist(owner, "planner")
    with pytest.raises(OwnerError, match="worker_credential_required"):
        await owner.worker_u2_claim(planner)
    with pytest.raises(LedgerError, match="attempt_closed"):
        await checkpoint(owner, accessor, learning)
    with pytest.raises(LedgerError, match="invalid_request"):
        await checkpoint(owner, learner, learning, output=[])
    surface.clock.offset += 0.6
    assert await owner.worker_u2_claim(learner) == learning
    await checkpoint(owner, learner, learning)
    await checkpoint(owner, learner, learning)
    before = await read(client, path, headers)
    first, running = before["attempts"]
    assert (first["stage"], first["status"], running["stage"], running["status"]) == (
        "learning",
        "done",
        "access",
        "running",
    )
    assert first["checkpoint_sha256"] and not before["artifacts"]
    accounting = await read(client, parent + "/accounting", headers)
    active = accounting["attribution"][-1]
    assert active["source"] == "u2"
    assert {unit["unit"]: unit["reserved"] for unit in active["units"]} == dict(
        attempts="0", bytes="4096", fixture_units="0", execution_slots="1"
    )

    await surface.owner.close()
    container = surface.app.state.application_container
    replacement = ResponsibilityOwner(
        tmp_path,
        {"mode": "evaluation", "profile": "evaluation-v1"},
        workers=1,
        reload=False,
        native_enabled=container.responsibility_access.enabled,
        access=container.responsibility_access,
    )
    replacement._monotonic = surface.clock
    container.responsibility_owner = replacement
    try:
        await replacement.start()
        assert receipt == await read(client, original_path, headers)
        restarted = await read(client, path, headers)
        assert restarted["run_id"] == before["run_id"] and restarted["attempts"][0] == first
        assert restarted["attempts"][1]["reason"] == "owner_restart"
        with pytest.raises(OwnerError, match="stale_incarnation"):
            await checkpoint(replacement, accessor, accessibility)
        await finish_stages(replacement, "access", "synthesis", "challenge")
        finished = await read(client, path, headers)
        assert [
            (row["stage"], row["attempt_no"], row["status"]) for row in finished["attempts"]
        ] == [
            ("learning", 1, "done"),
            ("access", 1, "interrupted"),
            ("access", 2, "done"),
            ("synthesis", 1, "done"),
            ("challenge", 1, "done"),
        ]
        assert finished["status"] == "complete"
        assert finished["verification"] == dict(
            mechanical="passed",
            substantive="fixture_supported",
            human_acceptance="not_recorded",
            delivery="owner_download_available",
        )
        assert (await read(client, parent, headers))["record"] == record
        assert not replacement._effects_runtime.receiver._operations

        foreign = await reviewed(client, surface.headers[1])
        names = ["decision_report.md", "comparison.csv", "sources.jsonl", "verification.md"]
        assert [item["name"] for item in finished["artifacts"]] == names
        package = {}
        for item in finished["artifacts"]:
            name = item["name"]
            url = f"{path}/{receipt['run_id']}/artifacts/{name}"
            artifact = await client.get(url, headers=headers)
            assert artifact.status_code == 200, artifact.text
            assert artifact.headers["cache-control"] == "no-store"
            assert artifact.headers["content-disposition"] == f'attachment; filename="{name}"'
            assert artifact.headers["etag"] == f'"{item["sha256"]}"'
            assert (
                len(artifact.content) == item["bytes"]
                and sha256(artifact.content).hexdigest() == item["sha256"]
            )
            assert error(await client.get(url, headers=foreign), 404, "not_applied") == "not_found"
            package[name] = artifact.text
        assert len(list(csv.DictReader(io.StringIO(package["comparison.csv"])))) == 3
        assert all(json.loads(line)["digest"] for line in package["sources.jsonl"].splitlines())
        assert "owner_restart" in package["verification.md"]
        assert all(worker_id in package["verification.md"] for worker_id in WORKER_STAGES)
        attribution = (await read(client, parent + "/accounting", headers))["attribution"][-1]
        totals = {
            unit["unit"]: (unit["consumed"], unit["reserved"]) for unit in attribution["units"]
        }
        assert totals["attempts"] == ("5", "0") and totals["fixture_units"] == ("0", "0")
        assert int(totals["bytes"][0]) > sum(item["bytes"] for item in finished["artifacts"])
        assert totals["execution_slots"] == ("0", "0")
        revision = command(
            "revise",
            responsibility_id=record["responsibility_id"],
            **cut(record),
            scope=admit().model_dump(mode="json")["command"]["scope"],
            resume_after_revision=True,
        )
        revised = await client.post("commands", headers=headers, json=revision)
        assert revised.status_code == 200, revised.text
        assert (await read(client, path, headers))["status"] == "not_started"
        old_report = await client.get(
            f"{path}/{receipt['run_id']}/artifacts/decision_report.md", headers=headers
        )
        assert old_report.status_code == 200 and old_report.text == package["decision_report.md"]
    finally:
        await replacement.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", [4], indirect=True)
async def test_pause_does_not_refund_attempt_and_exhaustion_cannot_publish(surface):
    client = surface.client
    headers = await reviewed(client)
    record, parent, payload = await admitted(client)
    path = parent + "/u2"
    commands = path + "/commands"
    response = await client.post(commands, headers=headers, json=payload)
    assert response.status_code == 200, response.text
    holder = await specialist(surface.owner, "learning")
    first = await surface.owner.worker_u2_claim(holder)
    running = await read(client, path, headers)
    assert running["status"] == "running"
    paused = await control(client, record, "pause", headers)
    with pytest.raises(LedgerError, match="attempt_closed"):
        await checkpoint(surface.owner, holder, first)
    held = await read(client, path, headers)
    assert held["status"] == "paused" and len(held["attempts"]) == 1
    assert held["attempts"][0]["reason"] == "owner_paused"
    await control(client, paused, "resume", headers)
    surface.clock.offset += 0.6
    await checkpoint(surface.owner, holder, await surface.owner.worker_u2_claim(holder))
    await finish_stages(surface.owner, "access", "synthesis", "challenge")
    blocked = await read(client, path, headers)
    assert blocked["status"] == "blocked" and blocked["reason"] == "parent_attempts_exhausted"
    assert len(blocked["attempts"]) == 4 and blocked["attempts"][1]["attempt_no"] == 2
    assert not blocked["artifacts"] and blocked["verification"] is None


@pytest.mark.asyncio
async def test_cancel_fences_active_work_and_does_not_erase_original(surface):
    client = surface.client
    headers = await reviewed(client)
    record, parent, payload = await admitted(client)
    path = parent + "/u2"
    commands = path + "/commands"
    response = await client.post(commands, headers=headers, json=payload)
    assert response.status_code == 200, response.text
    holder = await specialist(surface.owner, "learning")
    assignment = await surface.owner.worker_u2_claim(holder)
    assert (await read(client, path, headers))["status"] == "running"
    await control(client, record, "cancel", headers)
    with pytest.raises(LedgerError, match="attempt_closed"):
        await checkpoint(surface.owner, holder, assignment)
    result = await read(client, path, headers)
    assert result["status"] == "cancelled" and result["reason"] == "owner_cancelled"
    assert len(result["attempts"]) == 1 and result["attempts"][0]["status"] == "interrupted"
    assert not result["artifacts"] and response.json() == await read(
        client, commands + "/" + payload["command_id"], headers
    )


@pytest.mark.asyncio
async def test_replay_recovers_receipt_at_storage_capacity(surface, monkeypatch):
    client = surface.client
    headers = await reviewed(client)
    _, parent, payload = await admitted(client)
    _, another, new_payload = await admitted(client)
    commands = parent + "/u2/commands"
    original = await client.post(commands, headers=headers, json=payload)
    assert original.status_code == 200, original.text

    def at_capacity(ledger):
        raise LedgerError("capacity_exhausted")

    monkeypatch.setattr(SQLiteLedger, "_storage_capacity", at_capacity)
    replay = await client.post(commands, headers=headers, json=payload)
    assert replay.status_code == 200 and replay.json() == original.json(), replay.text
    assert (
        error(
            await client.post(another + "/u2/commands", headers=headers, json=new_payload),
            503,
            "not_applied",
        )
        == "capacity_exhausted"
    )


@pytest.mark.asyncio
async def test_deadline_releases_slot_during_native_access_outage(surface, monkeypatch):
    client = surface.client
    alice = await reviewed(client)
    bob = await reviewed(client, surface.headers[1])
    wall = datetime.now(timezone.utc)
    await surface.owner._submit_worker(
        lambda job: monkeypatch.setattr(
            surface.owner._ledger._u2,
            "_now",
            lambda: wall.isoformat().replace("+00:00", "Z"),
        ),
        write=False,
    )
    _, first, first_payload = await admitted(client)
    _, second, second_payload = await admitted(client, bob)
    first_path, second_path = first + "/u2", second + "/u2"
    first_response = await client.post(first_path + "/commands", headers=alice, json=first_payload)
    assert first_response.status_code == 200, first_response.text
    holder, second_holder = (
        await specialist(surface.owner, "learning"),
        await specialist(surface.owner, "access"),
    )
    assert await surface.owner.worker_u2_claim(holder)
    assert await surface.owner.worker_u2_claim(second_holder)
    assert (await read(client, first_path, alice))["status"] == "running"
    wall += timedelta(seconds=290)
    second_response = await client.post(second_path + "/commands", headers=bob, json=second_payload)
    assert second_response.status_code == 200, second_response.text
    access = surface.app.state.application_container.responsibility_access
    native = access.current_account

    def unavailable(account, workspace, *, write):
        if account == surface.users[0].id:
            raise AccessError("native_source_unavailable")
        return native(account, workspace, write=write)

    monkeypatch.setattr(access, "current_account", unavailable)
    probing = await specialist(surface.owner, "synthesis")
    assert await surface.owner.worker_u2_claim(probing) is None
    waiting = await read(client, second_path, bob)
    assert waiting["status"] == "queued" and not waiting["attempts"]
    wall += timedelta(seconds=11)
    surface.clock.offset += 0.6
    assert await surface.owner.worker_u2_claim(holder)
    assert (await read(client, second_path, bob))["status"] == "running"
    expired = await read(client, first_path, alice)
    assert expired["reason"] == "deadline_expired" and expired["status"] == "blocked"
    assert expired["attempts"][0]["status"] == "blocked" and not expired["artifacts"]


@pytest.mark.asyncio
async def test_workspace_outage_does_not_occupy_another_owners_specialist(surface, monkeypatch):
    client = surface.client
    alice = await reviewed(client)
    bob = await reviewed(client, surface.headers[1])
    _, first, first_payload = await admitted(client)
    _, second, second_payload = await admitted(client, bob)
    first_receipt = await client.post(first + "/u2/commands", headers=alice, json=first_payload)
    second_receipt = await client.post(second + "/u2/commands", headers=bob, json=second_payload)
    assert first_receipt.status_code == second_receipt.status_code == 200

    access = surface.app.state.application_container.responsibility_access
    native = access.current_account

    def unavailable(account, workspace, *, write):
        if account == surface.users[0].id:
            raise AccessError("workspace_unavailable")
        return native(account, workspace, write=write)

    monkeypatch.setattr(access, "current_account", unavailable)
    holder = await specialist(surface.owner, "learning")
    assignment = await surface.owner.worker_u2_claim(holder)
    assert assignment["run_id"] == second_receipt.json()["run_id"]
    await checkpoint(surface.owner, holder, assignment)
    assert (await read(client, first + "/u2", alice))["attempts"] == []


@pytest.mark.asyncio
async def test_discovery_advances_past_a_full_unavailable_page_and_wraps(surface, monkeypatch):
    alice = await reviewed(surface.client)
    bob = await reviewed(surface.client, surface.headers[1])
    receipts = []
    for headers in [alice] * 8 + [bob]:
        _, parent, payload = await admitted(surface.client, headers)
        response = await surface.client.post(parent + "/u2/commands", headers=headers, json=payload)
        assert response.status_code == 200, response.text
        receipts.append(response.json()["run_id"])

    access = surface.app.state.application_container.responsibility_access
    native = access.current_account
    unavailable = True

    def intermittently_available(account, workspace, *, write):
        if unavailable and account == surface.users[0].id:
            raise AccessError("workspace_unavailable")
        return native(account, workspace, write=write)

    monkeypatch.setattr(access, "current_account", intermittently_available)
    worker = await specialist(surface.owner, "learning")
    assert await surface.owner.worker_u2_claim(worker) is None
    surface.clock.offset += 0.6
    healthy = await surface.owner.worker_u2_claim(worker)
    assert healthy is not None and healthy["run_id"] == receipts[-1]

    unavailable = False
    surface.clock.offset += 0.6
    assert await surface.owner.worker_u2_claim(worker) == healthy
    await checkpoint(surface.owner, worker, healthy)
    surface.clock.offset += 0.6
    wrapped = await surface.owner.worker_u2_claim(worker)
    assert wrapped is not None and wrapped["run_id"] == receipts[0]


@pytest.mark.asyncio
async def test_claim_retry_rechecks_lease_after_native_authorization(surface, monkeypatch):
    owner, client = surface.owner, surface.client
    headers = await reviewed(client)
    _, parent, payload = await admitted(client)
    path = parent + "/u2"
    assert (await client.post(path + "/commands", headers=headers, json=payload)).status_code == 200
    worker = await specialist(owner, "learning")
    original = await owner.worker_u2_claim(worker)
    surface.clock.offset += 0.6
    assert await owner.worker_u2_claim(worker) == original
    surface.clock.offset += 0.6

    access = surface.app.state.application_container.responsibility_access
    native = access.current_account

    @contextmanager
    def slow_revalidation(account, workspace, *, write):
        with native(account, workspace, write=write):
            surface.clock.offset += 31
            yield

    with monkeypatch.context() as patch:
        patch.setattr(access, "current_account", slow_revalidation)
        assert await owner.worker_u2_claim(worker) is None

    state = await read(client, path, headers)
    assert [(row["attempt_no"], row["status"], row["reason"]) for row in state["attempts"]] == [
        (1, "interrupted", "worker_lease_lost"),
    ]
    units = (await read(client, parent + "/accounting", headers))["attribution"][-1]["units"]
    assert {row["unit"]: row["reserved"] for row in units} == {
        "attempts": "0",
        "bytes": "0",
        "fixture_units": "0",
        "execution_slots": "0",
    }
    assert units[0]["consumed"] == "1"
    replacement = await owner.worker_u2_claim(worker)
    assert replacement["attempt_no"] == 2 and replacement["fence"] != original["fence"]

    def revoked(*args, **kwargs):
        raise AccessError("access_denied")

    monkeypatch.setattr(access, "current_account", revoked)
    surface.clock.offset += 0.6
    assert await owner.worker_u2_claim(worker) is None
    denied = await read(client, path, headers)
    assert (denied["status"], denied["reason"], denied["retained_execution_slots"]) == (
        "cancelled",
        "account_access_lost",
        0,
    )
    assert [attempt["reason"] for attempt in denied["attempts"]] == [
        "worker_lease_lost",
        "account_access_lost",
    ]
    with pytest.raises(LedgerError, match="attempt_closed"):
        await checkpoint(owner, worker, replacement)


@pytest.mark.asyncio
async def test_inspection_exposes_expired_authority_with_retained_reservation(
    surface, tmp_path, monkeypatch
):
    owner, client = surface.owner, surface.client
    cutoff = datetime.fromisoformat(owner.profile.authority.evaluation_expires_at)
    wall = cutoff - timedelta(seconds=10)

    class EvaluationClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return wall.astimezone(tz)

    monkeypatch.setattr(responsibility_config, "datetime", EvaluationClock)
    await owner._submit_worker(
        lambda job: monkeypatch.setattr(
            owner._ledger._u2,
            "_now",
            lambda: wall.isoformat().replace("+00:00", "Z"),
        ),
        write=False,
    )
    headers = await reviewed(client)
    _, parent, payload = await admitted(client)
    path = parent + "/u2"
    assert (await client.post(path + "/commands", headers=headers, json=payload)).status_code == 200
    worker = await specialist(owner, "learning")
    claimed = await owner.worker_u2_claim(worker)
    before = await read(client, path, headers)
    assert datetime.fromisoformat(before["deadline_at"]) == cutoff
    assert before["status"] == "running"
    with monkeypatch.context() as patch:
        patch.setattr(owner, "mode", "inspection")
        frozen = await read(client, path, headers)
        assert (frozen["status"], frozen["reason"], frozen["execution_authority"]) == (
            "blocked",
            "read_only",
            "frozen",
        )
        assert frozen["retained_execution_slots"] == 1 and frozen["attempts"] == before["attempts"]
    wall = cutoff + timedelta(seconds=1)
    surface.clock.offset += 31
    refusal = await client.post(path + "/commands", headers=headers, json=payload)
    error(refusal, 503, "not_applied")
    assert refusal.json()["error"]["code"] == "read_only"

    after = await read(client, path, headers)
    assert (after["read_only"], after["status"], after["reason"]) == (
        True,
        "blocked",
        "deadline_expired",
    )
    assert after["execution_authority"] == "expired" and after["retained_execution_slots"] == 1
    assert after["attempts"] == before["attempts"]
    accounting = await read(client, parent + "/accounting", headers)
    assert {row["unit"]: row["reserved"] for row in accounting["attribution"][-1]["units"]}[
        "execution_slots"
    ] == "1"
    with pytest.raises(OwnerError, match="read_only"):
        await checkpoint(owner, worker, claimed)

    async def stored_owner(current):
        return await current._submit_worker(
            lambda job: current._ledger._run(
                "SELECT owner_incarnation FROM store_meta WHERE singleton=1",
            ),
            write=False,
        )

    original_incarnation = await stored_owner(owner)
    await owner.close()
    container = surface.app.state.application_container
    access = container.responsibility_access
    inspection = ResponsibilityOwner(
        tmp_path,
        {"mode": "inspection", "profile": "evaluation-v1"},
        workers=1,
        reload=False,
        native_enabled=access.enabled,
        access=access,
    )
    container.responsibility_owner = inspection
    try:
        await inspection.start()
        await inspection._submit_worker(
            lambda job: monkeypatch.setattr(
                inspection._ledger._u2,
                "_now",
                lambda: wall.isoformat().replace("+00:00", "Z"),
            ),
            write=False,
        )
        assert await read(client, path, headers) == after
        assert await stored_owner(inspection) == original_incarnation
    finally:
        await inspection.close()


@pytest.mark.asyncio
async def test_historical_run_keeps_revised_attempts_inside_native_scope(surface):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.workspace import get_content_workspace_service

    owner, client = surface.owner, surface.client
    alice = await reviewed(client)
    bob = await reviewed(client, surface.headers[1])
    with user_context(surface.users[0]):
        workspace = get_content_workspace_service().create_workspace("Other U2 workspace")[
            "workspace_id"
        ]
    other_workspace = await reviewed(client, {"X-Deeptutor-Workspace": workspace})
    record, parent, payload = await admitted(client, alice)
    path = parent + "/u2"
    start = await client.post(path + "/commands", headers=alice, json=payload)
    assert start.status_code == 200, start.text
    historical = path + "/" + start.json()["run_id"]
    await finish_stages(owner, "learning")
    worker = await specialist(owner, "access")
    assert await owner.worker_u2_claim(worker)
    revised = await client.post(
        "commands",
        headers=alice,
        json=command(
            "revise",
            responsibility_id=record["responsibility_id"],
            **cut(record),
            scope=admit().model_dump(mode="json")["command"]["scope"],
            resume_after_revision=True,
        ),
    )
    assert revised.status_code == 200, revised.text
    assert (await read(client, path, alice))["status"] == "not_started"

    prior = await read(client, historical, alice)
    assert prior["scope_version"] == record["scope_version"]
    assert prior["starting_control_version"] == payload["expected_control_version"]
    assert (prior["status"], prior["reason"]) == ("cancelled", "scope_revised")
    done, interrupted = prior["attempts"]
    assert done["stage"] == "learning" and done["status"] == "done" and done["checkpoint_sha256"]
    assert interrupted["stage"] == "access" and interrupted["reason"] == "scope_revised"
    assert set(done) == {
        "stage",
        "attempt_no",
        "status",
        "started_at",
        "finished_at",
        "reason",
        "checkpoint_sha256",
        "worker_id",
        "worker_instance_id",
    }
    assert "snapshot" not in prior and prior["retained_execution_slots"] == 0
    assert (await client.get(historical, headers=bob)).status_code == 404
    assert (await client.get(historical, headers=other_workspace)).status_code == 404
    assert (
        await client.get(historical, headers={**alice, "X-Deeptutor-Workspace": workspace})
    ).status_code == 403
    assert (await client.get(historical, headers=surface.headers[0])).status_code == 403
    _, other_parent, _ = await admitted(client, alice)
    assert (
        await client.get(other_parent + "/u2/" + prior["run_id"], headers=alice)
    ).status_code == 404
