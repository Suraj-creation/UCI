/**
 * Draw receipts (living document): did the browser draw the agent's mark, and
 * could the user see it?
 *
 * The server tells the model where a passage is; only the browser knows
 * whether the page painted and the mark landed on screen. Each surface (the
 * inline peek card and the chat's document panel) measures its own target and
 * posts the latest state per (target, surface) to `POST /api/reading/receipts`.
 * The server keeps the latest state and whether any surface ever reported
 * `visible` (seen is sticky there, not here). No receipt means "unconfirmed",
 * never "failed": a target with no geometry (text grounding) posts nothing.
 *
 * Lazy chunks only (the peek, the panel, the reader). Not to be confused with
 * the submission receipts in `lib/session-api.ts`.
 *
 * Visibility is judged on geometry, never on opacity: the underline and
 * outline marks fade in over 0.9 s.
 */

import { useCallback, useEffect, useLayoutEffect, useRef, type RefObject } from "react";
import { apiFetch, apiUrl } from "@/lib/api";

export type DrawSurface = "peek" | "panel";
export const DRAW_RECEIPT_STORED = "dt:draw-receipt-stored";
/** What the server stores (`off_page` is unreachable from the client). */
export type DrawState = "visible" | "drawn" | "held" | "hidden" | "failed";
/**
 * The target page's paint: not yet, from its canvas, presumed after the
 * paint fallback (the canvas never settled), or failed (the page or the
 * document could not be rendered).
 */
export type DrawPaint = "pending" | "canvas" | "fallback" | "failed";

