import { describe, expect, it } from "vitest";
import { extractMessageSegments } from "@/components/chat/home/AskUserOptions";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { readerPeekFrom } from "@/lib/reading-reader-action";

function event(
  type: StreamEvent["type"],
  metadata: Record<string, unknown> = {},
  content = "",
): StreamEvent {
  return {
    type,
    source: "chat",
    stage: "responding",
    content,
    metadata,
    session_id: "session-1",
    turn_id: "turn-1",
    seq: 1,
    timestamp: 0,
  };
}

// The shape a reloaded session serves: the event preview keeps tool_call /
// tool_result rows but drops `content`, and the tool's metadata is nested
// under `tool_metadata` by the dispatcher.
const gotoCall = event("tool_call", {
  call_id: "call-1",
  tool: "reader_goto",
});
const gotoResult = (extra: Record<string, unknown> = {}) =>
  event("tool_result", {
    call_id: "call-1",
    tool_call_id: "call-1",
    tool: "reader_goto",
    assistant_content_offset: 22,
    tool_metadata: {
      material_id: "abc12345",
      reader_action: "goto",
      locator: 4,
      quote: "the stated result",
      verified: true,
      emphasis: "underline",
      material: { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 9 },
      ...extra,
    },
  });
const done = event("done");
const answer = "Here is the passage.\n\nIt says the result holds in general.";

