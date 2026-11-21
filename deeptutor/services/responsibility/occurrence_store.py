"""N6 canonical transitions on the responsibility owner's SQLite transaction."""

from datetime import timedelta
from hashlib import sha256
import json
from uuid import UUID, uuid4

from .effects import canonical_json
from .effects_models import ACTION_ADAPTER
from .inbox_models import InboxResult
from .occurrence_models import (
    FakeTarget,
    OccurrenceEnvelope,
    OccurrenceReceipt,
    OccurrenceView,
    Schedule,
)
from .occurrence_policy import (
    format_stamp,
    latest_slot,
    notice_draft,
    parse_stamp,
    quiet_now,
    slot_due,
)
from .occurrence_schema import (
    MAX_COMMANDS_PER_PARENT,
    MAX_OCCURRENCES_PER_PARENT,
    MAX_POLICIES_PER_GRANT,
    MAX_POLICIES_PER_PARENT,
    MAX_SIGNALS_PER_PARENT,
    N6_PAYLOADS,
    N6_RECORDS,
)

_KEY = "account_id,workspace_id,responsibility_id"
_WHERE = "account_id=? AND workspace_id=? AND responsibility_id=?"
_LIVE = "('active','paused','attention_required')"
_TERMINAL = frozenset(("revoked", "superseded", "expired"))
_IN_PROGRESS = "('queued','running')"
_BATCH = 16
_TRIGGERS = {"schedule": 1, "event": 2, "context": 4}
_POLICY_FIELDS = (
    "policy_id",
    "scope_version",
    "grant_id",
    "initial_revision",
    "revision",
    "state",
    "armed_at",
    "schedule_json",
    "digest",
    "kind",
    "max_occurrences",
    "expires_at",
    "revoked",
    "expired",
)
_POLICY = (
    "SELECT p.policy_id,p.scope_version,p.grant_id,p.initial_revision,p.revision,p.state,p.armed_at,"
    "p.schedule_json,p.digest,g.kind,g.max_occurrences,g.expires_at,g.revoked,g.expired "
    "FROM n6_policies p JOIN n6_grants g USING(grant_id)"
)
_RECEIPT_FIELDS = (
    "command_id",
    "operation",
    "policy_id",
    "occurrence_id",
    "notice_id",
    "intent_id",
)
_RECEIPT = "SELECT " + ",".join(_RECEIPT_FIELDS) + ",responsibility_id,fingerprint FROM n6_commands"
_STARTED = "EXISTS (SELECT 1 FROM u2_attempts t WHERE t.run_id=u.run_id)"
_OCCURRENCE = (
    "SELECT o.occurrence_id,o.policy_revision,o.scope_version,o.slot_at,o.trigger,o.disposition,"
    f"o.reason,u.run_id,u.status,o.policy_id,u.deadline_at,u.reason,{_STARTED} FROM n6_occurrences o "
    "LEFT JOIN u2_runs u USING(occurrence_id,account_id,workspace_id,responsibility_id,scope_version)"
)
_LINKED_NOTICE = (
    "SELECT o.account_id,o.workspace_id,o.responsibility_id,o.policy_id,o.scope_version,"
    "n.state,l.policy_revision,l.control_version,i.account_id,i.workspace_id,i.responsibility_id,"
    "n.account_id,l.notice_id,n.digest,l.destination_json,l.digest,i.generation,v.canonical_json,"
    "v.digest,p.initial_revision,p.revision FROM n6_effect_links l "
    "LEFT JOIN n6_notices n USING(notice_id) LEFT JOIN n6_occurrences o USING(occurrence_id) "
    "LEFT JOIN n6_policies p USING(policy_id) LEFT JOIN effect_intents i USING(intent_id) "
    "LEFT JOIN effect_intent_versions v ON v.intent_id=l.intent_id AND v.generation=1"
)


def _digest(payload):
    return sha256(payload).hexdigest()


def _trigger_mask(schedule):
    return sum(_TRIGGERS[trigger] for trigger in schedule.triggers)


def _ready(record):
    return record.state == "waiting" and record.blocker == "execution_unavailable"


def _notice_id(occurrence_id):
    return str(
        UUID(bytes=sha256(f"n6-notice-v1:{occurrence_id}".encode()).digest()[:16], version=4)
    )


