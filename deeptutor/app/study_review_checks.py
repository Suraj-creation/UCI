"""Practice port of the guided later check (FIRST_SLICE.md section 2.4, 6.9, 8.1).

The port is the only place the study-review service reaches the Practice owner. It reads the
check item, tells whether Practice already moved on, and makes the one write a check may make.
It never imports the study-review ledger: the ledger hands it a frozen payload through
`CheckOp`, and the caller records the `NativeResult` it returns.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
import logging
import math
import sqlite3
import threading
import time
from typing import Any, Literal

from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.answers import check_answer
from deeptutor.services.practice.storage import PracticeStore, ReviewConflict
from deeptutor.services.responsibility.access import DEFINITE_DENIALS, AccessError
from deeptutor.services.workspace.context import get_workspace_scope
from deeptutor.services.workspace.models import WorkspaceError

logger = logging.getLogger(__name__)

_RATINGS = frozenset({"again", "hard", "good", "easy"})
_MULTI = frozenset({"multi_choice", "multiple_select"})
_VERSION_RETRIES = 2
_MAX_SQLITE_ID = (1 << 63) - 1

Binding = Literal["bound", "not_practice", "withdrawn", "entry_unreadable"]


class NativeUnavailable(RuntimeError):
    """Practice cannot be read right now. Nothing was written."""


@dataclass(frozen=True)
class CheckItem:
    """The Practice question a check re-attempts, as the check view may show it."""

    entry_id: int
    kind: Literal["objective", "prose"]
    question: str
    question_type: str
    options: dict[str, str] | None
    multi: bool
    correct_answer: str
    explanation: str
    version: int
    last_review_at: float | None
    entry: Mapping[str, Any] = field(repr=False, compare=False, default_factory=dict)

    def grade(self, answer: str) -> bool | None:
        """`True` or `False` for an objective item; `None` when Practice cannot grade it."""
        return check_answer(dict(self.entry), answer)


@dataclass(frozen=True)
class CheckOp:
    """One Practice write, built only from the outcome row (never from the request)."""

    owner_id: str
    review_id: str
    revision: int
    native_request_id: str
    entry_id: int
    answer: str
    rating: str
    self_report: bool
    origin: dict

    @classmethod
    def from_frozen(
        cls,
        frozen: Mapping[str, Any],
        *,
        owner_id: str | None = None,
        review_id: str | None = None,
        revision: int | None = None,
    ) -> CheckOp:
        """From `submit_check`/`rate`/`pending_outcomes` output (the ledger's frozen payload)."""
        payload = frozen["payload"]
        return cls(
            owner_id=owner_id if owner_id is not None else frozen["owner_id"],
            review_id=review_id if review_id is not None else frozen["review_id"],
            revision=revision if revision is not None else frozen["revision"],
            native_request_id=frozen["native_request_id"],
            entry_id=frozen["entry_id"],
            answer=payload["answer"],
            rating=payload["rating"],
            self_report=bool(payload["self_report"]),
            origin=dict(payload["origin"]),
        )


@dataclass(frozen=True)
class NativeResult:
    """Outcome of one resolution under the key (section 8.1).

    The port commits tx2 itself, before it releases the key, so `recorded` and `refused` are
    already the link's terminal state and `link` is the ledger's view of it. `late` means the
    event was found under the key after a refusal path (access, content or expiry changed).
    `refused` means no event exists and none can be written afterwards. `transient` leaves the
    link `pending` for the next poll (key wait expired, store busy, ledger busy).
    """

    kind: Literal["recorded", "refused", "transient"]
    rating: str | None = None
    correct: bool | None = None
    native_due_at: float | None = None
    access_checked_at: float | None = None
    late: bool = False
    replayed: bool = False
    refusal: Literal["native_conflict", "native_source_unavailable", "access_lost"] | None = None
    reason: str = ""
    attempts: int = 1
    integrity: str | None = None
    link: dict | None = field(default=None, compare=False, repr=False)

    @property
    def log_result(self) -> str:
        if self.kind == "recorded" and self.replayed:
            return "replayed"
        return self.kind


def _entry_id(pin: Mapping[str, Any]) -> int | None:
    item = pin.get("item_id")
    if (
        pin.get("kind") != "practice"
        or pin.get("resource_id")
        or not isinstance(item, str)
        or len(item) > 19
        or not item.isascii()
        or not item.isdecimal()
        or str(int(item)) != item
        or not 0 < int(item) <= _MAX_SQLITE_ID
    ):
        return None
    return int(item)


def _finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class _Key:
    """One native request id's lock and the number of resolvers that hold a reference to it."""

    __slots__ = ("lock", "refs")

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.refs = 0


def _noop(*_args: object) -> None:
    return None


@dataclass(frozen=True)
class _Refuse:
    """A cause that forbids the write: the resolver must still look for an event first."""

    refusal: Literal["native_conflict", "access_lost"]


class PracticeCheckPort:
    """Bindability, read-only check item, native supersession and the Practice write.

    Every Practice write of a check, and every `pending -> refused` transition of its link, go
    through `record` or `settle`, which serialise on a per-`native_request_id` lock taken inside
    one worker thread (FIRST_SLICE.md 8.1, AC-64). Under the key the resolver reads the link
    from the ledger it is given, acts only while the link is `pending`, and commits tx2 before it
    releases the key. A refusal reads the Practice event first, in the owner's content-free
    bookkeeping scope, and is committed under the key, so a terminal refusal is backed by the
    guarantee that no Practice event for that key can be written afterwards.

    `member_check(owner_id, workspace_id)` answers the pilot-membership half of the access
    recheck from a fresh profile read: `True` allowed, `False` a definite denial (removed from
    the pilot, recorded age below 18), `None` unknown or paused (the write waits).
    `key_wait_seconds` bounds how long a resolver waits for a key held by another resolver; a
    wait that expires is transient and never a refusal. `crash(label)` is the owner's test hook,
    called under the key at `after_practice` and `after_tx2`.

    Every new Practice transaction, a version-conflict retry included, needs its own final
    admission (6.9 step 7, 8.1 item 2): current account and workspace, pilot membership and the
    source just re-resolved. `admission_mark(owner_id, workspace_id)` and
    `admission_confirm(owner_id, workspace_id, token)` order that decision against observed
    revocation: the mark answers `(checked_at, token)`, or `None` while the member has an open
    observed revoked interval; the confirm answers whether no revocation of the member was
    observed since the mark. The owner takes both under its revoked-interval mutex, which covers
    in-memory state only. Without them (a port built alone) every mark passes.

    Test hooks (no-ops by default): `before_final_admission(key)` runs before the source
    validation and each final admission; `after_version_rollback(key)`
    after a version-conflict rollback, before the retry's admission; `before_practice_commit(key)`
    after the admission and its persisted `access_checked_at`, immediately before the Practice
    transaction; `key_waiting(key)` in a resolver that found the key held, just before it waits.
    """

    def __init__(
        self,
        access,
        member_check: Callable[[str, str], bool | None],
        *,
        clock: Callable[[], float] = time.time,
        key_wait_seconds: float = 5.0,
        crash: Callable[[str], None] = _noop,
        admission_mark: Callable[[str, str], tuple[float, object] | None] | None = None,
        admission_confirm: Callable[[str, str, object], bool] | None = None,
    ) -> None:
        self.access = access
        self._member_check = member_check
        self._clock = clock
        self.key_wait_seconds = key_wait_seconds
        self._crash = crash
        self._keys: dict[str, _Key] = {}
        self._keys_mutex = threading.Lock()
        self._inflight = 0
        self._idle = threading.Condition()
        self._resolver_epoch: object | None = object()
        self._release_owner: Callable[[], None] | None = None
        self._admission_mark = admission_mark or (lambda _owner, _workspace: (self._clock(), None))
        self._admission_confirm = admission_confirm or (lambda _owner, _workspace, _token: True)
        self.before_final_admission: Callable[[str], None] = _noop
        self.after_version_rollback: Callable[[str], None] = _noop
        self.before_practice_commit: Callable[[str], None] = _noop
        self.key_waiting: Callable[[str], None] = _noop

    # -- scoped reads, in the caller's verified scope (the foreground request) --

    @staticmethod
    def _store(workspace_id: str) -> PracticeStore:
        scope = get_workspace_scope()
        if scope is None or scope.workspace_id != workspace_id:
            raise NativeUnavailable("scope")
        try:
            return PracticeStore(get_path_service().get_chat_history_db())
        except (WorkspaceError, OSError) as exc:
            raise NativeUnavailable("store") from exc

    @classmethod
    def _read_item(cls, workspace_id: str, entry_id: int) -> dict | None:
        store = cls._store(workspace_id)
        try:
            return store.read_check_item(entry_id)
        except (sqlite3.Error, OSError) as exc:
            raise NativeUnavailable("practice") from exc

    @staticmethod
    def _foreign(item: dict, workspace_id: str) -> bool:
        return item["session_workspace"] not in (None, workspace_id)

    async def bind_reason(self, workspace_id: str, pin: Mapping[str, Any]) -> Binding:
        """Why a practice-sourced review binds, or does not bind, to the native check."""
        entry_id = _entry_id(pin)
        if entry_id is None:
            return "not_practice"
        try:
            item = await asyncio.to_thread(self._read_item, workspace_id, entry_id)
        except NativeUnavailable:
            return "entry_unreadable"
        if item is None or item["withdrawn"]:
            return "withdrawn"
        if self._foreign(item, workspace_id):
            return "entry_unreadable"
        from deeptutor.app.study_review_learning_source import resolve_learning_review_source

        try:
            source = await resolve_learning_review_source(workspace_id, dict(pin))
        except StudySourceUnavailable as exc:
            return "withdrawn" if exc.code == "withdrawn" else "entry_unreadable"
        return "bound" if source["digest"] == pin.get("digest") else "withdrawn"

    async def bindable(self, workspace_id: str, pin: Mapping[str, Any]) -> bool:
        return await self.bind_reason(workspace_id, pin) == "bound"

    async def check_item(self, workspace_id: str, pin: Mapping[str, Any]) -> CheckItem:
        """Read the entry without writing. Raises `NativeUnavailable` or `StudySourceUnavailable`."""
        entry_id = _entry_id(pin)
        if entry_id is None:
            raise StudySourceUnavailable()
        item = await asyncio.to_thread(self._read_item, workspace_id, entry_id)
        if item is None or item["withdrawn"]:
            raise StudySourceUnavailable("withdrawn")
        if self._foreign(item, workspace_id):
            raise StudySourceUnavailable()
        return self._build_item(entry_id, item)

    @staticmethod
    def _build_item(entry_id: int, item: dict) -> CheckItem:
        try:
            gradable = check_answer(item, "") is not None
            options = None
            if gradable:
                import json

                parsed = json.loads(item.get("options_json") or "{}")
                options = {str(key): str(value) for key, value in parsed.items()}
        except (ValueError, TypeError, AttributeError) as exc:
            raise NativeUnavailable("malformed") from exc
        return CheckItem(
            entry_id=entry_id,
            kind="objective" if gradable else "prose",
            question=item["question"] or "",
            question_type=item["question_type"] or "",
            options=options,
            multi=item["question_type"] in _MULTI,
            correct_answer=item["correct_answer"] or "",
            explanation=item["explanation"] or "",
            version=item["version"],
            last_review_at=item["last_review_at"],
            entry=dict(item),
        )

    def read_native_since(
        self, workspace_id: str, entry_id: int, since: float, *, exclude: tuple[str, int]
    ) -> float | None:
        store = self._store(workspace_id)
        try:
            return store.read_native_reviews_since(entry_id, since, exclude_origin=exclude)
        except (sqlite3.Error, OSError) as exc:
            raise NativeUnavailable("practice") from exc

    async def native_since(
        self, workspace_id: str, entry_id: int, since: float, *, exclude: tuple[str, int]
    ) -> float | None:
        """Latest native review of the entry after `since`, ignoring this revision's own check.

        `exclude` is the `(review_id, revision)` whose guided event never supersedes itself.
        """
        return await asyncio.to_thread(
            self.read_native_since, workspace_id, entry_id, since, exclude=exclude
        )

    async def practised_at(
        self,
        workspace_id: str,
        pin: Mapping[str, Any],
        since: float | None,
        *,
        exclude: tuple[str, int],
    ) -> float | None:
        """When the pinned entry was last reviewed natively after `since`, for the learner view.

        `None` when it was not, when `since` is unknown, when the pin is no Practice entry, or
        when Practice cannot be read right now: this read is a hint, never a reason to refuse.
        """
        entry_id = _entry_id(pin)
        if entry_id is None or since is None:
            return None
        try:
            return await self.native_since(workspace_id, entry_id, since, exclude=exclude)
        except (NativeUnavailable, sqlite3.Error, OSError):
            return None

    # -- reads in a member's own scope (loop, expiry, verification, summary) --

    @contextmanager
    def member_scope(self, owner_id: str, workspace_id: str, *, write: bool = False):
        """A token-free scope for the member. Raises `AccessError` on any denial."""
        with self.access.current_account(owner_id, workspace_id, write=write):
            yield self._store(workspace_id)

    @contextmanager
    def bookkeeping_scope(self, owner_id: str, workspace_id: str):
        """The owner's content-free bookkeeping scope: read-only, no account or archive predicate.

        It exists so a refusal can ask Practice for the event under a key after the account lost
        its authority (disabled, learning policy, workspace archived). It opens the owner's
        workspace store and nothing else; callers read identifiers, rating, correctness and due
        date only. An adapter without `bookkeeping_account` falls back to the read-only account
        scope.
        """
        opener = getattr(self.access, "bookkeeping_account", None) or self.access.current_account
        with opener(owner_id, workspace_id, write=False):
            yield self._store(workspace_id)

    @staticmethod
    def event_view(event: Mapping[str, Any], *, self_report: bool | None = None) -> dict | None:
        """Reduce a Practice event to what tx2 stores, or raise `ValueError` when malformed."""
        outcome = event.get("outcome")
        if not isinstance(outcome, dict) or event.get("rating") not in _RATINGS:
            raise ValueError("Malformed Practice event")
        due = outcome.get("due_at")
        if due is not None and not _finite(due):
            raise ValueError("Malformed Practice event")
        correct = outcome.get("correct")
        if correct is not None and type(correct) is not bool:
            raise ValueError("Malformed Practice event")
        if self_report is False and correct is None:
            raise ValueError("An objective event needs a grade")
        return {
            "rating": event["rating"],
            "correct": correct,
            "native_due_at": None if due is None else float(due),
        }

    def read_event(self, owner_id: str, workspace_id: str, native_request_id: str) -> dict | None:
        """The Practice event under a key, in the owner's bookkeeping scope, or `None`.

        Raises `AccessError`, `NativeUnavailable` or `sqlite3.Error` when it cannot be read: an
        unreadable store is never evidence that no event exists.
        """
        with self.bookkeeping_scope(owner_id, workspace_id) as store:
            try:
                return store.read_event(native_request_id)
            except (sqlite3.Error, OSError) as exc:
                raise NativeUnavailable("practice") from exc

    def read_native_for(
        self,
        owner_id: str,
        workspace_id: str,
        entry_id: int,
        since: float,
        *,
        exclude: tuple[str, int],
    ) -> float | None:
        with self.member_scope(owner_id, workspace_id):
            return self.read_native_since(workspace_id, entry_id, since, exclude=exclude)

    def read_first_native_after(
        self, owner_id: str, workspace_id: str, entry_id: int, after: float
    ) -> dict | None:
        with self.member_scope(owner_id, workspace_id) as store:
            try:
                return store.read_first_native_review_after(entry_id, after)
            except (sqlite3.Error, OSError) as exc:
                raise NativeUnavailable("practice") from exc

    def count_origins(self, owner_id: str, workspace_id: str, since: float) -> dict[str, int]:
        """Practice events since `since` by origin kind: guided checks versus origin-free."""
        with self.member_scope(owner_id, workspace_id) as store:
            try:
                with store.connect() as conn:
                    rows = conn.execute(
                        """SELECT json_extract(outcome_json, '$.origin.kind') AS kind, count(*)
                           FROM practice_review_events WHERE reviewed_at >= ? GROUP BY 1""",
                        (since,),
                    ).fetchall()
            except (sqlite3.Error, OSError) as exc:
                raise NativeUnavailable("practice") from exc
        counts = {"guided_check": 0, "none": 0, "other": 0}
        for kind, n in rows:
            counts["none" if kind is None else kind if kind in counts else "other"] += n
        return counts

    # -- the Practice write and its refusal paths, under one key (8.1) --

    def _enter(self, key: str) -> _Key:
        with self._keys_mutex:
            entry = self._keys.get(key)
            if entry is None:
                entry = self._keys[key] = _Key()
            entry.refs += 1
            return entry

    def _leave(self, key: str, entry: _Key) -> None:
        with self._keys_mutex:
            entry.refs -= 1
            if entry.refs == 0 and self._keys.get(key) is entry:
                del self._keys[key]

    def key_count(self) -> int:
        """How many keys are held or awaited right now (zero when nothing resolves)."""
        with self._keys_mutex:
            return len(self._keys)

    async def record(
        self, workspace_id: str, pin: Mapping[str, Any], op: CheckOp, ledger
    ) -> NativeResult:
        """Make (or replay) the one Practice write of a check and commit tx2 under the key."""
        return await self._resolve(workspace_id, pin, op, ledger, None)

    async def settle(
        self,
        workspace_id: str,
        op: CheckOp,
        ledger,
        refusal: Literal["native_source_unavailable", "access_lost"] = "native_source_unavailable",
    ) -> NativeResult:
        """Resolve a link without any new write: its review expired or its owner lost the pilot.

        Through the same key as the writer: the event under the key wins; otherwise the link is
        refused with `refusal`, committed before the key is released.
        """
        return await self._resolve(workspace_id, None, op, ledger, refusal)

    def drain(self, timeout: float) -> bool:
        """Wait, for at most `timeout` seconds, until no resolver thread is running."""
        with self._idle:
            return self._idle.wait_for(lambda: self._inflight == 0, timeout)

    def resume_resolving(self) -> None:
        with self._idle:
            if self._resolver_epoch is None:
                self._resolver_epoch = object()

    def stop_resolving(self, release_owner: Callable[[], None]) -> None:
        """Close admission and release the store owner after the actual threads finish."""
        with self._idle:
            self._resolver_epoch = None
            if self._inflight:
                self._release_owner = release_owner
            else:
                release_owner()

    def _counted(self, epoch: object | None, *args) -> NativeResult:
        with self._idle:
            if epoch is None or epoch is not self._resolver_epoch:
                return NativeResult("transient", reason="service_stopping")
            self._inflight += 1
        try:
            return self.resolve_sync(*args)
        finally:
            with self._idle:
                self._inflight -= 1
                if self._inflight == 0:
                    release_owner, self._release_owner = self._release_owner, None
                    try:
                        if release_owner is not None:
                            release_owner()
                    finally:
                        self._idle.notify_all()

    async def _resolve(self, workspace_id, pin, op: CheckOp, ledger, settle_as) -> NativeResult:
        started = time.monotonic()
        with self._idle:
            epoch = self._resolver_epoch
        result = await asyncio.to_thread(
            self._counted, epoch, workspace_id, pin, op, ledger, settle_as
        )
        logger.info(
            "study_review.native_write",
            extra={
                "event": "study_review.native_write",
                "review_id": op.review_id,
                "revision": op.revision,
                "native_request_id": op.native_request_id,
                "result": result.log_result,
                "attempt": result.attempts,
                "duration_ms": int((time.monotonic() - started) * 1000),
            },
        )
        return result

    def resolve_sync(
        self,
        workspace_id: str,
        pin: Mapping[str, Any] | None,
        op: CheckOp,
        ledger,
        settle_as=None,
        *,
        stopped_store: PracticeStore | None = None,
    ) -> NativeResult:
        """The whole resolution in one worker thread, holding the key of `native_request_id`.

        The lock is taken and released here, never by the awaiting coroutine, so cancelling the
        request cannot release it, or skip tx2, while this thread can still commit.
        """
        key = op.native_request_id
        entry = self._enter(key)
        try:
            if not entry.lock.acquire(blocking=False):
                self.key_waiting(key)
                if not entry.lock.acquire(timeout=self.key_wait_seconds):
                    return NativeResult("transient", reason="key_wait")
            try:
                return self._under_key(
                    workspace_id, pin, op, ledger, settle_as, stopped_store=stopped_store
                )
            finally:
                entry.lock.release()
        finally:
            self._leave(key, entry)

    def _under_key(self, workspace_id, pin, op: CheckOp, ledger, settle_as, *, stopped_store=None):
        try:
            link = ledger.outcome_link(op.review_id, op.revision, op.native_request_id)
        except Exception as exc:
            return self._ledger_down("read", exc)
        if link is None or (link["owner_id"], link["workspace_id"]) != (op.owner_id, workspace_id):
            return NativeResult("transient", reason="no_link")
        if link["state"] != "pending":
            return self._terminal(ledger, link)  # another resolver already settled it
        op = CheckOp.from_frozen(link)  # the payload comes from the outcome row only
        if stopped_store is not None:
            try:
                event = stopped_store.read_event(op.native_request_id)
            except (sqlite3.Error, OSError):
                return NativeResult("transient", reason="practice")
            if event is None:
                return NativeResult("transient", reason="event_missing")
            return self._record_from_event(ledger, op, link, event, late=True)
        if settle_as is not None:
            return self._refuse(workspace_id, op, link, ledger, settle_as)
        try:
            with self.access.current_account(op.owner_id, workspace_id, write=True):
                step = self._write_in_scope(workspace_id, pin, op, link, ledger)
        except AccessError as exc:
            if exc.code in DEFINITE_DENIALS:
                step = _Refuse("access_lost")
            else:
                return NativeResult("transient", reason=exc.code)
        except (WorkspaceError, sqlite3.Error, OSError):
            return NativeResult("transient", reason="practice")
        if isinstance(step, _Refuse):
            return self._refuse(workspace_id, op, link, ledger, step.refusal)
        return step

    @classmethod
    def reconcile_stopped_copy(cls, ledger, reference, store: PracticeStore) -> NativeResult:
        """Settle from a validated paired copy behind the same key and tx2 path."""
        review, revision, key = (
            reference["id"],
            reference["revision"],
            reference["native_request_id"],
        )
        link = ledger.outcome_link(review, revision, key)
        if link is None or link["state"] != "pending":
            return NativeResult("transient", reason="no_pending_link")
        port = cls(None, lambda *_: False)
        return port.resolve_sync(
            reference["workspace_id"], None, CheckOp.from_frozen(link), ledger, stopped_store=store
        )

    @staticmethod
    def _ledger_down(what: str, exc: Exception) -> NativeResult:
        logger.warning(
            "Study review ledger could not %s a native link (%s)", what, type(exc).__name__
        )
        return NativeResult("transient", reason="ledger")

    @staticmethod
    def _terminal(ledger, link: dict) -> NativeResult:
        try:
            view = ledger.outcome(
                link["owner_id"], link["workspace_id"], link["review_id"], link["revision"]
            )
        except Exception as exc:
            return PracticeCheckPort._ledger_down("read", exc)
        if link["state"] == "recorded":
            return NativeResult(
                "recorded",
                rating=view["rating"],
                correct=view["correct"],
                native_due_at=view["native_due_at"],
                access_checked_at=link["access_checked_at"],
                late=link["late"],
                replayed=True,
                link=view,
            )
        return NativeResult("refused", refusal=link["refusal"], link=view)

    def _fresh_item(
        self, store, workspace_id: str, pin, op: CheckOp
    ) -> dict | NativeResult | _Refuse:
        """The entry's version, then the digest recheck that must still match it (6.8, AC-4).

        The version is read before the digest, so a later edit of the question, options or key
        bumps the version Practice compares at the write, and an earlier edit fails the digest.
        """
        entry_id = _entry_id(pin or {})
        if entry_id is None or entry_id != op.entry_id:
            return _Refuse("native_conflict")
        item = store.read_check_item(entry_id)
        if item is None or item["withdrawn"] or self._foreign(item, workspace_id):
            return _Refuse("native_conflict")
        from deeptutor.app.study_review_learning_source import (
            _resolve as resolve_learning_review_source_sync,
        )

        try:
            source = resolve_learning_review_source_sync(workspace_id, dict(pin))
        except StudySourceUnavailable as exc:
            if exc.code == "withdrawn":
                return _Refuse("native_conflict")
            return NativeResult("transient", reason="source_unreadable")
        if source["digest"] != pin.get("digest"):
            return _Refuse("native_conflict")
        return item

    def _write_in_scope(
        self, workspace_id: str, pin, op: CheckOp, link: dict, ledger
    ) -> NativeResult | _Refuse:
        """Preflight, the source check, then the one new write; a replay of a committed event is
        content-free reconciliation under the original key and no write."""
        try:
            store = self._store(workspace_id)
            allowed = self._member_check(op.owner_id, workspace_id)
            if allowed is None:
                return NativeResult("transient", reason="pilot_unavailable")
            if allowed is False:
                return _Refuse("access_lost")
            event = store.read_event(op.native_request_id)
            if event is not None:
                # Committed earlier (a cut between the Practice commit and tx2): no new write,
                # and the witness persisted for that commit is kept, never replaced.
                source_is_current = isinstance(self._fresh_item(store, workspace_id, pin, op), dict)
                return self._record_from_event(
                    ledger,
                    op,
                    link,
                    event,
                    late=link["access_checked_at"] is None or not source_is_current,
                )
            return self._practice_review(store, workspace_id, pin, op, link, ledger)
        except NativeUnavailable:
            return NativeResult("transient", reason="practice")
        except (sqlite3.Error, OSError):
            return NativeResult("transient", reason="practice")

    def _authority(self, owner_id: str, workspace_id: str) -> NativeResult | _Refuse | None:
        """Current account, workspace and pilot membership from fresh reads; `None` allows."""
        try:
            with self.access.current_account(owner_id, workspace_id, write=True):
                pass
        except AccessError as exc:
            if exc.code in DEFINITE_DENIALS:
                return _Refuse("access_lost")
            return NativeResult("transient", reason=exc.code)
        except (WorkspaceError, OSError):
            return NativeResult("transient", reason="workspace_unavailable")
        allowed = self._member_check(owner_id, workspace_id)
        if allowed is None:
            return NativeResult("transient", reason="pilot_unavailable")
        if allowed is False:
            return _Refuse("access_lost")
        return None

    def _admit(self, workspace_id: str, op: CheckOp, ledger) -> NativeResult | _Refuse | None:
        """The final admission of one new Practice transaction (6.9 step 7); `None` admits.

        It runs after the source was re-resolved for this transaction. The account, workspace and
        membership reads happen outside the owner's mutex; the mark and the confirm take it for
        in-memory state only. A revocation observed before the mark denies; one observed between
        the mark and the confirm (the persisted witness lies between them) stops the write; one
        observed after the confirm meets an admitted transaction, which may finish. A stopped
        admission is decided again from current state: a definite denial takes the keyed refusal
        path (the event read first), anything else leaves the link pending.
        """
        key = op.native_request_id
        denied = self._authority(op.owner_id, workspace_id)
        if denied is not None:
            return denied
        mark = self._admission_mark(op.owner_id, workspace_id)
        if mark is None:
            return self._authority(op.owner_id, workspace_id) or NativeResult(
                "transient", reason="revocation_observed"
            )
        checked_at, token = mark
        try:
            noted = ledger.note_access_check(op.review_id, op.revision, key, checked_at)
        except Exception as exc:
            return self._ledger_down("note the access check of", exc)
        if not noted:
            return NativeResult("transient", reason="no_link")
        if not self._admission_confirm(op.owner_id, workspace_id, token):
            return self._authority(op.owner_id, workspace_id) or NativeResult(
                "transient", reason="revocation_observed"
            )
        return None

    def _practice_review(self, store, workspace_id, pin, op: CheckOp, link, ledger):
        for attempt in range(1, _VERSION_RETRIES + 2):
            # An admission belongs to one Practice transaction: each retry earns its own.
            self.before_final_admission(op.native_request_id)
            item = self._fresh_item(store, workspace_id, pin, op)
            if not isinstance(item, dict):
                return item
            refused = self._admit(workspace_id, op, ledger)
            if refused is not None:
                return refused
            self.before_practice_commit(op.native_request_id)
            try:
                outcome = store.review(
                    op.entry_id,
                    op.native_request_id,
                    item["version"],
                    op.rating,
                    op.answer,
                    self_report=op.self_report,
                    origin=op.origin,
                )
            except ReviewConflict:
                self.after_version_rollback(op.native_request_id)
                event = store.read_event(op.native_request_id)
                if event is not None:
                    return self._record_from_event(ledger, op, link, event, late=True)
                continue
            except (LookupError, ValueError):
                return _Refuse("native_conflict")
            self._crash("after_practice")
            result = self._commit(
                ledger,
                op,
                outcome["rating"],
                outcome.get("correct"),
                outcome.get("due_at"),
                late=False,
                attempts=attempt,
            )
            if result.kind == "recorded":
                self._crash("after_tx2")
            return result
        return NativeResult("transient", reason="version_race", attempts=_VERSION_RETRIES + 1)

    def _commit(
        self,
        ledger,
        op: CheckOp,
        rating,
        correct,
        due,
        *,
        late: bool,
        attempts: int = 1,
        replayed: bool = False,
        integrity: str | None = None,
    ) -> NativeResult:
        """tx2 under the key. A failure leaves the link `pending` behind its event."""
        try:
            view = ledger.record_outcome(
                op.review_id,
                op.revision,
                op.native_request_id,
                rating,
                correct,
                due,
                late=late,
            )
        except Exception as exc:
            return self._ledger_down("record", exc)
        return NativeResult(
            "recorded",
            rating=view["rating"],
            correct=view["correct"],
            native_due_at=view["native_due_at"],
            late=late,
            replayed=replayed,
            attempts=attempts,
            integrity=integrity,
            link=view,
        )

    def _record_from_event(
        self, ledger, op: CheckOp, link: dict, event: dict, *, late: bool
    ) -> NativeResult:
        """Record the link from an event that exists under the key (replay or late)."""
        mismatch = self._mismatch(event, op)
        try:
            view = self.event_view(event, self_report=op.self_report)
        except ValueError:
            self._log_integrity(op.native_request_id, "payload_mismatch")
            return NativeResult("transient", reason="malformed_event", integrity="payload_mismatch")
        if mismatch:
            self._log_integrity(op.native_request_id, "payload_mismatch")
            if getattr(ledger, "strict_native_evidence", False):
                return NativeResult(
                    "transient", reason="conflicting_event", integrity="payload_mismatch"
                )
        result = self._commit(
            ledger,
            op,
            view["rating"],
            None if op.self_report else view["correct"],
            view["native_due_at"],
            late=late or mismatch,
            replayed=True,
            integrity="payload_mismatch" if mismatch else None,
        )
        if result.kind == "recorded":
            self._crash("after_tx2")
        return result

    @staticmethod
    def _mismatch(event: dict, op: CheckOp) -> bool:
        outcome = event.get("outcome") if isinstance(event.get("outcome"), dict) else {}
        return (
            event.get("entry_id"),
            event.get("rating"),
            event.get("answer"),
            bool(outcome.get("self_report")),
            outcome.get("origin"),
        ) != (op.entry_id, op.rating, op.answer, op.self_report, op.origin)

    @staticmethod
    def _log_integrity(native_request_id: str, kind: str) -> None:
        logger.error(
            "study_review.native_integrity",
            extra={
                "event": "study_review.native_integrity",
                "native_request_id": native_request_id,
                "kind": kind,
            },
        )

    def _refuse(
        self, workspace_id: str, op: CheckOp, link: dict, ledger, refusal: str
    ) -> NativeResult:
        """Refuser (8.1 item 3): the event under the key wins; else commit the refusal under it."""
        try:
            event = self.read_event(op.owner_id, workspace_id, op.native_request_id)
        except AccessError as exc:
            # Even a definite denial (no account record, workspace not in the catalog) is no
            # proof that no event exists: the Practice store sits under the workspace directory
            # and survives a missing or misdirected identity file. The link stays pending; the
            # erasure sweep removes the rows of an account that is really gone (8.6).
            return NativeResult("transient", reason=exc.code)
        except (NativeUnavailable, WorkspaceError, sqlite3.Error, OSError):
            return NativeResult("transient", reason="practice")  # absence is not established
        if event is not None:
            return self._record_from_event(ledger, op, link, event, late=True)
        try:
            view = ledger.refuse_outcome(op.review_id, op.revision, op.native_request_id, refusal)
        except Exception as exc:
            return self._ledger_down("refuse", exc)
        return NativeResult("refused", refusal=refusal, link=view)
