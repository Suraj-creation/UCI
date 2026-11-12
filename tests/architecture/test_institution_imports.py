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
