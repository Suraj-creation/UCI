import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import CoWriterHomePage from "@/app/(workspace)/co-writer/page";
import { deleteCoWriterDocument, listCoWriterDocuments, type CoWriterDocumentSummary } from "@/lib/co-writer-api";

const navigation = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => navigation }));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (key: string) => key }) }));
vi.mock("@/lib/co-writer-api", () => ({
  listCoWriterDocuments: vi.fn(), deleteCoWriterDocument: vi.fn(),
  createCoWriterDocument: vi.fn(), importCoWriterDocx: vi.fn(),
}));

it("keeps the loading view, draft navigation, and delete confirmation through shelf loading", async () => {
  let showDrafts!: (documents: CoWriterDocumentSummary[]) => void;
  vi.mocked(listCoWriterDocuments).mockImplementation(() => new Promise(resolve => { showDrafts = resolve; }));
  vi.mocked(deleteCoWriterDocument).mockResolvedValue(true);
  render(<CoWriterHomePage />);
  expect(screen.getByRole("heading", { name: "Co-Writer" })).toBeVisible();
  expect(screen.getByText("Loading drafts…")).toBeVisible();

  await act(async () => showDrafts([{
    id: "draft-a", title: "Draft A", preview: "A saved paragraph", created_at: 1, updated_at: 1,
  }]));
  fireEvent.keyDown(await screen.findByRole("button", { name: /Draft A/ }), { key: "Enter" });
  expect(navigation.push).toHaveBeenCalledWith("/co-writer/draft-a");

  fireEvent.click(screen.getByRole("button", { name: "Delete draft" }));
  expect(deleteCoWriterDocument).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Click again to confirm" }));
  await waitFor(() => expect(screen.getByText("No drafts yet")).toBeVisible());
  expect(deleteCoWriterDocument).toHaveBeenCalledWith("draft-a");
  expect(navigation.push).toHaveBeenCalledTimes(1);
});