class OccurrenceStore:
    def __init__(
        self,
        *,
        run,
        error,
        now,
        clock,
        current,
        u2,
        has_space,
        binding,
        fake_targets,
        evaluation_expires_at,
    ):
        self._run, self._error, self._now, self._clock = run, error, now, clock
        self._current, self._u2, self._has_space = current, u2, has_space
        self._binding, self._fake_targets = binding, fake_targets
        self._cutoff = parse_stamp(evaluation_expires_at)

    def _one(self, sql, args=()):
        rows = self._run(sql, args)
        return rows[0] if rows else None

    def _record(self, key):
        record = self._current(key)
        return record[0] if isinstance(record, tuple) else record

    def _parent(self, key):
        record = self._record(key)
        if record is None:
            raise self._error("not_found")
        return record

    def _observed(self):
        try:
            clock = self._clock()
            format_stamp(clock)
        except (OSError, ValueError, TypeError, AttributeError, OverflowError):
            raise self._error("occurrence_clock_unavailable") from None
        return clock

    def _policy(self, *, key=None, policy_id=None):
        if key is not None:
            where = (
                "p.account_id=? AND p.workspace_id=? AND p.responsibility_id=? "
                "ORDER BY p.initial_revision DESC LIMIT 1"
            )
            args = key
        else:
            where, args = "p.policy_id=?", (policy_id,)
        row = self._one(f"{_POLICY} WHERE {where}", args)
        return self._decode_policy(row) if row else None

    def _decode_policy(self, row):
        policy = dict(zip(_POLICY_FIELDS, row, strict=True))
        raw = policy.pop("schedule_json")
        try:
            schedule = Schedule.model_validate_json(raw)
            if _digest(raw) != policy.pop("digest") or raw != canonical_json(
                schedule.model_dump(mode="json")
            ):
                raise ValueError()
        except ValueError:
            raise self._error("storage_integrity_unavailable") from None
        policy["schedule"] = schedule
        return policy

    def _scope_digest(self, key, version):
        row = self._one(
            f"SELECT scope_json FROM scope_versions WHERE {_WHERE} AND scope_version=?",
            (*key, version),
        )
        try:
            scope = json.loads(row[0]) if row else {}
            if scope.pop("scope_version") != version:
                raise ValueError()
            return _digest(canonical_json(scope))
        except (ValueError, KeyError, TypeError, AttributeError):
            raise self._error("storage_integrity_unavailable") from None

    def _space(self, *, rows, nbytes=0):
        if not self._has_space(rows=rows, nbytes=nbytes):
            raise self._error("occurrence_capacity_exhausted")

    def _count(self, table, key):
        return self._one(f"SELECT count(*) FROM {table} WHERE {_WHERE}", key)[0]

    def _admissions(self, grant_id):
        return self._one(
            """SELECT count(*) FROM n6_occurrences o JOIN n6_policies p USING(policy_id)
                         WHERE p.grant_id=? AND o.disposition='admitted'""",
            (grant_id,),
        )[0]

    def _expired(self, policy, real):
        return policy["expired"] or real >= min(parse_stamp(policy["expires_at"]), self._cutoff)

    def _state(self, policy, record, real):
        if policy is None:
            raise self._error("storage_integrity_unavailable")
        if policy["state"] in _TERMINAL:
            return policy["state"]
        if policy["revoked"]:
            return "revoked"
        if self._expired(policy, real):
            return "expired"
        if record is None or policy["scope_version"] != record.scope_version:
            return "superseded"
        if record.state == "paused":
            return "paused"
        if not _ready(record):
            return "revoked"
        return policy["state"]

    @staticmethod
    def _refusal(state):
        if state in ("active", "attention_required"):
            return None
        return f"policy_{state}"

    def view(self, key, *, read_only, report_artifact=None):
        record, policy = self._parent(key), self._policy(key=key)
        clock, real = self._observed(), parse_stamp(self._now())
        public_policy, due = None, None
        if policy:
            state = self._state(policy, record, real)
            due = slot_due(policy["schedule"], clock)
            public_policy = dict(
                policy_id=policy["policy_id"],
                revision=policy["revision"],
                state=state,
                grant_id=policy["grant_id"],
                grant_kind=policy["kind"],
                admissions_used=self._admissions(policy["grant_id"]),
                max_occurrences=policy["max_occurrences"],
                expires_at=policy["expires_at"],
                schedule=policy["schedule"],
            )
        rows = self._run(
            f"{_OCCURRENCE} WHERE o.account_id=? AND o.workspace_id=? AND o.responsibility_id=? "
            "ORDER BY o.slot_at",
            key,
        )
        occurrences = []
        for (
            occurrence_id,
            revision,
            scope,
            slot,
            trigger,
            disposition,
            reason,
            run_id,
            work,
            policy_id,
            deadline,
            work_reason,
            started,
        ) in rows:
            if (disposition == "admitted") != (run_id is not None):
                raise self._error("storage_integrity_unavailable")
            if work in ("queued", "running"):
                run_policy = (
                    policy
                    if policy and policy["policy_id"] == policy_id
                    else self._policy(policy_id=policy_id)
                )
                work_reason = self._work_refusal(
                    run_policy, record, slot, started, real, clock=clock
                )
                if read_only or real >= parse_stamp(deadline):
                    work, work_reason = "blocked", "read_only" if read_only else "deadline_expired"
                elif work_reason == "policy_paused":
                    work = "paused"
                elif work_reason:
                    work = "cancelled"
            notice = self._notice(occurrence_id)
            report = (
                report_artifact(key, run_id) if work == "complete" and report_artifact else None
            )
            if report is not None and notice is not None and report.sha256 != notice["digest"]:
                raise self._error("storage_integrity_unavailable")
            occurrences.append(
                dict(
                    occurrence_id=occurrence_id,
                    policy_revision=revision,
                    scope_version=scope,
                    slot_at=slot,
                    trigger=trigger,
                    disposition=disposition,
                    reason=reason or work_reason,
                    run_id=run_id,
                    work_state=work,
                    report=report,
                    notice=notice,
                )
            )
        return OccurrenceView(
            responsibility_id=key[2],
            scope_version=record.scope_version,
            control_version=record.control_version,
            read_only=read_only,
            observed_at=format_stamp(clock),
            due_slot=format_stamp(due) if due else None,
            policy=public_policy,
            occurrences=occurrences,
            fake_targets=self._fake_targets(key[0]),
        )

    def inbox_results(self, actor, limit, report_artifact, *, state=None, after=None):
        account, workspace = actor.principal_id, actor.workspace_id
        query = """SELECT o.responsibility_id,o.scope_version,o.occurrence_id,u.run_id,
                n.notice_id,n.available_at,n.acknowledged_at,n.digest
            FROM n6_occurrences o JOIN n6_notices n USING(occurrence_id,account_id)
            JOIN u2_runs u USING(occurrence_id,account_id,workspace_id,responsibility_id,scope_version)
            WHERE o.account_id=? AND o.workspace_id=? AND u.status='complete'
                AND n.state IN ('available','acknowledged')"""
        params = (account, workspace)
        if state is not None:
            query += " AND n.state=?"
            params = (*params, state)
        if after is not None:
            anchor = self._one(query + " AND n.notice_id=?", (*params, after))
            if anchor is None:
                raise self._error("inbox_cursor_stale")
            query += " AND (n.available_at<? OR (n.available_at=? AND n.notice_id>?))"
            params = (*params, anchor[5], anchor[5], after)
        rows = self._run(
            query + " ORDER BY n.available_at DESC,n.notice_id LIMIT ?", (*params, limit)
        )
        results = []
        for rid, scope, occurrence, run, notice, available, acknowledged, digest in rows:
            report = report_artifact((account, workspace, rid), run)
            if report is not None and report.sha256 != digest:
                raise self._error("storage_integrity_unavailable")
            results.append(
                InboxResult(
                    kind="result",
                    responsibility_id=rid,
                    scope_version=scope,
                    occurrence_id=occurrence,
                    run_id=run,
                    notice_id=notice,
                    available_at=available,
                    acknowledged_at=acknowledged,
                    report=report,
                )
            )
        return results

    def _notice(self, occurrence_id):
        row = self._one(
            """SELECT n.notice_id,n.state,n.reason,n.digest,n.available_at,n.acknowledged_at,
                        l.intent_id,i.status,a.operation_id,a.outcome FROM n6_notices n
                        LEFT JOIN n6_effect_links l USING(notice_id) LEFT JOIN effect_intents i USING(intent_id)
                        LEFT JOIN effect_attempts a USING(intent_id) WHERE n.occurrence_id=?""",
            (occurrence_id,),
        )
        if row is None:
            return None
        (
            notice_id,
            state,
            reason,
            digest,
            available,
            acknowledged,
            intent_id,
            status,
            operation_id,
            outcome,
        ) = row
        fake = None
        if intent_id:
            fake = dict(
                intent_id=intent_id,
                status=status,
                operation_id=operation_id,
                effect_certainty=outcome,
            )
        return dict(
            notice_id=notice_id,
            state=state,
            reason=reason,
            digest=digest,
            available_at=available,
            acknowledged_at=acknowledged,
            fake=fake,
        )

    def _receipt(self, key, command_id, *, fingerprint=None):
        row = self._one(
            f"{_RECEIPT} WHERE account_id=? AND workspace_id=? AND command_id=?",
            (*key[:2], command_id),
        )
        if row is None:
            return None
        *fields, parent, pinned = row
        if fingerprint is not None and (parent != key[2] or pinned != fingerprint):
            raise self._error("command_conflict")
        if parent != key[2]:
            return None
        return OccurrenceReceipt(
            **dict(zip(_RECEIPT_FIELDS, fields, strict=True)), duplicate=fingerprint is not None
        )

    def original(self, key, envelope):
        self._parent(key)
        return self._receipt(
            key,
            envelope.command_id,
            fingerprint=_digest(canonical_json(envelope.model_dump(mode="json"))),
        )

    def result(self, key, command_id):
        self._parent(key)
        return self._receipt(key, command_id)

    def command(self, key, envelope, *, prepare_fake):
        record = self._parent(key)
        envelope = OccurrenceEnvelope.model_validate(envelope.model_dump(mode="json"))
        raw = canonical_json(envelope.model_dump(mode="json"))
        fingerprint = _digest(raw)
        prior = self._receipt(key, envelope.command_id, fingerprint=fingerprint)
        if prior:
            return prior
        command, policy = envelope.command, self._policy(key=key)
        real = parse_stamp(self._now())
        revision = policy["revision"] if policy else 0
        if (record.scope_version, record.control_version, revision) != (
            command.expected_scope_version,
            command.expected_control_version,
            command.expected_policy_revision,
        ):
            raise self._error("occurrence_not_current")
        if real >= self._cutoff:
            raise self._error("evaluation_expired")
        reserve = {"pause": 1, "revoke": 0}.get(command.operation, 2)
        if len(raw) > 4096 or self._count("n6_commands", key) >= MAX_COMMANDS_PER_PARENT - reserve:
            raise self._error("occurrence_capacity_exhausted")
        self._space(rows=1, nbytes=len(raw))
        clock = None if command.operation in ("pause", "revoke") else self._observed()
        policy_id = policy["policy_id"] if policy else None
        occurrence_id = notice_id = intent_id = None
        match command.operation:
            case "configure":
                policy_id = self._configure(key, record, policy, command, clock, real)
            case "pause" | "resume" | "revoke":
                self._policy_control(record, policy, command.operation, clock, real)
            case "signal":
                policy_id, occurrence_id = self._signal(key, record, policy, command, clock, real)
            case "acknowledge" | "prepare_fake":
                policy_id, occurrence_id, notice_id, intent_id = self._notice_command(
                    key,
                    record,
                    command,
                    clock,
                    real,
                    prepare_fake,
                )
        self._space(rows=1, nbytes=len(raw))
        self._run(
            "INSERT INTO n6_commands VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                *key,
                record.scope_version,
                envelope.command_id,
                fingerprint,
                raw,
                command.operation,
                policy_id,
                occurrence_id,
                notice_id,
                intent_id,
            ),
        )
        return OccurrenceReceipt(
            command_id=envelope.command_id,
            operation=command.operation,
            duplicate=False,
            policy_id=policy_id,
            occurrence_id=occurrence_id,
            notice_id=notice_id,
            intent_id=intent_id,
        )

    def _configure(self, key, record, policy, command, clock, real):
        if not _ready(record):
            raise self._error("occurrence_not_current")
        expiry = parse_stamp(command.expires_at)
        scope = self._scope_digest(key, record.scope_version)
        if not real < expiry <= self._cutoff:
            raise self._error("occurrence_grant_unavailable")
        if self._count("n6_policies", key) >= MAX_POLICIES_PER_PARENT:
            raise self._error("occurrence_capacity_exhausted")
        bound_grant = self._one(
            """SELECT g.grant_id FROM n6_policies p JOIN n6_grants g USING(grant_id)
            WHERE p.account_id=? AND p.workspace_id=? AND p.responsibility_id=? AND g.scope_digest=?
            ORDER BY p.initial_revision DESC LIMIT 1""",
            (*key, scope),
        )
        grant_id = command.reuse_grant_id or (bound_grant[0] if bound_grant else None)
        if bound_grant and grant_id != bound_grant[0]:
            raise self._error("occurrence_grant_unavailable")
        schedule = command.schedule
        raw = canonical_json(schedule.model_dump(mode="json"))
        mask = _trigger_mask(schedule)
        self._space(rows=1 if grant_id else 2, nbytes=len(raw))
        if grant_id:
            self._check_attachment(key, command, grant_id, scope, expiry, mask)
        else:
            grant_id = str(uuid4())
            self._run(
                "INSERT INTO n6_grants VALUES (?,?,?,?,?,?,?,?,?,?,0,0)",
                (
                    grant_id,
                    *key,
                    record.scope_version,
                    scope,
                    command.grant_kind,
                    command.max_occurrences,
                    expiry.isoformat().replace("+00:00", "Z"),
                    mask,
                ),
            )
        revision = 1
        if policy:
            if policy["state"] not in _TERMINAL:
                self._transition(policy, "superseded")
                self._halt_policy(policy["policy_id"], "policy_superseded")
            revision = policy["revision"] + 1
        policy_id = str(uuid4())
        armed = max(format_stamp(clock), policy["armed_at"]) if policy else format_stamp(clock)
        self._run(
            "INSERT INTO n6_policies VALUES (?,?,?,?,?,?,?,?,'active',?,?,?)",
            (
                policy_id,
                *key,
                record.scope_version,
                grant_id,
                revision,
                revision,
                armed,
                raw,
                _digest(raw),
            ),
        )
        return policy_id

    def _check_attachment(self, key, command, grant_id, scope, expiry, mask):
        row = self._one(
            """SELECT account_id,workspace_id,responsibility_id,scope_digest,kind,max_occurrences,
                        expires_at,trigger_mask,revoked,expired FROM n6_grants WHERE grant_id=?""",
            (grant_id,),
        )
        if row is None:
            raise self._error("occurrence_grant_unavailable")
        (
            account,
            workspace,
            origin,
            scope_digest,
            kind,
            maximum,
            stamp,
            allowed,
            revoked,
            expired,
        ) = row
        if (
            (account, workspace, scope_digest, kind, maximum)
            != (*key[:2], scope, command.grant_kind, command.max_occurrences)
            or revoked
            or expired
            or parse_stamp(stamp) != expiry
            or mask & ~allowed
            or (command.reuse_grant_id is not None and kind != "reusable")
            or (kind == "named" and origin != key[2])
        ):
            raise self._error("occurrence_grant_unavailable")
        if (
            self._one("SELECT count(*) FROM n6_policies WHERE grant_id=?", (grant_id,))[0]
            >= MAX_POLICIES_PER_GRANT
        ):
            raise self._error("occurrence_capacity_exhausted")

    def _transition(self, policy, state, *, armed_at=None):
        armed = policy["armed_at"] if armed_at is None else max(policy["armed_at"], armed_at)
        self._run(
            "UPDATE n6_policies SET state=?,revision=revision+1,armed_at=? WHERE policy_id=?",
            (state, armed, policy["policy_id"]),
        )

    def _halt_policy(self, policy_id, reason):
        rows = self._run(
            f"""SELECT o.occurrence_id FROM n6_occurrences o JOIN u2_runs u USING(occurrence_id)
                         WHERE o.policy_id=? AND u.status IN {_IN_PROGRESS}""",
            (policy_id,),
        )
        for (occurrence_id,) in rows:
            self._u2.halt_occurrence(occurrence_id, reason, resumable=(reason == "policy_paused"))

    def _terminal_grant(self, grant_id, state):
        column = "revoked" if state == "revoked" else "expired"
        self._run(f"UPDATE n6_grants SET {column}=1 WHERE grant_id=?", (grant_id,))
        for row in self._run(f"{_POLICY} WHERE p.grant_id=? AND p.state IN {_LIVE}", (grant_id,)):
            policy = self._decode_policy(row)
            self._transition(policy, state)
            self._halt_policy(policy["policy_id"], f"policy_{state}")

    def _policy_control(self, record, policy, operation, clock, real):
        if policy is None:
            raise self._error("occurrence_not_current")
        if operation == "revoke":
            if policy["revoked"]:
                raise self._error("occurrence_not_current")
            self._terminal_grant(policy["grant_id"], "revoked")
            return
        state = self._state(policy, record, real)
        if operation == "pause" and state in ("active", "attention_required"):
            self._transition(policy, "paused")
            self._halt_policy(policy["policy_id"], "policy_paused")
        elif (
            operation == "resume"
            and policy["state"] == state
            and state in ("paused", "attention_required")
            and _ready(record)
        ):
            self._transition(policy, "active", armed_at=format_stamp(clock + timedelta(seconds=1)))
        else:
            raise self._error("occurrence_not_current")

    def control(self, key, before, operation):
        policy = self._policy(key=key)
        if (
            not policy
            or policy["scope_version"] != before.scope_version
            or policy["state"] in _TERMINAL
        ):
            return
        if operation in ("cancel", "revise"):
            state = "revoked" if operation == "cancel" else "superseded"
            self._transition(policy, state)
            self._halt_policy(policy["policy_id"], f"policy_{state}")
        elif operation == "resume":
            self._transition(
                policy,
                policy["state"],
                armed_at=format_stamp(self._observed() + timedelta(seconds=1)),
            )

    def _signal(self, key, record, policy, command, clock, real):
        previous = self._one(
            """SELECT s.trigger,o.slot_at,o.policy_id,o.occurrence_id FROM n6_signals s
                             JOIN n6_occurrences o USING(occurrence_id)
                             WHERE s.account_id=? AND s.workspace_id=? AND s.responsibility_id=? AND s.event_id=?""",
            (*key, command.event_id),
        )
        supplied = parse_stamp(command.slot_at)
        if previous:
            trigger, slot, policy_id, occurrence_id = previous
            if trigger != command.trigger or parse_stamp(slot) != supplied:
                raise self._error("occurrence_signal_conflict")
            return policy_id, occurrence_id
        if not policy or command.trigger not in policy["schedule"].triggers:
            raise self._error("occurrence_grant_unavailable")
        if policy["kind"] == "reusable":
            prior = self._run(
                """SELECT DISTINCT s.trigger,o.slot_at FROM n6_signals s
                              JOIN n6_occurrences o USING(occurrence_id) JOIN n6_policies p USING(policy_id)
                              WHERE p.grant_id=? AND s.event_id=?""",
                (policy["grant_id"], command.event_id),
            )
            if any(
                trigger != command.trigger or parse_stamp(slot) != supplied
                for trigger, slot in prior
            ):
                raise self._error("occurrence_signal_conflict")
        if supplied != slot_due(policy["schedule"], clock):
            raise self._error("occurrence_not_current")
        if self._count("n6_signals", key) >= MAX_SIGNALS_PER_PARENT:
            raise self._error("occurrence_capacity_exhausted")
        slot = format_stamp(supplied)
        known = self._known_slot(key, slot)
        self._space(rows=1 if known else 2)
        if known:
            policy_id, occurrence_id = known
        else:
            if not self._new_slot(key, policy, slot):
                raise self._error("occurrence_not_current")
            if self._count("n6_occurrences", key) >= MAX_OCCURRENCES_PER_PARENT:
                raise self._error("occurrence_capacity_exhausted")
            policy_id = policy["policy_id"]
            occurrence_id = self._observe(
                key, record, policy, slot, command.trigger, clock, real, denied=False, extra_rows=1
            )
        self._space(rows=1)
        self._run(
            "INSERT INTO n6_signals VALUES (?,?,?,?,?,?)",
            (*key, command.event_id, occurrence_id, command.trigger),
        )
        return policy_id, occurrence_id

    def _known_slot(self, key, slot):
        return self._one(
            f"SELECT policy_id,occurrence_id FROM n6_occurrences WHERE {_WHERE} AND slot_at=?",
            (*key, slot),
        )

    def _new_slot(self, key, policy, slot):
        return slot >= policy["armed_at"] and not self._one(
            f"SELECT 1 FROM n6_occurrences WHERE {_WHERE} AND slot_at>=? LIMIT 1",
            (*key, slot),
        )

    def _fatigued(self, policy):
        latest = self._run(
            """SELECT u.status FROM n6_occurrences o JOIN u2_runs u USING(occurrence_id)
                            WHERE o.policy_id=? AND o.policy_revision=?
                            ORDER BY o.slot_at DESC LIMIT 2""",
            (policy["policy_id"], policy["revision"]),
        )
        return latest == [("blocked",), ("blocked",)]

    def _admission_refusal(self, key, record, policy, slot, clock, real, denied):
        state = self._state(policy, record, real)
        if state != "active":
            return f"policy_{state}"
        if denied:
            return "runtime_unavailable"
        if policy["kind"] == "reusable" and self._one(
            """SELECT 1 FROM n6_occurrences o
                JOIN n6_policies p USING(policy_id)
                WHERE p.grant_id=? AND o.slot_at=? AND o.disposition='admitted' LIMIT 1""",
            (policy["grant_id"], slot),
        ):
            return "equivalent_occurrence"
        _, live = self._reap_work(key, record, real, clock=clock)
        if self._fatigued(policy):
            return "policy_attention_required"
        if self._admissions(policy["grant_id"]) >= policy["max_occurrences"]:
            return "grant_exhausted"
        if live:
            return "work_in_progress"
        return None

    def _observe(
        self,
        key,
        record,
        policy,
        slot,
        trigger,
        clock,
        real,
        *,
        denied,
        extra_rows=0,
        suppression=None,
    ):
        reason = suppression or self._admission_refusal(
            key, record, policy, slot, clock, real, denied
        )
        occurrence_id = str(uuid4())
        fields = (
            occurrence_id,
            *key,
            policy["scope_version"],
            policy["policy_id"],
            policy["revision"],
            slot,
            format_stamp(clock),
            trigger,
        )
        sql = "INSERT INTO n6_occurrences VALUES (?,?,?,?,?,?,?,?,?,?,?,?)"
        if reason is None:
            self._run("SAVEPOINT n6_admission")
            try:
                self._run(sql, (*fields, "admitted", None))
                run_id = self._u2.start_occurrence(key, record, occurrence_id)
                linked = self._one(
                    "SELECT run_id FROM u2_runs WHERE occurrence_id=?", (occurrence_id,)
                )
                if linked != (run_id,):
                    raise self._error("storage_integrity_unavailable")
                self._space(rows=extra_rows)
            except RuntimeError as exc:
                self._run("ROLLBACK TO n6_admission")
                code = getattr(exc, "code", None)
                if code not in (
                    "u2_budget_unavailable",
                    "u2_scope_changed",
                    "evaluation_expired",
                    "occurrence_capacity_exhausted",
                ):
                    raise
                reason = code
            finally:
                self._run("RELEASE n6_admission")
        if reason is not None:
            self._run(sql, (*fields, "suppressed", reason))
        return occurrence_id

    def work_refusal(self, run_id):
        row = self._one(
            f"""SELECT o.account_id,o.workspace_id,o.responsibility_id,o.scope_version,o.policy_id,
                        o.disposition,u.account_id,u.workspace_id,u.responsibility_id,u.scope_version,o.slot_at,{_STARTED}
                        FROM u2_runs u LEFT JOIN n6_occurrences o USING(occurrence_id)
                        WHERE u.run_id=? AND u.occurrence_id IS NOT NULL""",
            (run_id,),
        )
        if row is None:
            return None
        if row[:4] != row[6:10] or row[5] != "admitted":
            raise self._error("storage_integrity_unavailable")
        key, policy_id = row[:3], row[4]
        return self._work_refusal(
            self._policy(policy_id=policy_id),
            self._record(key),
            row[10],
            row[11],
            parse_stamp(self._now()),
        )

    def _work_refusal(self, policy, record, slot, started, real, *, clock=None):
        refusal = self._refusal(self._state(policy, record, real))
        if started or (refusal and refusal != "policy_paused"):
            return refusal
        slot = parse_stamp(slot)
        clock = self._observed() if clock is None else clock
        if not slot <= clock <= slot + timedelta(minutes=policy["schedule"].grace_minutes):
            return "occurrence_window_closed"
        return refusal

    def before_manual_start(self, key) -> bool:
        """Reap stale blockers in the owner's write transaction and report live work."""
        _, live = self._reap_work(key, self._parent(key), parse_stamp(self._now()))
        return live

    def _reap_work(self, key, record, real, *, clock=None, denied=False):
        changed = live = False
        for occurrence_id, policy_id, run_id, status, deadline, slot, started in self._run(
            f"""
                SELECT u.occurrence_id,o.policy_id,u.run_id,u.status,u.deadline_at,o.slot_at,{_STARTED}
                FROM u2_runs u LEFT JOIN n6_occurrences o USING(occurrence_id)
                WHERE u.account_id=? AND u.workspace_id=? AND u.responsibility_id=?
                AND u.status IN {_IN_PROGRESS}""",
            key,
        ):
            if real >= parse_stamp(deadline):
                self._u2.expire((run_id,))
                changed = True
            elif occurrence_id is None:
                live = True
            else:
                reason = (
                    "account_access_lost"
                    if denied
                    else self._work_refusal(
                        self._policy(policy_id=policy_id),
                        record,
                        slot,
                        started,
                        real,
                        clock=clock,
                    )
                )
                paused = reason == "policy_paused"
                live |= not reason or paused
                if reason and (not paused or status == "running"):
                    self._u2.halt_occurrence(occurrence_id, reason, resumable=paused)
                    changed = True
        return changed, live

    def effect_linked(self, intent_id):
        return (
            self._one("SELECT 1 FROM n6_effect_links WHERE intent_id=?", (intent_id,)) is not None
        )

    def effect_refusal(self, intent_id):
        row = self._one(f"{_LINKED_NOTICE} WHERE l.intent_id=?", (intent_id,))
        if row is None:
            return None
        self._verify_linked_notice(row)
        account, workspace, parent, policy_id, scope, notice_state, revision, control = row[:8]
        policy = self._policy(policy_id=policy_id)
        record = self._record((account, workspace, parent))
        return self._delivery_refusal(
            policy, record, scope, notice_state, revision, control, parse_stamp(self._now())
        )

    def _verify_linked_notice(self, row):
        (
            account,
            workspace,
            parent,
            _,
            scope,
            state,
            revision,
            _,
            intent_account,
            intent_workspace,
            intent_parent,
            notice_account,
            notice_id,
            notice_digest,
            raw,
            link_digest,
            generation,
            payload,
            payload_digest,
            initial,
            current,
        ) = row
        try:
            destination = FakeTarget.model_validate_json(raw).model_dump(mode="json")
            action = ACTION_ADAPTER.validate_json(payload)
            canonical = canonical_json(action.model_dump(mode="json"))
            draft = notice_draft(notice_id, notice_digest, **destination)
            if (
                (intent_account, intent_workspace, intent_parent, notice_account)
                != (account, workspace, parent, account)
                or generation != 1
                or state not in ("available", "acknowledged")
                or not initial <= revision <= current
                or _digest(raw) != link_digest
                or canonical_json(destination) != raw
                or destination not in self._fake_targets(account)
                or (canonical.decode(), _digest(canonical)) != (payload, payload_digest)
                or (
                    action.account_id,
                    action.workspace_id,
                    action.responsibility_id,
                    action.scope_version,
                )
                != (account, workspace, parent, scope)
                or action.model_dump(mode="json", include=set(draft)) != draft
            ):
                raise ValueError()
        except (ValueError, TypeError):
            raise self._error("storage_integrity_unavailable") from None

    def _delivery_refusal(
        self, policy, record, scope, notice_state, revision, control, real, *, clock=None
    ):
        refusal = self._refusal(self._state(policy, record, real))
        if refusal:
            return refusal
        if (
            notice_state not in ("available", "acknowledged")
            or record.scope_version != scope
            or record.control_version != control
            or policy["revision"] != revision
        ):
            return "policy_not_current"
        if quiet_now(policy["schedule"], clock if clock is not None else self._observed()):
            return "policy_quiet"
        return None

    def _notice_command(self, key, record, command, clock, real, prepare_fake):
        row = self._one(
            """SELECT o.policy_id,o.occurrence_id,o.scope_version,n.state,n.digest,
                        n.available_at,l.intent_id,l.destination_json,l.policy_revision,l.control_version FROM n6_notices n
                        JOIN n6_occurrences o USING(occurrence_id) LEFT JOIN n6_effect_links l USING(notice_id)
                        WHERE o.account_id=? AND o.workspace_id=? AND o.responsibility_id=? AND n.notice_id=?""",
            (*key, command.notice_id),
        )
        if row is None or row[3] not in ("available", "acknowledged"):
            raise self._error("occurrence_notice_not_current")
        (
            policy_id,
            occurrence_id,
            scope,
            state,
            digest,
            available,
            intent_id,
            destination,
            revision,
            control,
        ) = row
        if command.operation == "acknowledge":
            if state == "available":
                stamp = max(available, format_stamp(clock))
                self._run(
                    "UPDATE n6_notices SET state='acknowledged',acknowledged_at=? WHERE notice_id=?",
                    (stamp, command.notice_id),
                )
            return policy_id, occurrence_id, command.notice_id, None

        target = dict(target=command.target, audience=command.audience)
        if target not in self._fake_targets(key[0]):
            raise self._error("occurrence_target_not_supported")
        policy = self._policy(policy_id=policy_id)
        if intent_id is None:
            revision, control = policy["revision"], record.control_version
        if self._delivery_refusal(
            policy, record, scope, state, revision, control, real, clock=clock
        ):
            raise self._error("occurrence_notice_not_current")
        raw = canonical_json(target)
        if intent_id:
            if raw != destination:
                raise self._error("occurrence_notice_not_current")
        else:
            if prepare_fake is None:
                raise self._error("occurrence_notice_not_current")
            self._space(rows=1, nbytes=len(raw))
            intent_id = prepare_fake(
                key=key, record=record, notice_id=command.notice_id, digest=digest, **target
            )
            linked = self._one(
                f"SELECT 1 FROM effect_intents WHERE {_WHERE} AND intent_id=?", (*key, intent_id)
            )
            if not linked:
                raise self._error("storage_integrity_unavailable")
            self._space(rows=1, nbytes=len(raw))
            self._run(
                "INSERT INTO n6_effect_links VALUES (?,?,?,?,?,?)",
                (command.notice_id, intent_id, revision, control, raw, _digest(raw)),
            )
        return policy_id, occurrence_id, command.notice_id, intent_id

    def tick_candidates(self, cursor):
        base = f"""SELECT DISTINCT {_KEY} FROM n6_policies p WHERE (
            p.state IN {_LIVE} OR EXISTS (
                SELECT 1 FROM n6_occurrences o JOIN u2_runs u USING(occurrence_id)
                LEFT JOIN n6_notices n USING(occurrence_id) WHERE o.policy_id=p.policy_id
                AND (u.status IN {_IN_PROGRESS} OR (u.status='complete' AND (n.state='deferred' OR n.state IS NULL)))
            ))"""
        order = f" ORDER BY {_KEY} LIMIT ?"
        if cursor is None:
            return self._run(base + order, (_BATCH,))
        result = self._run(base + f" AND ({_KEY})>(?,?,?)" + order, (*cursor, _BATCH))
        if len(result) < _BATCH:
            result.extend(
                self._run(base + f" AND ({_KEY})<=(?,?,?)" + order, (*cursor, _BATCH - len(result)))
            )
        return result

    def tick(self, key, *, denied):
        record, policy = self._record(key), self._policy(key=key)
        if record is None or policy is None:
            return False
        clock, real = self._observed(), parse_stamp(self._now())
        changed = False
        if policy["state"] not in _TERMINAL and self._expired(policy, real):
            self._terminal_grant(policy["grant_id"], "expired")
            policy = self._policy(key=key)
            changed = True
        reaped, _ = self._reap_work(key, record, real, clock=clock, denied=denied)
        changed |= reaped
        changed |= self._recover_notices(key, record, clock, real, denied=denied)
        state = self._state(policy, record, real)
        if state == "active" and not denied and self._fatigued(policy):
            self._transition(policy, "attention_required")
            return True
        if state not in ("active", "paused") or "schedule" not in policy["schedule"].triggers:
            return changed
        latest = latest_slot(policy["schedule"], clock)
        if latest is None or not self._new_slot(key, policy, format_stamp(latest)):
            return changed
        if self._count("n6_occurrences", key) >= MAX_OCCURRENCES_PER_PARENT:
            if state == "active":
                self._transition(policy, "attention_required")
                return True
        elif self._has_space(rows=1, nbytes=0):
            suppression = "grace_elapsed" if slot_due(policy["schedule"], clock) is None else None
            self._observe(
                key,
                record,
                policy,
                format_stamp(latest),
                "schedule",
                clock,
                real,
                denied=denied,
                suppression=suppression,
            )
            return True
        return changed

    def _report_digest(self, run_id):
        row = self._one(
            "SELECT sha256,body FROM u2_artifacts WHERE run_id=? AND name='decision_report.md'",
            (run_id,),
        )
        if row is None or row[0] != _digest(row[1]):
            raise self._error("storage_integrity_unavailable")
        return row[0]

    def _recover_notices(self, key, record, clock, real, *, denied):
        rows = self._run(
            """SELECT o.occurrence_id,o.policy_id,u.run_id,o.observed_at,n.notice_id,n.reason
                         FROM n6_occurrences o
                         JOIN u2_runs u USING(occurrence_id) LEFT JOIN n6_notices n USING(occurrence_id)
                         WHERE o.account_id=? AND o.workspace_id=? AND o.responsibility_id=? AND u.status='complete'
                         AND (n.state='deferred' OR n.state IS NULL) ORDER BY o.slot_at""",
            key,
        )
        changed = False
        stamp = format_stamp(clock)
        for occurrence_id, policy_id, run_id, observed_at, notice_id, old_reason in rows:
            policy = self._policy(policy_id=policy_id)
            state = self._state(policy, record, real)
            schedule = policy["schedule"]
            if state in _TERMINAL:
                notice_state, reason = "suppressed", f"policy_{state}"
            elif stamp < observed_at:
                notice_state, reason = "deferred", "clock_rollback"
            elif state == "paused":
                notice_state, reason = "deferred", "policy_paused"
            elif quiet_now(schedule, clock):
                notice_state, reason = "deferred", "quiet_hours"
            elif denied:
                notice_state, reason = "deferred", "runtime_unavailable"
            else:
                notice_state, reason = self._attention(key[0], stamp, schedule.max_notices_per_day)
            available = stamp if notice_state == "available" else None
            if notice_id is None and self._has_space(rows=1, nbytes=0):
                self._run(
                    "INSERT INTO n6_notices VALUES (?,?,?,?,?,?,?,?,NULL)",
                    (
                        _notice_id(occurrence_id),
                        key[0],
                        occurrence_id,
                        self._report_digest(run_id),
                        schedule.max_notices_per_day,
                        notice_state,
                        reason,
                        available,
                    ),
                )
                changed = True
            elif notice_id is not None and (notice_state != "deferred" or reason != old_reason):
                self._run(
                    "UPDATE n6_notices SET state=?,reason=?,available_at=? WHERE notice_id=?",
                    (notice_state, reason, available, notice_id),
                )
                changed = True
        return changed

    def _attention(self, account, stamp, policy_cap):
        start = stamp[:10]
        count, prior_cap = self._one(
            """SELECT count(*),min(max_notices_per_day) FROM n6_notices
                                      WHERE account_id=? AND available_at>=? AND available_at<?""",
            (account, start, start + "U"),
        )
        if count >= min(policy_cap, prior_cap if prior_cap is not None else policy_cap):
            return "suppressed", "attention_limit"
        return "available", None

    def verify(self):
        if self._run("SELECT digest FROM n6_binding WHERE singleton=1") != [
            (self._binding.digest,)
        ]:
            raise self._error("occurrence_binding_mismatch")
        try:
            self._verify_records()
        except (ValueError, TypeError, KeyError):
            raise self._error("storage_integrity_unavailable") from None

    def _verify_records(self):
        rows = self._run("SELECT * FROM n6_grants")
        for (
            grant_id,
            account,
            workspace,
            parent,
            version,
            digest,
            kind,
            maximum,
            expiry,
            mask,
            revoked,
            expired,
        ) in rows:
            if (
                digest != self._scope_digest((account, workspace, parent), version)
                or parse_stamp(expiry) > self._cutoff
                or self._admissions(grant_id) > maximum
            ):
                raise ValueError()
            children = self._run(f"{_POLICY} WHERE p.grant_id=?", (grant_id,))
            if not 1 <= len(children) <= MAX_POLICIES_PER_GRANT:
                raise ValueError()
            for child in children:
                policy = self._decode_policy(child)
                key = self._one(
                    f"SELECT {_KEY} FROM n6_policies WHERE policy_id=?", (policy["policy_id"],)
                )
                if (
                    key[:2] != (account, workspace)
                    or (kind == "named" and key[2] != parent)
                    or digest != self._scope_digest(key, policy["scope_version"])
                    or _trigger_mask(policy["schedule"]) & ~mask
                    or policy["armed_at"] != format_stamp(parse_stamp(policy["armed_at"]))
                    or ((revoked or expired) and policy["state"] not in _TERMINAL)
                ):
                    raise ValueError()
        self._verify_observations()
        self._verify_receipts()
        for table, limit in (
            ("n6_occurrences", MAX_OCCURRENCES_PER_PARENT),
            ("n6_signals", MAX_SIGNALS_PER_PARENT),
            ("n6_commands", MAX_COMMANDS_PER_PARENT),
            ("n6_policies", MAX_POLICIES_PER_PARENT),
        ):
            if self._one(
                f"SELECT 1 FROM {table} GROUP BY {_KEY} HAVING count(*)>? LIMIT 1", (limit,)
            ):
                raise ValueError()
        counts = " + ".join(f"(SELECT count(*) FROM {table})" for table in N6_RECORDS)
        sizes = " + ".join(
            f"(SELECT coalesce(sum(length({column})),0) FROM {table})"
            for table, column in N6_PAYLOADS
        )
        if self._one(
            f"SELECT row_count>=({counts}),payload_bytes>=({sizes}) FROM handoff_usage WHERE singleton=1"
        ) != (1, 1):
            raise ValueError()

    def _verify_observations(self):
        checks = (
            """SELECT 1 FROM n6_occurrences o LEFT JOIN n6_policies p USING(policy_id) LEFT JOIN u2_runs u USING(occurrence_id)
               WHERE p.policy_id IS NULL OR (o.policy_revision NOT BETWEEN p.initial_revision AND p.revision)
               OR (o.disposition='admitted')<>(u.run_id IS NOT NULL)
               OR (u.run_id IS NOT NULL AND (u.account_id,u.workspace_id,u.responsibility_id,u.scope_version)
                   IS NOT (o.account_id,o.workspace_id,o.responsibility_id,o.scope_version))""",
            """SELECT 1 FROM u2_runs u LEFT JOIN n6_occurrences o USING(occurrence_id)
               WHERE u.occurrence_id IS NOT NULL AND o.occurrence_id IS NULL""",
            """SELECT 1 FROM n6_occurrences o JOIN u2_runs u USING(occurrence_id)
               WHERE u.status IN ('queued','running') GROUP BY o.account_id,o.workspace_id,o.responsibility_id HAVING count(*)>1""",
            """SELECT 1 FROM n6_occurrences o JOIN n6_policies p USING(policy_id)
               WHERE o.disposition='admitted' GROUP BY p.grant_id,o.slot_at HAVING count(*)>1""",
            """SELECT 1 FROM n6_signals s JOIN n6_occurrences o USING(occurrence_id)
               JOIN n6_policies p USING(policy_id) GROUP BY p.grant_id,s.event_id
               HAVING min(s.trigger)<>max(s.trigger) OR min(o.slot_at)<>max(o.slot_at)""",
            """SELECT 1 FROM n6_notices n JOIN n6_occurrences o USING(occurrence_id)
               WHERE n.available_at<o.observed_at""",
            """SELECT 1 FROM n6_notices WHERE available_at IS NOT NULL GROUP BY account_id,substr(available_at,1,10)
               HAVING count(*)>min(max_notices_per_day)""",
        )
        if any(self._one(query + " LIMIT 1") for query in checks):
            raise ValueError()
        for (
            notice_id,
            occurrence_id,
            account,
            owner,
            digest,
            status,
            run_id,
            cap,
            policy_id,
        ) in self._run("""
                SELECT n.notice_id,n.occurrence_id,n.account_id,o.account_id,n.digest,u.status,u.run_id,
                n.max_notices_per_day,o.policy_id FROM n6_notices n LEFT JOIN n6_occurrences o USING(occurrence_id)
                LEFT JOIN u2_runs u USING(occurrence_id)"""):
            if (
                account != owner
                or notice_id != _notice_id(occurrence_id)
                or status != "complete"
                or self._report_digest(run_id) != digest
                or self._policy(policy_id=policy_id)["schedule"].max_notices_per_day != cap
            ):
                raise ValueError()
        for row in self._run(_LINKED_NOTICE):
            self._verify_linked_notice(row)

    def _verify_receipts(self):
        for (
            account,
            workspace,
            parent,
            scope,
            command_id,
            fingerprint,
            raw,
            operation,
            policy,
            occurrence,
            notice,
            intent,
        ) in self._run(
            "SELECT * FROM n6_commands",
        ):
            key = (account, workspace, parent)
            envelope = OccurrenceEnvelope.model_validate_json(raw)
            command = envelope.command
            if (
                fingerprint != _digest(raw)
                or raw != canonical_json(envelope.model_dump(mode="json"))
                or (envelope.command_id, command.operation, command.expected_scope_version)
                != (command_id, operation, scope)
                or self._one(
                    f"SELECT 1 FROM n6_policies WHERE {_WHERE} AND policy_id=?", (*key, policy)
                )
                is None
            ):
                raise ValueError()
            if operation == "signal":
                signal = self._one(
                    """SELECT s.trigger,o.slot_at,o.policy_id,o.occurrence_id FROM n6_signals s
                    JOIN n6_occurrences o USING(occurrence_id) WHERE s.account_id=? AND s.workspace_id=?
                    AND s.responsibility_id=? AND s.event_id=?""",
                    (*key, command.event_id),
                )
                if signal != (
                    command.trigger,
                    format_stamp(parse_stamp(command.slot_at)),
                    policy,
                    occurrence,
                ):
                    raise ValueError()
            if operation in ("acknowledge", "prepare_fake"):
                row = self._one(
                    """SELECT o.policy_id,n.occurrence_id,n.state,l.intent_id,l.destination_json FROM n6_notices n
                    JOIN n6_occurrences o USING(occurrence_id) LEFT JOIN n6_effect_links l USING(notice_id)
                    WHERE n.notice_id=?""",
                    (notice,),
                )
                if notice != command.notice_id or row is None or row[:2] != (policy, occurrence):
                    raise ValueError()
                if operation == "acknowledge" and (row[2] != "acknowledged" or intent is not None):
                    raise ValueError()
                if operation == "prepare_fake" and (
                    intent is None
                    or row[3:]
                    != (
                        intent,
                        canonical_json(dict(target=command.target, audience=command.audience)),
                    )
                ):
                    raise ValueError()
            elif (
                notice is not None
                or intent is not None
                or (operation != "signal" and occurrence is not None)
            ):
                raise ValueError()
