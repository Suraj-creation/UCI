"""Externally visible ids are ULID strings generated before insert (G §5.1)."""

from __future__ import annotations

from ulid import ULID


def new_id() -> str:
    return str(ULID())
