import { render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import LessonUnits from "@/components/chat/home/LessonUnits";
import { lessonUnitsMetadata } from "@/lib/lesson-units";
import { initI18n } from "@/i18n/init";
initI18n("en");
describe("committed lesson batch evidence", () => {
  it("reports only validated settled displayed concepts and excludes next", async () => {
    const text = "A complete explanation.\n\nNext: Continue.";
    const onDisplayed = vi.fn();
    render(<LessonUnits rawContent={text} content={text} lessonUnits={lessonUnitsMetadata(text)} streaming={false} onDisplayed={onDisplayed} />);
    await waitFor(() => expect(onDisplayed).toHaveBeenCalledTimes(1));
    expect(onDisplayed.mock.calls[0][0].every((unit: { kind: string }) => unit.kind !== "next")).toBe(true);
  });
  it.each([true, false])("never reports provisional/fallback content, streaming=%s", streaming => {
    const onDisplayed = vi.fn();
    render(<LessonUnits rawContent="Visible text" content="Visible text" streaming={streaming} onDisplayed={onDisplayed} />);
    expect(onDisplayed).not.toHaveBeenCalled();
  });
});
