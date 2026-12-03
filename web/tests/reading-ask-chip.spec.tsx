import { act, fireEvent, render, screen } from "@testing-library/react";
import { createRef, type ComponentProps, type ReactNode } from "react";
import { MessageSquare } from "lucide-react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import ReadingAskChip from "@/components/chat/home/ReadingAskChip";
import ChatComposer from "@/components/chat/home/ChatComposer";
import { initI18n } from "@/i18n/init";
import {
  getReadingAsk,
  resetReadingTurnState,
  setReadingAsk,
  type ReadingAsk,
} from "@/lib/reading-turn-state";

initI18n("en");

// "Ask about this" in chat (milestone 2, criterion 10): the quoted passage in
// the chat composer, as ChatWorkspace passes it through `inputHeader`.
vi.mock("@/lib/workspace-drafts", () => ({
  readWorkspaceDraft: async () => null,
  saveWorkspaceDraft: async () => undefined,
}));

const ask = (selection: string, page = "109"): ReadingAsk => ({
  sessionId: "s1",
  page,
  fields: {
    reading_material_id: "d138eacaad029843",
    reading_viewport: { locator: 9, selection },
  },
});

function props(inputHeader: ReactNode): ComponentProps<typeof ChatComposer> {
  const noop = () => undefined;
  return {
    composerRef: createRef(), capMenuRef: createRef(), capBtnRef: createRef(),
    spaceMenuRef: createRef(), spaceBtnRef: createRef(), dragCounter: { current: 0 },
    dragging: false, capMenuOpen: false, spaceMenuOpen: false, hasMessages: true,
    attachments: [], attachmentError: null,
    activeCap: { value: "", label: "Chat", description: "Chat", icon: MessageSquare, allowedTools: [] },
    knowledgeBases: [], llmOptions: [], activeLLMDefault: null, llmSelection: null,
    llmOptionsLoading: false, llmOptionsError: false,
    selectedNotebookRecords: [], selectedBookReferences: [], selectedHistorySessions: [],
    selectedAgentSessions: [], selectedQuestionEntries: [], notebookReferenceGroups: [],
    selectedPersona: null, selectedMemoryFiles: [], selectedKnowledgeBases: [],
    isStreaming: false, isVisualizeMode: false, capabilityNeedsConfig: false,
    capabilityConfigConfirmed: false, onRequestConfigConfirm: noop, capabilities: [],
    onSetCapMenuOpen: noop, onSetSpaceMenuOpen: noop, onToggleKB: noop,
    onSelectLLM: noop, onSelectNotebookPicker: noop, onSelectBookPicker: noop,
    onSelectHistoryPicker: noop, onSelectAgentsPicker: noop, onSelectQuestionBankPicker: noop,
    onSelectPersonaPicker: noop, onSelectMemoryPicker: noop, onClearPersona: noop,
    onToggleMemoryFile: noop, onSend: vi.fn(), onRemoveAttachment: noop,
    onRemoveHistory: noop, onRemoveAgent: noop, onRemoveBookReference: noop,
    onRemoveNotebook: noop, onRemoveQuestion: noop, onDragEnter: noop, onDragLeave: noop,
    onDragOver: noop, onDrop: noop, onPaste: noop, onAddFiles: noop,
    onSelectCapability: noop, onCancelStreaming: noop,
    inputHeader,
  };
}

beforeEach(() => resetReadingTurnState());

describe("the asked passage in the chat composer", () => {
  it("shows the passage and its page; Ask keeps the half-typed text and focuses the box", () => {
    const { rerender } = render(<ChatComposer {...props(null)} />);
    const input = screen.getByRole<HTMLTextAreaElement>("textbox");
    fireEvent.change(input, { target: { value: "why is" } });
    input.blur();
    expect(document.activeElement).not.toBe(input);

    const first = ask("Episodic memory is the memory of events.");
    act(() => rerender(<ChatComposer {...props(<ReadingAskChip ask={first} />)} />));
    const chip = document.querySelector<HTMLElement>("[data-reading-ask-chip]");
    expect(chip).toHaveTextContent("p. 109Episodic memory is the memory of events.");
    expect(chip?.dataset.page).toBe("109");
    // Never pasted into the text, never replacing it.
    expect(input).toHaveValue("why is");
    expect(document.activeElement).toBe(input);
    expect(input.selectionStart).toBe("why is".length);

    // A second Ask (a new passage) refocuses, and still leaves the text.
    input.blur();
    const second = ask("Semantic memory holds general knowledge.", "110");
    act(() => rerender(<ChatComposer {...props(<ReadingAskChip ask={second} />)} />));
    expect(document.querySelector("[data-reading-ask-chip]")).toHaveTextContent(
      "p. 110Semantic memory holds general knowledge.",
    );
    expect(document.activeElement).toBe(input);
    expect(input).toHaveValue("why is");
  });

  it("omits the page when it is not known", () => {
    render(<ReadingAskChip ask={ask("A passage.", "")} />);
    expect(document.querySelector("[data-reading-ask-chip] p")).toHaveTextContent(/^A passage\.$/);
  });

  it("the remove button drops the passage", () => {
    const asked = ask("Episodic memory is the memory of events.");
    setReadingAsk(asked);
    render(<ReadingAskChip ask={asked} />);
    fireEvent.click(screen.getByRole("button", { name: "Remove quoted passage" }));
    expect(getReadingAsk()).toBeNull();
  });
});
