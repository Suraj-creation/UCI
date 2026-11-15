"""Explicit deployment defaults grant personal chat without elevating Persons."""

from __future__ import annotations

from dataclasses import replace
import json

from fastapi import WebSocket
import pytest

from deeptutor.institution.context import ContextRef, PersonPrincipal, institution_context
from deeptutor.institution.errors import InstitutionConfigError
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.settings import InstitutionalSettings

from .conftest import institutional_profile

SELECTION = {"profile_id": "demo-llm", "model_id": "demo-chat"}


def test_personal_chat_default_is_denied_when_not_explicitly_configured():
    settings = InstitutionalSettings.from_profile(institutional_profile())
    assert settings.personal_chat_models == ()


def test_personal_chat_defaults_accept_only_logical_model_selections():
    settings = InstitutionalSettings.from_profile(
        institutional_profile(personal_chat_models=[SELECTION])
    )
    assert settings.personal_chat_models[0].profile_id == "demo-llm"
    assert settings.personal_chat_models[0].model_id == "demo-chat"


@pytest.mark.parametrize(
    "raw",
    [
        {},
        "all",
        ["demo-chat"],
        [{"profile_id": "demo-llm"}],
        [{**SELECTION, "api_key": "test-secret-must-not-be-echoed"}],
        [{**SELECTION, "model_id": "../model"}],
        [SELECTION, SELECTION],
    ],
)
def test_invalid_personal_chat_policy_is_rejected_without_echoing_values(raw):
    with pytest.raises(InstitutionConfigError) as error:
        InstitutionalSettings.from_profile(institutional_profile(personal_chat_models=raw))
    assert "test-secret-must-not-be-echoed" not in str(error.value)


def test_model_status_exposes_counts_without_provider_credentials():
    from deeptutor.institution.personal_models import personal_chat_model_status

    settings = InstitutionalSettings.from_profile(
        institutional_profile(personal_chat_models=[SELECTION])
    )
    catalog = {
        "services": {
            "llm": {
                "profiles": [
                    {
                        "id": "demo-llm",
                        "binding": "openai",
                        "api_key": "private-test-key",
                        "base_url": "https://private-test-provider.example/v1",
                        "models": [{"id": "demo-chat", "model": "gpt-test"}],
                    }
                ]
            }
        }
    }
    status = personal_chat_model_status(settings, catalog)
    assert status == {
        "configured": True,
        "available": True,
        "configured_model_count": 1,
        "available_model_count": 1,
    }
    assert "private-test" not in json.dumps(status)


@pytest.fixture
def personal_policy(inst_runtime, monkeypatch, tmp_path):
    from deeptutor.multi_user import grants, paths
    from deeptutor.services.config.model_catalog import ModelCatalogService

    monkeypatch.setattr(paths, "ADMIN_WORKSPACE_ROOT", tmp_path / "data")
    monkeypatch.setattr(paths, "SYSTEM_ROOT", tmp_path / "data/system")
    monkeypatch.setattr(paths, "_path_services", {})
    monkeypatch.setattr(grants, "GRANTS_DIR", tmp_path / "data/system/grants")
    configured = InstitutionalSettings.from_profile(
        institutional_profile(personal_chat_models=[SELECTION])
    )
    inst_runtime.settings = replace(
        inst_runtime.settings, personal_chat_models=configured.personal_chat_models
    )
    service = ModelCatalogService(
        paths.deployment_settings_paths().get_settings_file("model_catalog")
    )
    service.save(
        {
            "services": {
                "llm": {
                    "active_profile_id": "demo-llm",
                    "active_model_id": "demo-chat",
                    "profiles": [
                        {
                            "id": "demo-llm",
                            "name": "Demo provider",
                            "binding": "openai",
                            "api_key": "test-only-deployment-secret",
                            "base_url": "https://provider.example/v1",
                            "models": [
                                {"id": "demo-chat", "name": "Demo chat", "model": "gpt-test"}
                            ],
                        }
                    ],
                }
            }
        }
    )
    return inst_runtime, service


def _person(runtime, role="learner"):
    from deeptutor.institution.identity.pg import PersonRepository

    from .test_authz_context import member

    person_id, membership_id = member(runtime, role)
    with runtime.engine.connect() as conn:
        person = PersonRepository(conn).get(person_id)
    auth = AuthenticatedPerson(PersonPrincipal(person_id, "authenticated-session"), person)
    ref = ContextRef("personal-ref", runtime.tenant_id, person_id, "personal")
    return auth, ref, membership_id


