"""Run the tracking-only acceptance slice in a fresh, synthetic runtime."""

from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager
import hashlib
from http.cookiejar import CookieJar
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
from urllib.request import (
    HTTPCookieProcessor,
    HTTPRedirectHandler,
    ProxyHandler,
    Request,
    build_opener,
)
from uuid import uuid4
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
APP = ROOT / "tests/responsibility/evaluation_app.py"
INVENTORY = (
    ROOT
    / "spec/egm/persistent-personal-agent/implementation/companion_interaction_file_inventory_2026-11-12.json"
)
# Slice 2 (planner handoff) inventory: its approved web creates also reach the private Next project.
HANDOFF_INVENTORY = (
    ROOT / "spec/egm/persistent-personal-agent/implementation/slice_02_file_inventory.json"
)
# Slice 3 (whole-parent accounting) inventory: likewise for its approved web creates.
ACCOUNTING_INVENTORY = (
    ROOT / "spec/egm/persistent-personal-agent/implementation/slice_03_file_inventory.json"
)
EFFECTS_INVENTORY = (
    ROOT / "spec/egm/persistent-personal-agent/implementation/slice_04_file_inventory.json"
)
U2_WEB_CREATES = (
    "web/features/responsibilities/U2Section.tsx",
    "web/features/responsibilities/U2SourceEvidence.tsx",
    "web/features/responsibilities/u2Api.ts",
    "web/features/responsibilities/u2Evidence.ts",
)
N6_WEB_CREATES = (
    "web/features/responsibilities/OccurrencesSection.tsx",
    "web/features/responsibilities/occurrenceApi.ts",
)
N7_WEB_CREATES = (
    "web/features/responsibilities/MemorySection.tsx",
    "web/features/responsibilities/memoryApi.ts",
)
N8_WEB_CREATES = (
    "web/features/responsibilities/ComputerSection.tsx",
    "web/features/responsibilities/computerApi.ts",
)
COWORKER_WEB_CREATES = (
    "web/components/workspaces/WorkspaceScopeLabel.tsx",
    "web/features/responsibilities/EffectRevisionDiff.tsx",
    "web/features/responsibilities/Inbox.tsx",
    "web/lib/responsibility-draft.ts",
    "web/tests/responsibility-draft.spec.ts",
    "web/tests/responsibility-effect-diff.spec.tsx",
    "web/tests/responsibility-inbox.spec.tsx",
)
STUDY_REVIEW_WEB_CREATES = (
    "web/features/study-review/ChatStudyReview.tsx",
    "web/features/study-review/ReviewCards.tsx",
    "web/features/study-review/ReviewDialog.tsx",
    "web/features/study-review/StudyReviewInbox.tsx",
    "web/features/study-review/StudyReviewResultPage.tsx",
    "web/features/study-review/api.ts",
    "web/features/study-review/model.ts",
    "web/features/study-review/pending.ts",
    "web/features/study-review/useStudyReview.ts",
    "web/tests/e2e/study-review.audit.ts",
    "web/tests/study-review.spec.tsx",
)
OS_KEYS = "PATH SystemRoot WINDIR COMSPEC PATHEXT TEMP TMP TMPDIR USERPROFILE APPDATA LOCALAPPDATA LANG LC_ALL".split()
PACKAGED_BUILD_TIMEOUT_KEY = "DEEPTUTOR_EVAL_PACKAGED_BUILD_TIMEOUT_SECONDS"
BROWSER_KEYS = [
    "PW_CHROMIUM_PATH",
    PACKAGED_BUILD_TIMEOUT_KEY,
    "DEEPTUTOR_EVAL_STUDY_REVIEW_BROWSER_TIMEOUT_SECONDS",
    "DEEPTUTOR_EVAL_LEARNING_OFFERS_BROWSER_TIMEOUT_SECONDS",
    "DEEPTUTOR_EVAL_OFFER_REVIEW_BROWSER_TIMEOUT_SECONDS",
    "DEEPTUTOR_EVAL_NATIVE_CHECK_BROWSER_TIMEOUT_SECONDS",
    "DEEPTUTOR_EVAL_HISTORY_SEARCH_BROWSER_TIMEOUT_SECONDS",
    "DEEPTUTOR_EVAL_RESEARCH_CONNECTION_BROWSER_TIMEOUT_SECONDS",
]
# Turn protocol from origin/work f23fa3e7e before this AVEN integration.
TURN_HASHES = {
    "schema/turn-protocol.json": "ffc24a014c238121b421e5023f57a22cdaaecf232cc113623908b05b7cfe26b3",
    "generated/turn-protocol.ts": "1f1c774635c27f6f5bd6c5c033a44b604ee8d3e444eddc1f2f8a9fe9969ee646",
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
        if (
            home.resolve(strict=True) != home
            or home.parent != Path(tempfile.gettempdir()).resolve()
            or not home.name.startswith("aven-evaluation-")
            or marker.read_text() != home.name
        ):
            raise RuntimeError("Lost ownership of temporary home")
        if any(home.glob(".active-tree-*")) or os.path.lexists(home / "source/web/node_modules"):
            raise RuntimeError(f"Cleanup unconfirmed; retained owned evaluation home {home}")
        shutil.rmtree(home)
        print("Removed owned evaluation home", home, flush=True)


def environment(home):
    env = {k: os.environ[k] for k in OS_KEYS + BROWSER_KEYS if k in os.environ}
    env.update(
        DEEPTUTOR_HOME=str(home),
        PYTHONPATH=str(ROOT),
        PYTHONUNBUFFERED="1",
        PYTHONDONTWRITEBYTECODE="1",
        NEXT_TELEMETRY_DISABLED="1",
    )
    return env


def packaged_build_timeout(env):
    try:
        seconds = int(env.get(PACKAGED_BUILD_TIMEOUT_KEY, "900"))
    except ValueError:
        seconds = 0
    if seconds <= 0:
        raise ValueError(f"{PACKAGED_BUILD_TIMEOUT_KEY} must be a positive integer")
    return seconds


def run(argv, env, cwd=ROOT):
    argv = list(map(str, argv))
    print(json.dumps(dict(argv=argv, cwd=str(cwd), home=env["DEEPTUTOR_HOME"])), flush=True)
    subprocess.run(argv, cwd=cwd, env=env, check=True)


def preflight(python, env):
    run(
        [
            python,
            "-c",
            """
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
""",
        ],
        env,
    )


def tests(python, env, *args):
    xml = Path(env["DEEPTUTOR_HOME"]) / ("pytest-" + uuid4().hex + ".xml")
    run([python, "-m", "pytest", *args, "--junitxml", xml, "-q"], env)
    cases = ElementTree.parse(xml).findall(".//testcase")
    if not cases or any(case.find("skipped") is not None for case in cases):
        raise RuntimeError("A required test did not execute")
    return xml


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
        ordinary_directory(directory)
        for suffix in (
            "",
            ".local",
            ".development",
            ".production",
            ".test",
            ".development.local",
            ".production.local",
            ".test.local",
        ):
            if os.path.lexists(directory / (".env" + suffix)):
                raise RuntimeError(
                    "Actual dotenv candidate present; use a clean evaluation checkout"
                )


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def ordinary_directory(path):
    import stat

    path = Path(path).absolute()
    for directory in (*reversed(path.parents), path):
        attributes = directory.lstat()
        if (
            not stat.S_ISDIR(attributes.st_mode)
            or directory.is_symlink()
            or getattr(attributes, "st_file_attributes", 0) & 0x400
        ):
            raise RuntimeError(f"Expected ordinary directory: {directory}")
    if path.resolve(strict=True) != path:
        raise RuntimeError(f"Redirected directory: {path}")
    return path


def project_bytes(root, relative):
    import stat

    if relative.is_absolute() or ".." in relative.parts:
        raise RuntimeError("Unexpected source location")
    path = root / relative
    ordinary_directory(path.parent)
    original = path.lstat()
    if (
        not stat.S_ISREG(original.st_mode)
        or original.st_nlink != 1
        or getattr(original, "st_file_attributes", 0) & 0x400
    ):
        raise RuntimeError(f"Expected ordinary source file: {path}")
    with path.open("rb") as source:
        opened = os.fstat(source.fileno())
        if not os.path.samestat(opened, original) or path.resolve(strict=True) != path:
            raise RuntimeError(f"Source replaced before opening: {path}")
        data = source.read()
        after = os.fstat(source.fileno())
        if (
            opened.st_size != after.st_size
            or opened.st_mtime_ns != after.st_mtime_ns
            or not os.path.samestat(after, path.lstat())
        ):
            raise RuntimeError(f"Source changed while reading: {path}")
    return data


def approved_creates():
    # The approved inventory names every new frontend file explicitly. Those that
    # exist reach the projection even while untracked. No untracked-tree scan.
    rows = [
        row
        for inventory in (INVENTORY, HANDOFF_INVENTORY, ACCOUNTING_INVENTORY, EFFECTS_INVENTORY)
        for row in json.loads(inventory.read_text(encoding="utf-8"))["files"]
    ]
    found = [
        Path(path)
        for path in (
            *U2_WEB_CREATES,
            *N6_WEB_CREATES,
            *N7_WEB_CREATES,
            *N8_WEB_CREATES,
            *COWORKER_WEB_CREATES,
            *STUDY_REVIEW_WEB_CREATES,
        )
        if os.path.lexists(ROOT / path)
    ]
    for row in rows:
        path = Path(row["path"])
        if (
            row["action"] == "create"
            and row["path"].startswith("web/")
            and os.path.lexists(ROOT / row["path"])
            and path not in found
        ):
            found.append(path)
    return found


def project_files(env, full=False):
    # Only the actual tracked frontend sources used by Next. No Git content
    # export: read working-tree bytes, including current edits, without EOL conversion.
    # full=True selects the whole tracked tree, for the exact `npm run check`
    # whose tests also read repository files outside web/.
    directories = {
        "app",
        "components",
        "context",
        "contracts",
        "features",
        "hooks",
        "i18n",
        "lib",
        "locales",
        "public",
        "shared",
        "types",
        "vendor",
    }
    files = {
        "next-env.d.ts",
        "next.config.js",
        "package.json",
        "package-lock.json",
        "postcss.config.js",
        "proxy.ts",
        "tailwind.config.js",
        "tsconfig.json",
        "scripts/dev.mjs",
        "scripts/build.mjs",
        "scripts/copy-pdfjs-assets.mjs",
        "scripts/compact-locale-loader.cjs",
        "scripts/next-type-includes.mjs",
    }
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", *(() if full else ("--", "web"))], cwd=ROOT, env=env
    )
    candidates = [Path(os.fsdecode(entry)) for entry in tracked.split(b"\0") if entry]
    candidates += [path for path in approved_creates() if path not in candidates]
    selected = []
    for repository_path in candidates:
        if full:
            relative = repository_path
            if relative.parts[0] in ("data", "multi-user", ".git"):
                raise RuntimeError(f"Unexpected runtime state in tracked source: {relative}")
            dotenv = [part for part in relative.parts if part.startswith(".env")]
            if dotenv and dotenv != [".env.example"]:
                raise RuntimeError("Unexpected dotenv candidate in source")
        else:
            if repository_path.parts[0] != "web":
                continue
            relative = repository_path.relative_to("web")
            if not (relative.parts[0] in directories or relative.as_posix() in files):
                continue
            if any(part.startswith(".env") for part in relative.parts):
                raise RuntimeError("Unexpected dotenv candidate in frontend source")
        selected.append(relative)
    return selected


