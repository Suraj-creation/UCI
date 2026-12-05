import { expect, test, type Page } from "@playwright/test";
import type { DocumentSource } from "@/lib/session-api";

import { tally, type PairResult } from "./fixtures/living-document-agreement";
import {
  API,
  ASSERT,
  D1_FINAL,
  D2_FINAL,
  FIXTURE_ENABLED,
  HANDLES,
  PDF_DIR,
  PDF_MEMORY,
  PDF_NOTES,
  SCRIPTS,
  answerText,
  chipCount,
  citationLinks,
  clickCitation,
  clickTab,
  closeTab,
  closeViewer,
  echoTurn,
  hasLabel,
  ledger,
  measureGoto,
  mergeReport,
  newChat,
  panelState,
  readReport,
  readerOn,
  runSourceTurn,
  send,
  sessionIdOf,
  snapshotReading,
  tabsOf,
  textTurn,
  toggleChip,
  twoSources,
  writeReport,
  type ChipClick,
  type Echo,
  type GotoRecord,
  type Handle,
  type SourceMarker,
  type Tab,
} from "./fixtures/living-document-sources";

/**
 * Living document, milestone 3 slice S0: the measuring sticks for sources
 * (spec/egm/living_document_sources_milestone.md, criteria 13a-e).
 *
 * Two fixture PDFs in one chat (the memory textbook as d1, the probability notes as
 * d2, attached in turns 1 and 2), the scripted gotos that name `document`
 * (deeptutor/testing/turn_fixture.py), and the `[[e2e:sources-echo]]` reply. Every
 * goto is judged on both surfaces and compared with the draw receipts the server
 * stores, through the agreement ledger of the receipts harness. Writes
 * test-results/living-document-sources.json.
 *
 * Report mode by default: it records and never fails on the acceptance numbers, so it
 * can run on code without the feature (that is the baseline). LD_HARNESS_ASSERT=1
 * asserts the criteria. Run: node scripts/e2e-fixture-stack.mjs --living-document
 */

/** What counts as one check in each criterion (the record's "N of N" numbers). */
const DEFINITIONS = {
  "13a": "With the panel closed, click a citation link in a goto answer; it must open the cited source (its tab) on the cited page, on screen. Three clicks per source (the panel turn's link, the peek turn's link, the panel turn's link again).",
  "13b_drawn_visible": "Four gotos with Follow enabled (d1 panel, d2 panel, d1 peek, d2 peek), each judged on the card and on the panel: 8 judgments. One counts when the highlight is drawn and visible and the target landed in the material the handle means.",
  "13b_agreement": "Every pair above compared with the server's receipt rows (the receipts harness's ledger).",
  "13b_prior_page": "After the d2 goto, activate the d1 tab: it shows page 2; the d2 tab shows page 3. Twice (after the panel gotos, after the peek gotos): 4 checks.",
  "13c": "(1) one tab per opened source, no other source tab; (2) closing the d1 tab leaves the d2 tab, still on page 3; (3) a later d1 goto brings d1 back and the d2 tab is still there, on page 3.",
  "13d_chips": "Composer chips: none with no document, none with one document, one per source with two.",
  "13d_exclude": "After toggling d2 off, the next turn's echo names no d2 card and has the excluded line. Three times.",
  "13d_include": "After toggling d2 back on, the echo names both cards and no excluded line. Three times.",
  "13d_immediate": "A send right after a toggle (no wait for the PUT) still honours it: the echo names d2 as excluded. Three times.",
  "13e_open": "With the panel open on d1 page 2, a plain turn carries that document and page (the echo's `open`). Three times.",
  "13e_closed": "With the panel closed, a plain turn carries no open document. Three times.",
} as const;

const PATTERNS: Record<Handle, RegExp> = { d1: /memory/i, d2: /probab/i };

type Materials = Awaited<ReturnType<typeof twoSources>>["materials"];

type TabCheck = {
  step: string;
  handle: Handle;
  expected_page: number | null;
  tabs: Tab[];
  tab: string | null;
  clicked: boolean;
  header_page: number | null;
  ok: boolean;
};

