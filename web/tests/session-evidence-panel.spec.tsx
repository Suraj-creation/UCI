import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import SessionViewerPanel from "@/components/chat/home/SessionViewerPanel";
import type { DocumentSessionState } from "@/features/chat/model/document-session";
import type { MessageItem } from "@/features/chat/ChatStateAdapter";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { initI18n } from "@/i18n/init";
import { buildSessionActivity } from "@/lib/session-activity";

// C3: the Activity panel's "Evidence in this conversation". The rows come from
// the conversation's stored reader results and the draw receipts; opening one
// goes through the resolver and then the same `open` the card action uses.

vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/chat/home/ChatDocumentStage", () => ({
  default: ({ session }: { session: DocumentSessionState }) => (
    <div data-testid="stage">
      p{session.target?.locator} {session.presentation} id={session.target?.evidenceId ?? "-"} rects=
      {session.target?.rects?.length ?? 0} quote={session.target?.quote ?? "-"} title=
      {session.material?.title ?? "-"}
    </div>
  ),
}));

initI18n("en");

const MATERIAL = { title: "Cognitive Psychology", filename: "cog.pdf", kind: "pdf", unit_count: 540 };
// A distinct session per mount: the panel carries an open document across a remount of the same session.
let sessions = 0;
const A = "mat-1@2#276:100-180";
const B = "mat-1@2#278:40-90";
const C = "mat-1@2#300";

function result(targetId: string, extra: Record<string, unknown> = {}): StreamEvent {
  return {
    type: "tool_result",
    source: "chat",
    stage: "responding",
    content: "",
    metadata: {
      tool: "reader_goto",
      tool_metadata: {
        material_id: "mat-1",
        reader_action: "goto",
        target_id: targetId,
        material: MATERIAL,
        ...extra,
      },
    },
    timestamp: 0,
  };
}

const call = (): StreamEvent => ({ ...result(A), type: "tool_call" });

const messages: MessageItem[] = [
  { role: "user", content: "show me", attachments: [{ type: "document", filename: "notes.pdf", id: "att-1" }] },
  {
    role: "assistant",
    content: "",
    events: [
      call(),
      result(A, { locator: 276, page_label: "548", passage_kind: "definition", section: "Semantic memory" }),
      call(),
      result(B, { locator: 278, passage_kind: "statement", origin: "followthrough" }),
      call(),
      // A printed label equal to the PDF page is shown once.
      result(C, { locator: 300, page_label: "300" }),
    ],
  },
] as MessageItem[];

type Reply = { status: number; body?: unknown };
let receipts: Reply | ((sessionId: string) => Promise<Reply>);
/** A reply, or a function that answers later (a lookup still in flight). */
let anchors: Record<string, Reply | (() => Promise<Reply>)>;

beforeEach(() => {
  receipts = { status: 200, body: [] };
  anchors = {};
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input), "http://localhost");
      const found = url.pathname === "/api/reading/receipts"
        ? typeof receipts === "function"
          ? () => (receipts as (sessionId: string) => Promise<Reply>)(url.searchParams.get("session_id") ?? "")
          : receipts
        : anchors[decodeURIComponent(url.pathname.slice("/api/reading/anchors/".length))] ?? { status: 404 };
      const reply = typeof found === "function" ? await found() : found;
      return {
        ok: reply.status >= 200 && reply.status < 300,
        status: reply.status,
        json: async () => reply.body ?? {},
      } as Response;
    }),
  );
});
afterEach(() => vi.unstubAllGlobals());

const receiptRow = (target_id: string, state: string, ever_visible = state === "visible") => ({
  turn_id: "t1",
  target_id,
  surface: "panel",
  state,
  ever_visible,
  updated_at: 1,
});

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
  rects: [[0.1, 0.2, 0.8, 0.25], [0.1, 0.26, 0.5, 0.3]],
  ...extra,
});

const panel = (list: MessageItem[], sessionId: string) => (
  <SessionViewerPanel
    open
    sessionId={sessionId}
    activity={buildSessionActivity(list)}
    onClose={() => {}}
    onAutoOpen={() => {}}
  />
);

/** The panel is aria-hidden until its slide-in frame has passed: wait for the Activity view to be reachable. */
async function mount(list: MessageItem[] = messages, sessionId = `session-evidence-${++sessions}`) {
  const view = render(panel(list, sessionId));
  await screen.findByRole("button", { name: "Back to conversation" });
  return view;
}

const rowFor = (title: RegExp | string) =>
  screen.getAllByRole("button").filter((button) => within(button).queryByText(title))[0];

