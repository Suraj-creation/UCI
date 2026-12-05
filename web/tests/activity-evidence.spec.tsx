import { act, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { initI18n } from "@/i18n/init";
import { EvidenceList, useActivityEvidence } from "@/components/chat/home/ActivityEvidence";
import { apiFetch } from "@/lib/api";
import type { EvidenceRow } from "@/lib/reading-activity-evidence";

initI18n("en");
vi.mock("@/lib/api", () => ({ apiUrl: (s: string) => s, apiFetch: vi.fn() }));
afterEach(() => vi.resetAllMocks());

const row: EvidenceRow = {
  target_id: "m@1#2:4-6", title: "Memory", document_kind: "pdf", locator: 2,
  excerpt: "working memory", page_label: "12", section: "Recall", passage_kind: "definition",
  follow_through: true, state: "seen", timestamp: 1,
};
const stale = { evidence_id: row.target_id, status: "stale", material_id: "m", revision: 2, locator: 2 };

it("drops the previous conversation's evidence while the new one loads", async () => {
  let finish!: (response: Response) => void;
  vi.mocked(apiFetch)
    .mockResolvedValueOnce(Response.json({ events: [row], receipts: [] }))
    .mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
  const query = renderHook(({ session }) => useActivityEvidence(session, false), {
    initialProps: { session: "session-a" },
  });
  await waitFor(() => expect(query.result.current.rows).toHaveLength(1));
  query.rerender({ session: "session-b" });
  expect(query.result.current.rows).toEqual([]);
  await act(async () => finish(Response.json({
    events: [{ ...row, title: "Probability", target_id: "n@1#3:0-10" }], receipts: [],
  })));
  expect(query.result.current.rows.map(item => item.title)).toEqual(["Probability"]);
});

it("identifies the passage and asks before resolving a changed document's page", async () => {
  const onOpen = vi.fn();
  vi.mocked(apiFetch)
    .mockResolvedValueOnce(Response.json(stale))
    .mockResolvedValueOnce(new Response(null, { status: 404 }));
  render(<EvidenceList rows={[row]} onOpen={onOpen} />);
  fireEvent.click(screen.getByRole("button", { name: /Memory · p. 12.*PDF page 2.*working memory/i }));
  const offer = await screen.findByRole("button", { name: "Open page" });
  expect(onOpen).not.toHaveBeenCalled();
  fireEvent.click(offer);
  expect(await screen.findByRole("status")).toHaveTextContent("This passage could not be found.");
  expect(onOpen).not.toHaveBeenCalled();
});

it("drops an outstanding open when Activity leaves the conversation", async () => {
  let settle!: (response: Response) => void;
  vi.mocked(apiFetch).mockImplementationOnce(() => new Promise(resolve => { settle = resolve; }));
  const onOpen = vi.fn();
  const view = render(<EvidenceList rows={[row]} onOpen={onOpen} />);
  fireEvent.click(screen.getByRole("button", { name: /working memory/ }));
  await waitFor(() => expect(apiFetch).toHaveBeenCalledOnce());
  view.unmount();
  await act(async () => settle(Response.json({ ...stale, status: "current" })));
  expect(vi.mocked(apiFetch).mock.calls[0][1]?.signal?.aborted).toBe(true);
  expect(onOpen).not.toHaveBeenCalled();
});
