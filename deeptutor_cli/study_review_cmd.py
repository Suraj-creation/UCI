"""Operator commands for retained study-review copies (FIRST_SLICE.md 5.3, T18, OD-5, AC-66).

``fence-restore`` makes a stopped pre-upgrade copy or a v3 cold backup safe to restore. It
reapplies every erasure that is current. ``purge-copy`` removes erased accounts from a retained
copy, within the same erasure window as the live store. The two are separate commands.

Both run only while the deployment's study-review process is stopped (they take the home's
``study-reviews.lock``), both open the copy with a direct connection (never through the migrating
ledger, which would upgrade it and write another retained copy), and both print and log counts and
dispositions only: no learner content, and accounts only as keyed ``owner_hash`` pseudonyms.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import stat
import tempfile
import time
from typing import Any

import typer

logger = logging.getLogger(__name__)

_INVENTORY_NAME = "study-review-backups.json"
_STORE_NAME = "study-reviews-v1.sqlite3"
_LOCK_NAME = "study-reviews.lock"
_KEY_NAME = "study-review-log.key"
_SIDECARS = ("-wal", "-shm", "-journal")
_DISPOSITIONS = frozenset({"purged", "kept", "delete", "deleted"})
_ROLES = frozenset({"study_review", "sidecar", "practice"})
_MAX_FILE_BYTES = 1 << 20
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class Refused(Exception):
    """The command refused before writing anything; ``code`` is a stable reason."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


# -- the home -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Home:
    home: Path
    directory: Path
    store: Path
    lock: Path
    inventory: Path
    key: Path


def _home_paths(home: Path) -> _Home:
    directory = home / "data" / "system" / "aven"
    store = directory / _STORE_NAME
    chain = (home / "data", home / "data" / "system", directory, store)
    if any(path.is_symlink() for path in chain) or not directory.is_dir():
        raise Refused("home_unknown")
    return _Home(
        home=home,
        directory=directory,
        store=store,
        lock=directory / _LOCK_NAME,
        inventory=directory / _INVENTORY_NAME,
        key=directory / _KEY_NAME,
    )


@contextmanager
def _store_lock(paths: _Home):
    """The home's live-store lock, non-blocking, for the whole run: no study-review process is
    running, and no second purge or fence can start meanwhile."""
    handle = None
    try:
        if paths.lock.is_symlink():
            raise OSError("symlinked lock")
        handle = paths.lock.open("a+b", buffering=0)
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        if handle is not None:
            handle.close()
        raise Refused("store_locked") from None
    try:
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        handle.close()


def _owner_hash(paths: _Home):
    """Keyed pseudonym of an owner, as the service logs it (16 hex characters of HMAC-SHA-256).

    The deployment's log key is only read here, never created: without a usable key the
    pseudonyms use a key of this run, so they still never expose an account id.
    """
    key = None
    try:
        if not paths.key.is_symlink() and paths.key.is_file():
            candidate = paths.key.read_bytes()
            key = candidate if len(candidate) == 32 else None
    except OSError:
        key = None
    key = key or secrets.token_bytes(32)
    return lambda owner: hmac.new(key, owner.encode(), hashlib.sha256).hexdigest()[:16]


# -- the operator record and the backup inventory ------------------------------------------------


def _strict_json(path: Path, code: str) -> Any:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate field")
            result[key] = value
        return result

    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > _MAX_FILE_BYTES:
            raise ValueError("unusable file")
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except (OSError, ValueError, RecursionError):
        raise Refused(code) from None


def _text(value: Any) -> bool:
    return type(value) is str and bool(value.strip()) and len(value) <= 255 and "\0" not in value


class _OperatorRecord(dict):
    """The verified operator record: erased accounts by owner id (the dict itself) plus, from
    version 2, the disposition confirmations of recovery-set cuts (``confirmed``)."""

    confirmed: list[dict]


def _read_operator_record(path: Path | None) -> _OperatorRecord | None:
    """The verified operator record: owners the operator erased in the deployment's account
    administration. It may list nobody, which attests that nobody was erased since the cut.

    Version 1 carries ``erased`` only. Version 2 adds ``disposition_confirmed`` (FIRST_SLICE.md
    5.3, "Disposition confirmed"): the cut (``cut_at`` and the study-review backup's SHA-256), the
    operator and the date on which every file marked ``delete`` was removed.
    """
    if path is None:
        return None
    document = _strict_json(path, "operator_record_invalid")
    entries = document.get("erased") if isinstance(document, dict) else None
    version = document.get("version", 1) if isinstance(document, dict) else None
    allowed = {"version", "erased"} | ({"disposition_confirmed"} if version == 2 else set())
    if (
        not isinstance(entries, list)
        or set(document) - allowed
        or type(version) is not int
        or version not in (1, 2)
    ):
        raise Refused("operator_record_invalid")
    record = _OperatorRecord()
    record.confirmed = []
    today = datetime.now(timezone.utc).date()
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"owner_id", "erased_on", "verified_by"}
            or not _text(entry["owner_id"])
            or not _text(entry["verified_by"])
            or entry["owner_id"] in record
        ):
            raise Refused("operator_record_invalid")
        try:
            erased_on = date.fromisoformat(entry["erased_on"])
        except (TypeError, ValueError):
            raise Refused("operator_record_invalid") from None
        if erased_on > today:
            raise Refused("operator_record_invalid")
        record[entry["owner_id"]] = entry
    confirmations = document.get("disposition_confirmed", [])
    if not isinstance(confirmations, list):
        raise Refused("operator_record_invalid")
    seen: set[tuple[str, str]] = set()
    for confirmation in confirmations:
        if (
            not isinstance(confirmation, dict)
            or set(confirmation) != {"cut_at", "sha256", "confirmed_by", "confirmed_on"}
            or not _text(confirmation["cut_at"])
            or not _text(confirmation["confirmed_by"])
            or not _HEX64.match(str(confirmation["sha256"]))
            or (confirmation["cut_at"], confirmation["sha256"]) in seen
        ):
            raise Refused("operator_record_invalid")
        try:
            confirmed_on = date.fromisoformat(confirmation["confirmed_on"])
        except (TypeError, ValueError):
            raise Refused("operator_record_invalid") from None
        if confirmed_on > today:
            raise Refused("operator_record_invalid")
        seen.add((confirmation["cut_at"], confirmation["sha256"]))
        record.confirmed.append(confirmation)
    return record


