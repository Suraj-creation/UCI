import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ChatStateAdapterProvider, useChatStateAdapter } from "@/features/chat/ChatStateAdapter";
import { initI18n } from "@/i18n/init";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";
import {
  getReadingAsk,
  resetReadingTurnState,
  setReadingAsk,
  type ReadingAsk,
} from "@/lib/reading-turn-state";

initI18n("en");

// "Ask about this" in chat (milestone 2, criterion 10): the eager send path.
const fixture = vi.hoisted(() => ({
  sent: [] as Array<Record<string, unknown>>,
  emit: undefined as undefined | ((event: Record<string, unknown>) => void),
}));

vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    constructor(emit: (event: Record<string, unknown>) => void) {
      fixture.emit = emit;
    }
    get connected() {
      return true;
    }
    connect() {}
    disconnect() {}
    send(message: Record<string, unknown>) {
      fixture.sent.push(message);
    }
    sendAwaitingAck(message: Record<string, unknown>) {
      fixture.sent.push(message);
      return Promise.resolve(true);
    }
    setResumeState() {}
  },
}));
vi.mock("@/lib/workspace-drafts", () => ({
  readWorkspaceDraft: async () => null,
  saveWorkspaceDraft: async () => undefined,
}));

const starts = () => fixture.sent.filter((message) => message.type === "start_turn");
const passage = (sessionId = "s1"): ReadingAsk => ({
  sessionId,
  page: "2",
  fields: {
    reading_material_id: "d138eacaad029843",
    reading_material_revision: 1,
    reading_viewport: {
      locator: 2,
      selection: "Episodic memory is the memory of personally experienced events.",
    },
  },
});

const openDocument = {
  sessionId: "s1",
  fields: {
    reading_material_id: "fed12345",
    reading_material_revision: 3,
    reading_viewport: { locator: 7 },
  },
};

function Harness() {
  const { state, sendMessage, setCapability } = useChatStateAdapter();
  const last = [...state.messages].reverse().find((message) => message.role === "user");
  return (
    <>
      <button onClick={() => sendMessage("Hello")}>Send</button>
      <button
        onClick={() =>
          sendMessage("Quiz me", undefined, undefined, undefined, undefined, { capability: "deep_question" })
        }
      >
        Quiz once
      </button>
      <button onClick={() => sendMessage("Teach me", undefined, undefined, undefined, undefined, { lessonStart: true })}>
        Lesson
      </button>
      {([
        ["Teach from the book", {}],
        ["Step by step from the book", { lessonStart: true }],
        ["Quiet from the book", { lessonStart: true, learningMode: "quiet" }],
        ["Interactive from the book", { lessonStart: true, learningMode: "interactive" }],
        ["Continue from the book", { lessonContinue: { stretchMessageId: 2 } }],
        ["Quiz from the book", { capability: "deep_question" }],
      ] as const).map(([label, options]) => (
        <button key={label} onClick={() => sendMessage(label, undefined, undefined, undefined, undefined, {
          ...options, documentContext: openDocument,
        })}>{label}</button>
      ))}
      <button onClick={() => setCapability("deep_research")}>Research mode</button>
      <button onClick={() => setCapability(null)}>Chat mode</button>
      <output data-testid="session">{state.sessionId ?? "draft"}</output>
      <output data-testid="quote">{last?.requestSnapshot?.readingSelection?.quote ?? ""}</output>
    </>
  );
}

let turn = 0;
/** The server's side of a turn: the session, then done. */
async function finish(sessionId = "s1") {
  turn += 1;
  const turnId = `t${turn}`;
  await act(async () =>
    fixture.emit?.({ type: "session", session_id: sessionId, turn_id: turnId, metadata: { session_id: sessionId, turn_id: turnId } }),
  );
  await act(async () =>
    fixture.emit?.({
      type: "done", source: "chat", stage: "responding", content: "", turn_id: turnId, seq: 2,
      timestamp: Date.now() / 1000,
      metadata: { status: "completed", user_message_id: turn * 2 - 1, assistant_message_id: turn * 2 },
    }),
  );
}

