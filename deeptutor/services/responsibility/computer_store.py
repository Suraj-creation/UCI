"""Durable N8 fixture transitions. The ledger owner supplies G and the transaction."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
import re
from uuid import uuid4

from .computer_models import (
    CLEANUP_WITNESS_FAILURES,
    Action,
    ComputerArtifact,
    ComputerControllerView,
    ComputerEvent,
    ComputerReceipt,
    ComputerReport,
    ComputerRun,
    ComputerRuntimeView,
    ComputerView,
    Window,
)
from .computer_runtime import QUALIFICATION, missing_capabilities, runtime_status
from .computer_schema import _ACTIVE, _HELD, COMMAND_LIMIT, RUN_LIMIT, STEP_BYTES, TOTAL_RUNS, WHERE
from .effects import canonical_json

_DEFAULT_DRAFT = "North reading room"
_DEFAULT_WINDOW = "morning"
_AGENT_ACTION = {"blank": "open", "opened": "fill", "filled": "generate"}
_NEXT_STAGE = {"open": "opened", "fill": "filled", "generate": "generated"}
_TERMINAL = {"completed", "cancelled", "failed", "interrupted"}
_CHARGE = dict(attempts=1, nbytes=STEP_BYTES, fixture_units=1, slots=1)
_CONTROL_REASON = {"pause": "owner_paused", "cancel": "owner_cancelled", "revise": "scope_revised"}
_SCOPE_WHERE = "r.account_id=? AND r.workspace_id=? AND r.responsibility_id=?"
_COLUMNS = (
    "account_id",
    "workspace_id",
    "responsibility_id",
    "run_id",
    "scope_version",
    "control_version",
    "payer_id",
    "revision",
    "status",
    "mode",
    "stage",
    "job_id",
    "stop_target",
    "pending_action",
    "pending_draft",
    "pending_window",
    "draft",
    "window",
    "reason",
    "created_at",
    "updated_at",
    "expires_at",
)
_RUNS = (
    "SELECT "
    + ",".join("r." + column for column in _COLUMNS)
    + ",s.action FROM n8_runs r LEFT JOIN n8_steps s ON s.job_id=r.job_id"
)
_BY_RUN = f"{WHERE} AND run_id=?"


@dataclass(frozen=True, slots=True)
class Assignment:
    job_id: str
    key: tuple[str, str, str]
    run_id: str
    action: Action
    draft: str | None
    window: Window | None
    expires_at: str


def _stamp(value):
    return datetime.fromisoformat(value).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _fingerprint(envelope):
    # Starts recorded before runtime selection have no optional selection fields.
    return sha256(canonical_json(envelope.model_dump(mode="json", exclude_none=True))).hexdigest()


def _parent_allows_execution(record):
    return (
        record is not None
        and record.state == "waiting"
        and record.blocker == "execution_unavailable"
    )


def _report(draft, window):
    return (
        b"Reading room: " + draft.encode("ascii") + b"\nWindow: " + window.encode("ascii") + b"\n"
    )


def _safe_reason(reason, fallback):
    if isinstance(reason, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,79}", reason):
        return reason
    return fallback


class ComputerStore:
    def __init__(
        self,
        *,
        run,
        error,
        current,
        now,
        accounting,
        payer,
        evaluation_expires_at,
        session_control=False,
    ):
        self._run, self._error, self._current = run, error, current
        self._now, self._accounting, self._payer = now, accounting, payer
        self._cutoff = _stamp(evaluation_expires_at)
        self.session_control = session_control

    def _one(self, sql, params=()):
        rows = self._run(sql, params)
        return rows[0] if rows else None

    def _parent(self, key):
        record, _ = self._current(*key)
        if record is None:
            raise self._error("not_found")
        return record

    @staticmethod
    def _run_value(row):
        value = dict(zip((*_COLUMNS, "action"), row, strict=True))
        value["key"] = row[:3]
        value["in_flight"] = value["action"]
        return value

    def _get(self, key, run_id):
        row = self._one(f"{_RUNS} WHERE {_SCOPE_WHERE} AND r.run_id=?", (*key, run_id))
        return self._run_value(row) if row else None

    def active(self):
        row = self._one(f"{_RUNS} WHERE r.{_ACTIVE}")
        if row is None:
            return None
        run = self._run_value(row)
        if self.session_control and run["mode"] == "owner":
            interval = self._interval(run["key"], run["run_id"])
            run["controller_contact_until"] = interval[3] if interval and interval[2] else None
        return run

    def _event(self, key, run_id, sequence, status, stage, action, now, reason):
        self._run(
            "INSERT INTO n8_events VALUES (?,?,?,?,?,?,?,?,?,?)",
            (*key, run_id, sequence, status, stage, action, now, reason),
        )

    def _transition(
        self,
        run,
        now,
        status,
        *,
        action=None,
        reason=None,
        job_id=None,
        stop_target=None,
        pending_action=None,
        pending_draft=None,
        pending_window=None,
        **changes,
    ):
        if self.session_control:
            params = (*run["key"], run["run_id"])
            if status == "owner_control" and run["mode"] == "agent":
                self._run(
                    f"""UPDATE n9_control_intervals SET opened_at=?,heartbeat_until=min(session_expires_at,?)
                        WHERE {_BY_RUN} AND closed_at IS NULL AND opened_at IS NULL""",
                    (now, self._heartbeat_until(now), *params),
                )
            elif status in _TERMINAL | {"cleanup_required"} or changes.get("mode") == "agent":
                self._run(
                    f"UPDATE n9_control_intervals SET closed_at=? WHERE {_BY_RUN} AND closed_at IS NULL",
                    (now, *params),
                )
        revision = run["revision"] + 1
        fields = dict(
            status=status,
            reason=reason,
            job_id=job_id,
            stop_target=stop_target,
            pending_action=pending_action,
            pending_draft=pending_draft,
            pending_window=pending_window,
            updated_at=now,
            revision=revision,
            **changes,
        )
        updates = ",".join(f"{column}=?" for column in fields)
        self._run(
            f"UPDATE n8_runs SET {updates} WHERE {_BY_RUN}",
            (*fields.values(), *run["key"], run["run_id"]),
        )
        self._event(
            run["key"],
            run["run_id"],
            revision,
            status,
            changes.get("stage", run["stage"]),
            action,
            now,
            reason,
        )

    def _start_refusal(self, key, record, now, *, runtime_ready):
        if now >= self._cutoff:
            return "evaluation_expired"
        if not runtime_ready:
            return "computer_runtime_unavailable"
        if not _parent_allows_execution(record):
            return "computer_scope_changed"
        if self._one(f"SELECT 1 FROM n8_runs WHERE {_ACTIVE}"):
            return "computer_busy"
        if (
            self._one(f"SELECT count(*) FROM n8_runs WHERE {WHERE}", key)[0] >= RUN_LIMIT
            or self._one("SELECT count(*) FROM n8_runs")[0] >= TOTAL_RUNS
        ):
            return "computer_capacity_exhausted"
        payer_id = self._payer(key[0])
        if payer_id is None or self._accounting.refusal(key, payer_id, **_CHARGE):
            return "computer_budget_unavailable"
        return None

    def _start(self, key, record, run_id, now, command, *, runtime_ready):
        if missing_capabilities(command.requires):
            raise self._error("computer_capability_unqualified")
        if command.expected_runtime not in (None, QUALIFICATION):
            raise self._error("computer_runtime_changed")
        refusal = self._start_refusal(key, record, now, runtime_ready=runtime_ready)
        if refusal is not None:
            raise self._error(refusal)
        self._run(
            f"""INSERT INTO n8_runs ({",".join(_COLUMNS[:10])},stage,created_at,updated_at,expires_at)
                  VALUES (?,?,?,?,?,?,?,1,'queued','agent','blank',?,?,?)""",
            (
                *key,
                run_id,
                record.scope_version,
                record.control_version,
                self._payer(key[0]),
                now,
                now,
                self._cutoff,
            ),
        )
        self._event(key, run_id, 1, "queued", "blank", None, now, None)

    def _receipt(self, key, command_id, fingerprint=None):
        row = self._one(
            """SELECT responsibility_id,operation,run_id,committed_at,fingerprint FROM n8_commands
                        WHERE account_id=? AND workspace_id=? AND command_id=?""",
            (*key[:2], command_id),
        )
        if row is None:
            return None
        parent, operation, run_id, committed_at, stored = row
        if parent != key[2] or (fingerprint is not None and fingerprint != stored):
            if fingerprint is not None:
                raise self._error("command_conflict")
            return None
        return ComputerReceipt(
            command_id=command_id,
            operation=operation,
            run_id=run_id,
            duplicate=fingerprint is not None,
            committed_at=committed_at,
        )

    def receipt(self, key, command_id):
        return self._receipt(key, command_id)

    def original(self, key, envelope):
        return self._receipt(key, envelope.command_id, _fingerprint(envelope))

    @staticmethod
    def _heartbeat_until(now):
        return _stamp((datetime.fromisoformat(now) + timedelta(seconds=15)).isoformat())

    def _interval(self, key, run_id):
        return self._one(
            f"""SELECT interval_id,session_hash,opened_at,heartbeat_until FROM n9_control_intervals
                WHERE {_BY_RUN} AND closed_at IS NULL""",
            (*key, run_id),
        )

    def _controller(self, key, run_id, session_hash, now):
        interval = self._interval(key, run_id)
        if interval and interval[1] == session_hash and interval[2] and interval[3] > now:
            return interval
        return None

    def heartbeat(self, key, heartbeat, session_hash):
        if not self.session_control:
            raise self._error("computer_unsupported")
        now = _stamp(self._now())
        run = self._get(key, heartbeat.run_id)
        interval = self._controller(key, heartbeat.run_id, session_hash, now)
        if (
            run is None
            or self._authority_reason(run, self._parent(key), now)
            or not interval
            or interval[0] != heartbeat.interval_id
            or run["mode"] != "owner"
            or run["status"] not in {"owner_control", "queued", "executing"}
        ):
            raise self._error("computer_conflict")
        self._run(
            "UPDATE n9_control_intervals SET heartbeat_until=min(session_expires_at,?) WHERE interval_id=?",
            (self._heartbeat_until(now), interval[0]),
        )

    def command(
        self, key, envelope, *, runtime_ready=True, session_hash=None, session_expires_at=None
    ):
        fingerprint = _fingerprint(envelope)
        original = self._receipt(key, envelope.command_id, fingerprint)
        if original is not None:
            return original
        record = self._parent(key)
        now = _stamp(self._now())
        if now >= self._cutoff:
            raise self._error("evaluation_expired")
        command = envelope.command
        if (record.scope_version, record.control_version) != (
            command.expected_scope_version,
            command.expected_control_version,
        ):
            raise self._error("computer_scope_changed")
        operation = command.operation
        if operation == "start":
            run_id = envelope.command_id
            self._start(key, record, run_id, now, command, runtime_ready=runtime_ready)
        else:
            run_id = command.run_id
            run = self._get(key, run_id)
            # Cleanup of a fenced job remains possible after the parent changes scope.
            if run is None or (
                run["scope_version"] != record.scope_version
                and not (
                    operation == "withdraw"
                    or (operation == "cancel" and run["status"] in ("stopping", "cleanup_required"))
                )
            ):
                raise self._error("not_found")
            if operation in ("fill", "generate", "handback") and not runtime_ready:
                raise self._error("computer_runtime_unavailable")
            self._command_run(
                run, record, command, now, envelope.command_id, session_hash, session_expires_at
            )
        self._run(
            "INSERT INTO n8_commands VALUES (?,?,?,?,?,?,?,?)",
            (*key, envelope.command_id, run_id, operation, fingerprint, now),
        )
        return self.receipt(key, envelope.command_id)

    def _command_run(self, run, record, command, now, command_id, session_hash, session_expires_at):
        operation = command.operation
        count = self._one(
            f"SELECT count(*) FROM n8_commands WHERE {_BY_RUN}", (*run["key"], run["run_id"])
        )[0]
        limit = COMMAND_LIMIT if operation in ("cancel", "withdraw") else COMMAND_LIMIT - 2
        if count >= limit:
            raise self._error("computer_capacity_exhausted")
        if operation == "withdraw":
            self._withdraw(run, now)
        elif operation == "cancel":
            if (
                run["status"] in _TERMINAL
                or (run["status"] == "stopping" and run["stop_target"] == "cancelled")
                or run["reason"] == "job_identity_conflict"
            ):
                raise self._error("computer_conflict")
            self._stop(run, now, "cancelled", "owner_cancelled")
        else:
            if self._authority_reason(run, record, now) is not None:
                raise self._error("computer_scope_changed")
            if operation == "takeover":
                if run["mode"] != "agent" or run["status"] not in ("queued", "executing"):
                    raise self._error("computer_conflict")
                if self.session_control:
                    if (
                        not session_hash
                        or not session_expires_at
                        or command.expected_revision != run["revision"]
                    ):
                        raise self._error("computer_conflict")
                    expiry = _stamp(session_expires_at)
                    if expiry <= now:
                        raise self._error("computer_conflict")
                    self._run(
                        "INSERT INTO n9_control_intervals VALUES (?,?,?,?,?,?,?,NULL,NULL,?,?)",
                        (
                            *run["key"],
                            run["run_id"],
                            command_id,
                            session_hash,
                            now,
                            min(self._heartbeat_until(now), expiry),
                            expiry,
                        ),
                    )
                self._stop(run, now, "owner_control", "owner_takeover")
            else:
                if (
                    run["status"] != "owner_control"
                    or command.expected_revision != run["revision"]
                    or (operation == "generate" and run["stage"] != "filled")
                ):
                    raise self._error("computer_conflict")
                if self.session_control and not self._controller(
                    run["key"], run["run_id"], session_hash, now
                ):
                    raise self._error("computer_conflict")
                if operation == "handback":
                    if not self.session_control:
                        raise self._error("computer_capability_unqualified")
                    self._transition(run, now, "queued", mode="agent")
                    return
                fields = (
                    dict(pending_draft=command.draft, pending_window=command.window)
                    if operation == "fill"
                    else {}
                )
                self._transition(
                    run, now, "queued", action=operation, pending_action=operation, **fields
                )

    def _withdraw(self, run, now):
        params = (*run["key"], run["run_id"])
        row = self._one(f"SELECT withdrawn_at FROM n8_artifacts WHERE {_BY_RUN}", params)
        if run["status"] != "completed" or row != (None,):
            raise self._error("not_found")
        self._run(
            f"UPDATE n8_artifacts SET body=NULL,withdrawn_at=? WHERE {_BY_RUN}", (now, *params)
        )
        self._transition(run, now, "completed")

    def _artifact_row(self, run):
        return self._one(
            f"SELECT sha256,body,withdrawn_at FROM n8_artifacts WHERE {_BY_RUN}",
            (*run["key"], run["run_id"]),
        )

    def _validated_artifact(self, run, row):
        if row is None:
            raise self._error("storage_integrity_unavailable")
        digest, body, withdrawn = row
        expected = _report(run["draft"], run["window"])
        if digest != sha256(expected).hexdigest() or (withdrawn is None and body != expected):
            raise self._error("storage_integrity_unavailable")
        return body, digest

    def artifact(self, key, run_id):
        record = self._parent(key)
        run = self._get(key, run_id)
        if (
            not run
            or run["scope_version"] != record.scope_version
            or run["status"] != "completed"
            or _stamp(self._now()) >= run["expires_at"]
        ):
            raise self._error("not_found")
        body, digest = self._validated_artifact(run, self._artifact_row(run))
        if body is None:
            raise self._error("not_found")
        return body, digest

    def _events(self, run):
        return self._run(
            f"""SELECT sequence,status,stage,action,at,reason FROM n8_events
                         WHERE {_BY_RUN} ORDER BY sequence""",
            (*run["key"], run["run_id"]),
        )

    def view(self, key, read_only, *, runtime_ready=True, requires=None, session_hash=None):
        record = self._parent(key)
        now = _stamp(self._now())
        read_only = read_only or now >= self._cutoff
        row = self._one(
            f"""{_RUNS} WHERE {_SCOPE_WHERE} AND (r.scope_version=? OR r.{_ACTIVE})
                        ORDER BY (r.{_ACTIVE}) DESC,r.rowid DESC LIMIT 1""",
            (*key, record.scope_version),
        )
        public = None
        if row:
            run = self._run_value(row)
            visible = run["scope_version"] == record.scope_version and now < run["expires_at"]
            artifact = None
            if visible and run["status"] == "completed":
                body, digest = self._validated_artifact(run, self._artifact_row(run))
                if body is not None:
                    artifact = ComputerArtifact(
                        name="reading-report.txt", sha256=digest, bytes=len(body)
                    )
            events = tuple(
                ComputerEvent(sequence=seq, status=status, stage=stage, action=action, at=at)
                for seq, status, stage, action, at, _ in self._events(run)
            )
            reason = run["reason"]
            if requires is None and reason in CLEANUP_WITNESS_FAILURES:
                reason = "cleanup_unconfirmed"
            elif (
                requires is not None
                and run["status"] == "stopping"
                and len(events) > 1
                and events[-2].status == "cleanup_required"
            ):
                reason = "cleanup_retry_in_progress"
            public = ComputerRun(
                run_id=run["run_id"],
                revision=run["revision"],
                status=run["status"],
                mode=run["mode"],
                stage=run["stage"],
                in_flight=run["action"],
                reason=reason,
                created_at=run["created_at"],
                updated_at=run["updated_at"],
                expires_at=run["expires_at"],
                artifact=artifact,
                events=events,
                draft=run["draft"] if visible else None,
                window=run["window"] if visible else None,
            )
        previous_reports = []
        if now < self._cutoff:
            for report_id, report_scope, digest, length in self._run(
                f"""SELECT a.run_id, r.scope_version, a.sha256, length(a.body) FROM n8_artifacts a
                    JOIN n8_runs r USING(account_id,workspace_id,responsibility_id,run_id)
                    WHERE {_SCOPE_WHERE} AND a.body IS NOT NULL AND a.run_id<>? ORDER BY r.rowid DESC""",
                (*key, public.run_id if public else ""),
            ):
                previous_reports.append(
                    ComputerReport(
                        run_id=report_id,
                        readable=report_scope == record.scope_version,
                        artifact=ComputerArtifact(
                            name="reading-report.txt", sha256=digest, bytes=length
                        ),
                    )
                )
        missing = missing_capabilities(requires)
        blocked = (
            "read_only"
            if read_only
            else "computer_capability_unqualified"
            if missing
            else self._start_refusal(key, record, now, runtime_ready=runtime_ready)
        )
        view = ComputerView(
            responsibility_id=key[2],
            scope_version=record.scope_version,
            control_version=record.control_version,
            read_only=read_only,
            can_start=blocked is None,
            run=public,
            previous_reports=tuple(previous_reports),
        )
        if requires is None:
            return view
        control = None
        if self.session_control:
            interval = None
            if (
                public
                and public.mode == "owner"
                and public.status in ("owner_control", "queued", "executing")
            ):
                interval = self._controller(key, public.run_id, session_hash, now)
            control = ComputerControllerView(
                role="controller" if interval else "watch" if session_hash else "sign_in",
                interval_id=interval[0] if interval else None,
            )
        return ComputerRuntimeView(
            **dict(view),
            session_control=control,
            runtime=runtime_status(runtime_ready),
            missing_capabilities=missing,
            start_blocked=blocked,
        )

    def _authority_reason(self, run, record, now, *, denied=False):
        if denied:
            return "account_access_lost"
        if now >= run["expires_at"]:
            return "evaluation_expired"
        if record is None or record.scope_version != run["scope_version"]:
            return "scope_revised"
        if record.control_version != run["control_version"] or not _parent_allows_execution(record):
            return "parent_control_changed"
        if self.session_control and run["mode"] == "owner":
            interval = self._interval(run["key"], run["run_id"])
            if interval is None or interval[3] <= now:
                return "controller_contact_lost"
        if self._payer(run["key"][0]) != run["payer_id"]:
            return "payer_authority_lost"
        return None

    def _stop(self, run, now, target, reason):
        if run["job_id"] is not None:
            self._transition(
                run,
                now,
                "stopping",
                action=run["action"],
                reason=reason,
                job_id=run["job_id"],
                stop_target=target,
            )
        elif target == "owner_control":
            self._transition(run, now, target, mode="owner")
        else:
            self._transition(run, now, target, reason=reason)

    def _fence(self, run, now, reason):
        if run["status"] == "cleanup_required":
            # Keep cleanup visible and preserve its reason when authority is lost.
            if run["stop_target"] not in ("cancelled", "interrupted"):
                self._transition(
                    run,
                    now,
                    "cleanup_required",
                    action=run["action"],
                    job_id=run["job_id"],
                    stop_target="cancelled",
                    reason=run["reason"],
                )
        elif run["stop_target"] not in ("cancelled", "interrupted"):
            self._stop(run, now, "cancelled", reason)

    def parent_control(self, key, record, operation):
        """Fence under the parent's transaction using its pre-mutation authority."""
        reason = _CONTROL_REASON.get(operation)
        if record is None or reason is None:
            return
        run = self.active()
        if run and run["key"] == key and run["scope_version"] == record.scope_version:
            self._fence(run, _stamp(self._now()), reason)

    def advance(self, active, *, denied=False, fence_only=False):
        if active is None:
            return None
        run = self.active()
        if not run or (run["key"], run["run_id"]) != (active["key"], active["run_id"]):
            return None
        now = _stamp(self._now())
        record, _ = self._current(*run["key"])
        reason = self._authority_reason(run, record, now, denied=denied)
        if reason is not None:
            self._fence(run, now, reason)
            return None
        if fence_only or run["status"] != "queued":
            return None
        refusal = self._accounting.refusal(run["key"], run["payer_id"], **_CHARGE)
        now = _stamp(self._now())
        if now >= run["expires_at"]:
            self._fence(run, now, "evaluation_expired")
            return None
        if refusal == "payer_open_attempts_in_use":
            return None
        if refusal is not None:
            self._transition(run, now, "failed", reason=refusal)
            return None

        action = run["pending_action"] if run["mode"] == "owner" else _AGENT_ACTION[run["stage"]]
        draft = window = None
        if action == "fill":
            draft, window = (
                (_DEFAULT_DRAFT, _DEFAULT_WINDOW)
                if run["mode"] == "agent"
                else (run["pending_draft"], run["pending_window"])
            )
        elif action == "generate":
            draft, window = run["draft"], run["window"]
        job_id = str(uuid4())
        self._run(
            f"""INSERT INTO n8_steps ({",".join(_COLUMNS[:4])},job_id,payer_id,action,from_stage,
                    status,draft,window,reserved_at) VALUES (?,?,?,?,?,?,?,?,'reserved',?,?,?)""",
            (
                *run["key"],
                run["run_id"],
                job_id,
                run["payer_id"],
                action,
                run["stage"],
                draft,
                window,
                now,
            ),
        )
        self._transition(run, now, "executing", job_id=job_id, action=action)
        expires = run["expires_at"]
        if self.session_control and run["mode"] == "owner":
            expires = min(expires, self._interval(run["key"], run["run_id"])[3])
        return Assignment(job_id, run["key"], run["run_id"], action, draft, window, expires)

    def _require_cleanup(self, run, now, *, target, reason):
        if (run["status"], run["stop_target"], run["reason"]) == (
            "cleanup_required",
            target,
            reason,
        ):
            return
        self._run(
            "UPDATE n8_steps SET status='cleanup_required',reason=? WHERE job_id=?",
            (reason, run["job_id"]),
        )
        self._transition(
            run,
            now,
            "cleanup_required",
            job_id=run["job_id"],
            action=run["action"],
            stop_target=target,
            reason=reason,
        )

    def _settle_step(self, run, now, status, reason=None):
        self._run(
            "UPDATE n8_steps SET status=?,settled_at=?,reason=? WHERE job_id=?",
            (status, now, reason, run["job_id"]),
        )

    def settle(self, job_id, *, cleaned, succeeded, artifact, reason):
        run = self.active()
        if not run or job_id is None or run["job_id"] != job_id:
            return
        # A failed cleanup can be advanced only by a cancel retry or owner recovery.
        if run["status"] == "cleanup_required":
            return
        step = self._one(
            f"""SELECT action,from_stage,draft,window FROM n8_steps
                         WHERE job_id=? AND {_HELD}""",
            (job_id,),
        )
        if step is None or step[:2] != (run["action"], run["stage"]):
            raise self._error("storage_integrity_unavailable")
        action, _, draft, window = step
        now = _stamp(self._now())
        record, _ = self._current(*run["key"])
        authority_reason = self._authority_reason(run, record, now)
        target = run["stop_target"]
        if authority_reason and target not in ("cancelled", "interrupted"):
            target = "cancelled"
        if cleaned is not True:
            # A holder with unconfirmed cleanup can never hand off to a successor.
            if target not in ("cancelled", "interrupted"):
                target = "interrupted" if target == "owner_control" else "failed"
            self._require_cleanup(
                run, now, target=target, reason=_safe_reason(reason, "cleanup_unconfirmed")
            )
            return
        if target is not None:
            stop_reason = run["reason"] if target == run["stop_target"] else authority_reason
            self._settle_step(run, now, "discarded", stop_reason)
            if target == "owner_control":
                self._transition(run, now, target, mode="owner", action=action)
            else:
                self._transition(run, now, target, reason=stop_reason, action=action)
            return

        if succeeded is not True:
            failure = _safe_reason(reason, "step_outcome_unknown")
        elif action == "generate" and artifact is None:
            failure = "artifact_unconfirmed"
        elif action == "generate" and (
            type(artifact) is not bytes or artifact != _report(draft, window)
        ):
            failure = "artifact_mismatch"
        elif action != "generate" and artifact is not None:
            failure = "unexpected_artifact"
        else:
            failure = None
        if failure is not None:
            self._settle_step(run, now, "failed", failure)
            self._transition(run, now, "failed", reason=failure, action=action)
            return

        self._settle_step(run, now, "succeeded")
        status = "queued" if run["mode"] == "agent" else "owner_control"
        if action == "generate":
            self._run(
                "INSERT INTO n8_artifacts VALUES (?,?,?,?,?,?,NULL)",
                (*run["key"], run["run_id"], sha256(artifact).hexdigest(), artifact),
            )
            status = "completed"
        self._transition(
            run, now, status, action=action, stage=_NEXT_STAGE[action], draft=draft, window=window
        )

    def restart(self, cleaned, *, cleanup_reason=None):
        """Reconcile the prior holder after recovery of its reserved OS job."""
        run = self.active()
        if run is None or run["reason"] == "job_identity_conflict":
            return
        now = _stamp(self._now())
        if run["stop_target"] == "cancelled" and run["status"] == "stopping":
            target, reason = "cancelled", run["reason"]
        elif now >= run["expires_at"]:
            target, reason = "cancelled", "evaluation_expired"
        elif run["stop_target"] == "cancelled":
            target, reason = "cancelled", "cancelled_outcome_unknown"
        else:
            target, reason = (
                "interrupted",
                "owner_restart_outcome_unknown" if run["job_id"] else "owner_restart",
            )
        if run["job_id"] is None:
            self._transition(run, now, target, reason=reason)
        elif cleaned is not True:
            fallback = (
                run["reason"] if run["status"] == "cleanup_required" else "cleanup_unconfirmed"
            )
            self._require_cleanup(
                run,
                now,
                target=target,
                reason=_safe_reason(cleanup_reason, fallback),
            )
        else:
            self._settle_step(run, now, "discarded", reason)
            self._transition(run, now, target, action=run["action"], reason=reason)

    def verify(self):
        integrity = "storage_integrity_unavailable"
        if self._one("SELECT count(*) FROM n8_runs")[0] > TOTAL_RUNS or self._one(
            f"SELECT 1 FROM n8_runs GROUP BY {','.join(_COLUMNS[:3])} HAVING count(*)>?",
            (RUN_LIMIT,),
        ):
            raise self._error(integrity)
        for row in self._run(_RUNS):
            run = self._run_value(row)
            params = (*run["key"], run["run_id"])
            events = self._events(run)
            commands = self._run(
                f"SELECT command_id,operation,committed_at FROM n8_commands WHERE {_BY_RUN}", params
            )
            if (
                not events
                or not 1 <= len(commands) <= COMMAND_LIMIT
                or len(events) != run["revision"]
                or any(event[0] != seq for seq, event in enumerate(events, 1))
                or events[0] != (1, "queued", "blank", None, run["created_at"], None)
                or (*events[-1][1:3], *events[-1][4:])
                != (run["status"], run["stage"], run["updated_at"], run["reason"])
                or (
                    (run["action"] or run["pending_action"]) is not None
                    and events[-1][3] != (run["action"] or run["pending_action"])
                )
                or [command for command in commands if command[1] == "start"]
                != [(run["run_id"], "start", run["created_at"])]
                or run["expires_at"] != self._cutoff
                or run["created_at"] >= self._cutoff
                or self._payer(run["key"][0]) != run["payer_id"]
            ):
                raise self._error(integrity)
            if self.session_control:
                interval = self._interval(run["key"], run["run_id"])
                holds = run["mode"] == "owner" and run["status"] in (
                    "owner_control",
                    "queued",
                    "executing",
                )
                if (holds and (not interval or not interval[2])) or (
                    interval
                    and not holds
                    and run["stop_target"] not in ("owner_control", "cancelled")
                ):
                    raise self._error(integrity)
            self._verify_steps(run, integrity)

            artifact = self._artifact_row(run)
            withdrawals = [command[2] for command in commands if command[1] == "withdraw"]
            if artifact is not None and run["status"] == "completed":
                self._validated_artifact(run, artifact)
                if withdrawals != ([] if artifact[2] is None else [artifact[2]]):
                    raise self._error(integrity)
            elif artifact is not None or withdrawals or run["status"] == "completed":
                raise self._error(integrity)

    def _verify_steps(self, run, integrity):
        rows = self._run(
            f"""SELECT job_id,payer_id,action,from_stage,status,draft,window FROM n8_steps
                         WHERE {_BY_RUN} ORDER BY rowid""",
            (*run["key"], run["run_id"]),
        )
        stage, draft, window, held_job = "blank", None, None, None
        for job_id, payer, action, previous, status, input_draft, input_window in rows:
            if (
                payer != run["payer_id"]
                or previous != stage
                or held_job is not None
                or (action == "generate" and (input_draft, input_window) != (draft, window))
            ):
                raise self._error(integrity)
            if status in ("reserved", "cleanup_required"):
                held_job = job_id
                if (status == "reserved" and run["status"] == "cleanup_required") or (
                    status == "cleanup_required" and run["status"] == "executing"
                ):
                    raise self._error(integrity)
            if status == "succeeded":
                stage, draft, window = _NEXT_STAGE[action], input_draft, input_window
        if (stage, draft, window, held_job) != (
            run["stage"],
            run["draft"],
            run["window"],
            run["job_id"],
        ):
            raise self._error(integrity)
