import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

import { expect, type Page } from "@playwright/test";

import { classify, Ledger, PAINT_BOUND_MS, reconcile, type DomState, type PairResult } from "./living-document-agreement";
import { judge, measureSurface, type Surface, type SurfaceResult } from "./living-document-measure";

/**
 * Helpers for the sources harness (spec/egm/living_document_sources_milestone.md,
 * criteria 13a-e): two fixture PDFs in one chat, the scripted gotos that name
 * `document` (deeptutor/testing/turn_fixture.py), tabs, citation links and the
 * `[[e2e:sources-echo]]` reply. The receipts spec keeps its own copies of the page
 * helpers; this module is the sources spec's. Nothing here asserts a criterion: a
 * helper returns what it saw (a missing tab or chip is a value, not a throw), so a
 * run on code without the feature still reports.
 */
export const FIXTURE_ENABLED = process.env.DEEPTUTOR_TURN_E2E_FIXTURE === "1";
export const API = process.env.E2E_API_BASE || "http://127.0.0.1:8011";
export const PDF_DIR = process.env.E2E_LD_PDF_DIR || "";
export const ASSERT = process.env.LD_HARNESS_ASSERT === "1";
/** d1 is the memory textbook (attached first), d2 the probability notes (attached second). */
export const PDF_MEMORY = path.join(PDF_DIR, "memory_textbook.pdf");
export const PDF_NOTES = path.join(PDF_DIR, "probability_notes.pdf");
export const PROMPT = "Show me where this is defined in the document.";

export type Handle = "d1" | "d2";
export const HANDLES: readonly Handle[] = ["d1", "d2"];

/** The material id of a PDF: the first 16 hex digits of the sha256 of its bytes (ReadingStore). */
export function materialIdOf(file: string): string {
  return createHash("sha256").update(readFileSync(file)).digest("hex").slice(0, 16);
}

/** The attachment order's reading of the handles (what a session with no stored list means by d1 and d2). */
export function attachOrderMaterials(): Record<Handle, string> {
  return { d1: materialIdOf(PDF_MEMORY), d2: materialIdOf(PDF_NOTES) };
}

/** The first words of each scripted final text: a substring, so a linkified citation still matches. */
export const D1_FINAL = "I marked the definition of episodic memory in the first document";
export const D2_FINAL = "I marked the statement of Bayes theorem in the second document";

export type SourceScript = { document: Handle; page: number; presentation: "peek" | "focused"; final: string };

/** What each source marker asks for (mirrors turn_fixture.READER_SCRIPTS). */
export const SCRIPTS = {
  "reader-d1-panel": { document: "d1", page: 2, presentation: "focused", final: D1_FINAL },
  "reader-d1-peek": { document: "d1", page: 2, presentation: "peek", final: D1_FINAL },
  "reader-d2-panel": { document: "d2", page: 3, presentation: "focused", final: D2_FINAL },
  "reader-d2-peek": { document: "d2", page: 3, presentation: "peek", final: D2_FINAL },
  // The same call as reader-d2-peek, citing `[p.3]`: the form today's chat links.
  "reader-d2-bare": { document: "d2", page: 3, presentation: "peek", final: D2_FINAL },
} as const satisfies Record<string, SourceScript>;
export type SourceMarker = keyof typeof SCRIPTS;

// -- the report (its own file: the receipts spec owns living-document-receipts.json) ----

export const REPORT_PATH = path.join(process.cwd(), "test-results", "living-document-sources.json");

export function readReport(): Record<string, unknown> {
  try {
    return JSON.parse(readFileSync(REPORT_PATH, "utf8")) as Record<string, unknown>;
  } catch {
    return {};
  }
}

export function writeReport(report: Record<string, unknown>): void {
  mkdirSync(path.dirname(REPORT_PATH), { recursive: true });
  writeFileSync(REPORT_PATH, `${JSON.stringify(report, null, 2)}\n`, "utf8");
}

export function mergeReport(key: string, value: unknown): void {
  const report = readReport();
  report[key] = value;
  writeReport(report);
}

// -- page helpers ---------------------------------------------------------------------

