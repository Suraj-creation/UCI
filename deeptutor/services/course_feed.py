"""One operator-provisioned, read-only course feed and its durable subscription."""

from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

Scope = tuple[str, str, str]
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}\Z")
_MAX_CHANGES = 512
_MAX_BYTES = 512 * 1024


class FeedConflict(ValueError):
    """The source grant or subscription changed since the user viewed it."""


class FeedUnavailable(Exception):
    """The provider snapshot could not be verified."""


def _digest(value) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    try:
        return hashlib.sha256(raw.encode()).hexdigest()
    except UnicodeEncodeError as exc:
        raise FeedUnavailable() from exc


def _read(path: Path, limit: int):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or getattr(before, "st_file_attributes", 0) & 0x400:
        raise FeedUnavailable()
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    with os.fdopen(os.open(path, flags), "rb") as source:
        if not os.path.samestat(before, os.fstat(source.fileno())):
            raise FeedUnavailable()
        raw = source.read(limit + 1)
    if len(raw) > limit:
        raise FeedUnavailable()
    return json.loads(raw)


@dataclass(frozen=True)
class _Subscription:
    generation: int = 0
    binding: str = ""
    cursor: int = 0
    prefix: str = ""
    last_success: float | None = None
    ended: str = ""


class CourseFeed:
    """No source path, feed URL or credential comes from a client or model."""

    def __init__(self, directory: Path):
        self.directory = directory
        self.database = directory / "subscriptions.sqlite3"

    def _grant(self, scope):
        try:
            if (
                self.directory.is_symlink()
                or getattr(self.directory, "is_junction", lambda: False)()
            ):
                raise FeedUnavailable()
            grant = _read(self.directory / "grant.json", 4096)
            fields = {
                "owner_id",
                "workspace_id",
                "course_id",
                "source_id",
                "origin",
                "grant_id",
                "state",
            }
            if not isinstance(grant, dict) or set(grant) != fields:
                raise FeedUnavailable()
            if tuple(grant[key] for key in ("owner_id", "workspace_id", "course_id")) != scope:
                return None
            if (
                grant["state"] not in ("active", "revoked", "deleted")
                or not _IDENTIFIER.fullmatch(grant["source_id"])
                or not _IDENTIFIER.fullmatch(grant["grant_id"])
                or not isinstance(grant["origin"], str)
                or not 1 <= len(grant["origin"].strip()) <= 160
            ):
                raise FeedUnavailable()
            grant["origin"].encode("utf-8")
            return grant
        except FileNotFoundError:
            return None
        except (OSError, UnicodeError, ValueError, TypeError, RecursionError) as exc:
            raise FeedUnavailable() from exc

    def _changes(self, grant):
        try:
            doc = _read(self.directory / "events.json", _MAX_BYTES)
            if (
                not isinstance(doc, dict)
                or set(doc) != {"source_id", "changes"}
                or doc["source_id"] != grant["source_id"]
                or not isinstance(doc["changes"], list)
                or len(doc["changes"]) > _MAX_CHANGES
            ):
                raise FeedUnavailable()
            previous = {}
            delivered = {}
            for event in doc["changes"]:
                if not isinstance(event, dict) or set(event) != {"item_id", "revision", "title"}:
                    raise FeedUnavailable()
                item, revision, title = event["item_id"], event["revision"], event["title"]
                if (
                    not isinstance(item, str)
                    or not _IDENTIFIER.fullmatch(item)
                    or type(revision) is not int
                    or not 1 <= revision <= (1 << 53) - 1
                    or title is not None
                    and (not isinstance(title, str) or not 1 <= len(title.strip()) <= 400)
                ):
                    raise FeedUnavailable()
                identity = (item, revision)
                if identity in delivered:
                    if delivered[identity] != event:
                        raise FeedUnavailable()
                    continue
                delivered[identity] = event
                prior = previous.get(item)
                if prior and revision <= prior["revision"]:
                    raise FeedUnavailable()
                if isinstance(event.get("title"), str):
                    event["title"].encode("utf-8")
                previous[item] = event
            return doc["changes"]
        except (OSError, ValueError, TypeError, UnicodeError, RecursionError) as exc:
            raise FeedUnavailable() from exc

    def _store(self, *, create=False):
        if self.database.is_symlink() or getattr(self.database, "is_junction", lambda: False)():
            raise FeedUnavailable()
        mode = "rwc" if create else "rw"
        db = sqlite3.connect(
            self.database.absolute().as_uri() + "?mode=" + mode, uri=True, timeout=3
        )
        try:
            if create:
                db.execute("""CREATE TABLE IF NOT EXISTS subscriptions (
                    owner TEXT, workspace TEXT, course TEXT, generation INTEGER NOT NULL,
                    binding TEXT NOT NULL, cursor INTEGER NOT NULL, prefix TEXT NOT NULL,
                    last_success REAL, ended TEXT NOT NULL, PRIMARY KEY(owner, workspace, course))""")
            return db
        except BaseException:
            db.close()
            raise

    @staticmethod
    def _row(db, scope):
        row = db.execute(
            """SELECT generation,binding,cursor,prefix,last_success,ended FROM subscriptions
                            WHERE owner=? AND workspace=? AND course=?""",
            scope,
        ).fetchone()
        return _Subscription(*row) if row else _Subscription()

    @staticmethod
    def _save(db, scope, sub):
        db.execute(
            """INSERT OR REPLACE INTO subscriptions VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                *scope,
                sub.generation,
                sub.binding,
                sub.cursor,
                sub.prefix,
                sub.last_success,
                sub.ended,
            ),
        )

    def subscriptions(self):
        if not self.database.exists():
            return []
        with closing(self._store()) as db:
            return db.execute(
                "SELECT owner,workspace,course FROM subscriptions WHERE binding<>''"
            ).fetchall()

    @staticmethod
    def _binding(grant):
        return _digest({key: value for key, value in grant.items() if key != "state"})

    def _inspect(self, scope, sub, *, advance=False):
        view = dict(
            status="unconfigured",
            connected=bool(sub.binding),
            generation=sub.generation,
            binding=None,
            origin=None,
            cursor=sub.cursor,
            last_success=sub.last_success,
            alerts=[],
        )
        original = sub
        try:
            grant = self._grant(scope)
            if grant is None:
                view["status"] = "unavailable" if sub.binding else sub.ended or "unconfigured"
                return view, sub
            binding = self._binding(grant)
            if grant["state"] != "active":
                view["status"] = grant["state"]
                ended = _Subscription(
                    sub.generation + 1, last_success=sub.last_success, ended=grant["state"]
                )
                return view, ended if advance and sub.binding else sub
            view.update(binding=binding, origin=grant["origin"])
            if binding != sub.binding:
                view["status"] = "changed" if sub.binding else "available"
                return view, sub
            changes = self._changes(grant)
            if len(changes) < sub.cursor or _digest(changes[: sub.cursor]) != sub.prefix:
                raise FeedUnavailable()
            if advance:
                sub = _Subscription(
                    sub.generation, binding, len(changes), _digest(changes), time.time()
                )
                view.update(cursor=sub.cursor, last_success=sub.last_success)
            if len(changes) != sub.cursor:
                view["status"] = "behind"
                return view, sub
            latest = {}
            for event in changes:
                current = latest.get(event["item_id"])
                if current is None or current["revision"] < event["revision"]:
                    latest[event["item_id"]] = event
            # Show the latest revision of each item. Once deleted, the previous title is withheld.
            alerts = []
            seen = set()
            for event in reversed(changes):
                item = event["item_id"]
                if item in seen or event != latest[item]:
                    continue
                seen.add(item)
                alerts.append(
                    dict(
                        id=_digest([scope, binding, item, event["revision"]]),
                        item_id=item,
                        revision=event["revision"],
                        title=event["title"],
                        kind="deleted" if event["title"] is None else "updated",
                        origin=grant["origin"],
                    )
                )
                if len(alerts) == 25:
                    break
            if self._grant(scope) != grant:
                raise FeedUnavailable()
            view.update(status="current", alerts=alerts)
            return view, sub
        except FeedUnavailable:
            view.update(
                status="unavailable",
                alerts=[],
                cursor=original.cursor,
                last_success=original.last_success,
            )
            # A failed check never moves the cursor or last successful check.
            return view, None

    def view(self, scope: Scope):
        if not self.database.exists():
            return self._inspect(scope, _Subscription())[0]
        with closing(self._store()) as db:
            return self._inspect(scope, self._row(db, scope))[0]

    def connect(self, scope: Scope, binding: str, generation: int):
        grant = self._grant(scope)
        if not grant or grant["state"] != "active" or self._binding(grant) != binding:
            raise FeedConflict()
        with closing(self._store(create=True)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            sub = self._row(db, scope)
            if self._grant(scope) != grant or generation != sub.generation:
                raise FeedConflict()
            if sub.binding != binding:
                sub = _Subscription(sub.generation + 1, binding, 0, _digest([]))
                self._save(db, scope, sub)
        return self.check(scope)

    def disconnect(self, scope: Scope, generation: int):
        if not self.database.exists():
            raise FeedConflict()
        with closing(self._store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            sub = self._row(db, scope)
            if generation != sub.generation:
                raise FeedConflict()
            if sub.binding:
                self._save(db, scope, _Subscription(sub.generation + 1))
        return self.view(scope)

    def check(self, scope: Scope, generation: int | None = None):
        if not self.database.exists():
            return self.view(scope)
        with closing(self._store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            sub = self._row(db, scope)
            if generation is not None and generation != sub.generation:
                raise FeedConflict()
            view, updated = self._inspect(scope, sub, advance=True)
            if updated is not None and updated != sub:
                self._save(db, scope, updated)
                view.update(connected=bool(updated.binding), generation=updated.generation)
            return view
