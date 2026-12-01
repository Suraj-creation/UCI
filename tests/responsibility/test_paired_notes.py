from contextlib import closing
from datetime import UTC, datetime, timedelta
import json
import os
import sqlite3
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.effects import canonical_json
from deeptutor.services.responsibility.effects_models import ProviderFact
from deeptutor.services.responsibility.paired_copy_fs import FileRefusal, pinned_directory
from deeptutor.services.responsibility.paired_copy_payload import TARGET, CopyProposal
from deeptutor.services.responsibility.paired_notes import LOOKUP_IDENTITY
from deeptutor.workers.paired_notes import DeviceRefusal, PairedNotes

pytestmark = pytest.mark.skipif(
    os.name != "nt", reason="paired-copy qualification uses NTFS handles"
)


@pytest.fixture
def paired(tmp_path):
    private = tmp_path / "helper"
    grant = tmp_path / "chosen-study-directory"
    outside = tmp_path / "outside"
    for place in (private, grant, outside):
        place.mkdir()
    source = grant / "study-notes.txt"
    source.write_bytes(b"Moss and lichens\n")
    (outside / "study-notes.txt").write_bytes(b"outside grant\n")
    receiver = str(uuid4())
    PairedNotes.pair(private, grant)
    device = PairedNotes(private, b"a" * 32, account="u_a", workspace="personal", receiver=receiver)
    request = {
        "account_id": device.account,
        "workspace_id": device.workspace,
        "responsibility_id": str(uuid4()),
    }
    return private, grant, outside, source, receiver, device, request


def proposal(device, request):
    return CopyProposal.model_validate_json(
        device.perform("/proposal", canonical_json(request | {"nonce": str(uuid4())}))
    )


def approval(request, receiver, staged, *, expires_at=None):
    operation = str(uuid4())
    return canonical_json(
        request
        | dict(
            operation_id=operation,
            action_id=operation,
            attempt_id=str(uuid4()),
            receiver_id=receiver,
            store_epoch=str(uuid4()),
            target=TARGET,
            digest="a" * 64,
            expires_at=expires_at or (datetime.now(UTC) + timedelta(minutes=2)).isoformat(),
            proposal=staged.model_dump(mode="json"),
        )
    )


def lookup_request(original, **replace):
    data = json.loads(original)
    return canonical_json(
        {name: data[name] for name in LOOKUP_IDENTITY} | {"lookup_id": str(uuid4())} | replace
    )


def test_interrupted_publication_recovers_original_file_and_receipt(paired):
    private, grant, outside, source, receiver, device, request = paired
    staged = proposal(device, request)
    assert proposal(device, request) == staged
    assert list(grant.iterdir()) == [source]
    original = approval(request, receiver, staged)

    def interrupted():
        raise RuntimeError("interrupted after publication")

    with pytest.raises(RuntimeError, match="interrupted after publication"):
        device.perform("/copy", original, after_publish=interrupted)
    copy = grant / staged.destination
    assert copy.read_bytes() == source.read_bytes()
    with closing(sqlite3.connect(device.db_path)) as db:
        fact, published = db.execute("SELECT fact,published FROM operations").fetchone()
        assert published == 0
    reopened = PairedNotes(
        private, device.key, account=device.account, workspace=device.workspace, receiver=receiver
    )
    assert reopened.perform("/lookup", lookup_request(original)) == fact
    assert reopened.perform("/copy", original) == fact
    assert ProviderFact.model_validate_json(fact).committed_effects == 1
    changed = canonical_json(json.loads(original) | {"digest": "b" * 64})
    with pytest.raises(DeviceRefusal) as refused:
        reopened.perform("/copy", changed)
    assert refused.value.status == 409
    assert sorted(p.name for p in grant.iterdir()) == [staged.destination, staged.source]
    assert [(p.name, p.read_bytes()) for p in outside.iterdir()] == [
        ("study-notes.txt", b"outside grant\n")
    ]


