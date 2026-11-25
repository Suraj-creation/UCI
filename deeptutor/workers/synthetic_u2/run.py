"""Poll one stage per cycle, never resolving ambiguity with new authority."""

import sys
import time

from deeptutor.u2_fixture.workload import evaluate_assignment

from .client import AttemptClosed, ImpostorError, Refused, StaleHolder, TerminalRefusal, Unavailable

_RECOVERY_SECONDS = 60


class Stop:
    def __init__(self):
        self._set = False

    def set(self, *_signal_args):
        self._set = True

    def is_set(self):
        return self._set


def _step(client, stop):
    assignment = client.claim()
    if assignment is None or stop.is_set():
        return
    try:
        output = evaluate_assignment(assignment.stage, assignment.payload)
    except ValueError:
        raise Refused("invalid_u2_assignment") from None
    if not stop.is_set():
        try:
            client.checkpoint(assignment, output)
        except AttemptClosed:
            return


def run(client, *, once=False, stop=None, monotonic=time.monotonic):
    stop = stop or Stop()
    try:
        needs_hello, recovery_deadline, prior_incarnation = True, None, None
        while not stop.is_set():
            if recovery_deadline is not None and monotonic() >= recovery_deadline:
                raise Unavailable("recovery_window_exhausted")
            try:
                if needs_hello:
                    client.challenge_hello()
                    if prior_incarnation == client.holder[1]:
                        raise TerminalRefusal("stale_instance")
                    needs_hello, recovery_deadline = False, None
                _step(client, stop)
            except StaleHolder:
                needs_hello, prior_incarnation = True, client.holder[1]
                # An authenticated replacement is progress. Bound registration
                # separately from the old holder's interruption.
                recovery_deadline = monotonic() + _RECOVERY_SECONDS
            except Unavailable:
                if once:
                    raise
                if recovery_deadline is None:
                    recovery_deadline = monotonic() + _RECOVERY_SECONDS
            else:
                recovery_deadline = None
                if once:
                    break
            if not stop.is_set():
                client.wait()
        return 0
    except TerminalRefusal:
        sys.stderr.write("aven-u2-worker: evaluation unavailable\n")
        return 71
    except ImpostorError:
        sys.stderr.write("aven-u2-worker: listener authentication failed\n")
        return 72
    except (Refused, Unavailable):
        sys.stderr.write("aven-u2-worker: assignment unavailable\n")
        return 73
