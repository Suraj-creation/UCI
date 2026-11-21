"""Additive level-4 DDL. No connections, transactions or old schema edits."""

from .models import MAX_INTEGER

EFFECT_TABLES = (
    "effects_binding",
    "effect_payer_partitions",
    "effect_runtime_meta",
    "effect_permissions",
    "effect_intents",
    "effect_intent_versions",
    "effect_preparations",
    "effect_actions",
    "effect_approvals",
    "effect_attempts",
    "effect_lookups",
    "effect_charges",
    "effect_charge_events",
    "effect_evidence",
    "effect_budget_incidents",
    "effect_audit",
    "effect_command_receipts",
)
EFFECT_RECORDS = EFFECT_TABLES[3:]
EFFECT_PAYLOADS = {
    "effect_intent_versions": "canonical_json",
    "effect_actions": "canonical_json",
    "effect_charge_events": "state_json",
    "effect_evidence": "fact_json",
    "effect_command_receipts": "result_json",
}
KEY = "account_id,workspace_id,responsibility_id"
PREFIX = "account_id TEXT NOT NULL,workspace_id TEXT NOT NULL,responsibility_id TEXT NOT NULL"
PARENT = f"FOREIGN KEY({KEY}) REFERENCES parent_allowances({KEY})"
NONNEG = f"BETWEEN 0 AND {MAX_INTEGER}"
POS = f"BETWEEN 1 AND {MAX_INTEGER}"
ABORT = "BEGIN SELECT RAISE(ABORT,'immutable'); END"


def _immutable(table, columns=None):
    return [
        f"CREATE TRIGGER {table}_pins_immutable BEFORE UPDATE{(' OF ' + columns) if columns else ''} ON {table} {ABORT}",
        f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} {ABORT}",
    ]


def _effect_anchor_statements():
    return [
        """CREATE TABLE effects_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        effects_digest TEXT NOT NULL CHECK(length(effects_digest)=64),store_id TEXT NOT NULL,
        instance_id TEXT NOT NULL,accounting_digest TEXT NOT NULL CHECK(length(accounting_digest)=64),
        receiver_id TEXT NOT NULL,receiver_key_fingerprint TEXT NOT NULL CHECK(length(receiver_key_fingerprint)=64),
        catalogue_version TEXT NOT NULL CHECK(catalogue_version='fake-effects-v1'),
        worker_ids_json TEXT NOT NULL,targets_json TEXT NOT NULL,limits_json TEXT NOT NULL,recorded_at TEXT NOT NULL) STRICT""",
        *_immutable("effects_binding"),
        f"""CREATE TABLE effect_runtime_meta (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        receiver_initialized INTEGER NOT NULL CHECK(receiver_initialized IN (0,1)),
        header_fingerprint TEXT CHECK(header_fingerprint IS NULL OR length(header_fingerprint)=64),
        audit_sequence INTEGER NOT NULL CHECK(audit_sequence {NONNEG}),
        CHECK((receiver_initialized=1)=(header_fingerprint IS NOT NULL))) STRICT""",
        f"CREATE TRIGGER effect_runtime_meta_monotonic BEFORE UPDATE ON effect_runtime_meta WHEN NEW.receiver_initialized<OLD.receiver_initialized OR (OLD.receiver_initialized=1 AND NEW.header_fingerprint IS NOT OLD.header_fingerprint) OR NEW.audit_sequence<OLD.audit_sequence {ABORT}",
        f"CREATE TRIGGER effect_runtime_meta_no_delete BEFORE DELETE ON effect_runtime_meta {ABORT}",
    ]


