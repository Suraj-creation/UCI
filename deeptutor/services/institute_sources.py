"""Source inventories and revision-pinned passages for Institute chapters."""

from __future__ import annotations

import hashlib
import re

from deeptutor.multi_user.learning_access import assert_learning_material
from deeptutor.reading import ReadingCatalogStore, ReadingError, ReadingStore


class InstituteError(ValueError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def reader_state(material_id):
    assert_learning_material(material_id)
    try:
        manifest = ReadingStore().manifest(material_id)
    except ReadingError:
        record = ReadingCatalogStore().get_material(material_id)
        return (record.status.value, 0) if record else ("unavailable", 0)
    return "ready", manifest.revision


def source_status(source):
    if not source["material_id"]:
        assert_learning_material(source["id"])
        return source["status"]
    status, revision = reader_state(source["material_id"])
    if source["revision"] and revision and revision != source["revision"]:
        return "stale"
    return source["status"] if source["status"] == "needs_text" and status == "ready" else status


def index_source(db, source, text):
    if source["material_id"]:
        reader = ReadingStore()
        status, revision = reader_state(source["material_id"])
        if status == "unavailable":
            raise InstituteError("This Reader material could not be found.", 404)
        source.update(status=status, revision=revision)
        if status != "ready":
            return
        outline = [entry.to_dict() for entry in reader.outline(source["material_id"])]
        units = reader.iter_units(source["material_id"])
    else:
        sections = [
            s.strip()
            for s in re.split(r"(?m)(?=^#{1,5}\s+|^(?:Chapter|Unit)\s+\d+\b)", text.strip())
            if s.strip()
        ]
        if not sections:
            raise InstituteError("Attach readable text or an imported Reader material.")
        outline = [
            {"title": section.splitlines()[0].strip("# ")[:150], "locator": n, "level": 1}
            for n, section in enumerate(sections, 1)
        ]
        units = enumerate(sections, 1)
        source.update(status="ready", revision=fingerprint(text))
    source["outline"] = outline
    wrote = False
    for locator, content in units:
        for start in range(0, len(content), 1600):
            passage = content[start : start + 1600]
            if passage.strip():
                db.execute(
                    "INSERT INTO passages(source_id,locator,start,text) VALUES(?,?,?,?)",
                    (source["id"], locator, start, passage),
                )
                wrote = True
    source["indexed"] = wrote
    if not wrote:
        source["status"] = "needs_text"


def outline_for(source):
    chapters = []
    rows = source.get("outline", [])
    top = min((row.get("level", 1) for row in rows), default=1)
    for row in rows:
        title = row["title"][:180]
        if row.get("level", 1) == top or not chapters:
            chapters.append(
                {"title": title, "anchor": str(row["locator"]), "topics": [], "prerequisites": []}
            )
        elif len(chapters[-1]["topics"]) < 100:
            chapters[-1]["topics"].append(title)
    for chapter in chapters:
        if not chapter["topics"]:
            chapter["topics"] = [chapter["title"]]
    return chapters[:250]


def locator_number(anchor):
    match = re.fullmatch(r"(?:p(?:age)?\.?|unit|section)?\s*(\d+)", anchor.strip(), re.I)
    return max(1, int(match[1])) if match else None


def passages_for(db, subject, chapter, query):
    core = next((s for s in subject["materials"] if s["role"] == "core"), None)
    if not core or source_status(core) != "ready" or not core.get("indexed"):
        raise InstituteError("The core passage is unavailable. Check Books Attachments.", 409)
    if chapter.get("core_id") != core["id"] or chapter.get("source_revision") != core["revision"]:
        raise InstituteError("Review and confirm the chapter outline for this core edition.", 409)
    start = locator_number(chapter["anchor"])
    if not start:
        raise InstituteError("Choose a numeric source locator for this chapter.", 409)
    ends = [locator_number(c["anchor"]) for c in subject["chapters"] if c["id"] != chapter["id"]]
    end = min((num for num in ends if num and num > start), default=2**31)
    words = list(dict.fromkeys(re.findall(r"[^\W_]{3,}", query.casefold())))[:20]
    match = " OR ".join('"' + word + '"' for word in words)
    excerpts = []

    def select(source, low, high, required):
        args = (source["id"], low, high)
        sql = (
            "SELECT locator,start,text FROM passages WHERE source_id=? "
            "AND CAST(locator AS INTEGER)>=? AND CAST(locator AS INTEGER)<?"
        )
        row = None
        if match:
            row = db.execute(
                sql + " AND passages MATCH ? ORDER BY bm25(passages) LIMIT 1", (*args, match)
            ).fetchone()
        if row is None and required:
            row = db.execute(sql + " ORDER BY rowid LIMIT 1", args).fetchone()
        if row:
            locator, offset, content = row
            excerpts.append(
                {
                    "source_id": source["id"],
                    "material_id": source["material_id"],
                    "title": source["title"],
                    "anchor": str(locator),
                    "offset": offset,
                    "revision": source["revision"],
                    "quote": content,
                    "role": source["role"],
                    "passage_id": fingerprint(
                        f"{source['id']}:{source['revision']}:{locator}:{offset}"
                    ),
                }
            )

    select(core, start, end, True)
    if not excerpts:
        raise InstituteError("No readable core passage was found at this locator.", 409)
    for source in subject["materials"]:
        if (
            source["role"] == "reference"
            and source.get("indexed")
            and source_status(source) == "ready"
        ):
            select(source, 1, 2**31, False)
    return (
        excerpts[:1]
        + sorted(excerpts[1:], key=lambda item: -sum(w in item["quote"].casefold() for w in words))[
            :3
        ]
    )


def prerequisite_hints(db, chapters, core, sources):
    """Use explicit prerequisites from the same core section or a named syllabus objective."""
    syllabi = [
        s
        for s in sources
        if s["role"] == "syllabus" and s.get("indexed") and source_status(s) == "ready"
    ]
    syllabus_topics = {}
    pattern = re.compile(
        r"(?im)^\s*(?:prerequisites?|prior knowledge)(?:\s+for\s+([^:\n]+))?\s*:\s*([^\n]+)"
    )

    def labels(value):
        return [s.strip().rstrip(".")[:180] for s in re.split(r"[,;]", value) if s.strip()][:50]

    for source in syllabi:
        for (text,) in db.execute(
            "SELECT text FROM passages WHERE source_id=? AND passages MATCH 'prerequisite OR prerequisites OR knowledge'",
            (source["id"],),
        ):
            for target, value in pattern.findall(text):
                if target:
                    syllabus_topics[target.strip().casefold()] = labels(value)
    for chapter in chapters:
        mapping = {
            t: syllabus_topics[t.casefold()]
            for t in chapter["topics"]
            if t.casefold() in syllabus_topics
        }
        for (text,) in db.execute(
            "SELECT text FROM passages WHERE source_id=? AND locator=? AND passages MATCH 'prerequisite OR prerequisites OR knowledge'",
            (core["id"], int(chapter["anchor"])),
        ):
            for target, value in pattern.findall(text):
                if not target:
                    chapter["prerequisites"] = labels(value)
                else:
                    for topic in chapter["topics"]:
                        if topic.casefold() == target.strip().casefold():
                            mapping[topic] = labels(value)
        chapter["topic_prerequisites"] = mapping
