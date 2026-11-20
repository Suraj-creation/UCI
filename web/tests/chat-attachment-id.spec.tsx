import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  ChatStateAdapterProvider,
  useChatStateAdapter,
} from "@/features/chat/ChatStateAdapter";

const mocks = vi.hoisted(() => ({ requests: [] as Record<string, unknown>[] }));

vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connected = true;
    connect() {}
    disconnect() {}
    setResumeState() {}
    send(message: Record<string, unknown>) {
      mocks.requests.push(message);
    }
  },
}));

function Harness() {
  const { state, sendMessage } = useChatStateAdapter();
  const sent = state.messages.find((message) => message.role === "user");
  return (
    <>
      <button
        onClick={() =>
          sendMessage("Read this", [
            { type: "file", filename: "memory_textbook.pdf", mime_type: "application/pdf", base64: "JVBERi0=" },
          ])
        }
      >
        Send
      </button>
      <output data-testid="attachment-id">{sent?.attachments?.[0]?.id ?? ""}</output>
    </>
  );
}

describe("attachment ids", () => {
  it("are minted at send, so the just-sent message knows the stored file's id", async () => {
    render(
      <ChatStateAdapterProvider>
        <Harness />
      </ChatStateAdapterProvider>,
    );
    fireEvent.click(screen.getByText("Send"));
    const start = await waitFor(() => {
      const found = mocks.requests.find((request) => request.type === "start_turn");
      expect(found).toBeTruthy();
      return found as { attachments: Array<{ id?: string }> };
    });
    const wireId = start.attachments[0].id;
    expect(wireId).toMatch(/^[0-9a-f]{12}$/);
    // The server stores the file as `{id}_{filename}` when it is given one.
    await waitFor(() => expect(screen.getByTestId("attachment-id").textContent).toBe(wireId));
  });
});
