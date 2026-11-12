"""Closed evaluation profile. Only the operator supplies identity, dates and limits."""

from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from types import MappingProxyType

from pydantic import TypeAdapter

from .ledger import LedgerLimits, SQLiteRuntime
from .models import NativeUID, ScopeAuthority, UtcTimestamp, UUID4String

# These are admission constraints, never generated defaults for a missing field.
_REQUIRED_LIMITS = {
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
}
_MARKER_FIELDS = {
    "profile",
    "store_id",
    "instance_id",
    "synthetic_uids",
    "storage",
    "issued_at",
    "evaluation_expires_at",
    "inspection_until",
    "initialization",
    "limits",
}


class ProfileError(RuntimeError):
    outcome = "not_applied"

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate marker key")
        value[key] = item
    return value


def qualify_storage(home: Path) -> Path:
    directory = home / "data" / "system" / "aven"
    db = directory / "responsibilities.sqlite3"
    paths = (
        *directory.parents,
        directory,
        directory / "evaluation.json",
        directory / "owner.lock",
        db,
        *(Path(str(db) + ext) for ext in ("-wal", "-shm", "-journal")),
    )
    if (
        not home.is_absolute()
        or ".." in home.parts
        or str(home).startswith(("\\\\", "//"))
        or any(
            p.is_symlink()
            or (os.name == "nt" and p.exists() and p.lstat().st_file_attributes & 0x400)
            for p in paths
        )
        or not directory.is_dir()
    ):
        raise ProfileError("unsupported_storage_path")
    if sys.platform == "win32":
        import ctypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        root = ctypes.create_unicode_buffer(32768)
        fs = ctypes.create_unicode_buffer(256)
        if (
            not kernel.GetVolumePathNameW(str(directory), root, len(root))
            or kernel.GetDriveTypeW(root.value) != 3
            or not kernel.GetVolumeInformationW(root.value, None, 0, None, None, None, fs, len(fs))
            or fs.value.upper() != "NTFS"
        ):
            raise ProfileError("unsupported_storage_path")
    elif sys.platform.startswith("linux"):
        # Use the longest covering mount; a local-looking path can be NFS/CIFS.
        mounts = []
        for row in Path("/proc/self/mountinfo").read_text().splitlines():
            first, last = row.split(" - ", 1)
            point = Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), first.split()[4]))
            if directory.is_relative_to(point):
                mounts.append((len(point.parts), last.split()[0]))
        if not mounts or max(mounts)[1] not in {
            "ext2",
            "ext3",
            "ext4",
            "xfs",
            "btrfs",
            "f2fs",
            "zfs",
        }:
            raise ProfileError("unsupported_storage_path")
    else:
        raise ProfileError("unsupported_platform")
    return directory


def preflight(setting, *, runtime: SQLiteRuntime, workers, reload, native_enabled):
    if setting == {"mode": "off", "profile": None}:
        raise ProfileError("disabled")
    if setting not in (
        {"mode": "inspection", "profile": "evaluation-v1"},
        {"mode": "evaluation", "profile": "evaluation-v1"},
    ):
        raise ProfileError("invalid_configuration")
    if reload or type(workers) is not int or workers != 1:
        raise ProfileError("unsupported_topology")
    if not runtime.version_admissible:
        raise ProfileError("unsupported_sqlite_runtime")
    if not native_enabled():
        raise ProfileError("native_auth_required")


@dataclass(frozen=True)
class EvaluationProfile:
    store_id: str
    authority: ScopeAuthority
    uids: frozenset[str]
    inspection_until: str
    initialization: str
    limits: MappingProxyType
    ledger_limits: LedgerLimits

    def read_only(self, mode):
        now = datetime.now(UTC)
        if now >= datetime.fromisoformat(self.inspection_until):
            raise ProfileError("inspection_expired")
        return mode == "inspection" or now >= datetime.fromisoformat(
            self.authority.evaluation_expires_at
        )


def read_profile(directory: Path) -> tuple[EvaluationProfile, dict]:
    try:
        with (directory / "evaluation.json").open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("oversized marker")
        data = json.loads(raw, object_pairs_hook=_unique)
        if (
            not isinstance(data, dict)
            or set(data) != _MARKER_FIELDS
            or data["profile"] != "evaluation-v1"
            or data["storage"] != "qualified-local"
            or data["initialization"] not in {"fresh", "pending", "ready"}
            or _canonical(data["limits"]) != _canonical(_REQUIRED_LIMITS)
        ):
            raise ValueError("invalid marker")
        store_id = TypeAdapter(UUID4String).validate_python(data["store_id"])
        uids = data["synthetic_uids"]
        if not isinstance(uids, list) or not uids or len(set(uids)) != len(uids):
            raise ValueError("invalid members")
        for uid in uids:
            TypeAdapter(NativeUID).validate_python(uid)
        immutable = dict(data)
        immutable.pop("initialization")
        immutable["synthetic_uids"] = sorted(uids)
        times = []
        for key in ("issued_at", "evaluation_expires_at", "inspection_until"):
            stamp = datetime.fromisoformat(TypeAdapter(UtcTimestamp).validate_python(data[key]))
            times.append(stamp)
            immutable[key] = stamp.isoformat().replace("+00:00", "Z")
        start, end, inspect = times
        if (
            end - start != timedelta(hours=2)
            or inspect - end != timedelta(minutes=30)
            or not start <= datetime.now(UTC) < inspect
        ):
            raise ProfileError("profile_out_of_window")
        fingerprint = hashlib.sha256(_canonical(immutable).encode()).hexdigest()
        authority = ScopeAuthority(
            instance_id=data["instance_id"],
            evaluation_profile_id=data["profile"],
            evaluation_profile_fingerprint=fingerprint,
            evaluation_expires_at=immutable["evaluation_expires_at"],
        )
        limits = dict(data["limits"])
        ledger_limits = LedgerLimits(**{f.name: limits[f.name] for f in fields(LedgerLimits)})
        limits["reconnect_delays_s"] = tuple(limits["reconnect_delays_s"])
        return EvaluationProfile(
            store_id,
            authority,
            frozenset(uids),
            immutable["inspection_until"],
            data["initialization"],
            MappingProxyType(limits),
            ledger_limits,
        ), data
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        raise ProfileError("invalid_evaluation_marker") from None


def record_initialization(directory, data, state):
    """Publish only the diagnostic state while the native owner lock is held."""
    marker = directory / "evaluation.json"
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".marker-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({**data, "initialization": state}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == "nt":
            import ctypes

            if not ctypes.windll.kernel32.MoveFileExW(tmp, str(marker), 0x1 | 0x8):
                raise OSError("marker publication failed")
        else:
            os.replace(tmp, marker)
            directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        Path(tmp).unlink(missing_ok=True)
