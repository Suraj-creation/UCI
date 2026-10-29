import { expect, test, type Page } from "@playwright/test";

import { sendPrompt } from "./fixtures/runtime";

/**
 * Lesson journeys on the deterministic model fixture (spec/egm/design_draft.md TP14).
 * Run through `node scripts/e2e-fixture-stack.mjs`. Today this covers the fixture
 * smoke (a scripted stretch streams over the real path, and a Selection Tutor
 * thread is served by the same fixture); E2E-1..8 grow here with PR1-PR3.
 */
const FIXTURE_ENABLED = process.env.DEEPTUTOR_TURN_E2E_FIXTURE === "1";
const API_BASE = process.env.E2E_API_BASE || "http://127.0.0.1:8011";

type StoredMessage = { role: string; content: string; metadata?: Record<string, unknown> };

/** Select a phrase in the latest persisted assistant message and open Little Tutor on it. */
async function askLittleTutorAbout(page: Page, phrase: string): Promise<void> {
  await page.waitForFunction(() => {
    const el = Array.from(document.querySelectorAll("[data-chat-message-id]")).pop();
    return Boolean(el && Number(el.getAttribute("data-chat-message-id")) > 0);
  }, undefined, { timeout: 30_000 });
  await page.evaluate((text) => {
    const hosts = Array.from(document.querySelectorAll('[data-chat-message-id]'));
    for (const host of hosts.reverse()) {
      const walker = document.createTreeWalker(host, NodeFilter.SHOW_TEXT);
      let node: Node | null;
      while ((node = walker.nextNode())) {
        const at = (node.textContent ?? "").indexOf(text);
        if (at < 0) continue;
        const range = document.createRange();
        range.setStart(node, at);
        range.setEnd(node, at + text.length);
        const selection = window.getSelection()!;
        selection.removeAllRanges();
        selection.addRange(range);
        host.dispatchEvent(new MouseEvent("mouseup", { bubbles: true }));
        return;
      }
    }
    throw new Error(`phrase not found: ${text}`);
  }, phrase);
  // position:fixed button; the list clears it on scroll, so click it in-page.
  await page.getByRole("button", { name: /Ask Little Tutor/i }).evaluate((el) => (el as HTMLButtonElement).click());
}

/** The Little Tutor tab's composer (not the main chat composer). */
function tutorComposer(page: Page) {
  return page.getByPlaceholder("Ask anything about this question, your answer, or the AI judgment.");
}

async function storedAssistantMessages(page: Page): Promise<StoredMessage[]> {
  const match = /\/chat\/([^/?#]+)/.exec(page.url());
  if (!match) throw new Error(`no session id in ${page.url()}`);
  const res = await page.request.get(`${API_BASE}/api/sessions/${decodeURIComponent(match[1])}`);
  expect(res.ok()).toBeTruthy();
  const body = (await res.json()) as { messages: StoredMessage[] };
  return body.messages.filter((m) => m.role === "assistant");
}

test.describe("lesson journeys (fixture)", () => {
  test.skip(!FIXTURE_ENABLED, "Requires the deterministic model fixture (DEEPTUTOR_TURN_E2E_FIXTURE=1).");

  test("scripted stretch streams and a Selection Tutor thread is served", async ({ page }) => {
    test.setTimeout(120_000);
    await page.goto("/chat");
    await sendPrompt(page, "[[e2e:lesson-recursion]] Teach me recursion");

    const answer = page.locator('[data-chat-message-role="assistant"], [data-chat-message-id]').last();
    await expect(page.getByText("Next: how the call stack keeps track of each pending call.")).toBeVisible({
      timeout: 60_000,
    });
    await expect(page.getByText("Every recursive function needs a base case", { exact: false })).toBeVisible();

    // Known limit (pre-existing): the first reply navigates /chat -> /chat/<id>,
    // which remounts the page; a tutor tab opened before that, with no message
    // sent yet, is lost (a thread with messages is recovered by reattach).
    await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
    await askLittleTutorAbout(page, "base case");

    const tutorInput = tutorComposer(page);
    await tutorInput.fill("What does base case mean here?");
    await tutorInput.press("Enter");
    await expect(page.getByText("This is the fixture reply about the selected passage.")).toBeVisible({
      timeout: 60_000,
    });
    await expect(answer).toBeVisible();
  });

  test("E2E-4 (PR1): after a reload, re-asking about the same passage reopens the same thread", async ({ page }) => {
    test.setTimeout(150_000);
    await page.goto("/chat");
    await sendPrompt(page, "[[e2e:lesson-recursion]] Teach me recursion");
    await expect(page.getByText("Next: how the call stack keeps track of each pending call.")).toBeVisible({
      timeout: 60_000,
    });
    await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
    await askLittleTutorAbout(page, "base case");
    const input = tutorComposer(page);
    await input.fill("Remember this question?");
    await input.press("Enter");
    await expect(page.getByText("This is the fixture reply about the selected passage.")).toBeVisible({
      timeout: 60_000,
    });

    await page.reload();
    await expect(page.getByText("Next: how the call stack keeps track of each pending call.")).toBeVisible({
      timeout: 60_000,
    });
    // Either the restored tab or re-asking must show the earlier thread, not an empty one.
    if (!(await page.getByText("Remember this question?").isVisible())) {
      await askLittleTutorAbout(page, "base case");
    }
    await expect(page.getByText("Remember this question?")).toBeVisible({ timeout: 30_000 });

    const sessionId = decodeURIComponent(/\/chat\/([^/?#]+)/.exec(page.url())![1]);
    const threads = await (await page.request.get(`${API_BASE}/api/sessions/${sessionId}/explorations`)).json();
    expect(threads).toHaveLength(1);
    expect(threads[0].anchor_state).toBe("source_present");
    expect(threads[0].anchor.quote).toBe("base case");
    // The tutor exchange lives in the child session; the lesson keeps exactly one reply.
    expect(await storedAssistantMessages(page)).toHaveLength(1);
  });

  test("E2E-1 (PR1 slice): a completed reply is stored with turn_status=completed", async ({ page }) => {
    test.setTimeout(90_000);
    await page.goto("/chat");
    await sendPrompt(page, "[[e2e:direct]] What is 2 + 2?");
    await expect(page.getByText("2 + 2 = 4.")).toBeVisible({ timeout: 60_000 });
    await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
    await expect
      .poll(async () => (await storedAssistantMessages(page)).at(-1)?.metadata?.turn_status, { timeout: 30_000 })
      .toBe("completed");
  });

  test("E2E-6 (PR1 slice): a cancelled reply is stored with its partial text and turn_status=cancelled", async ({
    page,
  }) => {
    test.setTimeout(120_000);
    await page.goto("/chat");
    await sendPrompt(page, "[[e2e:slow]] Start a cancellable turn");
    await expect(page.getByText("Sentence 3 of a long fixture answer.", { exact: false })).toBeVisible({
      timeout: 60_000,
    });
    await page.getByRole("button", { name: /stop generating/i }).click();
    await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
    await expect
      .poll(async () => (await storedAssistantMessages(page)).at(-1)?.metadata?.turn_status, { timeout: 30_000 })
      .toBe("cancelled");
    const last = (await storedAssistantMessages(page)).at(-1)!;
    expect(last.content).toContain("Sentence 1 of a long fixture answer.");
    expect(last.content).not.toContain("Sentence 80 of a long fixture answer.");
  });
});
