"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { loadPdfjs, outputScale, type PdfDocument } from "@/lib/pdfjs-loader";
import type { AnnotationItem } from "@/lib/reading-api";
import { AnnotationLayer } from "./AnnotationLayer";

export interface PdfPageProps {
  doc: PdfDocument;
  locator: number;
  /** CSS width the page should occupy; height follows the page's aspect ratio. */
  width: number;
  /** Placeholder aspect ratio (height / width) until the real page is measured. */
  fallbackRatio: number;
  /** False while the page is far outside the viewport — keeps memory bounded. */
  active: boolean;
  annotations: AnnotationItem[];
  highlightedAnnotationId?: string | null;
  /** Transient highlight from `reader_goto`, as normalised rects. */
  flashRects?: Array<[number, number, number, number]>;
  /** How the transient mark is drawn. */
  flashKind?: "highlight" | "underline" | "outline";
  /** The target the transient mark belongs to, as `data-target-id` on its spans. */
  flashTargetId?: string;
  onAnnotationClick?: (annotation: AnnotationItem) => void;
  /**
   * Called when the page reaches its failed state: the canvas could not be
   * drawn (whether or not the text layer was built), or the render threw.
   */
  onRenderError?: () => void;
  /**
   * Called each time the canvas has painted at the current size (or the paint
   * is presumed done, see `PAINT_SETTLE_FALLBACK_MS`). The transient flash is
   * drawn only from then on, so a mark never sits on a blank page. `source`
   * says which: `fallback` when the bound ran out first; a canvas that
   * settles after that is reported once more, as `canvas`.
   */
  onRendered?: (source: "canvas" | "fallback") => void;
}

/**
 * How long a canvas render may stay unsettled before the page counts as
 * painted anyway. Some embedded browsers paint the page but never settle the
 * render promise (see the render effect); without a bound the agent's mark
 * would never appear there.
 */
export const PAINT_SETTLE_FALLBACK_MS = 2500;

/** The render a "painted" state belongs to; any change makes it stale. */
interface PaintTag {
  doc: PdfDocument;
  locator: number;
  width: number;
}

/**
 * One rendered PDF page: canvas, selectable text layer, annotation overlay.
 *
 * Rendering is gated on `active` and every effect cancels its in-flight work,
 * because scrolling a long document mounts and unmounts pages faster than
 * pdf.js can finish: without cancellation the canvas of a page that scrolled
 * away keeps decoding, and a late `render` can paint over a newer one.
 *
 * The page keeps its measured height while inactive, so deactivating it does not
 * collapse the scroll container and yank the reader's position.
 */
