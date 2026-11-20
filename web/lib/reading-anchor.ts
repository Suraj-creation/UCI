/**
 * The evidence anchor a reading tool attaches to a shown passage.
 *
 * The server finds the quote in the document's own text and computes where it
 * sits on the page; the reader draws those rectangles as given. Nothing here
 * searches for text: a browser-side search is a second opinion that can pick a
 * different occurrence, or none, while the agent has already been told what
 * was marked.
 *
 * Validated on read, because the payload crosses the wire and is also replayed
 * from stored events. Anything malformed yields `null`, and the caller falls
 * back to showing the page without a mark.
 *
 * Kept out of `reading-reader-action.ts` on purpose: that module is in the
 * always-loaded chat chunk, and this one is only needed once a document is
 * actually drawn.
 */

import type { NormalisedRect } from "@/lib/reading-api";

export interface EvidenceAnchor {
  /** Names the evidence itself: material, revision, page and text range. */
  id: string;
  /** Normalised 0..1, top-left origin, one per line, in reading order. */
  rects: NormalisedRect[];
  /** Which match on the page was marked (1-based), out of how many. */
  occurrence: number;
  occurrences: number;
  /** `normalised`: the wording matched apart from punctuation. */
  match: "exact" | "normalised";
  /** The rest of a passage that runs on to the next page. */
  continuation?: { locator: number; rects: NormalisedRect[] };
}

const MAX_RECTS = 96;

function rectsFrom(value: unknown): NormalisedRect[] {
  if (!Array.isArray(value)) return [];
  const rects: NormalisedRect[] = [];
  for (const raw of value.slice(0, MAX_RECTS)) {
    if (!Array.isArray(raw) || raw.length !== 4) continue;
    const [x0, y0, x1, y1] = raw.map(Number);
    const inside = [x0, y0, x1, y1].every(
      (n) => Number.isFinite(n) && n >= 0 && n <= 1,
    );
    if (inside && x1 > x0 && y1 > y0) rects.push([x0, y0, x1, y1]);
  }
  return rects;
}

/** The anchor carried by a reader action's metadata, or null. */
export function anchorFrom(value: unknown): EvidenceAnchor | null {
  if (!value || typeof value !== "object") return null;
  const raw = value as Record<string, unknown>;
  const rects = rectsFrom(raw.rects);
  if (!rects.length) return null;
  const count = (n: unknown) =>
    Number.isInteger(Number(n)) && Number(n) >= 1 ? Number(n) : 1;
  const anchor: EvidenceAnchor = {
    id: typeof raw.id === "string" ? raw.id : "",
    rects,
    occurrence: count(raw.occurrence),
    occurrences: count(raw.occurrences),
    match: raw.match === "normalised" ? "normalised" : "exact",
  };
  const next = raw.continuation as Record<string, unknown> | null | undefined;
  const locator = Number(next?.locator);
  if (next && typeof next === "object" && Number.isInteger(locator) && locator >= 1) {
    const more = rectsFrom(next.rects);
    if (more.length) anchor.continuation = { locator, rects: more };
  }
  return anchor;
}

/**
 * Group a passage's line rectangles into visually contiguous blocks.
 *
 * A passage that starts at the foot of one column and ends at the head of the
 * next is two blocks; one box around both would cover the gutter and whatever
 * sits between them. Lines belong together when they overlap horizontally and
 * follow one another without a gap of more than a line.
 */
export function contiguousBlocks(rects: NormalisedRect[]): NormalisedRect[][] {
  const blocks: NormalisedRect[][] = [];
  for (const rect of rects) {
    const block = blocks[blocks.length - 1];
    const last = block?.[block.length - 1];
    if (last) {
      const overlap = Math.min(last[2], rect[2]) - Math.max(last[0], rect[0]);
      const height = Math.max(last[3] - last[1], rect[3] - rect[1]);
      const gap = rect[1] - last[3];
      if (overlap > 0 && gap > -height && gap < 1.6 * height) {
        block.push(rect);
        continue;
      }
    }
    blocks.push([rect]);
  }
  return blocks;
}
