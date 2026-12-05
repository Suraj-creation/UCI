"""Versioned, workspace-local consent and study suggestion dispositions."""

from collections.abc import Iterable
from contextlib import closing, contextmanager
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
import sqlite3
from typing import Annotated, Literal, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SignalKind = Literal["mastery", "practice"]
OfferPhase = Literal["shadow", "visible", "holdout"]
OfferAction = Literal[
    "open",
    "snooze_hour",
    "snooze_tomorrow",
    "dismiss",
    "already_know",
    "wrong_topic",
    "stop_kind",
    "undo",
]
UNDOABLE = frozenset({"snoozed", "dismissed", "corrected"})
ACTIVE = frozenset({"available", "snoozed"})
_APP_ID = 0x41564F46
_VERSION = 1
_DAY = 86400
_SCHEMA = (
    """CREATE TABLE scope (
        id INTEGER PRIMARY KEY CHECK(id=1), account TEXT NOT NULL, workspace TEXT NOT NULL,
        ddl_hash TEXT NOT NULL
    )""",
    """CREATE TABLE preferences (
        id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, payload TEXT NOT NULL,
        visible_consent INTEGER NOT NULL
    )""",
    """CREATE TABLE offers (
        id TEXT PRIMARY KEY, kind TEXT NOT NULL, resource_id TEXT NOT NULL, item_id TEXT NOT NULL,
        revision TEXT NOT NULL, evidence_id TEXT NOT NULL, evidence_at REAL, due_at REAL NOT NULL,
        checked_at REAL NOT NULL, status TEXT NOT NULL, reason TEXT NOT NULL,
        version INTEGER NOT NULL, wake_at REAL
    )""",
    """CREATE TABLE events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, offer_id TEXT NOT NULL REFERENCES offers,
        status TEXT NOT NULL, reason TEXT NOT NULL, at REAL NOT NULL, version INTEGER NOT NULL,
        visible INTEGER NOT NULL
    )""",
    """CREATE TABLE source_checks (
        kind TEXT PRIMARY KEY, status TEXT NOT NULL, checked_at REAL NOT NULL
    )""",
    """CREATE TABLE daily_reservations (
        phase TEXT NOT NULL, day TEXT NOT NULL, offer_id TEXT NOT NULL REFERENCES offers,
        PRIMARY KEY(phase, day, offer_id)
    )""",
    "CREATE INDEX offer_source ON offers(kind, resource_id, item_id)",
)
_DDL_HASH = sha256("\n".join(_SCHEMA).encode()).hexdigest()


class LearningOfferConflict(RuntimeError):
    """A stale command or an unrecognized ownership boundary."""


class LearningOfferPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    revision: int = Field(default=0, ge=0)
    enabled: bool = False
    sources: list[SignalKind] = Field(default_factory=lambda: ["mastery", "practice"], max_length=2)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    days: list[Annotated[int, Field(ge=0, le=6)]] = Field(
        default_factory=lambda: list(range(7)), min_length=1, max_length=7
    )
    start_minute: int = Field(default=0, ge=0, lt=1440)
    end_minute: int = Field(default=1440, gt=0, le=1440)
    daily_cap: int = Field(default=2, ge=1, le=3)

    @model_validator(mode="after")
    def validate_window(self):
        try:
            ZoneInfo(self.timezone)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Choose a supported IANA time zone.") from None
        if self.start_minute >= self.end_minute:
            raise ValueError("The time window must end after it starts.")
        if self.enabled and not self.sources:
            raise ValueError("Choose a source before turning on suggestions.")
        if len(set(self.sources)) != len(self.sources) or len(set(self.days)) != len(self.days):
            raise ValueError("Choose each source and day once.")
        return self

    def local_time(self, now: float) -> datetime:
        return datetime.fromtimestamp(now, ZoneInfo(self.timezone))

    def in_window(self, now: float) -> bool:
        local = self.local_time(now)
        minute = local.hour * 60 + local.minute
        return local.weekday() in self.days and self.start_minute <= minute < self.end_minute


class _Signal(Protocol):
    kind: SignalKind
    resource_id: str
    item_id: str
    revision: str
    evidence_id: str
    evidence_at: float | None
    due_at: float
    objective: tuple[str, str] | None


