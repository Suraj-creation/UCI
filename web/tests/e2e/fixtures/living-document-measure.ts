import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

import type { Page } from "@playwright/test";

/**
 * Independent DOM measurement for the living-document receipts harness
 * (spec/egm/living_document_visible_control_milestone.md, "Definitions").
 *
 * Nothing here imports client code: drawn and visible are computed from the
 * page's own geometry and pixels, so a later client module that computes the
 * same states can be checked against this one.
 */

export type Surface = "peek" | "panel";

export type Rect = { x: number; y: number; w: number; h: number };

export type SpanMeasure = {
  rect: Rect;
  /** The part that survives every clipping ancestor and the browser viewport. */
  visibleRect: Rect | null;
  area: number;
  visibleArea: number;
  /** Of the sample points in the surviving part, the share whose top element is inside the surface. */
  unoccluded: number;
  emphasis: string | null;
  targetId: string | null;
  /** The clipping ancestor that removed the most area, for evidence (null: nothing clipped it). */
  tightestClip: { el: string; rect: Rect } | null;
};

export type SurfaceMeasure = {
  surface: Surface;
  unit: number;
  rootFound: boolean;
  placeholder: boolean;
  pageFound: boolean;
  canvas: { width: number; height: number; ink: number; opaque: number; sampled: number } | null;
  canvasPainted: boolean;
  spans: SpanMeasure[];
  flashArea: number;
  visibleFraction: number;
  animating: boolean;
  scroller: { rect: Rect; scrollTop: number; scrollHeight: number } | null;
  panelOpen: boolean | null;
  stageInvisible: boolean | null;
  /** The panel's Follow pill (or the held-target chip): present means the user is not following. */
  followPill: boolean | null;
  documentTab: string | null;
  cardRect: Rect | null;
  viewport: { w: number; h: number };
  /** The target id the spans were filtered by (null: every flash span on the page). */
  targetId: string | null;
  /** Flash spans on the page that carry another target id or none (evidence only). */
  otherSpans: number;
  /** Panel only: a document stage is mounted (open, minimised or behind another tab). */
  hasDocument: boolean | null;
  /** The surface shows the reader's "could not be opened / rendered" text (evidence only). */
  errorText: string | null;
  /** Peek only: the card's own `data-peek-state` (the client's claim, recorded, never used). */
  peekStateAttr: string | null;
  /** The pages the measured spans sit on (a passage running on to the next page spans two). */
  spanUnits: number[];
};

export type PixelCheck = {
  tint: number;
  control: number | null;
  pixels: number;
  ok: boolean;
};

export type SurfaceResult = {
  drawn: boolean;
  visible: boolean;
  geometryVisible: boolean;
  pixel: PixelCheck | null;
  settled: boolean;
  measure: SurfaceMeasure;
  evidence: string;
};

/** Cards are the figures that carry the peek's "Open document" button. */
export const CARD_QUERY = "figure";

/**
 * Measure one surface in the page. `cardIndex` picks the turn's card (old
 * cards keep their flash spans, so a peek is always scoped to one figure).
 */
