"""Owner-thread lifecycle for the N7 record class. All mutations join a ledger transaction."""

from datetime import datetime
from hashlib import sha256

from .effects import canonical_json
from .memory_models import (
    ArtifactReference,
    ArtifactVersion,
    Decide,
    Delete,
    MemoryReceipt,
    MemoryRecord,
    MemoryView,
    NoticeReference,
    Propose,
    RecallResult,
    RetainedSource,
    Review,
)
from .memory_schema import WHERE

REVIEW_LIMIT = 24
TOTAL_REVIEWS = 512
COMMAND_LIMIT = 96
TOTAL_COMMANDS = 4096
ARTIFACT_PAGE = 12
RECALL_LIMIT = 10

_REVIEW_COLUMNS = (
    "review_id",
    "scope_version",
    "previous_id",
    "series_id",
    "restricted",
    "expires_at",
    "proposed_at",
    "state",
    "body",
    "digest",
    "source_json",
    "sourced",
    "source_run",
    "source_name",
)
_REVIEW = "SELECT " + ",".join(_REVIEW_COLUMNS) + " FROM n7_reviews"
_VERSION = (
    "SELECT v.review_id,v.series_id,v.approved_at,v.state,v.body FROM n7_versions v JOIN n7_reviews r"
    " USING(account_id,workspace_id,responsibility_id,review_id)"
)
_ARTIFACT = """SELECT a.run_id,a.name,a.sha256,a.body,r.scope_version,r.occurrence_id,
    CASE WHEN n.state IN ('available','acknowledged') AND n.digest=a.sha256 AND a.name='decision_report.md'
        THEN n.notice_id END,
    o.observed_at,t.finished_at,t.attempt_no,t.checkpoint_sha256,
    w.run_id IS NOT NULL,n.available_at
    FROM u2_artifacts a JOIN u2_runs r USING(run_id)
    JOIN u2_attempts t ON t.run_id=r.run_id AND t.stage='challenge' AND t.status='done'
    LEFT JOIN n6_occurrences o ON o.occurrence_id=r.occurrence_id
    LEFT JOIN n6_notices n ON n.occurrence_id=o.occurrence_id AND n.account_id=r.account_id
    LEFT JOIN n7_withdrawals w ON w.run_id=a.run_id AND w.name=a.name
    WHERE r.account_id=? AND r.workspace_id=? AND r.responsibility_id=? AND r.status='complete'"""


def _hash(value):
    return sha256(canonical_json(value)).hexdigest()


def _stamp(value):
    return datetime.fromisoformat(value).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _due(expires_at, now):
    return expires_at is not None and expires_at <= now


