import { createRef, type ComponentProps } from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { MessageSquare } from "lucide-react";

import ChatComposer from "@/components/chat/home/ChatComposer";
import StandaloneComposer, { type StandaloneComposerSubmission } from "@/components/chat/home/StandaloneComposer";
import FollowupChatComposer from "@/components/quiz/FollowupChatComposer";
import type { QuizFollowupTabContext } from "@/context/QuizFollowupContext";

const followup = vi.hoisted(() => ({
  sendMessage: vi.fn(() => true),
  submitAskUserReply: vi.fn(async () => true),
  hasInputRetentionHandler: vi.fn(() => false),
  thread: {
    sessionId: "thread",
    messages: [] as Array<Record<string, unknown>>,
    isStreaming: true,
  },
}));
vi.mock("@/context/QuizFollowupContext", () => ({
  useQuizFollowupController: () => followup,
  useFollowupThread: () => followup.thread,
}));

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key }),
}));
vi.mock("@/lib/workspace-drafts", () => ({
  readWorkspaceDraft: async () => null,
  saveWorkspaceDraft: async () => undefined,
}));
vi.mock("@/features/knowledge/api/catalog", () => ({
  listKnowledgeBases: async () => [],
}));
vi.mock("@/lib/llm-options", async (importOriginal) => ({
  ...await importOriginal<typeof import("@/lib/llm-options")>(),
  listLLMOptions: async () => ({ options: [], active: null }),
}));
vi.mock("@/lib/subagents-api", () => ({
  getSubagentSettings: async () => ({ consult_budget: 2 }),
}));
vi.mock("@/lib/partners-api", () => ({ listPartners: async () => [] }));
vi.mock("@/lib/partner-groups-api", () => ({ listPartnerGroups: async () => [] }));
vi.mock("@/lib/attachment-limits", () => ({
  useAttachmentLimits: () => ({ maxFileBytes: 1_000_000, maxTotalBytes: 2_000_000 }),
}));

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => { resolve = done; });
  return { promise, resolve };
}

async function standalone(
  props: Partial<ComponentProps<typeof StandaloneComposer>> = {},
) {
  const onSubmit = vi.fn((_submission: StandaloneComposerSubmission) => false);
  let container!: HTMLElement;
  await act(async () => {
    ({ container } = render(
      <StandaloneComposer
        hasMessages
        isStreaming={false}
        onCancelStreaming={() => undefined}
        onSubmit={onSubmit}
        {...props}
      />,
    ));
  });
  const input = screen.getByRole("textbox");
  const fileInput = container.querySelector<HTMLInputElement>('input[type="file"]')!;
  return { input, fileInput, onSubmit };
}

async function attach(input: HTMLInputElement, name: string, content = "image bytes") {
  fireEvent.change(input, {
    target: { files: [new File([content], name, { type: "image/png" })] },
  });
  await screen.findByText(name);
}

function chatComposer(onSend: ComponentProps<typeof ChatComposer>["onSend"]) {
  const noop = () => undefined;
  render(<ChatComposer
    composerRef={createRef()} capMenuRef={createRef()} capBtnRef={createRef()}
    spaceMenuRef={createRef()} spaceBtnRef={createRef()} dragCounter={{ current: 0 }}
    dragging={false} capMenuOpen={false} spaceMenuOpen={false} hasMessages
    attachments={[]} attachmentError={null}
    activeCap={{ value: "", label: "Chat", description: "Chat", icon: MessageSquare,
      allowedTools: [] }}
    knowledgeBases={[]} llmOptions={[]} activeLLMDefault={null} llmSelection={null}
    llmOptionsLoading={false} llmOptionsError={false}
    selectedNotebookRecords={[]} selectedBookReferences={[]} selectedHistorySessions={[]}
    selectedAgentSessions={[]} selectedQuestionEntries={[]} notebookReferenceGroups={[]}
    selectedPersona={null} selectedMemoryFiles={[]} selectedKnowledgeBases={[]}
    isStreaming={false} isVisualizeMode={false} capabilityNeedsConfig={false}
    capabilityConfigConfirmed={false} onRequestConfigConfirm={noop} capabilities={[]}
    onSetCapMenuOpen={noop} onSetSpaceMenuOpen={noop} onToggleKB={noop}
    onSelectLLM={noop} onSelectNotebookPicker={noop} onSelectBookPicker={noop}
    onSelectHistoryPicker={noop} onSelectAgentsPicker={noop} onSelectQuestionBankPicker={noop}
    onSelectPersonaPicker={noop} onSelectMemoryPicker={noop} onClearPersona={noop}
    onToggleMemoryFile={noop} onSend={onSend} onRemoveAttachment={noop} onRemoveHistory={noop}
    onRemoveAgent={noop} onRemoveBookReference={noop} onRemoveNotebook={noop}
    onRemoveQuestion={noop} onDragEnter={noop} onDragLeave={noop} onDragOver={noop}
    onDrop={noop} onPaste={noop} onAddFiles={noop} onSelectCapability={noop}
    onCancelStreaming={noop}
  />);
  const input = screen.getByRole("textbox");
  fireEvent.change(input, { target: { value: "Keep this question" } });
  return input;
}

