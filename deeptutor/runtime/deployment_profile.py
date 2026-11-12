"""Deployment profile switch: ``personal`` (default) or ``institutional``.

Read from ``data/user/settings/deployment.json``. A missing file means
``personal``. This module is dependency-free on purpose: ``deeptutor.api.main``
reads it to decide whether to load ``deeptutor.institution`` at all, so the
personal profile never imports institutional code (invariant I14).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Literal

from deeptutor.runtime.home import get_runtime_home

PROFILES = ("personal", "institutional")


class DeploymentProfileError(ValueError):
    """``deployment.json`` exists but is not a valid profile document."""


@dataclass(frozen=True)
class DeploymentProfile:
    profile: Literal["personal", "institutional"]
    settings: dict[str, Any] = field(default_factory=dict)

    @property
    def is_institutional(self) -> bool:
        return self.profile == "institutional"


def deployment_file() -> Path:
    return get_runtime_home() / "data" / "user" / "settings" / "deployment.json"


def load_deployment_profile(path: Path | None = None) -> DeploymentProfile:
    target = path or deployment_file()
    if not target.is_file():
        return DeploymentProfile("personal")
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DeploymentProfileError(f"cannot read {target.name}: {exc}") from exc
    if not isinstance(raw, dict):
        raise DeploymentProfileError(f"{target.name} must hold a JSON object")
    profile = raw.get("profile", "personal")
    if profile not in PROFILES:
        raise DeploymentProfileError(f"unknown profile {profile!r}; expected one of {PROFILES}")
    return DeploymentProfile(profile, raw)


@lru_cache(maxsize=1)
def current_deployment_profile() -> DeploymentProfile:
    return load_deployment_profile()


def is_institutional() -> bool:
    return current_deployment_profile().is_institutional
