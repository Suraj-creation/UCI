"""Passwords (argon2id), opaque tokens (stored as SHA-256), access JWTs (A5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import lru_cache
import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from jose import JWTError, jwt

from deeptutor.institution.errors import InstitutionError
from deeptutor.institution.ids import new_id

ACCESS_TTL = timedelta(minutes=15)
REFRESH_TTL = timedelta(days=14)
RESET_TTL = timedelta(minutes=30)
VERIFY_TTL = timedelta(hours=24)
INVITE_TTL = timedelta(days=7)
OPERATOR_TOKEN_TTL = timedelta(minutes=30)

ACCESS_AUDIENCE = "aven-access"
OPERATOR_AUDIENCE = "aven-operator"
MIN_PASSWORD, MAX_PASSWORD = 12, 128

_hasher = PasswordHasher()  # argon2id, library defaults (RFC 9106 low-memory profile)


class WeakPassword(InstitutionError):
    status, code = 422, "password.weak"


def now() -> datetime:
    return datetime.now(UTC)


def check_password_policy(password: str) -> None:
    if not isinstance(password, str) or not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
        raise WeakPassword(f"Passwords must be {MIN_PASSWORD}-{MAX_PASSWORD} characters long.")


def hash_password(password: str) -> str:
    check_password_policy(password)
    return _hasher.hash(password)


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return _hasher.hash(secrets.token_urlsafe(16))


def verify_password(stored_hash: str | None, password: str) -> bool:
    """Constant-shape check: unknown accounts still pay for one argon2 verify."""
    try:
        return _hasher.verify(stored_hash or _dummy_hash(), password or "") and bool(stored_hash)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(stored_hash: str) -> bool:
    return _hasher.check_needs_rehash(stored_hash)


def new_token() -> tuple[str, str]:
    """``(raw, sha256_hex)``. Only the hash is ever stored."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(raw: str) -> str:
    return hashlib.sha256((raw or "").encode()).hexdigest()


def keyed_hash(secret: str, value: str) -> str:
    """For ip addresses: comparable, not reversible."""
    return hmac.new(secret.encode(), (value or "").encode(), hashlib.sha256).hexdigest()


def normalise_email(email: str) -> str:
    value = (email or "").strip().lower()
    local, sep, domain = value.partition("@")
    if not sep or not local or "." not in domain or len(value) > 254 or " " in value:
        raise InstitutionError("Enter a valid email address.", code="email.invalid", status=422)
    return value


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"


def encode_jwt(secret: str, audience: str, ttl: timedelta, **claims: str) -> tuple[str, str]:
    issued = now()
    jti = new_id()
    token = jwt.encode(
        {**claims, "aud": audience, "iat": int(issued.timestamp()),
         "exp": int((issued + ttl).timestamp()), "jti": jti},
        secret,
        algorithm="HS256",
    )
    return token, jti


def decode_jwt(secret: str, audience: str, token: str) -> dict | None:
    try:
        return jwt.decode(
            token, secret, algorithms=["HS256"], audience=audience,
            options={"require_exp": True, "require_aud": True},
        )
    except JWTError:
        return None
