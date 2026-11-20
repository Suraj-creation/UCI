import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";

import {
  ARROW_Y, BOX_H, BOX_W, GAP_X, GAP_Y, LANE_GAP, LINE_H, NOTCH, PAD, POINT, ROW_H,
  figureTextLines, lanesTextLines, layoutFigure, layoutLanes, nodeOutline,
} from "../lib/figure-layout";
import { type FlowRecord, type LanesRecord, validateLessonFigures, widthUnits, wrapLabel } from "../lib/lesson-figures";
import { lessonUnitsMetadata, validateLessonUnits } from "../lib/lesson-units";

// Shared with tests/capabilities/test_lesson_figures.py: same cases, same expected reason codes.
const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as {
  contents: Record<string, string>;
  units: Record<string, Record<string, [string, string]>>;
  cases: { name: string; content: string; figures: unknown; expect: { accepted: number[]; rejected: [number, string][] } }[];
};

function unitsOf(content: string) {
  const checked = validateLessonUnits(lessonUnitsMetadata(content), content);
  return checked.ok ? checked.units : null;
}

test("fixture unit ids and hashes match the TypeScript splitter", () => {
  for (const [key, kinds] of Object.entries(data.units)) {
    const content = data.contents[key];
    const units = unitsOf(content);
    assert.ok(units);
    Object.entries(kinds).forEach(([kind, [id]], index) => {
      assert.equal(units[index].id, id);
      assert.equal(units[index].kind === "next", kind === "next");
    });
  }
});

for (const testCase of data.cases) {
  test(`figure parity: ${testCase.name}`, () => {
    const content = data.contents[testCase.content];
    const { accepted, rejected } = validateLessonFigures(testCase.figures, content, unitsOf(content));
    assert.deepEqual(
      rejected.map((r) => [r.index, r.reason]),
      testCase.expect.rejected,
    );
    assert.equal(accepted.length, testCase.expect.accepted.length);
  });
}

test("the validator never throws on hostile input", () => {
  const content = data.contents.c1;
  const circular: Record<string, unknown> = {};
  circular.self = circular;
  for (const hostile of [undefined, null, 1, "x", [null], [[]], [{ v: [] }], [circular], { a: { b: [] } }]) {
    const { accepted, rejected } = validateLessonFigures(hostile, content, unitsOf(content));
    assert.equal(accepted.length, 0);
    assert.ok(rejected.length > 0);
  }
});

test("wrapLabel is a greedy two-line wrap", () => {
  assert.deepEqual(wrapLabel("Light energy"), ["Light energy"]);
  assert.deepEqual(wrapLabel("Carbon dioxide and water"), ["Carbon dioxide and", "water"]);
  assert.equal(wrapLabel("a".repeat(19)), null);
  assert.equal(wrapLabel("aaaaaaaaaaa bbbbbbbbbbb ccccccccccc"), null);
  // Wide (CJK) characters count 2 units: nine fit a line, ten do not.
  assert.deepEqual(wrapLabel("植物通过叶绿体把光"), ["植物通过叶绿体把光"]);
  assert.equal(wrapLabel("植物通过叶绿体把光能"), null);
  assert.equal(widthUnits("光能 ab"), 7);
});

const good = data.cases.find((c) => c.name === "valid_figure")!.figures as FlowRecord[];
const plan = good[0].plan;

test("layout is deterministic and pinned for the fixture plan", () => {
  const layout = layoutFigure(plan);
  assert.deepEqual(layout, layoutFigure(structuredClone(plan)));
  assert.equal(layout.width, 2 * PAD + 3 * BOX_W + 2 * GAP_X);
  assert.equal(layout.height, 2 * PAD + 2 * BOX_H + GAP_Y);
  const at = Object.fromEntries(layout.nodes.map((n) => [n.id, [n.x, n.y]]));
  // Column 0 has two rows, column 1 one (centred), column 2 two rows.
  assert.deepEqual(at.n1, [16, 16]);
  assert.deepEqual(at.n2, [16, 88]);
  assert.deepEqual(at.n3, [224, 52]);
  assert.deepEqual(at.n4, [432, 16]);
  assert.deepEqual(at.n5, [432, 88]);
  assert.deepEqual(layout.nodes.find((n) => n.id === "n1")!.lines, ["Light energy"]);
  assert.deepEqual(layout.edges[0], { from: "n1", to: "n3", x1: 168, y1: 40, x2: 224, y2: 76 });
});

