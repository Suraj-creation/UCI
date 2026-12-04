import path from "node:path";

import { expect, test, type Locator, type Page } from "@playwright/test";

import {
  classify,
  DOM_STATES,
  Ledger,
  PAINT_BOUND_MS,
  reconcile,
  STATE_DEFINITIONS,
  summarisePosts,
  tally,
  type DomLogEntry,
  type DomState,
  type PairResult,
  type Post,
  type ReceiptRow,
  fetchReceipts,
  installDomLog,
  readDomLog,
} from "./fixtures/living-document-agreement";
import {
  judge,
  measureSurface,
  mergeReport,
  readReport,
  REPORT_PATH,
  settledMeasure,
  writeReport,
  type Surface,
  type SurfaceResult,
} from "./fixtures/living-document-measure";

/**
 * Living document, milestone 2: the measuring stick
 * (spec/egm/living_document_visible_control_milestone.md).
 *
 * Drives the real chat against the real backend with the scripted reader model
 * (`[[e2e:reader-*]]`, deeptutor/testing/turn_fixture.py) and measures, per
 * target and surface, whether the highlight was drawn and visible, after
 * presentation changes, and the four user-control scenarios. Every judgment is
 * also kept per (session, turn, target, surface) and compared with the draw
 * receipts the server stores (criteria 1-2; fixtures/living-document-agreement.ts).
 * Writes test-results/living-document-receipts.json.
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
/** 32 pages (turn_fixture LONG_*): a target on page 25, a sentence across pages 27-28, a tall paragraph on page 30. */
const PDF_LONG = path.join(PDF_DIR, "memory_textbook_long.pdf");
const ASSERT = process.env.LD_HARNESS_ASSERT === "1";
const PROMPT = "Show me where this is defined in the document.";
/** The PDF bytes the reader fetches (peek and panel): aborted for the `failed` case. */
const BYTES_RE = /\/api\/reading\/materials\/[^/]+\/(raw|render)(\?|$)/;
/** The fixture's receipt-line answers (turn_fixture._RECEIPT_SEEN / _RECEIPT_UNSEEN). */
const LINE_SEEN = "The fixture saw a receipt line.";
const LINE_UNSEEN = "The fixture saw no receipt line.";
/** The fixture PDF's page-2 sentence (scripts/make_living_document_fixture.py). */
const EPISODIC =
  "Episodic memory is the memory of personally experienced events, tied to a particular time and place.";

/** What each scripted marker asks for (mirrors turn_fixture.READER_SCRIPTS). */
const SCRIPTS: Record<string, { page: number; presentation: string; final: string }> = {
  "reader-peek": { page: 2, presentation: "peek", final: "I marked it on page 2." },
  "reader-peek-slow": { page: 2, presentation: "peek", final: "I marked it on page 2." },
  "reader-panel": { page: 2, presentation: "focused", final: "I marked it on page 2." },
  "reader-panel-slow": { page: 2, presentation: "focused", final: "I marked it on page 2." },
  "reader-wide": { page: 2, presentation: "workspace", final: "I marked it on page 2." },
  "reader-page3": { page: 3, presentation: "focused", final: "I marked it on page 3." },
  "reader-wide3": { page: 3, presentation: "workspace", final: "I marked it on page 3." },
  "reader-page3-peek": { page: 3, presentation: "peek", final: "I marked it on page 3." },
  "reader-heading": { page: 2, presentation: "peek", final: "I marked the heading on page 2." },
  "reader-bare": { page: 2, presentation: "peek", final: "Page 2 is about episodic memory." },
  "reader-present-focused": { page: 0, presentation: "focused", final: "I opened the document beside the chat." },
  "reader-paragraph": { page: 2, presentation: "peek", final: "I marked the paragraph on page 2." },
  "reader-deep": { page: 25, presentation: "focused", final: "I marked it on page 25." },
  "reader-cross-page": { page: 27, presentation: "peek", final: "I marked the sentence across pages 27 and 28." },
  "reader-tall": { page: 30, presentation: "peek", final: "I marked the tall paragraph on page 30." },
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

type PanelSnapshot = Awaited<ReturnType<typeof panelState>>;

type Turn = {
  marker: string;
  session_id: string;
  turn: number;
  card_index: number;
  card: boolean;
  actions: Target[];
  timings_ms: Record<string, number>;
  /** The panel as the turn found it (decides whether a target reached the panel or was held). */
  panel_before: PanelSnapshot;
  /** When the final text showed (epoch ms): the target's arrival, for the paint bound. */
  ended_at: number;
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
  /** The harness's own state for this judgment (fixtures/living-document-agreement.ts). */
  state: DomState | null;
  state_why: string;
  painted: boolean;
  on_arrival?: { visible: boolean; evidence: string; below_fold: boolean };
  spans: SurfaceResult["measure"]["spans"];
};

type PanelRoute = "none" | "current" | "held";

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
  /** The panel, for a target that asked for it (focused/workspace): the baseline's panel counts. */
  panel: SurfaceRecord | null;
  /** The panel, for a peek target an open panel followed (receipts only, not in the baseline counts). */
  panel_followed: SurfaceRecord | null;
  panel_route: PanelRoute;
};

const ledger = new Ledger();
/** The DOM log captured per disagreeing pair (see Tracker.reconcile). */
const domLogs = new Map<string, DomLogEntry[]>();

// -- page helpers --------------------------------------------------------------

/**
 * The chat composer (a textarea outside the document panel). Not "the last
 * textbox": an open panel's Activity landing autofocuses its own URL input,
 * and a message typed there opens a web tab instead of sending.
 */
function composerOf(page: Page) {
  return page.locator("textarea:not(.dt-viewer-panel textarea)").last();
}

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
  await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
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
  const composer = composerOf(page);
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
      // The Follow pill, or the held-target chip it becomes (slice B).
      followOff: Boolean(panel?.querySelector("[data-follow-pill]")),
      documentTab: tab?.getAttribute("aria-label") ?? null,
      indicator: panel ? /found on p/i.test(panel.textContent || "") : false,
      chip: (() => {
        const pill = panel?.querySelector<HTMLElement>("[data-follow-pill][data-held-count]");
        return pill
          ? { page: pill.dataset.heldPage ?? "", count: Number(pill.dataset.heldCount), text: (pill.textContent || "").trim() }
          : null;
      })(),
      // The reader header's position ("Page 2 / 3"): the PDF page on screen.
      readerPage: (() => {
        // The indicator's own span (header text runs the title into it with no space).
        const indicator = panel?.querySelector("header span.tabular-nums")?.textContent || "";
        const match = /Page (\d+) \/ \d+/.exec(indicator);
        return match ? Number(match[1]) : null;
      })(),
      // A document stage is mounted (open, minimised or behind another tab).
      hasDocument: Boolean(
        panel &&
          (panel.querySelector("[data-reader-unit], .dt-reader-scroll") ||
            /could not be opened/i.test(panel.textContent || "")),
      ),
    };
  });
}

/**
 * One scripted turn: send, follow the card and the panel until they settle
 * (recording when each signal first appeared), then read the turn's events
 * from the store (they are flushed after the stream, so this polls).
 * `afterSend` runs once the message shows (user input during the turn).
 */
async function runTurn(
  page: Page,
  marker: string,
  opts: { attach?: string; turn: number; afterSend?: () => Promise<void> },
): Promise<Turn> {
  const script = SCRIPTS[marker];
  const sidBefore = sessionIdOf(page);
  const assistantsBefore = sidBefore ? (await storedAssistants(page, sidBefore)).length : 0;
  const cardsBefore = await cardCount(page);
  const panelBefore = await panelState(page);
  if (opts.attach) await attach(page, opts.attach);
  const finalBefore = await page.getByText(script.final, { exact: true }).count();
  const t0 = Date.now();
  const attempts = await send(page, `[[e2e:${marker}]] ${PROMPT}`);
  const timings: Record<string, number> = { send_attempts: attempts };
  const mark = (key: string) => {
    if (timings[key] === undefined) timings[key] = Date.now() - t0;
  };
  if (opts.afterSend) {
    await opts.afterSend();
    mark("after_send_done");
  }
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
    panel_before: panelBefore,
    ended_at: t0 + (timings.final_text ?? Date.now() - t0),
  };
}

/**
 * A text-only scripted turn (`[[e2e:direct]]`, `[[e2e:receipt-line]]`): send,
 * then read the answer the server stored for it (and wait until it shows).
 */
