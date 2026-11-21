"""Live figure writer (O2): one bounded completion that proposes a ``fig1`` figure.

The model only proposes ``unit_id``, ``title``, ``plan`` and, optionally, ``template``
(``process_flow_v1`` when absent, or ``sequence_lanes_v1``); this module attaches the
contract and unit hash, and ``validate_lesson_figures`` decides.
"No figure" is a normal answer. Plan: spec/egm/teaching_board_rung0_2/figure_writer_plan.md.

One retry (owner decision O2d, 2026-11-07), only for a stepped proposal that was
rejected or lost its steps: the model gets its own proposal back with the reason
and the labels that do not occur in their step's unit. Each call has its own
timeout, so a retried figure can add up to two timeouts before DONE.
"""

from __future__ import annotations

import asyncio
from importlib import resources
import json
from typing import Any

from .figures import CONTRACT, LANES_TEMPLATE, TEMPLATE, label_in_text, validate_lesson_figures
from .units import unit_hash

TIMEOUT_SECONDS = 8.0  # per call (O2a, 2026-11-07)
MAX_TOKENS = 700


def _renumber(plan: Any, template: Any = TEMPLATE) -> Any:
    """Replace the model's node ids with ``n1..nk`` (edges and steps follow), or its lane
    and message ids with ``l1..lk`` and ``m1..mk``, so an id formatting slip cannot
    reject a figure. Any shape it does not expect is returned unchanged for the validator."""
    if template == LANES_TEMPLATE:
        return _renumber_lanes(plan)
    try:
        new = {node["id"]: f"n{i}" for i, node in enumerate(plan["nodes"], 1)}
        if len(new) != len(plan["nodes"]):
            return plan
        out = {
            **plan,
            "nodes": [{**node, "id": new[node["id"]]} for node in plan["nodes"]],
            "edges": [
                {**e, "from": new.get(e["from"], e["from"]), "to": new.get(e["to"], e["to"])}
                for e in plan["edges"]
            ],
        }
        if "steps" in plan:
            out["steps"] = [
                {**s, **{k: [new.get(i, i) for i in s[k]] for k in ("reveal", "highlight")}}
                for s in plan["steps"]
            ]
        return out
    except (TypeError, KeyError, AttributeError):
        return plan


def _renumber_lanes(plan: Any) -> Any:
    try:
        lanes = {lane["id"]: f"l{i}" for i, lane in enumerate(plan["lanes"], 1)}
        messages = {message["id"]: f"m{i}" for i, message in enumerate(plan["messages"], 1)}
        if len(lanes) != len(plan["lanes"]) or len(messages) != len(plan["messages"]):
            return plan
        out = {
            **plan,
            "lanes": [{**lane, "id": lanes[lane["id"]]} for lane in plan["lanes"]],
            "messages": [
                {
                    **m,
                    "id": messages[m["id"]],
                    "from": lanes.get(m["from"], m["from"]),
                    "to": lanes.get(m["to"], m["to"]),
                }
                for m in plan["messages"]
            ],
        }
        if "steps" in plan:
            out["steps"] = [
                {**s, **{k: [messages.get(i, i) for i in s[k]] for k in ("reveal", "highlight")}}
                for s in plan["steps"]
            ]
        return out
    except (TypeError, KeyError, AttributeError):
        return plan


def _parse(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.rsplit("```", 1)[0]
    return json.loads(text)


async def write_lesson_figure(
    content: str,
    units_meta: dict[str, Any],
    *,
    config: Any,
    language: str,
    completion: Any = None,
    timeout: float = TIMEOUT_SECONDS,
) -> tuple[list[dict[str, Any]] | None, str]:
    """``(figures, "ok")`` or ``(None, reason)``. Raises only on outer cancellation."""
    units = [u for u in units_meta.get("units") or [] if u["kind"] != "next"]
    if units_meta.get("status") != "ok" or len(units) < 2:
        return None, "no_units"
    if completion is None:
        from deeptutor.services.llm.factory import complete_with_config_receipt as completion

    system = (
        resources.files(__package__)
        .joinpath("prompts", "zh" if language.startswith("zh") else "en", "figure.md")
        .read_text(encoding="utf-8")
    )
    text_of = {u["id"]: content[u["start"] : u["end"]] for u in units}
    data: dict[str, Any] = {
        "units": [{"unit_id": uid, "text": text} for uid, text in text_of.items()]
    }

    async def attempt() -> tuple[list[dict[str, Any]] | None, str, dict[str, Any] | None, str]:
        """``(figures, reason, stepped record or None, raw text)``."""
        try:
            receipt = await asyncio.wait_for(
                completion(
                    config=config,
                    prompt=json.dumps(data, ensure_ascii=False),
                    system_prompt=system,
                    max_tokens=MAX_TOKENS,
                ),
                timeout,
            )
        except TimeoutError:
            return None, "timeout", None, ""
        except Exception:
            return None, "error", None, ""
        if receipt.finish_reason != "stop":
            return None, "incomplete", None, ""
        try:
            proposal = _parse(receipt.content)
        except ValueError:
            return None, "bad_json", None, ""
        if isinstance(proposal, dict) and proposal.get("figure", ...) is None:
            return None, "no_figure", None, ""
        if not isinstance(proposal, dict) or not {"unit_id", "title", "plan"} <= set(proposal):
            return None, "bad_shape", None, ""
        unit_text = (
            text_of.get(proposal["unit_id"]) if isinstance(proposal["unit_id"], str) else None
        )
        template = proposal.get("template", TEMPLATE)
        record = {
            "v": CONTRACT,
            "unit_id": proposal["unit_id"],
            "unit_hash": unit_hash(unit_text) if unit_text is not None else "",
            "template": template,
            "title": proposal["title"],
            "plan": _renumber(proposal["plan"], template),
        }
        accepted, rejected = validate_lesson_figures([record], content)
        reason = rejected[0].reason if rejected else "ok"
        stepped = (
            record
            if isinstance(record["plan"], dict) and isinstance(record["plan"].get("steps"), list)
            else None
        )
        # A steps-only rejection still accepts the static figure; its reason is reported.
        return accepted or None, reason, stepped, receipt.content

    figures, reason, stepped, raw = await attempt()
    if stepped is None or reason == "ok":
        return figures, reason
    data["previous_proposal"] = raw
    data["rejection"] = {
        "reason": reason,
        "labels_not_in_their_unit": _ungrounded(stepped, text_of),
    }
    retry_figures, retry_reason, _, _ = await attempt()
    if retry_reason == "ok" or figures is None:
        return retry_figures, f"{retry_reason}_after_retry"
    # The retry did not restore the steps: keep the first static figure.
    return figures, f"{reason}_retry_{retry_reason}"


def _ungrounded(record: dict[str, Any], text_of: dict[str, str]) -> list[str]:
    """Labels of a stepped proposal that do not occur in the unit of the step revealing them
    (for lanes, also lane labels missing from the figure's own unit)."""
    try:
        plan = record["plan"]
        lanes = record["template"] == LANES_TEMPLATE
        labels = {item["id"]: item["label"] for item in plan["messages" if lanes else "nodes"]}
        fixed = [lane["label"] for lane in plan["lanes"]] if lanes else []
        own = text_of.get(record["unit_id"], "")
        return [label for label in fixed if not label_in_text(label, own)] + [
            labels[item_id]
            for step in plan["steps"]
            for item_id in step["reveal"]
            if item_id in labels
            and not label_in_text(labels[item_id], text_of.get(step["unit_id"], ""))
        ]
    except (TypeError, KeyError, AttributeError):
        return []
