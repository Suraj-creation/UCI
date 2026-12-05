import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import AssistantResponse from "@/components/common/AssistantResponse";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { initI18n } from "@/i18n/init";
import { apiFetch } from "@/lib/api";

initI18n("en");
vi.mock("@/lib/api", async (original) => ({
  ...await original<typeof import("@/lib/api")>(),
  apiUrl: (path: string) => path,
  apiFetch: vi.fn(),
}));

const first = "abcd1234";
const second = "ef125678";
const secondAnchor = "ef125678@2#7:4-28";
const rects = [[0.1, 0.2, 0.8, 0.3]];

function passage(source_handle: string, material_id: string, turn_id = "turn-1"): StreamEvent {
  const target_id = `${material_id}@2#7:4-28`;
  return {
    type: "tool_result", stage: "responding", source: "immersive_reading",
    content: "", timestamp: 1, turn_id, session_id: "chat-1", seq: 1,
    metadata: { tool: "reader_goto", tool_metadata: {
      reader_action: "goto", source_handle, material_id, material_revision: 2,
      locator: 7, quote: "The exact source passage", verified: true, target_id,
      anchor: { id: target_id, rects },
    } },
  };
}

it("opens the exact second source anchor on a same-numbered page", async () => {
  const open = vi.fn();
  vi.mocked(apiFetch).mockResolvedValueOnce(Response.json({
    evidence_id: secondAnchor, material_id: second, revision: 2, id_revision: 2,
    status: "current", locator: 7, text: "Exactly from the second book", anchored: true, rects,
  }));
  render(<AssistantResponse content="One [d1 p.7], two [d2 p.7], ambiguous [p.7]."
    events={[passage("d1", first), passage("d2", second)]}
    readingMaterialId={first} readingMaterialRevision={2} turnId="turn-1" onOpenDocument={open} />);

  const citation = await screen.findByRole("link", { name: "d2 p.7" });
  expect(screen.getByRole("link", { name: "d1 p.7" }).getAttribute("href")).not.toBe(citation.getAttribute("href"));
  expect(screen.queryByRole("link", { name: "p.7" })).toBeNull();
  fireEvent.click(citation);
  await waitFor(() => expect(open).toHaveBeenCalledWith(expect.objectContaining({
    material_id: second, expectedRevision: 2, locator: 7, quote: "Exactly from the second book",
    anchor: expect.objectContaining({ id: secondAnchor, rects }),
  }), "focused"));
  expect(vi.mocked(apiFetch).mock.calls[0]?.[0]).toBe(`/api/reading/anchors/${encodeURIComponent(secondAnchor)}`);
});

it("leaves citations plain for a different turn, a failed match, or a search hit", async () => {
  const unverified = passage("d2", second);
  (unverified.metadata.tool_metadata as Record<string, unknown>).verified = false;
  const search = passage("d3", second);
  search.metadata.tool = "search_material";
  const open = vi.fn();
  render(<AssistantResponse content="Previous [d1 p.7], guessed [d2 p.7], snippet [d3 p.7]."
    events={[passage("d1", first, "prior-turn"), unverified, search]} turnId="turn-1" onOpenDocument={open} />);
  expect(await screen.findByText(/guessed/)).toHaveTextContent("[d2 p.7]");
  expect(screen.queryAllByRole("link")).toHaveLength(0);
});

it("reports a stale citation instead of opening the current revision", async () => {
  const open = vi.fn();
  vi.mocked(apiFetch).mockResolvedValueOnce(Response.json({
    evidence_id: secondAnchor, material_id: second, revision: 3, id_revision: 2,
    status: "stale", locator: 7,
  }));
  render(<AssistantResponse content="[d2 p.7]" events={[passage("d2", second)]}
    turnId="turn-1" onOpenDocument={open} />);
  fireEvent.click(await screen.findByRole("link", { name: "d2 p.7" }));
  expect(await screen.findByText("This document has changed since this passage was shown.")).toBeInTheDocument();
  expect(open).not.toHaveBeenCalled();
});
