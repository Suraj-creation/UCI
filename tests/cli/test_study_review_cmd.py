"""T18 (OD-5, AC-66): `deeptutor study-review purge-copy` and `fence-restore`.

A seeded deployment home holds a live v3 store, a v2 pre-upgrade copy beside it, and v3 cold
backups listed in the home's `study-review-backups.json` with sidecars and paired Practice
backups. Identity is the real identity module over an isolated home, bootstrap admin included.
"""

from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor_cli.main import app
from tests.multi_user.conftest import mu_isolated_root  # noqa: F401  (fixture)
from tests.responsibility.test_study_review_ledger import (
    CRITERIA,
    MODEL,
    SOURCE,
    legacy_store,
    seed_v3_rows,
    shape_of,
)
from tests.utils.filesystem import assert_private_file, create_test_link, restrict_fixture_directory

runner = CliRunner()
LOG = "deeptutor_cli.study_review_cmd"
V2_CLAIM = """SELECT i.id FROM study_review_items AS i
   JOIN study_review_revisions AS r ON r.id=i.id AND r.revision=i.latest_revision
   WHERE i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL AND r.attempts<3
   AND (r.status='queued' OR (r.status='working' AND r.lease_expires_at<=?))"""
TITLE = "Private recap of the learner"


@dataclass
class Deployment:
    home: Path
    directory: Path
    live: Path
    users_file: Path
    ids: dict
    monkeypatch: pytest.MonkeyPatch

    # -- identity -------------------------------------------------------------------------

    def keep_only(self, *names):
        """Rewrite users.json so only these accounts are current (the others were erased)."""
        data = json.loads(self.users_file.read_text())
        self.users_file.write_text(json.dumps({n: r for n, r in data.items() if n in names}))

    def write_users(self, text: str):
        self.users_file.write_text(text)

    # -- stores ---------------------------------------------------------------------------

    def v2_copy(self, *names):
        """A v2 store of these members, upgraded in place: the live store is v3 afterwards and a
        `.pre-v3-*` copy of the v2 file sits beside it."""
        legacy_store(self.live, items=tuple(f"r-{n}" for n in names))
        with closing(sqlite3.connect(self.live)) as raw:
            for n in names:
                raw.execute(
                    "UPDATE study_review_items SET owner_id=?, title=? WHERE id=?",
                    (self.ids[n], TITLE, f"r-{n}"),
                )
            raw.commit()
        StudyReviewLedger(self.live)
        [copy] = sorted(self.directory.glob("study-reviews-v1.sqlite3.pre-v3-*"))
        return copy

    def v3_live(self, *names):
        ledger = StudyReviewLedger(self.live)
        for n in names:
            record = ledger.admit(
                self.ids[n], "", f"cmd-{n}", SOURCE, TITLE, CRITERIA, MODEL, retention_seconds=10**9
            )
            seed_v3_rows(self.live, self.ids[n], record["id"])
        return ledger

    def cold(self, name="cut-1", *, practice=(), sidecars=("-shm",), delete_listed=False):
        """A cold cut of the live v3 store outside the store directory, with sidecars and
        paired Practice backups, and the home's inventory entry for it."""
        directory = self.home / "cold" / name
        directory.mkdir(parents=True)
        target = directory / "study-reviews-v1.sqlite3"
        with closing(sqlite3.connect(self.live)) as origin, closing(sqlite3.connect(target)) as c:
            origin.backup(c)
        files = [self._listed("study_review", target)]
        for suffix in sidecars:
            sidecar = Path(str(target) + suffix)
            sidecar.write_bytes(b"")
            files.append(self._listed("sidecar", sidecar))
        for n in practice:
            backup = directory / f"chat_history-{n}.db"
            backup.write_bytes(f"practice of {n}".encode())
            entry = self._listed("practice", backup)
            entry.update(owner_id=self.ids[n], workspace_id="ws")
            if delete_listed:
                entry["disposition"] = "delete"
            files.append(entry)
        self.add_inventory({"cut_at": "2026-11-26T10:00:00Z", "files": files})
        return target

    @staticmethod
    def _listed(role, path):
        return {
            "role": role,
            "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    @property
    def inventory_path(self):
        return self.directory / "study-review-backups.json"

    def add_inventory(self, entry, mode=0o600):
        path = self.inventory_path
        document = json.loads(path.read_text()) if path.exists() else {"version": 1, "backups": []}
        document["backups"].append(entry)
        path.write_text(json.dumps(document))
        path.chmod(mode)

    def inventory(self):
        return json.loads(self.inventory_path.read_text())

    def relist(self, copy):
        """Re-list a changed cold copy's SHA-256 so it still passes the inventory check."""
        document = self.inventory()
        for backup in document["backups"]:
            for member in backup["files"]:
                if member["role"] == "study_review" and Path(member["path"]) == Path(copy):
                    member["sha256"] = hashlib.sha256(Path(copy).read_bytes()).hexdigest()
        self.inventory_path.write_text(json.dumps(document))
        self.inventory_path.chmod(0o600)

    def record(self, *names, date="2026-11-26", file="operator-record.json", confirm=None):
        """The operator record; `confirm=<cut index>` makes it version 2, confirming that cut's
        disposition as the inventory lists it now (its `cut_at` and study-review SHA-256)."""
        document = {
            "erased": [
                {"owner_id": self.ids[n], "erased_on": date, "verified_by": "ops-admin"}
                for n in names
            ]
        }
        if confirm is not None:
            entry = self.inventory()["backups"][confirm]
            sha = next(f["sha256"] for f in entry["files"] if f["role"] == "study_review")
            document = {
                "version": 2,
                **document,
                "disposition_confirmed": [
                    {
                        "cut_at": entry["cut_at"],
                        "sha256": sha,
                        "confirmed_by": "ops-admin",
                        "confirmed_on": date,
                    }
                ],
            }
        path = self.home / file
        path.write_text(json.dumps(document))
        return path

    def snapshot(self):
        """Every file of the cuts and of the store directory (inventory included) with its bytes,
        the lock file aside."""
        return {
            str(p.relative_to(self.home)): p.read_bytes()
            for root in (self.home / "cold", self.directory)
            if root.exists()
            for p in root.rglob("*")
            if p.is_file() and p.name != "study-reviews.lock"
        }

    def practice_file(self, name, cut=0):
        entry = self.inventory()["backups"][cut]
        return next(
            Path(f["path"])
            for f in entry["files"]
            if f["role"] == "practice" and f["owner_id"] == self.ids[name]
        )

    # -- running --------------------------------------------------------------------------

    def purge(self, copy, *names, record=None, raw=()):
        args = ["study-review", "purge-copy", str(copy)]
        for n in names:
            args += ["--account", self.ids.get(n, n)]
        for extra in raw:
            args += ["--account", extra]
        if record is not None:
            args += ["--operator-record", str(record)]
        return runner.invoke(app, args)

    def fence(self, copy, record=None):
        args = ["study-review", "fence-restore", str(copy)]
        if record is not None:
            args += ["--operator-record", str(record)]
        return runner.invoke(app, args)

    def listing(self):
        """Every file of the store directory except the lock file the command itself takes."""
        return sorted(
            str(p.relative_to(self.home))
            for p in self.directory.rglob("*")
            if p.is_file() and p.name != "study-reviews.lock"
        )


@pytest.fixture
def deployment(mu_isolated_root, monkeypatch):  # noqa: F811
    from deeptutor.multi_user import identity
    from deeptutor.services import auth as auth_service

    home = mu_isolated_root
    monkeypatch.setenv("DEEPTUTOR_HOME", str(home))
    directory = home / "data" / "system" / "aven"
    directory.mkdir(parents=True)
    # A bootstrap admin that is configured but never stored in users.json.
    monkeypatch.setattr(auth_service, "AUTH_USERNAME", "bootstrap-admin")
    monkeypatch.setattr(auth_service, "AUTH_PASSWORD_HASH", "bootstrap-hash")
    identity.save_user("admin-root", "hash", role="admin")
    ids = {
        name: identity.save_user(name, "hash")["id"]
        for name in ("pilot-a", "pilot-b", "pilot-c", "bystander")
    }
    return Deployment(
        home,
        directory,
        directory / "study-reviews-v1.sqlite3",
        identity.USERS_FILE,
        ids,
        monkeypatch,
    )


def refused(result, code):
    assert result.exit_code == 2, result.output
    assert result.stderr.strip() == f"Refused: {code}", result.stderr


def pseudonym(deployment, owner):
    key = (deployment.directory / "study-review-log.key").read_bytes()
    return hmac.new(key, owner.encode(), hashlib.sha256).hexdigest()[:16]


@pytest.fixture
def log_key(deployment):
    (deployment.directory / "study-review-log.key").write_bytes(b"k" * 32)


# -- purge-copy: (a) the last pilot member ---------------------------------------------------------


@pytest.mark.parametrize("stored", ["empty_file", "other_accounts"])
def test_purge_the_last_pilot_member_needs_an_operator_record_and_keeps_the_schema(
    deployment, caplog, log_key, stored
):
    """AC-66 (a): users.json no longer holds the last member, so the cross-check is vacuous."""
    d = deployment
    copy = d.v2_copy("pilot-a")
    d.keep_only() if stored == "empty_file" else d.keep_only("bystander")
    before_bytes, before_shape, listing = copy.read_bytes(), shape_of(copy), d.listing()

    result = d.purge(copy, "pilot-a")  # no operator record
    refused(result, "no_evidence")
    assert copy.read_bytes() == before_bytes and d.listing() == listing

    with caplog.at_level(logging.INFO, logger=LOG):
        result = d.purge(copy, "pilot-a", record=d.record("pilot-a"))

    assert result.exit_code == 0, result.output
    assert shape_of(copy) == before_shape  # application_id, user_version, schema text, journal
    assert pragma_version(copy) == 2
    with closing(sqlite3.connect(copy)) as raw:
        assert raw.execute("SELECT count(*) FROM study_review_items").fetchone() == (0,)
        assert raw.execute("SELECT count(*) FROM study_review_revisions").fetchone() == (0,)
    assert d.listing() == listing  # no new copy and no other file appeared
    assert copy.name.startswith("study-reviews-v1.sqlite3.pre-v3-")
    # Counts, dispositions and keyed pseudonyms only: no raw id, no title, no path of an id.
    published = result.output + caplog.text
    assert TITLE not in published and d.ids["pilot-a"] not in published
    events = [
        r
        for r in caplog.records
        if getattr(r, "event", None) == "study_review.copy_purged" and r.levelno == logging.INFO
    ]
    assert len(events) == 1
    event = events[0]
    assert event.outcome == "purged" and event.accounts == 1 and event.schema == "v2"
    assert (event.sidecars, event.practice_backups) == (0, 0)
    assert event.owner_hashes == [pseudonym(d, d.ids["pilot-a"])]
    assert event.dispositions == {"purged": 1, "kept": 0, "delete": 0, "deleted": 0}
    assert "Recovery set:" in result.output and "purged" in result.output


def pragma_version(path):
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute("PRAGMA user_version").fetchone()[0]


def test_purge_with_authoritative_evidence_needs_no_operator_record(deployment):
    """Two members; one is erased: the other still has a current record (a non-vacuous
    cross-check), users.json is not empty, and the live store holds none of the erased rows."""
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    d.keep_only("pilot-b")
    with closing(
        sqlite3.connect(d.live)
    ) as raw:  # the erasure sweep removed it from the live store
        raw.execute("PRAGMA foreign_keys=OFF")
        for table in ("study_review_notices", "study_review_check_outcomes"):
            raw.execute(f"DELETE FROM {table} WHERE owner_id=?", (d.ids["pilot-a"],))
        for table in ("study_review_revisions", "study_review_items"):
            raw.execute(f"DELETE FROM {table} WHERE id='r-pilot-a'")
        raw.commit()
    result = d.purge(copy, "pilot-a")
    assert result.exit_code == 0, result.output
    assert StudyReviewLedger.inspect_copy(copy) == ("v2", {d.ids["pilot-b"]})


@pytest.mark.parametrize("cohort", [("pilot-a",), ("pilot-a", "pilot-b")])
def test_purge_refuses_an_identity_source_from_another_home_or_an_empty_one(deployment, cohort):
    """AC-66 (b): wrong-home and wrong-but-empty identity sources, one- and two-member cohorts."""
    d = deployment
    copy = d.v2_copy(*cohort)
    before = copy.read_bytes()
    # (1) a valid-looking empty users.json (a one-member cohort needs the operator record; a
    # two-member cohort fails the cross-check for the member that is not named).
    d.keep_only()
    refused(d.purge(copy, "pilot-a"), "no_evidence" if len(cohort) == 1 else "identity_mismatch")
    if len(cohort) == 2:
        refused(d.purge(copy, "pilot-a", record=d.record("pilot-a")), "identity_mismatch")
    assert copy.read_bytes() == before
    # (2) a users.json that belongs to another deployment home.
    other = d.home / "elsewhere" / "users.json"
    other.parent.mkdir()
    other.write_text(json.dumps({}))
    d.monkeypatch.setattr("deeptutor.multi_user.identity.USERS_FILE", other)
    refused(d.purge(copy, "pilot-a", record=d.record("pilot-a")), "identity_wrong_home")
    assert copy.read_bytes() == before


def test_purge_refuses_a_copy_that_belongs_to_another_home(deployment, tmp_path):
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    # The same files, but the command resolves another deployment home: the copy is neither
    # beside that home's live store nor listed in its inventory.
    other = d.home.parent / (d.home.name + "-other")
    (other / "data" / "system" / "aven").mkdir(parents=True)
    d.monkeypatch.setenv("DEEPTUTOR_HOME", str(other))
    before = copy.read_bytes()
    refused(d.purge(copy, "pilot-a", record=d.record("pilot-a")), "generation_unknown")
    assert copy.read_bytes() == before


def test_purge_refuses_an_account_without_evidence_or_with_a_current_record(deployment):
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    before = copy.read_bytes()
    everyone = d.users_file.read_text()
    # A missing review row is never evidence: the live store still holds pilot-a's reviews.
    d.keep_only("pilot-b", "bystander")
    refused(d.purge(copy, "pilot-a"), "no_evidence")
    # An account that still has a current record is not erased, whatever a record says.
    d.write_users(everyone)
    refused(d.purge(copy, "pilot-b", record=d.record("pilot-b")), "account_still_current")
    # A name that no record or evidence covers: the owners that are not named must still be current.
    d.keep_only("pilot-b", "bystander")
    refused(d.purge(copy, "no-such-account"), "identity_mismatch")
    result = runner.invoke(app, ["study-review", "purge-copy", str(copy)])
    assert result.exit_code != 0  # --account is required
    assert copy.read_bytes() == before


@pytest.mark.parametrize(
    "document",
    [
        "not json",
        '{"erased": "x"}',
        '{"erased": [{"owner_id": "a"}]}',
        '{"erased": [{"owner_id": "a", "erased_on": "yesterday", "verified_by": "x"}]}',
        '{"erased": [{"owner_id": "a", "erased_on": "2999-01-01", "verified_by": "x"}]}',
        '{"erased": [{"owner_id": "a", "erased_on": "2026-11-26", "verified_by": ""}]}',
        '{"erased": [{"owner_id": "a", "erased_on": "2026-11-26", "verified_by": "x", "extra": 1}]}',
        '{"erased": [], "unknown": 1}',
        '{"erased": [{"owner_id": "a", "erased_on": "2026-11-26", "verified_by": "x"},'
        ' {"owner_id": "a", "erased_on": "2026-11-26", "verified_by": "x"}]}',
    ],
)
def test_purge_refuses_a_malformed_operator_record(deployment, document):
    d = deployment
    copy = d.v2_copy("pilot-a")
    d.keep_only()
    path = d.home / "bad-record.json"
    path.write_text(document)
    before = copy.read_bytes()
    refused(d.purge(copy, "pilot-a", record=path), "operator_record_invalid")
    assert copy.read_bytes() == before


def test_purge_refuses_while_the_copy_is_not_stopped_or_the_store_lock_is_held(deployment):
    from deeptutor.app.study_review import StudyReviewService

    d = deployment
    copy = d.v2_copy("pilot-a")
    d.keep_only()
    record = d.record("pilot-a")
    before = copy.read_bytes()
    wal = Path(str(copy) + "-wal")
    wal.write_bytes(b"not empty")
    refused(d.purge(copy, "pilot-a", record=record), "copy_not_cold")
    wal.unlink()
    journal = Path(str(copy) + "-journal")
    journal.write_bytes(b"hot")
    refused(d.purge(copy, "pilot-a", record=record), "copy_not_cold")
    journal.unlink()
    service = StudyReviewService(d.home, None, None, None, None)
    assert service._take_lock()
    try:
        refused(d.purge(copy, "pilot-a", record=record), "store_locked")
        refused(d.fence(copy, record), "store_locked")
    finally:
        service._release_lock()
    assert copy.read_bytes() == before
    assert d.purge(copy, "pilot-a", record=record).exit_code == 0  # the lock was released


def test_purge_refuses_the_live_store_a_link_and_an_unlisted_file(deployment):
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    d.keep_only("pilot-b", "bystander")
    stray = d.home / "stray.sqlite3"
    stray.write_bytes(copy.read_bytes())
    for argument, code in (
        (d.live, "copy_is_live"),
        (stray, "generation_unknown"),
        (d.home / "missing.sqlite3", "copy_unavailable"),
    ):
        refused(d.purge(argument, "pilot-a", record=d.record("pilot-a")), code)
    assert stray.read_bytes() == copy.read_bytes()
    link = d.directory / "study-reviews-v1.sqlite3.pre-v3-20990101T000000Z"
    create_test_link(link, copy)
    refused(d.purge(link, "pilot-a", record=d.record("pilot-a")), "copy_unavailable")


# -- purge-copy: the cold backup, its inventory and its recovery set ---------------------------------


def test_purge_a_cold_backup_lists_the_recovery_set_and_rewrites_the_inventory(
    deployment, caplog, log_key
):
    d = deployment
    restrict_fixture_directory(d.directory)
    d.v3_live("pilot-a", "pilot-b")
    cold = d.cold(practice=("pilot-a", "pilot-b"), sidecars=("-shm",))
    d.keep_only("pilot-b")
    with closing(sqlite3.connect(d.live)) as raw:
        raw.execute("PRAGMA foreign_keys=OFF")
        for table in ("study_review_notices", "study_review_check_outcomes"):
            raw.execute(f"DELETE FROM {table} WHERE owner_id=?", (d.ids["pilot-a"],))
        raw.execute("DELETE FROM study_review_shadow_notices WHERE owner_id=?", (d.ids["pilot-a"],))
        raw.execute("DELETE FROM study_review_receipts WHERE owner_id=?", (d.ids["pilot-a"],))
        raw.execute(
            "DELETE FROM study_review_revisions WHERE id IN (SELECT id FROM study_review_items WHERE owner_id=?)",
            (d.ids["pilot-a"],),
        )
        raw.execute("DELETE FROM study_review_items WHERE owner_id=?", (d.ids["pilot-a"],))
        raw.commit()
    before_sha = hashlib.sha256(cold.read_bytes()).hexdigest()

    with caplog.at_level(logging.INFO, logger=LOG):
        result = d.purge(cold, "pilot-a")
    assert result.exit_code == 0, result.output

    lines = {tuple(line.split()[-1:]): line for line in result.output.splitlines()}
    assert "cold_backup" in result.output and "schema v3" in result.output
    assert (
        f"owner {pseudonym(d, d.ids['pilot-a'])}  delete" in result.output
    )  # AVEN cannot purge it
    assert f"owner {pseudonym(d, d.ids['pilot-b'])}  kept" in result.output
    assert d.ids["pilot-a"] not in result.output + caplog.text and TITLE not in result.output
    entry = d.inventory()["backups"][0]
    by_name = {Path(f["path"]).name: f for f in entry["files"]}
    assert by_name[cold.name]["disposition"] == "purged"
    assert (
        by_name[cold.name]["sha256"] == hashlib.sha256(cold.read_bytes()).hexdigest() != before_sha
    )
    assert by_name[f"{cold.name}-shm"]["disposition"] in {"kept", "deleted"}
    assert by_name["chat_history-pilot-a.db"]["disposition"] == "delete"
    assert by_name["chat_history-pilot-b.db"]["disposition"] == "kept"
    assert entry["purged_accounts"] == 1 and entry["purged_at"]
    assert_private_file(d.inventory_path)
    assert not list(d.directory.glob(".study-review-backups.json.*"))  # atomic: no temp left
    event = [r for r in caplog.records if getattr(r, "event", None) == "study_review.copy_purged"][
        0
    ]
    assert event.copy_generation == "cold_backup" and event.schema == "v3"
    assert event.dispositions["purged"] == 1 and event.dispositions["delete"] == 1

    # The operator removes the Practice backup of the erased account; the next run marks it.
    Path(by_name["chat_history-pilot-a.db"]["path"]).unlink()
    assert d.purge(cold, "pilot-a", record=d.record("pilot-a")).exit_code == 0
    again = {Path(f["path"]).name: f for f in d.inventory()["backups"][0]["files"]}
    assert again["chat_history-pilot-a.db"]["disposition"] == "deleted"
    assert again[cold.name]["disposition"] == "purged"


def test_purge_refuses_a_cold_backup_that_is_not_in_a_private_matching_inventory(deployment):
    d = deployment
    d.v3_live("pilot-a", "pilot-b")
    d.keep_only("pilot-b", "bystander")
    record = d.record("pilot-a")
    cold = d.cold()
    before = cold.read_bytes()
    # Not listed at all.
    unlisted = d.home / "cold" / "unlisted.sqlite3"
    unlisted.write_bytes(before)
    refused(d.purge(unlisted, "pilot-a", record=record), "generation_unknown")
    # The copy changed after its SHA-256 was recorded.
    with closing(sqlite3.connect(cold)) as raw:
        raw.execute("PRAGMA user_version=3")
        raw.execute("CREATE TABLE touched (x)")
    refused(d.purge(cold, "pilot-a", record=record), "inventory_mismatch")
    # An inventory that others can read is refused as a whole.
    if os.name == "posix":
        d.inventory_path.chmod(0o644)
        refused(d.purge(cold, "pilot-a", record=record), "inventory_invalid")
        d.inventory_path.chmod(0o600)
    d.inventory_path.write_text("{ not json")
    refused(d.purge(cold, "pilot-a", record=record), "inventory_invalid")


def test_purge_marks_the_whole_recovery_set_delete_when_a_safe_purge_cannot_be_established(
    deployment, caplog
):
    """OD-5: the copy or coordinated recovery set is deleted when it cannot be purged safely."""
    d = deployment
    d.v3_live("pilot-a", "pilot-b")
    cold = d.cold(practice=("pilot-a", "pilot-b"))
    d.keep_only("pilot-b")
    # A cold copy that breaks its own foreign keys cannot be purged without guessing: the
    # delete is rolled back as a whole, and the copy is listed for deletion. Re-list its SHA-256.
    with closing(sqlite3.connect(cold)) as raw:
        raw.execute("PRAGMA foreign_keys=OFF")
        raw.execute(
            "INSERT INTO study_review_attempts (lease_id, id, revision, started_at, expires_at) "
            "VALUES ('orphan', 'no-such-review', 9, 1, 2)"
        )
        raw.commit()
    document = d.inventory()
    for member in document["backups"][0]["files"]:
        if member["role"] == "study_review":
            member["sha256"] = hashlib.sha256(cold.read_bytes()).hexdigest()
    d.inventory_path.write_text(json.dumps(document))
    d.inventory_path.chmod(0o600)
    before = cold.read_bytes()

    with caplog.at_level(logging.INFO, logger=LOG):
        result = d.purge(cold, "pilot-a", record=d.record("pilot-a"))

    assert result.exit_code == 1
    assert "delete the recovery set" in result.stderr
    assert cold.read_bytes() == before  # nothing was written to the copy
    entry = d.inventory()["backups"][0]
    by_name = {Path(f["path"]).name: f["disposition"] for f in entry["files"]}
    assert by_name[cold.name] == "delete"
    assert by_name["chat_history-pilot-a.db"] == by_name["chat_history-pilot-b.db"] == "delete"
    assert by_name[f"{cold.name}-shm"] in {"delete", "deleted"}  # SQLite may remove an empty one
    assert entry["delete_marked_at"]
    event = [r for r in caplog.records if getattr(r, "event", None) == "study_review.copy_purged"][
        0
    ]
    assert event.outcome == "delete_required" and event.rows == 0


def unreadable_cold(d):
    """A cold backup (with Practice backups) that can no longer be read in any schema, and a
    deployment where pilot-a and pilot-b are both still current."""
    d.v3_live("pilot-a", "pilot-b")
    cold = d.cold(practice=("pilot-a", "pilot-b"))
    cold.write_bytes(b"not a database" * 64)
    d.relist(cold)
    return cold


@pytest.mark.parametrize("named", ["current_account", "unknown_account"])
def test_an_unreadable_copy_is_not_marked_for_deletion_without_deletion_evidence(deployment, named):
    """OD-5 / AC-66 (b): only authoritative evidence or a verified operator record justifies a
    delete; an unreadable copy cannot cross-check its owners, so evidence is never assumed."""
    d = deployment
    cold = unreadable_cold(d)
    inventory_before = d.inventory_path.read_bytes()
    copy_before = cold.read_bytes()
    practice = [Path(f["path"]).read_bytes() for f in d.inventory()["backups"][0]["files"][1:]]

    if named == "current_account":
        refused(d.purge(cold, "pilot-b"), "account_still_current")
        refused(d.purge(cold, "pilot-b", record=d.record("pilot-b")), "account_still_current")
    else:
        refused(d.purge(cold, raw=["nobody"]), "no_evidence")
    assert d.inventory_path.read_bytes() == inventory_before  # byte-identical: nothing marked
    assert cold.read_bytes() == copy_before
    assert [
        Path(f["path"]).read_bytes() for f in d.inventory()["backups"][0]["files"][1:]
    ] == practice
    assert "delete_marked_at" not in d.inventory()["backups"][0]


def test_an_unreadable_copy_is_marked_for_deletion_with_a_verified_record_of_an_erased_account(
    deployment,
):
    d = deployment
    cold = unreadable_cold(d)
    d.keep_only("pilot-b")
    result = d.purge(cold, "pilot-a", record=d.record("pilot-a"))
    assert result.exit_code == 1 and "delete the recovery set" in result.stderr
    entry = d.inventory()["backups"][0]
    assert entry["delete_marked_at"]
    assert {f["disposition"] for f in entry["files"] if f["role"] != "sidecar"} == {"delete"}


def test_a_copy_whose_schema_does_not_match_its_generation_is_refused_not_deleted(deployment):
    """The same refusal as fence-restore: `generation_unknown`, nothing written."""
    d = deployment
    d.v3_live("pilot-a", "pilot-b")
    d.keep_only("pilot-b")
    stamp = d.directory / "study-reviews-v1.sqlite3.pre-v3-20261126T100000Z"
    with closing(sqlite3.connect(d.live)) as origin, closing(sqlite3.connect(stamp)) as c:
        origin.backup(c)  # a v3 file where a pre-upgrade (v1/v2) copy is expected
    before = stamp.read_bytes()
    refused(d.purge(stamp, "pilot-a", record=d.record("pilot-a")), "generation_unknown")
    refused(d.fence(stamp, d.record("pilot-a")), "generation_unknown")
    assert stamp.read_bytes() == before


def test_purge_reports_the_accounts_actually_purged_not_the_accounts_named(
    deployment, caplog, log_key
):
    d = deployment
    d.v3_live("pilot-a", "pilot-b")
    cold = d.cold()
    d.keep_only("pilot-b")
    with caplog.at_level(logging.INFO, logger=LOG):
        # pilot-c never held a row in this copy; pilot-a did.
        result = d.purge(cold, "pilot-a", "pilot-c", record=d.record("pilot-a", "pilot-c"))
    assert result.exit_code == 0, result.output
    assert "Purged 1 of 2 named account(s)" in result.output
    assert d.inventory()["backups"][0]["purged_accounts"] == 1
    event = [r for r in caplog.records if getattr(r, "event", None) == "study_review.copy_purged"][
        0
    ]
    assert (event.accounts, event.named) == (1, 2)
    # A re-run that finds nothing keeps the earlier count.
    assert d.purge(cold, "pilot-c", record=d.record("pilot-c")).exit_code == 0
    assert d.inventory()["backups"][0]["purged_accounts"] == 1


# -- fence-restore: (c) restores from purged copies ------------------------------------------------


def test_fence_restore_from_a_purged_v2_pre_upgrade_copy_keeps_the_erasure(deployment):
    """AC-66 (c1) and AC-49: code rollback after a purge, then the v2 claim query."""
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    d.keep_only("pilot-b")
    assert d.purge(copy, "pilot-a", record=d.record("pilot-a")).exit_code == 0

    # While the live store is still the original: the live store was erased for pilot-a too.
    with closing(sqlite3.connect(d.live)) as raw:
        raw.execute("PRAGMA foreign_keys=OFF")
        raw.execute("DELETE FROM study_review_revisions WHERE id='r-pilot-a'")
        raw.execute("DELETE FROM study_review_items WHERE id='r-pilot-a'")
        raw.commit()
    result = d.fence(copy)

    assert result.exit_code == 0, result.output
    assert "cancelled 1" in result.output  # pilot-b's queued review
    assert d.ids["pilot-a"] not in result.output and TITLE not in result.output
    with closing(sqlite3.connect(copy)) as raw:
        assert raw.execute(
            "SELECT count(*) FROM study_review_items WHERE owner_id=?", (d.ids["pilot-a"],)
        ).fetchone() == (0,)
        assert raw.execute(V2_CLAIM, (10**9 // 2, 10**9 // 2)).fetchall() == []  # nothing claimable
        assert raw.execute("PRAGMA user_version").fetchone() == (2,)
        assert raw.execute(
            "SELECT status, reason FROM study_review_revisions WHERE id='r-pilot-b'"
        ).fetchone() == ("cancelled", "rollback_fenced")


def test_fence_restore_reapplies_a_current_erasure_the_purge_never_saw(deployment):
    """Identity-absent owners are erased from a pre-upgrade copy before any claim."""
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b", "pilot-c")
    d.keep_only("pilot-b", "pilot-c")  # pilot-a was erased; the live store has not swept it yet
    result = d.fence(copy)
    assert result.exit_code == 0, result.output
    assert "erased 1 owner(s)" in result.output
    assert StudyReviewLedger.inspect_copy(copy)[1] == {d.ids["pilot-b"], d.ids["pilot-c"]}


def test_fence_restore_of_a_purged_v3_cold_backup_with_the_live_store_removed(deployment):
    """AC-66 (c2): purge, remove the live store (data loss), fence with the operator record, put
    the backup in place and let a fresh ledger claim: the erased account is invisible."""
    d = deployment
    ledger = d.v3_live("pilot-a", "pilot-b")
    cold = d.cold(practice=("pilot-a", "pilot-b"))
    d.keep_only("pilot-b")
    assert d.purge(cold, "pilot-a", record=d.record("pilot-a")).exit_code == 0
    # The runbook has deleted the Practice backup of the erased account within the window.
    Path(d.inventory()["backups"][0]["files"][-2]["path"]).unlink(missing_ok=True)
    for member in d.inventory()["backups"][0]["files"]:
        if member["role"] == "practice" and member["owner_id"] == d.ids["pilot-a"]:
            Path(member["path"]).unlink(missing_ok=True)
    for suffix in ("", "-wal", "-shm"):
        Path(str(d.live) + suffix).unlink(missing_ok=True)

    result = d.fence(cold, d.record("pilot-a", file="restore-record.json", confirm=0))

    assert result.exit_code == 0, result.output
    entry = d.inventory()["backups"][0]
    assert entry["fenced_at"]
    study = [f for f in entry["files"] if f["role"] == "study_review"][0]
    assert study["sha256"] == hashlib.sha256(cold.read_bytes()).hexdigest()  # re-runnable
    # A re-run names the cut as the inventory lists it now (the fence changed its SHA-256).
    assert d.fence(cold, d.record("pilot-a", file="restore-record.json", confirm=0)).exit_code == 0
    # The fence keeps the purge's audit record: only the SHA-256 and `fenced_at` changed.
    kept = {Path(f["path"]).name: f["disposition"] for f in d.inventory()["backups"][0]["files"]}
    assert kept[cold.name] == "purged"
    assert kept["chat_history-pilot-a.db"] == "deleted"  # the operator removed it
    assert kept["chat_history-pilot-b.db"] == "kept"
    # Replace the live store with the fenced backup and run a fresh S1 ledger over it.
    Path(cold).replace(d.live)
    for suffix in ("-wal", "-shm"):
        Path(str(cold) + suffix).unlink(missing_ok=True)
    fresh = StudyReviewLedger(d.live)
    assert d.ids["pilot-a"] not in fresh.known_owners()
    assert fresh.claim({(d.ids["pilot-a"], "")}) is None
    assert fresh.claim({(d.ids["pilot-b"], "")}) is None  # its open work was fenced, not re-run
    assert StudyReviewLedger.live_owners(d.live) == {d.ids["pilot-b"]}


def test_fence_restore_of_a_v3_cold_backup_is_refused_when_the_erasure_set_is_unknown(deployment):
    """AC-66 (c3): each refusal happens before any write; the copy is byte-identical."""
    d = deployment
    d.v3_live("pilot-a", "pilot-b")
    cold = d.cold(practice=("pilot-a", "pilot-b"))
    before = cold.read_bytes()
    inventory_before = d.inventory_path.read_text()
    # (1) the identity source cannot be verified: an unreadable users.json, with an operator record
    good = d.users_file.read_text()
    d.write_users("{ not json")
    refused(d.fence(cold, d.record()), "identity_unverified")
    d.write_users(good)
    # (2) a valid-looking empty users.json, and no operator record
    d.keep_only()
    refused(d.fence(cold), "erasure_set_unavailable")
    d.write_users(good)
    # (3) the live store removed, and no operator record
    for suffix in ("", "-wal", "-shm"):
        Path(str(d.live) + suffix).unlink(missing_ok=True)
    refused(d.fence(cold), "erasure_set_unavailable")
    # (4) an inventory entry that still lists an existing file marked delete
    document = d.inventory()
    document["backups"][0]["files"][-1]["disposition"] = "delete"
    d.inventory_path.write_text(json.dumps(document))
    d.inventory_path.chmod(0o600)
    refused(d.fence(cold, d.record()), "recovery_set_marked_for_deletion")
    d.inventory_path.write_text(inventory_before)
    d.inventory_path.chmod(0o600)
    # (5) a paired Practice backup of an owner in the current erasure set still exists
    refused(d.fence(cold, d.record("pilot-a")), "practice_backup_of_erased_owner")
    # (6) the backup has no inventory entry
    d.inventory_path.write_text(json.dumps({"version": 1, "backups": []}))
    d.inventory_path.chmod(0o600)
    refused(d.fence(cold, d.record()), "generation_unknown")
    assert cold.read_bytes() == before


def test_fence_restore_guards_against_mass_erasure_by_a_wrong_identity_source(deployment):
    d = deployment
    ledger = d.v3_live("pilot-a", "pilot-b", "pilot-c", "bystander")
    cold = d.cold()
    # The live store is gone and users.json holds only one of the four owners.
    for suffix in ("", "-wal", "-shm"):
        Path(str(d.live) + suffix).unlink(missing_ok=True)
    d.keep_only("pilot-a")
    before = cold.read_bytes()
    refused(d.fence(cold, d.record()), "absent_owner_guard")
    assert cold.read_bytes() == before
    # Named by the operator record, the absent owners are erased.
    result = d.fence(cold, d.record("pilot-b", "pilot-c", "bystander"))
    assert result.exit_code == 0, result.output
    assert StudyReviewLedger.inspect_copy(cold)[1] == {d.ids["pilot-a"]}


def test_fence_restore_of_a_cold_backup_with_no_erasures_since_the_cut(deployment):
    """The operator record may list nobody: it attests that nobody was erased since the cut."""
    d = deployment
    d.v3_live("pilot-a", "pilot-b")
    cold = d.cold()
    for suffix in ("", "-wal", "-shm"):
        Path(str(d.live) + suffix).unlink(missing_ok=True)
    result = d.fence(cold, d.record())
    assert result.exit_code == 0, result.output
    assert "erased 0 owner(s)" in result.output
    assert StudyReviewLedger.inspect_copy(cold)[1] == {d.ids["pilot-a"], d.ids["pilot-b"]}


def test_fence_and_purge_are_separate_commands_and_a_fence_never_purges_without_evidence(
    deployment,
):
    d = deployment
    result = runner.invoke(app, ["study-review", "--help"])
    assert "fence-restore" in result.output and "purge-copy" in result.output
    copy = d.v2_copy("pilot-a")
    d.keep_only("bystander")  # a valid file that holds none of the copy's owners
    before = copy.read_bytes()
    refused(d.fence(copy), "erasure_set_unavailable")  # absence alone is not evidence
    assert copy.read_bytes() == before


def test_a_refused_purge_is_logged_as_a_warning_with_its_code_and_counts_only(
    deployment, caplog, log_key
):
    d = deployment
    copy = d.v2_copy("pilot-a")
    d.keep_only()
    with caplog.at_level(logging.INFO, logger=LOG):
        refused(d.purge(copy, "pilot-a"), "no_evidence")
    [event] = [r for r in caplog.records if getattr(r, "event", None) == "study_review.copy_purged"]
    assert event.levelno == logging.WARNING
    assert (event.outcome, event.refusal, event.copy_generation) == (
        "refused",
        "no_evidence",
        "pre_upgrade",
    )
    assert (event.accounts, event.named, event.rows) == (0, 1, 0)
    assert d.ids["pilot-a"] not in caplog.text and TITLE not in caplog.text
    assert not hasattr(event, "owner_hashes")  # nothing was purged, so nothing is named


# -- H2 (T20): ownership from the paired Practice inventory, OD-5 disposition, digests, coldness ------


def paired_cut(d, name="cut-1", *, practice=("pilot-a", "bystander")):
    """A live store of pilot-a and pilot-b; a cold cut with Practice backups of pilot-a (study rows
    too) and of bystander (a Practice-only owner: a paired backup, zero study-review rows)."""
    d.v3_live("pilot-a", "pilot-b")
    return d.cold(name, practice=practice)


def cold_after_loss(d):
    """The live store is gone (data loss): only the operator record can say who was erased."""
    for suffix in ("", "-wal", "-shm"):
        Path(str(d.live) + suffix).unlink(missing_ok=True)


@pytest.mark.parametrize("live_store", ["present", "removed"])
def test_a_current_practice_only_owner_stays_eligible_for_restore(deployment, live_store):
    """AC-72 (a): an owner with a paired Practice backup and zero study-review rows is current;
    live-store absence says nothing about them, and the restore is accepted."""
    d = deployment
    cold = paired_cut(d)
    assert d.ids["bystander"] not in StudyReviewLedger.inspect_copy(cold)[1]  # zero study rows
    if live_store == "removed":
        cold_after_loss(d)
        result = d.fence(cold, d.record())
    else:
        result = d.fence(cold)  # the live store holds reviews, but none of the bystander's
    assert result.exit_code == 0, result.output
    assert "erased 0 owner(s)" in result.output
    assert "2 paired Practice owner(s), 1 without study-review rows" in result.output
    assert "2 retained file(s) cold with matching digests" not in result.output  # copy + 2 Practice
    assert "3 retained file(s) cold with matching digests" in result.output
    assert d.practice_file("bystander").exists()
    assert d.ids["bystander"] not in result.output


@pytest.mark.parametrize("source", ["identity_absent", "operator_record"])
def test_an_erased_practice_only_owner_blocks_restore_and_changes_no_file(deployment, source):
    """AC-72 (b): identity absence, and separately a name in the operator record, block."""
    d = deployment
    cold = paired_cut(d)
    if source == "identity_absent":
        d.keep_only("pilot-a", "pilot-b")
        record = None
    else:
        record = d.record("bystander")
    before = d.snapshot()
    refused(d.fence(cold, record), "practice_backup_of_erased_owner")
    assert d.snapshot() == before  # the cut, its Practice files and the inventory: byte-identical
    cold_after_loss(d)
    before = d.snapshot()
    refused(d.fence(cold, d.record("bystander")), "practice_backup_of_erased_owner")
    assert d.snapshot() == before


@pytest.mark.parametrize("route", ["classified_by_purge_copy", "deleted_directly"])
def test_the_operator_finishes_after_deleting_the_erased_practice_only_owners_backup(
    deployment, route
):
    """AC-72 (c): purge-copy classifies the file `delete`; the operator deletes it and confirms
    the disposition; the restore then completes and the inventory reads `deleted`."""
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-a", "pilot-b")
    victim = d.practice_file("bystander")
    kept = d.practice_file("pilot-a")
    if route == "classified_by_purge_copy":
        result = d.purge(cold, "bystander")
        assert result.exit_code == 0, result.output
        assert "Cut: kept" in result.output
        by_name = {
            Path(f["path"]).name: f["disposition"] for f in d.inventory()["backups"][0]["files"]
        }
        assert by_name[victim.name] == "delete" and by_name[kept.name] == "kept"
        refused(d.fence(cold), "recovery_set_marked_for_deletion")  # still on disk
    victim.unlink()
    if route == "classified_by_purge_copy":
        assert d.purge(cold, "bystander").exit_code == 0  # the next run reads `deleted`
        assert {
            Path(f["path"]).name: f["disposition"] for f in d.inventory()["backups"][0]["files"]
        }[victim.name] == "deleted"
    before = d.snapshot()
    refused(d.fence(cold), "disposition_unconfirmed")  # no confirmation, no restore
    refused(d.fence(cold, d.record()), "disposition_unconfirmed")  # a v1 record cannot confirm
    assert d.snapshot() == before
    result = d.fence(cold, d.record(confirm=0))
    assert result.exit_code == 0, result.output
    names = {Path(f["path"]).name: f["disposition"] for f in d.inventory()["backups"][0]["files"]}
    assert names[victim.name] == "deleted" and names[kept.name] == "kept"
    assert kept.exists()


def test_a_confirmation_for_another_cut_or_digest_does_not_confirm_this_one(deployment):
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-a", "pilot-b")
    d.practice_file("bystander").unlink()
    good = json.loads(d.record(confirm=0).read_text())
    for field, value in (("sha256", "0" * 64), ("cut_at", "2020-01-01T00:00:00Z")):
        bad = json.loads(json.dumps(good))
        bad["disposition_confirmed"][0][field] = value
        path = d.home / "wrong-confirmation.json"
        path.write_text(json.dumps(bad))
        refused(d.fence(cold, path), "disposition_unconfirmed")
    assert d.fence(cold, d.record(confirm=0)).exit_code == 0


def two_cuts(d):
    """A clean unrelated cut (made before pilot-a existed) and a cut that holds pilot-a."""
    d.v3_live("pilot-b")
    clean = d.cold("cut-clean", practice=("pilot-b",))
    d.v3_live("pilot-a")
    affected = d.cold("cut-affected", practice=("pilot-a", "pilot-b"))
    d.keep_only("pilot-b", "bystander")
    return clean, affected


def test_a_shared_practice_backup_retires_the_whole_cut_and_keeps_the_unrelated_clean_cut(
    deployment,
):
    """AC-72 (d), (e): OD-5. The file is listed for two owners: every file of the affected cut
    gets `delete` and the cut is never restorable again; the clean cut is untouched."""
    d = deployment
    clean, affected = two_cuts(d)
    document = d.inventory()
    shared_path = next(
        f["path"]
        for f in document["backups"][1]["files"]
        if f["role"] == "practice" and f["owner_id"] == d.ids["pilot-a"]
    )
    for f in document["backups"][1]["files"]:
        if f["role"] == "practice" and f["owner_id"] == d.ids["pilot-b"]:
            f["path"] = shared_path  # one file, two owners
    d.inventory_path.write_text(json.dumps(document))
    d.inventory_path.chmod(0o600)
    clean_entry = d.inventory()["backups"][0]
    clean_bytes = {p: Path(p).read_bytes() for p in (f["path"] for f in clean_entry["files"])}
    cut_bytes = affected.read_bytes()

    result = d.purge(affected, "pilot-a", record=d.record("pilot-a"))

    assert result.exit_code == 1 and "delete the recovery set" in result.stderr
    assert "Cut: retired" in result.output
    assert affected.read_bytes() == cut_bytes  # classify only: nothing written to the copy
    entry = d.inventory()["backups"][1]
    assert entry["delete_marked_at"]
    assert {f["disposition"] for f in entry["files"] if f["role"] != "sidecar"} == {"delete"}
    assert Path(shared_path).exists()  # the command never deletes a file
    assert d.inventory()["backups"][0] == clean_entry  # the unrelated cut is unchanged
    assert {p: Path(p).read_bytes() for p in clean_bytes} == clean_bytes
    assert d.fence(clean).exit_code == 0  # and stays restorable

    # The retired cut is refused for good, even once the operator removed every file.
    refused(d.fence(affected, d.record("pilot-a", confirm=1)), "recovery_set_marked_for_deletion")
    for f in entry["files"]:
        Path(f["path"]).unlink(missing_ok=True) if f["role"] != "study_review" else None
    refused(d.fence(affected, d.record("pilot-a", confirm=1)), "recovery_set_marked_for_deletion")


def test_a_practice_backup_listed_in_another_cut_also_retires_the_cut(deployment):
    d = deployment
    clean, affected = two_cuts(d)
    document = d.inventory()
    other = next(f for f in document["backups"][0]["files"] if f["role"] == "practice")
    mine = next(
        f
        for f in document["backups"][1]["files"]
        if f["role"] == "practice" and f["owner_id"] == d.ids["pilot-a"]
    )
    mine["path"] = other["path"]
    mine["sha256"] = other["sha256"]
    d.inventory_path.write_text(json.dumps(document))
    d.inventory_path.chmod(0o600)
    result = d.purge(affected, "pilot-a", record=d.record("pilot-a"))
    assert result.exit_code == 1 and "Cut: retired" in result.output
    assert "delete_marked_at" in d.inventory()["backups"][1]
    assert "delete_marked_at" in d.inventory()["backups"][0]
    before = d.snapshot()
    refused(d.fence(clean), "recovery_set_marked_for_deletion")
    assert d.snapshot() == before
    Path(other["path"]).unlink()
    refused(d.fence(clean, d.record("pilot-a", confirm=0)), "recovery_set_marked_for_deletion")


def test_a_cut_that_cannot_be_proved_clean_after_the_removal_is_retired_not_the_others(deployment):
    """OD-5: the copy cannot be read; only this cut is retired."""
    d = deployment
    clean, affected = two_cuts(d)
    affected.write_bytes(b"not a database" * 64)
    d.relist(affected)
    clean_entry = d.inventory()["backups"][0]
    result = d.purge(affected, "pilot-a", record=d.record("pilot-a"))
    assert result.exit_code == 1 and "Cut: retired" in result.output
    assert d.inventory()["backups"][0] == clean_entry
    assert d.fence(clean).exit_code == 0


def test_a_retained_paired_file_whose_bytes_differ_from_the_inventory_blocks_restore(deployment):
    """AC-73 (a)."""
    d = deployment
    cold = paired_cut(d)
    d.practice_file("pilot-a").write_bytes(b"changed after the cut")
    before = d.snapshot()
    refused(d.fence(cold), "inventory_mismatch")
    assert d.snapshot() == before
    # An unrelated retained file may not stand in: the study-review backup itself is compared too.
    d.practice_file("pilot-a").write_bytes(b"practice of pilot-a")
    with closing(sqlite3.connect(cold)) as raw:
        raw.execute("CREATE TABLE touched (x)")
    before = d.snapshot()
    refused(d.fence(cold), "inventory_mismatch")
    assert d.snapshot() == before


def test_disposition_confirmation_does_not_authorize_missing_current_practice(deployment):
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-a", "pilot-b")
    assert d.purge(cold, "bystander").exit_code == 0
    d.practice_file("bystander").unlink()
    confirmed = d.record(confirm=0)
    d.practice_file("pilot-a").unlink()
    before = d.snapshot()

    refused(d.fence(cold, confirmed), "inventory_mismatch")
    assert d.snapshot() == before


@pytest.mark.parametrize("same_cut", [True, False], ids=["within-cut", "across-cuts"])
def test_purge_retires_cuts_that_share_a_physical_practice_file(deployment, same_cut):
    d = deployment
    cold = paired_cut(d)
    other = cold if same_cut else d.cold("second", practice=("pilot-b",))
    d.cold("unrelated", practice=("pilot-b",))
    erased = d.practice_file("bystander")
    alias_cut = 0 if same_cut else 1
    alias = d.practice_file("pilot-a" if same_cut else "pilot-b", cut=alias_cut)
    alias.unlink()
    os.link(erased, alias)
    inventory = d.inventory()
    entries = inventory["backups"]
    listed_alias = next(file for file in entries[alias_cut]["files"] if Path(file["path"]) == alias)
    listed_alias["sha256"] = hashlib.sha256(alias.read_bytes()).hexdigest()
    d.inventory_path.write_text(json.dumps(inventory))
    d.inventory_path.chmod(0o600)
    d.keep_only("pilot-a", "pilot-b")

    result = d.purge(cold, "bystander")

    assert result.exit_code == 1 and "Cut: retired" in result.output
    updated = d.inventory()["backups"]
    assert updated[0]["delete_marked_at"]
    if not same_cut:
        assert updated[1]["delete_marked_at"]
        assert updated[1]["files"] == entries[1]["files"]
    assert updated[-1] == entries[-1]
    refused(d.fence(other), "recovery_set_marked_for_deletion")


def test_purge_reports_the_inventory_position_without_disclosing_backup_basename(deployment):
    d = deployment
    cold = paired_cut(d)
    backup = d.practice_file("bystander")
    identifying_name = backup.with_name(d.ids["bystander"] + ".db")
    backup.rename(identifying_name)
    inventory = d.inventory()
    files = inventory["backups"][0]["files"]
    position = next(
        index for index, file in enumerate(files, start=1) if Path(file["path"]) == backup
    )
    files[position - 1]["path"] = str(identifying_name)
    d.inventory_path.write_text(json.dumps(inventory))
    d.inventory_path.chmod(0o600)
    d.keep_only("pilot-a", "pilot-b")

    result = d.purge(cold, "bystander")

    assert result.exit_code == 0
    assert f"inventory file {position}" in result.output
    assert identifying_name.name not in result.output and identifying_name.stem not in result.output


@pytest.mark.parametrize("sidecar", ["-wal", "-journal"])
def test_a_paired_practice_file_that_is_not_cold_blocks_restore(deployment, sidecar):
    """AC-73 (b): every retained paired file is cold before the live set is replaced."""
    d = deployment
    cold = paired_cut(d)
    practice = d.practice_file("bystander")
    warm = Path(str(practice) + sidecar)
    warm.write_bytes(b"uncommitted frames")
    before = d.snapshot()
    refused(d.fence(cold), "copy_not_cold")
    assert d.snapshot() == before
    # An empty -wal is cold (a checkpointed database leaves one behind).
    if sidecar == "-wal":
        warm.write_bytes(b"")
        assert d.fence(cold).exit_code == 0


@pytest.mark.parametrize("hold", ["reader", "writer"])
def test_a_paired_practice_file_that_is_locked_blocks_restore(deployment, hold):
    """AC-73 (b): a SQLite lock held by another process (a reader, or a writer) is not cold."""
    import subprocess
    import sys

    d = deployment
    cold = paired_cut(d)
    practice = d.practice_file("pilot-a")
    practice.unlink()
    with closing(sqlite3.connect(practice)) as raw:
        raw.execute("CREATE TABLE t (x)")
        raw.commit()
    document = d.inventory()
    for f in document["backups"][0]["files"]:
        if Path(f["path"]) == practice:
            f["sha256"] = hashlib.sha256(practice.read_bytes()).hexdigest()
    d.inventory_path.write_text(json.dumps(document))
    d.inventory_path.chmod(0o600)
    statements = {
        "reader": "BEGIN; SELECT * FROM t",
        "writer": "BEGIN IMMEDIATE",
    }[hold]
    code = (
        "import sqlite3, sys\n"
        "c = sqlite3.connect(sys.argv[1], isolation_level=None)\n"
        f"[c.execute(s) for s in {statements.split('; ')!r}]\n"
        "print('ready', flush=True)\n"
        "sys.stdin.readline()\n"
    )
    holder = subprocess.Popen(
        [sys.executable, "-I", "-c", code, str(practice)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "ready"  # the lock is held: no sleep needed
        before = d.snapshot()
        refused(d.fence(cold), "copy_not_cold")
        assert d.snapshot() == before
    finally:
        holder.stdin.write("\n")
        holder.stdin.close()
        holder.wait(timeout=30)
    assert d.fence(cold).exit_code == 0  # released: the file is cold again


# -- the intent marker: an interrupted copy and inventory update (AC-73 (c)) --------------------------


class Killed(RuntimeError):
    """The process dies here (test hook `_crash`)."""


def die_after_copy_commit(monkeypatch):
    def hook(label):
        if label == "after_copy_commit":
            raise Killed(label)

    monkeypatch.setattr("deeptutor_cli.study_review_cmd._crash", hook)


def live_hook(monkeypatch):
    monkeypatch.setattr("deeptutor_cli.study_review_cmd._crash", lambda label: None)


def entry_of(d):
    return d.inventory()["backups"][0]


def test_an_interrupted_purge_leaves_a_marker_and_only_a_full_purge_rerun_re_establishes_it(
    deployment, monkeypatch
):
    """AC-73 (c): kill between the copy's commit and the inventory rewrite."""
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-b", "bystander")
    prior = entry_of(d)["files"][0]["sha256"]
    seen = {}
    real = StudyReviewLedger.purge_copy

    def observe(path, accounts):  # before the copy's commit the entry carries the marker
        seen["pending"] = entry_of(d).get("pending")
        return real(path, accounts)

    monkeypatch.setattr(StudyReviewLedger, "purge_copy", staticmethod(observe))
    die_after_copy_commit(monkeypatch)
    record = d.record("pilot-a", "pilot-c", file="purge-record.json")
    killed = d.purge(cold, "pilot-a", "pilot-c", record=record)
    assert isinstance(killed.exception, Killed)
    expected = {
        "action": "purge",
        "prior_sha256": prior,
        "owner_ids": sorted([d.ids["pilot-a"], d.ids["pilot-c"]]),
    }
    assert {k: v for k, v in seen["pending"].items() if k != "started_at"} == expected
    entry = entry_of(d)
    assert entry["pending"]["action"] == "purge" and entry["files"][0]["sha256"] == prior
    assert hashlib.sha256(cold.read_bytes()).hexdigest() != prior  # the copy committed
    assert not list(d.directory.glob(".study-review-backups.json.*"))
    live_hook(monkeypatch)

    # fence-restore and a short purge re-run are refused, and write nothing.
    before = d.snapshot()
    refused(d.fence(cold, d.record()), "inventory_mismatch")
    refused(d.purge(cold, "pilot-c", record=d.record("pilot-c")), "inventory_mismatch")
    assert d.snapshot() == before

    result = d.purge(cold, "pilot-a", "pilot-c", record=record)
    assert result.exit_code == 0, result.output
    entry = entry_of(d)
    assert "pending" not in entry
    study = entry["files"][0]
    assert study["sha256"] == hashlib.sha256(cold.read_bytes()).hexdigest() != prior
    assert study["disposition"] == "purged"
    assert d.ids["pilot-a"] not in StudyReviewLedger.inspect_copy(cold)[1]
    by_name = {Path(f["path"]).name: f["disposition"] for f in entry["files"]}
    assert by_name[d.practice_file("pilot-a").name] == "delete"  # re-derived from the files
    # fence-restore now reaches its other checks.
    refused(d.fence(cold, d.record()), "recovery_set_marked_for_deletion")
    d.practice_file("pilot-a").unlink()
    refused(d.fence(cold, d.record()), "disposition_unconfirmed")
    assert d.fence(cold, d.record(confirm=0)).exit_code == 0


def test_a_purge_killed_before_the_copy_commit_is_re_established_by_the_same_rerun(
    deployment, monkeypatch
):
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-b", "bystander")
    prior = entry_of(d)["files"][0]["sha256"]

    real = StudyReviewLedger.purge_copy

    def dies(path, accounts):
        raise Killed("before the commit")

    monkeypatch.setattr(StudyReviewLedger, "purge_copy", staticmethod(dies))
    assert isinstance(d.purge(cold, "pilot-a", record=d.record("pilot-a")).exception, Killed)
    assert entry_of(d)["pending"]["prior_sha256"] == prior
    assert hashlib.sha256(cold.read_bytes()).hexdigest() == prior  # nothing committed
    monkeypatch.setattr(StudyReviewLedger, "purge_copy", staticmethod(real))
    result = d.purge(cold, "pilot-a", record=d.record("pilot-a"))
    assert result.exit_code == 0 and "pending" not in entry_of(d)


def test_an_interrupted_fence_leaves_a_marker_its_rerun_removes_and_a_purge_cannot(
    deployment, monkeypatch
):
    d = deployment
    cold = paired_cut(d, practice=("pilot-a", "pilot-b"))
    cold_after_loss(d)
    prior = entry_of(d)["files"][0]["sha256"]
    seen = {}
    real = StudyReviewLedger.fence_copy

    def observe(*args, **kwargs):
        seen["pending"] = entry_of(d).get("pending")
        return real(*args, **kwargs)

    monkeypatch.setattr(StudyReviewLedger, "fence_copy", staticmethod(observe))
    die_after_copy_commit(monkeypatch)
    killed = d.fence(cold, d.record())
    assert isinstance(killed.exception, Killed)
    assert seen["pending"]["action"] == "fence" and seen["pending"]["prior_sha256"] == prior
    assert "owner_ids" not in seen["pending"]
    entry = entry_of(d)
    assert entry["pending"]["action"] == "fence" and entry["files"][0]["sha256"] == prior
    assert "fenced_at" not in entry
    live_hook(monkeypatch)

    refused(d.purge(cold, "pilot-a", record=d.record("pilot-a")), "inventory_mismatch")
    result = d.fence(cold, d.record())  # the re-run does not gate itself
    assert result.exit_code == 0, result.output
    assert "2 retained file(s) cold with matching digests" in result.output
    assert "Study-review copy re-established from its intent marker" in result.output
    entry = entry_of(d)
    assert "pending" not in entry and entry["fenced_at"]
    assert entry["files"][0]["sha256"] == hashlib.sha256(cold.read_bytes()).hexdigest()


def test_an_entry_whose_digest_differs_from_its_file_without_a_marker_stays_refused(deployment):
    """AC-73 (c): no digest is repaired by hand or by any command."""
    d = deployment
    cold = paired_cut(d)
    with closing(sqlite3.connect(cold)) as raw:
        raw.execute("CREATE TABLE touched (x)")
    for _ in range(2):
        before = d.snapshot()
        refused(d.fence(cold), "inventory_mismatch")
        refused(d.purge(cold, "pilot-a", record=d.record("pilot-a")), "inventory_mismatch")
        assert d.snapshot() == before
    assert "pending" not in entry_of(d)


@pytest.mark.parametrize(
    "pending",
    [
        {"action": "purge", "prior_sha256": "0" * 64, "started_at": "2026-11-27"},  # no owner_ids
        {"action": "fence", "prior_sha256": "0" * 64, "started_at": "2026-11-27", "owner_ids": []},
        {"action": "delete", "prior_sha256": "0" * 64, "started_at": "2026-11-27"},
        {"action": "fence", "prior_sha256": "zz", "started_at": "2026-11-27"},
        {"action": "fence", "prior_sha256": "0" * 64},
        "fence",
    ],
)
def test_a_malformed_intent_marker_makes_the_inventory_invalid(deployment, pending):
    d = deployment
    cold = paired_cut(d)
    document = d.inventory()
    document["backups"][0]["pending"] = pending
    d.inventory_path.write_text(json.dumps(document))
    d.inventory_path.chmod(0o600)
    refused(d.fence(cold), "inventory_invalid")


# -- the operator record, version 2, and the blocked-restore conditions (AC-73 (d), (e)) ----------------


@pytest.mark.parametrize(
    "document",
    [
        '{"version": 1, "erased": [], "disposition_confirmed": []}',
        '{"erased": [], "disposition_confirmed": []}',
        '{"version": 3, "erased": []}',
        '{"version": 2, "erased": [], "disposition_confirmed": "x"}',
        '{"version": 2, "erased": [], "disposition_confirmed": [{"cut_at": "c"}]}',
        '{"version": 2, "erased": [], "disposition_confirmed": [{"cut_at": "c", "sha256": "zz",'
        ' "confirmed_by": "x", "confirmed_on": "2026-11-26"}]}',
        '{"version": 2, "erased": [], "disposition_confirmed": [{"cut_at": "c", "sha256": "%s",'
        ' "confirmed_by": "", "confirmed_on": "2026-11-26"}]}' % ("a" * 64),
        '{"version": 2, "erased": [], "disposition_confirmed": [{"cut_at": "c", "sha256": "%s",'
        ' "confirmed_by": "x", "confirmed_on": "2999-01-01"}]}' % ("a" * 64),
        '{"version": 2, "erased": [], "disposition_confirmed": [{"cut_at": "c", "sha256": "%s",'
        ' "confirmed_by": "x", "confirmed_on": "soon"}]}' % ("a" * 64),
        '{"version": 2, "erased": [], "disposition_confirmed": [{"cut_at": "c", "sha256": "%s",'
        ' "confirmed_by": "x", "confirmed_on": "2026-11-26", "extra": 1}]}' % ("a" * 64),
        '{"version": 2, "erased": [], "disposition_confirmed": ['
        '{"cut_at": "c", "sha256": "%s", "confirmed_by": "x", "confirmed_on": "2026-11-26"},'
        '{"cut_at": "c", "sha256": "%s", "confirmed_by": "y", "confirmed_on": "2026-11-26"}]}'
        % ("a" * 64, "a" * 64),
    ],
)
def test_an_operator_record_that_does_not_verify_blocks_restore_and_purge(deployment, document):
    """AC-73 (e): `operator_record_invalid`; version 1 stays valid for every other use."""
    d = deployment
    cold = paired_cut(d)
    path = d.home / "bad-record.json"
    path.write_text(document)
    before = d.snapshot()
    refused(d.fence(cold, path), "operator_record_invalid")
    refused(d.purge(cold, "pilot-a", record=path), "operator_record_invalid")
    assert d.snapshot() == before


def test_a_version_1_record_stays_valid_and_a_version_2_record_may_confirm_nothing(deployment):
    d = deployment
    cold = paired_cut(d, practice=("pilot-a", "pilot-b"))
    cold_after_loss(d)
    path = d.home / "v2-empty.json"
    path.write_text('{"version": 2, "erased": []}')
    assert d.fence(cold, d.record()).exit_code == 0  # version 1
    assert d.fence(cold, path).exit_code == 0  # version 2, nothing confirmed, nothing deleted


def test_a_restore_from_the_wrong_home_or_with_an_invalid_identity_source_is_blocked(deployment):
    """AC-73 (e): identity_wrong_home, identity_unverified, erasure_set_unavailable."""
    d = deployment
    cold = paired_cut(d)
    before = d.snapshot()
    other = d.home.parent / (d.home.name + "-other")
    (other / "data" / "system" / "aven").mkdir(parents=True)
    d.monkeypatch.setenv("DEEPTUTOR_HOME", str(other))
    refused(d.fence(cold, d.record()), "generation_unknown")  # the cut is not this home's
    d.monkeypatch.setenv("DEEPTUTOR_HOME", str(d.home))
    elsewhere = d.home / "elsewhere" / "users.json"
    elsewhere.parent.mkdir()
    elsewhere.write_text("{}")
    d.monkeypatch.setattr("deeptutor.multi_user.identity.USERS_FILE", elsewhere)
    refused(d.fence(cold, d.record()), "identity_wrong_home")
    d.monkeypatch.setattr("deeptutor.multi_user.identity.USERS_FILE", d.users_file)
    good = d.users_file.read_text()
    d.write_users("{ not json")
    refused(d.fence(cold, d.record()), "identity_unverified")
    d.write_users(good)
    d.keep_only()  # an empty identity file proves nothing about who was erased
    refused(d.fence(cold), "erasure_set_unavailable")
    d.write_users(good)
    assert {k: v for k, v in d.snapshot().items() if "elsewhere" not in k} == {
        k: v for k, v in before.items() if "elsewhere" not in k
    }


def test_a_cut_with_no_deleted_file_needs_no_confirmation_and_sidecars_are_exempt(deployment):
    """No `delete`/`deleted` disposition on a paired file: restore without a confirmation. A
    sidecar that SQLite removed does not need one."""
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-a", "pilot-b", "bystander")
    Path(str(cold) + "-shm").unlink(missing_ok=True)
    result = d.fence(cold)
    assert result.exit_code == 0, result.output


def test_a_fence_of_a_pre_upgrade_copy_needs_no_inventory_and_prints_no_recovery_set_line(
    deployment,
):
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    result = d.fence(copy)
    assert result.exit_code == 0, result.output
    assert "Recovery set verified" not in result.output
    assert not d.inventory_path.exists()


def test_the_purge_cross_check_covers_owners_named_only_on_paired_practice_files(deployment):
    """A wrong identity source cannot hide behind a copy whose owners are all named: a Practice-only
    owner that is not named must still be current."""
    d = deployment
    cold = paired_cut(d)
    d.keep_only("pilot-b")  # pilot-a erased, bystander (Practice-only) wrongly missing too
    before = d.snapshot()
    refused(d.purge(cold, "pilot-a", record=d.record("pilot-a")), "identity_mismatch")
    assert d.snapshot() == before
