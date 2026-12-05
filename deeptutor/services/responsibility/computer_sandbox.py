"""Windows lowbox and job boundary for the closed computer fixture.

No host paths, command lines or environment variables come from the native API.
Only the trusted supervisor can instantiate this module's launch interface.
"""

from contextlib import ExitStack, contextmanager
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import shutil
import stat
from subprocess import list2cmdline
import time
from uuid import UUID

if os.name == "nt":
    import msvcrt

    try:
        import pywintypes
        import win32api
        import win32con
        import win32job
        import win32security
    except ImportError:
        win32job = None


def supported():
    return os.name == "nt" and win32job is not None


class SandboxError(RuntimeError):
    pass


class _StartupInfo(C.Structure):
    _fields_ = [
        ("size", W.DWORD),
        ("reserved", W.LPWSTR),
        ("desktop", W.LPWSTR),
        ("title", W.LPWSTR),
        ("x", W.DWORD),
        ("y", W.DWORD),
        ("width", W.DWORD),
        ("height", W.DWORD),
        ("x_chars", W.DWORD),
        ("y_chars", W.DWORD),
        ("fill", W.DWORD),
        ("flags", W.DWORD),
        ("show", W.WORD),
        ("reserved_size", W.WORD),
        ("reserved_bytes", C.c_void_p),
        ("stdin", W.HANDLE),
        ("stdout", W.HANDLE),
        ("stderr", W.HANDLE),
    ]


class _StartupInfoEx(C.Structure):
    _fields_ = [("basic", _StartupInfo), ("attributes", C.c_void_p)]


class _ProcessInfo(C.Structure):
    _fields_ = [("process", W.HANDLE), ("thread", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]


class _SecurityCapabilities(C.Structure):
    _fields_ = [
        ("sid", C.c_void_p),
        ("capabilities", C.c_void_p),
        ("count", W.DWORD),
        ("reserved", W.DWORD),
    ]


def _call(dll, name, restype, argtypes):
    function = getattr(C.WinDLL(dll, use_last_error=True), name)
    function.restype, function.argtypes = restype, argtypes
    return function


def _kernel(name, restype, *argtypes):
    return _call("kernel32", name, restype, argtypes)


def _checked(value):
    if not value:
        raise C.WinError(C.get_last_error())
    return value


def native_amd64():
    process_machine, native_machine = W.USHORT(), W.USHORT()
    current_process = _kernel("GetCurrentProcess", W.HANDLE)()
    inspect_process = _kernel(
        "IsWow64Process2", W.BOOL, W.HANDLE, C.POINTER(W.USHORT), C.POINTER(W.USHORT)
    )
    _checked(inspect_process(current_process, C.byref(process_machine), C.byref(native_machine)))
    return process_machine.value == 0 and native_machine.value == 0x8664


def ordinary_directory(path):
    path = Path(path).absolute()
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise SandboxError("workspace_not_ordinary")
    return path


def grant_read(path):
    """Grant AppContainers RX on a dedicated copy of trusted runtime files."""
    _restrict_path(ordinary_directory(path), "S-1-15-2-1", 0x1200A9)


def _restrict_path(path, package, package_rights, *, low_integrity=False):
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        user, _ = win32security.GetTokenInformation(token, win32security.TokenUser)
    finally:
        token.Close()
    rights = win32security.ACL()
    inherits = win32security.OBJECT_INHERIT_ACE | win32security.CONTAINER_INHERIT_ACE
    rights.AddAccessAllowedAceEx(
        win32security.ACL_REVISION, inherits, 0x1F01FF, user
    )  # FILE_ALL_ACCESS
    rights.AddAccessAllowedAceEx(
        win32security.ACL_REVISION,
        inherits,
        package_rights,
        win32security.ConvertStringSidToSid(package),
    )
    flags = (
        win32security.DACL_SECURITY_INFORMATION | win32security.PROTECTED_DACL_SECURITY_INFORMATION
    )
    label = None
    if low_integrity:
        low = win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
            "S:(ML;OICI;NW;;;LW)",
            win32security.SDDL_REVISION_1,
        )
        label = low.GetSecurityDescriptorSacl()
        flags |= 0x10  # LABEL_SECURITY_INFORMATION
    win32security.SetNamedSecurityInfo(
        str(path), win32security.SE_FILE_OBJECT, flags, None, None, rights, label
    )


def lock_image_entry(path, *, directory):
    # Share read and execution. Existing or new write/delete handles conflict.
    import win32file

    return win32file.CreateFile(
        str(path),
        0x80000000,
        1,
        None,
        3,
        0x00200000 | (0x02000000 if directory else 0),
        None,  # OPEN_REPARSE_POINT | BACKUP_SEMANTICS
    )


