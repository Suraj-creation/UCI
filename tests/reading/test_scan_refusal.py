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

from deeptutor.reading import ReadingError, ReadingStore, text_extractable
from deeptutor.reading import attachments as att
from deeptutor.reading.extract import extract_material
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService
from deeptutor.services.storage import get_attachment_store
from deeptutor.utils.document_images import strip_markers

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


# -- scans ingested before the refusal (legacy) ------------------------------
#
# Ingest is content-hashed, so a scan stored before the refusal existed keeps
# coming back from ingest as pages of image markers. It is detected, never
# deleted or re-extracted: chat does not bind it, the reading tools say there
# is no text, and the material detail carries ``text_extractable: false``.


def _legacy_extract(path, *, data=None):
    """Extraction as it was before scans were refused: markers appended, then judged."""
    from deeptutor.reading.extract import Extraction, _pdf_pages_with_image_markers

    del data
    source = Path(path)
    with pymupdf.open(source) as doc:
        units = tuple((page.get_text() or "") for page in doc)
    units, media = _pdf_pages_with_image_markers(units, source)
    return Extraction(
        units=units,
        unit="page",
        extractor="pymupdf",
        has_raw_view=True,
        render_mode="pdf",
        media=media,
    )


def _ingest_legacy(monkeypatch, path: Path):
    from deeptutor.reading import store as store_module

    with monkeypatch.context() as patch:
        patch.setattr(store_module, "extract_material", _legacy_extract)
        return ReadingStore().ingest(path)


def _pdf_with_text(path: Path) -> Path:
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 60), "A page of prose above a figure. " * 4)
    page.insert_image(pymupdf.Rect(72, 100, 300, 300), stream=_noise_png(9))
    doc.save(str(path))
    doc.close()
    return path


def _mixed_pdf(path: Path) -> Path:
    """Text on page 1; only a picture on page 2."""
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 72), "Episodic memory is the memory of personal events.")
    page = doc.new_page(width=612, height=792)
    page.insert_image(pymupdf.Rect(72, 72, 540, 720), stream=_noise_png(5))
    doc.save(str(path))
    doc.close()
    return path


@pytest.fixture
def legacy(home, monkeypatch):
    """A scan stored the old way, and the bytes it came from."""
    path = _scan_pdf(home / "legacy-scan.pdf")
    manifest = _ingest_legacy(monkeypatch, path)
    units = [text for _, text in ReadingStore().iter_units(manifest.material_id)]
    # The fixture is what a legacy scan is: marker-only pages that pass as text.
    assert manifest.char_count > 0 and len(units) == 2
    assert all("[图片" in unit for unit in units)
    assert not any(strip_markers(unit).strip() for unit in units)
    return manifest, path.read_bytes()


def _flag_on(monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})


def _put(session_id: str, attachment_id: str, filename: str, data: bytes) -> None:
    asyncio.run(
        get_attachment_store().put(
            session_id=session_id, attachment_id=attachment_id, filename=filename, data=data
        )
    )


def test_a_legacy_scan_still_ingests_and_is_detected_as_image_only(legacy, home) -> None:
    manifest, _ = legacy
    store = ReadingStore()
    # Content-hashed: the real ingest returns what is stored, without the refusal.
    again = store.ingest(home / "legacy-scan.pdf")
    assert again.material_id == manifest.material_id
    assert text_extractable(store, manifest.material_id) is False
    # Re-extraction meets the new refusal and leaves the stored scan as it was:
    # deleting the material is the only way to be rid of it.
    with pytest.raises(ReadingError, match=REFUSAL):
        store.refresh_document(manifest.material_id)
    assert store.manifest(manifest.material_id).revision == manifest.revision


def test_a_chat_session_holding_a_legacy_scan_stays_unbound(legacy, monkeypatch) -> None:
    manifest, data = legacy
    _flag_on(monkeypatch)
    _put("s1", "a1", "scan.pdf", data)
    # Never raises, and nothing is bound: the same outcome as a new scan.
    assert asyncio.run(att.bind_session_pdf("s1")) == ""
    with pytest.raises(ReadingError, match=REFUSAL) as refused:
        asyncio.run(att.latest_pdf_material("s1"))
    assert str(refused.value).startswith("scan.pdf: ")
    # Detected, not deleted or re-extracted.
    store = ReadingStore()
    stored = store.manifest(manifest.material_id)
    assert (stored.revision, stored.char_count) == (manifest.revision, manifest.char_count)
    assert all("[图片" in text for _, text in store.iter_units(manifest.material_id))


def test_a_legacy_scan_keeps_its_attachment_in_the_inventory(legacy) -> None:
    manifest, data = legacy
    _put("s1", "a1", "scan.pdf", data)
    # Its markers count as characters, but the attachment parser's text is
    # all the model has, so the attachment stays.
    assert asyncio.run(att.material_attachment_ids("s1", manifest.material_id)) == set()