export async function measureSurface(
  page: Page,
  surface: Surface,
  unit: number,
  cardIndex = -1,
  targetId: string | null = null,
): Promise<SurfaceMeasure> {
  return page.evaluate(
    ({ surface, unit, cardIndex, targetId }) => {
      const r = (b: DOMRect | { x: number; y: number; width: number; height: number }) => ({
        x: Math.round(b.x),
        y: Math.round(b.y),
        w: Math.round(b.width),
        h: Math.round(b.height),
      });
      const intersect = (
        a: { l: number; t: number; r: number; b: number },
        b: { l: number; t: number; r: number; b: number },
      ) => ({ l: Math.max(a.l, b.l), t: Math.max(a.t, b.t), r: Math.min(a.r, b.r), b: Math.min(a.b, b.b) });
      const areaOf = (a: { l: number; t: number; r: number; b: number }) =>
        Math.max(0, a.r - a.l) * Math.max(0, a.b - a.t);
      const describe = (el: Element) =>
        `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ""}.${String(el.getAttribute("class") || "")
          .split(/\s+/)
          .slice(0, 4)
          .join(".")}`;

      const cards = Array.from(document.querySelectorAll("figure")).filter((f) =>
        Array.from(f.querySelectorAll("button")).some((b) => (b.textContent || "").includes("Open document")),
      );
      const panel = document.querySelector<HTMLElement>(".dt-viewer-panel");
      const root: HTMLElement | null =
        surface === "peek" ? (cards.at(cardIndex) as HTMLElement | undefined) ?? null : panel;
      const viewport = { w: window.innerWidth, h: window.innerHeight };
      const out = {
        surface,
        unit,
        rootFound: Boolean(root),
        placeholder: false,
        pageFound: false,
        canvas: null as null | { width: number; height: number; ink: number; opaque: number; sampled: number },
        canvasPainted: false,
        spans: [] as Array<{
          rect: { x: number; y: number; w: number; h: number };
          visibleRect: { x: number; y: number; w: number; h: number } | null;
          area: number;
          visibleArea: number;
          unoccluded: number;
          emphasis: string | null;
          targetId: string | null;
          tightestClip: { el: string; rect: { x: number; y: number; w: number; h: number } } | null;
        }>,
        flashArea: 0,
        visibleFraction: 0,
        animating: false,
        scroller: null as null | { rect: { x: number; y: number; w: number; h: number }; scrollTop: number; scrollHeight: number },
        panelOpen: panel ? panel.getAttribute("data-open") === "true" : null,
        stageInvisible: null as boolean | null,
        followPill: null as boolean | null,
        documentTab: null as string | null,
        cardRect: null as null | { x: number; y: number; w: number; h: number },
        viewport,
        targetId,
        otherSpans: 0,
        hasDocument: null as boolean | null,
        errorText: null as string | null,
        peekStateAttr: null as string | null,
        spanUnits: [] as number[],
      };
      const errorOf = (el: Element) => {
        const match = /(could not be opened|could not be rendered)/i.exec(el.textContent || "");
        return match ? match[1] : null;
      };
      if (panel) {
        // The Follow pill, or the held-target chip it becomes (`data-follow-pill`).
        out.followPill = Boolean(panel.querySelector("[data-follow-pill]"));
        const tab = Array.from(panel.querySelectorAll<HTMLButtonElement>("button[aria-pressed][aria-label]")).find(
          (b) => b.getAttribute("aria-pressed") === "true",
        );
        out.documentTab = tab?.getAttribute("aria-label") ?? null;
      }
      if (!root) return out;
      out.errorText = errorOf(root);
      if (surface === "peek") {
        out.cardRect = r(root.getBoundingClientRect());
        out.placeholder = Boolean(root.querySelector('[data-testid="peek-placeholder"]'));
        out.peekStateAttr = root.getAttribute("data-peek-state");
      }
      const pageEl = root.querySelector<HTMLElement>(`[data-reader-unit="${unit}"]`);
      if (surface === "panel" && panel) {
        // The document stage: the target page, else any reader page or scroller,
        // else the reader's error text (a document that would not open).
        const stage =
          pageEl ??
          panel.querySelector<HTMLElement>("[data-reader-unit], .dt-reader-scroll") ??
          (out.errorText
            ? Array.from(panel.querySelectorAll<HTMLElement>("p")).find((p) => errorOf(p)) ?? null
            : null);
        out.hasDocument = Boolean(stage);
        if (stage) {
          let invisible = false;
          for (let a: HTMLElement | null = stage; a && a !== panel; a = a.parentElement) {
            if (a.classList.contains("invisible")) invisible = true;
          }
          out.stageInvisible = invisible;
        }
      }
      if (!pageEl) return out;
      out.pageFound = true;

      if (surface === "panel") {
        const scroller = pageEl.closest<HTMLElement>(".dt-reader-scroll");
        if (scroller) {
          out.scroller = {
            rect: r(scroller.getBoundingClientRect()),
            scrollTop: Math.round(scroller.scrollTop),
            scrollHeight: scroller.scrollHeight,
          };
        }
      }

      const canvas = pageEl.querySelector("canvas");
      if (canvas && canvas.width > 0 && canvas.height > 0) {
        let ink = 0;
        let opaque = 0;
        let sampled = 0;
        try {
          const data = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
          if (data) {
            const stride = 3;
            for (let y = 0; y < canvas.height; y += stride) {
              for (let x = 0; x < canvas.width; x += stride) {
                const i = (y * canvas.width + x) * 4;
                sampled += 1;
                if (data[i + 3] > 200) {
                  opaque += 1;
                  if (data[i] < 160 && data[i + 1] < 160 && data[i + 2] < 160) ink += 1;
                }
              }
            }
          }
        } catch {
          /* unreadable canvas: counts as not painted */
        }
        out.canvas = { width: canvas.width, height: canvas.height, ink, opaque, sampled };
        // A painted page is opaque (pdf.js fills white) with some text ink on it.
        out.canvasPainted = sampled > 0 && opaque / sampled > 0.9 && ink > 30;
      }

      const flashEls = Array.from(
        pageEl.querySelectorAll<HTMLElement>(".dt-reader-flash, .dt-reader-flash-underline, .dt-reader-flash-outline"),
      );
      // After slice A the spans carry their target: measure only this target's,
      // on every page of the surface (a passage that runs on to the next page
      // flashes there too: all of it is the target's flash area).
      const spanEls = targetId
        ? Array.from(
            root.querySelectorAll<HTMLElement>(".dt-reader-flash, .dt-reader-flash-underline, .dt-reader-flash-outline"),
          ).filter((el) => el.getAttribute("data-target-id") === targetId)
        : flashEls;
      out.otherSpans = flashEls.filter((el) => !spanEls.includes(el)).length;
      out.spanUnits = Array.from(
        new Set(spanEls.map((el) => Number(el.closest("[data-reader-unit]")?.getAttribute("data-reader-unit") ?? 0))),
      );
      const view = { l: 0, t: 0, r: viewport.w, b: viewport.h };
      let total = 0;
      let seen = 0;
      for (const span of spanEls) {
        const b = span.getBoundingClientRect();
        const own = { l: b.left, t: b.top, r: b.right, b: b.bottom };
        const area = areaOf(own);
        let clip = intersect(own, view);
        let tightest: { el: string; rect: { x: number; y: number; w: number; h: number } } | null = null;
        let tightestLoss = 0;
        let hidden = getComputedStyle(span).visibility === "hidden";
        for (let a = span.parentElement; a && a !== document.documentElement; a = a.parentElement) {
          const cs = getComputedStyle(a);
          if (cs.display === "none" || Number(cs.opacity) === 0) hidden = true;
          if (cs.overflowX === "visible" && cs.overflowY === "visible") continue;
          const ab = a.getBoundingClientRect();
          // The padding box: inside the borders, without the scrollbars.
          const box = {
            l: ab.left + a.clientLeft,
            t: ab.top + a.clientTop,
            r: ab.left + a.clientLeft + a.clientWidth,
            b: ab.top + a.clientTop + a.clientHeight,
          };
          const loss = area - areaOf(intersect(own, box));
          if (loss > tightestLoss) {
            tightestLoss = loss;
            tightest = { el: describe(a), rect: r({ x: box.l, y: box.t, width: box.r - box.l, height: box.b - box.t }) };
          }
          clip = intersect(clip, box);
        }
        const visibleArea = hidden ? 0 : areaOf(clip);
        let unoccluded = 0;
        if (visibleArea > 0) {
          let hits = 0;
          let n = 0;
          for (const fx of [0.15, 0.5, 0.85]) {
            for (const fy of [0.3, 0.7]) {
              n += 1;
              const hit = document.elementFromPoint(clip.l + (clip.r - clip.l) * fx, clip.t + (clip.b - clip.t) * fy);
              if (hit && root.contains(hit)) hits += 1;
            }
          }
          unoccluded = hits / n;
        }
        total += area;
        seen += visibleArea * unoccluded;
        out.spans.push({
          rect: r(b),
          visibleRect:
            visibleArea > 0 ? r({ x: clip.l, y: clip.t, width: clip.r - clip.l, height: clip.b - clip.t }) : null,
          area: Math.round(area),
          visibleArea: Math.round(visibleArea),
          unoccluded,
          emphasis: span.getAttribute("data-emphasis"),
          targetId: span.getAttribute("data-target-id"),
          tightestClip: tightest,
        });
      }
      out.flashArea = Math.round(total);
      out.visibleFraction = total > 0 ? seen / total : 0;
      // Finite running animations on the surface or its ancestors (the flash
      // pulse, the panel slide). Infinite ones (a spinner) never settle.
      out.animating = document.getAnimations().some((anim) => {
        if (anim.playState !== "running") return false;
        const effect = anim.effect as KeyframeEffect | null;
        const target = effect?.target as Element | null | undefined;
        if (!target || !(root.contains(target) || target.contains(root))) return false;
        return effect?.getComputedTiming().endTime !== Infinity;
      });
      return out;
    },
    { surface, unit, cardIndex, targetId },
  );
}

