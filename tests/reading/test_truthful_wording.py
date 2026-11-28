"""What the model is told about a mark is what the server knows (milestone 2, criterion 8).

The server locates and marks a passage; whether it was drawn on a screen the
user was looking at only the browser knows, and it reports that later in a
receipt. So no tool result, tool description, redirect or playbook line may say
the user sees (or was shown) something. Checked two ways: every model-facing
string literal in the reading capability (docstrings and comments excluded),
the parsed playbooks in both languages, and the results the tools actually
produce in the reader and in chat. ``target_id`` rides on every goto and
annotate result.
"""

from __future__ import annotations

import ast
import asyncio
import dataclasses
from importlib import resources
from pathlib import Path
import re
from typing import Any

import pytest
import yaml

from deeptutor.capabilities.reading import MATERIAL_KWARG
from deeptutor.capabilities.reading.tools import (
    CHAT_ATTACHED_KWARG,
    ReaderAnnotateTool,
    ReaderGotoTool,
    ReadMaterialTool,
)
from deeptutor.reading import ReadingStore
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")

PACKAGE = Path(__file__).resolve().parents[2] / "deeptutor" / "capabilities" / "reading"

# Claims that the user sees, saw or was shown something. A pattern preceded
# by a negation ("say that you marked it, not that the user can see it",
# "不要说用户已经看到") is the rule against the claim, not the claim.
CLAIMS_EN = (
    r"\bis shown\b",
    r"\bwas shown\b",
    r"\bshown with\b",
    r"\byou can see\b",
    r"\bthe user (?:sees|saw|can see|will see|is seeing)\b",
    r"\b(?:they|the user) see the\b",
    r"\bso (?:they|the user) sees?\b",
    r"\bsees it\b",
    r"\bshown to the user\b",
    r"\bshown in the reader\b",
    r"\breader moved\b",
)
CLAIMS_ZH = (
    r"用户(?:会|能|就能|已经|已)?看到",
    r"让(?:用户|他们)[^。，；]*看到",
    r"已经展示",
    r"展示过",
)
NEGATIONS = ("not that", "never say", "do not say", "不要说", "别说")


def _claims(text: str) -> list[str]:
    found: list[str] = []
    for pattern in (*CLAIMS_EN, *CLAIMS_ZH):
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            before = text[max(0, match.start() - 24) : match.start()].lower()
            if any(negation in before for negation in NEGATIONS):
                continue
            found.append(text[max(0, match.start() - 40) : match.end() + 40])
    return found


def _docstring_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                ids.add(id(body[0].value))
    return ids


