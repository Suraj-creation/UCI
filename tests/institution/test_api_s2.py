"""HTTP contract for S2 (G §5.4, §5.6, §1.3): cookie attributes, CSRF origin
check, refused personal surfaces, error envelope, and the auth/invite routes."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.institution_setup import configure_app

from .conftest import PUBLIC_URL, deliver
from .test_identity import PASSWORD, make_person
from .test_invites import _invite

pytestmark = pytest.mark.pg_integration
ORIGIN = {"Origin": PUBLIC_URL}


@pytest.fixture
def client(inst_runtime):
    from deeptutor.api.routers.auth import install_external_authenticator

    app = FastAPI()
    configure_app(app)
    try:
        with TestClient(app, base_url="https://testserver") as c:
            yield c
    finally:
        install_external_authenticator(None, None)  # process-global hook: never leak


def _set_cookie_headers(response) -> dict[str, str]:
    return {h.split("=", 1)[0]: h for h in response.headers.get_list("set-cookie")}


def test_login_sets_hardened_cookies(client, inst_runtime) -> None:
    make_person(inst_runtime)
    response = client.post("/api/inst/auth/login", json={"email": "learner@example.org", "password": PASSWORD}, headers=ORIGIN)
    assert response.status_code == 204
    cookies = _set_cookie_headers(response)
    access, refresh = cookies["aven_at"].lower(), cookies["aven_rt"].lower()
    for header in (access, refresh):
        assert "httponly" in header and "samesite=lax" in header and "secure" in header
        assert "domain=" not in header  # host-only
    assert "path=/;" in access or access.endswith("path=/")
    assert "path=/api/inst/auth/refresh" in refresh
    me = client.get("/api/inst/me")
    assert me.status_code == 200 and me.json()["person"]["email"] == "learner@example.org"


@pytest.mark.parametrize(
    "headers",
    [{}, {"Origin": "https://evil.example"}, {"Referer": "https://evil.example/x"}, {"Origin": "null"}],
)
def test_state_changing_requests_need_same_origin(client, inst_runtime, headers) -> None:
    make_person(inst_runtime)
    response = client.post(
        "/api/inst/auth/login", json={"email": "learner@example.org", "password": PASSWORD}, headers=headers
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf.origin_mismatch"


def test_referer_fallback_is_accepted(client, inst_runtime) -> None:
    make_person(inst_runtime)
    response = client.post(
        "/api/inst/auth/login", json={"email": "learner@example.org", "password": PASSWORD},
        headers={"Referer": f"{PUBLIC_URL}/institution/login"},
    )
    assert response.status_code == 204


@pytest.mark.parametrize("path", ["/api/auth/login", "/api/auth/users", "/api/multi-user/grants/x"])
def test_personal_auth_and_admin_surfaces_are_refused(client, path) -> None:
    assert client.get(path).status_code == 404
    assert client.post(path, json={}, headers=ORIGIN).status_code == 404


def test_error_envelope_and_auth_required(client) -> None:
    response = client.get("/api/inst/me")
    assert response.status_code == 401
    body = response.json()["error"]
    assert body["code"] == "auth.required" and body["request_id"]


def test_refresh_rotation_over_http_and_logout(client, inst_runtime) -> None:
    make_person(inst_runtime)
    client.post("/api/inst/auth/login", json={"email": "learner@example.org", "password": PASSWORD}, headers=ORIGIN)
    old_refresh = client.cookies.get("aven_rt")
    assert client.post("/api/inst/auth/refresh", headers=ORIGIN).status_code == 204
    assert client.cookies.get("aven_rt") != old_refresh
    assert client.post("/api/inst/auth/logout", headers=ORIGIN).status_code == 204
    assert client.get("/api/inst/me").status_code == 401


def test_reset_request_is_always_204(client, inst_runtime) -> None:
    make_person(inst_runtime)
    for email in ("learner@example.org", "ghost@example.org", "not-an-email"):
        assert client.post("/api/inst/auth/reset/request", json={"email": email}, headers=ORIGIN).status_code == 204


def test_invite_preview_and_claim_over_http(client, inst_runtime) -> None:
    _, token = _invite(inst_runtime, "http@example.org")
    preview = client.post("/api/inst/invites/preview", json={"token": token}, headers=ORIGIN)
    assert preview.status_code == 200 and preview.json()["email"] == "h***@example.org"
    claim = client.post("/api/inst/invites/claim", json={"token": token, "password": PASSWORD}, headers=ORIGIN)
    assert claim.status_code == 204
    again = client.post("/api/inst/invites/claim", json={"token": token, "password": PASSWORD}, headers=ORIGIN)
    assert again.status_code == 400 and again.json()["error"]["code"] == "token.invalid"


def test_health_reports_ok(client) -> None:
    body = client.get("/api/inst/health").json()
    assert body["status"] == "ok" and body["schema_head"] is True and body["context_fallback_total"] == 0


def test_mail_events_rejects_unsigned_message(client) -> None:
    response = client.post("/api/inst/mail/events", content=b'{"Type": "Notification"}')
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "sns.signature_invalid"
