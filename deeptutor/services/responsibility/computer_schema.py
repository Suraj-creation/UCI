"""Additive schema and binding anchor for the N8 evaluation store."""

KEY = "account_id,workspace_id,responsibility_id"
WHERE = "account_id=? AND workspace_id=? AND responsibility_id=?"
_ACTIVE = "status IN ('queued','executing','stopping','owner_control','cleanup_required')"
_HELD = "status IN ('reserved','cleanup_required')"
_STATUS = "('queued','executing','stopping','owner_control','completed','cancelled','failed','interrupted','cleanup_required')"
_STAGE = "('blank','opened','filled','generated')"
_ACTION = "('open','fill','generate')"
_ABORT = "BEGIN SELECT RAISE(ABORT,'immutable'); END"

RUN_LIMIT = 3
TOTAL_RUNS = 128
# Leave room for a cancellation or withdrawal after the owner-action limit.
COMMAND_LIMIT = 64
STEP_BYTES = 512


def computer_anchor_statements():
    return [
        """CREATE TABLE n8_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        digest TEXT NOT NULL CHECK(length(digest)=64)) STRICT""",
        *_immutable("n8_binding"),
    ]


def _immutable(table):
    return [
        f"CREATE TRIGGER {table}_no_{operation.lower()} BEFORE {operation} ON {table} {_ABORT}"
        for operation in ("UPDATE", "DELETE")
    ]


def _draft(column):
    return (
        f"{column} TEXT CHECK(length({column}) BETWEEN 1 AND 80 AND {column}=trim({column}) "
        f"AND {column} NOT GLOB '*[^A-Za-z0-9 .-]*' AND instr({column},char(0))=0)"
    )


def session_control_statements():
    return [
        f"""CREATE TABLE n9_control_intervals (
        account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL,
        run_id TEXT NOT NULL, interval_id TEXT PRIMARY KEY,
        session_hash TEXT NOT NULL CHECK(length(session_hash)=64),
        requested_at TEXT NOT NULL, opened_at TEXT, closed_at TEXT, heartbeat_until TEXT NOT NULL,
        session_expires_at TEXT NOT NULL CHECK(heartbeat_until<=session_expires_at),
        FOREIGN KEY({KEY},run_id) REFERENCES n8_runs,
        FOREIGN KEY(account_id,workspace_id,interval_id) REFERENCES n8_commands(account_id,workspace_id,command_id)
        DEFERRABLE INITIALLY DEFERRED) STRICT""",
        f"CREATE UNIQUE INDEX n9_open_control ON n9_control_intervals({KEY},run_id) WHERE closed_at IS NULL",
        f"CREATE TRIGGER n9_control_identity BEFORE UPDATE OF {KEY},run_id,interval_id,session_hash,requested_at,session_expires_at ON n9_control_intervals {_ABORT}",
        f"CREATE TRIGGER n9_control_closed BEFORE UPDATE ON n9_control_intervals WHEN OLD.closed_at IS NOT NULL {_ABORT}",
        f"CREATE TRIGGER n9_control_no_delete BEFORE DELETE ON n9_control_intervals {_ABORT}",
    ]