beforeEach(() => {
  localStorage.clear();
  followup.sendMessage.mockReset().mockReturnValue(true);
  followup.submitAskUserReply.mockReset().mockResolvedValue(true);
  followup.hasInputRetentionHandler.mockReset().mockReturnValue(false);
  followup.thread = { sessionId: "thread", messages: [], isStreaming: true };
});

it("preserves the main composer draft when a synchronous send refuses it", () => {
  const send = vi.fn(() => false);
  const input = chatComposer(send);
  fireEvent.keyDown(input, { key: "Enter" });
  expect(send).toHaveBeenCalledExactlyOnceWith("Keep this question");
  expect(input).toHaveValue("Keep this question");
});

it("retains text and attachment bytes when standalone submission refuses", async () => {
  const { input, fileInput, onSubmit } = await standalone();
  await attach(fileInput, "answer.png", "complete bytes");
  fireEvent.change(input, { target: { value: "Explain the image" } });
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(onSubmit).toHaveBeenCalledOnce());
  expect(onSubmit.mock.calls[0][0]).toMatchObject({
    content: "Explain the image",
    attachments: [{ filename: "answer.png", base64: btoa("complete bytes"), mime_type: "image/png" }],
  });
  expect(input).toHaveValue("Explain the image");
  expect(screen.getByText("answer.png")).toBeInTheDocument();
});

it("preserves media-only input after a refused submission", async () => {
  const { input, fileInput, onSubmit } = await standalone();
  await attach(fileInput, "only.png");
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(onSubmit).toHaveBeenCalledOnce());
  expect(onSubmit.mock.calls[0][0]).toMatchObject({ content: "", attachments: [{ filename: "only.png" }] });
  expect(screen.getByText("only.png")).toBeInTheDocument();
});

it("waits for acceptance before clearing unchanged text and resources", async () => {
  const accepted = deferred<boolean>();
  const submit = vi.fn((_submission: StandaloneComposerSubmission) => accepted.promise);
  const { input, fileInput } = await standalone({ onSubmit: submit });
  await attach(fileInput, "pending.png");
  fireEvent.change(input, { target: { value: "Pending question" } });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(input).toHaveValue("Pending question");
  expect(screen.getByText("pending.png")).toBeInTheDocument();
  await act(async () => { accepted.resolve(true); });
  expect(input).toHaveValue("");
  expect(screen.queryByText("pending.png")).not.toBeInTheDocument();
});

it("keeps newly typed text and selected media when earlier acceptance arrives", async () => {
  const accepted = deferred<boolean>();
  const submit = vi.fn().mockReturnValueOnce(accepted.promise).mockReturnValue(false);
  const { input, fileInput } = await standalone({ onSubmit: submit });
  await attach(fileInput, "first.png", "first bytes");
  fireEvent.change(input, { target: { value: "First question" } });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
  fireEvent.change(input, { target: { value: "Newest question" } });
  await attach(fileInput, "newest.png", "newest bytes");
  await act(async () => { accepted.resolve(true); });
  expect(input).toHaveValue("Newest question");
  expect(screen.getByText("newest.png")).toBeInTheDocument();
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(submit).toHaveBeenCalledTimes(2));
  expect(submit.mock.calls[0][0].attachments).toHaveLength(1);
  expect(submit.mock.calls[1][0]).toMatchObject({
    content: "Newest question",
    attachments: expect.arrayContaining([{ type: "image", filename: "newest.png", base64: btoa("newest bytes"), mime_type: "image/png" }]),
  });
});

