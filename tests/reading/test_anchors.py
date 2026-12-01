"""The anchor resolver (milestone 2, criterion 11): an evidence id back to its passage.

Ids are the ones ``reader_goto`` emits (``target_id`` in its result metadata),
resolved through ``resolve_anchor`` and ``GET /api/reading/anchors/{id}``:
current, stale (a PDF re-extraction keeps no copy of the old revision; a web
snapshot does), bare jump, out of range, unknown material, access denied.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import reading as reading_router
from deeptutor.capabilities.reading import MATERIAL_KWARG
from deeptutor.capabilities.reading.tools import ReaderGotoTool
from deeptutor.reading import ReadingStore, anchors, display_title, receipts
from deeptutor.reading.anchors import parse_target, resolve_anchor
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")

BODIES = [
    "1.1 Episodic memory\nEpisodic memory is the memory of personally experienced "
    "events. It is tied to a time and a place.",
    "1.2 Semantic memory\nSemantic memory is general knowledge about the world. "
    "It is not tied to when it was learnt.",
    "Worked example. Recall what you ate for breakfast today, then name the facts "
    "you know about breakfast in general.",
    "Summary. Both kinds of memory are declarative: they can be stated in words.",
]
DEFINITION = "Semantic memory is general knowledge about the world."
SNAPSHOT = "ab" * 8


@pytest.fixture
def home(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield tmp_path
    PathService.reset_instance()


@pytest.fixture
def book(home):
    """Four pages with running heads (printed 101-104) and two bookmarked sections."""
    path = home / "memory.pdf"
    doc = pymupdf.open()
    for number, body in enumerate(BODIES, start=101):
        page = doc.new_page()
        page.insert_text((50, 40), f"MEMORY {number}", fontsize=9)
        page.insert_textbox(pymupdf.Rect(50, 80, 545, 780), body, fontsize=11)
    doc.set_toc([[1, "Episodic memory", 1], [1, "Semantic memory", 2]])
    doc.save(str(path))
    doc.close()
    return ReadingStore().ingest(path)


@pytest.fixture
def snapshot(home):
    """A web snapshot fetched twice: revision 1 is kept beside revision 2."""
    store = ReadingStore()
    store.ingest_units(
        SNAPSHOT, filename="page.md", units=["Alpha beta gamma.", "Delta epsilon zeta."]
    )
    return store.ingest_units(
        SNAPSHOT, filename="page.md", units=["Alpha beta gamma.", "Delta changed zeta."]
    )


@pytest.fixture
def client(home):
    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    with TestClient(app) as test_client:
        yield test_client


def _goto(material_id: str, **kwargs):
    return asyncio.run(ReaderGotoTool().execute(**{MATERIAL_KWARG: material_id, **kwargs}))


def _url(evidence_id: str) -> str:
    return "/api/reading/anchors/" + quote(evidence_id, safe="")


# -- the grammar ---------------------------------------------------------------


def test_the_grammar_takes_both_forms_and_receipts_share_it() -> None:
    anchored = parse_target("0123456789abcdef@3#12:40-95")
    assert (anchored.material_id, anchored.revision, anchored.locator) == (
        "0123456789abcdef",
        3,
        12,
    )
    assert anchored.anchored and (anchored.start, anchored.end) == (40, 95)
    bare = parse_target("0123456789abcdef@3#12")
    assert not bare.anchored and bare.start is None and bare.end is None
    for bad in ("", "nonsense", "m@x#1", "m@1#1:5", "m@1#1:5-", "m 1@1#1"):
        assert parse_target(bad) is None
    assert anchors.format_target("m", 3, 12, 40, 95) == "m@3#12:40-95"
    assert anchors.format_target("m", 3, 12) == "m@3#12"
    # Moved, not copied: receipts read the same grammar.
    assert receipts.parse_target is parse_target and receipts.Target is anchors.Target


# -- current -------------------------------------------------------------------


def test_a_verified_goto_id_resolves_to_its_range_text_rects_and_section(book) -> None:
    store = ReadingStore()
    meta = _goto(book.material_id, locator=2, quote=DEFINITION).metadata
    assert meta["verified"] and meta["grounding"] == "located"
    evidence_id = meta["target_id"]
    assert evidence_id == meta["anchor"]["id"]

    found = resolve_anchor(store, evidence_id)
    assert found.status == "current" and found.reason == ""
    assert (found.revision, found.id_revision) == (1, 1)
    assert (found.material_id, found.unit, found.locator) == (book.material_id, "page", 2)
    assert found.title == display_title(store.manifest(book.material_id))
    assert (found.start, found.end) == (meta["anchor"]["start"], meta["anchor"]["end"])
    unit = store.unit_text(book.material_id, 2)
    assert found.text == unit[found.start : found.end]
    assert "Semantic memory is general knowledge" in found.text
    # The same geometry the goto drew.
    assert found.rects and [rect.to_list() for rect in found.rects] == meta["anchor"]["rects"]
    assert found.page_label == meta["page_label"] == "102"
    assert found.section is not None and found.section.title == "Semantic memory"
    assert found.continuation is None


def test_a_bare_goto_id_resolves_to_the_page_with_no_range(book) -> None:
    meta = _goto(book.material_id, locator=3).metadata
    assert meta["target_id"] == f"{book.material_id}@1#3"
    found = resolve_anchor(ReadingStore(), meta["target_id"])
    assert found.status == "current" and not found.anchored
    assert (found.locator, found.page_label) == (3, "103")
    assert (found.start, found.end, found.text, found.rects) == (None, None, "", ())
    assert found.section is not None and found.section.title == "Semantic memory"
    # A page its heading opens (only the running head above) is that section's.
    opened = resolve_anchor(ReadingStore(), f"{book.material_id}@1#2")
    assert opened.section is not None and opened.section.title == "Semantic memory"


def test_an_unverified_goto_emits_a_bare_id_that_resolves_to_its_page(book) -> None:
    meta = _goto(
        book.material_id, locator=1, quote="words that appear nowhere in this document"
    ).metadata
    assert not meta["verified"] and meta["target_id"] == f"{book.material_id}@1#1"
    found = resolve_anchor(ReadingStore(), meta["target_id"])
    assert found.status == "current" and not found.anchored and found.locator == 1
    assert found.section is not None and found.section.title == "Episodic memory"


# -- stale ---------------------------------------------------------------------


def test_after_a_pdf_re_extraction_an_old_id_is_stale_and_never_resolved_against_the_new(
    book,
) -> None:
    store = ReadingStore()
    evidence_id = _goto(book.material_id, locator=2, quote=DEFINITION).metadata["target_id"]
    assert store.refresh_document(book.material_id).revision == 2
    # The refresh path keeps no copy of revision 1.
    assert store.revisions(book.material_id) == []

    found = resolve_anchor(store, evidence_id)
    assert found.status == "stale"
    assert (found.revision, found.id_revision) == (2, 1)
    assert found.revision_retained is False and found.same_text_in_current is None
    # Nothing of revision 2 is passed off as the id's passage.
    assert (found.text, found.rects, found.section, found.page_label) == ("", (), None, "")
    assert found.current_id is None
    assert "revision 1" in found.reason and "revision 2" in found.reason
    assert "cannot be checked" in found.reason


def test_a_retained_revision_says_whether_the_same_text_is_still_there(snapshot) -> None:
    store = ReadingStore()
    assert snapshot.revision == 2
    assert [row.revision for row in store.revisions(SNAPSHOT)] == [1]

    unchanged = resolve_anchor(store, f"{SNAPSHOT}@1#1:6-10")
    assert unchanged.status == "stale" and unchanged.revision_retained is True
    assert (unchanged.revision, unchanged.id_revision) == (2, 1)
    assert unchanged.text == "beta" and unchanged.same_text_in_current is True
    assert unchanged.current_id == f"{SNAPSHOT}@2#1:6-10"
    assert "still at this range" in unchanged.reason
    # Followed explicitly, the same range in the current revision is current.
    now = resolve_anchor(store, unchanged.current_id)
    assert now.status == "current" and now.text == "beta"

    changed = resolve_anchor(store, f"{SNAPSHOT}@1#2:6-13")
    assert changed.text == "epsilon"  # revision 1's words, not revision 2's
    assert changed.same_text_in_current is False and changed.current_id is None
    assert "different" in changed.reason

    page = resolve_anchor(store, f"{SNAPSHOT}@1#2")
    assert page.status == "stale" and page.same_text_in_current is False
    assert resolve_anchor(store, f"{SNAPSHOT}@1#1").same_text_in_current is True
    # Out of range for the retained revision.
    assert resolve_anchor(store, f"{SNAPSHOT}@1#3").status == "not_found"
    assert resolve_anchor(store, f"{SNAPSHOT}@1#1:6-99").status == "not_found"


def test_rects_take_the_anchor_fallback_when_the_two_extractions_differ() -> None:
    from deeptutor.reading.evidence import PageChars, range_rects

    # The page's own characters carry one glyph the stored unit does not, so
    # offsets are not shared; the range's words are matched on the page instead.
    page_text = "Xhello world\n"
    boxes = tuple(
        None if char == "\n" else (0.1 + 0.05 * at, 0.2, 0.15 + 0.05 * at, 0.25)
        for at, char in enumerate(page_text)
    )
    page = PageChars(text=page_text, boxes=boxes, lines=tuple(0 for _ in page_text))
    unit = "hello world\n"
    rects = range_rects(page, unit, 6, 11)
    assert len(rects) == 1
    assert rects[0].to_list()[0] == pytest.approx(0.1 + 0.05 * 7)  # "w" on the page
    assert range_rects(None, unit, 6, 11) == ()


# -- not found -----------------------------------------------------------------


def test_ids_that_name_no_passage_are_not_found(book) -> None:
    store = ReadingStore()
    mid = book.material_id
    for evidence_id in (
        "",
        "nonsense",
        "0" * 16 + "@1#1:0-5",  # unknown material
        "NOT-AN-ID@1#1",  # not a material id the store accepts
        f"{mid}@0#1",  # no revision 0
        f"{mid}@2#1",  # newer than the current revision
        f"{mid}@1#0",
        f"{mid}@1#5",  # four pages
        f"{mid}@1#1:5-5",  # empty range
        f"{mid}@1#1:10-5",
        f"{mid}@1#1:0-99999",  # past the page's text
    ):
        found = resolve_anchor(store, evidence_id)
        assert found.status == "not_found", evidence_id
        assert found.reason and found.text == "" and found.rects == ()


# -- the route -----------------------------------------------------------------


def test_the_route_resolves_an_encoded_id(book, client) -> None:
    meta = _goto(book.material_id, locator=2, quote=DEFINITION).metadata
    response = client.get(_url(meta["target_id"]))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "current" and body["evidence_id"] == meta["target_id"]
    assert (body["revision"], body["id_revision"], body["locator"]) == (1, 1, 2)
    assert body["rects"] == meta["anchor"]["rects"]
    assert body["section"]["title"] == "Semantic memory"
    assert body["page_label"] == "102" and body["continuation"] is None

    bare = client.get(_url(f"{book.material_id}@1#3")).json()
    assert bare["anchored"] is False and bare["start"] is None and bare["rects"] == []


def test_the_route_reports_stale_and_not_found(book, client) -> None:
    evidence_id = _goto(book.material_id, locator=2, quote=DEFINITION).metadata["target_id"]
    ReadingStore().refresh_document(book.material_id)
    stale = client.get(_url(evidence_id))
    assert stale.status_code == 200
    assert stale.json()["status"] == "stale" and stale.json()["revision_retained"] is False

    missing = client.get(_url(f"{book.material_id}@2#9"))
    assert missing.status_code == 404 and "out of range" in missing.json()["detail"]
    assert client.get(_url("0" * 16 + "@1#1")).status_code == 404
    assert client.get(_url("nonsense")).status_code == 404


def test_an_unencoded_hash_never_reaches_the_server(book, client) -> None:
    # The client keeps "#2:…" as a URL fragment; the server sees "<id>@1", not an id.
    response = client.get(f"/api/reading/anchors/{book.material_id}@1#2:0-10")
    assert response.status_code == 404
    assert "Not an evidence id" in response.json()["detail"]


def test_access_is_enforced_before_the_material_is_looked_up(book, client, monkeypatch) -> None:
    evidence_id = f"{book.material_id}@1#2"
    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"reading": {"material_ids": ["someone-else"]}},
    )
    denied = client.get(_url(evidence_id))
    assert denied.status_code == 403
    # An unknown material is refused the same way: no probing for what exists.
    assert client.get(_url("0" * 16 + "@1#1")).status_code == 403

    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"reading": {"material_ids": [book.material_id]}},
    )
    assert client.get(_url(evidence_id)).status_code == 200


def test_revision_routes_enforce_learning_material_access(book, client, monkeypatch) -> None:
    # They used to read any material's retained revisions without the check
    # every other material route makes.
    revisions = f"/api/reading/materials/{book.material_id}/revisions"
    unit = f"{revisions}/1/units/1"
    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"reading": {"material_ids": ["someone-else"]}},
    )
    assert client.get(revisions).status_code == 403
    assert client.get(unit).status_code == 403

    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"reading": {"material_ids": [book.material_id]}},
    )
    assert client.get(revisions).status_code == 200
