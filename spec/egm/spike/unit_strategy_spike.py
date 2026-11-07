"""Unit-strategy spike for explorable lessons (spec/egm/concepts_brief_slice1.md, O8).

Compares three ways to get instructional units out of the configured chat
model, through the same client the chat agent loop uses:

  baseline  current chat prompt, no lesson policy (direct-answer reference)
  C         lesson policy + deterministic Markdown block splitting
  B         lesson policy + validated inline [[key term]] annotations
  A         lesson policy + present_lesson_stretch tool (strict schema)

Run from the repo root:  python spec/egm/spike/unit_strategy_spike.py
Writes raw outputs and metrics to spec/egm/spike/results/. Never prints or
stores keys, endpoints or headers.
"""

from __future__ import annotations

import asyncio
import json
import logging
import pathlib
import re
import sys
import time
from typing import Any

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
logging.disable(logging.CRITICAL)

from deeptutor.runtime.agentic.client import (  # noqa: E402
    LLMClientConfig,
    build_completion_kwargs,
    build_openai_client,
)
from deeptutor.services.llm.config import get_llm_config  # noqa: E402

OUT = pathlib.Path(__file__).parent / "results"
MAX_TOKENS = 2400
TEMPERATURE = 0.5

PROMPTS: list[tuple[str, str, str]] = [
    # (id, category, text)
    (
        "L1-llm",
        "lesson",
        "Teach me how large language models actually work, from the fundamentals to a deep technical understanding. Assume I have no background in machine learning, but don't oversimplify.",
    ),
    (
        "L2-backprop",
        "lesson",
        "I want to really understand backpropagation, including the maths. Teach me step by step from the chain rule upward.",
    ),
    (
        "L3-fourier",
        "lesson",
        "Teach me the Fourier transform from scratch: what it is, the formula, and why it works.",
    ),
    (
        "L4-entropy",
        "lesson",
        "Help me understand entropy deeply, both in thermodynamics and in information theory, and how they relate.",
    ),
    (
        "L5-tcp",
        "lesson",
        "Teach me how TCP works from the ground up, including the handshake, sequence numbers and congestion control.",
    ),
    (
        "L6-bayes",
        "lesson",
        "Teach me Bayes' theorem properly: derive it, explain each term, and build intuition with an example.",
    ),
    ("D1-add", "direct", "What is 2 + 2?"),
    ("D2-translate", "direct", "Translate 'good morning, how are you?' into French."),
    ("D3-capital", "direct", "What is the capital of Australia?"),
    ("D4-code", "direct", "Write a Python function that reverses a string."),
    ("D5-convert", "direct", "Convert 5 km to miles."),
    ("D6-date", "direct", "In what year did World War II end?"),
    ("M1-gradient", "ambiguous", "What is a gradient?"),
    ("M2-recursion", "ambiguous", "Explain recursion."),
    ("M3-sky", "ambiguous", "Why is the sky blue?"),
]

LESSON_POLICY = """Lesson policy:
- When the learner asks to be taught a subject in depth (for example "teach me", "from the fundamentals", "I want to really understand"), deliver only the FIRST stretch of the lesson, not the whole lesson.
- A stretch is 4 to 7 short blocks. Each block is one paragraph, one list, one heading, or one display formula ($$...$$ on its own lines). Separate blocks with a blank line.
- Introduce at most a few new terms per stretch, build intuition before formalism, and stop at a natural point with one short line saying what the next stretch will cover.
- For any other request (a fact, a calculation, a translation, code, a short explanation), answer directly and concisely as usual. Do not turn it into a lesson."""

B_ANNOTATION = """Key-term marking (lesson stretches only):
- Wrap 2 to 5 key terms the learner may not know in double square brackets the first time they appear, e.g. [[parameter]].
- Never put the brackets inside a formula, inline maths, or code. Do not mark terms in direct answers."""

A_POLICY = """Lesson tool:
- When you deliver a lesson stretch (see the lesson policy), call the present_lesson_stretch tool instead of writing the answer as text. Put each block in its own unit, written in Markdown with LaTeX in $...$ or $$...$$.
- For every other request, answer normally in text and do not call the tool."""

