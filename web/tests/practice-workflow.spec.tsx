import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { PracticeSession } from "@/components/learning/practice/PracticeSession";
import { PracticeImport } from "@/components/learning/practice/PracticeImport";
import { ensureLanguage, initI18n } from "@/i18n/init";
import * as api from "@/lib/practice-api";

vi.mock("next/dynamic", () => ({
  default:
    () =>
    ({ content }: { content: string }) => <div>{content}</div>,
}));
vi.mock("@/lib/practice-api", async importOriginal => ({
  ...(await importOriginal<typeof api>()),
  getPracticeQuestion: vi.fn(),
  checkPracticeAnswer: vi.fn(),
  savePracticeReview: vi.fn(),
  previewPracticeImport: vi.fn(),
  commitPracticeImport: vi.fn(),
  downloadPracticeTemplate: vi.fn(),
}));
const i18n = initI18n("en");
beforeEach(async () => {
  await i18n.changeLanguage("en");
  vi.clearAllMocks();
  vi.mocked(api.getPracticeQuestion).mockResolvedValue({
    entry: {
      id: 8,
      session_id: "lesson",
      session_title: "Lesson",
      turn_id: "",
      question_id: "q1",
      difficulty: "",
      user_answer: "",
      source: "deep_question",
      material_id: "",
      material_title: "",
      section_id: "",
      section_title: "",
      score_trend: "new",
      is_correct: false,
      resolved: false,
      bookmarked: false,
      followup_session_id: "",
      created_at: 100,
      updated_at: 100,
      question: "Which ocean?",
      options: { A: "Pacific", B: "Atlantic" },
      correct_answer: "B",
      explanation: "Reference explanation",
      question_type: "single_choice",
    },
    state: { version: 2, review_count: 1, is_mistake: true, due_at: 100 },
  });
  vi.mocked(api.checkPracticeAnswer).mockResolvedValue({ correct: true });
  vi.mocked(api.savePracticeReview).mockResolvedValue({
    due_at: 200000,
    is_mistake: true,
    correct: true,
    rating: "good",
  });
});

