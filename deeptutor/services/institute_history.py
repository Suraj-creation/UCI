"""Withhold source-derived content after a linked Reader material is deleted."""

from __future__ import annotations

from deeptutor.services.institute_sources import source_status


def unavailable_sources(subject):
    return {
        source["id"]
        for source in subject["materials"]
        if source["material_id"] and source_status(source) == "unavailable"
    }


def clear_unavailable_topics(subject, missing):
    if not missing:
        return
    for chapter in subject["chapters"]:
        missing_core = chapter.get("core_id") in missing
        if missing_core:
            chapter["title"] = "Unavailable chapter"
        for topic in chapter["topics"]:
            if missing_core:
                topic["title"] = "Unavailable topic"
                for field in ("source_start", "source_end", "concepts"):
                    topic.pop(field, None)
            if missing_core or missing.intersection(topic.get("covered_source_ids", missing)):
                topic["covered"] = False
            for target in [topic, *topic["prerequisites"]]:
                if missing_core and target is not topic:
                    target["title"] = "Unavailable prerequisite"
                if missing_core or missing.intersection(target.get("evidence_source_ids", missing)):
                    target.pop("evidence_id", None)
                    target.pop("reason", None)
                    target["status"] = (
                        ("covered" if topic.get("covered") else "upcoming")
                        if target is topic
                        else "untested"
                    )


def hide_unavailable_records(subject, session, missing):
    if not missing:
        return

    def affected(record):
        return any(citation["source_id"] in missing for citation in record.get("citations", []))

    withheld = set()
    for index, block in enumerate(session["blocks"]):
        if affected(block) or block.get("unavailable"):
            withheld.add(block["id"])
            session["blocks"][index] = {
                "id": block["id"],
                "topic_id": block["topic_id"],
                "prerequisite_id": block.get("prerequisite_id"),
                "unavailable": True,
                "text": "The source for this teaching block is unavailable.",
                "citations": [],
            }
    if withheld:
        for key in ("notes", "questions", "evidence"):
            session[key] = [
                record for record in session[key] if record.get("block_id") not in withheld
            ]
    for key in ("notes", "questions", "evidence"):
        session[key] = [record for record in session[key] if not affected(record)]
    pending = session["pending_check"]
    if pending and (pending.get("block_id") in withheld or affected(pending)):
        session["pending_check"] = None
    chapter = next(c for c in subject["chapters"] if c["id"] == session["chapter_id"])
    session["completed"] = all(t.get("covered", False) for t in chapter["topics"])
