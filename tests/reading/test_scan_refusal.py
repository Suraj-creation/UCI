"""Image-only PDFs (scans) are refused at ingest (milestone 2, owner decision 2; criterion 14).

The empty-text check used to run after the PDF extractor appended its
``[图片 N: …]`` image markers, so a scan with images read as "pages of
markers" and passed as text. The pages' own text is judged now, before the
markers. A chat turn on a session holding a scan stays unbound and does not
error.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
import random

import pytest

from deeptutor.reading import ReadingError, ReadingStore
from deeptutor.reading import attachments as att
from deeptutor.reading.extract import extract_material
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService
from deeptutor.services.storage import get_attachment_store

pymupdf = pytest.importorskip("pymupdf")

REFUSAL = "no readable text could be extracted"


def _noise_png(seed: int, size: tuple[int, int] = (160, 120)) -> bytes:
    width, height = size
    rng = random.Random(seed)
    samples = bytes(rng.randrange(256) for _ in range(width * height * 3))
    return pymupdf.Pixmap(pymupdf.csRGB, width, height, samples, False).tobytes("png")


def _scan_pdf(path: Path, pages: int = 2) -> Path:
    doc = pymupdf.open()
    for index in range(pages):
        page = doc.new_page(width=612, height=792)
        page.insert_image(pymupdf.Rect(72, 72, 540, 720), stream=_noise_png(index))
    doc.save(str(path))
    doc.close()
    return path


@pytest.fixture
def home(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield tmp_path
    PathService.reset_instance()


def test_an_image_only_pdf_is_refused_before_markers_are_appended(tmp_path) -> None:
    with pytest.raises(ReadingError, match=REFUSAL) as refused:
        extract_material(_scan_pdf(tmp_path / "scan.pdf"))
    assert "A scanned document needs OCR" in str(refused.value)
    assert str(refused.value).startswith("scan.pdf: ")


def test_a_pdf_with_text_keeps_its_image_markers(tmp_path) -> None:
    path = tmp_path / "figure.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 60), "A page of prose above a figure. " * 4)
    page.insert_image(pymupdf.Rect(72, 100, 300, 300), stream=_noise_png(9))
    doc.save(str(path))
    doc.close()
    extraction = extract_material(path)
    assert extraction.units[0].startswith("A page of prose")
    assert "[图片" in extraction.units[0] and extraction.media


def test_ingesting_a_scan_raises_the_same_error(home) -> None:
    with pytest.raises(ReadingError, match=REFUSAL):
        ReadingStore().ingest(_scan_pdf(home / "scan.pdf"))
    assert ReadingStore().list_materials() == []


def test_a_chat_session_holding_a_scan_stays_unbound(home, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    data = _scan_pdf(home / "upload.pdf").read_bytes()
    asyncio.run(
        get_attachment_store().put(
            session_id="s1", attachment_id="a1", filename="scan.pdf", data=data
        )
    )
    # Never raises: the turn goes on without the reading tools.
    assert asyncio.run(att.bind_session_pdf("s1")) == ""
    with pytest.raises(ReadingError, match=REFUSAL):
        asyncio.run(att.ingest_chat_attachment("s1", "a1"))
