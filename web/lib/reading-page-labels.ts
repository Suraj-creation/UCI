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

/** A printed number can name several pages. A leading # always selects a PDF page. */
export function resolvePageInput(value: string, pageCount: number, runs: PageLabelRun[]): number[] {
  const match = /^(#?)(\d+)$/.exec(value.trim());
  if (!match) return [];
  const page = Number(match[2]);
  if (!Number.isSafeInteger(page) || page < 1) return [];
  if (!match[1]) {
    const matches = new Set<number>();
    for (const [first, last, offset] of runs) {
      const locator = page - offset;
      if (locator >= first && locator <= last && locator <= pageCount) matches.add(locator);
    }
    if (matches.size) return [...matches].sort((a, b) => a - b);
  }
  return page <= pageCount ? [page] : [];
}

/** Runs carried by a loaded material detail (not yet in the generated types). */
export function runsOfMaterial(material: unknown): PageLabelRun[] {
  if (!material || typeof material !== "object") return [];
  return runsFrom((material as { page_label_runs?: unknown }).page_label_runs);
}