/** Activate a source's tab and see which page the reader shows. */
async function tabPage(page: Page, step: string, handle: Handle, materials: Materials, expectedPage: number): Promise<TabCheck> {
  const tabs = await tabsOf(page);
  const tab = tabs.find((t) => hasLabel(t, materials[handle].labels)) ?? null;
  const clicked = tab ? await clickTab(page, tab.label) : false;
  const reader = clicked ? await readerOn(page, expectedPage) : { ok: false, header: (await panelState(page)).readerPage };
  return { step, handle, expected_page: expectedPage, tabs, tab: tab?.label ?? null, clicked, header_page: reader.header, ok: clicked && reader.ok };
}

const sourceTabs = (tabs: Tab[], materials: Materials, handle: Handle) => tabs.filter((t) => hasLabel(t, materials[handle].labels));

test.describe("living document sources harness (fixture)", () => {
  test.skip(!FIXTURE_ENABLED, "Requires the deterministic model fixture (DEEPTUTOR_TURN_E2E_FIXTURE=1).");
  test.skip(!PDF_DIR, "Requires E2E_LD_PDF_DIR (node scripts/e2e-fixture-stack.mjs --living-document).");
  test.describe.configure({ mode: "default" });

  const errors: string[] = [];
  test.beforeEach(async ({ page }) => {
    page.on("pageerror", (e) => errors.push(`pageerror ${e.message.slice(0, 200)}`));
    ledger.listen(page);
  });

  test("warm-up (throwaway: compiles the dev server's routes)", async ({ page }) => {
    test.setTimeout(300_000);
    writeReport({
      meta: {
        started_at: new Date().toISOString(),
        mode: ASSERT ? "assert" : "report",
        api: API,
        viewport: page.viewportSize(),
        browser: "installed Google Chrome (channel: chrome)",
        definitions: DEFINITIONS,
      },
    });
    const t0 = Date.now();
    await newChat(page);
    const first = await textTurn(page, "direct", "Here is the first document.", PDF_MEMORY);
    expect(first.content, "the warm-up turn got no answer").not.toBe("");
    mergeReport("warmup", { ran: true, ms: Date.now() - t0 });
  });

  test("13b. gotos that name d1 then d2: drawn and visible on the right material; each tab keeps its page", async ({ page }) => {
    test.setTimeout(600_000);
    const { sid, materials } = await twoSources(page);
    const records: GotoRecord[] = [];
    const prior: TabCheck[] = [];
    let n = 2;
    const goto = async (marker: SourceMarker) => {
      n += 1;
      const turn = await runSourceTurn(page, marker, { turn: n });
      const record = await measureGoto(page, turn, "sources-b", materials[SCRIPTS[marker].document].id);
      records.push(record);
      mergeReport("goto", { session_id: sid, materials, records, prior_page: prior, partial: true });
    };
    await goto("reader-d1-panel");
    await goto("reader-d2-panel");
    prior.push(await tabPage(page, "after the d2 panel goto", "d1", materials, 2));
    prior.push(await tabPage(page, "after the d2 panel goto", "d2", materials, 3));
    const follow = page.locator(".dt-viewer-panel [data-follow-pill]");
    await expect(follow).toBeVisible();
    await follow.click();
    await expect(follow).toHaveCount(0);
    await goto("reader-d1-peek");
    await goto("reader-d2-peek");
    prior.push(await tabPage(page, "after the d2 peek goto", "d1", materials, 2));
    prior.push(await tabPage(page, "after the d2 peek goto", "d2", materials, 3));
    mergeReport("goto", { session_id: sid, materials, records, prior_page: prior });
  });

  test("13c. one tab per opened source; closing one keeps the other", async ({ page }) => {
    test.setTimeout(300_000);
    const { sid, materials } = await twoSources(page);
    let n = 2;
    const run = async (marker: SourceMarker) => runSourceTurn(page, marker, { turn: (n += 1) });
    await run("reader-d1-panel");
    const afterD1 = await tabsOf(page);
    await run("reader-d2-panel");
    const afterBoth = await tabsOf(page);
    const one = {
      d1: sourceTabs(afterBoth, materials, "d1").length,
      d2: sourceTabs(afterBoth, materials, "d2").length,
      all: afterBoth.length,
    };
    const checkOne = one.d1 === 1 && one.d2 === 1;
    const closed = await closeTab(page, sourceTabs(afterBoth, materials, "d1")[0]?.label ?? "");
    const afterClose = await tabsOf(page);
    const keptD2 = await tabPage(page, "after closing the d1 tab", "d2", materials, 3);
    const checkClose = closed && sourceTabs(afterClose, materials, "d1").length === 0 && keptD2.ok;
    await run("reader-d1-panel");
    const afterReopen = await tabsOf(page);
    const keptAgain = await tabPage(page, "after the d1 goto reopened d1", "d2", materials, 3);
    const checkReopen = sourceTabs(afterReopen, materials, "d1").length === 1 && keptAgain.ok;
    mergeReport("tabs", {
      session_id: sid,
      materials,
      after_d1: afterD1,
      after_both: afterBoth,
      tabs_per_source: one,
      close_d1_clicked: closed,
      after_close: afterClose,
      kept_d2: keptD2,
      after_reopen: afterReopen,
      kept_d2_after_reopen: keptAgain,
      checks: { one_tab_per_source: checkOne, close_keeps_other: checkClose, reopen_keeps_other: checkReopen },
    });
  });

  test("13a. a citation link with the panel closed opens the right source at the right page", async ({ page }) => {
    test.setTimeout(600_000);
    const { sid, materials } = await twoSources(page);
    let n = 2;
    for (const marker of ["reader-d1-panel", "reader-d2-panel", "reader-d1-peek", "reader-d2-peek"] as const) {
      await runSourceTurn(page, marker, { turn: (n += 1) });
    }
    const finals: Record<Handle, string> = { d1: D1_FINAL, d2: D2_FINAL };
    const pages: Record<Handle, number> = { d1: 2, d2: 3 };
    const links: Record<string, Array<{ index: number; href: string; text: string }>> = {};
    const clicks: Array<ChipClick & { handle: Handle; which: number }> = [];
    for (const handle of HANDLES) {
      links[handle] = await citationLinks(page, finals[handle]);
      for (const which of [0, 1, 0]) {
        const click = await clickCitation(page, links[handle][which], { labels: materials[handle].labels, page: pages[handle] });
        clicks.push({ ...click, handle, which });
        mergeReport("chips", { session_id: sid, materials, links, clicks, partial: true });
      }
    }
    mergeReport("chips", { session_id: sid, materials, links, clicks });
  });

  test("13a (today). a `[p.N]` link in the chat with the panel closed: does it open anything", async ({ page }) => {
    test.setTimeout(300_000);
    const { sid, materials } = await twoSources(page);
    await runSourceTurn(page, "reader-d2-bare", { turn: 3 });
    const links = await citationLinks(page, D2_FINAL);
    expect(links, "an unqualified locator cannot open a source on a multi-source turn").toHaveLength(0);
    const closed = (await panelState(page)).open ? await closeViewer(page) : true;
    const click = await clickCitation(page, links[0], { labels: materials.d2.labels, page: 3 });
    const tabs = await tabsOf(page);
    mergeReport("bare_link", {
      session_id: sid,
      // Why there is or is not a link: the answer as shown, and what the turn's snapshot says it is about.
      answer_text: await answerText(page, D2_FINAL),
      snapshots: await snapshotReading(page, sid),
      links,
      closed_first: closed,
      opened: click.opened,
      tab: click.tab,
      header_page: click.header_page,
      tabs,
      click,
    });
  });

  test("13d. chips only with two sources; exclusion through the echo", async ({ page }, testInfo) => {
    test.setTimeout(900_000);
    await newChat(page);
    const presence: Array<{ stage: string; chips: number; want: number; ok: boolean }> = [];
    const stage = async (name: string, want: number, wait = false) => {
      if (wait) {
        await expect.poll(() => chipCount(page), { timeout: 6_000 }).toBe(want).catch(() => undefined);
      }
      const chips = await chipCount(page);
      presence.push({ stage: name, chips, want, ok: chips === want });
    };
    await stage("no document", 0);
    await textTurn(page, "direct", "Here is the first document.", PDF_MEMORY);
    await stage("one document", 0);
    await textTurn(page, "direct", "Here is the second document.", PDF_NOTES);
    await stage("two documents", 2, true);
    const sid = sessionIdOf(page);
    const controls = page.getByRole("list", { name: "Document sources" });
    await expect(controls).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath("sources-desktop.png") });

    type Round = { toggled: boolean; echo: Echo | null; ok: boolean; why: string };
    const round = async (toggle: () => Promise<boolean>, judge: (echo: Echo) => string): Promise<Round> => {
      const toggled = await toggle();
      const echo = await echoTurn(page);
      const why = toggled ? judge(echo) : "no chip to toggle";
      return { toggled, echo, ok: toggled && why === "", why };
    };
    const excludedOk = (e: Echo) =>
      "d2" in e.cards ? "the context still has a d2 card" : !e.excluded.includes("d2") ? "the context has no excluded line for d2" : "";
    const includedOk = (e: Echo) =>
      !("d1" in e.cards) || !("d2" in e.cards) ? "a card is missing" : e.excluded.length ? `still excluded: ${e.excluded.join(",")}` : "";
    const cycles: Array<{ exclude: Round; include: Round; immediate: Round }> = [];
    for (let i = 0; i < 3; i += 1) {
      const exclude = await round(() => toggleChip(page, "d2", true), excludedOk);
      const include = await round(() => toggleChip(page, "d2", true), includedOk);
      // No wait for the PUT: the send follows the click at once.
      const immediate = await round(() => toggleChip(page, "d2", false), excludedOk);
      await toggleChip(page, "d2", true);
      cycles.push({ exclude, include, immediate });
      mergeReport("exclusion", { session_id: sid, presence, cycles, partial: true });
    }
    mergeReport("exclusion", { session_id: sid, presence, cycles });

    const firstSource = controls.getByRole("listitem").filter({ has: page.locator('[data-source-handle="d1"]') });
    await firstSource.getByRole("button", { name: /Pin .* as the default source/ }).click();
    const unpin = firstSource.getByRole("button", { name: /Unpin/ });
    await expect(unpin).toHaveAttribute("aria-pressed", "true");
    expect((await echoTurn(page)).default).toBe("d1");
    await unpin.click();

    await page.setViewportSize({ width: 390, height: 844 });
    await controls.scrollIntoViewIfNeeded();
    await expect.poll(() => controls.evaluate(element => {
      const rect = element.getBoundingClientRect();
      return rect.left >= 0 && rect.right <= window.innerWidth && element.scrollWidth <= element.clientWidth;
    })).toBe(true);
    expect(await controls.getByRole("button").evaluateAll(buttons => buttons.every(button => {
      const { width, height } = button.getBoundingClientRect();
      return width >= 44 && height >= 44;
    }))).toBe(true);
    await page.screenshot({ path: testInfo.outputPath("sources-mobile.png") });
    await firstSource.getByRole("button", { name: /Open/ }).click();
    await expect.poll(async () => (await panelState(page)).documentTab).toMatch(/memory/i);

    // Long rosters only need synthetic labels for this layout check. All of the
    // source actions above use the two uploaded PDFs and the real source API.
    await page.route(/\/document-sources(?:\?|$)/, async route => {
      const response = await route.fetch();
      if (!response.ok()) return route.fulfill({ response });
      const { sources } = await response.json() as { sources: DocumentSource[] };
      const more = Array.from({ length: 7 }, (_, index) => ({
        ...sources[0], handle: `d${index + 3}`, title: `Reference document ${index + 3}`,
      }));
      await route.fulfill({ response, json: { sources: [...sources, ...more] } });
    });
    await page.reload();
    await expect(controls.getByRole("listitem")).toHaveCount(9);
    if ((await panelState(page)).open) expect(await closeViewer(page)).toBe(true);
    await expect(page.locator(".dt-viewer-panel")).not.toBeInViewport();
    expect(await controls.evaluate(element => element.clientHeight <= 112 && element.scrollHeight > element.clientHeight)).toBe(true);
    const lastSource = controls.getByRole("button", { name: /Include d9/ });
    await lastSource.focus();
    await expect(lastSource).toBeFocused();
    await expect(lastSource).toBeInViewport();
    await expect.poll(() => lastSource.evaluate(element => {
      const rect = element.getBoundingClientRect();
      const hit = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
      return element.contains(hit);
    })).toBe(true);
    await page.screenshot({ path: testInfo.outputPath("sources-mobile-long-roster.png") });
  });

  test("13e. the open document and its page ride with a plain turn (item 9)", async ({ page }) => {
    test.setTimeout(600_000);
    const { sid, materials } = await twoSources(page);
    await runSourceTurn(page, "reader-d1-panel", { turn: 3 });
    const onD1 = await readerOn(page, 2);
    const panel = await panelState(page);
    const sends = async (want: (e: Echo) => boolean) => {
      const out: Array<{ echo: Echo; ok: boolean }> = [];
      for (let i = 0; i < 3; i += 1) {
        const echo = await echoTurn(page);
        out.push({ echo, ok: want(echo) });
      }
      return out;
    };
    const open = await sends((e) => Boolean(e.open && PATTERNS.d1.test(e.open.file) && e.open.locator === 2));
    const closed = await closeViewer(page);
    const none = await sends((e) => e.open === null);
    mergeReport("open_document", {
      session_id: sid,
      materials,
      panel_open_on_d1_page_2: { reader: onD1.ok, header_page: onD1.header, panel },
      open,
      panel_closed: closed,
      closed: none,
    });
  });

  test("0. helper self-check (not a criterion): the tab and viewer buttons work on today's one tab", async ({ page }) => {
    test.setTimeout(300_000);
    await twoSources(page);
    await runSourceTurn(page, "reader-d2-panel", { turn: 3 });
    const tabs = await tabsOf(page);
    const label = tabs[0]?.label ?? "";
    const clicked = label ? await clickTab(page, label) : false;
    const reader = await readerOn(page, 3);
    // The viewer's own Close viewer button, then back in through a peek card's Open document button
    // (a closed viewer is not reopened by an agent goto: it stays the user's choice).
    const closedViewer = await closeViewer(page);
    const viewerClosed = !(await panelState(page)).open;
    await runSourceTurn(page, "reader-d2-peek", { turn: 4 });
    const card = page
      .locator("figure")
      .filter({ has: page.getByRole("button", { name: /Open document/ }) })
      .last();
    await card.getByRole("button", { name: /Open document/ }).click({ timeout: 5_000 }).catch(() => undefined);
    const reopened = await expect
      .poll(async () => (await panelState(page)).open, { timeout: 6_000 })
      .toBe(true)
      .then(() => true)
      .catch(() => false);
    const afterReopen = await tabsOf(page);
    const closedTab = label ? await closeTab(page, label) : false;
    const afterClose = await tabsOf(page);
    const checks = {
      one_tab_found: tabs.length === 1,
      tab_clicked: clicked && reader.ok,
      viewer_closed: closedViewer && viewerClosed,
      panel_reopened: reopened && afterReopen.length >= 1,
      tab_closed: closedTab && afterClose.length === 0,
    };
    mergeReport("self_check", { tabs, label, afterReopen, afterClose, checks, ok: Object.values(checks).every(Boolean) });
  });

  test("M4. inspect paired sources, draw both anchors, and return to the book", async ({ page }, testInfo) => {
    test.setTimeout(300_000);
    const { sid, materials } = await twoSources(page);
    await runSourceTurn(page, "reader-d1-panel", { turn: 3 });
    const panel = page.locator(".dt-viewer-panel");
    const scroller = panel.locator(".dt-reader-scroll");
    await expect(scroller).toBeVisible();
    const location = panel.getByRole("textbox", { name: "Go to page" });
    await location.fill("#3");
    await location.press("Enter");
    await expect.poll(async () => (await panelState(page)).followOff).toBe(true);
    await expect.poll(async () => (await panelState(page)).readerPage).toBe(3);
    const saved = await panelState(page);
    const savedGeometry = await scroller.evaluate(element => ({ scroll: element.scrollTop, width: element.clientWidth }));

    await send(page, "[[e2e:reader-compare]] Compare the two sources and show both passages.");
    const card = page.getByRole("figure", { name: "Source comparison" }).last();
    const inspect = card.getByRole("button", { name: "Inspect evidence" });
    await expect(inspect).toBeVisible({ timeout: 30_000 });
    const marks = card.locator("[data-target-id]");
    await expect(marks.first()).toBeVisible();
    await expect.poll(() => marks.evaluateAll(nodes => new Set(nodes.map(node => node.getAttribute("data-target-id"))).size)).toBe(2);
    const targets = await marks.evaluateAll(nodes => [...new Set(nodes.map(node => node.getAttribute("data-target-id")))]);
    const leftTarget = new RegExp(`^${materials.d1.id}@\\d+#2:`);
    const rightTarget = new RegExp(`^${materials.d2.id}@\\d+#3:`);
    const firstTarget = targets.find(id => id && leftTarget.test(id));
    const secondTarget = targets.find(id => id && rightTarget.test(id));
    expect(firstTarget).toMatch(leftTarget);
    expect(secondTarget).toMatch(rightTarget);
    await expect(page.getByRole("link", { name: "d1 p.2" }).last()).toBeVisible();
    await expect(page.getByRole("link", { name: "d2 p.3" }).last()).toBeVisible();

    await inspect.click();
    const view = page.getByRole("dialog", { name: "Evidence view" });
    const left = view.getByRole("region", { name: /d1/ });
    const right = view.getByRole("region", { name: /d2/ });
    const leftMark = left.locator(`[data-target-id=${JSON.stringify(firstTarget)}]`).first();
    const rightMark = right.locator(`[data-target-id=${JSON.stringify(secondTarget)}]`).first();
    // The reader's forced-remount check gives exact marks 15 seconds to attach.
    const markVisibility = { ratio: 0.5, timeout: 15_000 };
    await Promise.all([
      expect(leftMark).toBeInViewport(markVisibility),
      expect(rightMark).toBeInViewport(markVisibility),
    ]);
    await expect(view.locator("[data-autofocus]")).toBeFocused();
    await expect.poll(async () => {
      const [leftNav, rightNav, leftPage, rightPage] = await Promise.all([
        left.getByRole("button", { name: "Previous page" }).boundingBox(),
        right.getByRole("button", { name: "Previous page" }).boundingBox(),
        left.locator(".dt-reader-scroll").boundingBox(),
        right.locator(".dt-reader-scroll").boundingBox(),
      ]);
      return Boolean(leftNav && rightNav && leftPage && rightPage &&
        Math.abs(leftNav.y - rightNav.y) < 1 && Math.abs(leftPage.y - rightPage.y) < 1 &&
        Math.abs(leftPage.y + leftPage.height - rightPage.y - rightPage.height) < 1);
    }).toBe(true);
    await expect.poll(async () => {
      const response = await page.request.get(`${API}/api/reading/receipts`, { params: { session_id: sid } });
      if (!response.ok()) return [];
      const receipts = await response.json() as Array<{ surface: string; target_id: string; turn_id: string; ever_visible: boolean }>;
      const visible = receipts.filter(row => row.surface === "panel" && row.ever_visible && targets.includes(row.target_id));
      const byTurn = new Map<string, Set<string>>();
      for (const row of visible) {
        const ids = byTurn.get(row.turn_id) ?? new Set<string>();
        ids.add(row.target_id);
        byTurn.set(row.turn_id, ids);
      }
      return [...byTurn.values()].map(ids => ids.size);
    }, { timeout: 15_000 }).toContain(2);
    await page.screenshot({ path: testInfo.outputPath("evidence-desktop.png") });

    await left.getByRole("button", { name: "Next page" }).click();
    await expect(left.getByText("PDF page 3", { exact: true })).toBeVisible();
    await expect(right.getByText("PDF page 3", { exact: true })).toBeVisible();
    await expect(rightMark).toBeInViewport({ ratio: 0.5 });
    await view.getByRole("button", { name: "Back to where you were" }).click();
    await expect(view).toHaveCount(0);
    await expect.poll(() => panelState(page)).toEqual(saved);
    expect(await scroller.evaluate(element => ({ scroll: element.scrollTop, width: element.clientWidth }))).toEqual(savedGeometry);

    await inspect.click();
    await expect(view).toBeVisible();
    await page.setViewportSize({ width: 390, height: 844 });
    const fits = () => view.evaluate(element => {
      const rect = element.getBoundingClientRect();
      return rect.left >= 0 && rect.right <= window.innerWidth && element.scrollWidth <= element.clientWidth;
    });
    await expect.poll(fits).toBe(true);
    await right.evaluate(element => element.scrollIntoView({ block: "start" }));
    await expect(rightMark).toBeInViewport(markVisibility);
    await page.screenshot({ path: testInfo.outputPath("evidence-mobile.png") });
    await page.keyboard.press("Escape");
    await expect(view).toHaveCount(0);
    mergeReport("compare", { session_id: sid, targets, receipts: 2, independent_navigation: true, restored: saved });
  });

  test("14. aggregate (and LD_HARNESS_ASSERT)", async () => {
    const report = readReport();
    const goto = (report.goto ?? {}) as { records?: GotoRecord[]; prior_page?: TabCheck[] };
    const records = goto.records ?? [];
    const prior = goto.prior_page ?? [];
    const tabs = (report.tabs ?? {}) as { checks?: Record<string, boolean>; after_both?: Tab[]; tabs_per_source?: Record<string, number> };
    const chips = (report.chips ?? {}) as { clicks?: Array<ChipClick & { handle: Handle }> };
    const exclusion = (report.exclusion ?? {}) as {
      presence?: Array<{ ok: boolean }>;
      cycles?: Array<Record<"exclude" | "include" | "immediate", { ok: boolean }>>;
    };
    const openDoc = (report.open_document ?? {}) as { open?: Array<{ ok: boolean }>; closed?: Array<{ ok: boolean }> };
    const count = (rows: Array<{ ok: boolean }> | undefined, of: number) => ({ ok: (rows ?? []).filter((r) => r.ok).length, of });
    const judgments = records.flatMap((r) => [r.peek_ok, r.panel_ok]);
    const pairs = Object.values((report.agreement ?? {}) as Record<string, PairResult[]>).flat();
    const bare = (report.bare_link ?? {}) as { links?: unknown[]; opened?: boolean; tab?: string | null };
    const aggregate = {
      "13a": {
        ok: (chips.clicks ?? []).filter((c) => c.ok).length,
        of: 6,
        links_found: (chips.clicks ?? []).filter((c) => c.link).length,
        opened: (chips.clicks ?? []).filter((c) => c.opened).length,
        right_source: (chips.clicks ?? []).filter((c) => c.right_source).length,
        right_page: (chips.clicks ?? []).filter((c) => c.right_page).length,
      },
      "13a_today_bare_link": { link_in_chat: (bare.links ?? []).length > 0, click_opened_anything: bare.opened ?? null, tab: bare.tab ?? null },
      "13b_drawn_visible": {
        ok: judgments.filter(Boolean).length,
        of: 8,
        d1: records.filter((r) => r.document === "d1").flatMap((r) => [r.peek_ok, r.panel_ok]).filter(Boolean).length,
        d2: records.filter((r) => r.document === "d2").flatMap((r) => [r.peek_ok, r.panel_ok]).filter(Boolean).length,
        landed_in_the_right_material: records.filter((r) => r.right_material).length,
        gotos: records.length,
        verified_targets: records.filter((r) => r.target_id).length,
      },
      "13b_agreement": tally(pairs),
      "13b_prior_page": count(prior, 4),
      "13c": {
        ok: Object.values(tabs.checks ?? {}).filter(Boolean).length,
        of: 3,
        checks: tabs.checks ?? null,
        tabs_after_both_gotos: (tabs.after_both ?? []).length,
        tabs_per_source: tabs.tabs_per_source ?? null,
      },
      "13d_chips": count(exclusion.presence, 3),
      "13d_exclude": count(exclusion.cycles?.map((c) => c.exclude), 3),
      "13d_include": count(exclusion.cycles?.map((c) => c.include), 3),
      "13d_immediate": count(exclusion.cycles?.map((c) => c.immediate), 3),
      "13e_open": count(openDoc.open, 3),
      "13e_closed": count(openDoc.closed, 3),
    };
    const selfCheck = (report.self_check ?? {}) as { ok?: boolean };
    mergeReport("aggregate", { ...aggregate, helper_self_check: selfCheck.ok ?? "not_run" });
    mergeReport("errors", errors);
    console.log(`[sources] ${JSON.stringify({ ...aggregate, helper_self_check: selfCheck.ok ?? "not_run" })}`);
    if (!ASSERT) return;
    expect(selfCheck.ok, "the harness's own tab and viewer helpers").toBe(true);
    expect(aggregate["13a"].ok, "13a: citation chip opens the right source at the right page").toBeGreaterThanOrEqual(6);
    expect(aggregate["13a"].ok).toBe(aggregate["13a"].of);
    expect(aggregate["13b_drawn_visible"].ok, "13b: drawn and visible on the right material").toBe(8);
    expect(aggregate["13b_agreement"].agree, "13b: receipts agreement on the new pairs").toBe(aggregate["13b_agreement"].pairs);
    expect(aggregate["13b_prior_page"].ok, "13b: a tab shows its prior page").toBe(4);
    expect(aggregate["13c"].ok, "13c: tabs").toBe(3);
    for (const key of ["13d_chips", "13d_exclude", "13d_include", "13d_immediate", "13e_open", "13e_closed"] as const) {
      expect(aggregate[key].ok, key).toBe(3);
    }
  });
});
