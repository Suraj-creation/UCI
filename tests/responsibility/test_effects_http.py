"""Exact test actions over real native authentication and canonical storage."""

import asyncio
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
import hashlib
import json
import sqlite3
from threading import Event
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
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
        binding = effects_file(marker, registration, accounting)
        binding["targets"].append(
            dict(
                account_id=uids[1],
                operation="message.send",
                target="test-recipient",
                audience="test-foreign-account-audience",
            )
        )
        write_effects(binding)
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


async def prepared(
    surface,
    *,
    operation="message.send",
    record=None,
    worker=None,
    forward_expires_at=None,
    recovery_expires_at=None,
    exact_draft=None,
):
    c = surface.client
    if record is None:
        admitted = await c.post("commands", json=admit().model_dump(mode="json"))
        assert admitted.status_code == 200, admitted.text
        record = admitted.json()["record"]
    summary_path, command_path = paths(record)
    summary = await c.get(summary_path)
    assert summary.status_code == 200 and summary.json()["provider_available"], summary.text
    draft = exact_draft or (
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
            forward_expires_at=forward_expires_at or expiry,
            recovery_expires_at=recovery_expires_at or expiry,
            draft=draft,
            **cut(record),
        ),
    )
    assert requested.status_code == 200, requested.text
    intent_id = requested.json()["intent_id"]
    worker = worker or await hello(surface.owner)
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
@pytest.mark.parametrize("operation", ["message.send", "document.update"])
async def test_exact_native_review_expiry_is_opt_in_and_read_only(surface, monkeypatch, operation):
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from tests.responsibility.test_u2_http import read, reviewed

    client = surface.client
    headers = await reviewed(client)
    record, saved, path, commands = await prepared(surface, operation=operation)
    inbox = await read(client, "inbox?filter=decisions", headers)
    [pin] = inbox["items"]
    ids = {key: pin[key] for key in ("action_id", "approval_id")}
    assert pin["intent_id"] == saved["intent"]["intent_id"]
    assert pin["review_revision"] == saved["approval"]["review_revision"]
    assert pin["expires_at"] == saved["approval"]["expires_at"]
    deadline = datetime.fromisoformat(pin["expires_at"])
    decision = "?include_decision=true"
    opted = decision + "&include_review_expiry=true"
    pinned = opted + "&" + "&".join(f"{key}={value}" for key, value in ids.items())

    def receipt_count():
        with closing(sqlite3.connect(surface.db.as_uri() + "?mode=ro", uri=True)) as db:
            return db.execute("SELECT count(*) FROM effect_command_receipts").fetchone()[0]

    before_count = receipt_count()
    parent_path = "responsibilities/" + record["responsibility_id"]
    accounting = await read(client, parent_path + "/accounting", headers)
    accounting.pop("observed_at")
    with monkeypatch.context() as time:
        current = deadline - timedelta(microseconds=1)
        time.setattr(SQLiteLedger, "_now", staticmethod(lambda: current.isoformat()))
        live = await read(client, path + pinned, headers)
        assert live == await read(client, path + opted, headers)
        assert live == await read(client, path + decision + "&unknown_opt_in=true", headers)
        assert live["decision_availability"] == "review_required"
        assert live["approval"]["review_context"]
        assert await read(client, "inbox?filter=decisions", headers) == inbox
        envelope = approve(record, live)
        with monkeypatch.context() as crossing:
            crossing.setattr(surface.owner._effects_runtime, "_context", lambda *_: None)
            missing = await read(client, path + pinned, headers)
            assert missing["decision_availability"] == "unavailable"
            assert missing["approval"]["review_context"] is None

        for current in (deadline, deadline + timedelta(microseconds=1)):
            legacy_wire = await client.get(path, headers=headers)
            flag_alone = await client.get(
                path + "?include_review_expiry=true&include_cost=true", headers=headers
            )
            assert legacy_wire.status_code == flag_alone.status_code == 200
            assert legacy_wire.content == flag_alone.content
            legacy = legacy_wire.json()
            unavailable = {**legacy, "decision_availability": "unavailable"}
            decision_wire = await client.get(path + decision, headers=headers)
            flag_off = await client.get(
                path + decision + "&include_review_expiry=false", headers=headers
            )
            assert decision_wire.status_code == flag_off.status_code == 200
            assert decision_wire.content == flag_off.content
            assert decision_wire.json() == unavailable
            expired = await read(client, path + pinned, headers)
            assert expired == await read(client, path + opted, headers)
            assert expired == {**legacy, "decision_availability": "review_expired"}
            assert expired == {
                **live,
                "decision_availability": "review_expired",
                "approval": {**live["approval"], "review_context": None},
            }
            assert expired["approval"]["status"] == "pending"
            assert expired["approval"]["decision"] is None and expired["attempt"] is None
            assert (await read(client, "inbox?filter=decisions", headers))["items"] == []
            cost = await read(client, path + pinned + "&include_cost=true", headers)
            if operation == "message.send":
                legacy_cost = await read(client, path + decision + "&include_cost=true", headers)
                quote = legacy_cost["work_cost"]
                assert quote["deadline"] == pin["expires_at"] and quote["attempt_id"] is None
                for unit in ("accounted_bytes", "test_units"):
                    assert [quote[unit][key] for key in ("counted", "reserved", "held")] == [
                        "0"
                    ] * 3
                assert legacy_cost == {**unavailable, "work_cost": quote}
                assert cost == {**expired, "work_cost": quote}
            else:
                assert cost == expired
        assert receipt_count() == before_count
        after_accounting = await read(client, parent_path + "/accounting", headers)
        after_accounting.pop("observed_at")
        assert after_accounting == accounting
        assert not surface.owner._effects_runtime.receiver._operations

        response = await client.post(commands, json=envelope, headers=headers)
        assert response.status_code == 409, response.text
        original = response.json()
        assert original["outcome"] == "rejected" and original["reason"] == "review_context_required"
        assert await read(client, commands + "/" + envelope["command_id"], headers) == original
        duplicate = await client.post(commands, json=envelope, headers=headers)
        assert duplicate.status_code == 409 and duplicate.json() == {**original, "duplicate": True}
        assert duplicate.headers["x-responsibility-duplicate"] == "true"
        assert receipt_count() == before_count + 1
        assert (await read(client, path + pinned, headers))["attempt"] is None
        assert not surface.owner._effects_runtime.receiver._operations

    renewed = await client.post(
        commands,
        headers=headers,
        json=command(
            "renew_review", intent_id=pin["intent_id"], action_id=pin["action_id"], **cut(record)
        ),
    )
    assert renewed.status_code == 200, renewed.text
    fresh = await read(client, path + opted, headers)
    assert fresh["decision_availability"] == "review_required"
    assert fresh["approval"]["approval_id"] == renewed.json()["approval_id"] != pin["approval_id"]
    response = await client.post(commands, json=approve(record, fresh), headers=headers)
    assert response.status_code == 200, response.text
    final = await eventually(
        client,
        path + opted,
        lambda d: d["attempt"] and d["attempt"]["outcome"] == "succeeded",
    )
    assert (
        final["approval"]["status"] == "consumed"
        and final["decision_availability"] == "unavailable"
    )
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1
    assert len(surface.owner._effects_runtime.receiver._operations) == 1