def _valid_pending(marker: Any) -> bool:
    """The intent marker of an interrupted purge or fence (FIRST_SLICE.md 5.3 step 5)."""
    if not isinstance(marker, dict) or marker.get("action") not in ("purge", "fence"):
        return False
    expected = {"action", "prior_sha256", "started_at"} | (
        {"owner_ids"} if marker["action"] == "purge" else set()
    )
    owners = marker.get("owner_ids", [])
    return (
        set(marker) == expected
        and bool(_HEX64.match(str(marker["prior_sha256"])))
        and _text(marker["started_at"])
        and isinstance(owners, list)
        and all(_text(owner) for owner in owners)
    )


def _check_inventory(document: Any) -> list[dict]:
    backups = document.get("backups") if isinstance(document, dict) else None
    if not isinstance(backups, list) or set(document) - {"version", "backups"}:
        raise Refused("inventory_invalid")
    for backup in backups:
        files = backup.get("files") if isinstance(backup, dict) else None
        if (
            not isinstance(files, list)
            or not _text(backup.get("cut_at"))
            or set(backup)
            - {
                "cut_at",
                "files",
                "purged_at",
                "purged_accounts",
                "fenced_at",
                "delete_marked_at",
                "pending",
            }
            or ("pending" in backup and not _valid_pending(backup["pending"]))
        ):
            raise Refused("inventory_invalid")
        for member in files:
            if (
                not isinstance(member, dict)
                or member.get("role") not in _ROLES
                or not _text(member.get("path"))
                or not os.path.isabs(member["path"])
                or not _HEX64.match(str(member.get("sha256") or ""))
                or member.get("disposition", "kept") not in _DISPOSITIONS
                or set(member)
                - {"role", "path", "sha256", "owner_id", "workspace_id", "disposition"}
                or (member["role"] == "practice")
                != (_text(member.get("owner_id")) and _text(member.get("workspace_id")))
            ):
                raise Refused("inventory_invalid")
    return backups


def _read_inventory(paths: _Home) -> dict | None:
    """The home's backup inventory, `None` when absent. It must be a private (0600) regular file."""
    if not os.path.lexists(paths.inventory):
        return None
    try:
        if os.name != "nt" and stat.S_IMODE(paths.inventory.lstat().st_mode) != 0o600:
            raise Refused("inventory_invalid")
    except OSError:
        raise Refused("inventory_invalid") from None
    document = _strict_json(paths.inventory, "inventory_invalid")
    _check_inventory(document)
    return document


