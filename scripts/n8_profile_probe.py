"""Exercise real profile custody across fresh, no-network Windows jobs.

Operator-only qualification using a new synthetic profile. AVEN does not use
this probe for production handback or expose its pipe or filesystem paths.
"""

from contextlib import contextmanager
import ctypes as C
from ctypes import wintypes as W
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import stat
from uuid import uuid4

from deeptutor.services.responsibility.computer_browser import _FLAGS, _Pipe
from deeptutor.services.responsibility.computer_sandbox import (
    SandboxError,
    SandboxJob,
    _call,
    _restrict_path,
    _sid_text,
    grant_read,
    lock_image_entry,
    ordinary_directory,
)
from scripts.n8_readonly_probe import (
    CleanupUnconfirmed,
    ProbeError,
    _permit,
    close_browser,
    staged_browser,
    stop_job,
)

PROFILE_BYTES = 32 * 1024 * 1024
PROFILE_ENTRIES = 2048
MARKER = "aven-profile-custody"
REPORT = b"Reading room: Scenario C\nWindow: morning\n"
NODE_DIGEST = "58e74bf02fc5bbacc41dcb8bef089961cd5bddd37830b87784e4fc624d145d1f"


def check_profile(profile):
    try:
        root = ordinary_directory(profile)
        return _scan_profile(root)
    except (OSError, SandboxError) as exc:
        raise CleanupUnconfirmed("profile scan unconfirmed") from exc


def _scan_profile(root):
    directories = [root]
    paths = [root]
    entries = size = 0
    while directories:
        with os.scandir(directories.pop()) as listing:
            for entry in listing:
                path = Path(entry.path)
                # DirEntry.stat can omit st_nlink on Windows.
                info = path.lstat()
                entries += 1
                if entries > PROFILE_ENTRIES:
                    raise CleanupUnconfirmed("profile entry limit exceeded")
                if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                    raise CleanupUnconfirmed("unsafe profile entry")
                paths.append(path)
                if stat.S_ISDIR(info.st_mode):
                    directories.append(path)
                elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    raise CleanupUnconfirmed("unsafe profile entry")
                else:
                    size += info.st_size
                    if size > PROFILE_BYTES:
                        raise CleanupUnconfirmed("profile size limit exceeded")
    return paths


def _verify_profile_acl(paths, package):
    import win32api
    import win32security

    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), 0x0008)
    try:
        user, _ = win32security.GetTokenInformation(token, win32security.TokenUser)
    finally:
        token.Close()
    expected = {win32security.ConvertSidToStringSid(user), package}
    for path in paths:
        descriptor = win32security.GetNamedSecurityInfo(
            str(path),
            win32security.SE_FILE_OBJECT,
            win32security.DACL_SECURITY_INFORMATION,
        )
        acl = descriptor.GetSecurityDescriptorDacl()
        if acl is None:
            raise CleanupUnconfirmed("profile has no discretionary ACL")
        grants = set()
        for number in range(acl.GetAceCount()):
            kind, _, sid = acl.GetAce(number)
            if kind[0] != win32security.ACCESS_ALLOWED_ACE_TYPE:
                raise CleanupUnconfirmed("unexpected profile ACL entry")
            grants.add(win32security.ConvertSidToStringSid(sid))
        if grants != expected:
            raise CleanupUnconfirmed("profile ACL does not bind the current holder")


def _transfer_profile(profile, package):
    # The supervisor invokes this only in the permit for a suspended new
    # process, after the previous SandboxJob.stop() returned successfully.
    paths = check_profile(profile)
    sid = C.c_void_p()
    derive = _call(
        "userenv",
        "DeriveAppContainerSidFromAppContainerName",
        W.LONG,
        (W.LPCWSTR, C.POINTER(C.c_void_p)),
    )
    if derive(package, C.byref(sid)) != 0:
        raise ProbeError("unable to resolve the new job's package SID")
    try:
        current = _sid_text(sid)
        _restrict_path(profile, current, 0x1301BF, low_integrity=True)
        _verify_profile_acl(paths, current)
    finally:
        _call("advapi32", "FreeSid", C.c_void_p, (C.c_void_p,))(sid)


