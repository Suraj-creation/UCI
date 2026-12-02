import json
import os
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_main_startup_failure_drains_started_owner(monkeypatch):
    from deeptutor.api import main
    from deeptutor.app import container
    from deeptutor.services import auth
    from tests.responsibility.conftest import evaluation_marker

    root = Path(os.environ["DEEPTUTOR_HOME"]) / "data/system/aven"
    root.mkdir(parents=True, exist_ok=True)
    marker = root / "evaluation.json"
    marker.write_text(json.dumps(evaluation_marker([str(uuid4())])), encoding="utf-8")
    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-startup-test")
    settings = {
        **container.load_system_settings(),
        "responsibility_lifecycle": {"mode": "evaluation", "profile": "evaluation-v1"},
    }
    monkeypatch.setattr(container, "load_system_settings", lambda: settings)
    active = container.ApplicationContainer.build()
    monkeypatch.setattr(main.app.state, "application_container", active, raising=False)

    async def fail_after_owner_start():
        assert json.loads(marker.read_text())["initialization"] == "ready"
        raise RuntimeError("cut after canonical owner start")

    monkeypatch.setattr(active, "run_startup_data_migrations", fail_after_owner_start)
    successor = container.ApplicationContainer.build()
    try:
        with pytest.raises(RuntimeError, match="cut after canonical owner start"):
            async with main.app.router.lifespan_context(main.app):
                pytest.fail("cut must stop startup")
        assert not main.app.state.ready
        await successor.start()
        assert (
            await successor.responsibility_owner.availability(None)
        ).reason == "authentication_required"
    finally:
        await active.close()
        await successor.close()


def test_exported_schema_preserves_turn_and_covers_stream_only_events():
    from deeptutor.api.contracts.export import render_contracts
    from deeptutor.api.contracts.turn_protocol import TurnProtocolDocument
    from deeptutor.api.main import app

    assert "CommandEnvelope" in app.openapi()["components"]["schemas"]
    rendered = render_contracts()
    openapi = json.loads(rendered["openapi.json"])
    assert json.loads(rendered["turn-protocol.json"]) == TurnProtocolDocument.model_json_schema()
    assert openapi["x-deeptutor-web-protocol-version"] == "2.0"
    schemas = openapi["components"]["schemas"]
    assert {
        "ResponsibilityProtocolDocument",
        "ChangeEnvelope",
        "CommandEnvelope",
        "ResponsibilityTransportError",
        "AccessLost",
        "InboxReconciliation",
    } <= schemas.keys()
    prefix = "/api/responsibilities/v1"
    ops = {
        op["operationId"]
        for path, entry in openapi["paths"].items()
        if path.startswith(prefix)
        for op in entry.values()
    }
    assert ops == {
        f"responsibility_v1_{suffix}"
        for suffix in (
            "availability",
            "commands_post",
            "command_get",
            "snapshot_get",
            "inbox_get",
            "detail_get",
            "events_get",
            "planning_handoff_get",
            "accounting_get",
            "effects_get",
            "effect_detail_get",
            "effect_commands_post",
            "effect_command_get",
            "paired_notes_proposal",
            "paired_notes_revoke",
            "u2_get",
            "u2_start_post",
            "u2_receipt_get",
            "u2_history_get",
            "u2_artifact_get",
            "occurrence_get",
            "occurrence_command_post",
            "occurrence_receipt_get",
            "memory_get",
            "memory_command_post",
            "memory_receipt_get",
            "memory_recall_post",
            "computer_get",
            "computer_runtime_get",
            "computer_desktop_host",
            "computer_heartbeat",
            "computer_command_post",
            "computer_receipt_get",
            "computer_artifact_get",
        )
    }
    post = openapi["paths"][prefix + "/commands"]["post"]
    assert {"dt_workspace", "x-deeptutor-workspace"} <= {p["name"] for p in post["parameters"]}
    occurrence_path = prefix + "/responsibilities/{responsibility_id}/occurrences"
    for suffix, method in (("", "get"), ("/commands", "post"), ("/commands/{command_id}", "get")):
        operation = openapi["paths"][occurrence_path + suffix][method]
        reviewed = next(
            parameter
            for parameter in operation["parameters"]
            if parameter["name"] == "X-Responsibility-Context"
        )
        assert reviewed["required"] is True
    memory_path = prefix + "/responsibilities/{responsibility_id}/memory"
    for suffix, method in (
        ("", "get"),
        ("/commands", "post"),
        ("/commands/{command_id}", "get"),
        ("/recall", "post"),
    ):
        operation = openapi["paths"][memory_path + suffix][method]
        assert (
            next(
                parameter
                for parameter in operation["parameters"]
                if parameter["name"] == "X-Responsibility-Context"
            )["required"]
            is True
        )
    u2_history = openapi["paths"][prefix + "/responsibilities/{responsibility_id}/u2/{run_id}"][
        "get"
    ]
    computer_path = prefix + "/responsibilities/{responsibility_id}/computer"
    for suffix, method in (
        ("", "get"),
        ("/runtime", "get"),
        ("/commands", "post"),
        ("/commands/{command_id}", "get"),
        ("/runs/{run_id}/artifact", "get"),
    ):
        operation = openapi["paths"][computer_path + suffix][method]
        assert (
            next(
                parameter
                for parameter in operation["parameters"]
                if parameter["name"] == "X-Responsibility-Context"
            )["required"]
            is True
        )
    runtime_read = openapi["paths"][computer_path + "/runtime"]["get"]
    assert runtime_read["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ComputerRuntimeView",
    }
    reviewed = next(p for p in u2_history["parameters"] if p["name"] == "X-Responsibility-Context")
    assert reviewed["required"] and reviewed["in"] == "header"
    assert u2_history["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/U2RunHistory"
    )
    detail = openapi["paths"][prefix + "/responsibilities/{id}"]["get"]
    history_limit = next(p["schema"] for p in detail["parameters"] if p["name"] == "history_limit")
    assert (history_limit["minimum"], history_limit["maximum"]) == (1, 100)
    assert post["requestBody"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/CommandEnvelope"
    )
    assert (
        "text/event-stream"
        in openapi["paths"][prefix + "/events"]["get"]["responses"]["200"]["content"]
    )


