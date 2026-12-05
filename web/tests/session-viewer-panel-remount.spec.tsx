import { act, render, screen } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, expect, it, vi } from "vitest";

import SessionViewerPanel, { type SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import type { DocumentSessionAction, DocumentSessionState } from "@/features/chat/model/document-session";
import { initI18n } from "@/i18n/init";
import { buildSessionActivity } from "@/lib/session-activity";

// The first reply's /chat -> /chat/<id> hop remounts the page and this panel.
// A goto applied just before it must still be on screen after it.

const stage = vi.hoisted(() => ({ dispatch: null as null | ((action: DocumentSessionAction) => void) }));
vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/chat/home/ChatDocumentStage", () => ({
  default: ({ session, dispatch }: { session: DocumentSessionState; dispatch: (action: DocumentSessionAction) => void }) => {
    stage.dispatch = dispatch;
    return (
      <div data-testid="stage">
        {session.materialId} p{session.target?.locator} {session.presentation} follow={String(session.follow)}
        {session.pending ? ` held p${session.pending.locator}` : ""}
      </div>
    );
  },
}));

initI18n("en");

const goto = {
  reader_action: "goto" as const,
  material_id: "mat-1",
  locator: 2,
  quote: "the passage",
  verified: true,
  presentation: "focused" as const,
  material: { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 3 },
};

function panel(sessionId: string, onAutoOpen = vi.fn()) {
  const ref = createRef<SessionViewerPanelHandle>();
  const view = render(
    <SessionViewerPanel
      ref={ref}
      open
      sessionId={sessionId}
      activity={buildSessionActivity([])}
      onClose={() => {}}
      onAutoOpen={onAutoOpen}
    />,
  );
  return { ref, view, onAutoOpen };
}

afterEach(() => vi.restoreAllMocks());

it("resumes the document a goto opened just before a same-session remount", async () => {
  const before = panel("session-hop");
  act(() => before.ref.current?.documentAction(goto));
  expect(await screen.findByTestId("stage")).toHaveTextContent("mat-1 p2 focused follow=true");
  expect(before.onAutoOpen).toHaveBeenCalledTimes(1);
  before.view.unmount();

  const after = panel("session-hop");
  expect(await screen.findByTestId("stage")).toHaveTextContent("mat-1 p2 focused follow=true");
  // Already brought forward before the remount: not revealed a second time.
  expect(after.onAutoOpen).not.toHaveBeenCalled();
  after.view.unmount();
});

it("a goto replayed into the remounted panel as it attaches is held for a user in control", async () => {
  const before = panel("session-held");
  act(() => before.ref.current?.documentAction(goto));
  await screen.findByTestId("stage");
  // The user scrolls the document: follow off.
  act(() => stage.dispatch?.({ type: "user_navigated" }));
  expect(screen.getByTestId("stage")).toHaveTextContent("p2 focused follow=false");
  before.view.unmount();

  // The remounted lazy wrapper replays its queued goto the moment the panel's
  // handle attaches, before any passive effect of the new panel has run.
  let replayed = false;
  const onAutoOpen = vi.fn();
  const after = render(
    <SessionViewerPanel
      ref={(handle) => {
        if (handle && !replayed) {
          replayed = true;
          handle.documentAction({ ...goto, locator: 3 });
        }
      }}
      open
      sessionId="session-held"
      activity={buildSessionActivity([])}
      onClose={() => {}}
      onAutoOpen={onAutoOpen}
    />,
  );
  expect(await screen.findByTestId("stage")).toHaveTextContent("mat-1 p2 focused follow=false held p3");
  after.unmount();
});

it("starts empty for another session, and for the same one a while later", async () => {
  const now = vi.spyOn(Date, "now").mockReturnValue(1_000_000);
  const first = panel("session-a");
  act(() => first.ref.current?.documentAction(goto));
  await screen.findByTestId("stage");
  first.view.unmount();

  const other = panel("session-b");
  await act(async () => {});
  expect(screen.queryByTestId("stage")).toBeNull();
  other.view.unmount();

  const again = panel("session-a");
  act(() => again.ref.current?.documentAction(goto));
  await screen.findByTestId("stage");
  again.view.unmount();
  now.mockReturnValue(1_010_000);
  const later = panel("session-a");
  await act(async () => {});
  expect(screen.queryByTestId("stage")).toBeNull();
  expect(later.onAutoOpen).not.toHaveBeenCalled();
  later.view.unmount();
});