@pytest.mark.parametrize(
    "change", ["renamed", "replaced", "edited", "hardlink", "revoked", "expired"]
)
def test_scope_or_file_change_refuses_before_publication(paired, change):
    _, grant, outside, source, receiver, device, request = paired
    staged = proposal(device, request)
    expiry = None
    if change == "renamed":
        source.rename(source.with_name("old.txt"))
    if change == "replaced":
        source.rename(source.with_name("old.txt"))
        source.write_bytes(b"Moss and lichens\n")
    if change == "edited":
        source.write_bytes(b"Changed")
    if change == "hardlink":
        source.unlink()
        try:
            os.link(outside / "study-notes.txt", source)
        except PermissionError:
            pytest.skip("test host denied hard-link creation")
    if change == "revoked":
        assert (
            device.perform("/revoke", canonical_json(request | {"nonce": str(uuid4())}))
            == b'{"revoked":true}'
        )
    if change == "expired":
        expiry = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    with pytest.raises((OSError, DeviceRefusal, FileRefusal)):
        device.perform("/copy", approval(request, receiver, staged, expires_at=expiry))
    assert not (grant / staged.destination).exists()
    assert (outside / staged.source).read_bytes() == b"outside grant\n"
    with closing(sqlite3.connect(device.db_path)) as db:
        assert db.execute("SELECT COUNT(*) FROM operations").fetchone() == (0,)


def test_directory_junction_and_existing_destination_refused(paired):
    import subprocess

    _, grant, outside, source, receiver, device, request = paired
    staged = proposal(device, request)
    destination = grant / staged.destination
    destination.write_bytes(b"existing")
    with pytest.raises(DeviceRefusal):
        device.perform("/copy", approval(request, receiver, staged))
    assert destination.read_bytes() == b"existing"
    old_grant = grant.with_name("moved-grant")
    grant.rename(old_grant)
    made = subprocess.run(
        ["cmd.exe", "/d", "/c", "mklink", "/J", str(grant), str(outside)],
        check=False,
        capture_output=True,
    )
    if made.returncode:
        pytest.skip("test host did not allow creation of a directory junction")
    try:
        with pytest.raises(FileRefusal):
            with pinned_directory(grant):
                pytest.fail("junction accepted")
        with pytest.raises(FileRefusal):
            device.perform("/copy", approval(request, receiver, staged))
        assert not (outside / staged.destination).exists()
    finally:
        os.rmdir(grant)


