/**
 * Where a document peek looks: the window of a page that frames a passage.
 *
 * The peek is a small box inside a chat answer. Drawing the whole page at the
 * box's width makes body text a few pixels tall, so instead the page is drawn
 * larger and the box shows a window just wide enough for the passage's text
 * block, and just tall enough for the passage and a couple of lines around it.
 *
 * Pure: the component measures the box and the page, this decides the rest.
 */

import { contiguousBlocks } from "@/lib/reading-anchor";
import type { NormalisedRect } from "@/lib/reading-api";

/** Breathing room either side of the text block, as a fraction of the page. */
const SIDE_MARGIN = 0.035;
/** Never zoom in further than showing this much of the page's width. */
const MIN_SPAN = 0.42;
/** A window this wide or wider shows the whole width: zooming 10% helps no one. */
const FULL_SPAN = 0.9;
/** Lines of context above and below the passage. */
const CONTEXT_LINES = 2;
/** Line pitch relative to a line's glyph box (leading). */
const LINE_PITCH = 1.3;
/** Height of the softened band where the window cuts the page, in pixels. */
export const PEEK_EDGE_FADE = 14;
export const PEEK_MIN_HEIGHT = 120;
export const PEEK_MAX_HEIGHT = 300;
/** Height of a peek with nothing to frame (no mark, or not yet found). */
export const PEEK_DEFAULT_HEIGHT = 200;

export interface PeekFrame {
  /** CSS width at which to draw the page. */
  pageWidth: number;
  /** How far to shift the page left and up, in CSS pixels. */
  x: number;
  y: number;
  /** Height of the visible box, in CSS pixels. */
  height: number;
  /** The page continues above / below the window (soften that edge). */
  cutTop: boolean;
  cutBottom: boolean;
}

const clamp = (n: number, lo: number, hi: number) =>
  Math.min(hi, Math.max(lo, n));

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = sorted.length >> 1;
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

/**
 * The frame for `rects` (normalised, top-left origin, reading order) on a page
 * of aspect `ratio` (height / width) shown in a box `boxWidth` pixels wide.
 *
 * Only the passage's first contiguous block is framed: a passage that crosses
 * a column break would otherwise force the window to span both columns. The
 * reader shows the rest when the document is opened.
 */
export function peekFrame(
  rects: readonly NormalisedRect[] | null | undefined,
  boxWidth: number,
  ratio: number,
): PeekFrame {
  const width = Math.max(0, boxWidth);
  const block = rects?.length ? contiguousBlocks([...rects])[0] : null;
  if (!block?.length || width <= 0 || !(ratio > 0)) {
    const pageHeight = width * (ratio > 0 ? ratio : 1);
    const height = pageHeight > 0
      ? Math.round(Math.min(PEEK_DEFAULT_HEIGHT, pageHeight))
      : PEEK_DEFAULT_HEIGHT;
    return {
      pageWidth: width,
      x: 0,
      y: 0,
      height,
      cutTop: false,
      cutBottom: pageHeight > height + 1,
    };
  }

  const minX = Math.min(...block.map((r) => r[0]));
  const maxX = Math.max(...block.map((r) => r[2]));
  const minY = Math.min(...block.map((r) => r[1]));
  const maxY = Math.max(...block.map((r) => r[3]));

  // Horizontal: a window around the text block, centred on it, inside the
  // page. The window is at least as wide as the block plus margins, so the
  // clamp can only slide it, never cut the mark.
  let span = clamp(maxX - minX + 2 * SIDE_MARGIN, MIN_SPAN, 1);
  if (span >= FULL_SPAN) span = 1;
  const left = clamp((minX + maxX) / 2 - span / 2, 0, 1 - span);
  const pageWidth = width / span;
  const pageHeight = pageWidth * ratio;

  // Vertical: the passage plus a couple of lines either side, within bounds.
  const line = median(block.map((r) => r[3] - r[1])) * pageHeight * LINE_PITCH;
  const top = minY * pageHeight;
  const bottom = maxY * pageHeight;
  const wanted = bottom - top + 2 * CONTEXT_LINES * line;
  const height = Math.min(
    pageHeight,
    clamp(wanted, PEEK_MIN_HEIGHT, PEEK_MAX_HEIGHT),
  );
  // Centred; a passage taller than the box starts a line below the top (and
  // below the softened edge), so its opening is read, not an arbitrary middle.
  const start =
    wanted > height
      ? top - Math.max(line, PEEK_EDGE_FADE + 4)
      : (top + bottom) / 2 - height / 2;
  const y = clamp(start, 0, Math.max(0, pageHeight - height));

  return {
    pageWidth: Math.round(pageWidth),
    x: Math.round(left * pageWidth),
    y: Math.round(y),
    height: Math.round(height),
    cutTop: y > 1,
    cutBottom: y + height < pageHeight - 1,
  };
}
