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
import sqlite3
import stat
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


def _read_operator_record(path: Path | None) -> dict[str, dict] | None:
    """The verified operator record: owners the operator erased in the deployment's account
    administration. It may list nobody, which attests that nobody was erased since the cut."""
    if path is None:
        return None
    document = _strict_json(path, "operator_record_invalid")
    entries = document.get("erased") if isinstance(document, dict) else None
    if (
        not isinstance(entries, list)
        or set(document) - {"version", "erased"}
        or document.get("version", 1) != 1
    ):
        raise Refused("operator_record_invalid")
    record: dict[str, dict] = {}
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
    return record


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
            - {"cut_at", "files", "purged_at", "purged_accounts", "fenced_at", "delete_marked_at"}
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


def _identify(paths: _Home, argument: Path) -> _Copy:
    """Identify the stopped copy and its backup generation; this is also the wrong-home guard.

    A ``<store>.pre-v3-<UTC stamp>`` copy must sit beside this home's live store. A cold backup
    may live anywhere (a real path, no symlink) but must be listed, with the same path and
    SHA-256, in this home's ``study-review-backups.json``. Anything else is refused.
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
                    if _sha256(path) != member["sha256"]:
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


def _members(copy: _Copy) -> list[_Member]:
    """The coordinated recovery set as it stands before the run: the copy, each SQLite sidecar
    present, and (for a cold backup) the sidecars and paired Practice backups its inventory lists."""
    members = [_Member("study_review", copy.path)]
    seen = {copy.path}
    for sidecar in copy.sidecars:
        members.append(_Member("sidecar", sidecar))
        seen.add(sidecar)
    for member in (copy.entry or {}).get("files", ()):
        path = (
            _real(Path(member["path"])) if os.path.lexists(member["path"]) else Path(member["path"])
        )
        if member["role"] == "study_review" or path in seen:
            continue
        seen.add(path)
        members.append(_Member(member["role"], path, member.get("owner_id")))
    return members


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
        elif member.owner_id in purged or previous.get(member.path) == "delete":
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
    _write_inventory(paths, copy.inventory)


def _print_inventory(members: list[_Member], owner_hash) -> None:
    typer.echo("Recovery set:")
    for member in members:
        label = {
            "study_review": "study-review copy",
            "sidecar": "sidecar",
            "practice": "practice backup",
        }[member.role]
        who = f"  owner {owner_hash(member.owner_id)}" if member.owner_id else ""
        typer.echo(f"  {label}  {member.path.name}{who}  {member.disposition}")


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
        copy = _identify(paths, copy_argument)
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
        others = owners - set(named)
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
        try:
            result = StudyReviewLedger.purge_copy(copy.path, named)
        except (StudyReviewConflict, sqlite3.Error, OSError):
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
    """No safe purge could be established: the copy or its coordinated recovery set is deleted
    by the runbook (OD-5). Mark every file `delete`; nothing is written to the copy."""
    _dispose(copy, members, set(named), safe=False)
    _update_inventory(
        paths, copy, members, delete_marked_at=datetime.now(timezone.utc).date().isoformat()
    )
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
    record. When it cannot be established, nothing is written.
    """
    from deeptutor.services.responsibility.study_review_errors import StudyReviewConflict
    from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

    paths = _home_paths(home)
    with _store_lock(paths):
        record = _read_operator_record(operator_record)
        copy = _identify(paths, copy_argument)
        source = _verify_identity(paths)
        try:
            schema, owners = StudyReviewLedger.inspect_copy(copy.path)
        except (StudyReviewConflict, sqlite3.Error, OSError):
            raise Refused("copy_incompatible") from None
        if schema not in {"pre_upgrade": {"v1", "v2"}, "cold_backup": {"v3"}}[copy.generation]:
            raise Refused("generation_unknown")
        now = time.time()
        live = StudyReviewLedger.read_live_holdings(paths.store, now)
        # An empty file, or one that holds none of the copy's owners, cannot say who was erased
        # (it may belong to another home): the operator record is then the only source.
        trusted = bool(source.records) and (not owners or bool(owners & source.ids))
        if (not trusted or live is None) and record is None:
            raise Refused("erasure_set_unavailable")
        named = set(record or ())
        identity_absent = (owners - source.ids) if trusted else set()
        live_absent = (
            (owners - {owner for owner, _ in live.values()}) if live is not None else set()
        )
        # The absent-owner guard (more than max(2, 10 %) of the copy's owners absent and not
        # named by the operator record) also covers the identity source, so a wrong source that
        # happens to hold one of the copy's owners cannot erase the rest.
        if len((identity_absent | live_absent) - named) > max(2, len(owners) // 10):
            raise Refused("absent_owner_guard")
        erased = named | identity_absent
        if copy.generation == "cold_backup":
            _check_recovery_set(copy, erased | live_absent)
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
            members = _members(copy)
            _carry_dispositions(copy, members)
            _update_inventory(
                paths,
                copy,
                members,
                fenced_at=datetime.now(timezone.utc).date().isoformat(),
            )
        return counts


def _check_recovery_set(copy: _Copy, erasure: set[str]) -> None:
    """A cold restore is blocked while its recovery set still holds something that must go."""
    for member in (copy.entry or {}).get("files", ()):
        exists = os.path.lexists(member["path"])
        if exists and member.get("disposition") == "delete":
            raise Refused("recovery_set_marked_for_deletion")
        if exists and member["role"] == "practice" and member.get("owner_id") in erasure:
            raise Refused("practice_backup_of_erased_owner")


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
        if report.outcome != "purged":
            raise typer.Exit(1)


__all__ = ["register"]
