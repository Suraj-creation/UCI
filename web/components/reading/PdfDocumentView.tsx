"use client";

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { Loader2, Minus, MoveHorizontal, Plus, Scan } from "lucide-react";
import { useTranslation } from "react-i18next";
import { loadPdfjs, pdfjsWasmUrl, type PdfDocument } from "@/lib/pdfjs-loader";
import type {
  AnnotationItem,
  NormalisedRect,
  ReadingTextSelector,
} from "@/lib/reading-api";
import { rawMaterialUrl } from "@/lib/reading-api";
import { contiguousBlocks } from "@/lib/reading-anchor";
import { domRangeForQuote } from "@/lib/reading-quote-locator";
import {
  passageColumn,
  passageZoomFactor,
  settleZoom,
  type PassageColumn,
  type ZoomState,
} from "@/lib/reading-passage-zoom";
import {
  cleanQuote,
  selectionTextWithoutLineNumbers,
  locatorOfSelection,
  normaliseRects,
} from "@/lib/reading-selection";
import type { DrawPaint } from "@/lib/reading-draw-receipts";
import { PdfPage } from "./PdfPage";

/** Pages kept rendered on each side of the viewport. */
const RENDER_MARGIN = 1;
/** Space between pages. */
const PAGE_GAP = 16;
/** Zoom bounds. The ceiling also bounds canvas memory (width x DPR squared). */
const MIN_PAGE_WIDTH = 160;
const MAX_PAGE_WIDTH = 2400;
const ZOOM_STEP = 1.25;
/** Wheel/touch ignored this long after the document opens or the agent jumps. */
const INPUT_QUIET_MS = 800;

export type EmphasisKind = "highlight" | "underline" | "outline";
export type ZoomMode = "fit_width" | "fit_page" | "passage";


const clampWidth = (width: number) =>
  Math.round(Math.max(MIN_PAGE_WIDTH, Math.min(MAX_PAGE_WIDTH, width)));

/** Fit-width: the scroller less room for the scrollbar gutter and margins. */
const fitWidthFor = (box: { width: number }) =>
  Math.max(240, Math.min(1100, box.width - 48));

function widthFor(
  box: { width: number; height: number },
  zoom: ZoomState,
  ratio: number,
): number {
  const fit = fitWidthFor(box);
  if (zoom.mode === "custom") return clampWidth(fit * zoom.factor);
  if (zoom.mode === "fit_page") {
    return clampWidth(Math.min(fit, (box.height - 2 * PAGE_GAP) / ratio));
  }
  return fit;
}

/** Horizontal and vertical extent of a set of normalised rects. */
function rectsBounds(rects: NormalisedRect[]) {
  const x0 = Math.min(...rects.map((rect) => rect[0]));
  const y0 = Math.min(...rects.map((rect) => rect[1]));
  const x1 = Math.max(...rects.map((rect) => rect[2]));
  const y1 = Math.max(...rects.map((rect) => rect[3]));
  return { x0, y0, x1, y1 };
}

export interface SelectionPayload {
  locator: number;
  quote: string;
  /**
   * The quote as reading text, when the page put something that is not text
   * into it (margin line numbers). Questions carry this; marks keep `quote`.
   */
  text?: string;
  rects: NormalisedRect[];
  sourceAnchor?: string;
  selectors?: ReadingTextSelector[];
  /** Viewport coordinates of the selection, for popover placement. */
  anchor: { x: number; y: number };
}

export interface JumpRequest {
  locator: number;
  quote?: string;
  /** Changes on every request so repeats of the same target still fire. */
  nonce: number;
  /** How the found quote is marked. Defaults to the highlight flash. */
  emphasis?: EmphasisKind;
  /** Zoom to apply with the jump; absent keeps the user's zoom. */
  zoom?: ZoomMode;
  /** False: the quote was not verified, so nothing is searched or marked. */
  verified?: boolean;
  /**
   * Where the server located the quote on the page. Drawn as given and never
   * searched for, so the mark is the passage the agent was told is marked.
   */
  rects?: NormalisedRect[];
  /** The rest of a passage that runs on to the next page. */
  continuation?: { locator: number; rects: NormalisedRect[] };
  /**
   * The evidence the mark stands for (the anchor id): `data-target-id` on
   * its spans, and the key of `onDraw` reports.
   */
  targetId?: string;
}

/** How far the jump's target page got: see `PdfDocumentViewProps.onDraw`. */
export interface DrawReport {
  targetId: string;
  paint: DrawPaint;
}

