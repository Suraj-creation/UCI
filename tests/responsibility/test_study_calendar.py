from contextlib import contextmanager
from dataclasses import replace
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from deeptutor.services.responsibility.calendar_payload import CALENDAR_TARGET, CalendarPayload
from deeptutor.services.responsibility.effects_config import EffectTarget
from deeptutor.services.responsibility.study_calendar import (
    SandboxCalendarReceiver,
    provider_key,
    request_signature,
)
from tests.responsibility.test_fake_effect_receiver import receiver_env as receiver_env


def draft():
    return json.dumps(
        {
            "format": "aven-calendar-session-v1",
            "title": "Study photosynthesis",
            "start_utc": "2030-03-01T09:10:00Z",
            "end_utc": "2030-03-01T10:10:00Z",
        }
    )


@contextmanager
def provider(directory, receiver, account, key):
    directory.mkdir()
    (directory / "provider.json").write_text(
        json.dumps(dict(receiver=receiver, account=account, key=key.hex()))
    )
    allowed = {
        "PATH",
        "SYSTEMROOT",
        "WINDIR",
        "SYSTEMDRIVE",
        "COMSPEC",
        "PATHEXT",
        "TEMP",
        "TMP",
        "LANG",
        "LOCALAPPDATA",
        "PYTHONPATH",
    }
    environment = {name: value for name, value in os.environ.items() if name.upper() in allowed}
    environment.update(DEEPTUTOR_HOME=str(directory), PYTHONDONTWRITEBYTECODE="1")
    with subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-m",
            "tests.responsibility.calendar_sandbox_provider",
            "--directory",
            str(directory),
        ],
        stdin=subprocess.DEVNULL,
        cwd=Path(__file__).resolve().parents[2],
        stdout=subprocess.DEVNULL,
        env=environment,
    ) as process:
        try:
            until = time.monotonic() + 15
            while not (directory / "ready.json").exists():
                assert process.poll() is None and time.monotonic() < until
                time.sleep(0.03)
            yield json.loads((directory / "ready.json").read_text())["port"]
        finally:
            process.terminate()
            process.wait(5)


def call(port, key, path, body=b""):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        c.request(
            "POST",
            path,
            body=body,
            headers={"Authorization": "HMAC " + request_signature(key, path, body)},
        )
        response = c.getresponse()
        return response.status, response.read()
    finally:
        c.close()


def test_separate_calendar_recovers_original_receipt_after_lost_response(receiver_env, tmp_path):
    home, binding, epoch, make = receiver_env
    key = provider_key(
        bytes.fromhex(binding.receiver_key.get_secret_value()), binding.receiver_id, "u_alice"
    )
    binding.targets += (EffectTarget("u_alice", "document.update", CALENDAR_TARGET, None),)
    binding.calendar_account = "u_alice"
    directory = tmp_path / "independent-calendar"
    with provider(directory, binding.receiver_id, binding.calendar_account, key) as port:
        binding.calendar_port = port
        receiver = SandboxCalendarReceiver.open(
            home, binding, epoch, initialized=False, admitted=False
        )

        def original(content):
            import hashlib

            from deeptutor.services.responsibility.effects import canonical_json

            item = make("document.update", target=CALENDAR_TARGET, content=content)
            raw = canonical_json(
                json.loads(item.canonical_bytes) | {"provider": "sandbox-calendar-v1"}
            )
            return replace(item, digest=hashlib.sha256(raw).hexdigest(), canonical_bytes=raw)

        admission = original(draft())
        admission = replace(
            admission, operation_id=admission.action_id, idempotency_key=admission.action_id
        )
        (directory / "drop-after-success-once").touch()
        reservation = receiver.reserve()
        try:
            assert reservation.accept(admission, validate=lambda _: True).result() is None
        finally:
            reservation.close()
        rejected = receiver.reserve()
        try:
            assert rejected.accept(admission, validate=lambda _: False) is None
        finally:
            rejected.close()
        status, items = call(port, key, "/list")
        assert status == 200
        assert json.loads(items) == [
            dict(
                uid=admission.action_id,
                destination=CALENDAR_TARGET,
                title="Study photosynthesis",
                start_utc="2030-03-01T09:10:00Z",
                end_utc="2030-03-01T10:10:00Z",
            )
        ]
        reopened = SandboxCalendarReceiver.open(
            home, binding, epoch, initialized=True, admitted=True
        )
        from uuid import uuid4

        def lookup():
            reserved = reopened.reserve(lookup=True)
            try:
                return reserved.lookup(
                    admission, lookup_id=str(uuid4()), validate=lambda: True
                ).result()
            finally:
                reserved.close()

        fact = lookup()
        assert (
            fact.outcome == "succeeded"
            and fact.operation_id == admission.action_id
            and fact.digest == admission.digest
        )
        assert lookup().receipt_id == fact.receipt_id
        other = original(draft().replace("photosynthesis", "another topic"))
        other = replace(
            other,
            action_id=admission.action_id,
            operation_id=admission.action_id,
            idempotency_key=admission.action_id,
        )
        reserved = reopened.reserve()
        try:
            assert reserved.accept(other, validate=lambda _: True).result() is None
        finally:
            reserved.close()
        assert json.loads(call(port, key, "/list")[1]) == json.loads(items)
        (directory / "revoked").touch()
        assert lookup() is None


