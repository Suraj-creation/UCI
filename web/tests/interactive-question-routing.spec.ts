import { expect, it, vi } from "vitest";
import { createInteractiveQuestionRouter } from "@/features/chat/controllers/InteractiveQuestionRouting";
import type { QuizFollowupTabContext } from "@/context/QuizFollowupContext";
import type { RecognizedVoiceQuestion } from "@/features/chat/model/interactive-voice";
import type { StartTurnMessage } from "@/features/chat/model/protocol";

const selection = { selectedText: "Original B", parentSessionId: "home", sourceMessageId: 2,
  sourceMessageText: "Original B", sourceMessageRole: "assistant" as const, unitContract: "lu1", unitId: "B", unitHash: "revision" };
const question = { text: "Why B?", status: "current", capture: { id: "onset", selection, language: "en",
  requestTemplate: { type: "start_turn", tools: [], attachments: [], llm_selection: { profile_id: "original-profile", model_id: "original-model" } },
} } as unknown as RecognizedVoiceQuestion;
const context = { questionKey: "original-passage", followupSessionId: "existing-child", tutorSelection: selection } as QuizFollowupTabContext;
it("resolves and hydrates the original Home passage before immutable retention and reveals only an accepted question", async () => {
  const order: string[] = [];
  const retainCaptured = vi.fn((_question: RecognizedVoiceQuestion, _context: QuizFollowupTabContext, _request: StartTurnMessage) => { order.push("retain"); return { accepted: true as const, submissionId: "final-question", isCurrent: () => true }; });
  const route = createInteractiveQuestionRouter({
    prepare: async (captured, language) => { expect(captured).toEqual(selection); expect(language).toBe("en"); order.push("prepare");
      return { status: "resolved_existing", tabId: "tab", context }; },
    hydrate: async () => { order.push("hydrate"); }, retainCaptured, reveal: () => { order.push("reveal"); },
  });
  expect((await route(question, { signal: new AbortController().signal, isCurrent: () => true })).accepted).toBe(true);
  expect(order).toEqual(["prepare", "hydrate", "retain", "reveal"]);
  expect(retainCaptured.mock.calls[0][2]).toMatchObject({ content: "Why B?", session_id: "existing-child",
    llm_selection: { profile_id: "original-profile", model_id: "original-model" }, learning_mode: "interactive" });
});
it("a target change while lookup waits cannot retain, reveal, or submit the delayed speech", async () => {
  let release!: (value: { status: "resolved_existing"; tabId: string; context: QuizFollowupTabContext }) => void;
  let current = true;
  const retainCaptured = vi.fn(), reveal = vi.fn(), hydrate = vi.fn();
  const route = createInteractiveQuestionRouter({ prepare: () => new Promise(resolve => { release = resolve; }), retainCaptured, reveal, hydrate });
  const pending = route(question, { signal: new AbortController().signal, isCurrent: () => current });
  current = false; release({ status: "resolved_existing", tabId: "old", context });
  expect((await pending).accepted).toBe(false);
  expect(hydrate).not.toHaveBeenCalled(); expect(retainCaptured).not.toHaveBeenCalled(); expect(reveal).not.toHaveBeenCalled();
});

it("waits for the captured document's source choice before retaining speech", async () => {
  let resolveChoice!: (allowed: boolean) => void;
  const choice = new Promise<boolean>(resolve => { resolveChoice = resolve; });
  const canUseDocument = vi.fn(() => choice);
  const retainCaptured = vi.fn();
  const reveal = vi.fn();
  const route = createInteractiveQuestionRouter({
    prepare: async () => ({ status: "resolved_existing", tabId: "original", context }),
    hydrate: async () => {},
    canUseDocument,
    retainCaptured,
    reveal,
  });
  const captured = { ...question, capture: { ...question.capture, requestTemplate: {
    ...question.capture.requestTemplate, reading_material_id: "book-a",
  } } };
  const pending = route(captured, { signal: new AbortController().signal, isCurrent: () => true });
  await vi.waitFor(() => expect(canUseDocument).toHaveBeenCalledWith("book-a"));
  expect(retainCaptured).not.toHaveBeenCalled();
  resolveChoice(false);
  expect((await pending).accepted).toBe(false);
  expect(retainCaptured).not.toHaveBeenCalled();
  expect(reveal).not.toHaveBeenCalled();
});
it.each(["failed", "unsupported"] as const)("%s lookup never creates a speculative question", async status => {
  const retainCaptured = vi.fn();
  const route = createInteractiveQuestionRouter({ prepare: async () => ({ status }), retainCaptured, reveal: vi.fn(), hydrate: vi.fn() });
  expect((await route(question, { signal: new AbortController().signal, isCurrent: () => true })).accepted).toBe(false);
  expect(retainCaptured).not.toHaveBeenCalled();
});
