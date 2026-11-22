"""Exact test actions over real native authentication and canonical storage."""

import asyncio
from datetime import UTC, datetime, timedelta
import json
from threading import Event
from uuid import uuid4

import pytest
import pytest_asyncio

from deeptutor.services.responsibility.effects_models import EffectPreparationEnvelope
from tests.responsibility.conftest import accounting_file, effects_file, handoff_registration
from tests.responsibility.test_handoff_owner import hello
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
):
    from tests.responsibility.test_handoff_http import qualified

    qualified(require_qualified_storage)

    def write(uids):
        path = write_marker(uids)
        marker = json.loads(path.read_text())
        registration = handoff_registration(marker)
        accounting = accounting_file(marker, registration)
        write_registration(path, registration)
        write_accounting(path, accounting)
        write_effects(effects_file(marker, registration, accounting))
        return path

    async with evaluation_http(tmp_path, write, monkeypatch) as result:
        assert result.owner.effects_enabled, (await result.client.get("availability")).text
        yield result


def command(operation, **values):
    return dict(
        protocol_version="1.0", command_id=str(uuid4()), command=dict(operation=operation, **values)
    )


def cut(record):
    return {
        "expected_" + key: record[key]
        for key in ("record_version", "scope_version", "control_version")
    }


def paths(record, intent_id=None):
    path = "responsibilities/" + record["responsibility_id"]
    return path + "/effects" + ("/" + intent_id if intent_id else ""), path + "/effect-commands"


async def prepared(surface, *, operation="message.send", record=None):
    c = surface.client
    if record is None:
        admitted = await c.post("commands", json=admit().model_dump(mode="json"))
        assert admitted.status_code == 200, admitted.text
        record = admitted.json()["record"]
    summary_path, command_path = paths(record)
    summary = await c.get(summary_path)
    assert summary.status_code == 200 and summary.json()["provider_available"], summary.text
    draft = (
        dict(
            operation=operation,
            target="test-recipient",
            audience="test-audience",
            subject="Full subject",
            body="Complete inert <img src=https://invalid.example> text",
        )
        if operation == "message.send"
        else dict(
            operation=operation,
            target="test-document",
            expected_version=1,
            content="Complete document",
        )
    )
    expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    requested = await c.post(
        command_path,
        json=command(
            "request_intent",
            request_id=str(uuid4()),
            permission_name="One named test action",
            accept_preparation=True,
            forward_expires_at=expiry,
            recovery_expires_at=expiry,
            draft=draft,
            **cut(record),
        ),
    )
    assert requested.status_code == 200, requested.text
    intent_id = requested.json()["intent_id"]
    worker = await hello(surface.owner)
    claimed = await surface.owner.worker_effect_command(
        worker, EffectPreparationEnvelope(**command("claim", intent_id=intent_id, generation=1))
    )
    assert claimed.outcome == "applied", claimed
    adopted = await surface.owner.worker_effect_command(
        worker,
        EffectPreparationEnvelope(
            **command(
                "propose",
                intent_id=intent_id,
                generation=1,
                preparation_no=claimed.preparation_no,
                fence=claimed.fence,
                draft=claimed.draft.model_dump(mode="json"),
                fixture_units=1,
            )
        ),
    )
    assert adopted.outcome == "applied", adopted
    path, _ = paths(record, intent_id)
    detail = (await c.get(path)).json()
    return record, detail, path, command_path


def approve(record, detail):
    return command(
        "approve",
        intent_id=detail["intent"]["intent_id"],
        action_id=detail["action"]["action_id"],
        digest=detail["action"]["digest"],
        approval_id=detail["approval"]["approval_id"],
        review_revision=detail["approval"]["review_revision"],
        review_context=detail["approval"]["review_context"],
        **cut(record),
    )


async def eventually(c, path, predicate, *, headers=None):
    for _ in range(120):
        response = await c.get(path, headers=headers)
        assert response.status_code == 200, response.text
        if predicate(response.json()):
            return response.json()
        await asyncio.sleep(0.025)
    pytest.fail("canonical effect state did not arrive")