@pytest.mark.asyncio
async def test_expired_review_requires_current_exact_identity_and_authority(
    surface, monkeypatch, tmp_path
):
    from jose import jwt

    from deeptutor.multi_user import grants
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.workspace import get_content_workspace_service
    from tests.responsibility.test_u2_http import read, reviewed

    client = surface.client
    record, old, path, commands = await prepared(surface, operation="document.update")
    reviewed_headers = await reviewed(client)
    opted = path + "?include_decision=true&include_review_expiry=true"
    action = old["action"]["action_id"]
    pin = opted + "&action_id=" + action + "&approval_id=" + old["approval"]["approval_id"]
    current = old["approval"]["expires_at"]
    monkeypatch.setattr(SQLiteLedger, "_now", staticmethod(lambda: current))
    assert (await read(client, pin, reviewed_headers))["decision_availability"] == "review_expired"

    outsider = await reviewed(client, surface.headers[1])
    assert error(await client.get(pin, headers=outsider), 404, "not_applied") == "not_found"
    with user_context(surface.users[0]):
        workspace = get_content_workspace_service().create_workspace("Other")["workspace_id"]
    wrong_workspace = await reviewed(client, {"x-deeptutor-workspace": workspace})
    assert error(await client.get(pin, headers=wrong_workspace), 404, "not_applied") == "not_found"
    assert (
        error(
            await client.get(
                pin,
                headers={
                    **wrong_workspace,
                    "X-Responsibility-Context": reviewed_headers["X-Responsibility-Context"],
                },
            ),
            403,
            "not_applied",
        )
        == "scope_denied"
    )

    claims = jwt.get_unverified_claims(surface.headers[0]["Authorization"].split()[1])
    claims["exp"] = int((datetime.now(UTC) - timedelta(minutes=1)).timestamp())
    expired_token = jwt.encode(claims, auth.AUTH_SECRET, algorithm=auth._ALGORITHM)
    denied = await client.get(pin, headers={"Authorization": "Bearer " + expired_token})
    assert error(denied, 401, "not_applied") == "authentication_required"
    uid = surface.users[0].id
    grants.save_grant(uid, grants.learner_grant(uid))
    try:
        assert error(await client.get(pin), 403, "not_applied") == "access_denied"
    finally:
        grants.save_grant(uid, grants.empty_grant(uid))

    await surface.owner.close()
    container = surface.app.state.application_container
    inspection_owner = ResponsibilityOwner(
        tmp_path,
        {"mode": "inspection", "profile": "evaluation-v1"},
        workers=1,
        reload=False,
        native_enabled=container.responsibility_access.enabled,
        access=container.responsibility_access,
    )
    container.responsibility_owner = inspection_owner
    try:
        await inspection_owner.start()
        assert (await read(client, "availability", reviewed_headers))["read_only"]
        inspection = await read(client, pin, reviewed_headers)
        assert inspection["decision_availability"] == "unavailable"
        assert inspection["approval"]["review_context"] is None
    finally:
        await inspection_owner.close()
    await surface.restart()
    assert (await read(client, pin, reviewed_headers))["decision_availability"] == "review_expired"

    renewed = await client.post(
        commands,
        headers=reviewed_headers,
        json=command(
            "renew_review", intent_id=old["intent"]["intent_id"], action_id=action, **cut(record)
        ),
    )
    assert renewed.status_code == 200, renewed.text
    fresh = await read(client, opted, reviewed_headers)
    assert (
        fresh["decision_availability"] == "review_required" and fresh["approval"]["review_context"]
    )
    assert (
        fresh["approval"]["approval_id"]
        == renewed.json()["approval_id"]
        != old["approval"]["approval_id"]
    )
    historical = await read(client, pin, reviewed_headers)
    assert historical["historical"] and historical["decision_availability"] == "unavailable"
    assert historical["approval"]["approval_id"] == old["approval"]["approval_id"]

    current = fresh["approval"]["expires_at"]
    for operation in ("pause", "resume"):
        changed = await client.post(
            "commands",
            headers=reviewed_headers,
            json=command(operation, responsibility_id=record["responsibility_id"], **cut(record)),
        )
        assert changed.status_code == 200, changed.text
        record = changed.json()["record"]
        legacy = await read(client, path + "?include_decision=true", reviewed_headers)
        assert legacy == await read(client, opted, reviewed_headers)
        assert legacy["approval"]["review_context"] is None

    changed = await client.post(
        "commands",
        headers=reviewed_headers,
        json=command(
            "revise",
            responsibility_id=record["responsibility_id"],
            **cut(record),
            scope={**admit().model_dump(mode="json")["command"]["scope"], "title": "New scope"},
        ),
    )
    assert changed.status_code == 200, changed.text
    legacy = await read(client, path + "?include_decision=true", reviewed_headers)
    assert legacy == await read(client, opted, reviewed_headers)
    assert legacy["decision_availability"] != "review_expired"
    assert legacy["approval"]["review_context"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize("cap", ["grant", "profile", "revoked"])
async def test_review_expiry_keeps_forward_authority_precedence(surface, monkeypatch, cap):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    deadline = (datetime.now(UTC) + timedelta(seconds=60)).isoformat()
    if cap == "profile":
        monkeypatch.setattr(surface.owner._ledger._effects, "profile_expiry", deadline)
    record, detail, path, commands = await prepared(
        surface,
        forward_expires_at=deadline if cap in ("grant", "profile") else None,
        recovery_expires_at=deadline if cap == "profile" else None,
    )
    client = surface.client
    if cap == "revoked":
        revoked = await client.post(
            commands,
            json=command(
                "revoke_permission",
                intent_id=detail["intent"]["intent_id"],
                permission_id=detail["permission"]["permission_id"],
                stop_recovery=False,
                **cut(record),
            ),
        )
        assert revoked.status_code == 200, revoked.text
    else:
        assert detail["approval"]["expires_at"] == deadline
    query = path + "?include_decision=true&include_cost=true"
    for now in (
        datetime.fromisoformat(detail["approval"]["expires_at"]),
        datetime.fromisoformat(detail["approval"]["expires_at"]) + timedelta(microseconds=1),
    ):
        monkeypatch.setattr(SQLiteLedger, "_now", staticmethod(lambda now=now: now.isoformat()))
        legacy = (await client.get(query)).json()
        assert legacy == (await client.get(query + "&include_review_expiry=true")).json()
        assert legacy["decision_availability"] == (
            "unavailable" if cap == "profile" else "permission_refused"
        )
        assert legacy["action"] == detail["action"]
        assert legacy["approval"]["review_context"] is None and legacy["attempt"] is None
    assert not surface.owner._effects_runtime.receiver._operations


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
        rejected_review = await read(
            client, path + "?include_decision=true&include_review_expiry=true", headers
        )
        assert rejected_review["approval"]["status"] == "rejected"
        assert rejected_review["approval"]["review_context"] is None
        assert rejected_review["decision_availability"] == "unavailable"
        expired = await read(client, second_path, headers)
        reason = await read(
            client, second_path + "?include_decision=true&include_review_expiry=true", headers
        )
        assert reason == {**expired, "decision_availability": "review_expired"}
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
@pytest.mark.parametrize("audience", ["test-excluded-audience", "test-foreign-account-audience"])
async def test_outside_catalogue_request_has_an_original_refusal_and_cannot_prepare(
    surface, audience
):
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
            audience=audience,
            subject="Excluded subject",
            body="Excluded body",
        ),
        **cut(record),
    )
    rejected = await c.post(command_path, json=request)
    assert rejected.status_code == 409, rejected.text
    receipt = rejected.json()
    assert receipt["reason"] == "unsupported_target" and receipt["intent_id"] is None
    assert audience not in rejected.text
    if audience == "test-foreign-account-audience":
        assert any(
            t.account_id == surface.users[1].id and t.audience == audience
            for t in surface.owner._effects_binding.targets
        )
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
@pytest.mark.parametrize(
    ("after_invocation", "meter_change"),
    [(False, False), (True, False), (False, True)],
    ids=["before-call", "after-call", "meter-pin"],
)
async def test_binding_change_at_receiver_cut_keeps_original_receipt(
    surface, tmp_path, monkeypatch, after_invocation, meter_change
):
    from deeptutor.services.responsibility.config import registration_path
    from deeptutor.services.responsibility.effects_config import effects_path

    record, detail, path, command_path = await prepared(surface)
    runtime = surface.owner._effects_runtime
    binding_path = effects_path(tmp_path) if meter_change else registration_path(tmp_path)
    original = binding_path.read_bytes()
    accept = runtime.receiver._accept
    append = runtime.receiver._append
    cut_reached = Event()

    def append_and_withdraw(value, **kwargs):
        result = append(value, **kwargs)
        if after_invocation and value["kind"] == "invocation":
            binding_path.write_bytes(b"{}")
            cut_reached.set()
        return result

    def accept_with_changed_registration(admission, validate):
        try:
            if not after_invocation:
                binding_path.write_bytes(
                    original.replace(
                        b'"dispatch_fixture_units": 16', b'"dispatch_fixture_units": 17'
                    )
                    if meter_change
                    else b"{}"
                )
                assert binding_path.read_bytes() != original
                cut_reached.set()
            return accept(admission, validate)
        finally:
            binding_path.write_bytes(original)

    monkeypatch.setattr(runtime.receiver, "_append", append_and_withdraw)
    monkeypatch.setattr(runtime.receiver, "_accept", accept_with_changed_registration)
    c = surface.client
    approval = approve(record, detail)
    approved = await c.post(command_path, json=approval)
    assert approved.status_code == 200, approved.text
    final = await eventually(
        c,
        path + "?include_decision=true&include_cost=true",
        lambda value: value["attempt"] and value["attempt"]["outcome"] == "failed",
    )
    assert cut_reached.is_set()
    assert final["attempt"]["observed_invocations"] == int(after_invocation)
    assert final["attempt"]["committed_effects"] == 0
    assert final["attempt"]["usage_state"] == "final"
    assert final["attempt"]["stop_state"] == "stopped"
    assert final["work_cost"]["test_units"]["counted"] == str(int(after_invocation))
    assert final["work_cost"]["test_units"]["held"] == "0"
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
@pytest.mark.parametrize("first_stored", [True, False])
async def test_message_request_rewrap_after_lost_response_and_parent_change(surface, first_stored):
    client = surface.client
    admitted = await client.post("commands", json=admit().model_dump(mode="json"))
    record = admitted.json()["record"]
    summary, commands = paths(record)
    expiry = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
    item = command(
        "request_intent",
        request_id=str(uuid4()),
        permission_name="One synthetic message",
        accept_preparation=True,
        forward_expires_at=expiry,
        recovery_expires_at=expiry,
        draft=dict(
            operation="message.send",
            target="test-recipient",
            audience="test-audience",
            subject="Safe subject",
            body="Safe body",
        ),
        **cut(record),
    )

    async def lose_response(scope, receive, send):
        if not first_stored:
            raise ConnectionResetError("before owner ingress")

        async def drop(message):
            if message["type"] == "http.response.start":
                raise ConnectionResetError("after owner commit")
            await send(message)

        await surface.app(scope, receive, drop)

    async with AsyncClient(
        transport=ASGITransport(app=lose_response),
        base_url=client.base_url,
        headers=surface.headers[0],
    ) as offline:
        with pytest.raises(ConnectionResetError):
            await offline.post(commands, json=item)
    receipt_url = commands + "/" + item["command_id"]
    response = await client.get(receipt_url)
    if first_stored:
        assert response.status_code == 200 and response.json()["reason"] == "intent_requested"
    else:
        assert error(response, 503, "unknown") == "original_unresolved"
        first = await client.post(commands, json=item)
        assert first.status_code == 200, first.text
        response = first
    original = response.json()
    assert (await client.get(receipt_url, headers=surface.headers[1])).status_code == 404
    paused = await client.post(
        "commands",
        json=command("pause", responsibility_id=record["responsibility_id"], **cut(record)),
    )
    assert paused.status_code == 200, paused.text
    repeated = {**item, "command_id": str(uuid4())}
    replay = await client.post(commands, json=repeated)
    assert replay.status_code == 200, replay.text
    assert replay.json() == {**original, "command_id": repeated["command_id"]}
    changed = {**item["command"], **cut(paused.json()["record"])}
    conflict = await client.post(
        commands, json={**item, "command_id": str(uuid4()), "command": changed}
    )
    assert conflict.status_code == 409 and conflict.json()["reason"] == "request_conflict"
    assert [row["intent_id"] for row in (await client.get(summary)).json()["intents"]] == [
        original["intent_id"]
    ]
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_refused_message_request_does_not_become_new_authority(surface, monkeypatch):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.responsibility.effects_store import EffectStore
    from deeptutor.services.workspace import get_content_workspace_service

    client = surface.client
    parent = await client.post("commands", json=admit().model_dump(mode="json"))
    record = parent.json()["record"]
    summary, commands = paths(record)
    expiry = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
    item = command(
        "request_intent",
        request_id=str(uuid4()),
        permission_name="Original message",
        accept_preparation=True,
        forward_expires_at=expiry,
        recovery_expires_at=expiry,
        draft=dict(
            operation="message.send",
            target="test-recipient",
            audience="test-audience",
            subject="Safe subject",
            body="Safe body",
        ),
        **cut(record),
    )
    with monkeypatch.context() as fault:
        fault.setattr(EffectStore, "_operational_refusal", lambda *_: "handoff_capacity_exhausted")
        refused = await client.post(commands, json=item)
    assert refused.status_code == 409 and refused.json()["reason"] == "handoff_capacity_exhausted"
    repeated = {**item, "command_id": str(uuid4())}
    replay = await client.post(commands, json=repeated)
    assert replay.status_code == 409, replay.text
    assert replay.json() == {**refused.json(), "command_id": repeated["command_id"]}
    assert (await client.get(commands + "/" + repeated["command_id"])).json() == replay.json()
    assert (await client.get(summary)).json()["intents"] == []
    with user_context(surface.users[0]):
        workspace = get_content_workspace_service().create_workspace("Separate G3 scope")
    workspace_headers = {"x-deeptutor-workspace": workspace["workspace_id"]}
    for headers in (workspace_headers, surface.headers[1]):
        assert (
            await client.get(commands + "/" + item["command_id"], headers=headers)
        ).status_code == 404
        scoped_parent = await client.post(
            "commands", headers=headers, json=admit().model_dump(mode="json")
        )
        assert scoped_parent.status_code == 200, scoped_parent.text
        _, scoped_commands = paths(scoped_parent.json()["record"])
        scoped = await client.post(scoped_commands, headers=headers, json=item)
        assert scoped.status_code == 200 and scoped.json()["intent_id"], scoped.text
        assert (
            await client.get(scoped_commands + "/" + item["command_id"], headers=headers)
        ).json() == scoped.json()
    distinct = []
    for _ in range(2):
        new = await client.post(
            commands,
            json={
                **item,
                "command_id": str(uuid4()),
                "command": {**item["command"], "request_id": str(uuid4())},
            },
        )
        assert new.status_code == 200, new.text
        distinct.append(new.json()["intent_id"])
    assert len(set(distinct)) == 2
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_lost_result_original_lookup_never_resends_and_permission_can_stop_checks(
    surface, monkeypatch
):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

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
    with monkeypatch.context() as time:
        time.setattr(SQLiteLedger, "_now", staticmethod(lambda: detail["approval"]["expires_at"]))
        query = path + "?include_decision=true"
        previous = await read(surface.client, query, headers)
        assert previous == await read(
            surface.client, query + "&include_review_expiry=true", headers
        )
        assert previous["attempt"] == unknown["attempt"]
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
async def test_native_history_keeps_old_exact_payload_and_decisions_readonly(surface, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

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
        query = {"include_decision": "true", "include_review_expiry": "true"}
        with monkeypatch.context() as time:
            time.setattr(
                SQLiteLedger, "_now", staticmethod(lambda: first["approval"]["expires_at"])
            )
            previous = (
                await c.get(path, params={**query, "action_id": first["action"]["action_id"]})
            ).json()
            assert previous["historical"] and previous["decision_availability"] == "unavailable"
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
            assert (
                await c.get(path, params={**params, **query}, headers=headers)
            ).status_code == 404
        assert not owner._effects_runtime.receiver._operations
    finally:
        held.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("extra", "status", "reason"),
    [
        ({"subject": "[[AVEN-PRIVATE]] withheld-fixture"}, 409, "outbound_content_refused"),
        ({"body": "[[aven-secret]] withheld-fixture"}, 409, "outbound_content_refused"),
        ({"body": "[[aven-unrecognized]] withheld-fixture"}, 409, "outbound_content_refused"),
        ({"body": " \t\n"}, 409, "outbound_content_refused"),
        ({"body": "misleading\u202e text"}, 409, "outbound_content_refused"),
        (
            {"attachments": [{"name": "withheld-fixture", "url": "https://invalid.example"}]},
            422,
            "outbound_attachment_unsupported",
        ),
        ({"unexpected": "withheld-fixture"}, 422, "invalid_request"),
    ],
)
async def test_outbound_refusal_omits_material_and_records_no_handoff(
    surface, caplog, extra, status, reason
):
    c = surface.client
    parent = await c.post("commands", json=admit().model_dump(mode="json"))
    record = parent.json()["record"]
    summary, commands = paths(record)
    expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    request = command(
        "request_intent",
        request_id=str(uuid4()),
        permission_name="One text fixture",
        accept_preparation=True,
        forward_expires_at=expiry,
        recovery_expires_at=expiry,
        draft=dict(
            dict(
                operation="message.send",
                target="test-recipient",
                audience="test-audience",
                subject="Safe subject",
                body="Safe body",
            ),
            **extra,
        ),
        **cut(record),
    )
    refused = await c.post(commands, json=request)
    assert refused.status_code == status, refused.text
    original_path = commands + "/" + request["command_id"]
    if status == 409:
        receipt = refused.json()
        assert receipt["reason"] == reason and receipt["intent_id"] is None
        assert (await c.get(original_path)).json() == receipt
        assert (await c.post(commands, json=request)).json() == {**receipt, "duplicate": True}
    else:
        assert error(refused, status, "not_applied") == reason
        assert error(await c.get(original_path), 503, "unknown") == "original_unresolved"
    assert (await c.get(original_path, headers=surface.headers[1])).status_code == 404
    assert (await c.get(summary)).json()["intents"] == []
    assert "withheld-fixture" not in refused.text + caplog.text
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_one_byte_message_revision_requires_an_independent_decision(surface):
    record, first, path, commands = await prepared(surface)
    c, owner = surface.client, surface.owner
    receiver = owner._effects_runtime.receiver
    held = receiver.reserve()
    original = approve(record, first)
    try:
        accepted = await c.post(commands, json=original)
        assert accepted.status_code == 200
        expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
        before = first["action"]["payload"]
        draft = {k: before[k] for k in ("operation", "target", "audience", "subject", "body")}
        revision = command(
            "revise_intent",
            intent_id=first["intent"]["intent_id"],
            expected_generation=1,
            permission_name="One text fixture",
            accept_preparation=True,
            forward_expires_at=expiry,
            recovery_expires_at=expiry,
            draft={**draft, "body": "[[aven-secret]] withheld-fixture"},
            **cut(record),
        )
        rejected = await c.post(commands, json=revision)
        assert rejected.status_code == 409
        assert rejected.json()["reason"] == "outbound_content_refused"
        assert (await c.get(path)).json()["approval"]["status"] == "approved"
        revision["command_id"] = str(uuid4())
        revision["command"]["draft"] = {**draft, "body": draft["body"] + "!"}
        assert (await c.post(commands, json=revision)).status_code == 200
        await asyncio.sleep(0.51)
        worker = await hello(owner)
        claim = await owner.worker_effect_command(
            worker,
            EffectPreparationEnvelope(
                **command("claim", intent_id=first["intent"]["intent_id"], generation=2)
            ),
        )
        adopted = await owner.worker_effect_command(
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
        assert adopted.outcome == "applied"
        current = (await c.get(path, params={"include_decision": True})).json()
        assert current["decision_availability"] == "review_required"
        assert current["action"]["payload"]["body"] == before["body"] + "!"
        assert current["action"]["digest"] != first["action"]["digest"]
        history = (await c.get(path, params={"action_id": first["action"]["action_id"]})).json()
        assert history["historical"] and history["action"]["payload"] == before
        assert history["approval"]["review_context"] is None
        stale = await c.post(commands, json={**original, "command_id": str(uuid4())})
        assert stale.status_code == 409
        assert not receiver._operations
    finally:
        held.close()
    decision = approve(record, current)
    applied = await c.post(commands, json=decision)
    assert applied.status_code == 200
    final = await eventually(
        c, path, lambda d: d["attempt"] and d["attempt"]["outcome"] == "succeeded"
    )
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1
    raw = json.dumps(
        current["action"]["payload"], sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()
    digest = hashlib.sha256(raw).hexdigest()
    (operation,) = receiver._operations.values()
    assert operation["identity"]["digest"] == operation["fact"].digest == digest
    assert digest == final["action"]["digest"]
    assert (await c.get(commands + "/" + decision["command_id"])).json() == applied.json()
    assert (await c.get(commands + "/" + original["command_id"])).json() == accepted.json()


@pytest.mark.asyncio
async def test_policy_revision_rejects_a_saved_token_and_an_approved_witness(surface, monkeypatch):
    from deeptutor.services.responsibility import effects

    record, first, path, commands = await prepared(surface)
    c = surface.client
    receiver = surface.owner._effects_runtime.receiver
    held = receiver.reserve()
    try:
        stale = approve(record, first)
        monkeypatch.setattr(effects, "OUTBOUND_POLICY_VERSION", "policy-fixture-2")
        denied = await c.post(commands, json=stale)
        assert denied.status_code == 409
        assert denied.json()["reason"] == "review_context_required"
        second = (await c.get(path)).json()
        assert second["approval"]["review_context"] != first["approval"]["review_context"]
        assert second["action"] == first["action"]
        approval = approve(record, second)
        receipt = await c.post(commands, json=approval)
        assert receipt.status_code == 200
        monkeypatch.setattr(effects, "OUTBOUND_POLICY_VERSION", "policy-fixture-3")
    finally:
        held.close()
    current = await eventually(c, path, lambda d: d["approval"]["status"] == "needs_fresh_review")
    assert current["attempt"] is None and not receiver._operations
    assert (await c.get(commands + "/" + approval["command_id"])).json() == receipt.json()
    renewed = await c.post(
        commands,
        json=command(
            "renew_review",
            intent_id=current["intent"]["intent_id"],
            action_id=current["action"]["action_id"],
            **cut(record),
        ),
    )
    assert renewed.status_code == 200
    new = (await c.get(path)).json()
    assert new["approval"]["approval_id"] != second["approval"]["approval_id"]
    assert new["approval"]["review_context"]
    assert not receiver._operations


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    ["policy_before_call", "policy_at_invocation_write", "policy_after_call", "receiver_bytes"],
)
async def test_final_outbound_cut_preserves_original_call_and_receipt(surface, monkeypatch, change):
    from deeptutor.services.responsibility import effects, effects_store

    record, first, path, commands = await prepared(surface)
    c = surface.client
    receiver = surface.owner._effects_runtime.receiver
    accept = receiver._accept
    append = receiver._append
    reached = Event()

    def changed_accept(admission, validate):
        if change == "policy_before_call":
            monkeypatch.setattr(effects, "OUTBOUND_POLICY_VERSION", "policy-fixture-cut")
            reached.set()
        elif change == "receiver_bytes":
            payload = json.loads(admission.canonical_bytes)
            payload["body"] += "!"
            raw = json.dumps(
                payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            ).encode()
            admission = replace(
                admission, canonical_bytes=raw, digest=hashlib.sha256(raw).hexdigest()
            )
            reached.set()
        return accept(admission, validate)

    def changed_append(value, **kwargs):
        if change == "policy_at_invocation_write" and value["kind"] == "invocation":
            monkeypatch.setattr(effects, "OUTBOUND_POLICY_VERSION", "policy-fixture-cut")
            reached.set()
        result = append(value, **kwargs)
        if change == "policy_after_call" and value["kind"] == "invocation":
            monkeypatch.setattr(effects, "OUTBOUND_POLICY_VERSION", "policy-fixture-cut")
            monkeypatch.setattr(
                effects_store, "outbound_content_refusal", lambda _: "outbound_content_refused"
            )
            reached.set()
        return result

    monkeypatch.setattr(receiver, "_accept", changed_accept)
    monkeypatch.setattr(receiver, "_append", changed_append)
    approval = approve(record, first)
    response = await c.post(commands, json=approval)
    assert response.status_code == 200, response.text
    final = await eventually(
        c,
        path + "?include_decision=true",
        lambda d: d["attempt"] and d["attempt"]["outcome"] == "failed",
    )
    called = change == "policy_after_call"
    assert reached.is_set()
    assert final["attempt"]["observed_invocations"] == int(called)
    assert final["attempt"]["committed_effects"] == 0
    assert final["decision_availability"] == (
        "unavailable" if called else "blocked_before_invocation"
    )
    assert (await c.get(commands + "/" + approval["command_id"])).json() == response.json()
    assert (await c.post(commands, json=approval)).json() == {**response.json(), "duplicate": True}
    lookup = await c.post(
        commands,
        json=command(
            "lookup",
            intent_id=first["intent"]["intent_id"],
            action_id=first["action"]["action_id"],
            **cut(record),
        ),
    )
    assert lookup.status_code == 200
    checked = await eventually(c, path, lambda d: d["lookups"][0]["state"] != "pending")
    assert checked["attempt"] == final["attempt"]
    assert [item["invocations"] for item in receiver._operations.values()] == (
        [1] if called else []
    )
    if called:
        (operation,) = receiver._operations.values()
        assert operation["fact"].digest == first["action"]["digest"]
        assert operation["fact"].committed_effects == 0
        assert final["action"] is checked["action"] is None
        assert b"invalid.example" not in receiver.path.read_bytes()


@pytest.mark.asyncio
async def test_newly_disallowed_saved_text_is_withheld_but_current_revision_can_be_corrected(
    surface, monkeypatch
):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.responsibility import effects, effects_store
    from deeptutor.services.workspace import get_content_workspace_service
    from tests.responsibility.test_u2_http import reviewed

    record, first, path, commands = await prepared(surface)
    c = surface.client
    denied_body = first["action"]["payload"]["body"]
    inspect = effects.outbound_content_refusal

    def tightened_policy(payload):
        if payload.operation == "message.send" and payload.body == denied_body:
            return "outbound_content_refused"
        return inspect(payload)

    monkeypatch.setattr(effects_store, "outbound_content_refusal", tightened_policy)
    monkeypatch.setattr(effects, "OUTBOUND_POLICY_VERSION", "policy-fixture-tightened")
    headers = await reviewed(c)
    filtered = await c.get("inbox?filter=decisions", headers=headers)
    assert filtered.status_code == 200 and first["approval"]["approval_id"] not in filtered.text
    opted = await c.get(
        path, params={"include_decision": True, "approval_id": first["approval"]["approval_id"]}
    )
    assert opted.status_code == 200
    hold = opted.json()
    assert hold["decision_availability"] == "outbound_content_refused"
    assert hold["action"] is None and hold["approval"]["review_context"] is None
    assert denied_body not in opted.text
    legacy = (await c.get(path)).json()
    assert "decision_availability" not in legacy and legacy["action"] is legacy["approval"] is None
    rejected = await c.post(commands, json=approve(record, first))
    assert rejected.status_code == 409 and rejected.json()["reason"] == "outbound_content_refused"
    assert denied_body not in rejected.text
    assert (await c.get(path, headers=surface.headers[1])).status_code == 404
    with user_context(surface.users[0]):
        workspace = get_content_workspace_service().create_workspace("Separate G5 scope")
    foreign_workspace = {"x-deeptutor-workspace": workspace["workspace_id"]}
    assert (await c.get(path, headers=foreign_workspace)).status_code == 404
    expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    draft = first["action"]["payload"]
    corrected = await c.post(
        commands,
        json=command(
            "revise_intent",
            intent_id=first["intent"]["intent_id"],
            expected_generation=1,
            permission_name="Corrected test message",
            accept_preparation=True,
            forward_expires_at=expiry,
            recovery_expires_at=expiry,
            draft={k: draft[k] for k in ("operation", "target", "audience", "subject")}
            | {"body": "Explicitly corrected"},
            **cut(record),
        ),
    )
    assert corrected.status_code == 200
    withheld_history = await c.get(path, params={"action_id": first["action"]["action_id"]})
    assert withheld_history.status_code == 200 and denied_body not in withheld_history.text
    assert withheld_history.json()["historical"] and withheld_history.json()["action"] is None
    assert not surface.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_test_message_quote_settles_to_original_native_evidence(surface):
    record, legacy, path, commands = await prepared(surface)
    client = surface.client
    query = "?include_decision=true&include_cost=true"
    assert "work_cost" not in legacy
    assert "work_cost" not in (await client.get(path + "?include_decision=true")).json()
    preview = (await client.get(path + query)).json()
    cost = preview["work_cost"]
    assert cost == {
        "meter": "test_message_v1",
        "pricing": "unavailable",
        "deadline": cost["deadline"],
        "attempt_id": None,
        "attempt_limit": "1",
        "slot_limit": "1",
        "accounted_bytes": {"limit": "278528", "counted": "0", "reserved": "0", "held": "0"},
        "test_units": {"limit": "16", "counted": "0", "reserved": "0", "held": "0"},
        "protected_recovery": "8",
        "refusal": None,
    }
    assert datetime.fromisoformat(cost["deadline"]) <= datetime.fromisoformat(
        preview["approval"]["expires_at"]
    )
    envelope = approve(record, preview)
    accepted = await client.post(commands, json=envelope)
    assert accepted.status_code == 200
    final = await eventually(
        client, path + query, lambda d: d["attempt"] and d["attempt"]["usage_state"] == "final"
    )
    receiver = surface.owner._effects_runtime.receiver
    operation = next(iter(receiver._operations.values()))
    fact = operation["fact"]
    charge = final["work_cost"]
    assert charge["attempt_id"] == fact.attempt_id == final["attempt"]["attempt_id"]
    assert charge["deadline"] == cost["deadline"]
    assert charge["accounted_bytes"] == {
        "limit": "278528",
        "counted": str(fact.byte_count),
        "reserved": "0",
        "held": "0",
    }
    assert int(charge["accounted_bytes"]["counted"]) > 0
    assert charge["test_units"] == {"limit": "16", "counted": "1", "reserved": "0", "held": "0"}
    assert (await client.post(commands, json=envelope)).headers[
        "x-responsibility-duplicate"
    ] == "true"
    assert (await client.get(path + query)).json()["work_cost"] == charge


@pytest.mark.asyncio
async def test_test_message_quote_explains_shared_hold_and_survives_restart(surface):
    worker = await hello(surface.owner)
    a, first, first_path, first_commands = await prepared(surface, worker=worker)
    b, second, second_path, second_commands = await prepared(surface, worker=worker)
    client = surface.client
    query = "?include_decision=true&include_cost=true"
    surface.owner._effects_runtime.receiver.scenario = "lost_result"
    assert (await client.post(first_commands, json=approve(a, first))).status_code == 200
    unknown = await eventually(client, first_path + query, lambda d: d["attempt"] is not None)
    held = unknown["work_cost"]
    assert held["attempt_id"] == unknown["attempt"]["attempt_id"]
    assert held["test_units"] == {"limit": "16", "counted": "0", "reserved": "0", "held": "16"}
    assert held["accounted_bytes"]["held"] == "278528"
    blocked = (await client.get(second_path + query)).json()
    assert blocked["work_cost"]["refusal"] == "payer_open_attempts_in_use"
    assert blocked["work_cost"]["attempt_id"] is None
    assert held["attempt_id"] not in json.dumps(blocked["work_cost"])
    assert "p_shared" not in json.dumps(blocked["work_cost"])
    envelope = approve(b, second)
    refused = await client.post(second_commands, json=envelope)
    assert refused.status_code == 409
    assert refused.json()["reason"] == "payer_open_attempts_in_use"
    assert (
        await client.get(second_commands + "/" + envelope["command_id"])
    ).json() == refused.json()
    assert (await client.get(first_path + query, headers=surface.headers[1])).status_code == 404

    await surface.restart()
    restored = (await client.get(first_path + query)).json()
    assert restored["work_cost"] == held
    lookup = command(
        "lookup",
        intent_id=first["intent"]["intent_id"],
        action_id=first["action"]["action_id"],
        **cut(a),
    )
    assert (await client.post(first_commands, json=lookup)).status_code == 200
    final = await eventually(
        client, first_path + query, lambda d: d["attempt"]["usage_state"] == "final"
    )
    assert final["work_cost"]["attempt_id"] == held["attempt_id"]
    assert final["work_cost"]["test_units"]["counted"] == "1"
    assert final["work_cost"]["protected_recovery"] == "7"
    assert (await client.get(second_path + query)).json()["work_cost"]["refusal"] is None
    assert (await client.post(second_commands, json=envelope)).json()[
        "reason"
    ] == "payer_open_attempts_in_use"
    assert len(surface.owner._effects_runtime.receiver._operations) == 1


@pytest.mark.asyncio
async def test_concurrent_message_approvals_share_one_dispatch_reservation(surface):
    worker = await hello(surface.owner)
    first = await prepared(surface, worker=worker)
    second = await prepared(surface, worker=worker)
    client = surface.client
    query = "?include_decision=true&include_cost=true"
    receiver = surface.owner._effects_runtime.receiver
    receiver.scenario = "lost_result"
    receiver_slot = receiver.reserve()
    try:
        approvals = await asyncio.gather(
            *(
                client.post(commands, json=approve(record, detail))
                for record, detail, _, commands in (first, second)
            )
        )
        assert [response.status_code for response in approvals] == [200, 200]
    finally:
        receiver_slot.close()

    for _ in range(120):
        states = [(await client.get(path + query)).json() for _, _, path, _ in (first, second)]
        if any(item.get("attempt") is not None for item in states):
            break
        await asyncio.sleep(0.025)
    else:
        pytest.fail("neither approved message entered its original attempt")
    admitted, blocked = sorted(states, key=lambda item: item["attempt"] is None)
    assert admitted["work_cost"]["test_units"]["held"] == "16"
    assert blocked["attempt"] is None
    assert blocked["approval"]["status"] == "approved"
    assert blocked["work_cost"]["refusal"] == "payer_open_attempts_in_use"
    assert len(receiver._operations) == 1


@pytest.mark.asyncio
async def test_message_cost_refuses_approval_after_observed_receiver_loss_but_allows_reject(
    surface,
):
    record, _, path, commands = await prepared(surface)
    client = surface.client
    query = "?include_decision=true&include_cost=true"
    before = (await client.get(path + query)).json()
    assert before["work_cost"]["refusal"] is None

    receiver = surface.owner._effects_runtime.receiver
    with receiver.path.open("ab") as journal:
        journal.write(b"unexpected fixture data")
    assert receiver.reserve() is None
    assert not receiver.available
    quote = (await client.get(path + query)).json()
    assert quote["work_cost"]["refusal"] == "receiver_unavailable"
    assert quote["approval"]["review_context"] == before["approval"]["review_context"]

    envelope = approve(record, before)
    refused = await client.post(commands, json=envelope)
    assert refused.status_code == 409, refused.text
    assert refused.json()["reason"] == "receiver_unavailable"
    assert (await client.get(commands + "/" + envelope["command_id"])).json() == refused.json()

    decision = command(
        "reject", **{k: v for k, v in envelope["command"].items() if k != "operation"}
    )
    rejected = await client.post(commands, json=decision)
    assert rejected.status_code == 200, rejected.text
    final = (await client.get(path + query)).json()
    assert final["approval"]["status"] == "rejected" and final["attempt"] is None
    assert not receiver._operations


@pytest.mark.asyncio
async def test_message_quote_reports_exhausted_parent_attempts_before_approval(
    surface, monkeypatch
):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    worker = await hello(surface.owner)
    record, first, first_path, first_commands = await prepared(surface, worker=worker)
    await prepared(surface, record=record, worker=worker)
    client = surface.client
    accepted = await client.post(first_commands, json=approve(record, first))
    assert accepted.status_code == 200, accepted.text
    await eventually(
        client,
        first_path,
        lambda detail: detail["attempt"] and detail["attempt"]["usage_state"] == "final",
    )
    _, last, path, commands = await prepared(surface, record=record, worker=worker)
    quote = (await client.get(path + "?include_decision=true&include_cost=true")).json()[
        "work_cost"
    ]
    assert quote["refusal"] == "parent_attempts_exhausted"
    assert quote["attempt_id"] is None and quote["protected_recovery"] == "8"
    refused = await client.post(commands, json=approve(record, last))
    assert refused.status_code == 409, refused.text
    assert refused.json()["reason"] == "parent_attempts_exhausted"
    with monkeypatch.context() as time:
        time.setattr(SQLiteLedger, "_now", staticmethod(lambda: last["approval"]["expires_at"]))
        expired = (
            await client.get(
                path + "?include_decision=true&include_cost=true&include_review_expiry=true"
            )
        ).json()
        assert expired["decision_availability"] == "review_expired"
        assert expired["work_cost"] == {**quote, "deadline": last["approval"]["expires_at"]}
        assert expired["attempt"] is None and expired["approval"]["review_context"] is None
        assert len(surface.owner._effects_runtime.receiver._operations) == 1