class MemoryStore:
    def __init__(self, *, run, error, current, now, artifact, evaluation_expires_at):
        self._run, self._error, self._current = run, error, current
        self._now, self._artifact = now, artifact
        self._cutoff = _stamp(evaluation_expires_at)

    def _one(self, sql, args=()):
        result = self._run(sql, args)
        return result[0] if result else None

    def _parent(self, key):
        record, _ = self._current(*key)
        if record is None:
            raise self._error("not_found")
        return record

    def _reviews(self, key, *, clause="", args=()):
        sql = f"{_REVIEW} WHERE {WHERE} {clause}"
        return (
            dict(zip(_REVIEW_COLUMNS, row, strict=True)) for row in self._run(sql, (*key, *args))
        )

    def _review(self, key, review_id):
        return next(self._reviews(key, clause="AND review_id=?", args=(review_id,)), None)

    @staticmethod
    def _source_value(review):
        raw = review["source_json"]
        return RetainedSource.model_validate_json(raw) if raw is not None else None

    @staticmethod
    def _approval_digest(key, review, text):
        fields = {
            field: review[field]
            for field in (
                "review_id",
                "scope_version",
                "previous_id",
                "series_id",
                "restricted",
                "expires_at",
                "proposed_at",
                "source_json",
            )
        }
        return _hash(
            dict(protocol="n7-memory-v1", scope=key, operation="publish", text=text, **fields)
        )

    def _source(self, key, reference, scope=None, *, verify_bytes=True):
        row = self._one(
            f"{_ARTIFACT} AND a.run_id=? AND a.name=?", (*key, reference.run_id, reference.name)
        )
        if row is None:
            raise self._error("not_found")
        (
            _,
            _,
            digest,
            _,
            version,
            occurrence,
            notice,
            observed,
            published,
            attempt,
            checkpoint,
            withdrawn,
            available,
        ) = row
        if withdrawn or digest != reference.sha256 or (scope is not None and scope != version):
            raise self._error("memory_source_changed")
        if isinstance(reference, NoticeReference):
            if notice != reference.notice_id:
                raise self._error("memory_source_changed")
            observed = available
        if verify_bytes:
            verified, _ = self._artifact(key, reference.run_id, reference.name)
            if verified != digest:
                raise self._error("memory_source_changed")
        return RetainedSource(
            reference=reference,
            scope_version=version,
            occurrence_id=occurrence,
            observed_at=observed,
            published_at=published,
            attempt_no=attempt,
            checkpoint_sha256=checkpoint,
        )

    def withdrawn(self, key, run_id, name):
        return (
            self._one(
                f"SELECT 1 FROM n7_withdrawals WHERE {WHERE} AND run_id=? AND name=?",
                (*key, run_id, name),
            )
            is not None
        )

    def _artifact_page(self, key, offset):
        rows = self._run(
            f"{_ARTIFACT} ORDER BY r.started_at DESC,a.run_id,a.name LIMIT ? OFFSET ?",
            (*key, ARTIFACT_PAGE + 1, offset),
        )
        return (
            tuple(
                ArtifactVersion(
                    run_id=run,
                    name=name,
                    sha256=digest,
                    bytes=len(body),
                    scope_version=version,
                    occurrence_id=occurrence,
                    notice_id=notice,
                    published_at=published,
                    attempt_no=attempt,
                    checkpoint_sha256=checkpoint,
                    withdrawn=bool(withdrawn),
                    intact=sha256(body).hexdigest() == digest,
                )
                for run, name, digest, body, version, occurrence, notice, _, published, attempt, checkpoint, withdrawn, _ in rows[
                    :ARTIFACT_PAGE
                ]
            ),
            offset + ARTIFACT_PAGE if len(rows) > ARTIFACT_PAGE else None,
        )

    def view(self, key, read_only, offset):
        record = self._parent(key)
        now = _stamp(self._now())
        pending = tuple(
            self._reviews(key, clause="AND state='pending' ORDER BY proposed_at,review_id")
        )
        reviews = tuple(
            Review(
                review_id=r["review_id"],
                scope_version=r["scope_version"],
                text=r["body"],
                digest=r["digest"],
                restricted=bool(r["restricted"]),
                expires_at=r["expires_at"],
                source=self._source_value(r),
                previous_id=r["previous_id"],
                proposed_at=r["proposed_at"],
            )
            for r in pending
            if not _due(r["expires_at"], now)
        )
        artifacts, next_offset = self._artifact_page(key, offset)
        return MemoryView(
            responsibility_id=key[2],
            scope_version=record.scope_version,
            read_only=read_only,
            pending_review_cleanup=len(pending) - len(reviews),
            reviews=reviews,
            memories=tuple(self._records(key, now)),
            artifacts=artifacts,
            next_artifact_offset=next_offset,
        )

    def _records(self, key, now, *, scope=None):
        versions = self._run(
            f"{_VERSION} WHERE {WHERE} ORDER BY v.approved_at DESC,v.review_id", key
        )
        reviews = {r["review_id"]: r for r in self._reviews(key)}
        for review_id, _, approved_at, state, body in versions:
            review = reviews[review_id]
            if scope is not None and (
                review["scope_version"] != scope or state != "active" or review["restricted"]
            ):
                continue
            if body is not None and _due(review["expires_at"], now):
                state, body = "expiry_pending", None
            if scope is not None and body is None:
                continue
            yield MemoryRecord(
                memory_id=review_id,
                previous_id=review["previous_id"],
                scope_version=review["scope_version"],
                state=state,
                text=body,
                restricted=bool(review["restricted"]),
                expires_at=review["expires_at"],
                source=self._source_value(review) if body is not None else None,
                basis="owner_interpretation" if review["sourced"] else "owner_statement",
                approved_by=key[0],
                approved_at=approved_at,
                approval_digest=review["digest"] if body is not None else None,
            )

    def recall(self, key, query):
        record = self._parent(key)
        terms = query.query.casefold().split()
        memories = []
        for memory in self._records(key, _stamp(self._now()), scope=record.scope_version):
            if all(term in memory.text.casefold() for term in terms):
                if (
                    memory.source
                    and self._source(key, memory.source.reference, record.scope_version)
                    != memory.source
                ):
                    raise self._error("storage_integrity_unavailable")
                memories.append(memory)
                if len(memories) == RECALL_LIMIT:
                    break
        return RecallResult(memories=tuple(memories))

    def receipt(self, key, command_id, *, fingerprint=None):
        row = self._one(
            "SELECT responsibility_id,operation,subject_id,committed_at,fingerprint "
            "FROM n7_commands WHERE account_id=? AND workspace_id=? AND command_id=?",
            (*key[:2], command_id),
        )
        if row is None:
            return None
        if row[0] != key[2] or (fingerprint is not None and fingerprint != row[4]):
            if fingerprint is None:
                return None
            raise self._error("command_conflict")
        return MemoryReceipt(
            command_id=command_id,
            operation=row[1],
            subject_id=row[2],
            committed_at=row[3],
            duplicate=fingerprint is not None,
        )

    def original(self, key, envelope):
        return self.receipt(
            key, envelope.command_id, fingerprint=_hash(envelope.model_dump(mode="json"))
        )

    def command(self, key, envelope):
        original = self.original(key, envelope)
        if original is not None:
            return original
        record = self._parent(key)
        command = envelope.command
        if record.scope_version != command.expected_scope_version:
            raise self._error("memory_scope_changed")
        now = _stamp(self._now())
        # Reducing commands are limited by their existing subject: a pending
        # review, a populated series or an unwithdrawn published source.
        if command.operation in ("propose", "approve"):
            creation = "operation IN ('propose','approve')"
            total = self._one(f"SELECT count(*) FROM n7_commands WHERE {creation}")[0]
            scoped = self._one(
                f"SELECT count(*) FROM n7_commands WHERE {WHERE} AND {creation}", key
            )[0]
            if total >= TOTAL_COMMANDS or scoped >= COMMAND_LIMIT:
                raise self._error("memory_capacity_exhausted")

        fingerprint = _hash(envelope.model_dump(mode="json"))
        if isinstance(command, Propose):
            subject = self._propose(key, envelope.command_id, command, now)
        elif isinstance(command, Decide):
            subject = self._decide(key, command, now)
            if command.operation == "reject":
                fingerprint = (
                    None  # Receipt lookup survives without a fingerprint of rejected content.
                )
        elif isinstance(command, Delete):
            subject = self._delete(key, command.memory_id)
        else:
            subject = self._withdraw(key, command.source, now)
        self._run(
            "INSERT INTO n7_commands VALUES (?,?,?,?,?,?,?,?)",
            (*key, envelope.command_id, subject, now, command.operation, fingerprint),
        )
        return self.receipt(key, envelope.command_id)

    def _predecessor(self, key, review_id, scope, now):
        row = self._review(key, review_id)
        version = self._one(f"{_VERSION} WHERE {WHERE} AND v.review_id=?", (*key, review_id))
        if (
            row is None
            or version is None
            or version[3] != "active"
            or row["scope_version"] != scope
            or _due(row["expires_at"], now)
        ):
            raise self._error("memory_conflict")
        return row

    def _propose(self, key, review_id, command, now):
        scope = command.expected_scope_version
        expires = _stamp(command.expires_at) if command.expires_at is not None else None
        if expires is not None and not now < expires < self._cutoff:
            raise self._error("memory_conflict")
        if (
            self._one(f"SELECT count(*) FROM n7_reviews WHERE {WHERE}", key)[0] >= REVIEW_LIMIT
            or self._one("SELECT count(*) FROM n7_reviews")[0] >= TOTAL_REVIEWS
        ):
            raise self._error("memory_capacity_exhausted")
        reference = command.source
        series_id = review_id
        if command.previous_id is not None:
            previous = self._predecessor(key, command.previous_id, scope, now)
            series_id = previous["series_id"]
            inherited = self._source_value(previous)
            if reference is not None and (inherited is None or inherited.reference != reference):
                raise self._error("memory_conflict")
            reference = inherited.reference if inherited else None
        source = self._source(key, reference, scope) if reference else None
        raw = canonical_json(source.model_dump(mode="json")).decode() if source else None
        duplicate = self._one(
            f"""SELECT 1 FROM n7_reviews r LEFT JOIN n7_versions v
            USING(account_id,workspace_id,responsibility_id,review_id) WHERE {WHERE}
            AND r.scope_version=? AND r.previous_id IS ? AND r.restricted=?
            AND r.expires_at IS ? AND r.source_json IS ?
            AND (r.state='pending' AND r.body=? OR v.state='active' AND v.body=?)""",
            (
                *key,
                scope,
                command.previous_id,
                int(command.restricted),
                expires,
                raw,
                command.text,
                command.text,
            ),
        )
        if duplicate:
            raise self._error("memory_conflict")
        review = dict(
            review_id=review_id,
            scope_version=scope,
            previous_id=command.previous_id,
            series_id=series_id,
            restricted=int(command.restricted),
            expires_at=expires,
            proposed_at=now,
            source_json=raw,
        )
        digest = self._approval_digest(key, review, command.text)
        self._run(
            "INSERT INTO n7_reviews VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                *key,
                review_id,
                scope,
                command.previous_id,
                series_id,
                int(command.restricted),
                expires,
                now,
                "pending",
                command.text,
                digest,
                raw,
                reference.run_id if reference else None,
                reference.name if reference else None,
                int(source is not None),
            ),
        )
        return review_id

    def _decide(self, key, command, now):
        review = self._review(key, command.review_id)
        if review is None:
            raise self._error("not_found")
        if review["state"] != "pending" or review["digest"] != command.review_digest:
            raise self._error("memory_conflict")
        if command.operation == "reject":
            self._scrub(key, command.review_id, "rejected")
            return command.review_id
        if (
            review["scope_version"] != command.expected_scope_version
            or _due(review["expires_at"], now)
            or self._approval_digest(key, review, review["body"]) != command.review_digest
        ):
            raise self._error("memory_conflict")
        prior = review["previous_id"]
        if prior is not None:
            self._predecessor(key, prior, command.expected_scope_version, now)
        source = self._source_value(review)
        if (
            source is not None
            and self._source(key, source.reference, review["scope_version"]) != source
        ):
            raise self._error("memory_source_changed")
        if prior is not None:
            self._run(
                f"UPDATE n7_versions SET state='superseded' WHERE {WHERE} AND review_id=?",
                (*key, prior),
            )
            for stale in self._reviews(
                key,
                clause="AND previous_id=? AND review_id<>? AND state='pending'",
                args=(prior, command.review_id),
            ):
                self._scrub(key, stale["review_id"], "withdrawn")
        self._run(
            f"UPDATE n7_reviews SET state='accepted',body=NULL WHERE {WHERE} AND review_id=?",
            (*key, command.review_id),
        )
        self._run(
            "INSERT INTO n7_versions VALUES (?,?,?,?,?,?,?,?)",
            (*key, command.review_id, review["series_id"], now, "active", review["body"]),
        )
        return command.review_id

    def _scrub(self, key, review_id, state):
        self._run(
            f"""UPDATE n7_reviews SET state=?,body=NULL,digest=NULL,source_json=NULL,source_run=NULL,source_name=NULL
                  WHERE {WHERE} AND review_id=? AND state IN ('pending','accepted')""",
            (state, *key, review_id),
        )
        if state != "rejected":
            self._run(
                f"UPDATE n7_versions SET state=?,body=NULL WHERE {WHERE} AND review_id=? AND body IS NOT NULL",
                (state, *key, review_id),
            )
        self._run(
            f"""UPDATE n7_commands SET fingerprint=NULL WHERE {WHERE} AND subject_id=?
                      AND operation IN ('propose','approve','reject') AND fingerprint IS NOT NULL""",
            (*key, review_id),
        )

    def _delete(self, key, review_id):
        version = self._one(f"{_VERSION} WHERE {WHERE} AND v.review_id=?", (*key, review_id))
        if version is None:
            raise self._error("not_found")
        if version[3] == "superseded" or (
            version[3] != "active"
            and self._one(
                f"SELECT 1 FROM n7_versions WHERE {WHERE} AND series_id=? AND state='active'",
                (*key, version[1]),
            )
        ):
            raise self._error("memory_conflict")
        remaining = list(
            self._reviews(
                key,
                clause="AND series_id=? AND state IN ('pending','accepted')",
                args=(version[1],),
            )
        )
        if not remaining:
            raise self._error("memory_conflict")
        for review in remaining:
            self._scrub(key, review["review_id"], "deleted")
        return review_id

    def _withdraw(self, key, reference: ArtifactReference, now):
        self._source(key, reference, verify_bytes=False)
        self._run(
            "INSERT INTO n7_withdrawals VALUES (?,?,?,?,?,?,?)",
            (*key, reference.run_id, reference.name, reference.sha256, now),
        )
        for review in self._reviews(
            key,
            clause="AND source_run=? AND source_name=?",
            args=(reference.run_id, reference.name),
        ):
            self._scrub(key, review["review_id"], "withdrawn")
        return reference.run_id

    def expire(self):
        now = _stamp(self._now())
        due = self._run(
            """SELECT account_id,workspace_id,responsibility_id,review_id FROM n7_reviews
            WHERE state IN ('pending','accepted') AND expires_at IS NOT NULL AND expires_at<=?
            ORDER BY expires_at LIMIT 16""",
            (now,),
        )
        for *key, review_id in due:
            self._scrub(key, review_id, "expired")
            for stale in self._reviews(
                key, clause="AND previous_id=? AND state='pending'", args=(review_id,)
            ):
                self._scrub(key, stale["review_id"], "withdrawn")
        return bool(due)

    def verify(self):
        bad = self._run("""SELECT 1 FROM n7_reviews r LEFT JOIN n7_versions v
                USING(account_id,workspace_id,responsibility_id,review_id)
            WHERE (r.state='accepted' AND (v.review_id IS NULL OR v.body IS NULL))
            OR (v.body IS NOT NULL AND r.state<>'accepted')
            OR (v.review_id IS NOT NULL AND v.series_id<>r.series_id)
            OR (v.review_id IS NOT NULL AND v.body IS NULL AND v.state<>r.state)
            OR (r.previous_id IS NULL AND r.series_id<>r.review_id)
            OR (r.previous_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM n7_versions p
                WHERE p.account_id=r.account_id AND p.workspace_id=r.workspace_id AND p.responsibility_id=r.responsibility_id
                AND p.review_id=r.previous_id AND p.series_id=r.series_id))
            LIMIT 1""")
        bad_withdrawal = self._run("""SELECT 1 FROM n7_withdrawals w JOIN u2_runs r USING(run_id)
                JOIN u2_artifacts a ON a.run_id=w.run_id AND a.name=w.name
            WHERE (w.account_id,w.workspace_id,w.responsibility_id,r.status,a.sha256)
                  <>(r.account_id,r.workspace_id,r.responsibility_id,'complete',w.sha256) LIMIT 1""")
        if bad or bad_withdrawal:
            raise self._error("storage_integrity_unavailable")
        rows = self._run("""SELECT r.account_id,r.workspace_id,r.responsibility_id,r.review_id,
                                   coalesce(r.body,v.body),v.approved_at
            FROM n7_reviews r LEFT JOIN n7_versions v USING(account_id,workspace_id,responsibility_id,review_id)
            WHERE r.state IN ('pending','accepted')""")
        for *key, review_id, body, approved_at in rows:
            review = self._review(key, review_id)
            source = self._source_value(review)
            source_key = (
                (source.reference.run_id, source.reference.name) if source else (None, None)
            )
            if (
                self._approval_digest(key, review, body) != review["digest"]
                or source_key != (review["source_run"], review["source_name"])
                or (
                    source is not None
                    and self._source(
                        key, source.reference, review["scope_version"], verify_bytes=False
                    )
                    != source
                )
            ):
                raise self._error("storage_integrity_unavailable")
            if review["state"] == "accepted":
                approval = self._one(
                    f"SELECT command_id,committed_at,fingerprint FROM n7_commands WHERE {WHERE} AND subject_id=? AND operation='approve'",
                    (*key, review_id),
                )
                if (
                    approval is None
                    or approval[1] != approved_at
                    or approval[2]
                    != _hash(
                        dict(
                            command_id=approval[0],
                            command=dict(
                                operation="approve",
                                expected_scope_version=review["scope_version"],
                                review_id=review_id,
                                review_digest=review["digest"],
                            ),
                        )
                    )
                ):
                    raise self._error("storage_integrity_unavailable")
