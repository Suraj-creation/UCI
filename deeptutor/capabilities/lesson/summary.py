"""Exploration summary for a Continue turn (spec/egm/design_draft.md TP4.5).

Deterministic, no model call: built from stored rows only. It reports facts
about what the learner did between stretches (which passages they explored,
and which questions got no completed answer), never inferred understanding.
"""

from __future__ import annotations

import re
from typing import Any

TOKEN_BUDGET = 300
_WS = re.compile(r"\s+")
_CJK = re.compile(r"[　-鿿가-힯豈-﫿]")
_SENTENCE_END = re.compile(r"(?<=[.!?。！？])\s|(?<=[。！？])")


def _estimate_tokens(text: str) -> int:
    # ponytail: 4 chars/token for Latin text, 1 per CJK char; swap in a real
    # tokenizer if the 300-token budget needs to be exact.
    cjk = len(_CJK.findall(text))
    return cjk + (len(text) - cjk + 3) // 4


def _clip(text: str, limit: int) -> str:
    text = _WS.sub(" ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip() + "…"


def _first_sentence(text: str, limit: int) -> str:
    text = _WS.sub(" ", str(text or "")).strip()
    return _clip(_SENTENCE_END.split(text, maxsplit=1)[0], limit)


def _is_stretch(message: dict[str, Any]) -> bool:
    lesson = (message.get("metadata") or {}).get("lesson")
    return (
        message.get("role") == "assistant"
        and isinstance(lesson, dict)
        and bool(lesson.get("stretch"))
    )


def _thread_item(
    anchor: dict[str, Any], messages: list[dict[str, Any]], cutoff: Any, in_progress: bool = False
) -> dict | None:
    learner = [
        (i, m)
        for i, m in enumerate(messages)
        if m.get("role") == "user" and (m.get("created_at") or 0) > cutoff
    ]
    if not learner:
        return None
    last_index, last = learner[-1]
    replies = [m for m in messages[last_index + 1 :] if m.get("role") == "assistant"]
    statuses = [(m.get("metadata") or {}).get("turn_status") for m in replies]
    completed = any(
        s == "completed" and str(m.get("content") or "").strip() for s, m in zip(statuses, replies)
    )
    # A reply without turn_status (flag off when written) makes no claim either way.
    unresolved = not completed and not any(s is None for s in statuses)
    tutor = [
        m for m in messages if m.get("role") == "assistant" and str(m.get("content") or "").strip()
    ]
    return {
        "quote": anchor.get("quote") or "",
        "depth": int(anchor.get("depth") or 1),
        "first": learner[0][1].get("content") or "",
        "last": last.get("content") or "",
        "more": len(learner) - 1,
        "tutor_reply": tutor[-1].get("content") if tutor else "",
        "unresolved": unresolved,
        # A tutor turn still running: not resolved, but not "no answer" either.
        "in_progress": unresolved and in_progress,
        "recency": last.get("created_at") or 0,
    }


def _render(item: dict[str, Any]) -> str:
    quote = _clip(item["quote"], 80)
    if item["unresolved"]:
        outcome = (
            "an answer was still in progress" if item["in_progress"] else "no answer was completed"
        )
        return f'- On "{quote}" the learner asked: "{_clip(item["last"], 140)}" — {outcome}.'
    line = f'- "{quote}" (depth {item["depth"]}): learner asked "{_clip(item["first"], 120)}"'
    if item["more"]:
        line += f"; +{item['more']} more"
    line += "."
    if item["tutor_reply"]:
        line += f' Tutor\'s last reply began: "{_first_sentence(item["tutor_reply"], 120)}".'
    return line


async def build_exploration_summary(
    store: Any, session_id: str, stretch_message_id: int | str
) -> dict[str, Any] | None:
    """``{text, unresolved, explored, omitted, branch_scope}``, or ``None`` when
    ``stretch_message_id`` is not a stored stretch of this session."""
    get_path = getattr(store, "get_message_path", None)
    if callable(get_path) and isinstance(stretch_message_id, int):
        path = await get_path(session_id, stretch_message_id)
        branch_scope = "active_path"
    else:
        messages = await store.get_messages(session_id)
        ids = [m.get("id") for m in messages]
        path = messages[: ids.index(stretch_message_id) + 1] if stretch_message_id in ids else []
        branch_scope = "unknown"
    if not path or path[-1].get("id") != stretch_message_id or not _is_stretch(path[-1]):
        return None

    first = next(i for i, m in enumerate(path) if _is_stretch(m))
    goal = next((m for m in reversed(path[:first]) if m.get("role") == "user"), None)
    sources = {m.get("id") for m in path[first:] if m.get("role") == "assistant"}
    cutoff = path[-1].get("created_at") or 0

    items: list[dict[str, Any]] = []
    frontier = [(session_id, True)]
    while frontier:
        parent_id, top = frontier.pop(0)
        for child in await store.list_child_sessions(parent_id):
            prefs = child.get("preferences") or {}
            anchor = prefs.get("exploration_anchor") or {}
            if (
                prefs.get("session_kind") != "selection_tutor"
                or anchor.get("root_session_id") != session_id
            ):
                continue
            if top and anchor.get("source_message_id") not in sources:
                continue
            child_id = child.get("session_id") or child.get("id")
            item = _thread_item(
                anchor,
                await store.get_messages(child_id),
                cutoff,
                in_progress=bool(await store.get_active_turn(child_id)),
            )
            if item:
                items.append({**item, "session_id": str(child_id)})
            frontier.append((child_id, False))

    items.sort(key=lambda it: (-it["recency"], it["depth"], it["session_id"]))
    items.sort(key=lambda it: not it["unresolved"])  # stable: unresolved first

    head = ["[Lesson goal]", _clip(goal.get("content") if goal else "", 200), ""]
    head.append(
        "[Exploration since the last stretch] (facts about what the learner did; not measures of understanding)"
    )
    unresolved = [_render(it) for it in items if it["unresolved"]]
    explored = [_render(it) for it in items if not it["unresolved"]]
    body: list[str] = []
    used = _estimate_tokens("\n".join(head))
    shown = 0
    for title, lines in (("Unresolved:", unresolved), ("Explored:", explored)):
        section: list[str] = []
        for line in lines:
            cost = _estimate_tokens(line) + (0 if section else _estimate_tokens(title))
            if used + cost > TOKEN_BUDGET:
                break
            section.append(line)
            used += cost
        if section:
            body += [title, *section]
            shown += len(section)
        if shown < len(unresolved) and title == "Unresolved:":
            break  # budget spent; never show explored items past a hidden unresolved one
    omitted = len(items) - shown
    if not items:
        body.append("No exploration.")
    elif omitted:
        body.append(f"(+{omitted} more explorations not shown)")
    return {
        "text": "\n".join(head + body),
        "unresolved": len(unresolved),
        "explored": len(explored),
        "omitted": omitted,
        "branch_scope": branch_scope,
    }
