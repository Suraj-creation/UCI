"""Run the tracking-only acceptance slice in a fresh, synthetic runtime."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
from http.cookiejar import CookieJar
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener
from uuid import uuid4
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
APP = ROOT / "tests/responsibility/evaluation_app.py"
OS_KEYS = "PATH SystemRoot WINDIR COMSPEC PATHEXT TEMP TMP USERPROFILE APPDATA LOCALAPPDATA LANG LC_ALL".split()
TURN_HASHES = {
    "schema/turn-protocol.json": "ec6e85e64bb1c8d95da033b842c03ef370639433f3fec845d7c589f246b77e02",
    "generated/turn-protocol.ts": "b88e141e6d56681679ec56364e311039f67e8844b907b59280b5d7f285267a45",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def fresh_home():
    home = Path(tempfile.mkdtemp(prefix="aven-evaluation-")).resolve()
    marker = home / ".evaluation-owner"
    marker.write_text(home.name)
    try:
        yield home
    finally:
        if (home.resolve(strict=True) != home or home.parent != Path(tempfile.gettempdir()).resolve()
                or not home.name.startswith("aven-evaluation-") or marker.read_text() != home.name):
            raise RuntimeError("Lost ownership of temporary home")
        shutil.rmtree(home)
        print("Removed owned evaluation home", home, flush=True)


def environment(home):
    env = {k: os.environ[k] for k in OS_KEYS if k in os.environ}
    env.update(DEEPTUTOR_HOME=str(home), PYTHONPATH=str(ROOT), PYTHONUNBUFFERED="1",
               PYTHONDONTWRITEBYTECODE="1", NEXT_TELEMETRY_DISABLED="1")
    return env


def run(argv, env, cwd=ROOT):
    argv = list(map(str, argv))
    print(json.dumps(dict(argv=argv, cwd=str(cwd), home=env["DEEPTUTOR_HOME"])), flush=True)
    subprocess.run(argv, cwd=cwd, env=env, check=True)


def preflight(python, env):
    run([python, "-c", """
import os, platform, sys, tempfile
from pathlib import Path
def closed(event, args):
    if event == "sqlite3.connect":
        raise RuntimeError("Preflight attempted a database connection")
sys.addaudithook(closed)
from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime
r = inspect_sqlite_runtime()
print(platform.platform(), sys.version, r, flush=True)
if not r.version_admissible:
    raise SystemExit("Qualified 64-bit CPython linked to SQLite >= 3.51.3 is required")
from deeptutor.services.responsibility.config import qualify_storage
with tempfile.TemporaryDirectory(dir=os.environ["DEEPTUTOR_HOME"]) as probe:
    root = Path(probe)
    (root / "data/system/aven").mkdir(parents=True)
    qualify_storage(root)
