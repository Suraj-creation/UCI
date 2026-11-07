"use client";

/**
 * Floating answer window for a learning action on a selected passage
 * (spec/egm/concepts_brief.md, Slice 2). It is a view, not a store: it reads
 * the passage's Little Aven thread through `useFollowupThread`, the same state
 * the side-panel tab reads, and shows that thread's latest answer.
 */

import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { Loader2, MessageSquareText, PanelRightOpen, RotateCcw, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { AssistantThreadMessage } from "@/components/quiz/QuizFollowupTabBody";
import {
  type QuizFollowupTabContext,
  useFollowupThread,
  useQuizFollowupController,
} from "@/context/QuizFollowupContext";
import { useDevice } from "@/hooks/useDevice";
import {
  SELECTION_ACTION_LABELS,
  type SelectionActionId,
} from "@/lib/selection-actions";

export interface SelectionAnswerWindowProps {
  /** Empty while the passage's thread is being found or created. */
  questionKey: string;
  context?: QuizFollowupTabContext | null;
  limitation?: string | null;
  action: SelectionActionId;
  quote: string;
  /** Live range of the passage, re-measured on scroll; null when lost. */
  range: Range | null;
  /** Last known passage rectangle (viewport coordinates). */
  anchor: { left: number; top: number; bottom: number };
  /** Other actions for this passage ("try another way"). */
  actions: SelectionActionId[];
  preparing: boolean;
  /** Failure before the turn was sent (thread lookup, history load, busy). */
  error: string | null;
  onAction: (action: SelectionActionId) => void;
  onOpenPanel: () => void;
  onClose: () => void;
}

const WIDTH = 400;
const GAP = 10;
const MARGIN = 12;

function placeNear(anchor: { left: number; top: number; bottom: number }, height: number) {
  const width = Math.min(WIDTH, window.innerWidth - MARGIN * 2);
  const left = Math.max(MARGIN, Math.min(anchor.left, window.innerWidth - width - MARGIN));
  const roomBelow = window.innerHeight - anchor.bottom - GAP - MARGIN;
  const roomAbove = anchor.top - GAP - MARGIN;
  // Below the passage when it fits (or when there is more room below), so the
  // passage itself stays visible; otherwise above it.
  const top =
    roomBelow >= height || roomBelow >= roomAbove
      ? Math.min(anchor.bottom + GAP, window.innerHeight - MARGIN - Math.min(height, roomBelow))
      : Math.max(MARGIN, anchor.top - GAP - height);
  return { left, top, width, maxHeight: Math.max(160, Math.max(roomBelow, roomAbove)) };
}

export default function SelectionAnswerWindow({
  questionKey,
  context,
  limitation,
  action,
  quote,
  range,
  anchor,
  actions,
  preparing,
  error,
  onAction,
  onOpenPanel,
  onClose,
}: SelectionAnswerWindowProps) {
  const { t } = useTranslation();
  const { isMobile } = useDevice();
  const controller = useQuizFollowupController();
  const thread = useFollowupThread(questionKey);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const busyId = useId();
  const titleId = useId();
  const [rect, setRect] = useState(anchor);
  const [position, setPosition] = useState<ReturnType<typeof placeNear> | null>(null);

  // Follow the passage while the chat scrolls or the window resizes. A range
  // whose nodes were re-rendered measures as 0×0: keep the last good place.
  useEffect(() => {
    if (!range) return;
    let frame = 0;
    const measure = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const box = range.getBoundingClientRect();
        if (box.width === 0 && box.height === 0) return;
        setRect({ left: box.left, top: box.top, bottom: box.bottom });
      });
    };
    window.addEventListener("scroll", measure, { capture: true, passive: true });
    window.addEventListener("resize", measure);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", measure, { capture: true });
      window.removeEventListener("resize", measure);
    };
  }, [range]);

  // Keyed on sizes, not on the thread object: an absent thread is a fresh
  // empty object on every render, which would re-run this effect forever.
  const lastContentLength = thread.messages[thread.messages.length - 1]?.content.length ?? 0;
  useLayoutEffect(() => {
    // Retain placement for the mobile sheet too. Crossing to desktop must not
    // hide an already-visible dialog and drop or reclaim the learner's focus.
    const height = rootRef.current?.offsetHeight ?? 240;
    const next = placeNear(rect, height);
    // Placement needs the rendered height, so it is set after layout; the
    // updater returns the same object when nothing moved, which ends the pass.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setPosition((prev) =>
      prev &&
      prev.left === next.left &&
      prev.top === next.top &&
      prev.width === next.width &&
      prev.maxHeight === next.maxHeight
        ? prev
        : next,
    );
  }, [
    rect,
    isMobile,
    thread.messages.length,
    lastContentLength,
    thread.isStreaming,
    preparing,
    error,
  ]);

  // Desktop's first commit is hidden until placement. A layout update may
  // flush passive effects before that visible commit, when focus is refused.
  // Depend on readiness, not coordinates: later movement must let Tab leave.
  const readyToFocus = isMobile || position !== null;
  useEffect(() => {
    if (readyToFocus) rootRef.current?.focus({ preventScroll: true });
  }, [readyToFocus]);

  const messages = thread.messages.filter((m) => m.role !== "system");
  const last = messages[messages.length - 1];
  const answer = last?.role === "assistant" ? last : null;
  useEffect(() => {
    if (context && answer?.id && answer.content && !thread.isStreaming) {
      controller.getTutorExplanationObserver?.()?.displayed(context, answer);
    }
  }, [answer, context, controller, thread.isStreaming]);
  const earlierAnswers = Math.max(
    0,
    messages.filter((m) => m.role === "assistant").length - (answer ? 1 : 0),
  );
  const streaming = thread.isStreaming;
  // A refused request may not end the stream flag, so an error always shows.
  const failure = error ?? (thread.error === limitation ? null : thread.error);
  const waiting = preparing || (streaming && !answer?.content);
  const status = failure
    ? t("The explanation could not be generated.")
    : waiting
      ? t("Little Aven is preparing an explanation.")
      : streaming
        ? ""
        : t("Explanation ready.");
  const actionLabel = t(SELECTION_ACTION_LABELS[action]);
  const busyReason = streaming || preparing ? t("One answer at a time") : undefined;

  const style = isMobile
    ? undefined
    : position
      ? { left: position.left, top: position.top, width: position.width, maxHeight: position.maxHeight }
      : { left: rect.left, top: rect.bottom + GAP, width: WIDTH, visibility: "hidden" as const };

  return (
    <div
      ref={rootRef}
      role="dialog"
      aria-modal="false"
      aria-labelledby={titleId}
      tabIndex={-1}
      data-selection-answer-window
      data-action={action}
      className={
        isMobile
          ? "fixed inset-x-0 bottom-0 z-[46] flex max-h-[70vh] flex-col rounded-t-2xl border border-[var(--border)] bg-[var(--popover)] text-[var(--popover-foreground)] shadow-[var(--shadow-raised)] outline-none"
          : "fixed z-[46] flex flex-col rounded-xl border border-[var(--border)] bg-[var(--popover)] text-[var(--popover-foreground)] shadow-[var(--shadow-raised)] outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]"
      }
      style={style}
    >
      <div className="flex items-center gap-2 border-b border-[var(--border)] px-3 py-2">
        <span
          className="selection-action-label inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-semibold"
          data-action-label={action}
        >
          <MessageSquareText size={13} strokeWidth={1.7} aria-hidden="true" className="shrink-0" />
          <span id={titleId}>{actionLabel}</span>
        </span>
        <span className="min-w-0 flex-1 truncate text-[11px] text-[var(--muted-foreground)]">
          {t("Little Aven")}
        </span>
        <button
          type="button"
          onClick={onClose}
          aria-label={t("Close explanation")}
          className="inline-flex h-7 w-7 items-center justify-center rounded-md text-[var(--muted-foreground)] hover:bg-[var(--muted)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
        >
          <X size={15} aria-hidden="true" />
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-3 py-2">
        <blockquote
          className="mb-2 line-clamp-3 border-l-2 border-[var(--border)] pl-2 text-[12px] italic text-[var(--muted-foreground)]"
          aria-label={t("Selected passage")}
        >
          {quote}
        </blockquote>
        {limitation ? <p role="status" className="mb-2 text-[12px] text-[var(--muted-foreground)]">{limitation}</p> : null}
        {failure ? (
          <div
            role="alert"
            className="flex flex-col gap-2 rounded-md border border-[var(--destructive)]/40 bg-[var(--destructive)]/10 px-2.5 py-2 text-[12px] text-[var(--foreground)]"
          >
            <span>{failure}</span>
            <button
              type="button"
              onClick={() => {
                // A failed turn left its error (and possibly its stream flag)
                // on the shared thread; clear both so the retry is sent and its
                // own outcome is what the window shows. A turn that is in fact
                // still running is refused by the server's one-turn rule.
                if (questionKey && !controller.hasInputRetentionHandler?.()) {
                  controller.updateThread(questionKey, (prev) => ({
                    ...prev,
                    error: null,
                    isStreaming: false,
                  }));
                }
                onAction(action);
              }}
              className="inline-flex w-fit items-center gap-1 rounded-md border border-[var(--border)] bg-[var(--card)] px-2 py-1 text-[12px] font-medium hover:bg-[var(--muted)]"
            >
              <RotateCcw size={12} aria-hidden="true" />
              {t("Try again")}
            </button>
          </div>
        ) : null}
        {waiting && !failure ? (
          <div className="flex items-center gap-2 py-3 text-[12px] text-[var(--muted-foreground)]">
            <Loader2 size={14} className="animate-spin" aria-hidden="true" />
            {t("Little Aven is preparing an explanation.")}
          </div>
        ) : answer ? (
          <AssistantThreadMessage
            message={answer}
            index={messages.length - 1}
            isStreaming={streaming}
            lessonReader={false}
            onSubmitUserReply={(reply) => controller.submitAskUserReply(questionKey, reply)}
          />
        ) : null}
      </div>

      <div className="flex flex-col gap-2 border-t border-[var(--border)] px-3 py-2">
        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label={t("Try another way")}>
          {actions
            .filter((id) => id !== action)
            .map((id) => (
              <button
                key={id}
                type="button"
                disabled={Boolean(busyReason)}
                aria-describedby={busyReason ? busyId : undefined}
                onClick={() => onAction(id)}
                className="inline-flex min-h-[28px] items-center rounded-md border border-[var(--border)] px-2 text-[12px] hover:bg-[var(--muted)] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {t(SELECTION_ACTION_LABELS[id])}
              </button>
            ))}
        </div>
        <div className="flex items-center justify-between gap-2">
          <span className="flex flex-col text-[11px] text-[var(--muted-foreground)]">
            {busyReason ? <span id={busyId}>{busyReason}</span> : null}
            {earlierAnswers > 0 ? (
              <span>{t("Earlier answers in Little Aven: {{count}}", { count: earlierAnswers })}</span>
            ) : null}
          </span>
          <button
            type="button"
            onClick={onOpenPanel}
            disabled={preparing}
            className="inline-flex min-h-[28px] items-center gap-1 rounded-md bg-[var(--primary)] px-2.5 text-[12px] font-medium text-[var(--primary-foreground)] hover:opacity-90 disabled:opacity-50"
          >
            <PanelRightOpen size={13} aria-hidden="true" />
            {t(questionKey ? "Continue in Little Aven" : "Ask Little Aven")}
          </button>
        </div>
      </div>

      <span role="status" aria-live="polite" className="sr-only">
        {status}
      </span>
    </div>
  );
}
