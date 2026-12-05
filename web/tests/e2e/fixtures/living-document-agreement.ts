import { expect, type Page, type Request } from "@playwright/test";

import type { Surface, SurfaceResult } from "./living-document-measure";

/**
 * Agreement between the draw receipts the server stores and the harness's own
 * DOM measurement (spec/egm/living_document_visible_control_milestone.md,
 * "Definitions" and criteria 1-2).
 *
 * Nothing here imports client code. The harness derives each state from the
 * page's geometry, pixels and structure (living-document-measure.ts), keeps
 * every judgment per (session, turn, target, surface), and compares its latest
 * state and "ever measured visible" with `GET /api/reading/receipts`, over the
 * union of what either side reported. The client's posts are logged from the
 * network (never from its module) as evidence for a disagreement.
 */

export type DomState = "visible" | "drawn" | "held" | "hidden" | "failed";
export const DOM_STATES: readonly DomState[] = ["visible", "drawn", "held", "hidden", "failed"];

/** The client presumes a page painted after this bound (PdfPage PAINT_SETTLE_FALLBACK_MS)... */
export const PAINT_FALLBACK_MS = 2_500;
/** ...so "never painted" is judged only this long after the target arrived. */
export const PAINT_BOUND_MS = PAINT_FALLBACK_MS + 1_500;

/**
 * How the harness derives a state, written into the report with the results.
 * Order mirrors the definitions: what the user has in front of them first.
 */
export const STATE_DEFINITIONS = {
  hidden:
    "panel only: no .dt-viewer-panel, or data-open is not true (minimised), or the document stage has an ancestor with the `invisible` class (another tab is active)",
  held:
    "panel only: a document tab existed and the Follow pill (or the held-target chip it becomes) was shown before the turn, and after it the pill is still shown, the reader's scrollTop moved by at most 24 px and the document tab did not change (the agent's target was not moved to)",
  failed: `the target page holds no painted canvas (opaque, with ink) ${PAINT_BOUND_MS} ms or more after the turn's final text, and the pair was never measured painted before`,
  drawn: "the target page's canvas painted and flash spans with this data-target-id exist on it, but less than half their area survives every clipping ancestor and the viewport unoccluded, or the highlight tint is missing",
  visible:
    "drawn, and at least half the spans' area (all of the target's spans on the surface, every page) survives every clipping ancestor (padding boxes) and the viewport, unoccluded (elementFromPoint), with the highlight tint confirmed in a screenshot; the panel open with the stage not invisible; a peek judged when the card is in view (a peek stays visible once judged visible, within one page life)",
  unconfirmed:
    "anything else (not painted yet, painted without this target's spans): the harness has nothing to say, like a client that posts nothing",
} as const;

export type ClassifyContext = {
  /** The tracker found the target held (see STATE_DEFINITIONS.held). */
  held?: boolean;
  /** When the target arrived (the turn's final text), epoch ms. */
  arrivedAt: number;
};

export function classify(
  surface: Surface,
  result: SurfaceResult,
  ctx: ClassifyContext,
): { state: DomState | null; why: string } {
  const m = result.measure;
  if (surface === "panel") {
    if (!m.rootFound) return { state: "hidden", why: "no panel in the DOM" };
    if (m.panelOpen !== true) return { state: "hidden", why: "panel data-open is not true" };
    if (m.stageInvisible === true) return { state: "hidden", why: "the document stage is invisible (another tab)" };
    if (ctx.held) return { state: "held", why: "follow off, view not moved to the target" };
  } else if (!m.rootFound) {
    return { state: null, why: "no card" };
  }
  const painted = m.canvasPainted && !m.placeholder;
  if (!painted) {
    const waited = Date.now() - ctx.arrivedAt;
    return waited >= PAINT_BOUND_MS
      ? { state: "failed", why: `no painted canvas ${waited} ms after the target arrived` }
      : { state: null, why: `not painted yet (${waited} ms)` };
  }
  if (!m.spans.length) return { state: null, why: "painted, no spans for this target" };
  if (result.visible) return { state: "visible", why: "geometry, occlusion and tint" };
  return {
    state: "drawn",
    why: result.geometryVisible
      ? "geometry visible but the tint check failed"
      : `visible share ${(m.visibleFraction * 100).toFixed(0)}% < 50%`,
  };
}

