"""Live figure writer (spec/egm/teaching_board_rung0_2/figure_writer_plan.md)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from deeptutor.capabilities.lesson.figure_writer import write_lesson_figure
from deeptutor.capabilities.lesson.units import lesson_units_metadata
from deeptutor.services.llm.factory import CompletionReceipt

_FIXTURE = json.loads(
    (Path(__file__).parents[1] / "fixtures" / "lesson_figure_cases.json").read_text(
        encoding="utf-8"
    )
)
CONTENT = _FIXTURE["contents"]["c5"]
UNITS = lesson_units_metadata(CONTENT)
NODES = [
    {"id": "le", "label": "Light energy", "column": 0},
    {"id": "w", "label": "Water", "column": 0},
    {"id": "c", "label": "Chloroplast", "column": 1},
]
EDGES = [{"from": "le", "to": "c"}, {"from": "w", "to": "c"}]


def _completion(content="", finish="stop", exc=None, delay=0.0, calls=None):
    async def complete(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        if delay:
            await asyncio.sleep(delay)
        if exc:
            raise exc
        return CompletionReceipt(content=content, finish_reason=finish)

    return complete


def _run(completion, **kwargs):
    return asyncio.run(
        write_lesson_figure(
            CONTENT, UNITS, config=None, language="en", completion=completion, **kwargs
        )
    )


def _proposal(**plan_extra):
    return json.dumps(
        {
            "unit_id": "1-6705da59",
            "unit_hash": "0" * 64,  # the server's hash wins
            "title": "How a plant makes food",
            "plan": {"nodes": NODES, "edges": EDGES, **plan_extra},
        }
    )


def test_accepted_static_figure_gets_server_fields_and_sends_concept_units_only():
    calls: list = []
    figures, reason = _run(_completion("```json\n" + _proposal() + "\n```", calls=calls))
    assert reason == "ok"
    [figure] = figures
    assert figure["v"] == "fig1" and figure["template"] == "process_flow_v1"
    assert figure["unit_hash"].startswith("6705da59")
    sent = json.loads(calls[0]["prompt"])["units"]
    assert [u["unit_id"] for u in sent] == ["1-6705da59", "2-28777074", "3-c4732150"]
    assert calls[0]["max_tokens"] == 700


def test_accepted_with_steps():
    nodes = [*NODES, {"id": "co2", "label": "Carbon dioxide", "column": 0}]
    edges = [*EDGES, {"from": "co2", "to": "c"}]
    steps = [
        {"unit_id": "1-6705da59", "reveal": ["le", "w", "c"], "highlight": ["c"]},
        {"unit_id": "2-28777074", "reveal": ["co2"], "highlight": ["co2"]},
    ]
    content = json.dumps(
        {
            "unit_id": "1-6705da59",
            "title": "Inputs",
            "plan": {"nodes": nodes, "edges": edges, "steps": steps},
        }
    )
    figures, reason = _run(_completion(content))
    assert reason == "ok" and len(figures[0]["plan"]["steps"]) == 2


def test_bad_steps_keep_static_figure_and_report_reason():
    steps = [{"unit_id": "1-6705da59", "reveal": ["le", "w", "c"], "highlight": []}]
    calls: list = []
    figures, reason = _run(_completion(_proposal(steps=steps), calls=calls))
    # The retry repeats the same bad steps, so the first static figure is kept.
    assert reason == "steps_count_retry_steps_count" and "steps" not in figures[0]["plan"]
    assert len(calls) == 2


def _sequence(*outcomes, calls=None):
    """Successive completions: a string is returned as content; an exception is raised."""
    queue = list(outcomes)

    async def complete(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        outcome = queue.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return CompletionReceipt(content=outcome, finish_reason="stop")

    return complete


STEPPED_NODES = [*NODES, {"id": "co2", "label": "Carbon dioxide", "column": 0}]
STEPPED_EDGES = [*EDGES, {"from": "co2", "to": "c"}]
STEPS = [
    {"unit_id": "1-6705da59", "reveal": ["le", "w", "c"], "highlight": ["c"]},
    {"unit_id": "2-28777074", "reveal": ["co2"], "highlight": ["co2"]},
]


def _stepped(label_for_le="Light energy"):
    nodes = [dict(n, label=label_for_le) if n["id"] == "le" else n for n in STEPPED_NODES]
    return json.dumps(
        {
            "unit_id": "1-6705da59",
            "title": "Inputs",
            "plan": {"nodes": nodes, "edges": STEPPED_EDGES, "steps": STEPS},
        }
    )


def test_rejected_stepped_proposal_is_retried_once_with_the_failing_labels():
    calls: list = []
    figures, reason = _run(_sequence(_stepped("Sunlight"), _stepped(), calls=calls))
    assert reason == "ok_after_retry" and len(figures[0]["plan"]["steps"]) == 2
    second = json.loads(calls[1]["prompt"])
    assert second["previous_proposal"] == _stepped("Sunlight")
    assert second["rejection"] == {
        "reason": "steps_label_not_in_unit",
        "labels_not_in_their_unit": ["Sunlight"],
    }
    assert "units" in second and len(calls) == 2


def test_static_rejection_is_not_retried():
    calls: list = []
    assert _run(_sequence(_proposal().replace("Light energy", "Sunlight"), calls=calls)) == (
        None,
        "label_not_in_unit",
    )
    assert len(calls) == 1


def test_failed_retry_reports_both_and_keeps_nothing_or_the_first_static():
    assert _run(_sequence(_stepped("Sunlight"), RuntimeError("down"))) == (
        None,
        "error_after_retry",
    )
    assert _run(_sequence(_stepped("Sunlight"), "not json")) == (None, "bad_json_after_retry")
    steps_dropped = _proposal(
        steps=[{"unit_id": "1-6705da59", "reveal": ["le", "w", "c"], "highlight": []}]
    )
    figures, reason = _run(_sequence(steps_dropped, "not json"))
    assert reason == "steps_count_retry_bad_json" and "steps" not in figures[0]["plan"]


def test_retry_has_its_own_timeout():
    async def slow_second(**_kwargs):
        slow_second.n = getattr(slow_second, "n", 0) + 1
        if slow_second.n == 2:
            await asyncio.sleep(1)
        return CompletionReceipt(content=_stepped("Sunlight"), finish_reason="stop")

    assert _run(slow_second, timeout=0.2) == (None, "timeout_after_retry")


def test_failures_return_no_figure_with_reason():
    cases = [
        (_completion('{"figure": null}'), "no_figure"),
        (_completion("not json"), "bad_json"),
        (_completion('{"title": "x"}'), "bad_shape"),
        (_completion("[1]"), "bad_shape"),
        (_completion(_proposal(), finish="length"), "incomplete"),
        (_completion(exc=RuntimeError("provider down")), "error"),
        (_completion(_proposal().replace("1-6705da59", "9-00000000")), "unit_not_found"),
        (_completion(_proposal().replace("Light energy", "Sunlight")), "label_not_in_unit"),
    ]
    for completion, expected in cases:
        assert _run(completion) == (None, expected), expected


def test_model_node_ids_are_renumbered_in_edges_and_steps():
    nodes = [
        {"id": "Light-Energy", "label": "Light energy", "column": 0},
        {"id": "Water", "label": "Water", "column": 0},
        {"id": "chloro plast", "label": "Chloroplast", "column": 1},
        {"id": "CO2", "label": "Carbon dioxide", "column": 0},
    ]
    edges = [{"from": n, "to": "chloro plast"} for n in ("Light-Energy", "Water", "CO2")]
    steps = [
        {
            "unit_id": "1-6705da59",
            "reveal": ["Light-Energy", "Water", "chloro plast"],
            "highlight": ["chloro plast"],
        },
        {"unit_id": "2-28777074", "reveal": ["CO2"], "highlight": ["CO2"]},
    ]
    content = json.dumps(
        {
            "unit_id": "1-6705da59",
            "title": "Inputs",
            "plan": {"nodes": nodes, "edges": edges, "steps": steps},
        }
    )
    figures, reason = _run(_completion(content))
    assert reason == "ok"
    plan = figures[0]["plan"]
    assert [n["id"] for n in plan["nodes"]] == ["n1", "n2", "n3", "n4"]
    assert plan["edges"][2] == {"from": "n4", "to": "n3"}
    assert plan["steps"][0]["highlight"] == ["n3"] and plan["steps"][1]["reveal"] == ["n4"]


def test_roles_survive_renumbering_and_a_misplaced_role_is_rejected():
    nodes = [
        {**NODES[0], "role": "input"},
        {**NODES[1], "role": "input"},
        {**NODES[2], "role": "process"},
    ]
    figures, reason = _run(
        _completion(
            json.dumps(
                {
                    "unit_id": "1-6705da59",
                    "title": "Into the chloroplast",
                    "plan": {"nodes": nodes, "edges": EDGES},
                }
            )
        )
    )
    assert reason == "ok"
    assert [n.get("role") for n in figures[0]["plan"]["nodes"]] == ["input", "input", "process"]
    nodes[2]["role"] = "input"  # an input outside column 0: refused, never silently changed
    assert _run(
        _completion(
            json.dumps(
                {
                    "unit_id": "1-6705da59",
                    "title": "Into the chloroplast",
                    "plan": {"nodes": nodes, "edges": EDGES},
                }
            )
        )
    ) == (None, "role_layout")


def test_renumbering_leaves_bad_shapes_for_the_validator():
    dup = _proposal().replace('"id": "w"', '"id": "le"')  # duplicate model ids are not merged
    assert _run(_completion(dup)) == (None, "duplicate_id")
    unknown = json.loads(_proposal())
    unknown["plan"]["edges"][0]["from"] = "ghost"
    assert _run(_completion(json.dumps(unknown))) == (None, "edge_unknown_node")
    assert _run(_completion(json.dumps({**unknown, "plan": "x"}))) == (None, "plan_shape")


def test_timeout_returns_no_figure():
    assert _run(_completion(_proposal(), delay=1.0), timeout=0.01) == (None, "timeout")


def test_too_few_units_makes_no_call():
    calls: list = []
    meta = lesson_units_metadata("Just one paragraph.")
    result = asyncio.run(
        write_lesson_figure(
            "Just one paragraph.",
            meta,
            config=None,
            language="en",
            completion=_completion(calls=calls),
        )
    )
    assert result == (None, "no_units") and calls == []


def test_zh_prompt_selected():
    calls: list = []
    asyncio.run(
        write_lesson_figure(
            CONTENT, UNITS, config=None, language="zh-CN", completion=_completion("{}", calls=calls)
        )
    )
    assert "原样复制" in calls[0]["system_prompt"]


TCP = _FIXTURE["contents"]["c8"]
TCP_UNITS = [u["id"] for u in lesson_units_metadata(TCP)["units"]]


def _lanes(lane_label="client", steps=True):
    plan = {
        "lanes": [{"id": "Client", "label": lane_label}, {"id": "srv", "label": "server"}],
        "messages": [
            {"id": "syn", "from": "Client", "to": "srv", "label": "SYN"},
            {"id": "syn-ack", "from": "srv", "to": "Client", "label": "SYN-ACK"},
            {"id": "ack", "from": "Client", "to": "srv", "label": "ACK"},
        ],
    }
    if steps:
        plan["steps"] = [
            {"unit_id": u, "reveal": [m], "highlight": [m]}
            for u, m in zip(TCP_UNITS, ("syn", "syn-ack", "ack"))
        ]
    return json.dumps(
        {
            "unit_id": TCP_UNITS[0],
            "template": "sequence_lanes_v1",
            "title": "The TCP handshake",
            "plan": plan,
        }
    )


def _run_tcp(completion):
    return asyncio.run(
        write_lesson_figure(
            TCP, lesson_units_metadata(TCP), config=None, language="en", completion=completion
        )
    )


def test_sequence_lanes_proposal_is_accepted_with_lane_and_message_ids_renumbered():
    figures, reason = _run_tcp(_completion(_lanes()))
    assert reason == "ok"
    [figure] = figures
    assert figure["template"] == "sequence_lanes_v1"
    plan = figure["plan"]
    assert [lane["id"] for lane in plan["lanes"]] == ["l1", "l2"]
    assert [(m["id"], m["from"], m["to"]) for m in plan["messages"]] == [
        ("m1", "l1", "l2"),
        ("m2", "l2", "l1"),
        ("m3", "l1", "l2"),
    ]
    assert [s["reveal"] for s in plan["steps"]] == [["m1"], ["m2"], ["m3"]]


def test_unknown_template_is_rejected_and_a_missing_template_means_process_flow():
    bad = json.loads(_lanes(steps=False))
    bad["template"] = "free_canvas_v1"
    assert _run_tcp(_completion(json.dumps(bad))) == (None, "unknown_template")
    flow = json.loads(_lanes(steps=False))
    del flow["template"]  # a lanes plan under the default process_flow_v1 template
    assert _run_tcp(_completion(json.dumps(flow))) == (None, "plan_shape")


def test_stepped_lanes_retry_names_a_lane_label_missing_from_the_figure_unit():
    calls: list = []
    figures, reason = _run_tcp(_sequence(_lanes("network"), _lanes(), calls=calls))
    assert reason == "ok_after_retry" and figures[0]["template"] == "sequence_lanes_v1"
    assert json.loads(calls[1]["prompt"])["rejection"] == {
        "reason": "label_not_in_unit",
        "labels_not_in_their_unit": ["network"],
    }
