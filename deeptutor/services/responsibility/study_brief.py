"""Exact learner input for a source-linked brief owned by the canonical review writer."""

from uuid import NAMESPACE_URL, uuid5

from .study_review_errors import StudyReviewConflict, StudyReviewNotFound
from .study_review_ledger import _fingerprint

BRIEF_WAIT = "brief_needs_focus"
BRIEF_FOCUSES = frozenset({"explain", "apply", "compare"})


class StudyBriefs:
    supports_study_briefs = True

    @staticmethod
    def brief_blocker_key(review_id, revision):
        return str(uuid5(NAMESPACE_URL, f"aven:study-brief:{review_id}:{revision}:focus"))

    def brief_answer_receipt(
        self, owner, workspace, review_id, revision, blocker_id, command_id, focus
    ):
        """Recover the exact learner command without reading or exposing any source."""
        fingerprint = _fingerprint(["brief_answer", review_id, revision, blocker_id, focus])
        with self._transaction(write=False) as connection:
            prior = self._repeat(connection, owner, workspace, command_id, fingerprint)
            if prior is None:
                return None
            return {
                "id": prior["id"],
                "revision": prior["revision"],
                "blocker_id": blocker_id,
                "focus": focus,
            }

    def answer_brief(self, owner, workspace, review_id, revision, blocker_id, command_id, focus):
        if focus not in BRIEF_FOCUSES or type(revision) is not int or revision < 1:
            raise ValueError("Invalid study brief answer")
        fingerprint = _fingerprint(["brief_answer", review_id, revision, blocker_id, focus])
        receipt = {"id": review_id, "revision": revision, "blocker_id": blocker_id, "focus": focus}
        with self._transaction(write=True) as connection:
            now = self._clock()
            record = self._render(self._lookup(connection, review_id, revision), now, content=False)
            if (
                record is None
                or (record["owner_id"], record["workspace_id"]) != (owner, workspace)
                or record["source"].get("work_kind") != "study_brief"
            ):
                raise StudyReviewNotFound("Study brief not found")
            prior = self._repeat(connection, owner, workspace, command_id, fingerprint)
            if prior:
                return receipt
            if (
                record["latest_revision"] != revision
                or record["status"] != "blocked"
                or record["reason"] != BRIEF_WAIT
                or self.brief_blocker_key(review_id, revision) != blocker_id
            ):
                raise StudyReviewConflict("The brief is no longer waiting for this answer")
            connection.execute(
                """UPDATE study_review_revisions SET status='queued', phase='queued',
                   reason='', note=?, attempts=0, updated_at=? WHERE id=? AND revision=?""",
                (focus, now, review_id, revision),
            )
            self._receipt(
                connection,
                owner,
                workspace,
                command_id,
                fingerprint,
                review_id,
                revision,
                "brief_answer",
                now,
            )
            return receipt
