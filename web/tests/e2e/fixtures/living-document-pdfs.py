"""Write the living-document harness PDFs into a throwaway directory.

    python web/tests/e2e/fixtures/living-document-pdfs.py <out_dir>

``memory_textbook.pdf`` is the 3-page fixture from
``scripts/make_living_document_fixture.py``. ``memory_textbook_revised.pdf`` is
a second, different material for control scenario 3: a different first page
(so its content hash differs), the same pages 2 and 3 (so the scripted quotes
verify in it too).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile

REPO = Path(__file__).resolve().parents[4]


def _fixture_module():
    path = REPO / "scripts" / "make_living_document_fixture.py"
    spec = importlib.util.spec_from_file_location("make_living_document_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write(out: Path, pages: list[tuple[str, str]]) -> None:
    import pymupdf

    doc = pymupdf.open()
    for heading, body in pages:
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 90), heading, fontname="hebo", fontsize=20)
        y = 130.0
        for line in body.splitlines():
            page.insert_text((72, y), line, fontname="helv", fontsize=11)
            y += 16
    doc.save(str(out))
    doc.close()


def main() -> int:
    out_dir = Path(sys.argv[1]).resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if temp_root not in out_dir.parents:
        raise SystemExit(f"refusing to write outside {temp_root}: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    module = _fixture_module()
    missing = module.build(out_dir / "memory_textbook.pdf")
    if missing:
        raise SystemExit(f"fixture text not extractable: {missing}")
    revised = [
        (
            "Chapter 5: Memory Systems Revisited",
            "This revised chapter returns to the systems of memory with new examples.\n"
            "It keeps the definitions of episodic and semantic memory unchanged.\n",
        ),
        *module.PAGES[1:],
    ]
    _write(out_dir / "memory_textbook_revised.pdf", revised)
    print(out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
