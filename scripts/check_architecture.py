#!/usr/bin/env python3
"""AST-enforced dependency boundaries, including imports inside functions."""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path
import sys


@dataclass(frozen=True, slots=True)
class ImportEdge:
    importer: str
    imported: str
    path: Path
    line: int

    @property
    def importer_root(self) -> str:
        parts = self.importer.split(".")
        return parts[1] if len(parts) > 1 else ""

    @property
    def imported_root(self) -> str:
        parts = self.imported.split(".")
        return parts[1] if len(parts) > 1 else ""


def _module_name(path: Path, project_root: Path) -> tuple[str, bool]:
    relative = path.relative_to(project_root).with_suffix("")
    parts = list(relative.parts)
    is_package = parts[-1] == "__init__"
    if is_package:
        parts.pop()
    return ".".join(parts), is_package


def _resolve_from_import(
    importer: str,
    *,
    is_package: bool,
    node: ast.ImportFrom,
) -> list[str]:
    if node.level == 0:
        base = str(node.module or "")
        return [base, *[f"{base}.{alias.name}" for alias in node.names if alias.name != "*"]]
    package = importer.split(".") if is_package else importer.split(".")[:-1]
    ascend = node.level - 1
    prefix = package[: max(0, len(package) - ascend)]
    if node.module:
        base = ".".join([*prefix, node.module])
        return [base, *[f"{base}.{alias.name}" for alias in node.names if alias.name != "*"]]
    return [".".join([*prefix, alias.name]) for alias in node.names]


def collect_import_edges(project_root: Path) -> list[ImportEdge]:
    package_root = project_root / "deeptutor"
    edges: list[ImportEdge] = []
    for path in sorted(package_root.rglob("*.py")):
        if "__pycache__" in path.parts or "tests" in path.parts:
            continue
        importer, is_package = _module_name(path, project_root)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            imported_names: list[str] = []
            if isinstance(node, ast.Import):
                imported_names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                imported_names = _resolve_from_import(
                    importer,
                    is_package=is_package,
                    node=node,
                )
            for imported in imported_names:
                if imported:
                    edges.append(
                        ImportEdge(
                            importer=importer,
                            imported=imported,
                            path=path,
                            line=int(getattr(node, "lineno", 0)),
                        )
                    )
    return edges


RESPONSIBILITY_PACKAGE = "deeptutor.services.responsibility"
RESPONSIBILITY_EFFECT_IMPORTS = (
    "deeptutor.api",
    "deeptutor.app",
    "deeptutor.runtime.turn_engine",
    "deeptutor.runtime.orchestrator",
    "deeptutor.runtime.registry",
    "deeptutor.tools",
    "deeptutor.agents",
    "deeptutor.capabilities",
    "deeptutor.services.llm",
    "deeptutor.services.embedding",
    "deeptutor.services.search",
    "deeptutor.services.sandbox",
    "deeptutor.services.subagent",
    "deeptutor.services.provider_registry",
    "deeptutor.services.mcp",
    "deeptutor.services.partners",
    "deeptutor.services.cron",
    "deeptutor.services.videogen",
    "deeptutor.services.voice",
    "openai",
    "anthropic",
    "dashscope",
    "perplexity",
    "perplexityai",
    "httpx",
    "requests",
    "aiohttp",
    "urllib.request",
    "subprocess",
)


