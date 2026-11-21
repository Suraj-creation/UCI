"use client";

import { ArrowRight } from "lucide-react";
import { useTranslation } from "react-i18next";

import Tooltip from "@/shared/ui/Tooltip";

/**
 * Continue control under the last marked stretch of a lesson. The reply's own
 * "Next: ..." line is already in the text, so `next` only rides as a tooltip.
 */
export default function LessonContinue({
  next,
  disabled,
  onContinue,
}: {
  next: string;
  disabled?: boolean;
  onContinue: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="mt-4" data-lesson-continue="true">
      <Tooltip label={next} side="top">
        <button
          type="button"
          disabled={disabled}
          onClick={onContinue}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--card)] px-3.5 py-1.5 text-[13px] font-medium text-[var(--foreground)] shadow-sm transition hover:bg-[var(--muted)]/50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {t("Continue")}
          <ArrowRight size={14} strokeWidth={1.8} aria-hidden="true" />
        </button>
      </Tooltip>
    </div>
  );
}
