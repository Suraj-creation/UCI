"use client";

/**
 * QuizFollowupTabBody — chat-page-like surface that lives inside a
 * SessionViewerPanel tab. Dedicated to one quiz question and runs the
 * full ``chat`` capability against a session pinned to that question.
 *
 * Layout: pinned context cards (question / your answer / AI judgment) →
 * scrollable chat thread → ``FollowupChatComposer`` (same chrome as the
 * main chat composer).
 *
 * State is owned by ``QuizFollowupProvider`` so closing/reopening the
 * tab — or toggling questions inside QuizViewer — keeps the thread
 * intact and is reflected in the QuizViewer follow-up badge.
 */

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import dynamic from "next/dynamic";
import { CornerUpLeft, GraduationCap, Sparkles } from "lucide-react";
import { useTranslation } from "react-i18next";
import LessonUnits from "@/components/chat/home/LessonUnits";
import AssistantResponse from "@/components/common/AssistantResponse";
import MarkdownRenderer from "@/components/common/MarkdownRenderer";
import FollowupChatComposer from "@/components/quiz/FollowupChatComposer";
import {
  AskUserOptions,
  extractMessageSegments,
  leadingTraceEvents,
} from "@/components/chat/home/AskUserOptions";
import { StreamingStatus, TraceFlow } from "@/features/chat/trace";
import { useSmoothStreamText } from "@/hooks/useSmoothStreamText";
import {
  type FollowupMessage,
  loadFollowupThread,
  type QuizFollowupTabContext,
  useFollowupThread,
  useQuizFollowupController,
} from "@/context/QuizFollowupContext";
import { apiUrl } from "@/lib/api";
import type { ReaderGotoPayload } from "@/lib/reading-reader-action";
import {
  LESSON_UNITS_CONTRACT,
  type LessonUnit,
  unitHash,
} from "@/lib/lesson-units";
import {
  normalizeSelectedText,
  type SelectionTutorContext,
  textFromDomSelection,
} from "@/lib/selection-tutor";

/** Server limit on nested explorations; the chain ends here (TP3.3). */
const MAX_EXPLORATION_DEPTH = 3;
const DocumentPeek = dynamic(() => import("@/components/chat/home/DocumentPeek"), { ssr: false });
const DocumentComparison = dynamic(() => import("@/components/chat/home/DocumentComparison"), { ssr: false });

const clipQuote = (quote: string, max = 40) => {
  const chars = Array.from(quote.replace(/\s+/g, " ").trim());
  return chars.length > max ? `${chars.slice(0, max - 1).join("")}\u2026` : chars.join("");
};

/** Resolve a possibly-relative AttachmentStore URL to an absolute one. */
function resolveImageSrc(url: string | null | undefined): string {
  if (!url) return "";
  if (/^(https?:|data:|blob:)/i.test(url)) return url;
  return apiUrl(url);
}

interface QuizFollowupTabBodyProps {
  context: QuizFollowupTabContext;
  /** Reader flag: tutor replies that carry units render as units. */
  lessonReader?: boolean;
  /** Open a nested tutor tab anchored in this thread (selection tutors only). */
  onOpenNested?: (selection: SelectionTutorContext) => void;
  /** Go back to the parent tutor tab, when it is still open. */
  onBack?: () => void;
  onOpenDocument?: (peek: ReaderGotoPayload, presentation: "focused" | "workspace") => void;
}

