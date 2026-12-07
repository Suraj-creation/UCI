"""Source inventories and revision-pinned passages for Institute chapters."""

from __future__ import annotations

import hashlib
from itertools import groupby
import re
from typing import NamedTuple

from deeptutor.multi_user.learning_access import assert_learning_material
from deeptutor.reading import ReadingCatalogStore, ReadingError, ReadingStore
from deeptutor.reading import outline_for as reader_outline

_CHAPTER = re.compile(r"^(?:chapter|unit)\s*[-–.:]?\s*(?:\d+|[ivxlcdm]+)\b", re.I)
_SUPPLEMENT = re.compile(
    r"^(?:(?:table of )?contents$|(?:subject )?index$|preface\b|foreword\b|acknowledg[e]?ments$"
    r"|(?:some )?useful formula[e]?s?$|(?:unsolved |solved |sample )?question papers?\b"
    r"|(?:answers? to )?objective type questions?\b|answers?(?:$| to exercises?\b)"
    r"|exercises?(?:$|\s+\d)|review questions?\b)",
    re.I,
)
_NUMBER = re.compile(r"^\d+(?:\.\d+)*[.)]?\s+")
_INTRO = re.compile(r"^(?:introduction|overview)$", re.I)
_END = 2**31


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
            {
                "title": section.splitlines()[0].strip("# ")[:150],
                "locator": n,
                "level": max(1, len(section) - len(section.lstrip("#"))),
            }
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


def chapter_sections(source):
    """Yield a chapter heading and its publisher-ordered instructional sections."""
    rows = source.get("outline", [])
    top = min(
        (row.get("level", 1) for row in rows if _CHAPTER.match(row["title"])),
        default=min((row.get("level", 1) for row in rows), default=1),
    )
    heading, sections = None, []
    skip_depth = None
    for row in rows:
        level = row.get("level", 1)
        title = row["title"].strip()
        if level <= top:
            if heading:
                yield heading, sections, int(row["locator"])
            heading, sections, skip_depth = None, [], None
        if skip_depth is not None and level > skip_depth:
            continue
        skip_depth = None
        if _SUPPLEMENT.match(_NUMBER.sub("", title)):
            skip_depth = level
            continue
        if level == top and title:
            heading = row
        elif heading and title:
            if (
                sections
                and sections[-1]["locator"] == row["locator"]
                and _INTRO.fullmatch(_NUMBER.sub("", sections[-1]["title"].strip()))
            ):
                sections.pop()
            sections.append(row)
    if heading:
        yield heading, sections, _END


def outline_for(source):
    result = []
    for heading, sections, _ in chapter_sections(source):
        topics = [s["title"].strip()[:180] for s in sections]
        title = heading["title"].strip()[:180]
        result.append(
            {
                "title": title,
                "anchor": str(heading["locator"]),
                "topics": list(dict.fromkeys(topics))[:100] or [title],
                "prerequisites": [],
            }
        )
        if len(result) == 250:
            break
    return result


def refresh_outline(db, source):
    """Recover structure for already indexed books without changing their passage IDs."""
    changed = False
    if source["material_id"] and all(row.get("synthesised") for row in source.get("outline", [])):
        entries = reader_outline(ReadingStore(), source["material_id"])
        rows = [entry.to_dict() for entry in entries]
        if rows != source.get("outline", []):
            source["outline"] = rows
            changed = True
    elif not source["material_id"]:
        by_page = {entry["locator"]: entry for entry in source.get("outline", [])}
        for locator, opening in db.execute(
            "SELECT locator, substr(text,1,6) FROM passages WHERE source_id=? AND start=0",
            (source["id"],),
        ):
            depth = re.match(r"^(#{1,5})\s", opening)
            if locator in by_page and depth and by_page[locator]["level"] != len(depth[1]):
                by_page[locator]["level"] = len(depth[1])
                changed = True
    return changed


def locator_number(anchor):
    match = re.fullmatch(r"(?:p(?:age)?\.?|unit|section)?\s*(\d+)", anchor.strip(), re.I)
    return max(1, int(match[1])) if match else None


def _heading_position(content, title):
    words = re.findall(r"[^\W_]+", _NUMBER.sub("", title))
    if words:
        number = _NUMBER.match(title)
        prefix = re.escape(number[0].strip()) + r"\s+" if number else r"#{1,5}\s*"
        pattern = (
            r"(?im)^[ \t]*(?:"
            + prefix
            + r")?"
            + r"[\W_]+".join(re.escape(word) for word in words)
            + r"\b"
        )
        found = re.search(pattern, content)
        if found:
            return found.start()
    return None