WORKER_PACKAGE = "deeptutor.workers"
WORKER_WIRE = WORKER_PACKAGE + ".handoff_wire"
WORKER_PLANNER = WORKER_PACKAGE + ".synthetic_planner"
WORKER_EFFECT_PREPARER = WORKER_PACKAGE + ".synthetic_effect_preparer"
WORKER_EFFECTS_WIRE = WORKER_PACKAGE + ".effects_wire"
WORKER_U2 = WORKER_PACKAGE + ".synthetic_u2"
WORKER_U2_WIRE = WORKER_PACKAGE + ".u2_wire"
U2_FIXTURE = "deeptutor.u2_fixture"
U2_FIXTURE_EXPORTS = (U2_FIXTURE + ".identity", U2_FIXTURE + ".workload")
U2_FIXTURE_IMPORTS = (*U2_FIXTURE_EXPORTS, U2_FIXTURE + ".corpus", "csv", "hashlib", "io", "json")
WORKER_WIRE_IMPORTERS = ("deeptutor.api.responsibility_worker_listener",)
# The managed brief opens a loopback socket. The specialist normalizes a source
# heading. A separate Windows device helper owns only its own copy journal.
WORKER_PROCESS_IMPORTS = {
    WORKER_PACKAGE + ".managed_brief": ("asyncio",),
    WORKER_PACKAGE + ".course_file_specialist": ("unicodedata",),
    WORKER_PACKAGE + ".paired_notes": ("datetime", "http.server", "sqlite3", "pydantic"),
}
PAIRED_HELPER_CONTRACTS = {
    RESPONSIBILITY_PACKAGE + ".effects",
    RESPONSIBILITY_PACKAGE + ".effects.canonical_json",
    RESPONSIBILITY_PACKAGE + ".effects.sign_fact",
    RESPONSIBILITY_PACKAGE + ".effects_models",
    RESPONSIBILITY_PACKAGE + ".effects_models.ProviderFact",
    RESPONSIBILITY_PACKAGE + ".models",
    *(
        RESPONSIBILITY_PACKAGE + ".models." + name
        for name in ("NativeUID", "UtcTimestamp", "UUID4String", "WorkspaceID")
    ),
}
PAIRED_HELPER_FILES = (
    RESPONSIBILITY_PACKAGE + ".paired_copy_fs",
    RESPONSIBILITY_PACKAGE + ".paired_copy_payload",
)
# Separately run workers reach the owner only through the standard HTTP client.
WORKER_STDLIB_ALLOWLIST = (
    "__future__",
    "argparse",
    "base64",
    "collections",
    "contextlib",
    "dataclasses",
    "enum",
    "errno",
    "functools",
    "hashlib",
    "hmac",
    "http.client",
    "io",
    "json",
    "math",
    "os",
    "pathlib",
    "re",
    "secrets",
    "signal",
    "struct",
    "sys",
    "time",
    "typing",
    "uuid",
)


def _within(module: str, prefix: str) -> bool:
    return module == prefix or module.startswith(prefix + ".")


def _layer(package_root: str) -> str:
    if package_root == "core":
        return "core"
    if package_root == "app":
        return "application"
    if package_root == "api":
        return "adapter"
    return "domain_runtime"


