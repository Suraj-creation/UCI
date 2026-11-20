import test from "node:test";
import assert from "node:assert/strict";
import {
  passageColumn,
  passageZoomFactor,
  type PageRect,
} from "../lib/reading-passage-zoom";

// A single-column page: text lines run from x=0.12 to x=0.88.
const lines: PageRect[] = Array.from({ length: 30 }, (_, i) => [
  0.12,
  0.1 + i * 0.025,
  0.88,
  0.1 + i * 0.025 + 0.015,
]);

test("the column is the lines around the passage, not the quote", () => {
  // A quote that starts mid-line and ends mid-line on the next.
  const quote: PageRect[] = [
    [0.55, 0.4, 0.88, 0.415],
    [0.12, 0.425, 0.4, 0.44],
  ];
  const column = passageColumn(quote, lines);
  assert.ok(column.x0 <= 0.12 && column.x1 >= 0.88);
  // Context above and below the passage.
  assert.ok(column.y0 < 0.4 && column.y1 > 0.44);
});

test("in a narrow panel a full-width column is not zoomed (no clipping)", () => {
  const column = passageColumn([[0.4, 0.4, 0.6, 0.415]], lines);
  // 520px panel: fit-width ~472px, usable ~464px.
  const factor = passageZoomFactor({
    column,
    fitWidth: 472,
    availableWidth: 464,
    availableHeight: 700,
    ratio: 1.414,
  });
  const columnPx = (column.x1 - column.x0) * 472 * factor;
  assert.ok(columnPx <= 464 + 0.5, `column ${columnPx}px must fit`);
  assert.ok(factor < 1.4);
});

test("a narrow column (two-column paper) zooms until the column fills the view", () => {
  const leftColumn: PageRect[] = Array.from({ length: 30 }, (_, i) => [
    0.08,
    0.1 + i * 0.025,
    0.47,
    0.1 + i * 0.025 + 0.015,
  ]);
  const column = passageColumn([[0.1, 0.5, 0.45, 0.515]], leftColumn);
  const factor = passageZoomFactor({
    column,
    fitWidth: 1000,
    availableWidth: 992,
    availableHeight: 800,
    ratio: 1.414,
  });
  assert.ok(factor > 1.8 && factor <= 3);
  assert.ok((column.x1 - column.x0) * 1000 * factor <= 992 + 0.5);
});

test("never shrinks below fit-width", () => {
  const factor = passageZoomFactor({
    column: { x0: 0, x1: 1, y0: 0, y1: 1 },
    fitWidth: 600,
    availableWidth: 400,
    availableHeight: 300,
    ratio: 1.414,
  });
  assert.equal(factor, 1);
});

import { settleZoom } from "../lib/reading-passage-zoom";

test("a passage zoom does not outlive a width change or a later jump; the user's does", () => {
  assert.deepEqual(settleZoom({ mode: "custom", factor: 1.6, byAgent: true }), {
    mode: "fit_width",
  });
  const user = { mode: "custom", factor: 1.6 } as const;
  assert.equal(settleZoom(user), user);
  const fitPage = { mode: "fit_page" } as const;
  assert.equal(settleZoom(fitPage), fitPage);
});
