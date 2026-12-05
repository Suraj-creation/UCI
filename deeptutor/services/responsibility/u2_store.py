"""U2 canonical transitions. The responsibility owner supplies the gate and transactions."""

from collections.abc import Callable
from datetime import datetime, timedelta
import json
from uuid import uuid4

from deeptutor.u2_fixture.identity import WORKER_STAGES
from deeptutor.u2_fixture.workload import (
    ARTIFACT_NAMES,
    STAGES,
    digest,
    encode,
    evaluate_assignment,
    fixture_snapshot,
    publish,
)

from .u2_config import (
    ARTIFACT_OVERHEAD,
    ATTEMPT_OVERHEAD,
    ATTEMPTS_PER_STAGE,
    DEADLINE_SECONDS,
    PAYLOAD_LIMITS,
    RUN_OVERHEAD,
)
from .u2_models import (
    U2Artifact,
    U2Assumptions,
    U2Attempt,
    U2Receipt,
    U2RunHistory,
    U2Verification,
    U2View,
)

_KEY = "account_id=? AND workspace_id=? AND responsibility_id=?"
_ACTIVE = "status IN ('queued','running')"
_RUN = (
    "run_id",
    "scope_version",
    "starting_control_version",
    "command_id",
    "snapshot",
    "snapshot_sha256",
    "started_at",
    "deadline_at",
    "status",
    "reason",
    "substantive",
)
_ATTEMPT = (
    "stage",
    "attempt_no",
    "status",
    "started_at",
    "finished_at",
    "reason",
    "checkpoint_sha256",
    "checkpoint",
    "owner_incarnation",
    "control_version",
    "payload_ceiling",
    "used_bytes",
    "payer_id",
    "worker_id",
    "worker_instance_id",
    "fence",
    "input_sha256",
)
_PUBLIC_ATTEMPT = (*_ATTEMPT[:7], "worker_id", "worker_instance_id")
_DEPENDENCIES = {
    "learning": (),
    "access": (),
    "synthesis": ("learning", "access"),
    "challenge": ("learning", "access", "synthesis"),
}


def _waiting(record):
    return record.state.value == "waiting" and record.blocker == "execution_unavailable"


