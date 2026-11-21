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
        "--require-qualified-storage",
        action="store_true",
        default=False,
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
        "profile": "evaluation-v1",
        "store_id": str(uuid4()),
        "instance_id": str(uuid4()),
        "synthetic_uids": list(uids),
        "storage": "qualified-local",
        "issued_at": start.isoformat(),
        "evaluation_expires_at": (start + timedelta(hours=2)).isoformat(),
        "inspection_until": (start + timedelta(hours=2, minutes=30)).isoformat(),
        "initialization": "fresh",
        "limits": {
            "body_bytes": 32768,
            "title_chars": 160,
            "outcome_chars": 4000,
            "criteria_min": 1,
            "criteria_max": 20,
            "criterion_chars": 1000,
            "queue_total": 32,
            "queue_per_uid": 4,
            "queue_reserved": 8,
            "queue_wait_ms": 2000,
            "transaction_ms": 1000,
            "busy_timeout_ms": 0,
            "snapshot_parents": 100,
            "snapshot_bytes": 262144,
            "history_page": 50,
            "history_max": 100,
            "change_batch": 50,
            "change_bytes": 262144,
            "poll_ms": 250,
            "heartbeat_s": 15,
            "stream_lifetime_s": 300,
            "streams_per_uid": 2,
            "streams_total": 32,
            "reconnect_delays_s": [1, 2, 4],
            "ledger_bytes": 67108864,
            "wal_bytes": 16777216,
            "min_free_bytes": 134217728,
            "change_rows": 10000,
            "receipt_rows": 20000,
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
    "attempts_per_assignment": 3,
    "checkpoints_per_attempt": 16,
    "checkpoint_bytes": 16384,
    "proposal_bytes": 32768,
    "lease_ms": 30000,
    "registered_workers_max": 2,
    "worker_commands_in_flight": 1,
    "worker_transaction_ms": 250,
    "discovery_rows": 8,
    "discovery_interval_ms": 500,
    "handoff_bytes": 8388608,
    "sweep_interval_ms": 5000,
    "handoff_read_interval_ms": 2000,
}


def handoff_registration(marker, port=47001, workers=("w_alpha",)):
    """Closed registration object bound to a marker dict's store and instance."""
    return {
        "profile": "evaluation-v1-handoff",
        "store_id": marker["store_id"],
        "instance_id": marker["instance_id"],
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


# Slice 3 accounting file helpers (beside the unchanged registration helpers).
# The owner-accepted evaluation numbers (S3-D3); operator inputs, not code constants.

import hashlib as _hashlib

ACCOUNTING_PARENT = {
    "attempts": 4,
    "checkpoint_bytes": 1048576,
    "fixture_units": 40,
    "fixture_units_recovery_reserve": 8,
}
ACCOUNTING_ATTEMPT = {"attempts": 1, "checkpoint_bytes": 278528, "fixture_units": 16}


def accounting_payer(payer_id, *members, open_attempts=1, fixture_units=48):
    return {
        "payer_id": payer_id,
        "member_account_ids": list(members),
        "ceilings": {"open_attempts": open_attempts, "fixture_units": fixture_units},
    }


def accounting_file(marker, registration, payers=None):
    """Closed accounting object bound to a marker dict and the registration dict it extends.

    Without `payers`, one payer `p_shared` holds every marker account.
    """
    canonical = json.dumps(registration, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {
        "profile": "evaluation-v1-accounting",
        "store_id": marker["store_id"],
        "instance_id": marker["instance_id"],
        "registration_digest": _hashlib.sha256(canonical.encode()).hexdigest(),
        "parent": dict(ACCOUNTING_PARENT),
        "attempt": dict(ACCOUNTING_ATTEMPT),
        "payers": list(payers)
        if payers is not None
        else [accounting_payer("p_shared", *marker["synthetic_uids"])],
    }


@pytest.fixture
def write_accounting(tmp_path):
    """Write accounting.json (0600 in a 0700 directory) for a written marker and registration."""

    def write(marker_path, data=None, **overrides):
        if not isinstance(data, str):
            if data is None:
                marker = json.loads(Path(marker_path).read_text(encoding="utf-8"))
                registration = json.loads(
                    (tmp_path / "data/system/aven-handoff/registration.json").read_text(
                        encoding="utf-8"
                    )
                )
                data = accounting_file(marker, registration)
            data = json.dumps({**data, **overrides})
        directory = tmp_path / "data/system/aven-accounting"
        directory.mkdir(parents=True, exist_ok=True)
        os.chmod(directory, 0o700)
        path = directory / "accounting.json"
        path.write_text(data, encoding="utf-8")
        os.chmod(path, 0o600)
        return path

    return write


def effects_file(marker, registration, accounting):
    """Synthetic operator input only; production never writes these bindings."""
    from deeptutor.services.responsibility.effects_config import REQUIRED_EFFECT_LIMITS

    return dict(
        profile="evaluation-v1-effects",
        store_id=marker["store_id"],
        instance_id=marker["instance_id"],
        accounting_digest=_hashlib.sha256(
            json.dumps(accounting, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        receiver=dict(identity=str(uuid4()), key=_secrets.token_hex(32)),
        catalogue_version="fake-effects-v1",
        preparer_worker_ids=[w["worker_id"] for w in registration["workers"]],
        targets=[
            dict(account_id=account, operation=operation, target=target, audience=audience)
            for account in sorted(
                {member for payer in accounting["payers"] for member in payer["member_account_ids"]}
            )
            for operation, target, audience in (
                ("message.send", "test-recipient", "test-audience"),
                ("document.update", "test-document", None),
            )
        ],
        limits=dict(REQUIRED_EFFECT_LIMITS),
    )


@pytest.fixture
def write_effects(tmp_path):
    def write(data):
        directory = tmp_path / "data/system/aven-effects"
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(directory, 0o700)
        path = directory / "effects.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        os.chmod(path, 0o600)
        return path

    return write