/** The chat composer: a textarea outside the document panel (whose Activity landing has its own input). */
export function composerOf(page: Page) {
  return page.locator("textarea:not(.dt-viewer-panel textarea)").last();
}

export function sessionIdOf(page: Page): string | null {
  const match = /\/chat\/([^/?#]+)/.exec(page.url());
  return match ? decodeURIComponent(match[1]) : null;
}

/** A new chat as a new user would see it: browser storage cleared, so no panel state carries over. */
export async function newChat(page: Page): Promise<void> {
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

export async function attach(page: Page, file: string): Promise<void> {
  await page.locator('input[type="file"]').first().setInputFiles(file);
  await expect(page.getByText(path.basename(file)).first()).toBeVisible({ timeout: 15_000 });
}

let sendCounter = 0;

/** Send a prompt and wait for its user bubble and, for a draft, the assigned session. */
export async function send(page: Page, text: string): Promise<number> {
  sendCounter += 1;
  const token = `src-${Date.now().toString(36)}-${sendCounter}`;
  const message = `${text} (${token})`;
  const composer = composerOf(page);
  const sendButton = page.getByRole("button", { name: "Send", exact: true });
  const submitted = page.locator('[data-chat-message-role="user"]').getByText(token);
  const draft = !sessionIdOf(page);
  await expect(composer).toBeVisible();
  await composer.fill(message);
  const shown = () =>
    expect
      .poll(async () => (!draft || Boolean(sessionIdOf(page))) && (await submitted.count()) > 0, { timeout: 3_000 })
      .toBe(true)
      .then(() => true)
      .catch(() => false);
  const deadline = Date.now() + 45_000;
  let attempts = 0;
  while (Date.now() < deadline) {
    if (!(await submitted.count())) {
      attempts += 1;
      if (await sendButton.isEnabled({ timeout: 1500 }).catch(() => false)) {
        await sendButton.click({ timeout: 1500 }).catch(() => undefined);
      } else {
        await composer.press("Enter");
      }
    }
    if (await shown()) return attempts;
    // Refill only an emptied composer (remounted), never one still holding the text.
    const value = (await composer.inputValue().catch(() => "")).trim();
    if (!value && !(await submitted.count())) {
      if (await shown()) return attempts;
      await composer.fill(message);
    }
  }
  throw new Error(`the composer never sent: ${message.slice(0, 80)}`);
}

export async function cardCount(page: Page): Promise<number> {
  return page.evaluate(
    () =>
      Array.from(document.querySelectorAll("figure")).filter((f) =>
        Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
      ).length,
  );
}

export type StoredMessage = {
  role: string;
  content: string;
  events?: Array<Record<string, unknown>>;
  metadata?: Record<string, unknown>;
};

type StoredSession = { messages?: StoredMessage[]; preferences?: Record<string, unknown> };

async function storedSession(page: Page, sid: string): Promise<StoredSession | null> {
  const res = await page.request.get(`${API}/api/sessions/${encodeURIComponent(sid)}`);
  return res.ok() ? ((await res.json()) as StoredSession) : null;
}

export async function storedAssistants(page: Page, sid: string): Promise<StoredMessage[]> {
  return ((await storedSession(page, sid))?.messages ?? []).filter((m) => m.role === "assistant");
}

/** What each stored message's request snapshot says about the reading material (and, with sources, the source list). */
export async function snapshotReading(page: Page, sid: string) {
  const messages = (await storedSession(page, sid))?.messages ?? [];
  return messages
    .map((m) => ({ role: m.role, snapshot: (m.metadata?.request_snapshot ?? null) as Record<string, unknown> | null }))
    .filter((m) => m.snapshot)
    .map((m) => ({
      role: m.role,
      readingMaterialId: m.snapshot!.readingMaterialId ? String(m.snapshot!.readingMaterialId) : null,
      readingSources: m.snapshot!.readingSources ?? null,
    }));
}

/** The visible text of the answer that holds `prefix`, as the page shows it (a plain `[p.3]` or a link's label). */
export async function answerText(page: Page, prefix: string): Promise<string | null> {
  const found = page.getByText(prefix).last();
  return (await found.count()) ? ((await found.textContent()) ?? "").trim() : null;
}

export type StoredSource = { handle: string; material_id: string; title: string; filename: string };

/** The session's stored handle list (`reading_sources`); empty on code without sources. */
export async function storedSources(page: Page, sid: string): Promise<StoredSource[]> {
  const rows = (await storedSession(page, sid))?.preferences?.reading_sources;
  if (!Array.isArray(rows)) return [];
  return rows
    .filter((r): r is Record<string, unknown> => Boolean(r) && typeof r === "object")
    .map((r) => ({
      handle: String(r.handle ?? ""),
      material_id: String(r.material_id ?? ""),
      title: String(r.title ?? ""),
      filename: String(r.filename ?? ""),
    }));
}

/**
 * The material a handle means in a session: the stored list when it has the handle,
 * else the attachment order (the first PDF attached is d1). `via` says which.
 */
export async function materialOf(page: Page, sid: string, handle: Handle): Promise<{ id: string; via: "stored" | "attach order" }> {
  const stored = (await storedSources(page, sid)).find((s) => s.handle === handle && s.material_id);
  return stored ? { id: stored.material_id, via: "stored" } : { id: attachOrderMaterials()[handle], via: "attach order" };
}

/** A material's title and file name (what its document tab is labelled with). */
export async function labelsOf(page: Page, materialId: string): Promise<string[]> {
  const res = await page.request.get(`${API}/api/reading/materials/${encodeURIComponent(materialId)}`);
  if (!res.ok()) return [];
  const body = (await res.json()) as { title?: string; filename?: string };
  return [body.title, body.filename].filter((s): s is string => Boolean(s));
}

export type Target = {
  turn_id: string;
  target_id: string;
  material_id: string;
  locator: number;
  reader_action: string;
  presentation: string | null;
  verified: boolean;
  grounding: string | null;
  /** The `document` argument the call carried (the tools echo it once they read it). */
  document: string | null;
  /** A goto/annotate, verified and located: the record's definition of a target. */
  is_target: boolean;
};

export function actionsOf(message: StoredMessage): Target[] {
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
      target_id: String(tm.target_id ?? (anchor?.id ? anchor.id : `${materialId}@${tm.material_revision ?? "?"}#${locator}`)),
      material_id: materialId,
      locator,
      reader_action: action,
      presentation: tm.presentation ? String(tm.presentation) : null,
      verified,
      grounding,
      document: typeof tm.source_handle === "string" ? tm.source_handle : null,
      is_target: (action === "goto" || action === "annotate") && verified && grounding === "located",
    });
  }
  return out;
}

