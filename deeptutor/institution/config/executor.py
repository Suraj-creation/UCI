"""Executes a validated operation list inside one transaction (B3, B4).

``plan`` runs the executor and rolls the transaction back; ``apply`` runs it
for real. Both therefore see exactly the same constraints and produce the
same change list, whose hash detects a stale plan (B4).

Errors are collected as machine-readable dicts
``{code, operation_index, key, message}``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from pydantic import TypeAdapter, ValidationError
import sqlalchemy as sa
from sqlalchemy.engine import Connection

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.ids import new_id
from deeptutor.institution.org import ORG_CATEGORIES

from . import ops as O
from .templates import Template

_ADAPTER = TypeAdapter(O.Operation)


class StopExecution(Exception):
    """Raised after an error is recorded; later operations depend on earlier ones."""


def parse_operations(raw_ops: list[dict[str, Any]]) -> tuple[list[Any], list[dict[str, Any]]]:
    """Technical pass: every operation parses, keys are slugs, no duplicate creates."""
    parsed, errors, seen = [], [], set()
    for index, raw in enumerate(raw_ops):
        kind = raw.get("op") if isinstance(raw, dict) else None
        try:
            model = O.EXTRA_OPERATIONS[kind].model_validate(raw) if kind in O.EXTRA_OPERATIONS \
                else _ADAPTER.validate_python(raw)
        except ValidationError as exc:
            errors.append(_err("op.invalid", index, None, "; ".join(
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())))
            continue
        for field_name in ("key", "definition", "run", "node", "framework", "parent", "unit"):
            value = getattr(model, field_name, None)
            if isinstance(value, str) and not O.KEY.match(value):
                errors.append(_err("key.invalid", index, value, f"{field_name} must be a lowercase slug"))
        identity = _identity(model)
        if identity is not None:
            if identity in seen:
                errors.append(_err("key.duplicate", index, identity[-1], f"{identity[0]} defined twice"))
            seen.add(identity)
        parsed.append(model)
    return parsed, errors


def _identity(model) -> tuple | None:
    kind = model.op
    if kind in {"create_unit", "create_definition", "create_run", "create_framework"}:
        return (kind, model.key)
    if kind == "add_node":
        return (kind, model.definition, model.key)
    if kind == "add_activity_slot":
        return (kind, model.definition, model.node, model.key)
    if kind == "add_framework_node":
        return (kind, model.framework, model.code)
    return None


def _err(code: str, index: int | None, key: str | None, message: str) -> dict[str, Any]:
    return {"code": code, "operation_index": index, "key": key, "message": message}


class Executor:
    def __init__(self, conn: Connection, ctx: TenantContext, template: Template, *,
                 release_id: str | None, audit: bool) -> None:
        self.conn, self.ctx, self.template = conn, ctx, template
        self.release_id, self.audit = release_id, audit
        self.changes: list[dict[str, Any]] = []
        self.errors: list[dict[str, Any]] = []
        self.items: list[dict[str, Any]] = []  # provisioning items (async work)
        self.touched_runs: set[str] = set()
        self.cursor: dict[str, int] = {}  # definition key -> version targeted by node ops
        self.index = 0

    # ----------------------------------------------------------------- driver

    def run(self, operations: list[Any]) -> None:
        for self.index, op in enumerate(operations):
            method = getattr(self, f"_op_{op.op}", None)
            try:
                if method is not None:
                    method(op)
                else:
                    HANDLERS[op.op](self, op)
            except StopExecution:
                return

    def fail(self, code: str, key: str | None, message: str) -> None:
        self.errors.append(_err(code, self.index, key, message))
        raise StopExecution

    def change(self, kind: str, key: str, action: str, **detail: Any) -> None:
        if action == "unchanged":
            return
        self.changes.append({"kind": kind, "key": key, "action": action, **detail})
        if self.audit:
            AuditRepository(self.conn).record(
                self.ctx, f"config.{kind}.{action}", target_type=kind, target_id=key,
                detail={"release_id": self.release_id},
            )

    def add_item(self, kind: str, item_key: str, payload: dict[str, Any]) -> None:
        self.items.append({"kind": kind, "item_key": item_key, "payload": payload})

    # ---------------------------------------------------------------- helpers

    def _t(self) -> str:
        return self.ctx.tenant_id

    def _one(self, table, **where) -> dict[str, Any] | None:
        clauses = [table.c.tenant_id == self._t()] + [table.c[k] == v for k, v in where.items()]
        row = self.conn.execute(table.select().where(*clauses)).mappings().first()
        return dict(row) if row else None

    def _insert(self, table, **values) -> str:
        row_id = new_id()
        if "created_by_release_id" in table.c:
            values.setdefault("created_by_release_id", self.release_id)
        self.conn.execute(table.insert().values(id=row_id, tenant_id=self._t(), **values))
        return row_id

    def _update(self, table, row_id: str, **values) -> None:
        self.conn.execute(table.update().where(table.c.tenant_id == self._t(), table.c.id == row_id).values(**values))

    def _definition(self, key: str) -> dict[str, Any]:
        row = self._one(T.definition, key=key)
        if row is None:
            self.fail("ref.unknown", key, f"definition {key!r} does not exist")
        return row

    def _version(self, definition_key: str, version: int | None = None) -> dict[str, Any]:
        definition = self._definition(definition_key)
        number = version or self.cursor.get(definition_key, 1)
        row = self._one(T.definition_version, definition_id=definition["id"], version=number)
        if row is None:
            self.fail("ref.unknown", definition_key, f"version {number} of {definition_key!r} does not exist")
        return row

    def _writable(self, version: dict[str, Any], key: str) -> None:
        if version["pinned_at"] is not None:
            self.fail("version.pinned", key, f"version {version['version']} is used by a run and is immutable; "
                      "open a new version with new_definition_version")
        if version["status"] != "draft":
            self.fail("version.published", key, f"version {version['version']} is {version['status']}; "
                      "open a new version with new_definition_version")

    def _node(self, version: dict[str, Any], key: str) -> dict[str, Any]:
        row = self._one(T.definition_node, version_id=version["id"], key=key)
        if row is None:
            self.fail("ref.unknown", key, f"node {key!r} not found in version {version['version']}")
        return row

    def _depth(self, node: dict[str, Any] | None) -> int:
        depth = 0
        while node is not None:
            depth += 1
            node = self._one(T.definition_node, id=node["parent_id"]) if node["parent_id"] else None
        return depth

    def _check_facets(self, facets: dict[str, Any], key: str) -> None:
        for facet, value in facets.items():
            if facet not in self.template.facets:
                self.fail("template.facet", key, f"facet {facet!r} is not allowed by {self.template.ref}")
            allowed = self.template.facets[facet]
            if allowed is not None and value not in allowed:
                self.fail("template.facet", key, f"facet {facet}={value!r} is not in {allowed}")

    def _framework_node(self, ref: str) -> dict[str, Any]:
        framework_key, sep, code = ref.partition(":")
        if not sep:
            self.fail("ref.invalid", ref, "framework node refs are '<framework>:<code>'")
        framework = self._one(T.framework, key=framework_key)
        if framework is None:
            self.fail("ref.unknown", framework_key, f"framework {framework_key!r} does not exist")
        node = self._one(T.framework_node, framework_id=framework["id"], code=code)
        if node is None:
            self.fail("ref.unknown", ref, f"framework node {ref!r} does not exist")
        return node

    # ----------------------------------------------------------- organisation

    def _op_set_org_profile(self, op: O.SetOrgProfile) -> None:
        org = self.conn.execute(T.organization.select().where(T.organization.c.id == self._t())).mappings().one()
        if op.category is not None and op.category not in ORG_CATEGORIES:
            self.fail("value.invalid", None, f"unknown category {op.category!r}")
        values = {k: v for k, v in {"display_name": op.display_name, "category": op.category,
                                    "legal_name": op.legal_name}.items() if v is not None}
        if all(org[k] == v for k, v in values.items()):
            return
        self.conn.execute(T.organization.update().where(T.organization.c.id == self._t()).values(**values))
        self.change("organization", org["key"], "update", fields=sorted(values))

    def _op_create_unit(self, op: O.CreateUnit) -> None:
        parent = None
        if op.parent:
            parent = self._one(T.org_unit, key=op.parent)
            if parent is None:
                self.fail("ref.unknown", op.parent, "parent unit does not exist")
        desired = {"unit_label": op.unit_label, "name": op.name, "parent_id": parent["id"] if parent else None}
        existing = self._one(T.org_unit, key=op.key)
        if existing is None:
            self._insert(T.org_unit, key=op.key, **desired)
            self.change("org_unit", op.key, "create")
        elif any(existing[k] != v for k, v in desired.items()):
            self._update(T.org_unit, existing["id"], **desired)
            self.change("org_unit", op.key, "update")

    def _settings_patch(self, path: str, value: Any, key: str) -> None:
        org = T.organization
        settings = self.conn.execute(sa.select(org.c.settings).where(org.c.id == self._t())).scalar_one() or {}
        section = dict(settings.get(path) or {})
        merged = {**section, **value}
        if merged == section:
            return
        settings = {**settings, path: merged}
        self.conn.execute(org.update().where(org.c.id == self._t()).values(settings=settings))
        self.change("org_settings", key, "update", section=path)

    def _op_define_role_label(self, op: O.DefineRoleLabel) -> None:
        self._settings_patch("role_labels", {op.role_key: op.label}, op.role_key)

    def _op_set_policy(self, op: O.SetPolicy) -> None:
        patch = {k: v for k, v in op.model_dump(exclude={"op"}).items() if v is not None}
        self._settings_patch("policy", patch, "policy")

    def _op_create_group(self, op: O.CreateGroup) -> None:
        run = self._run(op.run)
        existing = self._one(T.person_group, key=op.key)
        desired = {"run_id": run["id"], "label": op.label, "purpose": op.purpose}
        if existing is None:
            self._insert(T.person_group, key=op.key, **desired)
            self.change("person_group", op.key, "create")
        elif existing["run_id"] != run["id"]:
            self.fail("group.run", op.key, "a group cannot move to another run")
        elif (existing["label"], existing["purpose"]) != (op.label, op.purpose):
            self._update(T.person_group, existing["id"], label=op.label, purpose=op.purpose)
            self.change("person_group", op.key, "update")

    # ---------------------------------------------------------- education core

    def _op_create_definition(self, op: O.CreateDefinition) -> None:
        desired = {"kind_label": op.kind_label, "title": op.title, "system_of_record": op.system_of_record}
        existing = self._one(T.definition, key=op.key)
        self.cursor[op.key] = 1
        if existing is None:
            definition_id = self._insert(T.definition, key=op.key, owner_tenant_id=self._t(), **desired)
            self._insert(T.definition_version, definition_id=definition_id, version=1, status="draft",
                         template_id=self.template.template_id, template_version=self.template.version)
            self.change("definition", op.key, "create")
        elif any(existing[k] != v for k, v in desired.items()):
            self._update(T.definition, existing["id"], **desired)
            self.change("definition", op.key, "update")

    def _op_new_definition_version(self, op: O.NewDefinitionVersion) -> None:
        definition = self._definition(op.definition)
        self.cursor[op.definition] = op.version
        if self._one(T.definition_version, definition_id=definition["id"], version=op.version):
            return
        previous = self._one(T.definition_version, definition_id=definition["id"], version=op.version - 1)
        if previous is None or previous["status"] != "published":
            self.fail("version.sequence", op.definition,
                      f"version {op.version} needs a published version {op.version - 1}")
        version_id = self._insert(T.definition_version, definition_id=definition["id"], version=op.version,
                                  status="draft", template_id=self.template.template_id,
                                  template_version=self.template.version)
        self._copy_version(previous["id"], version_id)
        self.change("definition_version", f"{op.definition}@{op.version}", "create", copied_from=op.version - 1)

    def _copy_version(self, source_id: str, target_id: str) -> None:
        n, s, a = T.definition_node, T.activity_slot, T.node_alignment
        rows = self.conn.execute(n.select().where(n.c.tenant_id == self._t(), n.c.version_id == source_id)
                                 .order_by(n.c.created_at)).mappings().all()
        mapping: dict[str, str] = {}
        pending = list(rows)
        while pending:  # parents before children
            progressed = False
            for row in list(pending):
                if row["parent_id"] and row["parent_id"] not in mapping:
                    continue
                mapping[row["id"]] = self._insert(
                    n, version_id=target_id, key=row["key"], parent_id=mapping.get(row["parent_id"]),
                    position=row["position"], node_label=row["node_label"], title=row["title"],
                    facets=row["facets"], objectives=row["objectives"])
                pending.remove(row)
                progressed = True
            if not progressed:  # pragma: no cover - cycles are impossible by construction
                raise RuntimeError("node tree has a cycle")
        for old, new in mapping.items():
            for slot in self.conn.execute(s.select().where(s.c.tenant_id == self._t(), s.c.node_id == old)).mappings():
                self._insert(s, node_id=new, key=slot["key"], slot_kind=slot["slot_kind"],
                             capability_template=slot["capability_template"], settings=slot["settings"])
            for align in self.conn.execute(a.select().where(a.c.tenant_id == self._t(), a.c.definition_node_id == old)).mappings():
                self._insert(a, definition_node_id=new, framework_node_id=align["framework_node_id"])

    def _op_add_node(self, op: O.AddNode) -> None:
        version = self._version(op.definition)
        if op.node_label not in self.template.node_labels:
            self.fail("template.node_label", op.key, f"node_label {op.node_label!r} not in {self.template.node_labels}")
        self._check_facets(op.facets, op.key)
        parent = self._node(version, op.parent) if op.parent else None
        if self._depth(parent) + 1 > self.template.max_depth:
            self.fail("template.depth", op.key, f"depth exceeds {self.template.max_depth}")
        desired = {"parent_id": parent["id"] if parent else None, "position": op.position,
                   "node_label": op.node_label, "title": op.title, "facets": op.facets, "objectives": op.objectives}
        existing = self._one(T.definition_node, version_id=version["id"], key=op.key)
        if existing is not None and all(existing[k] == v for k, v in desired.items()):
            return
        self._writable(version, op.key)
        if existing is None:
            self._insert(T.definition_node, version_id=version["id"], key=op.key, **desired)
            self.change("definition_node", f"{op.definition}@{version['version']}/{op.key}", "create")
        else:
            self._update(T.definition_node, existing["id"], **desired)
            self.change("definition_node", f"{op.definition}@{version['version']}/{op.key}", "update")

    def _op_move_node(self, op: O.MoveNode) -> None:
        version = self._version(op.definition)
        node = self._node(version, op.key)
        parent = self._node(version, op.parent) if op.parent else None
        desired = {"parent_id": parent["id"] if parent else None, "position": op.position}
        if all(node[k] == v for k, v in desired.items()):
            return
        self._writable(version, op.key)
        if self._depth(parent) + 1 > self.template.max_depth:
            self.fail("template.depth", op.key, f"depth exceeds {self.template.max_depth}")
        self._update(T.definition_node, node["id"], **desired)
        self.change("definition_node", f"{op.definition}@{version['version']}/{op.key}", "update")

    def _op_set_node_facets(self, op: O.SetNodeFacets) -> None:
        version = self._version(op.definition)
        node = self._node(version, op.key)
        self._check_facets(op.facets, op.key)
        if node["facets"] == op.facets:
            return
        self._writable(version, op.key)
        self._update(T.definition_node, node["id"], facets=op.facets)
        self.change("definition_node", f"{op.definition}@{version['version']}/{op.key}", "update")

    def _op_add_activity_slot(self, op: O.AddActivitySlot) -> None:
        version = self._version(op.definition)
        node = self._node(version, op.node)
        if op.slot_kind not in self.template.slot_kinds:
            self.fail("template.slot_kind", op.key, f"slot_kind {op.slot_kind!r} not in {self.template.slot_kinds}")
        if "rubric" in op.settings:
            if op.slot_kind not in self.template.rubric_slots:
                self.fail("slot.rubric", op.key, f"{op.slot_kind!r} slots cannot carry a rubric in {self.template.ref}")
            try:
                O.Rubric.model_validate(op.settings["rubric"])
            except ValueError as exc:
                self.fail("slot.rubric", op.key, f"invalid rubric: {exc}")
        desired = {"slot_kind": op.slot_kind, "capability_template": op.capability_template, "settings": op.settings}
        existing = self._one(T.activity_slot, node_id=node["id"], key=op.key)
        if existing is not None and all(existing[k] == v for k, v in desired.items()):
            return
        self._writable(version, op.key)
        label = f"{op.definition}@{version['version']}/{op.node}/{op.key}"
        if existing is None:
            self._insert(T.activity_slot, node_id=node["id"], key=op.key, **desired)
            self.change("activity_slot", label, "create")
        else:
            self._update(T.activity_slot, existing["id"], **desired)
            self.change("activity_slot", label, "update")

    def _op_publish_definition_version(self, op: O.PublishDefinitionVersion) -> None:
        version = self._version(op.definition, op.version)
        if version["status"] == "published":
            return
        if version["status"] == "retired":
            self.fail("version.retired", op.definition, "a retired version cannot be published")
        n = T.definition_node
        count = self.conn.execute(sa.select(sa.func.count()).select_from(n).where(
            n.c.tenant_id == self._t(), n.c.version_id == version["id"])).scalar_one()
        if count == 0:
            self.fail("version.empty", op.definition, "an empty version cannot be published")
        self._update(T.definition_version, version["id"], status="published", published_at=sa.func.now())
        self.change("definition_version", f"{op.definition}@{version['version']}", "publish")

    def _published(self, definition_key: str, number: int, key: str) -> dict[str, Any]:
        version = self._version(definition_key, number)
        if version["status"] != "published":
            self.fail("version.unpublished", key, f"{definition_key}@{number} is not published")
        return version

    def _op_create_run(self, op: O.CreateRun) -> None:
        if op.ends_on < op.starts_on:
            self.fail("value.invalid", op.key, "ends_on is before starts_on")
        version = self._published(op.definition, op.version, op.key)
        unit = None
        if op.unit:
            unit = self._one(T.org_unit, key=op.unit)
            if unit is None:
                self.fail("ref.unknown", op.unit, "unit does not exist")
        existing = self._one(T.run, key=op.key)
        if existing is not None:
            if existing["definition_version_id"] != version["id"]:
                self.fail("run.version", op.key, "an existing run changes version only through upgrade_run")
            period = self._one(T.period, id=existing["period_id"])
            desired = {"display_label": op.display_label, "unit_id": unit["id"] if unit else None,
                       "system_of_record": op.system_of_record}
            if any(existing[k] != v for k, v in desired.items()) or \
                    (period["starts_at"], period["ends_at"]) != (op.starts_on, op.ends_on):
                self._update(T.run, existing["id"], **desired)
                self._update(T.period, period["id"], starts_at=op.starts_on, ends_at=op.ends_on)
                self.change("run", op.key, "update")
                self.touched_runs.add(existing["id"])
            return
        period_id = self._insert(T.period, key=f"{op.key}-dates",
                                 period_label=self.template.labels.get("period", "dates"),
                                 starts_at=op.starts_on, ends_at=op.ends_on)
        run_id = self._insert(T.run, key=op.key, definition_version_id=version["id"], period_id=period_id,
                              display_label=op.display_label, unit_id=unit["id"] if unit else None,
                              system_of_record=op.system_of_record)
        if version["pinned_at"] is None:
            self._update(T.definition_version, version["id"], pinned_at=sa.func.now())
        self.change("run", op.key, "create", version=op.version)
        self.touched_runs.add(run_id)

    def _run(self, key: str) -> dict[str, Any]:
        run = self._one(T.run, key=key)
        if run is None:
            self.fail("ref.unknown", key, f"run {key!r} does not exist")
        return run

    def _op_set_run_schedule(self, op: O.SetRunSchedule) -> None:
        run = self._run(op.run)
        node = self._one(T.definition_node, version_id=run["definition_version_id"], key=op.node)
        if node is None:
            self.fail("ref.unknown", op.node, f"node {op.node!r} is not in run {op.run!r}'s version")
        desired = {"release_at": _aware(op.release_at), "session_at": _aware(op.session_at),
                   "external_link": op.external_link}
        existing = self._one(T.run_schedule, run_id=run["id"], node_id=node["id"])
        if existing is not None and all(existing[k] == v for k, v in desired.items()):
            return
        if existing is None:
            self._insert(T.run_schedule, run_id=run["id"], node_id=node["id"], **desired)
            action = "create"
        else:
            self._update(T.run_schedule, existing["id"], **desired)
            action = "update"
        self.change("run_schedule", f"{op.run}/{op.node}", action)
        self.touched_runs.add(run["id"])

    def _op_upgrade_run(self, op: O.UpgradeRun) -> None:
        run = self._run(op.run)
        definition = self._one(T.definition_version, id=run["definition_version_id"])
        definition_key = self._one(T.definition, id=definition["definition_id"])["key"]
        target = self._published(definition_key, op.version, op.run)
        if target["id"] == run["definition_version_id"]:
            return
        if target["version"] < definition["version"]:
            self.fail("run.downgrade", op.run, "runs cannot move to an older version")
        n, s = T.definition_node, T.run_schedule
        new_nodes = {r["key"]: r["id"] for r in self.conn.execute(
            sa.select(n.c.key, n.c.id).where(n.c.tenant_id == self._t(), n.c.version_id == target["id"])).mappings()}
        dropped = 0
        for sched in self.conn.execute(
            sa.select(s.c.id, n.c.key).join(n, sa.and_(n.c.tenant_id == s.c.tenant_id, n.c.id == s.c.node_id))
            .where(s.c.tenant_id == self._t(), s.c.run_id == run["id"])
        ).mappings().all():
            if sched["key"] in new_nodes:
                self._update(s, sched["id"], node_id=new_nodes[sched["key"]])
            else:
                self.conn.execute(s.delete().where(s.c.tenant_id == self._t(), s.c.id == sched["id"]))
                dropped += 1
        self._update(T.run, run["id"], definition_version_id=target["id"])
        if target["pinned_at"] is None:
            self._update(T.definition_version, target["id"], pinned_at=sa.func.now())
        self.change("run", op.run, "upgrade", to_version=op.version, schedules_dropped=dropped)
        self.touched_runs.add(run["id"])

    # -------------------------------------------------------------- frameworks

    def _op_create_framework(self, op: O.CreateFramework) -> None:
        if op.kind not in ("syllabus", "exam", "competency", "outcomes"):
            self.fail("value.invalid", op.key, f"unknown framework kind {op.kind!r}")
        desired = {"kind": op.kind, "title": op.title, "version": op.version, "owner": op.owner}
        existing = self._one(T.framework, key=op.key)
        if existing is None:
            self._insert(T.framework, key=op.key, **desired)
            self.change("framework", op.key, "create")
        elif any(existing[k] != v for k, v in desired.items()):
            self._update(T.framework, existing["id"], **desired)
            self.change("framework", op.key, "update")

    def _op_add_framework_node(self, op: O.AddFrameworkNode) -> None:
        framework = self._one(T.framework, key=op.framework)
        if framework is None:
            self.fail("ref.unknown", op.framework, "framework does not exist")
        parent = None
        if op.parent:
            parent = self._one(T.framework_node, framework_id=framework["id"], code=op.parent)
            if parent is None:
                self.fail("ref.unknown", op.parent, "parent code does not exist")
        desired = {"title": op.title, "parent_id": parent["id"] if parent else None, "facets": op.facets}
        existing = self._one(T.framework_node, framework_id=framework["id"], code=op.code)
        label = f"{op.framework}:{op.code}"
        if existing is None:
            self._insert(T.framework_node, framework_id=framework["id"], code=op.code, **desired)
            self.change("framework_node", label, "create")
        elif any(existing[k] != v for k, v in desired.items()):
            self._update(T.framework_node, existing["id"], **desired)
            self.change("framework_node", label, "update")

    def _op_add_framework_edge(self, op: O.AddFrameworkEdge) -> None:
        if op.edge_type not in ("child_of", "exact_match_of", "part_of", "precedes", "related_to", "replaced_by"):
            self.fail("value.invalid", op.edge_type, "unknown edge type")
        src, dst = self._framework_node(op.from_), self._framework_node(op.to)
        if self._one(T.framework_edge, from_node_id=src["id"], to_node_id=dst["id"], edge_type=op.edge_type):
            return
        self._insert(T.framework_edge, from_node_id=src["id"], to_node_id=dst["id"], edge_type=op.edge_type)
        self.change("framework_edge", f"{op.from_}->{op.to}:{op.edge_type}", "create")

    def _op_align_node(self, op: O.AlignNode) -> None:
        version = self._version(op.definition)
        node = self._node(version, op.node)
        target = self._framework_node(f"{op.framework}:{op.code}")
        if self._one(T.node_alignment, definition_node_id=node["id"], framework_node_id=target["id"]):
            return
        self._writable(version, op.node)
        self._insert(T.node_alignment, definition_node_id=node["id"], framework_node_id=target["id"])
        self.change("node_alignment", f"{op.definition}@{version['version']}/{op.node}->{op.framework}:{op.code}", "create")

    # ------------------------------------------------------------------ impact

    def impact(self) -> dict[str, int]:
        if not self.touched_runs:
            return {"runs_affected": 0, "enrollments_affected": 0, "evidence_rows_on_removed_nodes": 0}
        e = T.enrollment
        enrolled = self.conn.execute(sa.select(sa.func.count()).select_from(e).where(
            e.c.tenant_id == self._t(), e.c.run_id.in_(self.touched_runs), e.c.status == "active")).scalar_one()
        # Evidence arrives with S7 (sub-draft E); no evidence rows exist yet.
        return {"runs_affected": len(self.touched_runs), "enrollments_affected": enrolled,
                "evidence_rows_on_removed_nodes": 0}


#: Handlers for operation families added by later slices (S5 content).
HANDLERS: dict[str, Callable[[Executor, Any], None]] = {}


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)
