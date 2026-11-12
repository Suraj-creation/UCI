"""Principals, tenant context and the institutional ContextVars (A4).

Same pattern as ``services/workspace/context.py``: frozen dataclasses held in
ContextVars, so they propagate into ``asyncio`` tasks and ``asyncio.to_thread``.
``loop.run_in_executor`` and bare threads do **not** copy ContextVars; code that
needs context there must use ``asyncio.to_thread`` or
``contextvars.copy_context().run`` (G §5.5).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Literal

from deeptutor.multi_user.missing_user import MissingContextError


@dataclass(frozen=True)
class PersonPrincipal:
    person_id: str
    session_id: str

    actor_type = "person"

    @property
    def actor_id(self) -> str:
        return self.person_id


@dataclass(frozen=True)
class OperatorPrincipal:
    operator_id: str
    cli_session_id: str

    actor_type = "operator"

    @property
    def actor_id(self) -> str:
        return self.operator_id


@dataclass(frozen=True)
class SystemPrincipal:
    """Startup checks, migrations and SNS events: no human authority at all."""

    name: str

    actor_type = "system"

    @property
    def actor_id(self) -> str:
        return self.name


Principal = PersonPrincipal | OperatorPrincipal | SystemPrincipal


@dataclass(frozen=True)
class TenantContext:
    """First argument of every tenant repository method (A3, G §5.2)."""

    tenant_id: str
    principal: Principal

    @property
    def actor_type(self) -> str:
        return self.principal.actor_type

    @property
    def actor_id(self) -> str:
        return self.principal.actor_id


@dataclass(frozen=True)
class ContextRef:
    """Server-assigned, immutable once inserted (I3)."""

    id: str
    tenant_id: str
    person_id: str
    zone: Literal["personal", "institutional"]
    membership_id: str | None = None
    run_id: str | None = None
    activity_slot_id: str | None = None
    initiator: Literal["learner", "institution"] = "learner"


current_principal: ContextVar[Principal | None] = ContextVar(
    "aven_current_principal", default=None
)
current_context: ContextVar[ContextRef | None] = ContextVar("aven_current_context", default=None)

_deployment_tenant_id: str | None = None


def set_deployment_tenant(tenant_id: str | None) -> None:
    """Fixed once at startup from ``tenant_key`` (dedicated pilot, IP-D34)."""
    global _deployment_tenant_id
    _deployment_tenant_id = tenant_id


def deployment_tenant_id() -> str:
    if not _deployment_tenant_id:
        raise MissingContextError("deployment_tenant")
    return _deployment_tenant_id


def require_principal() -> Principal:
    principal = current_principal.get()
    if principal is None:
        raise MissingContextError("current_principal")
    return principal


def require_tenant_context() -> TenantContext:
    return TenantContext(deployment_tenant_id(), require_principal())


def require_context_ref() -> ContextRef:
    ref = current_context.get()
    if ref is None:
        raise MissingContextError("current_context")
    return ref


@contextmanager
def institution_context(
    principal: Principal, context_ref: ContextRef | None = None
) -> Iterator[TenantContext]:
    p_token = current_principal.set(principal)
    c_token = current_context.set(context_ref)
    try:
        yield TenantContext(context_ref.tenant_id if context_ref else deployment_tenant_id(), principal)
    finally:
        current_context.reset(c_token)
        current_principal.reset(p_token)
