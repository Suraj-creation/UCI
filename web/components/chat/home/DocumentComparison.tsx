"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, Columns2 } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { JumpRequest } from "@/components/reading/PdfDocumentView";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { anchorFrom, type EvidenceAnchor } from "@/lib/reading-anchor";
import { resolveVerifiedPassage } from "@/lib/reading-activity-evidence";
import { comparisonMetadata, verifiedPassageFrom, type VerifiedPassage } from "@/lib/reading-citations";
import { usePeekDrawReceipt, type DrawPaint } from "@/lib/reading-draw-receipts";
import { Dialog } from "@/shared/ui/Dialog";

const DocumentPeekRegion = dynamic(() => import("./DocumentPeekRegion"), { ssr: false });
const PdfDocumentView = dynamic(
  () => import("@/components/reading/PdfDocumentView").then(module => module.PdfDocumentView),
  { ssr: false },
);

interface Side extends VerifiedPassage {
  title: string;
  pageLabel: string;
  quote: string;
  pdf: boolean;
  unitCount: number;
}

function sideFrom(value: unknown): Side | null {
  const passage = verifiedPassageFrom(value);
  if (!passage) return null;
  const raw = value as Record<string, unknown>;
  const material = raw.material as Record<string, unknown> | undefined;
  if (typeof raw.quote !== "string" || !raw.quote.trim()) return null;
  const title = raw.title || material?.title || material?.filename || passage.materialId;
  return {
    ...passage,
    title: String(title),
    pageLabel: typeof raw.page_label === "string" || typeof raw.page_label === "number" ? String(raw.page_label) : "",
    quote: raw.quote,
    pdf: material?.kind === "pdf" || (!material?.kind && raw.unit === "page"),
    unitCount: Number.isSafeInteger(material?.unit_count) ? Number(material?.unit_count) : passage.locator,
  };
}

const relationships: Record<string, string> = {
  agreement: "Agreement",
  contradiction: "Contradiction",
  qualification: "Qualification",
  extension: "Extension",
  different_scope: "Different scope",
  different_terminology: "Different terminology",
  different_assumptions: "Different assumptions",
  missing_evidence: "Missing evidence",
  no_relationship_established: "No relationship established",
};
const confidenceLabels: Record<string, string> = {
  high: "High confidence",
  medium: "Medium confidence",
  low: "Low confidence",
  unassessed: "Confidence unassessed",
};

const control = "inline-flex min-h-11 items-center justify-center gap-1.5 rounded-md px-2.5 text-sm font-medium text-[var(--primary)] hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--ring)] disabled:opacity-50";
const excerptClass = "my-2 border-l-2 border-[var(--border)] pl-2.5 text-sm leading-relaxed [overflow-wrap:anywhere]";
const comparisonGrid = "grid min-w-0 grid-cols-1 gap-3";

type Origin = { sessionId?: string; turnId?: string };
type SideFailure = { status: "stale" | "not_found" | "forbidden" | "error" };
type SideResolution =
  | { status: "current"; anchor: EvidenceAnchor | null }
  | SideFailure;

function useCurrentPassage(side: Side) {
  const [result, setResult] = useState<{ side: Side; resolution: SideResolution }>();
  useEffect(() => {
    const request = new AbortController();
    const store = (resolution: SideResolution) => {
      if (!request.signal.aborted) setResult({ side, resolution });
    };
    void resolveVerifiedPassage(side, request.signal).then(resolution => {
      if (resolution.status === "current") store({ status: "current", anchor: anchorFrom(resolution.peek.anchor) });
      else store({ status: resolution.status });
    }).catch(() => store({ status: "error" }));
    return () => request.abort();
  }, [side]);
  return result?.side === side ? result.resolution : null;
}