def _write_inventory(paths: _Home, document: dict) -> None:
    """Replace the inventory atomically: a private temporary file, fsync, rename."""
    temporary = paths.inventory.with_name(f".{_INVENTORY_NAME}.{secrets.token_hex(4)}")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(document, file, indent=2, sort_keys=True)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, paths.inventory)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    if os.name != "nt":
        directory = os.open(paths.directory, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# -- the copy and its backup generation ---------------------------------------------------------


@dataclass
class _Copy:
    path: Path
    generation: str  # "pre_upgrade" or "cold_backup"
    inventory: dict | None = None
    entry: dict | None = None
    sidecars: list[Path] = field(default_factory=list)


def _real(path: Path) -> Path:
    return Path(os.path.realpath(path))


def _identify(
    paths: _Home, argument: Path, *, action: str, named: frozenset[str] = frozenset()
) -> _Copy:
    """Identify the stopped copy and its backup generation; this is also the wrong-home guard.

    A ``<store>.pre-v3-<UTC stamp>`` copy must sit beside this home's live store. A cold backup
    may live anywhere (a real path, no symlink) but must be listed, with the same path and
    SHA-256, in this home's ``study-review-backups.json``. Anything else is refused.

    An entry that carries an intent marker (``pending``) was left by a run that died between the
    copy's commit and the inventory rewrite. Only a re-run of that same command re-establishes
    it, so the copy's SHA-256 is accepted whether or not it still equals ``prior_sha256``: a
    marker of a purge needs ``purge-copy`` naming at least its accounts, a marker of a fence
    needs ``fence-restore`` (``action`` is the running command). Without a marker a SHA-256 that
    differs from the file is never repaired (``inventory_mismatch``).
    """
    try:
        usable = argument.is_file() and not argument.is_symlink()
    except OSError:
        usable = False
    if not usable or os.path.realpath(argument) != os.path.abspath(argument):
        raise Refused("copy_unavailable")
    path = _real(argument)
    if path == _real(paths.store):
        raise Refused("copy_is_live")
    for suffix in ("-journal", "-wal"):
        sidecar = path.with_name(path.name + suffix)
        if os.path.lexists(sidecar) and (suffix == "-journal" or sidecar.stat().st_size):
            raise Refused("copy_not_cold")
    sidecars = [
        path.with_name(path.name + suffix)
        for suffix in _SIDECARS
        if os.path.lexists(path.with_name(path.name + suffix))
    ]
    pattern = re.compile(rf"^{re.escape(_STORE_NAME)}\.pre-v3-\d{{8}}T\d{{6}}Z$")
    if path.parent == _real(paths.directory) and pattern.match(path.name):
        return _Copy(path, "pre_upgrade", sidecars=sidecars)
    inventory = _read_inventory(paths)
    if inventory is not None:
        for entry in inventory["backups"]:
            for member in entry["files"]:
                if member["role"] == "study_review" and _real(Path(member["path"])) == path:
                    pending = entry.get("pending")
                    if pending is not None:
                        if pending["action"] != action or (
                            action == "purge" and not set(pending["owner_ids"]) <= named
                        ):
                            raise Refused("inventory_mismatch")
                    elif _sha256(path) != member["sha256"]:
                        raise Refused("inventory_mismatch")
                    return _Copy(path, "cold_backup", inventory, entry, sidecars)
    raise Refused("generation_unknown")


# -- the identity source --------------------------------------------------------------------------


def _verify_identity(paths: _Home):
    """Resolve the deployment identity source through the identity module (bootstrap admin
    included) and require it to belong to this home and to hold an admin."""
    from deeptutor.multi_user import identity

    expected = paths.home / "data" / "system" / "auth" / "users.json"
    try:
        if _real(Path(identity.USERS_FILE)) != _real(expected):
            raise Refused("identity_wrong_home")
        source = identity.read_native_identity_source()
    except Refused:
        raise
    except Exception:
        raise Refused("identity_unverified") from None
    if not source.has_admin:
        raise Refused("identity_unverified")
    return source


# -- the recovery set and its inventory ----------------------------------------------------------


@dataclass
class _Member:
    role: str
    path: Path
    owner_id: str | None = None
    disposition: str = "kept"
    inventory_position: int | None = None


def _members(copy: _Copy) -> list[_Member]:
    """The coordinated recovery set as it stands before the run: the copy, each SQLite sidecar
    present, and (for a cold backup) the sidecars and paired Practice backups its inventory lists."""
    members = {copy.path: _Member("study_review", copy.path)}
    members.update({path: _Member("sidecar", path) for path in copy.sidecars})
    for position, listed in enumerate((copy.entry or {}).get("files", ()), start=1):
        path = _listed_path(listed)
        if listed["role"] == "study_review" and path != copy.path:
            continue
        member = members.setdefault(path, _Member(listed["role"], path, listed.get("owner_id")))
        if member.inventory_position is None:
            member.inventory_position = position
    return list(members.values())


def _dispose(copy: _Copy, members: list[_Member], purged: set[str], *, safe: bool) -> None:
    """Give each member its disposition (FIRST_SLICE.md 5.3 purge step 5).

    `purged` for the copy itself; `kept` for what holds nothing of an erased account; `delete`
    for a paired Practice backup of an erased account (AVEN cannot purge it safely), for
    anything the previous run already marked `delete` that still exists, and, when no safe
    purge could be established, for every file of the set; `deleted` for a file that is listed
    but no longer exists.
    """
    previous = {
        _real(Path(member["path"])): member.get("disposition", "kept")
        for member in (copy.entry or {}).get("files", ())
    }
    for member in members:
        if member.role != "study_review" and not os.path.lexists(member.path):
            member.disposition = "deleted"
        elif not safe:
            member.disposition = "delete"
        elif member.role == "study_review":
            member.disposition = "purged"
        elif member.owner_id in purged or previous.get(member.path) in ("delete", "deleted"):
            member.disposition = "delete"
        else:
            member.disposition = "kept"


def _carry_dispositions(copy: _Copy, members: list[_Member]) -> None:
    """A fence changes only the copy's SHA-256 and `fenced_at`: every disposition the purge
    recorded stays (the OD-5 audit record), except that a listed file that no longer exists
    reads `deleted`."""
    previous = {
        _real(Path(member["path"])): member.get("disposition", "kept")
        for member in (copy.entry or {}).get("files", ())
    }
    for member in members:
        if member.role != "study_review" and not os.path.lexists(member.path):
            member.disposition = "deleted"
        else:
            member.disposition = previous.get(member.path, "kept")


def _update_inventory(paths: _Home, copy: _Copy, members: list[_Member], **fields) -> None:
    """Rewrite a cold backup's inventory entry (new SHA-256, dates, counts, dispositions)."""
    if copy.inventory is None or copy.entry is None:
        return  # a pre-upgrade copy has no inventory entry
    by_path = {member.path: member for member in members}
    for listed in copy.entry["files"]:
        path = (
            _real(Path(listed["path"])) if os.path.lexists(listed["path"]) else Path(listed["path"])
        )
        member = by_path.get(path)
        if member is not None:
            listed["disposition"] = member.disposition
        if listed["role"] == "study_review" and path == copy.path:
            listed["sha256"] = _sha256(copy.path)
    copy.entry.update(fields)
    copy.entry.pop("pending", None)  # the run's final rewrite re-establishes the entry
    _write_inventory(paths, copy.inventory)


def _crash(label: str) -> None:
    """Test hook: a no-op in production. A test replaces it to simulate the process dying at
    `after_copy_commit` (the copy has been changed, the inventory entry is not yet rewritten)."""


def _mark_pending(
    paths: _Home, copy: _Copy, action: str, owner_ids: list[str] | None = None
) -> None:
    """Before a listed cold backup changes, record the intent in its inventory entry (atomic).

    An existing marker (a re-run of an interrupted command) is kept as it is: it names the
    original prior SHA-256. A pre-upgrade copy has no entry and no marker.
    """
    if copy.inventory is None or copy.entry is None or "pending" in copy.entry:
        return
    prior = next(
        member["sha256"]
        for member in copy.entry["files"]
        if member["role"] == "study_review" and _real(Path(member["path"])) == copy.path
    )
    marker: dict[str, Any] = {
        "action": action,
        "prior_sha256": prior,
        "started_at": datetime.now(timezone.utc).date().isoformat(),
    }
    if action == "purge":
        marker["owner_ids"] = sorted(owner_ids or ())
    copy.entry["pending"] = marker
    try:
        _write_inventory(paths, copy.inventory)
    except OSError:
        copy.entry.pop("pending", None)
        raise Refused("inventory_invalid") from None


def _print_inventory(members: list[_Member], owner_hash) -> None:
    typer.echo("Recovery set:")
    for member in members:
        label = {
            "study_review": "study-review copy",
            "sidecar": "sidecar",
            "practice": "practice backup",
        }[member.role]
        if member.inventory_position is not None:
            label += f"  inventory file {member.inventory_position}"
        elif member.role == "sidecar":
            suffix = next(suffix for suffix in _SIDECARS if member.path.name.endswith(suffix))
            label += f"  {suffix}"
        who = f"  owner {owner_hash(member.owner_id)}" if member.owner_id else ""
        typer.echo(f"  {label}{who}  {member.disposition}")


def _practice_owners(copy: _Copy) -> set[str]:
    """The owners named on a cold backup's paired Practice inventory files (`role: "practice"`),
    including owners with zero study-review rows. A pre-upgrade copy has none."""
    return {
        member["owner_id"]
        for member in (copy.entry or {}).get("files", ())
        if member["role"] == "practice"
    }


def _listed_path(member: dict) -> Path:
    path = Path(member["path"])
    return _real(path) if os.path.lexists(path) else path


_FileKey = Path | tuple[int, int]


def _backup_identity(path: Path) -> tuple[_FileKey, int]:
    """Use physical file identity where available, and the inventoried path for absent files."""
    try:
        info = path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return path, 0
    except OSError:
        raise Refused("inventory_mismatch") from None
    return ((info.st_dev, info.st_ino) if info.st_ino else path), info.st_nlink


def _listed_file_key(member: dict) -> _FileKey:
    return _backup_identity(_listed_path(member))[0]


def _shared_practice_backup(copy: _Copy, named: set[str]) -> bool:
    """A Practice backup of an erased owner is shared when the same file is listed for an owner
    who is not erased, or in another cut of the inventory (or is the copy itself)."""
    entry = copy.entry
    if entry is None or copy.inventory is None:
        return False
    owners_of: dict[_FileKey, set[str]] = {}
    for member in entry["files"]:
        if member["role"] == "practice":
            key, links = _backup_identity(_listed_path(member))
            if links > 1 and member["owner_id"] in named:
                return True  # A second physical link means removal of this path is insufficient.
            owners_of.setdefault(key, set()).add(member["owner_id"])
    erased_files = {key for key, owners in owners_of.items() if owners & named}
    if not erased_files:
        return False
    if (
        any(owners_of[key] - named for key in erased_files)
        or _backup_identity(copy.path)[0] in erased_files
    ):
        return True
    return any(
        _listed_file_key(member) in erased_files
        for other in copy.inventory["backups"]
        if other is not entry
        for member in other["files"]
    )


# -- purge-copy ---------------------------------------------------------------------------------


@dataclass
class PurgeReport:
    outcome: str  # "purged" or "delete_required"
    generation: str
    schema: str | None
    accounts: int  # accounts actually purged (the copy held rows of them)
    rows: int
    members: list[_Member]
    owner_hashes: list[str]
    hash_of: Any = None
    named: int = 0  # accounts named on the command line


def purge_copy_run(
    home: Path, copy_argument: Path, accounts: list[str], operator_record: Path | None
) -> PurgeReport:
    """Purge erased accounts from one stopped retained copy (FIRST_SLICE.md 5.3).

    Everything that can refuse does so before the copy is touched. After a refusal the copy is
    byte-identical, and the refusal is logged (WARNING) with its code and counts only.
    """
    seen: dict[str, str | None] = {"generation": None}
    try:
        return _purge_copy(home, copy_argument, accounts, operator_record, seen)
    except Refused as refusal:
        logger.warning(
            "study_review.copy_purged",
            extra={
                "event": "study_review.copy_purged",
                "outcome": "refused",
                "refusal": refusal.code,
                "copy_generation": seen["generation"],
                "accounts": 0,
                "named": len(set(accounts)),
                "rows": 0,
            },
        )
        raise


def _purge_copy(
    home: Path,
    copy_argument: Path,
    accounts: list[str],
    operator_record: Path | None,
    seen: dict[str, str | None],
) -> PurgeReport:
    from deeptutor.services.responsibility.study_review_errors import StudyReviewConflict
    from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

    named = sorted({account for account in accounts})
    if not named or not all(_text(account) for account in named):
        raise Refused("no_account_named")
    paths = _home_paths(home)
    with _store_lock(paths):
        record = _read_operator_record(operator_record)
        copy = _identify(paths, copy_argument, action="purge", named=frozenset(named))
        seen["generation"] = copy.generation
        source = _verify_identity(paths)
        owner_hash = _owner_hash(paths)
        members = _members(copy)
        try:
            schema, owners = StudyReviewLedger.inspect_copy(copy.path)
        except (StudyReviewConflict, sqlite3.Error, OSError):
            # The copy's owners cannot be read, so the cross-check cannot run. Only deletion
            # evidence may then justify marking the recovery set for deletion (OD-5): every
            # named account needs the verified operator record and no current native record.
            listed_unread = set(record or ())
            for account in named:
                if account in source.ids:
                    raise Refused("account_still_current")
                if account not in listed_unread:
                    raise Refused("no_evidence")
            return _unsafe(paths, copy, members, owner_hash, named, schema=None)
        if schema not in {"pre_upgrade": {"v1", "v2"}, "cold_backup": {"v3"}}[copy.generation]:
            raise Refused("generation_unknown")  # as fence-restore: refused, never deleted
        # Verify before any write. Every owner that is not named for purge must still have a
        # current native record, so a wrong or empty identity source is caught.
        # The owners of a cold backup include those named on its paired Practice inventory files.
        others = (owners | _practice_owners(copy)) - set(named)
        if any(owner not in source.ids for owner in others):
            raise Refused("identity_mismatch")
        # An empty file or an empty cross-check proves nothing on its own: every named account
        # then needs the verified operator record.
        vacuous = not others or not source.records
        listed = set(record or ())
        holders = StudyReviewLedger.live_owners(paths.store)
        for account in named:
            if account in source.ids:
                raise Refused("account_still_current")  # a current record is not erasure evidence
            if account in listed:
                continue
            if vacuous or holders is None or account in holders:
                raise Refused("no_evidence")  # a missing review row is never evidence
        if _shared_practice_backup(copy, set(named)):
            # AVEN cannot purge a shared Practice backup, and deleting it would damage the
            # cut of the other owner: the whole affected cut is retired (OD-5).
            return _unsafe(paths, copy, members, owner_hash, named, schema=schema)
        _mark_pending(paths, copy, "purge", named)
        try:
            result = StudyReviewLedger.purge_copy(copy.path, named)
        except (StudyReviewConflict, sqlite3.Error, OSError):
            return _unsafe(paths, copy, members, owner_hash, named, schema=schema)
        _crash("after_copy_commit")
        try:
            _, remaining = StudyReviewLedger.inspect_copy(copy.path)
        except (StudyReviewConflict, sqlite3.Error, OSError):
            return _unsafe(paths, copy, members, owner_hash, named, schema=schema)
        if remaining & set(named):
            return _unsafe(paths, copy, members, owner_hash, named, schema=schema)
        _dispose(copy, members, set(named), safe=True)
        _update_inventory(
            paths,
            copy,
            members,
            purged_at=datetime.now(timezone.utc).date().isoformat(),
            purged_accounts=(copy.entry or {}).get("purged_accounts", 0) + result["accounts"],
        )
        report = PurgeReport(
            "purged",
            copy.generation,
            result["schema"],
            result["accounts"],
            result["rows"],
            members,
            [owner_hash(account) for account in named],
            owner_hash,
            len(named),
        )
        _log_purge(report)
        return report


def _unsafe(paths, copy, members, owner_hash, named, *, schema) -> PurgeReport:
    """No safe purge could be established, or the Practice backup is shared: the affected cut is
    retired (OD-5). Mark every file of the cut `delete` and the entry retired (`delete_marked_at`,
    never accepted for a restore again); nothing is written to the copy. Retire other cuts
    that depend on a file marked for deletion without changing their other dispositions."""
    _dispose(copy, members, set(named), safe=False)
    retired_at = datetime.now(timezone.utc).date().isoformat()
    retiring_files = {
        _backup_identity(member.path)[0] for member in members if member.disposition == "delete"
    }
    for entry in (copy.inventory or {}).get("backups", ()):
        if entry is not copy.entry and any(
            _listed_file_key(member) in retiring_files for member in entry["files"]
        ):
            entry.setdefault("delete_marked_at", retired_at)
    _update_inventory(paths, copy, members, delete_marked_at=retired_at)
    report = PurgeReport(
        "delete_required",
        copy.generation,
        schema,
        0,
        0,
        members,
        [owner_hash(account) for account in named],
        owner_hash,
        len(named),
    )
    _log_purge(report)
    return report


def _log_purge(report: PurgeReport) -> None:
    counts: dict[str, int] = {name: 0 for name in sorted(_DISPOSITIONS)}
    for member in report.members:
        counts[member.disposition] += 1
    logger.info(
        "study_review.copy_purged",
        extra={
            "event": "study_review.copy_purged",
            "outcome": report.outcome,
            "copy_generation": report.generation,
            "schema": report.schema,
            "accounts": report.accounts,
            "named": report.named,
            "owner_hashes": report.owner_hashes,
            "rows": report.rows,
            "sidecars": sum(member.role == "sidecar" for member in report.members),
            "practice_backups": sum(member.role == "practice" for member in report.members),
            "dispositions": counts,
        },
    )


# -- fence-restore ------------------------------------------------------------------------------


def fence_restore_run(home: Path, copy_argument: Path, operator_record: Path | None) -> dict:
    """Reapply the current erasure set to a stopped copy before it is restored (5.3).

    The current erasure set is the union of owners erased from the live store, owners without a
    current native record in the verified identity source, and owners named in the operator
    record. For a cold backup the owners are those of the study-review copy and those named on
    its paired Practice inventory files, so a Practice-only owner is checked against the
    identity source and the operator record (the live-store absence source applies only to
    owners that held study-review records). When the erasure set or the cut cannot be
    established, nothing is written.
    """
    from deeptutor.services.responsibility.study_review_errors import StudyReviewConflict
    from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

    paths = _home_paths(home)
    with _store_lock(paths):
        record = _read_operator_record(operator_record)
        copy = _identify(paths, copy_argument, action="fence")
        source = _verify_identity(paths)
        try:
            schema, owners = StudyReviewLedger.inspect_copy(copy.path)
        except (StudyReviewConflict, sqlite3.Error, OSError):
            raise Refused("copy_incompatible") from None
        if schema not in {"pre_upgrade": {"v1", "v2"}, "cold_backup": {"v3"}}[copy.generation]:
            raise Refused("generation_unknown")
        now = time.time()
        live = StudyReviewLedger.read_live_holdings(paths.store, now)
        practice_owners = _practice_owners(copy)
        every_owner = owners | practice_owners
        # An empty file, or one that holds none of the copy's owners, cannot say who was erased
        # (it may belong to another home): the operator record is then the only source.
        trusted = bool(source.records) and (not every_owner or bool(every_owner & source.ids))
        if (not trusted or live is None) and record is None:
            raise Refused("erasure_set_unavailable")
        named = set(record or ())
        identity_absent = (every_owner - source.ids) if trusted else set()
        # Absence from the live store only says something about an owner that held study-review
        # records: it is scoped to the study-review copy's owners.
        live_absent = (
            (owners - {owner for owner, _ in live.values()}) if live is not None else set()
        )
        # The absent-owner guard (more than max(2, 10 %) of the copy's owners absent and not
        # named by the operator record) also covers the identity source, so a wrong source that
        # happens to hold one of the copy's owners cannot erase the rest.
        if len((identity_absent | live_absent) - named) > max(2, len(every_owner) // 10):
            raise Refused("absent_owner_guard")
        erased = named | identity_absent
        verified = 0
        re_established = False
        if copy.generation == "cold_backup":
            re_established = "pending" in (copy.entry or {})
            verified = _check_recovery_set(copy, erased | live_absent, record)
            _mark_pending(paths, copy, "fence")
        try:
            counts = StudyReviewLedger.fence_copy(
                copy.path, live=live, erased_owners=erased, now=now, live_path=paths.store
            )
        except StudyReviewConflict as error:
            raise Refused(
                "absent_owner_guard" if "absent" in str(error) else "copy_unsafe"
            ) from None
        except (sqlite3.Error, OSError):
            raise Refused("copy_unsafe") from None
        if copy.generation == "cold_backup":
            _crash("after_copy_commit")
            try:
                _, remaining = StudyReviewLedger.inspect_copy(copy.path)
            except (StudyReviewConflict, sqlite3.Error, OSError):
                raise Refused("copy_unsafe") from None
            if remaining & (erased | live_absent):
                raise Refused("copy_unsafe")
            members = _members(copy)
            _carry_dispositions(copy, members)
            _update_inventory(
                paths,
                copy,
                members,
                fenced_at=datetime.now(timezone.utc).date().isoformat(),
            )
            counts = {
                **counts,
                "verified_files": verified,
                "re_established": re_established,
                "paired_owners": len(practice_owners),
                "practice_only_owners": len(practice_owners - owners),
            }
        return counts


def _file_is_locked(path: Path) -> bool:
    """Whether another process holds a SQLite lock on the file (a probe that never writes).

    SQLite's byte-range locks sit at 0x40000000: PENDING, RESERVED, then the SHARED range.
    An exclusive probe of the whole range fails while any reader or writer holds one. On POSIX
    a read-only descriptor can probe the writer's PENDING and RESERVED bytes. An unexpected
    error counts as locked.
    """
    base = 0x40000000
    if os.name == "nt":
        import msvcrt

        try:
            with path.open("r+b", buffering=0) as handle:
                handle.seek(base)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 512)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 512)
            return False
        except OSError:
            return True
    import fcntl

    try:
        try:
            handle, mode, length = path.open("r+b"), fcntl.LOCK_EX, 512
        except PermissionError:
            handle, mode, length = path.open("rb"), fcntl.LOCK_SH, 2
        with handle:
            try:
                fcntl.lockf(handle, mode | fcntl.LOCK_NB, length, base, os.SEEK_SET)
            except OSError:
                return True
            fcntl.lockf(handle, fcntl.LOCK_UN, length, base, os.SEEK_SET)
            return False
    except OSError:
        return True


