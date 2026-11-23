"""N6 native authority, repeated work, and exact fake delivery through the shared owner."""

import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
import pytest_asyncio

from deeptutor.services.responsibility.effects import canonical_json
from deeptutor.services.responsibility.effects_models import EffectPreparationEnvelope
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.u2_fixture.identity import WORKER_STAGES
from tests.responsibility.conftest import accounting_file, effects_file, handoff_registration
from tests.responsibility.evaluation_app import private_file
from tests.responsibility.test_effects_http import approve, command, cut, eventually, paths
from tests.responsibility.test_handoff_http import qualified
from tests.responsibility.test_handoff_owner import hello
from tests.responsibility.test_http import error, evaluation_http
from tests.responsibility.test_u2_http import admitted, checkpoint, read, reviewed, specialist


@pytest.mark.asyncio
async def test_occurrence_route_is_closed_without_an_opted_in_store(
    tmp_path, write_marker, monkeypatch, require_qualified_storage
):
    qualified(require_qualified_storage)
    async with evaluation_http(tmp_path, write_marker, monkeypatch) as surface:
        headers = await reviewed(surface.client)
        _, parent, _ = await admitted(surface.client, headers)
        reply = await surface.client.get(parent + "/occurrences", headers=headers)
        assert error(reply, 404, "not_applied") == "occurrences_unsupported"


@pytest_asyncio.fixture
async def occurrence_surface(
    tmp_path,
    write_marker,
    write_registration,
    write_accounting,
    write_effects,
    monkeypatch,
    require_qualified_storage,
    request,
):
    from deeptutor.services.responsibility.occurrence_config import (
        PARENT_ATTEMPTS_LIMIT,
        operator_values,
    )
    from deeptutor.services.responsibility.u2_config import operator_values as u2_values

    qualified(require_qualified_storage)
    timeline = SimpleNamespace(now=datetime(2034, 1, 1, 9, tzinfo=UTC))

    def write(uids):
        path = write_marker(uids)
        marker = json.loads(path.read_text(encoding="utf-8"))
        registration = handoff_registration(marker, workers=("w_alpha", *WORKER_STAGES))
        registration["limits"]["registered_workers_max"] = 6
        accounting = accounting_file(marker, registration)
        accounting["parent"]["attempts"] = PARENT_ATTEMPTS_LIMIT
        accounting["payers"][0]["ceilings"]["open_attempts"] = 2
        effects = effects_file(marker, registration, accounting)
        effects["preparer_worker_ids"] = ["w_alpha"]
        write_registration(path, registration)
        write_accounting(path, accounting)
        write_effects(effects)
        u2 = u2_values(
            marker["store_id"], marker["instance_id"], sha256(canonical_json(effects)).hexdigest()
        )
        occurrence_binding = operator_values(
            marker["store_id"],
            marker["instance_id"],
            sha256(canonical_json(u2)).hexdigest(),
        )
        for directory, filename, value in (
            ("aven-u2", "u2.json", u2),
            ("aven-occurrences", "occurrences.json", occurrence_binding),
        ):
            root = tmp_path / "data/system" / directory
            root.mkdir(mode=0o700)
            private_file(root / filename, value)
        level = getattr(request, "param", None)
        if level in ("memory", "computer"):
            root = tmp_path / "data/system/aven-memory"
            root.mkdir(mode=0o700)
            private_file(
                root / "memory.json",
                dict(
                    profile="evaluation-v1-memory",
                    store_id=marker["store_id"],
                    instance_id=marker["instance_id"],
                    occurrence_digest=sha256(canonical_json(occurrence_binding)).hexdigest(),
                ),
            )
        if level == "computer":
            import os
            from pathlib import Path

            from tests.responsibility.evaluation_app import write_computer_file

            write_computer_file(tmp_path, marker, Path(os.environ["N8_TEST_CHROMIUM"]))
        return path

    async with evaluation_http(
        tmp_path, write, monkeypatch, occurrence_clock=lambda: timeline.now
    ) as surface:
        surface.timeline = timeline
        yield surface


