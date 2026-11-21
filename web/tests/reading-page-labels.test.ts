import assert from "node:assert/strict";
import test from "node:test";
import { labelFor, runsFrom, runsOfMaterial } from "../lib/reading-page-labels";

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