def _require_cold(path: Path) -> None:
    """A paired file is cold: no hot journal, no `-wal` content, no lock held on it."""
    for suffix in ("-journal", "-wal"):
        sidecar = path.with_name(path.name + suffix)
        if os.path.lexists(sidecar) and (suffix == "-journal" or sidecar.stat().st_size):
            raise Refused("copy_not_cold")
    if _file_is_locked(path):
        raise Refused("copy_not_cold")


def _check_recovery_set(copy: _Copy, erasure: set[str], record: _OperatorRecord | None) -> int:
    """A cold restore is blocked while its recovery set still holds something that must go, or
    cannot be proved to be the approved cut. Nothing is written. Returns the number of retained
    files whose digest and coldness were verified (the copy and each paired Practice backup).
    """
    entry = copy.entry or {}
    files = entry.get("files", ())
    # A retired cut is never accepted again, whatever its files read now.
    if "delete_marked_at" in entry:
        raise Refused("recovery_set_marked_for_deletion")
    # Earlier versions could retire just one cut while another still listed its removed files.
    retired_files = {
        _listed_file_key(member)
        for other in (copy.inventory or {}).get("backups", ())
        if other is not entry and "delete_marked_at" in other
        for member in other["files"]
        if member.get("disposition") in ("delete", "deleted")
    }
    if retired_files and any(_listed_file_key(member) in retired_files for member in files):
        raise Refused("recovery_set_marked_for_deletion")
    for member in files:
        if os.path.lexists(member["path"]) and member.get("disposition") in ("delete", "deleted"):
            raise Refused("recovery_set_marked_for_deletion")
    for member in files:
        if member["role"] != "practice":
            continue
        exists = os.path.lexists(member["path"])
        owner_erased = member["owner_id"] in erasure
        if owner_erased and exists:
            raise Refused("practice_backup_of_erased_owner")
        if not owner_erased and not exists:
            raise Refused("inventory_mismatch")
    # Every paired file is cold before the live set is replaced, then compared with the
    # approved inventory. Sidecars are volatile: their coldness is what matters, not their bytes.
    retained = [
        member
        for member in files
        if member["role"] != "sidecar" and os.path.lexists(member["path"])
    ]
    for member in retained:
        _require_cold(_listed_path(member))
    verified = 0
    for member in retained:
        path = _listed_path(member)
        # The copy's own digest was compared at identification (or is re-derived by the re-run of
        # an interrupted command); every paired Practice backup is compared here.
        if path == copy.path and "pending" in entry:
            continue
        if path != copy.path and _sha256(path) != member["sha256"]:
            raise Refused("inventory_mismatch")
        verified += 1
    # A deleted file (or a retired cut) needs the operator's confirmation of the disposition.
    deleted = any(
        member["role"] != "sidecar"
        and (
            member.get("disposition") in ("delete", "deleted")
            or not os.path.lexists(member["path"])
        )
        for member in files
    )
    if deleted:
        listed = next(
            member["sha256"]
            for member in files
            if member["role"] == "study_review" and _listed_path(member) == copy.path
        )
        confirmed = {(item["cut_at"], item["sha256"]) for item in getattr(record, "confirmed", ())}
        if (entry["cut_at"], listed) not in confirmed:
            raise Refused("disposition_unconfirmed")
    return verified


