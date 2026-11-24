"""`python -m deeptutor.workers.synthetic_planner [--once]`.

Exit codes: 0 normal, 64 bad environment, 70 guard denial, 71 terminal
refusal, 72 listener failed authentication, 73 listener unavailable.
"""

import os
import sys

from deeptutor.workers.synthetic_planner import guard


def main(argv):
    worker_id = os.environ.get("AVEN_WORKER_ID", "")
    secret = os.environ.get("AVEN_WORKER_SECRET", "")
    port = os.environ.get("AVEN_LISTENER_PORT", "")
    if not (
        worker_id and secret and port.isdigit() and 1024 <= int(port) <= 65535 and len(secret) == 64
    ):
        sys.stderr.write(
            "aven-worker: AVEN_WORKER_ID, AVEN_WORKER_SECRET and AVEN_LISTENER_PORT are required\n"
        )
        return 64
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    guard.install(int(port), [sys.base_prefix, sys.prefix, sys.base_exec_prefix, here, os.getcwd()])
    import signal

    from deeptutor.workers.synthetic_planner import client, planner, run

    stop = run.Stop()
    signal.signal(signal.SIGTERM, stop.set)
    signal.signal(signal.SIGINT, stop.set)
    try:
        link = client.Client(worker_id, secret, int(port))
    except ValueError:
        sys.stderr.write("aven-worker: invalid worker secret\n")
        return 64
    return run.run(link, planner, once="--once" in argv, stop=stop)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