class U2Store:
    def __init__(
        self,
        *,
        run,
        error,
        now,
        current,
        payer,
        accounting,
        binding,
        incarnation,
        has_space,
        runtime,
        evaluation_expires_at,
        occurrence_authority: Callable[[str], str | None] | None = None,
    ):
        self._run, self._error, self._now, self._current = run, error, now, current
        self._payer, self._accounting, self._binding, self._incarnation = (
            payer,
            accounting,
            binding,
            incarnation,
        )
        self._has_space, self._runtime = has_space, runtime
        self._evaluation_cutoff = datetime.fromisoformat(evaluation_expires_at)
        self._occurrence_authority = occurrence_authority
        self._manual_only = " AND occurrence_id IS NULL" if occurrence_authority is not None else ""

    def _record(self, key):
        record, _ = self._current(*key)
        if record is None:
            raise self._error("not_found")
        return record

    def _get_run(self, key, version):
        rows = self._run(
            f"SELECT {','.join(_RUN)} FROM u2_runs WHERE {_KEY} AND scope_version=?{self._manual_only}",
            (*key, version),
        )
        return dict(zip(_RUN, rows[0], strict=True)) if rows else None

    def _run_by_id(self, key, run_id):
        rows = self._run(
            f"SELECT {','.join(_RUN)} FROM u2_runs WHERE {_KEY} AND run_id=?", (*key, run_id)
        )
        return dict(zip(_RUN, rows[0], strict=True)) if rows else None

    def _deadline(self, run):
        return min(datetime.fromisoformat(run["deadline_at"]), self._evaluation_cutoff)

    def _attempts(self, run_id):
        return [
            dict(zip(_ATTEMPT, row, strict=True))
            for row in self._run(
                f"SELECT {','.join(_ATTEMPT)} FROM u2_attempts WHERE run_id=? ORDER BY rowid",
                (run_id,),
            )
        ]

    def _snapshot(self, run):
        if (
            digest(run["snapshot"]) != run["snapshot_sha256"]
            or run["snapshot_sha256"] != self._binding.corpus_digest
        ):
            raise self._error("storage_integrity_unavailable")
        return json.loads(run["snapshot"])

    def _artifacts(self, run_id, *, complete):
        found = {
            name: (sha, body)
            for name, sha, body in self._run(
                "SELECT name,sha256,body FROM u2_artifacts WHERE run_id=?",
                (run_id,),
            )
        }
        if set(found) != (set(ARTIFACT_NAMES) if complete else set()) or any(
            digest(body) != sha for sha, body in found.values()
        ):
            raise self._error("storage_integrity_unavailable")
        return found

    def _checkpoints(self, attempts):
        completed = {}
        for attempt in attempts:
            if attempt["status"] != "done":
                continue
            checkpoint = attempt["checkpoint"]
            if attempt["stage"] in completed or digest(checkpoint) != attempt["checkpoint_sha256"]:
                raise self._error("storage_integrity_unavailable")
            completed[attempt["stage"]] = json.loads(checkpoint)
        if any(not set(_DEPENDENCIES[stage]) <= completed.keys() for stage in completed):
            raise self._error("storage_integrity_unavailable")
        return completed

    def _payload(self, run, completed, stage):
        return {
            "snapshot": self._snapshot(run),
            "checkpoints": {key: completed[key] for key in _DEPENDENCIES[stage]},
        }

    def verify(self):
        for account, workspace, parent, run_id in self._run(
            "SELECT account_id,workspace_id,responsibility_id,run_id FROM u2_runs"
        ):
            run = self._run_by_id((account, workspace, parent), run_id)
            self._snapshot(run)
            attempts = self._attempts(run["run_id"])
            completed = self._checkpoints(attempts)
            final = run["status"] == "complete"
            artifacts = self._artifacts(run["run_id"], complete=final)
            charged = sum(row["used_bytes"] for row in attempts)
            used = sum(len(row["checkpoint"] or b"") for row in attempts) + sum(
                len(body) + ARTIFACT_OVERHEAD for _, body in artifacts.values()
            )
            active = any(row["status"] == "running" for row in attempts)
            valid_attempts = all(
                [row["attempt_no"] for row in attempts if row["stage"] == stage]
                == list(range(1, count + 1))
                for stage in STAGES
                for count in (sum(row["stage"] == stage for row in attempts),)
            )
            if (
                charged != used
                or active != (run["status"] == "running")
                or not valid_attempts
                or any(row["payer_id"] != self._payer(account) for row in attempts)
                or final != (len(completed) == len(STAGES))
                or (final and completed["challenge"]["substantive"] != run["substantive"])
            ):
                raise self._error("storage_integrity_unavailable")
            for attempt in attempts:
                stage = attempt["stage"]
                holder = self._run(
                    "SELECT worker_id,owner_incarnation FROM worker_instances WHERE instance_id=?",
                    (attempt["worker_instance_id"],),
                )
                if (
                    holder != [(attempt["worker_id"], attempt["owner_incarnation"])]
                    or WORKER_STAGES.get(attempt["worker_id"]) != stage
                    or not set(_DEPENDENCIES[stage]) <= completed.keys()
                    or digest(encode(self._payload(run, completed, stage)))
                    != attempt["input_sha256"]
                ):
                    raise self._error("storage_integrity_unavailable")

    def receipt(self, key, command_id):
        self._record(key)
        rows = self._run(
            f"SELECT run_id,scope_version FROM u2_runs WHERE {_KEY} AND command_id=?{self._manual_only}",
            (*key, command_id),
        )
        return (
            U2Receipt(
                command_id=command_id,
                responsibility_id=key[2],
                scope_version=rows[0][1],
                run_id=rows[0][0],
            )
            if rows
            else None
        )

    def original(self, key, command):
        self._record(key)
        rows = self._run(
            f"""SELECT responsibility_id,scope_version,starting_control_version,run_id FROM u2_runs
                         WHERE account_id=? AND workspace_id=? AND command_id=?{self._manual_only}""",
            (*key[:2], command.command_id),
        )
        if not rows:
            return None
        parent, scope, control, run_id = rows[0]
        if (parent, scope, control) != (
            key[2],
            command.expected_scope_version,
            command.expected_control_version,
        ):
            raise self._error("command_conflict")
        return U2Receipt(
            command_id=command.command_id,
            responsibility_id=parent,
            scope_version=scope,
            run_id=run_id,
        )

    def start(self, key, command):
        record = self._record(key)
        expected = (command.expected_scope_version, command.expected_control_version)
        if (record.scope_version, record.control_version) != expected or not _waiting(record):
            raise self._error("u2_scope_changed")
        if self._get_run(key, record.scope_version):
            raise self._error("u2_already_started")
        self._start_run(key, record, command.command_id)
        return self.receipt(key, command.command_id)

    def start_occurrence(self, key, record, occurrence_id: str) -> str:
        """Bind one run to the owner's occurrence inside the admission transaction."""
        if self._occurrence_authority is None:
            raise self._error("u2_unsupported")
        if occurrence_id is None:
            raise self._error("invalid_request")
        linked = self._run(
            """SELECT account_id,workspace_id,responsibility_id,scope_version,run_id FROM u2_runs
                             WHERE occurrence_id=?""",
            (occurrence_id,),
        )
        if linked:
            account, workspace, parent, scope, run_id = linked[0]
            if (account, workspace, parent, scope) != (*key, record.scope_version):
                raise self._error("command_conflict")
            return run_id
        if not _waiting(record):
            raise self._error("u2_scope_changed")
        return self._start_run(key, record, str(uuid4()), occurrence_id=occurrence_id)

    def _start_run(self, key, record, command_id, *, occurrence_id=None):
        snapshot = encode(fixture_snapshot())
        checksum = digest(snapshot)
        if checksum != self._binding.corpus_digest:
            raise self._error("u2_binding_mismatch")
        payer = self._payer(key[0])
        if (
            payer is None
            or not self._has_space(nbytes=len(snapshot), rows=1)
            or self._accounting.refusal(
                key,
                payer,
                attempts=0,
                nbytes=len(snapshot) + RUN_OVERHEAD,
                fixture_units=0,
                slots=0,
            )
        ):
            raise self._error("u2_budget_unavailable")
        now = self._now()
        started = datetime.fromisoformat(now)
        if started >= self._evaluation_cutoff:
            raise self._error("evaluation_expired")
        deadline = min(started + timedelta(seconds=DEADLINE_SECONDS), self._evaluation_cutoff)
        run_id = str(uuid4())
        columns = (
            "run_id,account_id,workspace_id,responsibility_id,scope_version,starting_control_version,"
            "command_id,snapshot,snapshot_sha256,started_at,deadline_at"
        )
        values = (
            run_id,
            *key,
            record.scope_version,
            record.control_version,
            command_id,
            snapshot,
            checksum,
            now,
            deadline.isoformat().replace("+00:00", "Z"),
        )
        if occurrence_id is not None:
            columns += ",occurrence_id"
            values += (occurrence_id,)
        placeholders = ",".join("?" for _ in values)
        self._run(
            f"INSERT INTO u2_runs ({columns},status) VALUES ({placeholders},'queued')", values
        )
        return run_id

    def view(self, key, *, read_only):
        record = self._record(key)
        run = self._get_run(key, record.scope_version)
        fields = dict(
            responsibility_id=key[2],
            scope_version=record.scope_version,
            control_version=record.control_version,
            read_only=read_only,
        )
        if not run:
            unavailable = (
                "paused"
                if record.state.value == "paused"
                else "cancelled"
                if record.state.value == "cancelled"
                else "not_started"
            )
            return U2View(
                **fields,
                status=unavailable,
                assumptions=U2Assumptions(**fixture_snapshot()["assumptions"]),
            )
        return U2View(
            **fields,
            assumptions=U2Assumptions(**self._snapshot(run)["assumptions"]),
            **self._run_state(run, read_only=read_only, paused=record.state.value == "paused"),
        )

    def history(self, key, run_id, *, read_only):
        record = self._record(key)
        run = self._run_by_id(key, run_id)
        if not run:
            raise self._error("not_found")
        paused = run["scope_version"] == record.scope_version and record.state.value == "paused"
        return U2RunHistory(
            responsibility_id=key[2],
            scope_version=run["scope_version"],
            starting_control_version=run["starting_control_version"],
            **self._run_state(run, read_only=read_only, paused=paused),
        )

    def _run_state(self, run, *, read_only, paused):
        status, reason = run["status"], run["reason"]
        deadline = self._deadline(run)
        authority = None
        if status in ("queued", "running"):
            if datetime.fromisoformat(self._now()) >= deadline:
                status, reason, authority = "blocked", "deadline_expired", "expired"
            elif paused:
                status = "paused"
            elif read_only:
                status, reason, authority = "blocked", "read_only", "frozen"
        artifacts = self._artifacts(run["run_id"], complete=run["status"] == "complete")
        attempts = self._attempts(run["run_id"])
        self._checkpoints(attempts)
        return dict(
            status=status,
            reason=reason,
            run_id=run["run_id"],
            started_at=run["started_at"],
            deadline_at=deadline.isoformat().replace("+00:00", "Z"),
            execution_authority=authority,
            retained_execution_slots=sum(row["status"] == "running" for row in attempts),
            attempts=tuple(
                U2Attempt(**{column: row[column] for column in _PUBLIC_ATTEMPT}) for row in attempts
            ),
            artifacts=tuple(
                U2Artifact(name=name, sha256=artifacts[name][0], bytes=len(artifacts[name][1]))
                for name in ARTIFACT_NAMES
                if name in artifacts
            ),
            verification=U2Verification(substantive=run["substantive"])
            if status == "complete"
            else None,
        )

    def artifact(self, key, run_id, name):
        complete = self._run(
            f"SELECT 1 FROM u2_runs WHERE {_KEY} AND run_id=? AND status='complete'", (*key, run_id)
        )
        if not complete or name not in ARTIFACT_NAMES:
            raise self._error("not_found")
        return self._artifacts(run_id, complete=True)[name]

    def candidates(self, worker_id, cursor):
        stage = WORKER_STAGES[worker_id]
        joined = "SELECT u.account_id,u.workspace_id,u.responsibility_id,u.scope_version,u.run_id,u.started_at FROM u2_runs u"
        held = self._run(
            f"""{joined} JOIN u2_attempts t USING(run_id)
            WHERE t.worker_id=? AND t.status='running' """,
            (worker_id,),
        )
        if held:
            return True, held
        deps = _DEPENDENCIES[stage]
        dependency_clause = (
            ""
            if not deps
            else f"""AND (SELECT count(*) FROM u2_attempts t
            WHERE t.run_id=u.run_id AND t.status='done' AND t.stage IN ({",".join("?" for _ in deps)}))={len(deps)}"""
        )
        eligible = f"""{joined}
            JOIN responsibilities r USING(account_id,workspace_id,responsibility_id)
            WHERE u.{_ACTIVE} AND u.scope_version=r.scope_version AND r.state='waiting'
            AND NOT EXISTS (SELECT 1 FROM u2_attempts t WHERE t.run_id=u.run_id AND t.stage=? AND t.status='done')
            {dependency_clause}
            AND NOT EXISTS (SELECT 1 FROM accounting_payer_members m JOIN effect_combined_payers p USING(payer_id)
                WHERE m.account_id=u.account_id AND p.slots_held>=p.open_attempts_ceiling AND p.quarantined=0)"""
        page = " ORDER BY u.started_at,u.run_id LIMIT 8"
        args = (stage, *deps)
        if cursor is not None:
            later = self._run(
                eligible + " AND (u.started_at,u.run_id) > (?,?)" + page, (*args, *cursor)
            )
            if later:
                return False, later
        # Wrap only after the suffix is exhausted, retaining the same page bound.
        return False, self._run(eligible + page, args)

    def checkpoint_identity(self, worker, submission):
        found = self._run(
            """SELECT u.account_id,u.workspace_id,u.responsibility_id,u.scope_version,u.run_id
            FROM u2_runs u JOIN u2_attempts t USING(run_id)
            WHERE u.run_id=? AND t.attempt_no=? AND t.fence=? AND t.worker_instance_id=? AND t.worker_id=?
            AND t.owner_incarnation=? AND t.status IN ('running','done')""",
            (
                submission.run_id,
                submission.attempt_no,
                submission.fence,
                worker.instance_id,
                worker.worker_id,
                worker.owner_incarnation,
            ),
        )
        if not found:
            raise self._error("attempt_closed")
        return found[0]

    def _refresh(self, run_id):
        self._run(
            """UPDATE u2_runs SET status=CASE WHEN EXISTS
            (SELECT 1 FROM u2_attempts WHERE run_id=? AND status='running') THEN 'running' ELSE 'queued' END
            WHERE run_id=? AND status IN ('queued','running')""",
            (run_id, run_id),
        )

    def stale(self, leases, instances):
        return [
            (run_id, stage, attempt_no)
            for run_id, stage, attempt_no, instance, worker, fence in self._run("""
            SELECT run_id,stage,attempt_no,worker_instance_id,worker_id,fence FROM u2_attempts WHERE status='running' """)
            if instances.get(instance) != worker or fence not in leases or leases[fence].expired
        ]

    def interrupt(self, stale):
        for run_id, stage, attempt_no in stale:
            self._run(
                """UPDATE u2_attempts SET status='interrupted',finished_at=?,reason='worker_lease_lost'
                WHERE run_id=? AND stage=? AND attempt_no=? AND status='running' """,
                (self._now(), run_id, stage, attempt_no),
            )
            self._refresh(run_id)

    def active_fences(self):
        return {
            fence for (fence,) in self._run("SELECT fence FROM u2_attempts WHERE status='running'")
        }

    def expired(self):
        now = self._now()
        cutoff = datetime.fromisoformat(now)
        return tuple(
            run_id
            for run_id, deadline in self._run(
                f"""SELECT run_id,deadline_at FROM u2_runs
            WHERE {_ACTIVE} AND julianday(deadline_at)<=julianday(?)
            ORDER BY status='running' DESC,deadline_at,run_id LIMIT 8""",
                (now,),
            )
            if datetime.fromisoformat(deadline) <= cutoff
        )

    def expire(self, expired):
        for run_id in expired:
            self._close(run_id, "blocked", "deadline_expired")

    def _close(self, run_id, status, reason):
        self._run(
            "UPDATE u2_attempts SET status=?,finished_at=?,reason=? WHERE run_id=? AND status='running'",
            ("blocked" if status == "blocked" else "interrupted", self._now(), reason, run_id),
        )
        self._run(
            "UPDATE u2_runs SET status=?,reason=? WHERE run_id=?",
            (status, None if status == "queued" else reason, run_id),
        )

    def halt_occurrence(self, occurrence_id: str, reason: str, *, resumable=False) -> bool:
        """Interrupt or cancel the active run linked to this occurrence."""
        if self._occurrence_authority is None:
            return False
        rows = self._run(
            f"SELECT run_id FROM u2_runs WHERE occurrence_id=? AND {_ACTIVE}", (occurrence_id,)
        )
        if not rows:
            return False
        self._close(rows[0][0], "queued" if resumable else "cancelled", reason)
        return True

    def _authority_refused(self, run):
        if self._occurrence_authority is None or run["status"] not in ("queued", "running"):
            return False
        reason = self._occurrence_authority(run["run_id"])
        if reason is None:
            return False
        if reason != "policy_paused":
            self._close(run["run_id"], "cancelled", reason)
        elif run["status"] == "running":
            self._close(run["run_id"], "queued", reason)
        return True

    def control(self, key, before, operation):
        if before is None or operation not in ("pause", "cancel", "revise"):
            return
        reason = {"pause": "owner_paused", "cancel": "owner_cancelled", "revise": "scope_revised"}[
            operation
        ]
        for (run_id,) in self._run(
            f"SELECT run_id FROM u2_runs WHERE {_KEY} AND scope_version=? AND {_ACTIVE}",
            (*key, before.scope_version),
        ):
            self._close(run_id, "queued" if operation == "pause" else "cancelled", reason)

    def restart(self):
        for (run_id,) in self._run("SELECT run_id FROM u2_runs WHERE status='running'"):
            self._close(run_id, "queued", "owner_restart")

    def claim(self, candidate, worker, *, denied, capacity, leased):
        key, scope, run_id = candidate[:3], candidate[3], candidate[4]
        record = self._record(key)
        run = self._run_by_id(key, run_id)
        if (
            not run
            or run["scope_version"] != scope
            or run["status"] not in ("queued", "running")
            or record.scope_version != scope
            or not _waiting(record)
        ):
            return None
        if denied:
            self._close(run_id, "cancelled", "account_access_lost")
            return None
        deadline = self._deadline(run)
        if datetime.fromisoformat(self._now()) >= deadline:
            self._close(run_id, "blocked", "deadline_expired")
            return None
        if self._authority_refused(run):
            return None
        stage = WORKER_STAGES[worker.worker_id]
        attempts = self._attempts(run_id)
        completed = self._checkpoints(attempts)
        if stage in completed or not set(_DEPENDENCIES[stage]) <= completed.keys():
            return None
        payload = self._payload(run, completed, stage)
        checksum = digest(encode(payload))
        relevant = [attempt for attempt in attempts if attempt["stage"] == stage]
        active = next((attempt for attempt in relevant if attempt["status"] == "running"), None)
        if active:
            if (
                active["worker_instance_id"],
                active["owner_incarnation"],
                active["control_version"],
                active["input_sha256"],
            ) != (
                worker.instance_id,
                self._incarnation,
                record.control_version,
                checksum,
            ):
                raise self._error("attempt_closed")
            refusal = self._accounting.refusal(
                key, active["payer_id"], attempts=0, nbytes=0, fixture_units=0, slots=0
            )
            if refusal:
                self._close(run_id, "blocked", refusal)
                return None
            if datetime.fromisoformat(self._now()) >= deadline:
                self._close(run_id, "blocked", "deadline_expired")
                return None
            if not leased(active["fence"]):
                self.interrupt(((run_id, stage, active["attempt_no"]),))
                return None
            return self._assignment(
                run_id, stage, active["attempt_no"], active["fence"], checksum, payload
            ), False
        if len(relevant) >= ATTEMPTS_PER_STAGE:
            self._close(run_id, "blocked", "replacement_exhausted")
            return None
        if not capacity:
            self._close(run_id, "blocked", "capacity_exhausted")
            return None
        payer = self._payer(key[0])
        limit = PAYLOAD_LIMITS[stage]
        if payer is None or not self._has_space(nbytes=limit, rows=1):
            self._close(run_id, "blocked", "u2_budget_unavailable")
            return None
        refusal = self._accounting.refusal(
            key, payer, attempts=1, nbytes=limit + ATTEMPT_OVERHEAD, fixture_units=0, slots=1
        )
        if refusal == "payer_open_attempts_in_use":
            return None
        if refusal:
            self._close(run_id, "blocked", refusal)
            return None
        stamp = self._now()
        if datetime.fromisoformat(stamp) >= deadline:
            self._close(run_id, "blocked", "deadline_expired")
            return None
        attempt_no, fence = len(relevant) + 1, str(uuid4())
        self._run(
            "INSERT INTO u2_attempts VALUES (?,?,?,?,?,?,'running',?,NULL,NULL,?,0,NULL,NULL,?,?,?,?)",
            (
                run_id,
                stage,
                attempt_no,
                payer,
                self._incarnation,
                record.control_version,
                stamp,
                limit,
                worker.worker_id,
                worker.instance_id,
                fence,
                checksum,
            ),
        )
        self._run("UPDATE u2_runs SET status='running' WHERE run_id=?", (run_id,))
        return self._assignment(run_id, stage, attempt_no, fence, checksum, payload), True

    @staticmethod
    def _assignment(run_id, stage, attempt_no, fence, checksum, payload):
        return dict(
            run_id=run_id,
            stage=stage,
            attempt_no=attempt_no,
            fence=fence,
            input_sha256=checksum,
            payload=payload,
        )

    def checkpoint(self, candidate, worker, submission, *, denied, leased):
        key, scope, run_id = candidate[:3], candidate[3], candidate[4]
        record, run = self._record(key), self._run_by_id(key, run_id)
        if (
            not run
            or run_id != submission.run_id
            or run["scope_version"] != scope
            or record.scope_version != scope
            or not _waiting(record)
        ):
            return False
        stage = WORKER_STAGES[worker.worker_id]
        attempts = self._attempts(run_id)
        attempt = next(
            (
                row
                for row in attempts
                if row["stage"] == stage
                and row["attempt_no"] == submission.attempt_no
                and row["fence"] == submission.fence
                and row["worker_instance_id"] == worker.instance_id
                and row["owner_incarnation"] == self._incarnation
            ),
            None,
        )
        if not attempt:
            return False
        if denied:
            if run["status"] in ("queued", "running"):
                self._close(run_id, "cancelled", "account_access_lost")
            return False
        # Accepted evidence can still be acknowledged under the original replay checks.
        if self._authority_refused(run) and attempt["status"] != "done":
            return False
        try:
            checkpoint = encode(submission.output)
        except (ValueError, TypeError, RecursionError):
            raise self._error("invalid_request") from None
        if attempt["status"] == "done":
            return (
                attempt["checkpoint"] == checkpoint
                and attempt["control_version"] == record.control_version
            )
        if (
            attempt["status"] != "running"
            or run["status"] != "running"
            or attempt["control_version"] != record.control_version
        ):
            return False
        if datetime.fromisoformat(self._now()) >= self._deadline(run):
            self._close(run_id, "blocked", "deadline_expired")
            return False
        if not leased():
            self.interrupt(((run_id, stage, attempt["attempt_no"]),))
            return False
        refusal = self._accounting.refusal(
            key, attempt["payer_id"], attempts=0, nbytes=0, fixture_units=0, slots=0
        )
        if refusal:
            self._close(run_id, "blocked", refusal)
            return False
        completed = self._checkpoints(attempts)
        payload = self._payload(run, completed, stage)
        if (
            digest(encode(payload)) != attempt["input_sha256"]
            or len(checkpoint) > PAYLOAD_LIMITS[stage]
            or checkpoint != encode(evaluate_assignment(stage, payload))
        ):
            raise self._error("invalid_request")
        return self._finish(
            run, attempt, completed, attempts, checkpoint, submission.output, leased
        )

    def _finish(self, run, attempt, completed, attempts, checkpoint, result, leased):
        run_id, stage = run["run_id"], attempt["stage"]
        artifacts = {}
        try:
            if stage == "challenge":
                interruptions = (
                    ", ".join(
                        f"{row['stage']} #{row['attempt_no']}: {row['reason']}"
                        for row in attempts
                        if row["status"] == "interrupted"
                    )
                    or "None recorded"
                )
                dispatch = ", ".join(
                    f"{row['stage']}: {row['worker_id']} ({row['worker_instance_id']})"
                    for row in attempts
                    if row["status"] == "done" or row is attempt
                )
                artifacts = publish(
                    self._snapshot(run),
                    completed,
                    completed["synthesis"],
                    result,
                    execution={
                        "Runtime": self._runtime,
                        "Run": run_id,
                        "Corpus SHA-256": run["snapshot_sha256"],
                        "Grant and audience": "Retained readings only; private owner download",
                        "Limits": "Four local specialists, at most two payer slots, one replacement per stage; authenticated loopback only; zero provider tokens and paid actions",
                        "Wall-clock deadline": self._deadline(run)
                        .isoformat()
                        .replace("+00:00", "Z"),
                        "Interruptions": interruptions,
                        "Specialists": dispatch,
                    },
                )
            payload_bytes = len(checkpoint) + sum(map(len, artifacts.values()))
            retained = payload_bytes + len(artifacts) * ARTIFACT_OVERHEAD
        except (ValueError, TypeError, KeyError):
            self._close(run_id, "blocked", "workload_verification_failed")
            return False
        if retained > PAYLOAD_LIMITS[stage] or not self._has_space(
            nbytes=payload_bytes, rows=len(artifacts)
        ):
            self._close(run_id, "blocked", "artifact_budget_exhausted")
            return False
        if datetime.fromisoformat(self._now()) >= self._deadline(run):
            self._close(run_id, "blocked", "deadline_expired")
            return False
        if not leased():
            self.interrupt(((run_id, stage, attempt["attempt_no"]),))
            return False
        self._run(
            """UPDATE u2_attempts SET status='done',finished_at=?,used_bytes=?,checkpoint=?,checkpoint_sha256=?
                  WHERE run_id=? AND stage=? AND attempt_no=? AND status='running'""",
            (
                self._now(),
                retained,
                checkpoint,
                digest(checkpoint),
                run_id,
                stage,
                attempt["attempt_no"],
            ),
        )
        for name, body in artifacts.items():
            self._run(
                "INSERT INTO u2_artifacts VALUES (?,?,?,?)", (run_id, name, digest(body), body)
            )
        if artifacts:
            self._run(
                "UPDATE u2_runs SET status='complete',substantive=? WHERE run_id=?",
                (result["substantive"], run_id),
            )
        else:
            self._refresh(run_id)
        return True
