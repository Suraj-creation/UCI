import test from "node:test";
import assert from "node:assert/strict";
import {
  READING_WORKSPACE_MODE,
  getReadingAsk,
  getReadingTurnState,
  normalizeReadingMaterialId,
  normalizeReadingMaterialRevision,
  readingTurnFields,
  resetReadingTurnState,
  setReadingAsk,
  setReadingMaterial,
  setReadingViewport,
  setReadingWorkspace,
  subscribeReadingAsk,
  type ReadingAsk,
} from "../lib/reading-turn-state";

test.beforeEach(() => resetReadingTurnState());

test("normalizes persisted reading material ids and rejects unsafe values", () => {
  assert.equal(
    normalizeReadingMaterialId(" 0123456789ABCDEF "),
    "0123456789abcdef",
  );
  assert.equal(normalizeReadingMaterialId("../../etc/passwd"), null);
  assert.equal(normalizeReadingMaterialId("0123"), null);
  assert.equal(normalizeReadingMaterialId(null), null);
});

test("accepts catalog-minted rm_ material ids", () => {
  assert.equal(
    normalizeReadingMaterialId("rm_6e2e838e6381"),
    "rm_6e2e838e6381",
  );
  assert.equal(normalizeReadingMaterialId("rm_short"), null);
  assert.equal(normalizeReadingMaterialId("rm_6e2e838e63811"), null);
});

test("normalizes immutable material revisions", () => {
  assert.equal(normalizeReadingMaterialRevision(3), 3);
  assert.equal(normalizeReadingMaterialRevision("4"), 4);
  assert.equal(normalizeReadingMaterialRevision(0), null);
  assert.equal(normalizeReadingMaterialRevision(1.5), null);
  assert.equal(normalizeReadingMaterialRevision("nope"), null);
});

test("carries the document and viewport for every action inside reading", () => {
  setReadingMaterial("d138eacaad029843", 4);
  setReadingViewport({ locator: 3, selection: "attention" });

  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE), {
    reading_material_id: "d138eacaad029843",
    reading_material_revision: 4,
    reading_viewport: { locator: 3, selection: "attention" },
  });
});

// Regression: the open document lives in a provider mounted in the workspace
// layout, so it survives a mode switch AND a new session. Keying only on "is a
// document open" attached the reader to every later turn — a brand-new chat
// session would open with "I see you're reading …" and cite pages from a
// document the user had moved on from.
test("changing the per-turn action does not detach the reading workspace", () => {
  setReadingMaterial("d138eacaad029843");
  setReadingViewport({ locator: 3 });

  for (const capability of ["", "deep_solve", "deep_research", "visualize"]) {
    assert.deepEqual(
      readingTurnFields(READING_WORKSPACE_MODE),
      {
        reading_material_id: "d138eacaad029843",
        reading_viewport: { locator: 3 },
      },
      capability,
    );
  }
});

test("carries nothing when the workspace mode is absent", () => {
  setReadingMaterial("d138eacaad029843");
  assert.deepEqual(readingTurnFields(null), {});
  assert.deepEqual(readingTurnFields(undefined), {});
});

test("leaving the reading workspace stops carrying its document", () => {
  setReadingMaterial("d138eacaad029843");
  setReadingViewport({ locator: 7 });

  assert.deepEqual(readingTurnFields(null), {});
  // The reader cell remains intact so returning to the workspace resumes it.
  assert.equal(getReadingTurnState().materialId, "d138eacaad029843");
  assert.equal(
    readingTurnFields(READING_WORKSPACE_MODE).reading_viewport?.locator,
    7,
  );
});

test("carries nothing in reading mode with no document open", () => {
  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE), {});
});

test("closing the document clears its viewport too", () => {
  setReadingMaterial("d138eacaad029843");
  setReadingViewport({ locator: 9, selection: "x" });
  setReadingMaterial(null);

  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE), {});
  assert.deepEqual(getReadingTurnState(), {
    workspaceId: null,
    materialId: null,
    materialRevision: null,
    locator: 0,
    selection: "",
    timeSeconds: null,
  });
});

test("carries the private workspace and clears it independently", () => {
  setReadingWorkspace("workspace_123");
  setReadingMaterial("d138eacaad029843");

  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE), {
    reading_workspace_id: "workspace_123",
    reading_material_id: "d138eacaad029843",
  });

  setReadingWorkspace(null);
  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE), {});
  assert.deepEqual(getReadingTurnState(), {
    workspaceId: null,
    materialId: null,
    materialRevision: null,
    locator: 0,
    selection: "",
    timeSeconds: null,
  });
});

