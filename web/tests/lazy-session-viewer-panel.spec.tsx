import { act, cleanup, render } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, expect, it, vi } from "vitest";
import LazySessionViewerPanel, {
  type SessionViewerPanelHandle,
} from "@/components/chat/home/LazySessionViewerPanel";
import type { SessionViewerPanelProps, TutorPreparation } from "@/components/chat/home/SessionViewerPanel";

const fixture = vi.hoisted(() => ({
  ready: false,
  mounts: 0,
  unmounts: 0,
  calls: [] as string[],
}));

vi.mock("next/dynamic", async () => {
  const { forwardRef, useEffect, useImperativeHandle } = await import("react");
  const LoadedPanel = forwardRef<SessionViewerPanelHandle>(function LoadedPanel(
    _props,
    ref,
  ) {
    useImperativeHandle(ref, () => ({
      openFileTab: () => fixture.calls.push("file"),
      openWebTab: (url) => fixture.calls.push(url),
      openMarkdownNoteTab: () => fixture.calls.push("markdown"),
      openQuizFollowupTab: () => fixture.calls.push("quiz"),
      openSelectionTutorTab: () => fixture.calls.push("selection"),
      prepareSelectionTutorTab: async () => {
        fixture.calls.push("prepare");
        return { status: "resolved_absent", tabId: "tab-1", context: {} as never };
      },
      revealTab: (tabId) => fixture.calls.push(`reveal:${tabId}`),
      openGeogebraTab: () => fixture.calls.push("geogebra"),
      openSubagentTab: () => fixture.calls.push("subagent"),
      focusActivityHome: () => fixture.calls.push("activity"),
      documentAction: () => fixture.calls.push("document-action"),
      readDocumentContext: () => undefined,
      openDocumentPeek: () => fixture.calls.push("open-document-peek"),
      openDocumentAttachment: () => fixture.calls.push("open-document-attachment"),
      openDocumentSource: () => fixture.calls.push("open-document-source"),
    }));
    return null;
  });
  return {
    default: () =>
      forwardRef<SessionViewerPanelHandle>(function DeferredPanel(_props, ref) {
        useEffect(() => {
          fixture.mounts += 1;
          return () => {
            fixture.unmounts += 1;
          };
        }, []);
        return fixture.ready ? <LoadedPanel ref={ref} /> : null;
      }),
  };
});

afterEach(() => {
  cleanup();
  fixture.ready = false;
  fixture.mounts = 0;
  fixture.unmounts = 0;
  fixture.calls = [];
});

it("does not mount the viewer while closed and idle", () => {
  render(
    <LazySessionViewerPanel
      open={false}
      sessionId="session-a"
      activity={{} as SessionViewerPanelProps["activity"]}
      onClose={() => {}}
      onAutoOpen={() => {}}
    />,
  );
  expect(fixture.mounts).toBe(0);
});

