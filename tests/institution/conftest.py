"""Shared fixtures for the institutional platform (real PostgreSQL).

Institutional tests need the optional ``institution`` dependency group and a
PostgreSQL server. ``DEEPTUTOR_TEST_PG_URL`` must point at a superuser
connection (CI: the postgres service container; locally: any disposable
server). Tests marked ``pg_integration`` are skipped when it is unset, and are
required in the ``institution-tests`` CI job.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
import os
import sys
import uuid

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")

import psycopg  # noqa: E402
from psycopg import sql  # noqa: E402

if sys.platform == "win32":  # psycopg async refuses the Proactor loop
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

ROLE_PASSWORD = "aven-test-only"  # test-only roles on a disposable server


def _admin_url() -> str:
    url = os.environ.get("DEEPTUTOR_TEST_PG_URL", "").strip()
    if not url:
        pytest.skip("DEEPTUTOR_TEST_PG_URL is not set")
    return url


def _with_db(url: str, dbname: str, *, user: str | None = None) -> str:
    """Return ``url`` pointed at ``dbname`` (and optionally another login)."""
    info = psycopg.conninfo.conninfo_to_dict(url)
    info["dbname"] = dbname
    if user is not None:
        info["user"] = user
        info["password"] = ROLE_PASSWORD
    return psycopg.conninfo.make_conninfo(**info)


def as_sqlalchemy_url(conninfo: str) -> str:
    from sqlalchemy.engine import URL

    info = psycopg.conninfo.conninfo_to_dict(conninfo)
    return URL.create(
        "postgresql+psycopg",
        username=info.get("user"),
        password=info.get("password") or None,
        host=info.get("host"),
        port=int(info["port"]) if info.get("port") else None,
        database=info.get("dbname"),
    ).render_as_string(hide_password=False)


def ensure_roles(admin_url: str) -> None:
    with psycopg.connect(admin_url, autocommit=True) as conn:
        for role in ("aven_migrate", "aven_app", "aven_readonly"):
            exists = conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)
            ).fetchone()
            if not exists:
                conn.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(role), sql.Literal(ROLE_PASSWORD)
                    )
                )


@pytest.fixture
def migrated_db(scratch_database):
    """A database at the Alembic head, migrated as ``aven_migrate``.

    Yields ``(urls, app_engine)``; the engine connects as ``aven_app``, the
    same least-privilege role production uses.
    """
    from deeptutor.institution.db import make_engine
    from deeptutor.institution.db.migrate import upgrade

    upgrade(as_sqlalchemy_url(scratch_database["migrate"]))
    engine = make_engine(as_sqlalchemy_url(scratch_database["app"]))
    try:
        yield scratch_database, engine
    finally:
        engine.dispose()


@pytest.fixture
def two_tenants(migrated_db):
    """Two organizations (I13): production has one, tests always have two."""
    from deeptutor.institution.context import OperatorPrincipal
    from deeptutor.institution.db import unit_of_work
    from deeptutor.institution.org import create_organization

    _, engine = migrated_db
    op = OperatorPrincipal("op-test", "cli-test")
    with unit_of_work(engine) as conn:
        a, _ = create_organization(
            conn, op, key="tenant-a", display_name="Tenant A", category="training_provider"
        )
        b, _ = create_organization(conn, op, key="tenant-b", display_name="Tenant B", category="school")
    return {"a": a, "b": b, "engine": engine, "operator": op}


PUBLIC_URL = "https://aven.example.org"
EXPORT_KEY_B64 = "AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA="  # test-only Ed25519 seed (32 bytes)


def stub_route(route_id: str, purpose: str) -> dict:
    return {
        "route_id": route_id, "purpose": purpose, "provider": "stub", "model": f"stub-{purpose}",
        "region": "ap-south-1", "data_classes": ["institutional_conversation"], "zero_data_retention": True,
        "price": {"currency": "USD", "input_per_mtok": 1.0, "output_per_mtok": 2.0, "price_version": "test"},
        "credential_ref": "env:AVEN_TEST_ROUTE_KEY",
    }


STUB_ROUTES = [stub_route("chat-stub", "chat"), stub_route("eval-stub", "evaluation"),
               stub_route("embed-stub", "embedding")]
JWT_SECRET = "test-only-jwt-secret-0123456789abcdef"
TOPIC_ARN = "arn:aws:sns:ap-south-1:123456789012:aven-ses-events"


@pytest.fixture(autouse=True)
def _isolated_personal_users_root(monkeypatch, tmp_path):
    """Personal workspaces (departure exports, the memory opt-in) live under a
    temporary root, never the checkout's data/ directory."""
    from deeptutor.multi_user import paths

    monkeypatch.setattr(paths, "USERS_ROOT", tmp_path / "personal-users")


