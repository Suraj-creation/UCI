"""``InstitutionalAccessPolicy`` and the context resolver (IP-D38, C6).

Registered into ``deeptutor.multi_user.access_policy`` at startup. The
request's ContextRef chooses the policy; a missing context raises (I2), and a
policy never falls back to the other one (I15).
"""

from __future__ import annotations

from typing import Any

from deeptutor.multi_user.access_policy import AccessPolicy, grants_policy
from deeptutor.multi_user.missing_user import MissingContextError

from ..context import ContextRef, current_context
from ..errors import TurnsDisabled

ORG_KB_PREFIX = "org:"


class InstitutionalAccessPolicy:
    zone = "institutional"

    def __init__(self, context_ref: ContextRef) -> None:
        self.context_ref = context_ref

    def apply_turn_policy(self, payload: dict[str, Any]) -> dict[str, Any]:
        """C5 runs first (context, enrollment, release, bindings all validated),
        then the S7 gate refuses: institutional tutor turns stay disabled until
        the PostgreSQL session store, evidence and usage protections exist
        (G §1.3 item 3). ``shape_payload`` is what S7 will return here."""
        from .. import get_runtime
        from ..content.assembly import assemble_turn
        from ..context import TenantContext, require_principal

        assemble_turn(
            get_runtime().engine,
            TenantContext(self.context_ref.tenant_id, require_principal()),
            self.context_ref,
            node_key=payload.get("institution_node"),
        )
        raise TurnsDisabled("Institutional tutor sessions are not enabled yet.")

    def resolve_kb(self, kb_ref: str, *, require_write: bool = False) -> Any:
        if require_write:
            raise PermissionError("Institutional knowledge bases are read-only here.")
        if not str(kb_ref or "").startswith(ORG_KB_PREFIX):
            # Personal (user:/admin:) KBs are never reachable in institutional context.
            raise PermissionError("This knowledge base is not available in this context.")
        from ..content.access import resolve_bound_kb

        return resolve_bound_kb(self.context_ref, kb_ref)


def resolve_policy() -> AccessPolicy:
    ref = current_context.get()
    if ref is None:
        raise MissingContextError("access_policy")
    if ref.zone == "personal":
        return grants_policy()
    return InstitutionalAccessPolicy(ref)
