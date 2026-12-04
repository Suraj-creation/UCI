import { act, fireEvent, render, screen } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import SessionViewerPanel, { type SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import {
  DOCUMENT_WRITE_DELAY_MS,
  getContinuity,
  resetContinuity,
} from "@/features/chat/model/document-continuity";
import type {
  DocumentSessionAction,
  DocumentSessionState,
} from "@/features/chat/model/document-session";
import { initI18n } from "@/i18n/init";
import { buildSessionActivity } from "@/lib/session-activity";

// The real panel keeps the conversation's record of the document (slice C2):
// what its dispatch sites and the reader's report make the user's own is
// written; the agent's is not. The stage is stubbed with buttons that make the
// reports the real stage makes (tests/chat-document-continuity-stage.spec.tsx).

const api = vi.hoisted(() => ({ calls: [] as unknown[][] }));
vi.mock("@/lib/session-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  updateDocumentSession: vi.fn(async (...args: unknown[]) => {
    api.calls.push(args);
  }),
}));
vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/chat/home/ChatDocumentStage", () => ({
  default: ({
    session,
    dispatch,
  }: {
    session: DocumentSessionState;
    dispatch: (action: DocumentSessionAction) => void;
  }) => {
    const report = (locator: number) =>
      dispatch({ type: "viewed", materialId: "mat-1", locator, revision: 2 });
    return (
      <div data-testid="stage">
        p{session.target?.locator} {session.presentation}
        <button onClick={() => report(session.target?.locator ?? 1)}>report</button>
        <button
          onClick={() => {
            dispatch({ type: "user_navigated" });
            report(44);
          }}
        >
          scroll
        </button>
        <button onClick={() => dispatch({ type: "present", presentation: "workspace" })}>widen</button>
      </div>
    );
  },
}));

initI18n("en");

const material = { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 80 };
const sent = () => api.calls.map(([, document]) => document);
const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

function mount(sessionId: string) {
  const ref = createRef<SessionViewerPanelHandle>();
  const view = render(
    <SessionViewerPanel
      ref={ref}
      open
      sessionId={sessionId}
      activity={buildSessionActivity([])}
      onClose={vi.fn()}
      onAutoOpen={vi.fn()}
    />,
  );
  return { ref, view };
}

beforeEach(() => {
  api.calls = [];
  resetContinuity();
});
afterEach(() => {
  vi.useRealTimers();
  resetContinuity();
});

it("a user open at a page, the user's scroll and size and the tab close are the record's; the agent's jump is not", async () => {
  const panel = mount("c2-panel");
  act(() =>
    panel.ref.current?.documentAction({
      reader_action: "goto",
      material_id: "mat-1",
      locator: 5,
      verified: true,
      quote: "the passage",
      presentation: "focused",
      material,
    }),
  );
  await screen.findByTestId("stage");
  // The panel is aria-hidden until its slide-in frame has passed.
  const closeTab = await screen.findByRole("button", { name: "Close tab" });
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  expect(getContinuity("c2-panel").open).toBe(true);

  // The agent's page, reported by the reader, is not written.
  fireEvent.click(screen.getByText("report"));
  await wait(DOCUMENT_WRITE_DELAY_MS * 2);
  expect(api.calls).toEqual([]);

  // The user's own scroll is.
  fireEvent.click(screen.getByText("scroll"));
  await wait(DOCUMENT_WRITE_DELAY_MS);
  expect(sent()).toEqual([{ material_id: "mat-1", revision: 2, locator: 44, presentation: "focused" }]);

  // So is their size.
  fireEvent.click(screen.getByText("widen"));
  await wait(DOCUMENT_WRITE_DELAY_MS);
  expect(sent().at(-1)).toMatchObject({ locator: 44, presentation: "workspace" });

  // A close clears it.
  fireEvent.click(closeTab);
  await wait(0);
  expect(sent().at(-1)).toBeNull();
  expect(getContinuity("c2-panel").open).toBe(false);
  panel.view.unmount();
});

it("what the chip's click opens (the panel's openDocumentPeek) is the user's open, at that page and size", async () => {
  const panel = mount("c2-chip");
  act(() =>
    panel.ref.current?.openDocumentPeek(
      { reader_action: "goto", material_id: "mat-1", locator: 40, verified: false, material },
      "workspace",
    ),
  );
  expect(await screen.findByTestId("stage")).toHaveTextContent("p40 workspace");
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  // The reader reports the material's revision as it loads (following: the page is the open's).
  fireEvent.click(screen.getByText("report"));
  await wait(DOCUMENT_WRITE_DELAY_MS);
  expect(sent()).toEqual([{ material_id: "mat-1", revision: 2, locator: 40, presentation: "workspace" }]);
  panel.view.unmount();
});