@contextmanager
def next_inputs(env, evidence=None, full=False):
    # Next mutates declarations. Give each instance its own project, so it
    # never writes a shared declaration and never needs to restore user bytes.
    # full=True projects the whole tracked tree (plus approved creates) with its
    # own private Git index, for the exact `npm run check` in the private copy.
    ordinary_directory(WEB)
    dependencies = ordinary_directory(WEB / "node_modules")
    home = Path(env["DEEPTUTOR_HOME"])
    project = home / "source" / "web"
    project.mkdir(parents=True)
    if full:
        selected = [(ROOT, rel, project.parent / rel) for rel in project_files(env, True)]
    else:
        selected = [(WEB, rel, project / rel) for rel in project_files(env)]
        version = Path("deeptutor/__version__.py")
        selected.append((ROOT, version, project.parent / version))
    manifest = {}
    for root, rel, output in selected:
        data = project_bytes(root, rel)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as copied:
            copied.write(data)
        key = (root / rel).relative_to(ROOT).as_posix()
        manifest[key] = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if digest(output) != manifest[key]["sha256"]:
            raise RuntimeError(f"Private frontend copy mismatch: {key}")
    if evidence:
        (evidence / "frontend-source.json").write_text(json.dumps(manifest, indent=2))
    if full:
        # Tests that list tracked files need a repository: a private one, never the working tree's.
        for git in (["init", "-q"], ["add", "-f", "-A", "--", "."]):
            run(["git", "-c", "core.autocrlf=false", *git], env, project.parent)
    tag = uuid4().hex
    overrides = (
        {}
        if full
        else dict(
            DEEPTUTOR_NEXT_DIST_DIR=".next-aven-" + tag,
            DEEPTUTOR_NEXT_TSCONFIG="tsconfig.aven-" + tag + ".json",
        )
    )
    link = project / "node_modules"
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(dependencies), str(link))
    else:
        link.symlink_to(dependencies, target_is_directory=True)
    try:
        if link.resolve(strict=True) != dependencies:
            raise RuntimeError("Unexpected installed dependency location")
        if not full:
            run(
                [
                    node_binary(),
                    "--input-type=module",
                    "-e",
                    """
import {readFileSync,writeFileSync} from 'node:fs';
import {configureTypeIncludes} from './scripts/next-type-includes.mjs';
writeFileSync(process.argv[1], configureTypeIncludes(readFileSync('tsconfig.json','utf8'), process.argv[2]), {flag:'wx'});
""",
                    overrides["DEEPTUTOR_NEXT_TSCONFIG"],
                    overrides["DEEPTUTOR_NEXT_DIST_DIR"],
                ],
                env,
                project,
            )
        yield project, overrides
    finally:
        if any(home.glob(".active-tree-*")):
            raise RuntimeError("Process teardown unconfirmed; retained private frontend")
        if link.resolve(strict=True) != dependencies:
            raise RuntimeError("Private dependency link changed")
        if os.name == "nt":
            link.rmdir()
        else:
            link.unlink()
        for root, rel, _ in selected:
            key = (root / rel).relative_to(ROOT).as_posix()
            if hashlib.sha256(project_bytes(root, rel)).hexdigest() != manifest[key]["sha256"]:
                raise RuntimeError(f"Concurrent frontend source changed and was preserved: {key}")
        print(
            "Verified private frontend and unchanged working-tree inputs",
            len(manifest),
            manifest["web/next-env.d.ts"],
            manifest["web/tsconfig.json"],
            flush=True,
        )


class WindowsProcess:
    def __init__(self, handle, pid):
        self.handle = handle
        self.pid = pid
        self.returncode = None

    def wait(self, timeout):
        import _winapi

        if _winapi.WaitForSingleObject(self.handle, int(1000 * timeout)) != _winapi.WAIT_OBJECT_0:
            raise TimeoutError(f"Process {self.pid} did not exit")
        self.returncode = _winapi.GetExitCodeProcess(self.handle)
        return self.returncode

    def poll(self):
        import _winapi

        if _winapi.WaitForSingleObject(self.handle, 0) == _winapi.WAIT_OBJECT_0:
            return self.wait(0)
        return None

    def close(self):
        import _winapi

        _winapi.CloseHandle(self.handle)