def _name(job_id):
    if type(job_id) is not UUID or job_id.version != 4:
        raise SandboxError("bad_job_identity")
    return "Aven.N8." + job_id.hex


def _job_name(profile_name):
    # Global object namespace covers service restart in another logon session.
    return "Global\\" + profile_name


def _create_profile(name):
    output = C.c_void_p()
    create = _call(
        "userenv",
        "CreateAppContainerProfile",
        W.LONG,
        (W.LPCWSTR, W.LPCWSTR, W.LPCWSTR, C.c_void_p, W.DWORD, C.POINTER(C.c_void_p)),
    )
    status = create(name, name, "AVEN closed evaluation", None, 0, C.byref(output)) & 0xFFFFFFFF
    if status == 0x800700B7:  # HRESULT_FROM_WIN32(ERROR_ALREADY_EXISTS)
        raise SandboxError("job_identity_conflict")
    if status != 0:
        raise SandboxError("profile_create_failed")
    return output


def _delete_profile(name):
    delete = _call("userenv", "DeleteAppContainerProfile", W.LONG, (W.LPCWSTR,))
    if delete(name) & 0xFFFFFFFF not in (0, 0x80070002, 0x80070490):
        raise SandboxError("profile_cleanup_unconfirmed")


def _sid_text(sid):
    string = W.LPWSTR()
    convert = _call("advapi32", "ConvertSidToStringSidW", W.BOOL, (C.c_void_p, C.POINTER(W.LPWSTR)))
    _checked(convert(sid, C.byref(string)))
    try:
        return string.value
    finally:
        _kernel("LocalFree", W.HLOCAL, W.HLOCAL)(C.cast(string, W.HLOCAL))


@contextmanager
def _attributes(*entries):
    size = C.c_size_t()
    init = _kernel(
        "InitializeProcThreadAttributeList",
        W.BOOL,
        C.c_void_p,
        W.DWORD,
        W.DWORD,
        C.POINTER(C.c_size_t),
    )
    init(None, len(entries), 0, C.byref(size))
    buffer = C.create_string_buffer(size.value)
    _checked(init(buffer, len(entries), 0, C.byref(size)))
    try:
        update = _kernel(
            "UpdateProcThreadAttribute",
            W.BOOL,
            C.c_void_p,
            W.DWORD,
            C.c_size_t,
            C.c_void_p,
            C.c_size_t,
            C.c_void_p,
            C.c_void_p,
        )
        for number, value in entries:
            _checked(update(buffer, 0, number, C.byref(value), C.sizeof(value), None, None))
        yield C.cast(buffer, C.c_void_p)
    finally:
        _kernel("DeleteProcThreadAttributeList", None, C.c_void_p)(buffer)


def _verify_token(process, expected_sid):
    token = W.HANDLE()
    open_token = _call(
        "advapi32", "OpenProcessToken", W.BOOL, (W.HANDLE, W.DWORD, C.POINTER(W.HANDLE))
    )
    _checked(open_token(process, 0x0008, C.byref(token)))  # TOKEN_QUERY
    try:
        get = _call(
            "advapi32",
            "GetTokenInformation",
            W.BOOL,
            (W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)),
        )

        def info(kind):
            size = W.DWORD()
            get(token, kind, None, 0, C.byref(size))
            buffer = C.create_string_buffer(size.value)
            _checked(get(token, kind, buffer, size, C.byref(size)))
            return buffer

        actual = info(31)  # TokenAppContainerSid
        if (
            W.DWORD.from_buffer(info(29)).value != 1  # TokenIsAppContainer
            or W.DWORD.from_buffer(info(30)).value != 0  # TokenCapabilities / GroupCount
            or _sid_text(C.c_void_p.from_buffer(actual)) != _sid_text(expected_sid)
        ):
            raise SandboxError("unexpected_process_token")
    finally:
        _kernel("CloseHandle", W.BOOL, W.HANDLE)(token)