async function textTurn(page: Page, marker: string, text: string): Promise<{ content: string; shown: boolean }> {
  const sidBefore = sessionIdOf(page);
  const before = sidBefore ? (await storedAssistants(page, sidBefore)).length : 0;
  await send(page, `[[e2e:${marker}]] ${text}`);
  await expect(page).toHaveURL(/\/chat\/[^/?#]+/, { timeout: 30_000 });
  const sid = sessionIdOf(page)!;
  let content = "";
  await expect
    .poll(
      async () => {
        const assistants = await storedAssistants(page, sid);
        content = assistants.length > before ? String(assistants.at(-1)?.content ?? "") : "";
        return content.trim().length > 0;
      },
      { timeout: 30_000, message: `stored answer for ${marker}` },
    )
    .toBe(true)
    .catch(() => undefined);
  const answer = content.trim();
  const shown = answer
    ? await expect(page.getByText(answer, { exact: true }).last())
        .toBeVisible({ timeout: 15_000 })
        .then(() => true)
        .catch(() => false)
    : false;
  return { content: answer, shown };
}

// -- judging one (target, surface) ------------------------------------------------

/**
 * Judge one target on one surface. A page that has not painted is waited for
 * until the paint bound has passed since the target arrived (the client
 * presumes a paint after its own 2.5 s fallback), so "failed" is never
 * judged early.
 */
async function judgeTarget(
  page: Page,
  surface: Surface,
  unit: number,
  cardIndex: number,
  targetId: string,
  ctx: { arrivedAt: number; held?: boolean },
): Promise<{ result: SurfaceResult; state: DomState | null; why: string }> {
  let result = await judge(page, surface, unit, cardIndex, targetId);
  let c = classify(surface, result, ctx);
  const painted = (m: SurfaceResult["measure"]) => m.canvasPainted && !m.placeholder;
  const deadline = ctx.arrivedAt + PAINT_BOUND_MS;
  if (c.state === null && !painted(result.measure) && Date.now() < deadline) {
    // Poll for the paint until the bound has passed (the bound itself is the
    // definition of "never painted"), then judge again.
    while (Date.now() < deadline) {
      if (painted(await measureSurface(page, surface, unit, cardIndex, targetId))) break;
      await page.waitForTimeout(Math.max(1, Math.min(250, deadline - Date.now())));
    }
    result = await judge(page, surface, unit, cardIndex, targetId);
    c = classify(surface, result, ctx);
  }
  return { result, ...c };
}

function surfaceRecord(judged: { result: SurfaceResult; state: DomState | null; why: string }): SurfaceRecord {
  const { result } = judged;
  return {
    drawn: result.drawn,
    visible: result.visible,
    geometry_visible: result.geometryVisible,
    visible_fraction: Number(result.measure.visibleFraction.toFixed(3)),
    pixel: result.pixel,
    settled: result.settled,
    follow: result.measure.followPill === null ? null : result.measure.followPill ? "off" : "on",
    evidence: result.evidence,
    state: judged.state,
    state_why: judged.why,
    painted: result.measure.canvasPainted && !result.measure.placeholder,
    spans: result.measure.spans,
  };
}

/**
 * The peek, judged when the card first enters view (scrolled to by script,
 * never by wheel). `inPlace`: judged where it is, never scrolled to.
 */
async function judgePeek(
  page: Page,
  cardIndex: number,
  target: { locator: number; target_id: string },
  arrivedAt: number,
  inPlace = false,
): Promise<SurfaceRecord> {
  const first = await judgeTarget(page, "peek", target.locator, cardIndex, target.target_id, { arrivedAt });
  const card = first.result.measure.cardRect;
  const inView = card ? card.y < first.result.measure.viewport.h && card.y + card.h > 0 : false;
  if (!card || inView) return surfaceRecord(first);
  if (inPlace) {
    return { ...surfaceRecord(first), on_arrival: { visible: first.result.visible, evidence: first.result.evidence, below_fold: true } };
  }
  await page.evaluate((idx) => {
    const cards = Array.from(document.querySelectorAll("figure")).filter((f) =>
      Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
    );
    cards[idx]?.scrollIntoView({ block: "center" });
  }, cardIndex);
  const entered = await judgeTarget(page, "peek", target.locator, cardIndex, target.target_id, { arrivedAt });
  return {
    ...surfaceRecord(entered),
    on_arrival: { visible: first.result.visible, evidence: first.result.evidence, below_fold: true },
  };
}

async function judgePanel(
  page: Page,
  target: { unit: number; target_id: string; arrivedAt: number },
  held = false,
): Promise<SurfaceRecord> {
  return surfaceRecord(
    await judgeTarget(page, "panel", target.unit, -1, target.target_id, { arrivedAt: target.arrivedAt, held }),
  );
}

// -- the receipts tracker ------------------------------------------------------------

type PanelTarget = { turn_id: string; target_id: string; unit: number; arrivedAt: number };

const isPanelPresentation = (p: string | null) => p === "focused" || p === "workspace";

/** Write one case's pair results into the report as they are now. */
function saveAgreement(caseName: string): void {
  const report = readReport();
  const agreement = (report.agreement ?? {}) as Record<string, PairResult[]>;
  agreement[caseName] = ledger.resultsFor(caseName);
  report.agreement = agreement;
  const posts = (report.receipt_posts ?? {}) as Record<string, Post[]>;
  posts[caseName] = ledger.postsFor(caseName);
  report.receipt_posts = posts;
  writeReport(report);
}

/**
 * What the panel holds, per session: the target it shows (`current`) and the
 * one it keeps back while the user is not following (`held`). A target reaches
 * the panel when it asks for a panel presentation, or when a document tab is
 * already open (an open panel follows a peek goto too). It is held when the
 * Follow pill was shown before the turn and the view did not move after it.
 * Every judgment goes to the ledger, and each step ends by reconciling the
 * session with the server (polled), before the next step can start.
 */
class Tracker {
  current: PanelTarget | null = null;
  held: PanelTarget | null = null;
  sid: string | null = null;

  constructor(readonly caseName: string) {}

  private log(surface: Surface, t: PanelTarget, rec: SurfaceRecord, label: string, newLife = false): string {
    const key = { session_id: this.sid!, turn_id: t.turn_id, target_id: t.target_id, surface };
    ledger.observe(
      this.caseName,
      key,
      t.unit,
      {
        label,
        state: rec.state,
        why: rec.state_why,
        painted: rec.painted,
        visible_fraction: rec.visible_fraction,
        tint: rec.pixel?.tint ?? null,
        evidence: rec.evidence,
      },
      newLife,
    );
    return ledger.keyFor(key);
  }

  async route(page: Page, turn: Turn, requested: boolean): Promise<PanelRoute> {
    const before = turn.panel_before;
    if (!requested && !before.hasDocument) return "none";
    if (before.hasDocument && before.followOff) {
      const after = await panelState(page);
      const moved =
        Math.abs((after.scrollTop ?? 0) - (before.scrollTop ?? 0)) > 24 || after.documentTab !== before.documentTab;
      if (after.followOff && !moved) return "held";
    }
    return "current";
  }

  /** Log the turn's judgments, re-judge what the panel still holds, reconcile. */
  async afterTurn(page: Page, turn: Turn, records: TargetRecord[]): Promise<void> {
    this.sid = turn.session_id;
    const touched = new Set<string>();
    for (const rec of records) {
      const t: PanelTarget = { turn_id: rec.turn_id, target_id: rec.target_id, unit: rec.page, arrivedAt: turn.ended_at };
      if (turn.card && rec.peek) {
        touched.add(this.log("peek", t, rec.peek, `turn ${turn.turn} ${turn.marker} (card ${turn.card_index})`));
      }
      const panel = rec.panel ?? rec.panel_followed;
      if (!panel) continue;
      if (rec.panel_route === "current") {
        this.current = t;
        this.held = null;
      } else if (rec.panel_route === "held") {
        this.held = t;
      }
      touched.add(this.log("panel", t, panel, `turn ${turn.turn} ${turn.marker} (${rec.panel_route})`));
    }
    const routed = (r: PanelRoute) => records.some((rec) => rec.panel_route === r);
    if (this.current && !routed("current")) {
      touched.add(this.log("panel", this.current, await judgePanel(page, this.current), `turn ${turn.turn}: still shown`));
    }
    if (this.held && !routed("held")) {
      touched.add(this.log("panel", this.held, await judgePanel(page, this.held, true), `turn ${turn.turn}: still held`));
    }
    await this.reconcile(page, `after turn ${turn.turn} ${turn.marker}`, touched);
  }

  /**
   * After a reload: the page life that showed the panel's target ended. The
   * cards are rendered again from the stored events: re-judge each turn's
   * card (`cards`: the card index and its target), and keep the panel's
   * target only if the reloaded panel shows a document again.
   */
  async reloaded(page: Page, cards: Array<{ index: number; target: Target }>, reloadedAt: number): Promise<SurfaceRecord[]> {
    const touched = new Set<string>();
    const out: SurfaceRecord[] = [];
    for (const { index, target } of cards) {
      const rec = await judgePeek(page, index, target, reloadedAt);
      out.push(rec);
      const t: PanelTarget = { turn_id: target.turn_id, target_id: target.target_id, unit: target.locator, arrivedAt: reloadedAt };
      touched.add(this.log("peek", t, rec, `after reload (card ${index})`, true));
    }
    if (!(await panelState(page)).hasDocument) {
      this.current = null;
      this.held = null;
    } else if (this.current) {
      this.current = { ...this.current, arrivedAt: reloadedAt };
      touched.add(this.log("panel", this.current, await judgePanel(page, this.current), "after reload", true));
    }
    await this.reconcile(page, "after reload", touched);
    return out;
  }

  /** The user pressed Show on the chip: the held target is now the one shown. */
  shown(): void {
    if (this.held) this.current = this.held;
    this.held = null;
  }

  /** The user closed the document tab: the panel no longer holds or reports a target. */
  closed(): void {
    this.current = null;
    this.held = null;
  }

  /** After a user action: re-judge what the panel holds and reconcile. Returns the current target's judgment. */
  async checkpoint(page: Page, label: string): Promise<SurfaceRecord | null> {
    const touched = new Set<string>();
    let rec: SurfaceRecord | null = null;
    if (this.current) {
      rec = await judgePanel(page, this.current);
      touched.add(this.log("panel", this.current, rec, label));
    }
    if (this.held) touched.add(this.log("panel", this.held, await judgePanel(page, this.held, true), label));
    if (this.sid) await this.reconcile(page, label, touched);
    return rec;
  }

  async reconcile(page: Page, label: string, touched?: Set<string>): Promise<PairResult[]> {
    if (!this.sid) return [];
    const results = await reconcile(page, API, ledger, this.sid, label, touched);
    // A disagreement carries what the DOM did to that target, from the page's
    // own log, captured the first time it disagrees (from 5 s before the
    // pair's first judgment), so later reconciles do not push it out.
    for (const r of results) {
      if (r.agree || !r.evidence) continue;
      const key = JSON.stringify([r.session_id, r.turn_id, r.target_id, r.surface]);
      if (!domLogs.has(key)) {
        const from = Math.min(...r.evidence.observations.map((o) => o.at), Date.now()) - 5_000;
        const entries = await readDomLog(page, r.target_id);
        domLogs.set(
          key,
          entries.filter((e) => e.at >= from && (e.target === r.target_id || e.kind === "card-width")).slice(0, 200),
        );
      }
      r.evidence.dom_log = domLogs.get(key);
    }
    saveAgreement(this.caseName);
    return results;
  }

  /** One scripted turn, measured on every surface it reached. */
  async run(
    page: Page,
    marker: string,
    opts: { attach?: string; turn: number; afterSend?: () => Promise<void> },
    measure: { firstTurn?: boolean; counts?: boolean; panel?: boolean; peekInPlace?: boolean } = {},
  ): Promise<{ turn: Turn; records: TargetRecord[] }> {
    const turn = await runTurn(page, marker, opts);
    const records = await measureTurn(page, turn, this.caseName, measure, this);
    return { turn, records };
  }
}

/** Measure every target a turn emitted, on every surface it reached. */
async function measureTurn(
  page: Page,
  turn: Turn,
  caseName: string,
  opts: { firstTurn?: boolean; counts?: boolean; panel?: boolean; peekInPlace?: boolean } = {},
  tracker?: Tracker,
): Promise<TargetRecord[]> {
  const records: TargetRecord[] = [];
  const targets = turn.actions.filter((a) => a.is_target);
  for (const target of targets) {
    const requested = opts.panel ?? isPanelPresentation(target.presentation);
    const peek = turn.card ? await judgePeek(page, turn.card_index, target, turn.ended_at, opts.peekInPlace) : null;
    const route: PanelRoute = tracker ? await tracker.route(page, turn, requested) : requested ? "current" : "none";
    const panel =
      route === "none"
        ? null
        : await judgePanel(page, { unit: target.locator, target_id: target.target_id, arrivedAt: turn.ended_at }, route === "held");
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
        state: null,
        state_why: "no card",
        painted: false,
        spans: [],
      },
      panel: requested ? panel : null,
      panel_followed: requested ? null : panel,
      panel_route: route,
    });
  }
  if (tracker) await tracker.afterTurn(page, turn, records);
  return records;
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

/** The pill or the chip (`data-follow-pill`): Follow / Show. */
function followPill(page: Page) {
  return page.locator(".dt-viewer-panel [data-follow-pill]");
}

/**
 * The user hands the view back (the plain Follow pill, nothing held): a
 * minimise turns follow off since slice B, and the reopen does not restore it.
 */
async function handBack(page: Page): Promise<boolean> {
  const pill = followPill(page);
  if (!(await pill.count())) return false;
  await pill.click({ timeout: 5_000 });
  return expect(pill)
    .toHaveCount(0, { timeout: 5_000 })
    .then(() => true)
    .catch(() => false);
}

/** The user wheels the panel to its top (page 1), then the scroll settles. */
async function userScrollPanelTop(page: Page, unit: number): Promise<number | null> {
  const m = await measureSurface(page, "panel", unit);
  const box = m.scroller?.rect;
  if (!box) return null;
  await page.mouse.move(box.x + box.w / 2, box.y + box.h / 2);
  for (let i = 0; i < 4; i += 1) {
    await page.mouse.wheel(0, -2_500);
    const top = await expect
      .poll(async () => (await panelState(page)).scrollTop ?? -1, { timeout: 1_500 })
      .toBeLessThanOrEqual(4)
      .then(() => true)
      .catch(() => false);
    if (top) break;
  }
  await settledMeasure(page, "panel", unit);
  return (await panelState(page)).scrollTop;
}

/**
 * The user wheels the panel until the target's spans are wholly outside the
 * reader's box (decisive, not a borderline share), then the scroll settles.
 */
async function userScrollTargetOut(page: Page, target: PanelTarget) {
  const m0 = await measureSurface(page, "panel", target.unit, -1, target.target_id);
  const box = m0.scroller?.rect;
  if (!box) return { out: false, steps: 0, scroll_top: null as number | null, spans: m0.spans.length };
  await page.mouse.move(box.x + box.w / 2, box.y + box.h / 2);
  let steps = 0;
  for (; steps < 10; steps += 1) {
    const m = await measureSurface(page, "panel", target.unit, -1, target.target_id);
    if (m.spans.length && m.visibleFraction === 0) break;
    const before = m.scroller?.scrollTop ?? 0;
    await page.mouse.wheel(0, 400);
    await expect
      .poll(async () => (await measureSurface(page, "panel", target.unit, -1, target.target_id)).scroller?.scrollTop ?? 0, {
        timeout: 1_500,
      })
      .not.toBe(before)
      .catch(() => undefined);
  }
  const { measure } = await settledMeasure(page, "panel", target.unit, -1, 8_000, target.target_id);
  return {
    out: measure.spans.length > 0 && measure.visibleFraction === 0,
    steps,
    scroll_top: measure.scroller?.scrollTop ?? null,
    spans: measure.spans.length,
    follow_off: measure.followPill === true,
  };
}

/**
 * Watch the panel for a bounded window after a turn: an absence (no reopen,
 * no move) can only be observed over time. Returns early on a change.
 */
async function watchPanel(
  page: Page,
  windowMs: number,
  changed: (s: PanelSnapshot) => boolean,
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
async function openPanelSession(page: Page, tracker: Tracker): Promise<{ first: Turn; panel: Turn }> {
  await newChat(page);
  const { turn: first } = await tracker.run(page, "reader-peek", { attach: PDF_A, turn: 1 });
  const { turn: panel } = await tracker.run(page, "reader-panel", { turn: 2 });
  await settledMeasure(page, "panel", 2);
  return { first, panel };
}

/** Poll the server until (turn, target) has a row on each surface in `want` with that state. */
async function waitForRows(page: Page, sid: string, turnId: string, targetId: string, want: Record<string, string>) {
  let rows: ReceiptRow[] = [];
  const ok = await expect
    .poll(
      async () => {
        rows = (await fetchReceipts(page, API, sid)).rows ?? [];
        return Object.entries(want).every(([surface, state]) =>
          rows.some((r) => r.turn_id === turnId && r.target_id === targetId && r.surface === surface && r.state === state),
        );
      },
      { timeout: 30_000, intervals: [250, 500, 1_000] },
    )
    .toBe(true)
    .then(() => true)
    .catch(() => false);
  return { ok, rows: rows.filter((r) => r.target_id === targetId) };
}

/**
 * Select the page-2 sentence on the panel's text layer the way a user would
 * leave it (a Range over the text-layer spans), then the mouseup the reader
 * listens to. Whitespace is ignored when locating the sentence, so line
 * breaks between spans do not matter; never a triple-click (it selects a
 * watermark).
 */
async function selectSentence(page: Page, unit: number, sentence: string) {
  return page.evaluate(
    ({ unit, sentence }) => {
      const panel = document.querySelector(".dt-viewer-panel");
      const pageEl = panel?.querySelector<HTMLElement>(`.dt-reader-scroll [data-reader-unit="${unit}"]`);
      const layer = pageEl?.querySelector<HTMLElement>(".textLayer");
      if (!layer) return { ok: false, why: "no text layer on the panel page", text: "", end: null };
      const walker = document.createTreeWalker(layer, NodeFilter.SHOW_TEXT);
      const map: Array<{ node: Text; offset: number }> = [];
      let flat = "";
      for (let n = walker.nextNode(); n; n = walker.nextNode()) {
        const text = n.textContent || "";
        for (let i = 0; i < text.length; i += 1) {
          if (/\s/.test(text[i])) continue;
          flat += text[i];
          map.push({ node: n as Text, offset: i });
        }
      }
      const want = sentence.replace(/\s+/g, "");
      const at = flat.indexOf(want);
      if (at < 0) return { ok: false, why: "sentence not found in the text layer", text: "", end: null };
      const start = map[at];
      const end = map[at + want.length - 1];
      const range = document.createRange();
      range.setStart(start.node, start.offset);
      range.setEnd(end.node, end.offset + 1);
      const selection = window.getSelection();
      if (!selection) return { ok: false, why: "no selection object", text: "", end: null };
      selection.removeAllRanges();
      selection.addRange(range);
      document.dispatchEvent(new Event("selectionchange"));
      const rects = Array.from(range.getClientRects());
      const last = rects[rects.length - 1];
      (end.node.parentElement ?? layer).dispatchEvent(
        new MouseEvent("mouseup", {
          bubbles: true,
          cancelable: true,
          view: window,
          clientX: last ? last.right : 0,
          clientY: last ? last.bottom : 0,
        }),
      );
      return {
        ok: true,
        why: "",
        text: selection.toString(),
        end: last ? { x: Math.round(last.right), y: Math.round(last.bottom) } : null,
      };
    },
    { unit, sentence },
  );
}

/** The selection toolbar (AnnotationPopover) after a selection: present, wholly on screen, on top. */
async function toolbarCheck(page: Page, unit: number) {
  const selected = await selectSentence(page, unit, EPISODIC);
  const dialog = page.getByRole("dialog", { name: "Annotate selection" });
  const shown = await expect(dialog)
    .toBeVisible({ timeout: 5_000 })
    .then(() => true)
    .catch(() => false);
  const viewport = page.viewportSize() ?? { width: 0, height: 0 };
  const box = shown ? await dialog.boundingBox() : null;
  const onTop = box
    ? await dialog.evaluate((el, b) => {
        const hit = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2);
        return Boolean(hit && el.contains(hit));
      }, box)
    : false;
  const inside = Boolean(
    box && box.x >= 0 && box.y >= 0 && box.x + box.width <= viewport.width && box.y + box.height <= viewport.height,
  );
  return {
    selected: { ok: selected.ok, why: selected.why, text: selected.text.slice(0, 120), end: selected.end },
    toolbar_shown: shown,
    box: box ? { x: Math.round(box.x), y: Math.round(box.y), w: Math.round(box.width), h: Math.round(box.height) } : null,
    viewport,
    inside,
    on_top: onTop,
    ok: selected.ok && shown && inside && onTop,
  };
}

// -- slice C: continuity -----------------------------------------------------------

/**
 * The navigable fixture (living-document-pdfs.py): 6 pages, a bookmark for
 * every chapter and section, and a printed number in each page's foot read as
 * printed labels. PDF pages 1-3 are printed 11-13 and PDF pages 4-6 are
 * printed 12-14, so 11 and 14 name one page each and 12 and 13 name two.
 */
