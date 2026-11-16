"""Run loop: discover, claim, plan with checkpoints, propose; one command in flight."""

from __future__ import annotations

import sys
import time

from deeptutor.workers.synthetic_planner.client import (
    ImpostorError, Refused, TerminalRefusal, Unavailable,
)

EXIT_TERMINAL, EXIT_IMPOSTOR, EXIT_UNAVAILABLE = 71, 72, 73
# A refused write that shows the owner closed or fenced the attempt under this worker.
CLOSED_UNDER_THE_WORKER = frozenset({"attempt_closed", "lease_expired", "stale_fence", "control_changed"})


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


def _last_report(client, hooks, attempt_ids, units):
    """Protocol 1.1: the attempt is gone from under this worker. Send its count once more, as a
    new release, so the owner can settle what it could not know; the outcome is ignored and
    nothing else is sent for the attempt. A level 2 store takes no report: nothing is sent."""
    if not client.reports_units:
        return
    hooks.before_write("release")
    try:
        client.release(*attempt_ids, fixture_units=units)
    except Refused:
        pass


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
    ids = (assignment, attempt, fence)
    contact, seq = time.monotonic(), 0
    try:
        for kind, payload in planner.plan_steps(claimed["released_scope"], claimed.get("prior_checkpoints")):
            # One fixture unit per step sent in this attempt, so the cumulative count is `seq`.
            if stop.is_set():
                hooks.before_write("release")
                client.release(*ids, fixture_units=seq)
                return
            if time.monotonic() - contact > lease_s / 3:
                try:
                    client.renew(*ids)
                except Refused as refusal:
                    _log("assignment abandoned: " + refusal.code)
                    _last_report(client, hooks, ids, seq)
                    return
                contact = time.monotonic()
            seq += 1
            if kind == "checkpoint":
                hooks.before_write("checkpoint")
                written = client.checkpoint(*ids, seq, payload, fixture_units=seq)
            else:
                hooks.before_write("propose_plan")
                written = client.propose(*ids, seq, payload, fixture_units=seq)
            contact = time.monotonic()
            if written["outcome"] != "applied":
                # Fenced, closed or rejected: the owner already holds the outcome. When it closed
                # the attempt under us, the count rides on one last command (late evidence).
                if written.get("reason") in CLOSED_UNDER_THE_WORKER:
                    _last_report(client, hooks, ids, seq)
                return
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
