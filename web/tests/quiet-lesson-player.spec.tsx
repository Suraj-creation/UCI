import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { QuietLessonPlayer } from "@/features/chat/components/QuietLessonPlayer";
import { createExplanationCoordinator, type ExplanationSnapshot } from "@/features/chat/model/explanation";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string, values?: Record<string, unknown>) =>
    key.replace(/{{(\w+)}}/g, (_, name: string) => String(values?.[name] ?? name)) }),
}));

function player(overrides: Partial<ExplanationSnapshot> = {}) {
  const target = { kind: "home_unit" as const, key: "concept", revision: "r1",
    source: { sessionId: "home", messageId: "2", unitId: "0-abc", revision: "r1" } };
  const snapshot = { ...createExplanationCoordinator({ enabled: true }).getSnapshot(),
    target, homeTargets: [target], phase: "playing" as const, ...overrides };
  const callbacks = { onPause: vi.fn(), onResume: vi.fn(), onStop: vi.fn(), onExit: vi.fn() };
  const view = render(<QuietLessonPlayer snapshot={snapshot} {...callbacks} />);
  return { ...view, callbacks };
}

it("groups the current explanation and one playback action with independent stop and exit controls", () => {
  const { callbacks } = player();
  const group = within(screen.getByRole("group", { name: "Quiet lesson" }));
  expect(group.getByRole("status")).toHaveTextContent("Playing explanation");
  expect(group.getByText("Concept 1 of 1")).toBeInTheDocument();
  expect(group.queryByRole("button", { name: "Resume" })).toBeNull();
  fireEvent.click(group.getByRole("button", { name: "Pause" }));
  fireEvent.click(group.getByRole("button", { name: "Stop" }));
  fireEvent.click(group.getByRole("button", { name: "Exit Quiet mode" }));
  expect(callbacks.onPause).toHaveBeenCalledOnce();
  expect(callbacks.onStop).toHaveBeenCalledOnce();
  expect(callbacks.onExit).toHaveBeenCalledOnce();
});

it("uses the shared player controls and distinct labels for an Interactive experience", () => {
  const { callbacks } = player({ experience: { v: 1, id: "interactive", rootSessionId: "home", scope: "scope", mode: "interactive" } });
  const group = within(screen.getByRole("group", { name: "Interactive lesson" }));
  fireEvent.click(group.getByRole("button", { name: "Exit Interactive mode" }));
  expect(callbacks.onExit).toHaveBeenCalledOnce();
  expect(screen.queryByText("Quiet lesson")).toBeNull();
});

it.each(["paused", "stopped"] as const)("offers Resume only while %s", phase => {
  const { callbacks } = player({ phase });
  expect(screen.queryByRole("button", { name: "Pause" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Resume" }));
  expect(callbacks.onResume).toHaveBeenCalledOnce();
});

it("never labels synthesis as playing and allows preparation to be paused", () => {
  player({ phase: "synthesizing" });
  expect(screen.getByRole("status")).toHaveTextContent("Preparing audio");
  expect(screen.getByRole("button", { name: "Pause" })).toBeEnabled();
  expect(screen.queryByText("Playing explanation")).toBeNull();
});
it("a text answer that is ready during an explicit pause offers Resume without claiming audio preparation", () => {
  player({ phase: "ready", runAuthorized: false, current: null });
  expect(screen.getByRole("status")).toHaveTextContent("Paused");
  expect(screen.getByRole("button", { name: "Resume" })).toBeEnabled();
  expect(screen.queryByRole("button", { name: "Pause" })).toBeNull();
});
it("the shared Pause control can stop an in-progress spoken capture", () => {
  const { callbacks } = player({ phase: "capturing", runAuthorized: true, current: null });
  fireEvent.click(screen.getByRole("button", { name: "Pause" }));
  expect(callbacks.onPause).toHaveBeenCalledOnce();
});

it("provides Retry and a text recovery action for a failed explanation", () => {
  const { callbacks } = player({ phase: "failed" });
  expect(screen.getByRole("status")).toHaveTextContent("Audio unavailable");
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  fireEvent.click(screen.getByRole("button", { name: "Continue reading" }));
  expect(callbacks.onResume).toHaveBeenCalledOnce();
  expect(callbacks.onExit).toHaveBeenCalledOnce();
});

it.each([
  ["tts_quota", "Speech quota is exhausted."],
  ["tts_model", "Speech model or deployment is unavailable."],
  ["playback_blocked", "Your browser blocked audio."],
  ["policy_unavailable", "Connection interrupted. Retry to recheck lesson access and resume audio."],
  ["checkpoint_unavailable", "Progress could not be saved. Retry to save progress before resuming audio."],
] as const)("shows actionable %s recovery instead of a generic pause", (error, copy) => {
  player({ phase: "failed", error });
  expect(screen.getByRole("group", { name: "Quiet lesson" })).toHaveTextContent(copy);
  expect(screen.getByRole("button", { name: "Retry" })).toBeEnabled();
});

it.each([
  { enabled: false }, { target: null }, { persistence: "conflict" as const },
  { error: "source_unverified" as const },
])("disables recovery when the coordinator cannot resume: %j", overrides => {
  const { callbacks } = player({ phase: "failed", ...overrides });
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  expect(callbacks.onResume).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: "Continue reading" })).toBeEnabled();
});

it("shows batch completion without inventing playback or advancing the lesson", () => {
  player({ phase: "completed" });
  expect(screen.getByRole("status")).toHaveTextContent("Completed");
  expect(screen.queryByRole("button", { name: "Resume" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Pause" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Continue" })).toBeNull();
});
