/**
 * Passage zoom for the PDF reader (living document).
 *
 * Zooming on the quote alone clips its context: in a narrow panel a quote that
 * starts mid-line was centred while every line around it lost its first words.
 * So the zoom is bounded by the passage's text column (the lines it sits in,
 * plus a little margin) and keeps a couple of lines of context above and
 * below. In a narrow viewport that can mean little or no extra zoom.
 *
 * Pure: rects are normalised to the page (0..1), `[x0, y0, x1, y1]`.
 */

export type PageRect = [number, number, number, number];

export interface PassageColumn {
  x0: number;
  x1: number;
  y0: number;
  y1: number;
}

/** Horizontal room left either side of the column. */
const COLUMN_MARGIN = 0.02;
const MAX_FACTOR = 3;

/**
 * The column a passage sits in: the horizontal extent of the text lines that
 * share its vertical band (the passage plus `contextLines` lines either side),
 * and that band itself.
 */
export function passageColumn(
  passage: PageRect[],
  lines: PageRect[],
  contextLines = 2,
): PassageColumn {
  const top = Math.min(...passage.map((r) => r[1]));
  const bottom = Math.max(...passage.map((r) => r[3]));
  const heights = passage.map((r) => r[3] - r[1]).sort((a, b) => a - b);
  const lineHeight = heights[Math.floor(heights.length / 2)] || 0.015;
  const y0 = Math.max(0, top - contextLines * lineHeight * 1.4);
  const y1 = Math.min(1, bottom + contextLines * lineHeight * 1.4);
  let x0 = Math.min(...passage.map((r) => r[0]));
  let x1 = Math.max(...passage.map((r) => r[2]));
  for (const line of lines) {
    if (line[3] < y0 || line[1] > y1) continue;
    x0 = Math.min(x0, line[0]);
    x1 = Math.max(x1, line[2]);
  }
  return {
    x0: Math.max(0, x0 - COLUMN_MARGIN),
    x1: Math.min(1, x1 + COLUMN_MARGIN),
    y0,
    y1,
  };
}

/**
 * The zoom (a factor of fit-width, at least 1) that shows the whole column
 * and its context band. `available` is the usable viewport in CSS pixels
 * (width less the page gutter), `ratio` the page's height / width.
 */
export function passageZoomFactor({
  column,
  fitWidth,
  availableWidth,
  availableHeight,
  ratio,
}: {
  column: PassageColumn;
  fitWidth: number;
  availableWidth: number;
  availableHeight: number;
  ratio: number;
}): number {
  if (fitWidth <= 0) return 1;
  const byWidth = availableWidth / ((column.x1 - column.x0) * fitWidth);
  const band = (column.y1 - column.y0) * fitWidth * ratio;
  const byHeight = availableHeight > 0 && band > 0 ? (0.9 * availableHeight) / band : byWidth;
  return Math.max(1, Math.min(MAX_FACTOR, byWidth, byHeight));
}

/**
 * The reader's zoom. `custom` is a factor of fit-width; `byAgent` marks one a
 * passage jump chose rather than the user's zoom buttons.
 */
export type ZoomState =
  | { mode: "fit_width" | "fit_page" }
  | { mode: "custom"; factor: number; byAgent?: boolean };

/**
 * The zoom to keep when the container changes width or a later jump asks for
 * no zoom. A passage zoom belongs to that passage at that width: kept, it left
 * the page wider than a panel that had just narrowed (workspace to focused),
 * cutting lines off at the edge. Only the user's own zoom survives.
 */
export function settleZoom(zoom: ZoomState): ZoomState {
  return zoom.mode === "custom" && zoom.byAgent ? { mode: "fit_width" } : zoom;
}