export default function QuizFollowupTabBody({
  context,
  lessonReader = false,
  onOpenNested,
  onBack,
  onOpenDocument,
}: QuizFollowupTabBodyProps) {
  const { t } = useTranslation();
  const controller = useQuizFollowupController();
  const thread = useFollowupThread(context.questionKey);
  const threadEndRef = useRef<HTMLDivElement | null>(null);
  const prefillInputRef = useRef<((draft: string) => void) | null>(null);
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const shouldFollowRef = useRef(true);

  // Pin-to-bottom autoscroll: direct ``scrollTop = scrollHeight`` in
  // layout phase, no smooth animation. ``scrollIntoView`` with
  // ``behavior: 'smooth'`` was the previous strategy here, but it
  // races against the next-frame layout update during fast streams
  // (the in-flight animation interrupts itself when a new delta
  // lands and grows the container again), producing the visible
  // jitter we're trying to eliminate. The pin pattern matches what
  // ``useChatAutoScroll`` does on the main chat surface so the two
  // surfaces feel identical mid-stream.
  useLayoutEffect(() => {
    if (!shouldFollowRef.current) return;
    const el = scrollerRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [thread.messages, thread.isStreaming]);

  const handleScroll = useCallback(() => {
    const el = scrollerRef.current;
    if (!el) return;
    shouldFollowRef.current =
      el.scrollHeight - el.scrollTop - el.clientHeight < 80;
  }, []);

  // Hydrate prior chat history when the tab opens and the notebook
  // entry has a persisted ``followup_session_id``. Skipped when the
  // in-memory thread is already populated (page reload while the
  // controller still holds state, or the user toggles the tab).
  useEffect(() => {
    const followupSessionId = context.followupSessionId;
    if (!followupSessionId) return;
    if (thread.messages.length > 0 || thread.sessionId) return;
    // Best-effort: on failure the thread stays empty so the user can re-ask.
    // Hydration itself is a no-op once the thread holds state, so a late
    // result after unmount cannot overwrite anything.
    let current = true;
    void loadFollowupThread(controller, context.questionKey, followupSessionId, () => current).catch(
      () => undefined,
    );
    return () => { current = false; };
  }, [
    context.followupSessionId,
    context.questionKey,
    controller,
    thread.messages.length,
    thread.sessionId,
  ]);

  const visibleMessages = thread.messages.filter((m) => m.role !== "system");
  const isCoding = context.question.question_type === "coding";
  const isSelectionTutor = Boolean(context.tutorSelection);
  const anchorState = context.anchorState ?? "ok";
  // The source is gone, so the server would reject a new turn: read-only thread.
  const readOnly =
    anchorState === "source_deleted" || anchorState === "ungrounded";
  const latestAnswer = thread.messages.findLast(message => message.role === "assistant");
  useEffect(() => {
    // A committed, settled, visible answer is the only renderer receipt. Mount
    // alone cannot start teaching; the observer also requires explicit ownership.
    if (!readOnly && !thread.isStreaming && latestAnswer?.id && latestAnswer.content) {
      controller.getTutorExplanationObserver?.()?.displayed(context, latestAnswer);
    }
  }, [context, controller, latestAnswer, readOnly, thread.isStreaming]);

  // Nesting (TP3.3): explore a reply unit or a selection inside this thread.
  // The child thread's own session id is the parent of the nested one, and
  // the chain stops at the depth limit.
  const nesting = isSelectionTutor ? context.tutorNesting : undefined;
  const childSessionId = thread.sessionId ?? context.followupSessionId;
  const canNest = Boolean(
    onOpenNested &&
      nesting &&
      nesting.depth < MAX_EXPLORATION_DEPTH &&
      childSessionId &&
      !readOnly,
  );
  const openNested = useCallback(
    (message: FollowupMessage, selectedText: string, unit?: { unit: LessonUnit; text: string }) => {
      if (!onOpenNested || !childSessionId) return;
      if (!Number.isInteger(message.id) || (message.id as number) <= 0) return;
      onOpenNested({
        selectedText,
        parentSessionId: childSessionId,
        sourceMessageId: message.id as number,
        sourceMessageText: message.content,
        sourceMessageRole: "assistant",
        ...(unit
          ? {
              unitContract: LESSON_UNITS_CONTRACT,
              unitId: unit.unit.id,
              unitHash: unitHash(unit.text),
            }
          : {}),
      });
    },
    [onOpenNested, childSessionId],
  );

  // Selection inside the tutor body: the same single "Ask Little Aven"
  // affordance as the main chat, limited to one persisted tutor reply.
  const [selectionPrompt, setSelectionPrompt] = useState<{
    text: string;
    messageIndex: number;
    left: number;
    top: number;
  } | null>(null);
  const handleSelection = () => {
    const root = scrollerRef.current;
    const selection = window.getSelection();
    if (
      !canNest ||
      !root ||
      !selection ||
      selection.isCollapsed ||
      !selection.rangeCount ||
      !root.contains(selection.getRangeAt(0).commonAncestorContainer)
    ) {
      setSelectionPrompt(null);
      return;
    }
    const text = textFromDomSelection(selection);
    const hostOf = (node: Node | null) =>
      (node instanceof HTMLElement ? node : node?.parentElement)?.closest<HTMLElement>(
        "[data-tutor-message-index]",
      ) ?? null;
    const host = hostOf(selection.anchorNode);
    if (text.length < 2 || !host || host !== hostOf(selection.focusNode)) {
      setSelectionPrompt(null);
      return;
    }
    const rects = selection.getRangeAt(0).getClientRects();
    const rect = rects.length > 0 ? rects[rects.length - 1] : selection.getRangeAt(0).getBoundingClientRect();
    const width = 118;
    const below = rect.bottom + 8;
    setSelectionPrompt({
      text,
      messageIndex: Number(host.dataset.tutorMessageIndex),
      left: Math.max(12, Math.min(rect.right - width, window.innerWidth - width - 12)),
      top: below + 38 <= window.innerHeight - 12 ? below : Math.max(12, rect.top - 46),
    });
  };

  // Return to lesson: bring the lesson passage this chain started from into
  // view and focus it. The tutor panel stays open.
  const returnToLesson = useCallback(() => {
    const root = nesting?.root;
    if (!root || root.messageId == null) return;
    const message = document.querySelector<HTMLElement>(
      `[data-chat-message-id="${root.messageId}"]`,
    );
    if (!message) return;
    const unit = root.unitId
      ? Array.from(message.querySelectorAll<HTMLElement>("[data-unit-id]")).find(
          (element) => element.dataset.unitId === root.unitId,
        )
      : undefined;
    const target = unit ?? message;
    if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
    target.scrollIntoView?.({ block: "center" });
    target.focus();
  }, [nesting]);

  return (
    <div className="flex h-full flex-col bg-[var(--card)]">
      {/* Header strip — mimics a chat-page title bar but with quiz crumbs. */}
      <div className="flex shrink-0 items-center gap-2 border-b border-[var(--border)]/40 bg-[var(--card)] px-4 py-2.5">
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-[var(--primary)]/12">
          {isSelectionTutor ? (
            <GraduationCap
              size={15}
              strokeWidth={1.7}
              className="text-[var(--primary)]"
            />
          ) : (
            <Sparkles
              size={14}
              strokeWidth={1.7}
              className="text-[var(--primary)]"
            />
          )}
        </div>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[12.5px] font-semibold text-[var(--foreground)]">
            {isSelectionTutor ? t("Little Aven") : context.tabLabel}
          </div>
          <div className="truncate text-[10px] uppercase tracking-wide text-[var(--muted-foreground)]">
            {isSelectionTutor
              ? t("Ask about selected text")
              : t("Follow-up Chat")}
            {!isSelectionTutor && context.question.question_type
              ? ` · ${context.question.question_type}`
              : ""}
          </div>
        </div>
      </div>

      {nesting && (
        <div className="flex shrink-0 items-center gap-2 border-b border-[var(--border)]/40 px-4 py-1.5 text-[11px] text-[var(--muted-foreground)]">
          {onBack ? (
            <button
              type="button"
              onClick={onBack}
              className="shrink-0 rounded px-1.5 py-0.5 hover:bg-[var(--muted)]/55 hover:text-[var(--foreground)]"
            >
              {t("Back")}
            </button>
          ) : null}
          <nav aria-label={t("Breadcrumb")} className="min-w-0 flex-1">
            <ol className="flex min-w-0 items-center gap-1.5">
              {[t("Lesson"), ...nesting.crumbs.map((quote) => `"${clipQuote(quote)}"`), `"${clipQuote(context.question.question)}"`].map(
                (label, index, all) => (
                  <li
                    key={`${index}-${label}`}
                    aria-current={index === all.length - 1 ? "location" : undefined}
                    className="flex min-w-0 items-center gap-1.5"
                  >
                    {index > 0 ? <span aria-hidden="true">&rsaquo;</span> : null}
                    <span className="truncate">{label}</span>
                  </li>
                ),
              )}
            </ol>
          </nav>
          <button
            type="button"
            onClick={returnToLesson}
            disabled={anchorState === "off_branch" || readOnly}
            className="inline-flex h-7 shrink-0 items-center justify-center gap-1.5 whitespace-nowrap rounded-lg border border-[var(--border)] bg-[var(--card)] px-2.5 font-medium text-[var(--foreground)] shadow-sm transition-colors enabled:hover:bg-[var(--muted)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--background)] disabled:cursor-not-allowed disabled:opacity-40"
          >
            <CornerUpLeft size={13} strokeWidth={1.7} aria-hidden="true" className="shrink-0" />
            {t("Return to lesson")}
          </button>
        </div>
      )}

      {anchorState !== "ok" && (
        <div
          role="status"
          className="shrink-0 truncate border-b border-[var(--border)]/40 bg-[var(--muted)]/40 px-4 py-1.5 text-[11px] text-[var(--muted-foreground)]"
        >
          {t(
            anchorState === "off_branch"
              ? "This passage is on another version of the conversation."
              : anchorState === "source_unverified"
                ? "Not checked against the source on this storage backend."
                : "The passage this was about is no longer in the lesson.",
          )}
        </div>
      )}

      {/* Scrollable body: pinned context + chat thread.
          ``data-chat-scroll-root`` opts this surface into the global
          ``overflow-anchor: none`` + ``scroll-behavior: auto`` rule
          (see app/globals.css) so the manual pin isn't fought by the
          browser's built-in scroll anchoring. */}
      <div
        ref={scrollerRef}
        onScroll={() => {
          setSelectionPrompt(null);
          handleScroll();
        }}
        onMouseUp={handleSelection}
        onPointerUp={handleSelection}
        onKeyUp={handleSelection}
        data-chat-scroll-root="true"
        className="flex-1 overflow-y-auto px-4 py-3"
      >
        <div className="mx-auto flex max-w-[640px] flex-col gap-3">
          <div className="rounded-md border border-[var(--border)]/70 bg-[var(--background)]/70 px-3 py-2">
            <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--muted-foreground)]">
              {t(isSelectionTutor ? "Selected text" : "Question")}
            </div>
            <div className="text-[13px] leading-relaxed text-[var(--foreground)]">
              <MarkdownRenderer
                content={context.question.question}
                variant="compact"
              />
            </div>
          </div>

          {!isSelectionTutor && (
            <div className="rounded-md border border-[var(--border)]/70 bg-[var(--background)]/70 px-3 py-2">
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--muted-foreground)]">
                {t("Your Answer")}
              </div>
              {context.userAnswer ? (
                <div className="text-[13px] leading-relaxed text-[var(--foreground)]">
                  <MarkdownRenderer
                    content={
                      isCoding &&
                      !context.userAnswer.trimStart().startsWith("```")
                        ? `\`\`\`python\n${context.userAnswer}\n\`\`\``
                        : context.userAnswer
                    }
                    variant="compact"
                  />
                </div>
              ) : context.answerImages.length === 0 ? (
                <div className="text-[12px] italic text-[var(--muted-foreground)]">
                  {t("No answer recorded.")}
                </div>
              ) : null}
              {context.answerImages.length > 0 && (
                <div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-4 md:grid-cols-5">
                  {context.answerImages.map((image) => {
                    const src = image.previewUrl ?? resolveImageSrc(image.url);
                    return (
                      <div
                        key={image.id}
                        className="overflow-hidden rounded-md border border-[var(--border)] bg-[var(--card)]"
                      >
                        {src ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={src}
                            alt={image.filename}
                            className="h-16 w-full object-cover"
                          />
                        ) : (
                          <div className="flex h-16 w-full items-center justify-center text-[10px] text-[var(--muted-foreground)]">
                            {image.filename}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {!isSelectionTutor && context.aiJudgment && (
            <div className="rounded-md border border-[var(--primary)]/30 bg-[var(--primary)]/[0.04] px-3 py-2">
              <div className="mb-1 flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--primary)]">
                <Sparkles size={10} />
                {t("AI Judgment")}
              </div>
              <div className="text-[12.5px] leading-relaxed text-[var(--foreground)]">
                <MarkdownRenderer
                  content={context.aiJudgment}
                  variant="compact"
                />
              </div>
            </div>
          )}

          <div className="flex flex-col gap-3 py-1">
            {visibleMessages.length === 0 ? (
              <div className="rounded-md border border-dashed border-[var(--border)] bg-[var(--background)]/40 px-3 py-3 text-[12px] text-[var(--muted-foreground)]">
                {t(
                  isSelectionTutor
                    ? "Ask anything about the selected text."
                    : "Ask anything about this question, your answer, or the AI judgment.",
                )}
              </div>
            ) : (
              visibleMessages.map((message, index) => {
                if (message.role === "user") {
                  return (
                    <div key={`user-${index}`} className="flex justify-end">
                      <div className="max-w-[88%] whitespace-pre-wrap break-words rounded-[14px] rounded-br-md bg-[var(--primary)] px-3 py-2 text-[13px] leading-[1.6] text-[var(--primary-foreground)]">
                        {message.content}
                      </div>
                    </div>
                  );
                }
                // Assistant message: render the same inline trace rows the
                // main chat uses (TraceFlow) followed by the message body
                // and the bottom-pinned StreamingStatus row. If
                // the turn paused on ``ask_user``, splice the picker card
                // into the body in stream order — text emitted before the
                // pause sits above the card, text from the resumed
                // iteration sits below.
                const isLast = index === visibleMessages.length - 1;
                const isStreamingThis = isLast && thread.isStreaming;
                return (
                  <AssistantThreadMessage
                    key={`assistant-${index}`}
                    message={message}
                    index={index}
                    isStreaming={isStreamingThis}
                    lessonReader={lessonReader}
                    onOpenDocument={onOpenDocument}
                    onQuestionEvidence={!readOnly ? (draft) => prefillInputRef.current?.(draft) : undefined}
                    onExploreUnit={
                      canNest
                        ? (unit, text) =>
                            openNested(
                              message,
                              Array.from(normalizeSelectedText(text)).slice(0, 500).join(""),
                              { unit, text },
                            )
                        : undefined
                    }
                    onSubmitUserReply={(reply) =>
                      controller.submitAskUserReply(context.questionKey, reply)
                    }
                  />
                );
              })
            )}
            {thread.error && (
              <div className="rounded-md border border-red-200 bg-red-50 px-2 py-1 text-[11px] text-red-700 dark:border-red-950/50 dark:bg-red-950/20 dark:text-red-300">
                {thread.error}
              </div>
            )}
            <div ref={threadEndRef} />
          </div>
        </div>
      </div>

      {selectionPrompt ? (
        <button
          type="button"
          onPointerDown={(event) => event.preventDefault()}
          onClick={() => {
            const message = visibleMessages[selectionPrompt.messageIndex];
            if (message) openNested(message, selectionPrompt.text);
            setSelectionPrompt(null);
            window.getSelection()?.removeAllRanges();
          }}
          aria-label={t("Ask Little Aven")}
          className="fixed z-[45] inline-flex h-[38px] items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--foreground)] px-3 text-[12px] font-medium text-[var(--background)] shadow-lg transition-transform hover:-translate-y-0.5"
          style={{ left: selectionPrompt.left, top: selectionPrompt.top }}
        >
          <GraduationCap size={15} strokeWidth={1.8} />
          {t("Ask Little Aven")}
        </button>
      ) : null}

      {/* Composer — the same ChatComposer used on the main chat page,
          wired through FollowupChatComposer to route sends into the
          QuizFollowupController and keep its own state pool. */}
      {!readOnly && (
        <div className="shrink-0 border-t border-[var(--border)]/50 bg-[var(--card)] px-4 pt-3">
          <FollowupChatComposer context={context} prefillInputRef={prefillInputRef} />
        </div>
      )}
    </div>
  );
}

/**
 * Per-assistant-message renderer for the follow-up thread. Splits the
 * event stream into ordered text + ``ask_user`` segments so the picker
 * card lives inline with the surrounding narration — mirroring the
 * default chat surface's behaviour from ``ChatMessages``. Also renders the
 * latest answer in the selection answer window, so both views of a thread
 * show the same thing.
 */
export function AssistantThreadMessage({
  message,
  index,
  isStreaming,
  lessonReader,
  onOpenDocument,
  onQuestionEvidence,
  onExploreUnit,
  onSubmitUserReply,
}: {
  message: FollowupMessage;
  index: number;
  isStreaming: boolean;
  lessonReader: boolean;
  onOpenDocument?: QuizFollowupTabBodyProps["onOpenDocument"];
  onQuestionEvidence?: (draft: string) => void;
  /** Set only while this thread may still nest (below the depth limit). */
  onExploreUnit?: (unit: LessonUnit, text: string) => void;
  onSubmitUserReply: (reply: {
    text?: string;
    answers?: Array<{ questionId: string; text: string }>;
  }) => void | boolean | Promise<void | boolean>;
}) {
  const segments = useMemo(
    () =>
      extractMessageSegments(message.events, message.content, {
        streaming: isStreaming,
        documentPeeks: Boolean(onOpenDocument),
      }),
    [message.events, message.content, isStreaming, onOpenDocument],
  );
  const { t } = useTranslation();
  const hasInlineAskUser = segments.some((s) => s.kind === "ask_user");
  // Same split as the main chat surface: rounds that ran after a card
  // render below it, so this top trace keeps only what came before.
  const headerTraceEvents = useMemo(
    () => leadingTraceEvents(message.events, segments),
    [message.events, segments],
  );
  // Smooth the trailing-text growth via the shared rAF typewriter so
  // the markdown renderer sees a steadily-growing string instead of
  // bursty deltas. Off when ``isStreaming`` is false — the hook
  // short-circuits to a pure pass-through in that case.
  const smoothedContent = useSmoothStreamText(message.content, isStreaming);
  const persisted = Number.isInteger(message.id) && (message.id as number) > 0;
  const citationProps = { events: message.events, turnId: message.turnId, onOpenDocument };
  const className = "text-[13px] leading-[1.6] text-[var(--foreground)]";
  const renderAnswer = (content: string) => onOpenDocument ? (
    <AssistantResponse content={content} className={className} variant="compact" {...citationProps} />
  ) : <MarkdownRenderer content={content} variant="compact" />;

  return (
    <div className="learning-content flex flex-col gap-1.5" data-tutor-message-index={index}>
      <TraceFlow events={headerTraceEvents} isStreaming={isStreaming} />
      {onOpenDocument && segments.map(segment => segment.kind === "document_peek" ? (
        <DocumentPeek key={segment.key} event={segment.event} locator={segment.locator} onOpen={onOpenDocument} />
      ) : segment.kind === "document_comparison" && (!message.turnId || segment.event.turn_id === message.turnId) ? (
        <DocumentComparison key={segment.key} event={segment.event} onQuestion={onQuestionEvidence} />
      ) : null)}
      {hasInlineAskUser ? (
        segments.map((seg) =>
          seg.kind === "text" ? (
            seg.text ? (
              <div
                key={seg.key}
                className={className}
              >
                {renderAnswer(seg.text)}
              </div>
            ) : null
          ) : seg.kind === "trace" ? (
            <TraceFlow
              key={seg.key}
              events={seg.events}
              isStreaming={isStreaming}
            />
          ) : seg.kind === "ask_user" ? (
            <AskUserOptions
              key={seg.key}
              data={seg.data}
              onSubmit={onSubmitUserReply}
            />
          ) : // A mastery question cannot be posed on this surface: the quiz
          // follow-up chat does not mount the course tools.
          null,
        )
      ) : lessonReader && message.lessonUnits && !isStreaming && message.content ? (
        <LessonUnits
          rawContent={message.content}
          content={message.content}
          lessonUnits={message.lessonUnits}
          streaming={false}
          className={className}
          onExplore={onExploreUnit}
          exploreDisabledReason={persisted ? undefined : t("Available when this part finishes")}
          {...citationProps}
        />
      ) : smoothedContent ? (
        <div className={className}>
          {renderAnswer(smoothedContent)}
        </div>
      ) : null}
      {/* Status row pinned to the bottom of the assistant output. */}
      <StreamingStatus
        events={message.events ?? []}
        isStreaming={isStreaming}
        content={message.content}
      />
    </div>
  );
}