it("replays viewer actions in order when the chunk loads", () => {
  const ref = createRef<SessionViewerPanelHandle>();
  const props = {
    open: false,
    sessionId: "session-a",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const view = render(<LazySessionViewerPanel {...props} ref={ref} />);
  expect(fixture.mounts).toBe(0);

  act(() => {
    ref.current?.openWebTab("https://example.com");
    ref.current?.focusActivityHome();
  });
  expect(fixture.calls).toEqual([]);
  expect(fixture.mounts).toBeGreaterThan(0);

  fixture.ready = true;
  view.rerender(<LazySessionViewerPanel {...props} ref={ref} />);
  expect(fixture.calls).toEqual(["https://example.com", "activity"]);
});

it("queues a learning-action tab request and resolves it once the chunk loads", async () => {
  const ref = createRef<SessionViewerPanelHandle>();
  const props = {
    open: false,
    sessionId: "session-a",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const view = render(<LazySessionViewerPanel {...props} ref={ref} />);
  let prepared: Promise<TutorPreparation> | undefined;
  act(() => {
    prepared = ref.current?.prepareSelectionTutorTab(
      {
        selectedText: "x",
        parentSessionId: "session-a",
        sourceMessageId: 1,
        sourceMessageText: "x",
        sourceMessageRole: "assistant",
      },
      "en",
    );
    ref.current?.revealTab("tab-1");
  });
  fixture.ready = true;
  view.rerender(<LazySessionViewerPanel {...props} ref={ref} />);
  await expect(prepared).resolves.toMatchObject({ tabId: "tab-1" });
  expect(fixture.calls).toEqual(["prepare", "reveal:tab-1"]);
});

it("drops queued actions from the previous session", () => {
  const ref = createRef<SessionViewerPanelHandle>();
  const props = {
    open: false,
    sessionId: "session-a",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const view = render(<LazySessionViewerPanel {...props} ref={ref} />);
  act(() => ref.current?.openWebTab("stale"));
  view.rerender(<LazySessionViewerPanel {...props} sessionId="session-b" ref={ref} />);
  act(() => ref.current?.openWebTab("current"));

  fixture.ready = true;
  view.rerender(<LazySessionViewerPanel {...props} sessionId="session-b" ref={ref} />);
  expect(fixture.calls).toEqual(["current"]);
});

it("stays mounted after closing so the slide-out can play", () => {
  const props = {
    open: true,
    sessionId: "session-a",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const view = render(<LazySessionViewerPanel {...props} />);
  expect(fixture.mounts).toBe(1);

  view.rerender(<LazySessionViewerPanel {...props} open={false} />);
  expect(fixture.unmounts).toBe(0);
});

// The first reply's /chat -> /chat/<id> hop remounts the page (and this
// wrapper) with the same scope. A live goto queued just before it, while the
// panel chunk was still loading, must reach the remounted panel.
it("carries calls still queued at unmount to the next same-scope mount", () => {
  const props = {
    open: false,
    sessionId: "session-hop",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const ref = createRef<SessionViewerPanelHandle>();
  const before = render(<LazySessionViewerPanel {...props} ref={ref} />);
  act(() => ref.current?.documentAction({ reader_action: "goto" }));
  before.unmount();
  expect(fixture.calls).toEqual([]);

  fixture.ready = true;
  render(<LazySessionViewerPanel {...props} />);
  expect(fixture.calls).toEqual(["document-action"]);
});

it("does not carry queued calls to another scope or after the hop's moment", () => {
  const now = vi.spyOn(Date, "now");
  const props = {
    open: false,
    sessionId: "session-old",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const ref = createRef<SessionViewerPanelHandle>();
  now.mockReturnValue(1_000);
  const a = render(<LazySessionViewerPanel {...props} ref={ref} />);
  act(() => ref.current?.documentAction({ reader_action: "goto" }));
  a.unmount();
  fixture.ready = true;
  // Another conversation mounts next: nothing replays, and the carry is spent.
  const b = render(<LazySessionViewerPanel {...props} sessionId="session-other" open />);
  b.unmount();
  render(<LazySessionViewerPanel {...props} open />).unmount();
  expect(fixture.calls).toEqual([]);

  // Same scope, but long after the unmount (returning to a chat later).
  fixture.ready = false;
  const c = render(<LazySessionViewerPanel {...props} ref={ref} />);
  act(() => ref.current?.documentAction({ reader_action: "goto" }));
  c.unmount();
  now.mockReturnValue(10_000);
  fixture.ready = true;
  render(<LazySessionViewerPanel {...props} open />);
  expect(fixture.calls).toEqual([]);
  now.mockRestore();
});

it("answers a pending request on unmount instead of carrying it", async () => {
  const props = {
    open: false,
    sessionId: "session-answer",
    activity: {} as SessionViewerPanelProps["activity"],
    onClose: () => {},
    onAutoOpen: () => {},
  };
  const ref = createRef<SessionViewerPanelHandle>();
  const view = render(<LazySessionViewerPanel {...props} ref={ref} />);
  let prepared: Promise<TutorPreparation> | undefined;
  act(() => {
    prepared = ref.current?.prepareSelectionTutorTab(
      {
        selectedText: "x",
        parentSessionId: "session-answer",
        sourceMessageId: 1,
        sourceMessageText: "x",
        sourceMessageRole: "assistant",
      },
      "en",
    );
  });
  view.unmount();
  await expect(prepared).resolves.toEqual({ status: "failed" });
  fixture.ready = true;
  render(<LazySessionViewerPanel {...props} />);
  expect(fixture.calls).toEqual([]);
});