test("a viewport with no locator or selection is omitted, not sent empty", () => {
  setReadingMaterial("d138eacaad029843");
  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE), {
    reading_material_id: "d138eacaad029843",
  });
});

test("nonsense viewport values are ignored", () => {
  setReadingMaterial("d138eacaad029843");
  setReadingViewport({ locator: -3 });
  assert.equal(
    readingTurnFields(READING_WORKSPACE_MODE).reading_viewport,
    undefined,
  );
  setReadingViewport({ locator: 2.7 });
  assert.equal(
    readingTurnFields(READING_WORKSPACE_MODE).reading_viewport?.locator,
    2,
  );
});

test("carries precise media time, including the beginning", () => {
  setReadingMaterial("d138eacaad029843");
  setReadingViewport({ locator: 2, timeSeconds: 62.5 });
  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE).reading_viewport, {
    locator: 2,
    time_seconds: 62.5,
  });

  setReadingViewport({ timeSeconds: 0 });
  assert.equal(
    readingTurnFields(READING_WORKSPACE_MODE).reading_viewport?.time_seconds,
    0,
  );
});

// "Ask about this" in chat: the passage asked about in the chat's document
// panel, sent once, only with a plain chat turn of the conversation it was
// asked in (milestone 2, criterion 10).
const asked = (sessionId = "s1"): ReadingAsk => ({
  sessionId,
  page: "12",
  fields: {
    reading_material_id: "d138eacaad029843",
    reading_material_revision: 2,
    reading_viewport: { locator: 3, selection: "Episodic memory is the memory of events." },
  },
});

test("an asked passage goes once, with a plain chat turn of its own conversation", () => {
  const passage = asked();
  setReadingAsk(passage);

  assert.deepEqual(readingTurnFields(null, "s1"), passage.fields);
  // Consumed by that send: the next chat turn carries nothing.
  assert.equal(getReadingAsk(), null);
  assert.deepEqual(readingTurnFields(null, "s1"), {});
  assert.deepEqual(readingTurnFields(undefined, "s1"), {});
});

test("an asked passage never reaches another conversation, checked at send time", () => {
  setReadingAsk(asked("s1"));

  assert.deepEqual(readingTurnFields(null, "s2"), {});
  // A draft (no session yet) is not the conversation it was asked in either.
  assert.deepEqual(readingTurnFields(null, null), {});
  assert.deepEqual(readingTurnFields(null, ""), {});
  assert.deepEqual(readingTurnFields(null), {});
  // Not consumed by a turn it did not ride on.
  assert.equal(getReadingAsk()?.sessionId, "s1");
  assert.equal(readingTurnFields(null, "s1").reading_material_id, "d138eacaad029843");
});

test("a turn that would not read the passage leaves it for the next chat turn", () => {
  // The chat adapter passes no session for another capability or a lesson.
  setReadingAsk(asked());
  assert.deepEqual(readingTurnFields(null, null), {});
  assert.notEqual(getReadingAsk(), null);
});

test("an asked passage is only for plain chat: workspace modes keep their own rules", () => {
  setReadingAsk(asked());
  setReadingMaterial("aaaaaaaaaaaaaaaa");
  setReadingViewport({ locator: 7 });

  // Mastery mounts the chat panel too, but its turns never carry the passage.
  assert.deepEqual(readingTurnFields("mastery_path", "s1"), {});
  // The reading workspace sends its own reader, not the chat's asked passage.
  assert.deepEqual(readingTurnFields(READING_WORKSPACE_MODE, "s1"), {
    reading_material_id: "aaaaaaaaaaaaaaaa",
    reading_viewport: { locator: 7 },
  });
  assert.notEqual(getReadingAsk(), null);
  // And the open reader's cell never leaks into plain chat.
  setReadingAsk(null);
  assert.deepEqual(readingTurnFields(null, "s1"), {});
});

test("the chip hears every change: set, removed, and consumed by a send", () => {
  let calls = 0;
  const stop = subscribeReadingAsk(() => {
    calls += 1;
  });
  const passage = asked();
  setReadingAsk(passage);
  setReadingAsk(passage); // unchanged: no notification
  assert.equal(calls, 1);
  assert.equal(getReadingAsk(), passage); // the stored object, a stable snapshot
  setReadingAsk(null); // the chip's remove button
  assert.equal(calls, 2);
  setReadingAsk(asked());
  readingTurnFields(null, "s1"); // consumed by the send
  assert.equal(calls, 4);
  stop();
  setReadingAsk(asked());
  assert.equal(calls, 4);
});

test("resetting the reader state drops an asked passage", () => {
  setReadingAsk(asked());
  resetReadingTurnState();
  assert.equal(getReadingAsk(), null);
});