function SideStatus({ resolution }: { resolution: SideResolution | null }) {
  const { t } = useTranslation();
  const status = resolution?.status;
  if (status === "current") return null;
  return <p role="status" className="mt-2 text-sm text-[var(--muted-foreground)]">{
    status === "stale" ? t("This document has changed since this passage was shown.")
      : status === "forbidden" ? t("This document is unavailable.")
      : status === "not_found" ? t("This passage could not be found.")
      : status === "error" ? t("Could not open this passage. Try again.") : t("Checking passage…")
  }</p>;
}

function SourceLabel({ side }: { side: Side }) {
  const { t } = useTranslation();
  return (
    <>
      <p className="text-sm font-semibold [overflow-wrap:anywhere]">{[side.sourceHandle, side.title].filter(Boolean).join(" · ")}</p>
      <p className="mt-0.5 text-xs text-[var(--muted-foreground)]">
        {side.pageLabel ? `${t("p. {{page}}", { page: side.pageLabel })} · ` : ""}
        {side.pdf ? t("PDF page {{page}}", { page: side.locator }) : t("Section {{n}}", { n: side.locator })}
        {" · "}{t("Revision {{revision}}", { revision: side.revision })}
      </p>
    </>
  );
}

function InlineSide({ side, origin, onInspect }: { side: Side; origin: Origin; onInspect: () => void }) {
  const root = useRef<HTMLDivElement>(null);
  const resolution = useCurrentPassage(side);
  const [paint, setPaint] = useState<DrawPaint>("pending");
  const anchor = resolution?.status === "current" ? resolution.anchor : null;
  usePeekDrawReceipt({ root, receipt: side.pdf && anchor ? { ...origin, targetId: side.targetId } : null, paint });
  const fail = () => setPaint("failed");
  return (
    <div ref={root} className="min-w-0 border-t border-[var(--border)] pt-2.5">
      <SourceLabel side={side} />
      <blockquote className={`${excerptClass} line-clamp-4`}>{side.quote}</blockquote>
      <SideStatus resolution={resolution} />
      {side.pdf && anchor && paint !== "failed" && (
        <DocumentPeekRegion materialId={side.materialId} materialRevision={side.revision} locator={side.locator}
          located={anchor.rects} emphasis="highlight" targetId={side.targetId}
          onPaint={setPaint} onUnavailable={fail} onOpen={onInspect} />
      )}
    </div>
  );
}

function PdfPassage({ side, anchor, origin }: { side: Side; anchor: EvidenceAnchor | null; origin: Origin }) {
  const { t } = useTranslation();
  const root = useRef<HTMLDivElement>(null);
  const [paint, setPaint] = useState<DrawPaint>("pending");
  const [page, setPage] = useState(side.locator);
  const forPage = (locator: number, nonce: number): JumpRequest => {
    const atPassage = locator === side.locator && anchor;
    return {
      locator, nonce,
      ...(atPassage ? { targetId: side.targetId, verified: true, emphasis: "highlight", rects: anchor.rects, continuation: anchor.continuation } : {}),
    };
  };
  const [jump, setJump] = useState(() => forPage(side.locator, 1));
  const draw = useCallback((report: { paint: DrawPaint }) => setPaint(report.paint), []);
  usePeekDrawReceipt({ root, receipt: anchor ? { ...origin, targetId: side.targetId } : null, paint, surface: "panel" });

  const navigate = (locator: number) => {
    setPage(locator);
    setJump(previous => forPage(locator, previous.nonce + 1));
  };
  return (
    <>
      <div className="flex flex-wrap items-center gap-x-1 border-y border-[var(--border)] md:row-start-2">
        <button type="button" className={control} onClick={() => navigate(page - 1)} disabled={page <= 1}>{t("Previous page")}</button>
        <span className="px-0.5 text-xs tabular-nums" aria-live="polite">{t("PDF page {{page}}", { page })}</span>
        <button type="button" className={control} onClick={() => navigate(page + 1)} disabled={page >= side.unitCount}>{t("Next page")}</button>
        <button type="button" className={control} onClick={() => navigate(side.locator)}>{t("Find passage")}</button>
      </div>
      <div ref={root} className="h-[max(18rem,42dvh)] min-w-0 bg-[var(--muted)] md:row-start-3">
        <PdfDocumentView materialId={side.materialId} materialRevision={side.revision} unitCount={side.unitCount} annotations={[]}
          jump={jump} onSelection={ignoreSelection} onVisibleLocatorChange={setPage} onDraw={draw} />
      </div>
    </>
  );
}

