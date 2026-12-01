"""Run the separately provisioned Windows paired-notes helper in a disposable profile."""

import argparse
from contextlib import closing
from datetime import UTC, datetime
from hashlib import sha256
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

from pydantic import TypeAdapter

from deeptutor.services.responsibility.effects import canonical_json, sign_fact
from deeptutor.services.responsibility.effects_models import ProviderFact
from deeptutor.services.responsibility.models import (
    NativeUID,
    UtcTimestamp,
    UUID4String,
    WorkspaceID,
)
from deeptutor.services.responsibility.paired_copy_fs import (
    FileRefusal,
    destination_state,
    discard_stage,
    pinned_directory,
    pinned_notes,
    publish_once,
    stage_body,
)
from deeptutor.services.responsibility.paired_copy_payload import (
    LOOKUP_IDENTITY,
    TARGET,
    CopyProposal,
    request_signature,
    response_signature,
)


class DeviceRefusal(RuntimeError):
    def __init__(self, status):
        self.status = status


class PairedNotes:
    """One installed helper, one scoped native account, one chosen directory."""

    def __init__(self, private_directory, key, *, account, workspace, receiver):
        self.private_directory = private_directory.absolute()
        self.db_path = self.private_directory / "pairing.sqlite3"
        if not self.db_path.is_file():
            raise ValueError("pair the helper before serving")
        self.account = TypeAdapter(NativeUID).validate_python(account)
        self.workspace = TypeAdapter(WorkspaceID).validate_python(workspace)
        self.receiver = TypeAdapter(UUID4String).validate_python(receiver)
        if not isinstance(key, bytes) or len(key) != 32:
            raise ValueError("invalid enrolled helper key")
        self.key = key
        with pinned_directory(self.private_directory) as private_id:
            self.private_id = private_id
            with closing(sqlite3.connect(self.db_path, isolation_level="IMMEDIATE")) as db, db:
                db.execute("BEGIN IMMEDIATE")
                device, expected_private = db.execute(
                    "SELECT device,private_identity FROM grant_state"
                ).fetchone()
                if private_id != expected_private:
                    raise ValueError("paired helper state moved to a different directory")
                self.device = device
                bound = (account, workspace, receiver, sha256(key).hexdigest(), device)
                prior = db.execute(
                    "SELECT account,workspace,receiver,key_fingerprint,device FROM pairing_identity"
                ).fetchone()
                if prior is None:
                    db.execute("INSERT INTO pairing_identity VALUES(?,?,?,?,?)", bound)
                elif prior != bound:
                    raise ValueError("paired helper identity differs from its original enrollment")

    @staticmethod
    def pair(private_directory, chosen_directory):
        private = private_directory.absolute()
        root = chosen_directory.absolute()
        if private == root or private.is_relative_to(root) or root.is_relative_to(private):
            raise ValueError("choose a separate private directory and grant")
        with (
            pinned_directory(private, lineage=True) as private_ids,
            pinned_directory(root, lineage=True) as root_ids,
        ):
            private_id, root_id = private_ids[-1], root_ids[-1]
            if private_id in root_ids or root_id in private_ids:
                raise ValueError("choose a separate private directory and grant")
            if private_id.split(".")[0] != root_id.split(".")[0]:
                raise ValueError("the helper and grant must use the same local volume")
            # An existing identity is preserved, even if it was revoked.
            fd = os.open(private / "pairing.sqlite3", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            with closing(sqlite3.connect(private / "pairing.sqlite3")) as db, db:
                db.executescript("""
                    CREATE TABLE grant_state (
                        device TEXT NOT NULL, grant_id TEXT NOT NULL, generation INTEGER NOT NULL,
                        root TEXT NOT NULL, root_id TEXT NOT NULL, active INTEGER NOT NULL,
                        private_identity TEXT NOT NULL);
                    CREATE TABLE pairing_identity (
                        account TEXT NOT NULL, workspace TEXT NOT NULL, receiver TEXT NOT NULL,
                        key_fingerprint TEXT NOT NULL, device TEXT PRIMARY KEY);
                    CREATE TABLE proposals (
                        id TEXT PRIMARY KEY, responsibility TEXT NOT NULL,
                        proposal BLOB NOT NULL);
                    CREATE TABLE operations (
                        id TEXT PRIMARY KEY, request BLOB NOT NULL, file_id TEXT NOT NULL,
                        fact BLOB NOT NULL, published INTEGER NOT NULL);
                    """)
                db.execute(
                    "INSERT INTO grant_state VALUES(?,?,1,?,?,1,?)",
                    (
                        sha256(uuid4().bytes).hexdigest(),
                        str(uuid4()),
                        str(root),
                        root_id,
                        private_id,
                    ),
                )

    def _grant(self, db):
        grant = db.execute(
            "SELECT device,grant_id,generation,root,root_id,active FROM grant_state"
        ).fetchone()
        if grant[0] != self.device:
            raise DeviceRefusal(403)
        return grant

    def _stage(self, db, data):
        rid = TypeAdapter(UUID4String).validate_python(data["responsibility_id"])
        device, grant, generation, root, root_id, active = self._grant(db)
        if not active:
            raise DeviceRefusal(403)
        directory = Path(root)
        with pinned_directory(directory) as directory_id, pinned_notes(directory) as notes:
            if directory_id != root_id:
                raise DeviceRefusal(409)
            if destination_state(directory, "", "") != "absent":
                raise DeviceRefusal(409)
            source_id, revision, body = notes
            proposal = CopyProposal(
                proposal_id=str(uuid4()),
                responsibility_id=rid,
                device=device,
                grant_id=grant,
                generation=generation,
                directory=directory.name,
                source_identity=source_id,
                source_revision=revision,
                byte_length=len(body),
            )
            existing = db.execute(
                "SELECT proposal FROM proposals WHERE responsibility=? LIMIT 32", (rid,)
            ).fetchall()
            for (content,) in existing:
                old = CopyProposal.model_validate_json(content)
                if old == proposal.model_copy(update={"proposal_id": old.proposal_id}):
                    return content
            if (
                len(existing) >= 32
                or db.execute("SELECT COUNT(*) FROM proposals").fetchone()[0] >= 256
            ):
                raise DeviceRefusal(409)
            content = canonical_json(proposal.model_dump(mode="json"))
            db.execute("INSERT INTO proposals VALUES(?,?,?)", (proposal.proposal_id, rid, content))
            return content

    def _fact(self, data, raw):
        template = ProviderFact(
            receipt_id=str(uuid4()),
            **{
                name: data[name]
                for name in (
                    "operation_id",
                    "action_id",
                    "attempt_id",
                    "receiver_id",
                    "store_epoch",
                    "digest",
                    "target",
                )
            },
            outcome="succeeded",
            fixture_units=1,
            byte_count=1,
            usage_final=True,
            stopped=True,
            observed_invocations=1,
            committed_effects=1,
            signature="0" * 64,
        )
        for _ in range(4):
            fact = sign_fact(template, self.key)
            wire = canonical_json(fact.model_dump(mode="json"))
            measured = len(raw) + len(wire)
            if measured == fact.byte_count:
                return wire
            template = template.model_copy(update={"byte_count": measured})
        raise DeviceRefusal(500)

    def _operation(self, db, operation):
        return db.execute(
            "SELECT request,file_id,fact,published FROM operations WHERE id=?", (operation,)
        ).fetchone()

    def _lookup(self, db, data):
        if set(data) != {*LOOKUP_IDENTITY, "lookup_id"} or data["receiver_id"] != self.receiver:
            raise DeviceRefusal(403)
        TypeAdapter(UUID4String).validate_python(data["lookup_id"])
        operation = TypeAdapter(UUID4String).validate_python(data["operation_id"])
        existing = self._operation(db, operation)
        if existing is None:
            raise DeviceRefusal(404)
        complete_request, file_id, fact, published = existing
        saved = json.loads(complete_request)
        if any(data[name] != saved[name] for name in LOOKUP_IDENTITY):
            raise DeviceRefusal(409)
        if published:
            return fact
        proposal = CopyProposal.model_validate(saved["proposal"])
        device, grant, generation, root, root_id, active = self._grant(db)
        if not active or (device, grant, generation) != (
            proposal.device,
            proposal.grant_id,
            proposal.generation,
        ):
            raise DeviceRefusal(404)
        try:
            (self.private_directory / (operation + ".copy")).lstat()
        except FileNotFoundError:
            pass
        else:
            # A pathname with the same file identity can be a link to a
            # staging file that was never renamed. Keep the outcome open.
            raise DeviceRefusal(404)
        directory = Path(root)
        with pinned_directory(directory) as checked_root:
            if (
                checked_root != root_id
                or destination_state(directory, file_id, proposal.source_revision) != "published"
            ):
                raise DeviceRefusal(404)
            db.execute("UPDATE operations SET published=1 WHERE id=?", (operation,))
        return fact

    def _apply(self, db, data, raw, *, after_prepare, after_publish):
        names = {
            "operation_id",
            "action_id",
            "attempt_id",
            "receiver_id",
            "store_epoch",
            "digest",
            "expires_at",
            "account_id",
            "workspace_id",
            "target",
            "proposal",
            "responsibility_id",
        }
        if (
            set(data) != names
            or data["target"] != TARGET
            or data["receiver_id"] != self.receiver
            or data["operation_id"] != data["action_id"]
        ):
            raise DeviceRefusal(403)
        operation = TypeAdapter(UUID4String).validate_python(data["operation_id"])
        expiry = TypeAdapter(UtcTimestamp).validate_python(data["expires_at"])
        proposal = CopyProposal.model_validate(data["proposal"])
        current_grant = self._grant(db)
        device, grant, generation, root, root_id, active = current_grant
        if (
            not active
            or (proposal.device, proposal.grant_id, proposal.generation)
            != (device, grant, generation)
            or proposal.responsibility_id != data["responsibility_id"]
        ):
            raise DeviceRefusal(403)
        existing = self._operation(db, operation)
        if existing:
            if existing[0] != raw:
                raise DeviceRefusal(409)
            if existing[3]:
                return existing[2]
            raise DeviceRefusal(404)
        directory = Path(root)
        with pinned_directory(directory) as checked_root:
            if checked_root != root_id:
                raise DeviceRefusal(409)
            saved = db.execute(
                "SELECT proposal FROM proposals WHERE id=? AND responsibility=?",
                (proposal.proposal_id, proposal.responsibility_id),
            ).fetchone()
            if saved is None or saved[0] != canonical_json(proposal.model_dump(mode="json")):
                raise DeviceRefusal(409)
            if destination_state(directory, "", "") != "absent":
                raise DeviceRefusal(409)
            with pinned_notes(directory) as (source_id, revision, body):
                if (source_id, revision, len(body)) != (
                    proposal.source_identity,
                    proposal.source_revision,
                    proposal.byte_length,
                ):
                    raise DeviceRefusal(409)
                if datetime.now(UTC) >= datetime.fromisoformat(expiry):
                    raise DeviceRefusal(403)
                if db.execute("SELECT 1 FROM operations LIMIT 1").fetchone():
                    raise DeviceRefusal(409)
                fact = self._fact(data, raw)
                file_id = stage_body(self.private_directory, operation, body)
                db.execute(
                    "INSERT INTO operations VALUES(?,?,?,?,0)", (operation, raw, file_id, fact)
                )
                db.commit()
                if after_prepare is not None:
                    after_prepare()
                # Other helper processes can revoke between transactions. Hold
                # the new lock from the current grant check through publication.
                db.execute("BEGIN IMMEDIATE")
                if self._grant(db) != current_grant or datetime.now(UTC) >= datetime.fromisoformat(
                    expiry
                ):
                    raise DeviceRefusal(403)
                publish_once(self.private_directory, directory, operation, file_id, revision)
                if after_publish is not None:
                    after_publish()
                db.execute("UPDATE operations SET published=1 WHERE id=?", (operation,))
                return fact

    def _revoke(self, db):
        db.execute("UPDATE grant_state SET active=0,generation=generation+1 WHERE active=1")
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        pending = db.execute(
            "SELECT id,request,file_id FROM operations WHERE published=0"
        ).fetchall()
        for operation, raw, file_id in pending:
            TypeAdapter(UUID4String).validate_python(operation)
            proposal = CopyProposal.model_validate(json.loads(raw)["proposal"])
            discard_stage(self.private_directory, operation, file_id, proposal.source_revision)
        return b'{"revoked":true}'

    def perform(self, path, raw, *, after_prepare=None, after_publish=None):
        data = json.loads(raw)
        if not isinstance(data, dict) or (
            path != "/lookup"
            and (
                data.get("account_id") != self.account or data.get("workspace_id") != self.workspace
            )
        ):
            raise DeviceRefusal(403)
        with pinned_directory(self.private_directory) as private_id:
            if private_id != self.private_id:
                raise DeviceRefusal(403)
            with closing(sqlite3.connect(self.db_path, isolation_level="IMMEDIATE")) as db, db:
                db.execute("BEGIN IMMEDIATE")
                if path == "/lookup":
                    return self._lookup(db, data)
                if path in {"/proposal", "/revoke"}:
                    if set(data) != {"account_id", "workspace_id", "responsibility_id", "nonce"}:
                        raise DeviceRefusal(400)
                    TypeAdapter(UUID4String).validate_python(data["nonce"])
                    if path == "/proposal":
                        return self._stage(db, data)
                    return self._revoke(db)
                if path != "/copy":
                    raise DeviceRefusal(404)
                return self._apply(
                    db, data, raw, after_prepare=after_prepare, after_publish=after_publish
                )


def make_server(device, port, *, after_publish=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            code, reply = 400, b""
            try:
                self.connection.settimeout(2)
                size = int(self.headers.get("Content-Length", -1))
                if not 0 < size <= 8192 or self.path not in {
                    "/proposal",
                    "/copy",
                    "/lookup",
                    "/revoke",
                }:
                    raise DeviceRefusal(400)
                raw = self.rfile.read(size)
                if len(raw) != size or not hmac.compare_digest(
                    "HMAC " + request_signature(device.key, self.path, raw),
                    self.headers.get("Authorization", ""),
                ):
                    raise DeviceRefusal(403)
                reply = device.perform(self.path, raw, after_publish=after_publish)
                code = 200
            except DeviceRefusal as exc:
                code = exc.status
            except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, FileRefusal):
                code = 409
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            if code == 200:
                self.send_header(
                    "X-Paired-Notes-Signature",
                    response_signature(device.key, self.path, raw, reply),
                )
            self.end_headers()
            self.wfile.write(reply)

    return HTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("pair", "serve"))
    parser.add_argument("--private-directory", type=Path, required=True)
    parser.add_argument("--grant-directory", type=Path)
    options = parser.parse_args()
    if options.operation == "pair":
        if options.grant_directory is None:
            parser.error("pair requires --grant-directory")
        PairedNotes.pair(options.private_directory, options.grant_directory)
        return
    if options.grant_directory is not None:
        parser.error("a running helper uses its saved directory grant")
    settings = json.loads((options.private_directory / "provider.json").read_text(encoding="utf-8"))
    device = PairedNotes(
        options.private_directory,
        bytes.fromhex(settings["key"]),
        account=settings["account"],
        workspace=settings["workspace"],
        receiver=settings["receiver"],
    )
    with make_server(device, settings["port"]) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
