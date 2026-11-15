"""Audit-hook guard: deny by allowlist, exit 70 on any storage, network or process effect.

Installed by `__main__` before any other import. The hook cannot be removed
for the life of the process.
"""

from __future__ import annotations

import os
import sys

EXIT_CODE = 70
_DENIED_EVENTS = {
    "sqlite3.connect": "sqlite3.connect",
    "subprocess.Popen": "subprocess",
    "os.system": "os.system",
    "os.exec": "os.exec",
    "os.posix_spawn": "os.posix_spawn",
    "os.spawn": "os.spawn",
    "os.fork": "os.fork",
    "os.forkpty": "os.fork",
    "os.startfile": "os.startfile",
    "ctypes.dlopen": "ctypes",
    "socket.bind": "socket bind",
    "socket.gethostbyname": "name lookup",
    "socket.gethostbyaddr": "name lookup",
    "socket.getnameinfo": "name lookup",
}
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
_LOOPBACK = "127.0.0.1"


def install(listener_port: int, allowed_roots) -> None:
    roots = tuple(os.path.realpath(str(root)) for root in allowed_roots)
    port = int(listener_port)

    def within(path) -> bool:
        real = os.path.realpath(os.fsdecode(path))
        return any(real == root or real.startswith(root.rstrip(os.sep) + os.sep) for root in roots)

    def is_listener(address) -> bool:
        return isinstance(address, tuple) and len(address) >= 2 and address[0] == _LOOPBACK and address[1] == port

    def deny(reason: str):
        try:
            sys.stderr.write(f"aven-worker-guard: denied {reason}\n")
            sys.stderr.flush()
        finally:
            os._exit(EXIT_CODE)

    def check(event: str, args: tuple) -> None:
        if event in _DENIED_EVENTS:
            deny(_DENIED_EVENTS[event])
        if event == "open":
            path, mode, flags = args[0], args[1], args[2]
            if isinstance(path, int):
                return
            writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & _WRITE_FLAGS)
            if writing or not within(path):
                deny("open " + os.fsdecode(path))
        elif event == "socket.connect" or event == "socket.sendto":
            if not is_listener(args[1]):
                deny("socket to " + repr(args[1]))
        elif event == "socket.getaddrinfo":
            host, service = args[0], args[1]
            host = host.decode("ascii", "replace") if isinstance(host, bytes) else host
            if host != _LOOPBACK or str(service) != str(port):
                deny(f"address lookup {host!r}")

    def hook(event: str, args: tuple) -> None:
        try:
            check(event, args)
        except Exception as error:  # fail closed
            deny(f"guard error {type(error).__name__}")

    sys.addaudithook(hook)
