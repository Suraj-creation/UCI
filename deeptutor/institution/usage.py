"""Institutional LLM usage and quotas (sub-draft E §E12, I12, IP-D29, Q-G).

Every institutional call is recorded synchronously in ``llm_usage`` with
tenant, context, purpose, route and estimated cost. Quotas are checked before
every call. If usage cannot be recorded, further calls are refused until the
missing receipt has been explicitly reconciled. Another successful receipt does not repair a
missing one; restarting the worker is not evidence of reconciliation.

Counters live in process and are seeded from PostgreSQL at startup: exact with
one worker (IP-D37), and recorded as a multi-worker blocker (ADR-014).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
import threading
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from .db import tables as T
from .db import unit_of_work
from .errors import InstitutionError, StoreUnavailable
from .ids import new_id
from .llm_routes import ActiveRoute


class QuotaExceeded(InstitutionError):
    status, code = 429, "quota.exceeded"


class QuotaUnconfigured(InstitutionError):
    status, code = 503, "quota.unconfigured"


REQUIRED = ("learner_daily_tokens", "org_monthly_cost", "concurrent_turns")


def _day(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%d")


def _month(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m")


@dataclass
class UsageLedger:
    """Per-tenant counters. ``unrecorded`` blocks calls after a failed sink write."""

    learner_day: dict[tuple[str, str], int] = field(default_factory=dict)
    org_month: dict[str, float] = field(default_factory=dict)
    running: int = 0
    unrecorded: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)

    def seed(self, engine: Engine, tenant_id: str, at: datetime | None = None) -> None:
        at = at or datetime.now(UTC)
        u = T.llm_usage
        month_start = at.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        day_start = at.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        with engine.connect() as conn:
            cost = conn.execute(sa.select(sa.func.coalesce(sa.func.sum(u.c.estimated_cost), 0)).where(
                u.c.tenant_id == tenant_id, u.c.at >= month_start)).scalar_one()
            per_learner = conn.execute(sa.select(u.c.person_id, sa.func.sum(u.c.total_tokens)).where(
                u.c.tenant_id == tenant_id, u.c.at >= day_start, u.c.person_id.is_not(None))
                .group_by(u.c.person_id)).all()
        with self.lock:
            self.org_month = {_month(at): float(cost)}
            self.learner_day = {(person, _day(at)): int(tokens) for person, tokens in per_learner}


_LEDGERS: dict[str, UsageLedger] = {}


def ledger(tenant_id: str) -> UsageLedger:
    return _LEDGERS.setdefault(tenant_id, UsageLedger())


def reset() -> None:  # tests
    _LEDGERS.clear()


def quotas(policy: dict[str, Any]) -> dict[str, Any]:
    values = dict(policy.get("quotas") or {})
    if any(values.get(k) in (None, 0) for k in REQUIRED):
        raise QuotaUnconfigured("The tutor is not configured yet. Your institution has been told.")
    return values


def check(tenant_id: str, policy: dict[str, Any], person_id: str | None, *, starting_turn: bool = False) -> None:
    """Refuse before the call (I12). ``starting_turn`` also checks concurrency."""
    limits = quotas(policy)
    state = ledger(tenant_id)
    with state.lock:
        _check_locked(state, limits, person_id, starting_turn=starting_turn)


def _check_locked(state: UsageLedger, limits: dict[str, Any], person_id: str | None, *,
                  starting_turn: bool = False) -> None:
    """Check limits while the caller holds the ledger's admission lock."""
    at = datetime.now(UTC)
    if state.unrecorded:
        raise StoreUnavailable("Usage could not be recorded; the tutor is paused until it can be.")
    if state.org_month.get(_month(at), 0.0) >= float(limits["org_monthly_cost"]):
        raise QuotaExceeded("Your institution's monthly tutor limit is reached.")
    if person_id and state.learner_day.get((person_id, _day(at)), 0) >= int(limits["learner_daily_tokens"]):
        raise QuotaExceeded("You've reached today's tutor limit. It resets at 00:00 UTC.")
    if starting_turn and state.running >= int(limits["concurrent_turns"]):
        raise QuotaExceeded("The tutor is busy right now. Try again in a minute.")


