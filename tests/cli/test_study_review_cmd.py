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
import stat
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

    def record(self, *names, date="2026-11-26", file="operator-record.json"):
        path = self.home / file
        path.write_text(
            json.dumps(
                {
                    "erased": [
                        {"owner_id": self.ids[n], "erased_on": date, "verified_by": "ops-admin"}
                        for n in names
                    ]
                }
            )
        )
        return path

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
    import fcntl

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
    with (d.directory / "study-reviews.lock").open("a+b") as held:
        fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)  # the study-review process
        refused(d.purge(copy, "pilot-a", record=record), "store_locked")
        refused(d.fence(copy, record), "store_locked")
    assert copy.read_bytes() == before
    assert d.purge(copy, "pilot-a", record=record).exit_code == 0  # the lock was released


def test_purge_refuses_the_live_store_a_link_and_an_unlisted_file(deployment):
    d = deployment
    copy = d.v2_copy("pilot-a", "pilot-b")
    d.keep_only("pilot-b", "bystander")
    link = d.directory / "study-reviews-v1.sqlite3.pre-v3-20990101T000000Z"
    link.symlink_to(copy)
    stray = d.home / "stray.sqlite3"
    stray.write_bytes(copy.read_bytes())
    for argument, code in (
        (d.live, "copy_is_live"),
        (link, "copy_unavailable"),
        (stray, "generation_unknown"),
        (d.home / "missing.sqlite3", "copy_unavailable"),
    ):
        refused(d.purge(argument, "pilot-a", record=d.record("pilot-a")), code)
    assert stray.read_bytes() == copy.read_bytes()


# -- purge-copy: the cold backup, its inventory and its recovery set ---------------------------------


def test_purge_a_cold_backup_lists_the_recovery_set_and_rewrites_the_inventory(
    deployment, caplog, log_key
):
    d = deployment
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
    assert stat.S_IMODE(d.inventory_path.stat().st_mode) == 0o600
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

    result = d.fence(cold, d.record("pilot-a", file="restore-record.json"))

    assert result.exit_code == 0, result.output
    entry = d.inventory()["backups"][0]
    assert entry["fenced_at"]
    study = [f for f in entry["files"] if f["role"] == "study_review"][0]
    assert study["sha256"] == hashlib.sha256(cold.read_bytes()).hexdigest()  # re-runnable
    assert d.fence(cold, d.record("pilot-a", file="restore-record.json")).exit_code == 0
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