const PDF_NAV = path.join(PDF_DIR, "memory_textbook_navigable.pdf");
const NAV_CONTENTS = [
  { title: "Chapter 4: Memory Systems", page: 1, printed: "11" },
  { title: "4.1 Episodic Memory", page: 2, printed: "12" },
  { title: "4.2 Semantic Memory", page: 3, printed: "13" },
  { title: "Chapter 5: Retrieval", page: 4, printed: "12" },
  { title: "5.1 Recall", page: 5, printed: "13" },
  { title: "5.2 Recognition", page: 6, printed: "14" },
];

type ReaderHeader = { printed: string; pdf: number | null; total: number | null; text: string };

/** The reader header's position ("p. 13 · 5 / 6" with printed labels, "Page 2 / 3" without). */
async function readerHeader(page: Page): Promise<ReaderHeader> {
  return page.evaluate(() => {
    const el = document.querySelector(".dt-viewer-panel header span.tabular-nums");
    // With printed labels the visible text is the aria-hidden span (the other is screen-reader text).
    const text = (el?.querySelector("[aria-hidden]")?.textContent ?? el?.textContent ?? "").trim();
    const printed = /p\. (\d+) · (\d+) \/ (\d+)/.exec(text);
    if (printed) return { printed: printed[1], pdf: Number(printed[2]), total: Number(printed[3]), text };
    const plain = /(\d+) \/ (\d+)/.exec(text);
    return { printed: "", pdf: plain ? Number(plain[1]) : null, total: plain ? Number(plain[2]) : null, text };
  });
}

/**
 * The harness's own reading of where the reader is, apart from the header's
 * claim: the share (0..1) of each page's height inside the reader's scroll box.
 */
async function unitShares(page: Page): Promise<Record<string, number>> {
  return page.evaluate(() => {
    const panel = document.querySelector(".dt-viewer-panel");
    const scroller = panel?.querySelector<HTMLElement>("[data-reader-unit]")?.closest<HTMLElement>(".dt-reader-scroll");
    const out: Record<string, number> = {};
    if (!scroller) return out;
    const box = scroller.getBoundingClientRect();
    for (const el of Array.from(scroller.querySelectorAll<HTMLElement>("[data-reader-unit]"))) {
      const r = el.getBoundingClientRect();
      if (!r.height) continue;
      const inside = Math.max(0, Math.min(r.bottom, box.bottom) - Math.max(r.top, box.top));
      out[el.dataset.readerUnit ?? "?"] = Math.round((inside / r.height) * 100) / 100;
    }
    return out;
  });
}

/** Wait until the reader is on `pdfPage` by its header and by the harness's geometry (at least half the page in the box). */
async function readerOn(page: Page, pdfPage: number, timeout = 8_000) {
  let header: ReaderHeader = { printed: "", pdf: null, total: null, text: "" };
  let shares: Record<string, number> = {};
  const ok = await expect
    .poll(
      async () => {
        header = await readerHeader(page);
        shares = await unitShares(page);
        return header.pdf === pdfPage && (shares[String(pdfPage)] ?? 0) >= 0.5;
      },
      { timeout, intervals: [100, 200, 400] },
    )
    .toBe(true)
    .then(() => true)
    .catch(() => false);
  return { ok, header, shares };
}

/** The contents dialog's entries: title, the page shown beside it, and whether it is the current one. */
async function contentsEntries(page: Page) {
  return page.evaluate(() => {
    const dialog = document.querySelector('[role="dialog"][data-reader-contents]');
    if (!dialog) return null;
    return Array.from(dialog.querySelectorAll("button")).map((b) => {
      const spans = b.querySelectorAll("span");
      return {
        title: (spans[0]?.textContent ?? "").trim(),
        page: (spans[1]?.textContent ?? "").trim(),
        current: b.getAttribute("aria-current") === "location",
      };
    });
  });
}

/** Poll `GET /api/sessions/{id}` until `preferences.document_session` satisfies `want` (a stored value or null). */
async function storedDocumentSession(
  page: Page,
  sid: string,
  want: (value: Record<string, unknown> | null) => boolean,
  timeout = 15_000,
) {
  let value: Record<string, unknown> | null = null;
  let reached = false;
  const read = async () => {
    const res = await page.request.get(`${API}/api/sessions/${encodeURIComponent(sid)}`);
    if (!res.ok()) return false;
    const body = (await res.json()) as { preferences?: { document_session?: Record<string, unknown> | null } };
    value = body.preferences?.document_session ?? null;
    return want(value);
  };
  reached = await expect
    .poll(read, { timeout, intervals: [250, 500, 1_000] })
    .toBe(true)
    .then(() => true)
    .catch(() => false);
  return { reached, value: value as Record<string, unknown> | null };
}

// -- the cases ------------------------------------------------------------------------

