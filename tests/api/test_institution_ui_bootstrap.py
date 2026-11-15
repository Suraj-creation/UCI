"""Institution sign-in must bootstrap public UI without a personal identity."""

from collections import Counter
from contextvars import ContextVar

from fastapi import FastAPI
from fastapi.testclient import TestClient

from deeptutor.api.routers import settings
from deeptutor.multi_user import context, missing_user
from deeptutor.runtime import deployment_profile


def test_public_institution_ui_does_not_attempt_personal_fallback(monkeypatch):
    monkeypatch.setattr(
        deployment_profile, "current_deployment_profile",
        lambda: deployment_profile.DeploymentProfile("institutional"),
    )
    monkeypatch.setattr(context, "_current_user", ContextVar("anonymous", default=None))
    monkeypatch.setattr(missing_user, "_fail_closed", True)
    monkeypatch.setattr(missing_user, "_counts", Counter())
    app = FastAPI()
    app.include_router(settings.public_router, prefix="/api/settings")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/settings/ui")

    assert response.status_code == 200
    assert response.json() == {"theme": "snow", "language": "en", "response_language": "en"}
    assert missing_user.context_fallback_total() == 0