@pytest.mark.asyncio
async def test_inbox_indexes_distinct_exact_decisions_without_opening_or_consuming_them(
    surface, monkeypatch
):
    from deeptutor.services.responsibility import ledger
    from tests.responsibility.test_u2_http import read, reviewed

    client = surface.client
    headers = await reviewed(client)
    record, first, path, commands = await prepared(surface)
    await asyncio.sleep(0.51)
    _, second, second_path, _ = await prepared(surface, operation="document.update", record=record)
    assert error(await client.get("inbox"), 403, "not_applied") == "scope_denied"
    assert (
        error(
            await client.get("inbox", headers={**surface.headers[1], **headers}), 403, "not_applied"
        )
        == "scope_denied"
    )
    assert (
        error(
            await client.get("inbox", headers={"X-Responsibility-Context": "unreviewed"}),
            403,
            "not_applied",
        )
        == "scope_denied"
    )
    outsider = await reviewed(client, surface.headers[1])
    assert await read(client, "inbox", outsider) == {
        "items": [],
        "read_only": False,
        "has_more": False,
    }

    expected = [
        dict(
            kind="decision",
            responsibility_id=record["responsibility_id"],
            scope_version=record["scope_version"],
            intent_id=detail["intent"]["intent_id"],
            action_id=detail["action"]["action_id"],
            approval_id=detail["approval"]["approval_id"],
            review_revision=detail["approval"]["review_revision"],
            operation=operation,
            target=target,
            audience=audience,
            available_at=detail["approval"]["created_at"],
            expires_at=detail["approval"]["expires_at"],
        )
        for detail, (operation, target, audience) in zip(
            (first, second),
            (
                ("message.send", "test-recipient", "test-audience"),
                ("document.update", "test-document", None),
            ),
            strict=True,
        )
    ]
    expected.sort(key=lambda item: (item["expires_at"], item["approval_id"]))
    inbox = await read(client, "inbox", headers)
    assert inbox == {"items": expected, "read_only": False, "has_more": False}
    with monkeypatch.context() as bounded:
        bounded.setattr(ledger, "INBOX_LIMIT", 1)
        assert await read(client, "inbox", headers) == {
            **inbox,
            "items": expected[:1],
            "has_more": True,
        }
        assert await read(client, "inbox", outsider) == {
            "items": [],
            "read_only": False,
            "has_more": False,
        }
        page = await read(client, "inbox?filter=decisions", headers)
        cursor = page["next_after"]
        assert isinstance(cursor, str) and cursor
        assert page == {**inbox, "items": expected[:1], "has_more": True, "next_after": cursor}
        assert await read(client, "inbox?filter=decisions&after=" + cursor, headers) == {
            **inbox,
            "items": expected[1:],
            "next_after": None,
        }
        assert (
            error(
                await client.get("inbox?filter=results&after=" + cursor, headers=headers),
                409,
                "not_applied",
            )
            == "inbox_cursor_stale"
        )
        assert (
            error(
                await client.get("inbox?filter=decisions&after=" + cursor, headers=outsider),
                409,
                "not_applied",
            )
            == "inbox_cursor_stale"
        )
        assert (
            error(await client.get("inbox?after=" + cursor, headers=headers), 422, "not_applied")
            == "invalid_request"
        )
    assert (
        await client.get(path, params={"approval_id": first["approval"]["approval_id"]})
    ).json()["approval"]["status"] == "pending"
    assert await read(client, "inbox", headers) == inbox
    assert not surface.owner._effects_runtime.receiver._operations

    renewed = await client.post(
        commands,
        json=command(
            "renew_review",
            intent_id=first["intent"]["intent_id"],
            action_id=first["action"]["action_id"],
            **cut(record),
        ),
    )
    assert renewed.status_code == 200, renewed.text
    [current] = [
        row
        for row in (await read(client, "inbox", headers))["items"]
        if row["action_id"] == first["action"]["action_id"]
    ]
    assert (
        current["approval_id"] == renewed.json()["approval_id"] != first["approval"]["approval_id"]
    )
    assert current["review_revision"] > first["approval"]["review_revision"]
    refreshed = (await client.get(path)).json()
    reject = approve(record, refreshed)
    reject["command"]["operation"] = "reject"
    assert (await client.post(commands, json=reject)).status_code == 200
    remaining = await read(client, "inbox", headers)
    assert [item["approval_id"] for item in remaining["items"]] == [
        second["approval"]["approval_id"]
    ]
    with monkeypatch.context() as time:
        time.setattr(
            ledger.SQLiteLedger, "_now", staticmethod(lambda: second["approval"]["expires_at"])
        )
        assert (await read(client, "inbox", headers))["items"] == []
        expired = await read(client, second_path, headers)
        assert second["approval"]["review_context"]
        assert expired["action"] == second["action"]
        assert expired["approval"] == {**second["approval"], "review_context": None}
        assert (
            error(
                await client.get("inbox?filter=decisions&after=" + cursor, headers=headers),
                409,
                "not_applied",
            )
            == "inbox_cursor_stale"
        )


