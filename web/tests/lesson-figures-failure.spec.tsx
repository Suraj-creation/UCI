import { readFileSync } from "node:fs";
import path from "node:path";

import { render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import LessonUnits from "@/components/chat/home/LessonUnits";
import { initI18n } from "@/i18n/init";
import type { FigureRecord } from "@/lib/lesson-figures";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

// The lazy chunk cannot be loaded: the module factory throws, as a failed chunk fetch would.
vi.mock("@/components/chat/home/FigureForUnit", () => {
  throw new Error("Loading chunk failed");
});

initI18n("en");

const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as { contents: Record<string, string>; cases: { name: string; figures: unknown }[] };
const RAW = data.contents.c1;
const GOOD = (data.cases.find((c) => c.name === "valid_figure")!.figures as FigureRecord[])[0];
const NO_NARRATION = { subscribe: () => () => undefined, getSnapshot: () => null };

describe("lazy figure chunk failure", () => {
  it("drops the figure, keeps every unit and the lesson text", async () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const { container } = render(
      <LessonUnits
        rawContent={RAW}
        content={RAW}
        streaming={false}
        lessonUnits={lessonUnitsMetadata(RAW)}
        lessonFigures={[GOOD]}
        figureSource={NO_NARRATION}
      />,
    );
    await waitFor(() => expect(info).toHaveBeenCalledWith("[lesson-figure] render_failed", expect.anything()), { timeout: 5000 });
    // Units are still rendered per unit (the units boundary did not trip) and the text is intact.
    expect(container.querySelectorAll("[data-unit-id]")).toHaveLength(2);
    expect(container).toHaveTextContent("Light energy reaches the chloroplast");
    expect(container.querySelector("[data-lesson-figure]")).toBeNull();
  });
});