def occurrence_command(record, operation, *, revision=1, **values):
    return {
        "command_id": str(uuid4()),
        "command": {
            "operation": operation,
            "expected_scope_version": record["scope_version"],
            "expected_control_version": record["control_version"],
            "expected_policy_revision": revision,
            **values,
        },
    }


async def grant(
    surface,
    record,
    parent,
    headers,
    *,
    triggers,
    kind="named",
    reuse=None,
    limit=2,
    quiet=(480, 600),
):
    profile = await read(surface.client, "availability", headers)
    envelope = occurrence_command(
        record,
        "configure",
        revision=0,
        grant_kind=kind,
        reuse_grant_id=reuse,
        max_occurrences=limit,
        expires_at=profile["evaluation_expires_at"],
        schedule=dict(
            zone="UTC",
            minute_of_day=540,
            grace_minutes=60,
            triggers=triggers,
            quiet_start_minute=quiet[0],
            quiet_end_minute=quiet[1],
            max_notices_per_day=2,
        ),
    )
    reply = await surface.client.post(
        parent + "/occurrences/commands", headers=headers, json=envelope
    )
    assert reply.status_code == 200, reply.text
    return envelope, reply.json()


async def signal(surface, record, path, headers, *, kind="event", event_id=None):
    slot = (await read(surface.client, path, headers))["due_slot"]
    assert slot is not None
    return occurrence_command(
        record, "signal", trigger=kind, event_id=event_id or str(uuid4()), slot_at=slot
    )


async def post(surface, path, headers, envelope):
    reply = await surface.client.post(path + "/commands", headers=headers, json=envelope)
    assert reply.status_code == 200, reply.text
    return reply.json()


async def wait_view(surface, path, headers, predicate):
    for _ in range(96):
        value = await read(surface.client, path, headers)
        if predicate(value):
            return value
        await asyncio.sleep(0.075)
    pytest.fail("occurrence or notice did not appear in the canonical owner view")


async def worker_turn(function):
    for attempt in range(20):
        try:
            return await function()
        except OwnerError as error:
            if error.code != "worker_busy" or error.outcome != "not_applied" or attempt == 19:
                raise
            await asyncio.sleep(0.035)


async def complete_work(owner, run_id):
    for stage in ("learning", "access", "synthesis", "challenge"):
        worker = await worker_turn(lambda: specialist(owner, stage))
        assignment = await worker_turn(lambda: owner.worker_u2_claim(worker))
        assert assignment and assignment["run_id"] == run_id
        await worker_turn(lambda: checkpoint(owner, worker, assignment))
    return worker


async def prepare_exact(surface, record, intent_id, headers):
    worker = await worker_turn(lambda: hello(surface.owner))
    claim = EffectPreparationEnvelope(
        **command(
            "claim",
            intent_id=intent_id,
            generation=1,
        )
    )
    claimed = await worker_turn(lambda: surface.owner.worker_effect_command(worker, claim))
    assert claimed.outcome == "applied", claimed
    proposal = EffectPreparationEnvelope(
        **command(
            "propose",
            intent_id=intent_id,
            generation=1,
            preparation_no=claimed.preparation_no,
            fence=claimed.fence,
            draft=claimed.draft.model_dump(mode="json"),
            fixture_units=1,
        )
    )
    proposed = await worker_turn(lambda: surface.owner.worker_effect_command(worker, proposal))
    assert proposed.outcome == "applied", proposed
    path, effect_commands = paths(record, intent_id)
    return await read(surface.client, path, headers), path, effect_commands


