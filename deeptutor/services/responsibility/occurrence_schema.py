"""Level-6-only occurrence records in the owner's existing ledger."""

MAX_POLICIES_PER_PARENT = 16
MAX_POLICIES_PER_GRANT = 32
MAX_OCCURRENCES_PER_PARENT = 64
MAX_SIGNALS_PER_PARENT = 64
MAX_COMMANDS_PER_PARENT = 192

N6_RECORDS = (
    "n6_grants",
    "n6_policies",
    "n6_occurrences",
    "n6_signals",
    "n6_notices",
    "n6_effect_links",
    "n6_commands",
)
N6_PAYLOADS = (
    ("n6_policies", "schedule_json"),
    ("n6_effect_links", "destination_json"),
    ("n6_commands", "envelope_json"),
)

_KEY = "account_id,workspace_id,responsibility_id"
_PARENT = "account_id TEXT NOT NULL,workspace_id TEXT NOT NULL,responsibility_id TEXT NOT NULL"
_SCOPE_FK = f"FOREIGN KEY({_KEY},scope_version) REFERENCES scope_versions"
_ABORT = "BEGIN SELECT RAISE(ABORT,'immutable'); END"


def _immutable(table, columns=None):
    update = f"UPDATE OF {columns}" if columns else "UPDATE"
    return [
        f"CREATE TRIGGER {table}_pins BEFORE {update} ON {table} {_ABORT}",
        f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} {_ABORT}",
    ]


def occurrence_anchor_statements():
    return [
        """CREATE TABLE n6_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        digest TEXT NOT NULL CHECK(length(digest)=64)) STRICT""",
        *_immutable("n6_binding"),
    ]