@pytest.mark.asyncio
async def test_native_approval_and_recovery_across_helper_and_service_restart(
    tmp_path,
    write_marker,
    write_registration,
    write_accounting,
    write_effects,
    require_qualified_storage,
    monkeypatch,
):
    from contextlib import ExitStack, contextmanager
    from pathlib import Path
    import subprocess
    import sys
    import time

    from deeptutor.services.responsibility import paired_notes as provider
    from deeptutor.workers import paired_notes as device_worker
    from tests.responsibility.conftest import accounting_file, effects_file, handoff_registration
    from tests.responsibility.test_effects_http import (
        approve,
        command,
        cut,
        eventually,
        paths,
        prepared,
    )
    from tests.responsibility.test_handoff_http import qualified
    from tests.responsibility.test_http import evaluation_http
    from tests.responsibility.test_owner import admit
    from tests.responsibility.test_u2_http import reviewed

    qualified(require_qualified_storage)
    private, grant, outside = (tmp_path / name for name in ("helper", "notes", "outside"))
    for directory in (private, grant, outside):
        directory.mkdir()
    (grant / "study-notes.txt").write_text("Chlorophyll", encoding="utf-8")
    (outside / "study-notes-copy.txt").write_text("untouched", encoding="utf-8")
    PairedNotes.pair(private, grant)
    state = {}

    @contextmanager
    def helper(port=0):
        raw = state["settings"] | {"port": port}
        config = private / "fixture.json"
        config.write_text(json.dumps(raw), encoding="utf-8")
        ready = private / "ready.json"
        ready.unlink(missing_ok=True)
        cmd = [
            sys.executable,
            "-B",
            "-c",
            "import runpy, sys, site;"
            "import deeptutor.services.responsibility as p;import deeptutor.workers as w;"
            "site.addsitedir(sys.argv.pop(1));p.__path__.insert(0,sys.argv.pop(1));"
            "w.__path__.insert(0,sys.argv.pop(1));f=sys.argv.pop(1);"
            "runpy.run_path(f,run_name='__main__')",
            str(Path.cwd() / ".venv/Lib/site-packages"),
            str(Path(provider.__file__).parent),
            str(Path(device_worker.__file__).parent),
            str(Path(__file__).with_name("paired_notes_fixture.py")),
            str(config),
        ]
        inherited = {"PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "TEMP", "TMP", "LOCALAPPDATA"}
        env = {key: value for key, value in os.environ.items() if key.upper() in inherited}
        with subprocess.Popen(
            cmd,
            env=env | {"DEEPTUTOR_HOME": str(private)},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
        ) as process:
            try:
                until = time.monotonic() + 10
                while not ready.exists():
                    assert process.poll() is None and time.monotonic() < until
                    time.sleep(0.03)
                yield process, json.loads(ready.read_text())["port"]
            finally:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=5)

    with ExitStack() as stack:

        def write(users):
            path = write_marker(users)
            marker = json.loads(path.read_text())
            registration = handoff_registration(marker)
            accounting = accounting_file(marker, registration)
            write_registration(path, registration)
            write_accounting(path, accounting)
            binding = effects_file(marker, registration, accounting)
            receiver = binding["receiver"]["identity"]
            key = provider.provider_key(
                bytes.fromhex(binding["receiver"]["key"]), receiver, users[0], ""
            )
            state["settings"] = dict(
                key=key.hex(), account=users[0], workspace="", receiver=receiver
            )
            state["process"], state["port"] = stack.enter_context(helper())
            binding["targets"].append(
                dict(account_id=users[0], operation="document.update", target=TARGET, audience=None)
            )
            binding["paired_notes"] = dict(account_id=users[0], workspace_id="", port=state["port"])
            write_effects(binding)
            return path

        async with evaluation_http(tmp_path, write, monkeypatch) as surface:
            client = surface.client
            post = await client.post("commands", json=admit().model_dump(mode="json"))
            assert post.status_code == 200, post.text
            record = post.json()["record"]
            scope = await reviewed(client)
            path, _ = paths(record)
            stage_path = path + "/paired-notes/proposal"
            other = await reviewed(client, surface.headers[1])
            refused = await client.post(stage_path, headers=other)
            assert refused.status_code in {403, 404}, refused.text
            staged = await client.post(stage_path, headers=scope)
            assert staged.status_code == 200, staged.text
            assert staged.json()["source"] == "study-notes.txt"
            assert not (grant / "study-notes-copy.txt").exists()
            exact = dict(
                operation="document.update",
                target=TARGET,
                expected_version=1,
                content=staged.text,
            )
            record, detail, path, controls = await prepared(
                surface,
                record=record,
                operation="document.update",
                exact_draft=exact,
            )
            assert detail["action"]["payload"]["provider"] == "paired-notes-v1"
            approval = approve(record, detail)
            invalid = approval | {
                "command_id": str(uuid4()),
                "command": approval["command"] | {"digest": "0" * 64},
            }
            assert (await client.post(controls, json=invalid)).status_code == 409
            (private / "abort-after-publish").touch()
            approved = await client.post(controls, json=approval)
            assert approved.status_code == 200, approved.text
            await eventually(
                client,
                path,
                lambda d: d["attempt"] and d["attempt"]["outcome"] == "unknown",
            )
            assert state["process"].wait(8) == 86
            with helper(state["port"]) as (_, actual_port):
                assert actual_port == state["port"]
                await surface.restart()
                looked_up = await client.post(
                    controls,
                    json=command(
                        "lookup",
                        intent_id=detail["intent"]["intent_id"],
                        action_id=detail["action"]["action_id"],
                        **cut(record),
                    ),
                )
                assert looked_up.status_code == 200, looked_up.text
                result = await eventually(
                    client, path, lambda d: d["attempt"]["outcome"] == "succeeded"
                )
                with closing(sqlite3.connect(private / "pairing.sqlite3")) as db:
                    [saved] = db.execute("SELECT fact FROM operations").fetchone()
                assert result["attempt"]["paired_notes_receipt_id"] == (
                    ProviderFact.model_validate_json(saved).receipt_id
                )
                assert result["attempt"]["committed_effects"] == 1
                assert (await client.post(controls, json=approval)).json()["duplicate"]
                assert (grant / "study-notes-copy.txt").read_text() == "Chlorophyll"
                assert (outside / "study-notes-copy.txt").read_text() == "untouched"


