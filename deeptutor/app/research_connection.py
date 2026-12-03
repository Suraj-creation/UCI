"""Policy, disclosure and projection for one learner-approved research connection.

A research connection is a distinct kind of private work item. The learner approves one exact
preview: a settled home Chat reply, a public query, an optional goal and a depth. Only the
normalized query goes to arXiv. Only the query, goal, depth and bounded public evidence go to
the configured model. The conversation text and title never leave the application.
"""

from __future__ import annotations

from hashlib import sha256
import json
from typing import Literal
import unicodedata

from pydantic import BaseModel, ConfigDict

RESEARCH_KIND = "research_connection"
POLICY_VERSION = "research-connection-v1"
DEADLINE_SECONDS = 300
MAX_RETENTION_DAYS = 7
MAX_ATTEMPTS = 3
MAX_PAPERS = 3
MAX_MODEL_DISPATCHES = 2
MAX_OUTPUT_TOKENS = 3072
MAX_EVIDENCE_BYTES = 24576
MAX_ABSTRACT_CHARS = 6000
MAX_QUERY_CHARS = 160
MAX_GOAL_CHARS = 400
ARXIV_HOST = "export.arxiv.org"
_FORBIDDEN_CATEGORIES = frozenset({"Cc", "Cf", "Co", "Cs", "Cn"})
_WHITESPACE_CONTROLS = {ord("\t"): " ", ord("\n"): " ", ord("\r"): " "}

Depth = Literal["overview", "methods"]
Mode = Literal["chat", "lesson", "quiet", "interactive"]
Status = Literal[
    "queued",
    "working",
    "stopping",
    "stop_not_confirmed",
    "ready",
    "partial",
    "failed",
    "blocked",
    "cancelled",
]
Phase = Literal["queued", "reading", "drafting", "verifying", "verified"]


def _normalize(value: object, *, limit: int, required: bool) -> str:
    """One server-side normal form: NFC, single spaces, no control or invisible characters."""
    if not isinstance(value, str):
        raise ValueError("Enter text.")
    text = unicodedata.normalize("NFC", value).translate(_WHITESPACE_CONTROLS)
    if any(unicodedata.category(character) in _FORBIDDEN_CATEGORIES for character in text):
        raise ValueError("Remove control and invisible characters.")
    text = " ".join(text.split())
    if required and not text:
        raise ValueError("Enter a search query.")
    if len(text) > limit:
        raise ValueError(f"Use at most {limit} characters.")
    return text


def normalize_query(value: object) -> str:
    return _normalize(value, limit=MAX_QUERY_CHARS, required=True)


def normalize_goal(value: object) -> str:
    return _normalize(value, limit=MAX_GOAL_CHARS, required=False)


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ResearchConnectionRequest(_Model):
    public_query: str
    goal: str
    depth: Depth


class ResearchConnectionOrigin(_Model):
    workspace_id: str
    session_id: str
    question_message_id: int
    answer_message_id: int
    branch_id: int
    mode: Mode
    source_digest: str
    older_source: bool


class ResearchDestination(_Model):
    kind: Literal["arxiv", "model"]
    host: str
    provider: str
    model: str
    sends: list[str]


class ResearchLimits(_Model):
    deadline_seconds: int
    retention_days: int
    max_attempts: int
    arxiv_queries_per_attempt: int
    max_papers: int
    model_dispatches: int
    max_output_tokens_per_dispatch: int
    max_evidence_bytes: int
    max_abstract_chars: int


class ResearchConnectionPreview(_Model):
    origin: ResearchConnectionOrigin
    source_title: str
    request: ResearchConnectionRequest
    destinations: list[ResearchDestination]
    limits: ResearchLimits
    proposal_digest: str


class ResearchLocator(_Model):
    start: int
    end: int
    unit: Literal["unicode_code_point"]


class ResearchClaim(_Model):
    claim_id: Literal["C1", "C2"]
    text: str
    source_id: Literal["S1", "S2", "S3"]
    locator: ResearchLocator
    quote: str
    evidence_scope: Literal["abstract"]
    limitation: str


class ResearchSource(_Model):
    source_id: Literal["S1", "S2", "S3"]
    versioned_arxiv_id: str
    canonical_url: str
    title: str
    published_at: str
    fetched_at: str
    abstract_digest: str


class ResearchResultOrigin(_Model):
    workspace_id: str
    session_id: str
    question_message_id: int
    answer_message_id: int
    branch_id: int
    mode: Mode
    source_digest: str


class ResearchConnectionResult(_Model):
    """The checked result as a learner reads it. Usage and abstracts are never included."""

    version: Literal[1]
    work_id: str
    revision: int
    status: Literal["ready", "partial"]
    origin: ResearchResultOrigin
    claims: list[ResearchClaim]
    sources: list[ResearchSource]
    reason: Literal[
        "", "no_evidence", "source_unavailable", "evidence_conflict", "insufficient_support"
    ]


