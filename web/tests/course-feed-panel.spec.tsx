import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import CourseFeedPanel from "@/components/courses/CourseFeedPanel";
import { courseFeed, type CourseFeedView } from "@/lib/course-feed-api";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";

vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams() }));

vi.mock("@/lib/course-feed-api", () => ({ courseFeed: vi.fn() }));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (key: string) => key }) }));

it("connects the displayed source and removes titles when access is withdrawn", async () => {
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "owner" });
  const available: CourseFeedView = { status: "available", connected: false, generation: 0,
    origin: "Physics staff", binding: "approved", last_success: null, cursor: 0, alerts: [] };
  const active: CourseFeedView = { ...available, status: "current", connected: true, generation: 1,
    last_success: 5, cursor: 1, alerts: [{ id: "a", revision: 4, item_id: "lab", kind: "updated",
      title: "Moved to Friday", origin: "Physics staff" }] };
  vi.mocked(courseFeed).mockResolvedValueOnce(available).mockResolvedValueOnce(active)
    .mockResolvedValueOnce({ ...active, alerts: [], status: "revoked", connected: false });
  render(<CourseFeedPanel courseId="course-a" />);
  fireEvent.click(await screen.findByRole("button", { name: "Connect read-only feed" }));
  expect(await screen.findByText("Moved to Friday")).toBeInTheDocument();
  expect(courseFeed).toHaveBeenCalledWith("course-a", expect.anything(), {
    action: "connect", generation: 0, binding: "approved",
  });
  fireEvent.click(screen.getByRole("button", { name: "Check for changes" }));
  expect(await screen.findByText("The provider withdrew access to this course feed.")).toBeInTheDocument();
  expect(screen.queryByText("Moved to Friday")).toBeNull();
});