test("layout invariants hold for every accepted fixture plan: in bounds, no overlap, edges stay in the gaps", () => {
  const plans = data.cases
    .filter((c) => c.expect.accepted.length)
    .flatMap((c) => (c.figures as FlowRecord[]).filter((f) => f.template === "process_flow_v1").map((f) => f.plan));
  assert.ok(plans.length >= 3);
  for (const p of plans) {
    const layout = layoutFigure(p);
    for (const a of layout.nodes) {
      assert.ok(a.x >= 0 && a.y >= 0 && a.x + BOX_W <= layout.width && a.y + BOX_H <= layout.height);
      for (const b of layout.nodes) {
        if (a.id >= b.id) continue;
        const apart = a.x + BOX_W <= b.x || b.x + BOX_W <= a.x || a.y + BOX_H <= b.y || b.y + BOX_H <= a.y;
        assert.ok(apart, `${a.id} overlaps ${b.id}`);
      }
    }
    for (const e of layout.edges) {
      assert.equal(e.x2 - e.x1, GAP_X);
    }
  }
});

test("the text version names every node, in edge order, from the same plan as the drawing", () => {
  const lines = figureTextLines(plan, (from, to) => `${from} -> ${to}`);
  assert.deepEqual(lines, [
    "Light energy -> Chloroplast",
    "Water -> Chloroplast",
    "Chloroplast -> Glucose",
    "Chloroplast -> Oxygen",
  ]);
  const named = new Set(lines.join(" -> ").split(" -> "));
  for (const node of plan.nodes) assert.ok(named.has(node.label));
});

const roles = data.cases.find((c) => c.name === "valid_roles_photosynthesis")!.figures as FlowRecord[];

test("role outlines are pinned and stay inside the box, so roles never move a node or an edge", () => {
  const withRoles = layoutFigure(roles[0].plan);
  const without = layoutFigure({ ...roles[0].plan, nodes: roles[0].plan.nodes.map(({ role: _role, ...rest }) => rest) });
  assert.deepEqual(withRoles.edges, without.edges);
  assert.deepEqual(withRoles.nodes.map(({ role: _role, ...rest }) => rest), without.nodes);
  const input = withRoles.nodes.find((n) => n.role === "input")!;
  assert.deepEqual(nodeOutline(input), {
    points: `${input.x},${input.y} ${input.x + BOX_W},${input.y} ${input.x + BOX_W},${input.y + BOX_H} ${input.x},${input.y + BOX_H} ${input.x + NOTCH},${input.y + BOX_H / 2}`,
    textX: input.x + (BOX_W + NOTCH) / 2,
    fit: BOX_W - 16 - NOTCH,
  });
  const output = withRoles.nodes.find((n) => n.role === "output")!;
  assert.equal(nodeOutline(output).points, `${output.x},${output.y} ${output.x + BOX_W - POINT},${output.y} ${output.x + BOX_W},${output.y + BOX_H / 2} ${output.x + BOX_W - POINT},${output.y + BOX_H} ${output.x},${output.y + BOX_H}`);
  for (const n of withRoles.nodes.filter((n) => n.role !== "input" && n.role !== "output")) {
    assert.deepEqual(nodeOutline(n), { points: null, textX: n.x + BOX_W / 2, fit: BOX_W - 16 });
  }
});