export type PanelSnapshot = Awaited<ReturnType<typeof panelState>>;

export async function panelState(page: Page) {
  return page.evaluate(() => {
    const panel = document.querySelector(".dt-viewer-panel");
    const tab = panel
      ? Array.from(panel.querySelectorAll("button[aria-pressed][aria-label]")).find((b) => b.getAttribute("aria-pressed") === "true")
      : null;
    const indicator = panel?.querySelector("header span.tabular-nums")?.textContent || "";
    const position = /Page (\d+) \/ \d+/.exec(indicator);
    return {
      open: panel?.getAttribute("data-open") === "true",
      followOff: Boolean(panel?.querySelector("[data-follow-pill]")),
      documentTab: tab?.getAttribute("aria-label") ?? null,
      readerPage: position ? Number(position[1]) : null,
      hasDocument: Boolean(
        panel && (panel.querySelector("[data-reader-unit], .dt-reader-scroll") || /could not be opened/i.test(panel.textContent || "")),
      ),
    };
  });
}

// -- tabs ------------------------------------------------------------------------------

export type Tab = { label: string; active: boolean };

/** The panel's tab strip: each tab pill (the button that has a Close tab button beside it), Activity excluded. */
export async function tabsOf(page: Page): Promise<Tab[]> {
  return page.evaluate(() => {
    const panel = document.querySelector(".dt-viewer-panel");
    if (!panel) return [];
    return Array.from(panel.querySelectorAll<HTMLButtonElement>("button[aria-pressed][aria-label]"))
      .filter((b) => b.parentElement?.querySelector('button[aria-label="Close tab"]'))
      .map((b) => ({ label: b.getAttribute("aria-label") ?? "", active: b.getAttribute("aria-pressed") === "true" }));
  });
}

