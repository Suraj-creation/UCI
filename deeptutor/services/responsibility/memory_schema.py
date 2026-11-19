"""Level 7 stores review state, published versions and access withdrawal alongside U2."""

KEY = 'account_id,workspace_id,responsibility_id'
PARENT = 'account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL'
WHERE = 'account_id=? AND workspace_id=? AND responsibility_id=?'
ABORT = "BEGIN SELECT RAISE(ABORT,'immutable'); END"


def memory_anchor_statements():
    return [
        """CREATE TABLE n7_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        digest TEXT NOT NULL CHECK(length(digest)=64)) STRICT""",
        f"CREATE TRIGGER n7_binding_no_update BEFORE UPDATE ON n7_binding {ABORT}",
        f"CREATE TRIGGER n7_binding_no_delete BEFORE DELETE ON n7_binding {ABORT}",
    ]


def memory_statements():
    scope = f'FOREIGN KEY({KEY},scope_version) REFERENCES scope_versions'
    review = f'FOREIGN KEY({KEY},review_id) REFERENCES n7_reviews'
    return [
        *memory_anchor_statements(),
        f"""CREATE TABLE n7_reviews ({PARENT}, review_id TEXT NOT NULL, scope_version INTEGER NOT NULL,
        previous_id TEXT, series_id TEXT NOT NULL, restricted INTEGER NOT NULL CHECK(restricted IN (0,1)),
        expires_at TEXT, proposed_at TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('pending','accepted','rejected','expired','withdrawn','deleted')),
        body TEXT CHECK(length(CAST(body AS BLOB)) BETWEEN 1 AND 16000),
        digest TEXT CHECK(length(digest)=64), source_json TEXT CHECK(length(source_json)<=2048), source_run TEXT,
        source_name TEXT, sourced INTEGER NOT NULL CHECK(sourced IN (0,1)),
        CHECK((state='pending')=(body IS NOT NULL)),
        CHECK((state IN ('pending','accepted'))=(digest IS NOT NULL)),
        CHECK((source_json IS NOT NULL)=(source_run IS NOT NULL) AND (source_run IS NOT NULL)=(source_name IS NOT NULL)),
        CHECK((source_json IS NOT NULL)=(sourced=1 AND state IN ('pending','accepted'))),
        PRIMARY KEY({KEY},review_id), {scope},
        FOREIGN KEY({KEY},previous_id) REFERENCES n7_versions,
        FOREIGN KEY({KEY},series_id) REFERENCES n7_reviews,
        FOREIGN KEY(source_run,source_name) REFERENCES u2_artifacts) STRICT""",
        f"""CREATE TABLE n7_versions ({PARENT}, review_id TEXT NOT NULL, series_id TEXT NOT NULL, approved_at TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('active','superseded','deleted','expired','withdrawn')),
        body TEXT CHECK(length(CAST(body AS BLOB)) BETWEEN 1 AND 16000),
        CHECK((state IN ('active','superseded'))=(body IS NOT NULL)),
        PRIMARY KEY({KEY},review_id), {review}, FOREIGN KEY({KEY},series_id) REFERENCES n7_reviews) STRICT""",
        f"CREATE UNIQUE INDEX n7_one_active ON n7_versions({KEY},series_id) WHERE state='active'",
        f"CREATE UNIQUE INDEX n7_one_successor ON n7_reviews({KEY},previous_id) WHERE state='accepted' AND previous_id IS NOT NULL",
        "CREATE INDEX n7_expiry ON n7_reviews(expires_at) WHERE state IN ('pending','accepted') AND expires_at IS NOT NULL",
        f"CREATE INDEX n7_review_source ON n7_reviews({KEY},source_run,source_name) WHERE source_run IS NOT NULL",
        f"""CREATE TABLE n7_commands ({PARENT}, command_id TEXT NOT NULL, subject_id TEXT NOT NULL, committed_at TEXT NOT NULL,
        operation TEXT NOT NULL CHECK(operation IN ('propose','approve','reject','delete','withdraw')),
        fingerprint TEXT CHECK(length(fingerprint)=64), PRIMARY KEY(account_id,workspace_id,command_id),
        FOREIGN KEY({KEY}) REFERENCES responsibilities) STRICT""",
        f"CREATE INDEX n7_command_subject ON n7_commands({KEY},subject_id)",
        f"CREATE UNIQUE INDEX n7_one_approval ON n7_commands({KEY},subject_id) WHERE operation='approve'",
        f"""CREATE TABLE n7_withdrawals ({PARENT}, run_id TEXT NOT NULL, name TEXT NOT NULL, sha256 TEXT NOT NULL,
        withdrawn_at TEXT NOT NULL, PRIMARY KEY(run_id,name),
        FOREIGN KEY({KEY}) REFERENCES responsibilities, FOREIGN KEY(run_id,name) REFERENCES u2_artifacts) STRICT""",
        f"CREATE TRIGGER n7_withdrawal_no_update BEFORE UPDATE ON n7_withdrawals {ABORT}",
        f"CREATE TRIGGER n7_withdrawal_no_delete BEFORE DELETE ON n7_withdrawals {ABORT}",
        f"""CREATE TRIGGER n7_review_identity BEFORE UPDATE OF {KEY},review_id,scope_version,previous_id,series_id,
        restricted,expires_at,proposed_at,sourced ON n7_reviews {ABORT}""",
        f"CREATE TRIGGER n7_review_no_delete BEFORE DELETE ON n7_reviews {ABORT}",
        f"CREATE TRIGGER n7_version_identity BEFORE UPDATE OF {KEY},review_id,series_id,approved_at ON n7_versions {ABORT}",
        f"CREATE TRIGGER n7_version_no_delete BEFORE DELETE ON n7_versions {ABORT}",
        f"""CREATE TRIGGER n7_command_identity BEFORE UPDATE OF {KEY},command_id,subject_id,committed_at,operation
        ON n7_commands {ABORT}""",
        f"CREATE TRIGGER n7_command_scrub_only BEFORE UPDATE OF fingerprint ON n7_commands WHEN NEW.fingerprint IS NOT NULL {ABORT}",
        f"CREATE TRIGGER n7_command_no_delete BEFORE DELETE ON n7_commands {ABORT}",
    ]