def occurrence_statements():
    payloads = dict(N6_PAYLOADS)
    return [
        *occurrence_anchor_statements(),
        f"""CREATE TABLE n6_grants (grant_id TEXT PRIMARY KEY,{_PARENT},
        scope_version INTEGER NOT NULL,scope_digest TEXT NOT NULL CHECK(length(scope_digest)=64),
        kind TEXT NOT NULL CHECK(kind IN ('named','reusable')),
        max_occurrences INTEGER NOT NULL CHECK(max_occurrences BETWEEN 1 AND 3),
        expires_at TEXT NOT NULL,trigger_mask INTEGER NOT NULL CHECK(trigger_mask BETWEEN 1 AND 7),
        revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)),
        expired INTEGER NOT NULL DEFAULT 0 CHECK(expired IN (0,1)),{_SCOPE_FK}) STRICT""",
        *_immutable(
            "n6_grants",
            f"grant_id,{_KEY},scope_version,scope_digest,kind,max_occurrences,expires_at,trigger_mask",
        ),
        f"""CREATE TRIGGER n6_grant_terminal BEFORE UPDATE ON n6_grants
        WHEN NEW.revoked<OLD.revoked OR NEW.expired<OLD.expired {_ABORT}""",
        f"""CREATE TABLE n6_policies (policy_id TEXT PRIMARY KEY,{_PARENT},scope_version INTEGER NOT NULL,
        grant_id TEXT NOT NULL REFERENCES n6_grants,initial_revision INTEGER NOT NULL CHECK(initial_revision>0),
        revision INTEGER NOT NULL CHECK(revision>=initial_revision),
        state TEXT NOT NULL CHECK(state IN ('active','paused','revoked','superseded','expired','attention_required')),
        armed_at TEXT NOT NULL,schedule_json BLOB NOT NULL CHECK(length(schedule_json) BETWEEN 1 AND 2048),
        digest TEXT NOT NULL CHECK(length(digest)=64),
        UNIQUE({_KEY},initial_revision),UNIQUE({_KEY},scope_version,policy_id),{_SCOPE_FK}) STRICT""",
        *_immutable(
            "n6_policies",
            f"policy_id,{_KEY},scope_version,grant_id,initial_revision,schedule_json,digest",
        ),
        f"""CREATE TRIGGER n6_policy_transition BEFORE UPDATE ON n6_policies
        WHEN OLD.state IN ('revoked','superseded','expired') OR NEW.revision<>OLD.revision+1
        OR NEW.armed_at<OLD.armed_at {_ABORT}""",
        "CREATE INDEX n6_policies_grant ON n6_policies(grant_id)",
        f"""CREATE UNIQUE INDEX n6_policy_live ON n6_policies({_KEY})
        WHERE state IN ('active','paused','attention_required')""",
        f"""CREATE TABLE n6_occurrences (occurrence_id TEXT PRIMARY KEY,{_PARENT},scope_version INTEGER NOT NULL,
        policy_id TEXT NOT NULL,policy_revision INTEGER NOT NULL CHECK(policy_revision>0),
        slot_at TEXT NOT NULL,observed_at TEXT NOT NULL,
        trigger TEXT NOT NULL CHECK(trigger IN ('schedule','event','context')),
        disposition TEXT NOT NULL CHECK(disposition IN ('admitted','suppressed')),
        reason TEXT CHECK(length(reason)<=64),CHECK((disposition='suppressed')=(reason IS NOT NULL)),
        UNIQUE({_KEY},slot_at),UNIQUE({_KEY},occurrence_id),
        FOREIGN KEY({_KEY},scope_version,policy_id)
            REFERENCES n6_policies({_KEY},scope_version,policy_id)) STRICT""",
        *_immutable("n6_occurrences"),
        "CREATE INDEX n6_occurrences_policy ON n6_occurrences(policy_id,disposition)",
        f"""CREATE UNIQUE INDEX n6_one_active_run ON u2_runs({_KEY})
        WHERE occurrence_id IS NOT NULL AND status IN ('queued','running')""",
        """CREATE TRIGGER n6_occurrence_grant_limit BEFORE INSERT ON n6_occurrences
        WHEN NEW.disposition='admitted' AND EXISTS (
            SELECT 1 FROM n6_policies p JOIN n6_grants g USING(grant_id) WHERE p.policy_id=NEW.policy_id
            AND (p.state<>'active' OR g.revoked=1 OR g.expired=1 OR g.max_occurrences <= (
                SELECT count(*) FROM n6_occurrences o JOIN n6_policies prior USING(policy_id)
                WHERE prior.grant_id=g.grant_id AND o.disposition='admitted')))
        BEGIN SELECT RAISE(ABORT,'grant unavailable'); END""",
        f"""CREATE TABLE n6_signals ({_PARENT},event_id TEXT NOT NULL,
        occurrence_id TEXT NOT NULL,trigger TEXT NOT NULL CHECK(trigger IN ('event','context')),
        PRIMARY KEY({_KEY},event_id),
        FOREIGN KEY({_KEY},occurrence_id) REFERENCES n6_occurrences({_KEY},occurrence_id)) STRICT""",
        *_immutable("n6_signals"),
        """CREATE TABLE n6_notices (notice_id TEXT PRIMARY KEY,account_id TEXT NOT NULL,
        occurrence_id TEXT NOT NULL UNIQUE REFERENCES n6_occurrences,
        digest TEXT NOT NULL CHECK(length(digest)=64),max_notices_per_day INTEGER NOT NULL CHECK(max_notices_per_day BETWEEN 1 AND 3),
        state TEXT NOT NULL CHECK(state IN ('deferred','available','acknowledged','suppressed')),
        reason TEXT CHECK(length(reason)<=64),available_at TEXT,acknowledged_at TEXT,
        CHECK((state IN ('available','acknowledged'))=(available_at IS NOT NULL)),
        CHECK((state='acknowledged')=(acknowledged_at IS NOT NULL)),
        CHECK((state IN ('deferred','suppressed'))=(reason IS NOT NULL))) STRICT""",
        *_immutable("n6_notices", "notice_id,account_id,occurrence_id,digest,max_notices_per_day"),
        f"""CREATE TRIGGER n6_notice_transition BEFORE UPDATE ON n6_notices WHEN
        (OLD.state<>'deferred' AND NOT (OLD.state='available' AND NEW.state='acknowledged'
         AND NEW.available_at IS OLD.available_at)) OR (OLD.state='deferred' AND NEW.state='acknowledged') {_ABORT}""",
        "CREATE INDEX n6_daily_attention ON n6_notices(account_id,available_at) WHERE available_at IS NOT NULL",
        """CREATE TABLE n6_effect_links (notice_id TEXT PRIMARY KEY REFERENCES n6_notices,
        intent_id TEXT NOT NULL UNIQUE REFERENCES effect_intents,
        policy_revision INTEGER NOT NULL CHECK(policy_revision>0),control_version INTEGER NOT NULL CHECK(control_version>0),
        destination_json BLOB NOT NULL CHECK(length(destination_json) BETWEEN 1 AND 2048),
        digest TEXT NOT NULL CHECK(length(digest)=64)) STRICT""",
        *_immutable("n6_effect_links"),
        f"""CREATE TABLE n6_commands ({_PARENT},scope_version INTEGER NOT NULL,command_id TEXT NOT NULL,
        fingerprint TEXT NOT NULL CHECK(length(fingerprint)=64),
        envelope_json BLOB NOT NULL CHECK(length(envelope_json) BETWEEN 1 AND 4096),
        operation TEXT NOT NULL CHECK(operation IN ('configure','pause','resume','revoke','signal','acknowledge','prepare_fake')),
        policy_id TEXT REFERENCES n6_policies,occurrence_id TEXT REFERENCES n6_occurrences,
        notice_id TEXT REFERENCES n6_notices,intent_id TEXT REFERENCES n6_effect_links(intent_id),
        PRIMARY KEY(account_id,workspace_id,command_id),{_SCOPE_FK}) STRICT""",
        *_immutable("n6_commands"),
        f"CREATE INDEX n6_command_parent ON n6_commands({_KEY})",
        *[
            f"CREATE TRIGGER {table}_usage AFTER INSERT ON {table} BEGIN UPDATE handoff_usage "
            "SET row_count=row_count+1,payload_bytes=payload_bytes+"
            f"{f'length(NEW.{payloads[table]})' if table in payloads else '0'} WHERE singleton=1; END"
            for table in N6_RECORDS
        ],
    ]
