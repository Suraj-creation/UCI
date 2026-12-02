"""Operator handoff registration: closed shape, exact limits, binding and qualification."""

import json
import os
from pathlib import Path

import pytest

from tests.responsibility.conftest import HANDOFF_LIMITS, handoff_registration
from tests.utils.filesystem import create_test_link


def profile_for(marker_path):
    from deeptutor.services.responsibility.config import read_profile

    return read_profile(Path(marker_path).parent)[0]


def read(home, marker_path):
    from deeptutor.services.responsibility.config import read_registration

    return read_registration(home, profile_for(marker_path))


def code_of(home, marker_path):
    from deeptutor.services.responsibility.config import ProfileError

    with pytest.raises(ProfileError) as refused:
        read(home, marker_path)
    return refused.value.code


def test_registration_path_helper_and_absent_file(tmp_path, write_marker):
    from deeptutor.services.responsibility.config import registration_path

    marker = write_marker()
    assert registration_path(tmp_path) == tmp_path / "data/system/aven-handoff/registration.json"
    assert read(tmp_path, marker) is None


@pytest.mark.parametrize(
    "change",
    [
        "limit_value",
        "limit_missing",
        "limit_extra",
        "no_workers",
        "three_workers",
        "extra_key",
        "missing_key",
        "profile",
        "port_low",
        "port_bool",
        "worker_id",
        "secret_upper",
        "duplicate_worker",
        "duplicate_secret",
        "worker_extra_key",
    ],
)
def test_registration_requires_exact_limits_and_one_or_two_workers(
    tmp_path, write_marker, write_registration, change
):
    marker = write_marker()
    data = handoff_registration(json.loads(marker.read_text()), workers=("w_alpha", "w_beta"))
    one, two = data["workers"]
    if change == "limit_value":
        data["limits"]["lease_ms"] = 30001
    elif change == "limit_missing":
        del data["limits"]["sweep_interval_ms"]
    elif change == "limit_extra":
        data["limits"]["other"] = 1
    elif change == "no_workers":
        data["workers"] = []
    elif change == "three_workers":
        data["workers"].append({"worker_id": "w_gamma", "secret": "c" * 64})
    elif change == "extra_key":
        data["note"] = "x"
    elif change == "missing_key":
        del data["listener_port"]
    elif change == "profile":
        data["profile"] = "evaluation-v1"
    elif change == "port_low":
        data["listener_port"] = 1023
    elif change == "port_bool":
        data["listener_port"] = True
    elif change == "worker_id":
        one["worker_id"] = "alpha"
    elif change == "secret_upper":
        one["secret"] = one["secret"].upper()
    elif change == "duplicate_worker":
        two["worker_id"] = one["worker_id"]
    elif change == "duplicate_secret":
        two["secret"] = one["secret"]
    elif change == "worker_extra_key":
        one["role"] = "planner"
    write_registration(marker, data)
    assert code_of(tmp_path, marker) == "invalid_handoff_registration"


@pytest.mark.parametrize("workers", [("w_alpha",), ("w_alpha", "w_beta")])
def test_valid_registration_binds_limits_workers_and_hidden_secrets(
    tmp_path, write_marker, write_registration, workers
):
    from deeptutor.services.responsibility.config import _REQUIRED_HANDOFF_LIMITS
    from deeptutor.services.responsibility.ledger import HandoffLimits

    marker = write_marker()
    data = handoff_registration(json.loads(marker.read_text()), port=50123, workers=workers)
    write_registration(marker, data)
    found = read(tmp_path, marker)
    assert _REQUIRED_HANDOFF_LIMITS == HANDOFF_LIMITS
    assert found.limits == HandoffLimits(**HANDOFF_LIMITS)
    assert found.worker_ids == workers and found.listener_port == 50123
    assert (found.store_id, found.instance_id) == (data["store_id"], data["instance_id"])
    assert found.secrets == {w["worker_id"]: bytes.fromhex(w["secret"]) for w in data["workers"]}
    for worker in data["workers"]:
        assert worker["secret"] not in repr(found)
    assert found == read(tmp_path, marker)


@pytest.mark.parametrize("field", ["store_id", "instance_id"])
def test_registration_must_name_marker_store_and_instance(
    tmp_path, write_marker, write_registration, field
):
    from uuid import uuid4

    marker = write_marker()
    write_registration(marker, **{field: str(uuid4())})
    assert code_of(tmp_path, marker) == "handoff_registration_mismatch"


# Windows has no mode or owner check (the guide says so); links are refused everywhere.
_PATH_FAULTS = ["file_symlink", "dir_symlink", "not_regular"] + (
    [] if os.name == "nt" else ["file_mode", "dir_mode", "owner"]
)


@pytest.mark.parametrize("fault", _PATH_FAULTS)
def test_registration_path_rejects_symlink_wrong_mode_or_owner(
    tmp_path, write_marker, write_registration, monkeypatch, fault
):
    marker = write_marker()
    path = write_registration(marker)
    directory = path.parent
    if fault == "file_symlink":
        target = tmp_path / "elsewhere.json"
        path.rename(target)
        create_test_link(path, target)
    elif fault == "dir_symlink":
        moved = tmp_path / "moved"
        directory.rename(moved)
        create_test_link(directory, moved, directory=True)
    elif fault == "file_mode":
        os.chmod(path, 0o640)
    elif fault == "dir_mode":
        os.chmod(directory, 0o750)
    elif fault == "owner":
        euid = os.geteuid()
        monkeypatch.setattr(os, "geteuid", lambda: euid + 1)
    elif fault == "not_regular":
        path.unlink()
        path.mkdir(mode=0o700)
    assert code_of(tmp_path, marker) == "unsupported_storage_path"


def test_registration_digest_changes_with_any_field_and_rejects_duplicate_keys(
    tmp_path, write_marker, write_registration
):
    import hashlib

    marker = write_marker()
    base = handoff_registration(json.loads(marker.read_text()), workers=("w_alpha", "w_beta"))
    write_registration(marker, base)
    digest = read(tmp_path, marker).digest
    canonical = json.dumps(base, sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert digest == hashlib.sha256(canonical.encode()).hexdigest()
    # Formatting and key order do not change the digest.
    write_registration(marker, json.dumps(dict(reversed(base.items())), indent=2))
    assert read(tmp_path, marker).digest == digest
    changes = [
        lambda d: d.update(listener_port=d["listener_port"] + 1),
        lambda d: d["workers"][0].update(worker_id="w_other"),
        lambda d: d["workers"][1].update(secret="0" * 64),
        lambda d: d.update(workers=d["workers"][:1]),
        lambda d: d.update(workers=list(reversed(d["workers"]))),
    ]
    seen = {digest}
    for change in changes:
        data = json.loads(json.dumps(base))
        change(data)
        write_registration(marker, data)
        seen.add(read(tmp_path, marker).digest)
    assert len(seen) == len(changes) + 1
    text = json.dumps(base)
    for raw in (
        text[:-1] + ', "listener_port": 47002}',
        text.replace('"listener_port": 47001', '"listener_port": NaN'),
        text[:-1] + ', "pad": "' + "x" * 65536 + '"}',
        "[]",
        "{",
    ):
        write_registration(marker, raw)
        assert code_of(tmp_path, marker) == "invalid_handoff_registration"
