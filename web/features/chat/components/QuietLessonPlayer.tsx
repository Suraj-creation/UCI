"use client";

import { useId } from "react";
import { AlertCircle, Check, Loader2, LogOut, Pause, Play, RotateCw, Square, Volume2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { ExplanationSnapshot } from "@/features/chat/model/explanation";

type QuietLessonPlayerProps = {
  snapshot: ExplanationSnapshot;
  mode?: "quiet" | "interactive";
  onPause: () => void;
  onResume: () => void;
  onStop: () => void;
  onExit: () => void;
};

/** Presentation for the existing Quiet owner; never owns media or lesson progress. */
export function QuietLessonPlayer({ snapshot, mode, onPause, onResume, onStop, onExit }: QuietLessonPlayerProps) {
  const { t } = useTranslation();
  const detailId = useId();
  const { phase, persistence, enabled, target } = snapshot;
  const interactive = (mode ?? snapshot.experience?.mode) === "interactive";
  const lessonLabel = interactive ? t("Interactive lesson") : t("Quiet lesson");
  const blocked = !enabled || persistence === "conflict" || snapshot.error === "source_unverified";
  const failed = phase === "failed" || blocked;
  const completed = phase === "completed" && !failed;
  const preparing = !failed && ["idle", "preparing", "admitting", "answering", "narrating", "synthesizing", "ready", "requesting_batch"].includes(phase)
    && (phase !== "ready" || snapshot.runAuthorized || snapshot.current !== null);
  const playing = phase === "playing" && !failed;
  const running = playing || preparing || phase === "capturing";
  const canResume = enabled && target !== null && !snapshot.current && !blocked;
  const conceptIndex = target?.kind === "home_unit"
    ? snapshot.homeTargets.findIndex(unit => unit.key === target.key && unit.revision === target.revision) : -1;
  const context = target?.kind === "exploration_answer" ? t("Little Aven explanation")
    : conceptIndex >= 0 ? t("Concept {{current}} of {{total}}", { current: conceptIndex + 1, total: snapshot.homeTargets.length }) : null;
  const status = failed ? t("Audio unavailable") : phase === "capturing" ? t("Capturing question") : playing ? t("Playing explanation")
    : preparing ? phase === "synthesizing" || phase === "ready" ? t("Preparing audio") : t("Preparing explanation…")
    : completed ? t("Completed") : phase === "stopped" ? t("Stopped") : t("Paused");
  const speechError = snapshot.error === "policy_unavailable" ? t("Connection interrupted. Retry to recheck lesson access and resume audio.")
    : snapshot.error === "checkpoint_unavailable" ? t("Progress could not be saved. Retry to save progress before resuming audio.")
    : snapshot.error === "tts_quota" ? t("Speech quota is exhausted. Add provider credit or select a funded speech provider in Settings, then retry.")
    : snapshot.error === "tts_auth" ? t("Speech authentication failed. Check the speech provider credentials in Settings, then retry.")
    : snapshot.error === "tts_model" ? t("Speech model or deployment is unavailable. Check the speech endpoint, deployment and voice in Settings.")
    : snapshot.error === "tts_rate_limit" ? t("The speech provider is rate limited. Wait a moment, then retry.")
    : snapshot.error === "tts_timeout" ? t("Speech synthesis timed out. Increase the speech model request timeout in Settings, then retry.")
    : snapshot.error === "audio_invalid" ? t("The speech provider returned invalid or incomplete audio. Retry to generate it again.")
    : snapshot.error === "playback_blocked" ? t("Your browser blocked audio. Allow sound for this site, then select Retry.")
    : snapshot.error === "playback_failed" ? t("Audio playback failed. Check your sound output and browser sound settings, then retry.") : null;
  const detail = persistence === "conflict" ? t("Progress changed elsewhere. Reopen the lesson to resume audio.")
    : snapshot.error === "source_unverified" ? t("This answer remains available as text. Its source could not be verified for narration.")
    : persistence === "unavailable" ? t("Progress could not be saved.")
    : !enabled ? t("Lesson access could not be confirmed. Reopen the lesson to retry audio, or continue reading.")
    : failed ? speechError ?? t("Audio lesson paused. Retry or continue reading.")
    : completed ? t("Choose Continue in the lesson when you are ready.") : null;
  const StatusIcon = failed ? AlertCircle : preparing ? Loader2 : completed ? Check : Volume2;
  const buttonClass = "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-3 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--primary)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--background)] disabled:cursor-not-allowed disabled:opacity-50";

  return (
    <div className="mx-auto w-full max-w-[960px] shrink-0 px-4 pt-3 sm:px-6">
      <div role="group" aria-label={lessonLabel} aria-describedby={detail ? detailId : undefined}
        className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-[var(--border)] bg-[var(--secondary)] px-3 py-2 text-[var(--foreground)]">
        <div className="flex min-w-0 flex-[1_1_14rem] items-center gap-3">
          <StatusIcon size={18} aria-hidden="true"
            className={`shrink-0 ${failed ? "text-[var(--destructive)]" : "text-[var(--primary)]"} ${preparing ? "motion-safe:animate-spin" : ""}`} />
          <div className="min-w-0">
            <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
              <span className="text-sm font-medium">{lessonLabel}</span>
              {context ? <span className="text-xs text-[var(--muted-foreground)]">{context}</span> : null}
            </div>
            <div role="status" aria-live="polite" aria-atomic="true" className="text-xs leading-5 text-[var(--muted-foreground)]">{status}</div>
          </div>
        </div>
        <div className="ms-auto flex max-w-full flex-wrap items-center gap-1">
          {!completed ? <button type="button" onClick={running ? onPause : onResume}
            disabled={!running && !canResume}
            className={`${buttonClass} bg-[var(--foreground)] text-[var(--background)] enabled:hover:opacity-90`}>
            {running ? <Pause size={15} aria-hidden="true" /> : failed ? <RotateCw size={15} aria-hidden="true" /> : <Play size={15} aria-hidden="true" />}
            {running ? t("Pause") : failed ? t("Retry") : t("Resume")}
          </button> : null}
          <button type="button" onClick={onStop} disabled={phase === "stopped" || completed}
            className={`${buttonClass} enabled:hover:bg-[var(--muted)]`}>
            <Square size={14} aria-hidden="true" />{t("Stop")}
          </button>
          <button type="button" onClick={onExit} className={`${buttonClass} enabled:hover:bg-[var(--muted)]`}>
            <LogOut size={15} aria-hidden="true" />{interactive ? t("Exit Interactive mode") : t("Exit Quiet mode")}
          </button>
        </div>
        {detail ? <div id={detailId} className="flex w-full flex-wrap items-center justify-between gap-x-3 gap-y-1 border-t border-[var(--border)] pt-2 text-xs leading-5">
          <p className="min-w-0 flex-[1_1_14rem] text-[var(--muted-foreground)]">{detail}</p>
          {failed ? <button type="button" onClick={onExit}
            className={`${buttonClass} underline underline-offset-4 enabled:hover:bg-[var(--muted)]`}>{t("Continue reading")}</button> : null}
        </div> : null}
      </div>
    </div>
  );
}