@pytest.fixture(autouse=True)
def _test_jwt_secret(monkeypatch):
    monkeypatch.setenv("AVEN_TEST_JWT_SECRET", JWT_SECRET)
    monkeypatch.setenv("AVEN_TEST_EXPORT_KEY", EXPORT_KEY_B64)
    monkeypatch.setenv("AVEN_TEST_ROUTE_KEY", "test-only-route-key")


def institutional_profile(tenant_key: str = "tenant-a", **extra):
    from deeptutor.runtime.deployment_profile import DeploymentProfile

    raw = {
        "profile": "institutional",
        "tenant_key": tenant_key,
        "database_settings_ref": "env:AVEN_UNUSED_DB_URL",
        "public_base_url": PUBLIC_URL,
        "jwt_secret_ref": "env:AVEN_TEST_JWT_SECRET",
        "export_signing_key_ref": "env:AVEN_TEST_EXPORT_KEY",
        "llm_routes": STUB_ROUTES,
        "mail": {
            "provider": "ses",
            "from_address": "no-reply@notify.aven.example",
            "sns_topic_arn": TOPIC_ARN,
        },
        **extra,
    }
    return DeploymentProfile("institutional", raw)


@pytest.fixture
def inst_runtime(two_tenants, migrated_db, monkeypatch, tmp_path):
    """The institutional runtime started against tenant A (B stays as the
    cross-tenant witness). Mail goes to a RecordingMailer; objects and KB
    roots live under ``tmp_path``."""
    from deeptutor.institution import get_runtime, shutdown, startup
    from deeptutor.institution.content.storage import FilesystemObjectStore
    from deeptutor.institution.identity import ratelimit
    from deeptutor.institution.jobs import conninfo_from_url
    from deeptutor.institution.mail import RecordingMailer

    urls, engine = migrated_db
    monkeypatch.setenv("AVEN_TEST_JWT_SECRET", JWT_SECRET)
    ratelimit.reset_all()
    startup(
        institutional_profile(institution_storage_root=str(tmp_path / "institution")),
        engine=engine,
        mailer=RecordingMailer(),
        jobs_conninfo=conninfo_from_url(as_sqlalchemy_url(urls["app"])),
        object_store=FilesystemObjectStore(tmp_path / "objects"),
    )
    try:
        yield get_runtime()
    finally:
        shutdown(dispose=False)
        ratelimit.reset_all()


def deliver(runtime, outbound_ids):
    """Run the mail job body inline; return the raw token from the sent link."""
    from deeptutor.institution.mail.service import send_outbound

    tokens = []
    for outbound_id in outbound_ids:
        status = send_outbound(
            runtime.engine, runtime.tenant_id, outbound_id,
            mailer=runtime.mailer, public_base_url=PUBLIC_URL,
        )
        assert status == "sent", status
        tokens.append(runtime.mailer.sent[-1].text.split("#token=")[1].split()[0])
    return tokens


@pytest.fixture
def scratch_database() -> Iterator[dict[str, str]]:
    """A fresh empty database owned by ``aven_migrate``; dropped afterwards."""
    admin = _admin_url()
    ensure_roles(admin)
    name = f"aven_t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(
            sql.SQL("CREATE DATABASE {} OWNER aven_migrate").format(sql.Identifier(name))
        )
        with psycopg.connect(_with_db(admin, name), autocommit=True) as db:
            db.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
            db.execute("ALTER SCHEMA public OWNER TO aven_migrate")
    try:
        yield {
            "name": name,
            "admin": _with_db(admin, name),
            "migrate": _with_db(admin, name, user="aven_migrate"),
            "app": _with_db(admin, name, user="aven_app"),
            "readonly": _with_db(admin, name, user="aven_readonly"),
        }
    finally:
        with psycopg.connect(admin, autocommit=True) as conn:
            conn.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
            )