def test_calendar_refuses_invitations_and_invalid_times():
    plain = json.loads(draft())
    for changes in (
        {"attendees": ["other"]},
        {"title": "A\nATTENDEE:other"},
        {"end_utc": plain["start_utc"]},
    ):
        with pytest.raises(ValueError):
            CalendarPayload.parse(json.dumps(plain | changes))


@pytest.mark.asyncio
async def test_calendar_exact_native_approval_one_effect_unknown_and_recovery(
    tmp_path,
    write_marker,
    write_registration,
    write_accounting,
    write_effects,
    require_qualified_storage,
    monkeypatch,
):
    import asyncio
    from contextlib import ExitStack
    from uuid import uuid4

    from tests.responsibility.conftest import accounting_file, effects_file, handoff_registration
    from tests.responsibility.test_effects_http import approve, command, cut, eventually, prepared
    from tests.responsibility.test_handoff_http import qualified
    from tests.responsibility.test_http import evaluation_http

    qualified(require_qualified_storage)
    directory = tmp_path / "independent-provider"
    state = {}
    with ExitStack() as stack:

        def write(uids):
            path = write_marker(uids)
            marker = json.loads(path.read_text())
            registration = handoff_registration(marker)
            accounting = accounting_file(marker, registration)
            write_registration(path, registration)
            write_accounting(path, accounting)
            binding = effects_file(marker, registration, accounting)
            key = provider_key(
                bytes.fromhex(binding["receiver"]["key"]), binding["receiver"]["identity"], uids[0]
            )
            port = stack.enter_context(
                provider(directory, binding["receiver"]["identity"], uids[0], key)
            )
            binding["targets"].append(
                dict(
                    account_id=uids[0],
                    operation="document.update",
                    target=CALENDAR_TARGET,
                    audience=None,
                )
            )
            binding["sandbox_calendar"] = {"account_id": uids[0], "port": port}
            write_effects(binding)
            state.update(port=port, key=key)
            return path

        async with evaluation_http(tmp_path, write, monkeypatch) as surface:
            client = surface.client
            exact = dict(
                operation="document.update",
                target=CALENDAR_TARGET,
                expected_version=1,
                content=draft(),
            )
            record, detail, path, commands = await prepared(
                surface, operation="document.update", exact_draft=exact
            )
            assert detail["action"]["payload"]["provider"] == "sandbox-calendar-v1"
            approval = approve(record, detail)
            assert (await client.get(path.rsplit("/", 1)[0])).json()[
                "calendar_target"
            ] == CALENDAR_TARGET
            assert json.loads(call(state["port"], state["key"], "/list")[1]) == []
            invalid = {
                **approval,
                "command_id": str(uuid4()),
                "command": {**approval["command"], "digest": "0" * 64},
            }
            assert (await client.post(commands, json=invalid)).status_code == 409
            (directory / "drop-after-success-once").touch()
            result = await client.post(commands, json=approval)
            assert result.status_code == 200, result.text
            await eventually(
                client, path, lambda d: d["attempt"] and d["attempt"]["outcome"] == "unknown"
            )
            until = time.monotonic() + 10
            while not json.loads(call(state["port"], state["key"], "/list")[1]):
                assert time.monotonic() < until
                await asyncio.sleep(0.03)
            await surface.restart()
            original = (await client.get(path)).json()
            assert original["attempt"]["outcome"] == "unknown"
            checked = await client.post(
                commands,
                json=command(
                    "lookup",
                    intent_id=detail["intent"]["intent_id"],
                    action_id=detail["action"]["action_id"],
                    **cut(record),
                ),
            )
            assert checked.status_code == 200, checked.text
            final = await eventually(client, path, lambda d: d["attempt"]["outcome"] == "succeeded")
            assert final["attempt"]["committed_effects"] == 1
            from contextlib import closing
            import sqlite3

            with closing(
                sqlite3.connect((directory / "calendar.sqlite3").as_uri() + "?mode=ro", uri=True)
            ) as source:
                [saved_receipt] = source.execute(
                    "SELECT receipt FROM events WHERE uid=?", (detail["action"]["action_id"],)
                ).fetchone()
            assert (
                final["attempt"]["calendar_receipt_id"] == json.loads(saved_receipt)["receipt_id"]
            )
            assert (await client.post(commands, json=approval)).json()["duplicate"]
            [item] = json.loads(call(state["port"], state["key"], "/list")[1])
            assert (
                item["uid"] == detail["action"]["action_id"]
                and item["title"] == "Study photosynthesis"
            )