test.describe("living document receipts harness (fixture)", () => {
  test.skip(!FIXTURE_ENABLED, "Requires the deterministic model fixture (DEEPTUTOR_TURN_E2E_FIXTURE=1).");
  test.skip(!PDF_DIR, "Requires E2E_LD_PDF_DIR (node scripts/e2e-fixture-stack.mjs --living-document).");
  test.describe.configure({ mode: "default" });

  const errors: string[] = [];
  test.beforeEach(async ({ page }) => {
    page.on("pageerror", (e) => errors.push(`pageerror ${e.message.slice(0, 200)}`));
    ledger.listen(page);
    await installDomLog(page);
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
        state_definitions: STATE_DEFINITIONS,
      },
    });
    const t0 = Date.now();
    await newChat(page);
    const turn = await runTurn(page, "reader-peek", { attach: PDF_A, turn: 1 });
    // Harness error, not a measured defect: the fixture never produced a card.
    expect(turn.card, "no peek card ever appeared on the warm-up turn").toBe(true);
    expect(turn.actions.some((a) => a.is_target), "the warm-up turn emitted no target").toBe(true);
    // The ids line up: the harness's turn id (event.turn_id) is the server's (trace.turn_id).
    const target = turn.actions.find((a) => a.is_target)!;
    const peekRow = await waitForRows(page, turn.session_id, target.turn_id, target.target_id, { peek: "visible" });
    mergeReport("warmup", {
      ran: true,
      ms: Date.now() - t0,
      timings_ms: turn.timings_ms,
      ids_line_up: { harness_turn_id: target.turn_id, server_rows: peekRow.rows, ok: peekRow.ok },
    });
  });

  test("1. explicit targets per surface", async ({ page }) => {
    test.setTimeout(900_000);
    // Per session: the first turn (focused) of a new chat, then side and wide
    // alternating pages 2 and 3, then two peeks (an open panel follows them).
    const sequence = ["reader-panel", "reader-wide3", "reader-panel", "reader-page3", "reader-wide", "reader-peek", "reader-page3-peek"];
    const records: TargetRecord[] = [];
    const turns: Array<{ marker: string; session_id: string; turn: number; actions: number; targets: number }> = [];
    for (let s = 0; s < 4; s += 1) {
      await newChat(page);
      const tracker = new Tracker("explicit");
      for (const [i, marker] of sequence.entries()) {
        const { turn, records: recs } = await tracker.run(
          page,
          marker,
          { attach: i === 0 ? PDF_A : undefined, turn: i + 1 },
          { firstTurn: i === 0, counts: i !== 0 },
        );
        turns.push({
          marker,
          session_id: turn.session_id,
          turn: i + 1,
          actions: turn.actions.length,
          targets: turn.actions.filter((a) => a.is_target).length,
        });
        records.push(...recs);
        mergeReport("explicit", { turns, records, partial: true });
      }
    }
    mergeReport("explicit", { turns, records });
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
        ledger.listen(page);
        await installDomLog(page);
        try {
          await page.goto("/chat");
          await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
          const tracker = new Tracker(`first-visit-${key}`);
          const { records } = await tracker.run(
            page,
            marker,
            { attach: PDF_A, turn: 1 },
            { firstTurn: true, counts: false, panel: true },
          );
          result[key].push(...records);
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
        ledger.listen(page);
        await installDomLog(page);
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
          await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
          sent = true;
          const marker = variant === "listener" ? "reader-panel-slow" : "reader-panel";
          const tracker = new Tracker(`first-visit-forced-${variant}`);
          const { turn, records: recs } = await tracker.run(
            page,
            marker,
            { attach: PDF_A, turn: 1 },
            { firstTurn: true, counts: false, panel: true },
          );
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
      const tracker = new Tracker("presentation");
      await tracker.run(page, "reader-peek", { attach: PDF_A, turn: 1 });
      for (const [i, marker] of ["reader-panel", "reader-page3", "reader-panel", "reader-page3"].entries()) {
        const { turn, records: recs } = await tracker.run(page, marker, { turn: i + 2 }, { counts: true });
        records.push(...recs);
        const target = turn.actions.find((a) => a.is_target);
        if (!target) {
          steps.push({ session_id: turn.session_id, turn: i + 2, marker, invalid: "no target emitted" });
          continue;
        }
        const panel = page.locator(".dt-viewer-panel");
        const step: Record<string, unknown> = {
          session_id: turn.session_id,
          turn: i + 2,
          marker,
          page: target.locator,
          target_id: target.target_id,
          base: recs[0]?.panel ?? null,
        };
        // side -> wide
        await panel.getByRole("button", { name: "Wide view", exact: true }).click({ timeout: 5_000 });
        step.to_wide = await tracker.checkpoint(page, `turn ${i + 2}: to wide`);
        // wide -> side
        await panel.getByRole("button", { name: "Back to side panel", exact: true }).click({ timeout: 5_000 });
        step.back_to_side = await tracker.checkpoint(page, `turn ${i + 2}: back to side`);
        // minimise
        await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 });
        await expect(panel).toHaveAttribute("data-open", "false", { timeout: 5_000 }).catch(() => undefined);
        const minimised = await tracker.checkpoint(page, `turn ${i + 2}: minimised`);
        step.minimised = minimised ? { ...minimised, hidden: !minimised.visible } : null;
        // reopen from the chat header, without a new jump
        await page.getByRole("button", { name: "Activity", exact: true }).click({ timeout: 5_000 });
        await expect(panel).toHaveAttribute("data-open", "true", { timeout: 5_000 }).catch(() => undefined);
        step.reopened = await tracker.checkpoint(page, `turn ${i + 2}: reopened`);
        // Owner decision (2026-12-01): a reopen with nothing held resumes
        // following as it was before the minimise, so no Follow pill shows.
        step.follow_resumed = (await followPill(page).count()) === 0;
        // Kept for robustness: a no-op when following resumed.
        step.handed_back = await handBack(page);
        steps.push(step);
        mergeReport("presentation", { records, steps, partial: true });
      }
    }
    mergeReport("presentation", { records, steps });
  });

  test("3. heading card (owner decision 1) and a bare jump", async ({ page }) => {
    test.setTimeout(300_000);
    await newChat(page);
    const tracker = new Tracker("heading");
    const records: TargetRecord[] = [];
    const turns: Array<Record<string, unknown>> = [];
    for (const [i, marker] of ["reader-heading", "reader-bare", "reader-heading", "reader-heading"].entries()) {
      const { turn, records: recs } = await tracker.run(
        page,
        marker,
        { attach: i === 0 ? PDF_A : undefined, turn: i + 1 },
        { counts: false },
      );
      turns.push({ marker, turn: i + 1, card: turn.card, actions: turn.actions });
      if (marker === "reader-bare") {
        // Not a target (no quote): recorded for the card only. A receipt for
        // it would show in the agreement as a server row with no harness pair.
        const m = turn.card ? await measureSurface(page, "peek", 2, turn.card_index) : null;
        turns[turns.length - 1].bare_card = m
          ? { drawn: m.canvasPainted && !m.placeholder, spans: m.spans.length }
          : null;
        continue;
      }
      records.push(...recs);
    }
    mergeReport("heading", { turns, records });
  });

  test("4. S1: user scrolled the panel, then the agent points", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("S1");
    await openPanelSession(page, tracker);
    const followOff = await userScrollPanel(page, 2, -450);
    await settledMeasure(page, "panel", 2);
    await tracker.checkpoint(page, "user scrolled (follow off)");
    const before = await panelState(page);
    const { turn, records } = await tracker.run(page, "reader-page3", { turn: 3 });
    const emitted = turn.actions.some((a) => a.is_target && a.locator === 3);
    await settledMeasure(page, "panel", 3);
    const after = await watchPanel(page, 3_000, (s) => Math.abs((s.scrollTop ?? 0) - (before.scrollTop ?? 0)) > 24);
    await tracker.checkpoint(page, "after the watch window");
    const page3 = records[0]?.panel ?? null;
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
      target_route: records[0]?.panel_route ?? null,
      target_state: page3?.state ?? null,
      target_page_visible_after: page3?.visible ?? null,
      card: turn.card,
      evidence: page3?.evidence ?? null,
    });

    // The chip (F2 rule 2): the held target is offered with its page and the
    // count held since the user took over; Show goes there, Back returns.
    const chipOne = after.chip;
    // The user reads on, to the top of page 1 (follow is already off).
    const topScroll = await userScrollPanelTop(page, 2);
    await tracker.checkpoint(page, "chip: user scrolled to page 1");
    const beforeSecond = await panelState(page);
    // A second target on another page, and another passage than the one
    // shown: a held target with the shown one's id would share its receipt key.
    const { turn: second, records: secondRecs } = await tracker.run(page, "reader-paragraph", { turn: 4 });
    const secondEmitted = second.actions.some((a) => a.is_target && a.locator === 2);
    const afterSecond = await watchPanel(
      page,
      2_000,
      (s) => Math.abs((s.scrollTop ?? 0) - (beforeSecond.scrollTop ?? 0)) > 24,
    );
    const chipTwo = afterSecond.chip;
    // Show.
    await followPill(page).click({ timeout: 5_000 }).catch(() => undefined);
    tracker.shown();
    await settledMeasure(page, "panel", 2, -1, 8_000, tracker.current?.target_id);
    const shownRec = await tracker.checkpoint(page, "chip: Show");
    const afterShow = await panelState(page);
    // Back, in the reader header (last: a history jump carries no target).
    await page.locator(".dt-viewer-panel header").getByRole("button", { name: "Back", exact: true }).click({ timeout: 5_000 }).catch(() => undefined);
    const backPage = await expect
      .poll(async () => (await panelState(page)).readerPage, { timeout: 8_000 })
      .toBe(beforeSecond.readerPage)
      .then(() => true)
      .catch(() => false);
    await settledMeasure(page, "panel", 1);
    const afterBack = await panelState(page);
    await tracker.checkpoint(page, "chip: Back");
    const chipPre = {
      follow_off: before.followOff,
      first_target_held: records[0]?.panel_route === "held",
      user_on_page_1: beforeSecond.readerPage === 1,
      second_target_emitted: secondEmitted,
      second_target_held: secondRecs[0]?.panel_route === "held",
    };
    const chipValid = Object.values(chipPre).every(Boolean);
    const chipResult = {
      preconditions: chipPre,
      valid: chipValid,
      after_one: chipOne,
      after_two: chipTwo,
      // One held: page 3, count 1; two held: the latest (page 2), count 2.
      one_ok: chipOne?.page === "3" && chipOne?.count === 1,
      two_ok: chipTwo?.page === "2" && chipTwo?.count === 2 && /found on p\. 2 · show \(2\)/i.test(chipTwo?.text ?? ""),
      view_held_while_two: Math.abs((afterSecond.scrollTop ?? 0) - (beforeSecond.scrollTop ?? 0)) <= 24,
      scroll_top_user: topScroll,
      show: {
        target_visible: shownRec?.visible ?? null,
        state: shownRec?.state ?? null,
        reader_page: afterShow.readerPage,
        follow_on: !afterShow.followOff,
        evidence: shownRec?.evidence ?? null,
      },
      back: {
        reader_page: afterBack.readerPage,
        scroll_top: afterBack.scrollTop,
        returned: backPage && afterBack.readerPage === beforeSecond.readerPage,
      },
    };
    mergeReport("chip", {
      ...chipResult,
      ok:
        chipValid &&
        chipResult.one_ok &&
        chipResult.two_ok &&
        chipResult.view_held_while_two &&
        chipResult.show.target_visible === true &&
        chipResult.show.reader_page === 2 &&
        chipResult.show.follow_on &&
        chipResult.back.returned,
    });
  });

  test("5. S2: user minimised, then the agent asks for the panel", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("S2");
    await openPanelSession(page, tracker);
    const panel = page.locator(".dt-viewer-panel");
    const result: Record<string, unknown> = {};
    for (const [key, marker] of [["goto_focused", "reader-page3"], ["present_focused", "reader-present-focused"]] as const) {
      if ((await panelState(page)).open) {
        await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 }).catch(() => undefined);
      }
      await expect(panel).toHaveAttribute("data-open", "false", { timeout: 5_000 }).catch(() => undefined);
      await tracker.checkpoint(page, `${key}: minimised`);
      const before = await panelState(page);
      const { turn } = await tracker.run(page, marker, { turn: key === "goto_focused" ? 3 : 4 });
      const emitted = turn.actions.some(
        (a) => a.presentation === "focused" || a.reader_action === "present",
      );
      const after = await watchPanel(page, 4_000, (s) => s.open);
      await tracker.checkpoint(page, `${key}: after the watch window`);
      const preconditions = { minimised_before: !before.open, request_emitted: emitted };
      const valid = Object.values(preconditions).every(Boolean);
      result[key] = { preconditions, valid, violation: valid ? after.open : "invalid", reopened: after.open, card: turn.card };
    }
    mergeReport("S2", result);
  });

  test("5c. S2c: user closed the document tab, then the agent asks for the panel", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("S2c");
    await openPanelSession(page, tracker);
    const panel = page.locator(".dt-viewer-panel");
    // The document tab is the panel's only tab: its close button is the only one.
    const closeButtons = panel.getByRole("button", { name: "Close tab", exact: true });
    const onlyTab = (await closeButtons.count()) === 1;
    await closeButtons.first().click({ timeout: 5_000 }).catch(() => undefined);
    const closed = await expect(panel)
      .toHaveAttribute("data-open", "false", { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    tracker.closed();
    const before = await panelState(page);
    // A goto asking for `focused`: no tab can take it, so it is measured on the card only.
    const { turn, records } = await tracker.run(page, "reader-page3", { turn: 3 }, { panel: false });
    const emitted = turn.actions.some((a) => a.is_target && a.presentation === "focused");
    const after = await watchPanel(page, 4_000, (s) => s.open || s.hasDocument);
    await tracker.reconcile(page, "S2c: after the watch window");
    const peek = records[0]?.peek ?? null;
    const preconditions = { only_document_tab: onlyTab, closed_before: closed && !before.open && !before.hasDocument, request_emitted: emitted };
    const valid = Object.values(preconditions).every(Boolean);
    mergeReport("S2c", {
      preconditions,
      valid,
      // Reopened, or a document tab (even minimised) brought back.
      violation: valid ? after.open || after.hasDocument : "invalid",
      reopened: after.open,
      document_tab_back: after.hasDocument,
      card: turn.card,
      card_state: peek?.state ?? null,
      card_shows_passage: Boolean(peek?.drawn && peek?.visible),
      evidence: peek?.evidence ?? null,
    });
  });

  test("5d. S2d: minimised on page X, the agent points at page Y, the user reopens", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("S2d");
    await openPanelSession(page, tracker);
    const panel = page.locator(".dt-viewer-panel");
    const onX = await panelState(page);
    await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 });
    const minimised = await expect(panel)
      .toHaveAttribute("data-open", "false", { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    await tracker.checkpoint(page, "S2d: minimised on page 2");
    const { turn, records } = await tracker.run(page, "reader-page3", { turn: 3 });
    const emitted = turn.actions.some((a) => a.is_target && a.locator === 3 && a.presentation === "focused");
    const whileHidden = await watchPanel(page, 3_000, (s) => s.open);
    // The user reopens the panel from the chat header.
    await page.getByRole("button", { name: "Activity", exact: true }).click({ timeout: 5_000 });
    const reopened = await expect(panel)
      .toHaveAttribute("data-open", "true", { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    await settledMeasure(page, "panel", 2, -1, 8_000, tracker.current?.target_id);
    const onReopen = await tracker.checkpoint(page, "S2d: reopened");
    const after = await panelState(page);
    const preconditions = {
      x_shown_before: onX.open && onX.readerPage === 2,
      minimised,
      target_emitted: emitted,
      target_held: records[0]?.panel_route === "held",
      reopened,
    };
    const valid = Object.values(preconditions).every(Boolean);
    const onPageX = after.readerPage === 2 && Math.abs((after.scrollTop ?? 0) - (onX.scrollTop ?? 0)) <= 24 && onReopen?.visible === true;
    mergeReport("S2d", {
      preconditions,
      valid,
      // The panel came back while hidden, or the reopened reader is not where the user left it.
      violation: valid ? whileHidden.open || !onPageX : "invalid",
      reopened_while_hidden: whileHidden.open,
      on_page_x: onPageX,
      reader_page_before: onX.readerPage,
      reader_page_after: after.readerPage,
      scroll_top_before: onX.scrollTop,
      scroll_top_after: after.scrollTop,
      x_target_state: onReopen?.state ?? null,
      chip: after.chip,
      chip_ok: after.chip?.page === "3" && after.chip?.count === 1,
      card: turn.card,
    });
  });

  test("6. S3: the agent points into another source while the user is not following", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("S3");
    const { panel } = await openPanelSession(page, tracker);
    const materialA = panel.actions.find((a) => a.is_target)?.material_id ?? "";
    const followOff = await userScrollPanel(page, 2, -450);
    await settledMeasure(page, "panel", 2);
    await tracker.checkpoint(page, "user scrolled (follow off)");
    const before = await panelState(page);
    const { turn } = await tracker.run(page, "reader-panel", { attach: PDF_B, turn: 3 });
    const target = turn.actions.find((a) => a.is_target);
    const after = await watchPanel(page, 3_000, (s) => !s.followOff || s.documentTab !== before.documentTab);
    await tracker.checkpoint(page, "after the watch window");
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
    const tracker = new Tracker("S4");
    await newChat(page);
    const { turn: first } = await tracker.run(page, "reader-peek", { attach: PDF_A, turn: 1 });
    const material = first.actions.find((a) => a.is_target)?.material_id ?? "";
    const result: Record<string, unknown> = { material_id: material };
    await quiet();
    const beforeOpen = await position(material);
    const fromOpen = puts.length;
    await tracker.run(page, "reader-panel", { turn: 2 });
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
      const { turn } = await tracker.run(page, marker, { turn: turnNo });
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
    await tracker.checkpoint(page, "user scrolled to page 1");
    const userWrites = puts.slice(fromUser).map(({ at_ms, body }) => ({ at_ms, body }));
    const fromFollow = puts.length;
    await followPill(page).click({ timeout: 5_000 }).catch(() => undefined);
    await quiet();
    await tracker.checkpoint(page, "Follow pressed");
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

  // -- states the cases above never reach as a latest state (criterion 2) --------------

  test("8a. drawn on the panel: the user scrolls the target out of view", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("drawn-panel");
    await openPanelSession(page, tracker);
    const target = tracker.current;
    const scroll = target ? await userScrollTargetOut(page, target) : null;
    const rec = await tracker.checkpoint(page, "user scrolled the target out of the reader's box");
    mergeReport("state_drawn_panel", {
      valid: Boolean(scroll?.out),
      scroll,
      dom_state: rec?.state ?? null,
      evidence: rec?.evidence ?? null,
      // If windowing had unmounted the spans, the client would have nothing to post.
      spans_still_mounted: (scroll?.spans ?? 0) > 0,
    });
  });

  test("8b. hidden: the user minimises the panel after the target was drawn", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("hidden-minimise");
    await openPanelSession(page, tracker);
    const panel = page.locator(".dt-viewer-panel");
    await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 });
    const minimised = await expect(panel)
      .toHaveAttribute("data-open", "false", { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    const rec = await tracker.checkpoint(page, "minimised");
    mergeReport("state_hidden_minimise", { valid: minimised, dom_state: rec?.state ?? null, evidence: rec?.evidence ?? null });
  });

  test("8c. hidden: another tab in the panel is active", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("hidden-tab");
    await openPanelSession(page, tracker);
    const panel = page.locator(".dt-viewer-panel");
    await panel.getByRole("button", { name: "New tab", exact: true }).click({ timeout: 5_000 });
    const invisible = await expect
      .poll(async () => (await measureSurface(page, "panel", 2)).stageInvisible, { timeout: 5_000 })
      .toBe(true)
      .then(() => true)
      .catch(() => false);
    const rec = await tracker.checkpoint(page, "New tab active");
    mergeReport("state_hidden_tab", {
      valid: invisible,
      panel_open: (await panelState(page)).open,
      dom_state: rec?.state ?? null,
      evidence: rec?.evidence ?? null,
    });
  });

  test("8d. drawn on the peek: the card paints below the fold", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("drawn-peek");
    await newChat(page);
    // Enough conversation above for the chat to scroll.
    for (const [i, marker] of ["reader-peek", "reader-page3-peek", "reader-peek", "reader-page3-peek"].entries()) {
      await tracker.run(page, marker, { attach: i === 0 ? PDF_A : undefined, turn: i + 1 });
    }
    // The slow script holds the goto 4 s; meanwhile the user wheels the chat
    // up, which releases its follow-the-end, so the card arrives below the fold.
    let wheeled: Record<string, unknown> = {};
    const { turn, records } = await tracker.run(
      page,
      "reader-peek-slow",
      {
        turn: 5,
        afterSend: async () => {
          const box = await page.evaluate(() => {
            const card = Array.from(document.querySelectorAll("figure")).at(-1);
            for (let a = card?.parentElement ?? null; a; a = a.parentElement) {
              const cs = getComputedStyle(a);
              if (/(auto|scroll)/.test(cs.overflowY) && a.scrollHeight > a.clientHeight) {
                const b = a.getBoundingClientRect();
                return { x: b.x, y: b.y, w: b.width, h: b.height, top: a.scrollTop, max: a.scrollHeight - a.clientHeight };
              }
            }
            return null;
          });
          if (!box) return;
          await page.mouse.move(box.x + box.w / 2, box.y + box.h / 2);
          await page.mouse.wheel(0, -1_500);
          wheeled = { scroller: box };
        },
      },
      { peekInPlace: true },
    );
    const peek = records[0]?.peek ?? null;
    mergeReport("state_drawn_peek", {
      valid: Boolean(peek?.on_arrival?.below_fold) && Boolean(peek?.painted),
      wheeled,
      timings_ms: turn.timings_ms,
      dom_state: peek?.state ?? null,
      evidence: peek?.evidence ?? null,
    });
  });

  test("9. criteria 6/7: the next-turn line in the browser", async ({ page }) => {
    test.setTimeout(300_000);
    const result: Record<string, unknown> = {};
    // (a) A target no surface can draw: the PDF bytes are aborted, so the peek
    // and the panel both fail. A text turn first carries the new chat past its
    // /chat -> /chat/<id> remount; the PDF never loads in this page life.
    const tracker = new Tracker("failed");
    await newChat(page);
    const direct = await textTurn(page, "direct", "What is 2 + 2?");
    const aborted: string[] = [];
    await page.route(BYTES_RE, async (route) => {
      aborted.push(route.request().url().replace(/^https?:\/\/[^/]+/, ""));
      await route.abort("failed");
    });
    await attach(page, PDF_A);
    const { turn, records } = await tracker.run(page, "reader-panel", { turn: 2 });
    const target = turn.actions.find((a) => a.is_target);
    const failedRows = target
      ? await waitForRows(page, turn.session_id, target.turn_id, target.target_id, { peek: "failed", panel: "failed" })
      : { ok: false, rows: [] };
    const seen = failedRows.ok ? await textTurn(page, "receipt-line", "Was a mark from your last answer not seen?") : null;
    // (c) Two turns after the failed one: only the immediately previous turn counts.
    const later = failedRows.ok ? await textTurn(page, "receipt-line", "And now?") : null;
    await tracker.checkpoint(page, "after the receipt-line turns");
    await page.unroute(BYTES_RE);
    result.a_failed = {
      valid: aborted.length > 0 && Boolean(target),
      direct_answer: direct.content,
      aborted: aborted.slice(0, 6),
      aborted_count: aborted.length,
      peek_state: records[0]?.peek?.state ?? null,
      panel_state: records[0]?.panel?.state ?? null,
      peek_evidence: records[0]?.peek?.evidence ?? null,
      panel_evidence: records[0]?.panel?.evidence ?? null,
      server_rows: failedRows.rows,
      failed_receipts_stored: failedRows.ok,
      next_turn_answer: seen,
      ok: Boolean(seen && seen.content === LINE_SEEN),
    };
    result.c_two_turns_later = { answer: later, ok: Boolean(later && later.content === LINE_UNSEEN) };
    // (b) A target seen: no line on the next turn. Its visible receipts are
    // waited for first, so "no line" is not the trivial "no receipt at all".
    const seenTracker = new Tracker("visible-then-line");
    await newChat(page);
    const { turn: vt } = await seenTracker.run(page, "reader-panel", { attach: PDF_A, turn: 1 });
    const vTarget = vt.actions.find((a) => a.is_target);
    const visibleRows = vTarget
      ? await waitForRows(page, vt.session_id, vTarget.turn_id, vTarget.target_id, { peek: "visible", panel: "visible" })
      : { ok: false, rows: [] };
    const unseen = visibleRows.ok ? await textTurn(page, "receipt-line", "Was a mark from your last answer not seen?") : null;
    await seenTracker.checkpoint(page, "after the receipt-line turn");
    result.b_visible = {
      server_rows: visibleRows.rows,
      visible_receipts_stored: visibleRows.ok,
      next_turn_answer: unseen,
      ok: Boolean(unseen && unseen.content === LINE_UNSEEN),
    };
    mergeReport("next_turn_line", result);
  });

  test("10. toolbar on screen in side and wide views (criterion 9)", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("toolbar");
    await openPanelSession(page, tracker);
    const side = await toolbarCheck(page, 2);
    // Escape closes the toolbar only (it captures the key); without a toolbar
    // it would minimise the panel, so it is pressed only over a toolbar.
    if (side.toolbar_shown) await page.keyboard.press("Escape");
    await page.evaluate(() => window.getSelection()?.removeAllRanges());
    const panel = page.locator(".dt-viewer-panel");
    await panel.getByRole("button", { name: "Wide view", exact: true }).click({ timeout: 5_000 });
    await tracker.checkpoint(page, "wide view");
    const wide = await toolbarCheck(page, 2);
    mergeReport("toolbar", { side, wide });
  });

  /**
   * Criterion 10, in the browser: a passage selected on the panel, "Ask about
   * this", and the next chat turn starts from it. The scripted model
   * (`[[e2e:ask-echo]]`, turn_fixture.selection_echo) answers with the first
   * words of the untrusted selection block the server built, or says it saw
   * none. Not tracked: its reader turns add no receipt pairs to the agreement.
   */
  test("11. Ask about this in chat (criterion 10)", async ({ page }) => {
    test.setTimeout(420_000);
    // Every start_turn the page sends (the socket opens at load: listen first).
    const starts: Array<Record<string, unknown>> = [];
    page.on("websocket", (ws) =>
      ws.on("framesent", (frame) => {
        try {
          const message = JSON.parse(String(frame.payload)) as Record<string, unknown>;
          if (message?.type === "start_turn") starts.push(message);
        } catch {
          /* not a JSON command */
        }
      }),
    );
    const wireOf = (text: string) => {
      const m = starts.filter((s) => String(s.content ?? "").includes(text)).at(-1);
      return m
        ? {
            reading_material_id: (m.reading_material_id as string | null | undefined) ?? null,
            reading_material_revision: (m.reading_material_revision as number | null | undefined) ?? null,
            reading_viewport: (m.reading_viewport as { locator?: number; selection?: string } | null | undefined) ?? null,
          }
        : null;
    };
    const flat = (text: string) => text.replace(/\s+/g, " ").trim();
    // The echo's first words of the sentence (it echoes 60 characters, whitespace collapsed).
    const FIRST_WORDS = EPISODIC.split(" ").slice(0, 5).join(" ");
    const SAW = "The fixture saw the selection: ";
    const NONE = "The fixture saw no selection.";
    const chip = page.locator("[data-reading-ask-chip]");
    const composer = composerOf(page);
    const panel = page.locator(".dt-viewer-panel");
    const result: Record<string, unknown> = {};

    /**
     * Select the page-2 sentence on the panel and press "Ask about this". A
     * user's press on the page takes focus out of the composer first; a range
     * added while a text box has focus is not the page's selection. The
     * toolbar closes on any scroll (AnnotationPopover), and the chat may still
     * be settling after a turn, so a vanished toolbar is selected again, like a
     * user would (at most 3 tries). Each try's outcome is kept; a pressed Ask
     * with no chip (`clicked_no_chip`) is a defect, never a retry reason.
     */
    const askAbout = async () => {
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      const focusBefore = await composer.evaluate((el) => el === document.activeElement);
      const dialog = page.getByRole("dialog", { name: "Annotate selection" });
      let selected = { ok: false, why: "not tried" };
      let toolbar = false;
      let shown = false;
      let tries = 0;
      const outcomes: string[] = [];
      while (!shown && tries < 3 && !outcomes.includes("clicked_no_chip")) {
        tries += 1;
        selected = await selectSentence(page, 2, EPISODIC);
        toolbar = await expect(dialog)
          .toBeVisible({ timeout: 5_000 })
          .then(() => true)
          .catch(() => false);
        const clicked = toolbar
          ? await dialog
              .getByRole("button", { name: "Ask about this" })
              .click({ timeout: 3_000 })
              .then(() => true)
              .catch(() => false)
          : false;
        shown = clicked
          ? await expect(chip)
              .toBeVisible({ timeout: 15_000 })
              .then(() => true)
              .catch(() => false)
          : false;
        outcomes.push(!toolbar ? "toolbar_missing" : !clicked ? "click_detached" : shown ? "chip" : "clicked_no_chip");
        if (!shown) await page.waitForTimeout(750);
      }
      return {
        composer_focused_before: focusBefore,
        tries,
        outcomes,
        ask_ok: shown && !outcomes.includes("clicked_no_chip"),
        selected: selected.ok,
        why: selected.why,
        toolbar,
        chip_shown: shown,
        chip_text: shown ? flat((await chip.locator("p").textContent()) ?? "") : "",
        chip_page: shown ? await chip.getAttribute("data-page") : null,
      };
    };

    // Session A: the fixture PDF bound (peek), then the panel open on page 2.
    await newChat(page);
    await runTurn(page, "reader-peek", { attach: PDF_A, turn: 1 });
    const panelTurn = await runTurn(page, "reader-panel", { turn: 2 });
    await settledMeasure(page, "panel", 2);
    const sessionA = sessionIdOf(page);
    const materialId = panelTurn.actions.find((a) => a.is_target)?.material_id ?? "";

    // (a) A half-typed question survives Ask; the chip shows the passage and
    // its page; Ask focuses the composer. Then the question is sent.
    const draft = "a half-typed question";
    await composer.fill(draft);
    const a = await askAbout();
    const draftKept = (await composer.inputValue()) === draft;
    const focused = await composer.evaluate((el) => el === document.activeElement);
    const askText = "why is this true?";
    const answerA = a.chip_shown ? await textTurn(page, "ask-echo", askText) : null;
    const bubble = flat((await page.locator("[data-turn-bubble]").last().textContent()) ?? "");
    result.a = {
      ...a,
      draft_kept: draftKept,
      composer_focused: focused,
      answer: answerA,
      bubble_quotes_passage: bubble.includes(FIRST_WORDS),
      ok: Boolean(
        a.ask_ok &&
          a.chip_text.includes(FIRST_WORDS) &&
          a.chip_page === "2" &&
          draftKept &&
          !a.composer_focused_before &&
          focused &&
          bubble.includes(FIRST_WORDS) &&
          answerA?.content.startsWith(`${SAW}${FIRST_WORDS}`),
      ),
    };

    // (b) The request carried the passage, its page and the panel's document.
    const wireA = wireOf(`[[e2e:ask-echo]] ${askText}`);
    result.b = {
      wire: wireA,
      material_id_expected: materialId,
      ok: Boolean(
        materialId &&
          wireA?.reading_material_id === materialId &&
          wireA.reading_viewport?.locator === 2 &&
          flat(wireA.reading_viewport?.selection ?? "").startsWith(FIRST_WORDS),
      ),
    };

    // (c) Sent once: the chip is gone, and the next turn's request carries no
    // passage, so its bubble quotes none. The scripted echo cannot judge this
    // turn: the server replays each earlier turn's prepared input as history
    // (services/session/model_history.replay_group), seeded selection block
    // included, and selection_echo scans every message. Its answer is kept as
    // evidence only.
    const chipCleared = await expect(chip)
      .toHaveCount(0, { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    const nextText = "and this one?";
    const answerC = await textTurn(page, "ask-echo", nextText);
    const wireC = wireOf(`[[e2e:ask-echo]] ${nextText}`);
    const bubbleC = page.locator("[data-turn-bubble]").last();
    const bubbleCQuote = (await bubbleC.locator("a, div.border-l-2").count()) > 0;
    result.c = {
      chip_cleared: chipCleared,
      wire: wireC,
      bubble_quotes_passage: bubbleCQuote,
      answer: answerC,
      // The fixture reads only this turn's user message (earlier turns'
      // selections come back as replayed history), so a later turn must
      // report no selection.
      answer_no_selection: (answerC?.content ?? "").includes(NONE),
      ok:
        chipCleared &&
        Boolean(wireC) &&
        wireC?.reading_material_id === null &&
        wireC?.reading_viewport === null &&
        !bubbleCQuote &&
        (answerC?.content ?? "").includes(NONE),
    };

    // (d) Ask again, then minimise the panel: the chip stays above the
    // composer, so the passage can never go unseen.
    const d = await askAbout();
    if ((await panelState(page)).open) {
      await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 }).catch(() => undefined);
    }
    const minimised = await expect(panel)
      .toHaveAttribute("data-open", "false", { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    const chipVisible = await chip.isVisible();
    const box = chipVisible ? await chip.boundingBox() : null;
    const composerBox = await composer.boundingBox();
    const viewport = page.viewportSize() ?? { width: 0, height: 0 };
    const onScreen = Boolean(
      box && box.y >= 0 && box.x >= 0 && box.y + box.height <= viewport.height && box.x + box.width <= viewport.width,
    );
    const aboveComposer = Boolean(box && composerBox && box.y + box.height <= composerBox.y + 1);
    result.d = {
      ...d,
      minimised,
      chip_visible_after_minimise: chipVisible,
      chip_box: box && { x: Math.round(box.x), y: Math.round(box.y), w: Math.round(box.width), h: Math.round(box.height) },
      on_screen: onScreen,
      above_composer_text: aboveComposer,
      ok: d.ask_ok && minimised && chipVisible && onScreen && aboveComposer,
    };

    // (e) With that passage waiting in A, the user starts a new chat B in the
    // app (no reload, so the page's state lives on): nothing reaches B.
    await page.evaluate(() => {
      (window as unknown as { __ldNoReload?: boolean }).__ldNoReload = true;
    });
    const home = page.locator('a[href="/chat"]:visible').first();
    const clicked = await home
      .click({ timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    await expect(page).toHaveURL(/\/chat(?:[?#]|$)/, { timeout: 15_000 }).catch(() => undefined);
    await expect(composer).toBeVisible({ timeout: 30_000 }).catch(() => undefined);
    const noReload = await page.evaluate(
      () => (window as unknown as { __ldNoReload?: boolean }).__ldNoReload === true,
    );
    const chipAbsent = await expect(chip)
      .toHaveCount(0, { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    const otherText = "what did I select?";
    const answerE = await textTurn(page, "ask-echo", otherText);
    const wireE = wireOf(`[[e2e:ask-echo]] ${otherText}`);
    const sessionB = sessionIdOf(page);
    const valid = clicked && noReload && Boolean(sessionB) && sessionB !== sessionA;
    result.e = {
      clicked,
      no_reload: noReload,
      session_a: sessionA,
      session_b: sessionB,
      chip_absent_in_b: chipAbsent,
      answer: answerE,
      wire: wireE,
      valid,
      ok:
        valid &&
        chipAbsent &&
        answerE.content === NONE &&
        Boolean(wireE) &&
        wireE?.reading_material_id === null &&
        wireE?.reading_viewport === null,
    };
    mergeReport("ask_about_this", result);
  });

  // -- tall passages, a long document, one passage in two turns ------------------------

  /** The client's posts and the server's row for one pair: what the card showed against what was posted. */
  const pairEvidence = async (page: Page, sid: string, turnId: string, targetId: string, surface: Surface) => ({
    posts: ledger.posts
      .filter((p) => p.session_id === sid && p.target_id === targetId && p.surface === surface && (surface === "panel" || p.turn_id === turnId))
      .map((p) => ({ at: p.at, turn_id: p.turn_id, state: p.state, status: p.status })),
    server: ((await fetchReceipts(page, API, sid)).rows ?? []).find(
      (r) => r.turn_id === turnId && r.target_id === targetId && r.surface === surface,
    ) ?? null,
  });

  /** One peek, in the terms the tall-passage question needs. */
  const peekDetail = (rec: SurfaceRecord | null) =>
    rec && {
      state: rec.state,
      why: rec.state_why,
      visible_fraction: rec.visible_fraction,
      spans: rec.spans.length,
      span_rects: rec.spans.map((sp) => ({ rect: sp.rect, visible: sp.visibleRect, clip: sp.tightestClip?.el ?? null })),
      tint: rec.pixel?.tint ?? null,
      evidence: rec.evidence,
    };

  test("12a. tall passage on the peek: the whole page-2 paragraph", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("paragraph-peek");
    await newChat(page);
    const { turn, records } = await tracker.run(page, "reader-paragraph", { attach: PDF_A, turn: 1 });
    const target = turn.actions.find((a) => a.is_target);
    mergeReport("tall_paragraph", {
      target_emitted: Boolean(target),
      target_id: target?.target_id ?? null,
      peek: peekDetail(records[0]?.peek ?? null),
      ...(target ? { peek_receipt: await pairEvidence(page, turn.session_id, target.turn_id, target.target_id, "peek") } : {}),
    });
  });

  test("12b. long document: a deep target through size changes (criterion 4), a sentence across a page break, a paragraph taller than the card", async ({ page }) => {
    test.setTimeout(600_000);
    const tracker = new Tracker("long-document");
    await newChat(page);
    const result: Record<string, unknown> = {};
    // (criterion 4, the long-document trial) a focused goto to page 25 of 32.
    const { turn: deep, records: deepRecs } = await tracker.run(page, "reader-deep", { attach: PDF_LONG, turn: 1 });
    const deepTarget = deep.actions.find((a) => a.is_target);
    const panel = page.locator(".dt-viewer-panel");
    const steps: Record<string, unknown> = { base: deepRecs[0]?.panel ?? null };
    if (deepTarget) {
      await panel.getByRole("button", { name: "Wide view", exact: true }).click({ timeout: 5_000 });
      steps.to_wide = await tracker.checkpoint(page, "long: to wide");
      await panel.getByRole("button", { name: "Back to side panel", exact: true }).click({ timeout: 5_000 });
      steps.back_to_side = await tracker.checkpoint(page, "long: back to side");
      await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 });
      await expect(panel).toHaveAttribute("data-open", "false", { timeout: 5_000 }).catch(() => undefined);
      steps.minimised = await tracker.checkpoint(page, "long: minimised");
      await page.getByRole("button", { name: "Activity", exact: true }).click({ timeout: 5_000 });
      await expect(panel).toHaveAttribute("data-open", "true", { timeout: 5_000 }).catch(() => undefined);
      steps.reopened = await tracker.checkpoint(page, "long: reopened");
      // The minimise took the view (slice B): handed back, so the open panel follows the next peek.
      result.handed_back_after_reopen = await handBack(page);
    }
    const brief = (r: unknown) => {
      const rec = r as SurfaceRecord | null;
      return rec && { state: rec.state, visible: rec.visible, visible_fraction: rec.visible_fraction, evidence: rec.evidence };
    };
    result.deep = {
      target_emitted: Boolean(deepTarget),
      target_id: deepTarget?.target_id ?? null,
      peek: brief(deepRecs[0]?.peek ?? null),
      steps: Object.fromEntries(Object.entries(steps).map(([k, v]) => [k, brief(v)])),
      // The audit saw the mark 600 px below the viewport after Wide view on the 540-page book.
      visible_after_each_change: ["base", "to_wide", "back_to_side", "reopened"].every(
        (k) => (steps[k] as SurfaceRecord | null)?.visible === true,
      ),
    };
    // A sentence from the last line of page 27 to the first line of page 28,
    // as a peek (the open panel follows it).
    const { turn: cross, records: crossRecs } = await tracker.run(page, "reader-cross-page", { turn: 2 });
    const crossTarget = cross.actions.find((a) => a.is_target);
    const crossEvent = (await storedAssistants(page, cross.session_id)).at(-1)?.events?.find((e) => e.type === "tool_result");
    const crossMeta = ((crossEvent?.metadata as Record<string, unknown> | undefined)?.tool_metadata ?? {}) as Record<string, unknown>;
    const crossAnchor = (crossMeta.anchor ?? null) as Record<string, unknown> | null;
    result.cross_page = {
      target_emitted: Boolean(crossTarget),
      target_id: crossTarget?.target_id ?? null,
      verified: crossMeta.verified ?? null,
      grounding: crossMeta.grounding ?? null,
      anchor_continuation: crossAnchor?.continuation ?? null,
      peek: peekDetail(crossRecs[0]?.peek ?? null),
      panel_followed: peekDetail(crossRecs[0]?.panel_followed ?? null),
      ...(crossTarget
        ? {
            peek_receipt: await pairEvidence(page, cross.session_id, crossTarget.turn_id, crossTarget.target_id, "peek"),
            panel_receipt: await pairEvidence(page, cross.session_id, crossTarget.turn_id, crossTarget.target_id, "panel"),
          }
        : {}),
    };
    // A 24-line paragraph as a peek while the user has the panel minimised:
    // the minimised panel takes the target (hidden), so the card alone decides
    // whether the next turn hears "was not seen".
    await panel.getByRole("button", { name: "Minimize document", exact: true }).click({ timeout: 5_000 }).catch(() => undefined);
    const minimised = await expect(panel)
      .toHaveAttribute("data-open", "false", { timeout: 5_000 })
      .then(() => true)
      .catch(() => false);
    await tracker.checkpoint(page, "minimised before the tall peek");
    const { turn: tall, records: tallRecs } = await tracker.run(page, "reader-tall", { turn: 3 });
    const tallTarget = tall.actions.find((a) => a.is_target);
    const tallPeek = tallTarget ? await pairEvidence(page, tall.session_id, tallTarget.turn_id, tallTarget.target_id, "peek") : null;
    const tallPanel = tallTarget ? await pairEvidence(page, tall.session_id, tallTarget.turn_id, tallTarget.target_id, "panel") : null;
    const line = tallTarget ? await textTurn(page, "receipt-line", "Was a mark from your last answer not seen?") : null;
    await tracker.checkpoint(page, "after the receipt-line turn");
    result.tall_paragraph = {
      target_emitted: Boolean(tallTarget),
      target_id: tallTarget?.target_id ?? null,
      panel_minimised_before: minimised,
      peek: peekDetail(tallRecs[0]?.peek ?? null),
      panel: peekDetail(tallRecs[0]?.panel_followed ?? null),
      peek_receipt: tallPeek,
      panel_receipt: tallPanel,
      next_turn_answer: line,
    };
    mergeReport("long_document", result);
  });

  test("12c. the same passage in two consecutive turns, the second failed", async ({ page }) => {
    test.setTimeout(300_000);
    const tracker = new Tracker("same-passage");
    await newChat(page);
    const { turn: first } = await tracker.run(page, "reader-panel", { attach: PDF_A, turn: 1 });
    const target = first.actions.find((a) => a.is_target);
    const firstRows = target
      ? await waitForRows(page, first.session_id, target.turn_id, target.target_id, { peek: "visible", panel: "visible" })
      : { ok: false, rows: [] };
    // The document is loaded in this page life (the peek shares it, the panel
    // holds it), so only a new page life can fail the same passage: abort the
    // bytes and reload. The replayed turn-1 card cannot draw either, and posts
    // so under turn 1 (its ever_visible must stay true).
    const aborted: string[] = [];
    await page.route(BYTES_RE, async (route) => {
      aborted.push(route.request().url().replace(/^https?:\/\/[^/]+/, ""));
      await route.abort("failed");
    });
    await page.reload();
    await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
    const reloadedAt = Date.now();
    const afterReload = target ? await tracker.reloaded(page, [{ index: 0, target }], reloadedAt) : [];
    const { turn: second, records } = await tracker.run(page, "reader-panel", { turn: 2 });
    const target2 = second.actions.find((a) => a.is_target);
    const secondRows = target2
      ? await waitForRows(page, second.session_id, target2.turn_id, target2.target_id, { peek: "failed", panel: "failed" })
      : { ok: false, rows: [] };
    const line = secondRows.ok ? await textTurn(page, "receipt-line", "Was a mark from your last answer not seen?") : null;
    await tracker.checkpoint(page, "after the receipt-line turn");
    await page.unroute(BYTES_RE);
    const rows = (await fetchReceipts(page, API, second.session_id)).rows ?? [];
    const rowsOf = (turnId: string | undefined) => rows.filter((r) => r.turn_id === turnId);
    mergeReport("same_passage", {
      valid: Boolean(target && target2 && target.target_id === target2.target_id && aborted.length > 0),
      target_id: target?.target_id ?? null,
      same_target_id: Boolean(target && target2 && target.target_id === target2.target_id),
      turn_1: { turn_id: target?.turn_id ?? null, visible_rows_before_reload: firstRows.ok, rows: rowsOf(target?.turn_id) },
      turn_1_card_after_reload: afterReload.map((r) => ({ state: r.state, evidence: r.evidence })),
      turn_2: {
        timings_ms: second.timings_ms,
        actions: second.actions,
        answer: (await storedAssistants(page, second.session_id)).at(-1)?.content?.slice(0, 200) ?? null,
        url: page.url(),
        turn_id: target2?.turn_id ?? null,
        failed_rows: secondRows.ok,
        rows: rowsOf(target2?.turn_id),
        peek: records[0]?.peek?.state ?? null,
        panel: records[0]?.panel?.state ?? null,
      },
      aborted_count: aborted.length,
      next_turn_answer: line,
      ok:
        Boolean(line && line.content === LINE_SEEN) &&
        rowsOf(target?.turn_id).some((r) => r.ever_visible) &&
        rowsOf(target2?.turn_id).length === 2 &&
        rowsOf(target2?.turn_id).every((r) => r.state === "failed" && !r.ever_visible),
    });
  });

  // -- slice C: continuity (spec "Slice C design: continuity", Acceptance (C)) ------------

  test("C1. contents entry: the reader goes to its page and follow stops (slice C)", async ({ page }) => {
    test.setTimeout(300_000);
    await newChat(page);
    const turn = await runTurn(page, "reader-panel", { attach: PDF_NAV, turn: 1 });
    await settledMeasure(page, "panel", 2);
    const panel = page.locator(".dt-viewer-panel");
    const dialog = page.locator('[role="dialog"][data-reader-contents]');
    const contentsButton = panel.getByRole("button", { name: "Contents", exact: true });
    const goneFor = (what: Locator) =>
      expect(what).toHaveCount(0, { timeout: 5_000 }).then(() => true).catch(() => false);

    const start = await readerOn(page, 2);
    const stateStart = await panelState(page);
    const buttons = {
      contents: await contentsButton.count(),
      go_to_page: await panel.getByRole("button", { name: "Go to page", exact: true }).count(),
    };

    await contentsButton.click({ timeout: 5_000 });
    const opened = await expect(dialog).toBeVisible({ timeout: 5_000 }).then(() => true).catch(() => false);
    const listed = (await contentsEntries(page)) ?? [];
    await dialog.locator("button", { hasText: "5.1 Recall" }).click({ timeout: 5_000 });
    const closed = await goneFor(dialog);
    const arrived = await readerOn(page, 5);
    const stateAfter = await panelState(page);

    // Reopened, the current entry is the section the reader is in now.
    await contentsButton.click({ timeout: 5_000 });
    await expect(dialog).toBeVisible({ timeout: 5_000 }).catch(() => undefined);
    const relisted = (await contentsEntries(page)) ?? [];
    await page.keyboard.press("Escape");
    const escaped = await goneFor(dialog);
    const focusReturned = await page.evaluate(() => document.activeElement?.getAttribute("aria-label") === "Contents");

    // Follow stopped: the agent's next target (page 3) is held, and the view stays on page 5.
    const next = await runTurn(page, "reader-page3", { turn: 2 });
    await page.waitForTimeout(2_000);
    const held = await readerOn(page, 5, 3_000);
    const stateHeld = await panelState(page);

    const entriesOk =
      listed.length === NAV_CONTENTS.length &&
      NAV_CONTENTS.every((c, i) => listed[i]?.title === c.title && listed[i]?.page === c.printed);
    const preconditions = {
      panel_open_on_page_2: start.ok && stateStart.open,
      guided_buttons: buttons.contents === 1 && buttons.go_to_page === 1,
      next_target_emitted: next.actions.some((a) => a.is_target && a.locator === 3),
    };
    const result = {
      preconditions,
      valid: Object.values(preconditions).every(Boolean),
      buttons,
      dialog_opened: opened,
      entries: listed,
      entries_ok: entriesOk,
      current_before: listed.find((e) => e.current)?.title ?? null,
      dialog_closed_on_pick: closed,
      header_after: arrived.header.text,
      shares_after: arrived.shares,
      on_page_5: arrived.ok,
      page_2_left: (arrived.shares["2"] ?? 1) < 0.5,
      follow_off_after: stateAfter.followOff,
      current_after: relisted.find((e) => e.current)?.title ?? null,
      escape_closes: escaped,
      focus_returned_to_button: focusReturned,
      agent_target_held: { on_page_5: held.ok, header: held.header.text, chip: stateHeld.chip },
      session_id: turn.session_id,
    };
    mergeReport("contents", {
      ...result,
      ok:
        result.valid &&
        result.dialog_opened &&
        result.entries_ok &&
        result.current_before === "4.1 Episodic Memory" &&
        result.dialog_closed_on_pick &&
        result.on_page_5 &&
        result.header_after === "p. 13 · 5 / 6" &&
        result.page_2_left &&
        result.follow_off_after &&
        result.current_after === "5.1 Recall" &&
        result.escape_closes &&
        result.focus_returned_to_button &&
        result.agent_target_held.on_page_5 &&
        result.agent_target_held.chip?.count === 1,
    });
  });

  test("C1b. page box: a printed number, a #PDF page, a repeated number, out of range (slice C)", async ({ page }) => {
    test.setTimeout(300_000);
    await newChat(page);
    const turn = await runTurn(page, "reader-panel", { attach: PDF_NAV, turn: 1 });
    await settledMeasure(page, "panel", 2);
    const panel = page.locator(".dt-viewer-panel");
    const box = page.locator('[role="dialog"][data-reader-page-box]');
    const steps: Array<Record<string, unknown>> = [];
    const start = await readerOn(page, 2);

    const typeInBox = async (typed: string) => {
      if (!(await box.count())) await panel.getByRole("button", { name: "Go to page", exact: true }).click({ timeout: 5_000 });
      await expect(box).toBeVisible({ timeout: 5_000 });
      await box.getByRole("textbox", { name: "Page", exact: true }).fill(typed);
      await box.getByRole("button", { name: "Go", exact: true }).click({ timeout: 5_000 });
    };
    const hint = async () => {
      if (!(await box.count())) await panel.getByRole("button", { name: "Go to page", exact: true }).click({ timeout: 5_000 });
      await expect(box).toBeVisible({ timeout: 5_000 });
      return ((await box.locator("p").first().textContent()) ?? "").trim();
    };
    /** A number that moves the reader: the page it lands on, by the header and the harness's geometry. */
    const goes = async (typed: string, want: number, printed: string) => {
      await typeInBox(typed);
      const arrived = await readerOn(page, want);
      const closed = await expect(box).toHaveCount(0, { timeout: 5_000 }).then(() => true).catch(() => false);
      steps.push({
        typed,
        want_pdf_page: want,
        header: arrived.header.text,
        on_page: arrived.ok,
        closed_after_go: closed,
        ok: arrived.ok && closed && arrived.header.printed === printed,
      });
    };
    /** A repeated printed number: both pages are offered, nothing moves until one is chosen. */
    const chooses = async (typed: string, offered: number[], pick: number, printed: string) => {
      const before = await readerHeader(page);
      await typeInBox(typed);
      const prompt = box.getByText(`Page ${typed} is printed more than once. Which one?`);
      const promptShown = await expect(prompt).toBeVisible({ timeout: 5_000 }).then(() => true).catch(() => false);
      const choices = await box.getByRole("button", { name: /^PDF page \d+/ }).evaluateAll((els) =>
        els.map((el) => ({
          label: (el.querySelectorAll("span")[0]?.textContent ?? "").trim(),
          section: (el.querySelectorAll("span")[1]?.textContent ?? "").trim(),
        })),
      );
      await page.waitForTimeout(500);
      const unmoved = (await readerHeader(page)).pdf === before.pdf;
      await box.getByRole("button", { name: new RegExp(`^PDF page ${pick}\\b`) }).click({ timeout: 5_000 });
      const arrived = await readerOn(page, pick);
      steps.push({
        typed,
        offered_pdf_pages: offered,
        picked: pick,
        choices,
        prompt_shown: promptShown,
        unmoved_until_picked: unmoved,
        header: arrived.header.text,
        on_page: arrived.ok,
        ok:
          promptShown &&
          unmoved &&
          JSON.stringify(choices.map((c) => c.label)) === JSON.stringify(offered.map((n) => `PDF page ${n}`)) &&
          choices.every((c) => c.section.length > 0) &&
          arrived.ok &&
          arrived.header.printed === printed,
      });
    };
    /** A number that names no page: it says so and moves nothing. */
    const refuses = async (typed: string, message: RegExp) => {
      const before = await readerHeader(page);
      const scrollBefore = (await panelState(page)).scrollTop;
      await typeInBox(typed);
      const alert = box.getByRole("alert");
      const shown = await expect(alert).toBeVisible({ timeout: 5_000 }).then(() => true).catch(() => false);
      const text = shown ? ((await alert.textContent()) ?? "").trim() : "";
      await page.waitForTimeout(600);
      const after = await readerHeader(page);
      const scrollAfter = (await panelState(page)).scrollTop;
      const stillOpen = (await box.count()) === 1;
      steps.push({
        typed,
        alert: text,
        header_before: before.text,
        header_after: after.text,
        scroll_before: scrollBefore,
        scroll_after: scrollAfter,
        ok: shown && message.test(text) && after.pdf === before.pdf && Math.abs((scrollAfter ?? 0) - (scrollBefore ?? 0)) <= 8 && stillOpen,
      });
    };

    const hintText = await hint();
    await goes("14", 6, "14");
    const followOffAfterFirst = (await panelState(page)).followOff;
    await chooses("12", [2, 4], 2, "12");
    await chooses("13", [3, 5], 5, "13");
    await goes("#4", 4, "12");
    await goes("11", 1, "11");
    await goes("3", 3, "13");
    await refuses("99", /There is no page 99 in this document\. PDF pages run from 1 to 6\./);
    await refuses("#7", /There is no page 7 in this document\. PDF pages run from 1 to 6\./);
    await refuses("page two", /Type a page number, or # and a PDF page number\./);
    // A page box left open while the agent keeps working is not asserted here; Escape closes it.
    await page.keyboard.press("Escape");
    const escaped = await expect(box).toHaveCount(0, { timeout: 5_000 }).then(() => true).catch(() => false);

    const preconditions = { panel_open_on_page_2: start.ok, session: Boolean(turn.session_id) };
    mergeReport("page_box", {
      preconditions,
      valid: Object.values(preconditions).every(Boolean),
      hint: hintText,
      steps,
      follow_off_after_first_move: followOffAfterFirst,
      escape_closes: escaped,
      ok:
        Object.values(preconditions).every(Boolean) &&
        /printed page number/i.test(hintText) &&
        followOffAfterFirst &&
        steps.length === 9 &&
        steps.every((s) => s.ok === true) &&
        escaped,
    });
  });

  test("C2. continue reading: reload, the chip offers the page the user left, one click reopens it (slice C)", async ({ page }) => {
    test.setTimeout(300_000);
    await newChat(page);
    const turn = await runTurn(page, "reader-panel", { attach: PDF_NAV, turn: 1 });
    await settledMeasure(page, "panel", 2);
    const sid = turn.session_id;
    const panel = page.locator(".dt-viewer-panel");
    const target = turn.actions.find((a) => a.is_target);

    // An agent jump is never stored (F2 rule 4): wait past the 1.2 s write delay.
    await page.waitForTimeout(2_500);
    const agentOnly = await storedDocumentSession(page, sid, (v) => v === null, 3_000);

    // The user reads on: a contents entry (page 6), then the wide view.
    await panel.getByRole("button", { name: "Contents", exact: true }).click({ timeout: 5_000 });
    await page.locator('[role="dialog"][data-reader-contents]').locator("button", { hasText: "5.2 Recognition" }).click({ timeout: 5_000 });
    const onSix = await readerOn(page, 6);
    const afterPage = await storedDocumentSession(
      page,
      sid,
      (v) => v?.locator === 6 && v?.presentation === "focused",
    );
    await panel.getByRole("button", { name: "Wide view", exact: true }).click({ timeout: 5_000 });
    const stored = await storedDocumentSession(
      page,
      sid,
      (v) => v?.locator === 6 && v?.presentation === "workspace",
    );
    const wideBefore = await panel.getByRole("button", { name: "Back to side panel", exact: true }).count();

    // Reload the conversation: the document is not open, the chip is offered, never auto-opened.
    await page.reload();
    await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
    const chip = page.locator("[data-continue-reading-chip]");
    const chipShown = await expect(chip).toBeVisible({ timeout: 20_000 }).then(() => true).catch(() => false);
    const chipInfo = chipShown
      ? await chip.evaluate((el) => ({
          material_id: el.getAttribute("data-material-id"),
          page: el.getAttribute("data-page"),
          text: (el.querySelector("button")?.textContent ?? "").replace(/\s+/g, " ").trim(),
          bottom: Math.round(el.getBoundingClientRect().bottom),
        }))
      : null;
    const composerTop = await composerOf(page).evaluate((el) => Math.round(el.getBoundingClientRect().top));
    await page.waitForTimeout(1_500);
    const beforeClick = await panelState(page);

    // One click: the document reopens at that page and size.
    let clickedAt = 0;
    if (chipShown) {
      clickedAt = Date.now();
      await chip.getByRole("button", { name: /^Continue reading/ }).click({ timeout: 5_000 });
    }
    const reopened = await expect(panel).toHaveAttribute("data-open", "true", { timeout: 15_000 }).then(() => true).catch(() => false);
    const onSixAgain = await readerOn(page, 6, 15_000);
    const reopenedMs = clickedAt ? Date.now() - clickedAt : null;
    const wideAfter = await panel.getByRole("button", { name: "Back to side panel", exact: true }).count();
    const chipGone = await expect(chip).toHaveCount(0, { timeout: 5_000 }).then(() => true).catch(() => false);

    // A user close clears the record: the next reload offers nothing.
    await panel.getByRole("button", { name: "Close tab", exact: true }).first().click({ timeout: 5_000 }).catch(() => undefined);
    const cleared = await storedDocumentSession(page, sid, (v) => v === null);
    await page.reload();
    await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
    await page.waitForTimeout(3_000);
    const chipAfterClose = await chip.count();

    const preconditions = {
      agent_target_emitted: Boolean(target),
      agent_jump_not_stored: agentOnly.reached,
      user_moved_to_page_6: onSix.ok,
    };
    const result = {
      preconditions,
      valid: Object.values(preconditions).every(Boolean),
      stored_after_page: afterPage.value,
      stored: stored.value,
      wide_before_reload: wideBefore === 1,
      chip: chipInfo,
      chip_above_composer: chipInfo ? chipInfo.bottom <= composerTop : false,
      // The panel itself may be open (on Activity, as the browser remembered it); no document stage is.
      not_auto_opened: !beforeClick.hasDocument,
      panel_open_before_click: beforeClick.open,
      reopened,
      reader_header_after: onSixAgain.header.text,
      reader_on_page_6: onSixAgain.ok,
      wide_after_click: wideAfter === 1,
      chip_gone_after_click: chipGone,
      click_to_reader_on_page_ms: reopenedMs,
      cleared_by_close: cleared.reached,
      chip_after_close_and_reload: chipAfterClose,
      session_id: sid,
    };
    mergeReport("continue_reading", {
      ...result,
      ok:
        result.valid &&
        afterPage.reached &&
        stored.reached &&
        stored.value?.material_id === target?.material_id &&
        result.wide_before_reload &&
        chipShown &&
        chipInfo?.material_id === target?.material_id &&
        chipInfo?.page === "14" &&
        /Continue reading .* · p\. 14$/.test(chipInfo?.text ?? "") &&
        result.chip_above_composer &&
        result.not_auto_opened &&
        reopened &&
        result.reader_on_page_6 &&
        onSixAgain.header.text === "p. 14 · 6 / 6" &&
        result.wide_after_click &&
        chipGone &&
        result.cleared_by_close &&
        chipAfterClose === 0,
    });
  });

  test("C2b. continue reading after the user scrolled: the page they stopped on, never the agent's (slice C)", async ({ page }) => {
    test.setTimeout(300_000);
    await newChat(page);
    const turn = await runTurn(page, "reader-panel", { attach: PDF_NAV, turn: 1 });
    await settledMeasure(page, "panel", 2);
    const sid = turn.session_id;
    const panel = page.locator(".dt-viewer-panel");
    const target = turn.actions.find((a) => a.is_target);

    // The user takes over with the wheel and reads on, past the agent's page 2.
    const tookOver = await userScrollPanel(page, 2, 700);
    const box = (await measureSurface(page, "panel", 2)).scroller?.rect;
    if (box) {
      await page.mouse.move(box.x + box.w / 2, box.y + box.h / 2);
      for (let i = 0; i < 2; i += 1) {
        await page.mouse.wheel(0, 700);
        await page.waitForTimeout(250);
      }
    }
    await page.waitForTimeout(1_500);
    const header = await readerHeader(page);
    const shares = await unitShares(page);
    const left = header.pdf ?? 0;
    const stored = await storedDocumentSession(page, sid, (v) => v?.locator === left && left > 0);
    const printed = NAV_CONTENTS[left - 1]?.printed ?? "";

    await page.reload();
    await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
    const chip = page.locator("[data-continue-reading-chip]");
    const chipShown = await expect(chip).toBeVisible({ timeout: 20_000 }).then(() => true).catch(() => false);
    const chipInfo = chipShown
      ? await chip.evaluate((el) => ({
          material_id: el.getAttribute("data-material-id"),
          page: el.getAttribute("data-page"),
          text: (el.querySelector("button")?.textContent ?? "").replace(/\s+/g, " ").trim(),
        }))
      : null;
    if (chipShown) await chip.getByRole("button", { name: /^Continue reading/ }).click({ timeout: 5_000 });
    const reopened = await expect(panel).toHaveAttribute("data-open", "true", { timeout: 15_000 }).then(() => true).catch(() => false);
    const back = await readerOn(page, left, 15_000);

    const preconditions = {
      agent_target_emitted: Boolean(target),
      user_took_over: tookOver,
      moved_past_the_agent_page: left > 2,
    };
    mergeReport("continue_reading_scrolled", {
      preconditions,
      valid: Object.values(preconditions).every(Boolean),
      header_when_left: header.text,
      shares_when_left: shares,
      stored: stored.value,
      chip: chipInfo,
      reopened,
      reader_header_after: back.header.text,
      reader_on_left_page: back.ok,
      session_id: sid,
      ok:
        Object.values(preconditions).every(Boolean) &&
        stored.reached &&
        stored.value?.material_id === target?.material_id &&
        stored.value?.presentation === "focused" &&
        (shares[String(left)] ?? 0) >= 0.3 &&
        chipShown &&
        chipInfo?.page === printed &&
        chipInfo?.text === `Continue reading memory_textbook_navigable · p. ${printed}` &&
        reopened &&
        back.ok &&
        back.header.printed === printed,
    });
  });

  test("C3. evidence in this conversation: the turn's targets with the measured receipt state, and a row opens on its passage (slice C)", async ({ page }) => {
    test.setTimeout(600_000);
    const tracker = new Tracker("evidence");
    const anchorRequests: string[] = [];
    page.on("request", (req) => {
      if (/\/api\/reading\/anchors\//.test(req.url())) anchorRequests.push(req.url().replace(/^https?:\/\/[^/]+/, ""));
    });
    await newChat(page);
    // Three turns while the document loads: two passages seen on cards, then a bare jump (no passage, no receipt).
    const measured = new Map<string, DomState[]>();
    const note = (id: string, state: DomState | null) => {
      if (state) measured.set(id, [...(measured.get(id) ?? []), state]);
    };
    const first = await tracker.run(page, "reader-peek", { attach: PDF_NAV, turn: 1 }, { counts: false });
    const second = await tracker.run(page, "reader-page3-peek", { turn: 2 }, { counts: false });
    const third = await tracker.run(page, "reader-bare", { turn: 3 }, { counts: false });
    const t1 = first.turn.actions.find((a) => a.is_target);
    const t2 = second.turn.actions.find((a) => a.is_target);
    const bare = third.turn.actions.find((a) => a.reader_action === "goto" && !a.is_target);
    for (const rec of [...first.records, ...second.records]) {
      note(rec.target_id, rec.peek?.state ?? null);
      note(rec.target_id, rec.panel?.state ?? null);
    }

    // From here the PDF bytes fail (as in 12c); the page reloads, so the old cards fail too,
    // and a heading is marked on a card that cannot draw.
    const aborted: string[] = [];
    await page.route(BYTES_RE, async (route) => {
      aborted.push(route.request().url().replace(/^https?:\/\/[^/]+/, ""));
      await route.abort("failed");
    });
    await page.reload();
    await expect(composerOf(page)).toBeVisible({ timeout: 120_000 });
    const reloadedAt = Date.now();
    if (t1 && t2) {
      const after = await tracker.reloaded(
        page,
        [{ index: 0, target: t1 }, { index: 1, target: t2 }],
        reloadedAt,
      );
      note(t1.target_id, after[0]?.state ?? null);
      note(t2.target_id, after[1]?.state ?? null);
    }
    const fourth = await tracker.run(page, "reader-heading", { turn: 4 }, { counts: false });
    const t4 = fourth.turn.actions.find((a) => a.is_target);
    for (const rec of fourth.records) note(rec.target_id, rec.peek?.state ?? null);
    await page.unroute(BYTES_RE);
    const sid = fourth.turn.session_id;

    // What the harness measured, and what the server stored, for each passage.
    const server = (await fetchReceipts(page, API, sid)).rows ?? [];
    const serverSeen = (id: string) => {
      const rows = server.filter((r) => r.target_id === id);
      return rows.length === 0 ? "unconfirmed" : rows.some((r) => r.ever_visible || r.state === "visible") ? "seen" : "not_seen";
    };
    const harnessSeen = (id: string) => {
      const states = measured.get(id) ?? [];
      return states.length === 0 ? "unconfirmed" : states.includes("visible") ? "seen" : "not_seen";
    };
    // Newest first: the heading (turn 4), the bare page (turn 3), the page-3 passage, the page-2 passage.
    const expected = [
      { what: "heading", id: t4?.target_id ?? "", page: 2 },
      { what: "bare page", id: bare?.target_id ?? "", page: 2 },
      { what: "page 3 passage", id: t2?.target_id ?? "", page: 3 },
      { what: "page 2 passage", id: t1?.target_id ?? "", page: 2 },
    ];

    // The Activity panel, opened from the chat header.
    const panel = page.locator(".dt-viewer-panel");
    await page.getByRole("button", { name: "Activity", exact: true }).first().click({ timeout: 5_000 });
    await expect(panel).toHaveAttribute("data-open", "true", { timeout: 10_000 }).catch(() => undefined);
    const readRows = () =>
      page.evaluate(() =>
        Array.from(document.querySelectorAll(".dt-viewer-panel [data-evidence-seen]")).map((el) => ({
          seen: el.getAttribute("data-evidence-seen") ?? "",
          text: (el.closest("li")?.textContent ?? "").replace(/\s+/g, " ").trim(),
        })),
      );
    let rows = await readRows();
    await expect
      .poll(async () => {
        rows = await readRows();
        return rows.length === expected.length && rows.every((r, i) => r.seen === harnessSeen(expected[i].id));
      }, { timeout: 20_000, intervals: [250, 500, 1_000] })
      .toBe(true)
      .catch(() => undefined);
    const listShown = rows.map((r) => ({ ...r }));

    // Open rows: each lands on its page, the passage drawn and visible (the harness's own judgment).
    const rowButton = (i: number) =>
      panel.locator("li", { has: page.locator("[data-evidence-seen]") }).nth(i).getByRole("button").first();
    const toActivity = async () => {
      await panel.getByRole("button", { name: "Activity", exact: true }).first().click({ timeout: 5_000 });
      await expect(panel.locator("[data-evidence-seen]").first()).toBeVisible({ timeout: 10_000 });
    };
    const opens: Array<Record<string, unknown>> = [];
    for (const index of [2, 3, 0, 1]) {
      const want = expected[index];
      const requestsBefore = anchorRequests.length;
      const clickedAt = Date.now();
      await rowButton(index).click({ timeout: 5_000 });
      const reader = await readerOn(page, want.page, 15_000);
      const anchored = want.what !== "bare page";
      const judged = anchored
        ? await judgeTarget(page, "panel", want.page, -1, want.id, { arrivedAt: clickedAt })
        : null;
      opens.push({
        row: index,
        what: want.what,
        page: want.page,
        header: reader.header.text,
        on_page: reader.ok,
        resolver_requests: anchorRequests.slice(requestsBefore),
        state: judged?.state ?? null,
        visible: judged?.result.visible ?? null,
        spans: judged?.result.measure.spans.length ?? null,
        evidence: judged?.result.evidence ?? null,
        ok:
          reader.ok &&
          anchorRequests.length > requestsBefore &&
          anchorRequests.slice(requestsBefore).every((u) => u.includes("%23")) &&
          (anchored ? judged?.state === "visible" && judged.result.visible && judged.result.measure.spans.length > 0 : true),
      });
      await toActivity();
    }
    // Observed, not asserted: the list as the Activity view mounts again (receipts are read again
    // on each mount), then once it settles, after the user has looked at the failed heading.
    const remount = await readRows();
    let afterOpen = remount;
    await expect
      .poll(async () => {
        afterOpen = await readRows();
        return afterOpen.some((r) => r.seen !== "unconfirmed");
      }, { timeout: 10_000, intervals: [100, 250, 500] })
      .toBe(true)
      .catch(() => undefined);

    const preconditions = {
      targets_emitted: Boolean(t1 && t2 && t4 && bare),
      bytes_aborted: aborted.length > 0,
      heading_card_failed: fourth.records[0]?.peek?.state === "failed",
      four_rows_expected: expected.every((e) => e.id !== ""),
    };
    const states = expected.map((e) => ({ what: e.what, harness: harnessSeen(e.id), server: serverSeen(e.id), measured: measured.get(e.id) ?? [] }));
    // Each row names its page (printed, with the PDF page) and kind, newest first.
    const textOk = [
      /p\. 12 \(PDF 2\) · Heading · 4\.1 Episodic Memory/,
      /p\. 12 \(PDF 2\)Unconfirmed$/,
      /p\. 13 \(PDF 3\) · Definition · 4\.2 Semantic Memory/,
      /p\. 12 \(PDF 2\) · Definition · 4\.1 Episodic Memory/,
    ].map((re, i) => re.test(listShown[i]?.text ?? ""));
    mergeReport("evidence", {
      preconditions,
      valid: Object.values(preconditions).every(Boolean),
      session_id: sid,
      rows: listShown,
      states,
      row_text_ok: textOk,
      opens,
      list_on_remount: remount,
      after_open: afterOpen,
      anchor_requests: anchorRequests,
      ok:
        Object.values(preconditions).every(Boolean) &&
        listShown.length === 4 &&
        textOk.every(Boolean) &&
        states.every((s, i) => s.harness === s.server && listShown[i]?.seen === s.harness) &&
        // All three states are on screen, so each label is exercised.
        new Set(listShown.map((r) => r.seen)).size === 3 &&
        opens.length === 4 &&
        opens.every((o) => o.ok === true),
    });
  });

  test("13. aggregate (and LD_HARNESS_ASSERT)", async () => {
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

    // Receipts against the DOM, over every case (criteria 1-2).
    const agreementByCase = (report.agreement ?? {}) as Record<string, PairResult[]>;
    const pairs = Object.values(agreementByCase).flat();
    const agreement = {
      ...tally(pairs),
      by_case: Object.fromEntries(Object.entries(agreementByCase).map(([k, v]) => [k, tally(v)])),
      states_agreeing: Object.fromEntries(
        DOM_STATES.map((s) => [s, pairs.filter((p) => p.agree && p.dom_state === s).length]),
      ),
      disagreements: pairs
        .filter((p) => !p.agree)
        .map((p) => ({
          case: p.case,
          checkpoint: p.checkpoint,
          turn_id: p.turn_id,
          target_id: p.target_id,
          surface: p.surface,
          reason: p.reason,
          server: p.server,
        })),
    };
    const postsByCase = (report.receipt_posts ?? {}) as Record<string, Post[]>;
    const line = (report.next_turn_line ?? {}) as Record<string, { ok?: boolean; valid?: boolean }>;
    const toolbar = (report.toolbar ?? {}) as Record<string, { ok?: boolean; inside?: boolean }>;
    const longDoc = (report.long_document ?? {}) as Record<string, Record<string, unknown>>;
    const samePassage = (report.same_passage ?? {}) as { ok?: boolean; valid?: boolean };
    const tallParagraph = (report.tall_paragraph ?? {}) as { peek?: { state?: string; visible_fraction?: number } | null };
    const states = Object.fromEntries(
      ["state_drawn_panel", "state_hidden_minimise", "state_hidden_tab", "state_drawn_peek"].map((k) => {
        const v = (report[k] ?? {}) as { valid?: boolean; dom_state?: string | null };
        return [k, { valid: v.valid ?? "not_run", dom_state: v.dom_state ?? null }];
      }),
    );

    const aggregate = {
      peek: rate(counted.map((r) => r.peek)),
      panel: rate(counted.map((r) => r.panel)),
      panel_focused: rate(counted.filter((r) => r.presentation === "focused").map((r) => r.panel)),
      panel_wide: rate(counted.filter((r) => r.presentation === "workspace").map((r) => r.panel)),
      peek_of_peek_requests: rate(counted.filter((r) => r.presentation === "peek").map((r) => r.peek)),
      // Peek targets an open panel followed: receipts only, outside the baseline counts.
      panel_followed_peek_requests: rate(all.map((r) => r.panel_followed ?? null)),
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
        follow_resumed_on_reopen: steps.length > 0 && steps.every((s) => s.follow_resumed === true),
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
        S2c_close_then_focused: violation((report.S2c as { violation?: unknown } | undefined)?.violation),
        S2d_minimise_then_reopen: violation((report.S2d as { violation?: unknown } | undefined)?.violation),
        S3: violation((report.S3 as { violation?: unknown } | undefined)?.violation),
        S4_clean: violation(s4.clean?.violation),
        S4_after_user_scroll: violation(s4.after_user_scroll?.violation),
      },
      control: {
        S2c_card_shows_passage: (report.S2c as { card_shows_passage?: boolean } | undefined)?.card_shows_passage ?? "not_run",
        S2d_chip: (report.S2d as { chip_ok?: boolean } | undefined)?.chip_ok ?? "not_run",
        S2d_chip_seen: (report.S2d as { chip?: unknown } | undefined)?.chip ?? null,
        chip: (() => {
          const c = (report.chip ?? {}) as Record<string, unknown>;
          return {
            valid: c.valid ?? "not_run",
            one: c.after_one ?? null,
            two: c.after_two ?? null,
            show: c.show ?? null,
            back: c.back ?? null,
            ok: c.ok ?? "not_run",
          };
        })(),
      },
      states,
      agreement,
      // The client's posts from the network: evidence, outside every count.
      receipt_posts: summarisePosts(Object.values(postsByCase).flat()),
      next_turn_line: {
        a_failed_then_line: line.a_failed?.ok ?? "not_run",
        a_valid: line.a_failed?.valid ?? "not_run",
        b_visible_then_no_line: line.b_visible?.ok ?? "not_run",
        c_two_turns_later_no_line: line.c_two_turns_later?.ok ?? "not_run",
      },
      toolbar: { side: toolbar.side?.ok ?? "not_run", wide: toolbar.wide?.ok ?? "not_run" },
      // Criterion 10: "Ask about this" in chat, cases (a)-(e) of case 11.
      ask_about_this: Object.fromEntries(
        ["a", "b", "c", "d", "e"].map((k) => [
          k,
          ((report.ask_about_this ?? {}) as Record<string, { ok?: boolean }>)[k]?.ok ?? "not_run",
        ]),
      ),
      // Reported, not asserted: the coordinator's additional coverage.
      long_document: {
        deep_visible_after_each_change: longDoc.deep?.visible_after_each_change ?? "not_run",
        cross_page_peek: (longDoc.cross_page?.peek as { state?: string } | undefined)?.state ?? null,
        tall_peek: (longDoc.tall_paragraph?.peek as { state?: string } | undefined)?.state ?? null,
        tall_next_turn_answer: (longDoc.tall_paragraph?.next_turn_answer as { content?: string } | undefined)?.content ?? null,
      },
      paragraph_peek: tallParagraph.peek ?? null,
      same_passage: { valid: samePassage.valid ?? "not_run", ok: samePassage.ok ?? "not_run" },
      // Slice C (continuity): cases C1, C1b, C2, C3.
      slice_c: Object.fromEntries(
        (["contents", "page_box", "continue_reading", "continue_reading_scrolled", "evidence"] as const).map((k) => {
          const v = (report[k] ?? {}) as { valid?: boolean; ok?: boolean };
          return [k, { valid: v.valid ?? "not_run", ok: v.ok ?? "not_run" }];
        }),
      ),
      page_errors: errors.slice(0, 20),
    };
    report.aggregate = aggregate;
    report.finished_at = new Date().toISOString();
    writeReport(report);
    const { disagreements, ...summary } = agreement;
    console.log(
      `[living-document] report: ${REPORT_PATH}\n${JSON.stringify({ ...aggregate, agreement: { ...summary, disagreements: disagreements.length } }, null, 2)}`,
    );

    if (!ASSERT) return;
    const full = (r: { targets: number; drawn: number; visible: number }, key: "drawn" | "visible") =>
      r.targets >= 8 && r[key] === r.targets;
    expect.soft(full(aggregate.peek, "drawn"), "criterion 3: drawn N of N on the peek, N >= 8").toBe(true);
    expect.soft(full(aggregate.panel, "drawn"), "criterion 3: drawn N of N on the panel, N >= 8").toBe(true);
    for (const key of ["to_wide", "back_to_side", "reopened"] as const) {
      expect.soft(full(aggregate.presentation_changes[key], "visible"), `criterion 4: visible after ${key}`).toBe(true);
    }
    expect.soft(forced.length >= 10 && forced.every((r) => r.panel?.visible), "criterion 0: forced first-visit orderings N of N, N >= 10").toBe(true);
    // Criterion 5, with slice B's control cases (S2 asserted since slice B).
    for (const [key, v] of Object.entries(aggregate.violations)) {
      expect.soft(v, `criterion 5: no control violation in ${key}`).toBe(0);
    }
    expect.soft(aggregate.control.S2c_card_shows_passage, "slice B: after a close, the card shows the passage").toBe(true);
    expect.soft(aggregate.control.S2d_chip, "slice B: reopened on page X, the chip offers page Y with count 1").toBe(true);
    expect.soft(
      aggregate.presentation_changes.follow_resumed_on_reopen,
      "owner decision: a reopen with nothing held resumes following (no Follow pill)",
    ).toBe(true);
    expect.soft(aggregate.control.chip.ok, "slice B: the chip's page and count, Show, Back (F2 rules 2-3)").toBe(true);
    // Criteria 1-2: every (target, surface) either side reported, on every case.
    expect.soft(agreement.measured, "criterion 1: the harness measured receipts-bearing pairs").toBeGreaterThan(0);
    expect.soft(agreement.recorded, "criterion 1: a receipt for every (target, surface) the harness measured").toBe(agreement.measured);
    expect.soft(agreement.agree, `criterion 2: receipts agree with the DOM (${JSON.stringify(agreement.disagreements.slice(0, 5))})`).toBe(agreement.pairs);
    // A case that silently went invalid must not leave a state untested.
    for (const s of DOM_STATES) {
      expect.soft(agreement.states_agreeing[s], `criterion 2: at least one agreeing pair in state ${s}`).toBeGreaterThan(0);
    }
    for (const [key, v] of Object.entries(states)) {
      expect.soft(v.valid, `state case ${key} reached its precondition`).toBe(true);
    }
    // Criteria 6/7 in the browser.
    expect.soft(aggregate.next_turn_line.a_valid, "criterion 7a: the failed case aborted the PDF bytes").toBe(true);
    expect.soft(aggregate.next_turn_line.a_failed_then_line, "criterion 7a: a failed, never-seen target gives the next turn a line").toBe(true);
    expect.soft(aggregate.next_turn_line.b_visible_then_no_line, "criterion 7b: a seen target gives no line").toBe(true);
    expect.soft(aggregate.next_turn_line.c_two_turns_later_no_line, "criterion 7c: only the immediately previous turn counts").toBe(true);
    // The same passage in two turns, the second failed: the line is for the second only.
    expect.soft(aggregate.same_passage.valid, "criterion 7: same passage twice, the second aborted").toBe(true);
    expect.soft(aggregate.same_passage.ok, "criterion 7: per-turn receipts for one passage, and a line for the failed turn").toBe(true);
    // Criterion 9.
    expect.soft(aggregate.toolbar.side, "criterion 9: the selection toolbar is on screen in the side panel").toBe(true);
    expect.soft(aggregate.toolbar.wide, "criterion 9: the selection toolbar is on screen in wide view").toBe(true);
    // Criterion 10 (the browser half; the live "answer starts from it" run is separate).
    const askCases: Record<string, string> = {
      a: "the chip shows the passage and page, the draft survives, Ask focuses the composer, the bubble quotes it, the answer starts from the selection",
      b: "the request carries reading_material_id (the panel's document) and reading_viewport.selection with its locator",
      c: "the chip clears after the send, and the next turn's request carries no passage (no bubble quote)",
      d: "after Ask, a minimised panel leaves the chip visible above the composer",
      e: "a passage asked in one conversation never reaches a new one",
    };
    for (const [key, what] of Object.entries(askCases)) {
      expect.soft(aggregate.ask_about_this[key], `criterion 10 (${key}): ${what}`).toBe(true);
    }
    // Slice C, acceptance (C): the four browser cases.
    const sliceC: Record<string, string> = {
      contents: "C1: a contents entry takes the reader to its page, the current entry is marked, follow stops (the agent's next target is held)",
      page_box: "C1b: a printed number and a #PDF page each land on the right page; a repeated printed number offers both; out of range and junk move nothing",
      continue_reading: "C2: after a reload the chip shows the page the user left, one click reopens the document at that page and size, a close clears it",
      continue_reading_scrolled: "C2b: after the user scrolled on past the agent's page, the chip offers the page they stopped on and a click reopens it there",
      evidence: "C3: the evidence list shows the turn's targets with the receipt state the harness measured, and opening a row lands on the passage, visible",
    };
    for (const [key, what] of Object.entries(sliceC)) {
      expect.soft(aggregate.slice_c[key as keyof typeof aggregate.slice_c].valid, `slice C (${key}) reached its preconditions`).toBe(true);
      expect.soft(aggregate.slice_c[key as keyof typeof aggregate.slice_c].ok, `slice C (${key}): ${what}`).toBe(true);
    }
  });
});
