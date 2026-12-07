"""Export permission-filtered chapter history as one structured study document."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import re
from threading import Lock
from typing import Literal

from deeptutor.services.institute import InstituteStore, by_id

ExportFormat = Literal["md", "docx", "pdf", "pptx"]
MEDIA_TYPES = {
    "md": "text/markdown",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pdf": "application/pdf",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


@dataclass
class ChapterDocument:
    title: str
    subject: str
    sections: list[tuple[str, list[str]]]


def chapter_document(store: InstituteStore, sid: str, cid: str) -> ChapterDocument:
    with store.connect() as db:
        subject = store.subject(db, sid)
        chapter = by_id(subject["chapters"], cid)
        session = store.result(subject, store.session(db, sid, cid))["session"]

    sections = []
    references = {}
    topics = {t["id"]: t["title"] for t in chapter["topics"]}
    prerequisites = {p["id"]: p["title"] for t in chapter["topics"] for p in t["prerequisites"]}

    def add(title, record, *paragraphs):
        markers = []
        for citation in record.get("citations", []):
            source = (
                citation.get("source_id"),
                citation["title"],
                citation["anchor"],
                citation.get("offset"),
                citation.get("revision", ""),
            )
            markers.append(str(references.setdefault(source, len(references) + 1)))
        lines = [str(p).strip() for p in paragraphs if p and str(p).strip()]
        if markers:
            lines.append("Sources [" + ", ".join(dict.fromkeys(markers)) + "]")
        if lines:
            sections.append((title, lines))

    related = defaultdict(list)
    for note in session["notes"]:
        label = "My note" if note.get("kind") == "learner" else "Lesson takeaway"
        related[note.get("block_id")].append((label, note, note["text"]))
    for question in session["questions"]:
        label = "Clarification"
        if question["answer"].startswith("The source passage available for your question reads:"):
            label = "Clarification · Saved source excerpt"
        related[question.get("block_id")].append(
            (label, question, question["text"], question["answer"])
        )
    for attempt in session["evidence"]:
        entries = related[attempt.get("block_id")]
        if attempt.get("kind") == "learner_reported":
            entries.append(("My correction", attempt, attempt["text"]))
        else:
            reviewed = attempt.get("accuracy_review") == "model_checked_v1"
            entries.append(
                (
                    "Practice review" if reviewed else "Saved practice result (earlier grading)",
                    attempt,
                    attempt.get("prompt"),
                    f"My answer: {attempt['text']}",
                    attempt.get("reason"),
                )
            )
    check = session.get("pending_check")
    if check:
        related[check.get("block_id")].append(
            ("Practice to try", check, check["prompt"], *check.get("choices", []))
        )

    for block in session["blocks"]:
        if block.get("unavailable"):
            related.pop(block["id"], None)
            continue
        title = (
            prerequisites.get(block.get("prerequisite_id"))
            or topics.get(block["topic_id"])
            or "Lesson"
        )
        saved = block["text"].strip()
        if not block.get("lesson_version") and (
            "Explain the central idea in your own words, then compare it with the passage." in saved
            or any(
                saved == citation.get("quote", "").strip()
                for citation in block.get("citations", [])
            )
        ):
            title += " · Saved source excerpt"
        add(title, block, saved)
        for entry in related.pop(block["id"], []):
            add(*entry)
    # Questions and notes may precede the first lesson in older sessions.
    for entries in related.values():
        for entry in entries:
            add(*entry)
    if references:
        sections.append(
            (
                "Sources",
                [
                    f"[{index}] {title} · Locator {anchor}"
                    + (f" · Offset {offset}" if offset is not None else "")
                    + (f" · Revision {revision}" if revision else "")
                    for (_, title, anchor, offset, revision), index in references.items()
                ],
            )
        )
    if not sections:
        sections.append(
            ("Chapter history", ["No accessible lessons or notes have been recorded yet."])
        )
    return ChapterDocument(chapter["title"], subject["name"], sections)


_MATH_LOCK = Lock()
_MATH = re.compile(
    r"(?<!\\)\$\$(.+?)\$\$|\\\[(.+?)\\\]|\\\((.+?)\\\)|(?<![\\$])\$(?!\s)([^\n$]+?)(?<!\s)\$", re.S
)
_INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _lines(paragraphs):
    """Separate display math so fractions and powers have room in every format."""
    for paragraph in paragraphs:
        paragraph = _INVALID_XML.sub("", paragraph)
        last = 0
        for match in _MATH.finditer(paragraph):
            for line in paragraph[last : match.start()].splitlines():
                if line.strip():
                    yield "text", line.strip()
            yield "math", next(g for g in match.groups() if g is not None).strip()
            last = match.end()
        for line in paragraph[last:].splitlines():
            if line.strip():
                yield "text", line.strip()


def _equation(expression):
    """Typeset locally with bounded image size. Preserve unsupported TeX verbatim."""
    if len(expression) > 1200:
        return None
    try:
        import pymupdf
        import ziamath
    except ImportError:
        return None

    try:
        with _MATH_LOCK:
            # The packaged STIX math font needs no discovery of the host's fonts.
            # MuPDF renders SVG 1.1 paths; SVG 2 glyph reuse would omit letters.
            previous = ziamath.config.svg2
            try:
                ziamath.config.svg2 = False
                formula = ziamath.Latex(expression, size=16)
                width, height = formula.getsize()
                if not (0 < width <= 2200 and 0 < height <= 200):
                    return None
                svg = formula.svg().encode("utf-8")
            finally:
                ziamath.config.svg2 = previous
            with pymupdf.open(stream=svg, filetype="svg") as rendered:
                page = rendered[0]
                image = page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY)
                return image.tobytes("png"), page.rect.width, page.rect.height
    except Exception:
        # The LaTeX parser has separate exceptions for incomplete fractions,
        # unmatched delimiters, and unsupported commands. Keep the original text.
        return None


def _markdown(doc):
    chunks = [f"# {doc.title}", doc.subject]
    for heading, lines in doc.sections:
        chunks.extend([f"## {heading}", *lines])
    return ("\n\n".join(chunks) + "\n").encode("utf-8")


def _pdf(doc, equation_image):
    from pathlib import Path
    from xml.sax.saxutils import escape

    import reportlab
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    out = BytesIO()
    pdf = SimpleDocTemplate(out, pagesize=A4, title=doc.title, leftMargin=48, rightMargin=48)
    styles = getSampleStyleSheet()
    styles["Title"].alignment = TA_LEFT
    fonts = Path(reportlab.__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont("InstituteText", str(fonts / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont("InstituteHeading", str(fonts / "VeraBd.ttf")))
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    for name in ("Normal", "BodyText", "Heading2", "Title"):
        styles[name].fontName = (
            "InstituteHeading" if name in ("Title", "Heading2") else "InstituteText"
        )

    def markup(value):
        value = escape(_INVALID_XML.sub("", value))
        value = re.sub(
            r"[\u2e80-\u9fff\uf900-\ufaff]+", r'<font name="STSong-Light">\g<0></font>', value
        )
        return value

    story = [
        Paragraph(markup(doc.title), styles["Title"]),
        Paragraph(markup(doc.subject), styles["Normal"]),
    ]
    styles["BodyText"].autoLeading = "max"
    for heading, paragraphs in doc.sections:
        story.append(Paragraph(markup(heading), styles["Heading2"]))
        for paragraph in paragraphs:
            parts = []
            images = []
            last = 0
            for match in _MATH.finditer(paragraph):
                parts.append(markup(paragraph[last : match.start()]))
                expression = next(g for g in match.groups() if g is not None).strip()
                equation = equation_image(expression)
                if equation:
                    data, width, height = equation
                    display = match.group(1) is not None or match.group(2) is not None
                    scale = min(1 if display else 0.72, (pdf.width - 16) / width, 120 / height)
                    parts.append(f'<onDraw name="equation" label="{len(images)}"/>')
                    images.append((ImageReader(BytesIO(data)), width * scale, height * scale))
                else:
                    parts.append(markup(expression))
                last = match.end()
            parts.append(markup(paragraph[last:]))
            for line in "".join(parts).splitlines():
                if line.strip():
                    body = Paragraph(line, styles["BodyText"])
                    # Bind the formula image in memory; ReportLab's HTML img tag opens a URL or file.
                    for fragment in body.frags:
                        callback = getattr(fragment, "cbDefn", None)
                        if callback and callback.name == "equation":
                            callback.image, callback.width, callback.height = images[
                                int(callback.label)
                            ]
                            callback.kind = "img"
                            callback.valign = "middle"
                    story.append(body)
    pdf.build(story)
    return out.getvalue()


def _docx(doc, equation_image):
    from docx import Document
    from docx.shared import Pt

    word = Document()
    word.core_properties.title = _INVALID_XML.sub("", doc.title)
    word.add_heading(_INVALID_XML.sub("", doc.title), 0)
    word.add_paragraph(_INVALID_XML.sub("", doc.subject), style="Subtitle")
    for heading, paragraphs in doc.sections:
        word.add_heading(_INVALID_XML.sub("", heading), 1)
        for kind, value in _lines(paragraphs):
            equation = equation_image(value) if kind == "math" else None
            if equation:
                data, width, height = equation
                picture = word.add_picture(
                    BytesIO(data), width=Pt(width * min(1, 420 / width, 120 / height))
                )
                picture._inline.docPr.set("descr", value)
            else:
                word.add_paragraph(value)
    out = BytesIO()
    word.save(out)
    return out.getvalue()


def _pptx(doc, equation_image):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase.pdfmetrics import stringWidth

    slides = Presentation()
    slides.slide_width, slides.slide_height = Pt(960), Pt(540)
    slides.core_properties.title = _INVALID_XML.sub("", doc.title)
    blank = slides.slide_layouts[6]

    def label(slide, value, y, font_size, height, *, bold=False):
        box = slide.shapes.add_textbox(Pt(50), Pt(y), Pt(860), Pt(height))
        frame = box.text_frame
        frame.margin_top = frame.margin_left = frame.margin_bottom = frame.margin_right = 0
        frame.word_wrap = False
        frame.text = _INVALID_XML.sub("", value)
        for paragraph in frame.paragraphs:
            paragraph.font.name = "Arial"
            paragraph.font.size = Pt(font_size)
            paragraph.font.bold = bold
            paragraph.font.color.rgb = RGBColor.from_string("192C38")

    def wrap(value, size):
        for line in simpleSplit(value, "Helvetica", size, 800):
            start = 0
            width = 0
            for index, character in enumerate(line):
                advance = max(
                    size if ord(character) > 255 else 0, stringWidth(character, "Helvetica", size)
                )
                if width + advance > 800:
                    yield line[start:index]
                    start, width = index, 0
                width += advance
            if start < len(line):
                yield line[start:]

    def slide_header(heading):
        slide = slides.slides.add_slide(blank)
        y = 38
        for line in wrap(heading, 27):
            label(slide, line, y, 27, 37, bold=True)
            y += 37
        return slide, y + 12

    cover, top = slide_header(doc.title)
    for line in wrap(doc.subject, 20):
        label(cover, line, top, 20, 30)
        top += 30
    for heading, paragraphs in doc.sections:
        slide, top = slide_header(heading)
        for kind, value in _lines(paragraphs):
            equation = equation_image(value) if kind == "math" else None
            if equation:
                data, width, height = equation
                scale = min(1.25, 800 / width, 140 / height)
                if top + height * scale > 504:
                    slide, top = slide_header(heading)
                picture = slide.shapes.add_picture(
                    BytesIO(data), Pt(50), Pt(top), width=Pt(width * scale)
                )
                picture._element.nvPicPr.cNvPr.set("descr", value)
                top += height * scale + 9
                continue
            for line in wrap(value, 18):
                if top + 27 > 504:
                    slide, top = slide_header(heading)
                label(slide, line, top, 18, 27)
                top += 27
            top += 6
    out = BytesIO()
    slides.save(out)
    return out.getvalue()


def render_chapter(doc: ChapterDocument, fmt: ExportFormat) -> bytes:
    if fmt == "md":
        return _markdown(doc)
    # Equations commonly recur in the prompt, worked solution and notes. Scope the
    # cache to this export so later requests cannot retain another learner's work.
    equation_image = lru_cache(maxsize=128)(_equation)
    return {"pdf": _pdf, "docx": _docx, "pptx": _pptx}[fmt](doc, equation_image)
