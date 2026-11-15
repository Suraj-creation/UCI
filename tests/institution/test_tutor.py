"""S7 cohort tutor (sub-draft E §E3–§E5, §E9–§E12, §E16), real PostgreSQL, stubbed model."""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime, timedelta
import json

import pytest
import sqlalchemy as sa

from deeptutor.institution import tutor, usage
from deeptutor.institution.context import SystemPrincipal, TenantContext
from deeptutor.institution.conversations import store as conversation_store
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.education import enroll
from deeptutor.institution.ids import new_id

from .conftest import PUBLIC_URL
from .test_api_s4 import ORIGIN, client, login  # noqa: F401  (fixture)
from .test_authz_context import assign, member
from .test_roster import run_id, setup_programme

pytestmark = pytest.mark.pg_integration

QUOTAS = {"learner_daily_tokens": 100_000, "org_monthly_cost": 50.0, "concurrent_turns": 4}


class StubClient:
    calls: list[list[dict]] = []
    seen_user: list[object] = []

    def __init__(self, route) -> None:
        self.route = route

    def stream(self, messages):
        from deeptutor.multi_user.context import get_current_user

        StubClient.calls.append(messages)
        try:  # the turn must run with no personal user installed (E3)
            StubClient.seen_user.append(get_current_user())
        except Exception as exc:
            StubClient.seen_user.append(type(exc).__name__)
        yield "Hello, "
        yield "learner."
        yield tutor.StreamResult("Hello, learner.", 120, 30)


@pytest.fixture
def tutor_env(client, inst_runtime, monkeypatch):  # noqa: F811
    rt = inst_runtime
    StubClient.calls, StubClient.seen_user = [], []
    monkeypatch.setattr(tutor, "CLIENT_FACTORY", [StubClient])
    monkeypatch.setattr(tutor, "RETRIEVER", [lambda tenant, keys, query: [{"kb": keys[0], "text": "UPI moves money instantly."}]])
    monkeypatch.setattr(tutor, "MEMORY_READER", [lambda person, email: "Prefers worked examples."])
    rt.settings = dataclasses.replace(rt.settings, institutional_turns_enabled=True)
    setup_programme(rt)
    _, learner = member(rt, "learner")
    run = run_id(rt, "cohort-01")
    past = datetime.now(UTC) - timedelta(days=1)
    sys_ctx = TenantContext(rt.tenant_id, SystemPrincipal("test"))
    with unit_of_work(rt.engine) as conn:
        enroll(conn, sys_ctx, run, learner)
        s01 = conn.execute(sa.select(T.definition_node.c.id).where(T.definition_node.c.key == "s01")).scalar_one()
        conn.execute(T.run_schedule.update().where(T.run_schedule.c.node_id == s01, T.run_schedule.c.run_id == run)
                     .values(release_at=past))
        resource_id, version_id = new_id(), new_id()
        conn.execute(T.resource.insert().values(id=resource_id, tenant_id=rt.tenant_id, key="notes", kind="kb",
                                                title="Session notes", rights_basis="owned", rights_attested_by="t",
                                                rights_attested_at=past))
        conn.execute(T.resource_version.insert().values(id=version_id, tenant_id=rt.tenant_id, resource_id=resource_id,
                                                        version=1, object_key="k", content_hash="h",
                                                        processing_status="indexed"))
        conn.execute(T.resource_binding.insert().values(id=new_id(), tenant_id=rt.tenant_id,
                                                        resource_version_id=version_id, target_type="run",
                                                        target_id=run, effective_from=past))
        from deeptutor.institution.tutor_readiness import approval_value
        conn.execute(T.readiness_fact.insert().values(id=new_id(), tenant_id=rt.tenant_id,
                                                      fact_key="llm_routes_approved", value=approval_value(rt.settings, "person:owner"),
                                                      stated_by="person:owner", stated_at=past))
        set_policy(conn, rt.tenant_id, quotas=QUOTAS)
    return {"rt": rt, "learner": learner, "run": run}


def set_policy(conn, tenant_id: str, **values) -> None:
    org = T.organization
    settings = conn.execute(sa.select(org.c.settings).where(org.c.id == tenant_id)).scalar_one() or {}
    policy = {**(settings.get("policy") or {}), **values}
    conn.execute(org.update().where(org.c.id == tenant_id).values(settings={**settings, "policy": policy}))


