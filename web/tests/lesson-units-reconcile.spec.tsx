import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import LessonUnits from "@/components/chat/home/LessonUnits";
import { initI18n } from "@/i18n/init";
import { lessonUnitsMetadata, type LessonUnitsMeta } from "@/lib/lesson-units";

initI18n("en");

const RAW = [
  "## Slope",
  "",
  "The slope of a line measures how steeply it rises.",
  "",
  "> Slope is rise over run.",
  "",
  "A second paragraph about intercepts and where a line crosses the axis.",
  "",
  "- the intercept is where x is zero",
  "- the slope is rise over run",
  "",
  "Next: try computing the slope between (1, 2) and (3, 6).",
].join("\n");

const meta = lessonUnitsMetadata(RAW);
const unitEls = (container: HTMLElement) =>
  [...container.querySelectorAll<HTMLElement>("[data-unit-id]")];
const base = { rawContent: RAW, content: RAW };

describe("LessonUnits reconcile", () => {
  it("keeps the same DOM nodes when settled ids match the provisional ones", () => {
    const { container, rerender } = render(<LessonUnits {...base} streaming />);
    const before = unitEls(container);
    expect(before.length).toBe(meta.units.length);
    rerender(<LessonUnits {...base} streaming={false} lessonUnits={meta} />);
    const after = unitEls(container);
    expect(after).toHaveLength(before.length);
    after.forEach((node, i) => expect(node).toBe(before[i]));
    expect(container.querySelector('[data-lesson-units="settled"]')).not.toBeNull();
  });

  it("rebuilds the units when the server ids differ", () => {
    const { container, rerender } = render(<LessonUnits {...base} streaming />);
    const before = unitEls(container);
    const total = Array.from(RAW).length;
    const whole: LessonUnitsMeta = {
      v: "lu1",
      status: "ok",
      reason: null,
      units: [{ id: "1-deadbeef", start: 0, end: total, kind: "section" }],
    };
    rerender(<LessonUnits {...base} streaming={false} lessonUnits={whole} />);
    const after = unitEls(container);
    expect(after.map((el) => el.getAttribute("data-unit-id"))).toEqual(["1-deadbeef"]);
    before.forEach((node) => expect(node.isConnected).toBe(false));
  });

  it("follows focus to the settled unit holding the same offset on a rebuild", () => {
    const { container, rerender } = render(<LessonUnits {...base} streaming />);
    act(() => unitEls(container)[1].focus());
    const total = Array.from(RAW).length;
    rerender(
      <LessonUnits
        {...base}
        streaming={false}
        lessonUnits={{
          v: "lu1",
          status: "ok",
          reason: null,
          units: [{ id: "1-deadbeef", start: 0, end: total, kind: "section" }],
        }}
      />,
    );
    expect(document.activeElement).toBe(unitEls(container)[0]);
  });

  it("never calls onExplore from provisional units", () => {
    const onExplore = vi.fn();
    const { container, rerender } = render(<LessonUnits {...base} streaming onExplore={onExplore} />);
    for (const button of screen.getAllByRole("button")) fireEvent.click(button);
    unitEls(container).forEach((el) => fireEvent.keyDown(el, { key: "Enter" }));
    // A legacy settled message (no lesson_units) is provisional too.
    rerender(<LessonUnits {...base} streaming={false} onExplore={onExplore} />);
    expect(screen.queryAllByRole("button")).toHaveLength(0);
    unitEls(container).forEach((el) => fireEvent.keyDown(el, { key: "Enter" }));
    expect(container.querySelector('[data-lesson-units="provisional"]')).not.toBeNull();
    expect(onExplore).not.toHaveBeenCalled();
  });
});