def test_lookup_returns_committed_receipt_after_grant_is_withdrawn_and_directory_removed(paired):
    _, grant, _, _, receiver, device, request = paired
    original = approval(request, receiver, proposal(device, request))
    fact = device.perform("/copy", original)
    revoke = canonical_json(request | {"nonce": str(uuid4())})
    assert device.perform("/revoke", revoke) == b'{"revoked":true}'
    moved = grant.rename(grant.with_name("withdrawn-grant"))
    assert device.perform("/lookup", lookup_request(original)) == fact
    with pytest.raises(DeviceRefusal) as rejected:
        device.perform("/lookup", lookup_request(original, digest="b" * 64))
    assert rejected.value.status == 409
    assert (moved / "study-notes-copy.txt").read_bytes() == b"Moss and lichens\n"


def test_lookup_remains_unknown_for_uncommitted_receipt_after_grant_is_withdrawn(paired):
    _, grant, _, _, receiver, device, request = paired
    original = approval(request, receiver, proposal(device, request))

    def interrupted():
        raise RuntimeError("crash after publication")

    with pytest.raises(RuntimeError, match="crash after publication"):
        device.perform("/copy", original, after_publish=interrupted)
    device.perform("/revoke", canonical_json(request | {"nonce": str(uuid4())}))
    with pytest.raises(DeviceRefusal) as unknown:
        device.perform("/lookup", lookup_request(original))
    assert unknown.value.status == 404
    assert (grant / "study-notes-copy.txt").read_bytes() == b"Moss and lichens\n"


def test_other_helper_revokes_between_prepare_and_publish(paired):
    from concurrent.futures import ThreadPoolExecutor

    private, grant, outside, _, receiver, device, request = paired
    original = approval(request, receiver, proposal(device, request))
    operation = json.loads(original)["operation_id"]
    staged = private / (operation + ".copy")
    other = PairedNotes(
        private, device.key, account=device.account, workspace=device.workspace, receiver=receiver
    )

    with ThreadPoolExecutor() as workers:

        def withdraw():
            assert staged.read_bytes() == b"Moss and lichens\n"
            response = workers.submit(
                other.perform, "/revoke", canonical_json(request | {"nonce": str(uuid4())})
            ).result(timeout=2)
            assert response == b'{"revoked":true}' and not staged.exists()

        with pytest.raises(DeviceRefusal) as refused:
            device.perform("/copy", original, after_prepare=withdraw)
    assert refused.value.status == 403
    assert not (grant / "study-notes-copy.txt").exists()
    assert (outside / "study-notes.txt").read_bytes() == b"outside grant\n"
    with closing(sqlite3.connect(device.db_path)) as db:
        persisted, published = db.execute("SELECT request,published FROM operations").fetchone()
    assert persisted == original and published == 0
    with pytest.raises(DeviceRefusal) as unknown:
        device.perform("/lookup", lookup_request(original))
    assert unknown.value.status == 404


@pytest.mark.parametrize("replace_file", [True, False])
def test_stage_id_and_digest_must_match_the_original_before_rename(paired, replace_file):
    private, grant, _, _, receiver, device, request = paired
    original = approval(request, receiver, proposal(device, request))
    stage_path = private / (json.loads(original)["operation_id"] + ".copy")

    def change_staged_file():
        if replace_file:
            stage_path.rename(stage_path.with_suffix(".outside-claim"))
            stage_path.write_bytes(b"Moss and lichens\n")
        else:
            stage_path.write_bytes(b"A changed staged document")

    with pytest.raises(FileRefusal, match="staging_file_changed"):
        device.perform("/copy", original, after_prepare=change_staged_file)
    device.perform("/revoke", canonical_json(request | {"nonce": str(uuid4())}))
    assert stage_path.exists()
    assert not (grant / "study-notes-copy.txt").exists()


