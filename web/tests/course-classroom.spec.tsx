import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import CourseClassroomPanel from "@/components/courses/CourseClassroomPanel";
import { classroomWorksheet, type ClassroomView } from "@/lib/classroom-api";

vi.mock("@/lib/classroom-api", () => ({ classroomWorksheet: vi.fn() }));
vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key }),
}));

let scope = { principal: "user:teacher-one", workspace: "one" };
vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams() }));
vi.mock("@/features/study-review/useStudyReview", () => ({
  useStudyReviewScope: () => scope,
  isReviewScopeCurrent: (captured: typeof scope) => captured === scope,
}));

beforeEach(() => {
  scope = { principal: "user:teacher-one", workspace: "one" };
  vi.mocked(classroomWorksheet).mockReset();
});

const teacher: ClassroomView = {
  role: "teacher",
  class_name: "Synthetic Algebra",
  draft: null,
  reviewed: null,
  shared: null,
};
const worksheet = {
  id: "artifact", revision: 1, title: "Graph a line", body: "Plot y = 2x + 1.", digest: "digest",
};

it("separates private draft, exact review, and the native class approval", async () => {
  const view = { ...teacher, draft: worksheet };
  const reviewed = { ...view, reviewed: {
    id: "review", class_name: "Synthetic Algebra", worksheet, roster_revision: 7,
    recipients: ["Synthetic Ada"], parent_id: null, intent_id: null,
  } };
  vi.mocked(classroomWorksheet).mockResolvedValueOnce(teacher).mockResolvedValueOnce(view)
    .mockResolvedValueOnce(reviewed).mockResolvedValueOnce({ ...reviewed, reviewed: {
      ...reviewed.reviewed, parent_id: "parent", intent_id: "intent",
    } });
  render(<CourseClassroomPanel courseId="course-a" />);
  fireEvent.click(await screen.findByRole("button", { name: "classroomWorksheet.draft" }));
  fireEvent.change(screen.getByLabelText("classroomWorksheet.worksheetTitle"), {
    target: { value: worksheet.title },
  });
  fireEvent.change(screen.getByLabelText("classroomWorksheet.worksheetBody"), {
    target: { value: worksheet.body },
  });
  fireEvent.click(screen.getByRole("button", { name: "classroomWorksheet.save" }));
  fireEvent.click(await screen.findByRole("button", { name: "classroomWorksheet.review" }));
  expect(classroomWorksheet).toHaveBeenCalledWith("course-a", "one", expect.any(AbortSignal), {
    action: "review", revision: 1, digest: "digest",
  });
  expect(await screen.findByText("Synthetic Ada")).toBeInTheDocument();
  expect(screen.queryByRole("link")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "classroomWorksheet.prepareApproval" }));
  const approval = await screen.findByRole("link", { name: "classroomWorksheet.openApproval" });
  expect(approval.getAttribute("href")).toContain("responsibility=parent&intent=intent");
});

it("removes a shared worksheet when a returning learner has lost access", async () => {
  vi.mocked(classroomWorksheet).mockResolvedValueOnce({
    role: "student", class_name: "Synthetic Algebra", draft: null, reviewed: null, shared: worksheet,
  }).mockResolvedValueOnce(null);
  render(<CourseClassroomPanel courseId="learner" />);
  expect(await screen.findByText(worksheet.body)).toBeInTheDocument();
  fireEvent.focus(window);
  await waitFor(() => expect(screen.queryByText(worksheet.body)).toBeNull());
});

it("aborts a pending private review and drops its response when actor and workspace change", async () => {
  let finish: (view: ClassroomView) => void = () => {};
  const oldReview = new Promise<ClassroomView>(resolve => { finish = resolve; });
  const scoped = vi.mocked(classroomWorksheet);
  scoped.mockResolvedValueOnce({ ...teacher, draft: worksheet }).mockReturnValueOnce(oldReview)
    .mockResolvedValueOnce({ ...teacher, role: "student", class_name: "Other classroom" });
  const rendered = render(<CourseClassroomPanel courseId="course-a" />);
  fireEvent.click(await screen.findByRole("button", { name: "classroomWorksheet.review" }));
  const oldSignal = scoped.mock.calls[1][2];
  scope = { principal: "user:learner-two", workspace: "two" };
  rendered.rerender(<CourseClassroomPanel courseId="course-a" />);
  expect(oldSignal.aborted).toBe(true);
  await screen.findByText("Other classroom");
  await act(async () => finish({ ...teacher, draft: worksheet }));
  expect(screen.queryByText(worksheet.body)).toBeNull();
  expect(scoped.mock.calls[2][1]).toBe("two");
});
