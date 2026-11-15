"""Personal installs never import the institutional platform (I14, A11-1)."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]


def test_personal_profile_app_does_not_import_institution(tmp_path: Path) -> None:
    code = (
        "import sys\n"
        "import deeptutor.api.main\n"
        "leaked = sorted(m for m in sys.modules if m.startswith('deeptutor.institution'))\n"
        "assert not leaked, leaked\n"
        "assert 'deeptutor.api.institution_setup' not in sys.modules\n"
        "print('ok')\n"
    )
    env = {**os.environ, "DEEPTUTOR_HOME": str(tmp_path), "PYTHONPATH": str(REPO)}
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip().endswith("ok")


def test_cold_provider_import_never_resolves_a_personal_workspace(tmp_path: Path) -> None:
    code = (
        "from deeptutor.multi_user.missing_user import enable_fail_closed, context_fallback_total\n"
        "enable_fail_closed(True)\n"
        "from deeptutor.services.llm.provider_factory import build_isolated_provider\n"
        "from deeptutor.services.config.knowledge_base_config import DEFAULT_CONFIG_PATH, get_kb_config_service\n"
        "from deeptutor.services.config.model_catalog import CATALOG_PATH\n"
        "from deeptutor.multi_user.context import get_current_user_or_none\n"
        "from deeptutor.multi_user.missing_user import MissingContextError\n"
        "assert get_current_user_or_none() is None\n"
        "assert context_fallback_total() == 0\n"
        "try:\n"
        "    get_kb_config_service()\n"
        "except MissingContextError:\n"
        "    pass\n"
        "else:\n"
        "    raise AssertionError('scoped paths must still fail closed')\n"
        "assert context_fallback_total() == 1\n"
        "print('cold-provider-import-ok')\n"
    )
    env = {**os.environ, "DEEPTUTOR_HOME": str(tmp_path), "PYTHONPATH": str(REPO)}
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip().endswith("cold-provider-import-ok")
