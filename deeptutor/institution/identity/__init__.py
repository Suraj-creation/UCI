"""Institutional identity service (A5, IP-D36): login, refresh rotation,
logout, email verification, password reset, session revocation.

PostgreSQL only; personal installs keep ``users.json`` untouched.
Service functions return the outbound mail ids created in their transaction;
the caller dispatches them to the job queue after commit.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.engine import Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import PersonPrincipal, SystemPrincipal, TenantContext
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import (
    AuthRequired,
    InvalidCredentials,
    InvalidToken,
    SessionRevoked,
)
from deeptutor.institution.mail.outbox import OutboundEmailRepository, SuppressionRepository

from . import ratelimit
from .pg import (
    AuthIdentityRepository,
    AuthSessionRepository,
    EmailTokenRepository,
    PersonRepository,
    RefreshTokenRepository,
)
from .security import (
    ACCESS_AUDIENCE,
    ACCESS_TTL,
    RESET_TTL,
    VERIFY_TTL,
    decode_jwt,
    encode_jwt,
    hash_password,
    hash_token,
    keyed_hash,
    needs_rehash,
    normalise_email,
    now,
    verify_password,
)

AUTH_SYSTEM = SystemPrincipal("auth")


@dataclass(frozen=True)
class IssuedSession:
    person_id: str
    session_id: str
    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class AuthenticatedPerson:
    principal: PersonPrincipal
    person: dict


class IdentityService:
    def __init__(self, engine: Engine, tenant_id: str, jwt_secret: str) -> None:
        self.engine = engine
        self.tenant_id = tenant_id
        self.secret = jwt_secret
        self.system_ctx = TenantContext(tenant_id, AUTH_SYSTEM)

    # ---------------------------------------------------------------- tokens

    def _access_token(self, person_id: str, session_id: str) -> str:
        token, _ = encode_jwt(
            self.secret, ACCESS_AUDIENCE, ACCESS_TTL, sub=person_id, sid=session_id, tid=self.tenant_id
        )
        return token

    def _open_session(self, conn, person_id: str, ip: str, user_agent: str) -> IssuedSession:
        sessions = AuthSessionRepository(conn)
        session_id = sessions.create(
            self.system_ctx, person_id, ip_hash=keyed_hash(self.secret, ip), user_agent=user_agent
        )
        refresh, _ = RefreshTokenRepository(conn).issue(self.system_ctx, session_id)
        return IssuedSession(person_id, session_id, self._access_token(person_id, session_id), refresh)

    # ----------------------------------------------------------------- login

    def login(self, email: str, password: str, *, ip: str, user_agent: str = "") -> IssuedSession:
        ratelimit.hit("login.ip", ip)
        try:
            email = normalise_email(email)
        except Exception:
            raise InvalidCredentials("Email or password is incorrect.") from None
        account_key = f"login:{email}"
        ratelimit.check_backoff(account_key)
        with unit_of_work(self.engine) as conn:
            person = PersonRepository(conn).get_by_email(email)
            identity = AuthIdentityRepository(conn).password_identity(person["id"]) if person else None
            ok = verify_password(identity["password_hash"] if identity else None, password)
            if not ok or person["status"] != "active":
                ratelimit.record_failure(account_key)
                raise InvalidCredentials("Email or password is incorrect.")
            ratelimit.clear_failures(account_key)
            identities = AuthIdentityRepository(conn)
            if needs_rehash(identity["password_hash"]):
                identities.set_password(person["id"], hash_password(password))
            identities.touch(identity["id"])
            issued = self._open_session(conn, person["id"], ip, user_agent)
            AuditRepository(conn).record(
                TenantContext(self.tenant_id, PersonPrincipal(person["id"], issued.session_id)),
                "auth.login", target_type="auth_session", target_id=issued.session_id,
            )
            return issued

    # --------------------------------------------------------------- refresh

    def refresh(self, raw_refresh: str) -> IssuedSession:
        if not raw_refresh:
            raise AuthRequired("Sign in again.")
        with unit_of_work(self.engine) as conn:
            tokens = RefreshTokenRepository(conn)
            sessions = AuthSessionRepository(conn)
            row = tokens.find_for_update(self.system_ctx, hash_token(raw_refresh))
            if row is None:
                raise SessionRevoked("Sign in again.")
            if row["used_at"] is not None:
                # Reuse of a rotated token: assume theft, revoke the whole session.
                # This transaction commits the revocation; the refusal is raised
                # after the block so the commit is not rolled back.
                sessions.revoke(self.system_ctx, row["session_id"], "refresh_reuse")
                AuditRepository(conn).record(
                    self.system_ctx, "auth.refresh_reuse", target_type="auth_session",
                    target_id=row["session_id"], reason="rotated refresh token presented again",
                )
                issued = None
            else:
                session = sessions.get(self.system_ctx, row["session_id"])
                if (
                    session is None
                    or session["revoked_at"]
                    or session["expires_at"] <= now()
                    or row["expires_at"] <= now()
                ):
                    raise SessionRevoked("Sign in again.")
                person = PersonRepository(conn).get(session["person_id"])
                if person is None or person["status"] != "active":
                    raise SessionRevoked("Sign in again.")
                new_raw, new_id_ = tokens.issue(self.system_ctx, session["id"])
                tokens.mark_used(self.system_ctx, row["id"], new_id_)
                sessions.extend(self.system_ctx, session["id"])
                issued = IssuedSession(
                    person["id"], session["id"], self._access_token(person["id"], session["id"]), new_raw
                )
        if issued is None:
            raise SessionRevoked("Sign in again.")
        return issued

    # ------------------------------------------------------ per-request check

    def authenticate(self, access_token: str | None) -> AuthenticatedPerson:
        """Every request: token valid, session live, person active (IP-D27)."""
        if not access_token:
            raise AuthRequired("Sign in to continue.")
        claims = decode_jwt(self.secret, ACCESS_AUDIENCE, access_token)
        if not claims or claims.get("tid") != self.tenant_id:
            raise AuthRequired("Sign in to continue.")
        with self.engine.connect() as conn:
            session = AuthSessionRepository(conn).get(self.system_ctx, claims.get("sid", ""))
            if (
                session is None
                or session["person_id"] != claims.get("sub")
                or session["revoked_at"] is not None
                or session["expires_at"] <= now()
            ):
                raise SessionRevoked("Your session has ended. Sign in again.")
            person = PersonRepository(conn).get(session["person_id"])
        if person is None or person["status"] != "active":
            raise SessionRevoked("Your session has ended. Sign in again.")
        return AuthenticatedPerson(PersonPrincipal(person["id"], session["id"]), person)

    # ---------------------------------------------------------------- logout

    def logout(self, principal: PersonPrincipal, *, everywhere: bool = False) -> None:
        ctx = TenantContext(self.tenant_id, principal)
        with unit_of_work(self.engine) as conn:
            sessions = AuthSessionRepository(conn)
            if everywhere:
                sessions.revoke_all_for_person(ctx, principal.person_id, "logout_all")
            else:
                sessions.revoke(ctx, principal.session_id, "logout")
            AuditRepository(conn).record(
                ctx, "auth.logout_all" if everywhere else "auth.logout",
                target_type="auth_session", target_id=principal.session_id,
            )

    def revoke_person_sessions(self, conn, ctx: TenantContext, person_id: str, reason: str) -> int:
        count = AuthSessionRepository(conn).revoke_all_for_person(ctx, person_id, reason)
        AuditRepository(conn).record(
            ctx, "auth.sessions_revoked", target_type="person", target_id=person_id, reason=reason,
            detail={"sessions": count},
        )
        return count

    # ------------------------------------------------- reset and verification

    def _queue_email_token(self, conn, person: dict, purpose: str, ttl) -> str | None:
        if SuppressionRepository(conn).is_suppressed(person["primary_email"]):
            return None
        tokens = EmailTokenRepository(conn)
        tokens.invalidate_open(self.system_ctx, person["id"], purpose)
        token_id = tokens.create(self.system_ctx, person["id"], purpose, now() + ttl)
        return OutboundEmailRepository(conn).queue(
            self.system_ctx, purpose=purpose, recipient=person["primary_email"],
            related_type="email_token", related_id=token_id,
        )

    def request_reset(self, email: str, *, ip: str) -> list[str]:
        """Identical outcome whether or not the account exists (A5)."""
        ratelimit.hit("reset.ip", ip)
        try:
            email = normalise_email(email)
        except Exception:
            return []
        ratelimit.hit("reset.email", email)
        with unit_of_work(self.engine) as conn:
            person = PersonRepository(conn).get_by_email(email)
            if person is None or person["status"] != "active":
                return []
            if AuthIdentityRepository(conn).password_identity(person["id"]) is None:
                return []
            message = self._queue_email_token(conn, person, "reset", RESET_TTL)
            return [message] if message else []

    def confirm_reset(self, raw_token: str, new_password: str) -> None:
        password_hash = hash_password(new_password)  # policy first, before touching tokens
        with unit_of_work(self.engine) as conn:
            tokens = EmailTokenRepository(conn)
            row = tokens.find_valid_for_update(self.system_ctx, hash_token(raw_token), "reset")
            if row is None:
                raise InvalidToken("This link is invalid or has expired.")
            tokens.mark_used(self.system_ctx, row["id"])
            AuthIdentityRepository(conn).set_password(row["person_id"], password_hash)
            PersonRepository(conn).mark_verified(row["person_id"])  # the link proved inbox control
            ctx = TenantContext(self.tenant_id, AUTH_SYSTEM)
            AuthSessionRepository(conn).revoke_all_for_person(ctx, row["person_id"], "password_reset")
            AuditRepository(conn).record(
                ctx, "auth.password_reset", target_type="person", target_id=row["person_id"],
                on_behalf_of=row["person_id"],
            )

    def request_verify(self, email: str, *, ip: str) -> list[str]:
        ratelimit.hit("verify.ip", ip)
        try:
            email = normalise_email(email)
        except Exception:
            return []
        ratelimit.hit("verify.email", email)
        with unit_of_work(self.engine) as conn:
            person = PersonRepository(conn).get_by_email(email)
            if person is None or person["email_verified_at"] is not None or person["status"] != "active":
                return []
            message = self._queue_email_token(conn, person, "verify", VERIFY_TTL)
            return [message] if message else []

    def confirm_verify(self, raw_token: str) -> None:
        with unit_of_work(self.engine) as conn:
            tokens = EmailTokenRepository(conn)
            row = tokens.find_valid_for_update(self.system_ctx, hash_token(raw_token), "verify")
            if row is None:
                raise InvalidToken("This link is invalid or has expired.")
            tokens.mark_used(self.system_ctx, row["id"])
            PersonRepository(conn).mark_verified(row["person_id"])
            AuditRepository(conn).record(
                self.system_ctx, "auth.email_verified", target_type="person",
                target_id=row["person_id"], on_behalf_of=row["person_id"],
            )