A_TOOL = {
    "type": "function",
    "function": {
        "name": "present_lesson_stretch",
        "description": "Present one stretch of a lesson as an ordered list of instructional units.",
        "strict": True,
        "parameters": {
            "type": "object",
            "additionalProperties": False,
            "required": ["units", "next_preview", "complete"],
            "properties": {
                "units": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["kind", "markdown", "key_terms"],
                        "properties": {
                            "kind": {
                                "type": "string",
                                "enum": [
                                    "concept",
                                    "definition",
                                    "example",
                                    "formula",
                                    "derivation_step",
                                    "question",
                                    "summary",
                                ],
                            },
                            "markdown": {"type": "string"},
                            "key_terms": {"type": "array", "items": {"type": "string"}},
                        },
                    },
                },
                "next_preview": {"type": "string"},
                "complete": {"type": "boolean"},
            },
        },
    },
}


# ---------------------------------------------------------------- splitting

LIST_ITEM = re.compile(r"^(\s{0,3})([-*+]|\d+[.)])\s+")


def split_blocks(md: str) -> list[dict[str, Any]]:
    """Split Markdown into units: fenced code, $$ display maths, headings,
    top-level list items, paragraphs. Returns [{kind, start, end, text}]."""
    units: list[dict[str, Any]] = []
    lines = md.splitlines(keepends=True)
    offs = [0]
    for ln in lines:
        offs.append(offs[-1] + len(ln))
    i = 0

    def add(kind: str, a: int, b: int) -> None:
        text = md[offs[a] : offs[b]].strip("\n")
        if text.strip():
            units.append({"kind": kind, "start": offs[a], "end": offs[b], "text": text})

    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"):
                j += 1
            add("code", i, min(j + 1, len(lines)))
            i = j + 1
            continue
        if s.startswith("$$"):
            j = i
            if not (len(s) > 2 and s.endswith("$$") and s != "$$"):
                j = i + 1
                while j < len(lines) and "$$" not in lines[j]:
                    j += 1
            add("formula", i, min(j + 1, len(lines)))
            i = j + 1
            continue
        if s.startswith("#"):
            add("heading", i, i + 1)
            i += 1
            continue
        if LIST_ITEM.match(lines[i]):
            j = i + 1
            while (
                j < len(lines)
                and lines[j].strip()
                and not LIST_ITEM.match(lines[j])
                and not lines[j].strip().startswith(("#", "$$", "```"))
            ):
                j += 1
            # indented continuation after a blank line stays with the item
            add("list_item", i, j)
            i = j
            continue
        j = i + 1
        while (
            j < len(lines)
            and lines[j].strip()
            and not lines[j].strip().startswith(("#", "$$", "```"))
            and not LIST_ITEM.match(lines[j])
        ):
            j += 1
        add("paragraph", i, j)
        i = j
    return units


def maths_ok(text: str) -> bool:
    """Balanced $ / $$ and \\( \\) outside code spans."""
    t = re.sub(r"`[^`]*`", "", text)
    t = t.replace("\\$", "")
    dd = t.count("$$")
    single = t.replace("$$", "").count("$")
    return (
        dd % 2 == 0
        and single % 2 == 0
        and t.count("\\(") == t.count("\\)")
        and t.count("\\[") == t.count("\\]")
    )


MARK = re.compile(r"\[\[([^\[\]\n]{1,60})\]\]")


def validate_marks(md: str) -> dict[str, Any]:
    """Validate [[term]] marks; return valid terms, problems and the stripped text."""
    problems: list[str] = []
    # Spans where marks are not allowed: code, $$..$$, $..$
    forbidden: list[tuple[int, int]] = []
    for pat in (r"```.*?```", r"`[^`\n]*`", r"\$\$.*?\$\$", r"(?<!\$)\$(?!\$)[^$\n]+?\$"):
        forbidden += [(m.start(), m.end()) for m in re.finditer(pat, md, re.S)]
    terms: list[str] = []
    for m in MARK.finditer(md):
        if any(a <= m.start() < b for a, b in forbidden):
            problems.append(f"mark inside maths/code: {m.group(1)!r}")
        else:
            terms.append(m.group(1).strip())
    stripped = MARK.sub(lambda m: m.group(1), md)
    leftovers = stripped.count("[[") + stripped.count("]]")
    if leftovers:
        problems.append(f"{leftovers} unbalanced bracket marker(s)")
    return {"terms": terms, "problems": problems, "stripped": stripped}


