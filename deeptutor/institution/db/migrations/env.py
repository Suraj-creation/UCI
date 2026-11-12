"""Alembic environment for the institutional schema (online mode only)."""

from __future__ import annotations

from alembic import context
import sqlalchemy as sa

from deeptutor.institution.db.migrate import include_name
from deeptutor.institution.db.tables import metadata

config = context.config


def run_migrations_online() -> None:
    engine = sa.create_engine(config.get_main_option("sqlalchemy.url"), poolclass=sa.pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=metadata,
            compare_type=True,
            compare_server_default=True,
            include_name=include_name,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("offline SQL generation is not supported; run against a database")
run_migrations_online()
