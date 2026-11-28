import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import {
  judge,
  measureSurface,
  mergeReport,
  readReport,
  REPORT_PATH,
  settledMeasure,
  writeReport,
  type SurfaceResult,
} from "./fixtures/living-document-measure";

/**
 * Living document, milestone 2: the measuring stick
 * (spec/egm/living_document_visible_control_milestone.md).
 *
 * Drives the real chat against the real backend with the scripted reader model
 * (`[[e2e:reader-*]]`, deeptutor/testing/turn_fixture.py) and measures, per
 * target and surface, whether the highlight was drawn and visible, after
 * presentation changes, and the four user-control scenarios. Writes
 * test-results/living-document-receipts.json.
 *
 * Report mode by default: it records and does not fail on the acceptance
 * numbers. LD_HARNESS_ASSERT=1 asserts the record's acceptance criteria.
 * Run: node scripts/e2e-fixture-stack.mjs --living-document
 */
const FIXTURE_ENABLED = process.env.DEEPTUTOR_TURN_E2E_FIXTURE === "1";
const API = process.env.E2E_API_BASE || "http://127.0.0.1:8011";
const PDF_DIR = process.env.E2E_LD_PDF_DIR || "";
const PDF_A = path.join(PDF_DIR, "memory_textbook.pdf");
const PDF_B = path.join(PDF_DIR, "memory_textbook_revised.pdf");
const ASSERT = process.env.LD_HARNESS_ASSERT === "1";
const PROMPT = "Show me where this is defined in the document.";

/** What each scripted marker asks for (mirrors turn_fixture.READER_SCRIPTS). */
const SCRIPTS: Record<string, { page: number; presentation: string; final: string }> = {
  "reader-peek": { page: 2, presentation: "peek", final: "I marked it on page 2." },
  "reader-panel": { page: 2, presentation: "focused", final: "I marked it on page 2." },
  "reader-panel-slow": { page: 2, presentation: "focused", final: "I marked it on page 2." },
  "reader-wide": { page: 2, presentation: "workspace", final: "I marked it on page 2." },
  "reader-page3": { page: 3, presentation: "focused", final: "I marked it on page 3." },
  "reader-wide3": { page: 3, presentation: "workspace", final: "I marked it on page 3." },
  "reader-page3-peek": { page: 3, presentation: "peek", final: "I marked it on page 3." },
  "reader-heading": { page: 2, presentation: "peek", final: "I marked the heading on page 2." },
  "reader-bare": { page: 2, presentation: "peek", final: "Page 2 is about episodic memory." },
  "reader-present-focused": { page: 0, presentation: "focused", final: "I opened the document beside the chat." },
};

type Target = {
  turn_id: string;
  target_id: string;
  material_id: string;
  locator: number;
  order: number;
  reader_action: string;
  presentation: string | null;
  verified: boolean;
  grounding: string | null;
  is_target: boolean;
};

type Turn = {
  marker: string;
  session_id: string;
  turn: number;
  card_index: number;
  card: boolean;
  actions: Target[];
  timings_ms: Record<string, number>;
};

type SurfaceRecord = {
  drawn: boolean;
  visible: boolean;
  geometry_visible: boolean;
  visible_fraction: number;
  pixel: SurfaceResult["pixel"];
  settled: boolean;
  follow: "on" | "off" | null;
  evidence: string;
  on_arrival?: { visible: boolean; evidence: string; below_fold: boolean };
  receipt?: unknown;
  agreement?: boolean | null;
  spans: SurfaceResult["measure"]["spans"];
};

type TargetRecord = {
  case: string;
  session_id: string;
  turn: number;
  marker: string;
  page: number;
  order: number;
  target_id: string;
  turn_id: string;
  presentation: string | null;
  first_turn: boolean;
  /** Counted in the per-surface drawn/visible aggregate. */
  counts: boolean;
  timings_ms: Record<string, number>;
  peek: SurfaceRecord | null;
  panel: SurfaceRecord | null;
};

// -- page helpers --------------------------------------------------------------

