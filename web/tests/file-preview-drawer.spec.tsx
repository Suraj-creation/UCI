import { act, fireEvent, render, screen } from "@testing-library/react";
import { useCallback, useState } from "react";
import { afterEach, expect, it, vi } from "vitest";
import FilePreviewDrawer from "@/components/chat/preview/FilePreviewDrawer";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (value: string) => value }) }));

afterEach(() => vi.useRealTimers());

it("parks the first drawer before opening it, focuses Close, and keeps its header through Escape's exit", () => {
  vi.useFakeTimers();
  const onClose = vi.fn();
  const source = { filename: "notes.txt", type: "file", base64: "aGk=" };

  function Preview() {
    const [ready, setReady] = useState(false);
    const [requested, setRequested] = useState(true);
    const onReady = useCallback(() => setReady(true), []);
    const close = useCallback(() => {
      onClose();
      setRequested(false);
    }, []);
    return (
      <FilePreviewDrawer
        open={ready && requested}
        source={ready && requested ? source : null}
        onClose={close}
        onReady={ready ? undefined : onReady}
      />
    );
  }

  render(<Preview />);
  const drawer = screen.getByRole("dialog", { hidden: true });
  expect(drawer).toHaveAttribute("aria-hidden", "true");
  act(() => vi.advanceTimersToNextFrame());
  expect(drawer).toHaveAttribute("aria-hidden", "true");
  act(() => vi.advanceTimersToNextFrame());
  expect(drawer).toHaveAttribute("aria-hidden", "false");

  const close = screen.getByRole("button", { name: "Close", exact: true });
  expect(close).toHaveFocus();
  fireEvent.keyDown(close, { key: "Escape" });
  expect(onClose).toHaveBeenCalledOnce();
  expect(drawer).toHaveAttribute("aria-hidden", "true");
  expect(screen.getByText("notes.txt")).toBeInTheDocument();
  act(() => vi.advanceTimersByTime(300));
  expect(screen.queryByText("notes.txt")).not.toBeInTheDocument();
  expect(screen.getByRole("dialog", { hidden: true })).toBe(drawer);
});
