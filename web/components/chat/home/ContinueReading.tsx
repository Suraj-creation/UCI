"use client";

import { useEffect, useRef, useState } from "react";
import { BookOpen, ChevronRight, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { getMaterial, type MaterialDetail } from "@/lib/reading-api";
import { labelFor, runsOfMaterial } from "@/lib/reading-page-labels";
import type { ReaderGotoPayload } from "@/lib/reading-reader-action";
import type { SavedDocument } from "@/lib/session-api";

export default function ContinueReading({ saved, onOpen, onDismiss }: {
  saved: SavedDocument;
  onOpen: (page: ReaderGotoPayload, size: "focused" | "workspace") => void;
  onDismiss: () => void;
}) {
  const { t } = useTranslation();
  const [book, setBook] = useState<MaterialDetail | null>(null);
  const [opening, setOpening] = useState(false);
  const [failed, setFailed] = useState(false);
  const live = useRef(false);
  const { material_id: id, revision, locator } = saved;

  useEffect(() => {
    live.current = true;
    let cancelled = false;
    void getMaterial(id).then(detail => { if (!cancelled) setBook(detail); })
      .catch(() => { if (!cancelled) setBook(null); });
    return () => { cancelled = true; live.current = false; };
  }, [id, revision]);
  const available = (detail: MaterialDetail | null) =>
    detail?.material_id === id && detail.revision === revision &&
    detail.text_extractable !== false && Number.isSafeInteger(locator) && locator > 0 && locator <= detail.unit_count;
  if (!book || !available(book)) return null;
  const title = book.title || book.filename;
  const page = book.unit === "page" ? labelFor(runsOfMaterial(book), locator) || String(locator) : null;
  const open = async () => {
    setOpening(true);
    setFailed(false);
    try {
      const current = await getMaterial(id);
      if (!live.current) return;
      if (!available(current)) { setBook(null); return; }
      onOpen({ reader_action: "goto", material_id: id, locator, expectedRevision: revision,
        material: { title: current.title, filename: current.filename, kind: current.render_mode, unit_count: current.unit_count } },
        saved.presentation === "workspace" ? "workspace" : "focused");
    } catch {
      if (live.current) setFailed(true);
    } finally {
      if (live.current) setOpening(false);
    }
  };
  return (
    <div data-continue-reading="" className="flex min-w-0 items-center gap-1 px-3 pt-2">
      <button type="button" disabled={opening} onClick={open}
        className="group flex min-h-9 min-w-0 items-center gap-2 rounded-lg border border-[var(--border)] px-2.5 text-left text-xs hover:bg-[var(--muted)] focus-visible:ring-2 focus-visible:ring-[var(--ring)]">
        <BookOpen size={15} className="shrink-0 text-[var(--primary)]" aria-hidden />
        <span className="shrink-0 font-medium">{t("Continue reading")}</span>
        <span className="truncate text-[var(--muted-foreground)]">{title}</span>
        {page && <span className="shrink-0 tabular-nums">{t("p. {{page}}", { page })}</span>}
        <ChevronRight size={13} className="shrink-0" aria-hidden />
      </button>
      <button type="button" aria-label={t("Dismiss reading reminder")} onClick={onDismiss}
        className="grid size-9 shrink-0 place-items-center rounded-md text-[var(--muted-foreground)] hover:bg-[var(--muted)] focus-visible:ring-2 focus-visible:ring-[var(--ring)]">
        <X size={14} aria-hidden />
      </button>
      {failed && <span role="alert" className="text-xs">{t("Could not open document. Try again.")}</span>}
    </div>
  );
}