const sig = (m: SurfaceMeasure) =>
  JSON.stringify([m.spans.map((s) => s.rect), m.scroller?.scrollTop ?? null, m.cardRect, m.placeholder]);

/**
 * Re-measure until two consecutive readings agree and nothing on the surface
 * is animating: the render-settled condition. Bounded; reports whether it
 * settled.
 */
export async function settledMeasure(
  page: Page,
  surface: Surface,
  unit: number,
  cardIndex = -1,
  timeoutMs = 8_000,
  targetId: string | null = null,
): Promise<{ measure: SurfaceMeasure; settled: boolean }> {
  const deadline = Date.now() + timeoutMs;
  let previous = await measureSurface(page, surface, unit, cardIndex, targetId);
  for (;;) {
    await page.waitForTimeout(200);
    const current = await measureSurface(page, surface, unit, cardIndex, targetId);
    if (!current.animating && sig(current) === sig(previous)) return { measure: current, settled: true };
    if (Date.now() > deadline) return { measure: current, settled: false };
    previous = current;
  }
}

/**
 * Pixel confirmation over the surviving part of the flash: the share of
 * blue-tinted pixels, against a control strip of page just below (or above)
 * the passage. The settled highlight on white is about rgb(207, 228, 254).
 */
export async function pixelCheck(page: Page, m: SurfaceMeasure): Promise<PixelCheck | null> {
  const parts = m.spans.map((s) => s.visibleRect).filter((v): v is Rect => Boolean(v && v.w > 2 && v.h > 2));
  if (!parts.length) return null;
  const top = Math.min(...parts.map((p) => p.y));
  const bottom = Math.max(...parts.map((p) => p.y + p.h));
  const left = Math.min(...parts.map((p) => p.x));
  const right = Math.max(...parts.map((p) => p.x + p.w));
  const lineH = Math.max(...parts.map((p) => p.h));
  // Control: one line height of page, a line's gap below the passage, else above.
  const bounds = m.surface === "peek" && m.cardRect ? m.cardRect : m.scroller?.rect ?? { x: 0, y: 0, w: m.viewport.w, h: m.viewport.h };
  let control: Rect | null = { x: left, y: bottom + lineH, w: right - left, h: lineH };
  if (control.y + control.h > Math.min(bounds.y + bounds.h, m.viewport.h)) {
    control = { x: left, y: top - 2 * lineH, w: right - left, h: lineH };
    if (control.y < Math.max(bounds.y, 0)) control = null;
  }
  const y0 = Math.max(0, Math.min(top, control?.y ?? top));
  const y1 = Math.min(m.viewport.h, Math.max(bottom, control ? control.y + control.h : bottom));
  const x0 = Math.max(0, left);
  const x1 = Math.min(m.viewport.w, right);
  if (x1 - x0 < 2 || y1 - y0 < 2) return null;
  const clip = { x: x0, y: y0, width: x1 - x0, height: y1 - y0 };
  const png = await page.screenshot({ clip });
  return page.evaluate(
    async ({ b64, parts, control, origin }) => {
      const img = new Image();
      img.src = `data:image/png;base64,${b64}`;
      await img.decode();
      const c = document.createElement("canvas");
      c.width = img.naturalWidth;
      c.height = img.naturalHeight;
      const ctx = c.getContext("2d")!;
      ctx.drawImage(img, 0, 0);
      const scale = img.naturalWidth / origin.w;
      const score = (rect: { x: number; y: number; w: number; h: number }) => {
        const x = Math.max(0, Math.round((rect.x - origin.x) * scale) + 1);
        const y = Math.max(0, Math.round((rect.y - origin.y) * scale) + 1);
        const w = Math.min(c.width - x, Math.round(rect.w * scale) - 2);
        const h = Math.min(c.height - y, Math.round(rect.h * scale) - 2);
        if (w <= 0 || h <= 0) return { tinted: 0, n: 0 };
        const data = ctx.getImageData(x, y, w, h).data;
        let tinted = 0;
        for (let i = 0; i < data.length; i += 4) {
          if (data[i + 2] - data[i] >= 25 && data[i + 2] >= 170) tinted += 1;
        }
        return { tinted, n: data.length / 4 };
      };
      let tinted = 0;
      let n = 0;
      for (const p of parts) {
        const s = score(p);
        tinted += s.tinted;
        n += s.n;
      }
      const tint = n ? tinted / n : 0;
      let controlTint: number | null = null;
      if (control) {
        const s = score(control);
        controlTint = s.n ? s.tinted / s.n : null;
      }
      return {
        tint,
        control: controlTint,
        pixels: n,
        ok: tint >= 0.3 && tint - (controlTint ?? 0) >= 0.25,
      };
    },
    { b64: png.toString("base64"), parts, control, origin: { x: clip.x, y: clip.y, w: clip.width } },
  );
}