it("preserves a revised draft even if its text returns to the submitted value", async () => {
  const accepted = deferred<boolean>();
  const { input } = await standalone({ onSubmit: () => accepted.promise });
  fireEvent.change(input, { target: { value: "Same text" } });
  fireEvent.keyDown(input, { key: "Enter" });
  fireEvent.change(input, { target: { value: "Another draft" } });
  fireEvent.change(input, { target: { value: "Same text" } });
  await act(async () => { accepted.resolve(true); });
  expect(input).toHaveValue("Same text");
});

it("keeps the draft when asynchronous submission rejects", async () => {
  const { input } = await standalone({ onSubmit: async () => false });
  fireEvent.change(input, { target: { value: "Retry later" } });
  fireEvent.keyDown(input, { key: "Enter" });
  await act(async () => undefined);
  expect(input).toHaveValue("Retry later");
});

it("allows busy retention only when the surface explicitly opts in", async () => {
  const submit = vi.fn(() => false);
  const view = await standalone({ isStreaming: true, onSubmit: submit });
  fireEvent.change(view.input, { target: { value: "Next question" } });
  fireEvent.keyDown(view.input, { key: "Enter" });
  expect(submit).not.toHaveBeenCalled();
  expect(view.input).toHaveValue("Next question");
});

it("can retain a question while streaming when opted in", async () => {
  const submit = vi.fn(() => false);
  const { input } = await standalone({ isStreaming: true, allowRetainedInput: true, onSubmit: submit });
  fireEvent.change(input, { target: { value: "Next question" } });
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(submit).toHaveBeenCalledOnce());
  expect(input).toHaveValue("Next question");
});

it("explains a refused card attachment and keeps the draft until an accepted reply", async () => {
  followup.thread.messages = [{
    role: "assistant",
    events: [{ type: "tool_result", metadata: {
      tool_call_id: "card",
      tool_metadata: { ask_user: { questions: [{ id: "q", prompt: "Which?" }] } },
    } }],
  }];
  const context = {
    questionKey: "card-question",
    question: { question_id: "card-question", question: "Which?", question_type: "choice", options: { A: "One" }, correct_answer: "A", explanation: "Because" },
    userAnswer: "A", isCorrect: true, answerImages: [], aiJudgment: "Correct",
    parentQuizSessionId: "parent", followupSessionId: "thread", notebookEntryId: null,
    language: "en", tabLabel: "Question",
  } as QuizFollowupTabContext;
  let container!: HTMLElement;
  await act(async () => { ({ container } = render(<FollowupChatComposer context={context} />)); });
  const input = screen.getByRole("textbox");
  await attach(container.querySelector<HTMLInputElement>('input[type="file"]')!, "card-answer.png");
  fireEvent.change(input, { target: { value: "Keep my answer" } });
  fireEvent.keyDown(input, { key: "Enter" });

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Attachments cannot be sent as an answer to this question. Your draft is still here.",
  );
  expect(input).toHaveValue("Keep my answer");
  expect(screen.getByText("card-answer.png")).toBeInTheDocument();
  expect(followup.submitAskUserReply).not.toHaveBeenCalled();
  expect(followup.sendMessage).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: "Remove card-answer.png" }));
  followup.submitAskUserReply.mockResolvedValue(false);
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(followup.submitAskUserReply).toHaveBeenCalledOnce());
  expect(screen.getByRole("alert")).toBeInTheDocument();
  expect(input).toHaveValue("Keep my answer");

  followup.submitAskUserReply.mockResolvedValue(true);
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(input).toHaveValue(""));
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(followup.sendMessage).not.toHaveBeenCalled();
});