def _preferences(connection: sqlite3.Connection, phase: OfferPhase) -> LearningOfferPreferences:
    row = connection.execute(
        "SELECT payload,visible_consent FROM preferences WHERE id=1"
    ).fetchone()
    if row is None:
        return LearningOfferPreferences()
    try:
        preferences = LearningOfferPreferences.model_validate_json(row["payload"])
    except ValidationError as exc:
        raise LearningOfferConflict("Unexpected saved offer preferences") from exc
    if phase != "shadow" and not row["visible_consent"]:
        return preferences.model_copy(update={"enabled": False})
    return preferences


def _write_preferences(connection, preferences, phase):
    connection.execute(
        """INSERT INTO preferences VALUES(1,?,?,?)
           ON CONFLICT(id) DO UPDATE SET revision=excluded.revision,payload=excluded.payload,
                                        visible_consent=excluded.visible_consent""",
        (
            preferences.revision,
            preferences.model_dump_json(),
            int(preferences.enabled and phase != "shadow"),
        ),
    )


def _record(connection, offer_id, status, reason, now, version, *, visible=True):
    connection.execute(
        "INSERT INTO events(offer_id,status,reason,at,version,visible) VALUES(?,?,?,?,?,?)",
        (offer_id, status, reason, now, version, int(visible)),
    )


def _transition(connection, row, status, reason, now, wake_at=None, *, signal=None, visible=True):
    version = row["version"] + 1
    connection.execute(
        """UPDATE offers SET status=?,reason=?,version=?,wake_at=?,
           evidence_id=?,evidence_at=? WHERE id=?""",
        (
            status,
            reason,
            version,
            wake_at,
            signal.evidence_id if signal else row["evidence_id"],
            signal.evidence_at if signal else row["evidence_at"],
            row["id"],
        ),
    )
    _record(connection, row["id"], status, reason, now, version, visible=visible)


def _prune_history(connection):
    connection.execute("DELETE FROM events WHERE id < (SELECT MAX(id) - 199 FROM events)")