const ignoreSelection = () => undefined;

function EvidencePane({ side, origin, included, onToggle, checking, failure }: {
  side: Side;
  origin: Origin;
  included: boolean;
  onToggle?: () => void;
  checking: boolean;
  failure?: SideFailure;
}) {
  const { t } = useTranslation();
  const inspected = useCurrentPassage(side);
  const resolution = failure ?? inspected;
  return (
    <section aria-label={[side.sourceHandle, side.title, `p.${side.locator}`].filter(Boolean).join(" · ")}
      className="min-w-0 overflow-hidden rounded-lg border border-[var(--border)] md:row-span-4 md:grid md:grid-rows-subgrid">
      <div className="px-3 py-2 md:row-start-1">
        <SourceLabel side={side} />
        <blockquote className={excerptClass}>{side.quote}</blockquote>
        <SideStatus resolution={resolution} />
      </div>
      {resolution?.status === "current" && side.pdf && <PdfPassage side={side} anchor={resolution.anchor} origin={origin} />}
      {onToggle && (
        <label className="flex min-h-11 cursor-pointer items-center gap-2 px-3 text-sm text-[var(--foreground)] md:row-start-4">
          <input type="checkbox" checked={included} onChange={onToggle} disabled={checking}
            className="size-4 accent-[var(--primary)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ring)]" />
          {t("Include in follow-up")}
        </label>
      )}
    </section>
  );
}