describe("document peeks derived from stored events (replay)", () => {
  it("a stored reader_goto becomes a peek placed at its offset in the answer", () => {
    const segments = extractMessageSegments(
      [gotoCall, gotoResult(), done],
      answer,
      { documentPeeks: true },
    );
    const kinds = segments.map((segment) => segment.kind);
    const peekAt = kinds.indexOf("document_peek");
    expect(peekAt).toBeGreaterThan(-1);
    // Text before the call's offset sits above the peek, the rest below.
    expect(segments[peekAt - 1]).toMatchObject({ kind: "text", text: "Here is the passage.\n\n" });
    expect(segments.at(-1)).toMatchObject({
      kind: "text",
      text: "It says the result holds in general.",
    });
    const peek = segments[peekAt];
    if (peek.kind !== "document_peek") throw new Error("not a peek");
    expect(peek.locator).toBe(4);
    // The peek validates the stored payload itself.
    expect(readerPeekFrom(peek.event)).toMatchObject({
      material_id: "abc12345",
      locator: 4,
      verified: true,
      emphasis: "underline",
    });
  });

  it("the goto's result is not repeated as a trace row; its call row stays", () => {
    const segments = extractMessageSegments([gotoCall, gotoResult(), done], answer, {
      documentPeeks: true,
    });
    const traced = segments.flatMap((segment) =>
      segment.kind === "trace" ? segment.events : [],
    );
    expect(traced.some((row) => row.type === "tool_result")).toBe(false);
  });

  it("an unverified goto still yields a peek, marked unverified", () => {
    const segments = extractMessageSegments(
      [gotoCall, gotoResult({ verified: false, quote: "" }), done],
      answer,
      { documentPeeks: true },
    );
    const peek = segments.find((segment) => segment.kind === "document_peek");
    if (!peek || peek.kind !== "document_peek") throw new Error("missing peek");
    expect(readerPeekFrom(peek.event)?.verified).toBe(false);
  });

  it("without the option (Reading workspace, flag off) the layout is unchanged", () => {
    const withOff = extractMessageSegments([gotoCall, gotoResult(), done], answer);
    expect(withOff.some((segment) => segment.kind === "document_peek")).toBe(false);
  });

  it("a stored reader_annotate (older shape, no verified/material) replays as a peek", () => {
    const annotate = event("tool_result", {
      tool_call_id: "call-2",
      tool: "reader_annotate",
      tool_metadata: {
        material_id: "abc12345",
        reader_action: "annotate",
        locator: 2,
        quote: "A schema is a mental structure.",
        annotation: { annotation_id: "a1", author: "assistant", kind: "highlight" },
      },
    });
    const segments = extractMessageSegments([annotate, done], answer, {
      documentPeeks: true,
    });
    const peek = segments.find((segment) => segment.kind === "document_peek");
    if (!peek || peek.kind !== "document_peek") throw new Error("missing peek");
    expect(peek.locator).toBe(2);
    expect(readerPeekFrom(peek.event)).toMatchObject({
      reader_action: "annotate",
      verified: true,
      quote: "A schema is a mental structure.",
    });
  });

  it("present and gotos without a document are not peeks", () => {
    const segments = extractMessageSegments(
      [
        event("tool_result", {
          tool_metadata: { reader_action: "annotate", locator: 2 },
        }),
        event("tool_result", {
          tool_metadata: { reader_action: "present", presentation: "minimized" },
        }),
        event("tool_result", { tool_metadata: { reader_action: "goto", locator: 3 } }),
        done,
      ],
      answer,
      { documentPeeks: true },
    );
    expect(segments.some((segment) => segment.kind === "document_peek")).toBe(false);
  });

  describe("one peek per passage", () => {
    const rects = [[0.1, 0.2, 0.6, 0.22]];
    const anchor = (id: string) => ({ id, rects, occurrence: 1, occurrences: 1, match: "exact" });
    const annotateResult = (extra: Record<string, unknown> = {}) =>
      event("tool_result", {
        call_id: "call-2",
        tool_call_id: "call-2",
        tool: "reader_annotate",
        tool_metadata: {
          material_id: "abc12345",
          reader_action: "annotate",
          locator: 4,
          quote: "the stated result",
          verified: true,
          ...extra,
        },
      });
    const peeks = (events: StreamEvent[]) =>
      extractMessageSegments(events, answer, { documentPeeks: true }).filter(
        (segment) => segment.kind === "document_peek",
      );

    it("the same anchor id twice is one peek carrying the later event", () => {
      const later = gotoResult({ anchor: anchor("a:1:4:0-9"), emphasis: "highlight" });
      const found = peeks([gotoResult({ anchor: anchor("a:1:4:0-9") }), later, done]);
      expect(found).toHaveLength(1);
      expect(found[0]).toMatchObject({ event: later });
    });

    it("a goto then an annotate on one anchor is one peek, the annotate", () => {
      const mark = annotateResult({ anchor: anchor("a:1:4:0-9") });
      const found = peeks([gotoResult({ anchor: anchor("a:1:4:0-9") }), mark, done]);
      expect(found).toHaveLength(1);
      expect(found[0]).toMatchObject({ event: mark });
    });

    it("different anchor ids stay two peeks", () => {
      expect(
        peeks([
          gotoResult({ anchor: anchor("a:1:4:0-9") }),
          annotateResult({ anchor: anchor("a:1:4:20-29") }),
          done,
        ]),
      ).toHaveLength(2);
    });

    it("an unverified goto then a verified one on the page leaves the verified", () => {
      const verified = gotoResult();
      const found = peeks([gotoResult({ verified: false }), verified, done]);
      expect(found).toHaveLength(1);
      expect(found[0]).toMatchObject({ event: verified });
    });

    it("a verified goto then an unverified one on the page leaves the verified", () => {
      const verified = gotoResult();
      const found = peeks([verified, gotoResult({ verified: false }), done]);
      expect(found).toHaveLength(1);
      expect(found[0]).toMatchObject({ event: verified });
    });

    it("events without anchors keep today's count", () => {
      expect(peeks([gotoResult(), annotateResult(), done])).toHaveLength(2);
    });
  });

  describe("answer placement around a peek", () => {
    const callAt = (offset: number) =>
      event("tool_call", { call_id: "call-1", tool: "reader_goto", assistant_content_offset: offset });
    const resultNoOffset = () => {
      const r = gotoResult();
      delete (r.metadata as Record<string, unknown>).assistant_content_offset;
      return r;
    };

    it("a reloaded peek with no offset of its own takes its call's: the answer trails it", () => {
      const segments = extractMessageSegments([callAt(0), resultNoOffset(), done], answer, {
        documentPeeks: true,
      });
      const peekAt = segments.findIndex((segment) => segment.kind === "document_peek");
      expect(peekAt).toBeGreaterThan(-1);
      expect(segments.slice(0, peekAt).some((segment) => segment.kind === "text")).toBe(false);
      const last = segments.at(-1);
      expect(last).toMatchObject({ kind: "text", text: answer });
    });

    it("a peek with no offset anywhere keeps its place; the answer trails it", () => {
      const call = callAt(0);
      delete (call.metadata as Record<string, unknown>).assistant_content_offset;
      const segments = extractMessageSegments([call, resultNoOffset(), done], answer, {
        documentPeeks: true,
      });
      const peekAt = segments.findIndex((segment) => segment.kind === "document_peek");
      expect(segments.slice(0, peekAt).some((segment) => segment.kind === "text")).toBe(false);
      expect(segments.at(-1)).toMatchObject({ kind: "text", text: answer });
    });

    it("a follow-through peek (call offset = answer length) sits after the whole answer", () => {
      const segments = extractMessageSegments(
        [callAt(answer.length), resultNoOffset(), done],
        answer,
        { documentPeeks: true },
      );
      const peekAt = segments.findIndex((segment) => segment.kind === "document_peek");
      expect(segments.slice(0, peekAt).find((segment) => segment.kind === "text")).toMatchObject({
        text: answer,
      });
      expect(segments.slice(peekAt + 1).some((segment) => segment.kind === "text")).toBe(false);
    });
  });
});
