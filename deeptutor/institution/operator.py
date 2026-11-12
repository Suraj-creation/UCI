"""Operator principal (A8, I11): CLI-only, password + TOTP, short-lived token.

Operators run lifecycle and configuration commands. They never read personal
data, institutional conversations or learner-level evidence.
"""

from __future__ import annotations

from dataclasses import dataclass

from cryptography.fernet import Fernet
from cryptography.fernet import InvalidToken as FernetInvalid
import pyotp
from sqlalchemy.engine import Engine

from .audit import AuditRepository
from .context import OperatorPrincipal, SystemPrincipal
from .db import tables, unit_of_work
from .errors import Conflict, InvalidCredentials
from .identity.security import (
    OPERATOR_AUDIENCE,
    OPERATOR_TOKEN_TTL,
    decode_jwt,
    encode_jwt,
    hash_password,
    normalise_email,
    verify_password,
)
from .ids import new_id

T = tables.operator_principal
ISSUER = "AVEN Operator"


@dataclass(frozen=True)
class NewOperator:
    operator_id: str
    provisioning_uri: str  # shown once, to enrol the authenticator app


def create_operator(
    engine: Engine, *, email: str, display_name: str, password: str, key: bytes
) -> NewOperator:
    """Bootstrap path: runs as ``aven_migrate`` on the host (A8)."""
    email = normalise_email(email)
    password_hash = hash_password(password)
    secret = pyotp.random_base32()
    operator_id = new_id()
    with unit_of_work(engine) as conn:
        if conn.execute(T.select().where(T.c.email == email)).first() is not None:
            raise Conflict("An operator with this email already exists.")
        conn.execute(
            T.insert().values(
                id=operator_id, email=email, display_name=display_name,
                password_hash=password_hash, totp_secret_enc=Fernet(key).encrypt(secret.encode()).decode(),
            )
        )
        AuditRepository(conn).record_operator_global(
            SystemPrincipal("bootstrap"), "operator.create", target_type="operator", target_id=operator_id,
        )
    return NewOperator(operator_id, pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=ISSUER))


def operator_login(
    engine: Engine, *, email: str, password: str, code: str, key: bytes, secret: str
) -> str:
    """Return a 30-minute operator token. TOTP codes cannot be replayed."""
    try:
        email = normalise_email(email)
    except Exception:
        raise InvalidCredentials("Invalid operator credentials.") from None
    with unit_of_work(engine) as conn:
        row = conn.execute(T.select().where(T.c.email == email).with_for_update()).first()
        operator = dict(row._mapping) if row else None
        ok = verify_password(operator["password_hash"] if operator else None, password)
        step = None
        if ok and operator["status"] == "active":
            try:
                totp = pyotp.TOTP(Fernet(key).decrypt(operator["totp_secret_enc"].encode()).decode())
            except FernetInvalid:
                raise InvalidCredentials("Invalid operator credentials.") from None
            for offset in (0, -1, 1):  # one step of clock drift either way
                candidate = totp.timecode(_utcnow()) + offset
                if totp.generate_otp(candidate) == (code or "").strip():
                    step = candidate
                    break
        last = operator.get("totp_last_step") if operator else None
        if step is None or (last is not None and step <= last):
            AuditRepository(conn).record_operator_global(
                SystemPrincipal("operator-auth"), "operator.login_failed",
                target_type="operator", target_id=operator["id"] if operator else "unknown",
            )
            failed = True
        else:
            conn.execute(T.update().where(T.c.id == operator["id"]).values(totp_last_step=step))
            token, jti = encode_jwt(secret, OPERATOR_AUDIENCE, OPERATOR_TOKEN_TTL, sub=operator["id"])
            AuditRepository(conn).record_operator_global(
                OperatorPrincipal(operator["id"], jti), "operator.login",
                target_type="operator", target_id=operator["id"],
            )
            failed = False
    if failed:  # the failure audit row is committed; refuse afterwards
        raise InvalidCredentials("Invalid operator credentials.")
    return token


def authenticate_operator(engine: Engine, token: str, *, secret: str) -> OperatorPrincipal:
    claims = decode_jwt(secret, OPERATOR_AUDIENCE, token or "")
    if not claims:
        raise InvalidCredentials("Operator session missing or expired. Run `deeptutor inst login`.")
    with engine.connect() as conn:
        row = conn.execute(T.select().where(T.c.id == claims.get("sub"))).first()
    if row is None or row._mapping["status"] != "active":
        raise InvalidCredentials("Operator is not active.")
    return OperatorPrincipal(row._mapping["id"], claims["jti"])


def _utcnow():
    from datetime import UTC, datetime

    return datetime.now(UTC)
