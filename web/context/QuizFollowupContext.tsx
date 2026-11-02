"use client";

/**
 * QuizFollowupContext — owns the per-question follow-up chat state
 * (messages, sessionId, streaming flags) and the WS runners that drive it.
 *
 * Lifted out of QuizViewer so the same thread can be read from:
 *   • the quiz card itself (for the "follow-up has N messages" badge), and
 *   • the SessionViewerPanel's quiz-followup tab body, where the actual
 *     chat now happens.
 *
 * The provider also exposes ``openFollowupTab`` which forwards to whichever
 * SessionViewerPanel has registered itself via ``setOpenTabHandler`` — i.e.
 * the chat page wires the viewer panel's imperative ``openQuizFollowupTab``
 * method through this context so QuizViewer (a descendant of ChatMessages)
 * doesn't need to drill the ref through several layers of props.
 */

import {
  type ReactNode,
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { useTranslation } from "react-i18next";
import { updateNotebookEntry } from "@/lib/notebook-api";
import { getSession } from "@/lib/session-api";
import { sessionMessageTurnId } from "@/lib/session-message-turn";
import { shouldAppendEventContent } from "@/lib/stream";
import { hasPendingAskUser } from "@/lib/ask-user-state";
import {
  SUBMIT_CONNECT_RETRY_INTERVAL_MS,
  SUBMIT_CONNECT_RETRY_LIMIT,
} from "@/lib/send-retry";
import {
  type ChatMessage,
  type LLMSelection,
  type StreamEvent,
  type StartTurnMessage,
} from "@/features/chat/model/protocol";
import { UnifiedTurnClient } from "@/features/chat/transport/UnifiedTurnClient";
import type { QuizQuestion } from "@/lib/quiz-types";
import type { LessonUnitsMeta } from "@/lib/lesson-units";
import type { SelectionTutorContext } from "@/lib/selection-tutor";
import { randomUuid } from "@/lib/random-uuid";
import { activeWorkspaceId, scopedUrl } from "@/lib/workspace-scope";
import { RECOVERY_PRINCIPAL_CHANGED, recoveryPrincipal } from "@/lib/recovery-principal";

export interface FollowupMessage {
  /** Page-local delivery owner; historical callbacks reduce only into this run. */
  runId?: number;
  turnId?: string;
  turnStatus?: string;
  submissionId?: string;
  /** Persisted id, known once the turn is done or the thread is hydrated. */
  id?: number;
  role: "user" | "assistant" | "system";
  content: string;
  /** Server-written units (`metadata.lesson_units`); spans index `content`. */
  lessonUnits?: LessonUnitsMeta;
  /**
   * Stream events that produced this message (assistant turns only).
   * Keeping the full event log on the assistant message lets the
   * follow-up tab render the same inline trace rows (``TraceFlow``) the
   * main chat uses — reasoning blocks, tool calls, stage transitions, etc.
   */
  events?: StreamEvent[];
}

export interface FollowupThreadState {
  isOpen: boolean;
  input: string;
  isStreaming: boolean;
  currentStage: string;
  sessionId: string | null;
  activeTurnId: string | null;
  messages: FollowupMessage[];
  error: string | null;
}

export function createEmptyThreadState(): FollowupThreadState {
  return {
    isOpen: false,
    input: "",
    isStreaming: false,
    currentStage: "",
    sessionId: null,
    activeTurnId: null,
    messages: [],
    error: null,
  };
}

/** Server anchor state, with `source_present` already resolved by the browser. */
export type TutorAnchorState =
  | "ok"
  | "off_branch"
  | "source_deleted"
  | "ungrounded"
  | "source_unverified";

/** Where a selection-tutor tab sits in the exploration chain (TP3.3). */
export interface TutorNesting {
  /** 1 = a direct child of the lesson; the server limit is 3. */
  depth: number;
  /** Ancestor quotes between the lesson and this tab, outermost first. */
  crumbs: string[];
  /** Tab to go Back to; null for a direct child of the lesson. */
  parentTabId: string | null;
  /** The lesson passage the chain started from, for Return to lesson. */
  root: { messageId: number | null; unitId: string | null };
}

/** Snapshot of the question + answer + judgment that a follow-up tab pins. */
export interface QuizFollowupTabContext {
  /** Stable key for the question — same key used by ``threads``. */
  questionKey: string;
  question: QuizQuestion;
  /** Plain-text user answer the learner submitted. */
  userAnswer: string;
  /** True / false / null (open-ended). */
  isCorrect: boolean | null;
  /** Image attachments associated with the answer (multi-image supported). */
  answerImages: Array<{
    id: string;
    base64: string | null;
    url: string | null;
    filename: string;
    mime: string;
    previewUrl?: string | null;
  }>;
  /** Latest AI judgment text (empty when never run). */
  aiJudgment: string;
  /** Parent quiz session id — passed through to the followup_question_context. */
  parentQuizSessionId: string | null;
  /** Notebook entry id for ``followup_session_id`` persistence. */
  notebookEntryId: number | null;
  /**
   * Persisted follow-up session id from the notebook entry, if any. When
   * non-null the tab body restores prior chat history from the backend on
   * mount instead of starting a fresh thread.
   */
  followupSessionId: string | null;
  /** UI language ("zh" / "en") for the conversation. */
  language: string;
  /** Short label for the tab strip, e.g. "Q1 follow-up". */
  tabLabel: string;
  /** Present when this thread tutors a selected chat passage, not a quiz. */
  tutorSelection?: SelectionTutorContext;
  /** Known only for selection-tutor threads with an exploration anchor. */
  anchorState?: TutorAnchorState;
  /** Selection-tutor threads only: position in the exploration chain. */
  tutorNesting?: TutorNesting;
}

export interface SendMessageInput {
  questionKey: string;
  content: string;
  clientSubmissionId?: string;
  explanationView?: "panel" | "floating";
  /**
   * Stored child session to continue when the thread state may not have
   * caught up yet (a send right after ``loadFollowupThread``); the thread's
   * own session id wins when it is set.
   */
  sessionId?: string | null;
  /** Files / images / docs the user is attaching to this turn. */
  attachments: Array<{
    type: string;
    base64?: string;
    url?: string;
    filename?: string;
    mime_type?: string;
  }>;
  config?: Record<string, unknown>;
  language?: string;
  /** Selected knowledge bases (names) for this turn. */
  knowledgeBases?: string[];
  /** Notebook/books/history/question references — same shape the
   *  main ChatPage builds for ``sendMessage``. */
  notebookReferences?: { notebook_id: string; record_ids: string[] }[];
  historyReferences?: string[];
  bookReferences?: { book_id: string; page_ids: string[] }[];
  questionNotebookReferences?: number[];
  /** Behavior persona name to apply for this turn (single, optional). */
  persona?: string;
  /** Pinned LLM selection — when null/undefined the server default applies. */
  llmSelection?: LLMSelection | null;
}

export interface HydratedFollowupMessage {
  id?: number;
  turnId?: string;
  turnStatus?: string;
  submissionId?: string;
  role: "user" | "assistant" | "system";
  content: string;
  events?: StreamEvent[];
  lessonUnits?: LessonUnitsMeta;
}

export interface FollowupAdmissionReceipt { sessionId: string; turnId: string }
export class FollowupAdmissionError extends Error {
  constructor(public readonly code: string) { super(code); }
}
type InputRetentionHandler = (questionKey: string, request: StartTurnMessage, view?: "panel" | "floating") => boolean;
export interface TutorExplanationActivation {
  current(): boolean;
  ownsView(): boolean;
  ready(context: QuizFollowupTabContext): void;
  failed(): void;
  /** View-only transfer; false means a newer target/scope already owns control. */
  handoff(view: "panel" | "floating"): boolean;
  /** Dismiss only this view's still-current activation, never a newer answer. */
  dismiss(): void;
}
/** Optional observer supplied by the shared Explainer host; this context owns no teaching state. */
export interface TutorExplanationObserver {
  begin(selection: SelectionTutorContext, view?: "panel" | "floating", reuseRequest?: string): TutorExplanationActivation;
  displayed(context: QuizFollowupTabContext, message: FollowupMessage): void;
  navigate(context: QuizFollowupTabContext | null, fromView?: "panel" | "floating"): void;
}
interface FollowupRunner {
  questionKey: string;
  client: UnifiedTurnClient;
  runId: number;
  submissionId?: string;
  turnId: string | null;
  terminal: boolean;
  doneObserved: boolean;
  seen: Set<string>;
  admitted?: (receipt: FollowupAdmissionReceipt) => void;
  rejected?: (error: FollowupAdmissionError) => void;
  isCurrentScope?: () => boolean;
}

export interface QuizFollowupController {
  /** Returns the current thread snapshot for a question (or an empty one). */
  getThread(questionKey: string): FollowupThreadState;
  /** Patch a thread's state; merges into the existing entry. */
  updateThread(
    questionKey: string,
    updater: (prev: FollowupThreadState) => FollowupThreadState,
  ): void;
  /**
   * Hydrate a thread from previously-persisted messages (e.g. from
   * ``getSession()``). No-op when the thread already has messages — we
   * never overwrite live state with a stale snapshot.
   */
  hydrateThread(
    questionKey: string,
    sessionId: string,
    messages: HydratedFollowupMessage[],
    activeTurnId?: string,
  ): void;
  /** Send a user turn through the chat capability for this question. */
  sendMessage(input: SendMessageInput): boolean;
  /** Optional audio-experience integration; absent means ordinary legacy delivery. */
  setInputRetentionHandler(handler: InputRetentionHandler | null): void;
  hasInputRetentionHandler(): boolean;
  setTutorExplanationObserver(observer: TutorExplanationObserver | null): void;
  getTutorExplanationObserver(): TutorExplanationObserver | null;
  /** Called by an admission port only after obsolete dispatched work is fenced. */
  startRetainedMessage(questionKey: string, request: StartTurnMessage,
    options?: { signal?: AbortSignal; workspaceId?: string }): Promise<FollowupAdmissionReceipt>;
  /**
   * Deliver an answer for a turn paused on ``ask_user``. Mirrors the main
   * chat's ``submitUserReply`` — sends a same-turn ``submit_user_reply``
   * over the existing runner so the agent loop resumes without spawning a
   * new user bubble. Accepts either a flat ``text`` string (legacy
   * single-question) or a structured ``{text?, answers[]}`` (v2 path).
   */
  submitAskUserReply(
    questionKey: string,
    reply:
      | string
      | {
          text?: string;
          answers?: Array<{ questionId: string; text: string }>;
          commandId?: string;
        },
  ): Promise<boolean>;
  /** Tab open helper — forwards to whoever registered an open handler. */
  openFollowupTab(context: QuizFollowupTabContext): void;
  /**
   * Wire up the SessionViewerPanel's imperative ``openQuizFollowupTab``.
   * Called once by the chat page after it acquires its viewer-panel ref.
   * Returns an unregister fn so the chat page can clean up on unmount.
   */
  setOpenTabHandler(
    handler: ((ctx: QuizFollowupTabContext) => void) | null,
  ): void;
  /**
   * Subscribe to follow-up state changes — used by descendants that aren't
   * part of the React subtree this provider wraps (i.e. components inside
   * SessionViewerPanel rendered via a portal would still re-render through
   * the normal React tree, but the subscriber API also lets non-React
   * consumers observe state).
   */
  /* getSnapshot returns the full threads record. Components prefer to
   * select via ``useFollowupThread`` rather than reading this directly. */
  getAllThreads(): Record<string, FollowupThreadState>;
}

const QuizFollowupCtx = createContext<QuizFollowupController | null>(null);
// Public access to the threads state for components that want to react to
// thread updates without keeping their own snapshot. Updating the inner
// state triggers re-renders of subscribers via React's normal mechanism.
const QuizFollowupStateCtx = createContext<Record<string, FollowupThreadState>>(
  {},
);

interface ProviderProps {
  children: ReactNode;
}

export function QuizFollowupProvider({ children }: ProviderProps) {
  const { t } = useTranslation();
  const translate = useRef(t);
  useLayoutEffect(() => { translate.current = t; }, [t]);
  const [threads, setThreads] = useState<Record<string, FollowupThreadState>>(
    {},
  );
  const threadsRef = useRef<Record<string, FollowupThreadState>>({});
  const runnersRef = useRef<Map<string, FollowupRunner>>(new Map());
  const runSequenceRef = useRef(0);
  const retentionHandlerRef = useRef<InputRetentionHandler | null>(null);
  const tutorObserverRef = useRef<TutorExplanationObserver | null>(null);
  const setTutorExplanationObserver = useCallback((observer: TutorExplanationObserver | null) => { tutorObserverRef.current = observer; }, []);
  const getTutorExplanationObserver = useCallback(() => tutorObserverRef.current, []);
  const replyIdsRef = useRef(new Map<string, { turnId: string; payload: string; commandId: string }>());
  // Notebook entry ids per question — captured from sendMessage so the
  // ``session`` event handler can persist ``followup_session_id`` on the
  // matching entry once the backend assigns one.
  const entryIdsRef = useRef<Map<string, number | null>>(new Map());
  const openTabHandlerRef = useRef<
    ((ctx: QuizFollowupTabContext) => void) | null
  >(null);

  useEffect(
    () => () => {
      const runners = [...runnersRef.current.values()];
      runnersRef.current.clear();
      for (const runner of runners) {
        runner.rejected?.(new FollowupAdmissionError("unconfirmed"));
        runner.client.disconnect();
      }
    },
    [],
  );

  const updateThread = useCallback(
    (
      key: string,
      updater: (prev: FollowupThreadState) => FollowupThreadState,
    ) => {
      const previous = threadsRef.current;
      const next = { ...previous, [key]: updater(previous[key] ?? createEmptyThreadState()) };
      threadsRef.current = next;
      setThreads(next);
    },
    [],
  );

  useEffect(() => {
    const retire = (switchingWorkspace: boolean) => {
      for (const [key, runner] of [...runnersRef.current]) {
        if (!runner.isCurrentScope || (!switchingWorkspace && runner.isCurrentScope())) continue;
        if (runnersRef.current.get(key) !== runner) continue;
        runnersRef.current.delete(key);
        runner.rejected?.(new FollowupAdmissionError("unconfirmed"));
        runner.client.disconnect();
        updateThread(key, previous => ({ ...previous, isStreaming: false, currentStage: "", activeTurnId: null }));
      }
    };
    const principalChanged = () => retire(false);
    const workspaceChanging = () => retire(true);
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, principalChanged);
    window.addEventListener("deeptutor:before-workspace-switch", workspaceChanging);
    return () => {
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, principalChanged);
      window.removeEventListener("deeptutor:before-workspace-switch", workspaceChanging);
    };
  }, [updateThread]);

  const persistFollowupSessionId = useCallback(
    (key: string, entryId: number, sessionId: string, allowed?: () => boolean) => {
      const write = () =>
        updateNotebookEntry(entryId, { followup_session_id: sessionId });
      void (async () => {
        if (allowed && !allowed()) return;
        try {
          await write();
        } catch {
          if (allowed && !allowed()) return;
          try {
            await write();
          } catch {
            if (allowed && !allowed()) return;
            updateThread(key, (prev) => ({
              ...prev,
              error:
                prev.error ||
                translate.current("Failed to link this follow-up chat to its notebook entry."),
            }));
          }
        }
      })();
    },
    [updateThread],
  );

  const handleThreadEvent = useCallback(
    (key: string, event: StreamEvent, record: FollowupRunner) => {
      if (record.isCurrentScope && !record.isCurrentScope()) return;
      const currentOwner = runnersRef.current.get(key) === record;
      const metadata = event.metadata ?? {};
      if (record.terminal && event.type !== "session_meta" && event.type !== "done") return;
      if (event.type === "done" && record.doneObserved) return;
      if (record.submissionId && event.type === "session" && metadata.client_submission_id !== record.submissionId) return;
      if (record.submissionId && event.type === "error" && metadata.reason && metadata.client_submission_id !== record.submissionId) return;
      if (record.turnId && event.turn_id && event.turn_id !== record.turnId) return;
      if (record.submissionId && !record.turnId && event.type !== "session" && !(event.type === "error" && metadata.reason)) return;
      if (event.turn_id && typeof event.seq === "number") {
        const identity = `${event.turn_id}:${event.seq}`;
        if (record.seen.has(identity)) return;
        record.seen.add(identity);
      }
      if (event.type === "session") {
        const metadata = (event.metadata ?? {}) as {
          session_id?: string;
          turn_id?: string;
        };
        const nextSessionId = metadata.session_id || event.session_id || "";
        const nextTurnId = metadata.turn_id || event.turn_id || null;
        if (!nextSessionId) return;
        record.turnId = nextTurnId;
        if (!currentOwner) return;
        updateThread(key, (prev) => ({
          ...prev,
          sessionId: nextSessionId,
          activeTurnId: nextTurnId,
          messages: prev.messages.map(message => message.role === "user" && message.runId === record.runId
            ? { ...message, turnId: nextTurnId ?? undefined,
              ...(typeof event.metadata?.client_submission_id === "string" ? { submissionId: event.metadata.client_submission_id } : {}) } : message),
        }));
        record.questionKey = nextSessionId;
        if (nextTurnId) record.admitted?.({ sessionId: nextSessionId, turnId: nextTurnId });
        const entryId = entryIdsRef.current.get(key);
        if (entryId) {
          persistFollowupSessionId(key, entryId, nextSessionId, record.isCurrentScope
            ? () => record.isCurrentScope!() && runnersRef.current.get(key) === record : undefined);
        }
        return;
      }
      updateThread(key, (prev) => {
        const next = { ...prev };
        if (currentOwner) next.activeTurnId = event.turn_id || prev.activeTurnId;
        if (currentOwner && event.type === "stage_start") {
          next.currentStage = event.stage;
        } else if (currentOwner && event.type === "stage_end") {
          next.currentStage = "";
        } else if (currentOwner && event.type === "error") {
          next.error = event.content || prev.error;
          const terminal = Boolean(
            ((event.metadata ?? {}) as { turn_terminal?: boolean })
              .turn_terminal,
          );
          if (terminal) {
            next.isStreaming = false;
            next.currentStage = "";
            next.activeTurnId = null;
          }
        }
        // Admission errors have no generated assistant turn to project.
        if (event.type === "error" && metadata.reason && !record.turnId) return next;
        const messages = [...prev.messages];
        let index = messages.findIndex(message => message.role === "assistant" && message.runId === record.runId);
        if (index < 0) {
          const userIndex = messages.findIndex(message => message.role === "user" && message.runId === record.runId);
          if (userIndex < 0) return prev;
          index = userIndex + 1;
          messages.splice(index, 0, { role: "assistant", content: "", events: [], runId: record.runId,
            turnId: record.turnId ?? undefined, submissionId: record.submissionId });
        }
        const message = messages[index];
        messages[index] = { ...message, events: [...(message.events ?? []), event],
          content: shouldAppendEventContent(event) ? message.content + event.content : message.content };
        if (event.type === "done") {
          const done = metadata as { assistant_message_id?: number; user_message_id?: number; lesson_units?: LessonUnitsMeta };
          if (typeof done.user_message_id === "number") {
            const userIndex = messages.findIndex(message => message.role === "user" && message.runId === record.runId);
            if (userIndex >= 0) messages[userIndex] = { ...messages[userIndex], id: done.user_message_id };
          }
          messages[index] = { ...messages[index], ...(done.assistant_message_id != null ? { id: done.assistant_message_id } : {}),
            turnStatus: typeof metadata.status === "string" ? metadata.status : undefined,
            ...(done.lesson_units ? { lessonUnits: done.lesson_units, content: messages[index].content.trim() } : {}) };
          if (currentOwner) Object.assign(next, { isStreaming: false, currentStage: "", activeTurnId: null });
        }
        next.messages = messages;
        return next;
      });
      if (event.type === "done" || (event.type === "error" && metadata.turn_terminal)) {
        record.terminal = true;
        if (event.type === "done") record.doneObserved = true;
        record.rejected?.(new FollowupAdmissionError(String(metadata.reason || "unconfirmed")));
        if (runnersRef.current.get(key) === record) {
          runnersRef.current.delete(key);
          record.client.disconnect();
        }
      }
    },
    [persistFollowupSessionId, updateThread],
  );

  const ensureRunner = useCallback(
    (key: string, expected?: { request: StartTurnMessage; workspaceId?: string; isCurrentScope?: () => boolean }) => {
      const existing = runnersRef.current.get(key);
      if (existing) {
        if (!existing.client.connected) existing.client.connect();
        return existing;
      }
      const record: FollowupRunner = {
        questionKey: key,
        runId: ++runSequenceRef.current,
        submissionId: expected?.request.client_submission_id ?? undefined,
        turnId: null,
        terminal: false,
        doneObserved: false,
        seen: new Set<string>(),
        isCurrentScope: expected?.isCurrentScope,
        client: new UnifiedTurnClient(
          (event) => handleThreadEvent(key, event, record),
          () => {
            if (runnersRef.current.get(key) !== record) return;
            record.rejected?.(new FollowupAdmissionError("unconfirmed"));
            const current = threadsRef.current[key];
            if (current?.isStreaming) {
              updateThread(key, (prev) => ({
                ...prev,
                isStreaming: false,
                currentStage: "",
                activeTurnId: null,
                error:
                  prev.error ||
                  "Follow-up chat failed because the connection closed.",
              }));
            }
          },
          expected ? { expectedSubmissionId: expected.request.client_submission_id ?? undefined,
            expectedSessionId: expected.request.session_id ?? undefined,
            url: scopedUrl("/ws", expected.workspaceId), isCurrentScope: expected.isCurrentScope } : {},
        ),
      };
      runnersRef.current.set(key, record);
      updateThread(key, previous => {
        const messages = [...previous.messages];
        const index = record.submissionId
          ? messages.findIndex(message => message.role === "user" && message.submissionId === record.submissionId)
          : messages.findLastIndex(message => message.role === "user");
        if (index >= 0) messages[index] = { ...messages[index], runId: record.runId, submissionId: record.submissionId };
        return { ...previous, messages };
      });
      record.client.connect();
      return record;
    },
    [handleThreadEvent, updateThread],
  );

  const sendThroughRunner = useCallback(
    function send(
      key: string,
      message: ChatMessage,
      options: { awaitAck?: boolean; attempt?: number; runner?: FollowupRunner } = {},
    ): Promise<boolean> {
      const attempt = options.attempt ?? 0;
      const runner = options.runner ?? ensureRunner(key);
      if (runnersRef.current.get(key) !== runner) return Promise.resolve(false);
      if (runner.isCurrentScope && !runner.isCurrentScope()) {
        runnersRef.current.delete(key);
        runner.rejected?.(new FollowupAdmissionError("unconfirmed"));
        runner.client.disconnect();
        return Promise.resolve(false);
      }
      if (!runner.client.connected) {
        if (attempt >= SUBMIT_CONNECT_RETRY_LIMIT) {
          runner.rejected?.(new FollowupAdmissionError("unconfirmed"));
          updateThread(key, (prev) => ({
            ...prev,
            isStreaming: false,
            currentStage: "",
            error: "Follow-up chat failed to connect.",
          }));
          return Promise.resolve(false);
        }
        return new Promise<boolean>((resolve) => {
          window.setTimeout(
            () => resolve(send(key, message, { ...options, runner, attempt: attempt + 1 })),
            SUBMIT_CONNECT_RETRY_INTERVAL_MS,
          );
        });
      }
      if (options.awaitAck) {
        return runner.client.sendAwaitingAck(message);
      }
      runner.client.send(message);
      return Promise.resolve(true);
    },
    [ensureRunner, updateThread],
  );

  const sendMessage = useCallback(
    (input: SendMessageInput) => {
      const current =
        threadsRef.current[input.questionKey] ?? createEmptyThreadState();
      const content = input.content.trim();
      if (!content && input.attachments.length === 0) return false;
      if (current.isStreaming && !retentionHandlerRef.current) return false;

      const {
        followup_question_context: followupQuestionContext,
        selection_tutor_context: selectionTutorContext,
        subagent_consult_budget: subagentConsultBudget,
        consult_partner_id: consultPartnerId,
        partner_discussion_group_id: partnerDiscussionGroupId,
        auto_route: autoRoute,
        ...capabilityConfig
      } = input.config ?? {};
      const request: StartTurnMessage = {
        type: "start_turn",
        content,
        ...(input.clientSubmissionId ? { client_submission_id: input.clientSubmissionId } : {}),
        tools: [],
        capability: "chat",
        knowledge_bases: input.knowledgeBases ?? [],
        session_id: current.sessionId ?? input.sessionId ?? null,
        attachments: input.attachments,
        language: input.language,
        ...(Object.keys(capabilityConfig).length
          ? { config: capabilityConfig }
          : {}),
        ...(followupQuestionContext &&
        typeof followupQuestionContext === "object"
          ? {
              followup_question_context: followupQuestionContext as Record<
                string,
                unknown
              >,
            }
          : {}),
        ...(selectionTutorContext && typeof selectionTutorContext === "object"
          ? {
              selection_tutor_context: selectionTutorContext as Record<
                string,
                unknown
              >,
            }
          : {}),
        ...(typeof consultPartnerId === "string" && consultPartnerId ? { consult_partner_id: consultPartnerId } : {}),
        ...(typeof partnerDiscussionGroupId === "string" && partnerDiscussionGroupId ? { partner_discussion_group_id: partnerDiscussionGroupId } : {}),
        ...(typeof subagentConsultBudget === "number"
          ? { subagent_consult_budget: subagentConsultBudget }
          : {}),
        ...(typeof autoRoute === "boolean" ? { auto_route: autoRoute } : {}),
        notebook_references: input.notebookReferences,
        history_references: input.historyReferences,
        book_references: input.bookReferences,
        question_notebook_references: input.questionNotebookReferences,
        // Always send the key (possibly ""): an absent key makes the backend
        // fall back to the session's stored persona preference, which would
        // turn this surface's deliberately per-turn persona into a sticky
        // one. Explicit "" keeps each follow-up turn persona-free unless
        // picked for that turn.
        persona: input.persona ?? "",
        llm_selection: input.llmSelection ?? null,
      };
      if (retentionHandlerRef.current) {
        try {
          const accepted = input.explanationView
            ? retentionHandlerRef.current(input.questionKey, request, input.explanationView)
            : retentionHandlerRef.current(input.questionKey, request);
          if (!accepted) return false;
        } catch { return false; }
        updateThread(input.questionKey, previous => ({ ...previous, input: "" }));
        return true;
      }
      updateThread(input.questionKey, (prev) => ({
        ...prev, isOpen: true, input: "", isStreaming: true, error: null,
        messages: [...prev.messages, { role: "user", content }],
      }));
      void sendThroughRunner(input.questionKey, request);
      return true;
    },
    [sendThroughRunner, updateThread],
  );

  const setInputRetentionHandler = useCallback((handler: InputRetentionHandler | null) => {
    retentionHandlerRef.current = handler;
    setThreads(previous => ({ ...previous }));
  }, []);
  const hasInputRetentionHandler = useCallback(() => retentionHandlerRef.current !== null, []);

  const startRetainedMessage = useCallback((key: string, request: StartTurnMessage,
    options: { signal?: AbortSignal; workspaceId?: string } = {}): Promise<FollowupAdmissionReceipt> => {
    const principal = recoveryPrincipal();
    const workspaceId = options.workspaceId ?? activeWorkspaceId();
    const isCurrentScope = () => recoveryPrincipal() === principal && activeWorkspaceId() === workspaceId;
    if (!request.client_submission_id || !request.explanation_intent || options.signal?.aborted || principal === null || !isCurrentScope()) {
      return Promise.reject(new FollowupAdmissionError("unconfirmed"));
    }
    const old = runnersRef.current.get(key);
    if (old) {
      runnersRef.current.delete(key);
      old.rejected?.(new FollowupAdmissionError("unconfirmed"));
      old.client.disconnect();
    }
    updateThread(key, previous => ({ ...previous, isOpen: true, input: "", isStreaming: true, error: null,
      messages: previous.messages.some(message => message.role === "user" && message.submissionId === request.client_submission_id)
        ? previous.messages
        : [...previous.messages, { role: "user", content: request.content, submissionId: request.client_submission_id ?? undefined }] }));
    const runner = ensureRunner(key, { request, workspaceId, isCurrentScope });
    return new Promise<FollowupAdmissionReceipt>((resolve, reject) => {
      let settled = false;
      const finish = (receipt?: FollowupAdmissionReceipt, error?: FollowupAdmissionError) => {
        if (settled) return;
        settled = true;
        window.clearTimeout(timeout);
        options.signal?.removeEventListener("abort", abort);
        runner.admitted = undefined;
        runner.rejected = undefined;
        if (receipt) resolve(receipt);
        else reject(error ?? new FollowupAdmissionError("unconfirmed"));
      };
      const abort = () => {
        if (runnersRef.current.get(key) === runner) {
          runnersRef.current.delete(key);
          runner.client.disconnect();
          updateThread(key, previous => ({ ...previous, isStreaming: false, currentStage: "", activeTurnId: null }));
        }
        finish(undefined, new FollowupAdmissionError("unconfirmed"));
      };
      const timeout = window.setTimeout(abort, 15_000);
      runner.admitted = receipt => finish(receipt);
      runner.rejected = error => finish(undefined, error);
      options.signal?.addEventListener("abort", abort, { once: true });
      void sendThroughRunner(key, request, { runner }).then(sent => {
        if (!sent) finish(undefined, new FollowupAdmissionError("unconfirmed"));
      }, () => finish(undefined, new FollowupAdmissionError("unconfirmed")));
    });
  }, [ensureRunner, sendThroughRunner, updateThread]);

  const submitAskUserReply = useCallback(
    async (
      key: string,
      reply:
        | string
        | {
            text?: string;
            answers?: Array<{ questionId: string; text: string }>;
            commandId?: string;
          },
    ): Promise<boolean> => {
      const current = threadsRef.current[key];
      const turnId = current?.activeTurnId;
      if (!current || !turnId) return false;
      // Allow submission either while the turn is still streaming OR while
      // it's paused on an unresolved ask_user card (matches the main chat's
      // ``submitUserReply`` guard).
      const pendingAskUser = current.messages.some((m) =>
        hasPendingAskUser(m.events, turnId),
      );
      if (!current.isStreaming && !pendingAskUser) return false;

      const message: import("@/features/chat/model/protocol").SubmitUserReplyMessage =
        {
          type: "submit_user_reply",
          turn_id: turnId,
        };
      if (typeof reply === "string") {
        message.text = reply;
      } else {
        if (typeof reply.text === "string") message.text = reply.text;
        if (Array.isArray(reply.answers)) message.answers = reply.answers;
      }
      const fingerprint = JSON.stringify(message);
      const previousReply = replyIdsRef.current.get(key);
      const explicitCommandId = typeof reply !== "string" ? reply.commandId : undefined;
      const identity = previousReply?.turnId === turnId && previousReply.payload === fingerprint
        && (!explicitCommandId || previousReply.commandId === explicitCommandId)
        ? previousReply : { turnId, payload: fingerprint,
          commandId: explicitCommandId || randomUuid() };
      message.command_id = identity.commandId;
      replyIdsRef.current.set(key, identity);
      const runner = ensureRunner(key);
      // Flip the thread back into the streaming state so the trace surface
      // shows the spinner while the resumed iteration runs. The runner is
      // already alive (ask_user pauses without disconnecting), so we just
      // forward the reply through it.
      updateThread(key, (prev) => ({
        ...prev,
        isStreaming: true,
        error: null,
      }));
      let accepted = false;
      try {
        accepted = await sendThroughRunner(key, message, { awaitAck: true, runner });
        // A matching ACK is conclusive; an uncertain delivery keeps this ID.
        if (replyIdsRef.current.get(key) === identity) replyIdsRef.current.delete(key);
      } catch {
        // Keep command identity and caller draft for an explicit uncertain retry.
      }
      if (!accepted && runnersRef.current.get(key) === runner) {
        updateThread(key, (prev) => ({ ...prev, isStreaming: false }));
      }
      return accepted;
    },
    [ensureRunner, sendThroughRunner, updateThread],
  );

  const openFollowupTab = useCallback((context: QuizFollowupTabContext) => {
    entryIdsRef.current.set(context.questionKey, context.notebookEntryId);
    const handler = openTabHandlerRef.current;
    if (handler) handler(context);
  }, []);

  const hydrateThread = useCallback(
    (key: string, sessionId: string, messages: HydratedFollowupMessage[], activeTurnId?: string) => {
      // Skip when the thread already holds local state — we never
      // overwrite an active conversation with a stale snapshot. The
      // ``sessionId`` check covers the case where the in-memory thread
      // is empty but we already wired a session id from a prior call.
      const current = threadsRef.current[key];
      if (current && (current.messages.length > 0 || current.isStreaming)) {
        return;
      }
      updateThread(key, (prev) => ({
        ...prev,
        sessionId,
        messages: messages.map((m) => ({
          ...(m.id !== undefined ? { id: m.id } : {}),
          turnId: m.turnId,
          turnStatus: m.turnStatus,
          submissionId: m.submissionId,
          role: m.role,
          content: m.content,
          events: m.events ?? [],
          ...(m.lessonUnits ? { lessonUnits: m.lessonUnits } : {}),
        })),
        ...(activeTurnId ? { isStreaming: true, activeTurnId } : {}),
      }));
      if (activeTurnId) {
        const principal = recoveryPrincipal(), workspaceId = activeWorkspaceId();
        const runner = ensureRunner(key);
        runner.turnId = activeTurnId;
        runner.isCurrentScope = () => recoveryPrincipal() === principal && activeWorkspaceId() === workspaceId;
        void sendThroughRunner(key, { type: "subscribe_turn", turn_id: activeTurnId, after_seq: 0 }, { runner });
      }
    },
    [ensureRunner, sendThroughRunner, updateThread],
  );

  const setOpenTabHandler = useCallback(
    (handler: ((ctx: QuizFollowupTabContext) => void) | null) => {
      openTabHandlerRef.current = handler;
    },
    [],
  );

  const getThread = useCallback((key: string): FollowupThreadState => {
    return threadsRef.current[key] ?? createEmptyThreadState();
  }, []);

  const getAllThreads = useCallback(() => threadsRef.current, []);

  const controller = useMemo<QuizFollowupController>(
    () => ({
      getThread,
      updateThread,
      hydrateThread,
      sendMessage,
      setInputRetentionHandler,
      hasInputRetentionHandler,
      setTutorExplanationObserver,
      getTutorExplanationObserver,
      startRetainedMessage,
      submitAskUserReply,
      openFollowupTab,
      setOpenTabHandler,
      getAllThreads,
    }),
    [
      getThread,
      updateThread,
      hydrateThread,
      sendMessage,
      setInputRetentionHandler,
      hasInputRetentionHandler,
      setTutorExplanationObserver,
      getTutorExplanationObserver,
      startRetainedMessage,
      submitAskUserReply,
      openFollowupTab,
      setOpenTabHandler,
      getAllThreads,
    ],
  );

  return (
    <QuizFollowupCtx.Provider value={controller}>
      <QuizFollowupStateCtx.Provider value={threads}>
        {children}
      </QuizFollowupStateCtx.Provider>
    </QuizFollowupCtx.Provider>
  );
}

