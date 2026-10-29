import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";

import {
  lessonUnitsMetadata,
  reconcileUnits,
  sliceByCodePoints,
  splitUnits,
  unitId,
  validateLessonUnits,
  type LessonUnitsMeta,
} from "../lib/lesson-units";

// Shared with tests/capabilities/test_lesson_units.py (AT1, AT15).
const fixtures = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_units_cases.json"), "utf8"),
) as { cases: { name: string; content: string; expected: LessonUnitsMeta }[] };

for (const { name, content, expected } of fixtures.cases) {
  test(`lesson units parity: ${name}`, () => {
    assert.deepEqual(lessonUnitsMetadata(content), expected);
    if (expected.status === "ok") {
      assert.deepEqual(validateLessonUnits(expected, content), { ok: true, units: expected.units });
    }
  });
}

test("sliceByCodePoints returns the Python slice for astral characters", () => {
  const content = "𝑥 is a variable 😀.\n\nNext";
  const [first] = splitUnits(content);
  assert.equal(sliceByCodePoints(content, first.start, first.end), "𝑥 is a variable 😀.");
  assert.equal(sliceByCodePoints(content, 0, 1), "𝑥");
});

test("ids ignore whitespace, think tags and zh emphasis spacing", () => {
  assert.equal(unitId(1, "  **重点**是递归。\n"), unitId(1, "**重点** 是递归。"));
  assert.equal(unitId(2, "<think>plan</think>Answer."), unitId(2, "Answer."));
});

test("validation rejects malformed server units (AT20)", () => {
  const content = "One.\n\nTwo.";
  const good = lessonUnitsMetadata(content);
  const bad = (units: unknown) => validateLessonUnits({ ...good, units }, content);
  assert.equal(validateLessonUnits({ ...good, v: "lu9" }, content).ok, false);
  assert.equal(validateLessonUnits({ ...good, status: "fallback" }, content).ok, false);
  assert.equal(bad([good.units[0]]).ok, false); // "Two." uncovered
  assert.equal(bad([good.units[1], good.units[0]]).ok, false); // out of order
  assert.equal(bad([good.units[0], { ...good.units[1], end: 99 }]).ok, false);
  assert.equal(bad([good.units[0], { ...good.units[1], id: good.units[0].id }]).ok, false);
});

test("reconcile matches equal id lists and rebuilds otherwise", () => {
  const live = splitUnits("## A\n\nText.\n\nNext: B");
  assert.equal(reconcileUnits(live, splitUnits("## A\n\nText.\n\nNext: B\n")), "match");
  assert.equal(reconcileUnits(live, splitUnits("## A\n\nText!\n\nNext: B")), "rebuild");
});
