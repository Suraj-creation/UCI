"use client";

import { useCallback, useEffect, useId, useRef, useState } from "react";
import { ArrowRight, List } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { MaterialDetail } from "@/lib/reading-api";
import { currentOutlineRow, listedOutline } from "@/lib/reading-outline";
import { labelFor, resolvePageInput, type PageLabelRun } from "@/lib/reading-page-labels";

interface Props {
  material: MaterialDetail;
  visibleLocator: number;
  runs: PageLabelRun[];
  onNavigate: (locator: number) => void;
}

export function GuidedReaderNavigation({ material, visibleLocator, runs, onNavigate }: Props) {
  const { t } = useTranslation();
  const [panel, setPanel] = useState<"contents" | "page" | null>(null);
  const [input, setInput] = useState("");
  const [matches, setMatches] = useState<number[] | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const contentsButton = useRef<HTMLButtonElement>(null);
  const contentsList = useRef<HTMLElement>(null);
  const pageBox = useRef<HTMLInputElement>(null);
  const contentsId = useId();
  const hintId = useId();
  const paged = material.unit === "page";
  const allRows = material.outline ?? [];
  const authored = listedOutline(allRows, material.render_mode);
  const inferred = material.render_mode === "pdf" && !authored.length;
  const outline = inferred ? allRows.filter(row => {
    const title = row.title.trim();
    return title && !/^(?:(?:PDF )?pages?\s+)?\d+(?:\s*[-–]\s*\d+)?$/i.test(title);
  }) : authored;
  const contentsLabel = inferred ? t("Inferred headings") : t("Contents");
  const current = currentOutlineRow(outline, visibleLocator);

  const close = useCallback(() => {
    (panel === "contents" ? contentsButton.current : pageBox.current)?.focus({ preventScroll: true });
    setPanel(null);
  }, [panel]);
  useEffect(() => {
    if (!panel) return;
    const outside = (event: PointerEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setPanel(null);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      event.stopPropagation();
      close();
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape, true);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape, true);
    };
  }, [close, panel]);
  useEffect(() => {
    const list = contentsList.current;
    if (panel !== "contents" || !list) return;
    const entry = list.querySelector<HTMLElement>('[aria-current="location"]') ?? list.querySelector("button");
    if (!entry) return;
    entry.focus({ preventScroll: true });
    list.scrollTop = Math.max(0, entry.offsetTop - (list.clientHeight - entry.clientHeight) / 2);
  }, [panel]);
  const navigate = (locator: number) => {
    onNavigate(locator);
    setInput("");
    setMatches(null);
    close();
  };
  const panelClass = "absolute inset-x-1 top-full z-30 max-h-[min(18rem,45dvh)] overflow-auto rounded-lg border border-[var(--border)] bg-[var(--background)] p-1 shadow-lg";
  const rowClass = "flex min-h-9 w-full items-baseline justify-between gap-3 rounded-md px-2.5 py-2 text-start text-[12px] hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]";
  const hint = runs.length ? t("Use # for a PDF page number.") : "";
  const invalid = matches?.length === 0;
  if (!paged && !outline.length) return null;
  return (
    <div
      ref={root}
      className="relative flex min-w-0 items-center justify-between gap-2 border-t border-[var(--border)] px-2 py-1 text-[var(--foreground)]"
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setPanel(null);
      }}
    >
      {outline.length > 0 && <button
        ref={contentsButton}
        type="button"
        aria-expanded={panel === "contents"}
        aria-controls={panel === "contents" ? contentsId : undefined}
        onClick={() => setPanel(panel === "contents" ? null : "contents")}
        className="inline-flex min-h-8 min-w-0 items-center gap-1.5 rounded-md px-1.5 text-[12px] font-medium hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
      >
        <List size={14} aria-hidden="true" className="shrink-0" />
        <span className="truncate">{contentsLabel}</span>
      </button>}
      {panel === "contents" && outline.length > 0 && (
        <nav ref={contentsList} id={contentsId} aria-label={contentsLabel} className={panelClass}>
          {outline.map((row, index) => (
            <button
              key={`${row.locator}-${index}`}
              type="button"
              aria-current={current === row ? "location" : undefined}
              onClick={() => navigate(row.locator)}
              style={{ paddingInlineStart: 10 + 10 * Math.min(3, Math.max(0, row.level - 1)) }}
              className={`${rowClass} aria-[current=location]:bg-[var(--muted)] aria-[current=location]:font-semibold`}
            >
              <span className="min-w-0 break-words">{row.title}</span>
              <span className="shrink-0 tabular-nums text-[var(--muted-foreground)]">
                {paged ? t("p. {{page}}", { page: labelFor(runs, row.locator) || row.locator }) : row.locator}
              </span>
            </button>
          ))}
        </nav>
      )}
      {paged && (
        <form
          className="ms-auto flex min-w-0 max-w-[55%] items-center rounded-md border border-[var(--border)] focus-within:border-[var(--ring)]"
          onSubmit={(event) => {
            event.preventDefault();
            const pages = resolvePageInput(input, material.unit_count, runs);
            if (pages.length === 1) navigate(pages[0]);
            else {
              setMatches(pages);
              setPanel("page");
            }
          }}
        >
          <input
            ref={pageBox}
            type="text"
            enterKeyHint="go"
            aria-label={t("Go to page")}
            aria-invalid={invalid || undefined}
            aria-describedby={panel === "page" && (hint || matches) ? hintId : undefined}
            placeholder={t("Go to page")}
            value={input}
            onFocus={() => setPanel("page")}
            onChange={(event) => {
              setInput(event.target.value);
              setMatches(null);
              setPanel("page");
            }}
            className="h-8 w-24 min-w-0 rounded-s-md bg-transparent ps-2 text-[12px] placeholder:text-[var(--muted-foreground)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
          />
          <button type="submit" aria-label={t("Go to page")} className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-e-md hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]">
            <ArrowRight size={14} aria-hidden="true" />
          </button>
        </form>
      )}
      {panel === "page" && (hint || matches) && (
        <div className={panelClass}>
          <p id={hintId} role={invalid ? "alert" : "status"} className="px-2.5 py-2 text-[12px]">
            {invalid ? t("Page out of range. Enter a page number or #1–#{{total}}.", { total: material.unit_count })
              : matches ? t("printed page {{label}} appears more than once in this file", { label: input.trim() })
              : hint}
          </p>
          {matches?.map(locator => {
            const section = currentOutlineRow(outline, locator)?.title;
            return (
              <button key={locator} type="button" className={rowClass} onClick={() => navigate(locator)}>
                <span className="shrink-0">{t("PDF page {{page}}", { page: locator })}</span>
                {section && <span className="min-w-0 break-words text-[var(--muted-foreground)]">{section}</span>}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