@pytest.mark.pg_integration
def test_first_personal_request_gets_shareable_model_and_keeps_user_role(personal_policy):
    from deeptutor.api.institution_deps import _install_person_user
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants, model_access
    from deeptutor.multi_user.context import get_current_user, reset_current_user
    from deeptutor.multi_user.missing_user import context_fallback_total
    from deeptutor.services.session.turns.model_selection import resolve_turn_model_selection

    runtime, _ = personal_policy
    auth, ref, _ = _person(runtime)
    with institution_context(auth.principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is True
        token = _install_person_user(auth)
        try:
            assert get_current_user().role == "user"
            assert get_current_user().scope.kind == "user"
            assert model_access.has_capability_access("llm")
            assert resolve_turn_model_selection(None) == SELECTION
            options = model_access.allowed_llm_options()["options"]
            assert [(item["profile_id"], item["model_id"]) for item in options] == [
                ("demo-llm", "demo-chat")
            ]
            assert "test-only-deployment-secret" not in json.dumps(options)
            assert "provider.example" not in json.dumps(options)
            grant = grants.load_grant(auth.principal.person_id)
            assert grant["models"]["llm"] == [
                {"profile_id": "demo-llm", "model_ids": ["demo-chat"]}
            ]
            assert "test-only-deployment-secret" not in json.dumps(grant)
            assert context_fallback_total() == 0
        finally:
            reset_current_user(token)


@pytest.mark.pg_integration
def test_existing_empty_grant_is_an_explicit_revocation(personal_policy):
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    runtime, _ = personal_policy
    auth, ref, _ = _person(runtime)
    path = grants.grant_path(auth.principal.person_id)
    original = json.dumps(grants.empty_grant(auth.principal.person_id))
    path.write_text(original, encoding="utf-8")
    with institution_context(auth.principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is False
    assert path.read_text(encoding="utf-8") == original


@pytest.mark.pg_integration
@pytest.mark.parametrize("status", ["invited", "ended", "suspended"])
def test_default_requires_active_membership_in_this_tenant(personal_policy, status):
    from deeptutor.institution.context import TenantContext
    from deeptutor.institution.identity.pg import MembershipRepository
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    runtime, _ = personal_policy
    auth, ref, membership_id = _person(runtime)
    with runtime.engine.begin() as conn:
        MembershipRepository(conn).set_status(
            TenantContext(runtime.tenant_id, auth.principal), membership_id, status
        )
    with institution_context(auth.principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is False
    assert not grants.grant_path(auth.principal.person_id).exists()


@pytest.mark.pg_integration
def test_default_never_grants_in_institutional_or_other_person_context(personal_policy):
    from deeptutor.institution.errors import ContextInvalid
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    runtime, _ = personal_policy
    auth, ref, membership_id = _person(runtime)
    with institution_context(
        auth.principal, replace(ref, zone="institutional", membership_id=membership_id)
    ):
        assert ensure_personal_chat_models(auth, runtime) is False
    with institution_context(auth.principal, replace(ref, person_id="somebody-else")):
        with pytest.raises(ContextInvalid):
            ensure_personal_chat_models(auth, runtime)
    with institution_context(auth.principal, replace(ref, tenant_id="another-tenant")):
        with pytest.raises(ContextInvalid):
            ensure_personal_chat_models(auth, runtime)
    assert not grants.grant_path(auth.principal.person_id).exists()


@pytest.mark.pg_integration
@pytest.mark.parametrize("binding", ["openai_codex", "codebuddy", "github_copilot"])
def test_default_never_shares_individual_subscription_credentials(personal_policy, binding):
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    runtime, service = personal_policy
    auth, ref, _ = _person(runtime)
    catalog = service.load()
    catalog["services"]["llm"]["profiles"][0]["binding"] = binding
    service.save(catalog)
    with institution_context(auth.principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is False
    assert not grants.grant_path(auth.principal.person_id).exists()


@pytest.mark.pg_integration
def test_removed_model_does_not_create_a_grant_that_blocks_later_configuration(personal_policy):
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    runtime, service = personal_policy
    auth, ref, _ = _person(runtime)
    original = service.load()
    service.save({"services": {"llm": {"profiles": []}}})
    with institution_context(auth.principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is False
        assert not grants.grant_path(auth.principal.person_id).exists()
        service.save(original)
        assert ensure_personal_chat_models(auth, runtime) is True


@pytest.mark.pg_integration
def test_no_personal_grant_is_initialized_when_policy_is_absent(personal_policy):
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    runtime, _ = personal_policy
    runtime.settings = replace(runtime.settings, personal_chat_models=())
    auth, ref, _ = _person(runtime)
    with institution_context(auth.principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is False
    assert not grants.grant_path(auth.principal.person_id).exists()


@pytest.mark.pg_integration
def test_active_membership_in_another_tenant_does_not_receive_default(personal_policy, two_tenants):
    from deeptutor.institution.context import TenantContext
    from deeptutor.institution.identity.pg import MembershipRepository, PersonRepository
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user import grants

    from .test_identity import make_person

    runtime, _ = personal_policy
    person_id = make_person(runtime)
    principal = PersonPrincipal(person_id, "authenticated-session")
    with runtime.engine.begin() as conn:
        ctx = TenantContext(two_tenants["b"], principal)
        repo = MembershipRepository(conn)
        repo.set_status(ctx, repo.create(ctx, person_id, "learner"), "active")
        auth = AuthenticatedPerson(principal, PersonRepository(conn).get(person_id))
    ref = ContextRef("personal-ref", runtime.tenant_id, person_id, "personal")
    with institution_context(principal, ref):
        assert ensure_personal_chat_models(auth, runtime) is False
    assert not grants.grant_path(person_id).exists()


@pytest.fixture
def model_client(personal_policy):
    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    from deeptutor.api.institution_setup import configure_app
    from deeptutor.api.routers.auth import (
        install_external_authenticator,
        require_auth,
        ws_auth_failed,
        ws_require_auth,
    )
    from deeptutor.multi_user.context import get_current_user, reset_current_user
    from deeptutor.multi_user.model_access import allowed_llm_options

    app = FastAPI()
    configure_app(app)

    @app.get("/api/personal/models", dependencies=[Depends(require_auth)])
    async def models():
        return {"role": get_current_user().role, **allowed_llm_options()}

    @app.websocket("/ws/models")
    async def ws_models(ws: WebSocket):
        token = await ws_require_auth(ws)
        if token is ws_auth_failed:
            return
        try:
            await ws.accept()
            await ws.send_json({"role": get_current_user().role, **allowed_llm_options()})
            await ws.close()
        finally:
            reset_current_user(token)

    try:
        with TestClient(app, base_url="https://testserver") as client:
            yield client
    finally:
        install_external_authenticator(None, None)


@pytest.mark.pg_integration
@pytest.mark.parametrize("transport", ["http", "websocket"])
def test_personal_auth_provisions_model_after_new_student_claims_invitation(
    personal_policy,
    model_client,
    transport,
):
    from deeptutor.institution.context import TenantContext
    from deeptutor.institution.db import unit_of_work
    from deeptutor.institution.invites import create_invite
    from deeptutor.multi_user import grants

    from .conftest import PUBLIC_URL, deliver
    from .test_identity import PASSWORD

    runtime, _ = personal_policy
    with unit_of_work(runtime.engine) as conn:
        _, outbound = create_invite(
            conn,
            TenantContext(runtime.tenant_id, PersonPrincipal("inviter", "session")),
            email="new-student@example.org",
            role_key="learner",
        )
    (token,) = deliver(runtime, [outbound])
    claimed = runtime.invites.claim(token, ip="10.0.0.1", password=PASSWORD)
    grant_path = grants.grant_path(claimed["person_id"])
    assert not grant_path.exists()
    login = model_client.post(
        "/api/inst/auth/login",
        headers={"Origin": PUBLIC_URL},
        json={"email": "new-student@example.org", "password": PASSWORD},
    )
    assert login.status_code == 204
    if transport == "http":
        response = model_client.get("/api/personal/models")
        assert response.status_code == 200
        body = response.json()
    else:
        headers = {"Origin": PUBLIC_URL, "cookie": f"aven_at={model_client.cookies.get('aven_at')}"}
        with model_client.websocket_connect("/ws/models", headers=headers) as ws:
            body = ws.receive_json()
    assert body["role"] == "user"
    assert [(option["profile_id"], option["model_id"]) for option in body["options"]] == [
        ("demo-llm", "demo-chat")
    ]
    assert grant_path.exists()
    assert "test-only-deployment-secret" not in json.dumps(body)
