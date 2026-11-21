"""N8 through native auth, arbitration, SQLite and a real contained Chromium."""

import asyncio
from contextlib import ExitStack
from hashlib import sha256
import os
import threading
from uuid import uuid4

import pytest

from tests.responsibility.test_memory_http import command as memory_command
from tests.responsibility.test_memory_http import proposal, recall, reviewed
from tests.responsibility.test_u2_http import admitted, read

pytest_plugins = ("tests.responsibility.test_occurrences_http",)
windows_image = pytest.mark.skipif(
    os.name != "nt" or not os.getenv("N8_TEST_CHROMIUM"),
    reason="Run the n8-native phase with the pinned Windows image",
)


def command(view, operation, **fields):
    return dict(
        command_id=str(uuid4()),
        command=dict(
            operation=operation,
            expected_scope_version=view["scope_version"],
            expected_control_version=view["control_version"],
            **fields,
        ),
    )


async def send(client, path, headers, envelope, status=200):
    reply = await client.post(path + "/commands", headers=headers, json=envelope)
    assert reply.status_code == status, reply.text
    assert reply.headers["Cache-Control"] == "no-store"
    return reply.json()


async def wait_run(client, path, headers, status, stage=None):
    async with asyncio.timeout(30):
        while True:
            view = await read(client, path, headers)
            run = view["run"]
            if run and run["status"] == status and (stage is None or run["stage"] == stage):
                return view
            if run and run["status"] in {"failed", "cleanup_required"} and run["status"] != status:
                pytest.fail(str(run))
            await asyncio.sleep(0.08)


@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["memory"], indirect=True)
async def test_level_7_has_no_computer_authority(occurrence_surface):
    client = occurrence_surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    result = await client.get(parent + "/computer", headers=headers)
    assert result.status_code == 404
    assert result.json()["error"]["code"] == "computer_unsupported"
    result = await client.get(parent + "/computer/runtime", headers=headers)
    assert result.status_code == 404
    assert result.json()["error"]["code"] == "computer_unsupported"


@windows_image
@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["computer"], indirect=True)
async def test_pinned_browser_blocks_navigation_beyond_the_worksheet(occurrence_surface):
    from contextlib import nullcontext

    from deeptutor.services.responsibility.computer_browser import _FLAGS, _Pipe
    from deeptutor.services.responsibility.computer_sandbox import SandboxError, SandboxJob
    from scripts.n8_readonly_probe import close_browser

    runtime = occurrence_surface.owner._computer_runtime.runtime
    assert runtime.available
    identity = uuid4()
    job = SandboxJob(runtime.binding.scratch / identity.hex, identity)
    try:
        job.launch(
            runtime.binding.executable,
            [*_FLAGS, "--user-data-dir=" + str(job.scratch / "profile")],
            b"",
            cdp=True,
        )
        pipe = _Pipe(job, lambda **_: nullcontext(), lambda: False)
        try:
            pipe.open()
            with pytest.raises(SandboxError, match="fixture_navigation_denied"):
                pipe.call("Page.navigate", {"url": "https://aven-fixture.invalid/other"})
        finally:
            close_browser(job)
    finally:
        job.stop()
    assert not job.scratch.exists()


