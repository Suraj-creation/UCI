"""Bounded handoff capability and detached completion ingress.

Admission is the owner's job. A reservation is obtained before admission and
used once, after COMMIT, while that same owner still holds G. Runners receive
only immutable original-operation handles, never native proofs or SQL access.
"""

from dataclasses import dataclass
import queue
import threading


@dataclass(frozen=True, slots=True)
class EffectResultJob:
    kind: str
    identity: str
    fact: object


class DispatchReservation:
    def __init__(self, dispatcher, kind, receiver_reservation=None):
        self.dispatcher, self.kind = dispatcher, kind
        self.receiver_reservation = receiver_reservation
        self.used, self.closed = False, False
        self.completion_identity = None

    def accept(self, admission, *, validate):
        if self.used or self.closed or self.kind != "completion":
            raise RuntimeError("invalid handoff capability")
        self.used = True
        try:
            handle = self.receiver_reservation.accept(admission, validate=validate)
        finally:
            self.receiver_reservation.close()
            self.receiver_reservation = None
        if handle is None:
            self.close()
            return False
        self.dispatcher._start(
            self, admission.attempt_id, lambda: handle.result(self.dispatcher.stop)
        )
        return True

    def lookup(self, lookup_id, admission, *, validate):
        if self.used or self.closed or self.kind != "lookup":
            raise RuntimeError("invalid lookup capability")
        self.used = True
        try:
            handle = self.receiver_reservation.lookup(
                admission, lookup_id=lookup_id, validate=validate
            )
        finally:
            self.receiver_reservation.close()
            self.receiver_reservation = None
        self.dispatcher._start(self, lookup_id, lambda: handle.result(self.dispatcher.stop))

    def close(self):
        if not self.closed:
            self.closed = True
            if self.receiver_reservation is not None:
                self.receiver_reservation.close()
                self.receiver_reservation = None
            self.dispatcher._release(self.kind, self.completion_identity)


class TrustedDispatcher:
    def __init__(self, receiver):
        self.receiver = receiver
        self.stop = threading.Event()
        self.results = queue.SimpleQueue()
        self._mutex = threading.Lock()
        self._held = {"completion": 0, "lookup": 0}
        self._threads = set()
        self._pending_completions = set()

    def pending_completions(self):
        with self._mutex:
            return tuple(self._pending_completions)

    def reserve(self, kind="completion"):
        with self._mutex:
            if self.stop.is_set() or self._held[kind] >= (2 if kind == "completion" else 1):
                return None
            self._held[kind] += 1
        readiness = None
        readiness = self.receiver.reserve(lookup=kind == "lookup")
        if readiness is None:
            self._release(kind)
            return None
        return DispatchReservation(self, kind, readiness)

    def _release(self, kind, completion_identity=None):
        with self._mutex:
            self._held[kind] -= 1
            if completion_identity is not None:
                self._pending_completions.discard(completion_identity)

    def _start(self, reservation, identity, run):
        def wait_for_result():
            try:
                fact = run()
            except Exception:
                fact = None
            # This slot was reserved before canonical consumption. An ordinary
            # request queue cannot displace its result. Only the owner frees it.
            self.results.put((EffectResultJob(reservation.kind, identity, fact), reservation))

        thread = threading.Thread(target=wait_for_result, name="aven-effect-" + reservation.kind)
        with self._mutex:
            self._threads.add(thread)
            if reservation.kind == "completion":
                reservation.completion_identity = identity
                self._pending_completions.add(identity)
        try:
            thread.start()
        except BaseException:
            with self._mutex:
                self._threads.discard(thread)
            self.results.put((EffectResultJob(reservation.kind, identity, None), reservation))

    def take_result(self):
        try:
            return self.results.get_nowait()
        except queue.Empty:
            return None

    def reap(self):
        with self._mutex:
            done = {thread for thread in self._threads if not thread.is_alive()}
            self._threads.difference_update(done)
        for thread in done:
            thread.join()

    def close(self):
        self.stop.set()
        with self._mutex:
            threads = tuple(self._threads)
        # No owner transaction or G may be held here.
        for thread in threads:
            thread.join(timeout=2)
        if any(thread.is_alive() for thread in threads):
            raise RuntimeError("effect_runner_stop_unconfirmed")
        self.reap()