class LearningOfferStore:
    def __init__(self, path: Path, account: str, workspace: str) -> None:
        self.path = path
        self.scope = account, workspace

    @contextmanager
    def _transaction(self, *, write=False):
        if self.path.is_symlink():
            raise LearningOfferConflict("Unexpected offer store path")
        if not write and not self.path.is_file():
            yield None
            return
        if write:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(
            sqlite3.connect(
                self.path.absolute().as_uri() + ("?mode=rwc" if write else "?mode=ro"),
                uri=True,
                timeout=3,
                isolation_level=None,
            )
        ) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            self._ensure_scope(connection, write)
            yield connection
            connection.commit()

    def _ensure_scope(self, connection, write):
        app_id = connection.execute("PRAGMA application_id").fetchone()[0]
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if write and (app_id, version) == (0, 0):
            if connection.execute(
                "SELECT 1 FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' LIMIT 1"
            ).fetchone():
                raise LearningOfferConflict("Unexpected offer store schema")
            for statement in _SCHEMA:
                connection.execute(statement)
            connection.execute(f"PRAGMA application_id={_APP_ID}")
            connection.execute(f"PRAGMA user_version={_VERSION}")
            connection.execute("INSERT INTO scope VALUES(1,?,?,?)", (*self.scope, _DDL_HASH))
            return
        if (app_id, version) != (_APP_ID, _VERSION):
            raise LearningOfferConflict("Unexpected offer store schema")
        schema = sorted(
            row[0]
            for row in connection.execute(
                "SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%'"
            )
        )
        if schema != sorted(_SCHEMA):
            raise LearningOfferConflict("Unexpected offer store schema")
        owner = connection.execute(
            "SELECT account,workspace,ddl_hash FROM scope WHERE id=1"
        ).fetchone()
        if owner is None or tuple(owner) != (*self.scope, _DDL_HASH):
            raise LearningOfferConflict("Unexpected offer store scope or schema")

    def preferences(self, phase: OfferPhase = "visible") -> LearningOfferPreferences:
        with self._transaction() as connection:
            return (
                _preferences(connection, phase)
                if connection is not None
                else LearningOfferPreferences()
            )

    def save_preferences(
        self,
        preferences: LearningOfferPreferences,
        phase: OfferPhase = "visible",
    ) -> LearningOfferPreferences:
        with self._transaction(write=True) as connection:
            current = _preferences(connection, phase)
            if current.revision != preferences.revision:
                raise LearningOfferConflict("Preferences changed")
            updated = preferences.model_copy(update={"revision": current.revision + 1})
            _write_preferences(connection, updated, phase)
            connection.execute("DELETE FROM source_checks")
            return updated

    def entries(self, *, active=False, limit=100) -> list[sqlite3.Row]:
        with self._transaction() as connection:
            if connection is None:
                return []
            if active:
                return connection.execute(
                    """SELECT * FROM offers WHERE status IN ('available','snoozed')
                       ORDER BY due_at,id LIMIT ?""",
                    (limit,),
                ).fetchall()
            return connection.execute(
                "SELECT * FROM offers ORDER BY checked_at,id LIMIT ?", (limit,)
            ).fetchall()

    def entry(self, offer_id: str) -> sqlite3.Row | None:
        with self._transaction() as connection:
            if connection is None:
                return None
            return connection.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()

    def history(self, *, visible_only=False) -> list[sqlite3.Row]:
        with self._transaction() as connection:
            if connection is None:
                return []
            return connection.execute(
                """SELECT events.*,o.kind,o.resource_id,o.item_id,o.revision,
                          o.version AS current_version,o.status AS current_status
                   FROM events JOIN offers o ON o.id=events.offer_id
                   WHERE (?=0 OR events.visible=1) ORDER BY events.id DESC LIMIT 40""",
                (int(visible_only),),
            ).fetchall()

    def checks(self) -> list[sqlite3.Row]:
        with self._transaction() as connection:
            if connection is None:
                return []
            return connection.execute("SELECT * FROM source_checks").fetchall()

    def reserved(self, day: str, phase: OfferPhase = "visible") -> set[str]:
        with self._transaction() as connection:
            if connection is None:
                return set()
            return {
                row[0]
                for row in connection.execute(
                    "SELECT offer_id FROM daily_reservations WHERE phase=? AND day=?", (phase, day)
                )
            }

    def signal_id(self, signal: _Signal) -> str:
        fields = (*self.scope, signal.kind, signal.resource_id, signal.item_id, signal.revision)
        return sha256("\0".join(fields).encode()).hexdigest()[:32]

    def evaluate(
        self, preferences, phase: OfferPhase, signals: Iterable[_Signal], checks, now, *, stale=()
    ):
        day = preferences.local_time(now).date().isoformat()
        candidates = sorted(signals, key=lambda s: (s.due_at, s.kind, s.resource_id, s.item_id))
        mastery = {s.objective for s in candidates if s.kind == "mastery" and s.objective}
        with self._transaction(write=True) as connection:
            current = _preferences(connection, phase)
            if not current.enabled or current.revision != preferences.revision:
                return
            visible = phase == "visible"
            connection.executemany(
                """INSERT INTO source_checks VALUES(?,?,?)
                   ON CONFLICT(kind) DO UPDATE SET status=excluded.status,checked_at=excluded.checked_at""",
                [(kind, state, now) for kind, state in checks.items()],
            )
            for offer_id in stale:
                row = connection.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()
                if row is not None and row["status"] in ACTIVE:
                    _transition(connection, row, "suppressed", "stale", now, visible=visible)
            reserved = {
                row[0]
                for row in connection.execute(
                    "SELECT offer_id FROM daily_reservations WHERE phase=? AND day=?", (phase, day)
                )
            }
            for signal in candidates:
                offer_id = self.signal_id(signal)
                row = connection.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()
                if row is not None and _held(row, signal, now):
                    continue
                correction = _correction(connection, signal, now)
                status, reason = _eligibility(
                    preferences,
                    phase,
                    signal,
                    now,
                    offer_id in reserved,
                    len(reserved),
                    mastery,
                    correction,
                )
                if row is None:
                    connection.execute(
                        """INSERT INTO offers VALUES(?,?,?,?,?,?,?,?,?,?,?,1,NULL)""",
                        (
                            offer_id,
                            signal.kind,
                            signal.resource_id,
                            signal.item_id,
                            signal.revision,
                            signal.evidence_id,
                            signal.evidence_at,
                            signal.due_at,
                            now,
                            status,
                            reason,
                        ),
                    )
                    _record(connection, offer_id, status, reason, now, 1, visible=visible)
                else:
                    if (row["status"], row["reason"], row["evidence_id"]) != (
                        status,
                        reason,
                        signal.evidence_id,
                    ):
                        _transition(
                            connection, row, status, reason, now, signal=signal, visible=visible
                        )
                    connection.execute("UPDATE offers SET checked_at=? WHERE id=?", (now, offer_id))
                if reason in {"available", "shadow", "holdout"} and offer_id not in reserved:
                    connection.execute(
                        "INSERT INTO daily_reservations VALUES(?,?,?)", (phase, day, offer_id)
                    )
                    reserved.add(offer_id)
            min_day = (preferences.local_time(now).date() - timedelta(days=7)).isoformat()
            connection.execute("DELETE FROM daily_reservations WHERE day < ?", (min_day,))
            _prune_history(connection)

    def act(self, offer_id, version, action: OfferAction, now, preferences, signal=None):
        with self._transaction(write=True) as connection:
            current = _preferences(connection, "visible")
            row = connection.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()
            if row is None or current.revision != preferences.revision:
                raise LearningOfferConflict("Suggestion changed")
            replay = (
                action == "open" and row["status"] == "opened" and row["version"] == version + 1
            )
            if not replay and row["version"] != version:
                raise LearningOfferConflict("Suggestion changed")
            if action == "undo":
                if row["status"] not in UNDOABLE:
                    raise LearningOfferConflict("Suggestion changed")
                _transition(connection, row, "proposed", "undone", now)
            else:
                reserved = connection.execute(
                    "SELECT 1 FROM daily_reservations WHERE phase='visible' AND day=? AND offer_id=?",
                    (current.local_time(now).date().isoformat(), offer_id),
                ).fetchone()
                if (
                    (row["status"] != "available" and not replay)
                    or signal is None
                    or self.signal_id(signal) != offer_id
                    or signal.evidence_id != row["evidence_id"]
                    or not current.enabled
                    or row["kind"] not in current.sources
                    or not current.in_window(now)
                    or reserved is None
                ):
                    raise LearningOfferConflict("Suggestion changed")
                if replay:
                    return
                if action == "stop_kind":
                    remaining = [kind for kind in current.sources if kind != row["kind"]]
                    _write_preferences(
                        connection,
                        current.model_copy(
                            update={
                                "sources": remaining,
                                "enabled": bool(remaining),
                                "revision": current.revision + 1,
                            }
                        ),
                        "visible",
                    )
                    _transition(connection, row, "suppressed", "stopped_kind", now)
                else:
                    status, reason, wake_at = _disposition(action, current, now)
                    _transition(connection, row, status, reason, now, wake_at)
            _prune_history(connection)


