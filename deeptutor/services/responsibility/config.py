"""Closed evaluation profile. Only the operator supplies identity, dates and limits."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from types import MappingProxyType

from pydantic import TypeAdapter

from .accounting import AccountingTerms, validate_terms
from .accounting_models import PayerResolution
from .handoff_models import WorkerID
from .ledger import HandoffLimits, LedgerLimits, SQLiteRuntime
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
# S2-D5: required exactly in the operator's handoff registration file.
_REQUIRED_HANDOFF_LIMITS = {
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
_REGISTRATION_FIELDS = {"profile", "store_id", "instance_id", "listener_port", "workers", "limits"}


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


@dataclass(frozen=True)
class HandoffRegistration:
    """Validated operator registration; secrets never reach repr, equality or the ledger."""

    digest: str
    store_id: str
    instance_id: str
    listener_port: int
    worker_ids: tuple[str, ...]
    limits: HandoffLimits
    secrets: Mapping[str, bytes] = field(repr=False, compare=False)


def registration_path(home: Path) -> Path:
    # A sibling of data/system/aven: beside the marker, outside the ledger directory.
    return home / "data" / "system" / "aven-handoff" / "registration.json"


def qualify_handoff_registration(home: Path) -> Path | None:
    """The registration file path, or None when absent; refuses links and loose modes."""
    return _qualify_operator_file(registration_path(home))


def _qualify_operator_file(path: Path) -> Path | None:
    directory = path.parent
    if not os.path.lexists(directory) or (
        directory.is_dir() and not directory.is_symlink() and not os.path.lexists(path)
    ):
        return None
    try:
        for item in (directory, path):
            info = item.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ProfileError("unsupported_storage_path")
        if not stat.S_ISDIR(directory.lstat().st_mode) or not stat.S_ISREG(path.lstat().st_mode):
            raise ProfileError("unsupported_storage_path")
        if os.name != "nt":
            # No ACL check is made on Windows (the operator guide says so).
            for item, mode in ((directory, 0o700), (path, 0o600)):
                info = item.lstat()
                if stat.S_IMODE(info.st_mode) != mode or info.st_uid != os.geteuid():
                    raise ProfileError("unsupported_storage_path")
    except OSError:
        raise ProfileError("unsupported_storage_path") from None
    return path


def _finite(value):
    raise ValueError("non-finite registration value")


def read_registration(
    home: Path, profile: EvaluationProfile, *, u2: bool = False
) -> HandoffRegistration | None:
    """Read and validate the closed registration bound to this evaluation instance."""
    path = qualify_handoff_registration(home)
    if path is None:
        return None
    try:
        with path.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("oversized registration")
        data = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        expected_limits = (
            dict(_REQUIRED_HANDOFF_LIMITS, registered_workers_max=6)
            if u2
            else _REQUIRED_HANDOFF_LIMITS
        )
        if (
            not isinstance(data, dict)
            or set(data) != _REGISTRATION_FIELDS
            or data["profile"] != "evaluation-v1-handoff"
            or type(data["listener_port"]) is not int
            or not 1024 <= data["listener_port"] <= 65535
            or not isinstance(data["limits"], dict)
            or _canonical(data["limits"]) != _canonical(expected_limits)
        ):
            raise ValueError("invalid registration")
        workers = data["workers"]
        if (
            not isinstance(workers, list)
            or not 1 <= len(workers) <= expected_limits["registered_workers_max"]
        ):
            raise ValueError("invalid workers")
        for worker in workers:
            if (
                not isinstance(worker, dict)
                or set(worker) != {"worker_id", "secret"}
                or not isinstance(worker["secret"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", worker["secret"])
            ):
                raise ValueError("invalid worker")
            TypeAdapter(WorkerID).validate_python(worker["worker_id"])
        ids = tuple(worker["worker_id"] for worker in workers)
        secrets = {worker["worker_id"]: bytes.fromhex(worker["secret"]) for worker in workers}
        if len(set(ids)) != len(ids) or len(set(secrets.values())) != len(ids):
            raise ValueError("duplicate worker")
        if u2:
            from deeptutor.u2_fixture.identity import WORKER_STAGES

            if not set(WORKER_STAGES) < set(ids):
                raise ValueError("missing U2 or planner worker")
        store_id = TypeAdapter(UUID4String).validate_python(data["store_id"])
        instance_id = TypeAdapter(UUID4String).validate_python(data["instance_id"])
        digest = hashlib.sha256(_canonical(data).encode()).hexdigest()
        limits = HandoffLimits(**data["limits"])
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        raise ProfileError("invalid_handoff_registration") from None
    if (store_id, instance_id) != (profile.store_id, profile.authority.instance_id):
        raise ProfileError("handoff_registration_mismatch")
    return HandoffRegistration(
        digest, store_id, instance_id, data["listener_port"], ids, limits, MappingProxyType(secrets)
    )


@dataclass(frozen=True)
class AccountingBinding:
    """Validated operator accounting file (schema level 3); the digest is pinned."""

    digest: str
    terms: AccountingTerms

    def resolve(self, account_id: str) -> PayerResolution:
        """The account's payer from the pinned terms: one payer, none, or more than one."""
        found = [p.payer_id for p in self.terms.payers if account_id in p.member_account_ids]
        if len(found) == 1:
            return PayerResolution(status="payer", payer_id=found[0])
        return PayerResolution(status="ambiguous" if found else "none", payer_id=None)


def accounting_path(home: Path) -> Path:
    # A sibling of the registration directory; the application never writes it.
    return home / "data" / "system" / "aven-accounting" / "accounting.json"


def qualify_accounting_file(home: Path) -> Path | None:
    """The accounting file path, or None when absent; refuses links and loose modes."""
    return _qualify_operator_file(accounting_path(home))


def read_accounting(
    home: Path, profile: EvaluationProfile, registration: HandoffRegistration | None
) -> AccountingBinding | None:
    """Read and validate the closed accounting file that extends this registration."""
    path = qualify_accounting_file(home)
    if path is None:
        return None
    if registration is None:
        raise ProfileError("accounting_requires_handoff")
    try:
        with path.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("oversized accounting file")
        data = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        # Bounds are validated operator inputs, not compared with code constants.
        terms = validate_terms(data, asdict(registration.limits), profile.uids)
        digest = hashlib.sha256(_canonical(data).encode()).hexdigest()
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        raise ProfileError("invalid_accounting_file") from None
    if (terms.store_id, terms.instance_id, terms.registration_digest) != (
        profile.store_id,
        profile.authority.instance_id,
        registration.digest,
    ):
        raise ProfileError("accounting_binding_mismatch")
    return AccountingBinding(digest, terms)
