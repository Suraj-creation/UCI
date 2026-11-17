"""`python -m deeptutor.workers.synthetic_effect_preparer [--once]`.

Launch with a sanitized OS environment and only the private worker credential.
Exit0 normal,64 invalid environment,70 audit denial,71 terminal refusal,
72 unauthenticated listener,73 bounded preparation unavailability.
"""

import os
import re
import sys

from . import guard

_ALLOWED = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATH", "PATHEXT", "TEMP", "TMP",
    "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "PROCESSOR_LEVEL", "PROCESSOR_REVISION",
    "NUMBER_OF_PROCESSORS", "OS", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "PYTHONPATH", "PYTHONUNBUFFERED",
    "PYTHONDONTWRITEBYTECODE", "AVEN_WORKER_ID", "AVEN_WORKER_SECRET", "AVEN_LISTENER_PORT"}


def main(argv):
    worker, secret, port = (os.environ.get(name, "") for name in
                           ("AVEN_WORKER_ID", "AVEN_WORKER_SECRET", "AVEN_LISTENER_PORT"))
    if (any(name.upper() not in _ALLOWED for name in os.environ)
        or not re.fullmatch(r"w_[a-z0-9-]{1,32}", worker) or not re.fullmatch(r"[0-9a-f]{64}", secret)
        or not port.isdigit() or not 1024 <= int(port) <= 65535 or any(arg != "--once" for arg in argv)):
        sys.stderr.write("aven-effects-worker: sanitized worker environment required\n")
        return 64
    workers = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    guard.install(int(port), [sys.base_prefix, sys.prefix, sys.base_exec_prefix, workers, os.getcwd()])
    import signal
    from . import client, prepare, run
    stop = run.Stop()
    signal.signal(signal.SIGTERM, stop.set)
    signal.signal(signal.SIGINT, stop.set)
    link = client.Client(worker, secret, int(port))
    return run.run(link, prepare, once="--once" in argv, stop=stop)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