async function send(label: string) {
  await act(async () => fireEvent.click(screen.getByText(label)));
}

/** A chat in session s1, one turn in. */
async function inSession() {
  render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
  await send("Send");
  await finish();
  expect(screen.getByTestId("session")).toHaveTextContent("s1");
}

const carries = (start: Record<string, unknown> | undefined) => ({
  material: start?.reading_material_id ?? null,
  revision: start?.reading_material_revision ?? null,
  viewport: start?.reading_viewport ?? null,
});
const nothing = { material: null, revision: null, viewport: null };

beforeEach(() => {
  updateRecoveryPrincipal({ enabled: false, authenticated: true });
  localStorage.clear();
  sessionStorage.clear();
  fixture.sent = [];
  resetReadingTurnState();
});
afterEach(() => vi.restoreAllMocks());

describe("Living Document teaching turns", () => {
  it.each([
    "Teach from the book", "Step by step from the book", "Quiet from the book",
    "Interactive from the book", "Continue from the book",
  ])("sends the open revision and page for %s", async (label) => {
    await inSession();
    await send(label);

    expect(starts().at(-1)).toMatchObject({ content: label, ...openDocument.fields });
  });

  it("keeps the open document out of another capability or conversation", async () => {
    render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
    await send("Teach from the book");
    expect(carries(starts().at(-1))).toEqual(nothing);
    await finish();

    await send("Quiz from the book");
    expect(carries(starts().at(-1))).toEqual(nothing);
  });

  it("gives the explicitly asked passage precedence in chat", async () => {
    await inSession();
    const asked = passage();
    setReadingAsk(asked);
    await send("Teach from the book");

    expect(starts().at(-1)).toMatchObject(asked.fields);
    expect(getReadingAsk()).toBeNull();
  });
});

describe("Ask about this in chat: the send", () => {
  it("goes once with the next plain chat turn, with its document named, and the bubble quotes it", async () => {
    await inSession();
    setReadingAsk(passage());

    await send("Send");
    expect(carries(starts().at(-1))).toEqual({
      material: "d138eacaad029843",
      revision: 1,
      viewport: { locator: 2, selection: "Episodic memory is the memory of personally experienced events." },
    });
    expect(screen.getByTestId("quote")).toHaveTextContent("Episodic memory is the memory");
    expect(getReadingAsk()).toBeNull();
    await finish();

    await send("Send");
    expect(carries(starts().at(-1))).toEqual(nothing);
    expect(screen.getByTestId("quote")).toHaveTextContent(/^$/);
  });

  it("is left for the next chat turn by a Quiz turn, a lesson, or a Research session, which would not read it", async () => {
    await inSession();
    const asked = passage();
    setReadingAsk(asked);

    for (const label of ["Quiz once", "Lesson"]) {
      await send(label);
      expect(carries(starts().at(-1)), label).toEqual(nothing);
      // The bubble shows no quote the turn did not use.
      expect(screen.getByTestId("quote"), label).toHaveTextContent(/^$/);
      expect(getReadingAsk(), label).toBe(asked);
      await finish();
    }

    await send("Research mode");
    await send("Send");
    expect(carries(starts().at(-1))).toEqual(nothing);
    expect(getReadingAsk()).toBe(asked);
    await finish();

    await send("Chat mode");
    await send("Send");
    expect(carries(starts().at(-1)).material).toBe("d138eacaad029843");
    expect(getReadingAsk()).toBeNull();
  });

  it("never goes with another conversation's turn", async () => {
    await inSession();
    const elsewhere = passage("s2");
    setReadingAsk(elsewhere);

    await send("Send");
    expect(carries(starts().at(-1))).toEqual(nothing);
    expect(screen.getByTestId("quote")).toHaveTextContent(/^$/);
    expect(getReadingAsk()).toBe(elsewhere);
  });

  it("never goes with a draft's first turn", async () => {
    render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
    setReadingAsk(passage());
    await send("Send");
    expect(carries(starts().at(-1))).toEqual(nothing);
  });
});