it("hides reference answers, waits for the server, and only counts saved reviews", async () => {
  let finish!: (value: Awaited<ReturnType<typeof api.savePracticeReview>>) => void;
  vi.mocked(api.savePracticeReview).mockImplementation(
    () =>
      new Promise(resolve => {
        finish = resolve;
      }),
  );
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  await screen.findByText("Which ocean?");
  expect(screen.queryByText("Reference explanation")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("radio", { name: "B Atlantic" }));
  fireEvent.click(screen.getByRole("button", { name: "Check and reveal answer" }));
  await screen.findByText("Reference explanation");
  expect(api.checkPracticeAnswer).toHaveBeenCalledWith(8, "B", undefined);
  fireEvent.click(screen.getByRole("button", { name: "Mastered · Next question" }));
  expect(screen.queryByText("Practice complete")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Mastered · Next question" })).toBeDisabled();
  await act(async () =>
    finish({ due_at: 200000, is_mistake: true, correct: true, rating: "good" }),
  );
  expect(await screen.findByText("Practice complete")).toBeInTheDocument();
  expect(api.savePracticeReview).toHaveBeenCalledWith(
    8,
    expect.objectContaining({ version: 2, answer: "B", rating: "good" }),
    undefined,
  );
});

it("keeps images and links in ordinary Practice choices", async () => {
  const initial = vi.mocked(api.getPracticeQuestion).getMockImplementation()!;
  vi.mocked(api.getPracticeQuestion).mockImplementation(async (...args) => {
    const question = await initial(...args);
    return {
      ...question,
      entry: {
        ...question.entry,
        options: { A: "![Pacific diagram](/fixture-image.svg) [Chart](/fixture-material)", B: "Atlantic" },
      },
    };
  });
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  expect(await screen.findByRole("img", { name: "Pacific diagram" })).toHaveAttribute("src", "/fixture-image.svg");
  expect(screen.getByRole("link", { name: "Chart" })).toHaveAttribute("href", "/fixture-material");
  expect(screen.getByRole("radio", { name: /A Pacific diagram Chart/ })).toBeEnabled();
});

const guidedOrigin = {
  kind: "guided_check",
  aid: "none_offered",
  reference_access: "retrievable",
  delay_s: 43512.4,
};

function setLastGuidedReview(delay_s: number | null, self_report = false) {
  const first = vi.mocked(api.getPracticeQuestion).getMockImplementation()!;
  vi.mocked(api.getPracticeQuestion).mockImplementation(async (...args) => {
    const question = await first(...args);
    return {
      ...question,
      state: {
        ...question.state,
        last_review: { reviewed_at: 90, rating: "good", self_report, origin: { ...guidedOrigin, delay_s } },
      },
    };
  });
}

it("captions a check recorded from an objective item without claiming it was unaided (AC-45)", async () => {
  setLastGuidedReview(guidedOrigin.delay_s);
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  await screen.findByText("Which ocean?");
  expect(
    screen.getByText(
      "Last review: Check after guided review · no hints in the check · 12 h after scheduling",
    ),
  ).toBeInTheDocument();
  expect(document.body.textContent).not.toMatch(/unaided|no hints available/i);
  // The native answer component is unchanged.
  expect(screen.getByRole("radio", { name: "B Atlantic" })).toBeInTheDocument();
  expect(screen.getByRole("group")).toBeInTheDocument();
});

it("captions a prose check as self-rated (AC-45)", async () => {
  setLastGuidedReview(50 * 3600, true);
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  await screen.findByText("Which ocean?");
  expect(
    screen.getByText("Last review: Self-rated check after guided review · 2 days after scheduling"),
  ).toBeInTheDocument();
  expect(document.body.textContent).not.toMatch(/unaided|no hints/i);
});

it.each([
  [48 * 3600 - 1, "47 h"],
  [48 * 3600, "2 days"],
  [30 * 86400, "30 days"],
])("rounds %i elapsed seconds down in the displayed unit (AC-45)", async (delay, elapsed) => {
  setLastGuidedReview(delay);
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  expect(await screen.findByText(
    `Last review: Check after guided review · no hints in the check · ${elapsed} after scheduling`,
  )).toBeVisible();
});

it.each([
  [false, null, "Last review: Check after guided review · no hints in the check"],
  [true, null, "Last review: Self-rated check after guided review"],
  [false, -1, "Last review: Check after guided review · no hints in the check"],
] as const)("keeps an accurate fallback without a usable legacy duration (AC-45)", async (selfRated, delay, caption) => {
  setLastGuidedReview(delay, selfRated);
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  expect(await screen.findByText(caption, { exact: true })).toBeVisible();
});

it.each([
  ["de", guidedOrigin.delay_s, "Letzte Wiederholung: Check nach geführter Wiederholung · keine Hinweise im Check · 12 Std. nach dem Planen"],
  ["de", 50 * 3600, "Letzte Wiederholung: Check nach geführter Wiederholung · keine Hinweise im Check · 2 Tage nach dem Planen"],
  ["fr", 50 * 3600, "Dernière révision : vérification après révision guidée · aucun indice pendant la vérification · 2 jours après la planification"],
  ["pl", 50 * 3600, "Ostatnia powtórka: sprawdzian po powtórce z prowadzeniem · bez podpowiedzi w sprawdzianie · 2 dni od zaplanowania"],
  ["uk", 50 * 3600, "Останнє повторення: перевірка після керованого повторення · без підказок під час перевірки · через 2 дні після планування"],
  ["zh", 50 * 3600, "上次复习：引导复习后的检查 · 检查中没有提示 · 安排后 2天"],
] as const)("localizes the Practice caption in %s (AC-45)", async (locale, delay, caption) => {
  await ensureLanguage(locale);
  await i18n.changeLanguage(locale);
  setLastGuidedReview(delay);
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  expect(await screen.findByText(caption, { exact: true })).toBeVisible();
});

it.each([
  ["no earlier review", null],
  ["a review with no origin", { reviewed_at: 90, rating: "good", self_report: false, origin: null }],
  [
    "a review from another origin kind",
    {
      reviewed_at: 90,
      rating: "good",
      self_report: false,
      origin: { kind: "other", aid: "none_offered", reference_access: "retrievable", delay_s: 1 },
    },
  ],
] as const)("shows no check caption for %s", async (_name, last_review) => {
  const first = vi.mocked(api.getPracticeQuestion).getMockImplementation()!;
  vi.mocked(api.getPracticeQuestion).mockImplementation(async (...args) => {
    const question = await first(...args);
    return { ...question, state: { ...question.state, last_review } };
  });
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  await screen.findByText("Which ocean?");
  expect(screen.queryByText(/Last review:/)).not.toBeInTheDocument();
});

it("keeps a failed save retryable with the same submission ID", async () => {
  vi.mocked(api.savePracticeReview).mockRejectedValueOnce(new Error("Network interrupted"));
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByRole("radio", { name: "B Atlantic" }));
  fireEvent.click(screen.getByRole("button", { name: "Check and reveal answer" }));
  fireEvent.click(await screen.findByRole("button", { name: "Mastered · Next question" }));
  await screen.findByText("Network interrupted");
  expect(screen.queryByText("Practice complete")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Mastered · Next question" }));
  await screen.findByText("Practice complete");
  expect(vi.mocked(api.savePracticeReview).mock.calls[0]).toEqual(
    vi.mocked(api.savePracticeReview).mock.calls[1],
  );
});

it("does not allow a success rating when the server marked the answer wrong", async () => {
  vi.mocked(api.checkPracticeAnswer).mockResolvedValue({ correct: false });
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByRole("radio", { name: "A Pacific" }));
  fireEvent.click(screen.getByRole("button", { name: "Check and reveal answer" }));
  await screen.findByText("Needs another try");
  expect(screen.queryByRole("button", { name: "Mastered · Next question" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Practice again" })).not.toBeDisabled();
});

it("requires reloading a stale question instead of retrying its old version", async () => {
  vi.mocked(api.savePracticeReview).mockRejectedValueOnce(
    new api.PracticeRequestError("Question changed", 409),
  );
  render(<PracticeSession ids={[8]} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByRole("radio", { name: "B Atlantic" }));
  fireEvent.click(screen.getByRole("button", { name: "Check and reveal answer" }));
  fireEvent.click(await screen.findByRole("button", { name: "Mastered · Next question" }));
  fireEvent.click(await screen.findByRole("button", { name: "Reload question" }));
  await waitFor(() => expect(api.getPracticeQuestion).toHaveBeenCalledTimes(2));
  expect(screen.queryByText("Reference explanation")).not.toBeInTheDocument();
});

it("keeps forgotten questions in the round and removes only mastered questions", async () => {
  vi.mocked(api.checkPracticeAnswer).mockResolvedValueOnce({ correct: false });
  vi.mocked(api.savePracticeReview).mockResolvedValueOnce({ due_at: 200, is_mistake: true, correct: false, rating: "again" });
  render(<PracticeSession questions={[{ id: 8, content_workspace_id: "source-a" }]} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByRole("radio", { name: "A Pacific" }));
  fireEvent.click(screen.getByRole("button", { name: "Check and reveal answer" }));
  fireEvent.click(await screen.findByRole("button", { name: "Practice again" }));
  await waitFor(() => expect(api.getPracticeQuestion).toHaveBeenCalledTimes(2));
  expect(screen.getByText("1 remaining")).toBeInTheDocument();
  expect(screen.queryByText("Practice complete")).not.toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: "I have mastered this" }));
  expect(await screen.findByText("Practice complete")).toBeInTheDocument();
  expect(api.savePracticeReview).toHaveBeenLastCalledWith(8, expect.objectContaining({ self_report: true, rating: "good" }), "source-a");
  expect(screen.getByText("0 remaining")).toBeInTheDocument();
});

