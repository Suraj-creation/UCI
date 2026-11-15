"""The real ``deeptutor.api.main`` app starts in the institutional profile with
its whole lifespan running under fail-closed context (A2, I2), refuses the
personal auth surfaces, and reports a zero fallback count.

Runs in a subprocess with its own ``DEEPTUTOR_HOME``, so the profile switch
and the process-global fail-closed flag never leak into other tests.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from deeptutor.institution.context import OperatorPrincipal
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.org import create_organization

from .conftest import JWT_SECRET, PUBLIC_URL, as_sqlalchemy_url

pytestmark = pytest.mark.pg_integration
REPO = Path(__file__).resolve().parents[2]

SCRIPT = r"""
import json, sys
from fastapi.testclient import TestClient
import deeptutor.api.main as main
from deeptutor.multi_user.missing_user import context_fallback_total, is_fail_closed

with TestClient(main.app, base_url="https://testserver") as client:
    out = {
        "fail_closed": is_fail_closed(),
        "health": client.get("/api/inst/health").json(),
        "personal_login": client.post("/api/auth/login", json={}, headers={"Origin": sys.argv[1]}).status_code,
        "personal_route_anonymous": client.get("/api/sessions").status_code,
        "fallbacks_after_requests": context_fallback_total(),
        "institution_loaded": "deeptutor.institution" in sys.modules,
    }
print("RESULT " + json.dumps(out))
"""


@pytest.mark.parametrize("workers", [1, 2])
def test_real_app_boots_fail_closed(migrated_db, tmp_path: Path, workers: int) -> None:
    urls, engine = migrated_db
    with unit_of_work(engine) as conn:
        create_organization(conn, OperatorPrincipal("op", "cli"), key="fintech-school",
                            display_name="Fintech School", category="training_provider")
    settings_dir = tmp_path / "data" / "user" / "settings"
    settings_dir.mkdir(parents=True)
    (settings_dir / "deployment.json").write_text(json.dumps({
        "profile": "institutional",
        "tenant_key": "fintech-school",
        "database_settings_ref": "env:AVEN_DATABASE_URL",
        "jwt_secret_ref": "env:AVEN_JWT_SECRET",
        "public_base_url": PUBLIC_URL,
        "mail": {"provider": "ses", "from_address": "no-reply@notify.aven.example"},
    }), encoding="utf-8")
    (settings_dir / "main.yaml").write_text("system:\n  language: en\nlogging:\n  level: WARNING\n", encoding="utf-8")
    (settings_dir / "system.json").write_text(json.dumps({"backend_workers": workers}), encoding="utf-8")
    env = {
        **os.environ,
        "DEEPTUTOR_HOME": str(tmp_path),
        "PYTHONPATH": str(REPO),
        "AVEN_DATABASE_URL": as_sqlalchemy_url(urls["app"]),
        "AVEN_JWT_SECRET": JWT_SECRET,
        "AWS_DEFAULT_REGION": "ap-south-1",
    }
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT, PUBLIC_URL], cwd=REPO, env=env,
        capture_output=True, text=True, timeout=600,
    )
    if workers != 1:
        assert result.returncode != 0
        assert "single API worker" in result.stderr
        return
    lines = [line for line in result.stdout.splitlines() if line.startswith("RESULT ")]
    assert result.returncode == 0 and lines, result.stderr[-4000:]
    out = json.loads(lines[-1].removeprefix("RESULT "))
    assert out["fail_closed"] is True
    assert out["institution_loaded"] is True
    assert out["health"]["status"] == "ok", out["health"]
    assert out["personal_login"] == 404  # users.json login does not exist here
    assert out["personal_route_anonymous"] == 401  # fail closed, never local admin
    assert out["fallbacks_after_requests"] == 0
    # The admin data root was never created by the institutional process (I2).
    assert not (tmp_path / "data" / "user" / "workspace").exists()