@dataclass(frozen=True)
class RestoreManifest:
    files: dict[str, str]
    practice: dict[tuple[str, str], str]


@dataclass(frozen=True)
class RestoreAuthority:
    generation: str
    allowed: frozenset[tuple[str, str]]
    erased: frozenset[str]
    practice: dict[tuple[str, str], Path]


@dataclass(frozen=True)
class RestoreInspection:
    generation: str
    owner_epoch: int
    covered: int
    matched: int
    pending: int
    eligible: bool


def _review_restore_members(cut: Path, manifest: RestoreManifest, authority: RestoreAuthority):
    core = {_STORE_NAME, "responsibilities.sqlite3"}
    pairs = set(manifest.practice.values())
    if (
        manifest.practice.keys() != authority.practice.keys()
        or len(pairs) != len(manifest.practice)
        or pairs & core
        or set(manifest.files) != core | pairs
    ):
        raise Refused("inventory_mismatch")
    if any(owner in authority.erased for owner, _ in manifest.practice):
        raise Refused("practice_backup_of_erased_owner")
    for name, expected in manifest.files.items():
        member = cut / name
        if (
            member.parent != cut
            or member.name != name
            or member.is_symlink()
            or not member.is_file()
            or member.stat().st_nlink != 1
            or not _HEX64.fullmatch(expected)
        ):
            raise Refused("inventory_mismatch")
        _require_cold(member)
        if _sha256(member) != expected:
            raise Refused("inventory_mismatch")