export interface PdfDocumentViewProps {
  materialId: string;
  materialRevision?: number;
  unitCount: number;
  annotations: AnnotationItem[];
  jump: JumpRequest | null;
  highlightedAnnotationId?: string | null;
  onSelection: (payload: SelectionPayload | null) => void;
  onAnnotationClick?: (annotation: AnnotationItem) => void;
  onVisibleLocatorChange?: (locator: number) => void;
  /**
   * The user moved the view themselves (wheel, touch, keys, scrollbar, zoom
   * buttons). Programmatic scrolling never calls it, so a guided reader can
   * tell "the user took over" from its own jumps and resize corrections.
   */
  onUserNavigate?: () => void;
  /**
   * The paint of the page carrying the current jump's mark (jumps with a
   * `targetId` only): reported when the mark is set and each time that page
   * paints or fails; `failed` also when the document cannot be opened. The
   * chat's draw receipts measure from it.
   */
  onDraw?: (report: DrawReport) => void;
}

/**
 * Scrolling PDF view with windowed rendering.
 *
 * Every page is laid out at its real height from the start (measured from page
 * one and refined as pages render), so the scrollbar is honest and jumping to a
 * locator lands in the right place without rendering the pages in between. Only
 * pages near the viewport hold a canvas — a 600-page book would otherwise
 * exhaust canvas memory long before the user reached the end.
 */
