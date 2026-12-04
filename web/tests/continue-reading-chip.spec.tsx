import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ContinueReadingChip from "@/components/chat/home/ContinueReadingChip";
import {
  ChatStateAdapterProvider,
  useChatStateAdapter,
} from "@/features/chat/ChatStateAdapter";
import {
  noteWrittenDocument,
  resetContinuity,
  setDocumentOpen,
} from "@/features/chat/model/document-continuity";
import {
  INITIAL_DOCUMENT_SESSION,
  documentSessionReducer,
} from "@/features/chat/model/document-session";
import { initI18n } from "@/i18n/init";

initI18n("en");

// "Continue reading <title> · p. N" on reopening a conversation (milestone 2,
// slice C2): offered from what the conversation stored, never opened by
// itself, and not for a material that cannot be opened or is image-only.

const mocks = vi.hoisted(() => ({
  getMaterial: vi.fn(),
  getSession: vi.fn(),
  updateDocumentSession: vi.fn(async () => undefined),
}));

vi.mock("@/lib/reading-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  getMaterial: mocks.getMaterial,
}));
vi.mock("@/lib/session-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  getSession: mocks.getSession,
  updateDocumentSession: mocks.updateDocumentSession,
}));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connected = true;
    connect() {}
    disconnect() {}
    setResumeState() {}
    send() {}
  },
}));

const ID = "d138eacaad029843";
const stored = (extra: Record<string, unknown> = {}) => ({
  material_id: ID,
  revision: 2,
  locator: 278,
  presentation: "focused",
  ...extra,
});
const detail = (extra: Record<string, unknown> = {}) => ({
  material_id: ID,
  title: "Cognitive Psychology",
  filename: "cogpsy.pdf",
  unit: "page",
  unit_count: 540,
  revision: 2,
  render_mode: "pdf",
  text_extractable: true,
  page_label_runs: [[1, 540, 272]],
  ...extra,
});
const chip = () => document.querySelector<HTMLElement>("[data-continue-reading-chip]");

beforeEach(() => {
  resetContinuity();
  mocks.getMaterial.mockReset().mockResolvedValue(detail());
  mocks.updateDocumentSession.mockClear();
});
afterEach(() => {
  cleanup();
  resetContinuity();
});

