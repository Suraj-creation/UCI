"""Owner side of the limited one-worker, loopback brief placement."""

import asyncio
from contextlib import suppress
import hmac
import json
import os
import secrets
import time
from types import SimpleNamespace

from deeptutor.workers import brief_wire as wire


class WorkerOffline(RuntimeError):
    pass


class WorkerContactLost(RuntimeError):
    pass


class WorkerRevoked(RuntimeError):
    pass


class StageFenced(RuntimeError):
    pass


def enrollment_key(master: str, worker_id: str, generation: int) -> str:
    try:
        key = bytes.fromhex(master)
    except ValueError:
        raise WorkerOffline() from None
    if len(key) != 32:
        raise WorkerOffline()
    identity = json.dumps(["aven-brief-enrollment-v1", worker_id, generation],
                          separators=(",", ":")).encode()
    return hmac.digest(key, identity, "sha256").hex()


def selected(profile, pin):
    registration = getattr(profile, "brief_worker", None)
    if (
        not registration
        or registration.expires_at <= time.time()
        or pin["worker_id"] != registration.worker_id
        or pin["generation"] != registration.generation
    ):
        raise WorkerRevoked()
    return registration


async def run_stage(record, payload, ledger, service):
    placement = record["source"]["brief_placement"]
    stage = "verification" if "draft" in payload else "draft"
    lease = (record["id"], record["revision"], record["lease_id"])

    async def authorize():
        with service._current(record):
            await service._pinned_source(record)
        with service._current(record):
            dispatch = ledger.brief_dispatch(*lease, stage)
            if dispatch is None:
                raise StageFenced()
            registration = selected(service.profile(), placement)
        return registration, dispatch

    registration, _ = await authorize()
    if placement["host"] == "local":
        content = wire.execute_stage(stage, payload)
        return SimpleNamespace(
            content=json.dumps(content), usage={"output_tokens": 0}, finish_reason="stop"
        )
    secret = enrollment_key(os.environ.get("AVEN_BRIEF_ENROLLMENT_MASTER", ""),
                            registration.worker_id, registration.generation)
    writer = None
    disclosed = False
    try:
        async with asyncio.timeout(6):
            reader, writer = await asyncio.open_connection(
                "127.0.0.1", registration.port, limit=wire.MAX_FRAME
            )
            hello = {
                "worker_id": placement["worker_id"],
                "generation": placement["generation"],
                "request_nonce": secrets.token_hex(32),
            }
            await wire.send(writer, wire.signed(secret, "hello", hello))
            binding = wire.checked(secret, "ready", await wire.receive(reader))
            if (
                any(binding.get(key) != value for key, value in hello.items())
                or binding.get("adapter") != wire.ADAPTER
                or set(binding) != {*hello, "instance", "worker_nonce", "adapter"}
            ):
                raise WorkerOffline()
            # The signed handshake and all source bytes stay on the same connection.
            # Re-resolve the source and authority after the network wait, before any disclosure.
            current, dispatch = await authorize()
            if current != registration:
                raise WorkerRevoked()
            service._brief_worker_sequence += 1
            task = {
                **dispatch,
                "expires_at": min(dispatch["expires_at"], current.expires_at),
                "sequence": service._brief_worker_sequence,
                "work_id": lease[0],
                "revision": lease[1],
                "lease_id": lease[2],
                "binding": binding,
                "issued_at": time.time(),
                "stage": stage,
                "payload": payload,
            }
            disclosed = True
            await wire.send(writer, wire.signed(secret, "stage", task))
            receipt = wire.checked(secret, "receipt", await wire.receive(reader))
            if (
                receipt.get("command_digest") != wire.stage_digest(task)
                or receipt.get("instance") != binding["instance"]
                or receipt.get("adapter") != wire.ADAPTER
                or receipt.get("usage") != {"output_tokens": 0}
            ):
                raise WorkerContactLost()
            await authorize()
            # The owner validates the draft and independent verification against
            # the source, then fences each checkpoint and result with the original lease.
            return SimpleNamespace(
                content=json.dumps(receipt["content"]),
                usage=receipt["usage"],
                finish_reason="stop",
                worker_instance=binding["instance"],
            )
    except (OSError, ValueError, EOFError, TimeoutError, KeyError, TypeError) as exc:
        if disclosed:
            raise WorkerContactLost() from exc
        raise WorkerOffline() from exc
    finally:
        if writer:
            writer.close()
            with suppress(OSError):
                await writer.wait_closed()
