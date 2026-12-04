import { afterEach, describe, expect, it, vi } from "vitest";
import {
  buildEvidenceRows,
  fetchReceipts,
  resolveEvidence,
  withReceipts,
  type EvidenceRow,
  type ReceiptRow,
} from "@/components/chat/home/session-evidence";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { buildSessionActivity } from "@/lib/session-activity";

const apiFetch = vi.hoisted(() => vi.fn());
vi.mock("@/lib/api", () => ({
  apiFetch,
  apiUrl: (path: string) => path,
}));

afterEach(() => {
  apiFetch.mockReset();
});

const MATERIAL = { title: "Cognitive Psychology", filename: "cog.pdf", kind: "pdf", unit_count: 540 };

/** A stored reader result, as a reloaded session serves it (metadata nested by the dispatcher). */
function result(
  targetId: string,
  extra: Record<string, unknown> = {},
  action: "goto" | "annotate" = "goto",
): StreamEvent {
  return {
    type: "tool_result",
    source: "chat",
    stage: "responding",
    content: "",
    metadata: {
      tool: action === "goto" ? "reader_goto" : "reader_annotate",
      tool_metadata: {
        material_id: targetId.split("@")[0],
        reader_action: action,
        locator: Number(/#(\d+)/.exec(targetId)?.[1]),
        target_id: targetId,
        material: MATERIAL,
        ...extra,
      },
    },
    timestamp: 0,
  };
}

const A = "mat-1@2#276:100-180";
const B = "mat-1@2#278:40-90";
const C = "mat-2@1#5";

const receipt = (
  target_id: string,
  state: string,
  ever_visible = state === "visible",
  surface = "panel",
): ReceiptRow => ({ turn_id: "t1", target_id, surface, state, ever_visible, updated_at: 1 });

describe("buildEvidenceRows", () => {
  it("makes one row per evidence id, newest first", () => {
    const rows = buildEvidenceRows([result(A), result(B), result(C)]);
    expect(rows.map((row) => row.id)).toEqual([C, B, A]);
  });

  it("shows a passage shown again once, as the newest", () => {
    const rows = buildEvidenceRows([result(A), result(B), result(A, {}, "annotate")]);
    expect(rows.map((row) => row.id)).toEqual([A, B]);
  });

  it("takes the source, pages, kind and section from the result and the id", () => {
    const [row] = buildEvidenceRows([
      result(A, { page_label: "548", passage_kind: "definition", section: "Semantic memory" }),
    ]);
    expect(row).toMatchObject({
      id: A,
      materialId: "mat-1",
      locator: 276,
      pageLabel: "548",
      title: "Cognitive Psychology",
      kind: "definition",
      section: "Semantic memory",
      anchored: true,
      followThrough: false,
      material: MATERIAL,
    });
  });

  it("reads a numeric printed page, and leaves out what the result does not say", () => {
    const [row] = buildEvidenceRows([result(C, { page_label: 7, material: undefined })]);
    expect(row).toMatchObject({ pageLabel: "7", title: "", kind: "", section: "", anchored: false });
    expect(row.material).toBeUndefined();
  });

  it("marks a follow-through origin, by the latest showing", () => {
    const rows = buildEvidenceRows([result(A, { origin: "followthrough" }), result(B)]);
    expect(rows.find((row) => row.id === A)?.followThrough).toBe(true);
    expect(rows.find((row) => row.id === B)?.followThrough).toBe(false);
    // The model shows it again later: the latest showing is the model's.
    const again = buildEvidenceRows([result(A, { origin: "followthrough" }), result(A)]);
    expect(again[0].followThrough).toBe(false);
  });

  it("skips results that are not a reader goto or annotate with a well-formed id", () => {
    const rows = buildEvidenceRows([
      result("not an id"),
      result(A, { reader_action: "present", presentation: "focused" }),
      result(A, { reader_action: "switch_tab" }),
      { ...result(B), type: "tool_call" },
      result(C),
    ]);
    expect(rows.map((row) => row.id)).toEqual([C]);
  });

  it("is fed by the conversation's stored results through the eager fold", () => {
    const activity = buildSessionActivity([
      {
        role: "assistant",
        content: "",
        events: [
          { ...result(A), type: "tool_call" },
          result(A),
          result(B, { origin: "followthrough" }),
        ],
      },
      { role: "assistant", content: "", events: [result(C)] },
    ]);
    expect(buildEvidenceRows(activity.readerResults).map((row) => row.id)).toEqual([C, B, A]);
  });
});

describe("withReceipts", () => {
  const rows = (): EvidenceRow[] => buildEvidenceRows([result(A), result(B), result(C)]);
  const seen = (receipts: ReceiptRow[]) =>
    Object.fromEntries(withReceipts(rows(), receipts).map((row) => [row.id, row.seen]));

  it("is seen with a visible receipt, not seen with only unseen ones, unconfirmed with none", () => {
    expect(seen([receipt(A, "visible"), receipt(B, "hidden")])).toEqual({
      [A]: "seen",
      [B]: "not_seen",
      [C]: "unconfirmed",
    });
  });

  it("counts held, hidden, failed and drawn-out-of-view as not seen", () => {
    for (const state of ["held", "hidden", "failed", "drawn"]) {
      expect(seen([receipt(A, state)])[A]).toBe("not_seen");
    }
  });

  it("keeps a seen passage seen: any surface or turn that saw it counts", () => {
    // Visible in the peek (one turn), hidden in the panel (another turn, never visible there).
    expect(
      seen([receipt(A, "visible", true, "peek"), receipt(A, "hidden", false, "panel")])[A],
    ).toBe("seen");
    // The latest state is hidden, but the server says it was visible once.
    expect(seen([receipt(B, "hidden", true)])[B]).toBe("seen");
    // Not the other way round: a later visible receipt settles it.
    expect(seen([receipt(A, "hidden"), receipt(A, "visible")])[A]).toBe("seen");
  });

  it("never infers a state: no receipts leaves every row unconfirmed, and order is kept", () => {
    const entries = withReceipts(rows(), []);
    expect(entries.map((row) => [row.id, row.seen])).toEqual([
      [C, "unconfirmed"],
      [B, "unconfirmed"],
      [A, "unconfirmed"],
    ]);
  });

  it("ignores receipts for other targets", () => {
    expect(seen([receipt("other@1#1", "visible")])).toEqual({
      [A]: "unconfirmed",
      [B]: "unconfirmed",
      [C]: "unconfirmed",
    });
  });
});

const json = (body: unknown, status = 200) =>
  ({ ok: status >= 200 && status < 300, status, json: async () => body }) as Response;

describe("fetchReceipts", () => {
  it("reads the session's receipts", async () => {
    apiFetch.mockResolvedValue(json([receipt(A, "visible"), { nonsense: true }]));
    expect(await fetchReceipts("s 1")).toEqual([receipt(A, "visible")]);
    expect(apiFetch.mock.calls[0][0]).toBe("/api/reading/receipts?session_id=s%201");
  });

  it("is no receipts at all when the read fails", async () => {
    apiFetch.mockResolvedValue(json({ detail: "no" }, 404));
    expect(await fetchReceipts("s")).toEqual([]);
    apiFetch.mockRejectedValue(new Error("offline"));
    expect(await fetchReceipts("s")).toEqual([]);
  });
});

describe("resolveEvidence", () => {
  const anchored = buildEvidenceRows([result(A, { emphasis: "underline" })])[0];
  const bare = buildEvidenceRows([result(C)])[0];
  const info = (extra: Record<string, unknown> = {}) => ({
    evidence_id: A,
    status: "current",
    material_id: "mat-1",
    title: "Cognitive Psychology",
    revision: 2,
    id_revision: 2,
    unit: "page",
    locator: 276,
    page_label: "548",
    anchored: true,
    start: 100,
    end: 180,
    text: "Semantic memory is general knowledge.",
    rects: [[0.1, 0.2, 0.8, 0.25]],
    ...extra,
  });

  it("current: opens the document at the range, with the server's text and rectangles", async () => {
    apiFetch.mockResolvedValue(json(info()));
    const resolution = await resolveEvidence(anchored);
    // The id holds `#`, which has to travel as %23.
    expect(apiFetch.mock.calls[0][0]).toBe(`/api/reading/anchors/${encodeURIComponent(A)}`);
    expect(apiFetch.mock.calls[0][0]).toContain("%23");
    expect(resolution).toMatchObject({
      status: "current",
      open: {
        reader_action: "goto",
        material_id: "mat-1",
        locator: 276,
        quote: "Semantic memory is general knowledge.",
        verified: true,
        emphasis: "underline",
        material: MATERIAL,
        anchor: { id: A, rects: [[0.1, 0.2, 0.8, 0.25]] },
      },
    });
  });

  it("current, a bare page: opens the page without a mark", async () => {
    apiFetch.mockResolvedValue(
      json(info({ evidence_id: C, anchored: false, text: "", rects: [], start: null, end: null, locator: 5 })),
    );
    const resolution = await resolveEvidence(bare);
    expect(resolution.status).toBe("current");
    if (resolution.status !== "current") return;
    expect(resolution.open).toMatchObject({ material_id: "mat-1", locator: 5 });
    expect(resolution.open.quote).toBeUndefined();
    expect(resolution.open.anchor).toBeUndefined();
    expect(resolution.open.verified).toBeUndefined();
  });

  it("stale: says so, and offers the page without the old range", async () => {
    apiFetch.mockResolvedValue(
      json(info({ status: "stale", text: "old words", rects: [], id_revision: 1, reason: "moved" })),
    );
    const resolution = await resolveEvidence(anchored);
    expect(resolution.status).toBe("stale");
    if (resolution.status !== "stale") return;
    expect(resolution.open).toMatchObject({ material_id: "mat-1", locator: 276 });
    expect(resolution.open.quote).toBeUndefined();
    expect(resolution.open.anchor).toBeUndefined();
  });

  it("not_found: a 404 says the passage is gone", async () => {
    apiFetch.mockResolvedValue(json({ detail: "No material" }, 404));
    expect(await resolveEvidence(anchored)).toEqual({ status: "not_found" });
  });

  it("error: a failed lookup is neither found nor not found", async () => {
    apiFetch.mockResolvedValue(json({ detail: "forbidden" }, 403));
    expect(await resolveEvidence(anchored)).toEqual({ status: "error" });
    apiFetch.mockRejectedValue(new Error("offline"));
    expect(await resolveEvidence(anchored)).toEqual({ status: "error" });
    apiFetch.mockResolvedValue(json(info({ status: "weird" })));
    expect(await resolveEvidence(anchored)).toEqual({ status: "error" });
  });
});
