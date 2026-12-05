"""Independent loopback calendar used only in a disposable AVEN test environment."""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import UTC, datetime
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from deeptutor.services.responsibility.calendar_payload import (
    CALENDAR_FORMAT,
    CALENDAR_TARGET,
    CalendarPayload,
)
from deeptutor.services.responsibility.effects import canonical_json, sign_fact
from deeptutor.services.responsibility.effects_models import ProviderFact
from deeptutor.services.responsibility.study_calendar import request_signature


def serve(directory: Path, key: bytes, *, account: str, receiver: str, port=0):
    db_path = directory / "calendar.sqlite3"
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS events (
            uid TEXT PRIMARY KEY, account TEXT NOT NULL, destination TEXT NOT NULL,
            title TEXT NOT NULL, start_utc TEXT NOT NULL, end_utc TEXT NOT NULL,
            request BLOB NOT NULL, receipt BLOB NOT NULL)""")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body=b""):
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            size = int(self.headers.get("Content-Length", -1))
            if not 0 <= size <= 16384 or self.path not in {"/sessions", "/lookup", "/list"}:
                return self.reply(400)
            raw = self.rfile.read(size)
            if not hmac.compare_digest(
                "HMAC " + request_signature(key, self.path, raw),
                self.headers.get("Authorization", ""),
            ):
                return self.reply(403)
            if (directory / "revoked").exists():
                return self.reply(403)
            with closing(sqlite3.connect(db_path, timeout=1)) as db, db:
                if self.path == "/list":
                    events = [
                        dict(zip(("uid", "destination", "title", "start_utc", "end_utc"), row))
                        for row in db.execute(
                            "SELECT uid,destination,title,start_utc,end_utc FROM events ORDER BY uid"
                        )
                    ]
                    return self.reply(200, canonical_json(events))
                try:
                    data = json.loads(raw)
                    fields = {
                        "operation_id",
                        "action_id",
                        "attempt_id",
                        "receiver_id",
                        "store_epoch",
                        "digest",
                        "account_id",
                        "workspace_id",
                        "target",
                    }
                    required = fields | (
                        {"lookup_id"}
                        if self.path == "/lookup"
                        else {"title", "start_utc", "end_utc", "expires_at"}
                    )
                    if (
                        set(data) != required
                        or data["receiver_id"] != receiver
                        or data["account_id"] != account
                        or data["target"] != CALENDAR_TARGET
                        or data["operation_id"] != data["action_id"]
                    ):
                        return self.reply(403)
                    if self.path != "/lookup":
                        CalendarPayload.parse(
                            json.dumps(
                                {
                                    "format": CALENDAR_FORMAT,
                                    **{n: data[n] for n in ("title", "start_utc", "end_utc")},
                                }
                            )
                        )
                except (ValueError, TypeError, KeyError):
                    return self.reply(422)
                db.execute("BEGIN IMMEDIATE")
                existing = db.execute(
                    "SELECT request,receipt FROM events WHERE uid=?", (data["operation_id"],)
                ).fetchone()
                if existing:
                    original = json.loads(existing[0])
                    if any(data[field] != original[field] for field in fields):
                        return self.reply(409)
                    if self.path != "/lookup" and existing[0] != raw:
                        return self.reply(409)
                    return self.reply(200, existing[1])
                if self.path == "/lookup":
                    return self.reply(404)
                if datetime.now(UTC) >= datetime.fromisoformat(data["expires_at"]):
                    return self.reply(403)
                template = ProviderFact(
                    receipt_id=str(uuid4()),
                    **{
                        k: data[k]
                        for k in (
                            "receiver_id",
                            "store_epoch",
                            "operation_id",
                            "action_id",
                            "attempt_id",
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
                for _ in range(8):
                    fact = sign_fact(template, key)
                    receipt = canonical_json(fact.model_dump(mode="json"))
                    count = len(raw) + len(receipt)
                    if fact.byte_count == count:
                        break
                    template = template.model_copy(update={"byte_count": count})
                db.execute(
                    "INSERT INTO events VALUES(?,?,?,?,?,?,?,?)",
                    (
                        data["operation_id"],
                        account,
                        data["target"],
                        data["title"],
                        data["start_utc"],
                        data["end_utc"],
                        raw,
                        receipt,
                    ),
                )
                db.commit()
                if (directory / "drop-after-success-once").exists():
                    (directory / "drop-after-success-once").unlink()
                    self.close_connection = True
                    return
                self.reply(200, receipt)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    options = parser.parse_args()
    # The operator supplies synthetic provider secrets in the disposable directory, never in argv.
    settings = json.loads((options.directory / "provider.json").read_text())
    server = serve(
        options.directory,
        bytes.fromhex(settings["key"]),
        account=settings["account"],
        receiver=settings["receiver"],
        port=settings.get("port", 0),
    )
    (options.directory / "ready.json").write_text(json.dumps({"port": server.server_port}))
    server.serve_forever()
