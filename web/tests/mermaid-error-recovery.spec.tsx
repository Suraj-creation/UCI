import { act, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Mermaid } from "@/components/Mermaid";

const renderer = vi.hoisted(() => ({ render: vi.fn(), initialize: vi.fn() }));
vi.mock("mermaid", () => ({ default: renderer }));
vi.mock("react-i18next", () => {
  const t = (value: string) => value;
  return { useTranslation: () => ({ t }) };
});

describe("Mermaid rendering recovery", () => {
  it("renders a corrected chart after a renderer error", async () => {
    renderer.render.mockReset()
      .mockRejectedValueOnce(new Error("Parse error"))
      .mockResolvedValueOnce({ svg: '<svg aria-label="corrected diagram"></svg>' });
    vi.useFakeTimers();
    try {
      const { rerender } = render(<Mermaid chart="flowchart TD; A[" />);
      await act(async () => { await vi.advanceTimersByTimeAsync(600); });
      expect(screen.getByText("Diagram rendering error")).toBeInTheDocument();
      rerender(<Mermaid chart="flowchart TD; A-->B" />);
      await act(async () => { await vi.advanceTimersByTimeAsync(599); });
      expect(renderer.render).toHaveBeenCalledTimes(1);
      await act(async () => { await vi.advanceTimersByTimeAsync(1); });
      expect(renderer.render).toHaveBeenCalledTimes(2);
      expect(screen.getByLabelText("corrected diagram")).toBeInTheDocument();
      expect(screen.queryByText("Diagram rendering error")).not.toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });
});