/** Static on replay. Inspecting the pair leaves the original reader mounted in place. */
export default function DocumentComparison({ event, sessionId, onQuestion }: {
  event: StreamEvent;
  sessionId?: string | null;
  onQuestion?: (draft: string) => void;
}) {
  const { t } = useTranslation();
  const raw = comparisonMetadata(event);
  const sides = useMemo(() => (raw?.sides as unknown[] | undefined)?.map(sideFrom), [raw]);
  const [open, setOpen] = useState(false);
  const [excluded, setExcluded] = useState<string[]>([]);
  const [checking, setChecking] = useState(false);
  const [failures, setFailures] = useState<Record<string, SideFailure>>({});
  const questionRequest = useRef<AbortController | null>(null);
  useEffect(() => () => questionRequest.current?.abort(), []);
  const inspect = () => setOpen(true);
  const close = () => {
    questionRequest.current?.abort();
    questionRequest.current = null;
    setChecking(false);
    setFailures({});
    setOpen(false);
  };
  if (!raw || !sides?.[0] || !sides[1] || sides[0].targetId === sides[1].targetId) return null;

  const pair = [sides[0], sides[1]];
  const origin = { sessionId: event.session_id || sessionId || undefined, turnId: event.turn_id };
  const relationship = t(relationships[String(raw.relationship)] ?? "No relationship established");
  const confidence = t(confidenceLabels[String(raw.confidence)] ?? "Confidence unassessed");
  const rationale = typeof raw.rationale === "string" ? raw.rationale : "";
  const limitations = typeof raw.limitations === "string" ? raw.limitations : "";
  const reason = (
    <div className="space-y-1.5 text-sm leading-relaxed [overflow-wrap:anywhere]">
      <p className="flex flex-wrap items-baseline gap-x-2"><strong>{relationship}</strong><span className="text-xs text-[var(--muted-foreground)]">{confidence}</span></p>
      {rationale && <p>{rationale}</p>}
      {limitations && <p className="text-[var(--muted-foreground)]"><strong>{t("Limitations")}</strong>{" · "}{limitations}</p>}
    </div>
  );
  const question = async () => {
    const selected = pair.filter(side => !excluded.includes(side.targetId));
    if (!onQuestion || questionRequest.current || !selected.length) return;
    const request = new AbortController();
    questionRequest.current = request;
    setChecking(true);

    const quotes = await Promise.all(selected.map(async (side): Promise<string | SideFailure> => {
      try {
        const result = await resolveVerifiedPassage(side, request.signal);
        if (result.status !== "current") return { status: result.status };
        return result.peek.quote?.trim() || { status: "not_found" };
      } catch {
        return { status: "error" };
      }
    }));
    if (request.signal.aborted) return;
    questionRequest.current = null;
    const unavailable: Record<string, SideFailure> = {};
    const evidence: string[] = [];
    selected.forEach((side, index) => {
      const quote = quotes[index];
      if (typeof quote !== "string") {
        unavailable[side.targetId] = quote;
        return;
      }
      const page = side.pdf ? t("PDF page {{page}}", { page: side.locator }) : t("Section {{n}}", { n: side.locator });
      const source = [side.title, side.sourceHandle, page, t("Revision {{revision}}", { revision: side.revision })]
        .filter(Boolean).join(" · ");
      evidence.push(`${source}\n“${quote}”`);
    });
    if (evidence.length !== selected.length) {
      setChecking(false);
      setFailures(unavailable);
      return;
    }
    const prompt = [t("Reassess this interpretation using only the included passages. What do they support, and what remains uncertain?"),
      ...(excluded.length ? [] : [relationship, rationale]), ...evidence].filter(Boolean).join("\n\n");
    close();
    window.setTimeout(() => onQuestion(prompt), 0);
  };

  return (
    <>
      <figure className="my-3 space-y-3 rounded-xl border border-[var(--border)] bg-[var(--card)] p-3 sm:p-4" aria-label={t("Source comparison")}>
        <figcaption>{reason}</figcaption>
        <div className={`${comparisonGrid} sm:grid-cols-2`}>
          {pair.map(side => <InlineSide key={side.targetId} side={side} origin={origin} onInspect={inspect} />)}
        </div>
        <button type="button" className={control} onClick={inspect} aria-haspopup="dialog">
          <Columns2 aria-hidden size={16} />{t("Inspect evidence")}
        </button>
      </figure>
      {open && createPortal(
        <div onKeyDownCapture={event => {
          if (event.key !== "Escape") return;
          event.stopPropagation();
          event.preventDefault();
          close();
        }}>
          <Dialog open title={t("Evidence view")} size="xl" className="max-h-[calc(100dvh-2rem)] max-w-6xl"
            closeLabel={t("Close")} closeOnEscape={false} onClose={close}
            footer={<div className="flex w-full flex-wrap items-center justify-between gap-x-2">
              <button type="button" className={control} onClick={close}>
                <ArrowLeft aria-hidden size={16} />{t("Back to where you were")}
              </button>
              {onQuestion && <button type="button" className={control} onClick={() => void question()}
                disabled={excluded.length === pair.length} aria-disabled={checking || undefined} aria-busy={checking || undefined}>
                {checking ? t("Checking passage…") : t("Ask about this comparison")}
              </button>}
            </div>}>
            <div data-autofocus tabIndex={-1} className="outline-none">{reason}</div>
            <div className={`${comparisonGrid} mt-3 md:grid-cols-2 md:gap-y-0`}>
              {pair.map(side => <EvidencePane key={side.targetId} side={side} origin={origin}
                checking={checking} failure={failures[side.targetId]} included={!excluded.includes(side.targetId)}
                onToggle={onQuestion ? () => setExcluded(previous =>
                  previous.includes(side.targetId) ? previous.filter(id => id !== side.targetId) : [...previous, side.targetId],
                ) : undefined} />)}
            </div>
          </Dialog>
        </div>, document.body,
      )}
    </>
  );
}