@windows_image
@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["computer"], indirect=True)
async def test_automatic_report_charged_with_scoped_withdrawal_and_exact_memory_review(
    occurrence_surface,
):
    client = occurrence_surface.client
    headers = await reviewed(client)
    outsider = await reviewed(client, occurrence_surface.headers[1])
    _, parent, _ = await admitted(client, headers)
    path, memory = parent + "/computer", parent + "/memory"
    initial = await read(client, path, headers)
    assert initial["run"] is None and initial["can_start"]
    assert (await client.get(path, headers=outsider)).status_code == 404
    assert (await client.get(path)).status_code == 403
    assert "runtime" not in initial
    runtime_path = path + "/runtime"
    selection = await read(client, runtime_path, headers)
    qualified = selection["runtime"]
    assert qualified["available"] and qualified["network_policy"] == "sealed_fixture"
    assert qualified["browser_version"] == "143.0.7499.4"
    assert selection["can_start"] and selection["missing_capabilities"] == []
    assert (await client.get(runtime_path, headers=outsider)).status_code == 404
    denied = await read(client, runtime_path + "?requires=terminal&requires=desktop_input", headers)
    assert denied["missing_capabilities"] == ["desktop_input", "terminal"]
    assert not denied["can_start"]
    for fields, code in (
        ({"requires": ["terminal"]}, "computer_capability_unqualified"),
        ({"expected_runtime": "0" * 64}, "computer_runtime_changed"),
    ):
        reply = await send(client, path, headers, command(initial, "start", **fields), 409)
        assert reply["error"]["code"] == code
    assert (await read(client, path, headers))["run"] is None
    start = command(initial, "start")
    accepted = await send(client, path, headers, start)
    assert accepted["run_id"] == start["command_id"]
    assert (await send(client, path, headers, start))["duplicate"]
    malformed = command(initial, "start", url="https://outside.invalid")
    await send(client, path, headers, malformed, 422)
    final = await wait_run(client, path, headers, "completed", "generated")
    run = final["run"]
    assert [e["action"] for e in run["events"] if e["status"] == "executing"] == [
        "open",
        "fill",
        "generate",
    ]
    asset = path + "/runs/" + run["run_id"] + "/artifact"
    report = await client.get(asset, headers=headers)
    body = b"Reading room: North reading room\nWindow: morning\n"
    assert report.status_code == 200 and report.content == body
    assert report.headers["ETag"] == '"' + sha256(body).hexdigest() + '"'
    assert (await client.get(asset, headers=outsider)).status_code == 404
    assert (await read(client, memory, headers))["reviews"] == []
    assert await recall(client, memory, headers, "reading") == []
    unsupported = proposal(
        "Evidence from computer",
        source=dict(
            kind="computer",
            run_id=run["run_id"],
            name="reading-report.txt",
            sha256=sha256(body).hexdigest(),
        ),
    )
    await send(client, memory, headers, unsupported, 422)
    await send(client, memory, headers, proposal("I prefer morning reading."))
    assert await recall(client, memory, headers, "reading") == []
    [preview] = (await read(client, memory, headers))["reviews"]
    await send(
        client,
        memory,
        headers,
        memory_command("approve", review_id=preview["review_id"], review_digest="0" * 64),
        409,
    )
    await send(
        client,
        memory,
        headers,
        memory_command("approve", review_id=preview["review_id"], review_digest=preview["digest"]),
    )
    assert len(await recall(client, memory, headers, "reading")) == 1
    accounting = await read(client, parent + "/accounting", headers)
    usage = next(x for x in accounting["attribution"] if x["source"] == "computer")
    assert [x["consumed"] for x in usage["units"]] == ["3", "1536", "3", "0"]
    assert await read(client, path + "/commands/" + start["command_id"], headers)
    await send(client, path, headers, command(final, "withdraw", run_id=run["run_id"]))
    assert (await client.get(asset, headers=headers)).status_code == 404
    assert (await read(client, path, headers))["run"]["artifact"] is None
    await occurrence_surface.owner.close()
    runtime = occurrence_surface.db.parents[1] / "aven-computer/runtime"
    unavailable = runtime.with_name("test-runtime-unavailable")
    runtime.rename(unavailable)
    try:
        await occurrence_surface.restart()
        degraded = await read(client, runtime_path, headers)
        assert not degraded["runtime"]["available"] and not degraded["can_start"]
        assert degraded["start_blocked"] == "computer_runtime_unavailable"
        rejected = await send(client, path, headers, command(initial, "start"), 503)
        assert rejected["error"]["code"] == "computer_runtime_unavailable"
        assert await read(client, path + "/commands/" + start["command_id"], headers) == accepted
        assert (await send(client, path, headers, start))["duplicate"]
    finally:
        unavailable.rename(runtime)
    await occurrence_surface.restart()
    assert (await read(client, runtime_path, headers))["runtime"]["available"]
    assert (await client.get(asset, headers=headers)).status_code == 404
    assert len(await recall(client, memory, headers, "reading")) == 1