def computer_statements(*, session_control=False):
    key_columns = (
        "account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL"
    )
    run_key = f"{KEY},run_id"
    scoped_run = f"FOREIGN KEY({run_key}) REFERENCES n8_runs"
    window = "TEXT CHECK(window IN ('morning','afternoon'))"
    mode_fence = "(OLD.mode='owner' AND NEW.mode<>'owner')"
    operations = "'start','takeover','cancel','withdraw','fill','generate'"
    if session_control:
        mode_fence = (
            "(OLD.mode='owner' AND NEW.mode='agent' AND NOT "
            "(OLD.status='owner_control' AND NEW.status='queued' AND OLD.stage=NEW.stage))"
        )
        operations += ",'handback'"
    return [
        *computer_anchor_statements(),
        f"""CREATE TABLE n8_runs ({key_columns}, run_id TEXT NOT NULL,
        scope_version INTEGER NOT NULL, control_version INTEGER NOT NULL CHECK(control_version>=1),
        payer_id TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK(revision>=1), status TEXT NOT NULL CHECK(status IN {_STATUS}),
        mode TEXT NOT NULL CHECK(mode IN ('agent','owner')), stage TEXT NOT NULL CHECK(stage IN {_STAGE}),
        job_id TEXT, stop_target TEXT CHECK(stop_target IN ('owner_control','cancelled','failed','interrupted')),
        pending_action TEXT CHECK(pending_action IN ('fill','generate')), {_draft("pending_draft")},
        pending_window TEXT CHECK(pending_window IN ('morning','afternoon')),
        {_draft("draft")}, window {window}, reason TEXT CHECK(length(reason) BETWEEN 1 AND 80),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL, expires_at TEXT NOT NULL,
        CHECK((status='completed')=(stage='generated')),
        CHECK(status<>'owner_control' OR mode='owner'),
        CHECK(stop_target IS NOT 'owner_control' OR mode='agent'),
        CHECK((status IN ('executing','stopping','cleanup_required'))=(job_id IS NOT NULL)),
        CHECK((status IN ('stopping','cleanup_required'))=(stop_target IS NOT NULL)),
        CHECK((status IN ('stopping','cleanup_required','cancelled','failed','interrupted'))=(reason IS NOT NULL)),
        CHECK((status='queued' AND mode='owner')=(pending_action IS NOT NULL)),
        CHECK((pending_action IS 'fill')=(pending_draft IS NOT NULL)
          AND (pending_draft IS NOT NULL)=(pending_window IS NOT NULL)),
        CHECK(pending_action IS NOT 'generate' OR stage='filled'),
        CHECK((stage IN ('filled','generated'))=(draft IS NOT NULL)
          AND (draft IS NOT NULL)=(window IS NOT NULL)),
        PRIMARY KEY({run_key}),
        FOREIGN KEY({KEY},scope_version) REFERENCES scope_versions,
        FOREIGN KEY(payer_id,account_id) REFERENCES accounting_payer_members,
        FOREIGN KEY({run_key},job_id) REFERENCES n8_steps({run_key},job_id)) STRICT""",
        f"CREATE UNIQUE INDEX n8_run_active ON n8_runs((1)) WHERE {_ACTIVE}",
        f"""CREATE TRIGGER n8_run_identity BEFORE UPDATE OF {run_key},scope_version,control_version,
        payer_id,created_at,expires_at ON n8_runs {_ABORT}""",
        f"""CREATE TRIGGER n8_run_progress BEFORE UPDATE ON n8_runs WHEN NEW.revision<>OLD.revision+1
        OR {mode_fence}
        OR OLD.status IN ('cancelled','failed','interrupted')
        OR (OLD.status='completed' AND (NEW.status<>'completed'
          OR NEW.mode<>OLD.mode OR NEW.draft IS NOT OLD.draft OR NEW.window IS NOT OLD.window))
        {_ABORT}""",
        f"CREATE TRIGGER n8_run_no_delete BEFORE DELETE ON n8_runs {_ABORT}",
        f"""CREATE TABLE n8_steps ({key_columns}, run_id TEXT NOT NULL, job_id TEXT NOT NULL PRIMARY KEY,
        payer_id TEXT NOT NULL, action TEXT NOT NULL CHECK(action IN {_ACTION}),
        from_stage TEXT NOT NULL CHECK(from_stage IN ('blank','opened','filled')),
        status TEXT NOT NULL CHECK(status IN ('reserved','cleanup_required','succeeded','failed','discarded')),
        {_draft("draft")}, window {window}, reserved_at TEXT NOT NULL, settled_at TEXT,
        reason TEXT CHECK(length(reason) BETWEEN 1 AND 80),
        CHECK((action<>'open')=(draft IS NOT NULL) AND (draft IS NOT NULL)=(window IS NOT NULL)),
        CHECK(action<>'open' OR from_stage='blank'),
        CHECK(action<>'generate' OR from_stage='filled'),
        CHECK(({_HELD})=(settled_at IS NULL)),
        CHECK((status IN ('cleanup_required','failed','discarded'))=(reason IS NOT NULL)),
        UNIQUE({run_key},job_id), {scoped_run},
        FOREIGN KEY(payer_id,account_id) REFERENCES accounting_payer_members) STRICT""",
        f"CREATE UNIQUE INDEX n8_step_active ON n8_steps((1)) WHERE {_HELD}",
        f"CREATE INDEX n8_step_parent ON n8_steps({KEY},status)",
        "CREATE INDEX n8_step_payer ON n8_steps(payer_id,status)",
        f"""CREATE TRIGGER n8_step_identity BEFORE UPDATE OF {run_key},job_id,payer_id,action,from_stage,
        draft,window,reserved_at ON n8_steps {_ABORT}""",
        f"""CREATE TRIGGER n8_step_progress BEFORE UPDATE ON n8_steps
        WHEN OLD.status NOT IN ('reserved','cleanup_required') OR NEW.status='reserved' {_ABORT}""",
        f"CREATE TRIGGER n8_step_no_delete BEFORE DELETE ON n8_steps {_ABORT}",
        f"""CREATE TABLE n8_events ({key_columns}, run_id TEXT NOT NULL,
        sequence INTEGER NOT NULL CHECK(sequence>=1), status TEXT NOT NULL CHECK(status IN {_STATUS}),
        stage TEXT NOT NULL CHECK(stage IN {_STAGE}), action TEXT CHECK(action IN {_ACTION}),
        at TEXT NOT NULL, reason TEXT CHECK(length(reason) BETWEEN 1 AND 80),
        PRIMARY KEY({run_key},sequence), {scoped_run}) STRICT""",
        *_immutable("n8_events"),
        f"""CREATE TABLE n8_commands ({key_columns}, command_id TEXT NOT NULL, run_id TEXT NOT NULL,
        operation TEXT NOT NULL CHECK(operation IN ({operations})),
        fingerprint TEXT NOT NULL CHECK(length(fingerprint)=64), committed_at TEXT NOT NULL,
        CHECK(operation<>'start' OR command_id=run_id),
        PRIMARY KEY(account_id,workspace_id,command_id), {scoped_run}) STRICT""",
        f"CREATE INDEX n8_command_run ON n8_commands({run_key},operation)",
        *_immutable("n8_commands"),
        f"""CREATE TABLE n8_artifacts ({key_columns}, run_id TEXT NOT NULL,
        sha256 TEXT NOT NULL CHECK(length(sha256)=64), body BLOB CHECK(length(body) BETWEEN 1 AND {STEP_BYTES}),
        withdrawn_at TEXT, CHECK((withdrawn_at IS NULL)=(body IS NOT NULL)),
        PRIMARY KEY({run_key}), {scoped_run}) STRICT""",
        f"CREATE TRIGGER n8_artifact_identity BEFORE UPDATE OF {run_key},sha256 ON n8_artifacts {_ABORT}",
        f"""CREATE TRIGGER n8_artifact_withdraw_once BEFORE UPDATE ON n8_artifacts
        WHEN OLD.withdrawn_at IS NOT NULL OR NEW.withdrawn_at IS NULL {_ABORT}""",
        f"CREATE TRIGGER n8_artifact_no_delete BEFORE DELETE ON n8_artifacts {_ABORT}",
    ]
