"""KB resolution in institutional context (IP-D38): only ``org:`` KBs of this
tenant that are bound to the context's Run or to the current node, read-only."""

from __future__ import annotations

from deeptutor.institution import get_runtime
from deeptutor.institution.context import ContextRef, TenantContext, require_principal
from deeptutor.multi_user.models import KnowledgeResource

from . import parse_kb_id, tenant_kb_root
from .assembly import assemble_turn


def resolve_bound_kb(ref: ContextRef, kb_ref: str) -> KnowledgeResource:
    parsed = parse_kb_id(kb_ref)
    if parsed is None or parsed[0] != ref.tenant_id:
        raise PermissionError("This knowledge base is not available in this context.")
    ctx = TenantContext(ref.tenant_id, require_principal())
    material = assemble_turn(get_runtime().engine, ctx, ref)
    if kb_ref not in material.knowledge_bases:
        raise PermissionError("This knowledge base is not bound to the current session.")
    return KnowledgeResource(
        id=kb_ref, name=parsed[1], base_dir=tenant_kb_root(ref.tenant_id),
        source="org", assigned=True, read_only=True,
    )