export const hasLabel = (tab: Tab, labels: string[]) => labels.some((l) => l && (tab.label === l || tab.label.includes(l)));

function tabButton(page: Page, label: string) {
  return page.locator(`.dt-viewer-panel button[aria-pressed][aria-label=${JSON.stringify(label)}]`).first();
}

/** Click a tab by label. Null when there is none. */
export async function clickTab(page: Page, label: string): Promise<boolean> {
  const button = tabButton(page, label);
  if (!(await button.count())) return false;
  return button.click({ timeout: 5_000 }).then(() => true).catch(() => false);
}

/** Close a tab by label with its own Close tab button. */
export async function closeTab(page: Page, label: string): Promise<boolean> {
  const button = tabButton(page, label);
  if (!(await button.count())) return false;
  const close = button.locator("xpath=..").locator('button[aria-label="Close tab"]');
  if (!(await close.count())) return false;
  await button.hover({ timeout: 3_000 }).catch(() => undefined);
  return close.click({ timeout: 5_000, force: true }).then(() => true).catch(() => false);
}

/** Close the whole viewer (the header's Close viewer button). */
export async function closeViewer(page: Page): Promise<boolean> {
  const button = page.locator('.dt-viewer-panel button[aria-label="Close viewer"]').first();
  if (!(await button.count())) return false;
  await button.click({ timeout: 5_000 }).catch(() => undefined);
  return expect
    .poll(async () => (await panelState(page)).open, { timeout: 4_000 })
    .toBe(false)
    .then(() => true)
    .catch(() => false);
}

// -- where the reader is ------------------------------------------------------------------