def _review_restore_links(links, stores):
    from deeptutor.app.study_review_checks import PracticeCheckPort

    matched, resolved = 0, []
    for link in links:
        pair = (link["owner_id"], link["workspace_id"])
        if pair not in stores:
            raise Refused("inventory_mismatch")
        try:
            event = stores[pair].read_event(link["native_request_id"])
            if link["state"] == "refused" and event is None:
                continue
            if event is None or link["state"] == "refused":
                raise Refused("native_audit_incomplete")
            self_report = bool(link["self_report"])
            outcome = PracticeCheckPort.event_view(event, self_report=self_report)
            assert outcome is not None
            outcome["correct"] = None if self_report else outcome["correct"]
            if (
                event["entry_id"] != link["entry_id"]
                or event["outcome"].get("self_report", False) != self_report
                or event["outcome"].get("origin") != json.loads(link["origin_json"])
                or outcome["rating"] != link["rating"]
            ):
                raise Refused("native_audit_mismatch")
            if link["state"] == "pending":
                if event["answer"] != link["pending_answer"]:
                    raise Refused("native_audit_mismatch")
                resolved.append(link)
            elif any(link[key] != value for key, value in outcome.items()):
                raise Refused("native_audit_mismatch")
            matched += 1
        except (OSError, sqlite3.Error, ValueError, LookupError):
            raise Refused("native_audit_incomplete") from None
    if matched == 0:
        raise Refused("native_audit_incomplete")
    return matched, resolved