def _held(row, signal, now):
    if row["status"] in {"opened", "dismissed"}:
        return True
    if row["status"] == "snoozed" or (
        row["status"] == "corrected" and row["reason"] == "already_know"
    ):
        return row["wake_at"] is not None and row["wake_at"] > now
    if row["status"] != "corrected":
        return False
    newer = (
        signal.evidence_id
        and signal.evidence_id != row["evidence_id"]
        and signal.evidence_at is not None
        and (row["evidence_at"] is None or signal.evidence_at > row["evidence_at"])
    )
    return not newer


def _correction(connection, signal, now):
    rows = connection.execute(
        """SELECT * FROM offers WHERE kind=? AND resource_id=? AND item_id=? AND status='corrected'
           ORDER BY checked_at DESC""",
        (signal.kind, signal.resource_id, signal.item_id),
    )
    return next((row["reason"] for row in rows if _held(row, signal, now)), None)


def _eligibility(preferences, phase, signal, now, reserved, count, mastery, correction):
    if not preferences.in_window(now):
        return "suppressed", "quiet_hours"
    if correction:
        return "suppressed", correction
    if signal.kind == "practice" and signal.objective in mastery:
        return "suppressed", "duplicate_objective"
    if not reserved and count >= preferences.daily_cap:
        return "suppressed", "daily_cap"
    if phase == "holdout":
        return "suppressed", "holdout"
    if phase == "shadow":
        return "proposed", "shadow"
    return "available", "available"


def _disposition(action, preferences, now):
    if action == "snooze_hour":
        return "snoozed", action, now + 3600
    if action == "snooze_tomorrow":
        tomorrow = preferences.local_time(now).replace(hour=0, minute=0, second=0, microsecond=0)
        return (
            "snoozed",
            action,
            (tomorrow + timedelta(days=1, minutes=preferences.start_minute)).timestamp(),
        )
    if action == "already_know":
        return "corrected", action, now + 14 * _DAY
    if action == "wrong_topic":
        return "corrected", action, None
    if action == "dismiss":
        return "dismissed", "dismissed", None
    return "opened", "opened", None