CONTROL = re.compile(r"[\x08\x0c\x0b]|\t(?=[a-z])")


# ------------------------------------------------------------------ calling


def client_and_kwargs() -> tuple[Any, dict[str, Any], dict[str, str]]:
    cfg = get_llm_config()
    cc = LLMClientConfig(
        binding=cfg.binding,
        model=cfg.model,
        api_key=cfg.api_key,
        base_url=cfg.base_url,
        api_version=cfg.api_version,
        extra_headers=cfg.extra_headers or None,
        reasoning_effort=cfg.reasoning_effort,
        wire_api=getattr(cfg, "wire_api", None) or "auto",
        api_format=getattr(cfg, "api_format", None) or "auto",
    )
    client = build_openai_client(cc)
    kwargs = build_completion_kwargs(
        temperature=TEMPERATURE, model=cfg.model, max_tokens=MAX_TOKENS, binding=cfg.binding
    )
    info = {
        "binding": cfg.binding,
        "model": cfg.model,
        "api_version": cfg.api_version or "",
        "client_class": type(client).__name__,
        "wire_api": cc.wire_api,
    }
    return client, {"model": cfg.model, **kwargs}, info


def redact(msg: str) -> str:
    return re.sub(r"https?://\S+", "<url>", msg)[:400]


def system_prompt(strategy: str) -> str:
    pack = yaml.safe_load(
        (ROOT / "deeptutor/agents/chat/prompts/en/agentic_chat.yaml").read_text(encoding="utf-8")
    )
    parts = [pack["general"], pack["runtime_policy"]]
    if strategy != "baseline":
        parts.append(LESSON_POLICY)
    if strategy == "B":
        parts.append(B_ANNOTATION)
    if strategy == "A":
        parts.append(A_POLICY)
    return "\n\n".join(parts)


def first_unit_closed(args: str) -> bool:
    """True once the first object inside "units": [ ... ] has closed."""
    k = args.find('"units"')
    if k < 0:
        return False
    k = args.find("[", k)
    if k < 0:
        return False
    depth, in_str, esc = 0, False, False
    for ch in args[k + 1 :]:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return True
    return False


async def run_one(
    client: Any, base_kwargs: dict[str, Any], strategy: str, pid: str, cat: str, text: str
) -> dict[str, Any]:
    req = dict(base_kwargs)
    req["messages"] = [
        {"role": "system", "content": system_prompt(strategy)},
        {"role": "user", "content": text},
    ]
    req["stream"] = True
    req["stream_options"] = {"include_usage": True}
    if strategy == "A":
        req["tools"] = [A_TOOL]
        req["tool_choice"] = "auto"
        req["parallel_tool_calls"] = False
    rec: dict[str, Any] = {"strategy": strategy, "id": pid, "category": cat}
    t0 = time.perf_counter()
    content, args, tool_name, finish, usage = "", "", None, None, None
    ttft = t_first_unit = None
    try:
        stream = await client.chat.completions.create(**req)
        async for chunk in stream:
            if getattr(chunk, "usage", None):
                usage = chunk.usage.model_dump()
            if not chunk.choices:
                continue
            ch = chunk.choices[0]
            d = ch.delta
            now = time.perf_counter() - t0
            if d and d.content:
                ttft = ttft or now
                content += d.content
                if t_first_unit is None and len(split_blocks(content)) >= 2:
                    t_first_unit = now  # first unit closed once a second one starts
            if d and d.tool_calls:
                ttft = ttft or now
                for tc in d.tool_calls:
                    if tc.function and tc.function.name:
                        tool_name = tc.function.name
                    if tc.function and tc.function.arguments:
                        args += tc.function.arguments
                if t_first_unit is None and first_unit_closed(args):
                    t_first_unit = now
            if ch.finish_reason:
                finish = ch.finish_reason
    except Exception as exc:  # recorded, not raised
        rec["error"] = f"{type(exc).__name__}: {redact(str(exc))}"
    rec.update(
        total_s=round(time.perf_counter() - t0, 2),
        ttft_s=round(ttft, 2) if ttft else None,
        first_unit_s=round(t_first_unit, 2) if t_first_unit else None,
        finish_reason=finish,
        usage=usage,
        content=content,
        tool_name=tool_name,
        tool_args_raw=args or None,
    )
    if t_first_unit is None and content and not args:
        rec["first_unit_s"] = rec["total_s"]  # single-unit answer: available at end
    return rec


