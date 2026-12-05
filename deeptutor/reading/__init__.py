"""Immersive reading engine — materials, locators, annotations, export.

A *material* is a file the user reads: it is cut once into **units** and stored
per-unit, so every later operation addresses it by **locator** (a 1-indexed unit
number that means page / chapter / slide / section depending on the format).
That one abstraction is what lets a model cite "page 12" and the reader scroll
to page 12 without either side knowing the file is a PDF.

Layering, bottom-up — each layer depends only on the ones above it in this list:

* :mod:`.models` — dataclasses and errors. No I/O, no imports from siblings.
* :mod:`.extract` — file → units. The only module that knows about formats.
* :mod:`.structure` — what a passage is (statement, heading, worked example,
  contents …) and which section holds it; derived data persisted per revision.
* :mod:`.search` — pure locator-addressed matching over ``(locator, text)``,
  ranked by passage kind.
* :mod:`.store` — durable per-material layout, atomic writes, annotations.
* :mod:`.service` — the composition callers use (read / search / outline /
  quote verification).
* :mod:`.export` — the annotated artefacts a user can take away.

Nothing here imports the chat loop, the tool registry or FastAPI, so the engine
is testable on its own and the capability that drives it
(:mod:`deeptutor.capabilities.reading`) stays a thin shell.
"""

from __future__ import annotations

from deeptutor.reading.catalog_models import (
    IngestionStatus,
    MaterialRecord,
    ReadingSessionRecord,
    SourceKind,
    WorkspaceRecord,
    WorkspaceTab,
)
from deeptutor.reading.catalog_store import ReadingCatalogStore
from deeptutor.reading.epub_bilingual import (
    create_epub_pairing,
    delete_epub_pairing,
    list_epub_pairings,
    recommend_epub_candidates,
)
from deeptutor.reading.export import ExportFormat, ExportResult, export_material
from deeptutor.reading.extract import Extraction, extract_material
from deeptutor.reading.models import (
    ANNOTATION_COLORS,
    Annotation,
    AnnotationKind,
    MaterialManifest,
    MaterialNotFound,
    OutlineEntry,
    ReadingBookmark,
    ReadingError,
    ReadingPosition,
    ReadingUpgradeConflict,
    Rect,
    RenderMode,
    SearchHit,
    TextPositionSelector,
    TextQuoteSelector,
    TextSelector,
    UnitKind,
    UnitReference,
)
from deeptutor.reading.page_labels import LabelRun, PageLabels
from deeptutor.reading.search import SearchResult, search_units
from deeptutor.reading.service import (
    PrintedPage,
    QuoteCheck,
    RenderedUnits,
    display_title,
    locator_phrase,
    material_summary,
    outline_for,
    page_labels,
    parse_locators,
    render_outline,
    render_units,
    resolve_printed_page,
    search_material,
    text_extractable,
    unit_timestamps,
    verify_quote,
)
from deeptutor.reading.store import ReadingStore, content_hash
from deeptutor.reading.structure import (
    KIND_LABELS,
    SectionSpan,
    contents_pages,
    passage_kind,
    section_of,
    sections_between,
)

__all__ = [
    "ANNOTATION_COLORS",
    "KIND_LABELS",
    "Annotation",
    "AnnotationKind",
    "ExportFormat",
    "ExportResult",
    "Extraction",
    "IngestionStatus",
    "LabelRun",
    "MaterialRecord",
    "MaterialManifest",
    "MaterialNotFound",
    "OutlineEntry",
    "PageLabels",
    "PrintedPage",
    "QuoteCheck",
    "ReadingError",
    "ReadingCatalogStore",
    "ReadingBookmark",
    "ReadingPosition",
    "ReadingSessionRecord",
    "ReadingUpgradeConflict",
    "ReadingStore",
    "Rect",
    "RenderedUnits",
    "SearchHit",
    "SearchResult",
    "SectionSpan",
    "SourceKind",
    "RenderMode",
    "TextPositionSelector",
    "TextQuoteSelector",
    "TextSelector",
    "UnitKind",
    "UnitReference",
    "WorkspaceRecord",
    "WorkspaceTab",
    "content_hash",
    "contents_pages",
    "create_epub_pairing",
    "delete_epub_pairing",
    "display_title",
    "export_material",
    "extract_material",
    "list_epub_pairings",
    "locator_phrase",
    "material_summary",
    "outline_for",
    "page_labels",
    "parse_locators",
    "passage_kind",
    "render_outline",
    "resolve_printed_page",
    "recommend_epub_candidates",
    "render_units",
    "unit_timestamps",
    "search_material",
    "search_units",
    "section_of",
    "sections_between",
    "text_extractable",
    "verify_quote",
]