@pytest.mark.asyncio
async def test_exact_native_approval_two_consumers_replay_and_combined_accounting(surface):
    record, detail, path, command_path = await prepared(surface)
    assert detail["action"]["payload"]["account_id"] == surface.users[0].id
    assert detail["action"]["payload"]["body"].endswith("text")
    first = approve(record, detail)
    second = {**first, "command_id": str(uuid4())}
    responses = await asyncio.gather(
        surface.client.post(command_path, json=first),
        surface.client.post(command_path, json=second),
    )
    assert sorted(r.status_code for r in responses) == [200, 409], [r.text for r in responses]
    final = await eventually(
        surface.client, path, lambda d: d["attempt"] and d["attempt"]["outcome"] == "succeeded"
    )
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1
    replay = await surface.client.post(command_path, json=first)
    assert replay.status_code == 200 and replay.headers["x-responsibility-duplicate"] == "true"
    original = await surface.client.get(command_path + "/" + first["command_id"])
    assert original.json() == responses[0].json()
    accounting = (
        await surface.client.get("responsibilities/" + record["responsibility_id"] + "/accounting")
    ).json()
    assert (
        accounting["protocol_version"] == "1.1"
        and accounting["coverage"] == "planning_preparation_effect_recovery"
    )
    assert all(type(unit["consumed"]) is str for unit in accounting["units"])
    assert "payer_id" not in json.dumps(accounting)
    assert final["parent"]["state"] == "waiting"


