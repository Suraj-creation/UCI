"""Run the packaged four-worker browser acceptance on private loopback listeners."""

from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, Request, build_opener

import psutil
import redis

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
PROJECTS = ("multi-worker-turns-desktop", "multi-worker-turns-mobile")


def ports(count):
    with ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(count)]
        for listener in sockets:
            listener.bind(("127.0.0.1", 0))
        return [listener.getsockname()[1] for listener in sockets]


def stop(process):
    if process.poll() is not None:
        return
    parent = psutil.Process(process.pid)
    children = parent.children(recursive=True)
    for child in [*reversed(children), parent]:
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs([parent, *children], timeout=10)
    if alive:
        raise RuntimeError("A fixture process did not stop")
    process.wait(timeout=10)


def launch(stack, argv, *, env, cwd, log):
    output = stack.enter_context(log.open("wb"))
    child = subprocess.Popen(argv, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT)
    stack.callback(stop, child)
    return child


def ready(process, probe, log):
    deadline = time.monotonic() + 120
    while process.poll() is None and time.monotonic() < deadline:
        try:
            if value := probe():
                return value
        except (OSError, redis.RedisError):
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Fixture did not become ready. See {log}")


def run_project(args, project, node):
    report = args.evidence / project
    report.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(prefix="deeptutor-four-worker-") as temp,
        ExitStack() as processes,
    ):
        home = Path(temp).resolve()
        (home / ".multiworker-fixture").touch()
        redis_port, frontend_port, *worker_ports = ports(6)
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "SYSTEMROOT",
                "WINDIR",
                "COMSPEC",
                "PATHEXT",
                "TEMP",
                "TMP",
                "TMPDIR",
                "USERPROFILE",
                "LOCALAPPDATA",
                "APPDATA",
                "HOME",
                "LANG",
                "LC_ALL",
                "PLAYWRIGHT_BROWSERS_PATH",
                "CI",
            }
        }
        env.update(
            DEEPTUTOR_HOME=str(home),
            PYTHONPATH=str(ROOT),
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONIOENCODING="utf-8",
            DEEPTUTOR_TURN_E2E_FIXTURE="1",
            NEXT_TELEMETRY_DISABLED="1",
        )
        redis_process = launch(
            processes,
            [
                args.redis_server,
                "--bind",
                "127.0.0.1",
                "--port",
                str(redis_port),
                "--save",
                "",
                "--appendonly",
                "no",
            ],
            env=env,
            cwd=home,
            log=report / "redis.log",
        )
        cache = redis.Redis(host="127.0.0.1", port=redis_port, socket_connect_timeout=2)
        processes.callback(cache.close)
        ready(redis_process, cache.ping, report / "redis.log")
        settings = home / "data/user/settings"
        settings.mkdir(parents=True)
        (settings / "system.json").write_text(
            json.dumps({"backend_workers": 4, "version_check_enabled": False}), encoding="utf-8"
        )
        (settings / "integrations.json").write_text(
            json.dumps(
                {
                    "turn_coordination": {
                        "backend": "redis",
                        "redis_url": f"redis://127.0.0.1:{redis_port}/0",
                        "key_prefix": secrets.token_hex(12),
                        "lease_ttl_seconds": 10,
                        "renew_interval_seconds": 2,
                        "recovery_interval_seconds": 2,
                    }
                }
            ),
            encoding="utf-8",
        )
        catalog = json.loads(
            (ROOT / "tests/fixtures/ci_model_catalog.json").read_text(encoding="utf-8")
        )
        catalog["services"]["llm"]["profiles"][0]["base_url"] = "http://127.0.0.1:1/v1"
        (settings / "model_catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
        profile = home / "worker-profile"
        profile.mkdir()
        worker_env = env | {
            "HOME": str(profile),
            "USERPROFILE": str(profile),
            "APPDATA": str(profile / "AppData/Roaming"),
            "LOCALAPPDATA": str(profile / "AppData/Local"),
            "XDG_CONFIG_HOME": str(profile / ".config"),
        }

        opener = build_opener(ProxyHandler({}))

        def read(url):
            with opener.open(url, timeout=3) as result:
                return json.load(result)

        workers = {}
        processes_by_name = {}
        for name, port in zip(("a", "b", "c", "d"), worker_ports, strict=True):
            name = "worker-" + name
            url = f"http://127.0.0.1:{port}"
            log = report / f"{name}.log"
            process = launch(
                processes,
                [
                    sys.executable,
                    "-m",
                    "tests.fixtures.multiworker_api",
                    "--port",
                    str(port),
                    "--name",
                    name,
                    "--home",
                    str(home),
                ],
                env=worker_env,
                cwd=ROOT,
                log=log,
            )
            status = ready(process, lambda url=url: read(url + "/api/system/runtime"), log)
            if (status["worker_count"], status["coordination_mode"], status["redis_status"]) != (
                4,
                "redis",
                "ok",
            ):
                raise RuntimeError(f"{name} did not start with four-worker Redis configuration")
            workers[name] = {"url": url, "id": status["worker_id"]}
            processes_by_name[name] = process
        if len({w["id"] for w in workers.values()}) != 4:
            raise RuntimeError("Four distinct native workers are required")
        (build_id,) = args.bundle.glob("*/BUILD_ID")
        (report / "fixture.json").write_text(
            json.dumps(
                {
                    "build_id": build_id.read_text(encoding="utf-8").strip(),
                    "server_sha256": hashlib.sha256(
                        (args.bundle / "server.js").read_bytes()
                    ).hexdigest(),
                    "redis_version": cache.info("server")["redis_version"],
                    "workers": workers,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        origin = f"http://127.0.0.1:{frontend_port}"
        web_process = launch(
            processes,
            [node, "server.js"],
            cwd=args.bundle,
            log=report / "frontend.log",
            env=env
            | {
                "HOSTNAME": "127.0.0.1",
                "PORT": str(frontend_port),
                "DEEPTUTOR_API_BASE_URL": workers["worker-b"]["url"],
            },
        )
        ready(web_process, lambda: read(origin + "/api/auth/status"), report / "frontend.log")
        registration = read(
            Request(
                origin + "/api/settings/workspace/registrations",
                data=json.dumps({"name": "Observer isolation"}).encode(),
                headers={"Content-Type": "application/json"},
            )
        )
        config = home / "browser.json"
        config.write_text(
            json.dumps(
                {
                    "home": str(home),
                    "workers": workers,
                    "otherWorkspace": registration["workspace"]["workspace_id"],
                }
            ),
            encoding="utf-8",
        )
        results = report / "results.json"
        command = [
            node,
            str(WEB / "node_modules/@playwright/test/cli.js"),
            "test",
            "--project=" + project,
            "--workers=1",
            "--retries=0",
            "--reporter=list,json",
            "--trace=retain-on-failure",
            "--output",
            str(report / "traces"),
        ]
        if args.grep:
            command += ["--grep", args.grep]
        browser = launch(
            processes,
            command,
            cwd=WEB,
            log=report / "browser.log",
            env=env
            | {
                "WEB_BASE_URL": origin,
                "DEEPTUTOR_MULTI_WORKER_CONFIG": str(config),
                "PLAYWRIGHT_JSON_OUTPUT_NAME": str(results),
            },
        )
        deadline = time.monotonic() + 900
        while browser.poll() is None and time.monotonic() < deadline:
            if (home / "stop-owner").exists():
                stop(processes_by_name["worker-a"])
                (home / "stop-owner").unlink()
            time.sleep(0.1)
        if browser.poll() != 0:
            print(
                (report / "browser.log").read_text(encoding="utf-8", errors="replace")[-18000:],
                flush=True,
            )
            raise RuntimeError(f"{project} failed or timed out")
        stats = json.loads(results.read_text(encoding="utf-8"))["stats"]
        if (
            stats["expected"] < 1
            or (not args.grep and stats["expected"] != 6)
            or any(stats[k] for k in ("skipped", "unexpected", "flaky"))
        ):
            raise RuntimeError(f"Incomplete {project} results: {stats}")
        print(f"{project}: {stats['expected']} passed, zero skipped/retried", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--redis-server", default="redis-server")
    parser.add_argument("--bundle", type=Path, default=WEB / ".next/standalone")
    parser.add_argument("--evidence", type=Path, default=WEB / "test-results/four-worker")
    parser.add_argument("--project", choices=PROJECTS)
    parser.add_argument("--grep")
    args = parser.parse_args()
    args.bundle = args.bundle.resolve(strict=True)
    args.evidence = args.evidence.resolve()
    if not (args.bundle / "server.js").is_file():
        parser.error("Build the standalone frontend first")
    node = shutil.which("node")
    redis_server = shutil.which(args.redis_server)
    if not node or not redis_server:
        parser.error("Node and a Redis server executable are required")
    # Debian's Redis multicall binary selects server mode from the invoked symlink name.
    args.redis_server = os.path.abspath(redis_server)
    failures = []
    for project in [args.project] if args.project else PROJECTS:
        try:
            run_project(args, project, node)
        except RuntimeError as error:
            failures.append(f"{project}: {error}")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
