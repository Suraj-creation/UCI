"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  evidenceRows, loadEvidence, refreshEvidenceReceipts, resolveEvidence, type EvidenceRow, type EvidenceResolution,
} from "@/lib/reading-activity-evidence";
import type { SchemaActivityEvidence } from "@/contracts/generated/api";
import type { ReaderGotoPayload } from "@/lib/reading-reader-action";
import { DRAW_RECEIPT_STORED } from "@/lib/reading-draw-receipts";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";

/** Read only while Activity is open. A turn settling or a completed receipt
 * write can change the projection while the panel remains on screen. */
export function useActivityEvidence(sessionId: string | null, streaming: boolean) {
  const scope = JSON.stringify([recoveryPrincipal(), activeWorkspaceId(), sessionId]);
  const [projection, setProjection] = useState<{ scope: string; rows: EvidenceRow[]; error: boolean }>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!sessionId || streaming) return;
    const controller = new AbortController();
    let revision = 0;
    let snapshot: SchemaActivityEvidence | undefined;
    let rowsById = new Map<string, EvidenceRow>();
    let timer: ReturnType<typeof setTimeout>;
    const read = async () => {
      const mine = ++revision;
      try {
        const next = snapshot
          ? await refreshEvidenceReceipts(sessionId, controller.signal, snapshot)
          : await loadEvidence(sessionId, controller.signal);
        if (!controller.signal.aborted && mine === revision) {
          snapshot = next;
          const projected = evidenceRows(next);
          rowsById = new Map(projected.map(row => [row.target_id, row]));
          setProjection({ scope, rows: projected, error: false });
        }
      } catch {
        if (!controller.signal.aborted && mine === revision) {
          setProjection(previous => ({
            scope, rows: previous?.scope === scope ? previous.rows : [], error: true,
          }));
        }
      }
    };
    const changed = (event: Event) => {
      const receipt = (event as CustomEvent<{ sessionId: string; targetId: string }>).detail;
      if (receipt?.sessionId !== sessionId) return;
      const row = rowsById.get(receipt.targetId);
      if (snapshot && (!row || row.state === "seen")) return;
      clearTimeout(timer);
      timer = setTimeout(read, 200);
    };
    void read();
    window.addEventListener(DRAW_RECEIPT_STORED, changed);
    return () => {
      controller.abort();
      clearTimeout(timer);
      window.removeEventListener(DRAW_RECEIPT_STORED, changed);
    };
  }, [sessionId, scope, attempt, streaming]);
  const current = projection?.scope === scope ? projection : undefined;
  return { scope, rows: current?.rows ?? [], error: current?.error ?? false, retry: () => setAttempt(value => value + 1) };
}

type OpenOutcome = Exclude<EvidenceResolution, { status: "current" }> | { status: "error" | "pending" };

export function EvidenceList({ rows, onOpen }: {
  rows: EvidenceRow[];
  onOpen: (peek: ReaderGotoPayload) => void;
}) {
  const { t } = useTranslation();
  const [notice, setNotice] = useState<{ id: string; result: OpenOutcome } | null>(null);
  const request = useRef<AbortController | null>(null);
  useLayoutEffect(() => () => request.current?.abort(), []);
  const open = async (id: string, requestedId = id) => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setNotice({ id, result: { status: "pending" } });
    try {
      const result = await resolveEvidence(requestedId, controller.signal);
      if (controller.signal.aborted) return;
      if (result.status === "current") onOpen(result.peek);
      else setNotice({ id, result });
    } catch {
      if (!controller.signal.aborted) setNotice({ id, result: { status: "error" } });
    }
  };
  return (
    <ul className="px-2 pb-2">
      {rows.map(row => {
        const id = row.target_id;
        const result = notice?.id === id ? notice.result : null;
        const where = row.document_kind === "pdf"
          ? row.page_label
            ? `${t("p. {{page}}", { page: row.page_label })} (${t("PDF page {{page}}", { page: row.locator })})`
            : t("PDF page {{page}}", { page: row.locator })
          : row.page_label || String(row.locator);
        return (
          <li key={id}>
            <button type="button" data-evidence-id={id} data-evidence-state={row.state}
              aria-busy={result?.status === "pending"}
              className="block w-full rounded-lg px-2.5 py-2 text-left hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
              onClick={() => void open(id)}>
              <span className="block text-[12px] font-medium">{row.title} · {where}</span>
              {row.excerpt && <span className="line-clamp-2 text-[12px]">{row.excerpt}</span>}
              <span className="block text-[11.5px] text-[var(--muted-foreground)]">
                {[row.passage_kind, row.section, row.follow_through ? t("Follow-through") : "",
                  row.state === "seen" ? t("Seen") : row.state === "not-seen" ? t("Not seen") : t("Unconfirmed"),
                ].filter(Boolean).join(" · ")}
              </span>
            </button>
            {result && result.status !== "pending" && (
              <div role="status" className="px-2.5 pb-2 text-[12px] text-[var(--muted-foreground)]">
                {result.status === "stale" ? (
                  <>{t("This document has changed since this passage was shown.")}{" "}
                    <button type="button" className="font-medium underline" onClick={() => void open(id, result.pageId)}>
                      {t("Open page")}
                    </button>
                  </>
                ) : result.status === "not_found" ? t("This passage could not be found.")
                  : result.status === "forbidden" ? t("This document is unavailable.")
                  : t("Could not open this passage. Try again.")}
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}
