import { beforeEach, expect, it, vi } from "vitest";
import { apiFetch } from "@/lib/api";
import { getLessonCapabilities } from "@/lib/session-api";
vi.mock("@/lib/api", () => ({ apiFetch: vi.fn(), apiUrl: (url: string) => url }));
vi.mock("@/lib/workspace-scope", () => ({ scopedUrl: (url: string) => url }));
beforeEach(() => vi.resetAllMocks());

it("discovers Interactive independently of Quiet instead of suppressing a supported mode", async () => {
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    lesson_experience: { explorations: true, reader: true, generation: true, explainer: true, quiet: false, interactive: true },
    grounded_exploration_anchors: true, explanation_narration: true, strict_narration: true,
    atomic_submission_retirement: true, learning_experience_cas: true,
  })));
  expect(await getLessonCapabilities({ fresh: true })).toMatchObject({ interactive: true, quiet: false });
});

it("preserves temporary network and server failures for fresh authorization", async () => {
  vi.mocked(apiFetch).mockRejectedValueOnce(new TypeError("offline"));
  await expect(getLessonCapabilities({ fresh: true })).rejects.toThrow("offline");
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response("", { status: 503 }));
  await expect(getLessonCapabilities({ fresh: true })).rejects.toThrow("Session capabilities unavailable");
});
it("treats an explicit access denial as disabled capabilities", async () => {
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response("", { status: 403 }));
  expect(await getLessonCapabilities({ fresh: true })).toMatchObject({ quiet: false, explainer: false });
});
it("keeps non-fresh discovery fail-closed on a network failure", async () => {
  vi.mocked(apiFetch).mockRejectedValueOnce(new TypeError("offline"));
  expect(await getLessonCapabilities()).toMatchObject({ quiet: false, explainer: false });
});
