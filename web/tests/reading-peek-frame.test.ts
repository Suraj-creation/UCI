import test from "node:test";
import assert from "node:assert/strict";
import {
  PEEK_DEFAULT_HEIGHT,
  PEEK_EDGE_FADE,
  PEEK_MAX_HEIGHT,
  PEEK_MIN_HEIGHT,
  peekFrame,
} from "../lib/reading-peek-frame";
import type { NormalisedRect } from "../lib/reading-api";

const LETTER = 11 / 8.5;
const BOX = 450;

/** `count` lines of a text block from x0 to x1 starting at y. */
function lines(
  count: number,
  x0: number,
  x1: number,
  y: number,
  h = 0.012,
  pitch = 0.016,
): NormalisedRect[] {
  return Array.from({ length: count }, (_, i) => [
    x0,
    y + i * pitch,
    x1,
    y + i * pitch + h,
  ]);
}

/** The window shown, in normalised page coordinates. */
function window(frame: ReturnType<typeof peekFrame>) {
  const pageHeight = frame.pageWidth * LETTER;
  return {
    x0: frame.x / frame.pageWidth,
    x1: (frame.x + BOX) / frame.pageWidth,
    y0: frame.y / pageHeight,
    y1: (frame.y + frame.height) / pageHeight,
  };
}

function assertInside(frame: ReturnType<typeof peekFrame>, rects: NormalisedRect[]) {
  const w = window(frame);
  const eps = 0.003;
  assert.ok(w.x0 >= -eps && w.x1 <= 1 + eps, "window stays on the page");
  assert.ok(w.y0 >= -eps && w.y1 <= 1 + eps, "window stays on the page");
  for (const [x0, y0, x1, y1] of rects) {
    assert.ok(x0 >= w.x0 - eps && x1 <= w.x1 + eps, "mark not clipped horizontally");
    assert.ok(y0 >= w.y0 - eps && y1 <= w.y1 + eps, "mark not clipped vertically");
  }
}

test("a full-width single-column passage is barely zoomed, if at all", () => {
  const wide = lines(3, 0.06, 0.94, 0.4);
  const full = peekFrame(wide, BOX, LETTER);
  assert.equal(full.pageWidth, BOX);
  assert.equal(full.x, 0);
  assertInside(full, wide);
  // One-inch margins on letter paper: a slight zoom, the block still whole.
  const body = lines(3, 0.118, 0.882, 0.4);
  const slight = peekFrame(body, BOX, LETTER);
  assert.ok(slight.pageWidth > BOX && slight.pageWidth < 1.25 * BOX);
  assertInside(slight, body);
});

test("a narrow column passage is drawn larger, its window inside the page", () => {
  const rects = lines(4, 0.55, 0.92, 0.5);
  const frame = peekFrame(rects, BOX, LETTER);
  // span = 0.37 + 0.07 = 0.44 → drawn about 2.3x wider than the box.
  assert.ok(frame.pageWidth > 2 * BOX, `zoomed: ${frame.pageWidth}`);
  const w = window(frame);
  assert.ok(Math.abs(w.x1 - w.x0 - 0.44) < 0.005);
  assertInside(frame, rects);
});

test("very narrow text zooms no further than the minimum span", () => {
  const rects = lines(1, 0.45, 0.5, 0.3);
  const frame = peekFrame(rects, BOX, LETTER);
  assert.equal(frame.pageWidth, Math.round(BOX / 0.42));
  assertInside(frame, rects);
});

test("a passage at the left edge slides the window, never off the page", () => {
  const rects = lines(2, 0, 0.3, 0.3);
  const frame = peekFrame(rects, BOX, LETTER);
  assert.equal(frame.x, 0);
  assertInside(frame, rects);
});

test("a passage at the right edge keeps the window inside the page", () => {
  const rects = lines(2, 0.7, 1, 0.3);
  const frame = peekFrame(rects, BOX, LETTER);
  assert.equal(frame.x + BOX, frame.pageWidth);
  assertInside(frame, rects);
});

test("a passage at the very top starts at the top of the page", () => {
  const rects = lines(2, 0.1, 0.9, 0.005);
  const frame = peekFrame(rects, BOX, LETTER);
  assert.equal(frame.y, 0);
  assert.equal(frame.cutTop, false);
  assert.equal(frame.cutBottom, true);
  assertInside(frame, rects);
});

test("a passage at the very bottom ends at the foot of the page", () => {
  const rects = lines(2, 0.1, 0.9, 0.97, 0.012, 0.014);
  const frame = peekFrame(rects, BOX, LETTER);
  const pageHeight = frame.pageWidth * LETTER;
  assert.ok(Math.abs(frame.y + frame.height - pageHeight) <= 1);
  assert.equal(frame.cutTop, true);
  assert.equal(frame.cutBottom, false);
  assertInside(frame, rects);
});

test("height follows the passage within the range", () => {
  const one = peekFrame(lines(1, 0.1, 0.9, 0.5), BOX, LETTER);
  const eight = peekFrame(lines(8, 0.1, 0.9, 0.4), BOX, LETTER);
  assert.equal(one.height, PEEK_MIN_HEIGHT);
  assert.ok(eight.height > one.height);
  assert.ok(eight.height <= PEEK_MAX_HEIGHT);
  assertInside(eight, lines(8, 0.1, 0.9, 0.4));
  // The passage is centred when it fits.
  const pageHeight = one.pageWidth * LETTER;
  const centre = (0.5 + 0.512) / 2 * pageHeight;
  assert.ok(Math.abs(one.y + one.height / 2 - centre) <= 1);
});

test("a passage taller than the box shows its opening", () => {
  const rects = lines(30, 0.55, 0.92, 0.2);
  const frame = peekFrame(rects, BOX, LETTER);
  assert.equal(frame.height, PEEK_MAX_HEIGHT);
  const w = window(frame);
  assert.ok(w.y0 <= 0.2 && w.y1 > 0.2, "first line visible");
  // Not under the softened top edge, even at full width (short lines).
  for (const [x0, x1] of [[0.55, 0.92], [0.06, 0.94]]) {
    const tall = lines(40, x0, x1, 0.2);
    const f = peekFrame(tall, BOX, LETTER);
    const firstTop = 0.2 * f.pageWidth * LETTER - f.y;
    assert.ok(firstTop >= PEEK_EDGE_FADE, `first line below the fade: ${firstTop}`);
  }
});

test("a two-block passage frames the first block only", () => {
  const first = lines(3, 0.08, 0.46, 0.85);
  const second = lines(2, 0.54, 0.92, 0.08);
  const frame = peekFrame([...first, ...second], BOX, LETTER);
  // The window is sized by the first column, not by both.
  assert.ok(frame.pageWidth > 2 * BOX * 0.95);
  assertInside(frame, first);
  const w = window(frame);
  assert.ok(w.y1 < 0.08 || w.y0 > 0.12, "second block not framed");
});

test("no rectangles keep the plain full-width view", () => {
  const frame = peekFrame(undefined, BOX, LETTER);
  assert.deepEqual(
    { pageWidth: frame.pageWidth, x: frame.x, y: frame.y, height: frame.height },
    { pageWidth: BOX, x: 0, y: 0, height: PEEK_DEFAULT_HEIGHT },
  );
});
