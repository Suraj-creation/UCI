"""Synthetic accounts, a real SQLite conversation store and fixture providers for research.

Nothing here touches the network. The research client and the completion engine are fakes that
count their calls; in Step 1 either one being called is a failure.
"""

from __future__ import annotations

from contextlib import closing, contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
import json
import sqlite3
import time
from types import SimpleNamespace

from fastapi import FastAPI

from deeptutor.api.routers import study_reviews
from deeptutor.app.study_review import StudyReviewService, _Pilot
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.workspace.context import WorkspaceScope, workspace_context

OWNER = "adult"
WORKSPACE = "science"
SELECTION = {"profile_id": "pilot", "model_id": "qualified"}
IDENTITY = {"provider": "fixture", "model": "qualified", "host": "model.fixture.invalid"}
AUTO = object()  # the store appends a new message to the latest one
_ACCOUNT: ContextVar[str] = ContextVar("research_fixture_account", default=OWNER)

# The first real record from the arXiv API, used verbatim so an offline run exercises the real
# Atom parser on real metadata. Source: https://export.arxiv.org/api/query?id_list=2207.00381v2
# Fetched on 2026-12-03. arXiv metadata (title, authors, abstract, dates) is CC0 licensed.
READY_ARXIV_ID = "2207.00381v2"
READY_ABSTRACT = (
    "We study efficient and exact shortest path algorithms for routing on road networks with "
    "realistic traffic data. For navigation applications, both current (i.e., live) traffic "
    "events and predictions of future traffic flows play an important role in routing. While "
    "preprocessing-based speedup techniques have been employed successfully to both settings "
    "individually, a combined model poses significant challenges. Supporting predicted traffic "
    "typically requires expensive preprocessing while live traffic requires fast updates for "
    "regular adjustments. We propose an A*-based solution to this problem. By generalizing A* "
    "potentials to time dependency, i.e. the estimate of the distance from a vertex to the "
    "target also depends on the time of day when the vertex is visited, we achieve "
    "significantly faster query times than previously possible. Our evaluation shows that our "
    "approach enables interactive query times on continental-sized road networks while "
    "allowing live traffic updates within a fraction of a minute. We achieve a speedup of at "
    "least two orders of magnitude over Dijkstra's algorithm and up to one order of magnitude "
    "over state-of-the-art time-independent A* potentials."
)
READY_ARXIV_FEED = f"""<?xml version='1.0' encoding='UTF-8'?>
<feed xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/" xmlns:arxiv="http://arxiv.org/schemas/atom" xmlns="http://www.w3.org/2005/Atom">
  <id>https://arxiv.org/api/E1otasp1SY5cEghA9pg/PlrpUbc</id>
  <title>arXiv Query: search_query=&amp;id_list=2207.00381v2&amp;start=0&amp;max_results=10</title>
  <updated>2026-12-03T15:32:52Z</updated>
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>http://arxiv.org/abs/{READY_ARXIV_ID}</id>
    <title>Combining Predicted and Live Traffic with Time-Dependent A* Potentials</title>
    <updated>2022-09-20T09:05:55Z</updated>
    <summary>{READY_ABSTRACT}</summary>
    <published>2022-07-01T12:40:14Z</published>
    <author><name>Nils Werner</name></author>
    <author><name>Tim Zeitz</name></author>
  </entry>
</feed>
""".encode()
# Exact contiguous passages of READY_ABSTRACT, for the execution step's claims.
READY_SUPPORTED_QUOTE = (
    "By generalizing A* potentials to time dependency, i.e. the estimate of the distance from a "
    "vertex to the target also depends on the time of day when the vertex is visited"
)
READY_IRRELEVANT_QUOTE = (
    "We achieve a speedup of at least two orders of magnitude over Dijkstra's algorithm"
)


class CountingResearchClient:
    """A research client that records calls and fails them: research reads nothing in Step 1."""

    def __init__(self):
        self.calls: list[tuple[str, int]] = []

    async def search(self, query: str, limit: int = 3):
        self.calls.append((query, limit))
        raise AssertionError("The research client must not be called in this step.")


class CountingEngine:
    """A completion engine that records calls and fails them."""

    def __init__(self):
        self.calls: list[tuple] = []

    async def complete_private_study_review(self, selection, content, instructions, schema=None):
        self.calls.append((selection, content, instructions, schema))
        raise AssertionError("The completion engine must not be called in this step.")


class FixtureAccess:
    """The native access port: `deny` raises on entry, `archived` marks the workspace archived."""

    def __init__(self):
        self.deny: BaseException | None = None
        self.archived = False

    def enabled(self) -> bool:
        return True

    @contextmanager
    def current(self, proof, *, write=False):
        if self.deny is not None:
            raise self.deny
        yield SimpleNamespace(archived=self.archived)

    @contextmanager
    def current_account(self, owner, workspace, *, write):
        if self.deny is not None:
            raise self.deny
        yield SimpleNamespace(archived=self.archived)


def profile_document(**overrides) -> dict:
    now = datetime.now(timezone.utc)
    document = {
        "version": 1,
        "enabled": True,
        "starts_at": now - timedelta(hours=1),
        "ends_at": now + timedelta(hours=6),
        "retention_days": 30,
        "research_enabled": True,
        "members": [
            {
                "account_id": account,
                "workspace_id": workspace,
                "adult_confirmed": True,
                **SELECTION,
            }
            for account, workspace in (
                (OWNER, WORKSPACE),
                (OWNER, "other"),
                ("second", WORKSPACE),
            )
        ],
    }
    document.update(overrides)
    return document


