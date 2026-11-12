"""PostgreSQL session store for institutional context (sub-draft E §E5).

Implements the subset of ``SessionStoreProtocol`` a cohort-tutor ``chat`` turn
uses, with the personal SQLite store's return shapes (epoch-float timestamps,
integer message ids). Every query is scoped by tenant, Person and ContextRef.
Anything else raises ``StoreRefused``; there is no fallback to SQLite (I4, I5).

Deviation recorded in the ledger: the turn-submission ledger
(``reserve_submission`` and friends) is not offered. The cohort tutor sends no
``client_submission_id`` (F6), and the store refuses one.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
import time
from typing import Any
import uuid

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from deeptutor.institution.db import tables as T
from deeptutor.institution.errors import InstitutionError
from deeptutor.institution.ids import new_id
from deeptutor.services.session.ask_user_trace import select_ask_user_events
from deeptutor.services.session.protocol import ActiveTurnConflict
from deeptutor.services.session.scope import StoreScope

ACTIVE = ("queued", "running", "waiting_input")
TERMINAL = ("completed", "failed", "cancelled")
ASK_USER_KEYS = ("ask_user", "ask_user_resolved")


class StoreRefused(InstitutionError):
    status, code = 409, "store.refused"


def _epoch(value: datetime | None) -> float | None:
    return value.timestamp() if value is not None else None


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class Binding:
    tenant_id: str
    person_id: str
    context_ref_id: str
    membership_id: str
    run_id: str


class PgConversationStore:
    """One store per (tenant, ContextRef, Person); cached by ``store_scope``."""

    def __init__(self, engine: Engine, binding: Binding) -> None:
        self.engine = engine
        self.b = binding
        self.store_scope = StoreScope("pg", f"{binding.tenant_id}:{binding.context_ref_id}", binding.person_id)

    # ------------------------------------------------------------- plumbing

    async def _run(self, fn, *args, **kwargs):
        return await asyncio.to_thread(fn, *args, **kwargs)

    def _begin(self):
        return self.engine.begin()

    def _session_q(self):
        s = T.inst_session
        return s.select().where(s.c.tenant_id == self.b.tenant_id, s.c.person_id == self.b.person_id,
                                s.c.context_ref_id == self.b.context_ref_id)

    def _owned_session(self, conn: Connection, session_id: str, *, for_update: bool = False) -> dict | None:
        stmt = self._session_q().where(T.inst_session.c.id == str(session_id))
        if for_update:
            stmt = stmt.with_for_update()
        row = conn.execute(stmt).mappings().first()
        return dict(row) if row else None

    def _owned_turn(self, conn: Connection, turn_id: str, *, for_update: bool = False) -> dict | None:
        t, s = T.inst_turn, T.inst_session
        stmt = (sa.select(t).join(s, sa.and_(s.c.tenant_id == t.c.tenant_id, s.c.id == t.c.session_id))
                .where(t.c.tenant_id == self.b.tenant_id, t.c.id == str(turn_id),
                       s.c.person_id == self.b.person_id, s.c.context_ref_id == self.b.context_ref_id))
        if for_update:
            stmt = stmt.with_for_update(of=t)
        row = conn.execute(stmt).mappings().first()
        return dict(row) if row else None

    def _serialize_session(self, conn: Connection, row: dict) -> dict[str, Any]:
        t = T.inst_turn
        latest = conn.execute(sa.select(t.c.status, t.c.capability).where(
            t.c.tenant_id == self.b.tenant_id, t.c.session_id == row["id"])
            .order_by(t.c.updated_at.desc()).limit(1)).first()
        active = conn.execute(sa.select(t.c.id).where(
            t.c.tenant_id == self.b.tenant_id, t.c.session_id == row["id"], t.c.status.in_(ACTIVE))
            .order_by(t.c.updated_at.desc()).limit(1)).scalar_one_or_none()
        return {
            "id": row["id"], "session_id": row["id"], "title": row["title"],
            "created_at": _epoch(row["created_at"]), "updated_at": _epoch(row["updated_at"]),
            "deleted_at": _epoch(row["deleted_at"]), "compressed_summary": row["compressed_summary"],
            "summary_up_to_msg_id": int(row["summary_up_to_msg_id"]), "preferences": dict(row["preferences"] or {}),
            "status": latest.status if latest else "idle", "active_turn_id": active or "",
            "capability": latest.capability if latest else "",
        }

    def _last_seq(self, conn: Connection, turn_id: str) -> int:
        e = T.inst_turn_event
        return int(conn.execute(sa.select(sa.func.coalesce(sa.func.max(e.c.seq), 0)).where(
            e.c.tenant_id == self.b.tenant_id, e.c.turn_id == turn_id)).scalar_one())

    def _serialize_turn(self, conn: Connection, row: dict) -> dict[str, Any]:
        return {
            "id": row["id"], "turn_id": row["id"], "session_id": row["session_id"],
            "capability": row["capability"], "status": row["status"], "error": row["error"],
            "created_at": _epoch(row["created_at"]), "updated_at": _epoch(row["updated_at"]),
            "finished_at": _epoch(row["finished_at"]), "last_seq": self._last_seq(conn, row["id"]),
            "owner_id": row["owner_id"], "fencing_token": int(row["fencing_token"]),
            "state_version": int(row["state_version"]), "failure_code": row["failure_code"],
            "retryable": bool(row["retryable"]), "assistant_message_id": row["assistant_message_id"],
        }

    @staticmethod
    def _serialize_message(row: dict) -> dict[str, Any]:
        return {
            "id": int(row["id"]), "session_id": row["session_id"], "role": row["role"], "content": row["content"],
            "capability": row["capability"], "events": list(row["events"] or []), "attachments": [],
            "metadata": dict(row["metadata"] or {}), "created_at": _epoch(row["created_at"]),
            "parent_message_id": int(row["parent_message_id"]) if row["parent_message_id"] is not None else None,
        }

    @staticmethod
    def _event_payload(row: dict, session_id: str) -> dict[str, Any]:
        event = dict(row["event"] or {})
        return {"type": event.get("type", ""), "source": event.get("source", ""), "stage": event.get("stage", ""),
                "content": event.get("content", "") or "", "metadata": event.get("metadata") or {},
                "session_id": session_id, "turn_id": row["turn_id"], "seq": int(row["seq"]),
                "timestamp": event.get("timestamp")}

    # ------------------------------------------------------------- sessions

    def _create_session_sync(self, title: str | None = None) -> dict[str, Any]:
        stamp = _now()
        session_id = new_id()
        resolved = ((title or "New conversation").strip() or "New conversation")[:100]
        with self._begin() as conn:
            conn.execute(T.inst_session.insert().values(
                id=session_id, tenant_id=self.b.tenant_id, person_id=self.b.person_id,
                context_ref_id=self.b.context_ref_id, membership_id=self.b.membership_id, run_id=self.b.run_id,
                title=resolved, preferences={}, updated_at=stamp))
            return self._serialize_session(conn, dict(self._owned_session(conn, session_id)))

    async def create_session(self, title: str | None = None, session_id: str | None = None) -> dict[str, Any]:
        # Ids are always server-generated: a client id is a selector, never authority (I3).
        return await self._run(self._create_session_sync, title)

    def _get_session_sync(self, session_id: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = self._owned_session(conn, session_id)
            return self._serialize_session(conn, row) if row else None

    async def get_session(self, session_id: str) -> dict[str, Any] | None:
        return await self._run(self._get_session_sync, session_id)

    async def ensure_session(self, session_id: str | None = None) -> dict[str, Any]:
        if session_id:
            session = await self.get_session(session_id)
            if session is not None and session["deleted_at"] is None:
                return session
        return await self.create_session()

    def _list_sessions_sync(self, limit: int, offset: int, deleted: bool = False) -> list[dict[str, Any]]:
        s = T.inst_session
        stmt = self._session_q().where(s.c.deleted_at.is_not(None) if deleted else s.c.deleted_at.is_(None))
        with self.engine.connect() as conn:
            rows = conn.execute(stmt.order_by(s.c.updated_at.desc()).limit(max(1, min(limit, 200)))
                                .offset(max(0, offset))).mappings().all()
            return [self._serialize_session(conn, dict(r)) for r in rows]

    async def list_sessions(self, limit: int = 50, offset: int = 0, *, workspace_id: str | None = None) -> list[dict]:
        return await self._run(self._list_sessions_sync, limit, offset)

    async def list_deleted_sessions(self, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        return await self._run(self._list_sessions_sync, limit, offset, True)

    def _search_sync(self, query: str, limit: int, offset: int) -> dict[str, Any]:
        s = T.inst_session
        like = f"%{(query or '').lower()[:100]}%"
        with self.engine.connect() as conn:
            rows = conn.execute(self._session_q().where(s.c.deleted_at.is_(None), sa.func.lower(s.c.title).like(like))
                                .order_by(s.c.updated_at.desc()).limit(limit).offset(offset)).mappings().all()
            return {"sessions": [self._serialize_session(conn, dict(r)) for r in rows], "total": len(rows)}

    async def search_sessions(self, query: str, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        return await self._run(self._search_sync, query, limit, offset)

    def _update_session_sync(self, session_id: str, **values: Any) -> bool:
        with self._begin() as conn:
            if self._owned_session(conn, session_id, for_update=True) is None:
                return False
            conn.execute(T.inst_session.update().where(T.inst_session.c.id == str(session_id)).values(**values))
            return True

    async def update_session_title(self, session_id: str, title: str) -> bool:
        return await self._run(self._update_session_sync, session_id, title=(title or "").strip()[:100] or "New conversation",
                               updated_at=_now())

    async def soft_delete_session(self, session_id: str) -> bool:
        return await self._run(self._update_session_sync, session_id, deleted_at=_now())

    async def restore_session(self, session_id: str) -> bool:
        return await self._run(self._update_session_sync, session_id, deleted_at=None)

    async def update_summary(self, session_id: str, summary: str, up_to_msg_id: int | str) -> bool:
        return await self._run(self._update_session_sync, session_id, compressed_summary=summary or "",
                               summary_up_to_msg_id=max(0, int(up_to_msg_id)))

    def _merge_preferences_sync(self, session_id: str, preferences: dict[str, Any]) -> bool:
        with self._begin() as conn:
            row = self._owned_session(conn, session_id, for_update=True)
            if row is None:
                return False
            patch = {k: v for k, v in dict(preferences or {}).items() if k != "learning_experience"}
            merged = {**dict(row["preferences"] or {}), **patch}
            conn.execute(T.inst_session.update().where(T.inst_session.c.id == row["id"]).values(preferences=merged))
            return True

    async def update_session_preferences(self, session_id: str, preferences: dict[str, Any]) -> bool:
        return await self._run(self._merge_preferences_sync, session_id, preferences)

    async def get_session_summaries(self, session_ids: list[str]) -> list[dict[str, Any]]:
        found = [await self.get_session(sid) for sid in session_ids]
        return [s for s in found if s is not None]

    # ---------------------------------------------------------------- turns

    def _begin_turn_sync(self, session_id: str, capability: str, turn_id: str | None, owner_id: str,
                         fencing_token: int) -> dict[str, Any]:
        stamp = _now()
        resolved = turn_id or f"turn_{int(time.time() * 1000)}_{uuid.uuid4().hex[:10]}"
        try:
            with self._begin() as conn:
                session = self._owned_session(conn, session_id, for_update=True)
                if session is None or session["deleted_at"] is not None:
                    raise ValueError(f"Session not found: {session_id}")
                active = conn.execute(sa.select(T.inst_turn.c.id).where(
                    T.inst_turn.c.tenant_id == self.b.tenant_id, T.inst_turn.c.session_id == session["id"],
                    T.inst_turn.c.status.in_(ACTIVE))).scalar_one_or_none()
                if active:
                    raise ActiveTurnConflict(f"Session already has an active turn: {active}", turn_id=str(active))
                conn.execute(T.inst_turn.insert().values(
                    id=resolved, tenant_id=self.b.tenant_id, session_id=session["id"], capability=capability or "",
                    status="running", owner_id=owner_id or "", fencing_token=max(0, int(fencing_token)),
                    updated_at=stamp))
                return self._serialize_turn(conn, dict(self._owned_turn(conn, resolved)))
        except sa.exc.IntegrityError as exc:
            raise ActiveTurnConflict(f"Session already has an active turn: {session_id}") from exc

    async def begin_turn(self, session_id: str, capability: str = "", *, turn_id: str | None = None,
                         owner_id: str = "", fencing_token: int = 0, submission_id: str | None = None) -> dict:
        if submission_id:
            raise StoreRefused("Message resubmission is not available in the cohort tutor.")
        return await self._run(self._begin_turn_sync, session_id, capability, turn_id, owner_id, fencing_token)

    async def create_turn(self, session_id: str, capability: str = "") -> dict[str, Any]:
        return await self.begin_turn(session_id, capability)

    def _get_turn_sync(self, turn_id: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = self._owned_turn(conn, turn_id)
            return self._serialize_turn(conn, row) if row else None

    async def get_turn(self, turn_id: str) -> dict[str, Any] | None:
        return await self._run(self._get_turn_sync, turn_id)

    def _active_sync(self, session_id: str) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            if self._owned_session(conn, session_id) is None:
                return []
            t = T.inst_turn
            rows = conn.execute(t.select().where(t.c.tenant_id == self.b.tenant_id, t.c.session_id == str(session_id),
                                                 t.c.status.in_(ACTIVE)).order_by(t.c.updated_at.desc())).mappings()
            return [self._serialize_turn(conn, dict(r)) for r in rows]

    async def get_active_turn(self, session_id: str) -> dict[str, Any] | None:
        turns = await self._run(self._active_sync, session_id)
        return turns[0] if turns else None

    async def list_active_turns(self, session_id: str) -> list[dict[str, Any]]:
        return await self._run(self._active_sync, session_id)

    async def list_orphaned_failed_turns(self, session_id: str) -> list[dict[str, Any]]:
        return []

    def _transition_sync(self, turn_id: str, status: str, expected_status: str | None, fencing_token: int | None,
                         error: str, failure_code: str, retryable: bool) -> bool:
        if status not in ACTIVE + TERMINAL:
            raise ValueError(f"Unsupported turn status: {status}")
        with self._begin() as conn:
            current = self._owned_turn(conn, turn_id, for_update=True)
            if current is None:
                return False
            if expected_status is not None and current["status"] != expected_status:
                return False
            if fencing_token is not None and int(current["fencing_token"]) != int(fencing_token):
                return False
            if current["status"] in TERMINAL and current["status"] != status:
                return False
            stamp = _now()
            t = T.inst_turn
            conn.execute(t.update().where(t.c.tenant_id == self.b.tenant_id, t.c.id == current["id"]).values(
                status=status, error=error or "", failure_code=failure_code or "", updated_at=stamp,
                finished_at=stamp if status in TERMINAL else None, state_version=t.c.state_version + 1,
                retryable=bool(retryable)))
            return True

    async def transition_turn(self, turn_id: str, status: str, *, expected_status: str | None = None,
                              fencing_token: int | None = None, error: str = "", failure_code: str = "",
                              retryable: bool = False) -> bool:
        return await self._run(self._transition_sync, turn_id, status, expected_status, fencing_token, error,
                               failure_code, retryable)

    async def update_turn_status(self, turn_id: str, status: str, error: str = "") -> bool:
        return await self.transition_turn(turn_id, status, error=error)

    def _append_sync(self, turn_id: str, events: list[dict[str, Any]], fencing_token: int | None) -> list[dict]:
        with self._begin() as conn:
            turn = self._owned_turn(conn, turn_id, for_update=True)
            if turn is None:
                raise ValueError(f"Turn not found: {turn_id}")
            if fencing_token is not None and int(turn["fencing_token"]) != int(fencing_token):
                raise RuntimeError(f"Turn lease lost: {turn_id}")
            e = T.inst_turn_event
            next_seq = self._last_seq(conn, turn["id"]) + 1
            payloads: list[dict[str, Any]] = []
            for event in events:
                provided = int(event.get("seq") or 0)
                seq = provided if provided > 0 else next_seq
                next_seq = max(next_seq, seq + 1)
                stored = {"type": event.get("type", ""), "source": event.get("source", ""),
                          "stage": event.get("stage", ""), "content": event.get("content", "") or "",
                          "metadata": event.get("metadata") or {},
                          "timestamp": float(event.get("timestamp") or time.time())}
                existing = conn.execute(sa.select(e.c.event).where(e.c.tenant_id == self.b.tenant_id,
                                                                   e.c.turn_id == turn["id"], e.c.seq == seq)).scalar_one_or_none()
                if existing is not None:
                    if {k: existing.get(k) for k in ("type", "source", "stage", "content", "metadata")} != \
                            {k: stored[k] for k in ("type", "source", "stage", "content", "metadata")}:
                        raise ValueError(f"Turn event conflict: {turn_id} seq={seq}")
                    stored["timestamp"] = existing.get("timestamp")
                else:
                    conn.execute(e.insert().values(tenant_id=self.b.tenant_id, turn_id=turn["id"], seq=seq, event=stored))
                payloads.append({**dict(event), **stored, "seq": seq, "turn_id": turn["id"],
                                 "session_id": event.get("session_id") or turn["session_id"]})
            if events:
                conn.execute(T.inst_turn.update().where(T.inst_turn.c.id == turn["id"]).values(updated_at=_now()))
            return payloads

    async def append_events(self, turn_id: str, events: list[dict[str, Any]], *,
                            fencing_token: int | None = None) -> list[dict[str, Any]]:
        return await self._run(self._append_sync, turn_id, events, fencing_token)

    async def append_turn_event(self, turn_id: str, event: dict[str, Any]) -> dict[str, Any]:
        return (await self.append_events(turn_id, [event]))[0]

    def _events_sync(self, turn_id: str, after_seq: int) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            turn = self._owned_turn(conn, turn_id)
            if turn is None:
                return []
            e = T.inst_turn_event
            rows = conn.execute(e.select().where(e.c.tenant_id == self.b.tenant_id, e.c.turn_id == turn["id"],
                                                 e.c.seq > max(0, int(after_seq))).order_by(e.c.seq)).mappings()
            return [self._event_payload(dict(r), turn["session_id"]) for r in rows]

    async def get_events(self, turn_id: str, after_seq: int = 0) -> list[dict[str, Any]]:
        return await self._run(self._events_sync, turn_id, after_seq)

    async def get_turn_events(self, turn_id: str, after_seq: int = 0) -> list[dict[str, Any]]:
        return await self.get_events(turn_id, after_seq)

    def _link_sync(self, turn_id: str, message_id: int) -> bool:
        with self._begin() as conn:
            if self._owned_turn(conn, turn_id, for_update=True) is None:
                return False
            conn.execute(T.inst_turn.update().where(T.inst_turn.c.tenant_id == self.b.tenant_id,
                                                    T.inst_turn.c.id == str(turn_id))
                         .values(assistant_message_id=int(message_id), updated_at=_now()))
            return True

    async def link_turn_message(self, turn_id: str, assistant_message_id: int | str) -> bool:
        return await self._run(self._link_sync, turn_id, int(assistant_message_id))

    # ------------------------------------------------------------- messages

    _AUTO = object()

    def _add_message_sync(self, session_id: str, role: str, content: str, capability: str,
                          events: list | None, attachments: list | None, metadata: dict | None, parent: Any) -> int:
        if attachments:
            raise StoreRefused("Attachments are not available in the cohort tutor.")
        with self._begin() as conn:
            session = self._owned_session(conn, session_id, for_update=True)
            if session is None:
                raise ValueError(f"Session not found: {session_id}")
            m = T.inst_message
            if parent is self._AUTO:
                parent = conn.execute(sa.select(m.c.id).where(m.c.tenant_id == self.b.tenant_id,
                                                              m.c.session_id == session["id"])
                                      .order_by(m.c.id.desc()).limit(1)).scalar_one_or_none()
            message_id = conn.execute(m.insert().values(
                tenant_id=self.b.tenant_id, session_id=session["id"], role=role, content=content or "",
                capability=capability or "", events=list(events or []), metadata=dict(metadata or {}),
                parent_message_id=int(parent) if parent is not None else None).returning(m.c.id)).scalar_one()
            conn.execute(T.inst_session.update().where(T.inst_session.c.id == session["id"]).values(updated_at=_now()))
            return int(message_id)

    async def add_message(self, session_id: str, role: str, content: str, capability: str = "",
                          events: list[dict[str, Any]] | None = None, attachments: list[dict[str, Any]] | None = None,
                          metadata: dict[str, Any] | None = None, parent_message_id: Any = _AUTO) -> int:
        return await self._run(self._add_message_sync, session_id, role, content, capability, events, attachments,
                               metadata, parent_message_id)

    def _messages_q(self, session_id: str):
        m, s = T.inst_message, T.inst_session
        return (sa.select(m).join(s, sa.and_(s.c.tenant_id == m.c.tenant_id, s.c.id == m.c.session_id))
                .where(m.c.tenant_id == self.b.tenant_id, m.c.session_id == str(session_id),
                       s.c.person_id == self.b.person_id, s.c.context_ref_id == self.b.context_ref_id,
                       m.c.superseded_at.is_(None)))

    def _messages_sync(self, session_id: str) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(self._messages_q(session_id).order_by(T.inst_message.c.id)).mappings()
            return [self._serialize_message(dict(r)) for r in rows]

    async def get_messages(self, session_id: str) -> list[dict[str, Any]]:
        return await self._run(self._messages_sync, session_id)

    def _last_sync(self, session_id: str, role: str | None) -> dict[str, Any] | None:
        stmt = self._messages_q(session_id)
        if role is not None:
            stmt = stmt.where(T.inst_message.c.role == role)
        with self.engine.connect() as conn:
            row = conn.execute(stmt.order_by(T.inst_message.c.id.desc()).limit(1)).mappings().first()
            return self._serialize_message(dict(row)) if row else None

    async def get_last_message(self, session_id: str, role: str | None = None) -> dict[str, Any] | None:
        return await self._run(self._last_sync, session_id, role)

    def _ask_user_events(self, conn: Connection, turn_id: str, session_id: str) -> list[dict[str, Any]]:
        e = T.inst_turn_event
        rows = conn.execute(e.select().where(e.c.tenant_id == self.b.tenant_id, e.c.turn_id == turn_id)
                            .order_by(e.c.seq)).mappings().all()
        out = []
        for row in rows:
            meta = (row["event"] or {}).get("metadata") or {}
            if any(k in meta for k in ASK_USER_KEYS) or "ask_user" in (meta.get("tool_metadata") or {}):
                out.append(self._event_payload(dict(row), session_id))
        return out

    def _context_sync(self, session_id: str, leaf: int | None) -> list[dict[str, Any]]:
        import json

        m, t = T.inst_message, T.inst_turn
        with self.engine.connect() as conn:
            rows = {int(r["id"]): dict(r) for r in conn.execute(
                self._messages_q(session_id).where(m.c.role.in_(("user", "assistant", "system")))).mappings()}
            linked = dict(conn.execute(sa.select(t.c.assistant_message_id, t.c.id).where(
                t.c.tenant_id == self.b.tenant_id, t.c.session_id == str(session_id),
                t.c.assistant_message_id.is_not(None))).all())
            if leaf is None:
                chain = [rows[k] for k in sorted(rows)]
            else:
                chain, current, safety = [], int(leaf), 10_000
                while current is not None and current in rows and safety > 0:
                    chain.append(rows[current])
                    parent = rows[current]["parent_message_id"]
                    current = int(parent) if parent is not None else None
                    safety -= 1
                chain.reverse()
            return [{
                "id": int(r["id"]), "role": r["role"], "content": r["content"] or "",
                "events": (self._ask_user_events(conn, linked[int(r["id"])], session_id) if int(r["id"]) in linked
                           else select_ask_user_events(json.dumps(r["events"] or []))),
                "metadata": dict(r["metadata"] or {}),
            } for r in chain]

    async def get_messages_for_context(self, session_id: str, leaf_message_id: int | None = None) -> list[dict]:
        return await self._run(self._context_sync, session_id, leaf_message_id)

    def _supersede_sync(self, message_id: int) -> bool:
        m = T.inst_message
        with self._begin() as conn:
            row = conn.execute(self._messages_q_any().where(m.c.id == int(message_id))).mappings().first()
            if row is None:
                return False
            conn.execute(m.update().where(m.c.tenant_id == self.b.tenant_id, m.c.id == int(message_id))
                         .values(superseded_at=_now()))
            return True

    def _messages_q_any(self):
        m, s = T.inst_message, T.inst_session
        return (sa.select(m.c.id).join(s, sa.and_(s.c.tenant_id == m.c.tenant_id, s.c.id == m.c.session_id))
                .where(m.c.tenant_id == self.b.tenant_id, s.c.person_id == self.b.person_id,
                       s.c.context_ref_id == self.b.context_ref_id, m.c.superseded_at.is_(None)))

    async def delete_message(self, message_id: int | str) -> bool:
        """Regenerate supersedes the old message; nothing is deleted (GF-E24)."""
        return await self._run(self._supersede_sync, int(message_id))

    async def get_session_with_messages(self, session_id: str) -> dict[str, Any] | None:
        session = await self.get_session(session_id)
        if session is None:
            return None
        return {**session, "messages": await self.get_messages(session_id)}

    async def usage_records(self, start_at: float, end_at: float) -> list[dict[str, Any]]:
        return []  # institutional usage is llm_usage (E12), never this ledger

    async def migrate_workspace_preferences(self) -> int:
        return 0

    # ------------------------------------------------------------- refused

    def __getattr__(self, name: str):
        """Every other protocol method refuses: no fallback to personal SQLite (I4)."""
        if name.startswith("__"):
            raise AttributeError(name)
        if name in {"reserve_submission", "submission_turn", "replace_submission", "retire_submission",
                    "db_path", "has_question_bank_entries"}:
            raise AttributeError(name)  # optional hooks looked up with getattr: absent, not refused

        async def refused(*args: Any, **kwargs: Any) -> Any:
            raise StoreRefused(f"{name} is not available in institutional context.")

        return refused


# -------------------------------------------------------------- registration

_stores: dict[tuple[str, str, str], PgConversationStore] = {}
_engine: Engine | None = None
_tenant: str | None = None


def _resolve():
    """The registered store resolver: PostgreSQL for institutional context,
    ``None`` (personal default) for personal context; raises without a context."""
    from deeptutor.institution.context import current_context, current_principal
    from deeptutor.multi_user.missing_user import MissingContextError

    ref = current_context.get()
    if ref is None:
        raise MissingContextError("no context for the session store")
    if ref.zone == "personal":
        return None
    principal = current_principal.get()
    if _engine is None or principal is None or getattr(principal, "person_id", None) != ref.person_id:
        raise MissingContextError("institutional store needs the context's Person")
    key = (ref.tenant_id, ref.id, ref.person_id)
    store = _stores.get(key)
    if store is None:
        store = PgConversationStore(_engine, Binding(ref.tenant_id, ref.person_id, ref.id,
                                                     ref.membership_id or "", ref.run_id or ""))
        _stores[key] = store
    return store


def _sqlite_guard() -> None:
    from deeptutor.institution.context import current_context
    from deeptutor.multi_user.missing_user import MissingContextError

    ref = current_context.get()
    if ref is not None and ref.zone == "institutional":
        raise MissingContextError("personal SQLite is refused in institutional context")


def install(engine: Engine, tenant_id: str) -> None:
    global _engine, _tenant
    from deeptutor.services.session import register_store_resolver
    from deeptutor.services.session.sqlite_store import register_sqlite_guard

    _engine, _tenant = engine, tenant_id
    _stores.clear()
    register_store_resolver(_resolve)
    register_sqlite_guard(_sqlite_guard)


def uninstall() -> None:
    global _engine, _tenant
    from deeptutor.services.session import register_store_resolver
    from deeptutor.services.session.sqlite_store import register_sqlite_guard

    register_store_resolver(None)
    register_sqlite_guard(None)
    _stores.clear()
    _engine = _tenant = None


def recover_interrupted_turns(engine: Engine, tenant_id: str) -> int:
    """One worker: at startup no institutional turn can still be live (E5)."""
    t = T.inst_turn
    with engine.begin() as conn:
        result = conn.execute(t.update().where(t.c.tenant_id == tenant_id, t.c.status.in_(ACTIVE)).values(
            status="failed", failure_code="worker_lost", error="The server restarted during this turn.",
            finished_at=_now(), updated_at=_now(), state_version=t.c.state_version + 1))
        return result.rowcount or 0


def store_for(engine: Engine, ref) -> PgConversationStore:
    """The store for an explicit, already validated institutional ContextRef."""
    if ref.zone != "institutional" or not ref.run_id:
        raise StoreRefused("Open a cohort to use its conversations.")
    return PgConversationStore(engine, Binding(ref.tenant_id, ref.person_id, ref.id, ref.membership_id or "",
                                               ref.run_id))
