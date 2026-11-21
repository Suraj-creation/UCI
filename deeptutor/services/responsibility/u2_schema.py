"""Durable U2 state for Level 5 and later, with occurrence lineage at Level 6."""

from .u2_config import ATTEMPT_OVERHEAD, ATTEMPTS_PER_STAGE, PAYLOAD_LIMITS, RUN_OVERHEAD

U2_RECORDS = ("u2_runs", "u2_attempts", "u2_artifacts")
U2_PAYLOADS = (("u2_runs", "snapshot"), ("u2_attempts", "checkpoint"), ("u2_artifacts", "body"))


def u2_anchor_statements():
    return [
        """CREATE TABLE u2_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        digest TEXT NOT NULL CHECK(length(digest)=64)) STRICT""",
        *_immutable("u2_binding"),
    ]


def _immutable(table):
    return [
        f"CREATE TRIGGER {table}_no_{operation.lower()} BEFORE {operation} ON {table} "
        "BEGIN SELECT RAISE(ABORT, 'immutable'); END"
        for operation in ("UPDATE", "DELETE")
    ]


def u2_statements(*, occurrences=False):
    occurrence_column = (
        "occurrence_id TEXT REFERENCES n6_occurrences(occurrence_id),\n        "
        if occurrences
        else ""
    )
    run_unique = (
        "UNIQUE(occurrence_id)"
        if occurrences
        else "UNIQUE(account_id,workspace_id,responsibility_id,scope_version)"
    )
    occurrence_identity = (
        "\n        OR NEW.occurrence_id IS NOT OLD.occurrence_id" if occurrences else ""
    )
    return [
        *u2_anchor_statements(),
        f"""CREATE TABLE u2_runs (
        run_id TEXT PRIMARY KEY, account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL,
        scope_version INTEGER NOT NULL, starting_control_version INTEGER NOT NULL, command_id TEXT NOT NULL,
        {occurrence_column}snapshot BLOB NOT NULL CHECK(length(snapshot) BETWEEN 1 AND 32768),
        snapshot_sha256 TEXT NOT NULL CHECK(length(snapshot_sha256)=64),
        started_at TEXT NOT NULL, deadline_at TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('queued','running','blocked','complete','cancelled')),
        reason TEXT, substantive TEXT CHECK(substantive IN ('fixture_supported','inconclusive')),
        CHECK((status='complete') = (substantive IS NOT NULL)),
        CHECK((status IN ('blocked','cancelled')) = (reason IS NOT NULL)),
        UNIQUE(account_id,workspace_id,command_id), {run_unique},
        FOREIGN KEY(account_id,workspace_id,responsibility_id,scope_version) REFERENCES scope_versions) STRICT""",
        *(
            [
                "CREATE UNIQUE INDEX u2_manual_scope ON u2_runs(account_id,workspace_id,responsibility_id,scope_version) "
                "WHERE occurrence_id IS NULL"
            ]
            if occurrences
            else []
        ),
        f"""CREATE TRIGGER u2_run_identity BEFORE UPDATE ON u2_runs
        WHEN OLD.status IN ('blocked','complete','cancelled') OR NEW.run_id<>OLD.run_id OR NEW.account_id<>OLD.account_id
        OR NEW.workspace_id<>OLD.workspace_id OR NEW.responsibility_id<>OLD.responsibility_id
        OR NEW.scope_version<>OLD.scope_version OR NEW.starting_control_version<>OLD.starting_control_version
        OR NEW.command_id<>OLD.command_id OR NEW.snapshot<>OLD.snapshot OR NEW.snapshot_sha256<>OLD.snapshot_sha256
        OR NEW.started_at<>OLD.started_at OR NEW.deadline_at<>OLD.deadline_at{occurrence_identity}
        BEGIN SELECT RAISE(ABORT,'immutable'); END""",
        """CREATE TRIGGER u2_run_no_delete BEFORE DELETE ON u2_runs
        BEGIN SELECT RAISE(ABORT,'immutable'); END""",
        "CREATE INDEX u2_ready ON u2_runs(status,started_at,run_id)",
        f"""CREATE TABLE u2_attempts (
        run_id TEXT NOT NULL REFERENCES u2_runs, stage TEXT NOT NULL CHECK(stage IN ('learning','access','synthesis','challenge')),
        attempt_no INTEGER NOT NULL CHECK(attempt_no BETWEEN 1 AND {ATTEMPTS_PER_STAGE}), payer_id TEXT NOT NULL REFERENCES accounting_payers,
        owner_incarnation TEXT NOT NULL, control_version INTEGER NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('running','done','interrupted','blocked')),
        started_at TEXT NOT NULL, finished_at TEXT, reason TEXT,
        payload_ceiling INTEGER NOT NULL CHECK(payload_ceiling=CASE WHEN stage='challenge' THEN {PAYLOAD_LIMITS["challenge"]} ELSE {PAYLOAD_LIMITS["learning"]} END),
        used_bytes INTEGER NOT NULL CHECK(used_bytes BETWEEN 0 AND payload_ceiling),
        checkpoint BLOB, checkpoint_sha256 TEXT CHECK(length(checkpoint_sha256)=64),
        worker_id TEXT NOT NULL, worker_instance_id TEXT NOT NULL REFERENCES worker_instances,
        fence TEXT NOT NULL UNIQUE, input_sha256 TEXT NOT NULL CHECK(length(input_sha256)=64),
        CHECK((status='running') = (finished_at IS NULL)), CHECK((status='done') = (checkpoint IS NOT NULL)),
        CHECK((checkpoint IS NULL) = (checkpoint_sha256 IS NULL)),
        CHECK((status IN ('interrupted','blocked')) = (reason IS NOT NULL)),
        CHECK((status='done' AND length(checkpoint)<=used_bytes) OR (status<>'done' AND used_bytes=0)),
        PRIMARY KEY(run_id,stage,attempt_no)) STRICT""",
        "CREATE UNIQUE INDEX u2_active_attempt ON u2_attempts(worker_id) WHERE status='running'",
        "CREATE UNIQUE INDEX u2_active_stage ON u2_attempts(run_id,stage) WHERE status='running'",
        "CREATE UNIQUE INDEX u2_stage_checkpoint ON u2_attempts(run_id,stage) WHERE status='done'",
        "CREATE INDEX u2_payer_attempt ON u2_attempts(payer_id,status)",
        """CREATE TRIGGER u2_attempt_identity BEFORE UPDATE ON u2_attempts
        WHEN OLD.status<>'running' OR NEW.status='running' OR NEW.run_id<>OLD.run_id OR NEW.stage<>OLD.stage
        OR NEW.attempt_no<>OLD.attempt_no OR NEW.payer_id<>OLD.payer_id OR NEW.owner_incarnation<>OLD.owner_incarnation
        OR NEW.control_version<>OLD.control_version OR NEW.started_at<>OLD.started_at OR NEW.payload_ceiling<>OLD.payload_ceiling
        OR NEW.worker_id<>OLD.worker_id OR NEW.worker_instance_id<>OLD.worker_instance_id
        OR NEW.fence<>OLD.fence OR NEW.input_sha256<>OLD.input_sha256
        BEGIN SELECT RAISE(ABORT,'immutable'); END""",
        """CREATE TRIGGER u2_attempt_no_delete BEFORE DELETE ON u2_attempts
        BEGIN SELECT RAISE(ABORT,'immutable'); END""",
        """CREATE TABLE u2_artifacts (
        run_id TEXT NOT NULL REFERENCES u2_runs, name TEXT NOT NULL
        CHECK(name IN ('decision_report.md','comparison.csv','sources.jsonl','verification.md')),
        sha256 TEXT NOT NULL CHECK(length(sha256)=64), body BLOB NOT NULL CHECK(length(body) BETWEEN 1 AND 49152),
        PRIMARY KEY(run_id,name)) STRICT""",
        *_immutable("u2_artifacts"),
        f"""CREATE VIEW u2_parent_usage AS SELECT r.account_id,r.workspace_id,r.responsibility_id,
        sum((SELECT count(*) FROM u2_attempts t WHERE t.run_id=r.run_id)) AS attempts,
        sum(length(r.snapshot)+{RUN_OVERHEAD}
            +(SELECT coalesce(sum(t.used_bytes+{ATTEMPT_OVERHEAD}),0) FROM u2_attempts t WHERE t.run_id=r.run_id)) AS bytes_consumed,
        sum((SELECT coalesce(sum(t.payload_ceiling),0) FROM u2_attempts t WHERE t.run_id=r.run_id AND t.status='running')) AS bytes_reserved,
        sum((SELECT count(*) FROM u2_attempts t WHERE t.run_id=r.run_id AND t.status='running')) AS slots,
        sum(1+(SELECT count(*) FROM u2_attempts t WHERE t.run_id=r.run_id)
            +(SELECT count(*) FROM u2_attempts t WHERE t.run_id=r.run_id AND t.status<>'running')) AS revision
        FROM u2_runs r GROUP BY r.account_id,r.workspace_id,r.responsibility_id""",
        *[
            f"CREATE TRIGGER {table}_usage AFTER INSERT ON {table} BEGIN UPDATE handoff_usage "
            f"SET row_count=row_count+1,payload_bytes=payload_bytes+coalesce(length(NEW.{column}),0) WHERE singleton=1; END"
            for table, column in U2_PAYLOADS
        ],
        """CREATE TRIGGER u2_checkpoint_usage AFTER UPDATE OF checkpoint ON u2_attempts WHEN NEW.checkpoint IS NOT NULL
        BEGIN UPDATE handoff_usage SET payload_bytes=payload_bytes+length(NEW.checkpoint) WHERE singleton=1; END""",
    ]
