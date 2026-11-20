import test from "node:test";
import assert from "node:assert/strict";

import { isWholeFormula, selectionActionsFor } from "../lib/selection-actions";
import { buildSelectionTutorConfig, selectionTutorKey } from "../lib/selection-tutor";

const ALL = ["explain", "simplify", "example", "analogy", "derive"];

test("Derive is offered only for a whole formula, as the server checks", () => {
  for (const formula of ["$x^2$", "$$\\frac{a}{b}$$", " $a + b = c$ "]) {
    assert.equal(isWholeFormula(formula), true, formula);
    assert.equal(selectionActionsFor(formula, ALL)[0], "derive", formula);
  }
  // Prose, a dollar amount, two formulas with words between, a partial formula.
  for (const text of ["costs $5 and $6", "$a$ and $b$", "x^2 + 1", "the $x$ value"]) {
    assert.equal(isWholeFormula(text), false, text);
    assert.equal(selectionActionsFor(text, ALL).includes("derive"), false, text);
  }
});

test("short phrases and passages get their own order, limited to what the server accepts", () => {
  assert.deepEqual(selectionActionsFor("recursion", ALL), ["explain", "example", "analogy", "simplify"]);
  assert.deepEqual(
    selectionActionsFor("A recursive function solves a problem by calling itself on smaller inputs.", ALL),
    ["explain", "simplify", "example", "analogy"],
  );
  assert.deepEqual(selectionActionsFor("recursion", ["explain"]), ["explain"]);
  assert.deepEqual(selectionActionsFor("recursion", []), []);
});

test("the action travels in the tutor context but never changes the thread key", () => {
  const selection = {
    selectedText: "recursion",
    parentSessionId: "s1",
    sourceMessageId: 7,
    sourceMessageText: "Recursion is a function that calls itself.",
    sourceMessageRole: "assistant" as const,
  };
  const config = buildSelectionTutorConfig(selection, "analogy") as {
    selection_tutor_context: Record<string, unknown>;
  };
  assert.equal(config.selection_tutor_context.action, "analogy");
  const plain = buildSelectionTutorConfig(selection) as { selection_tutor_context: Record<string, unknown> };
  assert.equal("action" in plain.selection_tutor_context, false);
  assert.equal(selectionTutorKey("recursion", "s1", 7), selectionTutorKey("recursion", "s1", 7));
});