async def chat_session(store, workspace=WORKSPACE, *, preferences=None) -> str:
    """A conversation in one workspace, created the way the web app's store scope creates it."""
    with workspace_context(WorkspaceScope(workspace, store.db_path.parent, store.db_path.parent)):
        session_id = (await store.create_session(title="Private chapter"))["id"]
    if preferences:
        assert await store.update_session_preferences(session_id, preferences)
    return session_id


async def chat_turn(
    store,
    session_id,
    question,
    answer,
    *,
    snapshot=None,
    status="completed",
    capability="chat",
    parent=AUTO,
):
    """One question and its reply, persisted as a native turn.

    `snapshot` adds fields to the question's request snapshot; `False` leaves the snapshot out.
    """
    turn_id = (await store.begin_turn(session_id, capability))["id"]
    metadata = {"turn_id": turn_id}
    if snapshot is not False:
        metadata["request_snapshot"] = {"capability": capability, **(snapshot or {})}
    options = {} if parent is AUTO else {"parent_message_id": parent}
    question_id = await store.add_message(
        session_id, "user", question, metadata=metadata, **options
    )
    answer_id = await store.add_message(
        session_id, "assistant", answer, parent_message_id=question_id
    )
    assert await store.link_turn_message(turn_id, answer_id)
    if status != "running":
        assert await store.transition_turn(turn_id, status, expected_status="running")
    return question_id, answer_id


async def regenerate(store, session_id, question_id, answer, *, capability="chat"):
    """A sibling reply to the same question, from a new completed turn."""
    turn_id = (await store.begin_turn(session_id, capability))["id"]
    answer_id = await store.add_message(
        session_id, "assistant", answer, parent_message_id=question_id
    )
    assert await store.link_turn_message(turn_id, answer_id)
    assert await store.transition_turn(turn_id, "completed", expected_status="running")
    return answer_id


def research_service(
    tmp_path,
    monkeypatch,
    *,
    profile_overrides=None,
    canonical=True,
    client=AUTO,
    engine=AUTO,
    clock=time.time,
):
    """A study-review service over a real store: `(service, ledger, store, profile, access)`.

    The profile is a live `_Pilot`: change its fields to change the next read. Each read returns
    a snapshot, as a real read of the profile file would. The service exposes `identity`, the
    resolved model identity, and `owner`, whose `fail` raises on open. Every account has its own
    conversation store, chosen by the account the request names; `service.stores` holds them.
    """
    directory = tmp_path / "data" / "system" / "aven"
    directory.mkdir(parents=True, exist_ok=True)
    standalone = StudyReviewLedger(directory / "study-reviews-v1.sqlite3", clock=clock)
    if canonical:
        CanonicalStudyReviewLedger.activate(directory)
        ledger = CanonicalStudyReviewLedger.open_active(directory, clock=clock)
    else:
        ledger = standalone
    profile = _Pilot.model_validate(profile_document(**(profile_overrides or {})))
    access = FixtureAccess()
    store = SQLiteSessionStore(tmp_path / "conversations.sqlite")
    stores = {OWNER: store}

    def store_of_request():
        account = _ACCOUNT.get()
        if account not in stores:
            stores[account] = SQLiteSessionStore(tmp_path / f"conversations-{account}.sqlite")
        return stores[account]

    def study_review_ledger():
        if owner.fail is not None:
            raise owner.fail
        return ledger

    owner = SimpleNamespace(study_review_ledger=study_review_ledger, fail=None)
    service = StudyReviewService(
        tmp_path,
        owner,
        access,
        SimpleNamespace(get=store_of_request),
        CountingEngine() if engine is AUTO else engine,
        clock=clock,
        age_refused=lambda _: False,
        research_client=CountingResearchClient() if client is AUTO else client,
    )
    service.stores = stores
    service.identity = dict(IDENTITY)
    service.profile = lambda: profile.model_copy(deep=True)
    monkeypatch.setattr(service, "assert_model", lambda selection: None)
    monkeypatch.setattr(
        service, "research_model_identity", lambda selection: dict(service.identity)
    )
    return service, ledger, store, profile, access


def research_app(service, monkeypatch) -> FastAPI:
    """The study-review router with a synthetic native identity: `x-fixture-user` and
    `dt_workspace` choose the account and workspace of each request."""
    app = FastAPI()
    app.include_router(study_reviews.router)
    app.dependency_overrides[study_reviews.require_auth] = lambda: "synthetic"
    monkeypatch.setattr(
        study_reviews, "_container", lambda request: SimpleNamespace(study_reviews=service)
    )

    def capture(request, payload):
        account = request.headers.get("x-fixture-user", OWNER)
        _ACCOUNT.set(account)  # the same task serves the rest of this request
        return SimpleNamespace(
            principal_id=account,
            workspace_id=request.query_params.get("dt_workspace", WORKSPACE),
        )

    monkeypatch.setattr(study_reviews, "_capture", capture)
    return app


def stored_state(ledger) -> tuple[int, int, int]:
    """Item rows, receipt rows and the store format, read without a writer."""
    with closing(sqlite3.connect(ledger.path.as_uri() + "?mode=ro", uri=True)) as connection:
        return (
            connection.execute("SELECT count(*) FROM study_review_items").fetchone()[0],
            connection.execute("SELECT count(*) FROM study_review_receipts").fetchone()[0],
            connection.execute("PRAGMA user_version").fetchone()[0],
        )


def stored_rows(ledger, sql: str, *args) -> list[tuple]:
    with closing(sqlite3.connect(ledger.path.as_uri() + "?mode=ro", uri=True)) as connection:
        return [tuple(row) for row in connection.execute(sql, args).fetchall()]


def encoded(value) -> str:
    return json.dumps(value, sort_keys=True)
