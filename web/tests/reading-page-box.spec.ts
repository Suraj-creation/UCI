import { describe, expect, it } from "vitest";
import type { OutlineRow } from "@/lib/reading-api";
import { currentOutlineRow, listedOutline } from "@/lib/reading-outline";
import { resolvePageBox } from "@/lib/reading-page-box";
import type { PageLabelRun } from "@/lib/reading-page-labels";

// PDF pages 3..20 are printed 1..18; pages 1-2 are front matter with no label.
const labelled: PageLabelRun[] = [[3, 20, -2]];
// A book that numbers its second part from 1 again: printed 50 is PDF page 50
// and PDF page 150.
const repeating: PageLabelRun[] = [
  [1, 100, 0],
  [101, 200, -100],
];

describe("the page box", () => {
  it("reads a number as a printed page when the document prints one and the number is one of them", () => {
    expect(resolvePageBox("5", labelled, 20)).toEqual({
      kind: "go",
      locator: 7,
      as: "printed",
    });
    // The header's own example: PDF page 276 is printed 548.
    expect(resolvePageBox(" 548 ", [[276, 276, 272]], 540)).toEqual({
      kind: "go",
      locator: 276,
      as: "printed",
    });
  });

  it("reads a number as a PDF page when there are no printed pages, or the number is not one of them", () => {
    expect(resolvePageBox("7", [], 20)).toEqual({ kind: "go", locator: 7, as: "pdf" });
    // Printed pages stop at 18, so 19 is a PDF page.
    expect(resolvePageBox("19", labelled, 20)).toEqual({
      kind: "go",
      locator: 19,
      as: "pdf",
    });
    expect(resolvePageBox("007", [], 20)).toEqual({ kind: "go", locator: 7, as: "pdf" });
  });

  it("always reads #N as PDF page N, even when N is also a printed page", () => {
    expect(resolvePageBox("#5", labelled, 20)).toEqual({
      kind: "go",
      locator: 5,
      as: "pdf",
    });
    expect(resolvePageBox("# 5", labelled, 20)).toMatchObject({ locator: 5, as: "pdf" });
    expect(resolvePageBox("#50", repeating, 200)).toMatchObject({ locator: 50, as: "pdf" });
    // Typed on a CJK keyboard.
    expect(resolvePageBox("＃５", labelled, 20)).toMatchObject({ locator: 5, as: "pdf" });
    expect(resolvePageBox("１２", [], 20)).toMatchObject({ locator: 12, as: "pdf" });
  });

  it("lists both PDF pages when a printed number is used twice", () => {
    expect(resolvePageBox("50", repeating, 200)).toEqual({
      kind: "choose",
      label: "50",
      locators: [50, 150],
    });
    // Only the pages the document has: the second run runs past a 120-page file.
    expect(resolvePageBox("20", repeating, 120)).toEqual({
      kind: "choose",
      label: "20",
      locators: [20, 120],
    });
    // ...and one choice is no choice.
    expect(resolvePageBox("30", repeating, 129)).toEqual({
      kind: "go",
      locator: 30,
      as: "printed",
    });
    expect(resolvePageBox("30", repeating, 130)).toMatchObject({ locators: [30, 130] });
  });

  it("says out of range, and names nothing to go to, for a page the document does not have", () => {
    expect(resolvePageBox("600", [], 540)).toEqual({
      kind: "out_of_range",
      typed: "600",
      total: 540,
    });
    expect(resolvePageBox("0", [], 540)).toMatchObject({ kind: "out_of_range" });
    expect(resolvePageBox("#0", labelled, 20)).toMatchObject({ kind: "out_of_range" });
    expect(resolvePageBox("#21", labelled, 20)).toMatchObject({
      kind: "out_of_range",
      typed: "21",
    });
    expect(resolvePageBox("99999999999999999999999", [], 540)).toMatchObject({
      kind: "out_of_range",
    });
    expect(resolvePageBox("1", [], 0)).toMatchObject({ kind: "out_of_range" });
  });

  it("does not take a label for a page the file does not have", () => {
    // The run claims pages past the end of a 540-page file.
    expect(resolvePageBox("550", [[1, 600, 0]], 540)).toMatchObject({
      kind: "out_of_range",
    });
  });

  it("does not take a label the header would never show", () => {
    // Runs overlap on pages 5..10; the header names them by the first run
    // (5..10), so 105..110 are not labels anything shows.
    const overlapping: PageLabelRun[] = [
      [1, 10, 0],
      [5, 15, 100],
    ];
    expect(resolvePageBox("107", overlapping, 15)).toMatchObject({
      kind: "out_of_range",
    });
    expect(resolvePageBox("112", overlapping, 15)).toEqual({
      kind: "go",
      locator: 12,
      as: "printed",
    });
  });

  it("treats anything that is not a number as invalid", () => {
    for (const input of [
      "",
      "   ",
      "abc",
      "12a",
      "1.5",
      "-3",
      "+3",
      "#",
      "##5",
      "5-6",
      "p. 5",
      "1 2",
      "٣",
    ]) {
      expect(resolvePageBox(input, labelled, 20), JSON.stringify(input)).toEqual({
        kind: "invalid",
      });
    }
  });
});

const row = (locator: number, title: string, extra: Partial<OutlineRow> = {}): OutlineRow => ({
  locator,
  title,
  level: 1,
  synthesised: false,
  ...extra,
});

describe("the current section of the contents", () => {
  const rows = [
    row(1, "Preface"),
    row(3, "Part I"),
    row(4, "Chapter 1", { level: 2 }),
    row(9, "Chapter 2", { level: 2 }),
    row(15, "Part II"),
  ];

  it("is the last entry that starts at or before the visible page", () => {
    expect(currentOutlineRow(rows, 1)?.title).toBe("Preface");
    expect(currentOutlineRow(rows, 2)?.title).toBe("Preface");
    expect(currentOutlineRow(rows, 3)?.title).toBe("Part I");
    expect(currentOutlineRow(rows, 8)?.title).toBe("Chapter 1");
    expect(currentOutlineRow(rows, 9)?.title).toBe("Chapter 2");
    expect(currentOutlineRow(rows, 540)?.title).toBe("Part II");
  });

  it("is none before the first entry, and for an empty contents", () => {
    expect(currentOutlineRow([row(5, "Chapter 1")], 4)).toBeNull();
    expect(currentOutlineRow([], 4)).toBeNull();
  });

  it("lists a PDF's own bookmarks, never the rows guessed from its text", () => {
    const mixed = [row(1, "Guess", { synthesised: true }), row(2, "Bookmark")];
    expect(listedOutline(mixed, "pdf").map((entry) => entry.title)).toEqual(["Bookmark"]);
    expect(listedOutline(mixed, "text")).toHaveLength(2);
    expect(listedOutline(mixed, undefined)).toHaveLength(2);
  });
});
