"""S5: institutional content, object store, tenant KB ingestion and turn
assembly (C4, C5, C7 items 3-6, IP-D38)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import boto3
from botocore.stub import ANY, Stubber
import pytest
import sqlalchemy as sa

from deeptutor.institution import config as release_flow
from deeptutor.institution import content
from deeptutor.institution.authz.policy import InstitutionalAccessPolicy
from deeptutor.institution.content import provisioning
from deeptutor.institution.content.assembly import assemble_turn, shape_payload
from deeptutor.institution.content.storage import (
    FilesystemObjectStore,
    ObjectStoreError,
    S3ObjectStore,
)
from deeptutor.institution.context import (
    OperatorPrincipal,
    PersonPrincipal,
    SystemPrincipal,
    TenantContext,
    current_principal,
)
from deeptutor.institution.contexts import open_institutional_context
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.education import enroll
from deeptutor.institution.errors import (
    ConfigInvalid,
    ContextInvalid,
    Denied,
    NotFound,
    TurnsDisabled,
)

from .test_authz_context import member
from .test_config_release import load

pytestmark = pytest.mark.pg_integration
OP = OperatorPrincipal("op-1", "cli-1")


# ---------------------------------------------------------- ObjectStore contract


def _contract(store, tenant="t1") -> None:
    info = store.put(tenant, b"hello ledger", "text/plain")
    assert info.key.startswith(f"{tenant}/objects/") and info.key.endswith(info.sha256)
    assert store.get(tenant, info.key) == b"hello ledger"
    assert store.head(tenant, info.key).byte_size == 12
    with pytest.raises(ObjectStoreError):  # another tenant's prefix is unreachable
        store.get("t2", info.key)


def test_filesystem_store_contract(tmp_path: Path) -> None:
    store = FilesystemObjectStore(tmp_path)
    _contract(store)
    assert store.head("t1", "t1/objects/" + "0" * 64) is None
    with pytest.raises(ObjectStoreError):
        store.get("t1", "t1/../t2/objects/x")


def test_s3_store_uses_sse_kms_in_mumbai() -> None:
    client = boto3.client("s3", region_name="ap-south-1", aws_access_key_id="x", aws_secret_access_key="y")
    store = S3ObjectStore("aven-objects", kms_key_id="arn:aws:kms:ap-south-1:1:key/k", client=client)
    with Stubber(client) as stub:
        stub.add_response("put_object", {}, {
            "Bucket": "aven-objects", "Key": ANY, "Body": b"data", "ContentType": "text/plain",
            "ServerSideEncryption": "aws:kms", "SSEKMSKeyId": "arn:aws:kms:ap-south-1:1:key/k",
            "Metadata": ANY,
        })
        info = store.put("t1", b"data", "text/plain")
        assert info.key.startswith("t1/objects/")
    with pytest.raises(ObjectStoreError):
        S3ObjectStore("b", kms_key_id="k", region="us-east-1", client=client)
    with pytest.raises(ObjectStoreError):
        store.head("t1", "t2/objects/x")


# ------------------------------------------------------------- setup helpers


@pytest.fixture
def indexed(monkeypatch):
    calls: list[tuple[str, str]] = []

    def fake_indexer(kb_key: str, files: list[str], base_dir: str) -> int:
        calls.append((kb_key, base_dir))
        return len(files)

    monkeypatch.setattr(provisioning, "KB_INDEXER", fake_indexer)
    return calls


def _content_ops(object_info, *, version=1, extra=()):
    return [
        {"op": "register_resource", "key": "handbook", "kind": "kb", "title": "Payments handbook",
         "rights_basis": "owned", "rights_attested_by": "person:lead@example.org",
         "provenance": {"source": "programme team"}},
        {"op": "add_resource_version", "resource": "handbook", "version": version,
         "object_key": object_info.key, "content_hash": object_info.sha256, "media_type": "text/markdown"},
        {"op": "register_resource", "key": "lab-sheet", "kind": "document", "title": "Lab sheet",
         "rights_basis": "owned", "rights_attested_by": "person:lead@example.org"},
        {"op": "add_resource_version", "resource": "lab-sheet", "version": 1,
         "external_url": "https://example.org/lab-sheet"},
        {"op": "bind_resource", "resource": "handbook", "version": version,
         "definition": "example-launchpad", "node": "s01"},
        {"op": "bind_resource", "resource": "lab-sheet", "version": 1, "run": "cohort-01", "purpose": "practice"},
        *extra,
    ]


def _ship(runtime, raw, approver_ctx):
    op_ctx = TenantContext(runtime.tenant_id, OP)
    release_id, _ = release_flow.submit(runtime.engine, op_ctx, raw)
    release_flow.decide(runtime.engine, approver_ctx, release_id, approve=True)
    return release_flow.apply(runtime.engine, op_ctx, release_id)


@pytest.fixture
def cohort(inst_runtime, indexed):
    """Programme + cohort with a KB bound to s01 and a document bound to the run;
    an enrolled learner; s01 released, s02 not."""
    owner_id, _ = member(inst_runtime, "owner")
    approver = TenantContext(inst_runtime.tenant_id, PersonPrincipal(owner_id, "s"))
    raw = load("professional_programme_example.yaml")
    info = content.get_store().put(inst_runtime.tenant_id, b"# UPI\nUnified Payments Interface", "text/markdown")
    raw["operations"] += _content_ops(info)
    assert _ship(inst_runtime, raw, approver) == "complete"
    learner_id, learner_membership = member(inst_runtime, "learner")
    sys_ctx = TenantContext(inst_runtime.tenant_id, SystemPrincipal("test"))
    past, future = datetime.now(UTC) - timedelta(days=1), datetime.now(UTC) + timedelta(days=30)
    with unit_of_work(inst_runtime.engine) as conn:
        run = conn.execute(T.run.select()).mappings().one()
        conn.execute(T.run.update().values(status="active"))
        enroll(conn, sys_ctx, run["id"], learner_membership)
        n = T.definition_node
        for key, at in (("s01", past), ("s02", future), ("s03", future)):
            node_id = conn.execute(sa.select(n.c.id).where(n.c.key == key)).scalar_one()
            conn.execute(T.run_schedule.update().where(T.run_schedule.c.node_id == node_id).values(release_at=at))
    learner_ctx = TenantContext(inst_runtime.tenant_id, PersonPrincipal(learner_id, "s"))
    with unit_of_work(inst_runtime.engine) as conn:
        ref = open_institutional_context(conn, learner_ctx, person_id=learner_id,
                                         membership_id=learner_membership, run_id=run["id"])
    return {"run": run, "ref": ref, "learner": learner_ctx, "approver": approver, "info": info}


# ------------------------------------------------------------------- tests


def test_kb_version_is_ingested_under_the_tenant_root(cohort, inst_runtime, indexed) -> None:
    assert indexed == [("handbook-v1", str(content.tenant_kb_root(inst_runtime.tenant_id)))]
    root = content.tenant_kb_root(inst_runtime.tenant_id)
    assert root.is_relative_to(Path(inst_runtime.settings.resolved_storage_root()) / inst_runtime.tenant_id)
    with inst_runtime.engine.connect() as conn:
        statuses = dict(conn.execute(sa.select(T.resource.c.key, T.resource_version.c.processing_status).join(
            T.resource_version, T.resource_version.c.resource_id == T.resource.c.id)).all())
        rights = conn.execute(sa.select(T.resource.c.rights_basis, T.resource.c.rights_attested_by)
                              .where(T.resource.c.key == "handbook")).one()
    assert statuses == {"handbook": "indexed", "lab-sheet": "stored"}
    assert rights == ("owned", "person:lead@example.org")


def test_turn_is_grounded_only_in_bound_material(cohort, inst_runtime) -> None:
    """C7 item 4: only this node's and run's bound KBs; never admin/user/other-tenant ids."""
    material = assemble_turn(inst_runtime.engine, cohort["learner"], cohort["ref"])
    assert material.node["key"] == "s01"
    assert material.node["slot_kinds"] == ["case", "concept", "lab"]
    assert material.knowledge_bases == (f"org:{inst_runtime.tenant_id}:kb:handbook-v1",)
    assert [r["key"] for r in material.references] == ["lab-sheet"]
    shaped = shape_payload({"capability": "chat", "knowledge_bases": ["admin:kb:secret", "user:kb:notes"],
                            "tools": ["web_search"], "partner_id": "p"}, material)
    assert shaped["knowledge_bases"] == list(material.knowledge_bases)
    assert shaped["tools"] == [] and shaped["partner_id"] is None and shaped["enable_web_search"] is False
    assert not any(kb.startswith(("admin:", "user:")) for kb in shaped["knowledge_bases"])


def test_unreleased_node_and_unenrolled_people_are_refused(cohort, inst_runtime) -> None:
    with pytest.raises(Denied) as info:  # C7 item 3
        assemble_turn(inst_runtime.engine, cohort["learner"], cohort["ref"], node_key="s02")
    assert info.value.code == "content.unreleased"
    with pytest.raises(NotFound):
        assemble_turn(inst_runtime.engine, cohort["learner"], cohort["ref"], node_key="not-a-node")
    instructor_id, _ = member(inst_runtime, "instructor")
    instructor_ref = cohort["ref"].__class__(**{**cohort["ref"].__dict__, "person_id": instructor_id})
    with pytest.raises(NotFound):  # no instructs assignment (C7 item 3)
        assemble_turn(inst_runtime.engine, TenantContext(inst_runtime.tenant_id,
                      PersonPrincipal(instructor_id, "s")), instructor_ref)
    personal = cohort["ref"].__class__(**{**cohort["ref"].__dict__, "zone": "personal", "run_id": None})
    with pytest.raises(ContextInvalid):
        assemble_turn(inst_runtime.engine, cohort["learner"], personal)


def test_withdrawn_enrollment_loses_access_on_next_turn(cohort, inst_runtime) -> None:
    with unit_of_work(inst_runtime.engine) as conn:
        conn.execute(T.enrollment.update().values(status="withdrawn"))
    with pytest.raises(NotFound):
        assemble_turn(inst_runtime.engine, cohort["learner"], cohort["ref"])


def test_textbook_swap_new_turns_use_new_version(cohort, inst_runtime) -> None:
    """C7 item 5: v2 bound from now, v1 unbound now; earlier references keep v1."""
    before = assemble_turn(inst_runtime.engine, cohort["learner"], cohort["ref"])
    store = content.get_store()
    v2 = store.put(inst_runtime.tenant_id, b"# UPI v2\nRevised chapter", "text/markdown")
    swap_at = datetime.now(UTC) - timedelta(seconds=1)
    raw = {"schema": "aven.config/v1", "template": "professional-programme@1.0.0", "tenant": "tenant-a",
           "facts": {}, "operations": [
               {"op": "add_resource_version", "resource": "handbook", "version": 2,
                "object_key": v2.key, "content_hash": v2.sha256, "media_type": "text/markdown"},
               {"op": "bind_resource", "resource": "handbook", "version": 2, "definition": "example-launchpad",
                "node": "s01", "effective_from": swap_at.isoformat()},
               {"op": "unbind_resource", "resource": "handbook", "version": 1, "definition": "example-launchpad",
                "node": "s01", "effective_to": swap_at.isoformat()},
           ]}
    assert _ship(inst_runtime, raw, cohort["approver"]) == "complete"
    after = assemble_turn(inst_runtime.engine, cohort["learner"], cohort["ref"])
    tenant = inst_runtime.tenant_id
    assert before.knowledge_bases == (f"org:{tenant}:kb:handbook-v1",)
    assert after.knowledge_bases == (f"org:{tenant}:kb:handbook-v2",)
    assert set(before.resource_versions) != set(after.resource_versions)


def test_object_hash_mismatch_is_refused(inst_runtime, indexed) -> None:
    info = content.get_store().put(inst_runtime.tenant_id, b"real", "text/plain")
    raw = load("professional_programme_example.yaml")
    raw["operations"] += [
        {"op": "register_resource", "key": "doc", "kind": "kb", "title": "Doc", "rights_basis": "owned",
         "rights_attested_by": "person:x@example.org"},
        {"op": "add_resource_version", "resource": "doc", "version": 1,
         "object_key": info.key, "content_hash": "f" * 64},
    ]
    with pytest.raises(ConfigInvalid) as exc:
        release_flow.plan(inst_runtime.engine, TenantContext(inst_runtime.tenant_id, OP), raw)
    assert "object.missing" in {d["code"] for d in exc.value.details}


def test_failed_ingestion_degrades_release_and_resume_recovers(inst_runtime, monkeypatch) -> None:
    attempts: list[str] = []

    def flaky(kb_key, files, base_dir):
        attempts.append(kb_key)
        if len(attempts) == 1:
            raise RuntimeError("embedding provider timeout")
        return 1

    monkeypatch.setattr(provisioning, "KB_INDEXER", flaky)
    owner_id, _ = member(inst_runtime, "owner")
    raw = load("professional_programme_example.yaml")
    raw["operations"] += _content_ops(content.get_store().put(inst_runtime.tenant_id, b"x", "text/markdown"))
    status = _ship(inst_runtime, raw, TenantContext(inst_runtime.tenant_id, PersonPrincipal(owner_id, "s")))
    assert status == "degraded"
    with inst_runtime.engine.connect() as conn:
        release_id = conn.execute(sa.select(T.release.c.id)).scalar_one()
        failed = conn.execute(sa.select(T.resource_version.c.processing_error).where(
            T.resource_version.c.processing_status == "failed")).scalar_one()
    assert "embedding provider timeout" in failed
    assert release_flow.resume(inst_runtime.engine, TenantContext(inst_runtime.tenant_id, OP), release_id) == "complete"
    assert attempts == ["handbook-v1", "handbook-v1"]


def test_institutional_kb_resolution_and_turn_gate(cohort, inst_runtime, two_tenants) -> None:
    """IP-D38 through the policy: bound org KBs resolve read-only; other tenants'
    and unbound ids do not; the turn itself stays disabled until S7."""
    policy = InstitutionalAccessPolicy(cohort["ref"])
    token = current_principal.set(cohort["learner"].principal)
    try:
        tenant = inst_runtime.tenant_id
        resource = policy.resolve_kb(f"org:{tenant}:kb:handbook-v1")
        assert resource.source == "org" and resource.read_only
        assert resource.base_dir == content.tenant_kb_root(tenant)
        for ref in (f"org:{two_tenants['b']}:kb:handbook-v1", f"org:{tenant}:kb:handbook-v9", "user:kb:notes"):
            with pytest.raises(PermissionError):
                policy.resolve_kb(ref)
        with pytest.raises(PermissionError):
            policy.resolve_kb(f"org:{tenant}:kb:handbook-v1", require_write=True)
        with pytest.raises(TurnsDisabled):  # context validated, then the S7 gate
            policy.apply_turn_policy({"capability": "chat"})
        with pytest.raises(Denied):  # validation runs before the gate
            policy.apply_turn_policy({"capability": "chat", "institution_node": "s02"})
    finally:
        current_principal.reset(token)
