"""Operator principal (A8, I11): password + TOTP, no replay, global audit."""

from __future__ import annotations

from cryptography.fernet import Fernet
import pyotp
import pytest
import sqlalchemy as sa

from deeptutor.institution.db import make_engine, tables
from deeptutor.institution.errors import Conflict, InvalidCredentials
from deeptutor.institution.operator import authenticate_operator, create_operator, operator_login

from .conftest import JWT_SECRET, as_sqlalchemy_url

pytestmark = pytest.mark.pg_integration
KEY = Fernet.generate_key()
PASSWORD = "operator passphrase 01"


@pytest.fixture
def operator(migrated_db):
    urls, app_engine = migrated_db
    migrate_engine = make_engine(as_sqlalchemy_url(urls["migrate"]))
    try:
        created = create_operator(
            migrate_engine, email="ops@aven.example", display_name="Ops", password=PASSWORD, key=KEY
        )
    finally:
        migrate_engine.dispose()
    secret = pyotp.parse_uri(created.provisioning_uri).secret
    return created, secret, app_engine


def test_login_with_totp_and_no_replay(operator) -> None:
    created, secret, engine = operator
    code = pyotp.TOTP(secret).now()
    token = operator_login(engine, email="ops@aven.example", password=PASSWORD, code=code, key=KEY, secret=JWT_SECRET)
    principal = authenticate_operator(engine, token, secret=JWT_SECRET)
    assert principal.operator_id == created.operator_id
    with pytest.raises(InvalidCredentials):  # the same code cannot be used twice
        operator_login(engine, email="ops@aven.example", password=PASSWORD, code=code, key=KEY, secret=JWT_SECRET)


@pytest.mark.parametrize("bad", ["password", "code", "email"])
def test_login_refuses_bad_factors_and_audits(operator, bad) -> None:
    _, secret, engine = operator
    args = dict(email="ops@aven.example", password=PASSWORD, code=pyotp.TOTP(secret).now())
    args[bad] = {"password": "wrong passphrase!!", "code": "000000", "email": "x@aven.example"}[bad]
    if bad == "code" and args["code"] == pyotp.TOTP(secret).now():  # pragma: no cover - 1 in 1e6
        pytest.skip("random collision")
    with pytest.raises(InvalidCredentials):
        operator_login(engine, key=KEY, secret=JWT_SECRET, **args)
    with engine.connect() as conn:
        actions = [r[0] for r in conn.execute(sa.select(tables.operator_audit.c.action))]
    assert "operator.login_failed" in actions


def test_disabled_operator_and_bad_token_refused(operator, migrated_db) -> None:
    created, secret, engine = operator
    token = operator_login(engine, email="ops@aven.example", password=PASSWORD,
                           code=pyotp.TOTP(secret).now(), key=KEY, secret=JWT_SECRET)
    with engine.begin() as conn:
        conn.execute(tables.operator_principal.update().values(status="disabled"))
    with pytest.raises(InvalidCredentials):
        authenticate_operator(engine, token, secret=JWT_SECRET)
    with pytest.raises(InvalidCredentials):
        authenticate_operator(engine, "forged", secret=JWT_SECRET)


def test_duplicate_operator_and_secret_at_rest(operator, migrated_db) -> None:
    created, secret, engine = operator
    with engine.connect() as conn:
        row = conn.execute(tables.operator_principal.select()).mappings().one()
    assert secret not in row["totp_secret_enc"] and row["password_hash"].startswith("$argon2id$")
    urls, _ = migrated_db
    migrate_engine = make_engine(as_sqlalchemy_url(urls["migrate"]))
    try:
        with pytest.raises(Conflict):
            create_operator(migrate_engine, email="ops@aven.example", display_name="x", password=PASSWORD, key=KEY)
    finally:
        migrate_engine.dispose()