/** The share (0..1) of each page's height inside the reader's scroll box: the harness's own reading of where it is. */
export async function unitShares(page: Page): Promise<Record<string, number>> {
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

/** Wait until the reader is on `pdfPage` by its header and by geometry (at least half the page in the box). */
export async function readerOn(page: Page, pdfPage: number, timeout = 6_000) {
  let header: number | null = null;
  let shares: Record<string, number> = {};
  const ok = await expect
    .poll(
      async () => {
        header = (await panelState(page)).readerPage;
        shares = await unitShares(page);
        return header === pdfPage && (shares[String(pdfPage)] ?? 0) >= 0.5;
      },
      { timeout, intervals: [100, 200, 400] },
    )
    .toBe(true)
    .then(() => true)
    .catch(() => false);
  return { ok, header, shares };
}

// -- turns -------------------------------------------------------------------------------------

export type Turn = {
  marker: string;
  session_id: string;
  turn: number;
  card_index: number;
  card: boolean;
  actions: Target[];
  timings_ms: Record<string, number>;
  panel_before: PanelSnapshot;
  /** When the final text showed (epoch ms): the target's arrival, for the paint bound. */
  ended_at: number;
};

/**
 * One scripted goto turn: send, follow the card and the panel until they settle,
 * then read the turn's events from the store (flushed after the stream, so this polls).
 */
export async function runSourceTurn(page: Page, marker: SourceMarker, opts: { turn: number }): Promise<Turn> {
  const script: SourceScript = SCRIPTS[marker];
  const sidBefore = sessionIdOf(page);
  const assistantsBefore = sidBefore ? (await storedAssistants(page, sidBefore)).length : 0;
  const cardsBefore = await cardCount(page);
  const panelBefore = await panelState(page);
  const finalBefore = await page.getByText(script.final).count();
  const t0 = Date.now();
  const attempts = await send(page, `[[e2e:${marker}]] ${PROMPT}`);
  const timings: Record<string, number> = { send_attempts: attempts };
  const mark = (key: string) => {
    if (timings[key] === undefined) timings[key] = Date.now() - t0;
  };
  const wantsPanel = script.presentation === "focused";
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
      { idx: cardsBefore, unit: script.page },
    );
    const finals = await page.getByText(script.final).count();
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
        return actions.length > 0;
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
 * A text-only scripted turn (`[[e2e:direct]]`, `[[e2e:sources-echo]]`): send (with a PDF
 * attached when asked), then read the answer the server stored for it.
 */
export async function textTurn(page: Page, marker: string, text: string, file?: string): Promise<{ content: string; shown: boolean }> {
  const sidBefore = sessionIdOf(page);
  const before = sidBefore ? (await storedAssistants(page, sidBefore)).length : 0;
  if (file) await attach(page, file);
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

/** A new chat holding both PDFs, as a user would: the memory textbook in turn 1, the notes in turn 2. */
export async function twoSources(page: Page): Promise<{ sid: string; materials: Record<Handle, { id: string; via: string; labels: string[] }> }> {
  await newChat(page);
  await textTurn(page, "direct", "Here is the first document.", PDF_MEMORY);
  await textTurn(page, "direct", "Here is the second document.", PDF_NOTES);
  const sid = sessionIdOf(page)!;
  const materials = {} as Record<Handle, { id: string; via: string; labels: string[] }>;
  for (const handle of HANDLES) {
    const material = await materialOf(page, sid, handle);
    materials[handle] = { ...material, labels: await labelsOf(page, material.id) };
  }
  return { sid, materials };
}

// -- the sources-echo reply ----------------------------------------------------------------------

export type Echo = {
  raw: string;
  /** The cards the system context names, by handle (title). */
  cards: Record<string, string>;
  excluded: string[];
  default: string | null;
  /** The document and page the turn carried (the reader seed), or null. */
  open: { file: string; locator: number } | null;
  /** The file the Open document facts name. */
  document: string | null;
};

/** `sources: d1=<title>,d2=<title>; excluded: <handles>; default: <handle>; open: <file>@<locator>; document: <file>`. */
export function parseEcho(raw: string): Echo {
  const field = (name: string) => {
    const value = new RegExp(`${name}: ([^;]*)`).exec(raw)?.[1]?.trim() ?? "none";
    return value === "none" ? "" : value;
  };
  const cards: Record<string, string> = {};
  for (const m of field("sources").matchAll(/\b(d\d{1,2})=([^,;]*)/g)) cards[m[1]] = m[2].trim();
  const open = /^(.*)@(\d+)$/.exec(field("open"));
  return {
    raw,
    cards,
    excluded: field("excluded") ? field("excluded").split(",").map((h) => h.trim()) : [],
    default: field("default") || null,
    open: open ? { file: open[1], locator: Number(open[2]) } : null,
    document: field("document") || null,
  };
}

export async function echoTurn(page: Page): Promise<Echo & { shown: boolean }> {
  const { content, shown } = await textTurn(page, "sources-echo", "Which documents do you see?");
  return { ...parseEcho(content), shown };
}

// -- source chips (slice B) ---------------------------------------------------------------------------

/** The composer's chip for a source: `dK · short title`. Matched by its name, outside the document panel. */
export function chipOf(page: Page, handle: Handle) {
  return page
    .locator(`[data-source-handle="${handle}"]`)
    .or(page.getByRole("button", { name: new RegExp(`^(?:include|exclude)?\\s*${handle}\\b`, "i") }))
    .first();
}

export async function chipCount(page: Page): Promise<number> {
  let n = 0;
  for (const handle of HANDLES) n += (await chipOf(page, handle).count()) > 0 ? 1 : 0;
  return n;
}

/** Click a chip. False when there is none. `settle`: wait until it is enabled again (the PUT resolved). */
export async function toggleChip(page: Page, handle: Handle, settle: boolean): Promise<boolean> {
  const chip = chipOf(page, handle);
  if (!(await chip.count())) return false;
  const clicked = await chip.click({ timeout: 5_000 }).then(() => true).catch(() => false);
  if (clicked && settle) await expect(chip).toBeEnabled({ timeout: 8_000 }).catch(() => undefined);
  return clicked;
}

// -- citation links ------------------------------------------------------------------------------------

export type CitationLink = { index: number; href: string; text: string };

/**
 * Reader links in the chat (outside the panel) that sit in an answer starting
 * with `prefix`, in page order. The index counts both exact and legacy links.
 */
export async function citationLinks(page: Page, prefix: string): Promise<CitationLink[]> {
  return page.evaluate(
    ({ prefix, finals }) => {
      const all = Array.from(document.querySelectorAll<HTMLAnchorElement>('a[href^="#dt-evidence-"], a[href^="#dt-material-"]')).filter(
        (a) => !a.closest(".dt-viewer-panel"),
      );
      const out: Array<{ index: number; href: string; text: string }> = [];
      all.forEach((a, index) => {
        let node: HTMLElement | null = a.parentElement;
        for (let depth = 0; node && depth < 8; depth += 1, node = node.parentElement) {
          const text = node.textContent || "";
          const found = finals.find((f) => text.includes(f));
          if (found) {
            if (found === prefix) out.push({ index, href: a.getAttribute("href") ?? "", text: (a.textContent || "").trim() });
            return;
          }
        }
      });
      return out;
    },
    { prefix, finals: [D1_FINAL, D2_FINAL] },
  );
}

export type ChipClick = {
  link: CitationLink | null;
  closed_first: boolean;
  opened: boolean;
  tab: string | null;
  right_source: boolean;
  header_page: number | null;
  right_page: boolean;
  visible: boolean;
  ok: boolean;
};

/**
 * With the panel closed, click a citation link and see where it lands: whether anything
 * opened, which tab is active, and whether the reader is on the cited page (header and geometry).
 */
export async function clickCitation(page: Page, link: CitationLink | undefined, want: { labels: string[]; page: number }): Promise<ChipClick> {
  const closed = (await panelState(page)).open ? await closeViewer(page) : true;
  const none: ChipClick = { link: link ?? null, closed_first: closed, opened: false, tab: null, right_source: false, header_page: null, right_page: false, visible: false, ok: false };
  if (!link) return none;
  const anchor = page.locator('a:is([href^="#dt-evidence-"], [href^="#dt-material-"]):not(.dt-viewer-panel a)').nth(link.index);
  const clicked = await anchor.click({ timeout: 5_000 }).then(() => true).catch(() => false);
  if (!clicked) return none;
  const opened = await expect
    .poll(async () => (await panelState(page)).open, { timeout: 6_000, intervals: [100, 250, 500] })
    .toBe(true)
    .then(() => true)
    .catch(() => false);
  if (!opened) return none;
  const reader = await readerOn(page, want.page);
  const state = await panelState(page);
  const rightSource = hasLabel({ label: state.documentTab ?? "", active: true }, want.labels);
  return {
    link,
    closed_first: closed,
    opened,
    tab: state.documentTab,
    right_source: rightSource,
    header_page: reader.header,
    right_page: reader.header === want.page,
    visible: reader.ok,
    ok: opened && rightSource && reader.ok,
  };
}

// -- judging a goto on both surfaces, and the receipts ledger ----------------------------------------------

export const ledger = new Ledger();

export type SurfaceRecord = {
  drawn: boolean;
  visible: boolean;
  visible_fraction: number;
  settled: boolean;
  tint: number | null;
  state: DomState | null;
  state_why: string;
  painted: boolean;
  evidence: string;
};

/** Judge one surface; a page that has not painted is waited for until the paint bound has passed since arrival. */
async function judgeSurface(page: Page, surface: Surface, unit: number, cardIndex: number, targetId: string, arrivedAt: number): Promise<SurfaceRecord> {
  const painted = (m: SurfaceResult["measure"]) => m.canvasPainted && !m.placeholder;
  let result = await judge(page, surface, unit, cardIndex, targetId);
  let c = classify(surface, result, { arrivedAt });
  const deadline = arrivedAt + PAINT_BOUND_MS;
  if (c.state === null && !painted(result.measure) && Date.now() < deadline) {
    while (Date.now() < deadline) {
      if (painted(await measureSurface(page, surface, unit, cardIndex, targetId))) break;
      await page.waitForTimeout(Math.max(1, Math.min(250, deadline - Date.now())));
    }
    result = await judge(page, surface, unit, cardIndex, targetId);
    c = classify(surface, result, { arrivedAt });
  }
  return {
    drawn: result.drawn,
    visible: result.visible,
    visible_fraction: Number(result.measure.visibleFraction.toFixed(3)),
    settled: result.settled,
    tint: result.pixel?.tint ?? null,
    state: c.state,
    state_why: c.why,
    painted: painted(result.measure),
    evidence: result.evidence,
  };
}

export type GotoRecord = {
  case: string;
  session_id: string;
  turn: number;
  marker: string;
  document: Handle;
  expected_material: string;
  /** Every reader action of the turn: where it landed and whether it verified. */
  actions: Array<{ action: string; material_id: string; locator: number; verified: boolean; grounding: string | null; document: string | null }>;
  target_id: string | null;
  landed_material: string | null;
  right_material: boolean;
  peek: SurfaceRecord | null;
  panel: SurfaceRecord | null;
  /** Drawn and visible on the right material (per surface). */
  peek_ok: boolean;
  panel_ok: boolean;
};

function saveAgreement(caseName: string): void {
  const report = readReport();
  const agreement = (report.agreement ?? {}) as Record<string, PairResult[]>;
  agreement[caseName] = ledger.resultsFor(caseName);
  report.agreement = agreement;
  writeReport(report);
}

/**
 * Measure a goto turn on both surfaces it reached (the card, and the panel when it asked
 * for the panel or a document tab was already open), log every judgment in the
 * agreement ledger and reconcile the session with the server's receipt rows.
 */
export async function measureGoto(page: Page, turn: Turn, caseName: string, expectedMaterial: string): Promise<GotoRecord> {
  const script: SourceScript = SCRIPTS[turn.marker as SourceMarker];
  const target = turn.actions.find((a) => a.is_target) ?? null;
  const landed = (turn.actions.find((a) => a.reader_action === "goto") ?? target)?.material_id ?? null;
  const record: GotoRecord = {
    case: caseName,
    session_id: turn.session_id,
    turn: turn.turn,
    marker: turn.marker,
    document: script.document,
    expected_material: expectedMaterial,
    actions: turn.actions.map((a) => ({ action: a.reader_action, material_id: a.material_id, locator: a.locator, verified: a.verified, grounding: a.grounding, document: a.document })),
    target_id: target?.target_id ?? null,
    landed_material: landed,
    right_material: landed === expectedMaterial && Boolean(target),
    peek: null,
    panel: null,
    peek_ok: false,
    panel_ok: false,
  };
  if (!target) return record;
  const touched = new Set<string>();
  const log = (surface: Surface, rec: SurfaceRecord, label: string) => {
    const key = { session_id: turn.session_id, turn_id: target.turn_id, target_id: target.target_id, surface };
    ledger.observe(caseName, key, target.locator, {
      label,
      state: rec.state,
      why: rec.state_why,
      painted: rec.painted,
      visible_fraction: rec.visible_fraction,
      tint: rec.tint,
      evidence: rec.evidence,
    });
    touched.add(ledger.keyFor(key));
  };
  if (turn.card) {
    await page.evaluate((idx) => {
      const cards = Array.from(document.querySelectorAll("figure")).filter((f) =>
        Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
      );
      cards[idx]?.scrollIntoView({ block: "center" });
    }, turn.card_index);
    record.peek = await judgeSurface(page, "peek", target.locator, turn.card_index, target.target_id, turn.ended_at);
    log("peek", record.peek, `turn ${turn.turn} ${turn.marker} (card ${turn.card_index})`);
  }
  const reachedPanel = script.presentation === "focused" || turn.panel_before.hasDocument;
  if (reachedPanel) {
    record.panel = await judgeSurface(page, "panel", target.locator, -1, target.target_id, turn.ended_at);
    log("panel", record.panel, `turn ${turn.turn} ${turn.marker} (panel)`);
  }
  record.peek_ok = Boolean(record.peek?.visible) && record.right_material;
  record.panel_ok = Boolean(record.panel?.visible) && record.right_material;
  await reconcile(page, API, ledger, turn.session_id, `after turn ${turn.turn} ${turn.marker}`, touched);
  saveAgreement(caseName);
  return record;
}
