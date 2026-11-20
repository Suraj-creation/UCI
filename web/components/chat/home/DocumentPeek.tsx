"use client";

import { useEffect, useMemo, useState, type ComponentType } from "react";
import { CircleCheck, FileText, Maximize2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { anchorFrom } from "@/lib/reading-anchor";
import {
  readerPeekFrom,
  type ReaderGotoPayload,
} from "@/lib/reading-reader-action";
import type { StreamEvent } from "@/features/chat/model/protocol";
import type { DocumentPeekRegionProps } from "./DocumentPeekRegion";

/**
 * Inline peek at the passage a `reader_goto` pointed to (living document).
 *
 * Loaded on demand from the message list; the page image is a further chunk
 * loaded on mount. The text here (title, page label, quote) is
 * the peek's text equivalent and also its fallback: if the image chunk or the
 * document fails to load, this is what stays, and the chat is unaffected.
 *
 * Static on replay: rendering a peek never moves or opens the document. Only
 * the buttons do, and only because the user pressed them.
 */
export default function DocumentPeek({
  event,
  onOpen,
}: {
  /** The stored `reader_goto` tool_result; validated here, on read. */
  event: StreamEvent;
  locator: number;
  onOpen: (peek: ReaderGotoPayload, presentation: "focused" | "workspace") => void;
}) {
  const peek = useMemo(() => readerPeekFrom(event), [event]);
  return peek ? <Peek peek={peek} onOpen={onOpen} /> : null;
}

function Peek({
  peek,
  onOpen,
}: {
  peek: ReaderGotoPayload;
  onOpen: (peek: ReaderGotoPayload, presentation: "focused" | "workspace") => void;
}) {
  const { t } = useTranslation();
  const [Region, setRegion] =
    useState<ComponentType<DocumentPeekRegionProps> | null>(null);
  const [unavailable, setUnavailable] = useState(false);
  const pdf = !peek.material?.kind || peek.material.kind === "pdf";
  // Geometry belongs only to a passage the server verified.
  const anchor = useMemo(
    () => (peek.verified === false ? null : anchorFrom(peek.anchor)),
    [peek],
  );

  useEffect(() => {
    if (!pdf) return;
    let live = true;
    import("./DocumentPeekRegion")
      .then((module) => live && setRegion(() => module.default))
      .catch(() => live && setUnavailable(true));
    return () => {
      live = false;
    };
  }, [pdf]);

  const title =
    peek.material?.title || peek.material?.filename || t("Document");
  const where = pdf
    ? t("Page {{page}}", { page: peek.locator })
    : t("Section {{n}}", { n: peek.locator });
  // The server found these words in the source and located them on the page.
  const grounding = anchor
    ? [
        anchor.occurrences > 1
          ? t("{{occurrence}} of {{occurrences}} matches on this page", {
              occurrence: anchor.occurrence,
              occurrences: anchor.occurrences,
            })
          : t("Found on this page"),
        anchor.continuation
          ? t("continues on page {{page}}", {
              page: anchor.continuation.locator,
            })
          : null,
      ]
        .filter(Boolean)
        .join(" · ")
    : null;
  const showRegion = pdf && !!Region && !unavailable;
  // Said once: when the picture carries the marked passage, the quote is not
  // repeated under it, but stays available to assistive technology.
  const pictured = pdf && !unavailable && !!anchor;
  const button =
    "inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2.5 text-[12px] font-medium transition focus-visible:outline-2 focus-visible:outline-[var(--ring)] max-md:min-h-11";

  return (
    <figure className="my-3 w-full min-w-0 max-w-[560px] overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--card)]">
      <figcaption className="flex flex-wrap items-center gap-x-2 gap-y-0.5 px-3 pt-2.5 text-[12px]">
        <span className="flex min-w-0 max-w-full items-center gap-2">
          <FileText size={13} aria-hidden className="shrink-0 text-[var(--muted-foreground)]" />
          <span className="min-w-0 truncate font-medium text-[var(--foreground)]">
            {title}
          </span>
          <span className="shrink-0 whitespace-nowrap tabular-nums text-[var(--muted-foreground)]">
            {where}
          </span>
        </span>
        {grounding ? (
          <span className="ml-auto inline-flex min-w-0 items-center gap-1 text-[11px] text-[var(--muted-foreground)]">
            <CircleCheck size={12} aria-hidden className="shrink-0" />
            <span className="min-w-0">{grounding}</span>
          </span>
        ) : null}
      </figcaption>
      {showRegion ? (
        <div className="px-3 pt-2">
          <Region
            materialId={peek.material_id}
            locator={peek.locator}
            quote={peek.verified === false ? undefined : peek.quote}
            located={anchor?.rects}
            emphasis={peek.verified === false ? undefined : peek.emphasis}
            onUnavailable={() => setUnavailable(true)}
            onOpen={() => onOpen(peek, "focused")}
          />
        </div>
      ) : null}
      {peek.verified === false ? (
        <p className="px-3 pt-2 text-[12px] text-[var(--muted-foreground)]">
          {t("The passage could not be pinpointed on this page.")}
        </p>
      ) : peek.quote ? (
        <blockquote
          className={
            pictured
              ? "sr-only"
              : "mx-3 mt-2 border-l-2 border-[var(--border)] pl-2.5 text-[12.5px] leading-relaxed text-[var(--foreground)] [overflow-wrap:anywhere]"
          }
        >
          {peek.quote}
        </blockquote>
      ) : null}
      <div className="flex flex-wrap items-center gap-1 px-2 pb-2 pt-1.5">
        <button
          type="button"
          onClick={() => onOpen(peek, "focused")}
          className={`${button} text-[var(--primary)] hover:bg-[var(--muted)]`}
        >
          <Maximize2 size={13} aria-hidden />
          {t("Open document")}
        </button>
        <button
          type="button"
          onClick={() => onOpen(peek, "workspace")}
          className={`${button} text-[var(--muted-foreground)] hover:bg-[var(--muted)] hover:text-[var(--foreground)] max-md:hidden`}
        >
          {t("Wide view")}
        </button>
      </div>
    </figure>
  );
}