def test_evaluation_input_rejects_nonordinary_file_before_reading(tmp_path):
    from scripts import verify_responsibility_slice as runner

    web = tmp_path / "web"
    web.mkdir()
    ordinary = tmp_path / "ordinary.txt"
    ordinary.write_text("fixture")
    linked = web / "next-env.d.ts"
    os.link(ordinary, linked)
    with pytest.raises(RuntimeError, match="ordinary"):
        runner.project_bytes(web, Path("next-env.d.ts"))


def test_evaluation_private_next_project_preserves_concurrent_edit(tmp_path, monkeypatch):
    from scripts import verify_responsibility_slice as runner

    web = tmp_path / "web"
    web.mkdir()
    declaration = web / "next-env.d.ts"
    declaration.write_text("original")
    (web / "tsconfig.json").write_text("{}")
    (web / "node_modules").mkdir()
    include_tool = Path("scripts/next-type-includes.mjs")
    (web / "scripts").mkdir()
    (web / include_tool).write_bytes((runner.WEB / include_tool).read_bytes())
    version = tmp_path / "deeptutor" / "__version__.py"
    version.parent.mkdir()
    version.write_text('__version__ = "fixture"')
    monkeypatch.setattr(runner, "WEB", web)
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(
        runner,
        "project_files",
        lambda env: [Path("next-env.d.ts"), Path("tsconfig.json"), include_tool],
    )
    with runner.fresh_home() as home:
        with pytest.raises(RuntimeError, match="changed"):
            with runner.next_inputs(runner.environment(home)) as (project, _):
                (project / "next-env.d.ts").write_text("private Next output")
                assert declaration.read_text() == "original"
                declaration.write_text("concurrent user edit")
        assert declaration.read_text() == "concurrent user edit"


@pytest.mark.parametrize(("override", "seconds"), [(None, 900), ("1800", 1800)])
def test_evaluation_packaged_build_deadline(tmp_path, monkeypatch, override, seconds):
    from scripts import verify_responsibility_slice as runner

    key = "DEEPTUTOR_EVAL_PACKAGED_BUILD_TIMEOUT_SECONDS"
    monkeypatch.delenv(key, raising=False)
    if override is not None:
        monkeypatch.setenv(key, override)

    assert runner.packaged_build_timeout(runner.environment(tmp_path)) == seconds


def test_evaluation_rejects_invalid_packaged_build_deadline():
    from scripts import verify_responsibility_slice as runner

    key = "DEEPTUTOR_EVAL_PACKAGED_BUILD_TIMEOUT_SECONDS"
    for override in ("0", "-1", "two minutes"):
        with pytest.raises(ValueError, match=key):
            runner.packaged_build_timeout({key: override})


