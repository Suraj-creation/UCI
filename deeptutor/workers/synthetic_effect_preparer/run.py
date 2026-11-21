"""One bounded deterministic step, one proposal and original-holder reporting."""

from __future__ import annotations

import sys
import time

from .client import ImpostorError, Refused, TerminalRefusal, Unavailable


class Stop:
    def __init__(self):
        self._set = False

    def set(self, *_):
        self._set = True

    def is_set(self):
        return self._set


def _last_report(client, identity, holder, units):
    if (client.instance_id, client.incarnation) != holder:
        return
    try:
        client.release(*identity, fixture_units=units)
    except (Refused, Unavailable):
        return


def _work(client, preparer, stop, handle):
    holder = client.instance_id, client.incarnation
    claimed = client.claim(handle["intent_id"], handle["generation"])
    contact = time.monotonic()
    if claimed.get("outcome") != "applied" or claimed.get("draft") is None:
        return
    if (client.instance_id, client.incarnation) != holder:
        return
    identity = (
        claimed["intent_id"],
        claimed["generation"],
        claimed["preparation_no"],
        claimed["fence"],
    )
    units = 0
    try:
        if stop.is_set():
            _last_report(client, identity, holder, units)
            return
        draft = preparer.prepare(claimed["draft"])
        units = 1
        lease = claimed.get("lease_ms")
        if type(lease) is not int or lease <= 0:
            raise Refused("lease_required")
        if time.monotonic() - contact >= lease / 3000:
            client.renew(*identity)
            if (client.instance_id, client.incarnation) != holder:
                return
        if stop.is_set():
            _last_report(client, identity, holder, units)
            return
        result = client.propose(*identity, draft, fixture_units=units)
        if result.get("outcome") != "applied":
            _last_report(client, identity, holder, units)
    except (Refused, Unavailable):
        _last_report(client, identity, holder, units)
    except ValueError:
        _last_report(client, identity, holder, units)
        raise Refused("invalid_preparation_input") from None


def run(client, preparer, *, once=False, stop=None):
    stop = stop or Stop()
    try:
        client.challenge_hello()
        while not stop.is_set():
            for handle in client.discover():
                if stop.is_set():
                    break
                _work(client, preparer, stop, handle)
            if once:
                break
            client.sleep(client.retry_s)
        return 0
    except TerminalRefusal:
        sys.stderr.write("aven-effects-worker: evaluation unavailable\n")
        return 71
    except ImpostorError:
        sys.stderr.write("aven-effects-worker: listener authentication failed\n")
        return 72
    except (Refused, Unavailable):
        sys.stderr.write("aven-effects-worker: preparation unavailable\n")
        return 73