def _opening(db, source_id, page, title, next_title=None):
    rows = db.execute(
        "SELECT text FROM passages WHERE source_id=? AND locator=? ORDER BY start",
        (source_id, page),
    )
    content = "".join(row[0] for row in rows)
    start = _heading_position(content, title) or 0
    stop = _heading_position(content, next_title) if next_title else None
    return start, content[start : stop if stop and stop > start else None]


class _SectionRange(NamedTuple):
    start: int
    stop: int
    title: str
    following_on_page: str | None
    children: tuple


def _chapter_ranges(core, chapters, chapter, stop=_END):
    start = locator_number(chapter["anchor"])
    if not start:
        return None, None, {}
    ends = [
        locator_number(c["anchor"])
        for c in chapters
        if c["id"] != chapter["id"]
        and c.get("core_id") == core["id"]
        and c.get("source_revision") == core["revision"]
    ]
    end = min((n for n in ends if n and start < n < stop), default=stop)
    ranges = {}
    for heading, sections, next_chapter in chapter_sections(core):
        if int(heading["locator"]) > start:
            end = min(end, int(heading["locator"]))
            break
        if not int(heading["locator"]) <= start < next_chapter:
            continue
        end = min(end, next_chapter)
        inventory = core["outline"]
        following, children, stack = {}, {}, []
        for entry in inventory:
            level = entry.get("level", 1)
            supplement = _SUPPLEMENT.match(_NUMBER.sub("", entry["title"].strip()))
            while stack and (supplement or stack[-1].get("level", 1) >= level):
                following[id(stack.pop())] = entry
            if not supplement:
                if stack:
                    children.setdefault(id(stack[-1]), []).append(entry)
                stack.append(entry)
        for row in sections:
            page = int(row["locator"])
            if start <= page < end:
                # Exercise and answer-key bookmarks can also end an instructional section.
                after = following.get(id(row))
                next_page = int(after["locator"]) if after else end
                title = row["title"].strip()[:180]
                ranges.setdefault(
                    title.casefold(),
                    _SectionRange(
                        page,
                        min(end, max(page + 1, next_page)),
                        row["title"],
                        after["title"] if after and next_page == page else None,
                        tuple(children.get(id(row), ())),
                    ),
                )
        break
    return start, end, ranges


_SUBHEADING = re.compile(r"^[ \t]*(\d+(?:\.\d+)+)\.?[ \t]+([A-Z][^\n]{2,100})$")
_CASE = re.compile(
    r"^(?P<prefix>[^\w]{0,45}|Case\s+(?:\d+|[IVX]+)\s*[.:-]?\s*)"
    r"(?P<condition>When\s+[^,;\n]{3,76})(?:,\s*then\b|$)",
    re.I,
)
_CONCEPT_LIMIT = 8


def _add_concept(topic, title, locator, evidence):
    concepts = topic.get("concepts", [])
    title = re.sub(r"\s+[^\w()]+$", "", " ".join(title.split())).rstrip(" :;,.")
    if not 3 <= len(title) <= 120 or any(ord(c) < 32 for c in title):
        return
    key = _NUMBER.sub("", title).casefold()
    if key == _NUMBER.sub("", topic["title"]).casefold() or any(
        _NUMBER.sub("", c["title"]).casefold() == key for c in concepts
    ):
        return
    if len(concepts) < _CONCEPT_LIMIT:
        topic.setdefault("concepts", []).append(
            {"title": title, "locator": locator, "evidence": evidence}
        )


def _extract_concepts(topic, span, locator, content):
    if locator == span.start:
        start = _heading_position(content, span.title) or 0
        stop = (
            _heading_position(content, span.following_on_page) if span.following_on_page else None
        )
        if span.following_on_page and (stop is None or stop <= start):
            return
        content = content[start:stop]
    number = _NUMBER.match(span.title)
    for line in content.split("\n"):
        heading = _SUBHEADING.match(line)
        if heading and (not number or heading[1].startswith(number[0].strip().rstrip(".)") + ".")):
            # Numbered prose exercises and equations are not subheadings.
            if not re.match(r"(?:Find|Show|Prove|Calculate|Evaluate)\b", heading[2], re.I):
                _add_concept(topic, heading[2], locator, heading[0].strip())
        else:
            case = _CASE.match(line)
            if case and (case["prefix"].strip() or re.search(r"\bthen\b", line, re.I)):
                # A condition can remain readable after the PDF loses its printed case marker.
                if "=" in case["condition"] or len(case["condition"].split()) <= 8:
                    _add_concept(topic, case["condition"], locator, case["condition"])
        if len(topic.get("concepts", [])) == _CONCEPT_LIMIT:
            break