export type Observation = {
  at: number;
  label: string;
  state: DomState | null;
  why: string;
  painted: boolean;
  visible_fraction: number;
  tint: number | null;
  evidence: string;
};

export type PairKey = {
  session_id: string;
  turn_id: string;
  target_id: string;
  surface: Surface;
};

type Pair = PairKey & {
  case: string;
  page: number;
  observations: Observation[];
  /** Index of the first judgment in the current page life (a reload starts a new one). */
  lifeStart: number;
};

export type ReceiptRow = {
  turn_id: string | null;
  target_id: string;
  surface: string;
  state: string;
  ever_visible: boolean;
  updated_at: number;
};

export type Post = {
  at: number;
  session_id: string;
  turn_id: string | null;
  target_id: string;
  surface: string;
  state: string;
  status: number | null;
};

export type PairResult = {
  case: string;
  checkpoint: string;
  session_id: string;
  turn_id: string | null;
  target_id: string;
  surface: string;
  page: number | null;
  dom_state: DomState | null;
  dom_ever_visible: boolean | null;
  server: ReceiptRow | null;
  /** Criterion 1: the harness measured a state and the server holds a row (null: harness had none). */
  recorded: boolean | null;
  agree: boolean;
  reason: string;
  /** On a disagreement only: every judgment, and every post the client made for (session, target, surface). */
  evidence?: { observations: Observation[]; posts: Post[]; reconcile_ms: number; dom_log?: DomLogEntry[] };
};

/** One DOM change the page's own observer saw (installDomLog): independent of the client module. */
export type DomLogEntry = { at: number; kind: string; surface: string; card: number | null; target: string | null; value: string | null };

/**
 * Before any page script runs: log every flash span carrying a data-target-id
 * as it is added or removed (in a card or the panel), each card's
 * data-peek-state change, and each card's width change. Read back on a
 * disagreement, so the evidence says what the DOM did and when.
 */
export async function installDomLog(page: Page): Promise<void> {
  await page.addInitScript(() => {
    type Entry = { at: number; kind: string; surface: string; card: number | null; target: string | null; value: string | null };
    const log: Entry[] = [];
    (window as unknown as { __ldDomLog: Entry[] }).__ldDomLog = log;
    const push = (e: Entry) => {
      log.push(e);
      if (log.length > 4000) log.splice(0, 1000);
    };
    const cards = () =>
      Array.from(document.querySelectorAll("figure")).filter((f) =>
        Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
      );
    const where = (el: Element) => {
      const figure = el.closest("figure");
      if (figure) return { surface: "peek", card: cards().indexOf(figure as HTMLElement) };
      return { surface: el.closest(".dt-viewer-panel") ? "panel" : "other", card: null };
    };
    const widths = new WeakMap<Element, number>();
    const resize = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const w = Math.round(entry.contentRect.width);
        if (widths.get(entry.target) === w) continue;
        widths.set(entry.target, w);
        push({ at: Date.now(), kind: "card-width", surface: "peek", card: cards().indexOf(entry.target as HTMLElement), target: entry.target.getAttribute("data-peek-target-id"), value: String(w) });
      }
    });
    const spans = (node: Node): Element[] =>
      node instanceof Element
        ? [...(node.matches("[data-target-id]") ? [node] : []), ...Array.from(node.querySelectorAll("[data-target-id]"))]
        : [];
    const start = () => {
      new MutationObserver((records) => {
        const at = Date.now();
        for (const r of records) {
          if (r.type === "attributes" && r.target instanceof Element) {
            const el = r.target;
            if (r.attributeName === "data-peek-state") {
              push({ at, kind: "peek-state", ...where(el), target: el.getAttribute("data-peek-target-id"), value: el.getAttribute("data-peek-state") });
            }
            continue;
          }
          r.addedNodes.forEach((n) => {
            for (const el of spans(n)) push({ at, kind: "span-added", ...where(el), target: el.getAttribute("data-target-id"), value: null });
            if (n instanceof Element) {
              const figs = n.matches("figure") ? [n] : Array.from(n.querySelectorAll("figure"));
              figs.forEach((f) => {
                resize.observe(f);
                if (f.hasAttribute("data-peek-state")) {
                  push({ at, kind: "peek-state", ...where(f), target: f.getAttribute("data-peek-target-id"), value: f.getAttribute("data-peek-state") });
                }
              });
            }
          });
          // Removed nodes are detached; the parent they left (r.target) still
          // says where they were.
          const from = r.target instanceof Element ? where(r.target) : { surface: "detached", card: null };
          r.removedNodes.forEach((n) => {
            for (const el of spans(n)) push({ at, kind: "span-removed", ...from, target: el.getAttribute("data-target-id"), value: null });
          });
        }
      }).observe(document.documentElement, { subtree: true, childList: true, attributes: true, attributeFilter: ["data-peek-state"] });
    };
    if (document.documentElement) start();
    else document.addEventListener("DOMContentLoaded", start, { once: true });
  });
}

