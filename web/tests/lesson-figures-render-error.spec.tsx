import { readFileSync } from "node:fs";
import path from "node:path";

import { render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import LessonUnits from "@/components/chat/home/LessonUnits";
import { initI18n } from "@/i18n/init";
import type { FigureRecord } from "@/lib/lesson-figures";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

// A genuine drawing failure: the narration guard must not swallow it.
vi.mock("@/components/chat/home/FigureView", () => ({
  default: () => {
    throw new Error("draw failed");
  },
}));

initI18n("en");

const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as { contents: Record<string, string>; cases: { name: string; figures: unknown }[] };
const RAW = data.contents.c5;
const STEPPED = (data.cases.find((c) => c.name === "valid_steps")!.figures as FigureRecord[])[0];
const meta = lessonUnitsMetadata(RAW);

describe("stepped figure render error", () => {
  it("still reaches the figure boundary: the figure is dropped, the lesson stays", async () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const source = { subscribe: () => () => undefined, getSnapshot: () => null };
    const { container } = render(
      <div data-chat-message-id="2">
        <LessonUnits rawContent={RAW} content={RAW} streaming={false} lessonUnits={meta}
          lessonFigures={[STEPPED]} figureSource={source} />
      </div>,
    );
    await waitFor(() => expect(info).toHaveBeenCalledWith("[lesson-figure] render_failed", expect.anything()), { timeout: 5000 });
    expect(info).not.toHaveBeenCalledWith("[lesson-figure] narration state unreadable, shown complete", expect.anything());
    expect(container.querySelector("[data-lesson-figure]")).toBeNull();
    expect(container.querySelectorAll("[data-unit-id]")).toHaveLength(meta.units.length);
    expect(container).toHaveTextContent("Light energy and water reach the chloroplast");
  });
});