def set_topic_locations(db, core, chapters):
    if not core or not core.get("indexed"):
        return
    last_page = db.execute(
        "SELECT MAX(CAST(locator AS INTEGER)) FROM passages WHERE source_id=?", (core["id"],)
    ).fetchone()[0]
    targets = []
    for chapter in chapters:
        if (chapter.get("core_id"), chapter.get("source_revision")) != (
            core["id"],
            core["revision"],
        ):
            continue
        _, _, ranges = _chapter_ranges(core, chapters, chapter, (last_page or 0) + 1)
        for topic in chapter["topics"]:
            topic.pop("concepts", None)
            span = ranges.get(topic["title"].casefold())
            if span:
                topic.update(source_start=span.start, source_end=span.stop - 1)
                for child in span.children:
                    if span.start <= child["locator"] < span.stop:
                        _add_concept(topic, child["title"], child["locator"], child["title"])
                targets.append((span, topic))
            else:
                topic.pop("source_start", None)
                topic.pop("source_end", None)
    if not targets:
        return
    targets.sort(key=lambda item: item[0].start, reverse=True)
    active = []
    # Reassemble each page once to recover headings that straddle indexed passage boundaries.
    chunks = db.execute(
        "SELECT locator,text FROM passages WHERE source_id=? ORDER BY CAST(locator AS INTEGER),start",
        (core["id"],),
    )
    for locator, rows in groupby(chunks, key=lambda row: row[0]):
        while targets and targets[-1][0].start <= locator:
            active.append(targets.pop())
        active = [
            (span, t)
            for span, t in active
            if locator < span.stop and len(t.get("concepts", [])) < _CONCEPT_LIMIT
        ]
        if active:
            content = "".join(row[1] for row in rows)
            for span, topic in active:
                _extract_concepts(topic, span, locator, content)


def passages_for(
    db, subject, chapter, query, *, topic_title=None, preferred_locator=None, preferred_title=""
):
    core = next((s for s in subject["materials"] if s["role"] == "core"), None)
    if not core or source_status(core) != "ready" or not core.get("indexed"):
        raise InstituteError("The core passage is unavailable. Check Books Attachments.", 409)
    if chapter.get("core_id") != core["id"] or chapter.get("source_revision") != core["revision"]:
        raise InstituteError("Review and confirm the chapter outline for this core edition.", 409)
    start, end, ranges = _chapter_ranges(core, subject["chapters"], chapter)
    if not start:
        raise InstituteError("Choose a numeric source locator for this chapter.", 409)
    section = ranges.get((topic_title or query).strip().casefold())
    if section:
        start, end = section.start, section.stop
    stop_words = {"the", "its", "and", "for", "from", "with", "that", "what", "how", "why", "this"}
    words = list(
        dict.fromkeys(w for w in re.findall(r"[^\W_]{3,}", query.casefold()) if w not in stop_words)
    )[:20]
    match = " OR ".join('"' + word + '"' for word in words)
    excerpts = []
    focus_page = locator_number(str(preferred_locator or ""))

    def select(source, low, high, required):
        args = (source["id"], low, high)
        sql = (
            "SELECT locator,start,text FROM passages WHERE source_id=? "
            "AND CAST(locator AS INTEGER)>=? AND CAST(locator AS INTEGER)<?"
        )
        rows = []
        if required and focus_page is not None and low <= focus_page < high:
            following = section.following_on_page if section and focus_page == low else None
            offset, focus = _opening(db, source["id"], focus_page, preferred_title, following)
            if focus.strip():
                rows.append((focus_page, offset, focus[:1600]))
        if required and section:
            # Keep the opening definition alongside lexical hits (often worked examples).
            offset, opening = _opening(
                db, source["id"], low, section.title, section.following_on_page
            )
            if opening.strip() and not any(r[0] == low and r[1] == offset for r in rows):
                rows.append((low, offset, opening[:1600]))
                if low == locator_number(chapter["anchor"]) and offset > 100:
                    # The chapter introduction may precede its first section on the same page.
                    _, intro = _opening(db, source["id"], low, "", section.title)
                    rows.append((low, 0, intro[:1600]))
        if match:
            hits = db.execute(
                sql + " AND passages MATCH ? ORDER BY bm25(passages), rowid LIMIT ?",
                (*args, match, 6 if required else 1),
            ).fetchall()
            openings = tuple(rows)
            for hit in hits:
                locator, offset, content = hit
                if required and any(
                    locator == page and offset < excerpt_start + len(excerpt)
                    for page, excerpt_start, excerpt in openings
                ):
                    continue
                if rows and required and section and locator == low and section.following_on_page:
                    # The opening is clipped to its heading even on a shared page.
                    continue
                rows.append((locator, offset, content))
        if not rows and required:
            rows = db.execute(sql + " ORDER BY rowid LIMIT 1", args).fetchall()
        for row in rows[:3]:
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
    core_count = len(excerpts)
    for source in subject["materials"]:
        if (
            source["role"] == "reference"
            and source.get("indexed")
            and source_status(source) == "ready"
        ):
            select(source, 1, _END, False)
    return (
        excerpts[:core_count]
        + sorted(
            excerpts[core_count:],
            key=lambda item: -sum(w in item["quote"].casefold() for w in words),
        )[:3]
    )