def _strongly_connected_components(graph: dict[str, set[str]]) -> list[list[str]]:
    index = 0
    indices: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    components: list[list[str]] = []

    def visit(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlinks[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for target in graph.get(node, set()):
            if target not in indices:
                visit(target)
                lowlinks[node] = min(lowlinks[node], lowlinks[target])
            elif target in on_stack:
                lowlinks[node] = min(lowlinks[node], indices[target])
        if lowlinks[node] != indices[node]:
            return
        component: list[str] = []
        while stack:
            target = stack.pop()
            on_stack.remove(target)
            component.append(target)
            if target == node:
                break
        if len(component) > 1:
            components.append(sorted(component))

    for node in sorted(graph):
        if node not in indices:
            visit(node)
    return components


def architecture_violations(project_root: Path) -> list[str]:
    edges = collect_import_edges(project_root)
    argv_sites = {
        (edge.path, edge.line) for edge in edges if edge.imported == "subprocess.list2cmdline"
    }
    violations: list[str] = []
    seen: set[tuple[Path, int, str]] = set()

    def reject(edge: ImportEdge, reason: str) -> None:
        key = (edge.path, edge.line, reason)
        if key in seen:
            return
        seen.add(key)
        location = edge.path.relative_to(project_root)
        violations.append(f"{location}:{edge.line}: {reason}: {edge.imported}")

    for edge in edges:
        source = edge.importer_root
        target = edge.imported_root if _within(edge.imported, "deeptutor") else ""
        if source == "core" and target in {"app", "api", "runtime", "services"}:
            reject(edge, "core may contain values/protocols only")
        if source == "app" and target == "api":
            reject(edge, "application must not depend on API adapters")
        if source not in {"", "api", "app", "core"} and target == "api":
            reject(edge, "domain/runtime code must not depend on API adapters")
        if source not in {"", "api", "app"} and target == "app":
            reject(edge, "domain/runtime code must not depend on the application facade")
        in_responsibility = _within(edge.importer, RESPONSIBILITY_PACKAGE)
        # The qualified native Windows launcher uses only the stdlib's pure
        # Windows argv quoting. It cannot import any generic process executor.
        native_argv = (
            edge.importer == RESPONSIBILITY_PACKAGE + ".computer_sandbox"
            and edge.imported in {"subprocess", "subprocess.list2cmdline"}
            and (edge.path, edge.line) in argv_sites
        )
        if (
            in_responsibility
            and not native_argv
            and any(_within(edge.imported, prefix) for prefix in RESPONSIBILITY_EFFECT_IMPORTS)
        ):
            reject(edge, "responsibility lifecycle must not depend on effectful executors/adapters")
        responsibility_ledgers = {
            RESPONSIBILITY_PACKAGE + ".ledger",
            RESPONSIBILITY_PACKAGE + ".study_review_ledger",
        }
        if (
            in_responsibility
            and _within(edge.imported, "sqlite3")
            and edge.importer not in responsibility_ledgers
        ):
            reject(edge, "responsibility sqlite3 ownership belongs only to private ledgers")
        if not in_responsibility and any(
            _within(edge.imported, ledger) for ledger in responsibility_ledgers
        ):
            reject(edge, "canonical ledger is private; adapters must use the owner port")
        if in_responsibility and _within(edge.imported, WORKER_PACKAGE):
            reject(edge, "responsibility tracking must not import separately run workers")
        in_worker = _within(edge.importer, WORKER_PACKAGE)
        in_u2 = _within(edge.importer, WORKER_U2)
        paired_contract = edge.importer == WORKER_PACKAGE + ".paired_notes" and (
            edge.imported in PAIRED_HELPER_CONTRACTS
            or any(_within(edge.imported, port) for port in PAIRED_HELPER_FILES)
        )
        if in_worker and not (
            _within(edge.imported, WORKER_PACKAGE)
            or any(_within(edge.imported, allowed) for allowed in WORKER_STDLIB_ALLOWLIST)
            or any(
                _within(edge.imported, allowed)
                for allowed in WORKER_PROCESS_IMPORTS.get(edge.importer, ())
            )
            or paired_contract
            or (in_u2 and any(_within(edge.imported, allowed) for allowed in U2_FIXTURE_EXPORTS))
        ):
            reject(edge, "worker package may import only its allowlisted dependencies")
        if _within(edge.importer, U2_FIXTURE) and not any(
            _within(edge.imported, allowed) for allowed in U2_FIXTURE_IMPORTS
        ):
            reject(
                edge, "shared U2 fixture imports only pure fixture modules and allowlisted stdlib"
            )
        if edge.importer == WORKER_WIRE and _within(edge.imported, "deeptutor"):
            reject(edge, "worker handoff wire imports only stdlib")
        if _within(edge.imported, WORKER_PLANNER) and not _within(edge.importer, WORKER_PLANNER):
            reject(edge, "synthetic planner worker is importable only from inside itself")
        if _within(edge.imported, WORKER_EFFECT_PREPARER) and not _within(
            edge.importer, WORKER_EFFECT_PREPARER
        ):
            reject(edge, "synthetic effect preparer is importable only from inside itself")
        if _within(edge.imported, WORKER_U2) and not in_u2:
            reject(edge, "synthetic U2 worker is importable only from inside itself")
        if _within(edge.imported, WORKER_U2_WIRE) and not (
            in_u2 or edge.importer in WORKER_WIRE_IMPORTERS
        ):
            reject(edge, "U2 wire is shared only by U2 workers and the worker listener")
        if (
            _within(edge.imported, WORKER_WIRE)
            and not in_worker
            and edge.importer not in WORKER_WIRE_IMPORTERS
        ):
            reject(edge, "worker handoff wire is shared only by workers and the worker listener")
        if (
            _within(edge.imported, WORKER_EFFECTS_WIRE)
            and not in_worker
            and edge.importer not in WORKER_WIRE_IMPORTERS
        ):
            reject(edge, "worker effects wire is shared only by workers and the worker listener")

    # A syntactic backdoor through owner._ledger is still a storage dependency,
    # even when no explicit ledger import appears in the adapter source.
    for path in sorted((project_root / "deeptutor").rglob("*.py")):
        if "tests" in path.parts or "__pycache__" in path.parts:
            continue
        importer, _ = _module_name(path, project_root)
        if not (_within(importer, "deeptutor.api") or _within(importer, "deeptutor.app")):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in {
                "_ledger",
                "_conn",
                "_connection",
                "raw_connection",
            }:
                edge = ImportEdge(importer, node.attr, path, node.lineno)
                reject(edge, "application adapters cannot access raw canonical storage")

    graph: dict[str, set[str]] = {
        "core": set(),
        "domain_runtime": set(),
        "application": set(),
        "adapter": set(),
    }
    for edge in edges:
        if not edge.imported.startswith("deeptutor."):
            continue
        source_layer = _layer(edge.importer_root)
        target_layer = _layer(edge.imported_root)
        if source_layer != target_layer:
            graph[source_layer].add(target_layer)
    for component in _strongly_connected_components(graph):
        violations.append(f"architecture layers form a dependency cycle: {' -> '.join(component)}")
    return sorted(violations)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root",
    )
    args = parser.parse_args(argv)
    violations = architecture_violations(args.root.resolve())
    if violations:
        print("Architecture boundary violations:", file=sys.stderr)
        for violation in violations:
            print(f"- {violation}", file=sys.stderr)
        return 1
    print("Architecture boundaries: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