@pytest.mark.asyncio
async def test_pending_fake_notice_review_distinguishes_quiet_hours_and_policy_refusal(
    occurrence_surface,
    monkeypatch,
):
    from deeptutor.services.responsibility import effects_store
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/occurrences"
    await grant(surface, record, parent, headers, triggers=["event"], quiet=(601, 660))
    observed = await post(surface, path, headers, await signal(surface, record, path, headers))
    [work] = (await read(client, path, headers))["occurrences"]
    assert work["occurrence_id"] == observed["occurrence_id"]
    await complete_work(surface.owner, work["run_id"])
    published = await wait_view(
        surface, path, headers, lambda value: bool(value["occurrences"][0]["notice"])
    )
    notice = published["occurrences"][0]["notice"]
    assert notice["state"] == "available"
    prepared = await post(
        surface,
        path,
        headers,
        occurrence_command(
            record,
            "prepare_fake",
            notice_id=notice["notice_id"],
            target="test-recipient",
            audience="test-audience",
        ),
    )
    detail, effect_path, _ = await prepare_exact(surface, record, prepared["intent_id"], headers)
    assert detail["approval"]["review_context"]
    assert "decision_availability" not in detail
    extended_path = effect_path + "?include_decision=true"
    expiry_path = extended_path + "&include_review_expiry=true"
    ready = await read(client, extended_path, headers)
    assert ready.pop("decision_availability") == "review_required"
    assert ready == detail
    [decision] = (await read(client, "inbox?filter=decisions", headers))["items"]
    assert decision["approval_id"] == detail["approval"]["approval_id"]

    with monkeypatch.context() as policy_fixture:
        policy_fixture.setattr(
            effects_store, "outbound_content_refusal", lambda _: "outbound_content_refused"
        )
        policy_fixture.setattr(
            SQLiteLedger, "_now", staticmethod(lambda: detail["approval"]["expires_at"])
        )
        hold = await read(client, expiry_path, headers)
        assert hold == await read(client, extended_path, headers)
        assert hold["decision_availability"] == "outbound_notice_content_refused"
        assert hold["action"] is None and hold["approval"]["review_context"] is None
        assert hold["action_history"] == detail["action_history"]
        assert hold["approval_history"] == detail["approval_history"]
        assert (await read(client, "inbox?filter=decisions", headers))["items"] == []
        legacy_hold = await read(client, effect_path, headers)
        assert legacy_hold["action"] is None and legacy_hold["approval"] is None
        assert legacy_hold["approval_history"] == []

    surface.timeline.now += timedelta(minutes=61)
    assert (await read(client, "inbox?filter=decisions", headers))["items"] == []
    quiet = await read(client, effect_path, headers)
    assert quiet["action"] == detail["action"]
    assert quiet["approval"] == {**detail["approval"], "review_context": None}
    pending = await read(client, extended_path, headers)
    assert pending == await read(client, expiry_path, headers)
    assert pending.pop("decision_availability") == "waiting_for_window"
    assert pending == quiet

    with monkeypatch.context() as time:
        time.setattr(SQLiteLedger, "_now", staticmethod(lambda: detail["approval"]["expires_at"]))
        elapsed_in_quiet = await read(client, expiry_path, headers)
        assert elapsed_in_quiet["decision_availability"] == "unavailable"
        assert elapsed_in_quiet["approval"]["review_context"] is None
        surface.timeline.now += timedelta(hours=1)
        expired = await read(client, expiry_path, headers)
        assert expired == {**elapsed_in_quiet, "decision_availability": "review_expired"}
        assert (await read(client, "inbox?filter=decisions", headers))["items"] == []
    assert (await read(client, "inbox?filter=decisions", headers))["items"] == [decision]
    resumed = await read(client, extended_path, headers)
    assert resumed["decision_availability"] == "review_required"
    assert resumed["action"] == detail["action"]
    assert resumed["approval"]["approval_id"] == detail["approval"]["approval_id"]
    assert resumed["approval"]["review_context"]

    await post(surface, path, headers, occurrence_command(record, "pause"))
    with monkeypatch.context() as time:
        time.setattr(SQLiteLedger, "_now", staticmethod(lambda: detail["approval"]["expires_at"]))
        refused = await read(client, expiry_path, headers)
        assert refused == await read(client, extended_path, headers)
    assert refused["decision_availability"] == "occurrence_policy_refused"
    assert refused["approval"]["review_context"] is None
    assert refused["action"] == detail["action"]
    assert (await read(client, "inbox?filter=decisions", headers))["items"] == []
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["occurrences", "memory"], indirect=True)
async def test_two_same_parent_occurrences_and_one_native_exact_fake_send(
    occurrence_surface, monkeypatch
):
    from deeptutor.services.responsibility import ledger

    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    outsider = await reviewed(client, surface.headers[1])
    record, parent, _ = await admitted(client, headers)
    path = parent + "/occurrences"
    assert (await read(client, path, headers))["policy"] is None
    assert (await client.get(path)).status_code == 403
    assert (await client.get(path, headers=outsider)).status_code == 404
    envelope, configured = await grant(
        surface, record, parent, headers, triggers=["event", "context"]
    )
    assert (await read(client, path + "/commands/" + envelope["command_id"], headers)) == configured
    assert (await post(surface, path, headers, envelope))["duplicate"]

    event = await signal(surface, record, path, headers)
    first = await post(surface, path, headers, event)
    redelivery = await post(surface, path, headers, {**event, "command_id": str(uuid4())})
    contextual = await post(
        surface, path, headers, await signal(surface, record, path, headers, kind="context")
    )
    assert first["occurrence_id"] == redelivery["occurrence_id"] == contextual["occurrence_id"]
    changed = {
        **event,
        "command_id": str(uuid4()),
        "command": {**event["command"], "trigger": "context"},
    }
    assert (await client.post(path + "/commands", headers=headers, json=changed)).status_code == 409
    [active] = (await read(client, path, headers))["occurrences"]
    await complete_work(surface.owner, active["run_id"])
    complete = await wait_view(
        surface, path, headers, lambda value: bool(value["occurrences"][0]["notice"])
    )
    [first_work] = complete["occurrences"]
    notice = first_work["notice"]
    assert first_work["work_state"] == "complete" and notice["state"] == "deferred"
    assert (await read(client, "inbox", headers))["items"] == []
    history = await read(client, parent + "/u2/" + active["run_id"], headers)
    assert len(history["attempts"]) == len(history["artifacts"]) == 4
    downloaded = await client.get(
        parent + "/u2/" + active["run_id"] + "/artifacts/decision_report.md", headers=headers
    )
    assert (
        downloaded.status_code == 200 and sha256(downloaded.content).hexdigest() == notice["digest"]
    )
    assert (
        await client.get(parent + "/u2/" + active["run_id"], headers=outsider)
    ).status_code == 404

    prepare = occurrence_command(
        record,
        "prepare_fake",
        notice_id=notice["notice_id"],
        target="test-recipient",
        audience="test-audience",
    )
    assert (await client.post(path + "/commands", headers=headers, json=prepare)).status_code == 409
    surface.timeline.now += timedelta(hours=1)
    await wait_view(
        surface,
        path,
        headers,
        lambda value: value["occurrences"][0]["notice"]["state"] == "available",
    )
    [published] = (await read(client, "inbox", headers))["items"]
    assert published == dict(
        kind="result",
        responsibility_id=record["responsibility_id"],
        scope_version=first_work["scope_version"],
        occurrence_id=first_work["occurrence_id"],
        run_id=first_work["run_id"],
        notice_id=notice["notice_id"],
        report=first_work["report"],
        available_at=surface.timeline.now.isoformat().replace("+00:00", "Z"),
        acknowledged_at=None,
    )
    assert (await read(client, "inbox", outsider))["items"] == []
    assert (await read(client, "inbox?filter=results", headers))["items"] == [published]
    assert (await read(client, "inbox?filter=acknowledged", headers))["items"] == []
    ack = occurrence_command(record, "acknowledge", notice_id=notice["notice_id"])
    await post(surface, path, headers, ack)
    assert (await read(client, path, headers))["occurrences"][0]["notice"][
        "state"
    ] == "acknowledged"
    [acknowledged] = (await read(client, "inbox", headers))["items"]
    assert acknowledged == {**published, "acknowledged_at": published["available_at"]}
    assert (await read(client, "inbox?filter=results", headers))["items"] == []
    assert (await read(client, "inbox?filter=acknowledged", headers))["items"] == [acknowledged]

    prepared = await post(surface, path, headers, prepare)
    assert (await post(surface, path, headers, prepare))["intent_id"] == prepared["intent_id"]
    assert (await post(surface, path, headers, {**prepare, "command_id": str(uuid4())}))[
        "intent_id"
    ] == prepared["intent_id"]
    intent_id = prepared["intent_id"]
    runtime = surface.owner._effects_runtime
    assert not runtime.receiver._operations
    detail, effect_path, effect_commands = await prepare_exact(surface, record, intent_id, headers)
    expires = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
    manual_copy = command(
        "request_intent",
        request_id=str(uuid4()),
        permission_name="Copied notice",
        accept_preparation=True,
        forward_expires_at=expires,
        recovery_expires_at=expires,
        draft={
            field: detail["action"]["payload"][field]
            for field in ("operation", "subject", "body", "target", "audience")
        },
        **cut(record),
    )
    refused = await client.post(effect_commands, headers=headers, json=manual_copy)
    assert refused.status_code == 409, refused.text
    assert refused.json()["reason"] == "occurrence_notice_requires_original"
    assert (
        await read(client, effect_commands + "/" + manual_copy["command_id"], headers)
    ) == refused.json()
    assert (await read(client, parent + "/effects", headers))["intents"][0][
        "intent_id"
    ] == intent_id
    assert len((await read(client, parent + "/effects", headers))["intents"]) == 1
    assert notice["digest"] in detail["action"]["payload"]["body"]
    assert detail["approval"]["status"] == "pending" and not runtime.receiver._operations
    decision, result = (await read(client, "inbox", headers))["items"]
    assert decision["approval_id"] == detail["approval"]["approval_id"] and result == acknowledged
    with monkeypatch.context() as bounded:
        bounded.setattr(ledger, "INBOX_LIMIT", 1)
        assert (await read(client, "inbox", headers))["items"] == [decision]
        assert (await read(client, "inbox?filter=acknowledged", headers))["items"] == [acknowledged]
    runtime.receiver.scenario = "lost_result"
    approval = approve(record, detail)
    approved = await client.post(effect_commands, headers=headers, json=approval)
    assert approved.status_code == 200, approved.text
    unknown = await eventually(client, effect_path, lambda value: value["attempt"] is not None)
    assert unknown["attempt"]["outcome"] == "unknown"
    unknown_view = await read(client, path, headers)
    effect = unknown_view["occurrences"][0]["notice"]["fake"]
    assert effect["intent_id"] == intent_id and effect["effect_certainty"] == "unknown"
    operation_id = effect["operation_id"]
    assert operation_id is not None

    if surface.owner._ledger.schema_version == 7:
        from contextlib import closing
        import sqlite3

        image = await worker_turn(
            lambda: surface.owner._submit_worker(
                lambda job: surface.owner._ledger.capture_memory_cut(),
                write=False,
            )
        )
        with closing(sqlite3.connect(":memory:")) as inspection:
            inspection.deserialize(image)
            witness = inspection.execute("""SELECT a.attempt_id,a.operation_id,a.outcome,p.status
                FROM effect_attempts a JOIN effect_approvals p USING(approval_id)
                JOIN effect_charges c ON c.charge_id=a.charge_id""").fetchall()
            assert witness == [
                (unknown["attempt"]["attempt_id"], operation_id, "unknown", "consumed")
            ]
            assert inspection.execute("SELECT count(*) FROM n7_versions").fetchone() == (0,)
        assert len(runtime.receiver._operations) == 1

    surface.timeline.now += timedelta(hours=23)
    second = await post(surface, path, headers, await signal(surface, record, path, headers))
    assert second["occurrence_id"] != first["occurrence_id"]
    indexed = {
        item["occurrence_id"]: item for item in (await read(client, path, headers))["occurrences"]
    }
    another = indexed[second["occurrence_id"]]
    assert another["run_id"] != active["run_id"]
    await complete_work(surface.owner, another["run_id"])
    assert (await read(client, parent, headers))["record"] == record

    surface.timeline.now += timedelta(hours=1)
    second_published = await wait_view(
        surface,
        path,
        headers,
        lambda value: any(
            item["occurrence_id"] == second["occurrence_id"]
            and item["notice"]
            and item["notice"]["state"] == "available"
            for item in value["occurrences"]
        ),
    )
    second_notice = next(
        item["notice"]
        for item in second_published["occurrences"]
        if item["occurrence_id"] == second["occurrence_id"]
    )
    await post(
        surface,
        path,
        headers,
        occurrence_command(record, "acknowledge", notice_id=second_notice["notice_id"]),
    )
    with monkeypatch.context() as bounded:
        bounded.setattr(ledger, "INBOX_LIMIT", 1)
        page = await read(client, "inbox?filter=acknowledged", headers)
        assert page["has_more"] and page["items"][0]["notice_id"] == second_notice["notice_id"]
        assert await read(
            client, "inbox?filter=acknowledged&after=" + page["next_after"], headers
        ) == dict(
            items=[acknowledged],
            has_more=False,
            next_after=None,
            read_only=False,
        )

    await post(surface, path, headers, occurrence_command(record, "revoke"))
    lookup = command(
        "lookup", intent_id=intent_id, action_id=detail["action"]["action_id"], **cut(record)
    )
    looked_up = await client.post(effect_commands, headers=headers, json=lookup)
    assert looked_up.status_code == 200, looked_up.text
    final = await eventually(
        client, effect_path, lambda value: value["attempt"]["outcome"] == "succeeded"
    )
    assert final["attempt"]["attempt_id"] == unknown["attempt"]["attempt_id"]
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1
    assert len(runtime.receiver._operations) == 1
    assert (await read(client, parent + "/u2/" + active["run_id"], headers)) == history
    final_view = await read(client, path, headers)
    by_id = {item["occurrence_id"]: item for item in final_view["occurrences"]}
    assert by_id[first["occurrence_id"]]["notice"]["fake"]["operation_id"] == operation_id
    assert by_id[second["occurrence_id"]]["work_state"] == "complete"