class turn_slot:
    """Concurrency: one slot per running institutional turn or evaluation."""

    def __init__(self, tenant_id: str, policy: dict[str, Any], person_id: str | None) -> None:
        self.tenant_id, self.policy, self.person_id = tenant_id, policy, person_id

    def __enter__(self) -> turn_slot:
        limits = quotas(self.policy)
        state = ledger(self.tenant_id)
        with state.lock:
            _check_locked(state, limits, self.person_id, starting_turn=True)
            state.running += 1
        return self

    def __exit__(self, *exc: Any) -> None:
        state = ledger(self.tenant_id)
        with state.lock:
            state.running = max(0, state.running - 1)


def record(engine: Engine, tenant_id: str, active: ActiveRoute, *, person_id: str | None, context_ref_id: str | None,
           run_id: str | None, prompt_tokens: int, completion_tokens: int, total_tokens: int | None = None) -> None:
    """Record nonnegative usage; a failed/invalid receipt leaves admission paused.

    Clearing a missing-receipt pause requires explicit safe reconciliation,
    which this sink does not provide. A later successful write is unrelated.
    """
    state = ledger(tenant_id)
    counts = (prompt_tokens, completion_tokens) + (() if total_tokens is None else (total_tokens,))
    if any(type(count) is not int or count < 0 for count in counts):
        with state.lock:
            state.unrecorded = True
        raise ValueError("Usage token counts must be nonnegative integers.")
    total = int(total_tokens if total_tokens is not None else prompt_tokens + completion_tokens)
    cost = active.route.cost(prompt_tokens, completion_tokens)
    at = datetime.now(UTC)
    with state.lock:
        state.org_month[_month(at)] = state.org_month.get(_month(at), 0.0) + cost
        if person_id:
            key = (person_id, _day(at))
            state.learner_day[key] = state.learner_day.get(key, 0) + total
    try:
        with unit_of_work(engine) as conn:
            conn.execute(T.llm_usage.insert().values(
                id=new_id(), tenant_id=tenant_id, person_id=person_id, context_ref_id=context_ref_id, run_id=run_id,
                purpose=active.purpose, session_id=active.session_id or None, turn_id=active.turn_id or None,
                submission_id=active.submission_id or None, route_id=active.route.route_id, model=active.route.model,
                prompt_tokens=prompt_tokens, completion_tokens=completion_tokens, total_tokens=total,
                estimated_cost=cost, price_version=active.route.price.price_version, at=at))
    except Exception:
        with state.lock:
            state.unrecorded = True
        raise


def month_report(engine: Engine, tenant_id: str, month: str, policy: dict[str, Any]) -> dict[str, Any]:
    u = T.llm_usage
    start = datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=UTC)
    end = start.replace(year=start.year + (start.month == 12), month=start.month % 12 + 1)
    with engine.connect() as conn:
        rows = conn.execute(sa.select(sa.func.date(u.c.at).label("day"), u.c.purpose,
                                      sa.func.sum(u.c.total_tokens).label("tokens"),
                                      sa.func.sum(u.c.estimated_cost).label("cost"))
                            .where(u.c.tenant_id == tenant_id, u.c.at >= start, u.c.at < end)
                            .group_by("day", u.c.purpose).order_by("day")).mappings()
        days = [{"day": str(r["day"]), "purpose": r["purpose"], "tokens": int(r["tokens"]), "cost": float(r["cost"])}
                for r in rows]
    return {"month": month, "days": days, "total_cost": round(sum(d["cost"] for d in days), 6),
            "quotas": dict(policy.get("quotas") or {})}