export async function readDomLog(page: Page, targetId: string): Promise<DomLogEntry[]> {
  return page
    .evaluate(
      (t) => ((window as unknown as { __ldDomLog?: DomLogEntry[] }).__ldDomLog ?? []).filter((e) => e.target === t || e.target === null),
      targetId,
    )
    .catch(() => []);
}

const keyOf = (k: { session_id: string; turn_id: string | null; target_id: string; surface: string }) =>
  JSON.stringify([k.session_id, k.turn_id ?? null, k.target_id, k.surface]);

/**
 * The latest state: the last judgment that said something. A peek stays
 * visible once judged visible within a page life (scrolling past a card does
 * not unsee it); a reload shows the card anew, and what it shows then is latest.
 */
function latest(pair: Pair): DomState | null {
  const said = pair.observations.filter((o) => o.state !== null);
  const thisLife = pair.observations.slice(pair.lifeStart).filter((o) => o.state !== null);
  if (pair.surface === "peek" && thisLife.some((o) => o.state === "visible")) return "visible";
  return said.at(-1)?.state ?? null;
}

export class Ledger {
  private pairs = new Map<string, Pair>();
  private sessionCase = new Map<string, string>();
  readonly posts: Post[] = [];
  private pending = new Map<Request, Post>();
  /** The latest comparison per key (a reconcile overwrites the session's keys). */
  readonly results = new Map<string, PairResult>();

  /** Log every receipt the page posts (body and response status), from the network. */
  listen(page: Page): void {
    page.on("request", (req) => {
      if (req.method() !== "POST" || !/\/api\/reading\/receipts(\?|$)/.test(req.url())) return;
      let body: Record<string, unknown> = {};
      try {
        body = JSON.parse(req.postData() || "{}") as Record<string, unknown>;
      } catch {
        /* unparseable: logged with empty fields */
      }
      const post: Post = {
        at: Date.now(),
        session_id: String(body.session_id ?? ""),
        turn_id: body.turn_id ? String(body.turn_id) : null,
        target_id: String(body.target_id ?? ""),
        surface: String(body.surface ?? ""),
        state: String(body.state ?? ""),
        status: null,
      };
      this.posts.push(post);
      this.pending.set(req, post);
    });
    const settle = async (req: Request) => {
      const post = this.pending.get(req);
      if (!post) return;
      this.pending.delete(req);
      post.status = (await req.response().catch(() => null))?.status() ?? 0;
    };
    page.on("requestfinished", (req) => void settle(req));
    page.on("requestfailed", (req) => void settle(req));
  }