@pytest.mark.asyncio
async def test_fake_clock_offers_only_one_slot_and_pause_cannot_start_missed_work(
    occurrence_surface,
):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/occurrences"
    surface.timeline.now -= timedelta(minutes=1)
    await grant(surface, record, parent, headers, triggers=["schedule"], quiet=(None, None))
    assert (await read(client, path, headers))["occurrences"] == []
    surface.timeline.now += timedelta(days=20, minutes=1)
    offered = await wait_view(surface, path, headers, lambda value: bool(value["occurrences"]))
    [occurrence] = offered["occurrences"]
    assert occurrence["trigger"] == "schedule" and occurrence["disposition"] == "admitted"
    assert occurrence["slot_at"] == "2034-01-21T09:00:00Z"

    learner = await worker_turn(lambda: specialist(surface.owner, "learning"))
    assignment = await worker_turn(lambda: surface.owner.worker_u2_claim(learner))
    assert assignment and assignment["run_id"] == occurrence["run_id"]
    await post(surface, path, headers, occurrence_command(record, "pause"))
    surface.timeline.now += timedelta(days=1)
    inspection = await wait_view(
        surface, path, headers, lambda value: len(value["occurrences"]) == 2
    )
    assert inspection["policy"]["state"] == "paused"
    assert inspection["policy"]["admissions_used"] == 1
    suppressed = inspection["occurrences"][-1]
    assert (suppressed["disposition"], suppressed["reason"], suppressed["run_id"]) == (
        "suppressed",
        "policy_paused",
        None,
    )
    progress = await read(client, parent + "/u2/" + assignment["run_id"], headers)
    assert progress["attempts"][0]["status"] == "interrupted"
    assert (
        await client.get(path, headers=await reviewed(client, surface.headers[1]))
    ).status_code == 404