def _review_restore_routines(grants, original_stores, current_stores, authority):
    from deeptutor.app.study_review_learning_source import practice_review_copy_digest
    from deeptutor.app.study_review_source import StudySourceUnavailable

    for row in grants:
        owner = row["owner_id"]
        scope = (owner, row["workspace_id"])
        if owner in authority.erased:
            raise Refused("recovery_set_marked_for_deletion")
        if row["state"] == "revoked":
            continue
        if scope not in authority.allowed:
            raise Refused("routine_custody_unavailable")
        try:
            pin = json.loads(row["config"])["pin"]
            for stores in (original_stores, current_stores):
                if practice_review_copy_digest(*scope, pin, store=stores[scope]) != pin["digest"]:
                    raise Refused("routine_custody_unavailable")
        except (StudySourceUnavailable, sqlite3.Error, OSError, ValueError, LookupError):
            raise Refused("routine_custody_unavailable") from None


def _review_restore_sources(revisions, original_stores, current_stores, authority):
    from deeptutor.app.study_review_learning_source import practice_review_copy_digest
    from deeptutor.app.study_review_source import StudySourceUnavailable

    for row in revisions:
        pair = (row["owner_id"], row["workspace_id"])
        if pair[0] in authority.erased:
            raise Refused("recovery_set_marked_for_deletion")
        if row["retired_at"] is not None or row["item_retired_at"] is not None:
            continue
        if pair not in authority.allowed:
            raise Refused("authority_unavailable")
        try:
            pin = json.loads(row["source"])
            for stores in (original_stores, current_stores):
                if practice_review_copy_digest(*pair, pin, store=stores[pair]) != pin["digest"]:
                    raise Refused("source_custody_unavailable")
            if row["result"] is not None and not isinstance(json.loads(row["result"]), dict):
                raise Refused("source_custody_unavailable")
        except (StudySourceUnavailable, sqlite3.Error, OSError, ValueError, LookupError):
            raise Refused("source_custody_unavailable") from None


def _read_restore_authority(read_authority):
    if not callable(read_authority):
        raise Refused("authority_unavailable")
    try:
        evidence = read_authority()
        if not isinstance(evidence, RestoreAuthority):
            raise Refused("authority_unavailable")
        authority = RestoreAuthority(
            evidence.generation,
            frozenset(evidence.allowed),
            frozenset(evidence.erased),
            {scope: Path(path).absolute() for scope, path in evidence.practice.items()},
        )
    except (OSError, ValueError, TypeError, AttributeError, LookupError):
        raise Refused("authority_unavailable") from None
    if authority.allowed - authority.practice.keys() or any(
        owner in authority.erased for owner, _ in authority.allowed
    ):
        raise Refused("authority_unavailable")
    return authority


def stage_canonical_restore(
    cut: Path,
    live: Path,
    manifest: RestoreManifest,
    read_authority: Callable[[], RestoreAuthority],
    staging: Path,
) -> RestoreInspection:
    """Stage a synthetic cut with a fresh, independently read control snapshot.

    The reader resolves the current grant, erasure and scoped Practice inventory
    independently of the cut. It is called while maintenance holds the owners
    and the native control arbiter, and rechecked under the database writer
    fences through staging. This operation exposes no live installation path.
    """
    from deeptutor.app.study_review_learning_source import current_practice_members
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.responsibility.review_maintenance import (
        is_indirect_review_path,
        review_maintenance,
    )
    from deeptutor.services.responsibility.study_review_errors import StudyReviewMaintenanceError

    cut, live, staging = (Path(arg).absolute() for arg in (cut, live, staging))
    if (
        len({cut.resolve(), live.resolve(), staging.resolve()}) != 3
        or not cut.is_dir()
        or not live.is_dir()
        or not staging.parent.is_dir()
        or staging.exists()
        or any(
            is_indirect_review_path(parent)
            for root in (cut, live, staging)
            for parent in (root, *root.parents)
        )
    ):
        raise Refused("authority_unavailable")
    try:
        with review_maintenance(live):
            authority = _read_restore_authority(read_authority)
            _review_restore_members(cut, manifest, authority)
            cut_root = cut.resolve()
            if any(path.resolve().is_relative_to(cut_root) for path in authority.practice.values()):
                raise Refused("authority_unavailable")
            current = current_practice_members(authority.practice)
            with (
                ResponsibilityOwner.fence_review_participants(
                    (live / _STORE_NAME, live / "responsibilities.sqlite3")
                ),
                ResponsibilityOwner.fence_review_participants(current.values(), practice=True),
            ):
                if _read_restore_authority(read_authority) != authority:
                    raise Refused("authority_unavailable")
                return _stage_fenced_canonical_restore(
                    cut, live, manifest, authority, read_authority, staging
                )
    except StudyReviewMaintenanceError as error:
        raise Refused(error.reason) from None


