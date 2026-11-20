import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { UserMessage } from "@/features/chat/messages/ChatMessageList";
import { initI18n } from "@/i18n/init";

initI18n("en");
vi.mock("@/hooks/useConnectedAgentKinds", () => ({ useConnectedAgentKinds: () => ({}) }));
afterEach(cleanup);

const pdf = (extra: Record<string, unknown> = {}) => ({
  type: "file",
  filename: "memory_textbook.pdf",
  mime_type: "application/pdf",
  ...extra,
});

describe("PDF attachment rows (living document)", () => {
  it("a sent PDF with an id opens the document view; Preview keeps the old tab", async () => {
    const onOpenDocumentAttachment = vi.fn();
    const onPreviewAttachment = vi.fn();
    const attachment = pdf({ id: "a1b2c3d4e5f6" });
    render(
      <UserMessage
        index={0}
        msg={{ role: "user", content: "Read this", attachments: [attachment] }}
        onPreviewAttachment={onPreviewAttachment}
        onOpenDocumentAttachment={onOpenDocumentAttachment}
      />,
    );
    fireEvent.click(await screen.findByText("memory_textbook.pdf"));
    expect(onOpenDocumentAttachment).toHaveBeenCalledWith(attachment);
    expect(onPreviewAttachment).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Preview" }));
    expect(onPreviewAttachment).toHaveBeenCalledWith(attachment);
  });

  it("an older message that has only the stored URL still offers the document view", async () => {
    const onOpenDocumentAttachment = vi.fn();
    render(
      <UserMessage
        index={0}
        msg={{
          role: "user",
          content: "Read this",
          attachments: [pdf({ url: "/files/attachments/s1/abc123/memory_textbook.pdf" })],
        }}
        onOpenDocumentAttachment={onOpenDocumentAttachment}
      />,
    );
    fireEvent.click(await screen.findByText("memory_textbook.pdf"));
    expect(onOpenDocumentAttachment).toHaveBeenCalledTimes(1);
  });

  it("with the flag off (no handler) the chip previews as before", async () => {
    const onPreviewAttachment = vi.fn();
    render(
      <UserMessage
        index={0}
        msg={{ role: "user", content: "Read this", attachments: [pdf({ id: "x1" })] }}
        onPreviewAttachment={onPreviewAttachment}
      />,
    );
    fireEvent.click(await screen.findByText("memory_textbook.pdf"));
    expect(onPreviewAttachment).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("button", { name: "Preview" })).toBeNull();
  });

  it("a non-PDF attachment is never offered the document view", async () => {
    const onOpenDocumentAttachment = vi.fn();
    const onPreviewAttachment = vi.fn();
    render(
      <UserMessage
        index={0}
        msg={{
          role: "user",
          content: "Read this",
          attachments: [{ type: "file", filename: "notes.docx", id: "d1" }],
        }}
        onPreviewAttachment={onPreviewAttachment}
        onOpenDocumentAttachment={onOpenDocumentAttachment}
      />,
    );
    fireEvent.click(await screen.findByText("notes.docx"));
    expect(onOpenDocumentAttachment).not.toHaveBeenCalled();
    expect(onPreviewAttachment).toHaveBeenCalledTimes(1);
  });
});
