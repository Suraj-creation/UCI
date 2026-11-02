"use client";

import { useId } from "react";
import { useTranslation } from "react-i18next";

export type LearningChoice = "chat" | "lesson" | "quiet" | "interactive";

export function LearningModePicker({ value, onChange, available, disabled }: {
  value: LearningChoice; onChange(value: LearningChoice): void;
  available: Record<LearningChoice, boolean>; disabled?: boolean;
}) {
  const { t } = useTranslation(), id = useId();
  const choices = [
    ["chat", t("Chat")], ["lesson", t("Step by step")], ["quiet", t("Quiet")], ["interactive", t("Interactive")],
  ] as const;
  const hint = value === "quiet" ? t("Listen to the explanation. Your microphone stays off.")
    : value === "interactive" ? t("Listen, then enable your microphone to ask questions aloud.")
    : value === "lesson" ? t("Learn in short sections and continue when you are ready.")
    : t("Choose a learning mode, then send your topic.");
  return <fieldset className="min-w-0 border-0 px-3 pt-3 pb-1" aria-describedby={`${id}-hint`}>
    <legend className="sr-only">{t("Learning mode")}</legend>
    <div className="flex flex-wrap gap-1">
      {choices.map(([mode, label]) => <label key={mode}
        className={`relative inline-flex min-h-11 cursor-pointer items-center rounded-lg px-3 text-xs font-medium focus-within:ring-2 focus-within:ring-[var(--primary)] ${value === mode
          ? "bg-[var(--muted)] text-[var(--foreground)]" : "text-[var(--muted-foreground)] hover:bg-[var(--muted)]/55"} ${!available[mode] || disabled ? "cursor-not-allowed opacity-50" : ""}`}>
        <input type="radio" name={id} value={mode} checked={value === mode} disabled={disabled || !available[mode]}
          className="sr-only" onChange={() => onChange(mode)} />
        {label}
      </label>)}
    </div>
    <p id={`${id}-hint`} className="px-3 pt-1 text-xs leading-5 text-[var(--muted-foreground)]">{hint}</p>
  </fieldset>;
}
