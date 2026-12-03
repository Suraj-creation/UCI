"""Exact learner input for a research connection owned by the canonical review writer."""

import json

from .study_review_errors import StudyReviewConflict, StudyReviewNotFound
from .study_review_ledger import _check_text, _fingerprint

RESEARCH_WORK_KIND = "research_connection"
RESEARCH_TITLE = "Research connection"
RESEARCH_POLICY = "research-connection-v1"
MAX_RETENTION_SECONDS = 7 * 86400
_PIN_KEYS = frozenset(
    {
        "work_kind",
        "session_id",
        "message_ids",
        "branch_id",
        "digest",
        "mode",
        "request",
        "model_identity",
        "proposal_digest",
        "policy_version",
    }
)


class ResearchConnections:
    """Admit and stop one research connection. Research never lives in the standalone store."""

    supports_research_connections = True

    def admit_research(
        self, owner_id, workspace_id, command_id, source, model, *, retention_seconds
    ):
        """Pin one approved request and its original receipt in one transaction.

        The first admission also marks the canonical store as one that may hold research rows.
        The mark and the rows commit together, so a refused admission leaves the format alone.
        """
        if (
            type(source) is not dict
            or set(source) != _PIN_KEYS
            or source["work_kind"] != RESEARCH_WORK_KIND
            or type(retention_seconds) not in (int, float)
            or not 0 < retention_seconds <= MAX_RETENTION_SECONDS
        ):
            raise ValueError("Invalid research connection")
        with self._transaction(write=True) as connection:
            self._mark_research_format(connection)
            return self._admit(
                connection,
                owner_id,
                workspace_id,
                command_id,
                source,
                RESEARCH_TITLE,
                [RESEARCH_POLICY],
                model,
                retention_seconds=retention_seconds,
                action="research:admit",
            )

    def stop_research(self, owner_id, workspace_id, work_id, revision, command_id):
        """Fence one queued or running research connection at its exact revision."""
        _check_text(owner_id)
        _check_text(workspace_id, empty=True)
        _check_text(work_id)
        _check_text(command_id)
        if type(revision) is not int or revision < 1:
            raise ValueError("Invalid research connection revision")
        fingerprint = _fingerprint(["research:cancel", work_id, revision])
        with self._transaction(write=True) as connection:
            now = self._clock()
            prior = self._repeat(connection, owner_id, workspace_id, command_id, fingerprint)
            if prior is not None:
                replay = self._render(self._lookup(connection, prior["id"], prior["revision"]), now)
                if replay is None:
                    raise StudyReviewNotFound("The saved research connection expired")
                return replay
            row = self._lookup(connection, work_id)
            if (
                row is None
                or row["retired"]
                or row["expires_at"] <= now
                or (row["owner_id"], row["workspace_id"]) != (owner_id, workspace_id)
                or json.loads(row["source"]).get("work_kind") != RESEARCH_WORK_KIND
            ):
                raise StudyReviewNotFound("Research connection not found")
            if row["revision"] != revision:
                raise StudyReviewConflict("Research connection revision changed")
            if self._render(row, now, content=False)["status"] not in {"queued", "working"}:
                raise StudyReviewConflict("Research connection cannot be stopped")
            self._fence(connection, row, now, "cancelled")
            self._receipt(
                connection,
                owner_id,
                workspace_id,
                command_id,
                fingerprint,
                work_id,
                revision,
                "research:cancel",
                now,
            )
            return self._render(self._lookup(connection, work_id, revision), now)

    def research_stages(self, review_id, revision) -> frozenset[str]:
        """Paid stages ever reserved for this revision, on any lease, settled or still held."""
        _check_text(review_id)
        if type(revision) is not int or revision < 1:
            raise ValueError("Invalid research connection revision")
        with self._transaction(write=False) as connection:
            return frozenset(
                row[0]
                for row in connection.execute(
                    """SELECT DISTINCT u.stage FROM study_review_usage AS u
                       JOIN study_review_attempts AS a USING(lease_id)
                       WHERE a.id=? AND a.revision=?""",
                    (review_id, revision),
                )
            )
