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
  // Known limit: a click made while the page is still loading the session and
  // its threads (right after navigation or reload) can be dropped. Wait for the
  // requests to settle, as a learner reading the reply would.
  await page.waitForLoadState("networkidle", { timeout: 15_000 }).catch(() => undefined);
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

function currentSessionId(page: Page): string {
  const match = /\/chat\/([^/?#]+)/.exec(page.url());
  if (!match) throw new Error(`no session id in ${page.url()}`);
  return decodeURIComponent(match[1]);
}

/** Start a session with a direct turn, then opt it into lesson mode (OD1). */
async function startLessonSession(page: Page): Promise<string> {
  await page.goto("/chat");
  await sendPrompt(page, "[[e2e:direct]] What is 2 + 2?");
  await expect(page.getByText("2 + 2 = 4.")).toBeVisible({ timeout: 60_000 });
  await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
  const sessionId = currentSessionId(page);
  const res = await page.request.patch(`${API_BASE}/api/sessions/${sessionId}/lesson-mode`, {
    data: { enabled: true },
  });
  expect(res.ok()).toBeTruthy();
  await page.reload();
  await expect(page.getByText("2 + 2 = 4.")).toBeVisible({ timeout: 60_000 });
  return sessionId;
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

  test("E2E-2 (PR2): a lesson-mode reply is stored and rendered as units; the earlier direct answer is not", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    await startLessonSession(page);
    await sendPrompt(page, "[[e2e:lesson-recursion]] Teach me recursion");
    await expect(page.getByText("Next: how the call stack keeps track of each pending call.")).toBeVisible({
      timeout: 60_000,
    });
    await expect
      .poll(async () => (await storedAssistantMessages(page)).at(-1)?.metadata?.lesson_units, { timeout: 30_000 })
      .toBeTruthy();
    const [direct, lesson] = await storedAssistantMessages(page);
    expect(direct.metadata?.lesson_units).toBeUndefined();
    const meta = lesson.metadata!.lesson_units as { status: string; units: { id: string; kind: string }[] };
    expect(meta.status).toBe("ok");
    expect(meta.units.map((u) => u.kind)).toEqual(["section", "section", "section", "next"]);

    const lessonHost = page.locator("[data-chat-message-id]").last();
    await expect(lessonHost.locator("[data-unit-id]")).toHaveCount(4, { timeout: 30_000 });
    const unit = lessonHost.locator(`[data-unit-id="${meta.units[1].id}"]`);
    await expect(unit).toContainText("base case");
    await expect(lessonHost.locator('[data-unit-kind="next"] button')).toHaveCount(0);

    // Explore the unit itself: the thread is anchored to that unit (TP3.1).
    await unit.hover();
    await unit.getByRole("button", { name: "Explore this part" }).click();
    const input = tutorComposer(page);
    await input.fill("Why does it need one?");
    await input.press("Enter");
    await expect(page.getByText("This is the fixture reply about the selected passage.")).toBeVisible({
      timeout: 60_000,
    });
    const threads = await (
      await page.request.get(`${API_BASE}/api/sessions/${currentSessionId(page)}/explorations`)
    ).json();
    expect(threads).toHaveLength(1);
    expect(threads[0].anchor).toMatchObject({ unit_contract: "lu1", unit_id: meta.units[1].id, depth: 1 });
    expect(threads[0].anchor_state).toBe("source_present");
  });

  test("E2E-3 (PR2): a nested exploration from a tutor unit gets depth 2, a breadcrumb, and returns to the lesson", async ({
    page,
  }) => {
    test.setTimeout(240_000);
    await startLessonSession(page);
    await sendPrompt(page, "[[e2e:lesson-recursion]] Teach me recursion");
    await expect(page.getByText("Next: how the call stack keeps track of each pending call.")).toBeVisible({
      timeout: 60_000,
    });
    const lessonHost = page.locator("[data-chat-message-id]").last();
    const baseUnit = lessonHost.locator('[data-unit-kind="section"]').nth(1);
    await expect(baseUnit).toContainText("base case", { timeout: 30_000 });
    const baseUnitId = await baseUnit.getAttribute("data-unit-id");
    await baseUnit.hover();
    await baseUnit.getByRole("button", { name: "Explore this part" }).click();
    await tutorComposer(page).fill("Why does it need one?");
    await tutorComposer(page).press("Enter");
    const reply = "This is the fixture reply about the selected passage.";
    await expect(page.getByText(reply)).toBeVisible({ timeout: 60_000 });

    // Explore the tutor reply's own unit: a nested thread under the tutor session.
    const tutorUnit = page.locator("[data-unit-id]", { hasText: reply }).last();
    await expect(tutorUnit.getByRole("button", { name: "Explore this part" })).toBeEnabled({ timeout: 30_000 });
    await tutorUnit.hover();
    await tutorUnit.getByRole("button", { name: "Explore this part" }).click();
    const crumbs = page.getByRole("navigation", { name: "Breadcrumb", includeHidden: true }).last();
    await expect(crumbs.locator("li")).toHaveCount(3, { timeout: 30_000 });
    await tutorComposer(page).last().fill("Go deeper");
    await tutorComposer(page).last().press("Enter");

    const [depthOne] = await (
      await page.request.get(`${API_BASE}/api/sessions/${currentSessionId(page)}/explorations`)
    ).json();
    const nested = async () =>
      (await (await page.request.get(`${API_BASE}/api/sessions/${depthOne.session_id}/explorations`)).json())[0];
    await expect.poll(async () => (await nested())?.anchor?.depth, { timeout: 60_000 }).toBe(2);
    expect((await nested()).anchor).toMatchObject({ unit_contract: "lu1", root_session_id: currentSessionId(page) });
    expect((await nested()).anchor_state).toBe("source_present");
    await page.getByRole("button", { name: "Return to lesson" }).last().click();
    await expect(lessonHost.locator(`[data-unit-id="${baseUnitId}"]`)).toBeFocused();
  });

  test("E2E-5 (PR3): Continue after exploring sends the server-built summary and marks the next stretch", async ({
    page,
  }) => {
    test.setTimeout(240_000);
    await startLessonSession(page);
    await sendPrompt(page, "[[e2e:lesson-recursion]] Teach me recursion");
    await expect(page.getByText("Next: how the call stack keeps track of each pending call.")).toBeVisible({
      timeout: 60_000,
    });
    const lessonHost = page.locator("[data-chat-message-id]").last();
    const baseUnit = lessonHost.locator('[data-unit-kind="section"]').nth(1);
    await expect(baseUnit).toContainText("base case", { timeout: 30_000 });
    await baseUnit.hover();
    await baseUnit.getByRole("button", { name: "Explore this part" }).click();
    await tutorComposer(page).fill("Why does it need one?");
    await tutorComposer(page).press("Enter");
    await expect(page.getByText("This is the fixture reply about the selected passage.")).toBeVisible({
      timeout: 60_000,
    });

    const stretch = (await storedAssistantMessages(page)).at(-1)!;
    expect(stretch.metadata?.lesson).toEqual({
      stretch: true,
      next: "how the call stack keeps track of each pending call.",
    });
    await page.locator('[data-lesson-continue="true"]').getByRole("button", { name: "Continue" }).click();
    // The fixture's Continue reply says whether the model saw the summary.
    await expect(page.getByText("The fixture saw the exploration summary.")).toBeVisible({ timeout: 60_000 });
    await expect(page.locator('[data-lesson-continue-divider="true"]')).toContainText("Continued");

    const sessionId = currentSessionId(page);
    const all = ((await (await page.request.get(`${API_BASE}/api/sessions/${sessionId}`)).json()) as {
      messages: StoredMessage[];
    }).messages;
    const continueRow = all.filter((m) => m.role === "user").at(-1)!;
    expect(continueRow.content).toBe("Continue the lesson.");
    const summary = continueRow.metadata?.lesson_summary as { text: string; explored: number };
    expect(summary.explored).toBe(1);
    expect(summary.text).toContain("Teach me recursion");
    expect(summary.text).toContain('- "**2. The base case** Every recursive function');
    expect(summary.text).toContain("Why does it need one?");
    await expect
      .poll(async () => (await storedAssistantMessages(page)).at(-1)?.metadata?.lesson, { timeout: 30_000 })
      .toEqual({ stretch: true, next: "tail recursion." });
  });

  test("E2E-6b (PR2): a cancelled lesson reply is stored with units", async ({ page }) => {
    test.setTimeout(180_000);
    await startLessonSession(page);
    await sendPrompt(page, "[[e2e:slow]] Start a cancellable turn");
    await expect(page.getByText("Sentence 3 of a long fixture answer.", { exact: false })).toBeVisible({
      timeout: 60_000,
    });
    await page.getByRole("button", { name: /stop generating/i }).click();
    await expect
      .poll(async () => (await storedAssistantMessages(page)).at(-1)?.metadata?.turn_status, { timeout: 30_000 })
      .toBe("cancelled");
    const last = (await storedAssistantMessages(page)).at(-1)!;
    expect((last.metadata?.lesson_units as { status: string }).status).toBe("ok");
  });
});
