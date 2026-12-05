"use client";

import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
} from "react";
import { useTranslation } from "react-i18next";
import { loadPdfjs, pdfjsWasmUrl, type PdfDocument } from "@/lib/pdfjs-loader";
import { rawMaterialUrl, type NormalisedRect } from "@/lib/reading-api";
import { domRangeForQuote } from "@/lib/reading-quote-locator";
import { normaliseRects } from "@/lib/reading-selection";
import { PdfPage } from "@/components/reading/PdfPage";
import { PEEK_EDGE_FADE, peekFrame } from "@/lib/reading-peek-frame";

/** Soft edge where the window cuts the page mid-sheet (alpha only: any theme). */
const FADE_PX = PEEK_EDGE_FADE;
/** Keep documents briefly after the last peek unmounts (scrolling back). */
const RELEASE_DELAY_MS = 30_000;

export interface DocumentPeekRegionProps {
  materialId: string;
  materialRevision?: number;
  locator: number;
  /** Absent when unverified: nothing is searched for or drawn. */
  quote?: string;
  /**
   * Where the server located the quote. Drawn as given; the page is searched
   * for the quote only when these are absent (an older stored event).
   */
  located?: NormalisedRect[];
  emphasis?: "highlight" | "underline" | "outline";
  /** The located target: `data-target-id` on the mark's spans (draw receipts). */
  targetId?: string;
  /**
   * The page's paint, for the card's draw state: from the canvas, presumed
   * after the paint bound, or failed (then `onUnavailable` follows).
   */
  onPaint?: (paint: "canvas" | "fallback" | "failed") => void;
  /** The document could not be opened; the shell falls back to text. */
  onUnavailable: () => void;
  onOpen: () => void;
}

/**
 * One loaded document per material, shared by every peek of it, so a long
 * conversation full of peeks opens one pdf.js document, not one per card.
 */
const documents = new Map<
  string,
  {
    promise: Promise<PdfDocument>;
    destroy: () => void;
    refs: number;
    timer?: ReturnType<typeof setTimeout>;
  }
>();

function acquire(url: string): Promise<PdfDocument> {
  const existing = documents.get(url);
  if (existing) {
    existing.refs += 1;
    if (existing.timer) clearTimeout(existing.timer);
    existing.timer = undefined;
    return existing.promise;
  }
  let task: { destroy: () => Promise<void> } | null = null;
  const promise = loadPdfjs().then((pdfjs) => {
    const loading = pdfjs.getDocument({
      url,
      wasmUrl: pdfjsWasmUrl(),
      withCredentials: true,
    });
    task = loading;
    return loading.promise;
  });
  const entry = {
    promise,
    refs: 1,
    destroy: () => void task?.destroy(),
  };
  documents.set(url, entry);
  // A failed load is not cached: the next peek may try again.
  promise.catch(() => {
    if (documents.get(url) === entry) documents.delete(url);
  });
  return promise;
}

function release(url: string): void {
  const entry = documents.get(url);
  if (!entry) return;
  entry.refs -= 1;
  if (entry.refs > 0) return;
  entry.timer = setTimeout(() => {
    if (entry.refs > 0 || documents.get(url) !== entry) return;
    documents.delete(url);
    entry.destroy();
  }, RELEASE_DELAY_MS);
}

/**
 * The original page region around the quoted passage, with the agent's
 * emphasis. Reuses the reader's own page renderer (canvas + text layer) and
 * finds the quote the same way the reader does, so the peek and the open
 * document agree on what is marked. Emphasis is drawn only when the quote was
 * verified upstream AND found on this page here.
 */
