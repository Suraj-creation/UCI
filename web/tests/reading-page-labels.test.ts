import assert from "node:assert/strict";
import test from "node:test";
import { labelFor, resolvePageInput, runsFrom, runsOfMaterial } from "../lib/reading-page-labels";

test("plain page entry prefers a printed match, even beyond the PDF page count", () => {
  const runs = runsFrom([[11, 16, 10], [40, 60, 100]]);
  assert.deepEqual(resolvePageInput(" 24 ", 60, runs), [14]);
  assert.deepEqual(resolvePageInput("150", 60, runs), [50]);
  assert.deepEqual(resolvePageInput("30", 60, runs), [30]);
  assert.deepEqual(resolvePageInput("30", 60, []), [30]);
  assert.deepEqual(resolvePageInput("#24", 60, runs), [24]);
  assert.deepEqual(resolvePageInput("#150", 60, runs), []);
});

test("repeated printed pages return distinct PDF choices in reading order", () => {
  const runs = runsFrom([[31, 40, -30], [11, 20, -10], [11, 20, -10]]);
  assert.deepEqual(resolvePageInput("4", 40, runs), [14, 34]);
  assert.deepEqual(resolvePageInput("#4", 40, runs), [4]);
});

test("invalid or out-of-range entries have no destination", () => {
  for (const value of ["", "0", "#0", "#21", "21", "-1", "1.2", "2a", "1e1", "##4"]) {
    assert.deepEqual(resolvePageInput(value, 20, []), []);
  }
  assert.deepEqual(resolvePageInput("120", 10, runsFrom([[1, 50, 100]])), []);
});

test("a run labels the pages inside it and nothing outside", () => {
  const runs = runsFrom([[10, 20, 272]]);
  assert.equal(labelFor(runs, 10), "282");
  assert.equal(labelFor(runs, 20), "292");
  assert.equal(labelFor(runs, 9), "");
  assert.equal(labelFor(runs, 21), "");
  assert.equal(labelFor([], 5), "");
});

test("several runs; printed numbers may repeat across runs", () => {
  const runs = runsFrom([
    [1, 100, 0],
    [101, 200, -100],
  ]);
  assert.equal(labelFor(runs, 50), "50");
  assert.equal(labelFor(runs, 150), "50");
  assert.equal(labelFor(runsFrom([[276, 276, 272]]), 276), "548");
});

test("malformed input is dropped", () => {
  assert.deepEqual(runsFrom(null), []);
  assert.deepEqual(runsFrom("x"), []);
  assert.deepEqual(
    runsFrom([[1, 2], [0, 5, 1], [5, 4, 0], [1.5, 3, 0], ["1", 2, 0], [1, 2, 3, 4], null, [3, 4, 1]]),
    [[3, 4, 1]],
  );
  assert.deepEqual(runsOfMaterial(undefined), []);
  assert.deepEqual(runsOfMaterial({ page_label_runs: [[1, 2, 3]] }), [[1, 2, 3]]);
});