def test_evaluation_waits_for_actual_backend_after_launcher_failure():
    from scripts import verify_responsibility_slice as runner

    waits = []

    class Process:
        def __init__(self, name, code):
            self.name, self.code = name, code

        def wait(self, timeout):
            waits.append(self.name)
            return self.code

    with pytest.raises(RuntimeError, match="shutdown"):
        runner.wait_backend_exit(Process("launcher", 7), Process("ASGI", 0))
    assert set(waits) == {"launcher", "ASGI"}


@pytest.mark.parametrize("label", ["test", "backend"])
def test_evaluation_tree_reaps_child_after_root_exit_and_identification_failure(label):
    from scripts import verify_responsibility_slice as runner

    # The Node parent deliberately exits before teardown. Its harmless child
    # continues waiting, under the group's retained identity / kernel job.
    script = """
const {spawn} = require('node:child_process');
const child = spawn(process.execPath, ['-e', 'setInterval(() => {}, 1000)'], {
  stdio: 'ignore', windowsHide: true, detached: process.platform === 'win32'
});
require('node:fs').writeFileSync(process.argv[1], String(child.pid));
child.unref();
"""
    with runner.fresh_home() as home:
        pid_file = home / "leaf.pid"
        handle = None
        try:
            failure = "identification cut" if label == "test" else "forced process cleanup"
            with pytest.raises(RuntimeError, match=failure):
                with runner.process_tree(
                    [runner.node_binary(), "-e", script, pid_file],
                    runner.environment(home),
                    home / "job.log",
                    label,
                    home,
                ) as (launcher, job):
                    assert launcher.wait(timeout=10) == 0
                    pid = int(pid_file.read_text())
                    if job is not None:
                        handle = job.identify(pid)
                        assert handle.poll() is None
                    if label == "backend":
                        # Normal context exit still fails qualification when force
                        # is needed to remove an independently observed live leaf.
                        pass
                    elif job is not None:
                        # PID 0 cannot be opened as a user process. Cleanup must
                        # still reach the already-owned leaf after that failure.
                        try:
                            job.identify(0)
                        except OSError as error:
                            raise RuntimeError("identification cut") from error
                        pytest.fail("OpenProcess unexpectedly accepted PID 0")
                    else:
                        raise RuntimeError("identification cut")
            if handle is not None:
                assert handle.wait(timeout=0) != 0
            else:
                try:
                    stat = Path(f"/proc/{pid}/stat").read_bytes()
                except (FileNotFoundError, ProcessLookupError):
                    pass  # The kernel has already removed the child.
                else:
                    assert stat.rsplit(b")", 1)[1].split()[0] == b"Z"
        finally:
            if handle is not None:
                handle.close()


@pytest.mark.asyncio
async def test_evaluation_lifespan_shutdown_failure_rejects_generation(tmp_path, monkeypatch):
    from tests.responsibility import evaluation_app

    async def fixture(scope, receive, send):
        assert scope["type"] == "lifespan"
        assert (await receive())["type"] == "lifespan.startup"
        await send({"type": "lifespan.startup.complete"})
        assert (await receive())["type"] == "lifespan.shutdown"
        await send({"type": "lifespan.shutdown.failed", "message": "fixture close failure"})

    monkeypatch.setattr(evaluation_app, "make_app", lambda home: fixture)
    (tmp_path / "stop-server").touch()
    with pytest.raises(RuntimeError, match="shutdown"):
        await evaluation_app.serve(tmp_path, 0)
    assert not (tmp_path / "shutdown-complete").exists()


@pytest.mark.skipif(os.name == "nt", reason="Windows runs the N8 AppContainer phases")
@pytest.mark.parametrize("phase", ["n8-native", "n8-browser", "n8-handoff-browser"])
def test_n8_phases_report_not_run_off_windows(monkeypatch, capsys, phase):
    from scripts import verify_responsibility_slice as runner

    monkeypatch.setattr(runner.sys, "argv", ["verify", "--phase", phase])
    monkeypatch.setattr(runner, "fresh_home", None)  # never reached
    with pytest.raises(SystemExit) as stopped:
        runner.main()
    assert stopped.value.code == 2
    assert f"{phase}: NOT RUN: the N8 AppContainer worksheet requires Windows 11 x64" in (
        capsys.readouterr().out
    )