def _effect_statements(*, u2=False, computer=False):
    def nums(names):
        return ",".join(f"{n} INTEGER NOT NULL CHECK({n} {NONNEG})" for n in names.split())

    amounts = "reserved_attempts reserved_bytes reserved_fixture_units reserved_slots bytes_consumed bytes_reserved bytes_unknown bytes_released fixture_consumed fixture_reserved fixture_unknown fixture_released slots_held"
    result = [
        *_effect_anchor_statements(),
        """CREATE TABLE effect_payer_partitions (payer_id TEXT PRIMARY KEY,
        recovery_reserve INTEGER NOT NULL CHECK(recovery_reserve=8),
        FOREIGN KEY(payer_id) REFERENCES accounting_payers(payer_id)) STRICT""",
        *_immutable("effect_payer_partitions"),
        f"""CREATE TABLE effect_permissions (permission_id TEXT PRIMARY KEY,{PREFIX},intent_id TEXT NOT NULL,
        scope_version INTEGER NOT NULL CHECK(scope_version {POS}),name TEXT NOT NULL,issuer_id TEXT NOT NULL,
        operation TEXT NOT NULL CHECK(operation IN ('message.send','document.update')),target TEXT NOT NULL,audience TEXT,
        version INTEGER NOT NULL CHECK(version {POS}),forward_active INTEGER NOT NULL CHECK(forward_active IN (0,1)),
        recovery_active INTEGER NOT NULL CHECK(recovery_active IN (0,1)),forward_expires_at TEXT NOT NULL,
        recovery_expires_at TEXT NOT NULL,created_at TEXT NOT NULL,{PARENT},
        FOREIGN KEY(intent_id) REFERENCES effect_intents(intent_id) DEFERRABLE INITIALLY DEFERRED) STRICT""",
        *_immutable(
            "effect_permissions",
            f"permission_id,{KEY},intent_id,scope_version,name,issuer_id,operation,target,audience,forward_expires_at,recovery_expires_at,created_at",
        ),
        f"CREATE TRIGGER effect_permissions_revoke_only BEFORE UPDATE ON effect_permissions WHEN NEW.forward_active>OLD.forward_active OR NEW.recovery_active>OLD.recovery_active OR NEW.version<>OLD.version+OLD.forward_active-NEW.forward_active {ABORT}",
        f"""CREATE TABLE effect_intents (intent_id TEXT PRIMARY KEY,{PREFIX},request_id TEXT NOT NULL,
        request_fingerprint TEXT NOT NULL CHECK(length(request_fingerprint)=64),
        generation INTEGER NOT NULL CHECK(generation {POS}),permission_id TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('queued','preparing','prepared','approved','admitted','invalidated','rejected','cancelled')),
        fence INTEGER NOT NULL CHECK(fence {NONNEG}),created_by TEXT NOT NULL,created_at TEXT NOT NULL,
        UNIQUE({KEY},request_id),{PARENT},FOREIGN KEY(permission_id) REFERENCES effect_permissions(permission_id)) STRICT""",
        *_immutable(
            "effect_intents",
            f"intent_id,{KEY},request_id,request_fingerprint,created_by,created_at",
        ),
        f"CREATE TRIGGER effect_intents_monotonic BEFORE UPDATE ON effect_intents WHEN NEW.generation<OLD.generation OR NEW.generation>OLD.generation+1 OR NEW.fence<OLD.fence OR (OLD.status='admitted' AND (NEW.status<>'admitted' OR NEW.generation<>OLD.generation)) {ABORT}",
        f"""CREATE TABLE effect_intent_versions (intent_id TEXT NOT NULL,generation INTEGER NOT NULL CHECK(generation {POS}),
        permission_id TEXT NOT NULL,scope_version INTEGER NOT NULL CHECK(scope_version {POS}),canonical_json TEXT NOT NULL,
        digest TEXT NOT NULL CHECK(length(digest)=64),content_charge_id TEXT NOT NULL,created_command_id TEXT NOT NULL,
        created_at TEXT NOT NULL,PRIMARY KEY(intent_id,generation),FOREIGN KEY(intent_id) REFERENCES effect_intents(intent_id),
        FOREIGN KEY(permission_id) REFERENCES effect_permissions(permission_id),
        FOREIGN KEY(content_charge_id) REFERENCES effect_charges(charge_id) DEFERRABLE INITIALLY DEFERRED) STRICT""",
        *_immutable("effect_intent_versions"),
        f"""CREATE TABLE effect_preparations (intent_id TEXT NOT NULL,generation INTEGER NOT NULL CHECK(generation {POS}),
        preparation_no INTEGER NOT NULL CHECK(preparation_no {POS}),worker_id TEXT NOT NULL,instance_id TEXT NOT NULL,
        owner_incarnation TEXT NOT NULL,fence INTEGER NOT NULL CHECK(fence {POS}),
        parent_record_version INTEGER NOT NULL CHECK(parent_record_version {POS}),
        parent_control_version INTEGER NOT NULL CHECK(parent_control_version {POS}),
        status TEXT NOT NULL CHECK(status IN ('open','closed')),close_basis TEXT,charge_id TEXT NOT NULL UNIQUE,
        fixture_report INTEGER NOT NULL CHECK(fixture_report {NONNEG}),opened_at TEXT NOT NULL,closed_at TEXT,
        CHECK((status='open')=(closed_at IS NULL)),PRIMARY KEY(intent_id,generation,preparation_no),
        FOREIGN KEY(intent_id,generation) REFERENCES effect_intent_versions(intent_id,generation),
        FOREIGN KEY(charge_id) REFERENCES effect_charges(charge_id)) STRICT""",
        *_immutable(
            "effect_preparations",
            "intent_id,generation,preparation_no,worker_id,instance_id,owner_incarnation,fence,parent_record_version,parent_control_version,charge_id,opened_at",
        ),
        f"CREATE TRIGGER effect_preparations_monotonic BEFORE UPDATE ON effect_preparations WHEN NEW.fixture_report<OLD.fixture_report OR (OLD.status='closed' AND (NEW.status<>'closed' OR NEW.closed_at IS NOT OLD.closed_at OR NEW.close_basis IS NOT OLD.close_basis)) {ABORT}",
        "CREATE UNIQUE INDEX effect_preparations_one_open ON effect_preparations(intent_id) WHERE status='open'",
        f"""CREATE TABLE effect_actions (action_id TEXT PRIMARY KEY,intent_id TEXT NOT NULL,
        generation INTEGER NOT NULL CHECK(generation {POS}),preparation_no INTEGER NOT NULL CHECK(preparation_no {POS}),
        canonical_json TEXT NOT NULL,digest TEXT NOT NULL CHECK(length(digest)=64),adopted_at TEXT NOT NULL,
        UNIQUE(intent_id,generation),FOREIGN KEY(intent_id,generation,preparation_no)
        REFERENCES effect_preparations(intent_id,generation,preparation_no)) STRICT""",
        *_immutable("effect_actions"),
        f"""CREATE TABLE effect_approvals (approval_id TEXT PRIMARY KEY,action_id TEXT NOT NULL,
        review_revision INTEGER NOT NULL CHECK(review_revision {POS}),intended_approver TEXT NOT NULL,
        surface TEXT NOT NULL CHECK(surface='native-responsibility-http-v1'),session_hash TEXT,context_hash TEXT,
        parent_record_version INTEGER NOT NULL CHECK(parent_record_version {POS}),
        parent_scope_version INTEGER NOT NULL CHECK(parent_scope_version {POS}),
        parent_control_version INTEGER NOT NULL CHECK(parent_control_version {POS}),permission_version INTEGER NOT NULL CHECK(permission_version {POS}),
        status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected','consumed','invalidated','needs_fresh_review')),
        created_at TEXT NOT NULL,expires_at TEXT NOT NULL,decided_at TEXT,consumed_at TEXT,
        FOREIGN KEY(action_id) REFERENCES effect_actions(action_id)) STRICT""",
        *_immutable(
            "effect_approvals",
            "approval_id,action_id,intended_approver,surface,parent_record_version,parent_scope_version,parent_control_version,permission_version,created_at",
        ),
        f"CREATE TRIGGER effect_approvals_monotonic BEFORE UPDATE ON effect_approvals WHEN NEW.review_revision<=OLD.review_revision OR OLD.status IN ('consumed','rejected','invalidated') OR (OLD.status='approved' AND NEW.status NOT IN ('consumed','invalidated','needs_fresh_review')) {ABORT}",
        "CREATE UNIQUE INDEX effect_approvals_one_live ON effect_approvals(action_id) WHERE status IN ('pending','approved')",
        f"""CREATE TABLE effect_attempts (attempt_id TEXT PRIMARY KEY,intent_id TEXT NOT NULL UNIQUE,action_id TEXT NOT NULL UNIQUE,
        approval_id TEXT NOT NULL UNIQUE,owner_incarnation TEXT NOT NULL,owner_fence INTEGER NOT NULL CHECK(owner_fence {POS}),
        operation_id TEXT NOT NULL UNIQUE,idempotency_key TEXT NOT NULL UNIQUE,charge_id TEXT NOT NULL UNIQUE,
        admitted_at TEXT NOT NULL,acceptance_expires_at TEXT NOT NULL,
        outcome TEXT NOT NULL CHECK(outcome IN ('unknown','succeeded','failed','conflicted')),
        usage_state TEXT NOT NULL CHECK(usage_state IN ('unknown','final','conflicted')),
        stop_state TEXT NOT NULL CHECK(stop_state IN ('unknown','stopped','conflicted')),
        observed_invocations INTEGER NOT NULL CHECK(observed_invocations {NONNEG}),
        committed_effects INTEGER NOT NULL CHECK(committed_effects {NONNEG}),
        FOREIGN KEY(intent_id) REFERENCES effect_intents(intent_id),FOREIGN KEY(action_id) REFERENCES effect_actions(action_id),
        FOREIGN KEY(approval_id) REFERENCES effect_approvals(approval_id),FOREIGN KEY(charge_id) REFERENCES effect_charges(charge_id)) STRICT""",
        *_immutable(
            "effect_attempts",
            "attempt_id,intent_id,action_id,approval_id,owner_incarnation,owner_fence,operation_id,idempotency_key,charge_id,admitted_at,acceptance_expires_at",
        ),
        f"CREATE TRIGGER effect_attempts_monotonic BEFORE UPDATE ON effect_attempts WHEN NEW.observed_invocations<OLD.observed_invocations OR NEW.committed_effects<OLD.committed_effects OR (OLD.outcome='conflicted' AND NEW.outcome<>'conflicted') OR (OLD.usage_state='conflicted' AND NEW.usage_state<>'conflicted') OR (OLD.stop_state='conflicted' AND NEW.stop_state<>'conflicted') {ABORT}",
        f"""CREATE TABLE effect_lookups (lookup_id TEXT PRIMARY KEY,attempt_id TEXT NOT NULL,
        number INTEGER NOT NULL CHECK(number {POS}),command_id TEXT NOT NULL,permission_id TEXT NOT NULL,
        charge_id TEXT NOT NULL UNIQUE,state TEXT NOT NULL CHECK(state IN ('pending','completed','unknown')),
        requested_at TEXT NOT NULL,completed_at TEXT,result_evidence_id TEXT,UNIQUE(attempt_id,number),
        CHECK((state='pending')=(completed_at IS NULL)),FOREIGN KEY(attempt_id) REFERENCES effect_attempts(attempt_id),
        FOREIGN KEY(permission_id) REFERENCES effect_permissions(permission_id),FOREIGN KEY(charge_id) REFERENCES effect_charges(charge_id),
        FOREIGN KEY(result_evidence_id) REFERENCES effect_evidence(evidence_id)) STRICT""",
        *_immutable(
            "effect_lookups",
            "lookup_id,attempt_id,number,command_id,permission_id,charge_id,requested_at",
        ),
        f"CREATE TRIGGER effect_lookups_final BEFORE UPDATE ON effect_lookups WHEN OLD.state<>'pending' OR NEW.state='pending' {ABORT}",
        "CREATE UNIQUE INDEX effect_lookups_one_pending ON effect_lookups(attempt_id) WHERE state='pending'",
        f"""CREATE TABLE effect_charges (charge_id TEXT PRIMARY KEY,{PREFIX},payer_id TEXT NOT NULL,
        permission_id TEXT NOT NULL,source_id TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL CHECK(kind IN ('content','preparation','effect','recovery')),
        partition TEXT NOT NULL CHECK(partition IN ('forward','recovery')),
        {nums(amounts)},revision INTEGER NOT NULL CHECK(revision {POS}),created_at TEXT NOT NULL,
        CHECK((kind='recovery')=(partition='recovery')),CHECK(slots_held<=reserved_slots),
        CHECK(bytes_released<=reserved_bytes AND fixture_released<=reserved_fixture_units),
        CHECK(bytes_consumed+bytes_reserved+bytes_unknown+bytes_released>=reserved_bytes),
        CHECK(fixture_consumed+fixture_reserved+fixture_unknown+fixture_released>=reserved_fixture_units),
        {PARENT},FOREIGN KEY(payer_id) REFERENCES accounting_payers(payer_id),
        FOREIGN KEY(permission_id) REFERENCES effect_permissions(permission_id)) STRICT""",
        *_immutable(
            "effect_charges",
            f"charge_id,{KEY},payer_id,permission_id,source_id,kind,partition,reserved_attempts,reserved_bytes,reserved_fixture_units,reserved_slots,created_at",
        ),
        f"CREATE TRIGGER effect_charges_monotonic BEFORE UPDATE ON effect_charges WHEN NEW.bytes_consumed<OLD.bytes_consumed OR NEW.fixture_consumed<OLD.fixture_consumed OR NEW.revision<=OLD.revision {ABORT}",
        "CREATE TRIGGER effect_charges_event_required BEFORE UPDATE ON effect_charges WHEN NOT EXISTS(SELECT 1 FROM effect_charge_events e WHERE e.charge_id=OLD.charge_id AND e.event_no=NEW.revision AND "
        + " AND ".join(
            f"json_extract(e.state_json,'$.{name}')=NEW.{name}" for name in amounts.split()
        )
        + ") BEGIN SELECT RAISE(ABORT,'effect_missing_event'); END",
        f"""CREATE TABLE effect_charge_events (charge_id TEXT NOT NULL,event_no INTEGER NOT NULL CHECK(event_no {POS}),
        source TEXT NOT NULL CHECK(source IN ('content','reservation','preparer','owner','receiver','lookup')),
        witness_id TEXT NOT NULL,reason TEXT NOT NULL,state_json TEXT NOT NULL,recorded_at TEXT NOT NULL,
        PRIMARY KEY(charge_id,event_no),UNIQUE(charge_id,source,witness_id),FOREIGN KEY(charge_id) REFERENCES effect_charges(charge_id)) STRICT""",
        *_immutable("effect_charge_events"),
        f"""CREATE TABLE effect_evidence (evidence_id TEXT PRIMARY KEY,attempt_id TEXT NOT NULL,
        evidence_no INTEGER NOT NULL CHECK(evidence_no {POS}),
        receipt_id TEXT NOT NULL,receiver_id TEXT NOT NULL,body_hash TEXT NOT NULL CHECK(length(body_hash)=64),
        fact_json TEXT NOT NULL,source TEXT NOT NULL CHECK(source IN ('receiver','local_no_handoff','receiver_bound_violation','receiver_range_violation','receiver_protocol_conflict')),
        lookup_id TEXT,recorded_at TEXT NOT NULL,UNIQUE(receiver_id,receipt_id,body_hash),UNIQUE(attempt_id,evidence_no),
        FOREIGN KEY(attempt_id) REFERENCES effect_attempts(attempt_id),FOREIGN KEY(lookup_id) REFERENCES effect_lookups(lookup_id)) STRICT""",
        *_immutable("effect_evidence"),
        f"""CREATE TABLE effect_budget_incidents (incident_id TEXT PRIMARY KEY,{PREFIX},payer_id TEXT NOT NULL,
        charge_id TEXT NOT NULL,charge_revision INTEGER NOT NULL CHECK(charge_revision {POS}),evidence_id TEXT NOT NULL,previous_evidence_id TEXT,
        reason TEXT NOT NULL CHECK(reason IN ('usage_qualification_lost','stop_qualification_lost','bound_exceeded','fact_bound_exceeded','amount_out_of_range')),
        {nums("fixture_credit bytes_credit slot_credit")},recorded_at TEXT NOT NULL,
        UNIQUE(charge_id,evidence_id,reason),{PARENT},FOREIGN KEY(payer_id) REFERENCES accounting_payers(payer_id),
        FOREIGN KEY(charge_id) REFERENCES effect_charges(charge_id),FOREIGN KEY(evidence_id) REFERENCES effect_evidence(evidence_id),
        FOREIGN KEY(previous_evidence_id) REFERENCES effect_evidence(evidence_id)) STRICT""",
        *_immutable("effect_budget_incidents"),
        f"""CREATE TABLE effect_audit (sequence INTEGER PRIMARY KEY CHECK(sequence {POS}),{PREFIX},intent_id TEXT,
        event TEXT NOT NULL,actor_role TEXT NOT NULL CHECK(actor_role IN ('human','preparer','owner','receiver')),
        actor_id TEXT NOT NULL,reference_id TEXT NOT NULL,recorded_at TEXT NOT NULL,{PARENT},
        FOREIGN KEY(intent_id) REFERENCES effect_intents(intent_id)) STRICT""",
        *_immutable("effect_audit"),
        f"""CREATE TABLE effect_command_receipts ({PREFIX},principal_id TEXT NOT NULL,command_id TEXT NOT NULL,
        fingerprint TEXT NOT NULL CHECK(length(fingerprint)=64),operation TEXT NOT NULL,instance_id TEXT,
        result_json TEXT NOT NULL,recorded_at TEXT NOT NULL,PRIMARY KEY({KEY},principal_id,command_id),{PARENT}) STRICT""",
        *_immutable("effect_command_receipts"),
        f"CREATE UNIQUE INDEX effect_intents_scope_status ON effect_intents({KEY},status,created_at,intent_id)",
        "CREATE UNIQUE INDEX effect_preparations_holder ON effect_preparations(instance_id,status,intent_id,generation,preparation_no)",
        "CREATE UNIQUE INDEX effect_evidence_original ON effect_evidence(attempt_id,recorded_at,evidence_id)",
        f"CREATE UNIQUE INDEX effect_charges_parent ON effect_charges({KEY},partition,kind,charge_id)",
        "CREATE UNIQUE INDEX effect_charges_payer ON effect_charges(payer_id,partition,kind,charge_id)",
        "CREATE UNIQUE INDEX effect_incidents_payer ON effect_budget_incidents(payer_id,charge_id,incident_id)",
        f"CREATE UNIQUE INDEX effect_audit_parent ON effect_audit({KEY},sequence)",
    ]
    result.extend(_combined_statements(u2=u2, computer=computer))
    return result


