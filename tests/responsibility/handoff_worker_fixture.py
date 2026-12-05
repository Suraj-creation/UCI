"""Test-owned launcher for the real synthetic planner worker (Slice 2 T7 only).

Run as a script with the worker environment of `deeptutor.workers.synthetic_planner`
(`AVEN_WORKER_ID`, `AVEN_WORKER_SECRET`, `AVEN_LISTENER_PORT`, no
`DEEPTUTOR_HOME`) in an empty working directory. It installs the real guard
exactly as the worker's `__main__` does, before importing the client, then runs
the real loop (`run.run`) with observation and hold hooks. Every observation is
one stdout line `FIXTURE <json>`; holds wait for one stdin line, so the harness
can SIGKILL the process group at a known state or let it continue as a stale twin.

Options:
  --once                      as the worker's --once
  --hold-after-checkpoint K   after the attempt's checkpoint seq K: report `held`, wait
  --hold-before-claim         before the first claim: report `ready`, wait
  --stale-twin                after a hold: write one checkpoint with the held fence
  --claim-command-id UUID     the first claim uses this command id
  --flood SECONDS             claim one handle, report `claimed` and wait for a
                              stdin line, then renew back to back, then release
  --probe KIND:ARG            after the guard: open:<path>, sqlite:<path> or connect:<port>
  --claim-first HANDLE        the loop's first discovery returns only HANDLE, so the real loop
                              claims it once (the receipt is logged as `claim`) whether or not
                              discovery would offer it; later discoveries are real. Use only with
                              a worker id whose earlier process has exited or been killed.
  --launch-child              unguarded launcher: start this fixture as a child, then wait
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time

WORKERS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "deeptutor",
    "workers",
)


def report(event, **fields):
    sys.stdout.write("FIXTURE " + json.dumps(dict(event=event, pid=os.getpid(), **fields)) + "\n")
    sys.stdout.flush()


def wait_for_harness(label, **fields):
    report(label, **fields)
    line = sys.stdin.readline()
    report("continued", after=label, line=line.strip())


def options(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--hold-after-checkpoint", type=int)
    parser.add_argument("--hold-before-claim", action="store_true")
    parser.add_argument("--stale-twin", action="store_true")
    parser.add_argument("--claim-command-id")
    parser.add_argument("--flood", type=float)
    parser.add_argument("--probe")
    parser.add_argument("--claim-first")
    parser.add_argument("--launch-child", action="store_true")
    return parser.parse_args(argv)


def launch(argv):
    """Start the guarded fixture as a child sharing stdin/stdout, then wait for it."""
    child_argv = [arg for arg in argv if arg != "--launch-child"]
    child = subprocess.Popen([sys.executable, os.path.abspath(__file__), *child_argv])
    report("launched", child=child.pid)
    return child.wait()


def probe(kind_arg):
    kind, _, arg = kind_arg.partition(":")
    report("probing", kind=kind)
    if kind == "open":
        with open(arg, "rb") as stream:
            stream.read(16)
    elif kind == "sqlite":
        import sqlite3

        sqlite3.connect("file:" + arg + "?mode=ro", uri=True).execute("select 1")
    elif kind == "connect":
        import socket

        socket.create_connection(("127.0.0.1", int(arg)), timeout=5).close()
    report("probe_survived", kind=kind)
    return 0


def main(argv):
    args = options(argv)
    if args.launch_child:
        return launch(argv)
    worker_id = os.environ.get("AVEN_WORKER_ID", "")
    secret = os.environ.get("AVEN_WORKER_SECRET", "")
    port = os.environ.get("AVEN_LISTENER_PORT", "")
    if not (
        worker_id and secret and port.isdigit() and 1024 <= int(port) <= 65535 and len(secret) == 64
    ):
        return 64
    from deeptutor.workers.synthetic_planner import guard

    guard.install(
        int(port), [sys.base_prefix, sys.prefix, sys.base_exec_prefix, WORKERS, os.getcwd()]
    )
    report("guarded", worker_id=worker_id)
    if args.probe:
        return probe(args.probe)

    from deeptutor.workers.synthetic_planner import client, planner, run

    stop = run.Stop()
    signal.signal(signal.SIGTERM, stop.set)
    signal.signal(signal.SIGINT, stop.set)

    class Link(client.Client):
        first_claim = True
        claim_first = args.claim_first

        def discover(self):
            if self.claim_first is not None:
                # One pass offering a handle discovery may skip: the claim goes through the real
                # loop on the instance its own hello created (no second hello retires it).
                handles, self.claim_first = [self.claim_first], None
                report("discover", handles=handles, forced=True)
                return handles
            handles = super().discover()
            report("discover", handles=handles, forced=False)
            return handles

        def claim(self, assignment_id, command_id=None):
            if self.first_claim:
                self.first_claim = False
                if args.hold_before_claim:
                    wait_for_harness("ready", assignment_id=assignment_id)
                command_id = command_id or args.claim_command_id
            return super().claim(assignment_id, command_id)

        def _send(self, op, body, challenge=None):
            status, parsed = super()._send(op, body, challenge)
            if op not in ("challenge", "hello"):
                error = parsed.get("error") if isinstance(parsed, dict) else None
                report(
                    "reply",
                    op=op,
                    status=status,
                    command_id=body.get("command_id"),
                    code=error.get("code") if isinstance(error, dict) else parsed.get("reason"),
                    outcome=error.get("outcome")
                    if isinstance(error, dict)
                    else parsed.get("outcome"),
                )
            elif op == "hello" and status == 200:
                report(
                    "hello",
                    instance_id=parsed.get("instance_id"),
                    owner_incarnation=parsed.get("owner_incarnation"),
                )
            return status, parsed

    link = Link(worker_id, secret, int(port))

    if args.flood is not None:
        return flood(link, args.flood)

    class Hooks(run.Hooks):
        claimed = None
        held = False

        def after_claim(self, result):
            self.claimed = result
            scope = result.get("released_scope")
            report(
                "claim",
                outcome=result.get("outcome"),
                reason=result.get("reason"),
                command_id=result.get("command_id"),
                duplicate=result.get("duplicate"),
                assignment_id=result.get("assignment_id"),
                attempt_no=result.get("attempt_no"),
                fence=result.get("fence"),
                scope=scope,
                prior=[
                    dict(
                        attempt_no=item["attempt_no"],
                        seq=item["seq"],
                        digest=item["digest"],
                        payload_digest=planner.payload_digest(item["payload"]),
                    )
                    for item in result.get("prior_checkpoints") or ()
                ],
            )

        def before_write(self, op):
            report("write", op=op)

        def after_checkpoint(self, attempt_no, seq):
            report("checkpoint", attempt_no=attempt_no, seq=seq)
            if args.hold_after_checkpoint == seq and not self.held:
                self.held = True
                wait_for_harness(
                    "held",
                    attempt_no=attempt_no,
                    seq=seq,
                    assignment_id=self.claimed["assignment_id"],
                    fence=self.claimed["fence"],
                )
                if args.stale_twin:
                    self.stale_write(seq + 1)

        def stale_write(self, seq):
            claimed = self.claimed
            payload = {"stale_twin": True, "seq": seq}
            try:
                # At protocol 1.1 the write carries its cumulative count (seq); at 1.0 none is sent.
                result = link.checkpoint(
                    claimed["assignment_id"],
                    claimed["attempt_no"],
                    claimed["fence"],
                    seq,
                    payload,
                    fixture_units=seq,
                )
                report(
                    "stale_write",
                    outcome=result.get("outcome"),
                    reason=result.get("reason"),
                    fence=claimed["fence"],
                )
            except client.WorkerError as error:
                report("stale_write", outcome="error", reason=error.code, fence=claimed["fence"])

    try:
        code = run.run(link, planner, Hooks(), once=args.once, stop=stop)
    except Exception as error:
        # The real worker would print a traceback and exit 1; rendering one here
        # would open this file, which the guard (rightly) refuses.
        report("crash", error=type(error).__name__, message=str(error)[:200])
        return 1
    report("exit", code=code)
    return code


def flood(link, seconds):
    """The worker's maximum rate: one command in flight, back to back, for `seconds`."""
    from deeptutor.workers.synthetic_planner import client

    link.challenge_hello()
    claimed = None
    while claimed is None:
        # Two floods may discover the same handles: take the first claim that applies.
        for handle in link.discover():
            result = link.claim(handle)
            if result["outcome"] == "applied":
                claimed = result
                break
        else:
            time.sleep(link.retry_s)
    report(
        "claim",
        outcome=claimed.get("outcome"),
        reason=claimed.get("reason"),
        assignment_id=claimed.get("assignment_id"),
        attempt_no=claimed.get("attempt_no"),
        fence=claimed.get("fence"),
    )
    # Flood only once the harness says every flood holds its claim, so the
    # floods overlap (one flood's renewals must not starve another's hello).
    wait_for_harness("claimed", assignment_id=claimed["assignment_id"])
    report("flooding", seconds=seconds)
    renewals, refused, started = 0, 0, time.monotonic()
    while time.monotonic() - started < seconds:
        try:
            link.renew(claimed["assignment_id"], claimed["attempt_no"], claimed["fence"])
            renewals += 1
        except client.Refused:
            refused += 1
    # A flood writes no planning step, so its count is 0 (sent only at protocol 1.1).
    released = link.release(
        claimed["assignment_id"], claimed["attempt_no"], claimed["fence"], fixture_units=0
    )
    report(
        "flooded",
        renewals=renewals,
        refused=refused,
        released=released.get("outcome"),
        elapsed=round(time.monotonic() - started, 3),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