  /** `newLife`: the page was reloaded, so paints judged before it no longer count. */
  observe(caseName: string, key: PairKey, page: number, obs: Omit<Observation, "at">, newLife = false): Observation {
    const k = keyOf(key);
    let pair = this.pairs.get(k);
    if (!pair) {
      pair = { ...key, case: caseName, page, observations: [], lifeStart: 0 };
      this.pairs.set(k, pair);
    }
    if (newLife) pair.lifeStart = pair.observations.length;
    this.sessionCase.set(key.session_id, caseName);
    const entry: Observation = { at: Date.now(), ...obs };
    // A page measured painted before (in this page life) and unpainted now was
    // unrendered (windowing), not failed.
    if (entry.state === "failed" && pair.observations.slice(pair.lifeStart).some((o) => o.painted)) {
      entry.state = null;
      entry.why = `unpainted now, painted before: not failed (${entry.why})`;
    }
    pair.observations.push(entry);
    return entry;
  }

  keyFor(key: PairKey): string {
    return keyOf(key);
  }

  /** Compare one session's pairs with the server's rows (the union of both). */
  compare(sid: string, rows: ReceiptRow[], checkpoint: string, startedAt: number): PairResult[] {
    const caseName = this.sessionCase.get(sid) ?? "?";
    const out: PairResult[] = [];
    const matched = new Set<string>();
    const evidence = (k: { target_id: string; surface: string }, observations: Observation[]) => ({
      observations,
      posts: this.posts.filter((p) => p.session_id === sid && p.target_id === k.target_id && p.surface === k.surface),
      reconcile_ms: Date.now() - startedAt,
    });
    for (const pair of this.pairs.values()) {
      if (pair.session_id !== sid) continue;
      const state = latest(pair);
      const ever = pair.observations.some((o) => o.state === "visible");
      const row = rows.find(
        (r) => r.turn_id === pair.turn_id && r.target_id === pair.target_id && r.surface === pair.surface,
      );
      if (row) matched.add(keyOf({ ...row, session_id: sid }));
      if (state === null && !row) continue;
      let reason = "";
      if (state === null) reason = `server row (${row!.state}) but the harness measured nothing to report`;
      else if (!row) reason = `no receipt for a harness state of ${state}`;
      else if (row.state !== state) reason = `state: server ${row.state}, DOM ${state}`;
      else if (row.ever_visible !== ever) reason = `ever_visible: server ${row.ever_visible}, DOM ${ever}`;
      const result: PairResult = {
        case: caseName,
        checkpoint,
        session_id: sid,
        turn_id: pair.turn_id,
        target_id: pair.target_id,
        surface: pair.surface,
        page: pair.page,
        dom_state: state,
        dom_ever_visible: ever,
        server: row ?? null,
        recorded: state === null ? null : Boolean(row),
        agree: !reason,
        reason,
      };
      if (reason) result.evidence = evidence(pair, pair.observations);
      out.push(result);
    }
    for (const row of rows) {
      if (matched.has(keyOf({ ...row, session_id: sid }))) continue;
      out.push({
        case: caseName,
        checkpoint,
        session_id: sid,
        turn_id: row.turn_id,
        target_id: row.target_id,
        surface: row.surface,
        page: null,
        dom_state: null,
        dom_ever_visible: null,
        server: row,
        recorded: null,
        agree: false,
        reason:
          row.turn_id === null
            ? `server row with no turn (${row.state}); the harness has no such pair`
            : `server row (${row.state}) for a pair the harness never measured`,
        evidence: evidence(row, []),
      });
    }
    return out;
  }

  /** The keys of `sid` whose comparison disagrees (for polling). */
  static disagreeing(results: PairResult[], only?: Set<string>): string[] {
    return results
      .filter((r) => !r.agree && (!only || only.has(keyOf(r))))
      .map((r) => `${r.surface} ${r.target_id.slice(-24)} ${r.reason}`);
  }

  store(results: PairResult[]): void {
    for (const r of results) this.results.set(keyOf(r), r);
  }