@pytest.mark.asyncio
async def test_first_claim_after_synthetic_grace_has_no_attempt(occurrence_surface):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/occurrences"
    await grant(surface, record, parent, headers, triggers=["event"], quiet=(None, None))
    await post(surface, path, headers, await signal(surface, record, path, headers))
    [offered] = (await read(client, path, headers))["occurrences"]
    surface.timeline.now += timedelta(minutes=61)
    worker = await worker_turn(lambda: specialist(surface.owner, "learning"))
    assert await worker_turn(lambda: surface.owner.worker_u2_claim(worker)) is None
    [expired] = (await read(client, path, headers))["occurrences"]
    assert (expired["work_state"], expired["reason"], expired["notice"]) == (
        "cancelled",
        "occurrence_window_closed",
        None,
    )
    run = await read(client, parent + "/u2/" + offered["run_id"], headers)
    assert run["status"] == "cancelled" and not run["attempts"] and not run["artifacts"]


@pytest.mark.asyncio
async def test_manual_u2_cannot_overlap_standing_work(occurrence_surface):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, manual = await admitted(client, headers)
    path = parent + "/occurrences"
    await grant(surface, record, parent, headers, triggers=["event"], quiet=(None, None))
    await post(surface, path, headers, await signal(surface, record, path, headers))
    response = await client.post(parent + "/u2/commands", headers=headers, json=manual)
    assert error(response, 409, "not_applied") == "u2_work_in_progress"


