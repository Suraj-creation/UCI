"use client";

/**
 * Learning actions on a Home chat selection (spec/egm/concepts_brief.md,
 * Slice 2): a small menu beside the selection, and a floating window with the
 * answer. Both extend the existing Selection Tutor: an action is one turn in
 * the passage's Little Aven thread, found or created through the viewer
 * panel, and the window shows that thread's latest answer. Mounted inside the
 * QuizFollowupProvider, only while the server accepts learning actions.
 */

import dynamic from "next/dynamic";
import {
  type MutableRefObject,
  useCallback,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { GraduationCap } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import {
  loadFollowupThread,
  type TutorExplanationActivation,
  type QuizFollowupTabContext,
  useQuizFollowupController,
} from "@/context/QuizFollowupContext";
import { useOptionalExplanationCoordinator } from "@/context/ExplanationContext";
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import { randomUuid } from "@/lib/random-uuid";
import { useDevice } from "@/hooks/useDevice";
import {
  SELECTION_ACTION_LABELS,
  SELECTION_ACTION_REQUESTS,
  type SelectionActionId,
  selectionActionsFor,
} from "@/lib/selection-actions";
import {
  buildSelectionTutorConfig,
  type SelectionTutorContext,
} from "@/lib/selection-tutor";

const SelectionAnswerWindow = dynamic(() => import("./SelectionAnswerWindow"), {
  ssr: false,
});

export interface SelectionPrompt {
  text: string;
  sourceMessageId: number;
  sourceMessageText: string;
  sourceMessageRole: SelectionTutorContext["sourceMessageRole"];
  unitContract?: string | null;
  unitId?: string | null;
  unitHash?: string | null;
  /** The selection's bounding box, viewport coordinates. */
  rect: { left: number; top: number; right: number; bottom: number };
}

interface SelectionLearningLayerProps {
  prompt: SelectionPrompt | null;
  sessionId: string | null;
  language: string;
  /** Action ids the server accepts (capabilities); empty hides the actions. */
  availableActions: readonly string[];
  /** Set when this selection's reply cannot take actions yet; Ask still works. */
  unavailableReason: string | null;
  viewerPanelRef: MutableRefObject<SessionViewerPanelHandle | null>;
  /** The existing free-text Little Aven tab. */
  onAsk: () => void;
  /** Close the menu; the browser selection is left alone. */
  onDismissPrompt: () => void;
}

interface AnswerWindowState {
  id: number;
  action: SelectionActionId;
  quote: string;
  selection: SelectionTutorContext;
  range: Range | null;
  anchor: { left: number; top: number; bottom: number };
  actions: SelectionActionId[];
  questionKey: string;
  tabId: string | null;
  context: QuizFollowupTabContext | null;
  preparing: boolean;
  error: string | null;
  returnFocus: HTMLElement | null;
  scope: string;
  activation?: TutorExplanationActivation;
  dispatched?: boolean;
  limitation?: string | null;
}

const PASSAGE_HIGHLIGHT = "aven-selection-passage";
// Injected once at runtime: the build's CSS parser rejects ::highlight().
const PASSAGE_HIGHLIGHT_CSS =
  `::highlight(${PASSAGE_HIGHLIGHT}) { background-color: var(--learning-passage-highlight); }` +
  `@media (forced-colors: active) { ::highlight(${PASSAGE_HIGHLIGHT}) { background-color: Highlight; color: HighlightText; } }`;

/** Mark the passage while its answer is open (CSS Custom Highlight API). */
function markPassage(range: Range | null) {
  const registry = typeof CSS !== "undefined" ? (CSS as unknown as { highlights?: Map<string, unknown> }).highlights : undefined;
  const HighlightCtor = (globalThis as unknown as { Highlight?: new (...ranges: Range[]) => unknown }).Highlight;
  if (!registry || !HighlightCtor) return;
  if (range && !document.getElementById(PASSAGE_HIGHLIGHT)) {
    const style = document.createElement("style");
    style.id = PASSAGE_HIGHLIGHT;
    style.textContent = PASSAGE_HIGHLIGHT_CSS;
    document.head.appendChild(style);
  }
  if (range) registry.set(PASSAGE_HIGHLIGHT, new HighlightCtor(range));
  else registry.delete(PASSAGE_HIGHLIGHT);
}

export default function SelectionLearningLayer({
  prompt,
  sessionId,
  language,
  availableActions,
  unavailableReason,
  viewerPanelRef,
  onAsk,
  onDismissPrompt,
}: SelectionLearningLayerProps) {
  const { t } = useTranslation();
  const { isMobile } = useDevice();
  const controller = useQuizFollowupController();
  const coordinator = useOptionalExplanationCoordinator();
  const [answer, setAnswer] = useState<AnswerWindowState | null>(null);
  const answerIdRef = useRef(0);
  const currentIdRef = useRef<number | null>(null);
  const activeAnswerRef = useRef<AnswerWindowState | null>(null);
  const sessionRef = useRef(sessionId);
  useLayoutEffect(() => { sessionRef.current = sessionId; }, [sessionId]);
  const scopeKey = useCallback(() => JSON.stringify([sessionRef.current, recoveryPrincipal(), activeWorkspaceId()]), []);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const reasonId = useId();
  const [menuPosition, setMenuPosition] = useState<{ left: number; top: number } | null>(null);

  const menuActions = prompt ? selectionActionsFor(prompt.text, availableActions) : [];

  const patch = useCallback((id: number, next: Partial<AnswerWindowState>) => {
    setAnswer((prev) => (prev && prev.id === id ? { ...prev, ...next } : prev));
  }, []);

  const run = useCallback(
    async (target: AnswerWindowState) => {
      currentIdRef.current = target.id;
      const current = () => currentIdRef.current === target.id && target.scope === scopeKey()
        && (!target.activation || target.activation.current());
      try {
        const panel = viewerPanelRef.current;
        if (!panel) throw new Error("viewer panel unavailable");
        const prepared =
          target.context && target.tabId
            ? { tabId: target.tabId, context: target.context }
            : await panel.prepareSelectionTutorTab(target.selection, language);
        if (!("context" in prepared)) throw new Error("Thread preparation failed");
        if (!current()) return;
        const { context } = prepared;
        // Load the stored thread first, so this turn continues it instead of
        // starting a second child session for the same passage.
        if (context.followupSessionId) {
          await loadFollowupThread(controller, context.questionKey, context.followupSessionId, current);
        }
        if (!current()) return;
        target.activation?.ready(context);
        const found = { questionKey: context.questionKey, tabId: prepared.tabId, context };
        const thread = controller.getThread(context.questionKey);
        const lastUser = thread.messages.findLast(message => message.role === "user");
        const completed = thread.messages.at(-1);
        const reuse = controller.hasInputRetentionHandler?.() && lastUser?.content === t(SELECTION_ACTION_REQUESTS[target.action]);
        const limitation = controller.hasInputRetentionHandler?.() && !context.tutorSelection?.unitId
          ? t("This answer remains available as text. Its source could not be verified for narration.") : null;
        const ready = { ...target, ...found, preparing: false, error: null, limitation };
        activeAnswerRef.current = ready;
        setAnswer(previous => previous?.id === target.id ? ready : previous);
        if (reuse && (thread.isStreaming || completed?.role === "assistant" && completed.id && completed.content.trim()
          && (!completed.turnStatus || completed.turnStatus === "completed"))) return;
        if (thread.isStreaming && !controller.hasInputRetentionHandler?.()) {
          patch(target.id, { error: t("Little Aven is still answering about this passage. Wait for that answer, then try again.") });
          return;
        }
        if (!current()) return;
        const accepted = controller.sendMessage({
          questionKey: context.questionKey,
          // The thread state may not show the just-loaded session yet.
          sessionId: context.followupSessionId,
          explanationView: "floating",
          clientSubmissionId: randomUuid(),
          content: t(SELECTION_ACTION_REQUESTS[target.action]),
          attachments: [],
          config: buildSelectionTutorConfig(context.tutorSelection ?? target.selection, target.action),
          language: context.language,
        });
        if (accepted && currentIdRef.current === target.id && target.scope === scopeKey()
          && (!target.activation || target.activation.ownsView())) {
          activeAnswerRef.current = { ...ready, dispatched: true };
          patch(target.id, { dispatched: true });
        }
        if (!accepted) patch(target.id, { error: t("Open this passage in Little Aven or exit Quiet Mode before sending here. Your draft is still available.") });
      } catch {
        if (!current()) return;
        target.activation?.failed();
        patch(target.id, {
          preparing: false,
          error: t("Little Aven could not open this passage's thread. Try again."),
        });
      }
    },
    [controller, language, patch, scopeKey, t, viewerPanelRef],
  );

  const startFromMenu = useCallback(
    (action: SelectionActionId) => {
      if (!prompt) return;
      const previous = activeAnswerRef.current;
      if (previous && previous.scope === scopeKey() && previous.action === action && previous.quote === prompt.text
        && previous.selection.sourceMessageId === prompt.sourceMessageId) return;
      const selection = window.getSelection();
      const range = selection && selection.rangeCount ? selection.getRangeAt(0).cloneRange() : null;
      const message = document.querySelector<HTMLElement>(
        `[data-chat-message-id="${prompt.sourceMessageId}"]`,
      );
      const next: AnswerWindowState = {
        id: (answerIdRef.current += 1),
        action,
        quote: prompt.text,
        selection: {
          selectedText: prompt.text,
          parentSessionId: sessionId,
          sourceMessageId: prompt.sourceMessageId,
          sourceMessageText: prompt.sourceMessageText,
          sourceMessageRole: prompt.sourceMessageRole,
          unitContract: prompt.unitContract,
          unitId: prompt.unitId,
          unitHash: prompt.unitHash,
        },
        range,
        anchor: { left: prompt.rect.left, top: prompt.rect.top, bottom: prompt.rect.bottom },
        actions: selectionActionsFor(prompt.text, availableActions),
        questionKey: "",
        tabId: null,
        context: null,
        preparing: true,
        error: null,
        returnFocus: message,
        scope: scopeKey(),
      };
      next.activation = controller.getTutorExplanationObserver?.()?.begin(next.selection, "floating", t(SELECTION_ACTION_REQUESTS[action]));
      activeAnswerRef.current = next;
      setAnswer(next);
      onDismissPrompt();
      void run(next);
    },
    [availableActions, controller, onDismissPrompt, prompt, run, scopeKey, sessionId, t],
  );

  const runAnother = useCallback(
    (action: SelectionActionId) => {
      if (!answer) return;
      if (activeAnswerRef.current?.id !== answer.id) return;
      if (answer.scope !== scopeKey() || answer.activation && !answer.activation.ownsView()) return;
      if (answer.dispatched && action === answer.action && controller.hasInputRetentionHandler?.()) return;
      const next = {
        ...answer,
        id: (answerIdRef.current += 1),
        action,
        preparing: !answer.context,
        error: null,
        dispatched: false,
      };
      next.activation = controller.getTutorExplanationObserver?.()?.begin(next.selection, "floating");
      activeAnswerRef.current = next;
      setAnswer(next);
      void run(next);
    },
    [answer, controller, run, scopeKey],
  );

  const closeAnswer = useCallback(
    (restoreFocus: boolean, reason: "dismiss" | "handoff" | "superseded" = "dismiss", expectedId?: number) => {
      const previous = activeAnswerRef.current;
      if (expectedId !== undefined && previous?.id !== expectedId) return;
      const target = previous?.returnFocus;
      activeAnswerRef.current = null;
      currentIdRef.current = null;
      setAnswer(null);
      if (reason === "dismiss" && previous?.scope === scopeKey()) previous.activation?.dismiss();
      if (restoreFocus && target?.isConnected) {
        // Back to the passage's message, without moving the reading position.
        if (!target.hasAttribute("tabindex")) target.tabIndex = -1;
        target.focus({ preventScroll: true });
      }
    },
    [scopeKey],
  );

  const openInPanel = useCallback(() => {
    if (!answer || activeAnswerRef.current?.id !== answer.id || answer.scope !== scopeKey()) return;
    if (!answer.tabId) {
      viewerPanelRef.current?.openSelectionTutorTab(answer.selection, language);
      closeAnswer(false, "superseded");
      return;
    }
    if (answer.activation && !answer.activation.handoff("panel")) return;
    viewerPanelRef.current?.revealTab(answer.tabId);
    closeAnswer(false, "handoff");
  }, [answer, closeAnswer, language, scopeKey, viewerPanelRef]);

  // The passage stays marked while its answer is open.
  useEffect(() => {
    markPassage(answer?.range ?? null);
    return () => markPassage(null);
  }, [answer?.range]);

  // A session switch ends the answer: its thread belongs to the old session.
  useEffect(() => {
    closeAnswer(false, "superseded");
    const revoke = () => closeAnswer(false, "superseded");
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, revoke);
    window.addEventListener("deeptutor:before-workspace-switch", revoke);
    return () => {
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, revoke);
      window.removeEventListener("deeptutor:before-workspace-switch", revoke);
      const current = activeAnswerRef.current;
      activeAnswerRef.current = null; currentIdRef.current = null;
      if (current?.scope === scopeKey()) current.activation?.dismiss();
    };
  }, [closeAnswer, scopeKey, sessionId]);
  useEffect(() => coordinator?.subscribe(() => {
    const current = activeAnswerRef.current;
    if (current?.activation && !current.activation.ownsView()) closeAnswer(false, "superseded");
  }), [closeAnswer, coordinator]);

  // Escape closes the menu first, then the answer window, before the side
  // panel's own Escape handler. Alt+L moves keyboard focus into the menu.
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        if (prompt) {
          onDismissPrompt();
          event.stopPropagation();
        } else if (answer) {
          closeAnswer(true, "dismiss", answer.id);
          event.stopPropagation();
        }
        return;
      }
      if (prompt && event.altKey && event.key.toLowerCase() === "l") {
        event.preventDefault();
        menuRef.current?.querySelector<HTMLButtonElement>("button:not([disabled])")?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown, true);
    return () => window.removeEventListener("keydown", onKeyDown, true);
  }, [answer, closeAnswer, onDismissPrompt, prompt]);

  // A press outside the window (reading on, or a new selection) closes it.
  useEffect(() => {
    if (!answer) return;
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target as Element | null;
      if (target?.closest("[data-selection-answer-window],[data-selection-action-menu]")) return;
      closeAnswer(false, "dismiss", answer.id);
    };
    document.addEventListener("pointerdown", onPointerDown, true);
    return () => document.removeEventListener("pointerdown", onPointerDown, true);
  }, [answer, closeAnswer]);

  useLayoutEffect(() => {
    if (!prompt || isMobile) {
      setMenuPosition(null);
      return;
    }
    const menu = menuRef.current;
    const width = menu?.offsetWidth ?? 320;
    const height = menu?.offsetHeight ?? 40;
    const left = Math.max(12, Math.min(prompt.rect.left, window.innerWidth - width - 12));
    const below = prompt.rect.bottom + 8;
    const top =
      below + height <= window.innerHeight - 12 ? below : Math.max(12, prompt.rect.top - height - 8);
    setMenuPosition({ left, top });
  }, [prompt, isMobile, menuActions.length, unavailableReason]);

  const moveFocus = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
    const buttons = Array.from(
      event.currentTarget.querySelectorAll<HTMLButtonElement>("button:not([disabled])"),
    );
    const index = buttons.indexOf(document.activeElement as HTMLButtonElement);
    if (index < 0) return;
    event.preventDefault();
    const step = event.key === "ArrowRight" ? 1 : -1;
    buttons[(index + step + buttons.length) % buttons.length]?.focus();
  };

  return (
    <>
      {prompt ? (
        <div
          ref={menuRef}
          role="toolbar"
          aria-label={t("Learning actions")}
          data-selection-action-menu
          onKeyDown={moveFocus}
          className={
            isMobile
              ? "fixed inset-x-0 bottom-0 z-[45] flex flex-col gap-1.5 rounded-t-2xl border border-[var(--border)] bg-[var(--foreground)] px-3 pb-[max(12px,env(safe-area-inset-bottom))] pt-2.5 text-[var(--background)] shadow-lg"
              : "fixed z-[45] flex max-w-[calc(100vw-24px)] flex-col gap-1 rounded-xl border border-[var(--border)] bg-[var(--foreground)] p-1 text-[var(--background)] shadow-lg"
          }
          style={isMobile ? undefined : menuPosition ?? { left: prompt.rect.left, top: prompt.rect.bottom + 8, visibility: "hidden" }}
        >
          <div className="flex flex-wrap items-center gap-1">
            {menuActions.map((id) => (
              <button
                key={id}
                type="button"
                // Keep the selection: the press must not collapse it.
                onPointerDown={(event) => event.preventDefault()}
                onClick={() => startFromMenu(id)}
                disabled={Boolean(unavailableReason)}
                aria-describedby={unavailableReason ? reasonId : undefined}
                data-selection-action={id}
                className="inline-flex min-h-[32px] items-center rounded-lg px-2.5 text-[12px] font-medium hover:bg-[var(--background)]/15 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ring)] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {t(SELECTION_ACTION_LABELS[id])}
              </button>
            ))}
            <button
              type="button"
              onPointerDown={(event) => event.preventDefault()}
              onClick={onAsk}
              className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg px-2.5 text-[12px] font-medium hover:bg-[var(--background)]/15 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
            >
              <GraduationCap size={15} strokeWidth={1.8} aria-hidden="true" />
              {t("Ask Little Aven")}
            </button>
          </div>
          {unavailableReason && menuActions.length > 0 ? (
            <p id={reasonId} className="px-2 pb-1 text-[11px] opacity-80">
              {unavailableReason}
            </p>
          ) : null}
        </div>
      ) : null}
      <span role="status" aria-live="polite" className="sr-only">
        {prompt && menuActions.length > 0
          ? t("Learning actions available. Press Alt+L to reach them.")
          : ""}
      </span>
      {answer ? (
        <SelectionAnswerWindow
          questionKey={answer.questionKey}
          context={answer.context}
          limitation={answer.limitation}
          action={answer.action}
          quote={answer.quote}
          range={answer.range}
          anchor={answer.anchor}
          actions={answer.actions}
          preparing={answer.preparing}
          error={answer.error}
          onAction={runAnother}
          onOpenPanel={openInPanel}
          onClose={() => closeAnswer(true, "dismiss", answer.id)}
        />
      ) : null}
    </>
  );
}