  resultsFor(caseName: string): PairResult[] {
    return [...this.results.values()].filter((r) => r.case === caseName);
  }

  /** The client's posts in the case's sessions, in order (evidence; not part of any count). */
  postsFor(caseName: string): Post[] {
    return this.posts.filter((p) => this.sessionCase.get(p.session_id) === caseName);
  }
}

/**
 * What the client posted, summarised: by surface and state, any answer other
 * than 204, and panel `hidden` posts followed within a second by a `visible`
 * for the same target (the frame before the panel's slide-in counts as hidden).
 */
export function summarisePosts(posts: Post[]) {
  const by: Record<string, number> = {};
  for (const p of posts) by[`${p.surface}:${p.state}`] = (by[`${p.surface}:${p.state}`] ?? 0) + 1;
  const transientHidden = posts.filter(
    (p, i) =>
      p.surface === "panel" &&
      p.state === "hidden" &&
      posts
        .slice(i + 1)
        .some(
          (q) =>
            q.session_id === p.session_id &&
            q.target_id === p.target_id &&
            q.surface === "panel" &&
            q.state === "visible" &&
            q.at - p.at <= 1_000,
        ),
  ).length;
  return {
    posts: posts.length,
    by_surface_state: by,
    not_204: posts.filter((p) => p.status !== 204).map((p) => ({ ...p })),
    panel_hidden_then_visible_within_1s: transientHidden,
  };
}

export async function fetchReceipts(
  page: Page,
  api: string,
  sid: string,
): Promise<{ status: number; rows: ReceiptRow[] | null }> {
  const res = await page.request.get(`${api}/api/reading/receipts?session_id=${encodeURIComponent(sid)}`);
  if (!res.ok()) return { status: res.status(), rows: null };
  const body = (await res.json()) as ReceiptRow[];
  return { status: res.status(), rows: Array.isArray(body) ? body : [] };
}

/**
 * Poll the server until the `touched` pairs (default: every pair of the
 * session) agree with the harness, or the timeout passes, then store the
 * session's full comparison. Rows appear only after the turn's events are
 * persisted (flushed after the stream), and receipts arrive asynchronously,
 * so this polls; a timeout is a recorded disagreement, never a retry.
 */
export async function reconcile(
  page: Page,
  api: string,
  ledger: Ledger,
  sid: string,
  checkpoint: string,
  touched?: Set<string>,
  timeoutMs = 15_000,
): Promise<PairResult[]> {
  const startedAt = Date.now();
  let results: PairResult[] = [];
  let status = 0;
  await expect
    .poll(
      async () => {
        const got = await fetchReceipts(page, api, sid);
        status = got.status;
        if (!got.rows) return [`GET receipts HTTP ${got.status}`];
        results = ledger.compare(sid, got.rows, checkpoint, startedAt);
        return Ledger.disagreeing(results, touched);
      },
      { timeout: timeoutMs, intervals: [200, 300, 500, 1_000] },
    )
    .toEqual([])
    .catch(() => undefined);
  if (!results.length && status && status !== 200) {
    // The route itself failed: every pair of the session is unrecorded.
    results = ledger.compare(sid, [], `${checkpoint} (GET HTTP ${status})`, startedAt);
  }
  ledger.store(results);
  return results;
}

/** Per-state tallies over pair results: by the harness's state, else the server's. */
export function tally(results: PairResult[]) {
  const by: Record<string, { pairs: number; agree: number }> = {};
  for (const r of results) {
    const state = r.dom_state ?? `server-only:${r.server?.state ?? "?"}`;
    by[state] ??= { pairs: 0, agree: 0 };
    by[state].pairs += 1;
    if (r.agree) by[state].agree += 1;
  }
  const measured = results.filter((r) => r.recorded !== null);
  return {
    pairs: results.length,
    agree: results.filter((r) => r.agree).length,
    measured: measured.length,
    recorded: measured.filter((r) => r.recorded).length,
    by_state: by,
  };
}
