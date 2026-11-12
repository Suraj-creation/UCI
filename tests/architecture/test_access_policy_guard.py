"""Guards for IP-D38 and G §5.5 (static; no database).

1. ``load_grant`` / ``apply_learning_policy`` are called only by the grants
   implementation and personal-only maintenance; request-handling code goes
   through ``current_access_policy()`` (C7 item 7).
2. Institutional code and the turn pipeline never hop threads with primitives
   that drop ContextVars (``run_in_executor``, ``ThreadPoolExecutor``,
   ``threading.Thread``).
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "deeptutor"

#: The grants implementation (wrapped by GrantsAccessPolicy) and personal-only
#: admin/maintenance paths, which the institutional profile refuses or never runs.
GRANT_CALL_ALLOWLIST = {
    "multi_user/grants.py",
    "multi_user/learning_access.py",
    "multi_user/knowledge_access.py",
    "multi_user/tool_access.py",
    "multi_user/skill_access.py",
    "multi_user/model_access.py",
    "multi_user/partner_access.py",
    "multi_user/access_policy.py",
    "api/routers/multi_user.py",  # grants editor: refused in the institutional profile
    "services/workspace/kb_move.py",  # personal workspace maintenance
    "services/workspace/data_migration.py",
}
GUARDED = {"load_grant", "apply_learning_policy"}


def _calls(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
            if name in GUARDED:
                found.add(name)
    return found


def test_grants_are_only_consulted_through_the_access_policy() -> None:
    offenders = []
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if "/tests/" in f"/{rel}" or rel in GRANT_CALL_ALLOWLIST:
            continue
        if _calls(path):
            offenders.append(rel)
    assert offenders == []


def test_turn_preparer_uses_the_policy_interface() -> None:
    source = (ROOT / "services/session/turns/request_preparer.py").read_text(encoding="utf-8")
    assert "current_access_policy()" in source
    assert "apply_learning_policy" not in source


CONTEXT_DROPPING = {"run_in_executor", "ThreadPoolExecutor", "Thread", "ProcessPoolExecutor"}


def test_no_context_dropping_thread_hops_in_institutional_paths() -> None:
    paths = list((ROOT / "institution").rglob("*.py")) + [
        ROOT / "services/session/turns/request_preparer.py",
        ROOT / "api/institution_deps.py",
        ROOT / "api/institution_setup.py",
    ]
    offenders = []
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            name = getattr(node, "attr", None) or getattr(node, "id", None)
            if isinstance(node, (ast.Attribute, ast.Name)) and name in CONTEXT_DROPPING:
                offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []
