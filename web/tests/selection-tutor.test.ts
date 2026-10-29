import test from "node:test";
import assert from "node:assert/strict";
import {
  buildSelectionTutorConfig,
  extractTexAnnotationFromHtml,
  findExplorationForSelection,
  normalizeSelectedText,
  selectionTutorKey,
  wrapLatexSource,
} from "../lib/selection-tutor";

test("normalizes selected chat text without flattening paragraphs", () => {
  assert.equal(
    normalizeSelectedText("  first   line\r\n\r\n\r\n second\tline  "),
    "first line\n\nsecond line",
  );
});

test("selection tutor keys are stable per passage and parent session", () => {
  const a = selectionTutorKey("rc", "session-a", 42);
  assert.equal(a, selectionTutorKey("rc", "session-a", 42));
  assert.notEqual(a, selectionTutorKey("rc", "session-b", 42));
  assert.notEqual(a, selectionTutorKey("rc", "session-a", 43));
  assert.notEqual(a, selectionTutorKey("wait() blocks", "session-a", 42));
});

test("builds selected text context with its containing message", () => {
  assert.deepEqual(
    buildSelectionTutorConfig({
      selectedText: "  rc ",
      parentSessionId: "parent-1",
      sourceMessageId: 42,
      sourceMessageText:
        "int rc = fork();\n父进程中的 rc 是子进程 PID，子进程中的 rc 是 0。",
      sourceMessageRole: "assistant",
    }),
    {
      selection_tutor_context: {
        selected_text: "rc",
        parent_session_id: "parent-1",
        source_message_id: 42,
        source_message_text:
          "int rc = fork();\n父进程中的 rc 是子进程 PID，子进程中的 rc 是 0。",
        source_message_role: "assistant",
      },
    },
  );
});

test("unit fields are sent only when present and split the tab key", () => {
  const base = {
    selectedText: "rc",
    parentSessionId: "p",
    sourceMessageId: 42,
    sourceMessageText: "rc",
    sourceMessageRole: "assistant" as const,
  };
  const free = buildSelectionTutorConfig(base).selection_tutor_context as Record<string, unknown>;
  assert.ok(!("unit_id" in free) && !("unit_hash" in free) && !("unit_contract" in free));
  const unit = buildSelectionTutorConfig({
    ...base, unitContract: "lu1", unitId: "3-a1b2c3d4", unitHash: "f".repeat(64),
  }).selection_tutor_context as Record<string, unknown>;
  assert.equal(unit.unit_contract, "lu1");
  assert.equal(unit.unit_id, "3-a1b2c3d4");
  assert.equal(unit.unit_hash, "f".repeat(64));
  assert.equal(selectionTutorKey("rc", "p", 42), selectionTutorKey("rc", "p", 42, null));
  assert.notEqual(selectionTutorKey("rc", "p", 42), selectionTutorKey("rc", "p", 42, "3-a1b2c3d4"));
});

test("finds the existing exploration by source message, quote and unit", () => {
  const row = (id: string, mid: number | null, quote: string, unit: string | null = null) => ({
    session_id: id,
    anchor: { source_message_id: mid, quote, unit_id: unit },
  });
  const rows = [row("a", 1, "rc"), row("b", 2, "rc"), row("c", 2, "x", "1-aaaaaaaa")];
  assert.equal(findExplorationForSelection(rows, { selectedText: " rc ", sourceMessageId: 2 })?.session_id, "b");
  assert.equal(findExplorationForSelection(rows, { selectedText: "rc", sourceMessageId: 3 }), undefined);
  assert.equal(findExplorationForSelection(rows, { selectedText: "x", sourceMessageId: 2 }), undefined);
  assert.equal(findExplorationForSelection(rows, { selectedText: "x", sourceMessageId: 2, unitId: "1-aaaaaaaa" })?.session_id, "c");
  const long = "y".repeat(600);
  assert.equal(findExplorationForSelection([row("d", 5, "y".repeat(500))], { selectedText: long, sourceMessageId: 5 })?.session_id, "d");
});

test("wrapLatexSource matches Markdown math delimiters", () => {
  assert.equal(wrapLatexSource("a^2", false), "$a^2$");
  assert.equal(
    wrapLatexSource("I(\\theta) = a^2", true),
    "$$I(\\theta) = a^2$$",
  );
});

test("KaTeX annotation remaps to math that grounds in Markdown source", () => {
  const tex = "I(\\theta) = a^2 \\cdot P(\\theta) \\cdot (1 - P(\\theta))";
  const html = `<span class="katex"><span class="katex-mathml"><math><semantics><annotation encoding="application/x-tex">${tex}</annotation></semantics></math></span><span class="katex-html">I(θ)=a²</span></span>`;
  assert.equal(extractTexAnnotationFromHtml(html), tex);

  const source = `$$${tex}$$`;
  const selected = wrapLatexSource(
    extractTexAnnotationFromHtml(html) ?? "",
    true,
  );
  assert.equal(selected, source);
  assert.ok(source.includes(selected));
});
