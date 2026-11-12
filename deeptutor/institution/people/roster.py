"""Roster parsing and classification (sub-draft D §D4).

Pure parsing (``parse``) is separated from database classification
(``classify``) so the preview and the commit run the *same* classification,
and the commit can prove nothing moved since the preview (``preview_hash``).
Classification only reads; it never writes.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
import hashlib
import io
import json
import re
from typing import Any
import unicodedata

import sqlalchemy as sa
from sqlalchemy.engine import Connection

from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.errors import InstitutionError
from deeptutor.institution.identity.security import normalise_email, now

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 2000
CANONICAL = ("email", "given_name", "family_name", "role", "run", "external_user_id",
             "adult_confirmed", "group")
YES = frozenset({"yes", "y", "true", "1"})
IMPORTABLE_ROLES = ("learner", "instructor")
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
NAME_LINK = re.compile(r"@|://|www\.", re.IGNORECASE)
LIMITS = {"email": 254, "given_name": 100, "family_name": 100, "external_user_id": 100,
          "run": 63, "group": 63}

#: Reasons decided by the file alone; the rest depend on the database.
STATIC_REASONS = frozenset({
    "row.email_invalid", "row.role_invalid", "row.adult_unconfirmed", "row.duplicate_in_file",
    "row.name_invalid", "row.too_long", "row.run_missing",
})


class RosterError(InstitutionError):
    status, code = 422, "roster.unreadable"


class RosterTooLarge(InstitutionError):
    status, code = 413, "roster.too_large"


@dataclass
class ParsedRow:
    line_no: int
    inputs: dict[str, str]
    reasons: list[str] = field(default_factory=list)

    @property
    def email(self) -> str:
        return self.inputs.get("email", "")

    @property
    def display_name(self) -> str:
        return " ".join(p for p in (self.inputs.get("given_name"), self.inputs.get("family_name")) if p)


def _clean(value: str) -> str:
    """Strip control and bidi-override characters (D4), then whitespace."""
    return "".join(ch for ch in value if unicodedata.category(ch) not in {"Cc", "Cf"}).strip()


def parse(data: bytes, *, columns: dict[str, str], default_run: str | None) -> tuple[list[ParsedRow], list[str]]:
    """Return parsed rows and the ignored headers. Raises on an unreadable file."""
    if len(data) > MAX_BYTES:
        raise RosterTooLarge(f"The file is larger than {MAX_BYTES // (1024 * 1024)} MiB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RosterError("The file is not UTF-8 text.") from exc
    try:
        records = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error as exc:
        raise RosterError("The file is not valid CSV (check the quotes).") from exc
    records = [r for r in records if any(cell.strip() for cell in r)]
    if not records:
        raise RosterError("The file has no header row.")
    header = [_clean(h) for h in records[0]]
    mapping = {name: columns.get(name, name) for name in CANONICAL}
    index = {name: header.index(source) for name, source in mapping.items() if source in header}
    required = ["email", "role"] + ([] if default_run else ["run"])
    missing = [name for name in required if name not in index]
    if missing:
        raise InstitutionError(
            "Missing column(s): " + ", ".join(f"{name} (header {mapping[name]!r})" for name in missing),
            code="roster.missing_column", status=422)
    if len(records) - 1 > MAX_ROWS:
        raise RosterTooLarge(f"The file has more than {MAX_ROWS} rows.")
    ignored = [h for h in header if h and h not in set(mapping.values())]
    rows: list[ParsedRow] = []
    seen: set[tuple[str, str]] = set()
    for offset, record in enumerate(records[1:], start=2):
        inputs = {name: _clean(record[i]) if i < len(record) else "" for name, i in index.items()}
        if not inputs.get("run") and default_run:
            inputs["run"] = default_run
        inputs["email"] = normalise_email(inputs.get("email", ""))
        inputs["role"] = inputs.get("role", "").lower()
        row = ParsedRow(offset, inputs)
        for name, limit in LIMITS.items():
            if len(inputs.get(name, "")) > limit:
                row.reasons.append("row.too_long")
                break
        if not EMAIL.match(inputs["email"]):
            row.reasons.append("row.email_invalid")
        if inputs["role"] not in IMPORTABLE_ROLES:
            row.reasons.append("row.role_invalid")
        if not inputs.get("run"):
            row.reasons.append("row.run_missing")
        if inputs["role"] == "learner" and inputs.get("adult_confirmed", "").lower() not in YES:
            row.reasons.append("row.adult_unconfirmed")
        if any(NAME_LINK.search(inputs.get(n, "")) for n in ("given_name", "family_name")):
            row.reasons.append("row.name_invalid")
        pair = (inputs["email"], inputs.get("run", ""))
        if pair in seen and inputs["email"]:
            row.reasons.append("row.duplicate_in_file")
        seen.add(pair)
        rows.append(row)
    return rows, ignored


# ------------------------------------------------------------------- classify


@dataclass
class Classified:
    row: ParsedRow
    outcome: str
    membership_action: str
    run_action: str
    reasons: list[str]
    warnings: list[str]
    facts: dict[str, Any]
    run: dict[str, Any] | None = None
    person: dict[str, Any] | None = None
    membership: dict[str, Any] | None = None
    invite: dict[str, Any] | None = None
    enrollment: dict[str, Any] | None = None
    assignment: dict[str, Any] | None = None
    group: dict[str, Any] | None = None
    sor_key: str = "external"


def _first(conn: Connection, stmt) -> dict[str, Any] | None:
    row = conn.execute(stmt).mappings().first()
    return dict(row) if row else None


def usable_invite(conn: Connection, ctx: TenantContext, membership_id: str) -> dict[str, Any] | None:
    """The newest open invite with its delivery state (A7, A12)."""
    i, o = T.invite, T.outbound_email
    invite = _first(conn, i.select().where(
        i.c.tenant_id == ctx.tenant_id, i.c.membership_id == membership_id,
        i.c.claimed_at.is_(None), i.c.revoked_at.is_(None)).order_by(i.c.created_at.desc()).limit(1))
    if invite is None:
        return None
    delivery = conn.execute(sa.select(o.c.status).where(
        o.c.tenant_id == ctx.tenant_id, o.c.related_type == "invite", o.c.related_id == invite["id"])
        .order_by(o.c.created_at.desc()).limit(1)).scalar_one_or_none()
    invite["delivery"] = delivery
    invite["usable"] = invite["expires_at"] > now() and delivery not in {"bounced", "complained", "failed", "suppressed"}
    return invite


def _stamp(value: Any) -> Any:
    return value.isoformat() if hasattr(value, "isoformat") else value


def classify(conn: Connection, ctx: TenantContext, rows: list[ParsedRow], *, policy: dict[str, Any]) -> list[Classified]:
    sor_default = (policy.get("roster") or {}).get("system_of_record") or "external"
    runs: dict[str, dict | None] = {}
    invited_in_file: set[tuple[str, str]] = set()  # (email, role) invited by an earlier row
    out: list[Classified] = []
    for row in rows:
        reasons = [r for r in row.reasons if r in STATIC_REASONS]
        warnings: list[str] = []
        facts: dict[str, Any] = {}
        result = Classified(row, "reject", "none", "none", reasons, warnings, facts)
        out.append(result)
        if reasons:
            continue
        inputs = row.inputs
        run_key = inputs["run"]
        if run_key not in runs:
            runs[run_key] = _first(conn, T.run.select().where(T.run.c.tenant_id == ctx.tenant_id, T.run.c.key == run_key))
        run = result.run = runs[run_key]
        facts["run"] = run and [run["id"], run["status"]]
        if run is None:
            reasons.append("row.run_unknown")
            continue
        if run["status"] in {"closed", "archived"}:
            reasons.append("row.run_closed")
        result.sor_key = run.get("system_of_record") or sor_default
        person = result.person = _first(conn, T.person.select().where(T.person.c.primary_email == inputs["email"]))
        facts["person"] = person and [person["id"], person["status"]]
        suppressed = conn.execute(sa.select(T.email_suppression.c.email).where(
            T.email_suppression.c.email == inputs["email"])).first() is not None
        facts["suppressed"] = suppressed
        role = inputs["role"]
        m = T.membership
        membership = None
        if person is not None:
            if person["status"] == "disabled":
                reasons.append("row.person_disabled")
            membership = _first(conn, m.select().where(
                m.c.tenant_id == ctx.tenant_id, m.c.person_id == person["id"], m.c.role_key == role))
            other_role = "instructor" if role == "learner" else "learner"
            other = _first(conn, m.select().where(
                m.c.tenant_id == ctx.tenant_id, m.c.person_id == person["id"], m.c.role_key == other_role))
            if other is not None and _in_run(conn, ctx, other, run["id"]):
                reasons.append("row.role_conflict")
            facts["other_role"] = other and [other["id"], other["status"]]
        result.membership = membership
        facts["membership"] = membership and [membership["id"], membership["status"], membership["external_ids"]]
        # membership action
        if membership is None:
            result.membership_action = "invite"
        elif membership["status"] == "suspended":
            reasons.append("row.member_suspended")
        elif membership["status"] == "ended":
            reasons.append("row.member_ended")
        elif membership["status"] == "active":
            result.membership_action = "none"
        else:
            invite = result.invite = usable_invite(conn, ctx, membership["id"])
            facts["invite"] = invite and [invite["id"], _stamp(invite["expires_at"]), invite["delivery"]]
            result.membership_action = "keep_invite" if invite and invite["usable"] else "reinvite"
        if result.membership_action in {"invite", "reinvite"} and suppressed:
            reasons.append("row.undeliverable")
        if (inputs["email"], role) in invited_in_file:
            result.membership_action = "keep_invite"  # one invite per person per file
        elif result.membership_action in {"invite", "reinvite"} and not reasons:
            invited_in_file.add((inputs["email"], role))
        # external id
        ext = inputs.get("external_user_id")
        if ext:
            holder = conn.execute(sa.select(m.c.person_id).where(
                m.c.tenant_id == ctx.tenant_id, m.c.external_ids[result.sor_key].astext == ext)).scalars().all()
            facts["external_holders"] = sorted(holder)
            if any(not person or pid != person["id"] for pid in holder):
                reasons.append("row.external_id_conflict")
            elif membership and membership["external_ids"].get(result.sor_key) not in (None, ext):
                reasons.append("row.external_id_changed")
        # group
        if inputs.get("group"):
            g = T.person_group
            group = result.group = _first(conn, g.select().where(
                g.c.tenant_id == ctx.tenant_id, g.c.key == inputs["group"], g.c.run_id == run["id"]))
            facts["group"] = group and group["id"]
            if group is None:
                reasons.append("row.group_unknown")
        # run action
        if role == "learner":
            enrollment = None
            if membership is not None:
                e = T.enrollment
                enrollment = _first(conn, e.select().where(
                    e.c.tenant_id == ctx.tenant_id, e.c.run_id == run["id"], e.c.membership_id == membership["id"]))
            result.enrollment = enrollment
            facts["enrollment"] = enrollment and [enrollment["id"], enrollment["status"]]
            if enrollment is None:
                result.run_action = "enroll"
            elif enrollment["status"] in {"pending", "active"}:
                result.run_action = "none"
            else:
                result.run_action = "re_enroll"
            if membership is not None:
                others = _active_elsewhere(conn, ctx, membership["id"], run)
                facts["also_active_in"] = others
                if others and result.run_action != "none":
                    warnings.append("also_active_in:" + ",".join(others))
        else:
            assignment = None
            if membership is not None:
                a = T.assignment
                assignment = _first(conn, a.select().where(
                    a.c.tenant_id == ctx.tenant_id, a.c.membership_id == membership["id"],
                    a.c.relation == "instructs", a.c.target_type == "run", a.c.target_id == run["id"],
                    a.c.valid_to.is_(None)))
            result.assignment = assignment
            facts["assignment"] = assignment and assignment["id"]
            result.run_action = "none" if assignment else "assign"
        if person is not None and (inputs.get("given_name") or inputs.get("family_name")):
            warnings.append("ignored_name")
        if reasons:
            result.membership_action = result.run_action = "none"
            continue
        result.outcome = _public_outcome(result.membership_action, result.run_action)
    return out


def _public_outcome(membership_action: str, run_action: str) -> str:
    if membership_action in {"invite", "reinvite"}:
        return "invite"  # never says whether a Person already exists (D4)
    if membership_action == "keep_invite":
        return "already_invited" if run_action != "none" else "no_change"
    return "add_to_run" if run_action != "none" else "no_change"


def _in_run(conn: Connection, ctx: TenantContext, membership: dict, run_id: str) -> bool:
    if membership["role_key"] == "learner":
        e = T.enrollment
        return conn.execute(sa.select(e.c.id).where(
            e.c.tenant_id == ctx.tenant_id, e.c.run_id == run_id, e.c.membership_id == membership["id"],
            e.c.status.in_(("pending", "active")))).first() is not None
    a = T.assignment
    return conn.execute(sa.select(a.c.id).where(
        a.c.tenant_id == ctx.tenant_id, a.c.membership_id == membership["id"], a.c.target_type == "run",
        a.c.target_id == run_id, a.c.valid_to.is_(None))).first() is not None


def _active_elsewhere(conn: Connection, ctx: TenantContext, membership_id: str, run: dict) -> list[str]:
    e, r = T.enrollment, T.run
    same_definition = sa.select(T.definition_version.c.definition_id).where(
        T.definition_version.c.tenant_id == ctx.tenant_id,
        T.definition_version.c.id == run["definition_version_id"]).scalar_subquery()
    versions = sa.select(T.definition_version.c.id).where(
        T.definition_version.c.tenant_id == ctx.tenant_id,
        T.definition_version.c.definition_id == same_definition)
    keys = conn.execute(
        sa.select(r.c.key).join(e, sa.and_(e.c.tenant_id == r.c.tenant_id, e.c.run_id == r.c.id))
        .where(e.c.tenant_id == ctx.tenant_id, e.c.membership_id == membership_id, e.c.status == "active",
               r.c.id != run["id"], r.c.definition_version_id.in_(versions))
        .order_by(r.c.key)).scalars().all()
    return list(keys)


def preview_hash(classified: list[Classified], policy: dict[str, Any]) -> str:
    """Over the normalised rows and every database fact an outcome read (D6)."""
    body = {
        "roster_policy": policy.get("roster") or {},
        "rows": [
            {"line": c.row.line_no, "inputs": c.row.inputs, "reasons": sorted(c.reasons),
             "membership": c.membership_action, "run": c.run_action, "facts": c.facts}
            for c in classified
        ],
    }
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