@windows_image
@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["computer"], indirect=True)
async def test_takeover_waits_for_real_profile_cleanup_discards_late_step_and_rejects_stale_input(
    occurrence_surface,
    monkeypatch,
):
    from deeptutor.services.responsibility.computer_browser import _Pipe

    client = occurrence_surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/computer"
    observed, release = threading.Event(), threading.Event()
    original = _Pipe.open

    def hold_first(pipe):
        original(pipe)
        if not observed.is_set():
            observed.set()
            assert release.wait(12)

    monkeypatch.setattr(_Pipe, "open", hold_first)
    await send(client, path, headers, command(await read(client, path, headers), "start"))
    try:
        assert await asyncio.to_thread(observed.wait, 12), "the real Chromium page did not open"
        executing = await wait_run(client, path, headers, "executing", "blank")
        run = executing["run"]
        takeover = command(executing, "takeover", run_id=run["run_id"])
        await send(client, path, headers, takeover)
        pending = await wait_run(client, path, headers, "stopping")
        scratch = occurrence_surface.db.parents[1] / "aven-computer/work"
        assert len(list(scratch.iterdir())) == 1
        assert pending["run"]["mode"] == "agent"
        stale = command(
            pending,
            "fill",
            run_id=run["run_id"],
            expected_revision=run["revision"],
            draft="Early input",
            window="morning",
        )
        await send(client, path, headers, stale, 409)
        assert (await send(client, path, headers, takeover))["duplicate"]
    finally:
        release.set()

    owner = await wait_run(client, path, headers, "owner_control", "blank")
    assert list(scratch.iterdir()) == []

    assert owner["run"]["mode"] == "owner"
    await send(client, path, headers, stale, 409)
    fill = command(
        owner,
        "fill",
        run_id=run["run_id"],
        expected_revision=owner["run"]["revision"],
        draft="Owner reading room",
        window="afternoon",
    )
    await send(client, path, headers, fill)
    filled = await wait_run(client, path, headers, "owner_control", "filled")
    await send(
        client,
        path,
        headers,
        command(
            filled, "generate", run_id=run["run_id"], expected_revision=filled["run"]["revision"]
        ),
    )
    complete = await wait_run(client, path, headers, "completed")
    assert complete["run"]["draft"] == "Owner reading room"
    assert (
        await client.get(path + "/runs/" + run["run_id"] + "/artifact", headers=headers)
    ).content == (b"Reading room: Owner reading room\nWindow: afternoon\n")
    assert list(scratch.iterdir()) == []


