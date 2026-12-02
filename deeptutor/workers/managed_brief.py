"""Run one provider-free, authenticated loopback study-brief worker."""

import argparse
import asyncio
import os
import re
import secrets
import sys
import time
from uuid import uuid4

from . import brief_wire as wire
from . import local_guard


class BriefWorker:
    def __init__(self, worker_id, generation, secret):
        self.worker_id = worker_id
        self.generation = generation
        self.secret = secret
        self.instance = str(uuid4())
        self.last_sequence = (0, 0)
        self.busy = False

    async def connection(self, reader, writer):
        try:
            async with asyncio.timeout(8):
                await self.exchange(reader, writer)
        except (ValueError, OSError, TimeoutError, EOFError, KeyError, TypeError):
            pass  # Malformed or disconnected client. Never log a source or credential.
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass

    async def exchange(self, reader, writer):
        hello = wire.checked(self.secret, "hello", await wire.receive(reader))
        if (
            set(hello) != {"worker_id", "generation", "request_nonce"}
            or hello["worker_id"] != self.worker_id
            or hello["generation"] != self.generation
            or not re.fullmatch(r"[a-f0-9]{64}", hello["request_nonce"])
        ):
            return
        binding = {
            **hello,
            "instance": self.instance,
            "worker_nonce": secrets.token_hex(32),
            "adapter": wire.ADAPTER,
        }
        await wire.send(writer, wire.signed(self.secret, "ready", binding))
        frame = await wire.receive(reader)
        task = wire.checked(self.secret, "stage", frame)
        if self.busy or task["binding"] != binding or abs(task["issued_at"] - time.time()) > 30:
            return
        if not time.time() < task["expires_at"] or task["stage"] not in {"draft", "verification"}:
            return
        order = (task["owner_incarnation"], task["sequence"])
        if (
            any(type(value) is not int or value <= 0 for value in order)
            or order <= self.last_sequence
        ):
            return
        if not all(
            isinstance(task[k], str) and 0 < len(task[k]) <= 128 for k in ("work_id", "lease_id")
        ):
            return
        self.last_sequence = order
        self.busy = True
        try:
            result = wire.execute_stage(task["stage"], task["payload"])
            if time.time() >= task["expires_at"]:
                return
            receipt = {
                "command_digest": wire.stage_digest(task),
                "instance": self.instance,
                "content": result,
                "usage": {"output_tokens": 0},
                "adapter": wire.ADAPTER,
            }
            await wire.send(writer, wire.signed(self.secret, "receipt", receipt))
        finally:
            self.busy = False


async def serve(worker, port):
    server = await asyncio.start_server(worker.connection, "127.0.0.1", port, limit=wire.MAX_FRAME)
    async with server:
        local_guard.install(
            port,
            [sys.base_prefix, sys.prefix, os.path.dirname(__file__)],
            log_prefix="aven-brief-worker",
        )
        print("Ready", flush=True)
        await server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--worker-id", required=True)
    parser.add_argument("--generation", required=True, type=int)
    args = parser.parse_args()
    secret = os.environ.pop("AVEN_BRIEF_WORKER_SECRET", "")
    if any(name.upper() not in local_guard.SANITIZED_ENV for name in os.environ):
        parser.error("Start the worker with a sanitized environment")
    if (
        not re.fullmatch(r"[a-f0-9]{64}", secret)
        or not re.fullmatch(r"w_[a-z0-9-]{1,32}", args.worker_id)
        or not 1024 <= args.port <= 65535
        or args.generation <= 0
    ):
        parser.error("Invalid worker registration")
    asyncio.run(serve(BriefWorker(args.worker_id, args.generation, secret), args.port))


if __name__ == "__main__":
    main()