export function useQuizFollowupController(): QuizFollowupController {
  const ctx = useContext(QuizFollowupCtx);
  if (!ctx) {
    throw new Error(
      "useQuizFollowupController must be used inside a QuizFollowupProvider",
    );
  }
  return ctx;
}

export function useOptionalQuizFollowupController(): QuizFollowupController | null {
  return useContext(QuizFollowupCtx);
}

/** Returns the live thread snapshot for a question key, re-rendering on
 *  every update. Returns the empty thread when no entry exists yet. */
export function useFollowupThread(questionKey: string): FollowupThreadState {
  const threads = useContext(QuizFollowupStateCtx);
  return threads[questionKey] ?? createEmptyThreadState();
}

/**
 * Load a persisted thread's history into ``questionKey`` once. Every view of
 * a thread (the side-panel tab, the selection answer window) loads through
 * here, so a new turn always continues the stored child session instead of
 * starting another one. No-op when the thread already holds local state.
 * Throws when the history cannot be read.
 */
export async function loadFollowupThread(
  controller: QuizFollowupController,
  questionKey: string,
  followupSessionId: string,
  isCurrent: () => boolean = () => true,
): Promise<void> {
  const principal = recoveryPrincipal(), workspaceId = activeWorkspaceId();
  const current = controller.getThread(questionKey);
  if (current.messages.length > 0 || current.sessionId) return;
  const detail = await getSession(followupSessionId);
  if (!isCurrent() || principal !== recoveryPrincipal() || workspaceId !== activeWorkspaceId()) return;
  if (!detail) throw new Error("Session not found");
  const activeTurnId = detail.active_turns?.find(turn => turn.status === "running" && turn.capability !== "explanation_narration")?.turn_id
    ?? (detail.status === "running" ? detail.active_turn_id : undefined);
  controller.hydrateThread(
    questionKey,
    followupSessionId,
    (detail.messages ?? []).filter(m => !activeTurnId || m.role !== "assistant"
      || m.trace?.turn_id !== activeTurnId && m.metadata?.turn_id !== activeTurnId).map((m) => ({
      id: m.id,
      turnId: sessionMessageTurnId(m),
      turnStatus: typeof m.metadata?.turn_status === "string" ? m.metadata.turn_status : undefined,
      submissionId: typeof m.metadata?.client_submission_id === "string" ? m.metadata.client_submission_id : undefined,
      role: m.role,
      content: m.content || "",
      events: m.events ?? [],
      ...(m.metadata?.lesson_units && typeof m.metadata.lesson_units === "object"
        ? { lessonUnits: m.metadata.lesson_units as LessonUnitsMeta }
        : {}),
    })),
    activeTurnId,
  );
}

/** Returns the full threads record — used by QuizViewer for "any thread
 *  with messages?" lookups across all questions in a quiz. */
export function useAllFollowupThreads(): Record<string, FollowupThreadState> {
  return useContext(QuizFollowupStateCtx);
}