class ResearchConnectionItem(_Model):
    id: str
    revision: int
    status: Status
    phase: Phase
    reason: str
    created_at: float
    updated_at: float
    expires_at: float
    deadline_at: float
    source_withdrawn: bool
    origin: ResearchConnectionOrigin | None
    request: ResearchConnectionRequest | None
    source_title: str | None


class ResearchConnectionDetail(ResearchConnectionItem):
    result: ResearchConnectionResult | None


class ResearchConnectionList(_Model):
    items: list[ResearchConnectionItem]


def retention_days(profile_days: int) -> int:
    return max(1, min(int(profile_days), MAX_RETENTION_DAYS))


def limits(profile_days: int) -> dict:
    return {
        "deadline_seconds": DEADLINE_SECONDS,
        "retention_days": retention_days(profile_days),
        "max_attempts": MAX_ATTEMPTS,
        "arxiv_queries_per_attempt": 1,
        "max_papers": MAX_PAPERS,
        "model_dispatches": MAX_MODEL_DISPATCHES,
        "max_output_tokens_per_dispatch": MAX_OUTPUT_TOKENS,
        "max_evidence_bytes": MAX_EVIDENCE_BYTES,
        "max_abstract_chars": MAX_ABSTRACT_CHARS,
    }


def destinations(model_identity: dict) -> list[dict]:
    """What leaves the application, and to whom."""
    return [
        {
            "kind": "arxiv",
            "host": ARXIV_HOST,
            "provider": "",
            "model": "",
            "sends": ["public_query"],
        },
        {
            "kind": "model",
            "host": model_identity["host"],
            "provider": model_identity["provider"],
            "model": model_identity["model"],
            "sends": ["public_query", "goal", "depth", "public_evidence"],
        },
    ]


def _digest(value: dict) -> str:
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )
    return sha256(encoded.encode("ascii")).hexdigest()


def proposal(
    workspace_id: str,
    origin: dict,
    request: dict,
    *,
    selection: dict[str, str],
    model_identity: dict,
    profile_days: int,
) -> dict:
    """The exact proposal a learner approves, with the digest that binds it.

    `older_source` is shown but is not bound: the same approved messages stay valid when a
    newer sibling reply appears.
    """
    shown = {
        "origin": {
            "workspace_id": workspace_id,
            "session_id": origin["session_id"],
            "question_message_id": origin["question_message_id"],
            "answer_message_id": origin["answer_message_id"],
            "branch_id": origin["branch_id"],
            "mode": origin["mode"],
            "source_digest": origin["digest"],
            "older_source": bool(origin["older_source"]),
        },
        "source_title": origin["source_title"],
        "request": dict(request),
        "destinations": destinations(model_identity),
        "limits": limits(profile_days),
    }
    bound = {
        "policy": POLICY_VERSION,
        **{key: value for key, value in shown["origin"].items() if key != "older_source"},
        "request": shown["request"],
        "model": dict(selection),
        "model_identity": dict(model_identity),
        "destinations": shown["destinations"],
        "limits": shown["limits"],
    }
    return ResearchConnectionPreview(**shown, proposal_digest=_digest(bound)).model_dump()


def research_pin(origin: dict, request: dict, model_identity: dict, proposal_digest: str) -> dict:
    """The document the ledger stores. It holds no message text and no title."""
    return {
        "work_kind": RESEARCH_KIND,
        "session_id": origin["session_id"],
        "message_ids": list(origin["message_ids"]),
        "branch_id": origin["branch_id"],
        "digest": origin["digest"],
        "mode": origin["mode"],
        "request": dict(request),
        "model_identity": dict(model_identity),
        "proposal_digest": proposal_digest,
        "policy_version": POLICY_VERSION,
    }


def project(record: dict, current: dict | None, *, detail: bool = False) -> dict:
    """The learner's view of a stored work item.

    `current` is the live source resolution, or None once the source is withdrawn. A withdrawn
    source hides the origin, request, source title and result; the lifecycle stays visible.
    """
    pin = record["source"]
    withdrawn = current is None
    item = {
        "id": record["id"],
        "revision": record["revision"],
        "status": record["status"],
        "phase": record["phase"],
        "reason": record["reason"],
        "created_at": record["created_at"],
        "updated_at": record["updated_at"],
        "expires_at": record["expires_at"],
        "deadline_at": record["created_at"] + DEADLINE_SECONDS,
        "source_withdrawn": withdrawn,
        "origin": None
        if withdrawn
        else {
            "workspace_id": record["workspace_id"],
            "session_id": pin["session_id"],
            "question_message_id": pin["message_ids"][0],
            "answer_message_id": pin["message_ids"][1],
            "branch_id": pin["branch_id"],
            "mode": pin["mode"],
            "source_digest": pin["digest"],
            "older_source": bool(current.get("older_source")),
        },
        "request": None if withdrawn else dict(pin["request"]),
        "source_title": None if withdrawn else current["source_title"],
    }
    if detail:
        item["result"] = None
        return ResearchConnectionDetail(**item).model_dump()
    return ResearchConnectionItem(**item).model_dump()
