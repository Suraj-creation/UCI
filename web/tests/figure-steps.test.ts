import test from "node:test";
import assert from "node:assert/strict";

import { type NarrationView, deriveFigureStep } from "../lib/figure-steps";

const UNITS = ["1-aaaaaaaa", "2-bbbbbbbb", "3-cccccccc"];
const key = (unitId: string, messageId = "2") => `s:${messageId}:${unitId}`;
const targets = (messageId = "2") =>
  [...UNITS, "4-dddddddd"].map((unitId) => ({ key: key(unitId, messageId), source: { messageId, unitId } }));

function view(over: Partial<NarrationView> & { states?: (string | undefined)[] } = {}): NarrationView {
  const { states = [], ...rest } = over;
  const progress: Record<string, { state: string }> = {};
  states.forEach((state, index) => {
    if (state) progress[key(UNITS[index])] = { state };
  });
  return { batch: { messageId: "2" }, homeTargets: targets(), progress, target: null, phase: "idle", ...rest };
}

test("reading mode, no coordinator or another message: the complete figure", () => {
  assert.equal(deriveFigureStep(UNITS, "2", null), null);
  assert.equal(deriveFigureStep(UNITS, null, view()), null);
  assert.equal(deriveFigureStep(UNITS, "2", view({ batch: null })), null);
  assert.equal(deriveFigureStep(UNITS, "2", view({ batch: { messageId: "9" } })), null);
  assert.equal(deriveFigureStep([], "2", view()), null);
});

test("narrating this message starts at step 1, before any clip has played", () => {
  assert.equal(deriveFigureStep(UNITS, "2", view()), 1);
  assert.equal(deriveFigureStep(UNITS, "2", view({ phase: "preparing" })), 1);
});

test("one step per unit clip: started, uncertain or active target", () => {
  assert.equal(deriveFigureStep(UNITS, "2", view({ states: ["completed", "started"] })), 2);
  assert.equal(deriveFigureStep(UNITS, "2", view({ states: ["completed", "uncertain"] })), 2);
  const active = { source: { messageId: "2", unitId: UNITS[2] } };
  assert.equal(deriveFigureStep(UNITS, "2", view({ states: ["completed", "completed"], target: active, phase: "synthesizing" })), 3);
  // A target on another message does not count.
  assert.equal(
    deriveFigureStep(UNITS, "2", view({ target: { source: { messageId: "9", unitId: UNITS[2] } }, phase: "playing" })),
    1,
  );
});

test("paused or stopped part-way keeps the current step", () => {
  for (const phase of ["paused", "stopped", "failed"]) {
    assert.equal(
      deriveFigureStep(UNITS, "2", view({ states: ["completed", "uncertain"], phase, target: { source: { messageId: "2", unitId: UNITS[1] } } })),
      2,
    );
  }
});

test("going back to an earlier unit never hides a later step", () => {
  const back = { source: { messageId: "2", unitId: UNITS[0] } };
  assert.equal(deriveFigureStep(UNITS, "2", view({ states: ["started", "completed"], target: back, phase: "playing" })), 2);
});

test("the last step's clip completed: the complete figure", () => {
  assert.equal(deriveFigureStep(UNITS, "2", view({ states: ["completed", "completed", "completed"] })), null);
});

test("progress of the same unit ids on another message is ignored", () => {
  const other = view({ homeTargets: [...targets(), ...targets("9")] });
  const progress = { [key(UNITS[2], "9")]: { state: "completed" } };
  assert.equal(deriveFigureStep(UNITS, "2", { ...other, progress }), 1);
});