it("loads and saves equal question IDs in their own workspaces", async () => {
  render(<PracticeSession questions={[{ id: 8, content_workspace_id: "" }, { id: 8, content_workspace_id: "other" }]} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "I have mastered this" }));
  await waitFor(() => expect(api.getPracticeQuestion).toHaveBeenLastCalledWith(8, "other"));
  fireEvent.click(await screen.findByRole("button", { name: "I have mastered this" }));
  await screen.findByText("Practice complete");
  expect(vi.mocked(api.savePracticeReview).mock.calls.map(call => call[2])).toEqual(["", "other"]);
});

it("previews import errors without committing any rows", async () => {
  vi.mocked(api.previewPracticeImport).mockResolvedValue({
    token: null,
    total: 2,
    valid: 1,
    errors: [{ row: 3, message: "Answer is required" }],
    samples: [],
  });
  render(<PracticeImport onClose={vi.fn()} onImported={vi.fn()} initialTarget="bank" />);
  fireEvent.change(screen.getByLabelText(/Choose a question file/), {
    target: { files: [new File(["q,a"], "questions.csv")] },
  });
  expect(await screen.findByText(/Answer is required/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Confirm import" })).toBeDisabled();
  expect(api.commitPracticeImport).not.toHaveBeenCalled();
});

it("keeps a successful preview available when import saving fails", async () => {
  vi.mocked(api.previewPracticeImport).mockResolvedValue({
    token: "a".repeat(32),
    total: 1,
    valid: 1,
    errors: [],
    samples: [],
  });
  vi.mocked(api.commitPracticeImport)
    .mockRejectedValueOnce(new Error("Save unavailable"))
    .mockResolvedValueOnce({ created: 1, duplicates: 0 });
  const onImported = vi.fn();
  render(<PracticeImport onClose={vi.fn()} onImported={onImported} initialTarget="mistakes" />);
  fireEvent.change(screen.getByLabelText(/Choose a question file/), {
    target: { files: [new File(["q,a"], "questions.csv")] },
  });
  fireEvent.click(await screen.findByRole("button", { name: "Confirm import" }));
  await screen.findByText("Save unavailable");
  expect(onImported).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Confirm import" }));
  await waitFor(() => expect(onImported).toHaveBeenCalledOnce());
  expect(api.previewPracticeImport).toHaveBeenCalledWith(expect.any(File), "mistakes", "");
});