def _launch(executable, args, cwd, stdin, stdout, stderr, sid, job, *, cdp, permit):
    handles = (W.HANDLE * 3)(*(msvcrt.get_osfhandle(fd) for fd in (stdin, stdout, stderr)))
    # Only these stdio handles cross the boundary. The job handle is deliberately
    # absent so the kernel kills the tree if this supervisor dies.
    for fd in (stdin, stdout, stderr):
        os.set_inheritable(fd, True)
    root = os.environ["SystemRoot"]
    env = {
        "SystemRoot": root,
        "WINDIR": root,
        "PATH": str(Path(root) / "System32"),
        "TEMP": str(cwd),
        "TMP": str(cwd),
        "USERPROFILE": str(cwd),
        "LOCALAPPDATA": str(cwd),
        "APPDATA": str(cwd),
    }
    block = C.create_unicode_buffer(
        "".join(f"{k}={env[k]}\0" for k in sorted(env, key=str.upper)) + "\0"
    )
    info = _ProcessInfo()
    if cdp:
        args = [
            *args,
            "--remote-debugging-pipe",
            f"--remote-debugging-io-pipes={handles[0]},{handles[1]}",
        ]
    command = C.create_unicode_buffer(list2cmdline([str(executable), *args]))
    create = _kernel(
        "CreateProcessW",
        W.BOOL,
        W.LPCWSTR,
        W.LPWSTR,
        C.c_void_p,
        C.c_void_p,
        W.BOOL,
        W.DWORD,
        C.c_void_p,
        W.LPCWSTR,
        C.POINTER(_StartupInfoEx),
        C.POINTER(_ProcessInfo),
    )
    with _attributes(
        (0x00020002, handles),  # PROC_THREAD_ATTRIBUTE_HANDLE_LIST
        (0x00020009, _SecurityCapabilities(sid, None, 0, 0)),
        (0x0002000D, (W.HANDLE * 1)(int(job))),  # JOB_LIST, applied at creation
    ) as attributes:
        startup = _StartupInfoEx(
            _StartupInfo(
                size=C.sizeof(_StartupInfoEx),
                flags=0x100,
                stdin=handles[0],
                stdout=handles[1],
                stderr=handles[2],
            ),
            attributes,
        )
        flags = 0x80000 | 0x400 | 0x4 | 0x08000000  # extended, Unicode, suspended, no window
        _checked(
            create(
                str(executable),
                command,
                None,
                None,
                True,
                flags,
                block,
                str(cwd),
                C.byref(startup),
                C.byref(info),
            )
        )
    close = _kernel("CloseHandle", W.BOOL, W.HANDLE)
    try:
        _verify_token(info.process, sid)
        with permit():
            if _kernel("ResumeThread", W.DWORD, W.HANDLE)(info.thread) != 1:
                raise SandboxError("resume_failed")
    finally:
        close(info.thread)
        close(info.process)


def _active(handle):
    return win32job.QueryInformationJobObject(handle, win32job.JobObjectBasicAccountingInformation)[
        "ActiveProcesses"
    ]


def _stop_job(handle):
    if not _active(handle):
        return
    win32job.TerminateJobObject(handle, 1)
    deadline = time.monotonic() + 2
    while _active(handle):
        if time.monotonic() >= deadline:
            raise SandboxError("process_stop_unconfirmed")
        time.sleep(0.01)


def _reap_scratch(scratch, name):
    deadline = time.monotonic() + 4
    try:
        ordinary_directory(scratch.parent)
        while True:
            try:
                directory = ordinary_directory(scratch)
            except FileNotFoundError:
                # Only a missing path qualifies as absent. A denied inspection retains the reservation.
                break
            try:
                shutil.rmtree(directory)
            except OSError as exc:
                # Job accounting may already be zero while Windows closes the
                # last filesystem references during process rundown.
                if getattr(exc, "winerror", None) != 32 or time.monotonic() >= deadline:
                    raise
                time.sleep(0.025)
    except (OSError, SandboxError) as exc:
        raise SandboxError("scratch_cleanup_unconfirmed") from exc
    if name is not None:
        try:
            _delete_profile(name)
        except (OSError, SandboxError) as exc:
            raise SandboxError("profile_cleanup_unconfirmed") from exc


def recover_job(scratch, job_id):
    """Stop a previously reserved job; absence of the named object is evidence
    only for this atomic-attach, no-breakaway, kill-on-last-handle backend.
    """
    name = _name(job_id)
    try:
        handle = win32job.OpenJobObject(0x000C, False, _job_name(name))  # QUERY | TERMINATE
    except pywintypes.error as exc:
        if exc.winerror != 2:  # ERROR_FILE_NOT_FOUND
            raise SandboxError("process_stop_unconfirmed") from exc
    else:
        try:
            try:
                _stop_job(handle)
            finally:
                handle.Close()
        except (OSError, SandboxError, pywintypes.error) as exc:
            raise SandboxError("process_stop_unconfirmed") from exc
    _reap_scratch(scratch, name)