describe("the Continue reading chip", () => {
  it("names the document and the printed page the user left", async () => {
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={vi.fn()} />);
    await waitFor(() => expect(chip()).not.toBeNull());
    expect(chip()).toHaveTextContent("Continue reading Cognitive Psychology · p. 550");
    expect(chip()?.dataset.page).toBe("550");
    expect(mocks.getMaterial).toHaveBeenCalledWith(ID);
  });

  it("falls back to the PDF page when the document has no printed labels", async () => {
    mocks.getMaterial.mockResolvedValue(detail({ page_label_runs: undefined }));
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={vi.fn()} />);
    await waitFor(() =>
      expect(chip()).toHaveTextContent("Continue reading Cognitive Psychology · p. 278"),
    );
  });

  it("one click reopens the document at that page and size, as a user open, and the chip goes", async () => {
    const onOpen = vi.fn();
    render(
      <ContinueReadingChip
        sessionId="s1"
        stored={stored({ presentation: "workspace" })}
        onOpen={onOpen}
      />,
    );
    await waitFor(() => expect(chip()).not.toBeNull());
    expect(onOpen).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /Continue reading/ }));
    expect(onOpen).toHaveBeenCalledTimes(1);
    const [peek, presentation] = onOpen.mock.calls[0];
    expect(presentation).toBe("workspace");
    expect(peek).toMatchObject({
      reader_action: "goto",
      material_id: ID,
      locator: 278,
      // The page, not a passage: nothing searched for or marked.
      verified: false,
      material: { title: "Cognitive Psychology", filename: "cogpsy.pdf", kind: "pdf", unit_count: 540 },
    });
    expect(peek.quote).toBeUndefined();
    expect(chip()).toBeNull();

    // The panel's reducer takes it as the user's open: at the page, at the size.
    const state = documentSessionReducer(INITIAL_DOCUMENT_SESSION, {
      type: "open",
      materialId: peek.material_id,
      material: peek.material,
      presentation,
      target: {
        locator: peek.locator,
        emphasis: "highlight",
        verified: peek.verified,
      },
    });
    expect(state).toMatchObject({
      materialId: ID,
      presentation: "workspace",
      follow: true,
      userPage: { materialId: ID, locator: 278 },
      userPresentation: "workspace",
    });
    expect(state.target?.locator).toBe(278);
  });

  it("a minimised document reopens focused: the click is a wish to read", async () => {
    const onOpen = vi.fn();
    render(
      <ContinueReadingChip sessionId="s1" stored={stored({ presentation: "minimized" })} onOpen={onOpen} />,
    );
    await waitFor(() => expect(chip()).not.toBeNull());
    fireEvent.click(screen.getByRole("button", { name: /Continue reading/ }));
    expect(onOpen.mock.calls[0][1]).toBe("focused");
  });

  it("dismissing hides it for this visit without opening anything or clearing what is stored", async () => {
    const onOpen = vi.fn();
    const { unmount } = render(
      <ContinueReadingChip sessionId="s1" stored={stored()} onOpen={onOpen} />,
    );
    await waitFor(() => expect(chip()).not.toBeNull());
    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));
    expect(chip()).toBeNull();
    expect(onOpen).not.toHaveBeenCalled();
    expect(mocks.updateDocumentSession).not.toHaveBeenCalled();
    // A later visit (the chip mounted again) offers it again.
    unmount();
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={onOpen} />);
    await waitFor(() => expect(chip()).not.toBeNull());
  });

  it("is not offered for a material the user can no longer open", async () => {
    mocks.getMaterial.mockRejectedValue(new Error("Material not found"));
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={vi.fn()} />);
    await waitFor(() => expect(mocks.getMaterial).toHaveBeenCalled());
    await act(async () => undefined);
    expect(chip()).toBeNull();
  });

  it("is not offered for an image-only material", async () => {
    mocks.getMaterial.mockResolvedValue(detail({ text_extractable: false }));
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={vi.fn()} />);
    await waitFor(() => expect(mocks.getMaterial).toHaveBeenCalled());
    await act(async () => undefined);
    expect(chip()).toBeNull();
  });

  it("offers nothing, and asks nothing, for a stored value that is not a place", async () => {
    render(<ContinueReadingChip sessionId="s1" stored={{ material_id: "../x" }} onOpen={vi.fn()} />);
    await act(async () => undefined);
    expect(chip()).toBeNull();
    expect(mocks.getMaterial).not.toHaveBeenCalled();
  });

  it("is hidden while a document is open, and offered again if the tab goes without a close", async () => {
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={vi.fn()} />);
    await waitFor(() => expect(chip()).not.toBeNull());
    act(() => setDocumentOpen("s1", true));
    expect(chip()).toBeNull();
    act(() => setDocumentOpen("s1", false));
    expect(chip()).not.toBeNull();
    // Another conversation's tab is no reason to hide this one.
    act(() => setDocumentOpen("s2", true));
    expect(chip()).not.toBeNull();
  });

  it("goes once the user closed the document in this visit, and follows the place the page wrote since", async () => {
    render(<ContinueReadingChip sessionId="s1" stored={stored()} onOpen={vi.fn()} />);
    await waitFor(() => expect(chip()).not.toBeNull());
    act(() => noteWrittenDocument("s1", stored({ locator: 300 }) as never));
    expect(chip()).toHaveTextContent("p. 572");
    act(() => noteWrittenDocument("s1", null));
    expect(chip()).toBeNull();
  });
});

function Harness() {
  const { state, loadSession } = useChatStateAdapter();
  return (
    <>
      <button onClick={() => void loadSession("s1")}>Load</button>
      <output data-testid="id">{state.sessionId ?? "draft"}</output>
      {/* The gate ChatWorkspace puts around the lazy chip. */}
      {state.sessionId && state.documentSession && !state.workspaceMode ? (
        <ContinueReadingChip
          key={state.sessionId}
          sessionId={state.sessionId}
          stored={state.documentSession}
          onOpen={vi.fn()}
        />
      ) : null}
    </>
  );
}

const loaded = (documentSession: unknown) => ({
  id: "s1",
  session_id: "s1",
  title: "Memory",
  status: "completed",
  created_at: 1,
  updated_at: 1,
  messages: [],
  preferences: documentSession === undefined ? {} : { document_session: documentSession },
});

describe("reopening a conversation", () => {
  it("shows the chip from the session's stored document, and none when there is none", async () => {
    mocks.getSession.mockResolvedValue(loaded(stored()));
    const { unmount } = render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
    fireEvent.click(screen.getByText("Load"));
    await waitFor(() => expect(screen.getByTestId("id")).toHaveTextContent("s1"));
    await waitFor(() => expect(chip()).not.toBeNull());
    expect(chip()).toHaveTextContent("Continue reading Cognitive Psychology · p. 550");
    unmount();

    for (const none of [undefined, null]) {
      mocks.getMaterial.mockClear();
      mocks.getSession.mockResolvedValue(loaded(none));
      const view = render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
      fireEvent.click(screen.getByText("Load"));
      await waitFor(() => expect(screen.getByTestId("id")).toHaveTextContent("s1"));
      await act(async () => undefined);
      expect(chip()).toBeNull();
      expect(mocks.getMaterial).not.toHaveBeenCalled();
      view.unmount();
    }
  });
});