@pytest.mark.parametrize("field", ["account", "workspace", "receiver", "key"])
def test_helper_restart_cannot_rebind_an_existing_enrollment(paired, field):
    private, _, _, _, receiver, device, _ = paired
    original = dict(
        account=device.account, workspace=device.workspace, receiver=receiver, key=device.key
    )
    different = {"account": "u_other", "workspace": "", "receiver": str(uuid4()), "key": b"b" * 32}
    with pytest.raises(ValueError, match="original enrollment"):
        PairedNotes(private, **(original | {field: different[field]}))
    assert PairedNotes(private, **original).device == device.device


def test_recovery_transport_sends_only_original_identity_and_checks_reply_binding(
    paired, monkeypatch
):
    from types import SimpleNamespace

    from deeptutor.services.responsibility import paired_notes as transport

    _, _, _, _, receiver_id, device, request = paired
    staged = proposal(device, request)
    original = approval(request, receiver_id, staged)
    received = {}
    receipt = device.perform("/copy", original)
    admission = SimpleNamespace(**json.loads(original))
    action = SimpleNamespace(
        account_id=device.account,
        workspace_id=device.workspace,
        target=TARGET,
        operation="document.update",
        expected_version=1,
        provider="paired-notes-v1",
    )
    binding = SimpleNamespace(
        paired_account=device.account, paired_workspace=device.workspace, paired_port=8080
    )
    master = b"m" * 32
    key = transport.provider_key(master, receiver_id, device.account, device.workspace)
    fact = ProviderFact.model_validate_json(receipt)
    from deeptutor.services.responsibility.effects import sign_fact

    reply = canonical_json(sign_fact(fact, key).model_dump(mode="json"))
    receiver = SimpleNamespace(binding=binding, _action=lambda _: action, _key=master)
    connection = SimpleNamespace(close=lambda: None)

    def capture(_, supplied_key, route, body):
        assert supplied_key == key and route == "/lookup"
        received["body"] = body

    monkeypatch.setattr(transport, "_open", lambda _: connection)
    monkeypatch.setattr(transport, "_send", capture)
    reservation = transport._PairedReservation(receiver, None)
    lookup_id = str(uuid4())
    check = reservation.lookup(admission, lookup_id=lookup_id, validate=lambda: True)
    assert json.loads(received["body"]) == {k: getattr(admission, k) for k in LOOKUP_IDENTITY} | {
        "lookup_id": lookup_id
    }

    def header_from_previous_request(_, *, header):
        assert header == "X-Paired-Notes-Signature"
        other = canonical_json(json.loads(received["body"]) | {"lookup_id": str(uuid4())})
        return reply, transport.response_signature(key, "/lookup", other, reply)

    monkeypatch.setattr(transport, "_read", header_from_previous_request)
    assert check.result() is None
    monkeypatch.setattr(
        transport,
        "_read",
        lambda _, **kwargs: (
            reply,
            transport.response_signature(key, "/lookup", received["body"], reply),
        ),
    )
    check = reservation.lookup(admission, lookup_id=str(uuid4()), validate=lambda: True)
    assert check.result().receipt_id == fact.receipt_id


def test_hardlink_to_unpublished_stage_is_not_a_publication_witness(paired):
    private, grant, _, _, receiver, device, request = paired
    original = approval(request, receiver, proposal(device, request))
    stage_path = private / (json.loads(original)["operation_id"] + ".copy")
    destination = grant / "study-notes-copy.txt"

    def place_lookalike_destination():
        try:
            os.link(stage_path, destination)
        except PermissionError:
            pytest.skip("test host denied hard-link creation")
        raise RuntimeError("crash before rename")

    with pytest.raises(RuntimeError, match="crash before rename"):
        device.perform("/copy", original, after_prepare=place_lookalike_destination)
    with pytest.raises(DeviceRefusal) as unknown:
        device.perform("/lookup", lookup_request(original))
    assert unknown.value.status == 404
    assert stage_path.exists() and destination.exists()