def _stage_fenced_canonical_restore(cut, live, manifest, authority, read_authority, staging):
    from deeptutor.app.study_review_checks import PracticeCheckPort
    from deeptutor.services.practice.storage import PracticeStore
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.responsibility.study_review_errors import StudyReviewConflict

    try:
        current = ResponsibilityOwner.stopped_canonical_review(live)
        original = ResponsibilityOwner.stopped_canonical_review(cut)
        if not current or not original or current.generation != authority.generation:
            raise Refused("authority_unavailable")
        if original.generation != current.generation:
            raise Refused("inventory_mismatch")
        routines = original.routine_snapshot()
        if current.routine_snapshot() != routines:
            raise Refused("routine_custody_unavailable")
        current_rows, original_rows = current.restore_snapshot(), original.restore_snapshot()
    except (StudyReviewConflict, sqlite3.Error, OSError):
        raise Refused("authority_unavailable") from None

    # A rollback that drops accepted commands or cost requires an explicit loss policy.
    revisions = {
        (row["owner_id"], row["workspace_id"], row["id"], row["revision"])
        for row in original_rows["revisions"]
    }
    cancellations = current_rows["commands"] - original_rows["commands"]
    original_command_keys = {row[:3] for row in original_rows["commands"]}
    if (
        not current_rows["usage"] <= original_rows["usage"]
        or any(
            action != "cancel" or (owner, workspace, review, revision) not in revisions
            for owner, workspace, _, _, review, revision, action, _ in cancellations
        )
        or any(row[:3] in original_command_keys for row in cancellations)
    ):
        raise Refused("post_cut_evidence_unavailable")
    original_native = {(row["native_request_id"], row["state"]) for row in original_rows["links"]}
    if any(
        (row["native_request_id"], row["state"]) not in original_native
        for row in current_rows["links"]
        if row["state"] != "pending"
    ):
        raise Refused("post_cut_evidence_unavailable")
    cancelled = {
        (row["id"], row["revision"])
        for row in current_rows["revisions"]
        if row["status"] == "cancelled" or row["stop_target"] == "cancelled"
    }
    stores = {pair: PracticeStore(cut / name) for pair, name in manifest.practice.items()}
    current_stores = {pair: PracticeStore(path) for pair, path in authority.practice.items()}
    _review_restore_routines(routines["grants"], stores, current_stores, authority)
    _review_restore_sources(original_rows["revisions"], stores, current_stores, authority)
    matched, resolved = _review_restore_links(original_rows["links"], stores)
    if any(
        _sha256(authority.practice[pair]) != manifest.files[name]
        for pair, name in manifest.practice.items()
    ):
        raise Refused("post_cut_evidence_unavailable")
    with tempfile.TemporaryDirectory(dir=staging.parent, prefix=".review-restore-") as work:
        payload = Path(work) / "participants"
        payload.mkdir(mode=0o700)
        for name, expected in manifest.files.items():
            dest = payload / name
            shutil.copyfile(cut / name, dest)
            if _sha256(dest) != expected:
                raise Refused("inventory_mismatch")
        staged = ResponsibilityOwner.stopped_canonical_review(payload)
        if staged is None:
            raise Refused("inventory_mismatch")
        for link in resolved:
            pair = (link["owner_id"], link["workspace_id"])
            result = PracticeCheckPort.reconcile_stopped_copy(
                staged, link, PracticeStore(payload / manifest.practice[pair])
            )
            if result.kind != "recorded" or result.integrity is not None:
                raise Refused("native_audit_incomplete")
        generation, epoch = staged.fence_staged_restore(
            cancelled,
            cancellations,
            authority.allowed,
            now=time.time(),
            prior_epoch=current_rows["epoch"],
        )
        if _read_restore_authority(read_authority) != authority:
            raise Refused("authority_unavailable")
        payload.rename(staging)
    return RestoreInspection(generation, epoch, len(original_rows["links"]), matched, 0, True)


# -- commands -------------------------------------------------------------------------------------


def _home() -> Path:
    from deeptutor.runtime.home import get_runtime_home

    return get_runtime_home()


def register(app: typer.Typer) -> None:
    @app.command("fence-restore")
    def fence_restore(
        copy: Path = typer.Argument(..., help="A stopped pre-upgrade copy or v3 cold backup."),
        operator_record: Path | None = typer.Option(
            None,
            "--operator-record",
            help="JSON record of accounts the operator erased (may list none).",
        ),
    ) -> None:
        """Fence a stopped copy before it is restored; reapplies current erasures. Counts only."""
        try:
            counts = fence_restore_run(_home(), copy, operator_record)
        except Refused as refusal:
            typer.echo(f"Refused: {refusal.code}", err=True)
            raise typer.Exit(2) from None
        typer.echo(
            f"Fenced copy: cancelled {counts['cancelled']}, retired {counts['retired']}, "
            f"erased {counts['erased_owners']} owner(s) with {counts['erased_reviews']} review(s)."
        )
        if "verified_files" in counts:
            typer.echo(
                f"Recovery set verified: {counts['verified_files']} retained file(s) cold with "
                f"matching digests; {counts['paired_owners']} paired Practice owner(s), "
                f"{counts['practice_only_owners']} without study-review rows."
            )
            if counts["re_established"]:
                typer.echo("Study-review copy re-established from its intent marker.")

    @app.command("purge-copy")
    def purge_copy(
        copy: Path = typer.Argument(..., help="A stopped pre-upgrade copy or v3 cold backup."),
        account: list[str] = typer.Option(
            ..., "--account", help="An erased account id to purge (repeat for several)."
        ),
        operator_record: Path | None = typer.Option(
            None,
            "--operator-record",
            help="JSON record naming each erased account, its date and the verifying operator.",
        ),
    ) -> None:
        """Remove erased accounts from a stopped retained copy; keeps its schema. Counts only."""
        try:
            report = purge_copy_run(_home(), copy, account, operator_record)
        except Refused as refusal:
            typer.echo(f"Refused: {refusal.code}", err=True)
            raise typer.Exit(2) from None
        if report.outcome == "purged":
            typer.echo(
                f"Purged {report.accounts} of {report.named} named account(s) from the "
                f"{report.generation} copy (schema {report.schema}): {report.rows} row(s) removed."
            )
        else:
            typer.echo(
                "A safe purge could not be established: delete the recovery set within the "
                "erasure window.",
                err=True,
            )
        _print_inventory(report.members, report.hash_of)
        if report.generation == "cold_backup":
            typer.echo("Cut: retired" if report.outcome != "purged" else "Cut: kept")
        if report.outcome != "purged":
            raise typer.Exit(1)


__all__ = ["register"]