class PosixGroup:
    """Hold the un-reaped session leader's PID until its process group is stopped."""

    def __init__(self, argv, env, log, cwd):
        with log.open("wb") as out:
            self.process = subprocess.Popen(
                argv, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True
            )
        self.pid = self.process.pid
        self.returncode = None

    def poll(self):
        info = os.waitid(os.P_PID, self.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        if info:
            self.returncode = info.si_status if info.si_code == os.CLD_EXITED else -info.si_status
        return self.returncode

    def wait(self, timeout):
        deadline = time.monotonic() + timeout
        while self.poll() is None:
            if time.monotonic() >= deadline:
                raise TimeoutError("Session leader did not exit")
            time.sleep(0.05)
        return self.returncode

    def live_members(self):
        members = []
        for proc in Path("/proc").glob("[0-9]*"):
            try:
                fields = (proc / "stat").read_bytes().rsplit(b")", 1)[1].split()
            except (FileNotFoundError, ProcessLookupError):
                continue
            if int(fields[2]) == self.pid and fields[0] not in (b"Z", b"X"):
                members.append(proc.name)
        return members

    def close(self, label):
        # Keeping the session leader un-reaped prevents group-ID reuse even
        # when the CLI exits before its workers. Linux is the POSIX evaluation host.
        if label == "backend":
            deadline = time.monotonic() + 3
            while self.live_members() and time.monotonic() < deadline:
                time.sleep(0.05)
        forced = bool(self.live_members())
        try:
            if forced:
                os.killpg(self.pid, signal.SIGKILL)
            deadline = time.monotonic() + 20
            while self.live_members():
                if time.monotonic() >= deadline:
                    raise RuntimeError("Owned POSIX process group did not stop")
                time.sleep(0.05)
            return forced
        finally:
            self.process.wait(timeout=20)


class WindowsProcessTree:
    """A private kill-on-close Windows job, including Chromium and Next workers."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        class BasicLimits(ctypes.Structure):
            _fields_ = [
                ("process_time", ctypes.c_longlong),
                ("job_time", ctypes.c_longlong),
                ("flags", wintypes.DWORD),
                ("min_ws", ctypes.c_size_t),
                ("max_ws", ctypes.c_size_t),
                ("active_limit", wintypes.DWORD),
                ("affinity", ctypes.c_size_t),
                ("priority", wintypes.DWORD),
                ("scheduling", wintypes.DWORD),
            ]

        class ExtendedLimits(ctypes.Structure):
            _fields_ = [
                ("basic", BasicLimits),
                ("io", ctypes.c_ulonglong * 6),
                ("memory", ctypes.c_size_t * 4),
            ]

        class Accounting(ctypes.Structure):
            _fields_ = [
                ("cpu_times", ctypes.c_longlong * 4),
                ("faults", wintypes.DWORD),
                ("total", wintypes.DWORD),
                ("active", wintypes.DWORD),
                ("terminated", wintypes.DWORD),
            ]

        self.ctypes = ctypes
        self.accounting = Accounting
        self.identified = []
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = wintypes.HANDLE
        for name, argtypes, result in [
            ("CreateJobObjectW", [ctypes.c_void_p, wintypes.LPCWSTR], handle),
            (
                "SetInformationJobObject",
                [handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD],
                wintypes.BOOL,
            ),
            (
                "QueryInformationJobObject",
                [handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p],
                wintypes.BOOL,
            ),
            ("AssignProcessToJobObject", [handle, handle], wintypes.BOOL),
            ("IsProcessInJob", [handle, handle, ctypes.POINTER(wintypes.BOOL)], wintypes.BOOL),
            ("ResumeThread", [handle], wintypes.DWORD),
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
            self.checked(
                self.kernel.SetInformationJobObject(
                    self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)
                )
            )
        except BaseException:
            self.kernel.CloseHandle(self.handle)
            raise

    def checked(self, result):
        if not result:
            raise self.ctypes.WinError(self.ctypes.get_last_error())
        return result

    def counts(self):
        info = self.accounting()
        self.checked(
            self.kernel.QueryInformationJobObject(
                self.handle, 1, self.ctypes.byref(info), self.ctypes.sizeof(info), None
            )
        )
        return info.total, info.active

    def identify(self, pid):
        import _winapi
        from ctypes import byref, wintypes

        # SYNCHRONIZE and QUERY_LIMITED_INFORMATION, for both identity and exit status.
        process = WindowsProcess(_winapi.OpenProcess(0x101000, False, pid), pid)
        try:
            member = wintypes.BOOL()
            self.checked(self.kernel.IsProcessInJob(process.handle, self.handle, byref(member)))
            if not member.value:
                raise RuntimeError("Probed ASGI process is outside the evaluation job")
            self.identified.append(process)
            return process
        except BaseException:
            process.close()
            raise

    def launch(self, argv, env, log, cwd):
        import _winapi
        import msvcrt

        with log.open("wb") as out, open(os.devnull, "rb") as inp:
            handles = [msvcrt.get_osfhandle(f.fileno()) for f in (inp, out)]
            for handle in handles:
                os.set_handle_inheritable(handle, True)
            startup = subprocess.STARTUPINFO(
                dwFlags=subprocess.STARTF_USESTDHANDLES,
                hStdInput=handles[0],
                hStdOutput=handles[1],
                hStdError=handles[1],
                lpAttributeList={"handle_list": handles},
            )
            # CREATE_SUSPENDED prevents even a venv launcher from spawning before assignment.
            handle, thread, pid, _ = _winapi.CreateProcess(
                argv[0],
                subprocess.list2cmdline(argv),
                None,
                None,
                True,
                0x4 | _winapi.CREATE_NO_WINDOW,
                env,
                str(cwd),
                startup,
            )
        process = WindowsProcess(handle, pid)
        try:
            self.checked(self.kernel.AssignProcessToJobObject(self.handle, handle))
            if self.kernel.ResumeThread(thread) == 0xFFFFFFFF:
                raise self.ctypes.WinError(self.ctypes.get_last_error())
            return process
        except BaseException:
            _winapi.TerminateProcess(handle, 1)
            try:
                process.wait(20)
            finally:
                process.close()
            raise
        finally:
            _winapi.CloseHandle(thread)

    def close(self, label):
        try:
            # After successful lifespan/handle waits, allow Windows to finish
            # job accounting. A backend descendant requiring force fails the run.
            if label == "backend":
                deadline = time.monotonic() + 3
                while self.counts()[1] and time.monotonic() < deadline:
                    time.sleep(0.05)
            total, active = self.counts()
            if active:
                self.checked(self.kernel.TerminateJobObject(self.handle, 1))
            deadline = time.monotonic() + 20
            while self.counts()[1] and time.monotonic() < deadline:
                time.sleep(0.05)
            remaining = self.counts()[1]
            print(
                f"Owned {label} job: {total} processes, {active} live at teardown, {remaining} remaining",
                flush=True,
            )
            if remaining:
                raise RuntimeError("Owned descendants did not exit")
            for process in self.identified:
                process.wait(timeout=20)
            return bool(active)
        finally:
            self.checked(self.kernel.CloseHandle(self.handle))


@contextmanager
def process_tree(argv, env, log, label, cwd, *, ownership_home=None):
    argv = list(map(str, argv))
    home = Path(env["DEEPTUTOR_HOME"]) if ownership_home is None else ownership_home
    print(json.dumps(dict(argv=argv, home=str(home), log=str(log), cwd=str(cwd))), flush=True)
    ownership = home / (".active-tree-" + label)
    ownership.touch(exist_ok=False)
    if os.name != "nt":
        process = PosixGroup(argv, env, log, cwd)
        try:
            yield process, None
        finally:
            forced = process.close(label)
            ownership.unlink()
            if label == "backend" and forced:
                raise RuntimeError("Backend required forced process cleanup")
        return

    job = WindowsProcessTree()
    process = None
    try:
        process = job.launch(argv, env, log, cwd)
        yield process, job
    finally:
        try:
            forced = job.close(label)
        finally:
            if process is not None:
                try:
                    process.wait(timeout=20)
                finally:
                    process.close()
        ownership.unlink()
        if label == "backend" and forced:
            raise RuntimeError("Backend required forced process cleanup")


def wait_backend_exit(launcher, asgi):
    failures = []
    for name, process in (("ASGI", asgi), ("launcher", launcher)):
        try:
            code = process.wait(timeout=30)
            if code:
                failures.append(f"{name} exited {code}")
        except (TimeoutError, OSError) as exc:
            failures.append(f"{name}: {exc}")
    if failures:
        raise RuntimeError("Backend shutdown failed: " + ", ".join(failures))


@contextmanager
def backend_generation(python, env, home, port_number, base, instance, log, fixture_args=()):
    pid_file = home / "server.pid"
    complete = home / "shutdown-complete"
    stop = home / "stop-server"
    if any(os.path.lexists(p) for p in (pid_file, complete, stop)):
        raise RuntimeError("Unexpected generation control files")
    with ExitStack() as handles:
        with process_tree(
            [python, APP, "serve", "--port", port_number, *fixture_args], env, log, "backend", ROOT
        ) as (root, job):
            # Even failed startup/probe/OpenProcess is inside the owned job/group.
            pid = wait_instance(base, instance, root, home)
            if job is not None:
                asgi = job.identify(pid)
                handles.callback(asgi.close)
            elif pid == root.pid:
                asgi = root
            else:
                raise RuntimeError("Unexpected POSIX backend PID")
            try:
                yield root
            finally:
                stop.touch(exist_ok=False)
                wait_backend_exit(root, asgi)
                if complete.read_text() != str(pid):
                    raise RuntimeError("Missing ASGI generation shutdown confirmation")
                if "--effects" in fixture_args:
                    summary_file = home / "handoff-fixture-summary.json"
                    summary = json.loads(summary_file.read_text())
                    shutil.copyfile(summary_file, log.with_suffix(".summary.json"))
                    if (
                        summary["outbound_attempts"]
                        or summary["process_actions"]
                        or summary["lifecycle"]
                        != ["listener_started", "listener_closed", "owner_closed"]
                    ):
                        raise RuntimeError(
                            "Effects generation attempted outbound/process work or failed lifecycle ordering"
                        )
                print(
                    "Confirmed backend exit and lifespan shutdown",
                    pid,
                    "launcher",
                    root.pid,
                    flush=True,
                )

    # Never consume generation signals until independent waits and full job teardown succeeded.
    for path in (pid_file, complete, stop):
        path.unlink()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def wait_instance(base, instance, backend, home, frontend=None):
    deadline = time.monotonic() + 150
    http = build_opener(ProxyHandler({}), NoRedirect())
    last = ""
    while time.monotonic() < deadline:
        for process in (backend, frontend):
            if process is not None and process.poll() is not None:
                raise RuntimeError(
                    f"Owned process exited during instance probe ({process.returncode})"
                )
        try:
            with http.open(base + "/api/evaluation-instance", timeout=4) as response:
                actual = json.load(response)
        except (OSError, ValueError) as exc:
            last = str(exc)
            time.sleep(0.25)
            continue
        if actual != {"instance": instance, "pid": int((home / "server.pid").read_text())}:
            raise RuntimeError("Loopback instance mismatch")
        print("Verified instance", base, actual, flush=True)
        return actual["pid"]
    raise RuntimeError("Timed out probing owned instance: " + last)


def warm_pages(base, fixture, routes=None, *, login_timeout=15):
    # Compile the cold dev routes before measuring interactive hydration. Use
    # a disposable native cookie jar; Playwright still signs in from scratch.
    web = build_opener(ProxyHandler({}), NoRedirect(), HTTPCookieProcessor(CookieJar()))

    def get(route):
        with web.open(base + route, timeout=180) as response:
            if response.geturl() != base + route or response.status != 200:
                raise RuntimeError("Unexpected response while warming owned page")
            response.read()

    get("/login")
    user = fixture["alice"]
    credentials = json.dumps({k: user[k] for k in ("username", "password")}).encode()
    request = Request(
        base + "/api/auth/login", data=credentials, headers={"Content-Type": "application/json"}
    )
    with web.open(request, timeout=login_timeout) as response:
        if response.status != 200:
            raise RuntimeError("Native login for dev route compilation failed")
    for route in routes or ["/responsibilities?dt_workspace=" + fixture["workspaces"][0]]:
        get(route)
    print("Compiled owned login and routes", flush=True)


COMPANION_PROJECTS = ("companion-desktop", "companion-mobile")
# Each scenario starts one panel turn and three ordinary-composer turns (IndexedDB commit and two stale aborts).
COMPANION_TURNS_PER_PROJECT = 4
HANDOFF_PROJECTS = ("handoff-desktop", "handoff-mobile")
ACCOUNTING_PROJECTS = ("accounting-desktop", "accounting-mobile")


class WorkerGroup(PosixGroup):
    """A synthetic planner worker in its own session; its output is an evidence log.

    Reuses PosixGroup's reap-last group handling: the session leader is never
    reaped before its process group is empty, so a group id cannot be reused.
    """

    def __init__(self, argv, env, log, cwd, hold):
        with log.open("wb") as out:
            self.process = subprocess.Popen(
                list(map(str, argv)),
                cwd=cwd,
                env=env,
                stdout=out,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE if hold else subprocess.DEVNULL,
                start_new_session=True,
            )
        self.pid = self.process.pid
        self.returncode = None
        self.log = log
        self.closed = False

    def events(self, name):
        found = []
        for line in self.log.read_text(errors="replace").splitlines():
            if line.startswith("FIXTURE "):
                try:
                    event = json.loads(line[len("FIXTURE ") :])
                except ValueError:
                    continue
                if event.get("event") == name:
                    found.append(event)
        return found

    def kill(self, label):
        """SIGKILL the whole group, then reap the leader. Idempotent."""
        if not self.closed:
            self.closed = True
            self.close(label)
            self.returncode = self.process.returncode
        return self.returncode


class HandoffControls:
    """File-armed worker controls for the handoff browser scenario (signals from the page).

    `handoff-start-a`: worker w_alpha (test fixture launcher: the real guard and loop) holding
    after checkpoint 1; acknowledged once it holds. `handoff-kill-a`: SIGKILL its whole group.
    `handoff-start-b`: the real `python -m deeptutor.workers.synthetic_planner --once` as w_beta.
    `handoff-start-c`: the real worker as w_alpha again (nothing should be offered).
    Each signal file is removed only after its action: that is the acknowledgement.
    """

    ACK_TIMEOUT = 90

    def __init__(self, python, home, evidence):
        self.python, self.home, self.evidence = python, home, evidence
        fixture = json.loads((home / "handoff-fixture.json").read_text())
        self.port, self.secrets = fixture["listener_port"], fixture["workers"]
        self.workers, self.pending, self.runs = [], {}, 0

    def launch(self, label, worker_id, real, *args):
        # An empty working directory outside data/; no storage path, no DEEPTUTOR_HOME.
        cwd = self.home / ("worker-cwd-" + label)
        cwd.mkdir()
        env = {k: os.environ[k] for k in OS_KEYS if k in os.environ}
        env.update(
            PYTHONPATH=str(ROOT),
            PYTHONUNBUFFERED="1",
            PYTHONDONTWRITEBYTECODE="1",
            AVEN_WORKER_ID=worker_id,
            AVEN_WORKER_SECRET=self.secrets[worker_id],
            AVEN_LISTENER_PORT=str(self.port),
        )
        argv = (
            [self.python, "-m", "deeptutor.workers.synthetic_planner"]
            if real
            else [self.python, ROOT / "tests/responsibility/handoff_worker_fixture.py"]
        ) + list(args)
        print(json.dumps(dict(worker=label, argv=list(map(str, argv)), cwd=str(cwd))), flush=True)
        worker = WorkerGroup(argv, env, self.evidence / f"worker-{label}.log", cwd, hold=not real)
        worker.label, worker.real, worker.worker_id = label, real, worker_id
        self.workers.append(worker)
        return worker

    def poll(self):
        def armed(name):
            return (self.home / name).exists()

        if armed("handoff-start-a") and "start-a" not in self.pending:
            self.runs += 1
            started = self.launch(
                f"a{self.runs}", "w_alpha", False, "--once", "--hold-after-checkpoint", "1"
            )
            self.pending["start-a"] = (
                time.monotonic(),
                started,
                lambda w=started: bool(w.events("held")),
            )
        if armed("handoff-kill-a"):
            victim = next(w for w in reversed(self.workers) if w.label.startswith("a"))
            print("SIGKILL of worker", victim.label, "group", victim.pid, flush=True)
            if victim.kill(victim.label) != -signal.SIGKILL:
                raise RuntimeError(f"Worker {victim.label} was not SIGKILLed: {victim.returncode}")
            (self.home / "handoff-kill-a").unlink()
        for key, label, worker_id in (("start-b", "b", "w_beta"), ("start-c", "c", "w_alpha")):
            if armed("handoff-" + key) and key not in self.pending:
                started = self.launch(f"{label}{self.runs}", worker_id, True, "--once")
                # A real worker is acknowledged only when it has exited cleanly (`--once`).
                self.pending[key] = (time.monotonic(), started, lambda w=started: w.poll() == 0)
        for key, (since, waiting, ready) in list(self.pending.items()):
            if ready():
                (self.home / ("handoff-" + key)).unlink()
                del self.pending[key]
            elif waiting.poll() is not None or time.monotonic() - since > self.ACK_TIMEOUT:
                raise RuntimeError(
                    f"Worker {waiting.label} did not reach its acknowledged state ({key}); "
                    f"exit {waiting.returncode}, inspect {waiting.log}"
                )

    def verify(self):
        """Every real worker exited 0 with no guard denial; every killed worker died by SIGKILL."""
        for worker in self.workers:
            if worker.real:
                code = worker.wait(60)
                text = worker.log.read_text(errors="replace")
                print(
                    "Worker",
                    worker.label,
                    worker.worker_id,
                    "exit",
                    code,
                    "guard denials",
                    text.count("aven-worker-guard: denied"),
                    flush=True,
                )
                if code != 0 or "aven-worker-guard: denied" in text:
                    raise RuntimeError(
                        f"Worker {worker.label} failed ({code}); inspect {worker.log}"
                    )
            elif worker.kill(worker.label) != -signal.SIGKILL:
                raise RuntimeError(f"Fixture worker {worker.label} was not killed by SIGKILL")
        if self.pending or any(
            (self.home / f"handoff-{k}").exists()
            for k in ("start-a", "kill-a", "start-b", "start-c")
        ):
            raise RuntimeError("Unacknowledged handoff signal")

    def close(self):
        failures = []
        for worker in reversed(self.workers):
            try:
                worker.kill(worker.label)
            except BaseException as error:  # reap every group even if one cannot be stopped
                failures.append(f"{worker.label}: {error}")
        if failures:
            raise RuntimeError("Worker groups did not stop: " + "; ".join(failures))


class EffectsControls:
    """One real separately run guarded preparer for each browser file signal.

    A Windows kernel job owns the virtualenv launcher and preparer child. The
    browser receives only completion acknowledgements, never worker credentials.
    """

    def __init__(self, python, home, evidence, *, signal_pattern="effects-start-*"):
        self.python, self.home, self.evidence = python, home, evidence
        self.fixture = json.loads((home / "handoff-fixture.json").read_text())
        self.runs, self.pending = [], []
        self.signal_pattern = signal_pattern

    def poll(self):
        known = {str(item[0]) for item in self.pending}
        for signal_file in self.home.glob(self.signal_pattern):
            if str(signal_file) in known:
                continue
            label = "effects-preparer-" + str(len(self.runs))
            worker_id = "w_beta" if "mobile" in signal_file.name else "w_alpha"
            cwd = self.home / (label + "-cwd")
            cwd.mkdir()
            excluded = {"USERPROFILE", "APPDATA", "LOCALAPPDATA", "TMPDIR"}
            env = {
                key: os.environ[key]
                for key in OS_KEYS
                if key in os.environ and key.upper() not in excluded
            }
            env.update(
                PYTHONPATH=str(ROOT),
                PYTHONUNBUFFERED="1",
                PYTHONDONTWRITEBYTECODE="1",
                AVEN_WORKER_ID=worker_id,
                AVEN_WORKER_SECRET=self.fixture["workers"][worker_id],
                AVEN_LISTENER_PORT=str(self.fixture["listener_port"]),
            )
            log = self.evidence / (label + ".log")
            marker = self.home / (".active-tree-" + label)
            marker.touch(exist_ok=False)
            job = WindowsProcessTree() if os.name == "nt" else None
            argv = [str(self.python), "-m", "deeptutor.workers.synthetic_effect_preparer", "--once"]
            process = job.launch(argv, env, log, cwd) if job else PosixGroup(argv, env, log, cwd)
            item = (signal_file, process, job, marker, log, cwd, time.monotonic())
            self.pending.append(item)
            self.runs.append(item)
        for item in list(self.pending):
            signal_file, process, job, marker, log, cwd, started = item
            code = process.poll()
            if code is None:
                if time.monotonic() - started > 90:
                    raise RuntimeError(f"Effects preparer timed out; inspect {log}")
                continue
            self._close(item)
            self.pending.remove(item)
            if code or "aven-effects-worker-guard: denied" in log.read_text(errors="replace"):
                raise RuntimeError(f"Effects preparer exited {code}; inspect {log}")
            if list(cwd.iterdir()):
                raise RuntimeError("Effects preparer changed its empty working directory")
            signal_file.unlink()

    def _close(self, item):
        _, process, job, marker, _, _, _ = item
        if not marker.exists():
            return
        if job:
            job.close("effects-preparer")
            process.wait(20)
            process.close()
        else:
            process.close("effects-preparer")
        marker.unlink()

    def verify(self, minimum_runs=4):
        if self.pending or any(self.home.glob("effects-start-*")) or len(self.runs) < minimum_runs:
            raise RuntimeError("Missing acknowledged real preparation runs")
        print("Confirmed separately run effects preparers", len(self.runs), flush=True)

    def close(self):
        for item in reversed(self.runs):
            self._close(item)


class U2Controls:
    """Own four independent workers for the entire browser run, not an owner generation."""

    def __init__(self, python, home):
        self.python, self.home = python, home
        self.scope = ExitStack()
        self.processes = {}
        self.boundaries = []

    def start(self):
        fixture = json.loads((self.home / "handoff-fixture.json").read_text())
        workers = {
            worker: secret
            for worker, secret in fixture["workers"].items()
            if worker.startswith("w_u2-")
        }
        if set(workers) != {"w_u2-learning", "w_u2-access", "w_u2-synthesis", "w_u2-challenge"}:
            raise RuntimeError("Wrong U2 specialist registrations")
        excluded = {"USERPROFILE", "APPDATA", "LOCALAPPDATA", "TMPDIR"}
        base_env = {
            key: os.environ[key] for key in OS_KEYS if key in os.environ and key not in excluded
        }
        base_env.update(
            PYTHONPATH=str(ROOT),
            PYTHONUNBUFFERED="1",
            PYTHONDONTWRITEBYTECODE="1",
            AVEN_LISTENER_PORT=str(fixture["listener_port"]),
        )
        for worker, secret in workers.items():
            label = "u2-worker-" + worker
            cwd = self.home / (label + "-cwd")
            cwd.mkdir()
            worker_env = dict(base_env, AVEN_WORKER_ID=worker, AVEN_WORKER_SECRET=secret)
            process, _ = self.scope.enter_context(
                process_tree(
                    [self.python, "-m", "deeptutor.workers.synthetic_u2"],
                    worker_env,
                    self.home / (label + ".log"),
                    label,
                    cwd,
                    ownership_home=self.home,
                )
            )
            self.processes[worker] = (process, cwd)
        if len({process.pid for process, _ in self.processes.values()}) != len(workers):
            raise RuntimeError("U2 specialists did not start in separate processes")

    def poll(self):
        for worker, (process, _) in self.processes.items():
            code = process.poll()
            if code is not None:
                raise RuntimeError(
                    f"U2 specialist {worker} exited before controlled teardown ({code})"
                )

    def record(self, boundary, generation=None):
        event = dict(
            boundary=boundary,
            workers={worker: process.pid for worker, (process, _) in self.processes.items()},
        )
        if generation is not None:
            self.poll()
            event.update(
                generation=generation, owner_pid=int((self.home / "server.pid").read_text())
            )
        with (self.home / "u2-worker-processes.jsonl").open("a", encoding="utf-8") as output:
            output.write(json.dumps(event) + "\n")
        self.boundaries.append((boundary, generation))

    def verify(self):
        self.poll()
        if self.boundaries != [
            ("started", 1),
            ("before_restart", 1),
            ("after_restart", 2),
            ("before_restart", 2),
            ("after_restart", 3),
        ]:
            raise RuntimeError("Missing specialist liveness checks across both backend restarts")
        if any(any(cwd.iterdir()) for _, cwd in self.processes.values()):
            raise RuntimeError("A U2 specialist changed its empty working directory")
        self.record("browser_complete", 3)
        print("Confirmed four owned U2 specialists survived both backend replacements", flush=True)

    def close(self):
        self.scope.close()
        self.record("reaped")


def research_connection_evidence(report, audit_lines, projects, fixture, result):
    """Accept the research audit's printed evidence only when every required case is present.

    The audit prints one `RESEARCH_CONNECTION {json}` line per journey step. Counters are deltas
    over the open and the return: any non-zero microphone, playback, speech or research request
    rejects the run. The phone is Playwright's Pixel 7 emulation, never a device.
    """
    lines = [
        values
        for top in report["suites"]
        for name, values in audit_lines(top, "RESEARCH_CONNECTION ")
        if name in projects
    ]
    for values in lines:
        print("Research connection evidence", json.dumps(values), flush=True)
    modes = ("chat", "lesson", "quiet", "interactive")
    returns = [values for values in lines if "mode" in values and "return" in values]
    cases = {values["case"] for values in lines if "case" in values}
    expected = fixture["research_connection"]["expected"]
    ok = (
        all(
            any(
                values["mode"] == mode
                and values["viewport"] == "desktop"
                and values["return"] == "focused"
                and values["status"] == expected[mode]
                for values in returns
            )
            for mode in modes
        )
        and all(
            counter == 0 for values in returns for counter in values.get("counters", {}).values()
        )
        and all(values.get("counters") for values in returns)
        and any(values.get("input") == "keyboard" for values in returns)
        and any(values.get("viewport") == "phone_emulation" for values in returns)
        and {"lost_post", "unavailable", "outsider", "signed_out"} <= cases
        and all(
            values.get("denied") is True
            for values in lines
            if values.get("case") in {"outsider", "signed_out"}
        )
    )
    if not ok:
        raise RuntimeError(f"Research connection evidence rejected. Inspect {result}")
    print(
        "Research connection evidence accepted: four modes, keyboard, phone emulation, "
        "recovery and denial",
        flush=True,
    )


def browser(
    python,
    env,
    home,
    companion=False,
    handoff=False,
    accounting=False,
    effects=False,
    u2=False,
    *,
    n6=False,
    n7=False,
    n8=False,
    continuity=False,
    study_review=False,
    learning_offers=False,
    offer_review=False,
    history_search=False,
    companion_dev=False,
    packaged_browser=False,
    native_check=False,
    canonical_review=False,
    research_connection=False,
):
    browser_cache = None
    packaged = packaged_browser or (companion and not companion_dev)
    n7 = n7 or n8
    n6 = n6 or n7
    if n6:
        u2 = True
        if os.name == "nt":
            # Read the installed browser binary from the existing cache. The test
            # processes and Chromium's new context have private profile state.
            if env.get("LOCALAPPDATA") and not env.get("PW_CHROMIUM_PATH"):
                browser_cache = Path(env["LOCALAPPDATA"]) / "ms-playwright"
            private_profile = home / "process-profile"
            appdata = private_profile / "AppData"
            (appdata / "Roaming").mkdir(parents=True)
            (appdata / "Local").mkdir()
            env = dict(
                env,
                USERPROFILE=str(private_profile),
                APPDATA=str(appdata / "Roaming"),
                LOCALAPPDATA=str(appdata / "Local"),
            )
    if u2:
        handoff = accounting = effects = True
    if effects and os.name != "nt" and not sys.platform.startswith("linux"):
        print(
            f"effects-browser: NOT RUN: owned process trees require Windows or Linux (host {sys.platform})",
            flush=True,
        )
        raise SystemExit(2)
    reject_dotenv()
    if env.get("PW_CHROMIUM_PATH") and not os.path.isfile(env["PW_CHROMIUM_PATH"]):
        raise RuntimeError("PW_CHROMIUM_PATH is not an existing browser executable")
    if research_connection:
        # The research fixture runs the production container on the canonical review store.
        # Every lesson flag is explicit, so Quiet and Interactive never depend on a default.
        env = dict(
            env,
            **{
                f"DEEPTUTOR_LESSON_{name}": "1"
                for name in (
                    "EXPLORATIONS",
                    "READER",
                    "GENERATION",
                    "SELECTION_ACTIONS",
                    "EXPLAINER",
                    "QUIET",
                    "INTERACTIVE",
                )
            },
        )
    # Only the explicit opt-in phase starts the separate companion fixture mode.
    fixture_args = ["--mode", "companion"] if companion else []
    if research_connection:
        fixture_args.append("--research-connection")
    if study_review:
        fixture_args.append("--study-review")
    if learning_offers:
        fixture_args.append("--learning-offers")
    if offer_review:
        fixture_args.append("--offer-review")
    if native_check:
        fixture_args.append("--native-check")
    if history_search:
        fixture_args.append("--history-search")
    projects = (
        ("research-connection-browser",)
        if research_connection
        else ("history-search-desktop", "history-search-mobile")
        if history_search
        else ("canonical-study-review-browser",)
        if canonical_review
        else ("native-check-browser",)
        if native_check
        else ("offer-review-browser",)
        if offer_review
        else ("learning-offers-browser",)
        if learning_offers
        else ("study-review-cross-device",)
        if study_review
        else ("native-continuity",)
        if continuity
        else ("n8-desktop", "n8-mobile")
        if n8
        else ("n7-desktop", "n7-mobile")
        if n7
        else ("n6-desktop", "n6-mobile")
        if n6
        else ("u2-desktop", "u2-mobile")
        if u2
        else ("effects-desktop", "effects-mobile")
        if effects
        else COMPANION_PROJECTS
        if companion
        else ACCOUNTING_PROJECTS
        if accounting
        else HANDOFF_PROJECTS
        if handoff
        else ("responsibilities-desktop", "responsibilities-mobile")
    )
    evidence = Path(tempfile.mkdtemp(prefix="aven-browser-evidence-")).resolve()
    print("Retained browser evidence", evidence, flush=True)
    backend_port, frontend_port = port(), port()
    while frontend_port == backend_port:
        frontend_port = port()
    bootstrap_args, serve_args = fixture_args, fixture_args
    if native_check:
        bootstrap_args = [*bootstrap_args, "--native-check-layout"]
    if handoff:
        # A version 2 store: the registration is the operator act before the first start.
        listener_port = port()
        while listener_port in (backend_port, frontend_port):
            listener_port = port()
        bootstrap_args = ["--handoff", "--listener-port", str(listener_port)]
        serve_args = ["--handoff"]
        if accounting:
            # A level 3 store: the accounting file (and carol, payers p_shared and p_solo) before the first start.
            bootstrap_args.append("--accounting")
        if effects:
            bootstrap_args.append("--effects")
            serve_args.append("--effects")
        if u2:
            bootstrap_args.append("--u2")
            serve_args.append("--u2")
        if n6:
            flag = "--n8" if n8 else "--n7" if n7 else "--n6"
            bootstrap_args.append(flag)
            serve_args.append(flag)
    backend_base = f"http://127.0.0.1:{backend_port}"
    frontend_base = f"http://127.0.0.1:{frontend_port}"
    settings = home / "data/user/settings"
    settings.mkdir(parents=True)
    (settings / "system.json").write_text(
        json.dumps(
            dict(
                responsibility_lifecycle=(
                    dict(mode="off", profile=None)
                    if canonical_review or research_connection
                    else dict(mode="evaluation", profile="evaluation-v1")
                ),
                version_check_enabled=False,
                backend_port=backend_port,
                backend_workers=1,
                frontend_port=frontend_port,
                next_public_api_base=backend_base,
            )
        )
    )
    (settings / "auth.json").write_text(json.dumps({"enabled": True, "cookie_secure": False}))
    run([python, APP, "bootstrap", *bootstrap_args], env)
    if canonical_review or research_connection:
        run(
            [
                python,
                "-c",
                """
from dataclasses import asdict
import json
from pathlib import Path
import sys
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
directory = Path(sys.argv[1]) / "data" / "system" / "aven"
StudyReviewLedger(directory / "study-reviews-v1.sqlite3")
receipt = CanonicalStudyReviewLedger.activate(directory)
Path(sys.argv[2]).write_text(json.dumps(asdict(receipt)), encoding="utf-8")
""",
                home,
                evidence / "canonical-activation.json",
            ],
            env,
        )
    fixture = json.loads((home / "browser-fixture.json").read_text())
    marker = home / "data/system/aven/evaluation.json"
    original = json.loads(marker.read_text())
    if original["initialization"] != "fresh":
        raise RuntimeError("Bootstrap did not produce a fresh profile")
    (evidence / "profile-fresh.json").write_bytes(marker.read_bytes())
    restart = home / "restart-server"
    generation = 0
    backend_scope = ExitStack()

    def start():
        nonlocal generation
        generation += 1
        return backend_scope.enter_context(
            backend_generation(
                python,
                env,
                home,
                backend_port,
                backend_base,
                fixture["instance"],
                evidence / f"backend-{generation}.log",
                serve_args,
            )
        )

    with ExitStack() as stack:
        supplied = env.get("AVEN_TEST_PACKAGED_RUNTIME") if packaged else None
        # Only building or serving Next from source needs a private mutable project.
        project, overrides = (
            (Path(supplied).resolve(strict=True), {})
            if supplied
            else stack.enter_context(next_inputs(env, evidence))
        )
        if effects:

            def retain_effects_evidence():
                # Runs after every backend/worker closes, including failed
                # assertions. Operator bindings and native credentials stay out.
                files = (
                    "effects-worker-observations.jsonl",
                    "effects-receiver-state.json",
                    "effects-receiver-observations.json",
                    "data/system/aven-effects/receiver.jsonl",
                    "data/system/aven/responsibilities.sqlite3",
                    "data/system/aven/responsibilities.sqlite3-wal",
                    "data/system/aven/responsibilities.sqlite3-shm",
                )
                if u2:
                    files += ("u2-worker-processes.jsonl", "u2-worker-observations.jsonl")
                for relative in files:
                    source = home / relative
                    if source.is_file():
                        shutil.copyfile(source, evidence / source.name)

            stack.callback(retain_effects_evidence)
        stack.callback(backend_scope.close)
        backend = start()
        controls = None
        occurrence_preparer = None
        if handoff and not u2:
            # Registered before the web processes so workers are always reaped first.
            controls = (
                EffectsControls(python, home, evidence)
                if effects
                else HandoffControls(python, home, evidence)
            )
            stack.callback(controls.close)
        if n6 and not n7:
            occurrence_preparer = EffectsControls(
                python, home, evidence, signal_pattern="effects-start-n6-*"
            )
            stack.callback(occurrence_preparer.close)
        expected_marker = (
            original
            if canonical_review or research_connection
            else {**original, "initialization": "ready"}
        )
        if json.loads(marker.read_text()) != expected_marker:
            raise RuntimeError("Owner changed the declared profile or failed to initialize")
        (evidence / "profile-ready.json").write_bytes(marker.read_bytes())
        ready = digest(marker)
        # Limit the frontend V8 heap and never inherit caller Node flags. The
        # companion routes (/chat, /settings, /memory) exceed 1536 MiB in webpack.
        heap = 3072 if companion or packaged else 1536
        print(f"Next {'packaged' if packaged else 'development'} heap cap: {heap} MiB", flush=True)
        next_env = dict(
            env,
            **overrides,
            NODE_OPTIONS=f"--max-old-space-size={heap}",
            DEEPTUTOR_API_BASE_URL=backend_base,
            NEXT_PUBLIC_API_BASE=backend_base,
            BACKEND_PORT=str(backend_port),
        )
        if packaged or companion or effects or continuity:
            # Supply local fallbacks to the production font loader. Development
            # already uses local fallbacks when the mock table is empty.
            offline_fonts = home / "offline-fonts.cjs"
            responses = {}
            if packaged or study_review or research_connection:
                responses = {
                    "https://fonts.googleapis.com/css2?family=Geist:wght@100..900&display=swap": "@font-face { font-family: 'Geist'; src: local('Arial'); }",
                    "https://fonts.googleapis.com/css2?family=Lora:wght@400..700&display=swap": "@font-face { font-family: 'Lora'; src: local('Georgia'); }",
                }
            offline_fonts.write_text(
                f"module.exports = {json.dumps(responses)};\n", encoding="utf-8"
            )
            next_env["NEXT_FONT_GOOGLE_MOCKED_RESPONSES"] = str(offline_fonts)
        if packaged:
            if supplied:
                runtime = project
                dist = runtime.parent
                if runtime.name != "standalone" or not (runtime / dist.name / "BUILD_ID").is_file():
                    raise RuntimeError("Expected an AVEN standalone package and packaged BUILD_ID")
                if (dist / "BUILD_ID").read_bytes() != (
                    runtime / dist.name / "BUILD_ID"
                ).read_bytes():
                    raise RuntimeError("The supplied package and build IDs differ")
                print(f"Testing supplied packaged frontend: {runtime}", flush=True)
            else:
                build_log = evidence / "next-build.log"
                build_timeout = packaged_build_timeout(env)
                print(f"Packaged build deadline: {build_timeout}s", flush=True)
                with process_tree(
                    [node_binary(), "scripts/build.mjs"], next_env, build_log, "next-build", project
                ) as (build, _):
                    if build.wait(timeout=build_timeout):
                        raise RuntimeError(f"Packaged frontend build failed. Inspect {build_log}")
                dist = project / overrides["DEEPTUTOR_NEXT_DIST_DIR"]
                runtime = dist / "standalone"
            (evidence / "next-runtime.json").write_text(
                json.dumps(
                    {
                        "mode": "packaged",
                        "build_id": (dist / "BUILD_ID").read_text().strip(),
                        "server_sha256": digest(runtime / "server.js"),
                        "build_source": "supplied package" if supplied else "fixture build",
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            # The native launcher carries this fixture's enabled auth.json
            # setting into the standalone frontend's document proxy.
            frontend_env = dict(
                next_env,
                HOSTNAME="127.0.0.1",
                PORT=str(frontend_port),
                DEEPTUTOR_AUTH_ENABLED="true",
            )
            frontend_cmd = [node_binary(), "server.js"]
        else:
            runtime = project
            frontend_env = next_env
            frontend_cmd = [
                node_binary(),
                "scripts/dev.mjs",
                "--webpack",
                "--hostname",
                "127.0.0.1",
                "--port",
                frontend_port,
            ]
        frontend, _ = stack.enter_context(
            process_tree(frontend_cmd, frontend_env, evidence / "next.log", "next", runtime)
        )

        wait_instance(frontend_base, fixture["instance"], backend, home, frontend)
        companion_routes = None
        if study_review and not packaged:
            scope = fixture["study_review"]["workspace"]
            companion_routes = [
                "/chat?dt_workspace=" + scope,
                "/chat/evaluation-warmup?dt_workspace=" + scope,
                "/responsibilities?view=inbox&filter=results&dt_workspace=" + scope,
            ]
        elif companion_dev:
            # Measure the handoff after the exact source and destination routes
            # compile. Warming /settings alone leaves its [section] route cold.
            scope = fixture["workspaces"][0]
            companion_routes = [
                "/chat?dt_workspace=" + scope,
                "/settings/general?dt_workspace=" + scope,
                "/profile?dt_workspace=" + scope,
                "/chat?companion=open&dt_workspace=" + scope,
                "/memory",
                "/responsibilities?dt_workspace=" + scope,
            ]
        if not packaged:
            warm_pages(
                frontend_base,
                fixture,
                companion_routes,
                login_timeout=60 if companion or n6 or continuity else 15,
            )
        if u2 and not n8:
            controls = U2Controls(python, home)
            stack.callback(controls.close)
            controls.start()
            controls.record("started", generation)
        result = evidence / "playwright.json"
        playwright_env = dict(
            {k: v for k, v in env.items() if k != "TMPDIR"}, WEB_BASE_URL=frontend_base
        )
        if n7:
            playwright_env["N7_EVALUATION_BACKEND"] = backend_base
        if n8:
            playwright_env["N8_EVALUATION_BACKEND"] = backend_base
        if browser_cache is not None:
            playwright_env["PLAYWRIGHT_BROWSERS_PATH"] = str(browser_cache)
        if effects:
            playwright_env["NODE_OPTIONS"] = "--max-old-space-size=3072"
        # Invoke the installed Playwright CLI directly: npx must never fetch a package.
        playwright, _ = stack.enter_context(
            process_tree(
                [
                    node_binary(),
                    "node_modules/@playwright/test/cli.js",
                    "test",
                    *(f"--project={name}" for name in projects),
                    "--workers=1",
                    "--retries=0",
                    "--reporter=json",
                    "--output",
                    evidence / "results",
                ],
                # Chromium's profile socket path is limited to 107 bytes, so the browser
                # child uses the operating system's default temporary directory.
                playwright_env,
                result,
                "playwright",
                WEB,
            )
        )

        while playwright.poll() is None:
            if restart.exists():
                if u2 and not n8:
                    controls.record("before_restart", generation)
                backend_scope.close()
                if digest(marker) != ready:
                    raise RuntimeError("Ready marker changed before retained-store restart")
                backend = start()
                wait_instance(frontend_base, fixture["instance"], backend, home, frontend)
                if digest(marker) != ready:
                    raise RuntimeError("Restart altered evaluation epoch/expiry/limits")
                if u2 and not n8:
                    controls.record("after_restart", generation)
                restart.unlink()
            if controls:
                controls.poll()
            if occurrence_preparer:
                occurrence_preparer.poll()
            if backend.poll() is not None or frontend.poll() is not None:
                raise RuntimeError("Owned browser service exited unexpectedly")
            time.sleep(0.15)
        report = json.loads(result.read_text(encoding="utf-8"))
        stats = report["stats"]
        print("Playwright", stats, "ready marker SHA256", ready, flush=True)

        def audit_lines(suite, prefix):
            # Per-project JSON lines the audit prints to stdout after the given prefix.
            for spec in suite.get("specs", []):
                for case in spec["tests"]:
                    for outcome in case["results"]:
                        for line in outcome.get("stdout", []):
                            if line.get("text", "").startswith(prefix):
                                yield (
                                    case["projectName"],
                                    json.loads(line["text"][len(prefix) :]),
                                )
            for child in suite.get("suites", []):
                yield from audit_lines(child, prefix)

        if companion and not study_review and not offer_review and not research_connection:
            # Per-project counters the audit prints (never hidden): reloads, projection 503s, console errors.
            for top in report["suites"]:
                for name, values in audit_lines(top, "COMPANION_COUNTS "):
                    print("Companion counters", name, json.dumps(values), flush=True)
        required_journeys = (
            1
            if continuity or study_review or learning_offers or offer_review or research_connection
            else 2
        )
        if (
            playwright.returncode
            or stats["expected"] != required_journeys
            or any(stats[k] for k in ("flaky", "skipped", "unexpected"))
        ):
            raise RuntimeError(f"Browser acceptance failed. Inspect {result}")
        if history_search:
            # Each project restores its own archived same-ID twin through the
            # Archived filter and proves the other twin stayed archived.
            summaries = {
                name: values
                for top in report["suites"]
                for name, values in audit_lines(top, "HISTORY_SEARCH ")
            }
            print("History search summaries", json.dumps(summaries), flush=True)
            # Each project also took one owned session store offline for real.
            if sorted(summaries) != sorted(projects) or any(
                values.get("restored") != "exact-same-id-row"
                or values.get("partialRetry") != "real-store-failure"
                for values in summaries.values()
            ):
                raise RuntimeError(f"History search audit summary rejected. Inspect {result}")
            # The server itself failed to open that one store, and the audit put it back.
            offline = fixture["history_search"]["offline_store"]
            backend_log = (evidence / "backend-1.log").read_text(errors="replace")
            if (
                f"Workspace navigation index unavailable: {offline['workspace']}" not in backend_log
                or "sqlite3.OperationalError: unable to open database file" not in backend_log
                or not Path(offline["path"]).is_file()
                or Path(offline["path"] + ".audit-offline").exists()
            ):
                raise RuntimeError(
                    f"History search store failure was not real or not restored. Inspect {evidence}"
                )
            print(
                "History search offline store",
                offline["workspace"],
                "failed on open and was restored",
                flush=True,
            )
        if research_connection:
            research_connection_evidence(report, audit_lines, projects, fixture, result)
        if controls:
            controls.verify()
        if occurrence_preparer:
            occurrence_preparer.verify(minimum_runs=2)
            if len(occurrence_preparer.runs) != 2:
                raise RuntimeError("N6 must run one explicitly requested fake preparer per project")
    if effects:
        level = (
            9
            if n8 and env.get("N8_TEST_SESSION_CONTROL") == "1"
            else 8
            if n8
            else 7
            if n7
            else 6
            if n6
            else 5
            if u2
            else 4
        )
        if any(
            f"Effects store (level {level}) bound" not in log.read_text(errors="replace")
            for log in evidence.glob("backend-*.log")
        ):
            raise RuntimeError(
                f"A backend did not bind a level {level} effects store. Inspect {evidence}"
            )
        for name in ("effects-receiver-state.json", "effects-receiver-observations.json"):
            if (home / name).exists():
                shutil.copyfile(home / name, evidence / name)
        if n6 and not n7:
            operations = json.loads((home / "effects-receiver-state.json").read_text())[
                "operations"
            ]
            if (
                generation != 3
                or len(operations) != 2
                or {operation["account_id"] for operation in operations}
                != {fixture["alice"]["uid"], fixture["carol"]["uid"]}
                or len({operation["action_id"] for operation in operations}) != 2
                or len({operation["operation_id"] for operation in operations}) != 2
                or any(
                    operation["invocations"] != 1 or operation["committed_effects"] != 1
                    for operation in operations
                )
            ):
                raise RuntimeError(
                    f"N6 must restart on both devices and retain one approved fake effect per account. Inspect {evidence}"
                )
        elif u2:
            if (
                generation != 3
                or json.loads((home / "effects-receiver-state.json").read_text())["operations"]
            ):
                raise RuntimeError(
                    f"U2 must restart on both devices and never use the effects receiver. Inspect {evidence}"
                )
        print(
            f"Confirmed level {level} store; stronger Linux isolation/power-loss: NOT RUN",
            flush=True,
        )
        if n8 and any((home / "data/system/aven-computer/work").iterdir()):
            raise RuntimeError("N8 sandbox cleanup is incomplete")
    elif accounting:
        # The same real workers and signals as the handoff scenario; the store must really be level 3.
        if "Accounting store (level 3) bound" not in (evidence / "backend-1.log").read_text(
            errors="replace"
        ):
            raise RuntimeError(
                f"The backend did not bind a level 3 accounting store. Inspect {evidence}"
            )
        print("Confirmed level 3 accounting store", flush=True)
    if handoff:
        # The owner has exited: its summary is the final word on outbound sockets,
        # owner-side process creation and the listener/owner shutdown order.
        summary = json.loads((home / "handoff-fixture-summary.json").read_text())
        shutil.copyfile(
            home / "handoff-fixture-summary.json", evidence / "handoff-fixture-summary.json"
        )
        print("Handoff fixture summary", summary, flush=True)
        if (
            summary["outbound_attempts"]
            or summary["process_actions"]
            or summary["listener"] != ["127.0.0.1", listener_port]
            or summary["lifecycle"] != ["listener_started", "listener_closed", "owner_closed"]
        ):
            raise RuntimeError(f"Handoff fixture summary rejected. Inspect {evidence}")
    if companion:
        # The fixture process has exited: its own summary is the final word on
        # outbound attempts, the restored scoped patches and the engine leaf.
        summary = json.loads((home / "companion-fixture-summary.json").read_text())
        shutil.copyfile(
            home / "companion-fixture-summary.json", evidence / "companion-fixture-summary.json"
        )
        print("Companion fixture summary", summary, flush=True)
        expected_turns = 2 if study_review else COMPANION_TURNS_PER_PROJECT * len(projects)
        if learning_offers or offer_review or history_search:
            # These audits read stored records only: no model turn may start.
            expected_turns = 0
        if research_connection:
            # Four home sends, one edited question and one lesson Continue after the return.
            # Reopening, results, the return link and the research stages start no conversation
            # turn: their model leaf is the work port.
            expected_turns = 6
        if offer_review:
            # The native-check audit accepts only the Practice suggestion.
            review_stages = [
                f"{kind}:{stage}"
                for kind in (("practice",) if native_check else ("mastery", "practice"))
                for stage in ("draft", "verifying", "verified")
            ]
            if (
                summary["review_stages"] != review_stages
                or summary["review_patch_restored"] is not True
            ):
                raise RuntimeError(
                    f"Native offer review fixture summary rejected. Inspect {evidence}"
                )
        if (
            summary["outbound_attempts"]
            or summary["patches_restored"] is not True
            or summary["engine_turns"] != expected_turns
            or (
                study_review
                and (
                    summary["review_stages"] != ["draft", "verifying", "verified"]
                    or summary["review_patch_restored"] is not True
                )
            )
        ):
            raise RuntimeError(f"Companion fixture summary rejected. Inspect {evidence}")
        if research_connection and (
            summary["research_searches"] != 4
            or summary["research_patch_restored"] is not True
            or sorted(summary["research_stages"])
            != fixture["research_connection"]["expected_stages"]
        ):
            raise RuntimeError(f"Research connection fixture summary rejected. Inspect {evidence}")


HANDOFF_PHASES = ("handoff-model", "handoff-storage", "handoff-http", "handoff-process")


def unprivileged_probe(python, env):
    """Optional harness step (never a pytest case, since any skip fails the run).

    Records `run: passed`, `run: failed` (the phase fails) or `not run: <reason>`.
    """
    output = subprocess.run(
        [python, "tests/responsibility/test_handoff_process.py", "unprivileged-probe"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    lines = [line for line in output.stdout.splitlines() if line.startswith("UNPRIVILEGED_PROBE ")]
    if output.returncode or len(lines) != 1:
        print(output.stdout[-4000:], output.stderr[-4000:], flush=True)
        print("Unprivileged probe: run: failed (harness error)", flush=True)
        raise RuntimeError("Unprivileged probe failed to run")
    result = json.loads(lines[0][len("UNPRIVILEGED_PROBE ") :])
    detail = json.dumps({k: v for k, v in result.items() if k != "status"})
    if result["status"] == "not run":
        print(f"Unprivileged probe: not run: {result['reason']}", flush=True)
    elif result["status"] == "passed":
        print(f"Unprivileged probe: run: passed {detail}", flush=True)
    else:
        print(f"Unprivileged probe: run: failed {detail}", flush=True)
        raise RuntimeError("Unprivileged probe failed")
    return result


def handoff(phase, python, env):
    """Slice 2 groups (plan section 9): junit and fail-on-skip as every other phase."""
    base = "tests/responsibility/"
    if phase == "handoff-model":
        tests(
            python,
            env,
            base + "test_handoff_domain.py",
            base + "test_handoff_wire.py",
            base + "test_planner_worker.py",
            "--confcutdir=" + base,
        )
        tests(
            python,
            env,
            "tests/architecture/test_import_boundaries.py",
            "--confcutdir=tests/architecture",
        )
        return
    if phase == "handoff-process" and not sys.platform.startswith("linux"):
        # Kill evidence (SIGKILL, process groups) is Linux evidence only; never a pass elsewhere.
        print(
            f"handoff-process: NOT RUN: kill evidence requires Linux (host {sys.platform})",
            flush=True,
        )
        raise SystemExit(2)
    preflight(python, env)
    if phase == "handoff-storage":
        names = ["ledger", "registration", "owner", "access"]
    elif phase == "handoff-http":
        names = ["listener", "http", "compat"]
    else:
        names = ["process"]
    tests(
        python,
        env,
        *(base + "test_handoff_" + n + ".py" for n in names),
        "--confcutdir=" + base,
        "--require-qualified-storage",
    )
    if phase == "handoff-http":
        tests(python, env, "tests/api/test_canonical_route_surface.py", "--confcutdir=tests/api")
    if phase == "handoff-process":
        unprivileged_probe(python, env)


ACCOUNTING_PHASES = ("accounting", "accounting-process")
EFFECTS_PHASES = ("effects", "effects-process")


def accounting(phase, python, env):
    """Slice 3 groups (design §14.3): junit and fail-on-skip as every other phase.

    `accounting`: the pure, storage, owner, wire and http files on qualified storage.
    `accounting-process`: the real-process file (Linux only), then, in its own fresh home,
    the unchanged Slice 2 process group on a level 2 store (no accounting file), so the
    harness shows the default deployment and its real-process suite still pass.
    """
    base = "tests/responsibility/"
    if phase == "accounting-process" and not sys.platform.startswith("linux"):
        # Kill evidence (SIGKILL, process groups) is Linux evidence only; never a pass elsewhere.
        print(
            f"accounting-process: NOT RUN: kill evidence requires Linux (host {sys.platform})",
            flush=True,
        )
        raise SystemExit(2)
    preflight(python, env)
    if phase == "accounting":
        names = ["domain", "ledger", "owner", "wire", "http"]
    else:
        names = ["process"]
    tests(
        python,
        env,
        *(base + "test_accounting_" + n + ".py" for n in names),
        "--confcutdir=" + base,
        "--require-qualified-storage",
    )
    if phase == "accounting-process":
        with fresh_home() as home:
            print(
                "Phase accounting-process: level 2 store, Slice 2 handoff-process group", flush=True
            )
            handoff("handoff-process", python, environment(home))


def effects(phase, python, env):
    """N4 portable native groups; earlier Linux-only phases retain their meanings."""
    if phase == "effects-process" and os.name != "nt" and not sys.platform.startswith("linux"):
        print(
            f"effects-process: NOT RUN: owned process trees require Windows or Linux (host {sys.platform})",
            flush=True,
        )
        raise SystemExit(2)
    preflight(python, env)
    base = "tests/responsibility/"
    names = (
        ["domain", "ledger", "owner", "http", "worker", "import_boundary"]
        if phase == "effects"
        else ["process"]
    )
    evidence = (
        Path(tempfile.mkdtemp(prefix="aven-effects-process-report-")).resolve()
        if phase == "effects-process"
        else None
    )
    if evidence:
        print("Retained effects process report", evidence, flush=True)
    try:
        tests(
            python,
            env,
            *(base + "test_effects_" + name + ".py" for name in names),
            *([base + "test_fake_effect_receiver.py"] if phase == "effects" else []),
            "--confcutdir=" + base,
            "--require-qualified-storage",
            "-p",
            "no:cacheprovider",
        )
    finally:
        # Keep failed assertions as well as passes before fresh_home removes
        # its temporary phase files. Never infer a pass from a missing report.
        if evidence:
            reports = list(Path(env["DEEPTUTOR_HOME"]).glob("pytest-*.xml"))
            if len(reports) == 1:
                shutil.copyfile(reports[0], evidence / "pytest.xml")
    if phase == "effects-process":
        print(
            "effects-process: Windows kernel-job/native process evidence executed"
            if os.name == "nt"
            else "effects-process: native process-group evidence executed",
            flush=True,
        )
        print(
            "effects-process: NOT RUN: stronger Linux hostile-worker OS isolation; hardware power-loss/restore",
            flush=True,
        )


def qualified_interpreter(path):
    if os.name == "nt":
        return path.resolve(strict=True)
    # A virtual environment's bin/python is a symlink to its base interpreter.
    # Following it would lose the environment's site-packages: keep the
    # existence check but never dereference the link.
    interpreter = Path(os.path.abspath(path))
    if not interpreter.is_file():
        raise FileNotFoundError(interpreter)
    return interpreter


def windows_fixture_browser(env):
    if os.name != "nt":
        raise RuntimeError("The N8 AppContainer phase requires Windows 11 x64")
    image = Path(env["LOCALAPPDATA"]) / (
        "ms-playwright/chromium_headless_shell-1200/chrome-headless-shell-win64/chrome-headless-shell.exe"
    )
    return str(image.resolve(strict=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--phase",
        choices=[
            "model",
            "storage",
            "http",
            "contracts",
            "browser",
            "companion-browser",
            "study-review-browser",
            "learning-offers-browser",
            "offer-review-browser",
            "native-check-browser",
            "canonical-study-review-browser",
            "research-connection-browser",
            "history-search-browser",
            "handoff-browser",
            "accounting-browser",
            *HANDOFF_PHASES,
            "handoff",
            *ACCOUNTING_PHASES,
            *EFFECTS_PHASES,
            "effects-browser",
            "u2-browser",
            "n6-browser",
            "n7-browser",
            "n8-native",
            "n8-browser",
            "n8-handoff-browser",
            "continuity-browser",
        ],
        required=True,
    )
    p.add_argument("--qualified-python", type=Path, default=Path(sys.executable))
    p.add_argument(
        "--packaged-runtime",
        type=Path,
        help="Run the packaged browser proof against this existing standalone directory",
    )
    p.add_argument("--check", action="store_true")
    p.add_argument(
        "--companion-dev",
        action="store_true",
        help="Use Next development mode instead of the packaged companion or study-review runtime",
    )
    packaged_phases = ("effects-browser", "u2-browser", "n6-browser", "continuity-browser")
    p.add_argument(
        "--packaged-browser",
        action="store_true",
        help="Use the packaged frontend in " + ", ".join(packaged_phases),
    )
    a = p.parse_args()
    if a.check and a.phase != "contracts":
        p.error("--check applies to the contracts phase")
    if a.companion_dev and a.phase not in ("companion-browser", "study-review-browser"):
        p.error("--companion-dev applies to companion-browser and study-review-browser")
    if a.packaged_browser and a.phase not in packaged_phases:
        p.error("--packaged-browser applies to " + ", ".join(packaged_phases))
    if a.packaged_runtime and not (
        a.packaged_browser or a.phase in ("n8-handoff-browser", "research-connection-browser")
    ):
        p.error("--packaged-runtime requires a packaged browser phase")
    python = qualified_interpreter(a.qualified_python)
    if a.phase.startswith("n8-") and os.name != "nt":
        # The closed worksheet runs only in the Windows AppContainer sandbox;
        # the Linux route is the separate KVM guest qualification.
        print(
            f"{a.phase}: NOT RUN: the N8 AppContainer worksheet requires Windows 11 x64 (host {sys.platform})",
            flush=True,
        )
        raise SystemExit(2)
    if a.phase == "handoff" or a.phase in HANDOFF_PHASES:
        # `handoff` runs every Slice 2 group in order, each in its own fresh home.
        for phase in HANDOFF_PHASES if a.phase == "handoff" else (a.phase,):
            with fresh_home() as home:
                print("Phase", phase, flush=True)
                handoff(phase, python, environment(home))
        return
    if a.phase in ACCOUNTING_PHASES:
        with fresh_home() as home:
            print("Phase", a.phase, flush=True)
            accounting(a.phase, python, environment(home))
        return
    if a.phase in EFFECTS_PHASES:
        with fresh_home() as home:
            print("Phase", a.phase, flush=True)
            effects(a.phase, python, environment(home))
        return
    with fresh_home() as home:
        env = environment(home)
        if a.packaged_runtime:
            env["AVEN_TEST_PACKAGED_RUNTIME"] = str(a.packaged_runtime.resolve(strict=True))
        if a.phase.startswith("n8-"):
            env["N8_TEST_CHROMIUM"] = windows_fixture_browser(env)
        if a.phase in (
            "storage",
            "http",
            "browser",
            "companion-browser",
            "study-review-browser",
            "learning-offers-browser",
            "offer-review-browser",
            "native-check-browser",
            "canonical-study-review-browser",
            "research-connection-browser",
            "history-search-browser",
            "handoff-browser",
            "accounting-browser",
            "effects-browser",
            "u2-browser",
            "n6-browser",
            "n7-browser",
            "n8-native",
            "n8-browser",
            "n8-handoff-browser",
            "continuity-browser",
        ):
            preflight(python, env)
        base = "tests/responsibility/"
        if a.phase == "model":
            tests(
                python,
                env,
                base + "test_lifecycle.py",
                base + "test_runtime_profile.py",
                "--confcutdir=" + base,
                "-k",
                "not fresh_marker_cannot_reuse_consumed_authority and not real_profile_after_write_expiry",
            )
            tests(
                python,
                env,
                "tests/architecture/test_import_boundaries.py",
                "--confcutdir=tests/architecture",
            )
        elif a.phase in ("storage", "http"):
            names = (
                ["ledger", "owner", "access", "runtime_profile"]
                if a.phase == "storage"
                else ["http", "stream", "integration"]
            )
            tests(
                python,
                env,
                *(base + "test_" + n + ".py" for n in names),
                "--confcutdir=" + base,
                "--require-qualified-storage",
            )
        elif a.phase == "contracts":
            contracts(python, env, a.check)
        elif a.phase == "handoff-browser":
            if not sys.platform.startswith("linux"):
                # SIGKILL of a process group is Linux evidence; never a pass elsewhere.
                print(
                    f"handoff-browser: NOT RUN: kill evidence requires Linux (host {sys.platform})",
                    flush=True,
                )
                raise SystemExit(2)
            browser(python, env, home, handoff=True)
        elif a.phase == "accounting-browser":
            if not sys.platform.startswith("linux"):
                # SIGKILL of a process group is Linux evidence; never a pass elsewhere.
                print(
                    f"accounting-browser: NOT RUN: kill evidence requires Linux (host {sys.platform})",
                    flush=True,
                )
                raise SystemExit(2)
            browser(python, env, home, handoff=True, accounting=True)
        elif a.phase == "effects-browser":
            browser(
                python,
                env,
                home,
                handoff=True,
                accounting=True,
                effects=True,
                packaged_browser=a.packaged_browser,
            )
        elif a.phase == "u2-browser":
            browser(python, env, home, u2=True, packaged_browser=a.packaged_browser)
        elif a.phase == "n6-browser":
            browser(python, env, home, n6=True, packaged_browser=a.packaged_browser)
        elif a.phase == "n7-browser":
            browser(python, env, home, n7=True)
        elif a.phase == "n8-native":
            tests(
                python,
                env,
                *(base + "test_computer_" + name + ".py" for name in ("sandbox", "store", "http")),
                "--confcutdir=" + base,
                "--require-qualified-storage",
            )
        elif a.phase == "n8-handoff-browser":
            env["N8_TEST_SESSION_CONTROL"] = "1"
            browser(python, env, home, n8=True, packaged_browser=True)
        elif a.phase == "n8-browser":
            browser(python, env, home, n8=True)
        elif a.phase == "continuity-browser":
            browser(python, env, home, continuity=True, packaged_browser=a.packaged_browser)
        elif a.phase == "study-review-browser":
            browser(
                python, env, home, companion=True, study_review=True, companion_dev=a.companion_dev
            )
        elif a.phase == "learning-offers-browser":
            browser(python, env, home, companion=True, learning_offers=True)
        elif a.phase == "offer-review-browser":
            browser(python, env, home, companion=True, offer_review=True)
        elif a.phase == "native-check-browser":
            browser(python, env, home, companion=True, offer_review=True, native_check=True)
        elif a.phase == "canonical-study-review-browser":
            browser(
                python,
                env,
                home,
                companion=True,
                offer_review=True,
                native_check=True,
                canonical_review=True,
            )
        elif a.phase == "research-connection-browser":
            browser(python, env, home, companion=True, research_connection=True)
        elif a.phase == "history-search-browser":
            browser(python, env, home, companion=True, history_search=True)
        else:
            browser(
                python, env, home, a.phase == "companion-browser", companion_dev=a.companion_dev
            )


if __name__ == "__main__":
    main()