export function PdfPage({
  doc,
  locator,
  width,
  fallbackRatio,
  active,
  annotations,
  highlightedAnnotationId,
  flashRects,
  flashKind,
  flashTargetId,
  onAnnotationClick,
  onRenderError,
  onRendered,
}: PdfPageProps) {
  const { t } = useTranslation();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const textLayerRef = useRef<HTMLDivElement | null>(null);
  const [ratio, setRatio] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);
  // Refs, so a new callback identity never re-runs the render effect.
  const errorRef = useRef(onRenderError);
  const renderedRef = useRef(onRendered);
  useEffect(() => {
    errorRef.current = onRenderError;
    renderedRef.current = onRendered;
  }, [onRenderError, onRendered]);
  // Which render the canvas last finished painting. Tagged rather than a
  // flag, so a new size or document makes it stale by derivation: the canvas
  // is cleared before it is redrawn, and the flash must wait for the redraw.
  const [paintedFor, setPaintedFor] = useState<PaintTag | null>(null);
  // An inactive page's bitmap is freed (below), so it is no longer painted.
  if (!active && paintedFor) setPaintedFor(null);
  const painted =
    active &&
    paintedFor?.doc === doc &&
    paintedFor.locator === locator &&
    paintedFor.width === width;

  const height = Math.round(width * (ratio ?? fallbackRatio));

  useEffect(() => {
    if (!active || width <= 0) return;
    let cancelled = false;
    let renderTask: { cancel: () => void } | null = null;
    let textLayer: { cancel: () => void } | null = null;
    let fallback: ReturnType<typeof setTimeout> | undefined;

    (async () => {
      try {
        const pdfjs = await loadPdfjs();
        const page = await doc.getPage(locator);
        if (cancelled) return;

        const base = page.getViewport({ scale: 1 });
        if (base.width > 0) {
          setRatio(base.height / base.width);
        }
        const scale = width / base.width;
        const viewport = page.getViewport({ scale });

        // Canvas and text layer are rendered CONCURRENTLY and independently.
        // The text layer needs only the viewport and the page's text content —
        // it has no dependency on the bitmap being finished — so chaining it
        // behind the canvas render promise only made selection and quote
        // highlighting hostage to that promise settling. Some embedded browsers
        // paint the page but never settle it, which produced a document that
        // looked perfect and could not be selected at all.
        const paintCanvas = async () => {
          const canvas = canvasRef.current;
          if (!canvas) return;
          const dpr = outputScale();
          canvas.width = Math.floor(viewport.width * dpr);
          canvas.height = Math.floor(viewport.height * dpr);
          canvas.style.width = `${Math.floor(viewport.width)}px`;
          canvas.style.height = `${Math.floor(viewport.height)}px`;
          // `canvas` only, never alongside `canvasContext`: pdf.js documents the
          // context parameter as backwards-compatibility requiring
          // `canvas: null`, and passing both is an unsupported combination.
          renderTask = page.render({
            canvas,
            viewport,
            transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : undefined,
          });
          await (renderTask as unknown as { promise: Promise<void> }).promise;
        };

        const buildTextLayer = async () => {
          const textContent = await page.getTextContent();
          // Re-checked after the await: two runs of this effect (a resize
          // mid-render) would otherwise both reach `render()` on the same
          // container and the loser would wipe the winner's spans.
          if (cancelled) return;
          const container = textLayerRef.current;
          if (!container) return;
          container.replaceChildren();
          // pdf.js positions the spans with `--total-scale-factor`; without it
          // every run collapses to the same tiny size and selection is useless.
          container.style.setProperty("--total-scale-factor", String(scale));
          const layer = new pdfjs.TextLayer({
            textContentSource: textContent,
            container,
            viewport,
          });
          textLayer = layer as unknown as { cancel: () => void };
          await layer.render();
        };

        // The canvas is what the reader sees: the flash waits for it. Marked
        // the moment it paints, not when the text layer is also done.
        let settled = false;
        let presumed = false;
        const markPainted = (source: "canvas" | "fallback") => {
          if (cancelled) return;
          if (settled) {
            // The bound ran out first and the canvas has now really painted:
            // nothing changes on screen, but the paint is no longer presumed.
            if (presumed && source === "canvas") {
              presumed = false;
              renderedRef.current?.("canvas");
            }
            return;
          }
          settled = true;
          presumed = source === "fallback";
          setPaintedFor({ doc, locator, width });
          renderedRef.current?.(source);
        };
        const canvasPainted = paintCanvas();
        canvasPainted.then(
          () => markPainted("canvas"),
          () => {
            settled = true;
          },
        );
        fallback = setTimeout(() => markPainted("fallback"), PAINT_SETTLE_FALLBACK_MS);

        // allSettled: a canvas failure must not cost the page its text layer,
        // and vice versa: the text layer alone still serves selection and
        // quote search. But a page whose canvas failed shows nothing, so that
        // is reported as the failed state (a cancelled render is not a failure).
        const [canvasOutcome] = await Promise.allSettled([
          canvasPainted,
          buildTextLayer(),
        ]);
        if (cancelled) return;
        const fatal =
          canvasOutcome.status === "rejected" &&
          (canvasOutcome.reason as { name?: string } | null)?.name !==
            "RenderingCancelledException";
        setFailed(fatal);
        if (fatal) errorRef.current?.();
      } catch (error) {
        // pdf.js throws RenderingCancelledException on a cancelled task — that
        // is the normal path when scrolling, not a failure to report.
        const name = (error as { name?: string } | null)?.name ?? "";
        if (!cancelled && name !== "RenderingCancelledException") {
          setFailed(true);
          errorRef.current?.();
        }
      }
    })();

    return () => {
      cancelled = true;
      if (fallback) clearTimeout(fallback);
      try {
        renderTask?.cancel();
      } catch {
        // Already settled.
      }
      try {
        textLayer?.cancel();
      } catch {
        // Already settled.
      }
    };
  }, [doc, locator, width, active]);

  // Free the canvas bitmap when the page scrolls far away. Without this a
  // 600-page document accumulates every page it ever showed.
  useEffect(() => {
    if (active) return;
    const canvas = canvasRef.current;
    if (canvas) {
      canvas.width = 0;
      canvas.height = 0;
    }
    textLayerRef.current?.replaceChildren();
  }, [active]);

  const pageAnnotations = useMemo(
    () => annotations.filter((a) => a.locator === locator),
    [annotations, locator],
  );

  return (
    <div
      data-reader-unit={locator}
      className="relative mx-auto shrink-0 overflow-hidden rounded-[10px] bg-white shadow-[0_1px_3px_rgba(0,0,0,0.10),0_8px_24px_-12px_rgba(0,0,0,0.18)] ring-1 ring-black/[0.06]"
      style={{ width, height }}
    >
      <canvas ref={canvasRef} className="block h-full w-full" />
      <div
        ref={textLayerRef}
        className="textLayer"
        // The text layer is the selection surface; annotations sit above it but
        // must not swallow drags, so only this layer takes pointer events.
        style={{ pointerEvents: "auto" }}
      />
      <AnnotationLayer
        annotations={pageAnnotations}
        highlightedAnnotationId={highlightedAnnotationId}
        // Never over a blank page: the mark waits for the canvas, and a page
        // whose canvas failed shows the failure instead.
        flashRects={painted && !failed ? flashRects : undefined}
        flashKind={flashKind}
        flashTargetId={flashTargetId}
        onAnnotationClick={onAnnotationClick}
      />
      {!active && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
          <span className="font-mono text-[11px] text-black/25">{locator}</span>
        </div>
      )}
      {failed && (
        // Click-through: a text layer that was built stays selectable.
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-white/90 px-6 text-center">
          <span className="text-[12px] text-[var(--muted-foreground)]">
            {t("This page could not be rendered.")}
          </span>
        </div>
      )}
    </div>
  );
}
