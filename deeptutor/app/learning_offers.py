"""Adult-pilot study suggestions evaluated from native learning schedules."""

import asyncio
from contextlib import contextmanager, suppress
from datetime import datetime
from hashlib import sha256
import json
import logging
from pathlib import Path
import sqlite3
import time
from typing import Annotated, Literal
from urllib.parse import quote, urlencode

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from deeptutor.services.learning_offer_store import (
    UNDOABLE,
    LearningOfferConflict,
    LearningOfferPreferences,
    LearningOfferStore,
    OfferAction,
    OfferPhase,
    SignalKind,
)
from deeptutor.services.path_service import get_path_service
from deeptutor.services.responsibility.access import AccessError

from .learning_offer_signals import OfferSignal, OfferSourceUnavailable, find_signal, scan_signals

logger = logging.getLogger(__name__)
_PROFILE_BYTES = 128 * 1024
_SCAN_INTERVAL = 60


class LearningOffersUnavailable(RuntimeError):
    """This enrollment or authorized workspace is no longer available."""


def recorded_age_refused(account_id: str) -> bool:
    """OD-22: refuse a pilot member whose recorded `learner_profile.age` is below 18.

    No recorded age is not a refusal: the operator attests adulthood before enrollment (E10),
    and the self-editable field proves nothing about adults. A present but malformed value is
    refused. An unreadable account record is not read as an age; the native access check that
    runs with every member check fails closed on the same record.
    """
    from deeptutor.multi_user import identity

    try:
        found = identity.read_current_native_record(account_id)
    except identity.NativeIdentityStorageError:
        return False
    profile = found[1].get("learner_profile") if found else None
    if not isinstance(profile, dict) or "age" not in profile or profile["age"] is None:
        return False
    age = profile["age"]
    return type(age) is not int or age < 18