print("Qualified local storage path before database creation", flush=True)
"""], env)


def tests(python, env, *args):
    xml = Path(env["DEEPTUTOR_HOME"]) / ("pytest-" + uuid4().hex + ".xml")
    run([python, "-m", "pytest", *args, "--junitxml", xml, "-q"], env)
    cases = ElementTree.parse(xml).findall(".//testcase")
    if not cases or any(case.find("skipped") is not None for case in cases):
        raise RuntimeError("A required test did not execute")


def node_binary():
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Installed Node.js required")
    return Path(node)


def npm(args, env):
    if os.name == "nt":
        node = node_binary()
        run([node, node.parent / "node_modules/npm/bin/npm-cli.js", "--prefix", WEB, *args], env)
    else:
        run(["npm", "--prefix", WEB, *args], env)


def contracts(python, env, check):
    def verify_hashes():
        for name, expected in TURN_HASHES.items():
            actual = digest(WEB / "contracts" / name)
            if actual != expected:
                raise RuntimeError(f"Turn contract changed: {name} {actual}")
    verify_hashes()
    try:
        run([python, "scripts/export_frontend_contracts.py", *(["--check"] if check else [])], env)
        npm(["run", "contracts:check" if check else "contracts:generate"], env)
    finally:
        verify_hashes()


def reject_dotenv():
    for directory in (ROOT, WEB):
        for suffix in ("", ".local", ".development", ".production", ".test",
                       ".development.local", ".production.local", ".test.local"):
            if os.path.lexists(directory / (".env" + suffix)):
                raise RuntimeError("Actual dotenv candidate present; use a clean evaluation checkout")


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def next_inputs(env):
    tag = uuid4().hex
    dist = WEB / (".next-aven-" + tag)
    config = WEB / ("tsconfig.aven-" + tag + ".json")
    inputs = {WEB / name: (WEB / name).read_bytes() for name in ("next-env.d.ts", "tsconfig.json")}
    if os.path.lexists(config):
        raise RuntimeError("Next configuration path already exists")
    proof = Path(env["DEEPTUTOR_HOME"]) / "next-generated-proof"
    proof.mkdir()
    declaration = proof / "next-env.d.ts"
    declaration.write_bytes(inputs[WEB / "next-env.d.ts"])
    dist.mkdir()
    owns_config = False
    try:
        config.touch(exist_ok=False)
        owns_config = True
        # Use the same include rewriting as the existing build wrapper.
        run([node_binary(), "--input-type=module", "-e", """
import {readFileSync,writeFileSync} from 'node:fs';
import {configureTypeIncludes} from './scripts/next-type-includes.mjs';
import generator from 'next/dist/lib/typescript/writeAppTypeDeclarations.js';
await generator.writeAppTypeDeclarations({baseDir: process.argv[3], distDir: process.argv[2] + '/dev',
  imageImportsEnabled: true, hasPagesDir: false, hasAppDir: true});
