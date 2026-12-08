"""Navigation and versioned teaching plans for Institute objectives."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TeachingPosition:
    topic_id: str
    prerequisite_id: str | None = None
    number: int = 1
    prefer_saved: bool = False

    @property
    def key(self):
        return f"{self.topic_id}:{self.prerequisite_id or ''}"


def saved_plan(chapter, session, position):
    plan = session.get("part_plans", {}).get(position.key)
    if plan and plan["edition"] == [chapter.get("core_id"), chapter.get("source_revision")]:
        return plan
    return None


def next_position(chapter, session, *, topic_id=None, prerequisite_id=None, block=None):
    topics = chapter["topics"]
    if not topics:
        return None
    if block is None and session["blocks"]:
        block = session["blocks"][session["block_index"]]
    if topic_id or prerequisite_id:
        topic_id = topic_id or (block["topic_id"] if block else topics[0]["id"])
        return TeachingPosition(topic_id, prerequisite_id)
    if not block:
        return TeachingPosition(topics[0]["id"])

    topic_index = next(
        (i for i, topic in enumerate(topics) if topic["id"] == block["topic_id"]), -1
    )
    if topic_index < 0:
        return TeachingPosition(topics[0]["id"])
    topic = topics[topic_index]
    prerequisite_id = block.get("prerequisite_id")
    if prerequisite_id and all(p["id"] != prerequisite_id for p in topic["prerequisites"]):
        return TeachingPosition(topic["id"])
    position = TeachingPosition(topic["id"], prerequisite_id)
    guided = block.get("part")
    if block.get("unavailable"):
        return position
    if guided:
        plan = saved_plan(chapter, session, position)
        if not plan or plan["id"] != block.get("part_plan_id"):
            return position
        if guided["number"] < guided["total"]:
            return TeachingPosition(topic["id"], prerequisite_id, guided["number"] + 1)
    if prerequisite_id:
        return TeachingPosition(topic["id"], prefer_saved=not guided)
    if topic_index + 1 < len(topics):
        return TeachingPosition(topics[topic_index + 1]["id"], prefer_saved=not guided)
    earlier = next((t for t in topics[:topic_index] if not t.get("covered")), None)
    return TeachingPosition(earlier["id"], prefer_saved=not guided) if earlier else None


def new_plan(chapter, topic, target, plan_id):
    concepts = topic.get("concepts", []) if target is topic else []
    return {
        "id": plan_id,
        "edition": [chapter.get("core_id"), chapter.get("source_revision")],
        "parts": [
            {"title": "First principles", "phase": "foundation"},
            *[
                {
                    "title": concept["title"],
                    "phase": "concept",
                    "concept": {
                        "title": concept["title"],
                        "page": concept["locator"],
                        "evidence": concept["evidence"][:300],
                    },
                }
                for concept in concepts
            ],
            {"title": "Worked example", "phase": "example"},
            {"title": "Apply the idea", "phase": "application"},
        ],
    }
