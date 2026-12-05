import { afterEach, describe, expect, it, vi } from "vitest";
import type { SchemaActivityEvidenceEvent } from "@/contracts/generated/api";
import { apiFetch } from "@/lib/api";
import { evidenceRows, refreshEvidenceReceipts, resolveEvidence } from "@/lib/reading-activity-evidence";
import { documentSessionReducer, INITIAL_DOCUMENT_SESSION } from "@/features/chat/model/document-session";

vi.mock("@/lib/api", () => ({ apiUrl: (s: string) => s, apiFetch: vi.fn() }));
afterEach(() => vi.resetAllMocks());
const A = "book@1#1:5-9";
const B = "book@1#2:1-5";
const event = (target_id: string, follow_through = false): SchemaActivityEvidenceEvent => ({
  target_id, follow_through, title: "Memory", locator: 1, document_kind: "pdf", excerpt: "",
  passage_kind: "definition", section: "Memory", page_label: "12", timestamp: 1,
});
const receipt = (target_id: string, state: string, ever_visible = false) => ({
  target_id, state, ever_visible, turn_id: "t", surface: "peek", updated_at: 1,
});

describe("Activity evidence", () => {
  it("orders by the latest appearance, retains a follow-through origin and joins only emitted ids", () => {
    const rows = evidenceRows({
      events: [event(A, true), event(B), event(A)],
      receipts: [receipt(A, "hidden", true), receipt(A, "failed"), receipt("unrelated", "visible")],
    });
    expect(rows.map(r => [r.target_id, r.state, r.follow_through])).toEqual([
      [A, "seen", true], [B, "unconfirmed", false],
    ]);
  });
  it.each(["held", "hidden", "failed", "off_page"])("labels %s as not seen unless a surface was visible", state => {
    expect(evidenceRows({ events: [event(B)], receipts: [receipt(B, state)] })[0].state).toBe("not-seen");
    expect(evidenceRows({ events: [event(B)], receipts: [receipt(B, state), receipt(B, "visible")] })[0].state).toBe("seen");
  });
  it("does not equate a paint with confirmed visibility", () => {
    expect(evidenceRows({ events: [event(A)], receipts: [receipt(A, "drawn")] })[0].state).toBe("unconfirmed");
  });
  it("refreshes recent surfaces without dropping historical receipts or reading the full trace again", async () => {
    const signal = new AbortController().signal;
    const snapshot = {
      events: [event(A), event(B)],
      receipts: [receipt(A, "hidden", true), receipt(B, "drawn")],
    };
    vi.mocked(apiFetch).mockResolvedValueOnce(Response.json([receipt(B, "hidden")]));
    const refreshed = await refreshEvidenceReceipts("s", signal, snapshot);
    expect(apiFetch).toHaveBeenCalledWith("/api/reading/receipts?session_id=s", { cache: "no-store", signal });
    expect(evidenceRows(refreshed).map(row => row.state)).toEqual(["not-seen", "seen"]);
  });
  it("encodes the entire id and opens the resolver's current range through the document reducer", async () => {
    const rects = [[0.2, 0.3, 0.4, 0.5]];
    vi.mocked(apiFetch).mockResolvedValueOnce(Response.json({
      status: "current", evidence_id: A, locator: 1, material_id: "book", revision: 1,
      anchored: true, text: "term", rects,
    }));
    const signal = new AbortController().signal;
    const result = await resolveEvidence(A, signal);
    expect(apiFetch).toHaveBeenCalledWith("/api/reading/anchors/book%401%231%3A5-9", { cache: "no-store", signal });
    expect(result.status).toBe("current");
    if (result.status !== "current") throw new Error("Expected a current passage");
    const { peek } = result;
    const opened = documentSessionReducer(INITIAL_DOCUMENT_SESSION, {
      type: "open", materialId: peek.material_id, presentation: "focused", anchor: peek.anchor,
      target: { locator: peek.locator, quote: peek.quote, emphasis: "highlight", expectedRevision: peek.expectedRevision },
    });
    expect(opened.target).toMatchObject({ locator: 1, evidenceId: A, rects, quote: "term", expectedRevision: 1 });
  });
  it("requires a new page-only resolution on stale and never reuses old text or geometry", async () => {
    vi.mocked(apiFetch)
      .mockResolvedValueOnce(Response.json({ status: "stale", evidence_id: A, material_id: "book", revision: 4,
        locator: 1, anchored: true, text: "old text", rects: [[0.2, 0.3, 0.4, 0.5]] }))
      .mockResolvedValueOnce(Response.json({ status: "current", evidence_id: "book@4#1", material_id: "book",
        revision: 4, locator: 1, anchored: false }));
    const signal = new AbortController().signal;
    expect(await resolveEvidence(A, signal)).toEqual({ status: "stale", pageId: "book@4#1" });
    expect(apiFetch).toHaveBeenCalledTimes(1);
    expect(await resolveEvidence("book@4#1", signal)).toEqual({
      status: "current", peek: { reader_action: "goto", material_id: "book", locator: 1, expectedRevision: 4 },
    });
  });
  it.each([[404, "not_found"], [403, "forbidden"]] as const)("keeps the reader closed on HTTP %s", async (code, status) => {
    vi.mocked(apiFetch).mockResolvedValue(new Response(null, { status: code }));
    expect(await resolveEvidence(A, new AbortController().signal)).toEqual({ status });
  });
});