writeFileSync(process.argv[1], configureTypeIncludes(readFileSync('tsconfig.json','utf8'), process.argv[2]));
""", config.name, dist.name, proof], env, WEB)
        yield dict(DEEPTUTOR_NEXT_DIST_DIR=dist.name, DEEPTUTOR_NEXT_TSCONFIG=config.name)
    finally:
        for path in (config, dist):
            if path.resolve() != path or path.parent != WEB or tag not in path.name:
                raise RuntimeError("Unexpected Next output destination")
        try:
            for path, original in inputs.items():
                current = path.read_bytes()
                if current != original:
                    # Restore only the exact bytes this installed Next version
                    # generates for our unique dist. Preserve concurrent edits.
                    if path.name != "next-env.d.ts" or current != declaration.read_bytes():
                        raise RuntimeError(f"Unexpected concurrent change to {path}; preserved")
                    path.write_bytes(original)
                print("Verified tracked input", path.name, digest(path), flush=True)
        finally:
            if owns_config:
                config.unlink(missing_ok=True)
            shutil.rmtree(dist)


def spawn(argv, env, log, cwd=ROOT):
    argv = list(map(str, argv))
    print(json.dumps(dict(argv=argv, home=env["DEEPTUTOR_HOME"], log=str(log))), flush=True)
    with log.open("wb") as output:
        return subprocess.Popen(argv, stdout=output, stderr=subprocess.STDOUT, env=env, cwd=cwd,
                                start_new_session=os.name != "nt")


def terminate_tree(proc, env):
    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], env=env, check=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=20)


class WindowsProcessTree:
    """A private kill-on-close Windows job, including Chromium and Next workers."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        class BasicLimits(ctypes.Structure):
            _fields_ = [
                ("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                ("active_limit", wintypes.DWORD), ("affinity", ctypes.c_size_t),
                ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD),
            ]

        class ExtendedLimits(ctypes.Structure):
            _fields_ = [("basic", BasicLimits), ("io", ctypes.c_ulonglong * 6),
                        ("memory", ctypes.c_size_t * 4)]

        class Accounting(ctypes.Structure):
            _fields_ = [("cpu_times", ctypes.c_longlong * 4), ("faults", wintypes.DWORD),
                        ("total", wintypes.DWORD), ("active", wintypes.DWORD),
                        ("terminated", wintypes.DWORD)]

        self.ctypes = ctypes
        self.accounting = Accounting
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = wintypes.HANDLE
        for name, argtypes, result in [
            ("CreateJobObjectW", [ctypes.c_void_p, wintypes.LPCWSTR], handle),
            ("SetInformationJobObject", [handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD], wintypes.BOOL),
            ("QueryInformationJobObject", [handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p], wintypes.BOOL),
            ("AssignProcessToJobObject", [handle, handle], wintypes.BOOL),
            ("TerminateJobObject", [handle, wintypes.UINT], wintypes.BOOL),
            ("CloseHandle", [handle], wintypes.BOOL),
        ]:
            function = getattr(self.kernel, name)
            function.argtypes = argtypes
            function.restype = result
        self.handle = self.checked(self.kernel.CreateJobObjectW(None, None))
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        try:
            self.checked(self.kernel.SetInformationJobObject(
                self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        except BaseException:
            self.kernel.CloseHandle(self.handle)
            raise

    def checked(self, result):
        if not result:
            raise self.ctypes.WinError(self.ctypes.get_last_error())
        return result

    def counts(self):
        info = self.accounting()
        self.checked(self.kernel.QueryInformationJobObject(
            self.handle, 1, self.ctypes.byref(info), self.ctypes.sizeof(info), None))
        return info.total, info.active

    def close(self, label):
        try:
            total, active = self.counts()
            if active:
                self.checked(self.kernel.TerminateJobObject(self.handle, 1))
            deadline = time.monotonic() + 20
            while self.counts()[1] and time.monotonic() < deadline:
                time.sleep(.05)
            remaining = self.counts()[1]
            print(f"Owned {label} job: {total} processes, {active} live at teardown, {remaining} remaining", flush=True)
            if remaining:
                raise RuntimeError("Owned descendants did not exit")
        finally:
            self.checked(self.kernel.CloseHandle(self.handle))


@contextmanager
def node_tree(argv, env, log, label):
    if os.name != "nt":
        process = spawn(argv, env, log, WEB)
        try:
            yield process
        finally:
            terminate_tree(process, env)
        return

    # No CLI/user JS can spawn children before the kernel job is assigned.
    # The initial node.exe blocks here. Forks inheriting execArgv find the open gate.
    gate = Path(env["DEEPTUTOR_HOME"]) / (label + "-gate.cjs")
    gate.write_text("""
const {existsSync} = require('node:fs');
const stop = Date.now() + 30000;
const wait = new Int32Array(new SharedArrayBuffer(4));
while (!existsSync(__filename + '.ready')) {
  if (Date.now() > stop) throw Error('Missing owned process job');
  Atomics.wait(wait, 0, 0, 25);
}
""", encoding="utf-8")
    job = WindowsProcessTree()
    process = None
    try:
        process = spawn([argv[0], "--require", gate, *argv[1:]], env, log, WEB)
        job.checked(job.kernel.AssignProcessToJobObject(job.handle, int(process._handle)))
        gate.with_suffix(".cjs.ready").touch(exist_ok=False)
        yield process
    finally:
        try:
            job.close(label)
        finally:
            if process is not None:
                if process.poll() is None:
                    process.kill()  # Also covers failure to assign the waiting root.
                process.wait(timeout=20)


def wait_instance(base, instance, backend, home, frontend=None):
    deadline = time.monotonic() + 150
    http = build_opener(ProxyHandler({}))
    last = ""
    while time.monotonic() < deadline:
        for process in (backend, frontend):
            if process is not None and process.poll() is not None:
                raise RuntimeError(f"Owned process exited during instance probe ({process.returncode})")
        try:
            with http.open(base + "/api/evaluation-instance", timeout=4) as response:
                actual = json.load(response)
        except (OSError, ValueError) as exc:
            last = str(exc)
            time.sleep(.25)
            continue
        if actual != {"instance": instance, "pid": int((home / "server.pid").read_text())}:
            raise RuntimeError("Loopback instance mismatch")
        print("Verified instance", base, actual, flush=True)
        return
    raise RuntimeError("Timed out probing owned instance: " + last)


def warm_pages(base, fixture):
    # Compile both cold dev routes before measuring interactive hydration. Use
    # a disposable native cookie jar; Playwright still signs in from scratch.
    web = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
    def get(route):
        with web.open(base + route, timeout=180) as response:
            if response.geturl() != base + route or response.status != 200:
                raise RuntimeError("Unexpected response while warming owned page")
            response.read()

    get("/login")
    user = fixture["alice"]
    credentials = json.dumps({k: user[k] for k in ("username", "password")}).encode()
    request = Request(base + "/api/auth/login", data=credentials, headers={"Content-Type": "application/json"})
    with web.open(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError("Native login for dev route compilation failed")
    get("/responsibilities?dt_workspace=" + fixture["workspaces"][0])
    print("Compiled owned login and responsibilities routes", flush=True)


def browser(python, env, home):
    reject_dotenv()
    evidence = Path(tempfile.mkdtemp(prefix="aven-browser-evidence-")).resolve()
    print("Retained browser evidence", evidence, flush=True)
    backend_port, frontend_port = port(), port()
    while frontend_port == backend_port:
        frontend_port = port()
    backend_base = f"http://127.0.0.1:{backend_port}"
    frontend_base = f"http://127.0.0.1:{frontend_port}"
    settings = home / "data/user/settings"
    settings.mkdir(parents=True)
    (settings / "system.json").write_text(json.dumps(dict(
        responsibility_lifecycle=dict(mode="evaluation", profile="evaluation-v1"),
        version_check_enabled=False, backend_port=backend_port, backend_workers=1,
        frontend_port=frontend_port, next_public_api_base=backend_base,
    )))
    (settings / "auth.json").write_text(json.dumps({"enabled": True, "cookie_secure": False}))
    run([python, APP, "bootstrap"], env)
    fixture = json.loads((home / "browser-fixture.json").read_text())
    marker = home / "data/system/aven/evaluation.json"
    original = json.loads(marker.read_text())
    if original["initialization"] != "fresh":
        raise RuntimeError("Bootstrap did not produce a fresh profile")
    (evidence / "profile-fresh.json").write_bytes(marker.read_bytes())
    stop = home / "stop-server"
    restart = home / "restart-server"
    generation = 0
    backend = None

    def start():
        nonlocal backend, generation
        generation += 1
        backend = spawn([python, APP, "serve", "--port", backend_port], env,
                        evidence / f"backend-{generation}.log")
        wait_instance(backend_base, fixture["instance"], backend, home)

    def close():
        if backend is None:
            return
        # On Windows a venv launcher waits for a separate CPython process.
        # Wait on the real ASGI process handle as well as the launch handle.
        server_handle = None
        pid_file = home / "server.pid"
        if os.name == "nt" and pid_file.exists() and backend.poll() is None:
            import _winapi
            server_handle = _winapi.OpenProcess(0x00100000, False, int(pid_file.read_text()))
        stop.touch()
        try:
            if backend.wait(timeout=30) != 0:
                raise RuntimeError("Evaluation backend exited abnormally")
            if server_handle is not None and _winapi.WaitForSingleObject(server_handle, 10000) != 0:
                raise RuntimeError("ASGI process did not exit")
            print("Confirmed backend exit", pid_file.read_text(), "launcher", backend.pid, flush=True)
        finally:
            if server_handle is not None:
                _winapi.CloseHandle(server_handle)
            terminate_tree(backend, env)
            pid_file.unlink(missing_ok=True)
            stop.unlink(missing_ok=True)

    with ExitStack() as stack:
        overrides = stack.enter_context(next_inputs(env))
        stack.callback(close)
        start()
        if json.loads(marker.read_text()) != {**original, "initialization": "ready"}:
            raise RuntimeError("Owner changed the declared profile or failed to initialize")
        (evidence / "profile-ready.json").write_bytes(marker.read_bytes())
        ready = digest(marker)
        # The cold webpack worker competes with Chromium on an 8 GiB test
        # host. Limit only its V8 heap; never inherit caller Node flags.
        print("Next dev worker heap cap: 1536 MiB", flush=True)
        next_env = dict(env, **overrides, NODE_OPTIONS="--max-old-space-size=1536",
                        DEEPTUTOR_API_BASE_URL=backend_base,
                        NEXT_PUBLIC_API_BASE=backend_base, BACKEND_PORT=str(backend_port))
        frontend = stack.enter_context(node_tree([node_binary(), "scripts/dev.mjs", "--webpack", "--hostname", "127.0.0.1",
                          "--port", frontend_port], next_env, evidence / "next.log", "next"))

        wait_instance(frontend_base, fixture["instance"], backend, home, frontend)
        warm_pages(frontend_base, fixture)
        result = evidence / "playwright.json"
        # Invoke the installed Playwright CLI directly: npx must never fetch a package.
        playwright = stack.enter_context(node_tree([node_binary(), "node_modules/@playwright/test/cli.js", "test",
                            "--project=responsibilities-desktop", "--project=responsibilities-mobile",
                            "--workers=1", "--retries=0", "--reporter=json", "--output", evidence / "results"],
                           dict(env, WEB_BASE_URL=frontend_base), result, "playwright"))

        while playwright.poll() is None:
            if restart.exists():
                close()
                if digest(marker) != ready:
                    raise RuntimeError("Ready marker changed before retained-store restart")
                start()
                wait_instance(frontend_base, fixture["instance"], backend, home, frontend)
                if digest(marker) != ready:
                    raise RuntimeError("Restart altered evaluation epoch/expiry/limits")
                restart.unlink()
            if backend.poll() is not None or frontend.poll() is not None:
                raise RuntimeError("Owned browser service exited unexpectedly")
            time.sleep(.15)
        report = json.loads(result.read_text(encoding="utf-8"))
        stats = report["stats"]
        print("Playwright", stats, "ready marker SHA256", ready, flush=True)
        if playwright.returncode or stats["expected"] != 2 or any(stats[k] for k in ("flaky", "skipped", "unexpected")):
            raise RuntimeError(f"Browser acceptance failed. Inspect {result}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--phase", choices=["model", "storage", "http", "contracts", "browser"], required=True)
    p.add_argument("--qualified-python", type=Path, default=Path(sys.executable))
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.check and a.phase != "contracts":
        p.error("--check applies to the contracts phase")
    python = a.qualified_python.resolve(strict=True)
    with fresh_home() as home:
        env = environment(home)
        if a.phase in ("storage", "http", "browser"):
            preflight(python, env)
        base = "tests/responsibility/"
        if a.phase == "model":
            tests(python, env, base + "test_lifecycle.py", base + "test_runtime_profile.py",
                  "--confcutdir=" + base, "-k", "not fresh_marker_cannot_reuse_consumed_authority and not real_profile_after_write_expiry")
            tests(python, env, "tests/architecture/test_import_boundaries.py", "--confcutdir=tests/architecture")
        elif a.phase in ("storage", "http"):
            names = (["ledger", "owner", "access", "runtime_profile"] if a.phase == "storage"
                     else ["http", "stream", "integration"])
            tests(python, env, *(base + "test_" + n + ".py" for n in names),
                  "--confcutdir=" + base, "--require-qualified-storage")
        elif a.phase == "contracts":
            contracts(python, env, a.check)
        else:
            browser(python, env, home)


if __name__ == "__main__":
    main()

