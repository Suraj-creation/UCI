"""Bounded lexical alignment for a learner's review of syllabi and references."""

from __future__ import annotations

import re

from deeptutor.services.institute_sources import source_status

SECTION_LIMIT = 400
DISPLAY_LIMIT = 40
STOP = frozenset(
    "chapter unit section part lesson introduction review the and for to with from into of in is a an".split()
)


def terms(label):
    return {
        w.casefold()
        for w in re.findall(r"[^\W_]+", label)
        if w.casefold() not in STOP and not w.isdigit()
    }


def coverage_rows(db, subject):
    candidates = []
    for chapter in subject["chapters"]:
        labels = [chapter["title"], *(t["title"] for t in chapter["topics"])]
        candidates.append(
            (chapter, [(label.casefold(), terms(label)) for label in labels if terms(label)])
        )
    rows = []
    for source in subject["materials"]:
        if source["role"] not in {"reference", "syllabus"}:
            continue
        status = source_status(source)
        row = {
            "source_id": source["id"],
            "title": source["title"],
            "role": source["role"],
            "revision": source["revision"],
            "status": status,
            "matched_chapters": [],
            "unmapped_sections": [],
            "section_count": 0,
            "reviewed_sections": 0,
            "unmapped_count": 0,
            "matches": [],
            "mapping_status": "pending",
        }
        rows.append(row)
        if status != "ready" or not source["indexed"]:
            continue
        inventory = source.get("outline", [])
        row["section_count"] = len(inventory)
        excerpts = {
            int(locator): value
            for locator, value in db.execute(
                "SELECT locator, substr(text,1,600) FROM passages WHERE source_id=? AND start=0 ORDER BY rowid LIMIT ?",
                (source["id"], SECTION_LIMIT),
            )
        }
        for entry in inventory[:SECTION_LIMIT]:
            row["reviewed_sections"] += 1
            heading = entry["title"]
            words = terms(heading)
            text_words = terms(excerpts.get(entry["locator"], ""))
            ranked = []
            for chapter, labels in candidates:
                strengths = []
                for name, target in labels:
                    if name == heading.casefold():
                        strengths.append(4)
                    elif target.issubset(words):
                        strengths.append(3)
                    elif target.issubset(text_words):
                        strengths.append(2)
                    elif len(target & words) >= 2:
                        strengths.append(1)
                if strengths:
                    ranked.append((max(strengths), chapter))
            if not ranked:
                row["unmapped_count"] += 1
                if len(row["unmapped_sections"]) < DISPLAY_LIMIT:
                    row["unmapped_sections"].append(heading)
                continue
            best = max(score for score, _ in ranked)
            for score, chapter in ranked:
                if score != best:
                    continue
                if chapter["title"] not in row["matched_chapters"]:
                    row["matched_chapters"].append(chapter["title"])
                if len(row["matches"]) < DISPLAY_LIMIT:
                    row["matches"].append(
                        {
                            "section": heading,
                            "locator": entry["locator"],
                            "chapter_id": chapter["id"],
                            "chapter": chapter["title"],
                            "basis": "excerpt" if score == 2 else "heading",
                        }
                    )
        row["mapping_status"] = "candidate" if row["matches"] else "needs_review"
    return {"rows": rows, "method": "lexical_candidates", "section_limit": SECTION_LIMIT}
