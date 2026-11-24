"""Admission failures must precede lock/ledger creation."""

import json
from pathlib import Path

import pytest


def owner_for(home, *, mode="evaluation", workers=1, reload=False, native=True, access=None):
    from deeptutor.services.responsibility.owner import ResponsibilityOwner

    return ResponsibilityOwner(
        home,
        {"mode": mode, "profile": None if mode == "off" else "evaluation-v1"},
        native_enabled=lambda: native,
        workers=workers,
        reload=reload,
        access=access,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "options", [{"mode": "off"}, {"workers": 2}, {"reload": True}, {"native": False}]
)
async def test_unqualified_start_leaves_no_canonical_storage(tmp_path, options):
    owner = owner_for(tmp_path, **options)
    await owner.start()
    assert not (await owner.availability(None)).available
    assert not (tmp_path / "data/system/aven").exists()
    await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    ["absent_limit", "wrong_cap", "pending", "ready", "restore", "foreign_profile", "bad_expiry"],
)
async def test_invalid_marker_or_missing_retained_store_stays_closed(
    tmp_path, write_marker, change
):
    path = write_marker()
    marker = json.loads(path.read_text())
    if change == "absent_limit":
        del marker["limits"]["streams_total"]
    elif change == "wrong_cap":
        marker["limits"]["queue_total"] = 33
    elif change == "restore":
        marker["restore_required"] = True
    elif change == "foreign_profile":
        marker["profile"] = "production"
    elif change == "bad_expiry":
        marker["evaluation_expires_at"] = marker["inspection_until"]
    else:
        marker["initialization"] = change
    path.write_text(json.dumps(marker))
    owner = owner_for(tmp_path)
    await owner.start()
    try:
        assert not (await owner.availability(None)).available
        assert not path.with_name("responsibilities.sqlite3").exists()
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_fresh_marker_cannot_reuse_consumed_authority(tmp_path, write_marker):
    path = write_marker()
    original = path.read_bytes()
    owner = owner_for(tmp_path)
    await owner.start()
    await owner.close()
    db = path.with_name("responsibilities.sqlite3")
    db.unlink()
    path.write_bytes(original)
    repeated = owner_for(tmp_path)
    await repeated.start()
    await repeated.close()
    assert not db.exists()


@pytest.mark.asyncio
async def test_symlink_or_junction_is_refused_before_lock(tmp_path, write_marker):
    import os
    from pathlib import Path
    import subprocess

    path = write_marker()
    alias = tmp_path / "alias"
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/d", "/c", "mklink", "/J", str(alias), str(tmp_path)],
            check=True,
            capture_output=True,
        )
    else:
        alias.symlink_to(tmp_path, target_is_directory=True)
    try:
        owner = owner_for(alias)
        await owner.start()
        assert (await owner.availability(None)).reason == "unsupported_storage_path"
        await owner.close()
        assert not path.with_name("owner.lock").exists()
    finally:
        if os.name == "nt":
            alias.rmdir()
        else:
            alias.unlink()


def test_actual_unqualified_interpreter_refuses_before_sqlite_connect(tmp_path):
    """The negative control uses the installed 3.12 interpreter when present.

    The supported-runtime acceptance run itself always uses the real qualified driver.
    """
    import os
    import subprocess
    import sys

    older = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Python/Python312/python.exe"
    if not older.is_file():
        # On hosts without the negative-control executable use the current
        # metadata for the branch that applies. No forged library version.
        older = Path(sys.executable)
    env = {
        k: os.environ[k]
        for k in (
            "PATH",
            "SystemRoot",
            "WINDIR",
            "COMSPEC",
            "PATHEXT",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "LANG",
            "LC_ALL",
        )
        if k in os.environ
    }
    env.update(
        DEEPTUTOR_HOME=str(tmp_path),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONUNBUFFERED="1",
        NEXT_TELEMETRY_DISABLED="1",
        PYTHONPATH=str(Path.cwd()),
    )
    subprocess.run(
        [
            str(older),
            "-c",
            """
import asyncio, os, sys
from pathlib import Path
from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime
from deeptutor.services.responsibility.owner import ResponsibilityOwner
def audit(name, args):
    if name == "sqlite3.connect":
        raise AssertionError("an unqualified start attempted to open storage")
sys.addaudithook(audit)
async def check():
    o = ResponsibilityOwner(Path(os.environ['DEEPTUTOR_HOME']), {"mode":"evaluation","profile":"evaluation-v1"},
                            access=None,native_enabled=lambda:True,workers=1,reload=False)
    await o.start()
    a = await o.availability(None)
    assert not a.available
    if not inspect_sqlite_runtime().version_admissible:
        assert a.reason == "unsupported_sqlite_runtime", a
    await o.close()
asyncio.run(check())
""",
        ],
        env=env,
        check=True,
        timeout=15,
    )


@pytest.mark.asyncio
async def test_real_profile_after_write_expiry_only_inspects_existing_store(tmp_path, write_marker):
    from datetime import UTC, datetime, timedelta

    start = datetime.now(UTC) - timedelta(hours=2, minutes=1)
    path = write_marker(
        issued_at=start.isoformat(),
        evaluation_expires_at=(start + timedelta(hours=2)).isoformat(),
        inspection_until=(start + timedelta(hours=2, minutes=30)).isoformat(),
    )
    owner = owner_for(tmp_path)
    await owner.start()
    assert (await owner.availability(None)).reason == "fresh_store_required"
    await owner.close()
    assert not path.with_name("responsibilities.sqlite3").exists()


@pytest.mark.asyncio
async def test_default_off_leaves_existing_evaluation_marker_untouched(tmp_path, write_marker):
    marker = write_marker()
    original = marker.read_bytes()
    owner = owner_for(tmp_path, mode="off")
    await owner.start()
    try:
        status = await owner.availability(None)
        assert not status.available and not status.enabled and status.reason == "disabled"
        assert marker.read_bytes() == original
        assert list(marker.parent.iterdir()) == [marker]
    finally:
        await owner.close()