@pytest.mark.asyncio
async def test_native_scope_session_digest_and_strict_json_cannot_authorize(surface):
    record, detail, path, command_path = await prepared(surface)
    c = surface.client
    for target in (path, paths(record)[0], command_path + "/" + str(uuid4())):
        response = await c.get(target, headers=surface.headers[1])
        assert response.status_code == 404 and record["responsibility_id"] not in response.text
    valid = approve(record, detail)
    for field, value in (
        ("digest", "f" * 64),
        ("review_context", "forged"),
        ("expected_scope_version", 99),
    ):
        response = await c.post(
            command_path,
            json={
                **valid,
                "command_id": str(uuid4()),
                "command": {**valid["command"], field: value},
            },
        )
        assert response.status_code == 409 and response.json()["outcome"] == "rejected", (
            response.text
        )
    for body in (
        json.dumps(valid)[:-1] + ',"command_id":"duplicate"}',
        json.dumps({**valid, "actor_id": surface.users[0].id}),
        json.dumps({**valid, "command": {"operation": "message.send"}}),
        json.dumps({**valid, "command": {**valid["command"], "review_context": "é"}}),
        '"' + "x" * 33000 + '"',
    ):
        response = await c.post(command_path, content=body)
        assert error(response, 422, "not_applied") == "invalid_request"
        assert "Full subject" not in response.text
    # A separately valid native session cannot reuse another session's review.
    from jose import jwt

    from deeptutor.services import auth

    claims = jwt.decode(
        surface.headers[0]["Authorization"][7:], auth.AUTH_SECRET, algorithms=[auth._ALGORITHM]
    )
    claims["synthetic_session_nonce"] = str(uuid4())
    token = jwt.encode(claims, auth.AUTH_SECRET, algorithm=auth._ALGORITHM)
    response = await c.post(command_path, json=valid, headers={"Authorization": "Bearer " + token})
    assert response.status_code == 409, response.text
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_outside_catalogue_request_has_an_original_refusal_and_cannot_prepare(surface):
    c = surface.client
    admitted = await c.post("commands", json=admit().model_dump(mode="json"))
    assert admitted.status_code == 200, admitted.text
    record = admitted.json()["record"]
    summary_path, command_path = paths(record)
    expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    request = command(
        "request_intent",
        request_id=str(uuid4()),
        permission_name="Excluded destination fixture",
        accept_preparation=True,
        forward_expires_at=expiry,
        recovery_expires_at=expiry,
        draft=dict(
            operation="message.send",
            target="test-recipient",
            audience="test-excluded-audience",
            subject="Excluded subject",
            body="Excluded body",
        ),
        **cut(record),
    )
    rejected = await c.post(command_path, json=request)
    assert rejected.status_code == 409, rejected.text
    receipt = rejected.json()
    assert receipt["reason"] == "unsupported_target" and receipt["intent_id"] is None
    assert "test-excluded-audience" not in rejected.text
    assert "Excluded subject" not in rejected.text
    receipt_path = command_path + "/" + request["command_id"]
    assert (await c.get(receipt_path)).json() == receipt
    assert (await c.get(receipt_path, headers=surface.headers[1])).status_code == 404
    replay = await c.post(command_path, json=request)
    assert replay.status_code == 409 and replay.json() == {**receipt, "duplicate": True}
    repeat = await c.post(command_path, json={**request, "command_id": str(uuid4())})
    assert repeat.status_code == 409 and repeat.json()["reason"] == "unsupported_target"
    assert (await c.get(summary_path)).json()["intents"] == []
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_unknown_adapter_cannot_borrow_an_exact_approval(surface, tmp_path):
    from deeptutor.services.responsibility.effects_config import effects_path

    record, detail, path, command_path = await prepared(surface)
    config = effects_path(tmp_path)
    original = config.read_bytes()
    data = json.loads(original)
    data["catalogue_version"] = "unqualified-adapter"
    c = surface.client
    try:
        config.write_text(json.dumps(data), encoding="utf-8")
        response = await c.post(command_path, json=approve(record, detail))
        assert error(response, 503, "not_applied") == "effects_binding_mismatch"
        assert "unqualified-adapter" not in response.text
    finally:
        config.write_bytes(original)
    still_pending = (await c.get(path)).json()
    assert still_pending["approval"]["status"] == "pending"
    assert still_pending["attempt"] is None
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
@pytest.mark.parametrize("after_invocation", [False, True], ids=["before-call", "after-call"])
async def test_registration_change_at_receiver_cut_keeps_original_receipt(
    surface, tmp_path, monkeypatch, after_invocation
):
    from deeptutor.services.responsibility.config import registration_path

    record, detail, path, command_path = await prepared(surface)
    runtime = surface.owner._effects_runtime
    registration = registration_path(tmp_path)
    original = registration.read_bytes()
    accept = runtime.receiver._accept
    append = runtime.receiver._append
    cut_reached = Event()

    def append_and_withdraw(value, **kwargs):
        result = append(value, **kwargs)
        if after_invocation and value["kind"] == "invocation":
            registration.write_bytes(b"{}")
            cut_reached.set()
        return result

    def accept_with_changed_registration(admission, validate):
        try:
            if not after_invocation:
                registration.write_bytes(b"{}")
                cut_reached.set()
            return accept(admission, validate)
        finally:
            registration.write_bytes(original)

    monkeypatch.setattr(runtime.receiver, "_append", append_and_withdraw)
    monkeypatch.setattr(runtime.receiver, "_accept", accept_with_changed_registration)
    c = surface.client
    approval = approve(record, detail)
    approved = await c.post(command_path, json=approval)
    assert approved.status_code == 200, approved.text
    final = await eventually(
        c,
        path + "?include_decision=true",
        lambda value: value["attempt"] and value["attempt"]["outcome"] == "failed",
    )
    assert cut_reached.is_set()
    assert final["attempt"]["observed_invocations"] == int(after_invocation)
    assert final["attempt"]["committed_effects"] == 0
    assert final["attempt"]["usage_state"] == "final"
    assert final["attempt"]["stop_state"] == "stopped"
    assert final["decision_availability"] == (
        "unavailable" if after_invocation else "blocked_before_invocation"
    )
    legacy = (await c.get(path)).json()
    assert "decision_availability" not in legacy and legacy["attempt"] == final["attempt"]
    assert (await c.get(command_path + "/" + approval["command_id"])).json() == approved.json()
    replay = await c.post(command_path, json=approval)
    assert replay.json() == {**approved.json(), "duplicate": True}
    repeated = await c.post(command_path, json={**approval, "command_id": str(uuid4())})
    assert repeated.status_code == 409
    lookup = await c.post(
        command_path,
        json=command(
            "lookup",
            intent_id=detail["intent"]["intent_id"],
            action_id=detail["action"]["action_id"],
            **cut(record),
        ),
    )
    assert lookup.status_code == 200, lookup.text
    checked = await eventually(c, path, lambda value: value["lookups"][0]["state"] != "pending")
    assert checked["attempt"] == final["attempt"]
    assert [entry["invocations"] for entry in runtime.receiver._operations.values()] == (
        [1] if after_invocation else []
    )


