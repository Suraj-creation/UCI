"use client";

import { useId } from "react";
import { Mic, MicOff } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { useInteractiveVoiceInput, VoiceQuestion } from "@/hooks/useInteractiveVoiceInput";

/** Explicit listening controls and source-preserving transcript recovery. */
export function InteractiveVoiceControls({ voice, available, onUseText }: {
  voice: ReturnType<typeof useInteractiveVoiceInput>; available: boolean;
  /** Explicit text recovery keeps the question's original source; it does not resend a retained request. */
  onUseText(question: VoiceQuestion): void;
}) {
  const { t } = useTranslation(), id = useId();
  const active = voice.microphoneActive;
  const status = voice.state === "permission" ? t("Waiting for microphone permission")
    : voice.state === "authorizing" ? t("Checking voice access")
    : voice.state === "capturing" ? t("Capturing question")
    : voice.state === "transcribing" ? t("Transcribing question")
    : voice.state === "routing" ? t("Preparing question")
    : voice.state === "waiting" ? t("Question retained")
    : active ? t("Listening") : t("Microphone off");
  const failure = !voice.error ? null : voice.error === "microphone_denied" ? t("Microphone permission denied.")
    : voice.error === "microphone_disconnected" || voice.error === "microphone_missing"
      ? t("Microphone disconnected. Reconnect it, then enable listening.")
    : voice.error === "no_speech" ? t("No speech was recognized. Try again or type your question.")
    : voice.error === "retention_unconfirmed" ? t("Question delivery is unconfirmed. Use the thread's recovery controls.")
    : t("Voice input failed. Enable listening again or type your question.");
  const buttonClass = "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-3 text-xs font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--primary)] disabled:cursor-not-allowed disabled:opacity-50 enabled:hover:bg-[var(--muted)]";
  return <section aria-label={t("Interactive lesson")} className="w-full min-w-0 text-[var(--foreground)]">
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] py-2">
      <div role="status" aria-live="polite" aria-atomic="true" className="flex min-w-0 items-center gap-2 text-sm">
        {active ? <Mic size={16} aria-hidden="true" className="shrink-0 text-[var(--primary)]" /> : <MicOff size={16} aria-hidden="true" className="shrink-0 text-[var(--muted-foreground)]" />}
        <span>{status}</span>
      </div>
      <button type="button" aria-pressed={active} disabled={!active && !available} className={buttonClass}
        onClick={() => { if (active) voice.stop(); else void voice.start(); }}>
        {active ? t("Disable listening") : t("Enable listening")}
      </button>
    </div>
    <p className="py-2 text-xs leading-5 text-[var(--muted-foreground)]">{t("Use headphones and keep this tab open while listening.")}</p>
    {failure ? <p role="alert" className="py-2 text-sm leading-6 text-[var(--muted-foreground)]">{failure}</p> : null}
    {voice.questions.map(question => {
      const locked = question.status === "retained" || question.status === "unconfirmed" || question.status === "routing";
      const fieldId = `${id}-${question.capture.id}`;
      return <div key={question.capture.id} className="min-w-0 space-y-2 border-b border-[var(--border)] py-3">
        <label htmlFor={fieldId} className="block text-sm font-medium">{t("Recognized question")}</label>
        <textarea id={fieldId} value={question.text} readOnly={locked} rows={2}
          onChange={event => voice.editQuestion(question.capture.id, event.target.value)}
          className="w-full min-w-0 resize-y rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-base leading-6 text-[var(--foreground)] caret-[var(--primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--primary)]" />
        {question.status === "superseded" ? <p className="text-sm leading-6 text-[var(--muted-foreground)]">{t("Kept for review; newer input has priority.")}</p> : null}
        {question.status === "unconfirmed" ? <p className="text-sm leading-6 text-[var(--muted-foreground)]">{t("Question delivery is unconfirmed. Use the thread's recovery controls.")}</p> : null}
        {!locked ? <button type="button" disabled={!question.text.trim()} className={buttonClass}
          onClick={() => onUseText(question)}>{t("Use as text")}</button> : null}
      </div>;
    })}
  </section>;
}