class SandboxJob:
    def __init__(self, scratch, job_id):
        self.name = _name(job_id)
        self.scratch = scratch
        self.handle = None
        self.input = None
        self.output = None
        self.buffer = bytearray()
        self.started = False
        self.scratch_created = False
        self.profile_created = False
        self.conflict = False

    def launch(self, executable, args, payload, *, cdp=False, permit=None):
        from contextlib import nullcontext

        if self.started or len(payload) > 2048:
            raise SandboxError("invalid_launch")
        self.started = True
        ordinary_directory(self.scratch.parent)
        try:
            self.scratch.mkdir()
        except FileExistsError:
            self.conflict = True
            raise
        self.scratch_created = True
        create_job = _kernel("CreateJobObjectW", W.HANDLE, C.c_void_p, W.LPCWSTR)
        raw = _checked(create_job(None, _job_name(self.name)))
        if C.get_last_error() == 183:
            _kernel("CloseHandle", W.BOOL, W.HANDLE)(raw)
            self.conflict = True
            raise SandboxError("job_already_exists")
        self.handle = pywintypes.HANDLE(raw)
        limits = win32job.QueryInformationJobObject(
            self.handle, win32job.JobObjectExtendedLimitInformation
        )
        limits["BasicLimitInformation"]["LimitFlags"] = (
            0x2000 | 0x200 | 0x8
        )  # kill on close, job memory, process count
        limits["BasicLimitInformation"]["ActiveProcessLimit"] = 12
        limits["JobMemoryLimit"] = 768 * (1 << 20)
        win32job.SetInformationJobObject(
            self.handle, win32job.JobObjectExtendedLimitInformation, limits
        )
        try:
            sid = _create_profile(self.name)
        except SandboxError as exc:
            self.conflict = str(exc) == "job_identity_conflict"
            raise
        self.profile_created = True
        try:
            _restrict_path(self.scratch, _sid_text(sid), 0x1301BF, low_integrity=True)
            with ExitStack() as stack:
                read_input, write_input = os.pipe()
                stack.callback(os.close, read_input)
                self.input = write_input
                # Anonymous pipes are implemented as named pipes. Set the
                # host's write handle to PIPE_NOWAIT so no child can hold G
                # waiting for its buffer to drain.
                mode = W.DWORD(1)
                set_mode = _kernel(
                    "SetNamedPipeHandleState",
                    W.BOOL,
                    W.HANDLE,
                    C.POINTER(W.DWORD),
                    C.c_void_p,
                    C.c_void_p,
                )
                _checked(set_mode(msvcrt.get_osfhandle(write_input), C.byref(mode), None, None))
                read_output, write_output = os.pipe()
                stack.callback(os.close, write_output)
                self.output = read_output
                stderr = os.open(os.devnull, os.O_WRONLY)
                stack.callback(os.close, stderr)
                _launch(
                    executable,
                    args,
                    self.scratch,
                    read_input,
                    write_output,
                    stderr,
                    sid,
                    self.handle,
                    cdp=cdp,
                    permit=permit or nullcontext,
                )
                if payload:
                    self.write(payload)
                if not cdp:
                    os.close(self.input)
                    self.input = None
        finally:
            _call("advapi32", "FreeSid", C.c_void_p, (C.c_void_p,))(sid)

    def active_processes(self):
        return _active(self.handle)

    def write(self, payload):
        if len(payload) > 2048 or os.write(self.input, payload) != len(payload):
            raise SandboxError("assignment_incomplete")

    def read_line(self, *, timeout, limit, delimiter=b"\n", cancelled=lambda: False):
        peek = _kernel(
            "PeekNamedPipe",
            W.BOOL,
            W.HANDLE,
            C.c_void_p,
            W.DWORD,
            C.c_void_p,
            C.POINTER(W.DWORD),
            C.c_void_p,
        )
        count = W.DWORD()
        handle = msvcrt.get_osfhandle(self.output)
        data = self.buffer
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and len(data) <= limit:
            if cancelled():
                raise SandboxError("fenced")
            end = data.find(delimiter)
            if end >= 0:
                result = bytes(data[: end + 1])
                del data[: end + 1]
                return result
            _checked(peek(handle, None, 0, None, C.byref(count), None))
            if not count.value:
                time.sleep(0.01)
                continue
            data.extend(os.read(self.output, min(limit + 1 - len(data), count.value)))
        raise SandboxError("bounded_result_unavailable")

    def terminate(self):
        if self.handle is not None:
            _stop_job(self.handle)
            self.handle.Close()
            self.handle = None
        if self.output is not None:
            os.close(self.output)
            self.output = None
        if self.input is not None:
            os.close(self.input)
            self.input = None

    def clean(self):
        if self.conflict:
            raise SandboxError("job_identity_conflict")
        if self.scratch_created:
            _reap_scratch(self.scratch, self.name if self.profile_created else None)

    def stop(self):
        try:
            self.terminate()
        except (OSError, SandboxError, pywintypes.error) as exc:
            raise SandboxError("process_stop_unconfirmed") from exc
        self.clean()