@pytest.mark.asyncio
async def test_revoked_permission_keeps_exact_review_readable_without_a_decision(surface):
    record, detail, path, command_path = await prepared(surface)
    c = surface.client
    revoked = await c.post(
        command_path,
        json=command(
            "revoke_permission",
            intent_id=detail["intent"]["intent_id"],
            permission_id=detail["permission"]["permission_id"],
            stop_recovery=False,
            **cut(record),
        ),
    )
    assert revoked.status_code == 200, revoked.text
    current = await c.get(path + "?include_decision=true")
    assert current.status_code == 200, current.text
    saved = current.json()
    assert saved["decision_availability"] == "permission_refused"
    assert saved["action"] == detail["action"]
    assert saved["approval"]["review_context"] is None
    assert saved["attempt"] is None
    assert "decision_availability" not in (await c.get(path)).json()
    rejected = await c.post(command_path, json=approve(record, detail))
    assert rejected.status_code == 409, rejected.text
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_lost_result_original_lookup_never_resends_and_permission_can_stop_checks(surface):
    record, detail, path, command_path = await prepared(surface, operation="document.update")
    runtime = surface.owner._effects_runtime
    from tests.responsibility.test_u2_http import read, reviewed

    inbox = "inbox?filter=reconciliation"
    headers = await reviewed(surface.client)
    runtime.receiver.scenario = "lost_result"
    runtime.receiver.completion_gate = gate = Event()
    try:
        response = await surface.client.post(command_path, json=approve(record, detail))
        assert response.status_code == 200
        unknown = await eventually(surface.client, path, lambda d: d["attempt"] is not None)
        assert unknown["attempt"]["outcome"] == "unknown"
        assert (await read(surface.client, inbox, headers))["items"] == []
    finally:
        gate.set()
    pending = await eventually(surface.client, inbox, lambda d: bool(d["items"]), headers=headers)
    assert [(item["kind"], item["attempt_id"], item["outcome"]) for item in pending["items"]] == [
        ("reconciliation", unknown["attempt"]["attempt_id"], "unknown")
    ]
    original = pending["items"][0]
    assert original["responsibility_id"] == record["responsibility_id"]
    assert original["scope_version"] == record["scope_version"]
    assert original["action_id"] == detail["action"]["action_id"]
    assert original["approval_id"] == detail["approval"]["approval_id"]
    assert original["intent_id"] == detail["intent"]["intent_id"]
    assert original["operation"] == "document.update"
    outsider = await reviewed(surface.client, surface.headers[1])
    assert (await read(surface.client, inbox, outsider))["items"] == []
    assert (await read(surface.client, inbox, headers))["items"] == [original]
    lookup = command(
        "lookup",
        intent_id=detail["intent"]["intent_id"],
        action_id=detail["action"]["action_id"],
        **cut(record),
    )
    held = runtime.dispatcher.reserve("lookup")
    busy = await surface.client.post(command_path, json=lookup)
    assert busy.status_code == 409 and busy.json()["reason"] == "lookup_busy"
    assert (
        await surface.client.get(command_path + "/" + lookup["command_id"])
    ).json() == busy.json()
    held.close()
    # Capacity returning cannot reinterpret an original refusal as consent.
    assert (await surface.client.post(command_path, json=lookup)).json()["reason"] == "lookup_busy"
    lookup["command_id"] = str(uuid4())
    response = await surface.client.post(command_path, json=lookup)
    assert response.status_code == 200, response.text
    final = await eventually(surface.client, path, lambda d: d["attempt"]["outcome"] == "succeeded")
    assert len(final["lookups"]) == 1
    assert (await read(surface.client, inbox, headers))["items"] == []
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1
    assert (await surface.client.post(command_path, json=lookup)).headers[
        "x-responsibility-duplicate"
    ] == "true"
    stopped = await surface.client.post(
        command_path,
        json=command(
            "stop_outcome_checks",
            intent_id=detail["intent"]["intent_id"],
            permission_id=detail["permission"]["permission_id"],
            **cut(record),
        ),
    )
    assert stopped.status_code == 200
    refused = await surface.client.post(command_path, json={**lookup, "command_id": str(uuid4())})
    assert (
        refused.status_code == 409 and refused.json()["reason"] == "recovery_permission_not_current"
    )
    assert len(runtime.receiver._operations) == 1