@contextmanager
def _browser_holder(executable, root, profile):
    identity = uuid4()
    job = SandboxJob(root / identity.hex, identity)

    @contextmanager
    def permit():
        _transfer_profile(profile, job.name)
        yield

    try:
        job.launch(
            executable, [*_FLAGS, "--user-data-dir=" + str(profile)], b"", cdp=True, permit=permit
        )
        pipe = _Pipe(job, _permit, lambda: False)
        pipe.open()
        yield pipe, str(identity)
        close_browser(job)
    finally:
        stop_job(job)


def _terminal_read(root, profile, report):
    """An isolated fixed terminal workload imports and reads just the report bytes."""
    installation = Path(os.environ["ProgramFiles"]) / "nodejs/node.exe"
    runtime = root / "terminal"
    runtime.mkdir()
    node = Path(shutil.copyfile(installation, runtime / "node.exe"))
    grant_read(runtime)
    pin = lock_image_entry(node, directory=False)
    try:
        with node.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != NODE_DIGEST:
                raise ProbeError("installed Node image does not match qualification")
        _read_terminal_report(root, profile, report, node)
    finally:
        pin.Close()


def _read_terminal_report(root, profile, report, node):
    # Chromium creates this file inside the retained profile. The new
    # AppContainer is deliberately absent from its grant.
    protected = profile / "Default" / "Network" / "Cookies"
    if not protected.is_file():
        raise ProbeError("Chromium profile did not create its state file")
    identity = uuid4()
    job = SandboxJob(root / identity.hex, identity)
    try:
        job.launch(
            node,
            [
                "-e",
                """
            const fs = require('node:fs');
            try {
                fs.openSync(process.argv[1], 'r');
                throw new Error('foreign profile was readable');
            } catch (error) {
                if (!['EPERM', 'EACCES'].includes(error.code)) throw error;
            }
            fs.writeFileSync('report.txt', fs.readFileSync(0), {flag: 'wx'});
            process.stdout.write(JSON.stringify({
                body: fs.readFileSync('report.txt', 'utf8'),
                foreign_profile_file_read_denied: true
            }) + '\\n');
        """,
                str(protected),
            ],
            report,
        )
        result = json.loads(job.read_line(timeout=8, limit=512))
        if result != {"body": report.decode("ascii"), "foreign_profile_file_read_denied": True}:
            raise ProbeError("terminal observation mismatch")
    finally:
        stop_job(job)


def profile_probe(executable, root):
    profile = root / "profile"
    profile.mkdir()
    first = uuid4().hex
    second = uuid4().hex
    key = json.dumps(MARKER)
    with _browser_holder(executable, root, profile) as (pipe, first_job):
        pipe.fill("Scenario C", "morning")
        report = pipe.generate("Scenario C", "morning")
        pipe.evaluate(f"localStorage.setItem({key}, {json.dumps(first)})")
    if report != REPORT:
        raise ProbeError("unexpected browser report")
    check_profile(profile)
    _terminal_read(root, profile, report)
    with _browser_holder(executable, root, profile) as (pipe, owner_job):
        if pipe.evaluate(f"localStorage.getItem({key})") != first:
            raise ProbeError("owner did not observe the retained agent profile")
        observed_file = pipe.evaluate(
            "(async()=>{const dir=await navigator.storage.getDirectory();"
            "const file=await (await dir.getFileHandle('reading-report.txt')).getFile();"
            "return file.size<=160?await file.text():null})()"
        )
        if observed_file != REPORT.decode("ascii"):
            raise ProbeError("profile did not retain the browser file across stop")
        pipe.evaluate(f"localStorage.setItem({key}, {json.dumps(second)})")
    with _browser_holder(executable, root, profile) as (pipe, handback_job):
        if pipe.evaluate(f"localStorage.getItem({key})") != second:
            raise ProbeError("fresh agent job did not observe the owner profile")
    if len({first_job, owner_job, handback_job}) != 3:
        raise ProbeError("a browser holder identity was reused")
    check_profile(profile)
    return {
        "profile_continuity": True,
        "fresh_browser_jobs": 3,
        "foreign_profile_file_read_denied": True,
        "terminal_report_sha256": sha256(report).hexdigest(),
    }


def main():
    with staged_browser() as (root, executable):
        observation = profile_probe(executable, root)
    print(json.dumps({**observation, "cleanup_confirmed": True}))


if __name__ == "__main__":
    main()
