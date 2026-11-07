"use client";

import { useId } from "react";
import { AlertCircle, AudioLines, BookOpen, Check, CircleStop, Headphones, Loader2, LogOut, Mic, Pause, Play, RotateCw, Volume2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { ExplanationSnapshot } from "@/features/chat/model/explanation";
import { Tooltip } from "@/shared/ui/Tooltip";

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
  const StatusIcon = failed ? AlertCircle : preparing ? Loader2 : completed ? Check
    : phase === "capturing" ? Mic : playing ? Volume2 : phase === "stopped" ? CircleStop : Pause;
  const ModeIcon = interactive ? AudioLines : Headphones;
  const exitLabel = interactive ? t("Exit Interactive mode") : t("Exit Quiet mode");
  const buttonClass = "inline-flex h-8 shrink-0 items-center justify-center gap-1.5 rounded-lg px-2.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--primary)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--card)] disabled:cursor-not-allowed disabled:opacity-40 [@media(pointer:coarse)]:min-h-11 [@media(pointer:coarse)]:min-w-11";

  return (
    <div className="mx-auto w-full max-w-[960px] shrink-0 px-4 pt-3 sm:px-6">
      <div role="group" aria-label={lessonLabel} aria-describedby={detail ? detailId : undefined}
        className="flex flex-wrap items-center gap-x-3 gap-y-1.5 rounded-xl border border-[var(--border)]/60 bg-[var(--card)] px-3 py-2 text-[var(--foreground)] shadow-[0_1px_3px_rgba(0,0,0,0.025)]">
        <div className="flex min-w-0 flex-[1_1_13rem] items-center gap-2.5">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[var(--muted)]/60 text-[var(--muted-foreground)]">
            <ModeIcon size={15} strokeWidth={1.7} aria-hidden="true" />
          </span>
          <div className="flex min-w-0 flex-wrap items-center gap-x-2.5 gap-y-1">
            <span className="whitespace-nowrap text-xs font-medium leading-5">{lessonLabel}</span>
            {context ? <span className="text-[11px] leading-5 text-[var(--muted-foreground)]">{context}</span> : null}
          </div>
        </div>
        <div className="ms-auto flex max-w-full flex-wrap items-center gap-2">
          <div role="status" aria-live="polite" aria-atomic="true"
            className={`inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[11px] leading-4 ${failed ? "bg-[var(--destructive)]/[0.06] text-[var(--destructive)]" : "text-[var(--muted-foreground)]"}`}>
            <StatusIcon size={12} strokeWidth={1.8} aria-hidden="true" className={`shrink-0 ${preparing ? "motion-safe:animate-spin" : ""}`} />
            {status}
          </div>
          <div className="flex items-center gap-1">
            {!completed ? <button type="button" onClick={running ? onPause : onResume}
              disabled={!running && !canResume}
              className={`${buttonClass} border border-[var(--border)]/70 bg-[var(--muted)]/45 enabled:hover:border-[var(--border)] enabled:hover:bg-[var(--muted)]`}>
              {running ? <Pause size={14} strokeWidth={1.8} aria-hidden="true" /> : failed ? <RotateCw size={14} strokeWidth={1.8} aria-hidden="true" /> : <Play size={14} strokeWidth={1.8} aria-hidden="true" />}
              {running ? t("Pause") : failed ? t("Retry") : t("Resume")}
            </button> : null}
            <Tooltip label={t("Stop")} side="bottom">
              <button type="button" onClick={onStop} disabled={phase === "stopped" || completed} aria-label={t("Stop")}
                className={`${buttonClass} w-8 px-0 text-[var(--muted-foreground)] enabled:hover:bg-[var(--muted)] enabled:hover:text-[var(--foreground)]`}>
                <CircleStop size={16} strokeWidth={1.7} aria-hidden="true" />
              </button>
            </Tooltip>
            <span aria-hidden="true" className="mx-1 h-4 w-px bg-[var(--border)]/70" />
            <Tooltip label={exitLabel} side="bottom">
              <button type="button" onClick={onExit} aria-label={exitLabel}
                className={`${buttonClass} w-8 px-0 text-[var(--muted-foreground)] enabled:hover:bg-[var(--muted)] enabled:hover:text-[var(--foreground)]`}>
                <LogOut size={15} strokeWidth={1.7} aria-hidden="true" />
              </button>
            </Tooltip>
          </div>
        </div>
        {detail ? <div id={detailId} className="flex w-full flex-wrap items-center justify-between gap-x-3 gap-y-1 border-t border-[var(--border)]/40 pt-1.5 text-[11px] leading-5">
          <p className="min-w-0 flex-[1_1_14rem] text-[var(--muted-foreground)]">{detail}</p>
          {failed ? <button type="button" onClick={onExit}
            className={`${buttonClass} !h-6 text-[var(--muted-foreground)] enabled:hover:bg-[var(--muted)] enabled:hover:text-[var(--foreground)] [@media(pointer:coarse)]:!h-11`}>
            <BookOpen size={13} strokeWidth={1.7} aria-hidden="true" />{t("Continue reading")}
          </button> : null}
        </div> : null}
      </div>
    </div>
  );
}
