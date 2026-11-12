"""Deployment profile switch and institutional settings validation (A2)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from deeptutor.institution.errors import InstitutionConfigError
from deeptutor.institution.settings import InstitutionalSettings, resolve_ref
from deeptutor.runtime.deployment_profile import (
    DeploymentProfile,
    DeploymentProfileError,
    load_deployment_profile,
)


def _write(tmp_path: Path, payload) -> Path:
    path = tmp_path / "deployment.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_missing_file_means_personal(tmp_path: Path) -> None:
    assert load_deployment_profile(tmp_path / "absent.json").profile == "personal"


def test_unknown_profile_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(DeploymentProfileError):
        load_deployment_profile(_write(tmp_path, {"profile": "shared"}))


def _good(**overrides):
    base = {
        "profile": "institutional",
        "tenant_key": "fintech-school",
        "database_settings_ref": "env:AVEN_TEST_DB_URL",
        "public_base_url": "https://aven.example.org",
        "mail": {"provider": "ses", "from_address": "no-reply@notify.aven.example"},
    }
    base.update(overrides)
    return DeploymentProfile("institutional", base)


def test_institutional_settings_resolve_env_reference(monkeypatch) -> None:
    monkeypatch.setenv("AVEN_TEST_DB_URL", "postgresql://u:p@db:5432/aven")
    settings = InstitutionalSettings.from_profile(_good())
    assert settings.database_url() == "postgresql+psycopg://u:p@db:5432/aven"
    assert settings.public_origin == "https://aven.example.org"
    assert settings.cookie_secure is True


def test_file_reference(tmp_path: Path) -> None:
    secret = tmp_path / "db.json"
    secret.write_text(json.dumps({"url": "postgresql://x@y/z"}), encoding="utf-8")
    settings = InstitutionalSettings.from_profile(
        _good(database_settings_ref=f"file:{secret.resolve()}")
    )
    assert settings.database_url().startswith("postgresql+psycopg://")


@pytest.mark.parametrize(
    "overrides",
    [
        {"tenant_key": "Fintech School"},
        {"database_settings_ref": ""},
        {"public_base_url": "http://aven.example.org"},  # plain http outside localhost
        {"public_base_url": "aven.example.org"},
    ],
)
def test_invalid_settings_refuse(overrides) -> None:
    with pytest.raises(InstitutionConfigError):
        InstitutionalSettings.from_profile(_good(**overrides))


def test_unset_env_reference_refuses_without_leaking(monkeypatch) -> None:
    monkeypatch.delenv("AVEN_NOPE", raising=False)
    with pytest.raises(InstitutionConfigError) as info:
        resolve_ref("env:AVEN_NOPE", field="database_settings_ref")
    assert "AVEN_NOPE" in str(info.value)


def test_localhost_http_allowed_for_development() -> None:
    settings = InstitutionalSettings.from_profile(
        _good(public_base_url="http://localhost:3000", mail={"provider": "recording"})
    )
    assert settings.cookie_secure is False
    assert settings.mail.provider == "recording"


@pytest.mark.parametrize(
    "mail",
    [
        {"provider": "recording"},  # in-memory mail outside localhost
        {"provider": "ses", "from_address": "x@y.example", "region": "us-east-1"},  # IP-D40
        {"provider": "ses"},  # missing sender
        {"provider": "smtp"},
    ],
)
def test_mail_settings_refuse_unsafe_values(mail) -> None:
    with pytest.raises(InstitutionConfigError):
        InstitutionalSettings.from_profile(_good(mail=mail))


ROUTE = {
    "route_id": "chat-a", "purpose": "chat", "provider": "stub", "model": "stub-1", "region": "ap-south-1",
    "data_classes": ["institutional_conversation"], "zero_data_retention": True,
    "price": {"currency": "USD", "input_per_mtok": 1.0, "output_per_mtok": 2.0, "price_version": "2026-11"},
    "credential_ref": "env:AVEN_TEST_ROUTE_KEY",
}


def test_turn_switch_and_routes_parse_with_no_default_route() -> None:
    """S7 (E9, E11): the switch is operator-set; routes have no default."""
    settings = InstitutionalSettings.from_profile(_good(institutional_turns_enabled=True))
    assert settings.institutional_turns_enabled is True and settings.llm_routes == ()
    with_route = InstitutionalSettings.from_profile(_good(llm_routes=[ROUTE]))
    assert with_route.llm_routes[0].route_id == "chat-a"
    assert with_route.llm_routes[0].cost(1_000_000, 500_000) == 2.0


@pytest.mark.parametrize("bad", [
    {**ROUTE, "data_classes": ["personal"]},
    {**ROUTE, "purpose": "voice"},
    {k: v for k, v in ROUTE.items() if k != "price"},
])
def test_invalid_routes_are_refused(bad) -> None:
    with pytest.raises(InstitutionConfigError):
        InstitutionalSettings.from_profile(_good(llm_routes=[bad]))


def test_duplicate_route_ids_are_refused() -> None:
    with pytest.raises(InstitutionConfigError):
        InstitutionalSettings.from_profile(_good(llm_routes=[ROUTE, ROUTE]))