@pytest.mark.asyncio
@pytest.mark.parametrize("legacy_stage", ["queued", "prepared", "admitted"])
async def test_legacy_manual_notice_copy_keeps_history_without_new_forward_authority(
    occurrence_surface, legacy_stage, monkeypatch
):
    from deeptutor.services.responsibility import effects_store

    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/occurrences"
    await grant(surface, record, parent, headers, triggers=["event"], quiet=(601, 660))
    await post(surface, path, headers, await signal(surface, record, path, headers))
    [work] = (await read(client, path, headers))["occurrences"]
    await complete_work(surface.owner, work["run_id"])
    published = await wait_view(
        surface, path, headers, lambda value: value["occurrences"][0]["notice"]
    )
    notice = published["occurrences"][0]["notice"]
    assert notice["state"] == "available" and notice["fake"] is None
    expiry = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
    draft = dict(
        operation="message.send",
        target="test-recipient",
        audience="test-audience",
        subject="Synthetic U2 result available",
        body=f"Owner notice {notice['notice_id']}. Retained decision report SHA-256: {notice['digest']}.",
    )
    fields = dict(
        permission_name="Manual copy saved before G3",
        accept_preparation=True,
        forward_expires_at=expiry,
        recovery_expires_at=expiry,
        **cut(record),
    )
    original = command("request_intent", request_id=str(uuid4()), draft=draft, **fields)
    _, commands = paths(record)
    runtime = surface.owner._effects_runtime
    # Store the fixture through native ingress with the G3 guard disabled.
    # Canonical serialization, preparation, approval and receiver are real.
    with monkeypatch.context() as legacy:
        legacy.setattr(effects_store, "is_generated_notice", lambda _: False)
        response = await client.post(commands, headers=headers, json=original)
        assert response.status_code == 200, response.text
        receipt = response.json()
        intent = receipt["intent_id"]
        effect_path, _ = paths(record, intent)
        before = await read(client, effect_path, headers)
        if legacy_stage != "queued":
            before, _, _ = await prepare_exact(surface, record, intent, headers)
        if legacy_stage == "admitted":
            runtime.receiver.scenario = "lost_result"
            decision = await client.post(commands, headers=headers, json=approve(record, before))
            assert decision.status_code == 200, decision.text
            before = await eventually(
                client, effect_path, lambda value: value["attempt"], headers=headers
            )

    assert (await read(client, commands + "/" + original["command_id"], headers)) == receipt
    after = await read(client, effect_path + "?include_decision=true", headers)
    assert after["action"] == before["action"]
    if after["action"]:
        assert (
            sha256(canonical_json(after["action"]["payload"])).hexdigest()
            == after["action"]["digest"]
        )
    if legacy_stage == "queued":
        assert after["decision_availability"] == "outbound_content_refused"
        new = command(
            "request_intent",
            request_id=str(uuid4()),
            draft={**draft, "body": "Independent test message"},
            **fields,
        )
        legitimate = await client.post(commands, headers=headers, json=new)
        assert legitimate.status_code == 200, legitimate.text
        legitimate_intent = legitimate.json()["intent_id"]
        revision = command(
            "revise_intent",
            intent_id=legitimate_intent,
            expected_generation=1,
            draft=draft,
            **fields,
        )
        refused = await client.post(commands, headers=headers, json=revision)
        assert (
            refused.status_code == 409
            and refused.json()["reason"] == "occurrence_notice_requires_original"
        )
        original_id = await worker_turn(
            lambda: surface.owner._submit_worker(
                lambda job: surface.owner._ledger.effect_prepare_candidates(1), write=False
            )
        )
        assert [candidate[0] for candidate in original_id] == [legitimate_intent]
        preparer = await worker_turn(lambda: hello(surface.owner))
        discovery = await worker_turn(lambda: surface.owner.worker_effect_discover(preparer))
        assert discovery["handles"] == [dict(intent_id=legitimate_intent, generation=1)]
        legacy_claim = await worker_turn(
            lambda: surface.owner.worker_effect_command(
                preparer,
                EffectPreparationEnvelope(**command("claim", intent_id=intent, generation=1)),
            )
        )
        assert legacy_claim.outcome == "rejected" and legacy_claim.draft is None
        assert not runtime.receiver._operations
    elif legacy_stage == "prepared":
        assert after["decision_availability"] == "occurrence_policy_refused"
        assert after["attempt"] is None and after["approval"]["review_context"] is None
        assert not (await read(client, "inbox?filter=decisions", headers))["items"]
        denied = await client.post(commands, headers=headers, json=approve(record, before))
        assert denied.status_code == 409, denied.text
        assert not runtime.receiver._operations
    else:
        [operation_id] = runtime.receiver._operations
        assert runtime.receiver.counts(operation_id) == (1, 1)
        assert after["attempt"] == before["attempt"] and after["attempt"]["outcome"] == "unknown"
        linked = occurrence_command(
            record,
            "prepare_fake",
            notice_id=notice["notice_id"],
            target=draft["target"],
            audience=draft["audience"],
        )
        denied = await client.post(path + "/commands", headers=headers, json=linked)
        assert error(denied, 409, "not_applied") == "occurrence_fake_preparation_unavailable"
        assert (await read(client, path, headers))["occurrences"][0]["notice"]["fake"] is None
        assert [
            entry["intent_id"]
            for entry in (await read(client, parent + "/effects", headers))["intents"]
        ] == [intent]
        lookup = command(
            "lookup", intent_id=intent, action_id=after["action"]["action_id"], **cut(record)
        )
        recovered = await client.post(commands, headers=headers, json=lookup)
        assert recovered.status_code == 200, recovered.text
        confirmed = await eventually(
            client,
            effect_path,
            lambda value: value["attempt"]["outcome"] == "succeeded",
            headers=headers,
        )
        assert confirmed["attempt"]["attempt_id"] == before["attempt"]["attempt_id"]
        assert list(runtime.receiver._operations) == [operation_id]
        assert runtime.receiver.counts(operation_id) == (1, 1)


