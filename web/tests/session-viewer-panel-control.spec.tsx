import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, expect, it, vi } from "vitest";

import SessionViewerPanel, { type SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import type { DocumentSessionState } from "@/features/chat/model/document-session";
import { initI18n } from "@/i18n/init";
import type { ReaderActionPayload } from "@/lib/reading-reader-action";
import { buildSessionActivity } from "@/lib/session-activity";
import type { SavedDocument } from "@/lib/session-api";

// The user keeps control of the document view (F2 rule 5): the agent never
// reopens a panel the user minimised or closed. The panel's dispatch sites
// are exercised here; the rules themselves are in chat-document-session.spec.

vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/chat/home/ChatDocumentStage", () => ({
  default: ({ session }: { session: DocumentSessionState }) => (
    <div data-testid="stage">
      p{session.target?.locator} {session.presentation} follow={String(session.follow)} hidden=
      {String(session.userHidden)} count={session.heldCount}
      {session.pending ? ` held p${session.pending.locator}` : ""}
    </div>
  ),
}));

initI18n("en");

const material = { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 3 };
const goto = (locator: number, presentation: ReaderActionPayload["presentation"] = "focused"): ReaderActionPayload => ({
  reader_action: "goto",
  material_id: "mat-1",
  locator,
  quote: "the passage",
  verified: true,
  presentation,
  material,
});
const agentPresent = (presentation: ReaderActionPayload["presentation"]): ReaderActionPayload => ({
  reader_action: "present",
  material_id: "mat-1",
  presentation,
});

/** The panel as the chat shell hosts it: `open` is the shell's state. */
function mount(sessionId: string, savedDocuments?: Record<string, SavedDocument>) {
  const ref = createRef<SessionViewerPanelHandle>();
  const onAutoOpen = vi.fn();
  const onClose = vi.fn();
  const element = (open: boolean) => (
    <SessionViewerPanel
      ref={ref}
      open={open}
      sessionId={sessionId}
      savedDocuments={savedDocuments}
      activity={buildSessionActivity([])}
      onClose={onClose}
      onAutoOpen={onAutoOpen}
    />
  );
  const view = render(element(true));
  return { ref, onAutoOpen, onClose, setOpen: (open: boolean) => view.rerender(element(open)), view };
}

afterEach(() => vi.restoreAllMocks());

it("shows a tab per opened PDF and closes the active tab without closing the other book", async () => {
  const panel = mount("multi-source-tabs", {
    "mat-1": { material_id: "mat-1", revision: 1, locator: 3, presentation: "workspace" },
  });
  act(() => panel.ref.current?.documentAction(goto(2, "workspace")));
  act(() => panel.ref.current?.documentAction({
    ...goto(1),
    material_id: "mat-2",
    material: { ...material, title: "Workbook", filename: "workbook.pdf" },
  }));
  const paper = await screen.findByRole("button", { name: "Paper" });
  expect(screen.getByRole("button", { name: "Workbook" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(paper);
  expect(screen.getByTestId("stage")).toHaveTextContent("p3 workspace follow=false");
  expect(paper).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(within(paper.parentElement!).getByRole("button", { name: "Close tab" }));
  expect(screen.queryByRole("button", { name: "Paper" })).toBeNull();
  expect(screen.getByRole("button", { name: "Workbook" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("stage")).toHaveTextContent("p1 focused");
  expect(panel.onClose).not.toHaveBeenCalled();
  panel.view.unmount();
});

it("after the user minimises, agent requests for the panel are held and never open it", async () => {
  const panel = mount("control-minimise");
  act(() => panel.ref.current?.documentAction(goto(2)));
  expect(await screen.findByTestId("stage")).toHaveTextContent("p2 focused follow=true hidden=false");
  expect(panel.onAutoOpen).toHaveBeenCalledTimes(1);

  // The panel is aria-hidden until its slide-in frame has passed.
  fireEvent.click(await screen.findByRole("button", { name: "Minimize document" }));
  expect(panel.onClose).toHaveBeenCalled();
  panel.setOpen(false);
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 minimized follow=false hidden=true count=0");

  act(() => panel.ref.current?.documentAction(goto(3)));
  act(() => panel.ref.current?.documentAction(agentPresent("focused")));
  act(() => panel.ref.current?.documentAction(agentPresent("workspace")));
  act(() => panel.ref.current?.documentAction(goto(3, "workspace")));
  // Never brought forward: the reopen effect (a user act) cannot run on the agent's behalf.
  expect(panel.onAutoOpen).toHaveBeenCalledTimes(1);
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 minimized follow=false hidden=true count=2 held p3");

  // The user reopens the panel: the document shows where they left it, and offers the held target.
  panel.setOpen(true);
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 focused follow=false hidden=false count=2 held p3");
  panel.view.unmount();
});

it("closing the panel from the chat header puts the document away like minimise", async () => {
  const panel = mount("control-header");
  act(() => panel.ref.current?.documentAction(goto(2)));
  await screen.findByTestId("stage");
  // The header's panel button only flips `open`; closePanel never runs.
  panel.setOpen(false);
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 minimized follow=false hidden=true");
  act(() => panel.ref.current?.documentAction(goto(3)));
  expect(panel.onAutoOpen).toHaveBeenCalledTimes(1);
  expect(screen.getByTestId("stage")).toHaveTextContent("minimized follow=false hidden=true count=1 held p3");
  panel.setOpen(true);
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 focused follow=false hidden=false count=1 held p3");
  panel.view.unmount();
});

it("an agent minimise is not the user's: the agent may bring its own minimise back", async () => {
  const panel = mount("control-agent-minimise");
  act(() => panel.ref.current?.documentAction(goto(2)));
  await screen.findByTestId("stage");
  act(() => panel.ref.current?.documentAction(agentPresent("minimized")));
  expect(panel.onClose).toHaveBeenCalled();
  panel.setOpen(false);
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 minimized follow=true hidden=false");
  act(() => panel.ref.current?.documentAction(goto(3)));
  expect(panel.onAutoOpen).toHaveBeenCalledTimes(2);
  panel.view.unmount();
});

it("after the user closes the document tab, an agent goto for the panel stays a card", async () => {
  const panel = mount("control-close");
  act(() => panel.ref.current?.documentAction(goto(2)));
  await screen.findByTestId("stage");
  // The document tab is the only tab: its close button is the only "Close tab".
  fireEvent.click(await screen.findByRole("button", { name: "Close tab" }));
  expect(screen.queryByTestId("stage")).toBeNull();
  expect(panel.onClose).toHaveBeenCalled();
  panel.setOpen(false);
  act(() => panel.ref.current?.documentAction(goto(3)));
  act(() => panel.ref.current?.documentAction(agentPresent("focused")));
  expect(panel.onAutoOpen).toHaveBeenCalledTimes(1);
  expect(screen.queryByTestId("stage")).toBeNull();
  panel.view.unmount();
});
