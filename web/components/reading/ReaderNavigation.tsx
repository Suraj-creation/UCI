"use client";

import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type RefObject,
} from "react";
import { useTranslation } from "react-i18next";
import type { OutlineRow } from "@/lib/reading-api";
import { currentOutlineRow } from "@/lib/reading-outline";
import { resolvePageBox, type PageBoxResult } from "@/lib/reading-page-box";
import { labelFor, type PageLabelRun } from "@/lib/reading-page-labels";

/**
 * Closes a header popover on Escape or on a press outside it. `inside` lists
 * what does not count as outside: the popover and the buttons that open it.
 */
export function useHeaderPopoverDismiss(
  open: boolean,
  onDismiss: (via: "escape" | "outside") => void,
  inside: RefObject<HTMLElement | null>[],
) {
  const latest = useRef({ onDismiss, inside });
  useEffect(() => {
    latest.current = { onDismiss, inside };
  });
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      event.stopPropagation();
      latest.current.onDismiss("escape");
    };
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (latest.current.inside.some((ref) => ref.current?.contains(target))) {
        return;
      }
      latest.current.onDismiss("outside");
    };
    // Escape in the capture phase: the chat's side panel closes itself on an
    // Escape it hears on `document`, and this one is only for the popover.
    document.addEventListener("keydown", onKeyDown, true);
    document.addEventListener("pointerdown", onPointerDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown, true);
      document.removeEventListener("pointerdown", onPointerDown);
    };
  }, [open]);
}

/**
 * The document's contents, with the section the reader is in marked. A page
 * number sits beside each entry for paged documents: the printed one when the
 * document has printed labels, else the PDF page.
 */
export function ReaderContentsList({
  rows,
  runs,
  paged,
  currentLocator,
  onSelect,
}: {
  rows: OutlineRow[];
  runs: PageLabelRun[];
  paged: boolean;
  currentLocator: number;
  onSelect: (row: OutlineRow) => void;
}) {
  const listRef = useRef<HTMLDivElement>(null);
  const current = currentOutlineRow(rows, currentLocator);
  useEffect(() => {
    const list = listRef.current;
    if (!list) return;
    const target =
      list.querySelector<HTMLElement>("[aria-current]") ??
      list.querySelector<HTMLElement>("button");
    if (!target) return;
    target.focus({ preventScroll: true });
    list.scrollTop =
      target.offsetTop - (list.clientHeight - target.clientHeight) / 2;
  }, []);
  return (
    <div ref={listRef} className="relative max-h-80 overflow-y-auto">
      <ul>
        {rows.map((row, index) => {
          const here = row === current;
          const page = paged
            ? labelFor(runs, row.locator) || String(row.locator)
            : "";
          return (
            <li key={`${index}:${row.locator}`}>
              <button
                type="button"
                aria-current={here ? "location" : undefined}
                onClick={() => onSelect(row)}
                style={{
                  paddingLeft: 10 + (Math.min(Math.max(row.level, 1), 4) - 1) * 12,
                }}
                className={`flex w-full items-baseline gap-2 rounded-lg py-1.5 pr-2.5 text-left text-[12px] leading-[1.45] transition ${
                  here
                    ? "bg-[color-mix(in_srgb,var(--primary)_10%,transparent)] font-medium text-[var(--primary)]"
                    : "text-[var(--foreground)] hover:bg-[var(--muted)]"
                }`}
              >
                <span className="line-clamp-2 min-w-0 flex-1">{row.title}</span>
                {page && (
                  <span className="shrink-0 text-[11px] tabular-nums text-[var(--muted-foreground)]">
                    {page}
                  </span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/**
 * Go to a page by number. See `resolvePageBox` for what a number means; this
 * only shows the outcome: it moves on a single answer, offers the choices when
 * a printed number repeats, and says so, moving nothing, otherwise.
 */
export function ReaderPageBox({
  runs,
  total,
  currentLocator,
  rows,
  onGo,
}: {
  runs: PageLabelRun[];
  total: number;
  currentLocator: number;
  /** The contents, to say which section each choice of a repeated number is in. */
  rows: OutlineRow[];
  onGo: (locator: number) => void;
}) {
  const { t } = useTranslation();
  const [value, setValue] = useState("");
  const [result, setResult] = useState<PageBoxResult | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  useEffect(() => inputRef.current?.focus(), []);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const next = resolvePageBox(value, runs, total);
    if (next.kind === "go") onGo(next.locator);
    else setResult(next);
  };

  return (
    <form onSubmit={submit} className="px-1 py-0.5">
      <div className="flex gap-1.5">
        <input
          ref={inputRef}
          type="text"
          value={value}
          aria-label={t("Page")}
          autoComplete="off"
          autoCapitalize="off"
          spellCheck={false}
          enterKeyHint="go"
          onChange={(event) => {
            setValue(event.target.value);
            setResult(null);
          }}
          className="h-8 min-w-0 flex-1 rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 text-[12.5px] tabular-nums text-[var(--foreground)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
        />
        <button
          type="submit"
          className="h-8 shrink-0 rounded-lg bg-[var(--primary)] px-3 text-[12px] font-medium text-[var(--primary-foreground)] transition hover:opacity-90 focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
        >
          {t("Go")}
        </button>
      </div>
      <p className="mt-1.5 text-[11px] leading-snug text-[var(--muted-foreground)]">
        {runs.length > 0
          ? t("A printed page number. Use # for a PDF page, as in #{{n}}.", {
              n: currentLocator,
            })
          : t("A page number from 1 to {{total}}.", { total })}
      </p>
      {result?.kind === "invalid" && (
        <p role="alert" className="mt-1.5 text-[11.5px] text-[var(--destructive)]">
          {t("Type a page number, or # and a PDF page number.")}
        </p>
      )}
      {result?.kind === "out_of_range" && (
        <p role="alert" className="mt-1.5 text-[11.5px] text-[var(--destructive)]">
          {t(
            "There is no page {{typed}} in this document. PDF pages run from 1 to {{total}}.",
            { typed: result.typed, total: result.total },
          )}
        </p>
      )}
      {result?.kind === "choose" && (
        <div className="mt-1.5">
          <p className="text-[11.5px] text-[var(--foreground)]">
            {t("Page {{label}} is printed more than once. Which one?", {
              label: result.label,
            })}
          </p>
          <ul className="mt-1">
            {result.locators.map((locator) => {
              const section = currentOutlineRow(rows, locator)?.title;
              return (
                <li key={locator}>
                  <button
                    type="button"
                    onClick={() => onGo(locator)}
                    className="flex w-full flex-col items-start rounded-lg px-2.5 py-1.5 text-left text-[12px] text-[var(--foreground)] transition hover:bg-[var(--muted)]"
                  >
                    <span className="font-medium">
                      {t("PDF page {{page}}", { page: locator })}
                    </span>
                    {section && (
                      <span className="line-clamp-2 text-[11px] text-[var(--muted-foreground)]">
                        {section}
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </form>
  );
}