def _suggest_skills(title, opening, earlier):
    """Look for earlier concepts used in this section and methods its author names."""
    target = _NUMBER.sub("", title).casefold()
    prose = " ".join(opening.split()).casefold()
    skills = []
    for heading in reversed(earlier):
        label = _NUMBER.sub("", heading)
        # Allow a plural when the earlier heading names a singular concept.
        if (
            len(label) >= 5
            and not _INTRO.fullmatch(label)
            and re.search(
                r"\b" + re.escape(label.casefold().rstrip("s")) + r"s?\b",
                target + " " + prose,
            )
            and label.casefold() != target
        ):
            skills.append(heading)
    # Both the current objective and its source text must support a subject-specific hint.
    for objective, cue, skill in (
        (r"derivative", r"first[- ]order derivative", "First order derivative"),
        (
            r"partial|differential",
            r"ordinary (?:derivative|differential coefficient)",
            "Ordinary derivative",
        ),
        (r"homogeneous function", r"polynomial", "Polynomials"),
        (
            r"function of two variables|partial differentiation",
            r"independent variables?",
            "Independent variables",
        ),
        (r"taylor|total differential|euler", r"partial derivatives?|∂", "Partial derivatives"),
        (r"curves?|tracing", r"x[- ]axis|y[- ]axis|coordinate axes", "Coordinate axes"),
        (r"curves?|tracing", r"first and second derivatives", "First and second derivatives"),
        (r"parametric curves?", r"cartesian equation", "Cartesian equations"),
        (
            r"theorem|proof|formula|induction",
            r"\bby (?:mathematical )?induction\b",
            "Mathematical induction",
        ),
        (r"derivative|differentiation", r"\b(?:by|using) (?:the )?product rule\b", "Product rule"),
        (r"derivative|differentiation", r"\b(?:by|using) (?:the )?chain rule\b", "Chain rule"),
    ):
        if (
            skill.casefold() not in target
            and re.search(objective, target)
            and re.search(cue, prose)
        ):
            skills.append(skill)
    return list(dict.fromkeys(skills))[:3]


def prerequisite_hints(db, chapters, core, sources):
    """Prefer explicit declarations, otherwise propose skills evidenced in the section."""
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
    groups = {
        (heading["title"].strip()[:180], str(heading["locator"])): (sections, end)
        for heading, sections, end in chapter_sections(core)
    }
    pages = {int(s["locator"]) for sections, _ in groups.values() for s in sections}
    openings = {}
    for locator, text in db.execute(
        "SELECT locator, text FROM passages WHERE source_id=? AND start < 6400 ORDER BY rowid",
        (core["id"],),
    ):
        if locator in pages:
            openings[locator] = openings.get(locator, "") + text
    declarations = list(
        db.execute(
            "SELECT locator, text FROM passages WHERE source_id=? "
            "AND passages MATCH 'prerequisite OR prerequisites OR knowledge' ORDER BY rowid",
            (core["id"],),
        )
    )
    for chapter in chapters:
        sections, end = groups[(chapter["title"], chapter["anchor"])]
        mapping = {
            t: syllabus_topics[t.casefold()]
            for t in chapter["topics"]
            if t.casefold() in syllabus_topics
        }
        start = int(chapter["anchor"])
        for locator, text in declarations:
            if not start <= locator < end:
                continue
            for target, value in pattern.findall(text):
                if not target:
                    if locator == start:
                        chapter["prerequisites"] = labels(value)
                    else:
                        owner = next(
                            (s for s in reversed(sections) if s["locator"] <= locator),
                            None,
                        )
                        if owner and owner["title"].strip() in chapter["topics"]:
                            mapping[owner["title"].strip()] = labels(value)
                else:
                    for topic in chapter["topics"]:
                        if topic.casefold() == target.strip().casefold():
                            mapping[topic] = labels(value)
        earlier = []
        for index, section in enumerate(sections):
            title = section["title"].strip()[:180]
            page = int(section["locator"])
            if title not in mapping and not chapter["prerequisites"] and title in chapter["topics"]:
                content = openings.get(page, "")
                begin = _heading_position(content, title) or 0
                if index == 0 and page == start:
                    begin = 0
                stop = None
                if index + 1 < len(sections) and sections[index + 1]["locator"] == page:
                    stop = _heading_position(content, sections[index + 1]["title"])
                skills = _suggest_skills(title, content[begin:stop][:2400], earlier)
                if skills:
                    mapping[title] = skills
            earlier.append(title)
        chapter["topic_prerequisites"] = mapping