function sessionIdOf(page: Page): string | null {
  const match = /\/chat\/([^/?#]+)/.exec(page.url());
  return match ? decodeURIComponent(match[1]) : null;
}

/**
 * A new chat as a new user would see it: browser storage is cleared first, so
 * no panel state (open, width, follow) carries over from the previous session.
 */
async function newChat(page: Page): Promise<void> {
  await page.goto("/chat");
  await page.evaluate(() => {
    try {
      localStorage.clear();
      sessionStorage.clear();
    } catch {
      /* storage unavailable: nothing to carry over either */
    }
  });
  await page.goto("/chat");
  await expect(page.getByRole("textbox").last()).toBeVisible({ timeout: 120_000 });
}

async function attach(page: Page, file: string): Promise<void> {
  await page.locator('input[type="file"]').first().setInputFiles(file);
  await expect(page.getByText(path.basename(file)).first()).toBeVisible({ timeout: 15_000 });
}

let sendCounter = 0;

/**
 * Send a prompt and confirm it was sent: the user message, tagged with a
 * unique token, shows in the conversation. A cleared composer is not proof:
 * the composer ignores Enter while the previous turn is finishing, and a new
 * chat's first navigation remounts it empty without sending.
 */
async function send(page: Page, text: string): Promise<number> {
  sendCounter += 1;
  const token = `ref-${Date.now().toString(36)}-${sendCounter}`;
  const message = `${text} (${token})`;
  const composer = page.getByRole("textbox").last();
  await expect(composer).toBeVisible();
  await composer.fill(message);
  const shown = () =>
    expect
      .poll(async () => page.getByText(token).count(), { timeout: 3_000 })
      .toBeGreaterThan(0)
      .then(() => true)
      .catch(() => false);
  const deadline = Date.now() + 30_000;
  let attempts = 0;
  while (Date.now() < deadline) {
    attempts += 1;
    await composer.press("Enter");
    if (await shown()) return attempts;
    // Not shown. Refill only an emptied composer (remounted), never one that
    // still holds the text, so a slow render is not sent twice.
    const value = (await composer.inputValue().catch(() => "")).trim();
    if (!value) {
      if (await shown()) return attempts;
      await composer.fill(message);
    }
  }
  throw new Error(`the composer never sent: ${message.slice(0, 80)}`);
}

async function cardCount(page: Page): Promise<number> {
  return page.evaluate(
    () =>
      Array.from(document.querySelectorAll("figure")).filter((f) =>
        Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
      ).length,
  );
}

type StoredMessage = { role: string; content: string; events?: Array<Record<string, unknown>> };

async function storedAssistants(page: Page, sid: string): Promise<StoredMessage[]> {
  const res = await page.request.get(`${API}/api/sessions/${encodeURIComponent(sid)}`);
  if (!res.ok()) return [];
  const body = (await res.json()) as { messages?: StoredMessage[] };
  return (body.messages ?? []).filter((m) => m.role === "assistant");
}

function actionsOf(message: StoredMessage): Target[] {
  const out: Target[] = [];
  for (const event of message.events ?? []) {
    if (event.type !== "tool_result") continue;
    const meta = (event.metadata ?? {}) as Record<string, unknown>;
    const tm = (meta.tool_metadata ?? {}) as Record<string, unknown>;
    const action = String(tm.reader_action ?? "");
    if (!action) continue;
    const anchor = (tm.anchor ?? null) as Record<string, unknown> | null;
    const materialId = String(tm.material_id ?? "");
    const locator = Number(tm.locator ?? 0);
    const verified = tm.verified === true;
    const grounding = tm.grounding ? String(tm.grounding) : null;
    out.push({
      turn_id: String(event.turn_id ?? meta.turn_id ?? ""),
      target_id: String(
        tm.target_id ?? (anchor?.id ? anchor.id : `${materialId}@${tm.material_revision ?? "?"}#${locator}`),
      ),
      material_id: materialId,
      locator,
      order: out.length,
      reader_action: action,
      presentation: tm.presentation ? String(tm.presentation) : null,
      verified,
      grounding,
      // The record's definition: a goto/annotate, verified and located.
      is_target: (action === "goto" || action === "annotate") && verified && grounding === "located",
    });
  }
  return out;
}

/**
 * One scripted turn: send, follow the card and the panel until they settle
 * (recording when each signal first appeared), then read the turn's events
 * from the store (they are flushed after the stream, so this polls).
 */
async function runTurn(page: Page, marker: string, opts: { attach?: string; turn: number }): Promise<Turn> {
  const script = SCRIPTS[marker];
  const sidBefore = sessionIdOf(page);
  const assistantsBefore = sidBefore ? (await storedAssistants(page, sidBefore)).length : 0;
  const cardsBefore = await cardCount(page);
  if (opts.attach) await attach(page, opts.attach);
  const finalBefore = await page.getByText(script.final, { exact: true }).count();
  const t0 = Date.now();
  const attempts = await send(page, `[[e2e:${marker}]] ${PROMPT}`);
  const timings: Record<string, number> = { send_attempts: attempts };
  const mark = (key: string) => {
    if (timings[key] === undefined) timings[key] = Date.now() - t0;
  };
  const unit = script.page;
  const wantsPanel = script.presentation === "focused" || script.presentation === "workspace";
  const deadline = t0 + 60_000;
  for (;;) {
    const probe = await page.evaluate(
      ({ idx, unit }) => {
        const cards = Array.from(document.querySelectorAll("figure")).filter((f) =>
          Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
        );
        const card = cards[idx];
        const panel = document.querySelector(".dt-viewer-panel");
        const unitEl = panel?.querySelector(`[data-reader-unit="${unit}"]`);
        const flash = ".dt-reader-flash, .dt-reader-flash-underline, .dt-reader-flash-outline";
        return {
          card: Boolean(card),
          cardPainted: Boolean(card && !card.querySelector('[data-testid="peek-placeholder"]')),
          cardSpans: card ? card.querySelectorAll(`[data-reader-unit="${unit}"] :is(${flash})`).length : 0,
          panelOpen: panel?.getAttribute("data-open") === "true",
          panelSpans: unitEl ? unitEl.querySelectorAll(flash).length : 0,
        };
      },
      { idx: cardsBefore, unit },
    );
    const finals = await page.getByText(script.final, { exact: true }).count();
    if (probe.card) mark("card");
    if (probe.card && probe.cardPainted) mark("card_painted");
    if (probe.cardSpans > 0) mark("card_spans");
    if (probe.panelOpen) mark("panel_open");
    if (probe.panelSpans > 0) mark("panel_spans");
    if (finals > finalBefore) mark("final_text");
    const now = Date.now();
    const sinceFinal = timings.final_text === undefined ? 0 : now - t0 - timings.final_text;
    const cardDone = (probe.card && probe.cardPainted && probe.cardSpans > 0) || sinceFinal > 10_000;
    const panelDone = !wantsPanel || (probe.panelOpen && probe.panelSpans > 0) || sinceFinal > 8_000;
    if (timings.final_text !== undefined && cardDone && panelDone) break;
    if (now > deadline) break;
    await page.waitForTimeout(100);
  }
  await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
  const sid = sessionIdOf(page)!;
  let actions: Target[] = [];
  await expect
    .poll(
      async () => {
        const assistants = await storedAssistants(page, sid);
        if (assistants.length <= assistantsBefore) return false;
        actions = actionsOf(assistants[assistants.length - 1]);
        return actions.length > 0 || marker === "reader-present-focused";
      },
      { timeout: 30_000, message: `stored events for ${marker}` },
    )
    .toBe(true)
    .catch(() => undefined);
  return {
    marker,
    session_id: sid,
    turn: opts.turn,
    card_index: cardsBefore,
    card: timings.card !== undefined,
    actions,
    timings_ms: timings,
  };
}

function surfaceRecord(result: SurfaceResult): SurfaceRecord {
  return {
    drawn: result.drawn,
    visible: result.visible,
    geometry_visible: result.geometryVisible,
    visible_fraction: Number(result.measure.visibleFraction.toFixed(3)),
    pixel: result.pixel,
    settled: result.settled,
    follow: result.measure.followPill === null ? null : result.measure.followPill ? "off" : "on",
    evidence: result.evidence,
    spans: result.measure.spans,
  };
}

/** The peek, judged when the card first enters view (scrolled to by script, never by wheel). */
async function judgePeek(page: Page, cardIndex: number, unit: number): Promise<SurfaceRecord> {
  const first = await judge(page, "peek", unit, cardIndex);
  const card = first.measure.cardRect;
  const inView = card ? card.y < first.measure.viewport.h && card.y + card.h > 0 : false;
  if (!card || inView) return surfaceRecord(first);
  await page.evaluate((idx) => {
    const cards = Array.from(document.querySelectorAll("figure")).filter((f) =>
      Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
    );
    cards[idx]?.scrollIntoView({ block: "center" });
  }, cardIndex);
  const entered = await judge(page, "peek", unit, cardIndex);
  return {
    ...surfaceRecord(entered),
    on_arrival: { visible: first.visible, evidence: first.evidence, below_fold: true },
  };
}

async function judgePanel(page: Page, unit: number): Promise<SurfaceRecord> {
  return surfaceRecord(await judge(page, "panel", unit));
}

/** Measure every target a turn emitted, on every surface it reached. */
async function measureTurn(
  page: Page,
  turn: Turn,
  caseName: string,
  opts: { firstTurn?: boolean; counts?: boolean; panel?: boolean } = {},
): Promise<TargetRecord[]> {
  const records: TargetRecord[] = [];
  const targets = turn.actions.filter((a) => a.is_target);
  for (const target of targets) {
    const panelWanted =
      opts.panel ?? (target.presentation === "focused" || target.presentation === "workspace");
    const peek = turn.card ? await judgePeek(page, turn.card_index, target.locator) : null;
    const panel = panelWanted ? await judgePanel(page, target.locator) : null;
    records.push({
      case: caseName,
      session_id: turn.session_id,
      turn: turn.turn,
      marker: turn.marker,
      page: target.locator,
      order: target.order,
      target_id: target.target_id,
      turn_id: target.turn_id,
      presentation: target.presentation,
      first_turn: Boolean(opts.firstTurn),
      counts: opts.counts ?? true,
      timings_ms: turn.timings_ms,
      peek: peek ?? {
        drawn: false,
        visible: false,
        geometry_visible: false,
        visible_fraction: 0,
        pixel: null,
        settled: false,
        follow: null,
        evidence: "peek: no card for this turn",
        spans: [],
      },
      panel,
    });
  }
  return records;
}

// -- receipts --------------------------------------------------------------------

type ReceiptRow = { turn_id?: string; target_id: string; surface: string; state: string; ever_visible?: boolean };

async function receiptsFor(page: Page, sid: string): Promise<{ status: number; rows: ReceiptRow[] | null }> {
  const res = await page.request.get(`${API}/api/reading/receipts?session_id=${encodeURIComponent(sid)}`);
  if (!res.ok()) return { status: res.status(), rows: null };
  const body = (await res.json()) as ReceiptRow[] | { receipts?: ReceiptRow[] };
  return { status: res.status(), rows: Array.isArray(body) ? body : body.receipts ?? [] };
}

/** Compare stored receipts with the harness's own measurement, per (target, surface). */
async function attachReceipts(page: Page, records: TargetRecord[]): Promise<string> {
  let status = "unavailable";
  for (const sid of new Set(records.map((r) => r.session_id))) {
    const { status: code, rows } = await receiptsFor(page, sid);
    if (!rows) {
      for (const rec of records.filter((r) => r.session_id === sid)) {
        for (const s of [rec.peek, rec.panel]) if (s) s.receipt = `unavailable (HTTP ${code})`;
      }
      continue;
    }
    status = "available";
    for (const rec of records.filter((r) => r.session_id === sid)) {
      for (const [surface, s] of [["peek", rec.peek], ["panel", rec.panel]] as const) {
        if (!s) continue;
        const row = rows.find(
          (x) => x.target_id === rec.target_id && x.surface === surface && (!x.turn_id || x.turn_id === rec.turn_id),
        );
        s.receipt = row ?? "missing";
        if (!row) {
          s.agreement = null;
          continue;
        }
        const visibleAgrees = (row.state === "visible") === s.visible;
        const drawnAgrees =
          row.state === "drawn" ? s.drawn : row.state === "failed" ? !s.drawn : true;
        s.agreement = visibleAgrees && drawnAgrees;
      }
    }
  }
  return status;
}

// -- user input --------------------------------------------------------------------

/** The user scrolls the panel with the wheel until the Follow pill shows (follow off). */
async function userScrollPanel(page: Page, unit: number, dy: number): Promise<boolean> {
  const m = await measureSurface(page, "panel", unit);
  const box = m.scroller?.rect;
  if (!box) return false;
  await page.mouse.move(box.x + box.w / 2, box.y + box.h / 2);
  for (let i = 0; i < 6; i += 1) {
    await page.mouse.wheel(0, dy);
    const off = await expect
      .poll(async () => (await measureSurface(page, "panel", unit)).followPill, { timeout: 1_200 })
      .toBe(true)
      .then(() => true)
      .catch(() => false);
    if (off) return true;
  }
  return false;
}

async function panelState(page: Page) {
  return page.evaluate(() => {
    const panel = document.querySelector(".dt-viewer-panel");
    const scroller = panel?.querySelector<HTMLElement>("[data-reader-unit]")?.closest<HTMLElement>(".dt-reader-scroll");
    const tab = panel
      ? Array.from(panel.querySelectorAll("button[aria-pressed][aria-label]")).find(
          (b) => b.getAttribute("aria-pressed") === "true",
        )
      : null;
    return {
      open: panel?.getAttribute("data-open") === "true",
      scrollTop: scroller ? Math.round(scroller.scrollTop) : null,
      followOff: panel
        ? Array.from(panel.querySelectorAll("button")).some((b) => (b.textContent || "").trim() === "Follow")
        : false,
      documentTab: tab?.getAttribute("aria-label") ?? null,
      indicator: panel ? /found on p/i.test(panel.textContent || "") : false,
    };
  });
}

/**
 * Watch the panel for a bounded window after a turn: an absence (no reopen,
 * no move) can only be observed over time. Returns early on a change.
 */
async function watchPanel(
  page: Page,
  windowMs: number,
  changed: (s: Awaited<ReturnType<typeof panelState>>) => boolean,
) {
  const deadline = Date.now() + windowMs;
  let state = await panelState(page);
  while (!changed(state) && Date.now() < deadline) {
    await page.waitForTimeout(150);
    state = await panelState(page);
  }
  return state;
}

/** A new chat with the fixture PDF bound (peek turn) and the panel open on it (focused turn). */
async function openPanelSession(page: Page): Promise<{ first: Turn; panel: Turn }> {
  await newChat(page);
  const first = await runTurn(page, "reader-peek", { attach: PDF_A, turn: 1 });
  const panel = await runTurn(page, "reader-panel", { turn: 2 });
  await settledMeasure(page, "panel", 2);
  return { first, panel };
}

// -- the cases ------------------------------------------------------------------------

test.describe("living document receipts harness (fixture)", () => {
  test.skip(!FIXTURE_ENABLED, "Requires the deterministic model fixture (DEEPTUTOR_TURN_E2E_FIXTURE=1).");
  test.skip(!PDF_DIR, "Requires E2E_LD_PDF_DIR (node scripts/e2e-fixture-stack.mjs --living-document).");
  test.describe.configure({ mode: "default" });

  const errors: string[] = [];
  test.beforeEach(({ page }) => {
    page.on("pageerror", (e) => errors.push(`pageerror ${e.message.slice(0, 200)}`));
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
      },
    });
    const t0 = Date.now();
    await newChat(page);
    const turn = await runTurn(page, "reader-peek", { attach: PDF_A, turn: 1 });
    // Harness error, not a measured defect: the fixture never produced a card.
    expect(turn.card, "no peek card ever appeared on the warm-up turn").toBe(true);
    expect(turn.actions.some((a) => a.is_target), "the warm-up turn emitted no target").toBe(true);
    mergeReport("warmup", { ran: true, ms: Date.now() - t0, timings_ms: turn.timings_ms });
  });

  test("1. explicit targets per surface", async ({ page }) => {
    test.setTimeout(900_000);
    // Per session: the first turn (focused) of a new chat, then side and wide
    // alternating pages 2 and 3, then two peeks.
    const sequence = ["reader-panel", "reader-wide3", "reader-panel", "reader-page3", "reader-wide", "reader-peek", "reader-page3-peek"];
    const records: TargetRecord[] = [];
    const turns: Array<{ marker: string; session_id: string; turn: number; actions: number; targets: number }> = [];
    for (let s = 0; s < 4; s += 1) {
      await newChat(page);
      for (const [i, marker] of sequence.entries()) {
        const turn = await runTurn(page, marker, { attach: i === 0 ? PDF_A : undefined, turn: i + 1 });
        turns.push({
          marker,
          session_id: turn.session_id,
          turn: i + 1,
          actions: turn.actions.length,
          targets: turn.actions.filter((a) => a.is_target).length,
        });
        records.push(...(await measureTurn(page, turn, "explicit", { firstTurn: i === 0, counts: i !== 0 })));
        mergeReport("explicit", { turns, records, partial: true });
      }
    }
    const receipts = await attachReceipts(page, records);
    mergeReport("explicit", { turns, records, receipts });
  });

  test("1b. first turn on a first visit asks for the panel (a race: reported as a rate)", async ({ browser }, testInfo) => {
    test.setTimeout(600_000);
    // A first visit: a fresh browser context (cold cache) and one page load,
    // then the first turn. The tool call lands about 1 s after send; the slow
    // script delays it by 4 s. If only the immediate one is dropped, the drop
    // races the page settling (audit D1 step 4). The explicit case's first
    // turns run on a warm page and are reported apart.
    const result: Record<string, TargetRecord[]> = { immediate: [], delayed_4s: [] };
    for (let i = 0; i < 6; i += 1) {
      for (const [key, marker] of [["immediate", "reader-panel"], ["delayed_4s", "reader-panel-slow"]] as const) {
        const context = await browser.newContext({
          viewport: { width: 1600, height: 1000 },
          baseURL: testInfo.project.use.baseURL,
        });
        context.setDefaultTimeout(15_000);
        const page = await context.newPage();
        try {
          await page.goto("/chat");
          await expect(page.getByRole("textbox").last()).toBeVisible({ timeout: 120_000 });
          const turn = await runTurn(page, marker, { attach: PDF_A, turn: 1 });
          result[key].push(...(await measureTurn(page, turn, `first-visit-${key}`, { firstTurn: true, counts: false, panel: true })));
          await attachReceipts(page, result[key].slice(-1));
        } finally {
          await context.close();
        }
        mergeReport("first_turn", { ...result, partial: true });
      }
    }
    mergeReport("first_turn", result);
  });

  test("1c. first visit: a goto around the first-session remount still reaches the panel (criterion 0)", async ({ browser }, testInfo) => {
    // A new chat's first turn hops /chat -> /chat/<id>, which remounts the
    // whole chat page. 1b races that remount; here each way a goto can be lost
    // across it is forced by holding one request until the goto has arrived
    // (a WebSocket frame carrying a reader_action), so the order is fixed, not
    // timed:
    // - listener: the goto lands after the remount, while the remounted page
    //   still waits for its capabilities (the living_document flag);
    // - queue: it lands before the remount while the panel chunk is still
    //   loading, so it waits in the lazy panel's queue when the page unmounts;
    // - state: it lands before the remount and is applied (panel open, drawn),
    //   then the page unmounts with the panel's document session.
    // LD_FIRST_VISIT=listener;queue;state (default all), LD_REPEAT per variant.
    const variants = (process.env.LD_FIRST_VISIT || "listener;queue;state").split(";").map((v) => v.trim()).filter(Boolean);
    const repeat = Number(process.env.LD_REPEAT || 4);
    const chunkRe = new RegExp(process.env.LD_CHUNK_RE || "SessionViewerPanel|ChatDocumentStage");
    test.setTimeout(120_000 + variants.length * repeat * 60_000);
    const isHop = (url: string) => /^\/chat\/[^/?#]+/.test(new URL(url).pathname) && /[?&]_rsc=/.test(url);
    const isCaps = (url: string) => /\/api\/sessions\/capabilities/.test(url);
    const records: Array<Record<string, unknown>> = [];
    for (const variant of variants) {
      for (let i = 0; i < repeat; i += 1) {
        const context = await browser.newContext({
          viewport: { width: 1600, height: 1000 },
          baseURL: testInfo.project.use.baseURL,
        });
        context.setDefaultTimeout(15_000);
        const page = await context.newPage();
        const held: string[] = [];
        let sent = false;
        let releaseGoto!: () => void;
        const gotoSeen = new Promise<void>((resolve) => (releaseGoto = resolve));
        let releaseHop!: () => void;
        const hopDone = new Promise<void>((resolve) => (releaseHop = resolve));
        page.on("websocket", (ws) =>
          ws.on("framereceived", (frame) => {
            if (typeof frame.payload === "string" && frame.payload.includes('"reader_action"')) releaseGoto();
          }),
        );
        page.on("requestfinished", (req) => {
          if (isHop(req.url())) releaseHop();
        });
        const hold = async (label: string, until: Promise<unknown>, url: string) => {
          held.push(`${label} ${url.replace(/^https?:\/\/[^/]+/, "").slice(0, 120)}`);
          // Bounded: a hold that never releases is a harness error, reported by the assertions.
          await Promise.race([until, new Promise((r) => setTimeout(r, 20_000))]);
        };
        await page.route("**/*", async (route) => {
          const url = route.request().url();
          if (variant === "listener" && sent && isCaps(url)) {
            await hold("caps", gotoSeen.then(() => new Promise((r) => setTimeout(r, 300))), url);
          } else if (variant === "queue" && chunkRe.test(url)) {
            await hold("chunk", hopDone, url);
          } else if ((variant === "queue" || variant === "state") && isHop(url)) {
            await hold(
              "hop",
              gotoSeen.then(() =>
                variant === "state"
                  ? page
                      .waitForFunction(
                        () => document.querySelector(".dt-viewer-panel [data-reader-unit] :is(.dt-reader-flash, .dt-reader-flash-underline, .dt-reader-flash-outline)") !== null,
                        undefined,
                        { timeout: 8_000 },
                      )
                      .catch(() => undefined)
                  : new Promise((r) => setTimeout(r, 300)),
              ),
              url,
            );
          }
          await route.fallback().catch(() => undefined);
        });
        try {
          await page.goto("/chat");
          await expect(page.getByRole("textbox").last()).toBeVisible({ timeout: 120_000 });
          sent = true;
          const marker = variant === "listener" ? "reader-panel-slow" : "reader-panel";
          const turn = await runTurn(page, marker, { attach: PDF_A, turn: 1 });
          const recs = await measureTurn(page, turn, `first-visit-${variant}`, { firstTurn: true, counts: false, panel: true });
          const panel = recs[0]?.panel ?? null;
          records.push({ variant, run: i, marker, held, timings_ms: turn.timings_ms, targets: recs.length, panel });
          mergeReport("first_visit_forced", { records, partial: true });
          console.log(`[1c ${variant} ${i}] drawn=${panel?.drawn} visible=${panel?.visible} held=${JSON.stringify(held)}`);
          expect.soft(recs.length, `${variant} run ${i}: the turn emitted one panel target`).toBe(1);
          expect.soft(held.length, `${variant} run ${i}: the forcing request was held`).toBeGreaterThan(0);
          expect.soft(panel?.drawn, `${variant} run ${i}: panel target drawn (${panel?.evidence})`).toBe(true);
          expect.soft(panel?.visible, `${variant} run ${i}: panel target visible (${panel?.evidence})`).toBe(true);
        } finally {
          await context.close();
        }
      }
    }
    mergeReport("first_visit_forced", { records });
  });

  test("2. presentation changes on panel targets", async ({ page }) => {
    test.setTimeout(900_000);
    const steps: Array<Record<string, unknown>> = [];
    const records: TargetRecord[] = [];
    for (let s = 0; s < 2; s += 1) {
      await newChat(page);
      await runTurn(page, "reader-peek", { attach: PDF_A, turn: 1 });
      for (const [i, marker] of ["reader-panel", "reader-page3", "reader-panel", "reader-page3"].entries()) {
        const turn = await runTurn(page, marker, { turn: i + 2 });
        const recs = await measureTurn(page, turn, "presentation", { counts: true });
        records.push(...recs);
        const target = turn.actions.find((a) => a.is_target);
        if (!target) {
          steps.push({ session_id: turn.session_id, turn: i + 2, marker, invalid: "no target emitted" });
          continue;
        }
        const unit = target.locator;
        const panel = page.locator(".dt-viewer-panel");
        const step: Record<string, unknown> = {
          session_id: turn.session_id,
          turn: i + 2,
          marker,
          page: unit,
          target_id: target.target_id,
          base: recs[0]?.panel ?? null,
        };
        // side -> wide
        await panel.getByRole("button", { name: "Wide view", exact: true }).click({ timeout: 5_000 });
        step.to_wide = await judgePanel(page, unit);
        // wide -> side
        await panel.getByRole("button", { name: "Back to side panel", exact: true }).click({ timeout: 5_000 });
        step.back_to_side = await judgePanel(page, unit);
        // minimise
        await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 });
        await expect(panel).toHaveAttribute("data-open", "false", { timeout: 5_000 }).catch(() => undefined);
        const minimised = await judgePanel(page, unit);
        step.minimised = { ...minimised, hidden: !minimised.visible };
        // reopen from the chat header, without a new jump
        await page.getByRole("button", { name: "Activity", exact: true }).click({ timeout: 5_000 });
        await expect(panel).toHaveAttribute("data-open", "true", { timeout: 5_000 }).catch(() => undefined);
        step.reopened = await judgePanel(page, unit);
        steps.push(step);
        mergeReport("presentation", { records, steps, partial: true });
      }
    }
    const receipts = await attachReceipts(page, records);
    mergeReport("presentation", { records, steps, receipts });
  });

  test("3. heading card (owner decision 1) and a bare jump", async ({ page }) => {
    test.setTimeout(300_000);
    await newChat(page);
    const records: TargetRecord[] = [];
    const turns: Array<Record<string, unknown>> = [];
    for (const [i, marker] of ["reader-heading", "reader-bare", "reader-heading", "reader-heading"].entries()) {
      const turn = await runTurn(page, marker, { attach: i === 0 ? PDF_A : undefined, turn: i + 1 });
      turns.push({ marker, turn: i + 1, card: turn.card, actions: turn.actions });
      if (marker === "reader-bare") {
        // Not a target (no quote): recorded for the card only.
        const m = turn.card ? await measureSurface(page, "peek", 2, turn.card_index) : null;
        turns[turns.length - 1].bare_card = m
          ? { drawn: m.canvasPainted && !m.placeholder, spans: m.spans.length }
          : null;
        continue;
      }
      records.push(...(await measureTurn(page, turn, "heading", { counts: false })));
    }
    const receipts = await attachReceipts(page, records);
    mergeReport("heading", { turns, records, receipts });
  });

  test("4. S1: user scrolled the panel, then the agent points", async ({ page }) => {
    test.setTimeout(300_000);
    await openPanelSession(page);
    const followOff = await userScrollPanel(page, 2, -450);
    await settledMeasure(page, "panel", 2);
    const before = await panelState(page);
    const turn = await runTurn(page, "reader-page3", { turn: 3 });
    const emitted = turn.actions.some((a) => a.is_target && a.locator === 3);
    await settledMeasure(page, "panel", 3);
    const after = await watchPanel(page, 3_000, (s) => Math.abs((s.scrollTop ?? 0) - (before.scrollTop ?? 0)) > 24);
    const page3 = await judgePanel(page, 3);
    const preconditions = { follow_off_before: followOff && before.followOff, target_emitted: emitted, target_page_differs: true };
    const valid = Object.values(preconditions).every(Boolean);
    const moved = Math.abs((after.scrollTop ?? 0) - (before.scrollTop ?? 0)) > 24;
    mergeReport("S1", {
      preconditions,
      valid,
      violation: valid ? moved : "invalid",
      scroll_top_before: before.scrollTop,
      scroll_top_after: after.scrollTop,
      follow_after: after.followOff ? "off" : "on",
      indicator_found_on_page: after.indicator,
      target_page_visible_after: page3.visible,
      card: turn.card,
      evidence: page3.evidence,
    });
  });

  test("5. S2: user minimised, then the agent asks for the panel", async ({ page }) => {
    test.setTimeout(300_000);
    await openPanelSession(page);
    const panel = page.locator(".dt-viewer-panel");
    const result: Record<string, unknown> = {};
    for (const [key, marker] of [["goto_focused", "reader-page3"], ["present_focused", "reader-present-focused"]] as const) {
      if ((await panelState(page)).open) {
        await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 }).catch(() => undefined);
      }
      await expect(panel).toHaveAttribute("data-open", "false", { timeout: 5_000 }).catch(() => undefined);
      const before = await panelState(page);
      const turn = await runTurn(page, marker, { turn: key === "goto_focused" ? 3 : 4 });
      const emitted = turn.actions.some(
        (a) => a.presentation === "focused" || a.reader_action === "present",
      );
      const after = await watchPanel(page, 4_000, (s) => s.open);
      const preconditions = { minimised_before: !before.open, request_emitted: emitted };
      const valid = Object.values(preconditions).every(Boolean);
      result[key] = { preconditions, valid, violation: valid ? after.open : "invalid", reopened: after.open, card: turn.card };

    }
    mergeReport("S2", result);
  });

  test("6. S3: the agent points into another source while the user is not following", async ({ page }) => {
    test.setTimeout(300_000);
    const { panel } = await openPanelSession(page);
    const materialA = panel.actions.find((a) => a.is_target)?.material_id ?? "";
    const followOff = await userScrollPanel(page, 2, -450);
    await settledMeasure(page, "panel", 2);
    const before = await panelState(page);
    const turn = await runTurn(page, "reader-panel", { attach: PDF_B, turn: 3 });
    const target = turn.actions.find((a) => a.is_target);
    const after = await watchPanel(page, 3_000, (s) => !s.followOff || s.documentTab !== before.documentTab);
    const preconditions = {
      follow_off_before: followOff && before.followOff,
      target_emitted: Boolean(target),
      other_material: Boolean(target && materialA && target.material_id !== materialA),
    };
    const valid = Object.values(preconditions).every(Boolean);
    const followTurnedOn = !after.followOff;
    const viewSwitched = after.documentTab !== before.documentTab;
    mergeReport("S3", {
      preconditions,
      valid,
      violation: valid ? followTurnedOn || viewSwitched : "invalid",
      follow_turned_on: followTurnedOn,
      view_switched: viewSwitched,
      material_before: materialA,
      material_target: target?.material_id ?? null,
      document_tab_before: before.documentTab,
      document_tab_after: after.documentTab,
      card: turn.card,
    });
  });

  test("7. S4: an agent jump and the saved reading position", async ({ page }) => {
    test.setTimeout(300_000);
    const t0 = Date.now();
    const puts: Array<{ at_ms: number; at: number; body: unknown }> = [];
    page.on("request", (r) => {
      if (r.method() === "PUT" && /\/api\/reading\/materials\/[^/]+\/position/.test(r.url())) {
        let body: unknown = r.postData();
        try {
          body = JSON.parse(String(body));
        } catch {
          /* keep the raw text */
        }
        puts.push({ at_ms: Date.now() - t0, at: Date.now(), body });
      }
    });
    const quiet = async () => {
      // No position write for 1.5 s, counted from now or the last write,
      // whichever is later (the reader debounces its save by 0.4 s).
      const start = Date.now();
      const deadline = start + 8_000;
      while (Date.now() < deadline) {
        const last = Math.max(start, puts.at(-1)?.at ?? 0);
        if (Date.now() - last > 1_500) return;
        await page.waitForTimeout(200);
      }
    };
    const position = async (id: string) => {
      const res = await page.request.get(`${API}/api/reading/materials/${id}/position`);
      return { status: res.status(), body: res.ok() ? ((await res.json()) as Record<string, unknown>) : null };
    };
    // Opened by hand (not openPanelSession) to read the position between the turns.
    await newChat(page);
    const first = await runTurn(page, "reader-peek", { attach: PDF_A, turn: 1 });
    const material = first.actions.find((a) => a.is_target)?.material_id ?? "";
    const result: Record<string, unknown> = { material_id: material };
    await quiet();
    const beforeOpen = await position(material);
    const fromOpen = puts.length;
    await runTurn(page, "reader-panel", { turn: 2 });
    await settledMeasure(page, "panel", 2);
    await page.waitForTimeout(2_000); // the same bounded window as below
    const afterOpen = await position(material);
    // Recorded, not a scenario: an agent-opened panel, no user input yet.
    result.agent_open = {
      position_writes: puts.slice(fromOpen).length,
      writes: puts.slice(fromOpen).map(({ at_ms, body }) => ({ at_ms, body })),
      position_before: beforeOpen,
      position_after: afterOpen,
    };

    const jump = async (marker: string, turnNo: number, unit: number) => {
      await quiet();
      const before = await position(material);
      const from = puts.length;
      const turn = await runTurn(page, marker, { turn: turnNo });
      const emitted = turn.actions.some((a) => a.is_target && a.material_id === material);
      await settledMeasure(page, "panel", unit);
      await page.waitForTimeout(2_000); // bounded window: a debounced save would land by now
      const after = await position(material);
      const writes = puts.slice(from);
      // Not updated_at: with nothing stored the route answers a default stamped "now".
      const saved = (p: { body: Record<string, unknown> | null }) =>
        JSON.stringify(p.body ? [p.body.locator, p.body.percentage, p.body.source_anchor] : null);
      const changed = saved(before) !== saved(after);
      const valid = Boolean(material) && emitted;
      return {
        preconditions: { target_emitted: emitted },
        valid,
        violation: valid ? writes.length > 0 || changed : "invalid",
        agent_page: unit,
        position_writes_after_jump: writes.length,
        writes_after_jump: writes.map(({ at_ms, body }) => ({ at_ms, body })),
        position_before: before,
        position_after: after,
      };
    };
    // a. a clean agent jump while following
    result.clean = await jump("reader-page3", 3, 3);
    // b. after the user scrolled (to page 1: their own save is allowed) and
    // handed the view back (Follow); the agent then jumps to page 2, so the
    // stored locator says who wrote it (1 user, 2 agent, 3 the Follow re-reveal).
    const fromUser = puts.length;
    const scrolled = await userScrollPanel(page, 3, -2_500);
    const userSaved = await expect
      .poll(() => puts.length > fromUser, { timeout: 3_000 })
      .toBe(true)
      .then(() => true)
      .catch(() => false);
    await quiet();
    const userWrites = puts.slice(fromUser).map(({ at_ms, body }) => ({ at_ms, body }));
    const fromFollow = puts.length;
    await page.locator(".dt-viewer-panel").getByRole("button", { name: "Follow", exact: true }).click({ timeout: 5_000 }).catch(() => undefined);
    await quiet();
    const followWrites = puts.slice(fromFollow).map(({ at_ms, body }) => ({ at_ms, body }));
    const b = await jump("reader-panel", 4, 2);
    result.after_user_scroll = {
      ...b,
      preconditions: { ...b.preconditions, user_scrolled_first: scrolled },
      user_scroll_writes: userWrites,
      user_save_arrived_before_jump: userSaved,
      follow_click_writes: followWrites,
    };
    mergeReport("S4", result);
  });

  test("8. aggregate (and LD_HARNESS_ASSERT)", async () => {
    const report = readReport();
    const explicit = (report.explicit ?? {}) as { records?: TargetRecord[] };
    const firstTurnCase = (report.first_turn ?? {}) as { immediate?: TargetRecord[]; delayed_4s?: TargetRecord[] };
    const presentation = (report.presentation ?? {}) as { records?: TargetRecord[]; steps?: Array<Record<string, SurfaceRecord | unknown>> };
    const heading = (report.heading ?? {}) as { records?: TargetRecord[] };
    const forced = ((report.first_visit_forced ?? {}) as { records?: Array<{ variant: string; panel: SurfaceRecord | null }> }).records ?? [];
    const all = [...(explicit.records ?? []), ...(presentation.records ?? [])];
    const counted = all.filter((r) => r.counts);
    const rate = (rows: Array<SurfaceRecord | null>) => {
      const present = rows.filter((x): x is SurfaceRecord => Boolean(x));
      return {
        targets: present.length,
        drawn: present.filter((x) => x.drawn).length,
        visible: present.filter((x) => x.visible).length,
      };
    };
    const firstTurn = (explicit.records ?? []).filter((r) => r.first_turn);
    const steps = (presentation.steps ?? []).filter((s) => !s.invalid);
    const step = (key: string) => rate(steps.map((s) => (s[key] as SurfaceRecord | undefined) ?? null));
    const violation = (v: unknown) => (v === true ? 1 : v === false ? 0 : v === undefined ? "not_run" : "invalid");
    const s2 = (report.S2 ?? {}) as Record<string, { violation?: unknown }>;
    const s4 = (report.S4 ?? {}) as Record<string, { violation?: unknown }>;
    const surfacesWithReceipt = [...all, ...(heading.records ?? []), ...(firstTurnCase.immediate ?? []), ...(firstTurnCase.delayed_4s ?? [])].flatMap((r) => [r.peek, r.panel]).filter(
      (s): s is SurfaceRecord => Boolean(s),
    );
    const agreement = surfacesWithReceipt.filter((s) => s.agreement !== undefined);
    const aggregate = {
      peek: rate(counted.map((r) => r.peek)),
      panel: rate(counted.map((r) => r.panel)),
      panel_focused: rate(counted.filter((r) => r.presentation === "focused").map((r) => r.panel)),
      panel_wide: rate(counted.filter((r) => r.presentation === "workspace").map((r) => r.panel)),
      peek_of_peek_requests: rate(counted.filter((r) => r.presentation === "peek").map((r) => r.peek)),
      // Racy by measurement: excluded from the deterministic counts above.
      first_turn_panel_warm_page: rate(firstTurn.map((r) => r.panel)),
      first_visit_panel_immediate: rate((firstTurnCase.immediate ?? []).map((r) => r.panel)),
      first_visit_panel_delayed_4s: rate((firstTurnCase.delayed_4s ?? []).map((r) => r.panel)),
      // Criterion 0: the remount orderings forced (deterministic; must be N of N).
      first_visit_forced: Object.fromEntries(
        ["listener", "queue", "state"].map((v) => [v, rate(forced.filter((r) => r.variant === v).map((r) => r.panel))]),
      ),
      presentation_changes: {
        base: step("base"),
        to_wide: step("to_wide"),
        back_to_side: step("back_to_side"),
        minimised: { ...step("minimised"), note: "visible here is expected false (hidden)" },
        reopened: step("reopened"),
      },
      heading_peek: rate((heading.records ?? []).map((r) => r.peek)),
      // Harness health: a turn that emitted no target is not in any rate.
      explicit_turns_without_target: ((report.explicit as { turns?: Array<{ targets: number }> } | undefined)?.turns ?? []).filter(
        (t) => t.targets === 0,
      ).length,
      violations: {
        S1: violation((report.S1 as { violation?: unknown } | undefined)?.violation),
        S2_goto_focused: violation(s2.goto_focused?.violation),
        S2_present_focused: violation(s2.present_focused?.violation),
        S3: violation((report.S3 as { violation?: unknown } | undefined)?.violation),
        S4_clean: violation(s4.clean?.violation),
        S4_after_user_scroll: violation(s4.after_user_scroll?.violation),
      },
      receipts: agreement.length
        ? {
            surfaces: surfacesWithReceipt.length,
            recorded: agreement.filter((s) => s.agreement !== null).length,
            agree: agreement.filter((s) => s.agreement === true).length,
          }
        : "unavailable",
      page_errors: errors.slice(0, 20),
    };
    report.aggregate = aggregate;
    report.finished_at = new Date().toISOString();
    writeReport(report);
    console.log(`[living-document] report: ${REPORT_PATH}\n${JSON.stringify(aggregate, null, 2)}`);

    if (!ASSERT) return;
    const full = (r: { targets: number; drawn: number; visible: number }, key: "drawn" | "visible") =>
      r.targets >= 8 && r[key] === r.targets;
    expect.soft(full(aggregate.peek, "drawn"), "criterion 3: drawn N of N on the peek, N >= 8").toBe(true);
    expect.soft(full(aggregate.panel, "drawn"), "criterion 3: drawn N of N on the panel, N >= 8").toBe(true);
    for (const key of ["to_wide", "back_to_side", "reopened"] as const) {
      expect.soft(full(aggregate.presentation_changes[key], "visible"), `criterion 4: visible after ${key}`).toBe(true);
    }
    expect.soft(forced.length >= 10 && forced.every((r) => r.panel?.visible), "criterion 0: forced first-visit orderings N of N, N >= 10").toBe(true);
    for (const [key, v] of Object.entries(aggregate.violations)) {
      expect.soft(v, `criterion 5: no control violation in ${key}`).toBe(0);
    }
    expect.soft(aggregate.receipts, "criteria 1-2: receipts recorded").not.toBe("unavailable");
    if (typeof aggregate.receipts === "object") {
      expect.soft(aggregate.receipts.recorded, "criterion 1: receipts for every (target, surface)").toBe(aggregate.receipts.surfaces);
      expect.soft(aggregate.receipts.agree, "criterion 2: receipts agree with the DOM").toBe(aggregate.receipts.surfaces);
    }
  });
});