/** A box in client pixels. */
export interface DrawBox {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/** One flash span and every box that clips it (innermost first, viewport last). */
export interface SpanGeometry {
  box: DrawBox;
  clips: readonly DrawBox[];
}

/** At least this share of the mark's area must survive every clip. */
export const VISIBLE_SHARE = 0.5;

const area = (box: DrawBox) =>
  Math.max(0, box.right - box.left) * Math.max(0, box.bottom - box.top);

function intersect(a: DrawBox, b: DrawBox): DrawBox {
  return {
    left: Math.max(a.left, b.left),
    top: Math.max(a.top, b.top),
    right: Math.min(a.right, b.right),
    bottom: Math.min(a.bottom, b.bottom),
  };
}

/**
 * The share (0..1) of the marks' total area that survives intersection with
 * each span's clip boxes (the card window or the panel scroller, then the
 * viewport). Zero when the marks have no area at all.
 */
export function visibleFraction(spans: readonly SpanGeometry[]): number {
  let total = 0;
  let shown = 0;
  for (const span of spans) {
    total += area(span.box);
    shown += area(span.clips.reduce(intersect, span.box));
  }
  return total > 0 ? shown / total : 0;
}

export interface DrawInputs {
  paint: DrawPaint;
  /** The target's flash spans now in the DOM. */
  spans: readonly SpanGeometry[];
  /**
   * Panel only: the panel is open, the document tab active and the document
   * in a panel presentation. False is `hidden`.
   */
  shown?: boolean;
  /** Panel only: the user is not following, so the target was held. */
  held?: boolean;
}

/**
 * The state to report, or null while there is nothing to say yet (not
 * painted, or painted without the target's spans): nothing is posted then.
 *
 * Order: `hidden` (what the user has in front of them decides first), then
 * `held` (the target was never moved to, so its page's paint says nothing),
 * then `failed`, then `visible` / `drawn` from the geometry.
 */
export function drawStateFrom({
  paint,
  spans,
  shown = true,
  held = false,
}: DrawInputs): DrawState | null {
  if (!shown) return "hidden";
  if (held) return "held";
  if (paint === "failed" || paint === "fallback") return "failed";
  if (paint === "pending" || !spans.length) return null;
  return visibleFraction(spans) >= VISIBLE_SHARE ? "visible" : "drawn";
}

// -- DOM ----------------------------------------------------------------------

function boxOf(element: Element): DrawBox {
  const rect = element.getBoundingClientRect();
  return {
    left: rect.left,
    top: rect.top,
    right: rect.right,
    bottom: rect.bottom,
  };
}

/**
 * The boxes that clip *element*: every ancestor whose overflow is not
 * visible (up to and including a fixed-position one, whose own ancestors do
 * not clip it), then the viewport.
 */
export function clipBoxesFor(element: Element): DrawBox[] {
  const boxes: DrawBox[] = [];
  const view = element.ownerDocument.defaultView;
  let node = element.parentElement;
  while (node && view) {
    const style = view.getComputedStyle(node);
    const clips = [style.overflowX, style.overflowY, style.overflow].some(
      (value) => !!value && value !== "visible",
    );
    if (clips) {
      boxes.push(boxOf(node));
    }
    if (style.position === "fixed") break;
    node = node.parentElement;
  }
  boxes.push({
    left: 0,
    top: 0,
    right: view?.innerWidth ?? 0,
    bottom: view?.innerHeight ?? 0,
  });
  return boxes;
}

/** The flash spans drawn for *targetId* inside *root*, with their clips. */
export function spanGeometry(root: Element, targetId: string): SpanGeometry[] {
  return [...root.querySelectorAll<HTMLElement>("[data-target-id]")]
    .filter((span) => span.dataset.targetId === targetId)
    .map((span) => ({ box: boxOf(span), clips: clipBoxesFor(span) }));
}

/**
 * Call *onChange* (at most once a frame) when the layout under *root* may
 * have moved: a scroll inside it ended, it was resized, or a CSS transition
 * in it ended (the panel sliding in). Returns the cleanup.
 */
export function watchLayout(root: HTMLElement, onChange: () => void): () => void {
  const view = root.ownerDocument.defaultView;
  if (!view) return () => undefined;
  let frame: number | undefined;
  let settle: ReturnType<typeof setTimeout> | undefined;
  const run = () => {
    frame = undefined;
    onChange();
  };
  const schedule = () => {
    if (frame !== undefined) return;
    frame =
      typeof view.requestAnimationFrame === "function"
        ? view.requestAnimationFrame(run)
        : (view.setTimeout(run, 16) as unknown as number);
  };
  // `scrollend` where supported; otherwise a scroll that has been quiet a moment.
  const endEvent = "onscrollend" in view;
  const onScroll = () => {
    if (settle) clearTimeout(settle);
    settle = setTimeout(schedule, 150);
  };
  // Scroll events do not bubble: listen in the capture phase.
  if (endEvent) root.addEventListener("scrollend", schedule, true);
  else root.addEventListener("scroll", onScroll, true);
  root.addEventListener("transitionend", schedule);
  const resize =
    typeof ResizeObserver === "function" ? new ResizeObserver(schedule) : null;
  resize?.observe(root);
  return () => {
    if (endEvent) root.removeEventListener("scrollend", schedule, true);
    else root.removeEventListener("scroll", onScroll, true);
    root.removeEventListener("transitionend", schedule);
    resize?.disconnect();
    if (settle) clearTimeout(settle);
    if (frame !== undefined) {
      if (typeof view.cancelAnimationFrame === "function") view.cancelAnimationFrame(frame);
      else view.clearTimeout(frame);
    }
  };
}

// -- posting ------------------------------------------------------------------

export interface DrawReceipt {
  /** Null on a brand-new chat before the server named it: nothing is posted. */
  session_id: string | null | undefined;
  /** The peek knows its turn; the panel leaves it to the server. */
  turn_id?: string;
  target_id: string;
  surface: DrawSurface;
  state: DrawState;
}

/** The last state posted per key, for the life of the page. */
const posted = new Map<string, DrawState>();
const MAX_KEYS = 2000;

type Send = (body: string, sessionId: string, targetId: string) => Promise<unknown>;

const defaultSend: Send = (body, sessionId, targetId) =>
  apiFetch(apiUrl("/api/reading/receipts"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    keepalive: true,
    // A receipt is never worth a trip to the login page.
    skipAuthRedirect: true,
  }).then(response => {
    if (response.ok) {
      window.dispatchEvent(new CustomEvent(DRAW_RECEIPT_STORED, { detail: { sessionId, targetId } }));
    }
    return response;
  });

let send: Send = defaultSend;

/** Tests: replace the transport (null restores it) and forget what was posted. */
export function resetDrawReceipts(transport: Send | null = null): void {
  posted.clear();
  send = transport ?? defaultSend;
}

/**
 * Post *receipt* if its state changed for its key, and say whether it did.
 *
 * The key is (session, scope, target, surface). *scope* separates one showing
 * of the target from another: the peek's turn, the panel's request. Never
 * throws; a failed request is dropped (an unconfirmed receipt is fine).
 * *keepVisible*: once `visible`, a later `drawn` is not posted (the peek is
 * judged as it comes into view; scrolling on past it does not unsee it).
 */
export function postDrawReceipt(
  receipt: DrawReceipt,
  scope = "",
  { keepVisible = false }: { keepVisible?: boolean } = {},
): boolean {
  try {
    const session = receipt.session_id;
    if (!session || !receipt.target_id) return false;
    const key = JSON.stringify([
      session,
      scope || receipt.turn_id || "",
      receipt.target_id,
      receipt.surface,
    ]);
    const last = posted.get(key);
    if (last === receipt.state) return false;
    if (keepVisible && last === "visible" && receipt.state === "drawn") return false;
    if (posted.size >= MAX_KEYS) posted.clear();
    posted.set(key, receipt.state);
    const body = JSON.stringify({
      session_id: session,
      ...(receipt.turn_id ? { turn_id: receipt.turn_id } : {}),
      target_id: receipt.target_id,
      surface: receipt.surface,
      state: receipt.state,
    });
    void send(body, session, receipt.target_id).catch(() => undefined);
    return true;
  } catch {
    return false;
  }
}

// -- hooks ----------------------------------------------------------------------

let panelMounts = 0;

/** A target as the panel knows it: its id and the request that showed it. */
export interface PanelDrawTarget {
  id: string;
  nonce: number;
}

/**
 * The panel's receipts. *target* is what the document shows (only while a
 * document tab exists); *held* the target kept back while the user is not
 * following. *report* is the reader's paint for a target.
 */
export function usePanelDrawReceipts({
  root,
  sessionId,
  target,
  held,
  shown,
  report,
}: {
  root: RefObject<HTMLElement | null>;
  sessionId: string | null;
  target: PanelDrawTarget | null;
  held: PanelDrawTarget | null;
  shown: boolean;
  report: { targetId: string; paint: DrawPaint } | null;
}): void {
  // A panel instance never reuses another's request numbers.
  const mount = useRef(0);
  if (!mount.current) mount.current = ++panelMounts;
  const measure = useCallback(() => {
    const scope = (nonce: number) => `panel:${mount.current}:${nonce}`;
    if (held) {
      const state = drawStateFrom({ paint: "pending", spans: [], shown, held: true });
      if (state) {
        postDrawReceipt(
          { session_id: sessionId, target_id: held.id, surface: "panel", state },
          scope(held.nonce),
        );
      }
    }
    if (!target) return;
    const element = root.current;
    const paint = report?.targetId === target.id ? report.paint : "pending";
    const state = drawStateFrom({
      paint,
      spans: shown && element ? spanGeometry(element, target.id) : [],
      shown,
    });
    if (state) {
      postDrawReceipt(
        { session_id: sessionId, target_id: target.id, surface: "panel", state },
        scope(target.nonce),
      );
    }
  }, [root, sessionId, target, held, shown, report]);
  const measureRef = useRef(measure);
  useLayoutEffect(() => {
    measureRef.current = measure;
  });
  // After every change React knows about (paint, target, panel, tab)...
  useEffect(measure, [measure]);
  // ...and after the layout moves under it (scroll end, resize, the slide).
  useEffect(() => {
    const element = root.current;
    if (!element) return;
    return watchLayout(element, () => measureRef.current());
  }, [root]);
}

/**
 * The peek's receipt: posted after the paint, then measured again as the
 * card comes into view (until it has been seen there). *receipt* is null when
 * the card has no target (nothing located): nothing is posted.
 */
export function usePeekDrawReceipt({
  root,
  receipt,
  paint,
  surface = "peek",
}: {
  root: RefObject<HTMLElement | null>;
  receipt: { sessionId?: string; turnId?: string; targetId: string } | null;
  paint: DrawPaint;
  surface?: DrawSurface;
}): void {
  const sessionId = receipt?.sessionId;
  const turnId = receipt?.turnId;
  const targetId = receipt?.targetId;
  // Read through a ref, so the observer below outlives a new measure.
  const measureRef = useRef<() => DrawState | null>(() => null);
  useLayoutEffect(() => {
    measureRef.current = () => {
      const element = root.current;
      if (!targetId || !element) return null;
      const state = drawStateFrom({ paint, spans: spanGeometry(element, targetId) });
      if (state) {
        postDrawReceipt(
          {
            session_id: sessionId,
            turn_id: turnId,
            target_id: targetId,
            surface,
            state,
          },
          "",
          // A card mounted again (a reload of the list, scrolled away) keeps its seen state.
          { keepVisible: true },
        );
      }
      return state;
    };
  });
  useEffect(() => {
    measureRef.current();
  }, [sessionId, turnId, targetId, paint, surface]);
  // A page can report its paint before its mark is laid out: when the card is
  // resized mid-paint (the panel going back to the side widens the chat), the
  // spans arrive a render later and nothing the effect above watches changes.
  // Until the card has been seen, measure again when the mark's spans appear
  // or the card's layout moves.
  useEffect(() => {
    const element = root.current;
    if (!element || !targetId) return;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let stopLayout: () => void = () => undefined;
    const observer =
      typeof MutationObserver === "function"
        ? new MutationObserver(() => schedule())
        : null;
    const stop = () => {
      observer?.disconnect();
      stopLayout();
    };
    const run = () => {
      timer = undefined;
      if (measureRef.current() === "visible") stop();
    };
    function schedule() {
      if (timer === undefined) timer = setTimeout(run, 16);
    }
    observer?.observe(element, { childList: true, subtree: true });
    stopLayout = watchLayout(element, schedule);
    return () => {
      stop();
      if (timer !== undefined) clearTimeout(timer);
    };
  }, [root, targetId, surface]);
  useEffect(() => {
    const element = root.current;
    if (!element || !targetId || paint !== "canvas") return;
    if (typeof IntersectionObserver !== "function") return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        if (measureRef.current() === "visible") observer.disconnect();
      },
      { threshold: [0, 0.25, 0.5, 0.75, 1] },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, [root, targetId, paint]);
}
