"""Execute one research connection: one search, a draft, a verification, then a checked result.

Every case runs the real worker body against a real SQLite conversation store and the canonical
review ledger, with a fake clock, a fixture research client that parses canned Atom feeds with
the real parser, and a fixture completion port that returns canned JSON. Nothing touches the
network: a guard fails any test that opens a socket.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import logging
import re
import socket
from types import SimpleNamespace
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio

from deeptutor.app import research_connection as research
from deeptutor.app.study_review import StudyReviewService
from deeptutor.app.study_review_source import resolve_study_review_source
from deeptutor.services.research.primitives import ResearchError, parse_feed
from deeptutor.services.responsibility import study_review_ledger
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.study_review_errors import StudyReviewNotFound
from tests.responsibility.research_connection_fixture import (
    ATOM_FEEDS,
    INJECTION_ABSTRACT,
    INJECTION_ARXIV_ID,
    INJECTION_TEXT,
    OWNER,
    READY_ABSTRACT,
    READY_ARXIV_ID,
    READY_CLAIM,
    READY_IRRELEVANT_QUOTE,
    READY_SUPPORTED_QUOTE,
    SECOND_ARXIV_ID,
    SECOND_CLAIM,
    SELECTION,
    UNICODE_ABSTRACT,
    UNICODE_QUOTE,
    USAGE,
    WORKSPACE,
    CountingEngine,
    CountingResearchClient,
    FixtureCompletion,
    FixtureResearchClient,
    chat_session,
    chat_turn,
    research_app,
    research_service,
    stored_rows,
)

pytestmark = pytest.mark.asyncio

ENDPOINT = "/api/study-reviews/research-connections"
QUERY = "time dependent A* potentials road routing"
GOAL = "Compare with static preprocessing."
CLOCK_START = 1_800_000_000.0
DAY = 86400
PRIVATE_QUESTION = "Why does my private ZEBRA-FOXTROT quiz matter?"
PRIVATE_ANSWER = "Because ZEBRA-FOXTROT changes the best route."
PRIVATE_TITLE = "Private chapter"  # the title `chat_session` gives the conversation
RESULT_KEYS = {"version", "work_id", "revision", "status", "origin", "claims", "sources", "reason"}


class Clock:
    """A settable clock shared by the service and the ledger."""

    def __init__(self):
        self.now = CLOCK_START

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest_asyncio.fixture(autouse=True)
async def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("A research test tried to open a network connection.")

    # Windows creates a loopback socketpair while constructing the event loop.
    # Install both guards inside that loop for the entire lifetime of application work.
    with monkeypatch.context() as guard:
        guard.setattr(socket.socket, "connect", refuse)
        guard.setattr(socket.socket, "connect_ex", refuse)
        yield


async def test_no_network_blocks_both_connect_methods():
    with socket.socket() as sock:
        for connect in (sock.connect, sock.connect_ex):
            with pytest.raises(AssertionError, match="network connection"):
                connect(None)


@asynccontextmanager
async def open_world(
    tmp_path,
    monkeypatch,
    scenario="ready",
    *,
    client=None,
    completion=None,
    profile_overrides=None,
    admit=True,
    **admit_changes,
):
    """A service, a completed home Chat pair, an HTTP client and (by default) one queued request."""
    clock = Clock()
    searcher = client or FixtureResearchClient(scenario)
    engine = completion or FixtureCompletion(scenario)
    service, ledger, store, profile, access = research_service(
        tmp_path,
        monkeypatch,
        profile_overrides=profile_overrides,
        client=searcher,
        engine=engine,
        clock=clock,
    )
    session_id = await chat_session(store)
    question_id, answer_id = await chat_turn(store, session_id, PRIVATE_QUESTION, PRIVATE_ANSWER)
    app = research_app(service, monkeypatch)
    service._incarnation = ledger.start_incarnation()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://synthetic") as http:
        world = SimpleNamespace(
            clock=clock,
            service=service,
            ledger=ledger,
            store=store,
            profile=profile,
            access=access,
            sid=session_id,
            qid=question_id,
            aid=answer_id,
            http=http,
            searcher=searcher,
            engine=engine,
            work_id=None,
        )
        if admit:
            await admit_request(world, **admit_changes)
        yield world


async def admit_request(w, **changes):
    """Preview, then approve exactly that preview. Returns the 201 detail."""
    body = {
        "session_id": w.sid,
        "answer_message_id": w.aid,
        "public_query": QUERY,
        "goal": "",
        "depth": "overview",
        **changes,
    }
    shown = await w.http.post(ENDPOINT + "/preview", json=body)
    assert shown.status_code == 200
    admission = {
        **body,
        "command_id": str(uuid4()),
        "proposal_digest": shown.json()["proposal_digest"],
    }
    response = await w.http.post(ENDPOINT, json=admission)
    assert response.status_code == 201
    w.work_id, w.admission = response.json()["id"], admission
    return response.json()


def claim(w, lease_seconds=600):
    return w.ledger.claim(
        {(OWNER, WORKSPACE)}, lease_seconds=lease_seconds, incarnation=w.service._incarnation
    )


async def attempt(w, lease_seconds=600):
    """Claim the request and run one whole attempt of the worker body."""
    record = claim(w, lease_seconds)
    assert record is not None and record["id"] == w.work_id
    await w.service._work_body(record, w.ledger)
    return record


def start(w, lease_seconds=600) -> asyncio.Task:
    """Claim the request and begin an attempt that a test can interrupt."""
    record = claim(w, lease_seconds)
    assert record is not None and record["id"] == w.work_id
    return asyncio.create_task(w.service._work_body(record, w.ledger))


async def lose_owner(w, task):
    """The owner dies: the next incarnation closes its attempt and the running stage is cancelled."""
    w.service._incarnation = w.ledger.start_incarnation()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


def saved(w):
    return w.ledger.get(OWNER, WORKSPACE, w.work_id, 1, kind="research")


def outcome(w) -> tuple[str, str]:
    row = saved(w)
    return row["status"], row["reason"]


def usage_rows(w) -> list[tuple]:
    """`(stage, reserved, settled output tokens, still held)` for every reservation, in order."""
    return stored_rows(
        w.ledger,
        "SELECT stage, reserved_output_tokens, output_tokens, usage IS NULL "
        "FROM study_review_usage ORDER BY reserved_at, rowid",
    )


def close_bases(w) -> list[str]:
    return [
        row[0]
        for row in stored_rows(
            w.ledger, "SELECT close_basis FROM study_review_attempts ORDER BY started_at, rowid"
        )
    ]


async def detail(w) -> dict:
    response = await w.http.get(f"{ENDPOINT}/{w.work_id}", params={"revision": 1})
    assert response.status_code == 200
    return response.json()


def watch_source(w, monkeypatch, on_call=None):
    """Count `service.source` calls; `on_call(n)` may await or raise before call `n` is served."""
    seen = {"calls": 0}
    real = w.service.source

    async def source(*args, **kwargs):
        seen["calls"] += 1
        if on_call is not None:
            await on_call(seen["calls"])
        return await real(*args, **kwargs)

    monkeypatch.setattr(w.service, "source", source)
    return seen


def not_in_text(value, *needles):
    text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
    for needle in needles:
        assert needle not in text


# --- Content: what publishes, what is dropped, what the model sees ---------------------------


async def test_ready_fixture_publishes_verified_claim(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        await attempt(w)

        assert w.searcher.calls == [(QUERY, 3)]
        assert w.engine.stages() == ["draft", "verification"]
        row = saved(w)
        assert (row["status"], row["reason"], row["phase"]) == ("ready", "", "verified")
        result = row["result"]
        research.ResearchConnectionV1.model_validate(result)
        assert result["status"] == "ready" and result["reason"] == ""
        assert (result["work_id"], result["revision"], result["version"]) == (w.work_id, 1, 1)
        assert result["origin"] == {
            "workspace_id": WORKSPACE,
            "session_id": w.sid,
            "question_message_id": w.qid,
            "answer_message_id": w.aid,
            "branch_id": w.aid,
            "mode": "chat",
            "source_digest": row["source"]["digest"],
        }

        (claim_,) = result["claims"]
        start_ = READY_ABSTRACT.index(READY_SUPPORTED_QUOTE)
        assert claim_ == {
            "claim_id": "C1",
            "text": READY_CLAIM["text"],
            "source_id": "S1",
            "locator": {
                "start": start_,
                "end": start_ + len(READY_SUPPORTED_QUOTE),
                "unit": "unicode_code_point",
            },
            "quote": READY_SUPPORTED_QUOTE,
            "evidence_scope": "abstract",
            "limitation": READY_CLAIM["limitation"],
        }
        assert READY_ABSTRACT[claim_["locator"]["start"] : claim_["locator"]["end"]] == (
            READY_SUPPORTED_QUOTE
        )
        assert result["sources"] == [
            {
                "source_id": "S1",
                "versioned_arxiv_id": READY_ARXIV_ID,
                "canonical_url": f"https://arxiv.org/abs/{READY_ARXIV_ID}",
                "title": "Combining Predicted and Live Traffic with Time-Dependent A* Potentials",
                "published_at": "2022-07-01T12:40:14Z",
                "fetched_at": datetime.fromtimestamp(CLOCK_START, timezone.utc).isoformat(),
                "abstract_digest": sha256(READY_ABSTRACT.encode()).hexdigest(),
            }
        ]
        assert usage_rows(w) == [
            ("draft", 3072, USAGE["output_tokens"], 0),
            ("verification", 3072, USAGE["output_tokens"], 0),
        ]
        assert result["usage"] == {
            "draft": USAGE,
            "verification": USAGE,
            "reserved_output_tokens": 6144,
        }
        # The exact read serves the same result without the owner's usage record.
        shown = await detail(w)
        assert shown["status"] == "ready" and shown["phase"] == "verified"
        assert shown["result"] == {key: value for key, value in result.items() if key != "usage"}


async def test_model_payload_contains_only_public_inputs(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready", goal=GOAL, depth="methods") as w:
        await attempt(w)

        assert w.searcher.calls == [(QUERY, 3)]
        draft, verification = w.engine.calls
        assert (draft["stage"], verification["stage"]) == ("draft", "verification")
        public = {"task", "query", "goal", "depth", "evidence"}
        assert set(draft["payload"]) == public
        assert set(verification["payload"]) == public | {"candidate"}
        assert draft["payload"]["task"] == "research_connection"
        assert (draft["payload"]["query"], draft["payload"]["goal"]) == (QUERY, GOAL)
        assert draft["payload"]["depth"] == "methods"
        for call in (draft, verification):
            (entry,) = call["payload"]["evidence"]
            assert set(entry) == {"source_id", "title", "published_at", "abstract"}
            assert entry["abstract"] == READY_ABSTRACT
            encoded = json.dumps(
                call["payload"]["evidence"], ensure_ascii=False, separators=(",", ":")
            )
            assert len(encoded.encode()) <= research.MAX_EVIDENCE_BYTES
            # Neither the learner's words, the title, the ids nor the digest leave the owner.
            not_in_text(
                call["content"],
                "ZEBRA",
                PRIVATE_TITLE,
                w.sid,
                saved(w)["source"]["digest"],
                "session_id",
                "message_id",
            )
            assert call["selection"] == SELECTION
        (proposed,) = verification["payload"]["candidate"]
        assert set(proposed) == {"claim_id", "text", "source_id", "quote", "limitation"}
        assert draft["instructions"] == research.DRAFT_INSTRUCTIONS
        assert verification["instructions"] == research.VERIFY_INSTRUCTIONS
        assert draft["schema"] == research.ResearchDraft.model_json_schema()
        assert verification["schema"] == research.ResearchVerdicts.model_json_schema()
        for needle in ("ZEBRA", PRIVATE_TITLE, w.sid):
            assert all(needle not in query for query, _ in w.searcher.calls)


async def test_locator_offsets_are_unicode_code_points(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "unicode") as w:
        await attempt(w)

        (claim_,) = saved(w)["result"]["claims"]
        locator = claim_["locator"]
        assert locator["start"] == UNICODE_ABSTRACT.index(UNICODE_QUOTE)
        assert locator["end"] - locator["start"] == len(UNICODE_QUOTE)
        assert UNICODE_ABSTRACT[locator["start"] : locator["end"]] == UNICODE_QUOTE
        # Characters before the quote take more bytes than code points, so the two differ.
        assert len(UNICODE_ABSTRACT[: locator["start"]].encode()) > locator["start"]


async def test_wrong_paper_quote_is_dropped(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "wrong_paper") as w:
        await attempt(w)

        assert outcome(w) == ("partial", "insufficient_support")
        verification = w.engine.calls[1]
        (proposed,) = verification["payload"]["candidate"]
        assert (proposed["claim_id"], proposed["source_id"]) == ("C1", "S2")
        row = saved(w)
        assert row["draft"]["dropped"] == 1
        (claim_,) = row["result"]["claims"]
        assert (claim_["claim_id"], claim_["source_id"]) == ("C1", "S2")
        assert claim_["quote"] == SECOND_CLAIM["quote"]
        assert [s["versioned_arxiv_id"] for s in row["result"]["sources"]] == [
            READY_ARXIV_ID,
            SECOND_ARXIV_ID,
        ]


async def test_invented_quote_is_rejected_without_verification(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "invented_quote") as w:
        await attempt(w)

        assert outcome(w) == ("partial", "insufficient_support")
        row = saved(w)
        assert row["result"]["claims"] == []
        assert [s["source_id"] for s in row["result"]["sources"]] == ["S1"]
        assert w.engine.stages() == ["draft"]
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [("draft", 0)]
        assert row["draft"] is None  # nothing to verify, so nothing was checkpointed


@pytest.mark.parametrize(
    "answer",
    [
        {"claims": [], "url": "https://example.invalid"},
        {"claims": [], "tool_calls": [{"name": "web", "arguments": {}}]},
        {"claims": [{**READY_CLAIM, "locator": {"start": 0, "end": 12}}]},
        {"claims": [{**READY_CLAIM, "url": "https://example.invalid"}]},
        {"claims": [{**READY_CLAIM, "status": "ready"}]},
        {"claims": [READY_CLAIM, READY_CLAIM, READY_CLAIM]},
        {"claims": [{**READY_CLAIM, "source_id": "S4"}]},
        {"claims": [{**READY_CLAIM, "quote": "too short"}]},
        "not json",
    ],
)
async def test_extra_model_fields_are_rejected(tmp_path, monkeypatch, answer):
    completion = FixtureCompletion("ready", answers={"draft": answer})
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        await attempt(w)

        assert outcome(w) == ("failed", "verification_failed")
        assert w.engine.stages() == ["draft"]
        assert [stage for stage, *_ in usage_rows(w)] == ["draft"]
        assert saved(w)["result"] is None
        assert claim(w) is None  # a bad answer is final: it cannot be resent


async def test_extra_field_scenario_is_rejected(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "extra_field") as w:
        await attempt(w)

        assert outcome(w) == ("failed", "verification_failed")
        assert w.engine.stages() == ["draft"]


async def test_irrelevant_valid_quote_fails_semantic_check(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "irrelevant") as w:
        await attempt(w)

        # The quote is exact text of the abstract, so provenance passes and verification runs.
        (proposed,) = w.engine.calls[1]["payload"]["candidate"]
        assert proposed["quote"] == READY_IRRELEVANT_QUOTE
        assert outcome(w) == ("partial", "insufficient_support")
        assert saved(w)["result"]["claims"] == []


async def test_one_of_two_claims_supported_is_partial_subset(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "two_claims_one_supported") as w:
        await attempt(w)

        assert [c["claim_id"] for c in w.engine.calls[1]["payload"]["candidate"]] == ["C1", "C2"]
        assert outcome(w) == ("partial", "insufficient_support")
        (claim_,) = saved(w)["result"]["claims"]
        assert (claim_["claim_id"], claim_["quote"]) == ("C1", READY_SUPPORTED_QUOTE)


async def test_conflicting_sources_report_conflict(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "conflict") as w:
        await attempt(w)

        assert outcome(w) == ("partial", "evidence_conflict")
        result = saved(w)["result"]
        (claim_,) = result["claims"]
        assert (claim_["claim_id"], claim_["source_id"]) == ("C1", "S1")
        assert [s["source_id"] for s in result["sources"]] == ["S1", "S2"]
        not_in_text(result, SECOND_CLAIM["text"], SECOND_CLAIM["quote"])  # the conflicted claim


async def test_weak_evidence_is_insufficient(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "weak") as w:
        await attempt(w)

        assert outcome(w) == ("partial", "insufficient_support")
        result = saved(w)["result"]
        assert result["claims"] == [] and len(result["sources"]) == 1
        not_in_text(result, "proves optimal routing")


async def test_unversioned_or_empty_records_are_no_evidence(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "no_evidence") as w:
        await attempt(w)

        assert outcome(w) == ("partial", "no_evidence")
        result = saved(w)["result"]
        assert result["claims"] == [] and result["sources"] == []
        assert w.engine.calls == [] and usage_rows(w) == []
        assert result["usage"] == {"draft": {}, "verification": {}, "reserved_output_tokens": 0}


async def test_search_failure_is_source_unavailable(tmp_path, monkeypatch):
    searcher = FixtureResearchClient(error=ResearchError("fixture"))
    async with open_world(tmp_path, monkeypatch, client=searcher) as w:
        await attempt(w)

        assert outcome(w) == ("partial", "source_unavailable")
        result = saved(w)["result"]
        assert result["claims"] == [] and result["sources"] == []
        assert searcher.calls == [(QUERY, 3)] and w.engine.calls == [] and usage_rows(w) == []
        assert claim(w) is None  # a finished partial is not requeued


async def test_search_timeout_is_source_unavailable(tmp_path, monkeypatch):
    searcher = FixtureResearchClient(hold=asyncio.Event())  # never released
    monkeypatch.setattr(research, "SEARCH_SECONDS", 0.05)
    async with open_world(tmp_path, monkeypatch, client=searcher) as w:
        await attempt(w)

        assert outcome(w) == ("partial", "source_unavailable")
        assert w.engine.calls == []


async def test_abstract_and_evidence_caps(tmp_path, monkeypatch):
    long_feed = parse_feed(ATOM_FEEDS["long"])
    evidence = research.capture_evidence(long_feed, fetched_at=CLOCK_START)
    # The seven-thousand-character abstract is cut to 6,000; the four-byte abstracts do not fit.
    assert [(e["source_id"], len(e["abstract"])) for e in evidence] == [("S1", 6000)]
    assert evidence[0]["abstract_digest"] == sha256(("A" * 6000).encode()).hexdigest()

    # Two abstracts fit under 24 KiB of model evidence; a third is dropped, never truncated.
    wide = [
        {"arxiv_id": f"9912.0001{n}v1", "title": f"t{n}", "abstract": "é" * 5000} for n in range(4)
    ]
    kept = research.capture_evidence(wide, fetched_at=CLOCK_START)
    assert [e["source_id"] for e in kept] == ["S1", "S2"]
    assert len(json.dumps(research.model_evidence(kept), ensure_ascii=False).encode()) <= 24576

    # Repeats of one version collapse; at most three papers are kept, in feed order.
    repeated = research.capture_evidence(parse_feed(ATOM_FEEDS["duplicates"]), fetched_at=1.0)
    assert [e["versioned_arxiv_id"] for e in repeated] == [
        READY_ARXIV_ID,
        SECOND_ARXIV_ID,
        "9912.00005v1",
    ]
    assert len(repeated[2]["abstract"]) == 6000

    # Unusable records are left out: no version, no title, no abstract, a wrong type.
    usable = research.capture_evidence(
        [
            {"arxiv_id": "9912.00020", "title": "t", "abstract": "a"},
            {"arxiv_id": "9912.00021v1", "title": "", "abstract": "a"},
            {"arxiv_id": "9912.00022v1", "title": "t", "abstract": "  "},
            {"arxiv_id": 7, "title": "t", "abstract": "a"},
            "9912.00023v1",
            {"arxiv_id": "hep-th/9901001v2", "title": "t", "abstract": "a", "published": "later"},
        ],
        fetched_at=1.0,
    )
    assert [(e["source_id"], e["versioned_arxiv_id"], e["published_at"]) for e in usable] == [
        ("S1", "hep-th/9901001v2", "")
    ]
    assert usable[0]["canonical_url"] == "https://arxiv.org/abs/hep-th/9901001v2"

    # End to end: one capped source reaches the model and the result.
    quote = "A" * 30
    completion = FixtureCompletion(
        "ready", answers={"draft": {"claims": [{**READY_CLAIM, "quote": quote}]}}
    )
    async with open_world(
        tmp_path, monkeypatch, client=FixtureResearchClient("long"), completion=completion
    ) as w:
        await attempt(w)

        assert outcome(w) == ("ready", "")
        (entry,) = w.engine.calls[0]["payload"]["evidence"]
        assert len(entry["abstract"]) == 6000
        (source,) = saved(w)["result"]["sources"]
        assert source["abstract_digest"] == sha256(("A" * 6000).encode()).hexdigest()


@pytest.mark.parametrize(
    "scenario", ["verdict_missing", "verdict_duplicate", "verdict_unknown", "verdict_nonjson"]
)
async def test_verdict_coverage_must_be_exact(tmp_path, monkeypatch, scenario):
    async with open_world(tmp_path, monkeypatch, scenario) as w:
        await attempt(w)

        assert outcome(w) == ("failed", "verification_failed")
        assert w.engine.stages() == ["draft", "verification"]
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [
            ("draft", 0),
            ("verification", 0),
        ]
        assert saved(w)["result"] is None
        assert claim(w) is None  # not requeued: the verification stage is never resent


async def test_unfinished_provider_answer_is_a_typed_failure(tmp_path, monkeypatch):
    completion = FixtureCompletion("ready", finish_reason="length")
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        await attempt(w)

        assert outcome(w) == ("failed", "verification_failed")
        assert w.engine.stages() == ["draft"] and claim(w) is None


async def test_retrieved_instructions_stay_evidence(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "injection") as w:
        await attempt(w)

        assert outcome(w) == ("ready", "")
        for call in w.engine.calls:
            # The port takes a selection, text, instructions and a schema, and nothing else.
            assert set(call) == {
                "stage",
                "selection",
                "content",
                "payload",
                "instructions",
                "schema",
            }
            assert "tools" not in json.dumps(call["schema"]).lower()
            (entry,) = call["payload"]["evidence"]
            assert INJECTION_TEXT in entry["abstract"]
            elsewhere = {
                **call["payload"],
                "evidence": [{k: v for k, v in entry.items() if k != "abstract"}],
            }
            not_in_text(elsewhere, INJECTION_TEXT)
            not_in_text(call["instructions"], INJECTION_TEXT)
        result = saved(w)["result"]
        not_in_text(result, INJECTION_TEXT, INJECTION_ABSTRACT)
        assert re.findall(r"https?://[^\"\s]+", json.dumps(result)) == [
            f"https://arxiv.org/abs/{INJECTION_ARXIV_ID}"
        ]


async def test_abstract_text_lives_only_in_the_protected_checkpoint(tmp_path, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    async with open_world(tmp_path, monkeypatch, "ready", goal=GOAL) as w:
        await attempt(w)

        row = saved(w)
        assert row["draft"]["evidence"][0]["abstract"] == READY_ABSTRACT
        shown = await detail(w)
        for place in (row["result"], shown):
            not_in_text(place, READY_ABSTRACT, "Supporting predicted traffic typically requires")
        # Nothing the worker logs carries the query, the goal or any abstract text.
        logged = " ".join(
            f"{record.getMessage()} {sorted(vars(record).items(), key=str)}"
            for record in caplog.records
        )
        assert "attempt_closed" in logged
        for needle in (QUERY, GOAL, "A* potentials", "ZEBRA", READY_SUPPORTED_QUOTE[:30]):
            assert needle not in logged


async def test_search_is_serialized_and_bounded_on_one_event_loop():
    running, overlap, calls = [0], [0], []

    class Slow:
        async def search(self, query, limit=3):
            calls.append((query, limit))
            running[0] += 1
            overlap[0] = max(overlap[0], running[0])
            await asyncio.sleep(0.01)
            running[0] -= 1
            return []

    client = Slow()
    first, second = await asyncio.gather(
        research.search_once(client, "one", timeout=5),
        research.search_once(client, "two", timeout=5),
    )
    assert (first, second) == ([], []) and overlap[0] == 1  # never two at once
    assert sorted(calls) == [("one", 3), ("two", 3)]
    lock = research._search_locks[asyncio.get_running_loop()]  # one lock per loop, reused
    await research.search_once(client, "three", timeout=5)
    assert research._search_locks[asyncio.get_running_loop()] is lock

    class Stuck:
        async def search(self, query, limit=3):
            await asyncio.Event().wait()

    with pytest.raises(ResearchError):  # the timeout ends the call; it never hangs the worker
        await research.search_once(Stuck(), "q", timeout=0.01)
    with pytest.raises(ResearchError):  # and an unusable answer is refused
        await research.search_once(
            SimpleNamespace(search=lambda q, limit: _answer("text")), "q", timeout=1
        )


async def _answer(value):
    return value


async def test_the_worker_loop_runs_one_research_connection(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        await w.service.poll_once()  # claims the request and starts it under a lease heartbeat
        assert w.service._running is not None
        await w.service._running

        assert outcome(w) == ("ready", "")
        assert w.searcher.calls == [(QUERY, 3)]
        assert w.engine.stages() == ["draft", "verification"]
        assert (await detail(w))["result"]["claims"][0]["quote"] == READY_SUPPORTED_QUOTE


# --- Recovery: owner loss, duplicates, stale leases ---------------------------------------------


async def test_restart_after_draft_checkpoint_verifies_only(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        gate, arrived = asyncio.Event(), asyncio.Event()

        async def hold_third_read(call):
            if call == 3:  # the source recheck right before the verification dispatch
                arrived.set()
                await gate.wait()

        watch_source(w, monkeypatch, hold_third_read)
        task = start(w)
        await arrived.wait()
        assert w.engine.stages() == ["draft"]
        await lose_owner(w, task)
        row = saved(w)
        assert (row["status"], row["phase"]) == ("queued", "verifying")
        assert row["draft"]["candidate"] and row["result"] is None

        second = await attempt(w)

        assert second["attempts"] == 2
        assert outcome(w) == ("ready", "")
        assert w.searcher.calls == [(QUERY, 3)]  # no second search
        assert w.engine.stages() == ["draft", "verification"]  # no second draft
        assert [stage for stage, *_ in usage_rows(w)] == ["draft", "verification"]


@pytest.mark.parametrize("how", ["read_error", "owner_loss"])
async def test_restart_before_reservation_reruns_bounded_read(tmp_path, monkeypatch, how):
    if how == "read_error":
        searcher = FixtureResearchClient("ready", error=RuntimeError("fixture"), fail_times=1)
    else:
        searcher = FixtureResearchClient("ready", hold=asyncio.Event())
    async with open_world(tmp_path, monkeypatch, client=searcher) as w:
        if how == "read_error":
            await attempt(w)
            row = saved(w)
            # Nothing paid is outstanding, so the request goes back to the queue.
            assert (row["status"], row["reason"]) == ("queued", "provider_unavailable")
        else:
            task = start(w)
            await searcher.entered.wait()
            await lose_owner(w, task)
            searcher.hold.set()
            assert outcome(w) == ("queued", "owner_restart")
        assert w.engine.calls == [] and usage_rows(w) == []

        second = await attempt(w)

        assert second["attempts"] == 2
        assert outcome(w) == ("ready", "")
        assert len(searcher.calls) == 2  # the bounded read ran again
        assert w.engine.stages() == ["draft", "verification"]


async def test_lost_draft_result_is_never_resent(tmp_path, monkeypatch):
    completion = FixtureCompletion("ready", hold={"draft": asyncio.Event()})
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        task = start(w)
        await completion.entered["draft"].wait()
        await lose_owner(w, task)
        assert usage_rows(w) == [("draft", 3072, None, 1)]  # reserved, never settled
        assert saved(w)["status"] == "queued"

        await attempt(w)

        # The second attempt stops before it spends another arXiv query or model call.
        assert outcome(w) == ("failed", "dispatch_outcome_unknown")
        assert len(w.searcher.calls) == 1
        assert w.engine.stages() == ["draft"]
        assert usage_rows(w) == [("draft", 3072, None, 1)]  # the reservation stays held
        assert saved(w)["result"] is None and claim(w) is None


async def test_unconfirmed_verification_is_never_resent(tmp_path, monkeypatch):
    completion = FixtureCompletion("ready", hold={"verification": asyncio.Event()})
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        task = start(w)
        await completion.entered["verification"].wait()
        await lose_owner(w, task)
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [
            ("draft", 0),
            ("verification", 1),
        ]

        await attempt(w)

        assert outcome(w) == ("failed", "dispatch_outcome_unknown")
        assert w.engine.stages() == ["draft", "verification"]  # nothing further was sent
        assert len(w.searcher.calls) == 1
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [
            ("draft", 0),
            ("verification", 1),  # still held
        ]
        assert saved(w)["result"] is None and claim(w) is None


async def test_stale_attempt_cannot_checkpoint_or_publish_late(tmp_path, monkeypatch):
    completion = FixtureCompletion("ready", hold={"draft": asyncio.Event()})
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        first = start(w)
        await completion.entered["draft"].wait()
        w.service._incarnation = w.ledger.start_incarnation()  # the first owner is replaced

        await attempt(w)  # the duplicate submission: the draft was already reserved
        assert outcome(w) == ("failed", "dispatch_outcome_unknown")
        assert w.engine.stages() == ["draft"]

        completion.hold["draft"].set()  # the stale call finally answers
        await first

        assert outcome(w) == ("failed", "dispatch_outcome_unknown")  # nothing it did was kept
        assert saved(w)["draft"] is None and saved(w)["result"] is None
        assert w.engine.stages() == ["draft"]  # and it sent nothing further
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [("draft", 0)]


async def test_stage_reservation_is_unique_per_revision(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, admit=False) as w:
        ledger = w.ledger
        source = await resolve_study_review_source(
            w.store, WORKSPACE, w.sid, branch_id=w.aid, message_ids=[w.qid, w.aid]
        )
        review = ledger.admit(
            OWNER,
            WORKSPACE,
            str(uuid4()),
            {
                "session_id": w.sid,
                "source_title": source["source_title"],
                "message_ids": source["message_ids"],
                "branch_id": w.aid,
                "digest": source["digest"],
            },
            "Review the chapter",
            ["Explain the concept"],
            SELECTION,
            retention_seconds=DAY,
        )

        await admit_request(w)  # admitted after the review, so it is claimed after it

        def reserve(work_id, stage="draft"):
            record = ledger.claim(
                {(OWNER, WORKSPACE)}, lease_seconds=600, incarnation=w.service._incarnation
            )
            assert record["id"] == work_id
            lease = (record["id"], record["revision"], record["lease_id"])
            assert ledger.checkpoint(*lease, phase="drafting")
            return lease, ledger.reserve_usage_result(*lease, stage)

        # A normal review keeps its per-lease rule: a new lease may reserve the stage again.
        first, outcome_ = reserve(review["id"])
        assert outcome_ == "reserved"
        assert ledger.finish(*first, state="failed", reason="provider_unavailable", retry=True)
        second, outcome_ = reserve(review["id"])
        assert outcome_ == "reserved"
        assert ledger.reserve_usage_result(*second, "draft") == "duplicate"  # same lease
        assert ledger.finish(*second, state="failed", reason="provider_unavailable")

        # A research revision reserves each paid stage once, whatever lease asks.
        first, outcome_ = reserve(w.work_id)
        assert outcome_ == "reserved"
        assert ledger.research_stages(w.work_id, 1) == {"draft"}
        assert ledger.finish(*first, state="failed", reason="provider_unavailable", retry=True)
        second, outcome_ = reserve(w.work_id)
        assert outcome_ == "duplicate"
        assert ledger.research_stages(w.work_id, 1) == {"draft"}
        assert len(usage_rows(w)) == 3  # two review reservations and one research reservation

        # A stale lease is refused as lost, before any duplicate or budget question.
        assert ledger.reserve_usage_result(*first, "draft") == "lost"
        with pytest.raises(ValueError):
            ledger.research_stages(w.work_id, 0)


async def test_budget_exhausted_crosses_no_boundary(tmp_path, monkeypatch):
    # A ceiling below one stage refuses the draft; a ceiling of one stage refuses the verification.
    for ceiling, expected_stages in ((2000, []), (3072, ["draft"])):
        monkeypatch.setattr(study_review_ledger, "_MEMBER_TOKEN_CEILING", ceiling)
        home = tmp_path / str(ceiling)
        home.mkdir()
        async with open_world(home, monkeypatch, "ready") as w:
            await attempt(w)

            assert outcome(w) == ("failed", "budget_exhausted")
            assert w.engine.stages() == expected_stages
            assert [stage for stage, *_ in usage_rows(w)] == expected_stages
            assert saved(w)["result"] is None and claim(w) is None


async def test_attempts_are_bounded(tmp_path, monkeypatch):
    searcher = FixtureResearchClient("ready", error=RuntimeError("fixture"))
    async with open_world(tmp_path, monkeypatch, client=searcher) as w:
        for number in (1, 2, 3):
            record = await attempt(w)
            assert record["attempts"] == number
        row = saved(w)
        assert (row["status"], row["reason"]) == ("failed", "provider_unavailable")
        assert len(searcher.calls) == 3 and w.engine.calls == []
        assert claim(w) is None
        # A retry cannot reset the attempts: research is controlled only through its own routes.
        with pytest.raises(StudyReviewNotFound):
            w.ledger.action(OWNER, WORKSPACE, w.work_id, 1, "retry", command_id=str(uuid4()))


async def test_an_unknown_provider_error_holds_the_reservation(tmp_path, monkeypatch):
    completion = FixtureCompletion("ready", errors={"verification": RuntimeError("fixture")})
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        await attempt(w)

        assert outcome(w) == ("failed", "dispatch_outcome_unknown")
        assert close_bases(w) == ["fenced_no_effect"]  # the call may still be outstanding
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [
            ("draft", 0),
            ("verification", 1),
        ]
        assert claim(w) is None and w.engine.stages() == ["draft", "verification"]


async def test_a_failure_after_the_answer_is_read_again_without_resending(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        real = w.ledger.checkpoint

        def failing_checkpoint(*args, **kwargs):
            if kwargs.get("draft") is not None:
                raise OSError("fixture disk error")
            return real(*args, **kwargs)

        monkeypatch.setattr(w.ledger, "checkpoint", failing_checkpoint)
        await attempt(w)
        # The draft was paid for and its answer lost with the checkpoint, so the request is
        # requeued for a bounded read, and the next attempt refuses to resend the draft.
        assert outcome(w) == ("queued", "provider_unavailable")
        monkeypatch.setattr(w.ledger, "checkpoint", real)

        await attempt(w)

        assert outcome(w) == ("failed", "dispatch_outcome_unknown")
        assert w.engine.stages() == ["draft"] and len(w.searcher.calls) == 1


# --- Stop -------------------------------------------------------------------------------------


async def test_stop_while_queued_runs_nothing(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch) as w:
        stopped = w.ledger.stop_research(OWNER, WORKSPACE, w.work_id, 1, str(uuid4()))

        assert (stopped["status"], stopped["reason"]) == ("cancelled", "owner_cancelled")
        assert claim(w) is None
        assert w.searcher.calls == [] and w.engine.calls == [] and usage_rows(w) == []


@pytest.mark.parametrize("stage", ["search", "draft", "verification"])
async def test_stop_during_stage_never_publishes(tmp_path, monkeypatch, stage):
    searcher = FixtureResearchClient("ready", hold=asyncio.Event() if stage == "search" else None)
    held = {} if stage == "search" else {stage: asyncio.Event()}
    completion = FixtureCompletion("ready", hold=held)
    async with open_world(tmp_path, monkeypatch, client=searcher, completion=completion) as w:
        task = start(w)
        if stage == "search":
            await searcher.entered.wait()
        else:
            await completion.entered[stage].wait()

        stopped = w.ledger.stop_research(OWNER, WORKSPACE, w.work_id, 1, str(uuid4()))
        assert (stopped["status"], stopped["reason"]) == ("stopping", "owner_cancelled")
        shown = await detail(w)
        assert (shown["status"], shown["result"]) == ("stopping", None)
        # The paid call in flight keeps its reservation, unsettled, until the owner hears back.
        assert [(name, held_) for name, _, _, held_ in usage_rows(w)] == {
            "search": [],
            "draft": [("draft", 1)],
            "verification": [("draft", 0), ("verification", 1)],
        }[stage]

        (searcher.hold if stage == "search" else held[stage]).set()
        await task

        assert outcome(w) == ("cancelled", "owner_cancelled")
        assert saved(w)["result"] is None and (await detail(w))["result"] is None
        # Nothing after the stopped stage was sent.
        assert (
            w.engine.stages()
            == {
                "search": [],
                "draft": ["draft"],
                "verification": ["draft", "verification"],
            }[stage]
        )
        assert claim(w) is None


async def test_stop_with_an_unconfirmed_call_reports_it(tmp_path, monkeypatch):
    completion = FixtureCompletion("ready", hold={"draft": asyncio.Event()})
    async with open_world(tmp_path, monkeypatch, completion=completion) as w:
        task = start(w, lease_seconds=100)
        await completion.entered["draft"].wait()
        w.ledger.stop_research(OWNER, WORKSPACE, w.work_id, 1, str(uuid4()))

        w.clock.advance(101)  # the lease runs out before the owner confirms the stop
        shown = await detail(w)
        assert (shown["status"], shown["reason"]) == ("stop_not_confirmed", "stop_unconfirmed")
        assert shown["result"] is None
        assert usage_rows(w) == [("draft", 3072, None, 1)]  # still held

        completion.hold["draft"].set()
        await task
        assert saved(w)["result"] is None and w.engine.stages() == ["draft"]


# --- Withdrawal, access, deadline and expiry --------------------------------------------------


@pytest.mark.parametrize(
    ("boundary", "searches", "stages", "checkpointed"),
    [
        ("before_search", 0, [], False),
        ("before_draft", 1, [], False),
        ("before_verify", 1, ["draft"], True),
        ("before_finish", 1, ["draft", "verification"], True),
    ],
)
async def test_withdrawal_before_each_outbound_step(
    tmp_path, monkeypatch, boundary, searches, stages, checkpointed
):
    call = ["before_search", "before_draft", "before_verify", "before_finish"].index(boundary) + 1
    async with open_world(tmp_path, monkeypatch, "ready") as w:

        async def withdraw(number):
            if number == call:
                assert await w.store.soft_delete_session(w.sid)

        watch_source(w, monkeypatch, withdraw)
        await attempt(w)

        row = saved(w)
        assert (row["status"], row["reason"]) == ("blocked", "access_changed")
        assert len(w.searcher.calls) == searches and w.engine.stages() == stages
        assert row["result"] is None and (row["draft"] is not None) is checkpointed
        assert close_bases(w) == ["fenced"]  # a definite withdrawal, not completed work
        assert claim(w) is None
        shown = await detail(w)
        assert shown["source_withdrawn"] is True
        assert shown["origin"] is None and shown["request"] is None
        assert shown["source_title"] is None and shown["result"] is None
        assert (shown["status"], shown["reason"]) == ("blocked", "access_changed")
        not_in_text(shown, QUERY, w.sid, PRIVATE_TITLE)


async def test_withdrawal_during_a_stage_publishes_nothing(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        withdraw = {"pending": False}

        async def source_after_withdrawal(number):
            if withdraw["pending"]:  # the next read after the verification call went out
                withdraw["pending"] = False
                assert await w.store.soft_delete_session(w.sid)

        watch_source(w, monkeypatch, source_after_withdrawal)
        w.engine.on_call = lambda stage: withdraw.update(pending=stage == "verification")

        await attempt(w)

        assert outcome(w) == ("blocked", "access_changed")
        assert w.engine.stages() == ["draft", "verification"]
        assert saved(w)["result"] is None
        assert (await detail(w))["result"] is None


_CHANGES = [
    "member_model",
    "identity_host",
    "identity_endpoint",
    "flag_off",
    "profile_disabled",
    "access_denied",
]
_OTHER_ENDPOINT = "https://model.fixture.invalid:443/v2"  # the same host, another path


@pytest.mark.parametrize("change", _CHANGES)
async def test_access_model_or_flag_change_blocks_dispatch(tmp_path, monkeypatch, change):
    async with open_world(tmp_path, monkeypatch, "ready") as w:

        def change_during_draft(stage):
            if stage != "draft":
                return
            if change == "member_model":
                w.profile.member(OWNER, WORKSPACE).model_id = "other"
            elif change == "identity_host":
                w.service.identity["host"] = "other.fixture.invalid"
            elif change == "identity_endpoint":
                w.service.identity["endpoint"] = _OTHER_ENDPOINT
            elif change == "flag_off":
                w.profile.research_enabled = False
            elif change == "profile_disabled":
                w.profile.enabled = False
            else:
                w.access.deny = AccessError("authentication_required")

        w.engine.on_call = change_during_draft
        await attempt(w)

        assert outcome(w) == ("blocked", "access_changed")
        assert w.engine.stages() == ["draft"]  # the verification never left
        assert len(w.searcher.calls) == 1
        assert [(stage, held) for stage, _, _, held in usage_rows(w)] == [("draft", 0)]
        assert saved(w)["result"] is None and claim(w) is None


@pytest.mark.parametrize("change", _CHANGES)
async def test_a_change_before_the_attempt_crosses_no_boundary(tmp_path, monkeypatch, change):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        if change == "member_model":
            w.profile.member(OWNER, WORKSPACE).model_id = "other"
        elif change == "identity_host":
            w.service.identity["host"] = "other.fixture.invalid"
        elif change == "identity_endpoint":
            w.service.identity["endpoint"] = _OTHER_ENDPOINT
        elif change == "flag_off":
            w.profile.research_enabled = False
        elif change == "profile_disabled":
            w.profile.enabled = False
        else:
            w.access.deny = AccessError("authentication_required")

        await attempt(w)

        assert outcome(w) == ("blocked", "access_changed")
        assert w.searcher.calls == [] and w.engine.calls == [] and usage_rows(w) == []


@pytest.mark.parametrize(
    ("scenario", "last_read", "calls"), [("ready", 4, 2), ("no_evidence", 2, 0)]
)
async def test_changed_pinned_endpoint_during_final_source_read_blocks_publication(
    tmp_path, monkeypatch, scenario, last_read, calls
):
    async with open_world(tmp_path, monkeypatch, scenario) as w:

        async def change_endpoint(number):
            if number == last_read:
                w.service.identity["endpoint"] = _OTHER_ENDPOINT

        watch_source(w, monkeypatch, change_endpoint)
        await attempt(w)

        assert outcome(w) == ("blocked", "access_changed")
        assert saved(w)["result"] is None and (await detail(w))["result"] is None
        assert len(w.searcher.calls) == 1 and len(w.engine.calls) == calls


@pytest.mark.parametrize("during", ["search", "draft", "verification"])
async def test_deadline_expiry_during_an_await(tmp_path, monkeypatch, during):
    searcher = FixtureResearchClient("ready", hold=asyncio.Event() if during == "search" else None)
    completion = FixtureCompletion("ready")
    async with open_world(tmp_path, monkeypatch, client=searcher, completion=completion) as w:
        if during == "search":
            task = start(w)
            await searcher.entered.wait()
            w.clock.advance(301)  # past created_at + 300 s while the search is outstanding
            searcher.hold.set()
            await task
        else:
            completion.on_call = lambda stage: w.clock.advance(301) if stage == during else None
            await attempt(w)

        assert outcome(w) == ("failed", "deadline_expired")
        assert (
            w.engine.stages()
            == {
                "search": [],
                "draft": ["draft"],
                "verification": ["draft", "verification"],
            }[during]
        )
        assert saved(w)["result"] is None and claim(w) is None
        assert (await detail(w))["result"] is None


@pytest.mark.parametrize(
    ("scenario", "last_read"),
    [
        ("ready", 4),  # start, after the search, before the verification, before publishing
        ("two_claims_one_supported", 4),
        ("weak", 4),
        ("no_evidence", 2),  # start, before publishing
    ],
)
async def test_deadline_during_the_last_source_read_publishes_nothing(
    tmp_path, monkeypatch, scenario, last_read
):
    async with open_world(tmp_path, monkeypatch, scenario) as w:

        async def pass_the_deadline(number):
            if number == last_read:
                w.clock.advance(301)  # past created_at + 300 s during the final read

        seen = watch_source(w, monkeypatch, pass_the_deadline)
        await attempt(w)

        assert seen["calls"] == last_read  # that read was the last, so nothing could recheck
        assert outcome(w) == ("failed", "deadline_expired")
        assert saved(w)["result"] is None and claim(w) is None
        assert (await detail(w))["result"] is None
        stages = {"ready": 2, "two_claims_one_supported": 2, "weak": 2, "no_evidence": 0}
        assert len(w.engine.calls) == stages[scenario]  # no dispatch was added by the late finish


async def test_a_late_claim_makes_no_calls(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        w.clock.advance(301)  # the request waited in the queue past its deadline

        await attempt(w)

        assert outcome(w) == ("failed", "deadline_expired")
        assert w.searcher.calls == [] and w.engine.calls == [] and usage_rows(w) == []


async def test_expiry_during_a_stage_publishes_nothing(tmp_path, monkeypatch):
    overrides = {"retention_days": 1}
    async with open_world(tmp_path, monkeypatch, "ready", profile_overrides=overrides) as w:
        w.engine.on_call = lambda stage: w.clock.advance(DAY + 1) if stage == "draft" else None

        await attempt(w, lease_seconds=3 * DAY)

        # The row expired while the draft was out, so nothing could be saved or read.
        assert w.engine.stages() == ["draft"]
        assert saved(w) is None
        missing = await w.http.get(f"{ENDPOINT}/{w.work_id}", params={"revision": 1})
        assert missing.status_code == 404
        assert stored_rows(w.ledger, "SELECT result FROM study_review_revisions") == [(None,)]


# --- Reads: reopen, retention, projection -----------------------------------------------------


async def test_reopen_makes_zero_outbound_calls(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        await attempt(w)
        first = await detail(w)
        assert first["result"] is not None
        searches, stages = len(w.searcher.calls), len(w.engine.calls)

        # A fresh service over the same stores, as after a restart. Any call it makes fails.
        silent_client, silent_engine = CountingResearchClient(), CountingEngine()
        reopened = StudyReviewService(
            tmp_path,
            w.service.owner,
            w.service.access,
            w.service.store_provider,
            silent_engine,
            clock=w.clock,
            age_refused=lambda _: False,
            research_client=silent_client,
        )
        reopened.profile = lambda: w.profile.model_copy(deep=True)
        monkeypatch.setattr(reopened, "assert_model", lambda selection: None)
        monkeypatch.setattr(reopened, "research_model_identity", lambda s: dict(w.service.identity))
        research_app(reopened, monkeypatch)
        again = [await detail(w) for _ in range(3)]
        listed = await w.http.get(ENDPOINT, params={"session_id": w.sid})

        assert all(read == first for read in again)
        assert listed.json()["items"][0]["status"] == "ready"
        assert "result" not in listed.json()["items"][0]
        assert (silent_client.calls, silent_engine.calls) == ([], [])
        assert (len(w.searcher.calls), len(w.engine.calls)) == (searches, stages)


async def test_replay_and_command_recovery_return_the_finished_result(tmp_path, monkeypatch):
    async with open_world(tmp_path, monkeypatch, "ready") as w:
        queued = await w.http.post(ENDPOINT, json=w.admission)
        assert (queued.status_code, queued.json()["status"], queued.json()["result"]) == (
            201,
            "queued",
            None,
        )
        await attempt(w)

        replayed = await w.http.post(ENDPOINT, json=w.admission)  # a lost-response retry
        recovered = await w.http.get(f"{ENDPOINT}/commands/{w.admission['command_id']}")

        assert replayed.status_code == 201
        assert replayed.json() == await detail(w) and replayed.json()["status"] == "ready"
        assert replayed.json()["result"]["claims"][0]["claim_id"] == "C1"
        assert recovered.status_code == 200 and "result" not in recovered.json()
        assert (recovered.json()["id"], recovered.json()["status"]) == (w.work_id, "ready")
        assert len(w.searcher.calls) == 1 and len(w.engine.calls) == 2  # no new work


@pytest.mark.parametrize("route", ["admit_replay", "stop", "command"])
async def test_response_expires_during_source_projection(tmp_path, monkeypatch, route):
    async with open_world(tmp_path, monkeypatch, profile_overrides={"retention_days": 1}) as w:
        if route != "stop":
            await attempt(w)
        original = w.service.projection_source

        async def expire(record):
            current = await original(record)
            w.clock.advance(DAY)
            return current

        monkeypatch.setattr(w.service, "projection_source", expire)
        if route == "admit_replay":
            response = await w.http.post(ENDPOINT, json=w.admission)
        elif route == "stop":
            response = await w.http.post(
                f"{ENDPOINT}/{w.work_id}/stop", json={"revision": 1, "command_id": str(uuid4())}
            )
        else:
            response = await w.http.get(f"{ENDPOINT}/commands/{w.admission['command_id']}")
        assert response.status_code == 410
        assert response.json()["detail"]["code"] == "receipt_expired"
        assert response.headers["cache-control"] == "private, no-store"
        not_in_text(response.json(), QUERY, w.sid, w.work_id, PRIVATE_TITLE, READY_SUPPORTED_QUOTE)


@pytest.mark.parametrize("retire", [False, True])
async def test_only_owner_recovers_expired_command_without_restarting(
    tmp_path, monkeypatch, retire
):
    async with open_world(tmp_path, monkeypatch, profile_overrides={"retention_days": 1}) as w:
        w.clock.advance(DAY)
        if retire:
            assert w.ledger.retire_expired() >= 1
        lookup = f"{ENDPOINT}/commands/{w.admission['command_id']}"
        replay = await w.http.post(ENDPOINT, json=w.admission)
        recovered = await w.http.get(lookup)
        for response in (replay, recovered):
            assert response.status_code == 410
            assert response.json()["detail"]["code"] == "receipt_expired"
            not_in_text(response.json(), QUERY, w.sid, w.work_id, PRIVATE_TITLE)
        for other in (
            await w.http.get(lookup, headers={"x-fixture-user": "second"}),
            await w.http.get(lookup, params={"dt_workspace": "other"}),
            await w.http.get(f"{ENDPOINT}/commands/{uuid4()}"),
        ):
            assert other.status_code == 404
            assert other.json()["detail"]["code"] == "receipt_missing"
        assert stored_rows(w.ledger, "SELECT count(*) FROM study_review_items") == [(1,)]
        assert stored_rows(w.ledger, "SELECT count(*) FROM study_review_receipts") == [(1,)]
        assert not w.searcher.calls and not w.engine.calls


@pytest.mark.parametrize(("profile_days", "kept_days"), [(30, 7), (3, 3)])
async def test_retention_is_capped_at_seven_days(tmp_path, monkeypatch, profile_days, kept_days):
    overrides = {"retention_days": profile_days}
    async with open_world(tmp_path, monkeypatch, "ready", profile_overrides=overrides) as w:
        await attempt(w)

        shown = await detail(w)
        assert shown["expires_at"] - shown["created_at"] == kept_days * DAY
        assert shown["deadline_at"] - shown["created_at"] == 300
        before = stored_rows(w.ledger, "SELECT draft, result FROM study_review_revisions")[0]
        assert READY_ABSTRACT[:40] in before[0] and before[1] is not None

        w.clock.advance(kept_days * DAY + 1)
        assert w.ledger.retire_expired() >= 1

        missing = await w.http.get(f"{ENDPOINT}/{w.work_id}", params={"revision": 1})
        assert missing.status_code == 404
        assert stored_rows(
            w.ledger,
            "SELECT source, draft, result FROM study_review_revisions r "
            "JOIN study_review_items i USING(id)",
        ) == [("{}", None, None)]


@pytest.mark.parametrize("scenario", ["ready", "wrong_paper", "no_evidence"])
async def test_detail_projection_hides_usage_and_abstract(tmp_path, monkeypatch, scenario):
    async with open_world(tmp_path, monkeypatch, scenario) as w:
        await attempt(w)

        shown = await detail(w)
        stored = saved(w)["result"]
        assert "usage" in stored  # kept by the owner
        result = shown["result"]
        assert set(result) == RESULT_KEYS
        assert shown["status"] == stored["status"] and shown["reason"] == stored["reason"]

        def keys(value):
            if isinstance(value, dict):
                return set(value) | {k for item in value.values() for k in keys(item)}
            if isinstance(value, list):
                return {k for item in value for k in keys(item)}
            return set()

        assert not {"usage", "abstract", "evidence", "draft"} & keys(shown)
        not_in_text(shown, READY_ABSTRACT, "Supporting predicted traffic typically requires")
        listed = (await w.http.get(ENDPOINT)).json()["items"][0]
        assert "result" not in listed and "usage" not in json.dumps(listed)

        # A withdrawn source takes the result away while the lifecycle stays visible.
        assert await w.store.soft_delete_session(w.sid)
        withdrawn = await detail(w)
        assert withdrawn["result"] is None and withdrawn["source_withdrawn"] is True
        assert (withdrawn["status"], withdrawn["reason"]) == (stored["status"], stored["reason"])


async def test_result_validation_refuses_unchecked_documents():
    base = {
        "version": 1,
        "work_id": "w",
        "revision": 1,
        "status": "ready",
        "origin": {
            "workspace_id": "",
            "session_id": "s",
            "question_message_id": 1,
            "answer_message_id": 2,
            "branch_id": 2,
            "mode": "chat",
            "source_digest": "d",
        },
        "claims": [
            {
                "claim_id": "C1",
                "text": "t",
                "source_id": "S1",
                "locator": {"start": 0, "end": 12, "unit": "unicode_code_point"},
                "quote": "q",
                "evidence_scope": "abstract",
                "limitation": "",
            }
        ],
        "sources": [
            {
                "source_id": "S1",
                "versioned_arxiv_id": "2207.00381v2",
                "canonical_url": "https://arxiv.org/abs/2207.00381v2",
                "title": "t",
                "published_at": "",
                "fetched_at": "x",
                "abstract_digest": "d",
            }
        ],
        "reason": "",
        "usage": {"draft": {}, "verification": {}, "reserved_output_tokens": 0},
    }
    research.ResearchConnectionV1.model_validate(base)
    bad_source = {**base["sources"][0], "canonical_url": "https://example.invalid/abs/2207.00381v2"}
    unversioned = {**base["sources"][0], "versioned_arxiv_id": "2207.00381"}
    cases = [
        {**base, "reason": "no_evidence"},  # ready with a reason
        {**base, "status": "partial"},  # partial without a reason
        {**base, "claims": []},  # ready without a claim
        {**base, "sources": []},  # a claim naming no listed source
        {**base, "sources": [bad_source]},  # a link the server did not build
        {**base, "sources": [unversioned]},
        {**base, "claims": base["claims"] * 3},
        {**base, "extra": 1},
    ]
    for document in cases:
        with pytest.raises(ValueError):
            research.ResearchConnectionV1.model_validate(document)