export default function DocumentPeekRegion({
  materialId,
  materialRevision,
  locator,
  quote,
  located,
  emphasis,
  targetId,
  onPaint,
  onUnavailable,
  onOpen,
}: DocumentPeekRegionProps) {
  const { t } = useTranslation();
  const boxRef = useRef<HTMLDivElement | null>(null);
  const [loaded, setLoaded] = useState<{ url: string; doc: PdfDocument } | null>(null);
  const [width, setWidth] = useState(0);
  const [ratio, setRatio] = useState(1.414);
  const [found, setFound] = useState<NormalisedRect[] | null>(null);
  const rects = located?.length ? located : found;
  // Which page the canvas has painted, so the card shows its placeholder,
  // not a blank sheet, until the picture is there (the mark waits in PdfPage).
  const url = rawMaterialUrl(materialId, materialRevision);
  const doc = loaded?.url === url ? loaded.doc : null;
  const pageKey = `${url}:${locator}`;
  const [paintedKey, setPaintedKey] = useState<string | null>(null);
  const painted = paintedKey === pageKey;
  const unavailableRef = useRef(onUnavailable);
  const paintRef = useRef(onPaint);
  useEffect(() => {
    unavailableRef.current = onUnavailable;
    paintRef.current = onPaint;
  }, [onUnavailable, onPaint]);

  useEffect(() => {
    let live = true;
    acquire(url)
      .then(async (opened) => {
        if (!live) return;
        const page = await opened.getPage(Math.max(1, locator));
        const viewport = page.getViewport({ scale: 1 });
        if (!live) return;
        if (viewport.width > 0) setRatio(viewport.height / viewport.width);
        setLoaded({ url, doc: opened });
      })
      .catch(() => {
        if (live) unavailableRef.current();
      });
    return () => {
      live = false;
      release(url);
    };
  }, [url, locator]);

  // Measured before the first paint, so the skeleton already has the framed
  // height and nothing moves when the page arrives.
  useLayoutEffect(() => {
    const box = boxRef.current;
    if (!box) return;
    const measure = () => setWidth(box.clientWidth);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  // Find the quote once the page's text layer has been built. Bounded, like
  // the reader's own search: a scan or an image caption may never match.
  useEffect(() => {
    if (!doc || !quote || width <= 0 || located?.length) return;
    let attempts = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const find = () => {
      attempts += 1;
      const page = boxRef.current?.querySelector<HTMLElement>(
        `[data-reader-unit="${locator}"]`,
      );
      const layer = page?.querySelector<HTMLElement>(".textLayer");
      if (page && layer && layer.childElementCount > 0) {
        // Verified upstream: found whole, or not marked at all.
        const range = domRangeForQuote(layer, quote, { prefix: false });
        if (range) {
          const box = page.getBoundingClientRect();
          const drawn = normaliseRects([...range.getClientRects()], {
            left: box.left,
            top: box.top,
            width: box.width,
            height: box.height,
          });
          if (drawn.length) {
            setFound(drawn);
            return;
          }
        }
      }
      if (attempts < 25) timer = setTimeout(find, 120);
    };
    timer = setTimeout(find, 120);
    return () => {
      if (timer) clearTimeout(timer);
    };
  }, [doc, quote, locator, width, located]);

  // The window onto the page: drawn larger so the passage can be read. Only
  // `width` (the box) feeds the search above, never the page width chosen
  // here, so framing a found passage does not restart the search.
  const frame = peekFrame(rects, width, ratio);
  const fade = (cut: boolean) => (cut ? `transparent, #000 ${FADE_PX}px` : "#000, #000");
  const mask =
    frame.cutTop || frame.cutBottom
      ? `linear-gradient(to bottom, ${fade(frame.cutTop)}, ${
          frame.cutBottom
            ? `#000 calc(100% - ${FADE_PX}px), transparent`
            : "#000, #000"
        })`
      : undefined;
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    onOpen();
  };

  const showPage = Boolean(doc) && width > 0;

  return (
    <div
      ref={boxRef}
      role="button"
      tabIndex={0}
      aria-label={t("Open the document at this passage")}
      onClick={onOpen}
      onKeyDown={onKeyDown}
      className="relative block w-full cursor-pointer overflow-hidden rounded-lg outline-offset-2 transition-[filter] duration-200 hover:brightness-[0.97] focus-visible:outline-2 focus-visible:outline-[var(--ring)] motion-reduce:transition-none"
      style={{ height: frame.height }}
    >
      {showPage && doc ? (
        <div
          aria-hidden="true"
          className="h-full"
          style={{ WebkitMaskImage: mask, maskImage: mask }}
        >
          <div
            style={{
              width: frame.pageWidth,
              transform: `translate(${-frame.x}px, ${-frame.y}px)`,
            }}
          >
            <PdfPage
              doc={doc}
              locator={locator}
              width={frame.pageWidth}
              fallbackRatio={ratio}
              active
              annotations={[]}
              flashRects={rects ?? undefined}
              flashKind={emphasis}
              flashTargetId={targetId}
              // Opened but not drawn (the canvas failed): same fallback as a
              // document that would not open.
              onRenderError={() => {
                paintRef.current?.("failed");
                unavailableRef.current();
              }}
              onRendered={(source) => {
                setPaintedKey(pageKey);
                paintRef.current?.(source);
              }}
            />
          </div>
        </div>
      ) : null}
      {showPage && painted ? null : (
        // Loading, then drawing: the page is rendered underneath and replaces
        // this once its canvas has painted.
        <div
          aria-hidden="true"
          data-testid="peek-placeholder"
          className={`${
            showPage ? "absolute inset-0 " : ""
          }flex h-full flex-col justify-center gap-2.5 bg-[var(--muted)] px-[12%] motion-safe:animate-pulse`}
        >
          {[92, 100, 84, 96, 70].map((w, i) => (
            <span
              key={i}
              className="block h-1.5 rounded-full bg-[var(--border)]"
              style={{ width: `${w}%` }}
            />
          ))}
        </div>
      )}
      {/* Above the text layer: the peek is a picture, not a reading surface. */}
      <div className="absolute inset-0 z-10" />
    </div>
  );
}
