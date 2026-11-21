"""Finite, event-loop-owned subscriptions. Every read is a detached owner cut."""

import asyncio
from dataclasses import dataclass

from .models import ActorProof, ChangeBatch


class StreamError(RuntimeError):
    outcome = "not_applied"

    def __init__(self, code):
        self.code = code
        super().__init__(code)


COMPUTER_CHANGED = object()
ARTIFACT_ACCESS_CHANGED = object()


@dataclass(eq=False)
class Subscription:
    actor: ActorProof
    deadline: float
    poll_interval: float
    closed: asyncio.Event

    async def batches(self, owner, first: ChangeBatch):
        """Yield detached batches; None represents an idle heartbeat."""
        loop = asyncio.get_running_loop()
        limits = owner.profile.limits
        heartbeat = loop.time() + limits["heartbeat_s"]
        batch = first
        computer_revision = None
        artifact_revision = None
        while not self.closed.is_set() and loop.time() < self.deadline:
            if batch.events:
                yield batch
                heartbeat = loop.time() + limits["heartbeat_s"]
            elif loop.time() >= heartbeat:
                yield None
                heartbeat = loop.time() + limits["heartbeat_s"]
            revision = batch._computer_revision
            if revision is not None and revision != computer_revision:
                yield COMPUTER_CHANGED
            computer_revision = revision
            revision = batch._artifact_access_revision
            if (
                revision is not None
                and revision != artifact_revision
                and (revision or artifact_revision is not None)
            ):
                yield ARTIFACT_ACCESS_CHANGED
            artifact_revision = revision
            if not batch.has_more:
                delay = min(self.poll_interval, self.deadline - loop.time())
                try:
                    await asyncio.wait_for(self.closed.wait(), timeout=max(delay, 0))
                except TimeoutError:
                    pass
            if self.closed.is_set() or loop.time() >= self.deadline:
                return
            batch = await owner.changes(self.actor, batch.next_cursor)


class StreamRegistry:
    """One registry shared by every connection on this application loop."""

    def __init__(self):
        self._subscriptions = set()
        self._closed = False

    async def subscribe(self, owner, actor, query, header):
        if self._closed:
            raise StreamError("owner_closed")
        limits = owner.profile.limits
        count = sum(sub.actor.principal_id == actor.principal_id for sub in self._subscriptions)
        if (
            count >= limits["streams_per_uid"]
            or len(self._subscriptions) >= limits["streams_total"]
        ):
            raise StreamError("stream_capacity")
        deadline = asyncio.get_running_loop().time() + limits["stream_lifetime_s"]
        sub = Subscription(actor, deadline, limits["poll_ms"] / 1000, asyncio.Event())
        self._subscriptions.add(sub)
        try:
            if header is None or query == header:
                batch = await owner.changes(actor, query)
            else:
                # Both values must be valid for the same current scope and epoch.
                initial = await owner.changes(actor, query, limit=1)
                batch = await owner.changes(actor, header)
                if _starting_seq(batch) < _starting_seq(initial):
                    raise StreamError("snapshot_required")
            if sub.closed.is_set():
                raise StreamError("owner_closed")
            return sub, batch
        except BaseException:
            self.release(sub)
            raise

    def release(self, subscription):
        self._subscriptions.discard(subscription)
        subscription.closed.set()

    def close(self):
        self._closed = True
        for sub in self._subscriptions:
            sub.closed.set()


def _starting_seq(batch):
    return batch.events[0].seq - 1 if batch.events else batch.head_seq