def open_cohort(client, env) -> str:  # noqa: F811
    login(client, "learner@example.org")
    response = client.post("/api/inst/contexts", json={"membership_id": env["learner"], "run_id": env["run"]},
                           headers=ORIGIN)
    assert response.status_code == 200, response.text
    return response.json()["context_ref_id"]


def ask(client, context_id: str, content: str = "What is UPI?", **extra):  # noqa: F811
    return client.post("/api/inst/tutor/turns", json={"content": content, **extra},
                       headers={**ORIGIN, "X-AVEN-Context": context_id})


def events(response) -> list[tuple[str, dict]]:
    out = []
    for block in response.text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        out.append((lines["event"], json.loads(lines["data"])))
    return out


def test_turn_streams_stores_in_postgres_and_records_usage(client, tutor_env, tmp_path) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    response = ask(client, ctx_id, llm_selection={"model": "learner-own"}, tools=["web_fetch"])
    assert response.status_code == 200, response.text
    assert "no-transform" in response.headers["cache-control"]  # Prevent dev/proxy gzip buffering SSE.
    got = events(response)
    assert [e for e, _ in got] == ["session", "delta", "delta", "done"]
    session_id = got[0][1]["session_id"]
    # sealed: no personal user during the call (E3); pinned route (E9)
    assert StubClient.seen_user == ["MissingContextError"]
    prompt = StubClient.calls[0]
    system = prompt[0]["content"]
    assert "UPI moves money instantly." in system and "learner@example.org" not in json.dumps(prompt)
    assert "Asha" not in json.dumps(prompt)  # the Person's display name never enters a prompt (IP-D28)
    with rt.engine.connect() as conn:
        messages = conn.execute(sa.select(T.inst_message.c.role, T.inst_message.c.content)
                                .order_by(T.inst_message.c.id)).all()
        used = conn.execute(sa.select(T.llm_usage.c.purpose, T.llm_usage.c.route_id, T.llm_usage.c.estimated_cost)
                            .order_by(T.llm_usage.c.at)).all()
        turn = conn.execute(sa.select(T.inst_turn.c.status)).scalar_one()
    assert [m.role for m in messages] == ["user", "assistant"] and messages[1].content == "Hello, learner."
    assert [u.purpose for u in used] == ["embedding", "chat"] and used[1].route_id == "chat-stub"
    assert float(used[1].estimated_cost) == pytest.approx(120 / 1e6 + 30 / 1e6 * 2)
    assert turn == "completed"
    # history comes back through the conversation routes, scoped to this context
    listed = client.get("/api/inst/conversations", headers={"X-AVEN-Context": ctx_id}).json()
    assert [s["id"] for s in listed] == [session_id] and listed[0]["title"] == "What is UPI?"
    second = ask(client, ctx_id, "And NEFT?", session_id=session_id)
    assert [e for e, _ in events(second)][-1] == "done"
    assert [m["role"] for m in StubClient.calls[1][1:]] == ["user", "assistant", "user"]
    # the Person's personal tree was never written (E16-1)
    personal = tmp_path / "personal-users"
    assert not personal.exists() or not any(p.is_file() for p in personal.rglob("*"))


@pytest.mark.parametrize("missing", ["switch", "fact", "quotas", "route"])
def test_each_gate_condition_refuses_alone(client, tutor_env, missing) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    if missing == "switch":
        rt.settings = dataclasses.replace(rt.settings, institutional_turns_enabled=False)
    elif missing == "route":
        rt.settings = dataclasses.replace(rt.settings, llm_routes=tuple(
            r for r in rt.settings.llm_routes if r.purpose != "chat"))
    with unit_of_work(rt.engine) as conn:
        if missing == "fact":
            conn.execute(T.readiness_fact.delete().where(T.readiness_fact.c.fact_key == "llm_routes_approved"))
        if missing == "quotas":
            set_policy(conn, rt.tenant_id, quotas={"learner_daily_tokens": 10})
    response = ask(client, open_cohort(client, tutor_env))
    expected = {"switch": "institution.turns_disabled", "fact": "llm.route_unapproved",
                "quotas": "quota.unconfigured", "route": "llm.route_unapproved"}[missing]
    assert response.json()["error"]["code"] == expected
    assert StubClient.calls == []
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(T.llm_usage)).scalar_one() == 0


