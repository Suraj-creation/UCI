import test from "node:test";
import assert from "node:assert/strict";
import { anchorFrom, contiguousBlocks } from "../lib/reading-anchor";
import { readerActionFrom } from "../lib/reading-reader-action";

const rects = [
  [0.1, 0.2, 0.6, 0.22],
  [0.1, 0.22, 0.4, 0.24],
];

test("reads the anchor a reading tool attached to a shown passage", () => {
  const anchor = anchorFrom({
    id: "abc123:1:4:120-180",
    rects,
    occurrence: 2,
    occurrences: 3,
    match: "normalised",
    continuation: { locator: 5, rects: [[0.1, 0.05, 0.5, 0.07]] },
  });
  assert.ok(anchor);
  assert.equal(anchor.id, "abc123:1:4:120-180");
  assert.deepEqual(anchor.rects, rects);
  assert.equal(anchor.occurrence, 2);
  assert.equal(anchor.occurrences, 3);
  assert.equal(anchor.match, "normalised");
  assert.deepEqual(anchor.continuation, {
    locator: 5,
    rects: [[0.1, 0.05, 0.5, 0.07]],
  });
});

test("an anchor without usable rectangles is no anchor", () => {
  // No geometry means the reader has nothing it may draw from this payload.
  assert.equal(anchorFrom(null), null);
  assert.equal(anchorFrom("fig-3"), null);
  assert.equal(anchorFrom({ id: "x", rects: [] }), null);
  assert.equal(anchorFrom({ id: "x", rects: "everywhere" }), null);
});

test("malformed rectangles are dropped, not drawn", () => {
  const anchor = anchorFrom({
    rects: [
      [0.1, 0.2, 0.6, 0.22],
      [0.6, 0.2, 0.1, 0.22], // inverted
      [0.1, 0.2, 0.1, 0.22], // no width
      [-0.1, 0.2, 0.6, 0.22], // off the page
      [0.1, 0.2, 1.4, 0.22], // off the page
      [0.1, 0.2, 0.6], // not a rectangle
      ["a", "b", "c", "d"],
      [0.1, 0.2, Number.NaN, 0.22],
    ],
  });
  assert.deepEqual(anchor?.rects, [[0.1, 0.2, 0.6, 0.22]]);
  // Counts default to "the one match" rather than to nonsense.
  assert.equal(anchor?.occurrence, 1);
  assert.equal(anchor?.occurrences, 1);
  assert.equal(anchor?.match, "exact");
  assert.equal(anchor?.continuation, undefined);
});

test("a continuation needs a page and rectangles of its own", () => {
  const base = { rects };
  assert.equal(
    anchorFrom({ ...base, continuation: { locator: 0, rects } })?.continuation,
    undefined,
  );
  assert.equal(
    anchorFrom({ ...base, continuation: { locator: 5, rects: [] } })
      ?.continuation,
    undefined,
  );
});

test("the eager parser passes the anchor through for the lazy one to read", () => {
  const action = readerActionFrom({
    type: "tool_result",
    metadata: {
      tool_metadata: {
        material_id: "abc123",
        reader_action: "goto",
        locator: 4,
        quote: "the stated result",
        verified: true,
        grounding: "located",
        anchor: { id: "abc123:1:4:120-180", rects },
      },
    },
  });
  assert.deepEqual(anchorFrom(action?.anchor)?.rects, rects);
});

test("lines of one paragraph form one block", () => {
  const paragraph = [
    [0.1, 0.2, 0.9, 0.22],
    [0.1, 0.222, 0.9, 0.242],
    [0.1, 0.244, 0.5, 0.264],
  ] as [number, number, number, number][];
  assert.equal(contiguousBlocks(paragraph).length, 1);
});

test("a passage that crosses a column break is two blocks", () => {
  // Foot of the left column, then the head of the right one.
  const blocks = contiguousBlocks([
    [0.08, 0.9, 0.46, 0.92],
    [0.08, 0.922, 0.46, 0.942],
    [0.54, 0.1, 0.92, 0.12],
    [0.54, 0.122, 0.8, 0.142],
  ]);
  assert.deepEqual(
    blocks.map((block) => block.length),
    [2, 2],
  );
});

test("a passage split by a figure is two blocks even in one column", () => {
  const blocks = contiguousBlocks([
    [0.1, 0.2, 0.9, 0.22],
    [0.1, 0.5, 0.9, 0.52],
  ]);
  assert.equal(blocks.length, 2);
});