class _OfferPilotMember(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    account_id: str = Field(min_length=1, max_length=128)
    workspace_id: str = Field(max_length=128)
    adult_confirmed: bool


class _OfferPilot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    version: int = Field(ge=1, le=1)
    mode: Literal["shadow", "visible"]
    starts_at: datetime
    ends_at: datetime
    seed: str = Field(min_length=1, max_length=128)
    holdout_percent: int = Field(default=20, ge=1, le=99)
    members: list[_OfferPilotMember] = Field(max_length=100)

    def active(self, now: float) -> bool:
        return self.starts_at.timestamp() <= now < self.ends_at.timestamp()

    def phase(self, account_id: str, workspace_id: str) -> OfferPhase | None:
        if not any(
            (member.account_id, member.workspace_id) == (account_id, workspace_id)
            for member in self.members
        ):
            return None
        if self.mode == "shadow":
            return "shadow"
        key = "\0".join((self.seed, account_id, workspace_id)).encode()
        percentile = int.from_bytes(sha256(key).digest()[:8], "big") % 100
        return "holdout" if percentile < self.holdout_percent else "visible"


class LearningOfferItem(BaseModel):
    id: str
    kind: SignalKind
    status: Literal["available", "snoozed"]
    version: int
    title: str
    source_title: str
    due_at: float
    checked_at: float
    evidence_at: float | None
    wake_at: float | None


class LearningOfferHistoryItem(BaseModel):
    id: int
    offer_id: str
    kind: SignalKind
    status: str
    reason: str
    at: float
    title: str | None
    undo_version: int | None


class LearningOfferSourceCheck(BaseModel):
    kind: SignalKind
    status: Literal["pending", "checked", "unavailable"]
    checked_at: float | None


class LearningOfferView(BaseModel):
    phase: OfferPhase
    preferences: LearningOfferPreferences
    items: list[LearningOfferItem]
    history: list[LearningOfferHistoryItem]
    sources: list[LearningOfferSourceCheck]


class LearningOfferCommand(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    action: OfferAction
    version: Annotated[int, Field(ge=1)]


class LearningOfferDisposition(BaseModel):
    href: str | None


class LearningOfferService:
    def __init__(self, home: Path, access, *, clock=time.time, age_refused=recorded_age_refused):
        self._profile_path = home / "data" / "system" / "aven" / "learning-offers-pilot.json"
        self._access = access
        self._clock = clock
        self._age_refused = age_refused
        self._worker: asyncio.Task | None = None
        self._wake = asyncio.Event()

    def _profile(self):
        try:
            if self._profile_path.is_symlink():
                return None
            with self._profile_path.open("rb") as file:
                raw = file.read(_PROFILE_BYTES + 1)
            if len(raw) > _PROFILE_BYTES:
                return None
            profile = _OfferPilot.model_validate_json(raw)
            if (
                profile.starts_at.utcoffset() is None
                or profile.ends_at.utcoffset() is None
                or profile.starts_at >= profile.ends_at
                or not all(m.adult_confirmed for m in profile.members)
                or len({(m.account_id, m.workspace_id) for m in profile.members})
                != len(profile.members)
                or not profile.active(self._clock())
            ):
                return None
            return profile
        except (OSError, ValidationError, ValueError):
            return None

    @contextmanager
    def _actor(self, proof, *, write=False):
        profile = self._profile()
        phase = profile.phase(proof.principal_id, proof.workspace_id) if profile else None
        if phase is None or self._age_refused(proof.principal_id):
            raise LearningOffersUnavailable
        with self._access.current(proof, write=write) as scope:
            if scope.archived:
                raise LearningOffersUnavailable
            yield phase, self._store(proof.principal_id, proof.workspace_id)
        if self._profile() != profile or self._age_refused(proof.principal_id):
            raise LearningOffersUnavailable
        with self._access.current(proof, write=False) as scope:
            if scope.archived:
                raise LearningOffersUnavailable

    @staticmethod
    def _store(account_id: str, workspace_id: str) -> LearningOfferStore:
        directory = get_path_service().get_workspace_dir()
        return LearningOfferStore(
            directory / "learning-offers-v1.sqlite3", account_id, workspace_id
        )

    def start(self):
        if self._worker is None and self._access.enabled():
            self._worker = asyncio.create_task(self._run(), name="aven-learning-offers")

    async def close(self):
        if self._worker is not None:
            worker, self._worker = self._worker, None
            worker.cancel()
            with suppress(asyncio.CancelledError):
                await worker

    def notify(self):
        self._wake.set()

    async def _run(self):
        while True:
            self._wake.clear()
            await asyncio.to_thread(self.evaluate_once)
            with suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), timeout=_SCAN_INTERVAL)

    def evaluate_once(self):
        profile = self._profile()
        if profile is None:
            return
        for member in profile.members:
            if self._age_refused(member.account_id):
                continue  # OD-22: a recorded minor is never evaluated
            try:
                with self._access.current_account(
                    member.account_id, member.workspace_id, write=True
                ):
                    self._evaluate(profile, member)
            except (AccessError, LearningOfferConflict, OSError, sqlite3.Error):
                # An invalid member or store must not prevent other enrolled workspaces from checking.
                logger.debug("Study suggestion check unavailable in one workspace")
            except Exception as exc:
                logger.warning(
                    "Study suggestion check failed in one workspace (%s)", type(exc).__name__
                )

    def _evaluate(self, profile, member):
        phase = profile.phase(member.account_id, member.workspace_id)
        store = self._store(member.account_id, member.workspace_id)
        preferences = store.preferences(phase)
        if not preferences.enabled or not preferences.sources:
            return
        now = self._clock()
        signals, checks = [], {}
        for kind in preferences.sources:
            try:
                signals.extend(scan_signals(kind, now=now))
                checks[kind] = "checked"
            except OfferSourceUnavailable:
                checks[kind] = "unavailable"
        included = {store.signal_id(signal) for signal in signals}
        stale = []
        for entry in store.entries(active=True):
            if entry["id"] in included or checks.get(entry["kind"]) != "checked":
                continue
            try:
                if _current_signal(entry, now) is None:
                    stale.append(entry["id"])
            except OfferSourceUnavailable:
                checks[entry["kind"]] = "unavailable"
        if self._profile() == profile:
            store.evaluate(
                preferences,
                phase,
                (s for s in signals if checks[s.kind] == "checked"),
                checks,
                now,
                stale=stale,
            )

    def view(self, proof, *, summary=False) -> LearningOfferView:
        with self._actor(proof) as (phase, store):
            return self._view(phase, store, summary=summary)

    def learner_practice(self, proof, permissions, permission_id, version, request_id, *, prepare):
        """Freeze one native item reference for this request. Resolve its title only at read."""
        from deeptutor.multi_user.entitlements import EntitlementError
        from deeptutor.multi_user.study_permissions import KIND

        account, workspace = proof.principal_id, proof.workspace_id

        def digest(signal):
            return sha256(
                json.dumps(
                    [signal.revision, signal.evidence_id, signal.title, signal.source_title],
                    ensure_ascii=False,
                ).encode()
            ).hexdigest()

        def result(row):
            if prepare and row["permission_version"] != version:
                raise EntitlementError("permission_changed")
            if row["item_id"] is None:
                return []
            signal = find_signal("practice", "", row["item_id"], now=self._clock())
            if signal is None or digest(signal) != row["source_digest"]:
                raise EntitlementError("source_withdrawn")
            return [
                LearningOfferItem(
                    id=self._store(account, workspace).signal_id(signal),
                    kind="practice",
                    status="available",
                    version=1,
                    title=signal.title,
                    source_title=signal.source_title,
                    due_at=signal.due_at,
                    checked_at=row["checked_at"],
                    evidence_at=signal.evidence_at,
                    wake_at=None,
                )
            ]

        with self._access.current(proof, write=prepare, work_kind=KIND) as scope:
            if scope.archived:
                raise LearningOffersUnavailable
            with permissions.use(account, workspace, permission_id, version) as db:
                receipt = permissions.check_receipt(db, permission_id, request_id)
                if receipt is not None:
                    answer = result(receipt)
                    self._access.verified_native_account(proof)
                    return answer
                if not prepare:
                    raise EntitlementError("check_not_found")
            now = self._clock()
            signal = min(
                scan_signals("practice", now=now), key=lambda s: (s.due_at, s.item_id), default=None
            )
            with self._access.current(proof, write=True, work_kind=KIND):
                with permissions.use(account, workspace, permission_id, version) as db:
                    receipt = permissions.check_receipt(db, permission_id, request_id)
                    if receipt is None:
                        permissions.record_check(
                            db,
                            permission_id,
                            request_id,
                            version,
                            now,
                            signal.item_id if signal else None,
                            digest(signal) if signal else None,
                        )
                        receipt = permissions.check_receipt(db, permission_id, request_id)
                    answer = result(receipt)
                    self._access.verified_native_account(proof)
                    return answer

    def save_preferences(self, proof, preferences) -> LearningOfferView:
        with self._actor(proof, write=True) as (phase, store):
            store.save_preferences(preferences, phase)
            return self._view(phase, store)

    def action(self, proof, offer_id, command: LearningOfferCommand) -> LearningOfferDisposition:
        with self._actor(proof, write=True) as (phase, store):
            if phase != "visible":
                raise LearningOffersUnavailable
            row = store.entry(offer_id)
            if row is None:
                raise LearningOffersUnavailable
            now = self._clock()
            preferences = store.preferences(phase)
            signal = None
            if command.action != "undo":
                if not preferences.enabled or row["kind"] not in preferences.sources:
                    raise LearningOfferConflict("Suggestions are turned off")
                signal = _current_signal(row, now)
                if signal is None:
                    raise LearningOfferConflict("The source changed")
            store.act(offer_id, command.version, command.action, now, preferences, signal)
            href = (
                learning_source_href(
                    signal.kind, signal.resource_id, signal.item_id, proof.workspace_id
                )
                if signal is not None and command.action == "open"
                else None
            )
            return LearningOfferDisposition(href=href)

    def review_source(self, proof, offer_id: str, version: int) -> OfferSignal:
        """Read the exact source of a currently visible offer without changing its disposition."""
        with self._actor(proof) as (phase, store):
            if phase != "visible":
                raise LearningOffersUnavailable
            row = store.entry(offer_id)
            if row is None:
                raise LearningOffersUnavailable
            now = self._clock()
            preferences = store.preferences()
            if (
                row["status"] != "available"
                or row["version"] != version
                or not preferences.enabled
                or row["kind"] not in preferences.sources
                or not preferences.in_window(now)
                or offer_id not in store.reserved(preferences.local_time(now).date().isoformat())
            ):
                raise LearningOfferConflict("The suggestion is no longer available")
            signal = _current_signal(row, now)
            current = store.entry(offer_id)
            if signal is None or current != row or store.preferences() != preferences:
                raise LearningOfferConflict("The suggestion or its source changed")
            return signal

    def _view(self, phase, store, *, summary=False):
        preferences = store.preferences(phase)
        if phase != "visible":
            return LearningOfferView(
                phase=phase, preferences=preferences, items=[], history=[], sources=[]
            )
        now = self._clock()
        reads = {row["kind"]: row for row in store.checks()}
        sources = {
            kind: LearningOfferSourceCheck(
                kind=kind,
                status=reads[kind]["status"] if kind in reads else "pending",
                checked_at=reads[kind]["checked_at"] if kind in reads else None,
            )
            for kind in preferences.sources
            if preferences.enabled
        }
        cached = {}

        def current(key, row):
            if key not in cached:
                source = sources.get(row["kind"])
                if source is None or source.status != "checked":
                    return None
                try:
                    cached[key] = _current_signal(
                        row, now, exact_evidence="evidence_id" in row.keys()
                    )
                except OfferSourceUnavailable:
                    cached[key] = None
                    sources[row["kind"]] = source.model_copy(
                        update={"status": "unavailable", "checked_at": now}
                    )
            return cached[key]

        items = []
        reserved = store.reserved(preferences.local_time(now).date().isoformat())
        if preferences.enabled:
            for row in store.entries(active=True):
                if row["status"] == "available" and (
                    row["id"] not in reserved or not preferences.in_window(now)
                ):
                    continue
                signal = current(row["id"], row)
                if signal is None:
                    continue
                items.append(
                    LearningOfferItem(
                        id=row["id"],
                        kind=signal.kind,
                        status=row["status"],
                        version=row["version"],
                        title=signal.title,
                        source_title=signal.source_title,
                        due_at=signal.due_at,
                        checked_at=row["checked_at"],
                        evidence_at=signal.evidence_at,
                        wake_at=row["wake_at"],
                    )
                )
        history = []
        for row in () if summary else store.history(visible_only=True):
            signal = current(row["offer_id"], row)
            can_undo = row["current_version"] == row["version"] and row["status"] in UNDOABLE
            history.append(
                LearningOfferHistoryItem(
                    id=row["id"],
                    offer_id=row["offer_id"],
                    kind=row["kind"],
                    status=row["status"],
                    reason=row["reason"],
                    at=row["at"],
                    title=signal.title if signal else None,
                    undo_version=row["version"] if can_undo else None,
                )
            )
        available = [item for item in items if sources[item.kind].status == "checked"]
        visible = [item for item in available if item.status == "available"][
            : preferences.daily_cap
        ]
        if store.preferences(phase).revision != preferences.revision:
            raise LearningOfferConflict("Preferences changed")
        return LearningOfferView(
            phase=phase,
            preferences=preferences,
            items=visible + [item for item in available if item.status == "snoozed"],
            history=[
                item.model_copy(update={"title": None})
                if item.kind not in sources or sources[item.kind].status != "checked"
                else item
                for item in history
            ],
            sources=list(sources.values()),
        )


def _current_signal(row, now, *, exact_evidence=True):
    signal = find_signal(row["kind"], row["resource_id"], row["item_id"], now=now)
    if (
        signal is None
        or signal.revision != row["revision"]
        or (exact_evidence and signal.evidence_id != row["evidence_id"])
    ):
        return None
    return signal


def learning_source_href(kind: SignalKind, resource_id: str, item_id: str, workspace: str) -> str:
    params = {"dt_workspace": workspace}
    if kind == "practice":
        params["question"] = item_id
        path = "/learning/practice"
    else:
        params["objective"] = item_id
        path = "/learning/mastery/" + quote(resource_id, safe="")
    return path + "?" + urlencode(params)
