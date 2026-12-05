"use client";

import { BookOpen, Check, Pin } from "lucide-react";
import { useTranslation } from "react-i18next";
import Tooltip from "@/shared/ui/Tooltip";
import type { DocumentSource, DocumentSourcePatch } from "@/lib/session-api";

interface Props {
  sources: DocumentSource[];
  disabled: boolean;
  hasError: boolean;
  onUpdate: (handle: string, patch: DocumentSourcePatch) => void;
  onOpen: (source: DocumentSource) => void;
}

const focus = "focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--ring)]";

export default function DocumentSourceControls({ sources, disabled, hasError, onUpdate, onOpen }: Props) {
  const { t } = useTranslation();
  return (
    <div className="min-w-0 px-3 pt-2">
      <ul aria-label={t("Document sources")} className="flex max-h-28 flex-wrap items-center gap-1.5 overflow-y-auto overscroll-contain">
        {sources.map(source => (
          <li key={source.handle} className="inline-flex max-w-full items-stretch rounded-lg border border-[var(--border)] bg-[var(--card)] text-xs">
            <Tooltip
              label={t(source.included ? "Exclude {{handle}} {{title}}" : "Include {{handle}} {{title}}", source)}
              side="top"
              className="min-w-11 flex-1 md:min-w-0"
            >
              <button
                type="button"
                data-source-handle={source.handle}
                aria-pressed={source.included}
                aria-label={t("Include {{handle}} {{title}}", source)}
                disabled={disabled}
                className={`inline-flex min-h-11 min-w-0 flex-1 items-center gap-1.5 rounded-l-lg px-2.5 text-left hover:bg-[var(--muted)] disabled:opacity-60 md:min-h-8 ${focus}`}
                onClick={() => onUpdate(source.handle, { included: !source.included })}
              >
                <span aria-hidden="true" className={`grid size-3.5 shrink-0 place-items-center rounded border ${source.included
                  ? "border-[var(--primary)] bg-[var(--primary)] text-[var(--primary-foreground)]"
                  : "border-[var(--muted-foreground)]"}`}>
                  {source.included && <Check size={12} strokeWidth={2.5} />}
                </span>
                <span className="shrink-0 font-mono">{source.handle}</span>
                <span className={`truncate ${source.included ? "" : "text-[var(--muted-foreground)]"}`}>{source.title}</span>
                {!source.included || !source.active ? (
                  <span className="shrink-0 text-[var(--muted-foreground)]">
                    {source.included ? t("Inactive") : t("Excluded")}
                  </span>
                ) : null}
              </button>
            </Tooltip>
            <Tooltip label={t("Open {{title}}", source)} side="top" className="min-w-11 shrink-0 md:min-w-8">
              <button
                type="button"
                onClick={() => onOpen(source)}
                aria-label={t("Open {{title}}", source)}
                className={`grid w-full place-items-center border-l border-[var(--border)] text-[var(--muted-foreground)] hover:bg-[var(--muted)] ${focus}`}
              >
                <BookOpen size={14} aria-hidden="true" />
              </button>
            </Tooltip>
            <Tooltip
              label={t(source.pinned ? "Unpin {{title}}" : "Pin {{title}} as the default source", source)}
              side="top"
              className="min-w-11 shrink-0 md:min-w-8"
            >
              <button
                type="button"
                onClick={() => onUpdate(source.handle, { pinned: !source.pinned })}
                aria-label={t(source.pinned ? "Unpin {{title}}" : "Pin {{title}} as the default source", source)}
                aria-pressed={source.pinned}
                disabled={disabled || (!source.included && !source.pinned)}
                className={`grid w-full place-items-center rounded-r-lg border-l border-[var(--border)] hover:bg-[var(--muted)] disabled:opacity-60 ${focus} ${source.pinned ? "text-[var(--primary)]" : "text-[var(--muted-foreground)]"}`}
              >
                <Pin size={14} fill={source.pinned ? "currentColor" : "none"} aria-hidden="true" />
              </button>
            </Tooltip>
          </li>
        ))}
      </ul>
      {hasError ? <p role="alert" className="mt-1 text-xs text-[var(--destructive)]">{t("Could not save your source choice. Try again.")}</p> : null}
    </div>
  );
}
