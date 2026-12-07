"""Verify the download route through real file readers and the learner's workspace."""

from io import BytesIO
from zipfile import ZipFile

from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pptx import Presentation
from pypdf import PdfReader
import pytest

from deeptutor.api.routers import institute as api
from deeptutor.services.institute import InstituteStore
from deeptutor.services.institute_export import MEDIA_TYPES
from tests.api.test_institute import BASE, chapters, setup, source

FORMULA = r"\frac{v^2}{2a}"


@pytest.fixture
def chapter(tmp_path, monkeypatch):
    store = InstituteStore(tmp_path)
    monkeypatch.setattr(api, "InstituteStore", lambda: store)
    app = FastAPI()
    app.include_router(api.router, prefix=BASE)
    client = TestClient(app)
    sid = setup(client)
    subject = source(client, sid, "Field manual", "# Motion\nPRIVATE-SOURCE-EXCERPT")
    info = chapters(client, sid)[0]
    cid = info["id"]
    topic_id = info["topics"][0]["id"]
    with store.connect(write=True) as db:
        material = subject["materials"][0]
        cite = {
            "title": material["title"],
            "source_id": material["id"],
            "revision": material["revision"],
            "anchor": "12",
            "quote": "PRIVATE-SOURCE-EXCERPT",
        }
        session = store.session(db, sid, cid)
        marker = {"topic_id": topic_id, "block_id": "lesson", "citations": [cite]}
        session.update(
            blocks=[{**marker, "id": "lesson", "text": "Stopping distance\n\\[" + FORMULA + "\\]"}],
            notes=[{**marker, "text": "My margin note", "kind": "learner"}],
            questions=[
                {**marker, "text": "Why square speed?", "answer": "Energy grows quadratically."}
            ],
            evidence=[
                {
                    **marker,
                    "prompt": "Choose the units.",
                    "text": "metres",
                    "kind": "application",
                    "reason": "Correct independent response.",
                }
            ],
            pending_check={
                **marker,
                "prompt": "Next question",
                "key": "PRIVATE-ANSWER-KEY",
                "choices": [],
            },
        )
        store.save_session(db, sid, session)
    return client, store, sid, f"{BASE}/subjects/{sid}/chapters/{cid}/export/"


@pytest.mark.parametrize("fmt", MEDIA_TYPES)
def test_chapter_download_formats(chapter, fmt):
    client, store, sid, url = chapter
    response = client.get(url + fmt)
    assert response.status_code == 200, response.text[:150] if response.status_code != 200 else ""
    assert response.headers["content-type"].split(";")[0] == MEDIA_TYPES[fmt]
    assert f"filename*=UTF-8''Motion.{fmt}" in response.headers["content-disposition"]
    buf = BytesIO(response.content)
    if fmt == "md":
        content = response.text
        assert FORMULA in content
    elif fmt == "docx":
        word = Document(buf)
        content = "\n".join(p.text for p in word.paragraphs)
        assert len(word.inline_shapes) == 1
        assert FORMULA.encode() in ZipFile(buf).read("word/document.xml")
    elif fmt == "pptx":
        slides = Presentation(buf)
        content = "\n".join(
            shape.text for slide in slides.slides for shape in slide.shapes if shape.has_text_frame
        )
        assert len(slides.slides) >= 5
        assert any(p.startswith("ppt/media/") for p in ZipFile(buf).namelist())
        assert all(
            shape.top + shape.height <= slides.slide_height
            for slide in slides.slides
            for shape in slide.shapes
        )
    else:
        pdf = PdfReader(buf)
        content = "\n".join(page.extract_text() for page in pdf.pages)
        assert sum(len(page.images) for page in pdf.pages) >= 1
    for phrase in (
        "Motion",
        "Stopping distance",
        "My margin note",
        "Why square speed?",
        "Energy grows quadratically.",
        "Choose the units.",
        "My answer: metres",
        "Correct independent response.",
        "Next question",
        "Field manual",
        "Locator 12",
    ):
        assert phrase in content
    assert "PRIVATE-SOURCE-EXCERPT" not in content and "PRIVATE-ANSWER-KEY" not in content
    assert store.get(sid)["subject"]["last_chapter_id"] is None


def test_export_rechecks_material_and_workspace_access(chapter, tmp_path, monkeypatch):
    client, _, _, url = chapter

    def deny(material):
        raise PermissionError("Access revoked")

    monkeypatch.setattr("deeptutor.services.institute.assert_learning_material", deny)
    for fmt in MEDIA_TYPES:
        assert client.get(url + fmt).status_code == 403
    monkeypatch.setattr(api, "InstituteStore", lambda: InstituteStore(tmp_path / "other"))
    assert client.get(url + "md").status_code == 404
    assert client.get(url + "exe").status_code == 422


def test_export_filters_deleted_reader_history(chapter, monkeypatch):
    client, store, sid, url = chapter
    with store.connect(write=True) as db:
        subject = store.subject(db, sid)
        subject["materials"][0]["material_id"] = "deleted-reader"
        store.save_subject(db, subject)
    monkeypatch.setattr(
        "deeptutor.services.institute_sources.reader_state", lambda _: ("unavailable", 0)
    )
    response = client.get(url + "md")
    assert response.status_code == 200
    assert "Stopping distance" not in response.text
    assert "Field manual" not in response.text
    assert "My margin note" not in response.text
    assert "Next question" not in response.text


def test_download_keeps_block_notes_together_and_labels_source_excerpts(chapter):
    client, store, sid, url = chapter
    with store.connect(write=True) as db:
        info = store.subject(db, sid)["chapters"][0]
        session = store.session(db, sid, info["id"])
        block = session["blocks"][0]
        session["blocks"].append(
            {
                **block,
                "id": "older-source",
                "text": "A source passage. Explain the central idea in your own words, then compare it with the passage.",
            }
        )
        session["notes"].append(
            {"block_id": "older-source", "text": "Second margin note", "kind": "learner"}
        )
        block["citations"][0]["offset"] = 17
        store.save_session(db, sid, session)
    content = client.get(url + "md").text
    assert (
        content.index("My margin note")
        < content.index("Why square speed?")
        < content.index("Saved source excerpt")
    )
    assert content.index("Saved source excerpt") < content.index("Second margin note")
    assert "Saved practice result (earlier grading)" in content
    assert "Locator 12 · Offset 17 · Revision" in content
