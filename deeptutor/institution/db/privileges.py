"""Database role privileges, re-applied at the end of every migration (A10, G §4.2).

Roles (created by the platform operator, not by migrations):
- ``aven_migrate`` owns the schema; used only by Alembic and operator bootstrap.
- ``aven_app``: DML on tenant tables, no DDL, INSERT+SELECT only on append-only tables.
- ``aven_readonly``: SELECT on operational metadata views only.
"""

from __future__ import annotations

from sqlalchemy.engine import Connection

from .catalog import APPEND_ONLY_TABLES, NO_DELETE_TABLES

REQUIRED_ROLES = ("aven_app", "aven_readonly")
READONLY_VIEWS = ("ops_audit_counts",)


class MissingRoleError(RuntimeError):
    pass


def apply_grants(conn: Connection) -> None:
    present = {
        row[0]
        for row in conn.exec_driver_sql(
            "SELECT rolname FROM pg_roles WHERE rolname IN ('aven_app', 'aven_readonly')"
        )
    }
    missing = [role for role in REQUIRED_ROLES if role not in present]
    if missing:
        raise MissingRoleError(f"create database roles before migrating: {', '.join(missing)}")

    statements = [
        "REVOKE CREATE ON SCHEMA public FROM PUBLIC",
        "GRANT USAGE ON SCHEMA public TO aven_app, aven_readonly",
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO aven_app",
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO aven_app",
        "GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO aven_app",
        "REVOKE ALL ON alembic_version FROM aven_app",
        "GRANT SELECT ON alembic_version TO aven_app",
        "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM aven_readonly",
    ]
    for table in APPEND_ONLY_TABLES:
        if _table_exists(conn, table):
            statements.append(f"REVOKE UPDATE, DELETE, TRUNCATE ON {table} FROM aven_app")
    for table in NO_DELETE_TABLES:
        if _table_exists(conn, table):
            statements.append(f"REVOKE DELETE, TRUNCATE ON {table} FROM aven_app")
    for view in READONLY_VIEWS:
        if _table_exists(conn, view):
            statements.append(f"GRANT SELECT ON {view} TO aven_readonly")
    for statement in statements:
        conn.exec_driver_sql(statement)


def _table_exists(conn: Connection, name: str) -> bool:
    return (
        conn.exec_driver_sql("SELECT to_regclass(%(n)s) IS NOT NULL", {"n": f"public.{name}"})
        .scalar_one()
    )
