"""Unified repository-backed session management."""

from .protocol import SessionStoreProtocol
from .sqlite_store import (
    SQLiteSessionStore,
    get_sqlite_session_store,
    get_sqlite_session_store_for,
    make_imported_session_id,
)
from .turn_runtime import TurnRuntimeManager, get_turn_runtime_manager

_pocketbase_store_instances: dict[str, SessionStoreProtocol] = {}
_store_resolver = None  # registered by the institutional profile only (E5, I14)


def register_store_resolver(resolver) -> None:
    """``resolver() -> store | None``: a store for the current context, or ``None``
    for the personal default. It raises when it cannot decide (no fallback, I4).
    ``None`` restores personal behaviour."""
    global _store_resolver
    _store_resolver = resolver


def get_session_store() -> SessionStoreProtocol:
    """
    Return the active session store backend.

    A registered resolver (institutional profile) decides first: institutional
    context gets the PostgreSQL store. Otherwise, when integrations.pocketbase_url
    is configured, returns a PocketBaseSessionStore; else the local
    SQLiteSessionStore (default, zero-config behaviour).
    """
    from deeptutor.services.pocketbase_client import is_pocketbase_enabled

    if _store_resolver is not None:
        chosen = _store_resolver()
        if chosen is not None:
            return chosen

    if is_pocketbase_enabled():
        from deeptutor.services.config import load_integrations_settings

        from .pocketbase_store import PocketBaseSessionStore
        from .scope import pocketbase_scope

        url = str(load_integrations_settings().get("pocketbase_url") or "").rstrip("/")
        scope = pocketbase_scope(url)
        if scope.cache_key not in _pocketbase_store_instances:
            store = PocketBaseSessionStore()
            store.store_scope = scope
            _pocketbase_store_instances[scope.cache_key] = store
        return _pocketbase_store_instances[scope.cache_key]
    return get_sqlite_session_store()


__all__ = [
    "SessionStoreProtocol",
    "SQLiteSessionStore",
    "TurnRuntimeManager",
    "get_session_store",
    "get_sqlite_session_store",
    "get_sqlite_session_store_for",
    "get_turn_runtime_manager",
    "make_imported_session_id",
    "register_store_resolver",
]