def _model_facing_literals(path: Path) -> list[str]:
    """Every string literal in the module except docstrings (f-string parts included)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip = _docstring_ids(tree)
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip
    ]


def _yaml_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _yaml_strings(item)]
    if isinstance(value, list):
        return [s for item in value for s in _yaml_strings(item)]
    return []


def test_the_patterns_catch_the_old_wording() -> None:
    # Guards the guard: the strings this milestone replaced are all claims.
    for old in (
        "The quote was verified and is shown with highlight.",
        "Reader moved to page 2.",
        "so the user sees it highlighted",
        "so they see the evidence as they read your answer",
        "Embedded images in the units above (shown in the reader pane; ",
        "用户的阅读器会滚动到那里并高亮，让他们边读你的回答边看到依据。",
        "即使之前某一轮已经展示过",
    ):
        assert _claims(old), old
    assert not _claims("say that you marked it, not that the user can see it")
    assert not _claims("要说“我标出了”，不要说用户已经看到。")


@pytest.mark.parametrize("path", sorted(PACKAGE.glob("*.py")), ids=lambda p: p.name)
def test_no_model_facing_literal_claims_the_user_sees(path: Path) -> None:
    offending = [claim for text in _model_facing_literals(path) for claim in _claims(text)]
    assert offending == []


@pytest.mark.parametrize("language", ["en", "zh"])
def test_no_playbook_line_claims_the_user_sees(language: str) -> None:
    text = (
        resources.files("deeptutor.capabilities.reading")
        .joinpath("prompts", language, "reading.yaml")
        .read_text(encoding="utf-8")
    )
    strings = _yaml_strings(yaml.safe_load(text))
    assert strings
    offending = [claim for value in strings for claim in _claims(value)]
    assert offending == []


# -- the results the tools produce ---------------------------------------------

PAGES = [
    "Chapter one. Sequence models process tokens one at a time.",
    "Chapter two. Transformers use scaled dot-product attention over all tokens.",
]
QUOTE = "Transformers use scaled dot-product attention over all tokens."


@pytest.fixture
def mid(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    source = tmp_path / "attention.pdf"
    doc = pymupdf.open()
    for body in PAGES:
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    doc.save(source)
    doc.close()
    yield ReadingStore().ingest(source).material_id
    PathService.reset_instance()


def _results(mid: str, chat: bool) -> list[Any]:
    base = {MATERIAL_KWARG: mid, **({CHAT_ATTACHED_KWARG: True} if chat else {})}

    async def run() -> list[Any]:
        return [
            await ReaderGotoTool().execute(**base, locator=2, quote=QUOTE),
            await ReaderGotoTool().execute(**base, locator=2, quote="words not in it"),
            await ReaderGotoTool().execute(**base, locator=1),
            await ReaderAnnotateTool().execute(**base, locator=2, quote=QUOTE),
            await ReadMaterialTool().execute(**base, locators="2"),
        ]

    return asyncio.run(run())


@pytest.mark.parametrize("chat", [False, True], ids=["reader", "chat"])
def test_produced_results_never_claim_the_user_sees(mid, chat: bool) -> None:
    results = _results(mid, chat)
    assert [claim for result in results for claim in _claims(result.content)] == []
    verified = results[0].content
    assert verified.startswith("Marked page 2 with highlight. The quote was verified")
    if chat:
        assert verified.endswith("A card with the marked passage is attached to your answer.")
    else:
        assert verified.endswith("The reader shows it when the user has the document open.")
    assert results[2].content.startswith("Pointed to page 1" if chat else "Pointed the reader")


def test_tool_descriptions_never_claim_the_user_sees() -> None:
    from deeptutor.capabilities.reading.tools import ReaderPresentTool

    for tool in (ReaderGotoTool(), ReaderAnnotateTool(), ReaderPresentTool(), ReadMaterialTool()):
        definition = tool.get_definition()
        texts = [definition.description, *(p.description for p in definition.parameters)]
        assert [claim for text in texts for claim in _claims(text)] == [], tool.name


def test_target_id_is_the_anchor_id_when_verified_and_the_page_otherwise(mid) -> None:
    goto, missed, bare, mark, _read = _results(mid, chat=True)
    revision = goto.metadata["material_revision"]
    assert goto.metadata["target_id"] == goto.metadata["anchor"]["id"]
    assert goto.metadata["target_id"].startswith(f"{mid}@{revision}#2:")
    assert mark.metadata["target_id"] == mark.metadata["anchor"]["id"]
    assert missed.metadata["target_id"] == f"{mid}@{revision}#2"
    assert bare.metadata["target_id"] == f"{mid}@{revision}#1"
    assert "anchor" not in bare.metadata


def test_annotate_without_an_anchor_takes_the_page_form(mid, monkeypatch) -> None:
    import deeptutor.reading as reading

    real = reading.verify_quote

    def no_anchor(*args, **kwargs):
        return dataclasses.replace(real(*args, **kwargs), anchor=None)

    monkeypatch.setattr(reading, "verify_quote", no_anchor)
    mark = asyncio.run(
        ReaderAnnotateTool().execute(**{MATERIAL_KWARG: mid}, locator=2, quote=QUOTE)
    )
    assert mark.metadata["verified"] is True and "anchor" not in mark.metadata
    assert mark.metadata["target_id"] == f"{mid}@{mark.metadata['material_revision']}#2"
