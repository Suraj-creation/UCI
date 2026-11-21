"""N7 through the native owner, qualified SQLite, and the real N5/N6 workflow."""

import asyncio
import base64
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.effects import canonical_json
from tests.responsibility.test_occurrences_http import (
    complete_work,
    grant,
    occurrence_command,
    post,
    signal,
    wait_view,
    worker_turn,
)
from tests.responsibility.test_u2_http import admitted, read

pytest_plugins = ("tests.responsibility.test_occurrences_http",)


async def reviewed(client, headers=None):
    # Availability is read-only. A busy qualified owner can finish its
    # current work before we bind the fixture to the returned native context.
    for _ in range(3):
        reply = await client.get("availability", headers=headers)
        assert reply.status_code == 200, reply.text
        value = reply.json()
        if value["available"]:
            cut = [
                1,
                *(
                    value[key]
                    for key in ("principal_id", "workspace_id", "instance_id", "store_epoch")
                ),
            ]
            encoded = base64.urlsafe_b64encode(canonical_json(cut)).rstrip(b"=").decode("ascii")
            return {**(headers or {}), "X-Responsibility-Context": encoded}
        assert value["reason"] in {
            "control_busy",
            "queue_full",
            "queue_expired",
            "operation_unfinished",
        }, value
        await asyncio.sleep(0.05)
    pytest.fail("The fixture owner stayed busy during availability reads.")


def command(operation, **fields):
    return dict(
        command_id=str(uuid4()),
        command=dict(operation=operation, expected_scope_version=1, **fields),
    )


def proposal(text, *, source=None, previous_id=None, restricted=False, expires_at=None):
    return command(
        "propose",
        text=text,
        source=source,
        previous_id=previous_id,
        restricted=restricted,
        expires_at=expires_at,
    )


async def send(client, path, headers, original, status=200):
    reply = await client.post(path + "/commands", headers=headers, json=original)
    assert reply.status_code == status, reply.text
    return reply.json()


async def recall(client, path, headers, query):
    reply = await client.post(path + "/recall", headers=headers, json={"query": query})
    assert reply.status_code == 200, reply.text
    assert reply.headers["cache-control"] == "no-store"
    return reply.json()["memories"]


async def owner_thread(surface, function):
    return await worker_turn(
        lambda: surface.owner._submit_worker(
            lambda job: function(surface.owner._ledger),
            write=False,
        )
    )


