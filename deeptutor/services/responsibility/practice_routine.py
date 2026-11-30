"""Canonical storage for one consented, weekday Practice routine per scope."""

from datetime import UTC, datetime, timedelta
import json
import math
from typing import Literal
from uuid import NAMESPACE_URL, uuid4, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .occurrence_policy import latest_slot, quiet_now
from .study_review_errors import StudyReviewConflict
from .study_review_ledger import _MAX_STAGE_OUTPUT_TOKENS, _MEMBER_TOKEN_CEILING

_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS study_review_routines(
        owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL, id TEXT NOT NULL UNIQUE,
        revision INTEGER NOT NULL, state TEXT NOT NULL, authority TEXT NOT NULL,
        armed_at REAL NOT NULL, config TEXT NOT NULL, PRIMARY KEY(owner_id,workspace_id)
    ) STRICT""",
    """CREATE TABLE IF NOT EXISTS study_review_routine_commands(
        routine_id TEXT NOT NULL REFERENCES study_review_routines(id) ON DELETE CASCADE,
        command_id TEXT NOT NULL, intent TEXT NOT NULL, result TEXT NOT NULL,
        PRIMARY KEY(routine_id,command_id)
    ) STRICT""",
    """CREATE TABLE IF NOT EXISTS study_review_routine_occurrences(
        routine_id TEXT NOT NULL REFERENCES study_review_routines(id) ON DELETE CASCADE,
        local_day TEXT NOT NULL, scheduled_at REAL NOT NULL, authority TEXT NOT NULL,
        revision INTEGER NOT NULL, source_digest TEXT NOT NULL, review_id TEXT,
        PRIMARY KEY(routine_id,local_day), UNIQUE(routine_id,scheduled_at)
    ) STRICT""",
)


class _PracticePin(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)
    kind: Literal["practice"]
    resource_id: Literal[""]
    item_id: str = Field(pattern=r"^[1-9][0-9]{0,18}$")
    evidence_id: Literal[""]
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class _RoutineConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    pin: _PracticePin
    zone: str = Field(min_length=1, max_length=64)
    minute_of_day: int = Field(ge=0, le=1439)
    grace_minutes: int = Field(ge=0, le=180)
    quiet_start_minute: int | None = Field(default=None, ge=0, le=1439)
    quiet_end_minute: int | None = Field(default=None, ge=0, le=1439)
    expires_at: float = Field(allow_inf_nan=False)
    max_occurrences: int = Field(ge=1, le=30)

    @field_validator("zone")
    @classmethod
    def known_zone(cls, value):
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Use an IANA time zone") from None
        return value

    @model_validator(mode="after")
    def quiet_window(self):
        start, end = self.quiet_start_minute, self.quiet_end_minute
        if (start is None) != (end is None) or (start is not None and start == end):
            raise ValueError("Quiet hours require two distinct endpoints")
        return self


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def has_routine_schema(connection):
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='study_review_routines'"
        ).fetchone()
        is not None
    )


def erase_routine_account(connection, owner):
    if has_routine_schema(connection):
        return connection.execute(
            "DELETE FROM study_review_routines WHERE owner_id=?", (owner,)
        ).rowcount
    return 0


def _lookup(connection, owner, workspace):
    return connection.execute(
        "SELECT * FROM study_review_routines WHERE owner_id=? AND workspace_id=?",
        (owner, workspace),
    ).fetchone()


def _view(row):
    return {
        "id": row["id"],
        "revision": row["revision"],
        "state": row["state"],
        **json.loads(row["config"]),
    }


def _prior(connection, row, command_id, intent):
    if row is None:
        return None
    previous = connection.execute(
        "SELECT intent,result FROM study_review_routine_commands WHERE routine_id=? AND command_id=?",
        (row["id"], command_id),
    ).fetchone()
    if previous and previous["intent"] != intent:
        raise StudyReviewConflict("Routine command changed")
    return json.loads(previous["result"]) if previous else None


def _receipt(connection, row, command_id, intent):
    result = _view(row)
    connection.execute(
        "INSERT INTO study_review_routine_commands VALUES (?,?,?,?)",
        (row["id"], command_id, intent, _encode(result)),
    )
    return result


class PracticeRoutines:
    """Canonical-only, additive records under the study-review lifetime writer."""

    supports_practice_routines = True

    def get_routine(self, owner, workspace):
        with self._transaction(write=False) as connection:
            row = _lookup(connection, owner, workspace) if has_routine_schema(connection) else None
            return _view(row) if row else None

    def routine_configuration_receipt(
        self, owner, workspace, command_id, expected_revision, config
    ):
        payload = _RoutineConfig.model_validate(config).model_dump(mode="json")
        intent = _encode(["configure", expected_revision, payload])
        with self._transaction(write=False) as connection:
            row = _lookup(connection, owner, workspace) if has_routine_schema(connection) else None
            return _prior(connection, row, command_id, intent)

    def configure_routine(self, owner, workspace, command_id, expected_revision, config):
        config = _RoutineConfig.model_validate(config)
        payload = config.model_dump(mode="json")
        intent = _encode(["configure", expected_revision, payload])
        with self._transaction(write=True) as connection:
            for statement in _SCHEMA:
                connection.execute(statement)
            row = _lookup(connection, owner, workspace)
            previous = _prior(connection, row, command_id, intent)
            if previous is not None:
                return previous
            now = self._clock()
            revision = row["revision"] if row else 0
            if expected_revision != revision or not now < config.expires_at <= now + 30 * 86400:
                raise StudyReviewConflict("Routine changed or expiry is outside the allowed window")
            authority = str(uuid4())
            if row:
                connection.execute(
                    """UPDATE study_review_routines SET revision=?,state='active',
                       authority=?,armed_at=?,config=? WHERE id=?""",
                    (revision + 1, authority, now, _encode(payload), row["id"]),
                )
            else:
                connection.execute(
                    """INSERT INTO study_review_routines
                       VALUES (?,?,?,1,'active',?,?,?)""",
                    (owner, workspace, str(uuid4()), authority, now, _encode(payload)),
                )
            return _receipt(connection, _lookup(connection, owner, workspace), command_id, intent)

    def control_routine(self, owner, workspace, command_id, expected_revision, action):
        transitions = {"pause": ("active", "paused"), "resume": ("paused", "active")}
        if action not in ("pause", "resume", "revoke"):
            raise ValueError("Unknown routine action")
        intent = _encode([action, expected_revision])
        with self._transaction(write=True) as connection:
            row = _lookup(connection, owner, workspace) if has_routine_schema(connection) else None
            previous = _prior(connection, row, command_id, intent)
            if previous is not None:
                return previous
            if row is None or row["revision"] != expected_revision or row["state"] == "revoked":
                raise StudyReviewConflict("Routine revision changed")
            now = self._clock()
            if action == "revoke":
                next_state = "revoked"
            else:
                expected, next_state = transitions[action]
                if row["state"] != expected or _view(row)["expires_at"] <= now:
                    raise StudyReviewConflict("Routine cannot make this transition")
            connection.execute(
                """UPDATE study_review_routines SET revision=revision+1, state=?, armed_at=?
                   WHERE id=?""",
                (next_state, now if action == "resume" else row["armed_at"], row["id"]),
            )
            return _receipt(connection, _lookup(connection, owner, workspace), command_id, intent)

    def admit_routine(
        self,
        owner,
        workspace,
        expected_revision,
        *,
        pin,
        title,
        criteria,
        model,
        retention_seconds,
        shadow=False,
    ):
        confirmed = _PracticePin.model_validate(pin).model_dump()
        with self._transaction(write=True) as connection:
            row = _lookup(connection, owner, workspace) if has_routine_schema(connection) else None
            if not row or row["state"] != "active" or row["revision"] != expected_revision:
                return None
            config = _RoutineConfig.model_validate_json(row["config"])
            now = self._clock()
            if now >= config.expires_at or confirmed != config.pin.model_dump():
                return None
            instant = datetime.fromtimestamp(now, UTC)
            slot = latest_slot(config, instant, weekdays=frozenset(range(5)))
            if (
                slot is None
                or slot.timestamp() < row["armed_at"]
                or instant - slot > timedelta(minutes=config.grace_minutes)
                or quiet_now(config, instant)
            ):
                return None
            day = slot.astimezone(ZoneInfo(config.zone)).date().isoformat()
            usage = connection.execute(
                """SELECT count(*) FROM study_review_routine_occurrences
                   WHERE routine_id=? AND authority=? AND review_id IS NOT NULL""",
                (row["id"], row["authority"]),
            ).fetchone()
            if not shadow and (
                usage[0] >= config.max_occurrences
                or self._reserved_tokens(connection, owner, now) + 2 * _MAX_STAGE_OUTPUT_TOKENS
                > _MEMBER_TOKEN_CEILING
            ):
                return None
            inserted = connection.execute(
                """INSERT INTO study_review_routine_occurrences(
                       routine_id,local_day,scheduled_at,authority,revision,source_digest)
                   VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING""",
                (
                    row["id"],
                    day,
                    slot.timestamp(),
                    row["authority"],
                    row["revision"],
                    confirmed["digest"],
                ),
            ).rowcount
            if not inserted or shadow:
                return None
            source = {
                **confirmed,
                "routine_id": row["id"],
                "routine_authority": row["authority"],
            }
            command = str(uuid5(NAMESPACE_URL, f"aven:practice-routine:{row['id']}:{day}"))
            record = self._admit(
                connection,
                owner,
                workspace,
                command,
                source,
                title,
                criteria,
                model,
                retention_seconds=min(retention_seconds, math.ceil(config.expires_at - now)),
            )
            connection.execute(
                "UPDATE study_review_routine_occurrences SET review_id=? WHERE routine_id=? AND local_day=?",
                (record["id"], row["id"], day),
            )
            return record

    def routine_authorizes(self, owner, workspace, source):
        if "routine_id" not in source and "routine_authority" not in source:
            return True
        with self._transaction(write=False) as connection:
            row = _lookup(connection, owner, workspace) if has_routine_schema(connection) else None
            return bool(
                row
                and row["state"] in ("active", "paused")
                and row["id"] == source.get("routine_id")
                and row["authority"] == source.get("routine_authority")
                and self._clock() < _view(row)["expires_at"]
            )

    def routine_state_retained(self):
        with self._transaction(write=False) as connection:
            return (
                has_routine_schema(connection)
                and connection.execute("SELECT 1 FROM study_review_routines LIMIT 1").fetchone()
                is not None
            )

    def routine_snapshot(self):
        """Read every durable grant, command, and slot under a stopped owner."""
        with self._transaction(write=False) as connection:
            if not has_routine_schema(connection):
                return {"grants": [], "commands": [], "slots": []}
            return {
                kind: [dict(row) for row in connection.execute(query)]
                for kind, query in (
                    (
                        "grants",
                        "SELECT * FROM study_review_routines ORDER BY owner_id,workspace_id",
                    ),
                    (
                        "commands",
                        "SELECT * FROM study_review_routine_commands ORDER BY routine_id,command_id",
                    ),
                    (
                        "slots",
                        "SELECT * FROM study_review_routine_occurrences ORDER BY routine_id,local_day",
                    ),
                )
            }
