import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import MasteryTopicPage from "@/app/(workspace)/learning/mastery/[pathId]/page";
import { initI18n } from "@/i18n/init";

const route = vi.hoisted(() => ({
  objective: "light",
  revision: 3,
  fetchObjective: vi.fn(async (_path: string, id: string) => ({
    id,
    name: id === "light" ? "Light reactions" : "Calvin cycle",
    type: "memory",
    assessed_mastered: true,
  })),
}));

vi.mock("next/navigation", () => ({
  useParams: () => ({ pathId: "biology" }),
  useSearchParams: () => new URLSearchParams({ objective: route.objective }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

vi.mock("@/hooks/useMasteryPathActivity", () => ({
  useMasteryPathActivity: () => ({ revision: route.revision, signal: 0, refresh: vi.fn() }),
}));

vi.mock("@/lib/learning-api", () => ({
  fetchMasteryTopic: async () => ({
    path_id: "biology",
    name: "Cell biology",
    metadata: { goal: "", description: "", status: "active" },
    sources: [],
    path_revision: route.revision,
    next: { action: "complete", reason: "", knowledge_point_id: "" },
    map: {
      counts: { total: 2, mastered: 0, learning: 2, new: 0 },
      modules: [{
        id: "photosynthesis",
        name: "Photosynthesis",
        objective: "",
        knowledge_points: [
          { id: "light", name: "Light reactions", type: "memory", status: "learning", mastery: 0 },
          { id: "cycle", name: "Calvin cycle", type: "memory", status: "learning", mastery: 0 },
        ],
      }],
    },
    reviews: [],
    session_count: 0,
    updated_at: 1_700_000_000,
  }),
  fetchMasteryTopicSessions: async () => [],
  fetchObjectiveReport: route.fetchObjective,
}));

vi.mock("@/components/space/learning/ObjectiveDetail", () => ({
  ObjectiveDetail: ({ report }: { report: { name: string } }) => <p>Evidence for {report.name}</p>,
}));
vi.mock("@/components/space/learning/EditTopicRouteDialog", () => ({
  EditTopicRouteDialog: () => null,
}));
vi.mock("@/components/space/learning/LearningBoard", () => ({ LearningBoard: () => null }));
vi.mock("@/components/space/learning/LearnerProfileCard", () => ({ LearnerProfileCard: () => null }));
vi.mock("@/components/space/learning/SessionCamp", () => ({ SessionCamp: () => null }));
vi.mock("@/components/space/learning/ReviewTrail", () => ({ ReviewTrail: () => null }));

initI18n("en");

it("opens and focuses the exact objective in a Mastery link and leaves a manual collapse in place", async () => {
  route.objective = "light";
  const { rerender } = render(<MasteryTopicPage />);
  expect(await screen.findByText("Evidence for Light reactions")).toBeVisible();
  const light = screen.getByRole("button", { name: /Light reactions/ });
  expect(light).toHaveFocus();
  expect(light).toHaveAttribute("aria-pressed", "true");
  expect(route.fetchObjective).toHaveBeenCalledWith("biology", "light", expect.any(Object));

  fireEvent.click(screen.getByRole("button", { name: "Collapse" }));
  route.revision += 1;
  rerender(<MasteryTopicPage />);
  expect(screen.queryByText("Evidence for Light reactions")).not.toBeInTheDocument();

  route.objective = "cycle";
  rerender(<MasteryTopicPage />);
  expect(await screen.findByText("Evidence for Calvin cycle")).toBeVisible();
  expect(screen.getByRole("button", { name: /Calvin cycle/ })).toHaveFocus();
});

it("reports a missing objective without opening unrelated evidence", async () => {
  route.objective = "removed";
  render(<MasteryTopicPage />);
  expect(await screen.findByText("Evidence could not be loaded")).toBeVisible();
  await waitFor(() => expect(route.fetchObjective).not.toHaveBeenCalled());
  expect(screen.getByRole("button", { name: /Light reactions/ })).toHaveAttribute("aria-pressed", "false");
});
