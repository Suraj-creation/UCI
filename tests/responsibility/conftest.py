"""Responsibility tests require process isolation before package imports.

For pure tests use --confcutdir=tests/responsibility to exclude effectful legacy
root fixtures. The parent harness supplies a fresh DEEPTUTOR_HOME before Python
starts; fixtures deliberately do not set it after imports.
"""

import os
from pathlib import Path

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--require-qualified-storage", action="store_true", default=False,
        help="Fail (rather than skip) storage cases without a qualified runtime.",
    )


@pytest.fixture(autouse=True)
def isolated_evaluation_home():
    value = os.environ.get("DEEPTUTOR_HOME")
    assert value, "Set a fresh DEEPTUTOR_HOME before starting pytest"
    assert Path(value).is_dir(), "The harness must create its evaluation directory"


@pytest.fixture
def require_qualified_storage(request):
    """Storage tests pass ledger metadata here; this fixture never opens SQLite."""
    def require(qualified: bool, reason: str):
        if qualified:
            return
        if request.config.getoption("--require-qualified-storage"):
            pytest.fail(reason)
        pytest.skip(reason)
    return require

from datetime import UTC, datetime, timedelta
import json
from uuid import uuid4


def evaluation_marker(uids):
    start = datetime.now(UTC) - timedelta(seconds=1)
    return {
        "profile": "evaluation-v1", "store_id": str(uuid4()), "instance_id": str(uuid4()),
        "synthetic_uids": list(uids), "storage": "qualified-local",
        "issued_at": start.isoformat(),
        "evaluation_expires_at": (start + timedelta(hours=2)).isoformat(),
        "inspection_until": (start + timedelta(hours=2, minutes=30)).isoformat(),
        "initialization": "fresh",
        "limits": {
            "body_bytes": 32768, "title_chars": 160, "outcome_chars": 4000,
            "criteria_min": 1, "criteria_max": 20, "criterion_chars": 1000,
            "queue_total": 32, "queue_per_uid": 4, "queue_reserved": 8, "queue_wait_ms": 2000,
            "transaction_ms": 1000, "busy_timeout_ms": 0, "snapshot_parents": 100,
            "snapshot_bytes": 262144, "history_page": 50, "history_max": 100,
            "change_batch": 50, "change_bytes": 262144, "poll_ms": 250, "heartbeat_s": 15,
            "stream_lifetime_s": 300, "streams_per_uid": 2, "streams_total": 32,
            "reconnect_delays_s": [1, 2, 4], "ledger_bytes": 67108864, "wal_bytes": 16777216,
            "min_free_bytes": 134217728, "change_rows": 10000, "receipt_rows": 20000,
        },
    }


@pytest.fixture
def write_marker(tmp_path):
    def write(uids=("u_one",), **overrides):
        path = tmp_path / "data/system/aven/evaluation.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({**evaluation_marker(uids), **overrides}), encoding="utf-8")
        return path
    return write


# Slice 2 handoff registration helpers (beside the unchanged marker helper).

import secrets as _secrets

HANDOFF_LIMITS = {
    "attempts_per_assignment": 3, "checkpoints_per_attempt": 16, "checkpoint_bytes": 16384,
    "proposal_bytes": 32768, "lease_ms": 30000, "registered_workers_max": 2,
    "worker_commands_in_flight": 1, "worker_transaction_ms": 250, "discovery_rows": 8,
    "discovery_interval_ms": 500, "handoff_bytes": 8388608, "sweep_interval_ms": 5000,
    "handoff_read_interval_ms": 2000,
}


def handoff_registration(marker, port=47001, workers=("w_alpha",)):
    """Closed registration object bound to a marker dict's store and instance."""
    return {
        "profile": "evaluation-v1-handoff",
        "store_id": marker["store_id"], "instance_id": marker["instance_id"],
        "listener_port": port,
        "workers": [{"worker_id": w, "secret": _secrets.token_hex(32)} for w in workers],
        "limits": dict(HANDOFF_LIMITS),
    }


@pytest.fixture
def write_registration(tmp_path):
    """Write registration.json (0600 in a 0700 directory) for a written marker."""
    def write(marker_path, data=None, **overrides):
        marker = json.loads(Path(marker_path).read_text(encoding="utf-8"))
        if not isinstance(data, str):
            data = json.dumps({**(data or handoff_registration(marker)), **overrides})
        directory = tmp_path / "data/system/aven-handoff"
        directory.mkdir(parents=True, exist_ok=True)
        os.chmod(directory, 0o700)
        path = directory / "registration.json"
        path.write_text(data, encoding="utf-8")
        os.chmod(path, 0o600)
        return path
    return write
