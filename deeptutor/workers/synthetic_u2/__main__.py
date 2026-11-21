"""Run a fixed U2 specialist via python -m deeptutor.workers.synthetic_u2 [--once]."""

import os
import re
import sys

from deeptutor.u2_fixture.identity import WORKER_STAGES
from deeptutor.workers import local_guard


def main(argv):
    worker, secret, port = (
        os.environ.get(name, "")
        for name in ("AVEN_WORKER_ID", "AVEN_WORKER_SECRET", "AVEN_LISTENER_PORT")
    )
    if (
        any(name.upper() not in local_guard.SANITIZED_ENV for name in os.environ)
        or worker not in WORKER_STAGES
        or not re.fullmatch(r"[0-9a-f]{64}", secret)
        or not re.fullmatch(r"[0-9]{4,5}", port)
        or not 1024 <= int(port) <= 65535
        or argv not in ([], ["--once"])
    ):
        sys.stderr.write("aven-u2-worker: sanitized worker environment required\n")
        return 64
    sys.dont_write_bytecode = True
    workers = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fixture = os.path.join(os.path.dirname(workers), "u2_fixture")
    local_guard.install(
        int(port),
        [sys.base_prefix, sys.prefix, sys.base_exec_prefix, workers, fixture, os.getcwd()],
        log_prefix="aven-u2-worker-guard",
    )
    import signal

    from . import client, run

    stop = run.Stop()
    signal.signal(signal.SIGTERM, stop.set)
    signal.signal(signal.SIGINT, stop.set)
    return run.run(client.Client(worker, secret, int(port)), once="--once" in argv, stop=stop)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
