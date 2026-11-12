"""One authorization interface for content and capability access (IP-D38, I15).

The current context selects the policy:
- personal context -> ``GrantsAccessPolicy`` (grants files, this package);
- institutional context -> ``InstitutionalAccessPolicy`` (PostgreSQL
  relationships), registered at startup by ``deeptutor.institution``.

Neither policy authorizes the other context's data and neither falls back to
the other: a registered resolver that cannot decide raises.

Placement note: G §3 planned ``deeptutor/core/access_policy.py``. The
interface lives here instead because ``core`` must stay free of ``services``
imports (import-linter ``core-purity``), and the grants implementation needs
them. Personal code still never imports ``deeptutor.institution`` (I14).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol


class AccessPolicy(Protocol):
    zone: str  # "personal" | "institutional"

    def apply_turn_policy(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Gate and shape a turn payload before validation and persistence.
        Raises ``PermissionError`` when the turn is not allowed."""
        ...

    def resolve_kb(self, kb_ref: str, *, require_write: bool = False) -> Any:
        """Resolve a knowledge-base reference the caller may use."""
        ...


class GrantsAccessPolicy:
    """Personal context: the existing grants machinery, unchanged."""

    zone = "personal"

    def apply_turn_policy(self, payload: dict[str, Any]) -> dict[str, Any]:
        from .learning_access import apply_learning_policy

        return apply_learning_policy(payload)

    def resolve_kb(self, kb_ref: str, *, require_write: bool = False) -> Any:
        if str(kb_ref or "").startswith("org:"):
            # Personal grants never authorize institutional resources (IP-D38).
            raise PermissionError("Institutional knowledge bases are not available in personal context.")
        from .knowledge_access import resolve_personal_kb

        return resolve_personal_kb(kb_ref, require_write=require_write)


_GRANTS = GrantsAccessPolicy()
_resolver: Callable[[], AccessPolicy] | None = None


def register_access_policy_resolver(resolver: Callable[[], AccessPolicy] | None) -> None:
    """Installed by the institutional profile at startup; ``None`` restores personal."""
    global _resolver
    _resolver = resolver


def current_access_policy() -> AccessPolicy:
    """Personal installs: always grants. Institutional profile: chosen by the
    request's ContextRef zone; the resolver raises when there is no context."""
    if _resolver is None:
        return _GRANTS
    return _resolver()


def grants_policy() -> GrantsAccessPolicy:
    return _GRANTS
