"""Institutional error codes and the JSON error envelope (G §5.8)."""

from __future__ import annotations

from typing import Any


class InstitutionConfigError(RuntimeError):
    """The institutional profile is misconfigured; the app refuses to start."""


class InstitutionStartupError(RuntimeError):
    """A startup check failed (database unreachable, schema not at head, ...)."""


class InstitutionError(Exception):
    """An error with a stable code, mapped to an HTTP status by the API layer.

    ``message`` is shown to the caller and must never contain another person's
    data, token values or SQL. ``audit_reason`` is the true reason, recorded in
    the audit row when the refusal is audited.
    """

    status = 400
    code = "institution.error"

    def __init__(
        self,
        message: str = "",
        *,
        code: str | None = None,
        status: int | None = None,
        audit_reason: str | None = None,
        headers: dict[str, str] | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message or self.code)
        self.message = message or self.code
        if code:
            self.code = code
        if status:
            self.status = status
        self.audit_reason = audit_reason
        self.headers = headers or {}
        self.details = details


class AuthRequired(InstitutionError):
    status, code = 401, "auth.required"


class SessionRevoked(InstitutionError):
    status, code = 401, "auth.session_revoked"


class InvalidCredentials(InstitutionError):
    status, code = 401, "auth.invalid_credentials"


class ContextMissing(InstitutionError):
    status, code = 403, "context.missing"


class ContextInvalid(InstitutionError):
    status, code = 403, "context.invalid"


class Denied(InstitutionError):
    status, code = 403, "authz.denied"


class NotFound(InstitutionError):
    """Also used for cross-tenant and unrelated ids, so ids cannot be probed."""

    status, code = 404, "not_found"


class CsrfRejected(InstitutionError):
    status, code = 403, "csrf.origin_mismatch"


class InvalidToken(InstitutionError):
    status, code = 400, "token.invalid"


class Conflict(InstitutionError):
    status, code = 409, "conflict"


class ConfigInvalid(InstitutionError):
    status, code = 422, "config.invalid"


class RateLimited(InstitutionError):
    status, code = 429, "rate_limited"


class StoreUnavailable(InstitutionError):
    status, code = 503, "store.unavailable"


class TurnsDisabled(InstitutionError):
    status, code = 503, "institution.turns_disabled"


def envelope(code: str, message: str, request_id: str, details: Any = None) -> dict[str, Any]:
    body: dict[str, Any] = {"code": code, "message": message, "request_id": request_id}
    if details is not None:
        body["details"] = details
    return {"error": body}