@pytest.mark.asyncio
async def test_native_history_keeps_old_exact_payload_and_decisions_readonly(surface):
    record, first, path, commands = await prepared(surface)
    c, owner = surface.client, surface.owner
    held = owner._effects_runtime.receiver.reserve()
    try:
        approved = approve(record, first)
        assert (await c.post(commands, json=approved)).status_code == 200
        renewed = await c.post(
            commands,
            json=command(
                "renew_review",
                intent_id=first["intent"]["intent_id"],
                action_id=first["action"]["action_id"],
                **cut(record),
            ),
        )
        assert renewed.status_code == 200, renewed.text
        old_review = (
            await c.get(path, params={"approval_id": first["approval"]["approval_id"]})
        ).json()
        assert old_review["historical"] and old_review["approval"]["decision"] == "approved"
        assert (
            old_review["approval"]["status"] == "invalidated"
            and old_review["approval"]["consumed_at"] is None
        )
        assert old_review["approval"]["review_context"] is None and old_review["attempt"] is None
        assert all(review["review_context"] is None for review in old_review["approval_history"])
        expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
        draft = dict(
            operation="document.update",
            target="test-document",
            expected_version=1,
            content="The second complete version",
        )
        revised = await c.post(
            commands,
            json=command(
                "revise_intent",
                intent_id=first["intent"]["intent_id"],
                expected_generation=1,
                permission_name="One document test",
                accept_preparation=True,
                forward_expires_at=expiry,
                recovery_expires_at=expiry,
                draft=draft,
                **cut(record),
            ),
        )
        assert revised.status_code == 200, revised.text
        await asyncio.sleep(0.51)
        worker = await hello(owner)
        claim = await owner.worker_effect_command(
            worker,
            EffectPreparationEnvelope(
                **command("claim", intent_id=first["intent"]["intent_id"], generation=2)
            ),
        )
        result = await owner.worker_effect_command(
            worker,
            EffectPreparationEnvelope(
                **command(
                    "propose",
                    intent_id=first["intent"]["intent_id"],
                    generation=2,
                    preparation_no=claim.preparation_no,
                    fence=claim.fence,
                    draft=claim.draft.model_dump(mode="json"),
                    fixture_units=1,
                )
            ),
        )
        assert result.outcome == "applied"
        current = (await c.get(path)).json()
        assert (
            not current["historical"]
            and current["action"]["payload"]["content"] == draft["content"]
        )
        assert [entry["generation"] for entry in current["action_history"]] == [2, 1]
        previous = (await c.get(path, params={"action_id": first["action"]["action_id"]})).json()
        assert previous["historical"] and previous["intent"]["generation"] == 2
        assert previous["action"]["payload"] == first["action"]["payload"]
        assert previous["permission"]["permission_id"] == first["permission"]["permission_id"]
        assert previous["approval"]["review_context"] is None
        stale = {**approved, "command_id": str(uuid4())}
        assert (await c.post(commands, json=stale)).status_code == 409
        for headers, params in (
            (surface.headers[1], {"action_id": first["action"]["action_id"]}),
            (
                surface.headers[0],
                {
                    "action_id": current["action"]["action_id"],
                    "approval_id": first["approval"]["approval_id"],
                },
            ),
        ):
            assert (await c.get(path, params=params, headers=headers)).status_code == 404
        assert not owner._effects_runtime.receiver._operations
    finally:
        held.close()
