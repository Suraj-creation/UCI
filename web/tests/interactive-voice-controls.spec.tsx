import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { InteractiveVoiceControls } from "@/features/chat/components/InteractiveVoiceControls";
import type { useInteractiveVoiceInput } from "@/hooks/useInteractiveVoiceInput";

vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (key: string) => key }) }));
function voice(values: Partial<ReturnType<typeof useInteractiveVoiceInput>> = {}) {
  return { state: "off", error: null, microphoneActive: false, questions: [], start: vi.fn(), stop: vi.fn(), editQuestion: vi.fn(), ...values } as ReturnType<typeof useInteractiveVoiceInput>;
}
it("requires an explicit accessible button to arm listening and offers a visible microphone status", () => {
  const controller = voice();
  const view = render(<InteractiveVoiceControls voice={controller} available onUseText={vi.fn()} />);
  expect(controller.start).not.toHaveBeenCalled();
  expect(screen.getByRole("status")).toHaveTextContent("Microphone off");
  fireEvent.click(screen.getByRole("button", { name: "Enable listening" }));
  expect(controller.start).toHaveBeenCalledOnce();
  view.rerender(<InteractiveVoiceControls voice={voice({ microphoneActive: true, state: "listening", stop: controller.stop })} available onUseText={vi.fn()} />);
  expect(screen.getByRole("status")).toHaveTextContent("Listening");
  fireEvent.click(screen.getByRole("button", { name: "Disable listening" }));
  expect(controller.stop).toHaveBeenCalledOnce();
});
it("keeps superseded speech editable and preserves its original source when explicitly using text", () => {
  const question = { capture: { id: "original", selection: { selectedText: "Original passage" } }, text: "Older question", status: "superseded" };
  const controller = voice({ questions: [question] as ReturnType<typeof useInteractiveVoiceInput>["questions"] });
  const fallback = vi.fn(); render(<InteractiveVoiceControls voice={controller} available onUseText={fallback} />);
  expect(screen.getByText("Kept for review; newer input has priority.")).toBeInTheDocument();
  fireEvent.change(screen.getByRole("textbox", { name: "Recognized question" }), { target: { value: "Edited question" } });
  expect(controller.editQuestion).toHaveBeenCalledWith("original", "Edited question");
  fireEvent.click(screen.getByRole("button", { name: "Use as text" }));
  expect(fallback).toHaveBeenCalledWith(question);
});
it("unconfirmed local handoff never offers a second send and unavailable capture stays disabled", () => {
  const question = { capture: { id: "unknown" }, text: "Saved question", status: "unconfirmed" };
  const controller = voice({ questions: [question] as ReturnType<typeof useInteractiveVoiceInput>["questions"] });
  render(<InteractiveVoiceControls voice={controller} available={false} onUseText={vi.fn()} />);
  expect(screen.getByRole("button", { name: "Enable listening" })).toBeDisabled();
  expect(screen.queryByRole("button", { name: "Use as text" })).toBeNull();
  expect(screen.getByRole("textbox")).toHaveAttribute("readonly");
});
