"""Request-local current user context."""

from __future__ import annotations

from contextvars import ContextVar, Token
from typing import Any

from .missing_user import on_missing_user
from .models import CurrentUser, normalize_role
from .paths import local_admin_user, scope_for_user

_current_user: ContextVar[CurrentUser | None] = ContextVar("deeptutor_current_user", default=None)


def set_current_user(user: CurrentUser) -> Token[CurrentUser | None]:
    return _current_user.set(user)


def reset_current_user(token: Token[CurrentUser | None]) -> None:
    _current_user.reset(token)


def get_current_user() -> CurrentUser:
    user = _current_user.get()
    if user is None:
        # Personal: counted fallback to local admin. Institutional: raises (I2).
        on_missing_user("get_current_user")
        return local_admin_user()
    return user


def get_current_user_or_none() -> CurrentUser | None:
    return _current_user.get()


def user_from_token_payload(payload: Any | None) -> CurrentUser:
    if payload is None:
        on_missing_user("user_from_token_payload")
        return local_admin_user()
    user_id = str(getattr(payload, "user_id", "") or "")
    username = str(getattr(payload, "username", "") or "local")
    role = normalize_role(str(getattr(payload, "role", "user") or "user"))
    if not user_id:
        user_id = "local-admin" if role == "admin" and username == "local" else username
    return CurrentUser(
        id=user_id,
        username=username,
        role=role,  # type: ignore[arg-type]
        scope=scope_for_user(user_id, is_admin=role == "admin"),
    )
