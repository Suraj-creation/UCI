"""Private request capture and a port for the application's local native sources."""

from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from typing import Protocol

from pydantic import SecretStr, ValidationError

from .models import ActorProof


class AccessError(RuntimeError):
    outcome = "not_applied"

    def __init__(self, code):
        self.code = code
        super().__init__(code)


# A definite token-free denial closes a worker's attempt; any other AccessError
# (native_source_unavailable, workspace_unavailable) is an unavailable read that
# refuses the worker command as not applied and leaves the attempt untouched.
DEFINITE_DENIALS = frozenset({"access_denied"})


class NativeAccess(Protocol):
    def current(self, proof: ActorProof, *, write: bool) -> AbstractContextManager: ...

    def current_approval(self, proof: ActorProof, *, write: bool) -> AbstractContextManager:
        """Opt-in original-session revalidation for a new effect handoff."""
        ...

    def classroom_course_current(self, account: str, workspace: str, course: str) -> bool: ...

    def current_account(
        self, account_id: str, workspace_id: str, *, write: bool
    ) -> AbstractContextManager:
        """Every Slice 1 native predicate except the browser token (planner handoff)."""
        ...


@dataclass(frozen=True, slots=True)
class ApprovalSession:
    scope: object = field(repr=False)
    session_hash: str
    expires_at: str
    distinct_session: bool = False


def capture_actor(*, principal_id: str, workspace_id: str, token: str, trusted_scope) -> ActorProof:
    if not token or trusted_scope is None:
        raise AccessError("authentication_required")
    try:
        return ActorProof(
            principal_id=principal_id,
            workspace_id=workspace_id,
            token=SecretStr(token),
            trusted_scope=trusted_scope,
        )
    except (ValidationError, TypeError):
        raise AccessError("authentication_required") from None