it("lists the evidence between Tools used and Attachments, newest first, with page, kind and section", async () => {
  await mount();
  await screen.findByText("Evidence in this conversation");
  const order = ["Tools used", "Evidence in this conversation", "Attachments"].map((name) =>
    screen.getByRole("heading", { name }),
  );
  order.forEach((heading, i) => {
    if (i > 0) {
      expect(order[i - 1].compareDocumentPosition(heading) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  });

  const rows = screen.getAllByRole("button").filter((button) => button.textContent?.includes("Cognitive Psychology"));
  expect(rows).toHaveLength(3);
  expect(rows[0]).toHaveTextContent("p. 300");
  expect(rows[0]).not.toHaveTextContent("PDF");
  expect(rows[1]).toHaveTextContent("p. 278 · Statement");
  expect(rows[2]).toHaveTextContent("p. 548 (PDF 276) · Definition · Semantic memory");
});

it("marks the follow-through row, and only that one", async () => {
  await mount();
  await screen.findByText("Evidence in this conversation");
  expect(screen.getAllByText("On request")).toHaveLength(1);
  expect(rowFor(/Statement/)).toHaveTextContent("On request");
});

it("shows what the receipts say, and unconfirmed where there is none", async () => {
  receipts = {
    status: 200,
    body: [receiptRow(A, "visible"), receiptRow(B, "hidden"), receiptRow(B, "held")],
  };
  await mount();
  await waitFor(() => expect(rowFor(/Definition/)).toHaveTextContent("Seen"));
  expect(rowFor(/Statement/)).toHaveTextContent("Not seen");
  expect(rowFor(/p\. 300/)).toHaveTextContent("Unconfirmed");
});

it("is unconfirmed everywhere when the receipts cannot be read", async () => {
  receipts = { status: 500 };
  await mount();
  await screen.findByText("Evidence in this conversation");
  await waitFor(() => expect(fetch).toHaveBeenCalled());
  expect(screen.getAllByText("Unconfirmed")).toHaveLength(3);
  expect(screen.queryByText("Seen")).toBeNull();
});

it("opens a current row in the document at its range with its rectangles", async () => {
  anchors[A] = { status: 200, body: info() };
  await mount();
  fireEvent.click(await screen.findByText(/Definition/));
  const stage = await screen.findByTestId("stage");
  expect(stage).toHaveTextContent(`p276 focused id=${A} rects=2 quote=Semantic memory is general knowledge.`);
  expect(stage).toHaveTextContent("title=Cognitive Psychology");
});

it("stale: says the document changed and offers the page, which opens without a mark", async () => {
  anchors[A] = {
    status: 200,
    body: info({ status: "stale", id_revision: 1, text: "", rects: [], reason: "moved" }),
  };
  await mount();
  fireEvent.click(await screen.findByText(/Definition/));
  expect(await screen.findByText("The document has changed since this was shown.")).toBeInTheDocument();
  // Nothing opened yet.
  expect(screen.queryByTestId("stage")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Open page 276" }));
  const stage = await screen.findByTestId("stage");
  expect(stage).toHaveTextContent("p276 focused id=- rects=0 quote=-");
});

it("not_found: says so and opens nothing", async () => {
  anchors[A] = { status: 404, body: { detail: "No material" } };
  await mount();
  fireEvent.click(await screen.findByText(/Definition/));
  expect(await screen.findByText("This passage is no longer in the document.")).toBeInTheDocument();
  expect(screen.queryByTestId("stage")).toBeNull();
});

it("a failed lookup says it could not open, and a second click tries again", async () => {
  anchors[A] = { status: 500 };
  await mount();
  fireEvent.click(await screen.findByText(/Definition/));
  expect(await screen.findByText("Could not open this passage. Try again.")).toBeInTheDocument();
  anchors[A] = { status: 200, body: info() };
  fireEvent.click(screen.getByText(/Definition/));
  expect(await screen.findByTestId("stage")).toHaveTextContent("p276 focused");
});

it("a lookup that finishes after another row was clicked opens nothing", async () => {
  let release = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  anchors[A] = async () => {
    await gate;
    return { status: 200, body: info() };
  };
  anchors[B] = { status: 404 };
  await mount();
  fireEvent.click(await screen.findByText(/Definition/));
  fireEvent.click(screen.getByText(/Statement/));
  expect(await screen.findByText("This passage is no longer in the document.")).toBeInTheDocument();
  await act(async () => {
    release();
    await new Promise((resolve) => setTimeout(resolve, 30));
  });
  expect(screen.queryByTestId("stage")).toBeNull();
});

it("does not show another conversation's receipts while this one's are loading", async () => {
  receipts = (sessionId) =>
    sessionId.endsWith("-a")
      ? Promise.resolve({ status: 200, body: [receiptRow(A, "visible")] })
      : new Promise<Reply>(() => {});
  const view = await mount(messages, "evidence-a");
  await waitFor(() => expect(rowFor(/Definition/)).toHaveTextContent("Seen"));
  view.rerender(panel(messages, "evidence-b"));
  await waitFor(() => expect(rowFor(/Definition/)).toHaveTextContent("Unconfirmed"));
  expect(screen.queryByText("Seen")).toBeNull();
});

it("has no evidence section for a conversation that showed nothing", async () => {
  await mount([{ role: "user", content: "hello", attachments: [{ type: "document", filename: "n.pdf", id: "a" }] }] as MessageItem[]);
  expect(screen.queryByText("Evidence in this conversation")).toBeNull();
});