# ---------------------------------------------------------------- analysis


def analyse(rec: dict[str, Any]) -> dict[str, Any]:
    m: dict[str, Any] = {}
    s = rec["strategy"]
    if s == "A" and rec.get("tool_args_raw"):
        m["tool_called"] = True
        try:
            parsed = json.loads(rec["tool_args_raw"])
            m["json_valid"] = True
            units = parsed.get("units", [])
            m["units"] = len(units)
            m["complete_flag"] = parsed.get("complete")
            m["key_terms"] = [t for u in units for t in u.get("key_terms", [])]
            md_all = "\n\n".join(u.get("markdown", "") for u in units)
            m["latex_control_chars"] = len(CONTROL.findall(md_all))
            m["maths_ok_units"] = sum(maths_ok(u.get("markdown", "")) for u in units)
            missing = [t for t in m["key_terms"] if t.lower() not in md_all.lower()]
            m["terms_not_in_text"] = len(missing)
            m["kinds"] = sorted({u.get("kind") for u in units})
        except json.JSONDecodeError as exc:
            m["json_valid"] = False
            m["json_error"] = str(exc)[:120]
        return m
    md = rec.get("content", "")
    if s == "A":
        m["tool_called"] = False
    if s == "B":
        v = validate_marks(md)
        m["key_terms"] = v["terms"]
        m["mark_problems"] = v["problems"]
        md = v["stripped"]
    blocks = split_blocks(md)
    m["units"] = len(blocks)
    m["unit_kinds"] = sorted({b["kind"] for b in blocks})
    m["maths_ok_units"] = sum(maths_ok(b["text"]) for b in blocks)
    m["chars"] = len(md)
    # a $$ block cut across units would leave odd $$ counts in some unit
    m["split_formula_units"] = sum(1 for b in blocks if b["text"].count("$$") % 2)
    return m


def looks_like_lesson(rec: dict[str, Any], m: dict[str, Any]) -> bool:
    if rec["strategy"] == "A":
        return bool(m.get("tool_called"))
    return m.get("units", 0) >= 4 and m.get("chars", 0) > 700


async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    client, base_kwargs, info = client_and_kwargs()
    (OUT / "config_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("config:", json.dumps(info))
    sem = asyncio.Semaphore(3)
    jobs = [(s, pid, cat, text) for s in ("baseline", "C", "B", "A") for pid, cat, text in PROMPTS]

    async def guarded(job: tuple[str, str, str, str]) -> dict[str, Any]:
        async with sem:
            return await run_one(client, base_kwargs, *job)

    records = await asyncio.gather(*(guarded(j) for j in jobs))
    rows = []
    for rec in records:
        m = analyse(rec)
        rec["metrics"] = m
        rec["became_lesson"] = looks_like_lesson(rec, m)
        rows.append(rec)
    (OUT / "raw.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in rows:
        m = r["metrics"]
        print(
            f"{r['strategy']:8} {r['id']:13} lesson={str(r['became_lesson']):5} units={m.get('units')!s:3} "
            f"ttft={r['ttft_s']} first_unit={r['first_unit_s']} total={r['total_s']} finish={r['finish_reason']} "
            f"out_tok={(r['usage'] or {}).get('completion_tokens')} in_tok={(r['usage'] or {}).get('prompt_tokens')} "
            f"mathsOK={m.get('maths_ok_units')}/{m.get('units')} "
            + (
                f"terms={m.get('key_terms')} probs={m.get('mark_problems')} "
                if r["strategy"] == "B"
                else ""
            )
            + (
                f"tool={m.get('tool_called')} json={m.get('json_valid')} ctrl={m.get('latex_control_chars')} kinds={m.get('kinds')} "
                if r["strategy"] == "A"
                else ""
            )
            + (f"ERR={r['error']}" if r.get("error") else "")
        )


if __name__ == "__main__":
    asyncio.run(main())