def test_daily_quota_refuses_the_next_turn(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    with unit_of_work(rt.engine) as conn:
        set_policy(conn, rt.tenant_id, quotas={**QUOTAS, "learner_daily_tokens": 100})
    ctx_id = open_cohort(client, tutor_env)
    assert [e for e, _ in events(ask(client, ctx_id))][-1] == "done"
    refused = ask(client, ctx_id)
    assert refused.status_code == 429 and refused.json()["error"]["code"] == "quota.exceeded"


def test_usage_sink_failure_pauses_further_calls(client, tutor_env, monkeypatch) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    usage.ledger(rt.tenant_id).unrecorded = True
    response = ask(client, open_cohort(client, tutor_env))
    assert response.status_code == 503 and response.json()["error"]["code"] == "store.unavailable"


def test_memory_opt_in_reads_without_storing(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    ask(client, ctx_id)
    assert "Prefers worked examples." not in StubClient.calls[-1][0]["content"]  # off by default
    assert client.put(f"/api/inst/memberships/{tutor_env['learner']}/personal-memory", json={"enabled": True},
                      headers=ORIGIN).status_code == 204
    ask(client, ctx_id)
    assert "Prefers worked examples." in StubClient.calls[-1][0]["content"]
    with rt.engine.connect() as conn:
        stored = " ".join(conn.execute(sa.select(T.inst_message.c.content)).scalars())
        events_text = json.dumps(conn.execute(sa.select(T.inst_turn_event.c.event)).scalars().all())
    assert "Prefers worked examples." not in stored + events_text


def test_unreleased_session_and_foreign_session_are_refused(client, tutor_env) -> None:  # noqa: F811
    ctx_id = open_cohort(client, tutor_env)
    assert ask(client, ctx_id, node_key="s03").json()["error"]["code"] == "content.unreleased"
    assert ask(client, ctx_id, session_id="0" * 26).status_code == 404
    rt = tutor_env["rt"]
    member(rt, "learner", email="other@example.org")
    session_id = events(ask(client, ctx_id))[0][1]["session_id"]
    login(client, "other@example.org")
    assert client.get(f"/api/inst/conversations/{session_id}", headers={"X-AVEN-Context": ctx_id}).status_code == 403


def test_personal_ws_refuses_institutional_context_and_sqlite_is_guarded(client, tutor_env) -> None:  # noqa: F811
    from deeptutor.institution.context import current_context
    from deeptutor.institution.contexts import resolve_context
    from deeptutor.multi_user.missing_user import MissingContextError
    from deeptutor.services.session import get_session_store
    from deeptutor.services.session.sqlite_store import get_sqlite_session_store

    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    with rt.engine.connect() as conn:
        person = conn.execute(sa.select(T.context_ref.c.person_id).where(T.context_ref.c.id == ctx_id)).scalar_one()
        ref = resolve_context(conn, TenantContext(rt.tenant_id, SystemPrincipal("t")), person_id=person,
                              context_ref_id=ctx_id)
    from deeptutor.institution.context import PersonPrincipal, current_principal

    token_c, token_p = current_context.set(ref), current_principal.set(PersonPrincipal(person, "s"))
    try:
        store = get_session_store()
        assert isinstance(store, conversation_store.PgConversationStore)
        assert store.store_scope.backend == "pg" and ctx_id in store.store_scope.resource
        with pytest.raises(MissingContextError):
            get_sqlite_session_store()
    finally:
        current_context.reset(token_c)
        current_principal.reset(token_p)
    with pytest.raises(MissingContextError):
        get_session_store()  # no context at all: refused, never a default store


def test_interrupted_turn_is_failed_at_startup(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    events(ask(client, ctx_id))
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.inst_turn.update().values(status="running", finished_at=None))
    assert conversation_store.recover_interrupted_turns(rt.engine, rt.tenant_id) == 1
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(T.inst_turn.c.failure_code)).scalar_one() == "worker_lost"


def test_instructor_previews_tutor_but_cannot_submit(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    _, instructor = member(rt, "instructor")
    assign(rt, instructor, tutor_env["run"])
    login(client, "instructor@example.org")
    ctx = client.post("/api/inst/contexts", json={"membership_id": instructor, "run_id": tutor_env["run"]},
                      headers=ORIGIN).json()["context_ref_id"]
    assert [e for e, _ in events(ask(client, ctx))][-1] == "done"
    refused = client.post("/api/inst/runs/cohort-01/nodes/s01/slots/s01-lab/submissions", json={"text": "x"},
                          headers={**ORIGIN, "X-AVEN-Context": ctx})
    assert refused.status_code in {403, 404}
    assert PUBLIC_URL  # imported for ORIGIN parity
