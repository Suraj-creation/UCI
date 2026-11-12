"""Content operations (B2 "Content" family): register_resource,
add_resource_version, bind_resource, unbind_resource.

Objects are uploaded out of band (``deeptutor inst content upload``) to the
tenant's object store; a config file then refers to them by ``object_key`` and
``content_hash``, which the executor checks against the store. Binding dates
are explicit or the epoch ("always"), so a plan is deterministic.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import Field, model_validator

from deeptutor.institution.config import executor as ex
from deeptutor.institution.config import ops as O
from deeptutor.institution.db import tables as T

ALWAYS = datetime(1970, 1, 1, tzinfo=UTC)


class RegisterResource(O._Op):
    op: Literal["register_resource"]
    key: O.Key
    kind: Literal["document", "book", "recording_link", "dataset", "lab_template", "question_bank", "kb"]
    title: str = Field(max_length=300)
    rights_basis: Literal["owned", "licensed", "open_license", "public_domain", "fair_use_attested"]
    rights_attested_by: str = Field(max_length=200)
    usage_restrictions: str | None = Field(default=None, max_length=1000)
    provenance: dict[str, Any] = Field(default_factory=dict)


class AddResourceVersion(O._Op):
    op: Literal["add_resource_version"]
    resource: O.Key
    version: int = Field(ge=1)
    object_key: str | None = Field(default=None, max_length=200)
    content_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    media_type: str | None = Field(default=None, max_length=100)
    external_url: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _content(self):
        if not ((self.object_key and self.content_hash) or self.external_url):
            raise ValueError("give object_key + content_hash, or external_url")
        if self.external_url and not self.external_url.startswith("https://"):
            raise ValueError("external_url must be https")
        return self


class _Target(O._Op):
    resource: O.Key
    version: int = Field(ge=1)
    run: O.Key | None = None
    definition: O.Key | None = None
    node: O.Key | None = None

    @model_validator(mode="after")
    def _one_target(self):
        if bool(self.run) == bool(self.definition and self.node):
            raise ValueError("bind to exactly one target: run, or definition + node")
        return self


class BindResource(_Target):
    op: Literal["bind_resource"]
    purpose: Literal["core", "reference", "practice", "assessment"] = "core"
    effective_from: datetime | None = None


class UnbindResource(_Target):
    op: Literal["unbind_resource"]
    effective_to: datetime


for model in (RegisterResource, AddResourceVersion, BindResource, UnbindResource):
    O.EXTRA_OPERATIONS[model.model_fields["op"].annotation.__args__[0]] = model


def _aware(value: datetime | None, default: datetime | None = None) -> datetime | None:
    if value is None:
        return default
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _register_resource(self: ex.Executor, op: RegisterResource) -> None:
    desired = {"kind": op.kind, "title": op.title, "rights_basis": op.rights_basis,
               "rights_attested_by": op.rights_attested_by, "usage_restrictions": op.usage_restrictions,
               "provenance": op.provenance}
    existing = self._one(T.resource, key=op.key)
    if existing is None:
        self._insert(T.resource, key=op.key, rights_attested_at=datetime.now(UTC), **desired)
        self.change("resource", op.key, "create")
    elif any(existing[k] != v for k, v in desired.items()):
        if existing["kind"] != op.kind:
            self.fail("resource.kind", op.key, "a resource's kind cannot change")
        self._update(T.resource, existing["id"], rights_attested_at=datetime.now(UTC), **desired)
        self.change("resource", op.key, "update")


def _resource(self: ex.Executor, key: str) -> dict:
    row = self._one(T.resource, key=key)
    if row is None:
        self.fail("ref.unknown", key, f"resource {key!r} does not exist")
    return row


def _add_resource_version(self: ex.Executor, op: AddResourceVersion) -> None:
    from deeptutor.institution import content

    resource = _resource(self, op.resource)
    label = f"{op.resource}@{op.version}"
    existing = self._one(T.resource_version, resource_id=resource["id"], version=op.version)
    desired = {"object_key": op.object_key, "content_hash": op.content_hash, "external_url": op.external_url}
    if existing is not None:
        if any(existing[k] != v for k, v in desired.items()):
            self.fail("version.immutable", label, "a resource version cannot change; add a new version")
        return
    media_type, byte_size = op.media_type, None
    if op.object_key:
        info = content.get_store().head(self._t(), op.object_key)
        if info is None or (info.sha256 and info.sha256 != op.content_hash) \
                or not op.object_key.endswith(op.content_hash):
            self.fail("object.missing", label, "object not found in the tenant store, or its hash differs")
        media_type, byte_size = media_type or info.media_type, info.byte_size
    status = "pending" if resource["kind"] == "kb" else "stored"
    version_id = self._insert(T.resource_version, resource_id=resource["id"], version=op.version,
                              media_type=media_type, byte_size=byte_size, processing_status=status, **desired)
    latest = max(op.version, 1)
    current = self._one(T.resource_version, id=resource["current_version_id"]) if resource["current_version_id"] else None
    if current is None or current["version"] < latest:
        self._update(T.resource, resource["id"], current_version_id=version_id)
    self.change("resource_version", label, "create")
    if resource["kind"] == "kb":
        self.add_item("kb.ingest", f"kb.ingest:{label}", {"resource_version_id": version_id})


def _target(self: ex.Executor, op: _Target) -> tuple[str, str, str]:
    if op.run:
        run = self._run(op.run)
        return "run", run["id"], f"run:{op.run}"
    version = self._version(op.definition)
    node = self._node(version, op.node)
    return "node", node["id"], f"node:{op.definition}@{version['version']}/{op.node}"


def _resource_version(self: ex.Executor, op: _Target) -> dict:
    resource = _resource(self, op.resource)
    row = self._one(T.resource_version, resource_id=resource["id"], version=op.version)
    if row is None:
        self.fail("ref.unknown", f"{op.resource}@{op.version}", "resource version does not exist")
    return row


def _bind_resource(self: ex.Executor, op: BindResource) -> None:
    version = _resource_version(self, op)
    target_type, target_id, target_label = _target(self, op)
    effective_from = _aware(op.effective_from, ALWAYS)
    b = T.resource_binding
    existing = self._one(b, resource_version_id=version["id"], target_type=target_type, target_id=target_id,
                         effective_from=effective_from)
    label = f"{op.resource}@{op.version}->{target_label}"
    if existing is None:
        self._insert(b, resource_version_id=version["id"], target_type=target_type, target_id=target_id,
                     purpose=op.purpose, effective_from=effective_from)
        self.change("resource_binding", label, "create")
    elif existing["purpose"] != op.purpose:
        self._update(b, existing["id"], purpose=op.purpose)
        self.change("resource_binding", label, "update")


def _unbind_resource(self: ex.Executor, op: UnbindResource) -> None:
    version = _resource_version(self, op)
    target_type, target_id, target_label = _target(self, op)
    effective_to = _aware(op.effective_to)
    b = T.resource_binding
    rows = self.conn.execute(b.select().where(
        b.c.tenant_id == self._t(), b.c.resource_version_id == version["id"],
        b.c.target_type == target_type, b.c.target_id == target_id)).mappings().all()
    if not rows:
        self.fail("ref.unknown", target_label, "no such binding")
    for row in rows:
        if row["effective_to"] == effective_to:
            continue
        self._update(b, row["id"], effective_to=effective_to)
        self.change("resource_binding", f"{op.resource}@{op.version}->{target_label}", "update",
                    effective_to=effective_to.isoformat())


ex.HANDLERS.update({
    "register_resource": _register_resource,
    "add_resource_version": _add_resource_version,
    "bind_resource": _bind_resource,
    "unbind_resource": _unbind_resource,
})
