"""Owned, fail-closed audit guard for local owner-mediated workers.

Denies storage, write opens, outside-root reads/listings, filesystem mutations,
non-listener sockets/name lookups, process/exec/fork and ctypes audit events.
This is an audit boundary, not a claim of hostile-worker OS containment.
"""

from __future__ import annotations

import os
import sys

_DENIED = {
    "sqlite3.connect",
    "subprocess.Popen",
    "os.system",
    "os.exec",
    "os.posix_spawn",
    "os.spawn",
    "os.fork",
    "os.forkpty",
    "os.startfile",
    "ctypes.dlopen",
    "socket.bind",
    "socket.gethostbyname",
    "socket.gethostbyaddr",
    "socket.getnameinfo",
    "os.remove",
    "os.rename",
    "os.link",
    "os.symlink",
    "os.truncate",
    "os.chmod",
    "os.chown",
    "os.chflags",
    "os.lchflags",
    "os.utime",
    "os.mkdir",
    "os.rmdir",
    "os.setxattr",
    "os.removexattr",
    "shutil.rmtree",
    "shutil.move",
    "shutil.copyfile",
    "shutil.copymode",
    "shutil.copystat",
    "shutil.copytree",
    "shutil.chown",
    "shutil.make_archive",
    "shutil.unpack_archive",
}
_WRITE = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
SANITIZED_ENV = frozenset(
    {
        "SYSTEMROOT",
        "WINDIR",
        "SYSTEMDRIVE",
        "COMSPEC",
        "PATH",
        "PATHEXT",
        "TEMP",
        "TMP",
        "PROCESSOR_ARCHITECTURE",
        "PROCESSOR_IDENTIFIER",
        "PROCESSOR_LEVEL",
        "PROCESSOR_REVISION",
        "NUMBER_OF_PROCESSORS",
        "OS",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "TZ",
        "PYTHONPATH",
        "PYTHONUNBUFFERED",
        "PYTHONDONTWRITEBYTECODE",
        "AVEN_WORKER_ID",
        "AVEN_WORKER_SECRET",
        "AVEN_LISTENER_PORT",
    }
)


def install(listener_port, allowed_roots, *, log_prefix="aven-effects-worker-guard"):
    if type(listener_port) is not int or not 1024 <= listener_port <= 65535:
        raise ValueError("invalid listener port")
    roots = tuple(os.path.normcase(os.path.realpath(str(root))) for root in allowed_roots)

    def within(path):
        resolved = os.path.normcase(os.path.realpath(os.fsdecode(path)))
        return any(
            resolved == root or resolved.startswith(root.rstrip(os.sep) + os.sep) for root in roots
        )

    def deny(reason):
        try:
            sys.stderr.write(log_prefix + ": denied " + reason + "\n")
            sys.stderr.flush()
        finally:
            os._exit(70)

    def hook(event, args):
        try:
            if event in _DENIED:
                deny(event)
            if event in {"os.listdir", "os.scandir"}:
                path = args[0] if args and args[0] is not None else "."
                if not isinstance(path, int) and not within(path):
                    deny("directory read")
            elif event == "open":
                path, mode, flags = args
                if isinstance(path, int):
                    return
                writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                    isinstance(flags, int) and flags & _WRITE
                )
                if writing or not within(path):
                    deny("file write" if writing else "file read")
            elif event in {"socket.connect", "socket.sendto"}:
                address = args[1]
                if (
                    not isinstance(address, tuple)
                    or len(address) < 2
                    or address[:2] != ("127.0.0.1", listener_port)
                ):
                    deny("socket address")
            elif event == "socket.getaddrinfo":
                host, port = args[:2]
                host = host.decode("ascii", "replace") if isinstance(host, bytes) else host
                if host != "127.0.0.1" or str(port) != str(listener_port):
                    deny("name lookup")
        except Exception:
            deny("guard failure")

    sys.addaudithook(hook)