@pytest.mark.asyncio
async def test_reading_tools_say_a_legacy_scan_has_no_text(legacy) -> None:
    from deeptutor.capabilities.reading._tool_base import (
        BINDING_KWARG,
        MATERIAL_KWARG,
        READ_LOCATORS_KEY,
    )
    from deeptutor.capabilities.reading.tools import ReadMaterialTool, SearchMaterialTool

    manifest, _ = legacy
    binding: dict = {"material_id": manifest.material_id}
    search = await SearchMaterialTool().execute(
        **{MATERIAL_KWARG: manifest.material_id, BINDING_KWARG: binding, "query": "image"}
    )
    read = await ReadMaterialTool().execute(
        **{MATERIAL_KWARG: manifest.material_id, BINDING_KWARG: binding, "locators": "1"}
    )
    for result in (search, read):
        assert "no extractable text" in result.content
        assert "image-only scan" in result.content
        assert "OCR is not supported" in result.content
        assert "nothing in it can be searched, read or quoted" in result.content
        # Not a miss, and no marker text passed off as the page.
        assert "No match" not in result.content and "[图片" not in result.content
        assert result.metadata["text_extractable"] is False
        assert not result.sources
    assert "locators" not in read.metadata
    assert not binding.get(READ_LOCATORS_KEY)  # nothing was read


def test_material_detail_flags_a_legacy_scan(legacy, home) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from deeptutor.api.routers import reading as reading_router

    manifest, _ = legacy
    normal = ReadingStore().ingest(_pdf_with_text(home / "prose.pdf"))
    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    with TestClient(app) as client:
        scan = client.get(f"/api/reading/materials/{manifest.material_id}")
        prose = client.get(f"/api/reading/materials/{normal.material_id}")
    assert scan.status_code == 200 and prose.status_code == 200
    assert scan.json()["text_extractable"] is False
    assert prose.json()["text_extractable"] is True


def test_a_pdf_with_text_on_some_pages_is_not_image_only(home, monkeypatch) -> None:
    from deeptutor.capabilities.reading._tool_base import MATERIAL_KWARG
    from deeptutor.capabilities.reading.tools import SearchMaterialTool

    path = _mixed_pdf(home / "mixed.pdf")
    manifest = ReadingStore().ingest(path)
    units = [text for _, text in ReadingStore().iter_units(manifest.material_id)]
    assert not strip_markers(units[1]).strip() and "[图片" in units[1]
    assert text_extractable(ReadingStore(), manifest.material_id) is True
    hit = asyncio.run(
        SearchMaterialTool().execute(
            **{MATERIAL_KWARG: manifest.material_id, "query": "episodic memory"}
        )
    )
    assert "page 1" in hit.content and "text_extractable" not in hit.metadata
    _flag_on(monkeypatch)
    _put("s1", "a1", "mixed.pdf", path.read_bytes())
    assert asyncio.run(att.bind_session_pdf("s1")) == manifest.material_id


def test_text_extractable_is_persisted_with_the_derived_structure(legacy, monkeypatch) -> None:
    import json

    from deeptutor.reading import structure

    manifest, _ = legacy
    store = ReadingStore()
    assert text_extractable(store, manifest.material_id) is False
    files = list(store.derived_dir(manifest.material_id).glob("structure-r*.json"))
    assert len(files) == 1
    data = json.loads(files[0].read_text(encoding="utf-8"))
    assert data["text_extractable"] is False and data["labels"] is not None

    # Read back after a restart, not computed again.
    structure.clear_cache()

    def recomputed(_units):
        raise AssertionError("text_extractable must be read from disk")

    with monkeypatch.context() as patch:
        patch.setattr(structure, "has_text", recomputed)
        assert text_extractable(store, manifest.material_id) is False

    # A file written before the field existed still serves its labels and
    # contents without reading a page; the flag is computed when asked for,
    # keeping the file's labels.
    del data["text_extractable"]
    data["labels"], data["contents"] = [[1, 2, 10]], [2]
    files[0].write_text(json.dumps(data), encoding="utf-8")
    structure.clear_cache()

    def unread(*_args):
        raise AssertionError("labels must not wait on text_extractable")

    with monkeypatch.context() as patch:
        patch.setattr(structure, "_units", unread)
        assert structure.labels(store, manifest.material_id).label(2) == "12"
        assert structure.contents_pages(store, manifest.material_id) == frozenset({2})
    assert text_extractable(store, manifest.material_id) is False
    again = json.loads(files[0].read_text(encoding="utf-8"))
    assert again["text_extractable"] is False and again["labels"] == [[1, 2, 10]]