export function PdfDocumentView({
  materialId,
  materialRevision,
  unitCount,
  annotations,
  jump,
  highlightedAnnotationId,
  onSelection,
  onAnnotationClick,
  onVisibleLocatorChange,
  onUserNavigate,
  onDraw,
}: PdfDocumentViewProps) {
  const { t } = useTranslation();
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const documentUrl = rawMaterialUrl(materialId, materialRevision);
  // Loaded document and load error are both tagged with the material they
  // belong to, so switching documents invalidates them by derivation instead of
  // by a synchronous reset inside the effect (which would cascade a render).
  const [loaded, setLoaded] = useState<{
    url: string;
    doc: PdfDocument;
    ratio: number;
  } | null>(null);
  const [loadError, setLoadError] = useState<{
    url: string;
    message: string;
  } | null>(null);
  // Null until the scroller has been measured once.
  const [box, setBox] = useState<{ width: number; height: number } | null>(
    null,
  );
  const [zoom, setZoom] = useState<ZoomState>({ mode: "fit_width" });
  const committedWidthRef = useRef(0);
  const resizeAnchorRef = useRef<{
    doc: PdfDocument;
    locator: string;
    fraction: number;
    viewportOffset: number;
    /** Horizontal centre as a fraction of the content width. */
    centerX: number;
  } | null>(null);
  /** A passage to centre once the zoom it asked for has committed. */
  const pendingCenterRef = useRef<{
    locator: number;
    rects: NormalisedRect[];
    column?: PassageColumn;
  } | null>(null);
  /**
   * Until when wheel/touch input is not taken as the user taking over. A
   * trackpad's momentum keeps delivering wheel events to whatever is under
   * the pointer, including a panel that has just slid in under it, and that
   * is not the user reaching for this document.
   */
  const quietUntilRef = useRef(0);
  const quiet = () => {
    quietUntilRef.current = performance.now() + INPUT_QUIET_MS;
  };
  /**
   * Whether the user has moved the view (the same input that reports
   * `onUserNavigate`) since the current jump ran. A layout change re-reveals
   * the jump's passage only while this is false: the view is then still the
   * one the jump put there, and the user has not taken it over.
   */
  const userMovedRef = useRef(false);
  const onUserNavigateRef = useRef(onUserNavigate);
  useEffect(() => {
    onUserNavigateRef.current = onUserNavigate;
  }, [onUserNavigate]);
  const [visibleLocator, setVisibleLocator] = useState(1);
  // Tagged with the jump's nonce for the same reason: a stale flash cannot
  // outlive the request that produced it.
  const [flash, setFlash] = useState<{
    nonce: number;
    locator: number;
    rects: NormalisedRect[];
    emphasis: EmphasisKind;
    more?: { locator: number; rects: NormalisedRect[] };
    targetId?: string;
  } | null>(null);

  // Tagged with the nonce that produced it, so the previous jump's highlight is
  // superseded by derivation — no timer, and no way for a stale highlight to
  // outlive the request behind it. The mark itself persists until then; see the
  // `dt-reader-flash` rules for why it does not fade out.
  const activeFlash =
    flash && jump && flash.nonce === jump.nonce ? flash : null;
  // Read by the width layout effect, which must not re-run when it changes.
  const activeFlashRef = useRef(activeFlash);
  useLayoutEffect(() => {
    activeFlashRef.current = activeFlash;
  });

  const doc = loaded?.url === documentUrl ? loaded.doc : null;
  const fallbackRatio =
    loaded?.url === documentUrl ? loaded.ratio : 1.414; // A4 until measured
  const error = loadError?.url === documentUrl ? loadError.message : null;

  // -- draw reports ----------------------------------------------------------
  // Every page's latest paint, so a mark set on a page that painted earlier
  // is reported as drawn without waiting for a paint that will not come.
  const paintsRef = useRef(new Map<number, DrawPaint>());
  const onDrawRef = useRef(onDraw);
  useEffect(() => {
    onDrawRef.current = onDraw;
  }, [onDraw]);
  const reportDraw = useCallback(() => {
    const shown = activeFlashRef.current;
    if (!shown?.targetId) return;
    onDrawRef.current?.({
      targetId: shown.targetId,
      paint: paintsRef.current.get(shown.locator) ?? "pending",
    });
  }, []);
  const notePaint = useCallback(
    (locator: number, paint: DrawPaint) => {
      paintsRef.current.set(locator, paint);
      if (activeFlashRef.current?.locator === locator) reportDraw();
    },
    [reportDraw],
  );
  useEffect(() => {
    reportDraw();
  }, [activeFlash, reportDraw]);
  const failedTarget = error ? jump?.targetId : undefined;
  useEffect(() => {
    if (failedTarget) onDrawRef.current?.({ targetId: failedTarget, paint: "failed" });
  }, [failedTarget]);

  // -- document ------------------------------------------------------------

  useEffect(() => {
    let cancelled = false;
    // The loading task — not the document proxy — owns `destroy()`, and
    // destroying it is what releases the worker port and the buffered file.
    let task: { destroy: () => Promise<void> } | null = null;

    (async () => {
      try {
        const pdfjs = await loadPdfjs();
        const loadingTask = pdfjs.getDocument({
          url: documentUrl,
          // PDF.js loads OpenJPEG/JBIG2/QCMS from these assets when a PDF uses
          // JPEG2000 or other formats that are not decoded in pure JS.
          wasmUrl: pdfjsWasmUrl(),
          // The raw route sits behind the session cookie like every other API
          // route; pdf.js does its own fetching, so it needs telling.
          withCredentials: true,
        });
        task = loadingTask;
        const opened: PdfDocument = await loadingTask.promise;
        if (cancelled) return;
        const first = await opened.getPage(1);
        const viewport = first.getViewport({ scale: 1 });
        if (cancelled) return;
        setLoaded({
          url: documentUrl,
          doc: opened,
          ratio: viewport.width > 0 ? viewport.height / viewport.width : 1.414,
        });
      } catch (caught) {
        if (cancelled) return;
        setLoadError({
          url: documentUrl,
          message:
            caught instanceof Error
              ? caught.message
              : t("This document could not be opened."),
        });
      }
    })();

    return () => {
      cancelled = true;
      // Release the worker's copy of the file; without this each opened
      // document leaks a worker port for the life of the session.
      void task?.destroy();
    };
  }, [documentUrl, t]);

  // -- width and zoom ------------------------------------------------------

  const fitWidth = box ? fitWidthFor(box) : 0;
  const pageWidth = box ? widthFor(box, zoom, fallbackRatio) : 0;

  /**
   * Remember where the viewport is, in page terms, before the page width
   * changes, so the layout effect below can put the reader back on the same
   * line at the new scale (resize, zoom and presentation changes alike).
   */
  const captureAnchor = useCallback(() => {
    const element = scrollRef.current;
    if (!element || !doc) return;
    const rootRect = element.getBoundingClientRect();
    const pages = element.querySelectorAll<HTMLElement>("[data-reader-unit]");
    for (const page of pages) {
      const rect = page.getBoundingClientRect();
      if (rect.height <= 0 || rect.bottom <= rootRect.top) continue;
      if (rect.top >= rootRect.bottom) break;
      // The first visible page anchors the viewport's top edge. Keep the
      // point in page coordinates, plus any padding/gap above that page.
      // Coalesced notifications retain this anchor until the width commits.
      resizeAnchorRef.current = {
        doc,
        locator: page.dataset.readerUnit!,
        fraction: Math.max(0, (rootRect.top - rect.top) / rect.height),
        viewportOffset: Math.max(0, rect.top - rootRect.top),
        centerX:
          element.scrollWidth > 0
            ? (element.scrollLeft + element.clientWidth / 2) /
              element.scrollWidth
            : 0.5,
      };
      break;
    }
  }, [doc]);

  /** Put the centre of *rects* on *locator* in the middle of the viewport. */
  const centerOn = useCallback(
    (locator: number, rects: NormalisedRect[], column?: PassageColumn) => {
      const root = scrollRef.current;
      const page = root?.querySelector<HTMLElement>(
        `[data-reader-unit="${locator}"]`,
      );
      if (!root || !page || !rects.length) return;
      const rect = page.getBoundingClientRect();
      const rootRect = root.getBoundingClientRect();
      const { x0, y0, x1, y1 } = rectsBounds(rects);
      const cy = rect.top - rootRect.top + ((y0 + y1) / 2) * rect.height;
      root.scrollTop = Math.max(0, root.scrollTop + cy - root.clientHeight / 2);
      // Horizontally the column is aligned, not the quote: centred when it
      // fits, its left edge at the viewport's left when it does not.
      const left = column?.x0 ?? x0;
      const right = column?.x1 ?? x1;
      const columnLeft = rect.left - rootRect.left + left * rect.width;
      const columnWidth = (right - left) * rect.width;
      root.scrollLeft = Math.max(
        0,
        root.scrollLeft +
          (columnWidth <= root.clientWidth
            ? columnLeft + columnWidth / 2 - root.clientWidth / 2
            : columnLeft),
      );
    },
    [],
  );

  /**
   * Bring the passage itself into view. Scrolling to a page shows its top; a
   * passage further down would be marked off screen. Vertical only, and only
   * when needed: a passage already comfortably visible is left where it is.
   */
  const revealPassage = useCallback(
    (locator: number, rects: NormalisedRect[]) => {
      const root = scrollRef.current;
      const page = root?.querySelector<HTMLElement>(
        `[data-reader-unit="${locator}"]`,
      );
      if (!root || !page || !rects.length) return;
      const rect = page.getBoundingClientRect();
      const rootRect = root.getBoundingClientRect();
      // Where the passage starts: one that crosses a column break is two
      // blocks far apart, and the point between them shows neither.
      const { y0, y1 } = rectsBounds(contiguousBlocks(rects)[0] ?? rects);
      const top = rect.top - rootRect.top + y0 * rect.height;
      const bottom = rect.top - rootRect.top + y1 * rect.height;
      const margin = Math.min(72, root.clientHeight * 0.15);
      if (top >= margin && bottom <= root.clientHeight - margin) return;
      // A little above the middle: the eye reads on downwards from the mark.
      const anchor = root.clientHeight * 0.38;
      root.scrollTop = Math.max(
        0,
        root.scrollTop + (top + bottom) / 2 - anchor,
      );
    },
    [],
  );

  useLayoutEffect(() => {
    const previousWidth = committedWidthRef.current;
    committedWidthRef.current = pageWidth;
    const center = pendingCenterRef.current;
    if (center) {
      pendingCenterRef.current = null;
      resizeAnchorRef.current = null;
      centerOn(center.locator, center.rects, center.column);
      return;
    }
    const anchor = resizeAnchorRef.current;
    resizeAnchorRef.current = null;
    const root = scrollRef.current;
    if (!root) return;
    const page =
      anchor && anchor.doc === doc
        ? root.querySelector<HTMLElement>(
            `[data-reader-unit="${anchor.locator}"]`,
          )
        : null;
    if (anchor && page) {
      const rect = page.getBoundingClientRect();
      // Restore after the new page heights commit, before paint or the
      // visible locator effect can report the page at the old pixel scroll
      // position.
      root.scrollTop = Math.max(
        0,
        root.scrollTop +
          rect.top -
          root.getBoundingClientRect().top +
          anchor.fraction * rect.height -
          anchor.viewportOffset,
      );
      if (root.scrollWidth > root.clientWidth) {
        root.scrollLeft = Math.max(
          0,
          anchor.centerX * root.scrollWidth - root.clientWidth / 2,
        );
      }
    }
    // The anchor keeps the viewport's top line, so a passage further down
    // moves by the width ratio and can leave the viewport (wide view, panel
    // resize). The jump's passage is revealed again at the new size, unless
    // the user has moved the view since the jump.
    const shown = activeFlashRef.current;
    if (
      shown &&
      previousWidth > 0 &&
      previousWidth !== pageWidth &&
      !userMovedRef.current
    ) {
      revealPassage(shown.locator, shown.rects);
    }
  }, [doc, pageWidth, centerOn, revealPassage]);

  // The page width is derived from the viewport and the zoom. Whatever is
  // about to change either of them first calls `prepareWidth`, which anchors
  // the viewport while the DOM still shows the old width.
  const sizingRef = useRef({ zoom, ratio: fallbackRatio, box });
  useEffect(() => {
    sizingRef.current = { zoom, ratio: fallbackRatio, box };
  });
  const prepareWidth = useCallback(
    (next: number) => {
      if (next === committedWidthRef.current) {
        // A resize can return to the committed width before React renders.
        // Do not leave an unused anchor to override a later user scroll.
        if (!pendingCenterRef.current) resizeAnchorRef.current = null;
        return;
      }
      if (!resizeAnchorRef.current && !pendingCenterRef.current) {
        captureAnchor();
      }
    },
    [captureAnchor],
  );

  useEffect(() => {
    const element = scrollRef.current;
    if (!element) return;
    const measure = () => {
      const next = { width: element.clientWidth, height: element.clientHeight };
      // A hidden ancestor (display:none) measures 0x0: keep the last layout
      // rather than collapse every page to the minimum width.
      if (next.width === 0 && next.height === 0 && sizingRef.current.box) {
        return;
      }
      const { zoom: currentZoom, ratio, box: previous } = sizingRef.current;
      // A width change drops a passage zoom (it was fitted to the old width).
      const zoomAfter =
        previous && previous.width !== next.width
          ? settleZoom(currentZoom)
          : currentZoom;
      prepareWidth(widthFor(next, zoomAfter, ratio));
      if (zoomAfter !== currentZoom) {
        sizingRef.current = { ...sizingRef.current, zoom: zoomAfter };
        setZoom(zoomAfter);
      }
      setBox((current) =>
        current && current.width === next.width && current.height === next.height
          ? current
          : next,
      );
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [doc, prepareWidth]);


  /** Change the zoom, anchoring the viewport first. */
  const applyZoom = useCallback(
    (next: ZoomState) => {
      const { box: currentBox, ratio } = sizingRef.current;
      if (currentBox) prepareWidth(widthFor(currentBox, next, ratio));
      setZoom(next);
    },
    [prepareWidth],
  );
  /** A zoom the user chose: it is also the user taking over the view. */
  const userZoom = useCallback(
    (next: ZoomState) => {
      userMovedRef.current = true;
      onUserNavigateRef.current?.();
      applyZoom(next);
    },
    [applyZoom],
  );
  const stepZoom = useCallback(
    (direction: 1 | -1) => {
      const current = committedWidthRef.current || fitWidth;
      const factor =
        (current * (direction > 0 ? ZOOM_STEP : 1 / ZOOM_STEP)) / fitWidth;
      userZoom({ mode: "custom", factor });
    },
    [fitWidth, userZoom],
  );

  // -- user intent ---------------------------------------------------------
  //
  // Scroll events cannot tell the user from the reader: jumps, resize
  // anchoring and zoom all assign `scrollTop`. Input events can.
  useEffect(() => {
    const root = scrollRef.current;
    if (!root) return;
    const took = () => {
      userMovedRef.current = true;
      onUserNavigateRef.current?.();
    };
    const scrolled = () => {
      if (performance.now() >= quietUntilRef.current) took();
    };
    const keys = new Set([
      "ArrowUp",
      "ArrowDown",
      "ArrowLeft",
      "ArrowRight",
      "PageUp",
      "PageDown",
      "Home",
      "End",
      " ",
    ]);
    const onKey = (event: KeyboardEvent) => {
      if (keys.has(event.key)) took();
    };
    // A press on the scroller itself, in its scrollbar gutter (right of or
    // below the client box). A click on the grey desk around the pages is
    // not navigation.
    const onPointer = (event: PointerEvent) => {
      if (event.target !== root) return;
      const box = root.getBoundingClientRect();
      if (
        event.clientX >= box.left + root.clientWidth ||
        event.clientY >= box.top + root.clientHeight
      ) {
        took();
      }
    };
    root.addEventListener("wheel", scrolled, { passive: true });
    root.addEventListener("touchmove", scrolled, { passive: true });
    root.addEventListener("keydown", onKey);
    root.addEventListener("pointerdown", onPointer);
    if (doc) quiet();
    return () => {
      root.removeEventListener("wheel", scrolled);
      root.removeEventListener("touchmove", scrolled);
      root.removeEventListener("keydown", onKey);
      root.removeEventListener("pointerdown", onPointer);
    };
  }, [doc]);

  // -- which page is on screen --------------------------------------------

  /**
   * Track the page on screen from scroll position, measured directly.
   *
   * Deliberately not an `IntersectionObserver`. That was the first
   * implementation and it does not fire at all in some embedded browsers — which
   * silently froze the render window at page 1, so scrolling to page 10 showed a
   * blank placeholder forever. Rect maths on a throttled scroll event has no
   * such dependency, and "which page covers the most of the viewport" is a
   * question it answers directly.
   */
  useEffect(() => {
    const root = scrollRef.current;
    if (!root || !doc) return;

    let frame = 0;
    const measure = () => {
      frame = 0;
      const rootRect = root.getBoundingClientRect();
      const pages = root.querySelectorAll<HTMLElement>("[data-reader-unit]");
      let best: { locator: number; covered: number } | null = null;
      for (const page of pages) {
        const rect = page.getBoundingClientRect();
        const covered =
          Math.min(rect.bottom, rootRect.bottom) -
          Math.max(rect.top, rootRect.top);
        if (covered <= 0) continue;
        const locator = Number(page.dataset.readerUnit ?? "0");
        if (!locator) continue;
        if (!best || covered > best.covered) best = { locator, covered };
      }
      if (best)
        setVisibleLocator((current) =>
          current === best.locator ? current : best.locator,
        );
    };

    const onScroll = () => {
      // One measurement per frame: a fast flick fires scroll dozens of times and
      // each measurement walks every page element.
      if (!frame) frame = window.requestAnimationFrame(measure);
    };

    measure();
    root.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      root.removeEventListener("scroll", onScroll);
      if (frame) window.cancelAnimationFrame(frame);
    };
  }, [doc, unitCount, pageWidth]);

  useEffect(() => {
    onVisibleLocatorChange?.(visibleLocator);
  }, [visibleLocator, onVisibleLocatorChange]);

  /**
   * Which pages hold a canvas: those near the viewport, plus those near an
   * outstanding jump target.
   *
   * The jump anchor matters — a jump to a distant page has to render it *before*
   * its text layer can be searched for the quote, and waiting for the smooth
   * scroll to bring it into view first would time the search out.
   */
  const isActive = useCallback(
    (locator: number) => {
      const near = (anchor: number) =>
        Math.abs(locator - anchor) <= RENDER_MARGIN;
      return near(visibleLocator) || (jump ? near(jump.locator) : false);
    },
    [visibleLocator, jump],
  );

  // -- jumping -------------------------------------------------------------

  const scrollToLocator = useCallback((locator: number) => {
    const root = scrollRef.current;
    if (!root) return false;
    const target = root.querySelector<HTMLElement>(
      `[data-reader-unit="${locator}"]`,
    );
    if (!target) return false;
    // Measured, not `offsetTop`: the nearest positioned ancestor is the reader
    // shell (it is absolutely positioned), not this scroll container, so
    // `offsetTop` is off by the header's height. Rect maths is independent of
    // the offset-parent chain and cannot drift when the chrome above changes.
    const top =
      target.getBoundingClientRect().top -
      root.getBoundingClientRect().top +
      root.scrollTop -
      PAGE_GAP;
    // Assigned, never animated. Programmatic smooth scrolling is silently a
    // no-op in some embedded browsers, and `scroll-behavior` in CSS would make
    // this assignment inherit that failure — a citation jump that does nothing
    // is far worse than one that does not glide.
    root.scrollTop = Math.max(0, top);
    return true;
  }, []);

  /**
   * Zoom so the passage's text column and a couple of lines around it are
   * comfortably readable, then centre the passage on it. Never clips the
   * column: in a narrow viewport this may not zoom at all.
   */
  const zoomToPassage = useCallback(
    (locator: number, rects: NormalisedRect[], lines: NormalisedRect[]) => {
      const root = scrollRef.current;
      if (!root || !rects.length) return;
      const column = passageColumn(rects, lines);
      const factor = passageZoomFactor({
        column,
        fitWidth,
        // The page gutter (px-6) and a little air.
        availableWidth: root.clientWidth - 56,
        availableHeight: root.clientHeight,
        ratio: fallbackRatio,
      });
      if (clampWidth(fitWidth * factor) === committedWidthRef.current) {
        centerOn(locator, rects, column);
        return;
      }
      pendingCenterRef.current = { locator, rects, column };
      setZoom({ mode: "custom", factor, byAgent: true });
    },
    [fitWidth, fallbackRatio, centerOn],
  );
  // Read through a ref so a resize (which changes fit-width) does not re-run
  // the jump effect and drag the reader back to the target.
  const zoomToPassageRef = useRef(zoomToPassage);
  useEffect(() => {
    zoomToPassageRef.current = zoomToPassage;
  }, [zoomToPassage]);

  useEffect(() => {
    if (!jump || !doc) return;
    const locator = Math.min(Math.max(1, jump.locator), unitCount);
    const nonce = jump.nonce;
    // An unverified quote is not searched for: drawing it would claim a
    // passage the server could not find.
    const quote = jump.verified === false ? undefined : jump.quote;
    const located =
      jump.verified !== false && jump.rects?.length ? jump.rects : null;
    const more = located ? jump.continuation : undefined;
    const emphasis = jump.emphasis ?? "highlight";
    const zoomTo = jump.zoom;
    let cancelled = false;
    let timer: number | undefined;

    // Scrolling and searching both wait a frame: the jump may have just widened
    // the render window, and the target page needs to exist in the DOM first.
    let scrollTries = 0;
    const run = () => {
      if (cancelled) return;
      quiet();
      // A new jump: the view is the reader's again until the user moves it.
      userMovedRef.current = false;
      if (!scrollToLocator(locator)) {
        // The page div may not be in the DOM for a frame after a jump widens the
        // render window. Bounded, so a locator that never appears (a truncated
        // document, say) cannot spin forever.
        scrollTries += 1;
        if (scrollTries <= 20) timer = window.setTimeout(run, 120);
        return;
      }
      const current = sizingRef.current.zoom;
      const nextZoom: ZoomState | null =
        zoomTo === "fit_width" || zoomTo === "fit_page"
          ? { mode: zoomTo }
          : !zoomTo && settleZoom(current) !== current
            ? settleZoom(current) // a later jump does not inherit a passage zoom
            : null;
      if (nextZoom) {
        // The page is on screen now: anchor it so the width change lands on
        // it, then change the width.
        resizeAnchorRef.current = null;
        captureAnchor();
        applyZoom(nextZoom);
      }
      if (located) {
        // The server already found the passage: mark it now. No text layer is
        // needed, so the mark does not wait for the page to finish rendering.
        setFlash({ nonce, locator, rects: located, emphasis, more, targetId: jump.targetId });
        if (zoomTo !== "passage") {
          revealPassage(locator, located);
          // Once more after a zoom change has settled the page heights.
          if (nextZoom) {
            timer = window.setTimeout(() => {
              if (!cancelled) revealPassage(locator, located);
            }, 180);
          }
          return;
        }
        // Passage zoom wants the page's lines, for the column the passage is
        // in; they come from the text layer when it is ready.
        let tries = 0;
        const zoomIn = () => {
          if (cancelled) return;
          tries += 1;
          const page = scrollRef.current?.querySelector<HTMLElement>(
            `[data-reader-unit="${locator}"]`,
          );
          const layer = page?.querySelector<HTMLElement>(".textLayer");
          const box = page?.getBoundingClientRect();
          const ready = Boolean(layer && layer.childElementCount > 0 && box);
          if (!ready && tries < 25) {
            timer = window.setTimeout(zoomIn, 120);
            return;
          }
          const lines =
            ready && layer && box
              ? normaliseRects(
                  [...layer.querySelectorAll("span")].map((span) =>
                    span.getBoundingClientRect(),
                  ),
                  {
                    left: box.left,
                    top: box.top,
                    width: box.width,
                    height: box.height,
                  },
                )
              : [];
          zoomToPassageRef.current(locator, located, lines);
        };
        timer = window.setTimeout(zoomIn, 60);
        return;
      }
      if (!quote) return;
      let attempts = 0;
      const findQuote = () => {
        if (cancelled) return;
        attempts += 1;
        const root = scrollRef.current;
        const page = root?.querySelector<HTMLElement>(
          `[data-reader-unit="${locator}"]`,
        );
        const layer = page?.querySelector<HTMLElement>(".textLayer");
        if (layer && layer.childElementCount > 0) {
          // A quote the server verified is found whole or not marked at all.
          const range = domRangeForQuote(layer, quote, {
            prefix: jump.verified !== true,
          });
          const box = page?.getBoundingClientRect();
          if (range && box) {
            const rects = normaliseRects([...range.getClientRects()], {
              left: box.left,
              top: box.top,
              width: box.width,
              height: box.height,
            });
            if (rects.length) {
              setFlash({ nonce, locator, rects, emphasis, targetId: jump.targetId });
              if (zoomTo !== "passage") revealPassage(locator, rects);
              if (zoomTo === "passage") {
                // The lines of the page, for the column the passage sits in.
                const lines = normaliseRects(
                  [...layer.querySelectorAll("span")].map((span) =>
                    span.getBoundingClientRect(),
                  ),
                  {
                    left: box.left,
                    top: box.top,
                    width: box.width,
                    height: box.height,
                  },
                );
                zoomToPassageRef.current(locator, rects, lines);
              }
              return;
            }
          }
        }
        // Keep trying on a miss rather than giving up: a text layer is populated
        // progressively, so "has some children" does not mean "has all of them"
        // — a quote spanning a not-yet-rendered span would be lost forever if
        // the first non-empty poll were treated as final. Bounded, so a quote
        // that genuinely is not on the page (an image caption, a scan) stops
        // polling; the page is still scrolled into view, which is the useful
        // part of the request.
        if (attempts < 25) timer = window.setTimeout(findQuote, 120);
      };
      timer = window.setTimeout(findQuote, 140);
    };
    timer = window.setTimeout(run, 0);

    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [
    jump,
    doc,
    unitCount,
    scrollToLocator,
    captureAnchor,
    applyZoom,
    revealPassage,
  ]);

  // -- selection -----------------------------------------------------------

  const handlePointerUp = useCallback(() => {
    const selection = window.getSelection();
    if (!selection || selection.isCollapsed || selection.rangeCount === 0) {
      onSelection(null);
      return;
    }
    const range = selection.getRangeAt(0);
    const root = scrollRef.current;
    if (!root || !root.contains(range.commonAncestorContainer)) {
      onSelection(null);
      return;
    }
    const quote = cleanQuote(selection.toString());
    if (!quote) {
      onSelection(null);
      return;
    }

    // Attribute the selection to the page it started on, and measure against
    // that page's box so the rects are in its own normalised space.
    const startElement =
      range.startContainer.nodeType === Node.ELEMENT_NODE
        ? (range.startContainer as HTMLElement)
        : range.startContainer.parentElement;
    const page = startElement?.closest<HTMLElement>("[data-reader-unit]");
    const locator = locatorOfSelection([
      Number(page?.dataset.readerUnit ?? "0") || null,
    ]);
    if (!page || !locator) {
      onSelection(null);
      return;
    }

    const box = page.getBoundingClientRect();
    const clientRects = [...range.getClientRects()];
    const rects = normaliseRects(clientRects, {
      left: box.left,
      top: box.top,
      width: box.width,
      height: box.height,
    });
    if (!rects.length) {
      onSelection(null);
      return;
    }
    const last = clientRects[clientRects.length - 1];
    const text = selectionTextWithoutLineNumbers(range);
    onSelection({
      locator,
      quote,
      ...(text ? { text } : {}),
      rects,
      anchor: { x: last.left + last.width / 2, y: last.top },
    });
  }, [onSelection]);

  // -- render --------------------------------------------------------------

  if (error) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 px-8 text-center">
        <p className="text-[13px] font-medium text-[var(--foreground)]">
          {t("This document could not be opened.")}
        </p>
        <p className="max-w-[420px] text-[12px] text-[var(--muted-foreground)]">
          {error}
        </p>
      </div>
    );
  }

  const zoomButton =
    "inline-flex h-8 w-8 items-center justify-center rounded-md text-[var(--muted-foreground)] transition hover:bg-[var(--muted)] hover:text-[var(--foreground)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]";

  return (
    <div className="relative h-full">
    <div
      ref={scrollRef}
      onMouseUp={handlePointerUp}
      // The desk the pages lie on. This was `bg-[var(--muted)]/40`, which
      // compiles to nothing here — a var() colour has no channels for the
      // `/NN` modifier to reach into, so the rule was dropped and the desk
      // rendered the same white as the paper on it. `--secondary` is the
      // token for exactly this: one step back from the page.
      className="dt-reader-scroll h-full overflow-auto overscroll-contain bg-[var(--secondary)] px-6 py-4"
    >
      {!doc ? (
        <div className="flex h-full items-center justify-center gap-2 text-[12px] text-[var(--muted-foreground)]">
          <Loader2 size={14} className="animate-spin" />
          {t("Opening document…")}
        </div>
      ) : (
        // `w-max min-w-full`: a page zoomed wider than the viewport scrolls
        // horizontally instead of being centred off its left edge.
        <div
          className="flex w-max min-w-full flex-col items-center"
          style={{ gap: PAGE_GAP }}
        >
          {Array.from({ length: unitCount }, (_, index) => index + 1).map(
            (locator) => (
              <PdfPage
                key={locator}
                doc={doc}
                locator={locator}
                width={pageWidth}
                fallbackRatio={fallbackRatio}
                active={isActive(locator)}
                annotations={annotations}
                highlightedAnnotationId={highlightedAnnotationId}
                flashRects={
                  activeFlash?.locator === locator
                    ? activeFlash.rects
                    : activeFlash?.more?.locator === locator
                      ? activeFlash.more.rects
                      : undefined
                }
                flashKind={activeFlash?.emphasis}
                flashTargetId={activeFlash?.targetId}
                onAnnotationClick={onAnnotationClick}
                onRendered={(source) => notePaint(locator, source)}
                onRenderError={() => notePaint(locator, "failed")}
              />
            ),
          )}
        </div>
      )}
    </div>
      {doc && (
        <div
          role="group"
          aria-label={t("Zoom")}
          className="absolute bottom-3 right-5 z-10 flex items-center gap-0.5 rounded-lg border border-[var(--border)] bg-[var(--background)] p-0.5 shadow-md"
        >
          <button
            type="button"
            className={zoomButton}
            aria-label={t("Zoom out")}
            onClick={() => stepZoom(-1)}
          >
            <Minus size={14} />
          </button>
          <button
            type="button"
            className={zoomButton}
            aria-label={t("Zoom in")}
            onClick={() => stepZoom(1)}
          >
            <Plus size={14} />
          </button>
          <button
            type="button"
            className={zoomButton}
            aria-label={t("Fit width")}
            aria-pressed={zoom.mode === "fit_width"}
            onClick={() => userZoom({ mode: "fit_width" })}
          >
            <MoveHorizontal size={14} />
          </button>
          <button
            type="button"
            className={zoomButton}
            aria-label={t("Fit page")}
            aria-pressed={zoom.mode === "fit_page"}
            onClick={() => userZoom({ mode: "fit_page" })}
          >
            <Scan size={14} />
          </button>
        </div>
      )}
    </div>
  );
}
