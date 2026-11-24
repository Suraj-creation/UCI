"""Give each OpenCode or MiMo consult an authenticated loopback server.

The server and its descendants are owned for the lifetime of one consult.
The CLI stores native sessions on disk so the next server can resume by ID.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import logging
import os
import secrets
import socket

import httpx

from deeptutor.services.subagent.process import resolve_cli_command
from deeptutor.services.subagent.process_tree import launch_process_tree

logger = logging.getLogger(__name__)

_READY_TIMEOUT_SECONDS = 30.0
_READY_POLL_SECONDS = 0.3


@dataclass(frozen=True, slots=True)
class ServerHandle:
    """Connection details for a ready ``<cli> serve`` process."""

    base_url: str
    username: str
    password: str = field(repr=False)

    @property
    def auth(self) -> tuple[str, str]:
        return (self.username, self.password)


@asynccontextmanager
async def open_server(
    cli_command: str,
    *,
    cwd: str,
    env_prefix: str,
    username: str,
) -> AsyncIterator[ServerHandle]:
    """Yield a reachable server and verify tree shutdown at context exit.

    ``env_prefix`` names the CLI's server env-var family (``OPENCODE`` /
    ``MIMOCODE``); ``username`` is the basic-auth user the CLI expects.
    """
    port = _free_port()
    password = secrets.token_urlsafe(16)
    env = {
        **os.environ,
        f"{env_prefix}_SERVER_PASSWORD": password,
        f"{env_prefix}_SERVER_USERNAME": username,
    }
    cmd = resolve_cli_command(
        [cli_command, "serve", "--port", str(port), "--hostname", "127.0.0.1"],
        path=env.get("PATH"),
    )
    tree = await launch_process_tree(
        cmd,
        cwd=cwd or None,
        env=env,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        handle = ServerHandle(f"http://127.0.0.1:{port}", username, password)
        await _wait_ready(handle, tree.process)
        logger.info("%s serve started on %s (cwd=%s)", cli_command, handle.base_url, cwd or ".")
        yield handle
    finally:
        await tree.stop()


async def _wait_ready(handle: ServerHandle, process: asyncio.subprocess.Process) -> None:
    """Wait for a successful authenticated response within the startup budget."""
    try:
        async with (
            asyncio.timeout(_READY_TIMEOUT_SECONDS),
            httpx.AsyncClient(
                base_url=handle.base_url, auth=handle.auth, trust_env=False
            ) as client,
        ):
            while process.returncode is None:
                try:
                    response = await client.get("/doc", timeout=2.0)
                    if response.is_success and process.returncode is None:
                        return
                except httpx.HTTPError:
                    pass
                await asyncio.sleep(_READY_POLL_SECONDS)
            raise RuntimeError(f"server exited during startup (code {process.returncode})")
    except TimeoutError:
        raise RuntimeError("server did not become ready in time") from None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


__all__ = ["ServerHandle", "open_server"]
