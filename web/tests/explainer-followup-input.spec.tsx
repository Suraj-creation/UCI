import { act, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";

import FollowupChatComposer from "@/components/quiz/FollowupChatComposer";
import type { StandaloneComposerProps, StandaloneComposerSubmission } from "@/components/chat/home/StandaloneComposer";
import type { QuizFollowupTabContext } from "@/context/QuizFollowupContext";

const boundary = vi.hoisted(() => ({
  props: null as StandaloneComposerProps | null,
  sendMessage: vi.fn((): boolean | void => true),
  submitAskUserReply: vi.fn(async () => true),
  hasInputRetentionHandler: vi.fn(() => false),
  thread: { sessionId: null as string | null, messages: [] as Array<Record<string, unknown>>, isStreaming: false },
}));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (key: string) => key }) }));
vi.mock("@/context/QuizFollowupContext", () => ({
  useQuizFollowupController: () => boundary,
  useFollowupThread: () => boundary.thread,
}));
vi.mock("@/components/chat/home/StandaloneComposer", () => ({
  default: (props: StandaloneComposerProps) => { boundary.props = props; return null; },
}));

const context = {
  questionKey: "question-1",
  question: { question_id: "question-1", question: "Why?", question_type: "choice", options: { A: "One" }, correct_answer: "A", explanation: "Because" },
  userAnswer: "A", isCorrect: true,
  answerImages: [
    { id: "answer-bytes", filename: "answer-bytes.png", mime: "image/png", base64: "answer-bytes", url: null },
    { id: "answer-url", filename: "answer-url.png", mime: "image/png", base64: null, url: "https://example.test/answer.png" },
  ],
  aiJudgment: "Correct", parentQuizSessionId: "parent", followupSessionId: null,
  notebookEntryId: null, language: "zh", tabLabel: "Question",
  tutorSelection: {
    selectedText: "Original selection", parentSessionId: "parent", sourceMessageId: 42,
    sourceMessageText: "Original source", sourceMessageRole: "assistant",
  },
} as QuizFollowupTabContext;

const submission: StandaloneComposerSubmission = {
  content: "Complete question",
  config: { selection_tutor_context: { selected_text: "Injected selection" }, _resource_reuse: { attachments: false }, consult_partner_id: "partner" },
  attachments: [{ type: "image", filename: "composer.png", base64: "composer-bytes", mime_type: "image/png" }],
  knowledgeBases: ["Knowledge"], notebookReferences: [{ notebook_id: "notebook", record_ids: ["record"] }],
  historyReferences: ["history"], bookReferences: [{ book_id: "book", page_ids: ["page"] }],
  questionNotebookReferences: [7], memoryReferences: ["profile"],
  persona: "Tutor", llmSelection: { profile_id: "profile", model_id: "model" }, subagentBudget: 3,
};

function cardPending() {
  boundary.thread.sessionId = "thread";
  boundary.thread.isStreaming = true;
  boundary.thread.messages = [{ role: "assistant", events: [{ type: "tool_result", metadata: { tool_call_id: "card", tool_metadata: { ask_user: { questions: [{ id: "q", prompt: "Which?" }] } } } }] }];
}

async function submit(value = submission) {
  let result: boolean | void = undefined;
  await act(async () => { result = await boundary.props!.onSubmit(value); });
  return result;
}

beforeEach(() => {
  boundary.props = null;
  boundary.sendMessage.mockReset().mockReturnValue(true);
  boundary.submitAskUserReply.mockReset().mockResolvedValue(true);
  boundary.hasInputRetentionHandler.mockReset().mockReturnValue(false);
  boundary.thread = { sessionId: null, messages: [], isStreaming: false };
});

it("refuses a busy thread without consuming its submission", async () => {
  boundary.thread.isStreaming = true;
  render(<FollowupChatComposer context={context} />);
  expect(await submit()).toBe(false);
  expect(boundary.sendMessage).not.toHaveBeenCalled();
});