def _combined_statements(*, u2=False, computer=False):
    # Pure actual liability: no subtraction of old planning overrun amounts.
    def sums(where, expression):
        return f"coalesce((SELECT sum({expression}) FROM effect_charges c WHERE {where}),0)"

    parent = "c.account_id=p.account_id AND c.workspace_id=p.workspace_id AND c.responsibility_id=p.responsibility_id"
    payer = "c.payer_id=y.payer_id"
    fixture = "fixture_consumed+fixture_reserved+fixture_unknown"

    def p(expr):
        return sums(parent, expr)

    def y(expr):
        return sums(payer, expr)

    def u2_value(field):
        return (
            f"+coalesce((SELECT u.{field} FROM u2_parent_usage u WHERE u.account_id=p.account_id "
            "AND u.workspace_id=p.workspace_id AND u.responsibility_id=p.responsibility_id),0)"
            if u2
            else ""
        )

    u2_payer_slots = (
        "+(SELECT count(*) FROM u2_attempts u WHERE u.payer_id=y.payer_id AND u.status='running')"
        if u2
        else ""
    )

    def n8(where, *, slots=False, multiplier=1):
        if not computer:
            return ""
        occupied = " AND c.status IN ('reserved','cleanup_required')" if slots else ""
        return f"+({multiplier}* (SELECT count(*) FROM n8_steps c WHERE {where}{occupied}))"

    return [
        f"""CREATE VIEW effect_combined_parents AS SELECT p.*,
        p.attempts_settled+p.attempts_reserved+{p("reserved_attempts")}{u2_value("attempts")}{n8(parent)} AS attempts_used,
        p.checkpoint_bytes_settled+{p("bytes_consumed")}{u2_value("bytes_consumed")}{n8(parent, multiplier=512)} AS bytes_consumed,
        p.checkpoint_bytes_reserved+{p("bytes_reserved")}{u2_value("bytes_reserved")} AS bytes_reserved,
        {p("bytes_unknown")} AS bytes_unknown,
        p.fixture_units_settled+{p("fixture_consumed")}{n8(parent)} AS fixture_consumed,
        p.fixture_units_reserved+{p("fixture_reserved")} AS fixture_reserved,
        p.fixture_units_unknown+{p("fixture_unknown")} AS fixture_unknown,
        p.fixture_units_settled+p.fixture_units_reserved+p.fixture_units_unknown+{sums(parent + " AND c.partition='forward'", fixture)}{n8(parent)} AS fixture_forward,
        {sums(parent + " AND c.partition='recovery'", fixture)} AS fixture_recovery,
        {p("slots_held")}+(SELECT count(*) FROM planning_attempts t WHERE t.account_id=p.account_id AND t.workspace_id=p.workspace_id AND t.responsibility_id=p.responsibility_id AND t.status='open'){u2_value("slots")}{n8(parent, slots=True)} AS slots_held,
        EXISTS(SELECT 1 FROM effect_budget_incidents b WHERE b.account_id=p.account_id AND b.workspace_id=p.workspace_id AND b.responsibility_id=p.responsibility_id) AS quarantined
        FROM parent_allowances p""",
        f"""CREATE VIEW effect_combined_payers AS SELECT y.*,
        y.fixture_units_settled+{y("fixture_consumed")}{n8(payer)} AS fixture_consumed,
        y.fixture_units_reserved+{y("fixture_reserved")} AS fixture_reserved,
        y.fixture_units_unknown+{y("fixture_unknown")} AS fixture_unknown,
        y.fixture_units_settled+y.fixture_units_reserved+y.fixture_units_unknown+{sums(payer + " AND c.partition='forward'", fixture)}{n8(payer)} AS fixture_forward,
        {sums(payer + " AND c.partition='recovery'", fixture)} AS fixture_recovery,
        y.open_attempts_in_use+{y("slots_held")}{u2_payer_slots}{n8(payer, slots=True)} AS slots_held,
        (EXISTS(SELECT 1 FROM effect_budget_incidents b WHERE b.payer_id=y.payer_id) OR EXISTS(SELECT 1 FROM accounting_overruns o JOIN accounting_reservations r USING(assignment_id,attempt_no) WHERE r.payer_id=y.payer_id)) AS quarantined,
        z.recovery_reserve AS recovery_reserve FROM accounting_payers y JOIN effect_payer_partitions z USING(payer_id)""",
        # Reservation guards supplement old tables without changing their DDL.
        """CREATE TRIGGER effect_planning_parent_reserve BEFORE UPDATE ON parent_allowances
        WHEN NEW.attempts_reserved>OLD.attempts_reserved OR NEW.checkpoint_bytes_reserved>OLD.checkpoint_bytes_reserved OR NEW.fixture_units_reserved>OLD.fixture_units_reserved
        BEGIN SELECT CASE WHEN EXISTS(SELECT 1 FROM effect_combined_parents p WHERE p.account_id=OLD.account_id AND p.workspace_id=OLD.workspace_id AND p.responsibility_id=OLD.responsibility_id
        AND (p.quarantined=1 OR p.attempts_used+(NEW.attempts_reserved-OLD.attempts_reserved)>p.attempts_allowance
        OR p.bytes_consumed+p.bytes_reserved+p.bytes_unknown+(NEW.checkpoint_bytes_reserved-OLD.checkpoint_bytes_reserved)>p.checkpoint_bytes_allowance
        OR p.fixture_forward+(NEW.fixture_units_reserved-OLD.fixture_units_reserved)>p.fixture_units_allowance-p.fixture_units_recovery_reserve))
        THEN RAISE(ABORT,'effect_combined_capacity') END; END""",
        """CREATE TRIGGER effect_planning_payer_reserve BEFORE UPDATE ON accounting_payers
        WHEN NEW.open_attempts_in_use>OLD.open_attempts_in_use OR NEW.fixture_units_reserved>OLD.fixture_units_reserved
        BEGIN SELECT CASE WHEN EXISTS(SELECT 1 FROM effect_combined_payers p WHERE p.payer_id=OLD.payer_id
        AND (p.quarantined=1 OR p.slots_held+(NEW.open_attempts_in_use-OLD.open_attempts_in_use)>p.open_attempts_ceiling
        OR p.fixture_forward+(NEW.fixture_units_reserved-OLD.fixture_units_reserved)>p.fixture_units_ceiling-p.recovery_reserve
        OR p.fixture_consumed+p.fixture_reserved+p.fixture_unknown+(NEW.fixture_units_reserved-OLD.fixture_units_reserved)>p.fixture_units_ceiling))
        THEN RAISE(ABORT,'effect_combined_capacity') END; END""",
        """CREATE TRIGGER effect_charge_membership BEFORE INSERT ON effect_charges
        WHEN (SELECT count(*) FROM accounting_payer_members WHERE account_id=NEW.account_id)<>1
        OR NOT EXISTS(SELECT 1 FROM accounting_payer_members WHERE account_id=NEW.account_id AND payer_id=NEW.payer_id)
        BEGIN SELECT RAISE(ABORT,'effect_payer_mismatch'); END""",
        """CREATE TRIGGER effect_charge_parent_reserve BEFORE INSERT ON effect_charges
        BEGIN SELECT CASE WHEN EXISTS(SELECT 1 FROM effect_combined_parents p WHERE p.account_id=NEW.account_id AND p.workspace_id=NEW.workspace_id AND p.responsibility_id=NEW.responsibility_id
        AND (p.attempts_used+NEW.reserved_attempts>p.attempts_allowance
        OR p.bytes_consumed+p.bytes_reserved+p.bytes_unknown+NEW.bytes_consumed+NEW.bytes_reserved+NEW.bytes_unknown>p.checkpoint_bytes_allowance
        OR (NEW.partition='forward' AND (p.quarantined=1 OR p.fixture_forward+NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>p.fixture_units_allowance-p.fixture_units_recovery_reserve))
        OR (NEW.partition='recovery' AND p.fixture_recovery+NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>p.fixture_units_recovery_reserve)
        OR p.fixture_consumed+p.fixture_reserved+p.fixture_unknown+NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>p.fixture_units_allowance))
        THEN RAISE(ABORT,'effect_combined_capacity') END; END""",
        """CREATE TRIGGER effect_charge_payer_reserve BEFORE INSERT ON effect_charges
        BEGIN SELECT CASE WHEN EXISTS(SELECT 1 FROM effect_combined_payers p WHERE p.payer_id=NEW.payer_id
        AND (p.slots_held+NEW.slots_held>p.open_attempts_ceiling
        OR (NEW.partition='forward' AND (p.quarantined=1 OR p.fixture_forward+NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>p.fixture_units_ceiling-p.recovery_reserve))
        OR (NEW.partition='recovery' AND p.fixture_recovery+NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>p.recovery_reserve)
        OR p.fixture_consumed+p.fixture_reserved+p.fixture_unknown+NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>p.fixture_units_ceiling))
        THEN RAISE(ABORT,'effect_combined_capacity') END; END""",
        """CREATE TRIGGER effect_charge_restoration BEFORE UPDATE ON effect_charges
        WHEN NEW.bytes_consumed+NEW.bytes_reserved+NEW.bytes_unknown>OLD.bytes_consumed+OLD.bytes_reserved+OLD.bytes_unknown
        OR NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown>OLD.fixture_consumed+OLD.fixture_reserved+OLD.fixture_unknown
        OR NEW.slots_held>OLD.slots_held
        BEGIN SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM effect_budget_incidents b WHERE b.charge_id=OLD.charge_id AND b.charge_revision=NEW.revision
        AND b.bytes_credit>=max(0,NEW.bytes_consumed+NEW.bytes_reserved+NEW.bytes_unknown-OLD.bytes_consumed-OLD.bytes_reserved-OLD.bytes_unknown)
        AND b.fixture_credit>=max(0,NEW.fixture_consumed+NEW.fixture_reserved+NEW.fixture_unknown-OLD.fixture_consumed-OLD.fixture_reserved-OLD.fixture_unknown)
        AND b.slot_credit>=max(0,NEW.slots_held-OLD.slots_held)) THEN RAISE(ABORT,'effect_unattributed_restoration') END; END""",
    ]