@pytest.mark.asyncio
async def test_quiet_time_rechecked_at_final_fake_handoff(occurrence_surface):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/occurrences"
    await grant(surface, record, parent, headers, triggers=["event"], quiet=(600, 660))
    occurrence = await post(surface, path, headers, await signal(surface, record, path, headers))
    work = await read(client, path, headers)
    assert work["occurrences"][0]["occurrence_id"] == occurrence["occurrence_id"]
    await complete_work(surface.owner, work["occurrences"][0]["run_id"])
    value = await wait_view(
        surface, path, headers, lambda view: bool(view["occurrences"][0]["notice"])
    )
    notice = value["occurrences"][0]["notice"]
    assert notice["state"] == "available"
    linked = await post(
        surface,
        path,
        headers,
        occurrence_command(
            record,
            "prepare_fake",
            notice_id=notice["notice_id"],
            target="test-recipient",
            audience="test-audience",
        ),
    )
    detail, effect_path, effect_commands = await prepare_exact(
        surface, record, linked["intent_id"], headers
    )
    runtime = surface.owner._effects_runtime

    def enter_quiet_after_admission(admission):
        assert admission.intent_id == linked["intent_id"]
        surface.timeline.now += timedelta(hours=1)

    runtime.after_admission = enter_quiet_after_admission
    response = await client.post(effect_commands, headers=headers, json=approve(record, detail))
    assert response.status_code == 200, response.text
    final = await eventually(
        client,
        effect_path,
        lambda value: value["attempt"] and value["attempt"]["outcome"] == "failed",
    )
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 0
    assert not runtime.receiver._operations