it("assembles the full first-send envelope before busy retention", async () => {
  boundary.thread.isStreaming = true;
  boundary.hasInputRetentionHandler.mockReturnValue(true);
  render(<FollowupChatComposer context={context} />);
  expect(boundary.props!.allowRetainedInput).toBe(true);
  expect(await submit()).toBe(true);
  expect(boundary.sendMessage).toHaveBeenCalledExactlyOnceWith({
    questionKey: "question-1", content: "Complete question", language: "zh",
    attachments: [
      { type: "image", filename: "answer-bytes.png", base64: "answer-bytes", mime_type: "image/png" },
      { type: "image", filename: "answer-url.png", url: "https://example.test/answer.png", mime_type: "image/png" },
      { type: "image", filename: "composer.png", base64: "composer-bytes", mime_type: "image/png" },
    ],
    config: {
      selection_tutor_context: { selected_text: "Original selection", parent_session_id: "parent", source_message_id: 42, source_message_text: "Original source", source_message_role: "assistant" },
      _resource_reuse: { attachments: false }, consult_partner_id: "partner", memory_references: submission.memoryReferences,
      subagent_consult_budget: 3,
    },
    knowledgeBases: ["Knowledge"], notebookReferences: [{ notebook_id: "notebook", record_ids: ["record"] }],
    historyReferences: ["history"], bookReferences: [{ book_id: "book", page_ids: ["page"] }],
    questionNotebookReferences: [7], persona: "Tutor", llmSelection: { profile_id: "profile", model_id: "model" },
  });
});

it("propagates a retention refusal and accepts legacy void sends", async () => {
  render(<FollowupChatComposer context={context} />);
  boundary.sendMessage.mockReturnValue(false);
  expect(await submit()).toBe(false);
  boundary.sendMessage.mockReturnValue(undefined);
  expect(await submit()).toBe(true);
});

it("retains original answer images until a user message is durably identified", async () => {
  boundary.thread.sessionId = "reserved-session";
  boundary.thread.isStreaming = true;
  boundary.thread.messages = [{ id: -1, role: "user", content: "Optimistic A" }];
  boundary.hasInputRetentionHandler.mockReturnValue(true);
  render(<FollowupChatComposer context={context} />);
  expect(await submit()).toBe(true);
  expect(boundary.sendMessage).toHaveBeenCalledWith(expect.objectContaining({
    attachments: [
      { type: "image", filename: "answer-bytes.png", base64: "answer-bytes", mime_type: "image/png" },
      { type: "image", filename: "answer-url.png", url: "https://example.test/answer.png", mime_type: "image/png" },
      { type: "image", filename: "composer.png", base64: "composer-bytes", mime_type: "image/png" },
    ],
  }));
});

it("routes explicit retained questions past an open ask_user card", async () => {
  cardPending();
  boundary.hasInputRetentionHandler.mockReturnValue(true);
  render(<FollowupChatComposer context={context} />);
  expect(await submit()).toBe(true);
  expect(boundary.sendMessage).toHaveBeenCalledOnce();
  expect(boundary.submitAskUserReply).not.toHaveBeenCalled();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("returns the actual same-turn card ACK for legacy text replies", async () => {
  cardPending();
  render(<FollowupChatComposer context={context} />);
  const textOnly = { ...submission, attachments: [] };
  boundary.submitAskUserReply.mockResolvedValue(false);
  expect(await submit(textOnly)).toBe(false);
  boundary.submitAskUserReply.mockResolvedValue(true);
  expect(await submit(textOnly)).toBe(true);
  expect(boundary.submitAskUserReply).toHaveBeenCalledWith("question-1", { text: "Complete question" });
  expect(boundary.sendMessage).not.toHaveBeenCalled();
});

it("refuses media on a legacy text-only card reply with the envelope intact", async () => {
  cardPending();
  render(<FollowupChatComposer context={context} />);
  expect(await submit({ ...submission, content: "" })).toBe(false);
  expect(boundary.submitAskUserReply).not.toHaveBeenCalled();
  expect(boundary.sendMessage).not.toHaveBeenCalled();
  expect(submission.attachments[0].base64).toBe("composer-bytes");
});