def proof_for(surface, index):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.auth import decode_token
    from deeptutor.services.workspace.context import workspace_context

    access = surface.app.state.application_container.responsibility_access
    token = surface.headers[index]["Authorization"].split()[1]
    with user_context(surface.users[index]), workspace_context(""):
        return access.capture_actor(decode_token(token), token)


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_owner_reviews_exact_content_and_can_correct_restrict_and_forget(occurrence_surface):
    client = occurrence_surface.client
    headers = await reviewed(client)
    outsider = await reviewed(client, occurrence_surface.headers[1])
    _, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    assert not (await read(client, path, headers))["memories"]
    assert (await client.get(path, headers=outsider)).status_code == 404
    assert (await client.get(path)).status_code == 403

    draft = proposal("I prefer concise reading notes.")
    result = await send(client, path, headers, draft)
    assert result["subject_id"] == draft["command_id"]
    assert (await send(client, path, headers, draft))["duplicate"]
    assert await recall(client, path, headers, "reading") == []
    [preview] = (await read(client, path, headers))["reviews"]
    assert preview["text"] == draft["command"]["text"]
    approve = command("approve", review_id=preview["review_id"], review_digest=preview["digest"])
    forged = command("approve", review_id=preview["review_id"], review_digest="0" * 64)
    await send(client, path, headers, forged, 409)
    await send(client, path, outsider, approve, 404)
    one, two = await asyncio.gather(*(send(client, path, headers, approve) for _ in range(2)))
    assert {one["duplicate"], two["duplicate"]} == {False, True}
    [memory] = await recall(client, path, headers, "READING concise")
    assert memory["text"] == preview["text"]
    assert memory["approved_by"] == occurrence_surface.users[0].id
    assert memory["basis"] == "owner_statement"

    edit = proposal(
        "I prefer detailed reading notes.", previous_id=memory["memory_id"], restricted=True
    )
    await send(client, path, headers, edit)
    [change] = (await read(client, path, headers))["reviews"]
    await send(
        client,
        path,
        headers,
        command("approve", review_id=change["review_id"], review_digest=change["digest"]),
    )
    assert not await recall(client, path, headers, "reading")
    view = await read(client, path, headers)
    assert {row["state"] for row in view["memories"]} == {"active", "superseded"}
    await send(client, path, headers, command("delete", memory_id=change["review_id"]))
    view = await read(client, path, headers)
    assert len(view["memories"]) == 2
    assert all(row["state"] == "deleted" and row["text"] is None for row in view["memories"])
    await send(client, path, headers, draft, 409)
    original = await read(client, path + "/commands/" + approve["command_id"], headers)
    assert original["subject_id"] == memory["memory_id"]
    await send(client, path, headers, command("delete", memory_id=change["review_id"]), 409)


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_occurrence_download_and_ack_are_evidence_until_exact_promotion(occurrence_surface):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    occurrences = parent + "/occurrences"
    await grant(surface, record, parent, headers, triggers=["event"], quiet=(None, None))
    await post(surface, occurrences, headers, await signal(surface, record, occurrences, headers))
    [work] = (await read(client, occurrences, headers))["occurrences"]
    await complete_work(surface.owner, work["run_id"])
    [work] = (
        await wait_view(
            surface, occurrences, headers, lambda value: bool(value["occurrences"][0]["notice"])
        )
    )["occurrences"]
    report = parent + "/u2/" + work["run_id"] + "/artifacts/decision_report.md"
    download = await client.get(report, headers=headers)
    assert download.status_code == 200
    assert work["report"] == dict(
        name="decision_report.md", sha256=work["notice"]["digest"], bytes=len(download.content)
    )
    await post(
        surface,
        occurrences,
        headers,
        occurrence_command(record, "acknowledge", notice_id=work["notice"]["notice_id"]),
    )
    [acknowledged] = (await read(client, occurrences, headers))["occurrences"]
    assert acknowledged["notice"]["state"] == "acknowledged"
    view = await read(client, path, headers)
    assert view["memories"] == [] and view["reviews"] == []
    source = dict(
        kind="notice",
        run_id=work["run_id"],
        name="decision_report.md",
        sha256=work["notice"]["digest"],
        notice_id=work["notice"]["notice_id"],
    )
    await send(client, path, headers, proposal("The fixture compared readings.", source=source))
    [review] = (await read(client, path, headers))["reviews"]
    assert review["source"]["occurrence_id"] == work["occurrence_id"]
    reject = command("reject", review_id=review["review_id"], review_digest=review["digest"])
    await send(client, path, headers, reject)
    assert not (await read(client, path, headers))["memories"]

    await send(client, path, headers, proposal("The fixture compared readings.", source=source))
    [review] = (await read(client, path, headers))["reviews"]
    await send(
        client,
        path,
        headers,
        command("approve", review_id=review["review_id"], review_digest=review["digest"]),
    )
    [memory] = await recall(client, path, headers, "compared")
    assert memory["basis"] == "owner_interpretation"
    assert memory["source"]["reference"]["sha256"] == source["sha256"]

    from deeptutor.services.responsibility.ledger import LedgerError

    cut = await owner_thread(surface, lambda ledger: ledger.capture_memory_cut())
    parent_id = parent.split("/")[-1]
    proof = proof_for(surface, 0)
    context = headers["X-Responsibility-Context"]

    async def inspect(image, actor=proof, reviewed_context=context):
        return await surface.owner._submit(
            "memory_inspect_cut", actor, parent_id, image, reviewed_context=reviewed_context
        )

    restored = await inspect(cut)
    assert restored.read_only
    assert restored.memories[0].text == memory["text"]
    assert restored.memories[0].source.reference.sha256 == source["sha256"]
    with pytest.raises(LedgerError, match="not_found"):
        other_headers = await reviewed(client, surface.headers[1])
        await inspect(cut, proof_for(surface, 1), other_headers["X-Responsibility-Context"])
    with pytest.raises(LedgerError, match="memory_cut_unavailable"):
        await inspect(cut[:-1])
    incompatible = bytearray(cut)
    incompatible[60:64] = (6).to_bytes(4, "big")  # SQLite user_version field.
    with pytest.raises(LedgerError, match="memory_cut_unavailable"):
        await inspect(bytes(incompatible))
    detached = surface.db.with_name("isolated-inspection.sqlite3")
    detached.write_bytes(cut)

    def try_normal_open(ledger):
        from deeptutor.services.responsibility.ledger import SQLiteLedger

        with pytest.raises(LedgerError, match="incompatible_schema"):
            SQLiteLedger.open(
                detached,
                store_id=ledger.store_id,
                authority=ledger.authority,
                owner_incarnation=ledger.owner_incarnation,
                limits=ledger.limits,
                assert_owner_context=ledger._assert_owner_context,
                initialize=False,
                handoff=ledger.handoff,
                accounting=ledger.accounting,
                effects=ledger.effects,
                u2=ledger.u2,
                occurrences=ledger.occurrences,
                memory=ledger.memory,
                occurrence_clock=ledger._occurrence_clock,
            )

    await owner_thread(surface, try_normal_open)
    assert detached.read_bytes() == cut

    artifact = dict(
        kind="artifact", run_id=source["run_id"], name=source["name"], sha256=source["sha256"]
    )
    await send(client, path, headers, proposal("Another reading observation.", source=artifact))
    u2_history = parent + "/u2/" + work["run_id"] + "?delivery=current"
    published = (await read(client, u2_history, headers))["artifacts"]
    comparison = next(row for row in published if row["name"] == "comparison.csv")
    await send(
        client,
        path,
        headers,
        command(
            "withdraw",
            source=dict(
                kind="artifact",
                run_id=work["run_id"],
                name=comparison["name"],
                sha256=comparison["sha256"],
            ),
        ),
    )
    assert (await read(client, occurrences, headers))["occurrences"] == [acknowledged]
    assert (await client.get(report, headers=headers)).status_code == 200
    await send(client, path, headers, command("withdraw", source=artifact))
    assert (await client.get(report, headers=headers)).status_code == 404
    [withdrawn] = (await read(client, occurrences, headers))["occurrences"]
    assert withdrawn == {**acknowledged, "report": None}
    [result] = (await read(client, "inbox", headers))["items"]
    assert result["notice_id"] == acknowledged["notice"]["notice_id"]
    assert result["acknowledged_at"] == acknowledged["notice"]["acknowledged_at"]
    assert result["report"] is None
    current = await read(client, u2_history, headers)
    assert {row["name"] for row in current["artifacts"]} == {"sources.jsonl", "verification.md"}
    assert current["verification"]["delivery"] == "owner_download_partial"
    other_headers = await reviewed(client, surface.headers[1])
    assert (await client.get(occurrences, headers=other_headers)).status_code == 404
    assert not await recall(client, path, headers, "compared")
    view = await read(client, path, headers)
    assert view["reviews"] == [] and view["memories"][0]["text"] is None
    assert any(row["withdrawn"] for row in view["artifacts"] if row["name"] == artifact["name"])
    with pytest.raises(LedgerError, match="memory_cut_unavailable"):
        await inspect(cut)
    tombstone_cut = await owner_thread(surface, lambda ledger: ledger.capture_memory_cut())
    restored = await inspect(tombstone_cut)
    assert restored.memories[0].state == "withdrawn" and restored.memories[0].text is None
    for row in current["artifacts"]:
        await send(
            client,
            path,
            headers,
            command(
                "withdraw",
                source=dict(
                    kind="artifact",
                    run_id=work["run_id"],
                    name=row["name"],
                    sha256=row["sha256"],
                ),
            ),
        )
    await surface.restart()
    assert (await read(client, occurrences, headers))["occurrences"] == [withdrawn]
    current = await read(client, u2_history, headers)
    assert current["verification"]["delivery"] == "owner_download_withdrawn"
    assert not current["artifacts"]
    with pytest.raises(LedgerError, match="memory_cut_unavailable"):
        await inspect(tombstone_cut)


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_u2_current_and_history_project_withdrawn_downloads(occurrence_surface):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    u2 = parent + "/u2"
    memory = parent + "/memory"
    started = await client.post(
        u2 + "/commands",
        headers=headers,
        json=dict(
            command_id=str(uuid4()),
            expected_scope_version=record["scope_version"],
            expected_control_version=record["control_version"],
        ),
    )
    assert started.status_code == 200, started.text
    run = started.json()["run_id"]
    await complete_work(surface.owner, run)
    originals = (await read(client, u2, headers))["artifacts"]
    assert len(originals) == 4
    proof = proof_for(surface, 0)
    snapshot = await read(client, "snapshot", headers)
    cursor = snapshot["cursor"]
    assert (await surface.owner.changes(proof, cursor))._artifact_access_revision == 0
    for index, item in enumerate(originals):
        source = {key: item[key] for key in ("name", "sha256")}
        await send(
            client,
            memory,
            headers,
            command("withdraw", source=dict(kind="artifact", run_id=run, **source)),
        )
        artifact = u2 + "/" + run + "/artifacts/" + item["name"]
        assert (await client.get(artifact, headers=headers)).status_code == 404
        for endpoint in (u2, u2 + "/" + run):
            current = await read(client, endpoint + "?delivery=current", headers)
            assert current["status"] == "complete"
            assert current["artifacts"] == originals[index + 1 :]
            assert current["verification"]["mechanical"] == "passed"
            expected = (
                "owner_download_partial" if current["artifacts"] else "owner_download_withdrawn"
            )
            assert current["verification"]["delivery"] == expected
            legacy = await read(client, endpoint, headers)
            assert legacy["artifacts"] == current["artifacts"]
            if legacy["artifacts"]:
                assert legacy["verification"]["delivery"] == "owner_download_available"
            else:
                assert legacy["verification"] is None
    index = (await read(client, memory, headers))["artifacts"]
    assert {(a["name"], a["sha256"]) for a in index if a["withdrawn"]} == {
        (a["name"], a["sha256"]) for a in originals
    }
    changes = await surface.owner.changes(proof, cursor)
    assert changes._artifact_access_revision == 4
    assert changes.events == () and changes.next_cursor == cursor
    await surface.restart()
    preserved = await read(client, u2 + "/" + run + "?delivery=current", headers)
    assert (
        preserved["artifacts"] == []
        and preserved["verification"]["delivery"] == "owner_download_withdrawn"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_manual_n5_result_and_pending_review_survive_confirmed_owner_replacement(
    occurrence_surface,
):
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.responsibility.memory_models import MemoryEnvelope

    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    record, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    start = dict(
        command_id=str(uuid4()),
        expected_scope_version=record["scope_version"],
        expected_control_version=record["control_version"],
    )
    reply = await client.post(parent + "/u2/commands", json=start, headers=headers)
    assert reply.status_code == 200, reply.text
    run = reply.json()["run_id"]
    worker = await complete_work(surface.owner, run)
    assert not (await read(client, path, headers))["reviews"]
    view = await read(client, path, headers)
    assert view["memories"] == [] and len(view["artifacts"]) == 4
    artifact = next(row for row in view["artifacts"] if row["name"] == "comparison.csv")
    source = {key: artifact[key] for key in ("run_id", "name", "sha256")}
    source["kind"] = "artifact"
    wrong = {**source, "sha256": "a" * 64}
    await send(
        client, path, headers, proposal("The fixture compared three resources.", source=wrong), 409
    )
    draft = proposal("The fixture compared three resources.", source=source)
    with pytest.raises(AccessError, match="authentication_required"):
        await surface.owner.memory_command(
            worker,
            record["responsibility_id"],
            MemoryEnvelope.model_validate(draft),
            headers["X-Responsibility-Context"],
        )
    await send(client, path, headers, draft)
    before = surface.owner._incarnation
    [review] = (await read(client, path, headers))["reviews"]
    await surface.restart()
    assert surface.owner._incarnation != before
    assert await recall(client, path, headers, "three resources") == []
    assert (await read(client, path, headers))["reviews"] == [review]
    approval = command("approve", review_id=review["review_id"], review_digest=review["digest"])
    receipt = await send(client, path, headers, approval)
    await surface.restart()
    assert (await read(client, path + "/commands/" + approval["command_id"], headers)) == receipt
    assert (await send(client, path, headers, approval))["duplicate"]
    [accepted] = await recall(client, path, headers, "three resources")
    assert accepted["memory_id"] == review["review_id"]
    assert accepted["source"]["reference"] == source


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_expiry_hides_immediately_and_canonical_sweep_scrubs_payload(
    occurrence_surface, monkeypatch
):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    client = occurrence_surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    now = datetime.now(UTC)
    clock = [now]
    monkeypatch.setattr(SQLiteLedger, "_now", staticmethod(lambda: clock[0].isoformat()))
    expiry = (now + timedelta(minutes=1)).isoformat()
    await send(
        client,
        path,
        headers,
        proposal("Beyond the fixture lifetime.", expires_at=(now + timedelta(days=1)).isoformat()),
        409,
    )
    await send(client, path, headers, proposal("A transient preference marker.", expires_at=expiry))
    [review] = (await read(client, path, headers))["reviews"]
    await send(
        client,
        path,
        headers,
        command("approve", review_id=review["review_id"], review_digest=review["digest"]),
    )
    assert await recall(client, path, headers, "transient")
    clock[0] = datetime.fromisoformat(expiry)
    assert await recall(client, path, headers, "transient") == []
    [entry] = (await read(client, path, headers))["memories"]
    assert entry["state"] in ("expiry_pending", "expired") and entry["text"] is None
    await owner_thread(occurrence_surface, lambda ledger: ledger.expire_memory())
    [entry] = (await read(client, path, headers))["memories"]
    assert (
        entry["state"] == "expired" and entry["text"] is None and entry["approval_digest"] is None
    )

    def stored(ledger):
        return ledger._run("SELECT body,digest,source_json FROM n7_reviews"), ledger._run(
            "SELECT body FROM n7_versions"
        )

    assert await owner_thread(occurrence_surface, stored) == ([(None, None, None)], [(None,)])


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_native_workspace_boundary_and_competing_corrections(occurrence_surface):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.workspace import get_content_workspace_service

    surface = occurrence_surface
    client = surface.client
    with user_context(surface.users[0]):
        workspace = get_content_workspace_service().create_workspace("Unrelated context")[
            "workspace_id"
        ]
    elsewhere = await reviewed(client, {"x-deeptutor-workspace": workspace})
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    assert (await client.get(path, headers=elsewhere)).status_code == 404
    assert (
        await client.get(path, headers={**headers, "x-deeptutor-workspace": workspace})
    ).status_code == 403
    await send(client, path, headers, proposal("Current study preference."))
    [review] = (await read(client, path, headers))["reviews"]
    await send(
        client,
        path,
        headers,
        command("approve", review_id=review["review_id"], review_digest=review["digest"]),
    )
    for text in ("Prefer morning study.", "Prefer evening study."):
        await send(client, path, headers, proposal(text, previous_id=review["review_id"]))
    siblings = (await read(client, path, headers))["reviews"]
    approvals = [
        command("approve", review_id=row["review_id"], review_digest=row["digest"])
        for row in siblings
    ]
    results = await asyncio.gather(
        *(client.post(path + "/commands", headers=headers, json=item) for item in approvals)
    )
    assert sorted(reply.status_code for reply in results) == [200, 409]
    [current] = await recall(client, path, headers, "prefer study")
    assert current["previous_id"] == review["review_id"]
    assert not (await read(client, path, headers))["reviews"]


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_approval_transaction_rolls_back_if_receipt_is_interrupted(
    occurrence_surface, monkeypatch
):
    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    await send(client, path, headers, proposal("A reviewed interruption marker."))
    [review] = (await read(client, path, headers))["reviews"]
    approval = command("approve", review_id=review["review_id"], review_digest=review["digest"])
    original = surface.owner._ledger._run

    def interrupted(sql, params=()):
        if sql.startswith("INSERT INTO n7_commands"):
            raise RuntimeError("synthetic failure before approval receipt")
        return original(sql, params)

    with monkeypatch.context() as fixture:
        fixture.setattr(surface.owner._ledger, "_run", interrupted)
        failure = await send(client, path, headers, approval, 503)
        assert failure["error"]["outcome"] == "not_applied"
    assert await recall(client, path, headers, "interruption") == []
    assert (await read(client, path, headers))["reviews"] == [review]
    await send(client, path, headers, approval)
    assert len(await recall(client, path, headers, "interruption")) == 1


@pytest.mark.asyncio
async def test_level_six_refuses_opt_in_upgrade_and_cannot_promote(occurrence_surface, tmp_path):
    from deeptutor.services.responsibility.memory_config import operator_values
    from tests.responsibility.evaluation_app import private_file

    surface = occurrence_surface
    headers = await reviewed(surface.client)
    _, parent, _ = await admitted(surface.client, headers)
    path = parent + "/memory"
    unavailable = await surface.client.get(path, headers=headers)
    assert unavailable.status_code == 404
    assert unavailable.json()["error"]["code"] == "memory_unsupported"
    system = tmp_path / "data/system"
    occurrences = json.loads(
        (system / "aven-occurrences/occurrences.json").read_text(encoding="utf-8")
    )
    mem = system / "aven-memory"
    mem.mkdir(mode=0o700)
    private_file(
        mem / "memory.json",
        operator_values(
            occurrences["store_id"],
            occurrences["instance_id"],
            sha256(canonical_json(occurrences)).hexdigest(),
        ),
    )
    await surface.restart()
    availability = (await surface.client.get("availability")).json()
    assert not availability["available"] and availability["reason"] == "memory_binding_mismatch"


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_closed_evaluation_inspection_reports_pending_expiry_cleanup(
    occurrence_surface, monkeypatch
):
    from deeptutor.services.responsibility import config
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    surface = occurrence_surface
    client = surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/memory"
    cutoff = datetime.fromisoformat(surface.owner.profile.authority.evaluation_expires_at)
    text = "Unprocessed expiry while the evaluation was stopped."
    expiry = (cutoff - timedelta(minutes=1)).isoformat()
    await send(client, path, headers, proposal(text, expires_at=expiry))
    [review] = (await read(client, path, headers))["reviews"]
    await send(
        client,
        path,
        headers,
        command("approve", review_id=review["review_id"], review_digest=review["digest"]),
    )
    await send(client, path, headers, proposal("An unreviewed expiry marker.", expires_at=expiry))
    await surface.owner.close()

    class AfterCutoff(datetime):
        @classmethod
        def now(cls, tz=None):
            return (cutoff + timedelta(seconds=1)).astimezone(tz)

    monkeypatch.setattr(config, "datetime", AfterCutoff)
    monkeypatch.setattr(
        SQLiteLedger, "_now", staticmethod(lambda: AfterCutoff.now(UTC).isoformat())
    )
    await surface.restart()
    view = await read(client, path, headers)
    [entry] = view["memories"]
    assert view["read_only"] and entry["state"] == "expiry_pending"
    assert view["reviews"] == [] and view["pending_review_cleanup"] == 1
    assert entry["text"] is None and entry["approval_digest"] is None
    assert await recall(client, path, headers, "unprocessed") == []
    assert await owner_thread(surface, lambda db: db._run("SELECT body FROM n7_versions")) == [
        (text,)
    ]
    from deeptutor.services.responsibility.ledger import LedgerError

    before = await owner_thread(surface, lambda db: db.capture_memory_cut())
    await surface.restart()
    with pytest.raises(LedgerError, match="memory_cut_unavailable"):
        await surface.owner._submit(
            "memory_inspect_cut",
            proof_for(surface, 0),
            parent.split("/")[-1],
            before,
            reviewed_context=headers["X-Responsibility-Context"],
        )