@windows_image
@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["computer"], indirect=True)
async def test_held_windows_file_blocks_takeover_and_retains_original_cleanup(
    occurrence_surface, monkeypatch
):
    import win32con
    import win32file
    import win32job

    from deeptutor.services.responsibility import computer_sandbox
    from deeptutor.services.responsibility.computer_browser import _Pipe

    client = occurrence_surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/computer"
    observed, release = threading.Event(), threading.Event()
    prior_input_fenced = threading.Event()
    refuse_profile_delete = threading.Event()
    runtime_path = path + "/runtime"
    profile_deleted = []
    job = None
    original_open, original_delete = _Pipe.open, computer_sandbox._delete_profile

    def observe_open(pipe):
        nonlocal job
        original_open(pipe)
        job = pipe.job
        observed.set()
        assert release.wait(15)
        try:
            pipe.fill("Prior holder input", "morning")
        except computer_sandbox.SandboxError as exc:
            if str(exc) == "fenced":
                prior_input_fenced.set()
            raise

    def observe_profile_delete(name):
        if refuse_profile_delete.is_set():
            raise computer_sandbox.SandboxError("injected_profile_delete_failure")
        original_delete(name)
        profile_deleted.append(name)

    monkeypatch.setattr(_Pipe, "open", observe_open)
    monkeypatch.setattr(computer_sandbox, "_delete_profile", observe_profile_delete)
    await send(client, path, headers, command(await read(client, path, headers), "start"))
    try:
        assert await asyncio.to_thread(observed.wait, 12), "the real Chromium page did not open"
        executing = await wait_run(client, path, headers, "executing", "blank")
        run_id = executing["run"]["run_id"]
        held_file = job.scratch / "held-by-test.txt"
        with ExitStack() as witness:
            handle = win32job.OpenJobObject(
                0x0004, False, computer_sandbox._job_name(job.name)
            )  # QUERY
            witness.callback(handle.Close)

            def active_processes():
                return win32job.QueryInformationJobObject(
                    handle,
                    win32job.JobObjectBasicAccountingInformation,
                )["ActiveProcesses"]

            assert active_processes() > 0
            with ExitStack() as file_reference:
                # Share reads and writes without allowing Windows to delete this synthetic file.
                locked = win32file.CreateFile(
                    str(held_file),
                    win32con.GENERIC_READ | win32con.GENERIC_WRITE,
                    win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE,
                    None,
                    win32con.CREATE_NEW,
                    win32con.FILE_ATTRIBUTE_NORMAL,
                    None,
                )
                file_reference.callback(locked.Close)
                takeover = await send(
                    client, path, headers, command(executing, "takeover", run_id=run_id)
                )
                release.set()
                blocked = await wait_run(client, runtime_path, headers, "cleanup_required", "blank")
                assert active_processes() == 0
                assert prior_input_fenced.is_set()
                assert held_file.is_file() and profile_deleted == []
                assert blocked["run"]["reason"] == "scratch_cleanup_unconfirmed"
                assert (await read(client, path, headers))["run"]["reason"] == "cleanup_unconfirmed"
                assert blocked["run"]["mode"] == "agent" and not blocked["can_start"]
                early_fill = command(
                    blocked,
                    "fill",
                    run_id=run_id,
                    expected_revision=blocked["run"]["revision"],
                    draft="Owner reading room",
                    window="morning",
                )
                await send(client, path, headers, early_fill, 409)

                cancel = command(blocked, "cancel", run_id=run_id)
                cancel_receipt = await send(client, path, headers, cancel)
                retrying = await wait_run(client, runtime_path, headers, "stopping")
                assert retrying["run"]["reason"] == "cleanup_retry_in_progress"
                assert (await read(client, path, headers))["run"]["reason"] == "owner_cancelled"
                blocked = await wait_run(client, runtime_path, headers, "cleanup_required", "blank")
                assert blocked["run"]["reason"] == "scratch_cleanup_unconfirmed"
                assert blocked["run"]["run_id"] == run_id and not blocked["can_start"]
                assert (
                    await read(client, path + "/commands/" + cancel["command_id"], headers)
                    == cancel_receipt
                )
                assert (await send(client, path, headers, cancel))["duplicate"]

            refuse_profile_delete.set()
            await send(client, path, headers, command(blocked, "cancel", run_id=run_id))
            profile_pending = await wait_run(
                client, runtime_path, headers, "cleanup_required", "blank"
            )
            assert active_processes() == 0 and not job.scratch.exists() and profile_deleted == []
            assert profile_pending["run"]["reason"] == "profile_cleanup_unconfirmed"
            assert profile_pending["run"]["mode"] == "agent" and not profile_pending["can_start"]

            refuse_profile_delete.clear()
            await send(client, path, headers, command(profile_pending, "cancel", run_id=run_id))
            cancelled = await wait_run(client, path, headers, "cancelled", "blank")
            assert active_processes() == 0 and not job.scratch.exists()
            assert profile_deleted == [job.name]
            assert cancelled["run"]["run_id"] == run_id and cancelled["run"]["artifact"] is None
            assert cancelled["can_start"]
            assert (
                await read(client, path + "/commands/" + takeover["command_id"], headers)
                == takeover
            )
            await send(client, path, headers, early_fill, 409)
    finally:
        refuse_profile_delete.clear()
        release.set()


