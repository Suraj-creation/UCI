from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest


def test_architecture_boundaries() -> None:
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "check_architecture.py"), "--root", str(root)],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def _fixture_check(tmp_path: Path, relative: str, source: str):
    root = Path(__file__).resolve().parents[2]
    target = tmp_path / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(root / "scripts/check_architecture.py"), "--root", str(tmp_path)],
        check=False, capture_output=True, text=True,
    )


@pytest.mark.parametrize("imported", [
    "deeptutor.api.main", "deeptutor.app", "deeptutor.runtime.turn_engine",
    "deeptutor.tools", "deeptutor.services.llm", "deeptutor.services.search",
    "deeptutor.services.sandbox", "deeptutor.services.subagent",
    "openai", "anthropic", "httpx", "requests",
])
def test_responsibility_rejects_effectful_dependencies(tmp_path, imported):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/lifecycle.py", f"import {imported}\n")
    assert result.returncode == 1, result.stdout


@pytest.mark.parametrize("source", [
    "from deeptutor import tools", "from deeptutor.runtime import turn_engine",
    "from ...llm import client", "from deeptutor.services import provider_registry",
])
def test_responsibility_rejects_relative_or_from_effect_imports(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/nested/pure.py", source)
    assert result.returncode == 1, result.stdout


@pytest.mark.parametrize("source", ["import sqlite3", "from sqlite3 import connect", "import sqlite3.dbapi2 as db"])
def test_responsibility_sqlite_is_private_to_ledger(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/owner.py", source)
    assert result.returncode == 1, result.stdout
    assert "ledger" in result.stderr


def test_ledger_can_import_sqlite_without_opening_it(tmp_path):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/ledger.py", "import sqlite3\n")
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("source", [
    "from deeptutor.services.responsibility.ledger import _connection",
    "import deeptutor.services.responsibility.ledger as ledger",
    "from deeptutor.services.responsibility import ledger",
    "from ...services.responsibility import ledger",
    "def route(owner):\n    return owner._ledger.connection",
])
def test_adapters_cannot_reach_raw_canonical_storage(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/api/routers/responsibilities.py", source)
    assert result.returncode == 1, result.stdout


def test_adapter_package_cannot_reach_raw_storage(tmp_path):
    result = _fixture_check(tmp_path, "deeptutor/app/__init__.py", "def route(owner):\n    return owner._ledger.connection")
    assert result.returncode == 1, result.stdout
