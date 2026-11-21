/**
 * Printed page numbers for a PDF whose own page numbers differ from the ones
 * on the paper (PDF page 276 is printed "548").
 *
 * A display alias only: the PDF page (`locator`) stays the key for navigation,
 * history and annotations. Runs arrive as `[first, last, offset]`, meaning PDF
 * pages `first..last` are printed `page + offset`. Validated on read.
 */
export type PageLabelRun = [number, number, number];

export function runsFrom(value: unknown): PageLabelRun[] {
  if (!Array.isArray(value)) return [];
  const runs: PageLabelRun[] = [];
  for (const row of value) {
    if (!Array.isArray(row) || row.length !== 3) continue;
    const [first, last, offset] = row;
    if (
      !Number.isInteger(first) ||
      !Number.isInteger(last) ||
      !Number.isInteger(offset) ||
      first < 1 ||
      last < first
    ) {
      continue;
    }
    runs.push([first, last, offset]);
  }
  return runs;
}

/** The printed label for a PDF page, or "" when no run covers it. */
export function labelFor(runs: PageLabelRun[], locator: number): string {
  for (const [first, last, offset] of runs) {
    if (locator >= first && locator <= last) return String(locator + offset);
  }
  return "";
}

/** Runs carried by a loaded material detail (not yet in the generated types). */
export function runsOfMaterial(material: unknown): PageLabelRun[] {
  if (!material || typeof material !== "object") return [];
  return runsFrom((material as { page_label_runs?: unknown }).page_label_runs);
}