@windows_image
@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["computer"], indirect=True)
async def test_browser_input_rechecks_the_canonical_registration_after_reservation(
    occurrence_surface, monkeypatch
):
    from deeptutor.services.responsibility.computer_browser import _Pipe
    from deeptutor.services.responsibility.config import ProfileError

    client = occurrence_surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/computer"
    marked, denied = threading.Event(), threading.Event()
    original = occurrence_surface.owner._check_registration
    original_open = _Pipe.open

    def mark_before_browser(pipe):
        marked.set()
        original_open(pipe)

    def lost_binding(profile):
        if threading.current_thread().name == "responsibility-computer-step" and marked.is_set():
            denied.set()
            raise ProfileError("memory_binding_mismatch")
        return original(profile)

    monkeypatch.setattr(_Pipe, "open", mark_before_browser)
    monkeypatch.setattr(occurrence_surface.owner, "_check_registration", lost_binding)
    await send(client, path, headers, command(await read(client, path, headers), "start"))
    stopped = await wait_run(client, path, headers, "failed", "blank")
    assert denied.is_set()
    assert stopped["run"]["reason"] == "step_unconfirmed"
    assert stopped["run"]["artifact"] is None


@windows_image
@pytest.mark.asyncio
@pytest.mark.parametrize("occurrence_surface", ["computer"], indirect=True)
async def test_replacement_reaps_original_scratch_with_the_image_unavailable(
    occurrence_surface, monkeypatch
):
    from deeptutor.services.responsibility.computer_browser import ComputerResult, _Pipe
    from deeptutor.services.responsibility.computer_sandbox import SandboxError, SandboxJob

    client = occurrence_surface.client
    headers = await reviewed(client)
    _, parent, _ = await admitted(client, headers)
    path = parent + "/computer"
    base = occurrence_surface.db.parents[1] / "aven-computer"
    observed = threading.Event()
    original_open = _Pipe.open

    def hold_until_fenced(pipe):
        original_open(pipe)
        observed.set()
        for _ in range(400):
            if pipe.cancelled():
                return
            threading.Event().wait(0.025)
        raise SandboxError("fixture_fence_not_observed")

    def fail_cleanup(_):
        raise SandboxError("injected_cleanup_failure")

    monkeypatch.setattr(_Pipe, "open", hold_until_fenced)
    current_runtime = occurrence_surface.owner._computer_runtime.runtime
    with monkeypatch.context() as faults:
        faults.setattr(SandboxJob, "clean", fail_cleanup)
        faults.setattr(
            current_runtime,
            "reap",
            lambda _: ComputerResult(False, False, None, "cleanup_unconfirmed"),
        )
        started = await send(
            client, path, headers, command(await read(client, path, headers), "start")
        )
        assert await asyncio.to_thread(observed.wait, 12)
        await occurrence_surface.owner.close()
    assert len(list((base / "work").iterdir())) == 1

    (base / "runtime").rename(base / "test-runtime-unavailable")
    try:
        await occurrence_surface.restart()
        view = await read(client, path + "/runtime", headers)
        assert not view["runtime"]["available"] and not view["can_start"]
        assert view["run"]["run_id"] == started["run_id"]
        assert view["run"]["status"] == "interrupted"
        assert view["run"]["reason"] == "owner_restart_outcome_unknown"
        assert list((base / "work").iterdir()) == []
        assert await read(client, path + "/commands/" + started["command_id"], headers) == started
    finally:
        (base / "test-runtime-unavailable").rename(base / "runtime")