/** Drawn and visible for one (target, surface), with the evidence line. */
export async function judge(
  page: Page,
  surface: Surface,
  unit: number,
  cardIndex = -1,
  targetId: string | null = null,
): Promise<SurfaceResult> {
  const { measure, settled } = await settledMeasure(page, surface, unit, cardIndex, 8_000, targetId);
  const drawn = measure.canvasPainted && measure.spans.length > 0 && !measure.placeholder;
  let geometryVisible = drawn && measure.visibleFraction >= 0.5;
  if (surface === "panel") {
    geometryVisible = geometryVisible && measure.panelOpen === true && measure.stageInvisible === false;
  }
  const pixel = geometryVisible ? await pixelCheck(page, measure) : null;
  const visible = geometryVisible && Boolean(pixel?.ok);
  return { drawn, visible, geometryVisible, pixel, settled, measure, evidence: evidenceLine(measure, pixel) };
}

export function evidenceLine(m: SurfaceMeasure, pixel: PixelCheck | null): string {
  const bits: string[] = [`${m.surface} p${m.unit}`];
  if (!m.rootFound) return `${bits[0]}: ${m.surface === "peek" ? "no card" : "no panel"}`;
  if (m.surface === "panel") bits.push(`open=${m.panelOpen}`, `invisible=${m.stageInvisible}`, `follow=${m.followPill ? "off" : "on"}`);
  if (m.placeholder) bits.push("placeholder");
  if (m.errorText) bits.push(`error text "${m.errorText}"`);
  if (m.peekStateAttr) bits.push(`data-peek-state=${m.peekStateAttr} (client)`);
  if (!m.pageFound) return `${bits.join(" ")}: page not rendered`;
  bits.push(m.canvas ? `canvas ${m.canvas.width}x${m.canvas.height} ink=${m.canvas.ink}` : "no canvas");
  bits.push(`${m.spans.length} spans${m.targetId ? " for the target" : ""}${m.spanUnits.length > 1 ? ` on pages ${m.spanUnits.join("+")}` : ""}`);
  if (m.otherSpans) bits.push(`${m.otherSpans} other flash spans`);
  if (m.spans.length) {
    const ys = m.spans.map((s) => [s.rect.y, s.rect.y + s.rect.h]);
    bits.push(`at y=${Math.min(...ys.map((v) => v[0]))}-${Math.max(...ys.map((v) => v[1]))}`);
    const clip = m.spans.find((sp) => sp.tightestClip)?.tightestClip;
    if (clip) bits.push(`clipped by ${clip.el} y=${clip.rect.y}-${clip.rect.y + clip.rect.h}`);
    if (m.scroller) bits.push(`scroller y=${m.scroller.rect.y}-${m.scroller.rect.y + m.scroller.rect.h} top=${m.scroller.scrollTop}`);
    bits.push(`visible ${(m.visibleFraction * 100).toFixed(0)}%`);
  }
  if (pixel) bits.push(`tint ${pixel.tint.toFixed(2)} vs ${pixel.control === null ? "-" : pixel.control.toFixed(2)}`);
  return bits.join(" ");
}

// -- the JSON report, merged on disk so a restarted worker loses nothing ------

export const REPORT_PATH = path.join(process.cwd(), "test-results", "living-document-receipts.json");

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
