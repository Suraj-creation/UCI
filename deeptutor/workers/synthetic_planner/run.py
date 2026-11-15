"""Run loop: discover, claim, plan with checkpoints, propose; one command in flight."""

from __future__ import annotations

import sys
import time

from deeptutor.workers.synthetic_planner.client import (
    ImpostorError, Refused, TerminalRefusal, Unavailable,
)

EXIT_TERMINAL, EXIT_IMPOSTOR, EXIT_UNAVAILABLE = 71, 72, 73


class Hooks:
    """Fault-injection points; no-ops in production."""

    def after_checkpoint(self, attempt_no, seq):
        pass

    def before_write(self, op):
        pass

    def after_claim(self, result):
        pass


class Stop:
    def __init__(self):
        self._set = False

    def set(self, *_):
        self._set = True

    def is_set(self):
        return self._set


def _log(message):
    sys.stderr.write("aven-worker: " + message + "\n")
    sys.stderr.flush()


def _work(client, planner, hooks, stop, handle):
    hooks.before_write("claim")
    claimed = client.claim(handle)
    hooks.after_claim(claimed)
    if claimed["outcome"] != "applied" or claimed.get("released_scope") is None:
        # Not held: rejected, or an applied claim whose attempt has since been
        # closed (owner restart, pause, expiry) and so releases no scope.
        return
    assignment, attempt, fence = claimed["assignment_id"], claimed["attempt_no"], claimed["fence"]
    lease_s = (claimed.get("lease_ms") or 30000) / 1000
    contact, seq = time.monotonic(), 0
    try:
        for kind, payload in planner.plan_steps(claimed["released_scope"], claimed.get("prior_checkpoints")):
            if stop.is_set():
                hooks.before_write("release")
                client.release(assignment, attempt, fence)
                return
            if time.monotonic() - contact > lease_s / 3:
                client.renew(assignment, attempt, fence)
                contact = time.monotonic()
            seq += 1
            if kind == "checkpoint":
                hooks.before_write("checkpoint")
                written = client.checkpoint(assignment, attempt, fence, seq, payload)
            else:
                hooks.before_write("propose_plan")
                written = client.propose(assignment, attempt, fence, seq, payload)
            contact = time.monotonic()
            if written["outcome"] != "applied":
                return  # fenced, closed or rejected: the owner already holds the outcome
            if kind == "checkpoint":
                hooks.after_checkpoint(attempt, seq)
    except Refused as refusal:
        _log("assignment abandoned: " + refusal.code)


def run(client, planner, hooks=None, once=False, stop=None) -> int:
    hooks, stop = hooks or Hooks(), stop or Stop()
    try:
        client.challenge_hello()
        while not stop.is_set():
            handles = client.discover()
            for handle in handles:
                if stop.is_set():
                    break
                _work(client, planner, hooks, stop, handle)
            if once:
                break
            client.sleep(client.retry_s)
        return 0
    except TerminalRefusal as refusal:
        _log("terminal refusal: " + refusal.code)
        return EXIT_TERMINAL
    except ImpostorError:
        _log("listener failed authentication")
        return EXIT_IMPOSTOR
    except (Unavailable, Refused) as error:
        _log("listener unavailable: " + error.code)
        return EXIT_UNAVAILABLE
