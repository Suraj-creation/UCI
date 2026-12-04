import { labelFor, type PageLabelRun } from "@/lib/reading-page-labels";

/**
 * What a number typed in the reader's page box means, in a document that may
 * print page numbers of its own (PDF page 276 is printed "548").
 *
 * - "#278" is always PDF page 278.
 * - A plain number is a printed page when the document has printed labels and
 *   the number is one of them; otherwise it is a PDF page.
 * - A book repeats printed numbers (a second run starts over at 1), so one
 *   printed number can name several PDF pages. The reader chooses.
 * - A number outside the document moves nothing.
 */
export type PageBoxResult =
  /** Nothing usable was typed. */
  | { kind: "invalid" }
  | { kind: "out_of_range"; typed: string; total: number }
  | { kind: "go"; locator: number; as: "printed" | "pdf" }
  /** The printed number names more than one PDF page, ascending. */
  | { kind: "choose"; label: string; locators: number[] };

/** The PDF pages (1..total) whose printed label is exactly `typed`. */
function printedPages(
  runs: PageLabelRun[],
  typed: string,
  total: number,
): number[] {
  const wanted = Number(typed);
  const pages = new Set<number>();
  for (const [first, last, offset] of runs) {
    const page = wanted - offset;
    // `labelFor` settles overlapping runs the way the header does: the first
    // run that covers a page names it.
    if (
      page >= Math.max(first, 1) &&
      page <= Math.min(last, total) &&
      labelFor(runs, page) === typed
    ) {
      pages.add(page);
    }
  }
  return [...pages].sort((a, b) => a - b);
}

export function resolvePageBox(
  input: string,
  runs: PageLabelRun[],
  total: number,
): PageBoxResult {
  // NFKC folds full-width digits and "＃" (typed on a CJK keyboard) to ASCII.
  const match = /^(#?)\s*(\d+)$/.exec(input.normalize("NFKC").trim());
  if (!match) return { kind: "invalid" };
  const typed = match[2].replace(/^0+(?=\d)/, "");

  if (!match[1]) {
    const pages = printedPages(runs, typed, total);
    if (pages.length === 1) return { kind: "go", locator: pages[0], as: "printed" };
    if (pages.length > 1) return { kind: "choose", label: typed, locators: pages };
  }

  const page = Number(typed);
  if (Number.isSafeInteger(page) && page >= 1 && page <= total) {
    return { kind: "go", locator: page, as: "pdf" };
  }
  return { kind: "out_of_range", typed, total };
}
