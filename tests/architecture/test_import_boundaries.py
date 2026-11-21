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
        check=False,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    "imported",
    [
        "deeptutor.api.main",
        "deeptutor.app",
        "deeptutor.runtime.turn_engine",
        "deeptutor.tools",
        "deeptutor.services.llm",
        "deeptutor.services.search",
        "deeptutor.services.sandbox",
        "deeptutor.services.subagent",
        "openai",
        "anthropic",
        "httpx",
        "requests",
    ],
)
def test_responsibility_rejects_effectful_dependencies(tmp_path, imported):
    result = _fixture_check(
        tmp_path, "deeptutor/services/responsibility/lifecycle.py", f"import {imported}\n"
    )
    assert result.returncode == 1, result.stdout


@pytest.mark.parametrize(
    "source",
    [
        "from deeptutor import tools",
        "from deeptutor.runtime import turn_engine",
        "from ...llm import client",
        "from deeptutor.services import provider_registry",
    ],
)
def test_responsibility_rejects_relative_or_from_effect_imports(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/nested/pure.py", source)
    assert result.returncode == 1, result.stdout


@pytest.mark.parametrize(
    "source", ["import sqlite3", "from sqlite3 import connect", "import sqlite3.dbapi2 as db"]
)
def test_responsibility_sqlite_is_private_to_ledger(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/owner.py", source)
    assert result.returncode == 1, result.stdout
    assert "ledger" in result.stderr


def test_ledger_can_import_sqlite_without_opening_it(tmp_path):
    result = _fixture_check(
        tmp_path, "deeptutor/services/responsibility/ledger.py", "import sqlite3\n"
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "source",
    [
        "from deeptutor.services.responsibility.ledger import _connection",
        "import deeptutor.services.responsibility.ledger as ledger",
        "from deeptutor.services.responsibility import ledger",
        "from ...services.responsibility import ledger",
        "def route(owner):\n    return owner._ledger.connection",
    ],
)
def test_adapters_cannot_reach_raw_canonical_storage(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/api/routers/responsibilities.py", source)
    assert result.returncode == 1, result.stdout


def test_adapter_package_cannot_reach_raw_storage(tmp_path):
    result = _fixture_check(
        tmp_path,
        "deeptutor/app/__init__.py",
        "def route(owner):\n    return owner._ledger.connection",
    )
    assert result.returncode == 1, result.stdout


@pytest.mark.parametrize(
    "imported",
    [
        "sqlite3",
        "socket",
        "ssl",
        "asyncio",
        "subprocess",
        "multiprocessing",
        "ctypes",
        "httpx",
        "requests",
        "aiohttp",
        "urllib.request",
        "urllib3",
        "openai",
        "anthropic",
        "deeptutor.services",
        "deeptutor.services.responsibility.ledger",
        "deeptutor.services.responsibility.owner",
        "deeptutor.services.responsibility.config",
        "deeptutor.api",
        "deeptutor.app",
        "deeptutor.core",
    ],
)
def test_worker_package_rejects_non_allowlisted_imports(tmp_path, imported):
    for relative in (
        "deeptutor/workers/synthetic_planner/run.py",
        "deeptutor/workers/handoff_wire.py",
    ):
        for source in (f"import {imported}\n", f"def late():\n    import {imported}\n"):
            result = _fixture_check(tmp_path, relative, source)
            assert result.returncode == 1, (relative, source, result.stdout)
            assert "worker" in result.stderr
            (tmp_path / relative).unlink()


@pytest.mark.parametrize(
    "source",
    [
        "from deeptutor import services",
        "from ...services import responsibility",
        "from deeptutor.services.responsibility.models import StrictModel",
        "import http.server",
        "from http import client",
        "import urllib.parse",
    ],
)
def test_worker_package_rejects_from_and_relative_escapes(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/workers/synthetic_planner/client.py", source)
    assert result.returncode == 1, result.stdout


def test_worker_package_allows_http_client_and_handoff_wire(tmp_path):
    source = (
        "from __future__ import annotations\nimport http.client\nimport hashlib, hmac, json, os, sys\n"
        "from collections.abc import Iterator\nfrom deeptutor.workers import handoff_wire\n"
        "from deeptutor.workers.handoff_wire import sign\nfrom .. import handoff_wire as wire\n"
        "from . import planner\nfrom .planner import plan_steps\n"
    )
    result = _fixture_check(tmp_path, "deeptutor/workers/synthetic_planner/client.py", source)
    assert result.returncode == 0, result.stderr
    listener = _fixture_check(
        tmp_path,
        "deeptutor/api/responsibility_worker_listener.py",
        "from deeptutor.workers import handoff_wire\nfrom deeptutor.workers.handoff_wire import verify\n",
    )
    assert listener.returncode == 0, listener.stderr


@pytest.mark.parametrize(
    "relative,source,allowed",
    [
        ("deeptutor/api/main.py", "from deeptutor.workers.synthetic_planner import run", False),
        ("deeptutor/app/container.py", "import deeptutor.workers.synthetic_planner.planner", False),
        ("deeptutor/workers/__init__.py", "from .synthetic_planner import run", False),
        (
            "deeptutor/workers/handoff_wire.py",
            "from deeptutor.workers.synthetic_planner import planner",
            False,
        ),
        (
            "deeptutor/workers/synthetic_planner/__main__.py",
            "from deeptutor.workers.synthetic_planner import run",
            True,
        ),
        ("deeptutor/workers/synthetic_planner/run.py", "from .planner import plan_steps", True),
    ],
)
def test_only_worker_package_imports_synthetic_planner(tmp_path, relative, source, allowed):
    result = _fixture_check(tmp_path, relative, source)
    assert (result.returncode == 0) is allowed, result.stderr


@pytest.mark.parametrize(
    "relative,source,allowed",
    [
        ("deeptutor/workers/handoff_wire.py", "import hashlib, hmac, json, re\n", True),
        (
            "deeptutor/workers/handoff_wire.py",
            "from deeptutor.workers.synthetic_planner import guard",
            False,
        ),
        ("deeptutor/workers/handoff_wire.py", "from . import synthetic_planner", False),
        (
            "deeptutor/workers/handoff_wire.py",
            "from deeptutor.services.responsibility import models",
            False,
        ),
        (
            "deeptutor/api/routers/responsibilities.py",
            "from deeptutor.workers import handoff_wire",
            False,
        ),
        (
            "deeptutor/services/responsibility/owner.py",
            "from deeptutor.workers.handoff_wire import sign",
            False,
        ),
        (
            "deeptutor/api/responsibility_worker_listener.py",
            "from deeptutor.workers.handoff_wire import sign",
            True,
        ),
    ],
)
def test_handoff_wire_imports_only_stdlib(tmp_path, relative, source, allowed):
    result = _fixture_check(tmp_path, relative, source)
    assert (result.returncode == 0) is allowed, result.stderr


@pytest.mark.parametrize(
    "source",
    [
        "import deeptutor.workers",
        "from deeptutor.workers import handoff_wire",
        "from deeptutor import workers",
        "from ...workers import synthetic_planner",
        "def late():\n    from deeptutor.workers.synthetic_planner import planner\n",
    ],
)
def test_responsibility_package_cannot_import_workers(tmp_path, source):
    result = _fixture_check(tmp_path, "deeptutor/services/responsibility/handoff.py", source)
    assert result.returncode == 1, result.stdout


@pytest.mark.parametrize(
    "relative,source,allowed",
    [
        (
            "deeptutor/api/main.py",
            "from deeptutor.workers.synthetic_effect_preparer import run",
            False,
        ),
        (
            "deeptutor/app/container.py",
            "import deeptutor.workers.synthetic_effect_preparer.prepare",
            False,
        ),
        ("deeptutor/workers/__init__.py", "from .synthetic_effect_preparer import run", False),
        (
            "deeptutor/workers/effects_wire.py",
            "from .synthetic_effect_preparer import guard",
            False,
        ),
        (
            "deeptutor/workers/synthetic_effect_preparer/__main__.py",
            "from . import client, guard, prepare, run",
            True,
        ),
        ("deeptutor/workers/synthetic_effect_preparer/run.py", "from .client import Refused", True),
    ],
)
def test_effect_preparer_is_importable_only_inside_itself(tmp_path, relative, source, allowed):
    result = _fixture_check(tmp_path, relative, source)
    assert (result.returncode == 0) is allowed, result.stderr


@pytest.mark.parametrize(
    "relative,source,allowed",
    [
        ("deeptutor/api/main.py", "from deeptutor.workers import effects_wire", False),
        (
            "deeptutor/api/routers/responsibilities.py",
            "from deeptutor.workers.effects_wire import verify",
            False,
        ),
        ("deeptutor/app/container.py", "import deeptutor.workers.effects_wire", False),
        (
            "deeptutor/services/responsibility/owner.py",
            "from deeptutor.workers.effects_wire import sign",
            False,
        ),
        (
            "deeptutor/api/responsibility_worker_listener.py",
            "from deeptutor.workers import effects_wire",
            True,
        ),
        (
            "deeptutor/workers/synthetic_effect_preparer/client.py",
            "from ..effects_wire import sign",
            True,
        ),
        (
            "deeptutor/workers/effects_wire.py",
            "from .handoff_wire import sign,verify,strict_json",
            True,
        ),
    ],
)
def test_effect_wire_is_shared_only_with_the_private_listener(tmp_path, relative, source, allowed):
    result = _fixture_check(tmp_path, relative, source)
    assert (result.returncode == 0) is allowed, result.stderr


@pytest.mark.parametrize(
    "relative,source,allowed",
    [
        (
            "deeptutor/workers/synthetic_u2/run.py",
            "from deeptutor.u2_fixture.workload import evaluate_assignment",
            True,
        ),
        (
            "deeptutor/workers/synthetic_u2/__main__.py",
            "from deeptutor.u2_fixture.identity import WORKER_STAGES",
            True,
        ),
        ("deeptutor/workers/synthetic_u2/run.py", "from deeptutor.u2_fixture import corpus", False),
        (
            "deeptutor/workers/synthetic_effect_preparer/run.py",
            "from deeptutor.u2_fixture.workload import evaluate_assignment",
            False,
        ),
        (
            "deeptutor/u2_fixture/workload.py",
            "import csv, hashlib, io, json\nfrom .corpus import SOURCES",
            True,
        ),
        ("deeptutor/u2_fixture/workload.py", "import socket", False),
        ("deeptutor/u2_fixture/workload.py", "import sqlite3", False),
        (
            "deeptutor/u2_fixture/workload.py",
            "import deeptutor.services.responsibility.owner",
            False,
        ),
        ("deeptutor/u2_fixture/workload.py", "from . import effects", False),
        (
            "deeptutor/services/responsibility/u2_store.py",
            "from deeptutor.u2_fixture.workload import publish",
            True,
        ),
        ("deeptutor/api/main.py", "from deeptutor.workers import synthetic_u2", False),
        ("deeptutor/workers/synthetic_planner/run.py", "from ..synthetic_u2 import run", False),
        (
            "deeptutor/api/routers/responsibilities.py",
            "from deeptutor.workers import u2_wire",
            False,
        ),
        (
            "deeptutor/api/responsibility_worker_listener.py",
            "from deeptutor.workers import u2_wire",
            True,
        ),
        ("deeptutor/workers/synthetic_planner/run.py", "from .. import u2_wire", False),
    ],
)
def test_u2_only_shares_pure_fixture_with_the_owner(tmp_path, relative, source, allowed):
    result = _fixture_check(tmp_path, relative, source)
    assert (result.returncode == 0) is allowed, result.stderr
