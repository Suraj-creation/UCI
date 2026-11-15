"use client";

import { useId } from "react";
import { useTranslation } from "react-i18next";
import { ListOrdered, MessageCircle, Mic, Volume2 } from "lucide-react";
import { Tooltip } from "@/shared/ui/Tooltip";

export type LearningChoice = "chat" | "lesson" | "quiet" | "interactive";

export function LearningModePicker({ value, onChange, available, disabled }: {
  value: LearningChoice; onChange(value: LearningChoice): void;
  available: Record<LearningChoice, boolean>; disabled?: boolean;
}) {
  const { t } = useTranslation(), id = useId();
  const choices = [
    ["chat", t("Chat"), MessageCircle, t("Choose a learning mode, then send your topic.")],
    ["lesson", t("Step by step"), ListOrdered, t("Learn in short sections and continue when you are ready.")],
    ["quiet", t("Quiet"), Volume2, t("Listen to the explanation. Your microphone stays off.")],
    ["interactive", t("Interactive"), Mic, t("Listen, then enable your microphone to ask questions aloud.")],
  ] as const;
  const hint = value === "quiet" ? t("Listen to the explanation. Your microphone stays off.")
    : value === "interactive" ? t("Listen, then enable your microphone to ask questions aloud.")
    : value === "lesson" ? t("Learn in short sections and continue when you are ready.")
    : t("Choose a learning mode, then send your topic.");
  return <fieldset className="min-w-0 border-0 px-3 pt-1.5 pb-0.5" aria-describedby={`${id}-hint`}>
    <legend className="sr-only">{t("Learning mode")}</legend>
    <div className="mx-auto flex w-fit items-center gap-0.5 rounded-lg border border-[var(--border)]/50 bg-[var(--muted)]/30 p-0.5">
      {choices.map(([mode, label, Icon, description]) => <Tooltip key={mode} label={label} description={description} side="top">
        <label
          className={`relative inline-flex h-7 w-7 items-center justify-center rounded-md transition-colors focus-within:ring-2 focus-within:ring-[var(--primary)] focus-within:ring-offset-2 focus-within:ring-offset-[var(--card)] [@media(pointer:coarse)]:h-8 [@media(pointer:coarse)]:w-8 ${value === mode
            ? "bg-[var(--card)] text-[var(--foreground)] shadow-sm ring-1 ring-[var(--border)]/60"
            : "text-[var(--muted-foreground)]"} ${!available[mode] || disabled
              ? "cursor-not-allowed opacity-50"
              : "cursor-pointer hover:bg-[var(--card)] hover:text-[var(--foreground)]"}`}>
          <input type="radio" name={id} value={mode} aria-label={label} checked={value === mode} disabled={disabled || !available[mode]}
            className="sr-only" onChange={() => onChange(mode)} />
          <Icon size={14} strokeWidth={1.7} aria-hidden="true" />
        </label>
      </Tooltip>)}
    </div>
    <p id={`${id}-hint`} className="sr-only">{hint}</p>
  </fieldset>;
}
