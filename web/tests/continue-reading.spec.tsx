import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import ContinueReading from "@/components/chat/home/ContinueReading";
import { getMaterial, type MaterialDetail } from "@/lib/reading-api";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string, args?: { page: string }) => key.replace("{{page}}", args?.page || "") }),
}));
vi.mock("@/lib/reading-api", () => ({ getMaterial: vi.fn() }));
const checkpoint = { material_id: "abc123ff", revision: 2, locator: 3, presentation: "workspace" as const };
const book: MaterialDetail & { page_label_runs: Array<[number, number, number]> } = {
  material_id: checkpoint.material_id, revision: 2, title: "Memory", unit_count: 8, unit: "page",
  filename: "memory.pdf", render_mode: "pdf", text_extractable: true, page_label_runs: [[1, 8, 100]],
  mime: "application/pdf", byte_size: 500, char_count: 120, created_at: 0, has_raw_view: true,
  extractor: "pdf", annotation_count: 0, outline: [], outline_text: "", unit_refs: [],
};
beforeEach(() => { vi.mocked(getMaterial).mockReset(); });

it("offers the saved printed page and opens its PDF locator at the saved size only on request", async () => {
  vi.mocked(getMaterial).mockResolvedValue(book);
  const open = vi.fn();
  render(<ContinueReading saved={checkpoint} onOpen={open} onDismiss={vi.fn()} />);
  const button = await screen.findByRole("button", { name: /Continue reading.*Memory.*103/i });
  expect(open).not.toHaveBeenCalled();
  fireEvent.click(button);
  await waitFor(() => expect(open).toHaveBeenCalledWith(expect.objectContaining({
    material_id: checkpoint.material_id, locator: 3, expectedRevision: 2,
  }), "workspace"));
});

it.each([{revision: 3}, {text_extractable: false}, {unit_count: 2}])("suppresses an unavailable saved location %o", async (change) => {
  vi.mocked(getMaterial).mockResolvedValue({...book, ...change});
  render(<ContinueReading saved={checkpoint} onOpen={vi.fn()} onDismiss={vi.fn()} />);
  await waitFor(() => expect(getMaterial).toHaveBeenCalled());
  expect(screen.queryByRole("button", { name: /Continue reading/i })).toBeNull();
});

it("reopens a saved chapter in an EPUB at its checked revision and size", async () => {
  vi.mocked(getMaterial).mockResolvedValue({
    ...book, unit: "chapter", filename: "memory.epub", mime: "application/epub+zip", render_mode: "epub",
  });
  const open = vi.fn();
  render(<ContinueReading saved={checkpoint} onOpen={open} onDismiss={vi.fn()} />);
  const button = await screen.findByRole("button", { name: /Continue reading.*Memory/i });
  expect(button).not.toHaveTextContent("p. 103");
  fireEvent.click(button);
  await waitFor(() => expect(open).toHaveBeenCalledWith(expect.objectContaining({
    material_id: checkpoint.material_id, locator: 3, expectedRevision: 2,
  }), "workspace"));
});