test("the text version names a role once, at its first mention, and only when a role is set", () => {
  const lines = figureTextLines(roles[0].plan, (from, to) => `${from} -> ${to}`, (label, role) => `${label} [${role}]`);
  assert.deepEqual(lines, [
    "CO₂ [input] -> Photosynthesis [process]",
    "Water [input] -> Photosynthesis",
    "Light energy [input] -> Photosynthesis",
    "Photosynthesis -> Glucose [output]",
    "Photosynthesis -> Oxygen [output]",
  ]);
  assert.deepEqual(figureTextLines(plan, (from, to) => `${from} -> ${to}`, () => "never"), figureTextLines(plan, (from, to) => `${from} -> ${to}`));
});

const tcp = (data.cases.find((c) => c.name === "valid_lanes_steps_tcp")!.figures as LanesRecord[])[0];

test("lanes layout is deterministic and pinned: equal lane spacing, one row per message, arrows lifeline to lifeline", () => {
  const layout = layoutLanes(tcp.plan);
  assert.deepEqual(layout, layoutLanes(structuredClone(tcp.plan)));
  assert.deepEqual(layout.lanes.map((l) => l.x), [PAD + BOX_W / 2, PAD + BOX_W / 2 + LANE_GAP]);
  assert.equal(layout.width, 2 * PAD + BOX_W + LANE_GAP);
  const top = PAD + BOX_H + GAP_Y / 2;
  assert.deepEqual(layout.messages.map((m) => [m.id, m.x1, m.x2, m.y]), [
    ["m1", 92, 300, top + ARROW_Y],
    ["m2", 300, 92, top + ROW_H + ARROW_Y],
    ["m3", 92, 300, top + 2 * ROW_H + ARROW_Y],
  ]);
  assert.equal(layout.height, top + 3 * ROW_H + PAD / 2);
  assert.ok(layout.lifeline.y2 >= layout.messages[2].y + 14, "lifelines reach past the last arrow and its mark");
});

test("lanes layout invariants for every accepted lanes fixture: no overlap between heads, rows or labels", () => {
  const plans = data.cases
    .filter((c) => c.expect.accepted.length)
    .flatMap((c) => (c.figures as LanesRecord[]).filter((f) => f.template === "sequence_lanes_v1").map((f) => f.plan));
  assert.ok(plans.length >= 4);
  for (const p of plans) {
    const layout = layoutLanes(p);
    // Heading boxes sit side by side with a gap, inside the figure.
    layout.lanes.forEach((lane, i) => {
      assert.ok(lane.x - BOX_W / 2 >= 0 && lane.x + BOX_W / 2 <= layout.width);
      if (i) assert.equal(lane.x - layout.lanes[i - 1].x, LANE_GAP);
    });
    layout.messages.forEach((m, row) => {
      // Arrow ends sit on two different lifelines; direction follows from -> to.
      const from = layout.lanes.find((l) => l.id === m.from)!.x;
      const to = layout.lanes.find((l) => l.id === m.to)!.x;
      assert.deepEqual([m.x1, m.x2], [from, to]);
      assert.notEqual(m.x1, m.x2);
      // The label block (at most two lines above the arrow) stays inside its own row and
      // below the headings, so rows never overlap.
      const labelTop = m.y - 6 - (m.lines.length - 1) * LINE_H - 13;
      const rowTop = PAD + BOX_H + GAP_Y / 2 + row * ROW_H;
      assert.ok(labelTop >= rowTop, `${m.id} label leaves its row`);
      // The "New" mark under the arrow (baseline +14, about 3 below) clears the next row's tallest label.
      const nextLabelTop = rowTop + ROW_H + ARROW_Y - 6 - LINE_H - 13;
      assert.ok(m.y + 17 <= nextLabelTop, `${m.id} mark reaches the next label`);
      // A label line may use the span between the arrow ends, less a margin.
      assert.equal(m.fit, Math.abs(m.x2 - m.x1) - 24);
    });
  }
});

test("the lanes text version says who sends what to whom, in message order", () => {
  assert.deepEqual(lanesTextLines(tcp.plan, (from, message, to) => `${from} sends ${message} to ${to}`), [
    "client sends SYN to server",
    "server sends SYN-ACK to client",
    "client sends ACK to server",
  ]);
});
