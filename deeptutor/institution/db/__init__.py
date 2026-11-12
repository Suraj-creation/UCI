"""PostgreSQL access for the institutional profile (SQLAlchemy 2.0 + psycopg 3)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from deeptutor.institution.errors import InstitutionStartupError, StoreUnavailable

_engine: Engine | None = None


def make_engine(url: str, **kwargs) -> Engine:
    # ponytail: sync engine only; one worker (IP-D37). Add an async engine when
    # an async-only caller appears.
    kwargs.setdefault("pool_size", 5)
    kwargs.setdefault("max_overflow", 5)
    kwargs.setdefault("pool_pre_ping", True)
    return sa.create_engine(url, **kwargs)


def configure_engine(engine: Engine | None) -> None:
    global _engine
    _engine = engine


def get_engine() -> Engine:
    if _engine is None:
        raise InstitutionStartupError("institutional database engine is not configured")
    return _engine


@contextmanager
def unit_of_work(engine: Engine | None = None) -> Iterator[Connection]:
    """One PostgreSQL transaction for an action and its audit row (I7).

    Connection failures surface as ``StoreUnavailable`` (503); nothing falls
    back to another store (I4).
    """
    try:
        conn = (engine or get_engine()).connect()
    except sa.exc.OperationalError as exc:
        raise StoreUnavailable("The institutional database is unavailable.") from exc
    with conn, conn.begin():
        yield conn
