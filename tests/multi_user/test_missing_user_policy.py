"""Fail-closed seam (I2): the five local-admin fallback points (G §1.1 F1–F5).

Personal profile: unchanged behaviour, each fallback counted.
Institutional profile: every point raises MissingContextError.
"""

from __future__ import annotations

import pytest

from deeptutor.multi_user import context as mu_context
from deeptutor.multi_user import missing_user
from deeptutor.multi_user import paths as mu_paths
from deeptutor.multi_user.models import LOCAL_ADMIN_ID


@pytest.fixture
def fail_closed():
    missing_user.enable_fail_closed(True)
    try:
        yield
    finally:
        missing_user.enable_fail_closed(False)


def _no_user():
    token = mu_context._current_user.set(None)
    return token


POINTS = {
    "get_current_user": lambda: mu_context.get_current_user(),
    "user_from_token_payload": lambda: mu_context.user_from_token_payload(None),
    "get_account_path_service": lambda: mu_paths.get_account_path_service(),
    "resolve_owner": lambda: mu_paths._resolve_owner(),
    "admin_scope": lambda: mu_paths.scope_for_user("anyone", is_admin=True),
}


@pytest.mark.parametrize("point", sorted(POINTS))
def test_each_fallback_point_raises_when_fail_closed(point, fail_closed) -> None:
    token = _no_user()
    try:
        before = missing_user.context_fallback_counts().get(point, 0)
        with pytest.raises(missing_user.MissingContextError) as info:
            POINTS[point]()
        assert info.value.point == point
        assert missing_user.context_fallback_counts()[point] == before + 1
    finally:
        mu_context._current_user.reset(token)


def test_local_admin_user_is_refused_when_fail_closed(fail_closed) -> None:
    with pytest.raises(missing_user.MissingContextError):
        mu_paths.local_admin_user()
    assert mu_paths.maintenance_admin_users() == []


def test_personal_profile_keeps_fallback_and_counts_it() -> None:
    assert not missing_user.is_fail_closed()
    token = _no_user()
    try:
        before = missing_user.context_fallback_total()
        user = mu_context.get_current_user()
        assert user.id == LOCAL_ADMIN_ID
        assert missing_user.context_fallback_total() == before + 1
        # The admin scope itself is legitimate in personal installs: not counted.
        assert mu_paths.scope_for_user("x", is_admin=True).kind == "admin"
        assert [u.id for u in mu_paths.maintenance_admin_users()] == [LOCAL_ADMIN_ID]
    finally:
        mu_context._current_user.reset(token)
