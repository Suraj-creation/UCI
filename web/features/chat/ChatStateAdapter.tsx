"use client";

import { supportsSubmissionReplacement, type SavedDocument } from "@/lib/session-api";
import { validSavedDocument, validSavedDocuments } from "@/lib/reading-checkpoint-value";
import { pendingDocumentBookmarks, pendingDocumentCheckpoint, saveDocumentCheckpoint } from "@/lib/document-checkpoint";

import { activeWorkspaceId } from "@/lib/workspace-scope";
import {
  clearFailedSubmission,
  moveFailedSubmissions,
  readFailedSubmissions,
  serverContainsFailedSubmission,
  storeFailedSubmission,
  type FailedSubmissionRecord,
} from "@/lib/failed-submissions";
import { randomUuid } from "@/lib/random-uuid";
import { newCommandId } from "@/contracts/parse/turn-command";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useMemo,
  useReducer,
  useRef,
  useState,
} from "react";
import type { ClientCommand } from "@/contracts/generated/turn-protocol";
import {
  RESPONSE_LANGUAGE_EVENT,
  RESPONSE_LANGUAGE_STORAGE_KEY,
  isResponseLanguage,
  readStoredChatResponseTimeout,
  readStoredResponseLanguage,
  resolveResponseLanguage,
  writeStoredActiveSessionId,
} from "@/context/app-shell-storage";
import type {
  StreamEvent,
  ChatMessage,
  LLMSelection,
} from "@/features/chat/model/protocol";
import { decodeTurnCheckpoint, UnifiedTurnClient } from "@/features/chat/transport/UnifiedTurnClient";
import { buildStartTurnInput } from "@/features/chat/controllers/buildStartTurnInput";
import {
  getSession,
  getSessionActivity,
  replaceSubmission,
  getMessageTrace,
  deleteMessage,
  updateBranchSelection,
  updateSessionTitle,
  updateSessionReplyLanguage,
  updateSessionLessonMode,
  type MessageTracePage,
  type SessionActivity,
  type SessionMessage,
  type OrphanedFailedTurn,
} from "@/lib/session-api";
import {
  TraceCache,
  compactTracePreview,
  settleMessageTrace,
  traceSettleAction,
  type MessageTraceMetadata,
} from "@/features/chat/trace/memory";
import {
  appendWithEmphasisRepair,
  normalizeMarkdownForDisplay,
  repairChineseEmphasis,
} from "@/lib/markdown-display";
import { normalizeMessageContent } from "@/lib/message-content";
import type { LessonUnitsMeta } from "@/lib/lesson-units";
import {
  buildVisiblePath,
  persistedBranchSelections,
  selectChildBranch,
  tipMessageId,
} from "@/lib/message-branches";
import { nextOptimisticId, resolvePersistedMessage } from "@/lib/optimistic-id";
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from "@/lib/recovery-principal";
import {
  SUBMIT_CONNECT_RETRY_INTERVAL_MS,
  SUBMIT_CONNECT_RETRY_LIMIT,
} from "@/lib/send-retry";
import { reconcileTurnIds } from "@/lib/turn-reconcile";
import { decideFailedTurnReplay, isFailedTurnVisible } from "@/lib/chat-resend";
import {
  isRetractionMarker,
  recomputeAnswerContent,
  shouldAppendEventContent,
} from "@/lib/stream";
import { hasPendingAskUserInMessages, hasPendingUserCard, pendingAskUserKeyInMessages } from "@/lib/ask-user-state";
import { notify } from "@/lib/notifications";
import { forwardReaderAction, type ReaderActionPayload } from "@/lib/reading-reader-action";
import {
  normalizeReadingMaterialId,
  normalizeReadingMaterialRevision,
  readingTurnFields,
  type ChatDocumentContext,
} from "@/lib/reading-turn-state";
import {
  decideIdleTurnRecovery,
  resolveLoadedRunStatus,
} from "@/lib/chat-idle-recovery";
import i18n from "i18next";
import {
  normalizeBookReferences,
  type BookReferencePayload,
} from "@/lib/book-references";
import {
  normalizeWorkspaceMode,
  type WorkspaceMode,
} from "@/lib/workspace-mode";
import {
  normalizeReadingReferences,
  type ReadingReferencePayload,
} from "@/lib/reading-references";

type SessionRuntimeStatus =
  "idle" | "running" | "waiting_input" | "completed" | "failed" | "cancelled" | "rejected" | "unknown";

interface OutgoingAttachment {
  type: string;
  url?: string;
  base64?: string;
  filename?: string;
  mime_type?: string;
  /** Storage id; minted at send when absent (the wire accepts it). */
  id?: string;
}

interface NotebookReferencePayload {
  notebook_id: string;
  record_ids: string[];
}

type HistoryReferencePayload = string[];

type QuestionNotebookReferencePayload = number[];

type MemoryReferencePayload = Array<"summary" | "profile">;

export interface CompanionTarget {
  principal: string;
  rawWorkspace: string;
  workspace: string;
  sessionKey: string;
  sessionId: string | null;
}

export interface CompanionBinding extends CompanionTarget {
  originalKey: string;
  submissionId: string;
  turnId: string | null;
  userMessageId: number | null;
  assistantMessageId: number | null;
  phase: "queued" | "running" | "completed" | "failed" | "cancelled" | "unknown";
}

export interface CompanionStart {
  target: CompanionTarget;
  submissionId: string;
  text: string;
  selection: LLMSelection;
  current: () => boolean;
}

export type StartDisposition = "blocked" | "locally_queued" | "not_sent" | "unknown";
export type CancelDisposition = "unavailable" | "acknowledged" | "refused" | "unknown";

interface SessionRunner {
  key: string;
  client: UnifiedTurnClient;
  finished?: { turnId?: string };
  recoveryTurnId?: string;
  scope?: Pick<CompanionTarget, "principal" | "rawWorkspace" | "workspace">;
  companion?: {
    binding: CompanionBinding;
    writtenGeneration: number | null;
  };
  replyCommand?: { fingerprint: string; commandId: string };
}

function matchesCompanionEvent(binding: CompanionBinding, event: StreamEvent): boolean {
  const sessionId = event.session_id;
  const turnId = event.turn_id;
  if ((binding.sessionId && sessionId && binding.sessionId !== sessionId) ||
      (binding.turnId && turnId && binding.turnId !== turnId)) return false;
  if (event.type === "session") {
    const meta = event.metadata;
    return Boolean((sessionId || meta?.session_id) && (turnId || meta?.turn_id) &&
      (!meta?.session_id || !sessionId || meta.session_id === sessionId) &&
      (!meta?.turn_id || !turnId || meta.turn_id === turnId));
  }
  return Boolean(event.type === "error" && event.metadata?.turn_terminal) ||
    Boolean(binding.turnId && turnId === binding.turnId && sessionId === binding.sessionId);
}

function rowContainsTurn(row: MessageItem, turnId: string) {
  return row.trace?.turn_id === turnId || row.events?.some(event => event.turn_id === turnId);
}

function streamAssistantIndex(session: SessionEntry) {
  const turnId = session.recoveryTurnId;
  if (!turnId) return session.messages.length - 1;
  return session.messages.findLastIndex(row => row.role === "assistant" && rowContainsTurn(row, turnId));
}

/** A replay can reach this tab before its native user row. Keep the reply
 * visible after the selected history without manufacturing a parent row or
 * passing that display position to native message actions. */
export function buildChatVisiblePath<T extends Pick<MessageItem, "id" | "parentMessageId" | "recoveryDisplayAfter">>(
  messages: T[], branches?: Record<string, number>,
) {
  if (!messages.some(row => row.recoveryDisplayAfter !== undefined)) return buildVisiblePath(messages, branches);
  const originals = new Map<T, T>();
  const display = messages.map(row => {
    if (row.recoveryDisplayAfter === undefined) return row;
    const placed = { ...row, parentMessageId: row.recoveryDisplayAfter };
    originals.set(placed, row);
    return placed;
  });
  const path = buildVisiblePath(display, branches);
  return { ...path, messages: path.messages.map(row => originals.get(row) ?? row) };
}

function hasNewerSelectedTurn(messages: MessageItem[], branches: SessionEntry["selectedBranches"], bound: CompanionBinding) {
  if (!bound.assistantMessageId || !bound.turnId) return false;
  const path = buildVisiblePath(messages, branches).messages;
  const index = path.findIndex(row => row.role === "assistant" && row.id === bound.assistantMessageId);
  if (index < 0) return false;
  for (let i = index + 1; i < path.length; i++) {
    const row = path[i];
    const parent = path[i - 1];
    if (!row.id || row.id < 0 || row.parentMessageId !== parent.id) return false;
    if (row.role !== "assistant" || parent.role !== "user") continue;
    const turn = row.trace?.turn_id ?? row.events?.find(event => event.turn_id)?.turn_id;
    if (turn && turn !== bound.turnId && parent.failedSubmissionId !== bound.submissionId) return true;
  }
  return false;
}

function matchesScope(a: SessionRunner["scope"], b: CompanionTarget) {
  return a?.principal === b.principal && a.rawWorkspace === b.rawWorkspace &&
    a.workspace === b.workspace;
}

function matchesDestination(target: CompanionTarget, session?: SessionEntry) {
  const path = window.location.pathname.match(/^\/chat\/([^/]+)\/?$/);
  return session?.key === target.sessionKey && session.sessionId === target.sessionId &&
    recoveryPrincipal() === target.principal && activeWorkspaceId() === target.rawWorkspace &&
    ((session.workspaceId ?? "") === target.workspace ||
      (target.workspace === "" && session.workspaceId === target.rawWorkspace)) &&
    (!path || (target.sessionId !== null && path[1] === encodeURIComponent(target.sessionId)));
}

export interface SendMessageOptions {
  /** Consume the unchanged ordinary editor under its selected-key slot. Local only. */
  onAdmission?: (submissionId: string) => boolean;
  displayUserMessage?: boolean;
  persistUserMessage?: boolean;
  requestSnapshotOverride?: MessageRequestSnapshot;
  /** Internal resend identity: reuse the original server correlation token. */
  retrySubmissionId?: string;
  replacesSubmissionId?: string;
  replacementRootSubmissionId?: string;
  replacedMessageId?: number;
  bookReferences?: BookReferencePayload[];
  readingReferences?: ReadingReferencePayload[];
  /** Edit-branching: when set, the new user message is inserted as a
   *  sibling under this parent rather than appended to the session tail.
   *  ``null`` means "explicitly attach to the session root". */
  parentMessageId?: number | null;
  /** Which mastery question this message is answering. Set when the message
   *  came from a question card, so the backend can commit the answer to the
   *  engine before the tutor's first token instead of pairing a bare "C"
   *  with a question from scrollback. */
  masteryAnswer?: { question_id: string; text: string } | null;
  /** Which mastery question this message drops. Set when the learner used the
   *  card's skip control, so the engine is clear of it before the tutor's
   *  first ``mastery_status`` — otherwise the next ``mastery_quiz`` simply
   *  re-presents the question they just declined. */
  masterySkip?: { question_id: string } | null;
  /** Run this one turn in another mode (a reading "Quiz me" asks the quiz
   *  engine) without switching the conversation's own mode. Recorded in the
   *  turn's snapshot, so a regenerate runs in it again. */
  capability?: string;
  /** Continue a lesson stretch (see StartTurnInput.lessonContinue). */
  lessonContinue?: { stretchMessageId: number | string };
  /** Start a step-by-step lesson from this message (see StartTurnInput.lessonStart). */
  lessonStart?: boolean;
  learningMode?: "quiet" | "interactive";
  explanationIntent?: import("@/contracts/generated/turn-protocol").StartTurnCommand["explanation_intent"];
  documentContext?: ChatDocumentContext;
}

/** Per-conversation narrowing of the workspace's skill and MCP selections.
 *  Both lists are intersected with what the workspace allows, never added to
 *  it, so a conversation can only ever reach less than its workspace. */
export interface ResourceSelection {
  skills: string[];
  mcp: string[];
}

export function emptyResourceSelection(): ResourceSelection {
  return { skills: [], mcp: [] };
}

export interface ChatState {
  /** Actual draft promotion observed by this provider, scoped to its native submission. */
  promotedDraft?: { key: string; submissionId: string };
  /** Local identity, available before the backend assigns a session ID. */
  sessionKey: string;
  sessionId: string | null;
  sessionTitle: string;
  /** The current account or workspace can no longer read this session. */
  sessionUnavailable?: boolean;
  enabledTools: string[];
  activeCapability: string | null;
  /** Stable product surface; per-turn capability selection is orthogonal. */
  workspaceMode: WorkspaceMode | null;
  knowledgeBases: string[];
  llmSelection: LLMSelection | null;
  /** Persistent mastery state associated with this conversation. */
  masteryPathId: string | null;
  /** What this mastery conversation is for — "outline" | "study" | "review".
   *  Durable like the path id and decided when the conversation is opened: it
   *  picks the tutor's prompt block and narrows its tool surface, so a session
   *  that changed it mid-way would hand itself tools its kind withholds. */
  masterySessionMode: string | null;
  /** Study course this conversation belongs to; "" = unclassified.
   *  Read by the composer's course pill and sent with every turn, so Course
   *  Study senses the same course the learner can see it is bound to. */
  workspaceId: string | null;
  courseId: string;
  /** Session-level persona preference; "" = Default (no persona). Applies
   *  to every following message until changed (persisted on the session). */
  personaSelection: string;
  /** Skills and MCP servers this conversation narrowed itself to. Empty means
   *  inherit — everything the workspace allows — which is what a conversation
   *  that never opened the pickers keeps sending. */
  resourceSelection: ResourceSelection;
  messages: MessageItem[];
  isStreaming: boolean;
  currentStage: string;
  language: string;
  /** Explicit conversation choice; null follows the account reply language. */
  replyLanguageOverride: string | null;
  /** Per-conversation lesson opt-in (`preferences.lesson_mode`). */
  lessonMode?: boolean;
  learningExperience?: unknown;
  savedDocument?: SavedDocument | null;
  savedDocuments?: Record<string, SavedDocument>;
  hasDocumentSources?: boolean;
  /** Edit-branching: keyed by stringified parent_message_id (or "null"
   *  for the root). Empty means "default to latest sibling everywhere". */
  selectedBranches: Record<string, number>;
  /** True when the last turn ended in a failure (not a user cancel) and
   *  the session is no longer streaming. Drives the Resend affordance. */
  lastTurnFailed: boolean;
  /** True when the tail of the transcript is a user row the server never
   *  accepted (#1594). Drives the composer-adjacent error banner; the
   *  error must not render as an assistant reply. */
  submissionFailed: boolean;
  /** The text was recovered without its attachments or other request context. */
  submissionNeedsReview: boolean;
  /** No browser storage accepted even the text. Copy before leaving this tab. */
  submissionNotSaved: boolean;
}

export interface SessionConfiguration {
  capability?: string | null;
  workspaceMode?: WorkspaceMode | null;
  knowledgeBases?: string[];
  masteryPathId?: string | null;
  masterySessionMode?: string | null;
  workspaceId?: string | null;
  courseId?: string;
  enabledTools?: string[];
}

interface SessionStatusSnapshot {
  sessionId: string;
  status: Exclude<SessionRuntimeStatus, "unknown">;
  activeTurnId: string | null;
  updatedAt: number;
}

export interface MessageAttachment {
  type: string;
  filename?: string;
  base64?: string;
  url?: string;
  mime_type?: string;
  /** Stable per-attachment id; matches the URL segment served by /files/attachments. */
  id?: string;
  /** Plain-text rendering of office docs, populated by the backend extractor.
   *  Used by the preview drawer to show "what the LLM saw" for binary docs. */
  extracted_text?: string;
  /** Set on files the assistant produced this turn (exec
   *  artifacts) rather than files the user uploaded. Rendered as openable
   *  cards under the assistant message. */
  generated?: boolean;
  /** Byte size of the generated file, for the card's subtitle. */
  size_bytes?: number;
  /** Unified content-workspace presentation metadata. Physical paths are
   * deliberately never sent to the browser. */
  origin?: "workspace";
  workspace_id?: string;
  workspace_item_id?: string;
  relative_path?: string;
  sha256?: string;
  title?: string;
  caption?: string;
}

export interface MessageRequestSnapshot {
  /** Durable edit intent; replay the exact reserved wire request after a lost acknowledgement. */
  replacesSubmissionId?: string;
  replacementRootSubmissionId?: string;
  replacementRequest?: Record<string, unknown>;
  resourceSelection?: ResourceSelection;
  content: string;
  capability?: string | null;
  workspaceMode?: WorkspaceMode | null;
  workspaceId?: string | null;
  courseId?: string | null;
  replyLanguageOverride?: string | null;
  enabledTools: string[];
  knowledgeBases: string[];
  language: string;
  attachments?: MessageAttachment[];
  config?: Record<string, unknown>;
  notebookReferences?: NotebookReferencePayload[];
  historyReferences?: HistoryReferencePayload;
  questionNotebookReferences?: QuestionNotebookReferencePayload;
  bookReferences?: BookReferencePayload[];
  readingReferences?: ReadingReferencePayload[];
  masteryPathId?: string;
  masterySessionMode?: string;
  masteryAnswer?: { question_id: string; text: string };
  masterySkip?: { question_id: string };
  timedMediaId?: string;
  persona?: string;
  memoryReferences?: MemoryReferencePayload;
  llmSelection?: LLMSelection | null;
  /** Stable identity of the material open for this turn. */
  readingMaterialId?: string;
  /** Immutable content revision open when the turn was submitted. */
  readingMaterialRevision?: number;
  /** The passage the question was asked about, and the unit it came from. */
  readingSelection?: ReadingSelectionSnapshot;
  /** Complete wire context captured at first send for deterministic retry. */
  readingTurnFields?: ReturnType<typeof readingTurnFields>;
  watchingTurnFields?: { timed_media_id?: string; timed_media_viewport?: { time_seconds: number } };
  /** `capability` ran for this turn only (see SendMessageOptions.capability). */
  capabilityOnce?: boolean;
  /** A Continue turn: replays send the same stretch id. */
  lessonContinue?: { stretchMessageId: number | string };
  /** A lesson-start turn: retries and regenerates keep the intent. */
  lessonStart?: boolean;
  learningMode?: "quiet" | "interactive";
  explanationIntent?: import("@/contracts/generated/turn-protocol").StartTurnCommand["explanation_intent"];
}

export interface ReadingSelectionSnapshot {
  quote: string;
  locator: number;
}

export interface LessonStretchMeta {
  stretch: boolean;
  next: string | null;
}

export interface MessageItem {
  suppressAutoplay?: true;
  recoveryDisplayAfter?: number | null;
  turnStatus?: string;
  turnId?: string;
  id?: number;
  role: "user" | "assistant" | "system";
  content: string;
  /** Original model text accumulated during a live stream. Kept separate from
   * `content`, which may be Markdown-normalized for display. */
  rawContent?: string;
  /** Server-written instructional units (`metadata.lesson_units`); spans index `rawContent`. */
  lessonUnits?: LessonUnitsMeta;
  /** Stored `metadata.lesson_figures`, unvalidated: `LessonUnits` checks it before drawing. */
  lessonFigures?: unknown;
  /** `metadata.lesson`: this reply ends a stretch, and what comes next. */
  lesson?: LessonStretchMeta;
  /** A Continue user row (`metadata.lesson_summary` present, even when null):
   *  rendered as a divider, not a bubble. */
  lessonContinue?: boolean;
  capability?: string;
  events?: StreamEvent[];
  attachments?: MessageAttachment[];
  requestSnapshot?: MessageRequestSnapshot;
  trace?: MessageTraceMetadata;
  /** Edit-branching: id of the message this row continues. */
  parentMessageId?: number | null;
  /** This submission never reached the server (#1594). Rendered with an
   *  "unsent" marker; its requestSnapshot drives the retry. */
  failedSubmission?: boolean;
  failedSubmissionNeedsReview?: boolean;
  failedSubmissionNotSaved?: boolean;
  failedSubmissionId?: string;
  /** A backend failure with a saved user row and no assistant reply (#1570). */
  orphanedFailedTurn?: OrphanedFailedTurn;
}

interface SessionEntry extends Omit<ChatState, "sessionKey"> {
  companionBinding?: CompanionBinding;
  recoveryTurnId?: string;
  serverActivity?: SessionActivity;
  storedBranches?: Record<string, number>;
  branchViewRestored?: boolean;
  key: string;
  savedDocumentChangeCount?: number;
  status: SessionRuntimeStatus;
  /** Runtime status underneath locally restored unsent messages. */
  submissionBaseStatus: SessionRuntimeStatus;
  activeTurnId: string | null;
  lastSeq: number;
  updatedAt: number;
  /** Edit-branching: maps a parent_message_id (stringified, or "null" for
   *  the session root) to the chosen child id at that branch point. */
  selectedBranches: Record<string, number>;
}

interface ProviderState {
  selectedKey: string | null;
  sessions: Record<string, SessionEntry>;
  sidebarRefreshToken: number;
}

/** A session as the server describes it. ``LOAD_SESSION`` applies it and
 *  selects the session; ``REVALIDATE_SESSION`` applies it in the background
 *  to a session the user is already reading. */
interface SessionSnapshot {
  key: string;
  sessionId: string;
  serverActivity: SessionActivity;
  preserveBranchView?: boolean;
  recoveryTurnId?: string;
  title?: string;
  messages: MessageItem[];
  activeTurnId?: string | null;
  status?: SessionRuntimeStatus;
  serverStatus?: SessionRuntimeStatus;
  tools?: string[];
  capability?: string | null;
  workspaceMode?: WorkspaceMode | null;
  knowledgeBases?: string[];
  llmSelection?: LLMSelection | null;
  masteryPathId?: string | null;
  masterySessionMode?: string | null;
  workspaceId?: string | null;
  courseId?: string;
  personaSelection?: string;
  resourceSelection?: ResourceSelection;
  language?: string;
  replyLanguageOverride?: string | null;
  lessonMode?: boolean;
  learningExperience?: unknown;
  savedDocument?: SavedDocument | null;
  savedDocuments?: Record<string, SavedDocument>;
  hasDocumentSources?: boolean;
  savedDocumentChangeCount?: number;
  selectedBranches?: Record<string, number>;
}

type Action =
  | { type: "RESET_ACCOUNT" }
  | { type: "SESSION_UNAVAILABLE"; key: string }
  | { type: "SET_TOOLS"; tools: string[] }
  | { type: "SET_CAPABILITY"; cap: string | null }
  | { type: "SET_KB"; kbs: string[] }
  | { type: "SET_LLM_SELECTION"; selection: LLMSelection | null }
  // ``key`` targets a specific conversation — a backend push belongs to the
  // session that produced it, which may no longer be the selected one. The
  // composer omits it and means "the one on screen".
  | { type: "SET_MASTERY_PATH_ID"; masteryPathId: string | null; key?: string }
  | { type: "SET_MASTERY_SESSION_MODE"; mode: string | null; key?: string }
  | { type: "SET_COURSE_ID"; courseId: string }
  | { type: "SET_PERSONA_SELECTION"; persona: string }
  | { type: "SET_RESOURCE_SELECTION"; selection: ResourceSelection }
  | { type: "SET_LANGUAGE"; lang: string }
  | { type: "SET_REPLY_LANGUAGE_OVERRIDE"; key: string; language: string | null }
  | { type: "SET_SAVED_DOCUMENT"; key: string; value: SavedDocument | null }
  | { type: "SET_LESSON_MODE"; key: string; enabled: boolean }
  | {
      type: "ADD_USER_MSG";
      key: string;
      content: string;
      capability?: string | null;
      attachments?: MessageAttachment[];
      requestSnapshot?: MessageRequestSnapshot;
      parentMessageId?: number | null;
      failedSubmissionId?: string;
    }
  | { type: "SET_SUBMISSION_PERSISTENCE"; key: string; submissionId: string; saved: boolean }
  | { type: "POP_LAST_ASSISTANT"; key: string }
  | { type: "RESTORE_ASSISTANT"; key: string; message: MessageItem }
  | { type: "STREAM_START"; key: string; startedAt: number; companion?: CompanionBinding }
  | { type: "UPDATE_COMPANION"; key: string; binding: CompanionBinding }
  | { type: "STREAM_TOUCH"; key: string }
  | { type: "STREAM_EVENT"; key: string; event: StreamEvent }
  | {
      type: "STREAM_END";
      key: string;
      status?: SessionRuntimeStatus;
      /** Explicit DONE proof; ordinary runtime status may have a legacy fallback. */
      terminalStatus?: "completed" | "failed" | "cancelled" | "rejected";
      errorMessage?: string;
      turnId?: string | null;
      /** The turn never left this tab: the WebSocket could not connect, so
       *  the server never saw the user's message (#1594). */
      submissionFailed?: boolean;
    }
  | {
      type: "BIND_SERVER_SESSION";
      submissionId?: string;
      key: string;
      sessionId: string;
      turnId?: string | null;
    }
  | ({ type: "LOAD_SESSION" } & SessionSnapshot)
  | ({ type: "REVALIDATE_SESSION" } & SessionSnapshot)
  | { type: "SELECT_SESSION"; key: string }
  | { type: "RESTORE_BRANCH_VIEW"; key: string; branches: Record<string, number> }
  | { type: "SET_SESSION_TITLE"; key: string; title: string }
  | {
      type: "RECONCILE_TURN";
      key: string;
      turnId?: string | null;
      userMessageId?: number | null;
      assistantMessageId?: number | null;
      lessonUnits?: LessonUnitsMeta | null;
      lessonFigures?: unknown;
      lesson?: LessonStretchMeta | null;
    }
  | {
      type: "SET_MESSAGE_TRACE";
      key: string;
      messageId: number;
      events: StreamEvent[];
      trace: MessageTraceMetadata;
    }
  | {
      type: "SETTLE_MESSAGE_TRACE";
      key: string;
      messageId: number;
      turnId: string | null;
    }
  | { type: "DELETE_TURN"; key: string; messageId: number }
  | { type: "DISCARD_FAILED_SUBMISSION"; key: string; messageId: number; submissionId: string }
  | {
      type: "NEW_SESSION";
      key: string;
      configuration?: SessionConfiguration;
    }
  | {
      type: "CONFIGURE_SESSION";
      key?: string;
      configuration: SessionConfiguration;
    }
  | { type: "ENSURE_DRAFT_SESSION"; key: string; failedRecords?: FailedSubmissionRecord[] }
  | {
      type: "SET_SELECTED_BRANCH";
      key: string;
      parentKey: string;
      childId: number;
      storedBranches?: Record<string, number>;
    }
  | {
      type: "REPLACE_SELECTED_BRANCHES";
      key: string;
      selectedBranches: Record<string, number>;
    }
  | { type: "BUMP_SIDEBAR_REFRESH" };

function createSessionEntry(
  key: string,
  sessionId: string | null = null,
): SessionEntry {
  return {
    key,
    sessionId,
    sessionTitle: "",
    enabledTools: [],
    activeCapability: null,
    workspaceMode: null,
    knowledgeBases: [],
    llmSelection: null,
    masteryPathId: null,
    masterySessionMode: null,
    workspaceId: activeWorkspaceId() || null,
    courseId: "",
    personaSelection: "",
    resourceSelection: emptyResourceSelection(),
    messages: [],
    isStreaming: false,
    currentStage: "",
    language:
      typeof window === "undefined" ? "en" : readStoredResponseLanguage(),
    replyLanguageOverride: null,
    status: "idle",
    submissionBaseStatus: "idle",
    activeTurnId: null,
    lastSeq: 0,
    updatedAt: Date.now(),
    selectedBranches: {},
    lastTurnFailed: false,
    submissionFailed: false,
    submissionNeedsReview: false,
    submissionNotSaved: false,
  };
}

function draftFailedSubmissionKey(): string {
  return `draft:${activeWorkspaceId() || "general"}`;
}

function restoredFailedMessage(
  record: FailedSubmissionRecord,
  parentMessageId: number | null,
): MessageItem {
  const stored = record.requestSnapshot;
  const base: Record<string, unknown> =
    typeof stored === "object" && stored !== null
      ? (stored as Record<string, unknown>)
      : {};
  const snapshot = {
    ...base,
    content: record.content,
    enabledTools: Array.isArray(base.enabledTools) ? base.enabledTools : [],
    knowledgeBases: Array.isArray(base.knowledgeBases) ? base.knowledgeBases : [],
    language: typeof base.language === "string" ? base.language : "en",
  } as MessageRequestSnapshot;
  return {
    id: nextOptimisticId(),
    role: "user",
    content: record.content,
    capability: record.capability,
    parentMessageId,
    ...(snapshot.attachments?.length ? { attachments: snapshot.attachments } : {}),
    requestSnapshot: snapshot,
    failedSubmission: true,
    failedSubmissionNeedsReview: record.retryRequiresReview,
    failedSubmissionId: record.submissionId,
  };
}

function ensureSelectedSession(state: ProviderState): SessionEntry {
  if (state.selectedKey && state.sessions[state.selectedKey]) {
    return state.sessions[state.selectedKey];
  }
  return createSessionEntry("draft");
}

function updateSelectedSession(
  state: ProviderState,
  updater: (session: SessionEntry) => SessionEntry,
): ProviderState {
  const current = ensureSelectedSession(state);
  const key = state.selectedKey || current.key;
  const nextSession = updater(current);
  return {
    ...state,
    selectedKey: key,
    sessions: {
      ...state.sessions,
      [key]: nextSession,
    },
  };
}

function applySessionConfiguration(
  session: SessionEntry,
  configuration?: SessionConfiguration,
): SessionEntry {
  if (!configuration) return session;
  return {
    ...session,
    activeCapability:
      configuration.capability !== undefined
        ? configuration.capability
        : session.activeCapability,
    workspaceMode:
      configuration.workspaceMode !== undefined
        ? configuration.workspaceMode
        : session.workspaceMode,
    knowledgeBases:
      configuration.knowledgeBases !== undefined
        ? [...configuration.knowledgeBases]
        : session.knowledgeBases,
    masteryPathId:
      configuration.masteryPathId !== undefined
        ? configuration.masteryPathId
        : session.masteryPathId,
    masterySessionMode:
      configuration.masterySessionMode !== undefined
        ? configuration.masterySessionMode
        : session.masterySessionMode,
    workspaceId: configuration.workspaceId !== undefined ? configuration.workspaceId : session.workspaceId,
    courseId:
      configuration.courseId !== undefined
        ? configuration.courseId
        : session.courseId,
    enabledTools:
      configuration.enabledTools !== undefined
        ? [...configuration.enabledTools]
        : session.enabledTools,
    updatedAt: Date.now(),
  };
}

/** Add an empty session under ``key`` and make it the selected one. */
function selectFreshDraft(
  state: ProviderState,
  key: string,
  configuration?: SessionConfiguration,
): ProviderState {
  const MAX_CACHED_SESSIONS = 20;
  const nextSessions = {
    ...state.sessions,
    [key]: applySessionConfiguration(createSessionEntry(key), configuration),
  };
  const keys = Object.keys(nextSessions);
  if (keys.length > MAX_CACHED_SESSIONS) {
    const evictable = keys
      .filter((k) => k !== key && nextSessions[k].status !== "running")
      .sort((a, b) => nextSessions[a].updatedAt - nextSessions[b].updatedAt);
    const toRemove = evictable.slice(0, keys.length - MAX_CACHED_SESSIONS);
    for (const k of toRemove) delete nextSessions[k];
  }
  return { ...state, selectedKey: key, sessions: nextSessions };
}

function isSameTurnEvent(a: StreamEvent, b: StreamEvent): boolean {
  const aSeq = Number(a.seq || 0);
  const bSeq = Number(b.seq || 0);
  if (aSeq <= 0 || bSeq <= 0 || aSeq !== bSeq) return false;
  const aTurn = a.turn_id || "";
  const bTurn = b.turn_id || "";
  return Boolean(aTurn && bTurn && aTurn === bTurn);
}

function traceCursor(trace?: MessageTraceMetadata): number {
  const seq = trace?.last_seq;
  return typeof seq === "number" && Number.isSafeInteger(seq) && seq > 0 ? seq : 0;
}

/** Reconcile the one assistant owned by the live recovery socket. The native
 * row supplies identity independently of which side supplies the answer. */
function mergeRecoveryHistory(messages: MessageItem[], session: SessionEntry, turnId: string): number {
  const sameOwner = session.recoveryTurnId === turnId;
  const local = sameOwner ? session.messages[streamAssistantIndex(session)] : undefined;
  const index = messages.findIndex(row => row.role === "assistant" && (
    rowContainsTurn(row, turnId) || ((local?.id ?? 0) > 0 && row.id === local?.id &&
      !row.trace?.turn_id && !row.events?.some(event => event.turn_id))
  ));
  const saved = messages[index];
  const savedSeq = traceCursor(saved?.trace);
  const localSeq = sameOwner ? session.lastSeq : 0;
  const represented = Math.max(localSeq, savedSeq);
  if (!local) return represented;
  if (!saved) {
    const parentPresent = messages.some(row => row.id === local.parentMessageId);
    messages.push(parentPresent ? { ...local, recoveryDisplayAfter: undefined } : {
      ...local, recoveryDisplayAfter: tipMessageId(buildChatVisiblePath(messages, session.selectedBranches).messages),
    });
    return represented;
  }
  const noLocalAnswer = !local.content && !traceCursor(local.trace) &&
    !local.events?.some(event => shouldAppendEventContent(event) || isRetractionMarker(event));
  const projection = (savedSeq > 0 && savedSeq >= localSeq) || noLocalAnswer ? saved : local;
  // History is a compact preview. Keep the events the socket already
  // delivered, and add native preview entries inside the proven prefix.
  const events = local.events ?? [];
  const known = new Set(events.filter(event => event.turn_id === turnId).map(event => event.seq));
  const missing = (saved.events ?? []).filter(event => event.turn_id === turnId &&
    event.seq && event.seq <= represented && !known.has(event.seq));
  const parentMessageId = saved.parentMessageId ?? local.parentMessageId;
  messages[index] = {
    ...saved,
    content: projection.content, rawContent: projection.rawContent,
    trace: { ...local.trace, ...saved.trace, ...projection.trace, turn_id: turnId },
    events: missing.length ? [...events, ...missing].sort((a, b) => (a.seq ?? 0) - (b.seq ?? 0)) : events,
    parentMessageId,
    ...(parentMessageId != null && !messages.some(row => row.id === parentMessageId) ? {
      recoveryDisplayAfter: tipMessageId(buildChatVisiblePath(messages.filter(row => row !== saved), session.selectedBranches).messages),
    } : {}),
  };
  return represented;
}

function reducer(state: ProviderState, action: Action): ProviderState {
  if (action.type === "RESET_ACCOUNT") return initialState;
  switch (action.type) {
    case "SET_TOOLS":
      return updateSelectedSession(state, (session) => ({
        ...session,
        enabledTools: action.tools,
      }));
    case "SET_CAPABILITY":
      return updateSelectedSession(state, (session) => ({
        ...session,
        activeCapability: action.cap,
      }));
    case "SET_KB":
      return updateSelectedSession(state, (session) => ({
        ...session,
        knowledgeBases: action.kbs,
      }));
    case "SET_LLM_SELECTION":
      return updateSelectedSession(state, (session) => ({
        ...session,
        llmSelection: action.selection,
      }));
    case "SET_MASTERY_SESSION_MODE": {
      // ``key`` targets the conversation that produced the change: a backend
      // push belongs to the session it came from, which may no longer be the
      // one on screen. The mode buttons omit it and mean "the one I am in".
      if (!action.key) {
        return updateSelectedSession(state, (session) => ({
          ...session,
          masterySessionMode: action.mode,
        }));
      }
      const target = state.sessions[action.key];
      if (!target) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: { ...target, masterySessionMode: action.mode },
        },
      };
    }
    case "SET_MASTERY_PATH_ID": {
      if (!action.key) {
        return updateSelectedSession(state, (session) => ({
          ...session,
          masteryPathId: action.masteryPathId,
        }));
      }
      const target = state.sessions[action.key];
      if (!target) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: { ...target, masteryPathId: action.masteryPathId },
        },
      };
    }
    case "SET_COURSE_ID":
      return updateSelectedSession(state, (session) => ({
        ...session,
        courseId: action.courseId,
      }));
    case "SET_PERSONA_SELECTION":
      return updateSelectedSession(state, (session) => ({
        ...session,
        personaSelection: action.persona,
      }));
    case "SET_RESOURCE_SELECTION":
      return updateSelectedSession(state, (session) => ({
        ...session,
        resourceSelection: action.selection,
      }));
    case "SET_LANGUAGE":
      return updateSelectedSession(state, (session) => ({
        ...session,
        language: session.replyLanguageOverride ?? action.lang,
      }));
    case "SET_REPLY_LANGUAGE_OVERRIDE": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            replyLanguageOverride: action.language,
            language: action.language ?? readStoredResponseLanguage(),
          },
        },
      };
    }
    case "SET_SAVED_DOCUMENT": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: { ...state.sessions, [action.key]: {
          ...session,
          savedDocument: action.value,
          savedDocuments: action.value
            ? { ...session.savedDocuments, [action.value.material_id]: action.value }
            : session.savedDocuments,
          savedDocumentChangeCount: (session.savedDocumentChangeCount ?? 0) + 1,
        } },
      };
    }
    case "SET_LESSON_MODE": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: { ...session, lessonMode: action.enabled },
        },
      };
    }
    case "ADD_USER_MSG": {
      const session =
        state.sessions[action.key] ?? createSessionEntry(action.key);
      const userId = nextOptimisticId();
      const parentId =
        action.parentMessageId === undefined ? null : action.parentMessageId;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            submissionBaseStatus: session.messages.some(message => message.failedSubmission)
              ? session.submissionBaseStatus
              : session.status,
            messages: [
              ...session.messages,
              {
                id: userId,
                role: "user",
                content: action.content,
                capability: action.capability || "",
                parentMessageId: parentId,
                ...(action.attachments?.length
                  ? { attachments: action.attachments }
                  : {}),
                ...(action.requestSnapshot
                  ? { requestSnapshot: action.requestSnapshot }
                  : {}),
                ...(action.requestSnapshot?.lessonContinue
                  ? { lessonContinue: true }
                  : {}),
                ...(action.failedSubmissionId
                  ? { failedSubmissionId: action.failedSubmissionId }
                  : {}),
              },
            ],
            selectedBranches: selectChildBranch(
              session.selectedBranches,
              parentId,
              userId,
            ),
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "SET_SUBMISSION_PERSISTENCE": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            messages: session.messages.map((message) =>
              message.failedSubmissionId === action.submissionId
                ? { ...message, failedSubmissionNotSaved: !action.saved }
                : message),
          },
        },
      };
    }
    case "DISCARD_FAILED_SUBMISSION": {
      const session = state.sessions[action.key];
      if (!session || session.isStreaming) return state;
      const target = session.messages.find(message =>
        message.id === action.messageId && message.role === "user" &&
        message.failedSubmission && message.failedSubmissionId === action.submissionId && action.messageId < 0);
      if (!target) return state;
      // Pending rows form a chain after server history. Removing an earlier
      // one must leave later recoverable submissions on the visible branch.
      const messages = session.messages
        .filter(message => message !== target)
        .map(message => message.parentMessageId === target.id
          ? { ...message, parentMessageId: target.parentMessageId ?? null }
          : message);
      const selectedBranches = { ...session.selectedBranches };
      const parentKey = String(target.parentMessageId ?? "null");
      if (selectedBranches[parentKey] === target.id) {
        const child = selectedBranches[String(target.id)];
        if (child !== undefined) selectedBranches[parentKey] = child;
        else delete selectedBranches[parentKey];
      }
      delete selectedBranches[String(target.id)];
      for (const [key, id] of Object.entries(selectedBranches)) {
        if (id === target.id) delete selectedBranches[key];
      }
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session, messages, selectedBranches,
            status: messages.some(message => message.failedSubmission)
              ? session.status : session.submissionBaseStatus,
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "POP_LAST_ASSISTANT": {
      const session = state.sessions[action.key];
      if (!session || session.messages.length === 0) return state;
      const last = session.messages[session.messages.length - 1];
      if (last.role !== "assistant") return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            messages: session.messages.slice(0, -1),
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "RESTORE_ASSISTANT": {
      // Revert an optimistic POP_LAST_ASSISTANT when the server rejects a
      // regenerate request (e.g. ``regenerate_busy``), so the user doesn't
      // silently lose their last reply.
      const session = state.sessions[action.key];
      if (!session) return state;
      const messages = [...session.messages];
      // Admission and transport failures can attach an error to the
      // optimistic placeholder before rollback. It is still the retry's
      // bubble, so discard it rather than leaving two assistant rows.
      const placeholder = messages[messages.length - 1];
      if (
        placeholder?.role === "assistant" &&
        typeof placeholder.id === "number" &&
        placeholder.id < 0
      ) {
        messages.pop();
      }
      messages.push(action.message);
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            messages,
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "UPDATE_COMPANION": {
      const session = state.sessions[action.key];
      if (session?.companionBinding?.submissionId !== action.binding.submissionId) return state;
      return { ...state, sessions: { ...state.sessions, [action.key]: {
        ...session, companionBinding: action.binding,
        ...(action.binding.phase === "unknown" ? { status: "unknown", isStreaming: false } : {}),
      } } };
    }
    case "STREAM_START": {
      const session =
        state.sessions[action.key] ?? createSessionEntry(action.key);
      const existing = session.messages ?? [];
      // A retry (or the next message) is underway, so the trailing user row
      // is being submitted again — drop the unsent marker for the attempt
      // in flight; a failing attempt re-flags it on STREAM_END (#1594).
      const flaggedTail = existing[existing.length - 1];
      const unflagged =
        flaggedTail?.role === "user" && flaggedTail.failedSubmission
          ? [
              ...existing.slice(0, -1),
              { ...flaggedTail, failedSubmission: false },
            ]
          : existing;
      // Chain the placeholder assistant onto whatever message currently
      // sits at the tip — this is normally the user row just added by
      // ADD_USER_MSG (possibly an optimistic negative id during an edit).
      const tip = unflagged.length > 0 ? unflagged[unflagged.length - 1] : null;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            companionBinding: action.companion,
            recoveryTurnId: undefined,
            isStreaming: true,
            status: "running",
            // Sequence numbers belong to one turn, not the conversation.
            // Reusing the previous turn's cursor when answering ask_user
            // makes the transport drop the new turn's reply and done frames.
            activeTurnId: null,
            lastSeq: 0,
            messages: [
              ...unflagged,
              {
                id: nextOptimisticId(),
                role: "assistant",
                content: "",
                rawContent: "",
                events: [],
                ...(action.companion ? { suppressAutoplay: true } : {}),
                // Include connection and provider latency before the first frame (#1435).
                trace: { started_at: action.startedAt },
                capability: session.activeCapability || "",
                parentMessageId: tip?.id ?? null,
              },
            ],
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "STREAM_TOUCH": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: { ...session, updatedAt: Date.now() },
        },
      };
    }
    case "STREAM_EVENT": {
      // If the session entry has been removed (e.g., BIND_SERVER_SESSION
      // just renamed ``draft_X`` to a real id but a stray event still
      // targets the old key), drop the event rather than synthesise an
      // orphan session with no user message — that would scrub the
      // user's just-sent bubble from view.
      if (!state.sessions[action.key]) return state;
      const session = state.sessions[action.key];
      if (session.recoveryTurnId && action.event.turn_id && action.event.turn_id !== session.recoveryTurnId) return state;
      const msgs = [...session.messages];
      let index = streamAssistantIndex(session);
      let last = msgs[index];
      if (last?.role !== "assistant") {
        const turnId = session.recoveryTurnId;
        index = msgs.length;
        msgs.push({
          id: nextOptimisticId(),
          role: "assistant",
          content: "",
          rawContent: "",
          events: [],
          capability: session.activeCapability || "",
          ...(session.companionBinding ? { suppressAutoplay: true } : {}),
          ...(turnId ? {
            trace: { turn_id: turnId },
            recoveryDisplayAfter: tipMessageId(buildChatVisiblePath(msgs, session.selectedBranches).messages),
          } : { parentMessageId: last?.id ?? null }),
        });
        last = msgs[index];
      }
      const previous = last.events ?? [];
      const duplicate = previous.findIndex(event => isSameTurnEvent(event, action.event));
      if (duplicate >= 0 && !session.recoveryTurnId) return state;
      const events = [...previous];
      const seq = action.event.seq ?? 0;
      const covered = Boolean(session.recoveryTurnId && seq > 0 && seq <= session.lastSeq);
      if (duplicate >= 0) {
        events[duplicate] = action.event;
      } else {
        // A snapshot can already show a later tool/card while full replay
        // is filling in the preceding events omitted from that preview.
        const next = session.recoveryTurnId && seq > 0 && seq <= (previous.at(-1)?.seq ?? 0)
          ? previous.findIndex(event => (event.seq ?? 0) > seq) : -1;
        events.splice(next < 0 ? events.length : next, 0, action.event);
      }
      const language = session.language;
      let rawContent = session.recoveryTurnId ? last.rawContent : last.rawContent ?? last.content;
      let content = last.content;
      if (!covered && isRetractionMarker(action.event)) {
        // A capability rejected this round after it had already streamed:
        // drop its text from the answer — it stays in the trace. Recompute
        // from immutable event content, never from display text.
        rawContent = recomputeAnswerContent(events);
        content = repairChineseEmphasis(rawContent, language);
      } else if (!covered && shouldAppendEventContent(action.event)) {
        // An unsequenced saved answer has no safe append offset. The read
        // owner replays from zero, so its first answer starts that stream.
        if (session.recoveryTurnId && rawContent === undefined && !traceCursor(last.trace)) content = "";
        const delta = action.event.content;
        rawContent = (rawContent ?? content) + delta;
        content = appendWithEmphasisRepair(content, delta, rawContent, language);
      }
      // Any other event (progress, tool rows, stage markers) leaves the text
      // alone, so it reuses the display string as-is. Re-deriving it here was
      // running the Chinese emphasis repair over the whole reply for events
      // that could not have changed a character of it.
      const capability = last?.capability || session.activeCapability || "";
      msgs[index] = {
        ...(last || { role: "assistant", content: "" }),
        content,
        rawContent,
        events,
        capability,
      };
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            messages: msgs,
            currentStage:
              action.event.type === "stage_start"
                ? action.event.stage
                : action.event.type === "stage_end"
                  ? ""
                  : session.currentStage,
            activeTurnId: action.event.turn_id || session.activeTurnId,
            lastSeq:
              action.event.turn_id &&
              action.event.turn_id !== session.activeTurnId
                ? action.event.seq || 0
                : Math.max(session.lastSeq, action.event.seq || 0),
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "STREAM_END": {
      const ending = state.sessions[action.key];
      // A submission the server never received (#1594): drop the empty
      // STREAM_START placeholder so the failure cannot read as an assistant
      // reply that errored, and flag the optimistic user row as unsent
      // instead. The connection error surfaces next to the composer, retry
      // rides on the flagged row's request snapshot. Only this submission's
      // own optimistic row qualifies — a regenerate or ask_user reply that
      // cannot connect falls through to the standard failed handling below,
      // where its user row is a row the server already holds.
      if (action.submissionFailed && ending) {
        const messages = [...ending.messages];
        const placeholder = messages[messages.length - 1];
        const candidate =
          placeholder?.role === "assistant" &&
          !placeholder.content &&
          !(placeholder.events ?? []).length
            ? messages[messages.length - 2]
            : undefined;
        if (
          candidate?.role === "user" &&
          typeof candidate.id === "number" &&
          candidate.id < 0
        ) {
          messages.pop();
          messages[messages.length - 1] = {
            ...candidate,
            failedSubmission: true,
          };
          return {
            ...state,
            sessions: {
              ...state.sessions,
              [action.key]: {
                ...ending,
                messages,
                isStreaming: false,
                currentStage: "",
                status: action.status ?? "failed",
                activeTurnId: null,
                updatedAt: Date.now(),
              },
            },
            sidebarRefreshToken: state.sidebarRefreshToken + 1,
          };
        }
      }
      // Settle the trailing line: during streaming the emphasis repair runs
      // only when a newline completes a line, so the last one is still raw.
      const settled = (() => {
        if (!ending?.messages?.length) return ending?.messages ?? [];
        const messages = [...ending.messages];
        const index = streamAssistantIndex(ending);
        const last = messages[index];
        if (last?.role !== "assistant") return messages;
        const raw = last.rawContent ?? last.content ?? "";
        const repaired = repairChineseEmphasis(raw, ending.language);
        const trace =
          ending.isStreaming && last.trace?.started_at != null
            ? { ...last.trace, ended_at: Date.now() / 1000 }
            : last.trace;
        let events = last.events ?? [];
        if (
          ["cancelled", "failed", "rejected"].includes(action.status ?? "") &&
          !events.some((event) => event.type === "error" && event.metadata?.turn_terminal)
        ) {
          events = [...events, {
            type: "error",
            source: "transport",
            stage: "",
            content: action.errorMessage ?? [...events].reverse().find((event) => event.type === "error")?.content ?? "",
            timestamp: Date.now() / 1000,
            metadata: { turn_terminal: true, status: action.status, retryable: action.status !== "cancelled" },
          }];
        }
        // DONE is a control event, not an appended message event. Keep its
        // exact terminal proof on the current assistant for display consumers.
        const terminal = action.turnId && action.turnId === ending.activeTurnId
          && (!last.turnId || last.turnId === action.turnId)
          && (!last.trace?.turn_id || last.trace.turn_id === action.turnId)
          && action.terminalStatus
          ? { turnId: action.turnId, turnStatus: action.terminalStatus } : null;
        if (repaired === last.content && trace === last.trace && events === last.events && !terminal) return messages;
        messages[index] = { ...last, content: repaired, trace, events, ...terminal };
        return messages;
      })();
      const endedTurnId = action.turnId || ending?.activeTurnId || null;
      // A completed turn can still own an unanswered card (for example, a
      // replay/sentinel race). Keep its address so submit_user_reply can
      // reach the backend waiter instead of failing the visible card.
      const pendingAskUser =
        action.status === "completed" &&
        hasPendingAskUserInMessages(settled, endedTurnId);
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...(state.sessions[action.key] ?? createSessionEntry(action.key)),
            messages: settled,
            isStreaming: false,
            currentStage: "",
            status: action.status ?? "completed",
            submissionBaseStatus: action.status ?? "completed",
            activeTurnId:
              action.status === "running" || pendingAskUser
                ? action.turnId ||
                  state.sessions[action.key]?.activeTurnId ||
                  null
                : null,
            updatedAt: Date.now(),
          },
        },
        sidebarRefreshToken: state.sidebarRefreshToken + 1,
      };
    }
    case "BIND_SERVER_SESSION": {
      const current =
        state.sessions[action.key] ?? createSessionEntry(action.key);
      const targetKey = action.sessionId;
      const existing = state.sessions[targetKey];
      const boundStart = !!current.companionBinding && current.companionBinding.submissionId === action.submissionId;
      const streaming = current.isStreaming || boundStart;
      const merged: SessionEntry = {
        ...(existing ?? current),
        ...current,
        key: targetKey,
        promotedDraft: !current.sessionId && action.key !== targetKey && action.submissionId
          ? { key: action.key, submissionId: action.submissionId } : current.promotedDraft,
        companionBinding: boundStart
          ? { ...current.companionBinding!, sessionKey: targetKey, sessionId: action.sessionId,
              turnId: action.turnId || null, phase: "running" } : undefined,
        sessionId: action.sessionId,
        sessionTitle: current.sessionTitle || existing?.sessionTitle || "",
        activeTurnId: action.turnId || current.activeTurnId,
        recoveryTurnId: current.recoveryTurnId ? action.turnId || current.recoveryTurnId : undefined,
        lastSeq:
          action.turnId && action.turnId !== current.activeTurnId
            ? 0
            : current.lastSeq,
        isStreaming: streaming,
        status: streaming ? "running" : current.status,
        updatedAt: Date.now(),
      };
      const nextSessions = { ...state.sessions };
      delete nextSessions[action.key];
      nextSessions[targetKey] = merged;
      return {
        ...state,
        selectedKey:
          state.selectedKey === action.key ? targetKey : state.selectedKey,
        sessions: nextSessions,
        sidebarRefreshToken: state.sidebarRefreshToken + 1,
      };
    }
    case "SELECT_SESSION": {
      // Show a session we already hold in memory. No fetch, no spinner —
      // the pair to ``REVALIDATE_SESSION``, which refreshes it afterwards.
      if (!state.sessions[action.key]) return state;
      if (state.selectedKey === action.key) return state;
      return { ...state, selectedKey: action.key };
    }
    case "SESSION_UNAVAILABLE": {
      const session = state.sessions[action.key];
      if (!session || session.sessionUnavailable) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...createSessionEntry(action.key, session.sessionId),
            sessionUnavailable: true,
          },
        },
        sidebarRefreshToken: state.sidebarRefreshToken + 1,
      };
    }
    case "LOAD_SESSION":
    case "REVALIDATE_SESSION": {
      if (action.type === "REVALIDATE_SESSION") {
        // Second line of defence: ``loadSession`` already drops a revalidate
        // whose session went live, but the check belongs here too so no
        // background snapshot can ever clobber a streaming turn.
        const local = state.sessions[action.key];
        if (!local || local.isStreaming || local.status === "running") {
          return state;
        }
      }
      const existing =
        state.sessions[action.key] ??
        createSessionEntry(action.key, action.sessionId);
      const suppressedIds = new Set<number>();
      const suppressedTurns = new Set<string>();
      for (const row of existing.messages) {
        if (!row.suppressAutoplay) continue;
        if (row.id != null && row.id > 0) suppressedIds.add(row.id);
        if (row.trace?.turn_id) suppressedTurns.add(row.trace.turn_id);
        for (const event of row.events ?? []) {
          if (event.turn_id) suppressedTurns.add(event.turn_id);
        }
      }
      let companionBinding = existing.companionBinding;
      if (action.activeTurnId && action.activeTurnId !== companionBinding?.turnId) companionBinding = undefined;
      if (companionBinding?.turnId) suppressedTurns.add(companionBinding.turnId);
      let messages = action.messages.map((row): MessageItem => {
        if (row.role !== "assistant") return row;
        if ((row.id != null && suppressedIds.has(row.id)) ||
            (row.trace?.turn_id && suppressedTurns.has(row.trace.turn_id)) ||
            row.events?.some(event => event.turn_id && suppressedTurns.has(event.turn_id))) {
          return { ...row, suppressAutoplay: true };
        }
        return row;
      });
      const lastSeq = action.recoveryTurnId ? mergeRecoveryHistory(messages, existing, action.recoveryTurnId) : 0;
      // A legacy DONE triggers a read that may still contain only the
      // previous turn. Retain the standalone reply until history supplies
      // this turn or its known native assistant ID.
      for (const reply of existing.messages) {
        const turnId = reply.trace?.turn_id;
        if (reply.recoveryDisplayAfter === undefined || !turnId || messages.some(row =>
          row.role === "assistant" && (rowContainsTurn(row, turnId) || ((reply.id ?? 0) > 0 && row.id === reply.id)))) continue;
        messages.push(reply.parentMessageId != null && messages.some(row => row.role === "user" && row.id === reply.parentMessageId)
          ? { ...reply, recoveryDisplayAfter: undefined } : reply);
      }
      if (companionBinding?.phase === "completed" && companionBinding.turnId &&
          !companionBinding.assistantMessageId) {
        const bound = companionBinding;
        const users = messages.filter(row => row.role === "user" && (row.id ?? 0) > 0 &&
          row.failedSubmissionId === bound.submissionId);
        const replies = messages.filter(row => row.role === "assistant" && (row.id ?? 0) > 0 &&
          row.parentMessageId === users[0]?.id && rowContainsTurn(row, bound.turnId!));
        if (users.length === 1 && replies.length === 1) {
          companionBinding = { ...bound, userMessageId: users[0].id!, assistantMessageId: replies[0].id! };
        } else {
          const localUser = existing.messages.find(row => row.role === "user" && row.failedSubmissionId === bound.submissionId);
          if (localUser?.id != null && existing.messages.some(row => row.role === "assistant" &&
              row.parentMessageId === localUser.id && row.content && rowContainsTurn(row, bound.turnId!))) {
            // This particular streamed reply is still newer than the readable
            // history. A different suppressed reply cannot stand in for it.
            messages = existing.messages;
          }
        }
      }
      const storedBranches = action.selectedBranches ?? existing.storedBranches;
      let selectedBranches = storedBranches ?? existing.selectedBranches;
      if (messages === existing.messages) {
        selectedBranches = existing.selectedBranches;
      } else if (existing.branchViewRestored || action.preserveBranchView) {
        selectedBranches = { ...storedBranches, ...existing.selectedBranches };
      }
      if (companionBinding && !action.activeTurnId &&
          hasNewerSelectedTurn(messages, selectedBranches, companionBinding)) companionBinding = undefined;
      return {
        ...state,
        selectedKey:
          action.type === "LOAD_SESSION" ? action.key : state.selectedKey,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...existing,
            key: action.key,
            sessionId: action.sessionId,
            sessionUnavailable: false,
            serverActivity: action.serverActivity,
            storedBranches,
            sessionTitle:
              action.title !== undefined ? action.title : existing.sessionTitle,
            enabledTools: action.tools ?? existing.enabledTools,
            activeCapability:
              action.capability !== undefined
                ? action.capability
                : existing.activeCapability,
            workspaceMode:
              action.workspaceMode !== undefined
                ? action.workspaceMode
                : existing.workspaceMode,
            knowledgeBases: action.knowledgeBases ?? existing.knowledgeBases,
            llmSelection:
              action.llmSelection !== undefined
                ? action.llmSelection
                : existing.llmSelection,
            masteryPathId:
              action.masteryPathId !== undefined
                ? action.masteryPathId
                : existing.masteryPathId,
            masterySessionMode:
              action.masterySessionMode !== undefined
                ? action.masterySessionMode
                : existing.masterySessionMode,
            workspaceId: action.workspaceId !== undefined ? action.workspaceId : existing.workspaceId,
            courseId:
              action.courseId !== undefined
                ? action.courseId
                : existing.courseId,
            personaSelection:
              action.personaSelection !== undefined
                ? action.personaSelection
                : existing.personaSelection,
            resourceSelection:
              action.resourceSelection !== undefined
                ? action.resourceSelection
                : existing.resourceSelection,
            companionBinding,
            recoveryTurnId: action.recoveryTurnId ?? (action.activeTurnId && !companionBinding ? action.activeTurnId : undefined),
            messages,
            isStreaming: (action.status || "idle") === "running",
            currentStage: "",
            activeTurnId: action.activeTurnId || action.recoveryTurnId || null,
            lastSeq,
            status: action.status || "idle",
            submissionBaseStatus: action.serverStatus ?? action.status ?? "idle",
            language: action.language ?? existing.language,
            replyLanguageOverride:
              action.replyLanguageOverride !== undefined
                ? action.replyLanguageOverride
                : existing.replyLanguageOverride,
            lessonMode:
              action.lessonMode !== undefined
                ? action.lessonMode
                : existing.lessonMode,
            savedDocument: action.savedDocumentChangeCount === existing.savedDocumentChangeCount
              ? action.savedDocument : existing.savedDocument,
            savedDocuments: action.savedDocumentChangeCount === existing.savedDocumentChangeCount
              ? action.savedDocuments
              : { ...action.savedDocuments, ...existing.savedDocuments },
            hasDocumentSources: action.hasDocumentSources ?? existing.hasDocumentSources,
            learningExperience: action.learningExperience ?? existing.learningExperience,
            selectedBranches,
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "SET_SESSION_TITLE": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            sessionTitle: action.title,
            updatedAt: Date.now(),
          },
        },
        sidebarRefreshToken: state.sidebarRefreshToken + 1,
      };
    }
    case "RECONCILE_TURN": {
      // Swap the finished turn's optimistic (negative) message ids for the
      // persisted ids carried on the ``done`` event. This replaces the old
      // "refetch the whole session after every turn" reconcile, whose
      // hydrate + normalize + full re-render froze the tab for seconds on
      // long conversations.
      const session = state.sessions[action.key];
      if (!session) return state;
      if (session.recoveryTurnId && action.turnId === session.recoveryTurnId) {
        const index = streamAssistantIndex(session);
        const reply = session.messages[index];
        if (!reply) return state;
        // Only DONE identifies the missing parent. No local user was submitted
        // on this read owner, so never remap a nearby optimistic user row.
        const native = session.messages.find(row => row.id === action.assistantMessageId);
        if (action.assistantMessageId != null && (reply.id ?? 0) > 0 && reply.id !== action.assistantMessageId) return state;
        if (native && (native.role !== "assistant" ||
            (native.trace?.turn_id && native.trace.turn_id !== action.turnId) ||
            native.events?.some(event => event.turn_id && event.turn_id !== action.turnId))) return state;
        const parent = native?.parentMessageId ?? reply.parentMessageId ?? action.userMessageId;
        const hasAnswerEvents = reply.events?.some(event => shouldAppendEventContent(event) || isRetractionMarker(event));
        const resolved: MessageItem = {
          ...native, ...reply, id: action.assistantMessageId ?? reply.id,
          ...(native && native !== reply && !hasAnswerEvents ? { content: native.content, rawContent: native.rawContent } : {}),
          ...(parent != null ? { parentMessageId: parent } : {}),
          recoveryDisplayAfter: session.messages.some(row => row.role === "user" && row.id === parent)
            ? undefined : reply.recoveryDisplayAfter,
        };
        const messages = session.messages.flatMap(row => {
          if (row === (native ?? reply)) return [resolved];
          return row === reply ? [] : [row];
        });
        return { ...state, sessions: { ...state.sessions, [action.key]: { ...session, messages } } };
      }
      const result = reconcileTurnIds(
        session.messages,
        session.selectedBranches,
        {
          turnId: action.turnId,
          userMessageId: action.userMessageId,
          assistantMessageId: action.assistantMessageId,
        },
      );
      // The server's spans index the stored (stripped) text, so align the live
      // raw copy's outer whitespace before the renderer validates them.
      const { lessonUnits, lessonFigures, lesson } = action;
      const messages =
        (lessonUnits || lesson) && action.assistantMessageId != null
          ? result.messages.map((message) =>
              message.role === "assistant" && message.id === action.assistantMessageId
                ? {
                    ...message,
                    ...(lessonUnits
                      ? {
                          lessonUnits,
                          // Figures only ever arrive with units (figure writer).
                          lessonFigures,
                          rawContent: (message.rawContent ?? message.content).trim(),
                        }
                      : {}),
                    ...(lesson ? { lesson } : {}),
                  }
                : message,
            )
          : result.messages;
      if (!result.changed && messages === result.messages) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            messages,
            selectedBranches: result.selectedBranches,
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "SET_MESSAGE_TRACE": {
      const session = state.sessions[action.key];
      if (!session) return state;
      const messages = session.messages.map((message) =>
        message.id === action.messageId && message.role === "assistant"
          ? { ...message, events: action.events, trace: action.trace }
          : message,
      );
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: { ...session, messages, updatedAt: Date.now() },
        },
      };
    }
    case "SETTLE_MESSAGE_TRACE": {
      // The finished message trades its full event list for the compact
      // preview it keeps in memory. Done here, from the events the reducer
      // holds, rather than from a snapshot taken in the ``done`` handler: that
      // snapshot lags React's commit, and the last round's content, tool call
      // and card arrive in the same burst as ``done`` — a stale snapshot
      // settled the message on a trace without its card.
      const session = state.sessions[action.key];
      if (!session) return state;
      if (session.recoveryTurnId && action.turnId === session.recoveryTurnId &&
          session.messages[streamAssistantIndex(session)]?.id !== action.messageId) return state;
      //
      // The compaction is deferred by one turn. The turn that just finished is
      // the one the reader is most likely to open, and trading its events for
      // a preview means the rows they were watching a second ago have to come
      // back from the server: the reasoning vanishes from the trace, the fetch
      // lands, and the whole block jumps. Keeping the newest turn whole costs
      // one turn's events and makes opening it instant; the turn before it is
      // compacted now instead, which is what bounds the memory.
      let changed = false;
      const messages = session.messages.map((message) => {
        const settleAction = traceSettleAction(message, action.messageId);
        if (settleAction === "skip") return message;
        changed = true;
        if (settleAction === "keep") {
          const settled = settleMessageTrace(
            message.events ?? [],
            action.turnId,
            message.trace,
          );
          return {
            ...message,
            // Measured now, over the full stream, exactly as before — only the
            // events are kept. ``truncated`` describes the preview that was
            // not taken, so leaving it set would send the reader on a fetch
            // for rows already in hand.
            trace: { ...settled.trace, truncated: false },
          };
        }
        return {
          ...message,
          ...settleMessageTrace(
            message.events ?? [],
            message.trace?.turn_id ?? "",
            message.trace,
          ),
        };
      });
      if (!changed) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: { ...session, messages, updatedAt: Date.now() },
        },
      };
    }
    case "RESTORE_BRANCH_VIEW": {
      const session = state.sessions[action.key];
      if (state.selectedKey !== action.key || session?.sessionId !== action.key ||
          session.sessionUnavailable) return state;
      const messages = new Map(session.messages.map(message => [message.id, message]));
      const valid = Object.entries(action.branches).filter(([parent, id]) => {
        const child = messages.get(id);
        return child && Number.isSafeInteger(id) && id > 0 &&
          String(child.parentMessageId ?? null) === parent;
      });
      if (!valid.length) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            branchViewRestored: true,
            selectedBranches: { ...session.selectedBranches, ...Object.fromEntries(valid) },
          },
        },
      };
    }
    case "SET_SELECTED_BRANCH": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            storedBranches: action.storedBranches ?? session.storedBranches,
            selectedBranches: {
              ...session.selectedBranches,
              [action.parentKey]: action.childId,
            },
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "REPLACE_SELECTED_BRANCHES": {
      const session = state.sessions[action.key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            selectedBranches: { ...action.selectedBranches },
            updatedAt: Date.now(),
          },
        },
      };
    }
    case "DELETE_TURN": {
      const session = state.sessions[action.key];
      if (!session) return state;
      const idx = session.messages.findIndex((m) => m.id === action.messageId);
      if (idx === -1) return state;
      const msg = session.messages[idx];
      const toRemove = new Set<number>();
      toRemove.add(idx);
      if (msg.role === "user") {
        if (
          idx + 1 < session.messages.length &&
          session.messages[idx + 1].role === "assistant"
        ) {
          toRemove.add(idx + 1);
        }
      } else if (msg.role === "assistant") {
        if (idx - 1 >= 0 && session.messages[idx - 1].role === "user") {
          toRemove.add(idx - 1);
        }
      }
      const nextMessages = session.messages.filter((_, i) => !toRemove.has(i));
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [action.key]: {
            ...session,
            messages: nextMessages,
            isStreaming: false,
            status: "idle",
            updatedAt: Date.now(),
          },
        },
        sidebarRefreshToken: state.sidebarRefreshToken + 1,
      };
    }
    case "BUMP_SIDEBAR_REFRESH":
      return {
        ...state,
        sidebarRefreshToken: state.sidebarRefreshToken + 1,
      };
    case "NEW_SESSION":
      return selectFreshDraft(state, action.key, action.configuration);
    case "CONFIGURE_SESSION": {
      const key = action.key || state.selectedKey;
      if (!key) return state;
      const session = state.sessions[key];
      if (!session) return state;
      return {
        ...state,
        sessions: {
          ...state.sessions,
          [key]: applySessionConfiguration(session, action.configuration),
        },
      };
    }
    // A chat page's child effect can create and configure a draft before this
    // provider's mount effect runs. Hydrate that empty draft in place; never
    // replace its configuration or a URL-selected server session. Repeated
    // mount effects are harmless once the failed rows have been attached.
    case "ENSURE_DRAFT_SESSION": {
      const fresh = state.selectedKey && state.sessions[state.selectedKey]
        ? state
        : selectFreshDraft(state, action.key);
      const selectedKey = fresh.selectedKey;
      if (!selectedKey || !action.failedRecords?.length) return fresh;
      const selected = fresh.sessions[selectedKey];
      if (selected.sessionId || selected.messages.length) return fresh;
      const messages: MessageItem[] = [];
      for (const record of action.failedRecords) {
        messages.push(restoredFailedMessage(record, messages.at(-1)?.id ?? null));
      }
      return {
        ...fresh,
        sessions: {
          ...fresh.sessions,
          [selectedKey]: {
            ...selected,
            messages,
            status: "failed",
          },
        },
      };
    }
    default:
      return state;
  }
}

const initialState: ProviderState = {
  selectedKey: null,
  sessions: {},
  sidebarRefreshToken: 0,
};

// Grace window between the orchestrator's ``done`` event and the actual
// WS disconnect. Keeps the connection alive long enough for post-turn
// pushes like the LLM-generated ``session_meta`` title update to land.
const POST_DONE_DISCONNECT_DELAY_MS = 15_000;

/**
 * How long after DONE to refetch the sidebar so a post-turn title shows up.
 *
 * The title is written *after* the turn finishes (see `title_service`), so the
 * sidebar refresh that `STREAM_END` already triggers necessarily runs before
 * the title exists — it re-reads the list and gets the placeholder that was
 * there all along, which is why a finished conversation could sit on "New
 * conversation" forever.
 *
 * The backend publishes the title as a post-DONE `session_meta` frame and the
 * client holds the socket open for it (above), so that is the primary path —
 * it was broken until the subscription stopped closing itself on DONE
 * (`TurnApplication.subscribe_turn`). This refetch stays as the belt to that
 * brace: a socket dropped between DONE and the title would otherwise lose it
 * with no second chance, and the cost is one list fetch per turn.
 */
const POST_DONE_TITLE_REFRESH_MS = 5_000;
// After a cancel, waits before each check that the server has closed the turn
// (about 5.5 s in total) before the stored partial is refetched.
const CANCEL_REFETCH_DELAYS_MS = [0, 300, 700, 1500, 3000];

export type CompanionRouteReady = { pathname: string; rawWorkspace: string; sessionKey: string };

interface ChatContextValue {
  selectedSessionKey: string | null;
  companionRouteReady: CompanionRouteReady | null;
  registerCompanionRouteReady: (route: CompanionRouteReady) => () => void;
  state: ChatState;
  companionBinding: CompanionBinding | null;
  submitCompanionText: (input: CompanionStart) => Promise<StartDisposition>;
  cancelCompanionTurn: (bound: CompanionBinding) => Promise<CancelDisposition>;
  setTools: (tools: string[]) => void;
  setCapability: (cap: string | null) => void;
  setKBs: (kbs: string[]) => void;
  setLLMSelection: (selection: LLMSelection | null) => void;
  setMasteryPathId: (masteryPathId: string | null) => void;
  /** What this mastery conversation is doing — see lib/mastery-mode. */
  setMasterySessionMode: (mode: string | null) => void;
  setCourseId: (courseId: string) => void;
  setPersonaSelection: (persona: string) => void;
  setResourceSelection: (selection: ResourceSelection) => void;
  setLanguage: (lang: string) => void;
  setReplyLanguageOverride: (language: string | null) => Promise<void>;
  setLessonMode: (enabled: boolean) => Promise<void>;
  saveReadingPlace: (sessionId: string, value: SavedDocument | null) => Promise<void>;
  takeReaderActions: (sessionId: string) => ReaderActionPayload[];
  sendMessage: (
    content: string,
    attachments?: OutgoingAttachment[],
    config?: Record<string, unknown>,
    notebookReferences?: NotebookReferencePayload[],
    historyReferences?: HistoryReferencePayload,
    options?: SendMessageOptions,
    questionNotebookReferences?: QuestionNotebookReferencePayload,
    persona?: string,
    memoryReferences?: MemoryReferencePayload,
  ) => Promise<boolean>;
  cancelStreamingTurn: () => void;
  /**
   * Deliver the user's reply for a turn that is paused on an
   * ``ask_user`` tool call. Sends the reply via the unified WS so the
   * backend can substitute it into the matching ``role=tool`` message
   * and resume the agentic loop on the **same** turn.
   *
   * Resolves with whether the reply actually reached a turn that was
   * waiting for it. A question card outlives the turn that asked it — a
   * backend restart drops the waiter while the card stays on screen, fully
   * interactive — so "did this land?" has to be answerable by whoever is
   * showing the card, or the learner is left watching a spinner that will
   * never resolve.
   *
   * Accepts a plain string (legacy single-question reply) or a
   * structured object with ``answers`` (v2 multi-question reply).
   */
  submitUserReply: (
    reply:
      | string
      | {
          text?: string;
          answers?: Array<{ questionId: string; text: string }>;
        },
  ) => Promise<boolean>;
  regenerateLastMessage: () => void;
  /** Re-send the last user message after a failed turn, preserving the
   *  original request snapshot (attachments, capability, tools, KB, etc.)
   *  so the new turn runs with the same context as the failed one. */
  resendLastMessage: () => void;
  deleteTurn: (messageId: number) => Promise<void>;
  /** Forget only this browser's unsent recovery copy; never mutate a server turn. */
  discardFailedSubmission: (messageId: number) => boolean;
  /** Re-send a user message under a new branch (sibling of the original).
   *  Uses the composer's current capability / refs — only the text is
   *  taken from ``newContent``. Re-runs the turn from the original's
   *  parent context. */
  editMessage: (messageId: number, newContent: string) => Promise<boolean>;
  retryFailedSubmission: (messageId: number) => Promise<boolean>;
  /** Switch which sibling is currently visible at a branch point. */
  switchBranch: (parentMessageId: number | null, childId: number) => void;
  /** Open the saved message ancestry in this browser's current conversation. */
  restoreBranchView: (sessionId: string, branches: Record<string, number>) => void;
  renameSessionTitle: (title: string) => Promise<void>;
  newSession: (configuration?: SessionConfiguration) => string;
  /** Apply route-owned preferences to an explicit loaded session (or the
   * selected draft). Dispatching by key keeps this safe immediately after
   * LOAD_SESSION, before React has committed a new context render. */
  configureSession: (
    configuration: SessionConfiguration,
    sessionKey?: string,
  ) => void;
  /** Fetch a session and apply it. Pass ``revalidate`` when the session is
   *  already on screen (see ``showCachedSession``): the snapshot is then
   *  dropped rather than applied if a turn started meanwhile. */
  loadSession: (
    sessionId: string,
    options?: { signal?: AbortSignal; revalidate?: boolean },
  ) => Promise<MessageItem[] | undefined>;
  /** Select an already-loaded session without fetching. Returns false when
   *  it isn't in memory, i.e. the caller must load it. */
  showCachedSession: (sessionId: string) => boolean;
  /** Lazily fetch one persisted turn trace and retain its compact preview. */
  loadMessageTrace: (sessionId: string, messageId: number) => Promise<void>;
  /** Restore the compact preview when a full trace is collapsed. */
  releaseMessageTrace: (sessionId: string, messageId: number) => void;
  selectedSessionId: string | null;
  sessionStatuses: Record<string, SessionStatusSnapshot>;
  sidebarRefreshToken: number;
}

const ChatCtx = createContext<ChatContextValue | null>(null);

export function hydrateMessageAttachments(
  attachments: SessionMessage["attachments"],
): MessageAttachment[] {
  return Array.isArray(attachments)
    ? attachments.map((item) => ({
        type: item.type,
        filename: item.filename,
        base64: item.base64,
        url: item.url,
        mime_type: item.mime_type,
        id: item.id,
        extracted_text: item.extracted_text,
        generated: item.generated,
        size_bytes: item.size_bytes,
        origin: item.origin,
        workspace_id: item.workspace_id,
        workspace_item_id: item.workspace_item_id,
        relative_path: item.relative_path,
        sha256: item.sha256,
        title: item.title,
        caption: item.caption,
      }))
    : [];
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function asStringArray(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter(
        (item): item is string => typeof item === "string" && item.length > 0,
      )
    : [];
}

function asLLMSelection(value: unknown): LLMSelection | null {
  const record = asRecord(value);
  const profileId =
    typeof record?.profile_id === "string" ? record.profile_id.trim() : "";
  const modelId =
    typeof record?.model_id === "string" ? record.model_id.trim() : "";
  return profileId && modelId
    ? { profile_id: profileId, model_id: modelId }
    : null;
}

function normalizeSelectedBranches(value: unknown): Record<string, number> {
  if (!value || typeof value !== "object" || Array.isArray(value)) return {};
  const result: Record<string, number> = {};
  for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
    const n = typeof v === "number" ? v : Number(v);
    if (Number.isInteger(n) && n > 0) result[k] = n;
  }
  return result;
}

function asMemoryReferences(value: unknown): MemoryReferencePayload {
  return asStringArray(value).filter(
    (item): item is "summary" | "profile" =>
      item === "summary" || item === "profile",
  );
}

function asNotebookReferences(value: unknown): NotebookReferencePayload[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item) => {
    const ref = asRecord(item);
    const notebookId =
      typeof ref?.notebook_id === "string" ? ref.notebook_id : "";
    const recordIds = asStringArray(ref?.record_ids);
    return notebookId && recordIds.length
      ? [{ notebook_id: notebookId, record_ids: recordIds }]
      : [];
  });
}

function asQuestionReferences(
  value: unknown,
): QuestionNotebookReferencePayload {
  return Array.isArray(value)
    ? value
        .map((item) => (typeof item === "number" ? item : Number(item)))
        .filter((item) => Number.isInteger(item))
    : [];
}

function hydrateRequestSnapshot(
  message: SessionMessage,
  content: string,
  attachments: MessageAttachment[],
): MessageRequestSnapshot | undefined {
  const metadata = asRecord(message.metadata);
  const stored = asRecord(
    metadata?.request_snapshot ?? metadata?.requestSnapshot,
  );
  if (!stored) return undefined;

  const snapshot: MessageRequestSnapshot = {
    content: typeof stored.content === "string" ? stored.content : content,
    capability:
      typeof stored.capability === "string"
        ? stored.capability
        : message.capability || "",
    workspaceMode: normalizeWorkspaceMode(
      stored.workspaceMode ?? stored.workspace_mode,
      stored.capability ?? message.capability,
    ),
    enabledTools: asStringArray(stored.enabledTools),
    knowledgeBases: asStringArray(stored.knowledgeBases),
    language: typeof stored.language === "string" ? stored.language : "en",
    ...(attachments.length ? { attachments } : {}),
  };

  const config = {
    ...(asRecord(stored.config) ?? {}),
    ...(typeof stored.consultPartnerId === "string" ? { consult_partner_id: stored.consultPartnerId } : {}),
    ...(typeof stored.partnerDiscussionGroupId === "string" ? { partner_discussion_group_id: stored.partnerDiscussionGroupId } : {}),
  };
  const notebookReferences = asNotebookReferences(stored.notebookReferences);
  const historyReferences = asStringArray(stored.historyReferences);
  const questionNotebookReferences = asQuestionReferences(
    stored.questionNotebookReferences,
  );
  const persona =
    typeof stored.persona === "string" && stored.persona.length > 0
      ? stored.persona
      : "";
  const memoryReferences = asMemoryReferences(stored.memoryReferences);
  const bookReferences = normalizeBookReferences(stored.bookReferences);
  const readingReferences = normalizeReadingReferences(
    stored.readingReferences,
  );
  const llmSelection = asLLMSelection(stored.llmSelection);
  const masteryPathId =
    typeof (stored.masteryPathId ?? stored.mastery_path_id) === "string"
      ? String(stored.masteryPathId ?? stored.mastery_path_id).trim()
      : "";
  const readingMaterialId = normalizeReadingMaterialId(
    stored.readingMaterialId ?? stored.reading_material_id,
  );
  const readingMaterialRevision = normalizeReadingMaterialRevision(
    stored.readingMaterialRevision ?? stored.reading_material_revision,
  );
  const timedMediaId =
    typeof (stored.timedMediaId ?? stored.timed_media_id) === "string"
      ? String(stored.timedMediaId ?? stored.timed_media_id).trim()
      : "";
  const readingSelection = asReadingSelection(stored.readingSelection);

  if (config && Object.keys(config).length) snapshot.config = config;
  if (notebookReferences.length)
    snapshot.notebookReferences = notebookReferences;
  if (historyReferences.length) snapshot.historyReferences = historyReferences;
  if (questionNotebookReferences.length) {
    snapshot.questionNotebookReferences = questionNotebookReferences;
  }
  if (bookReferences.length) snapshot.bookReferences = bookReferences;
  if (readingReferences.length) {
    snapshot.readingReferences = readingReferences;
  }
  if (persona) snapshot.persona = persona;
  if (memoryReferences.length) snapshot.memoryReferences = memoryReferences;
  if (llmSelection) snapshot.llmSelection = llmSelection;
  if (masteryPathId) snapshot.masteryPathId = masteryPathId;
  const masteryAnswer = asRecord(stored.masteryAnswer);
  if (typeof masteryAnswer?.question_id === "string" &&
      typeof masteryAnswer.text === "string") {
    snapshot.masteryAnswer = {
      question_id: masteryAnswer.question_id,
      text: masteryAnswer.text,
    };
  }
  const masterySkip = asRecord(stored.masterySkip);
  if (typeof masterySkip?.question_id === "string") {
    snapshot.masterySkip = { question_id: masterySkip.question_id };
  }
  if (readingMaterialId) {
    snapshot.readingMaterialId = readingMaterialId;
    if (readingMaterialRevision) {
      snapshot.readingMaterialRevision = readingMaterialRevision;
    }
    const viewport = asRecord(stored.readingViewport ?? stored.reading_viewport);
    if (viewport) {
      const { locator, selection, time_seconds: time } = viewport;
      snapshot.readingTurnFields = {
        reading_material_id: readingMaterialId,
        ...(readingMaterialRevision ? { reading_material_revision: readingMaterialRevision } : {}),
        ...(typeof stored.readingWorkspaceId === "string" && stored.readingWorkspaceId
          ? { reading_workspace_id: stored.readingWorkspaceId } : {}),
        reading_viewport: {
          ...(typeof locator === "number" && Number.isSafeInteger(locator) && locator >= 0 ? { locator } : {}),
          ...(typeof selection === "string" && selection ? { selection } : {}),
          ...(typeof time === "number" && Number.isFinite(time) && time >= 0 ? { time_seconds: time } : {}),
        },
      };
    }
  }
  if (timedMediaId) snapshot.timedMediaId = timedMediaId;
  if (readingSelection) snapshot.readingSelection = readingSelection;
  if (stored.capabilityOnce === true) snapshot.capabilityOnce = true;
  if (stored.lessonStart === true) snapshot.lessonStart = true;
  if (stored.learningMode === "quiet" || stored.learningMode === "interactive") snapshot.learningMode = stored.learningMode;
  const explanationIntent = asRecord(stored.explanationIntent);
  if (explanationIntent && typeof explanationIntent.experience_id === "string" && explanationIntent.experience_id.length > 0 && explanationIntent.experience_id.length <= 100
    && typeof explanationIntent.intent_id === "string" && explanationIntent.intent_id.length > 0 && explanationIntent.intent_id.length <= 100
    && typeof explanationIntent.epoch === "number" && Number.isSafeInteger(explanationIntent.epoch) && explanationIntent.epoch >= 1) {
    snapshot.explanationIntent = { experience_id: explanationIntent.experience_id, intent_id: explanationIntent.intent_id, epoch: explanationIntent.epoch };
  }
  const lessonContinue = asRecord(stored.lessonContinue);
  if (
    typeof lessonContinue?.stretchMessageId === "number" ||
    typeof lessonContinue?.stretchMessageId === "string"
  ) {
    snapshot.lessonContinue = { stretchMessageId: lessonContinue.stretchMessageId };
  }
  return snapshot;
}

function asReadingSelection(
  value: unknown,
): ReadingSelectionSnapshot | undefined {
  const record = asRecord(value);
  const quote = typeof record?.quote === "string" ? record.quote.trim() : "";
  if (!quote) return undefined;
  const locator = Number(record?.locator);
  return {
    quote,
    locator: Number.isSafeInteger(locator) && locator > 0 ? locator : 0,
  };
}

export function ChatStateAdapterProvider({
  children,
  readerRoute,
}: {
  children: React.ReactNode;
  readerRoute?: string | null;
}) {
  const [state, dispatch] = useReducer(reducer, initialState);
  const stateRef = useRef(initialState);
  // The provider survives the draft-to-session navigation. Other route changes
  // end the visit and discard any action the old reader never accepted.
  const readerRouteRef = useRef(readerRoute);
  const parkedReader = useRef<{ sessionId: string; turnId: string; actions: ReaderActionPayload[] } | undefined>(undefined);
  useLayoutEffect(() => {
    const previous = readerRouteRef.current;
    readerRouteRef.current = readerRoute;
    const parked = parkedReader.current;
    if (parked && previous !== readerRoute &&
        !(previous === "/chat" && readerRoute === `/chat/${parked.sessionId}`)) {
      parkedReader.current = undefined;
    }
  }, [readerRoute]);
  const takeReaderActions = useCallback((sessionId: string) => {
    const parked = parkedReader.current;
    if (!parked || parked.sessionId !== sessionId) return [];
    const session = stateRef.current.sessions[sessionId];
    const tail = session?.messages.at(-1);
    const turnId = session?.activeTurnId ?? (tail?.role === "assistant"
      ? tail.trace?.turn_id ?? tail.events?.at(-1)?.turn_id : null);
    if (turnId !== parked.turnId) return [];
    parkedReader.current = undefined;
    return parked.actions;
  }, []);
  const [routePublisher, setRoutePublisher] = useState<{ route: CompanionRouteReady } | null>(null);
  const registerCompanionRouteReady = useCallback((route: CompanionRouteReady) => {
    const owner = { route: { ...route } };
    setRoutePublisher(owner);
    return () => setRoutePublisher(current => current === owner ? null : current);
  }, []);
  const runtimeGeneration = useRef(0);
  const runnersRef = useRef(new Map<string, SessionRunner>());
  // DONE relinquishes the write slot. Its socket can still receive the title
  // until its original deadline, even after a successor takes the session key.
  const titleTails = useRef(new Map<SessionRunner, number>());
  const disconnectRunners = useCallback(() => {
    for (const timer of titleTails.current.values()) window.clearTimeout(timer);
    const sockets = new Set([...runnersRef.current.values(), ...titleTails.current.keys()]);
    for (const runner of sockets) runner.client.disconnect();
    titleTails.current.clear();
    runnersRef.current.clear();
  }, []);
  const startSlots = useRef(new Map<string, symbol>());
  const navigationEpoch = useRef(0);
  const selectingSessions = useRef(new Set<symbol>());
  const draftCounterRef = useRef(0);
  const retryTimersRef = useRef(new Map<ReturnType<typeof setTimeout>, () => void>());
  // Tracks in-flight regenerate requests so we can restore the popped
  // assistant message if the server rejects the request (e.g. ``regenerate_busy``
  // or ``nothing_to_regenerate``). Keyed by session entry key.
  const pendingRegenerateRef = useRef<Map<string, MessageItem>>(new Map());
  const pendingResendRef = useRef<Map<string, MessageItem>>(new Map());
  const pendingSubmissionIdsRef = useRef<
    Map<string, { storageKey: string; sourceStorageKey?: string; submissionId: string; visibleSubmissionIds: string[] }>
  >(new Map());
  const resolvingResendRef = useRef<Set<string>>(new Set());
  // Parked (``waiting_input``) turns already resubscribed to on load, keyed
  // ``<sessionKey>:<turnId>``. A parked turn keeps the conversation's lease
  // while it waits, and its ask_user card exists only in the live event
  // stream (no assistant row is persisted until the turn settles), so opening
  // the conversation must replay that stream or the card is unreachable.
  const resumedParkedTurnsRef = useRef<Set<string>>(new Set());
  /** Draft key -> server session id, for events that beat the re-key commit. */
  const movedKeysRef = useRef<Map<string, string>>(new Map());
  /** When a reload re-subscribed to a session's live turn (epoch seconds). */
  const resubscribedAtRef = useRef<Map<string, number>>(new Map());
  const traceCacheRef = useRef<TraceCache>(new TraceCache());
  const traceRequestsRef = useRef<Map<string, AbortController>>(new Map());
  // Forward-declared so ``handleRunnerEvent`` (created above
  // ``loadSession`` in source order) can trigger a server refresh after
  // a turn finishes without taking a stale closure of ``loadSession``.
  const loadSessionRef = useRef<
    ((sessionId: string, options?: { revalidate?: boolean }) => Promise<MessageItem[] | undefined>) | null
  >(null);
  const principalRef = useRef(recoveryPrincipal());
  const principalResolvedRef = useRef(principalRef.current !== null);

  useEffect(() => {
    const onPrincipalChanged = () => {
      const principal = recoveryPrincipal();
      if (principal === principalRef.current) return;
      const firstResolution = !principalResolvedRef.current && principalRef.current === null;
      principalRef.current = principal;
      if (principal !== null) principalResolvedRef.current = true;
      if (!firstResolution) {
        runtimeGeneration.current += 1;
        parkedReader.current = undefined;
        disconnectRunners();
        retryTimersRef.current.forEach(retire => retire());
        startSlots.current.clear();
        selectingSessions.current.clear();
        retryTimersRef.current.clear();
        traceRequestsRef.current.forEach((controller) => controller.abort());
        traceRequestsRef.current.clear();
        traceCacheRef.current.clear();
        pendingSubmissionIdsRef.current.clear();
        pendingRegenerateRef.current.clear();
        pendingResendRef.current.clear();
        resolvingResendRef.current.clear();
        resumedParkedTurnsRef.current.clear();
        stateRef.current = initialState;
        dispatch({ type: "RESET_ACCOUNT" });
        writeStoredActiveSessionId(null);
      }
      dispatch({ type: "ENSURE_DRAFT_SESSION", key: `draft_${Date.now()}_${++draftCounterRef.current}`,
        failedRecords: readFailedSubmissions(draftFailedSubmissionKey()) });
    };
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, onPrincipalChanged);
    onPrincipalChanged();
    return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, onPrincipalChanged);
  }, [disconnectRunners]);

  useLayoutEffect(() => {
    stateRef.current = state;
    for (const key of startSlots.current.keys()) {
      if (!state.sessions[key] || state.sessions[key].isStreaming) startSlots.current.delete(key);
    }
  }, [state]);

  useEffect(() => {
    if (!state.selectedKey) return;
    for (const [key, controller] of traceRequestsRef.current) {
      if (key.startsWith(`${state.selectedKey}:`)) continue;
      controller.abort();
      traceRequestsRef.current.delete(key);
    }
    const released = traceCacheRef.current.releaseExcept(state.selectedKey);
    for (const [key, snapshot] of released) {
      const [sessionId, messageId] = key.split(":");
      dispatch({
        type: "SET_MESSAGE_TRACE",
        key: sessionId,
        messageId: Number(messageId),
        events: snapshot.events,
        trace: snapshot.metadata ?? {},
      });
    }
  }, [state.selectedKey]);

  useEffect(
    () => () => {
      runtimeGeneration.current += 1;
      disconnectRunners();
      retryTimersRef.current.forEach(retire => retire());
      startSlots.current.clear();
      retryTimersRef.current.clear();
      traceRequestsRef.current.forEach((controller) => controller.abort());
      traceRequestsRef.current.clear();
    },
    [disconnectRunners],
  );

  const makeDraftKey = useCallback(() => {
    draftCounterRef.current += 1;
    return `draft_${Date.now()}_${draftCounterRef.current}`;
  }, []);

  const hydrateMessages = useCallback(
    (messages: SessionMessage[], active?: { turnId: string; assistantId: unknown }): MessageItem[] => {
      const ownsActiveReply = (message: SessionMessage) => Boolean(active && message.role === "assistant" &&
        (message.trace?.turn_id ? message.trace.turn_id === active.turnId :
          (active.assistantId != null && message.id === active.assistantId) ||
          message.events?.some(event => event.turn_id === active.turnId)));
      return messages
        .filter((message) => message.role !== "system")
        // A row with no text, no attachments and no events has nothing to
        // render — it comes out as an empty bubble. Worse, it still counts as
        // a message, so a conversation holding only such a row shows neither
        // a transcript nor the surface's own empty state: the reading
        // companion went blank, the chat page lost its opening suggestions.
        // An explicitly identified active assistant is the live replay
        // destination, including in the interval before its first token.
        .filter(
          (message) =>
            normalizeMessageContent(message.content as unknown).trim() !== "" ||
            (message.attachments?.length ?? 0) > 0 ||
            (Array.isArray(message.events) && message.events.length > 0) || ownsActiveReply(message),
        )
        .map((message) => {
          const raw = normalizeMessageContent(message.content as unknown);
          const attachments = hydrateMessageAttachments(message.attachments);
          const requestSnapshot = hydrateRequestSnapshot(
            message,
            raw,
            attachments,
          );
          return {
            id: message.id,
            role: message.role,
            turnStatus: typeof message.metadata?.turn_status === "string" ? message.metadata.turn_status : undefined,
            turnId: typeof message.metadata?.turn_id === "string" ? message.metadata.turn_id : message.trace?.turn_id ?? undefined,
            content:
              message.role === "assistant"
                ? normalizeMarkdownForDisplay(raw)
                : raw,
            ...(message.role === "assistant"
              ? {
                  // Settled lesson spans use raw text. An active replay without
                  // a cursor must accumulate fresh text without appending to its saved preview.
                  ...(!ownsActiveReply(message) || traceCursor(message.trace) ? { rawContent: raw } : {}),
                  ...(message.metadata?.lesson_units &&
                  typeof message.metadata.lesson_units === "object"
                    ? { lessonUnits: message.metadata.lesson_units as LessonUnitsMeta }
                    : {}),
                  ...(message.metadata?.lesson_figures !== undefined
                    ? { lessonFigures: message.metadata.lesson_figures }
                    : {}),
                  ...(message.metadata?.lesson && typeof message.metadata.lesson === "object"
                    ? { lesson: message.metadata.lesson as LessonStretchMeta }
                    : {}),
                }
              : message.metadata && "lesson_summary" in message.metadata
                ? { lessonContinue: true }
                : {}),
            capability: message.capability || "",
            events: Array.isArray(message.events) ? message.events : [],
            attachments,
            trace: active && ownsActiveReply(message) && !message.trace?.turn_id
              ? { ...message.trace, turn_id: active.turnId } : message.trace,
            parentMessageId:
              message.parent_message_id === undefined
                ? null
                : message.parent_message_id,
            ...(requestSnapshot ? { requestSnapshot } : {}),
            ...(typeof message.metadata?.client_submission_id === "string"
              ? { failedSubmissionId: message.metadata.client_submission_id } : {}),
            ...(message.role === "user" && message.metadata?.orphaned_failed_turn
              ? { orphanedFailedTurn: message.metadata.orphaned_failed_turn }
              : {}),
          };
        });
    },
    [],
  );

  const moveRunner = useCallback((oldKey: string, newKey: string) => {
    if (oldKey === newKey) return;
    const runner = runnersRef.current.get(oldKey);
    if (!runner) return;
    runnersRef.current.delete(oldKey);
    // Until the re-keyed state commits, the screen still names the old key.
    movedKeysRef.current.set(oldKey, newKey);
    runner.key = newKey;
    runnersRef.current.set(newKey, runner);
  }, []);

  const handleRunnerEvent = useCallback(
    (runnerKey: string, event: StreamEvent) => {
      const runner = runnersRef.current.get(runnerKey);
      const effectiveKey = runner?.key || runnerKey;
      const tracked = runner?.companion;
      if (tracked) {
        const bound = tracked.binding;
        const pending = pendingSubmissionIdsRef.current.get(effectiveKey);
        if (!pending || pending.submissionId !== bound.submissionId ||
            tracked.writtenGeneration === null || bound.principal !== recoveryPrincipal() ||
            !matchesCompanionEvent(bound, event)) return;
      }
      // Reading tools ask the reader to act (scroll to a locator, show a mark
      // they just made) by tagging their result metadata. Re-broadcast it as a
      // DOM event so the reader pane can listen without the chat knowing it
      // exists — the same pattern the visualize prompt bridge uses.
      // Not live for this screen: another conversation's turn, or a turn's
      // earlier events replayed by a reload's re-subscribe (seconds, server
      // clock; a second of slack). The chat's document stage only follows
      // live, on-screen actions, so loading a conversation moves nothing.
      const replayedBefore = resubscribedAtRef.current.get(effectiveKey);
      const selectedKey = stateRef.current.selectedKey;
      const unhandledReaderAction = forwardReaderAction(
        event,
        (!selectedKey ||
          selectedKey === effectiveKey ||
          movedKeysRef.current.get(selectedKey) === effectiveKey) &&
          !(replayedBefore && (event.timestamp || 0) < replayedBefore - 1),
      );
      if (unhandledReaderAction && unhandledReaderAction.reader_action !== "switch_tab" &&
          event.session_id && event.turn_id) {
        const { session_id: sessionId, turn_id: turnId } = event;
        const route = readerRouteRef.current;
        if (route === "/chat" || route === `/chat/${sessionId}`) {
          const previous = parkedReader.current;
          if (previous?.sessionId === sessionId && previous.turnId === turnId) {
            previous.actions.push(unhandledReaderAction);
          } else {
            parkedReader.current = { sessionId, turnId, actions: [unhandledReaderAction] };
          }
        }
      }
      if (event.type === "session") {
        const sessionId =
          (event.metadata as { session_id?: string } | undefined)?.session_id ||
          event.session_id ||
          "";
        const turnId =
          (event.metadata as { turn_id?: string } | undefined)?.turn_id ||
          event.turn_id ||
          null;
        if (tracked) {
          if (!sessionId || !turnId ||
              (event.session_id && event.session_id !== sessionId) ||
              (event.turn_id && event.turn_id !== turnId) ||
              (tracked.binding.sessionId && tracked.binding.sessionId !== sessionId) ||
              (tracked.binding.turnId && tracked.binding.turnId !== turnId) ||
              (effectiveKey !== sessionId && runnersRef.current.has(sessionId))) return;
          tracked.binding = { ...tracked.binding, sessionId, sessionKey: sessionId, turnId, phase: "running" };
        }
        if (sessionId) {
          const pendingSubmission = pendingSubmissionIdsRef.current.get(effectiveKey);
          const draftSession = stateRef.current.sessions[effectiveKey];
          const movedIds = pendingSubmission && !draftSession?.sessionId
            ? moveFailedSubmissions(
                pendingSubmission.storageKey,
                sessionId,
                pendingSubmission.visibleSubmissionIds,
              )
            : [];
          if (pendingSubmission && !draftSession?.sessionId &&
              movedIds.length < new Set(pendingSubmission.visibleSubmissionIds).size) {
            notify(i18n.t(
              "Some unsent messages could not be moved into this conversation. Open a new chat to recover them.",
            ), { tone: "error", durationMs: 10_000 });
          }
          if (pendingSubmission) {
            pendingSubmissionIdsRef.current.delete(effectiveKey);
            pendingSubmissionIdsRef.current.set(sessionId, movedIds.includes(pendingSubmission.submissionId)
              ? {
                  ...pendingSubmission,
                  sourceStorageKey: pendingSubmission.storageKey,
                  storageKey: sessionId,
                }
              : pendingSubmission);
          }
          dispatch({
            type: "BIND_SERVER_SESSION",
            submissionId: pendingSubmission?.submissionId,
            key: effectiveKey,
            sessionId,
            turnId,
          });
          moveRunner(effectiveKey, sessionId);
        }
        return;
      }
      if (event.type === "session_meta") {
        // Post-turn metadata push: session state the backend settled during
        // the turn. It writes each value to its store *before* sending this,
        // so applying it here only catches the open client up to what a
        // reload would already show.
        const meta = event.metadata as
          | {
              title?: string;
              mastery_path_id?: string;
              mastery_session_mode?: string;
            }
          | undefined;
        // The tutor can move a conversation between mastery paths mid-turn;
        // without this the composer would keep naming the path it started on.
        if (typeof meta?.mastery_path_id === "string") {
          dispatch({
            type: "SET_MASTERY_PATH_ID",
            key: effectiveKey,
            masteryPathId: meta.mastery_path_id.trim() || null,
          });
        }
        // …and it can change what the conversation is doing. The three mode
        // buttons above the transcript are the learner's only sign of which
        // tools the tutor may reach for, so a switch the tutor made itself has
        // to move them: "I've switched to outline mode" over a header still
        // reading "Study" is the product contradicting itself out loud.
        if (typeof meta?.mastery_session_mode === "string") {
          dispatch({
            type: "SET_MASTERY_SESSION_MODE",
            key: effectiveKey,
            mode: meta.mastery_session_mode.trim() || null,
          });
        }
        const title = String(meta?.title || "").trim();
        if (title) {
          dispatch({
            type: "SET_SESSION_TITLE",
            key: effectiveKey,
            title,
          });
        } else if (!meta?.mastery_path_id) {
          dispatch({ type: "BUMP_SIDEBAR_REFRESH" });
        }
        return;
      }
      if (event.type === "done") {
        const explicitStatus = (event.metadata as { status?: unknown } | undefined)?.status;
        const terminalStatus = explicitStatus === "completed" || explicitStatus === "failed"
          || explicitStatus === "cancelled" || explicitStatus === "rejected" ? explicitStatus : undefined;
        const status = String(
          (event.metadata as { status?: string } | undefined)?.status ||
            "completed",
        );
        if (tracked || runner?.recoveryTurnId) dispatch({ type: "STREAM_EVENT", key: effectiveKey, event });
        if (tracked) {
          const positiveId = (value: unknown) =>
            typeof value === "number" && Number.isSafeInteger(value) && value > 0 ? value : null;
          tracked.binding = { ...tracked.binding,
            phase: status === "completed" || status === "cancelled" ? status : "failed",
            userMessageId: positiveId(event.metadata?.user_message_id),
            assistantMessageId: positiveId(event.metadata?.assistant_message_id) };
          dispatch({ type: "UPDATE_COMPANION", key: effectiveKey, binding: tracked.binding });
        }
        startSlots.current.delete(effectiveKey);
        // DONE identifies a persisted user row. Clear only this submission;
        // earlier failed sends in the same conversation remain recoverable.
        const pendingSubmission = pendingSubmissionIdsRef.current.get(effectiveKey);
        const doneUserMessageId = (event.metadata as {
          user_message_id?: number | string | null;
        } | undefined)?.user_message_id;
        if (pendingSubmission && doneUserMessageId != null) {
          clearFailedSubmission(pendingSubmission.storageKey, pendingSubmission.submissionId);
          if (pendingSubmission.sourceStorageKey) {
            clearFailedSubmission(pendingSubmission.sourceStorageKey, pendingSubmission.submissionId);
          }
        }
        pendingSubmissionIdsRef.current.delete(effectiveKey);
        dispatch({
          type: "STREAM_END",
          key: effectiveKey,
          status: (status as SessionRuntimeStatus) || "completed",
          terminalStatus,
          turnId: event.turn_id || null,
        });
        pendingRegenerateRef.current.delete(effectiveKey);
        pendingResendRef.current.delete(effectiveKey);
        // Hold the WS open briefly so post-turn ``session_meta`` events
        // (e.g. the LLM-generated title for the first user/assistant
        // pair) can still reach us. The backend generates the title
        // before its finally block sends the subscriber sentinel, but
        // the title model can take a couple of seconds — disconnecting
        // synchronously on ``done`` would race that publish.
        if (runner) {
          runner.finished = { turnId: event.turn_id };
          titleTails.current.set(runner, window.setTimeout(() => {
            titleTails.current.delete(runner);
            if (runnersRef.current.get(effectiveKey) === runner) runnersRef.current.delete(effectiveKey);
            runner.client.disconnect();
          }, POST_DONE_DISCONNECT_DELAY_MS));
        }
        // Pick up a title written after this point — see
        // POST_DONE_TITLE_REFRESH_MS.
        window.setTimeout(() => {
          dispatch({ type: "BUMP_SIDEBAR_REFRESH" });
        }, POST_DONE_TITLE_REFRESH_MS);
        // Reconcile optimistic client-side message ids with the
        // server's real ids after the turn finishes. Without this the
        // Edit button (which needs a real id to attach the new branch
        // under) and branch navigation (which keys off real ids) would
        // stay disabled until the user navigates away and back. The
        // backend attaches the persisted ids to the ``done`` event, so
        // this is an in-place swap — refetching the whole session here
        // (the previous approach) re-downloaded, re-normalized, and
        // re-rendered the entire transcript after every turn, freezing
        // the tab for seconds on long conversations.
        const doneMeta = event.metadata as {
          user_message_id?: number;
          assistant_message_id?: number;
          lesson_units?: LessonUnitsMeta;
          lesson_figures?: unknown;
          lesson?: LessonStretchMeta;
        } | null;
        const userMessageId = doneMeta?.user_message_id ?? null;
        const assistantMessageId = doneMeta?.assistant_message_id ?? null;
        // A failed turn can still have persisted its user row. Reconcile its
        // id too, or Resend would treat it as an unsaved optimistic row and
        // submit a duplicate user message on the next attempt.
        if (assistantMessageId != null || userMessageId != null) {
          dispatch({
            type: "RECONCILE_TURN",
            key: effectiveKey,
            turnId: event.turn_id || null,
            userMessageId,
            assistantMessageId,
            lessonUnits: doneMeta?.lesson_units ?? null,
            lessonFigures: doneMeta?.lesson_figures,
            lesson: doneMeta?.lesson ?? null,
          });
          if (assistantMessageId != null) {
            // Compact the trace from the reducer, which sees the just-arrived
            // events that stateRef has not observed yet.
            dispatch({
              type: "SETTLE_MESSAGE_TRACE",
              key: effectiveKey,
              messageId: assistantMessageId,
              turnId: event.turn_id || null,
            });
          }
        } else if (status === "completed") {
          // Older backend without ids on ``done`` — fall back to a refetch.
          const finishedSession = stateRef.current.sessions[effectiveKey];
          const sessionId = finishedSession?.sessionId;
          if (sessionId) {
            loadSessionRef.current?.(sessionId, tracked || runner?.recoveryTurnId ? { revalidate: true } : undefined).catch(() => {
              /* non-fatal — local state remains usable */
            });
          }
        }
        return;
      }
      const terminalError = event.type === "error" &&
        Boolean((event.metadata as { turn_terminal?: boolean } | undefined)?.turn_terminal);
      const reason = terminalError
        ? String((event.metadata as { reason?: string } | undefined)?.reason || "")
        : "";
      const submissionRejected = new Set([
        "start_turn_rejected", "invalid_command", "invalid_json",
        "unsupported_protocol_version", "unknown_message_type",
      ]).has(reason);
      // An admission rejection is not an assistant reply. Keep the
      // placeholder empty so STREAM_END can flag the optimistic user row.
      if (!submissionRejected) {
        dispatch({ type: "STREAM_EVENT", key: effectiveKey, event });
      }
      if (terminalError) {
        if (tracked) {
          tracked.binding = { ...tracked.binding, phase: "failed" };
          dispatch({ type: "UPDATE_COMPANION", key: effectiveKey, binding: tracked.binding });
          if (runner) runner.companion = undefined;
        }
        startSlots.current.delete(effectiveKey);
        // Pre-flight regenerate rejections never mutate server state, so we
        // roll back the optimistic POP_LAST_ASSISTANT/STREAM_START placeholder
        // to keep the transcript in sync with the server.
        if (
          reason === "regenerate_busy" ||
          reason === "regenerate_rejected" ||
          reason === "nothing_to_regenerate" ||
          reason === "start_turn_rejected"
        ) {
          const stash =
            pendingRegenerateRef.current.get(effectiveKey) ??
            pendingResendRef.current.get(effectiveKey);
          if (stash) {
            dispatch({
              type: "RESTORE_ASSISTANT",
              key: effectiveKey,
              message: stash,
            });
          }
        }
        pendingRegenerateRef.current.delete(effectiveKey);
        pendingResendRef.current.delete(effectiveKey);
        // start_turn_rejected happens before the server creates a turn or
        // user row. Other terminal errors are not causal proof that the user
        // row was persisted either; transcript reconciliation uses the
        // client_submission_id stored on that row.
        pendingSubmissionIdsRef.current.delete(effectiveKey);
        const status = String(
          (event.metadata as { status?: string } | undefined)?.status ||
            "failed",
        );
        dispatch({
          type: "STREAM_END",
          key: effectiveKey,
          status: status as SessionRuntimeStatus,
          turnId: event.turn_id || null,
          submissionFailed: submissionRejected,
        });
      }
    },
    [moveRunner],
  );

  const ensureRunner = useCallback(
    (key: string, target?: CompanionTarget, initialTurnId?: string | null, checkpoint?: unknown[]) => {
      const existing = runnersRef.current.get(key);
      if (existing && !existing.finished) {
        const session = stateRef.current.sessions[key];
        if (session && !existing.recoveryTurnId && (!existing.companion || existing.companion.binding.turnId === session.activeTurnId)) {
          existing.client.setResumeState(session.activeTurnId, session.lastSeq);
        }
        if (!existing.client.connected) existing.client.connect();
        return existing;
      }
      const generation = runtimeGeneration.current;
      const workspace = activeWorkspaceId();
      const principal = recoveryPrincipal();
      const matchesTitleTail = (event: StreamEvent) =>
        titleTails.current.has(record) && principal === recoveryPrincipal() && workspace === activeWorkspaceId() &&
        event.session_id === record.key && !!record.finished?.turnId &&
        event.turn_id === record.finished.turnId &&
        (!event.metadata?.session_id || event.metadata.session_id === record.key);
      const record: SessionRunner = {
        recoveryTurnId: initialTurnId ?? undefined,
        ...(target ? { scope: { principal: target.principal, rawWorkspace: target.rawWorkspace, workspace: target.workspace } } : {}),
        key,
        client: new UnifiedTurnClient(
          (event) => {
            if (generation !== runtimeGeneration.current) return;
            if (record.finished) {
              const title = event.metadata?.title;
              if (event.type === "session_meta" && matchesTitleTail(event) && typeof title === "string" && title.trim()) {
                dispatch({ type: "SET_SESSION_TITLE", key: record.key, title: title.trim() });
              }
              return;
            }
            if (runnersRef.current.get(record.key) === record) handleRunnerEvent(record.key, event);
          },
          () => {
            if (generation !== runtimeGeneration.current || runnersRef.current.get(record.key) !== record) return;
            const session = stateRef.current.sessions[record.key];
            if (session?.isStreaming) {
              if (
                hasPendingAskUserInMessages(
                  session.messages,
                  session.activeTurnId,
                )
              ) {
                return;
              }
              const tracked = record.companion;
              if (tracked && tracked.writtenGeneration === null) return;
              if (tracked) {
                tracked.binding = { ...tracked.binding, phase: "unknown" };
                dispatch({ type: "UPDATE_COMPANION", key: record.key, binding: tracked.binding });
              }
              if (!tracked) dispatch({
                type: "STREAM_END",
                key: record.key,
                status: "failed",
                errorMessage: i18n.t("Connection lost while generating. Please retry your message."),
              });
              // Surface the disconnect to the user. The WS client already
              // logs to console — we add a toast so non-debugging users
              // don't see streaming silently flatline.
              notify(
                i18n.t(
                  "Connection lost while generating. Please retry your message.",
                ),
                {
                  tone: "error",
                  durationMs: 6000,
                },
              );
            }
          },
          {
            scope: target,
            acceptsStream: event => {
              if (generation !== runtimeGeneration.current) return false;
              if (record.finished) {
                // Consume the old turn's ordered suffix on its own cursor.
                // Only its addressed title may reach shared session state.
                return event.type !== "active_turn_info" && matchesTitleTail(event);
              }
              if (runnersRef.current.get(record.key) !== record) return false;
              if (record.recoveryTurnId) {
                if (event.turn_id !== record.recoveryTurnId) return false;
                if (event.type === "active_turn_info") return true;
                if (event.session_id && event.session_id !== record.key) return false;
                if (event.type === "session" && (
                  (event.metadata?.turn_id && event.metadata.turn_id !== record.recoveryTurnId) ||
                  (event.metadata?.session_id && event.metadata.session_id !== record.key))) return false;
              }
              const tracked = record.companion;
              if (!tracked) return true;
              const bound = tracked.binding;
              if (tracked.writtenGeneration === null || bound.principal !== recoveryPrincipal() ||
                  bound.rawWorkspace !== activeWorkspaceId() ||
                  pendingSubmissionIdsRef.current.get(record.key)?.submissionId !== bound.submissionId) return false;
              if (event.type === "active_turn_info") return !!bound.turnId && event.turn_id === bound.turnId;
              if (!bound.turnId && tracked.writtenGeneration !== record.client.openGeneration) return false;
              if (event.source === "transport" && event.type === "error" && bound.turnId &&
                  event.turn_id !== bound.turnId) return false;
              return matchesCompanionEvent(bound, event);
            },
            onGenerationLost: target ? () => {
              const tracked = record.companion;
              if (generation !== runtimeGeneration.current || runnersRef.current.get(record.key) !== record ||
                  !tracked || tracked.writtenGeneration === null || tracked.binding.turnId) return;
              tracked.binding = { ...tracked.binding, phase: "unknown" };
              dispatch({ type: "UPDATE_COMPANION", key: record.key, binding: tracked.binding });
              // Recovery can read an existing session. An unbound first draft
              // has no native destination to subscribe to until BIND is seen.
              if (tracked.binding.sessionId) {
                void loadSessionRef.current?.(tracked.binding.sessionId, { revalidate: true }).catch(() => {});
              }
            } : undefined,
          },
        ),
      };
      runnersRef.current.set(key, record);
      const session = stateRef.current.sessions[key];
      if (initialTurnId) {
        const prefix = Array.isArray(checkpoint) && checkpoint.length
          ? decodeTurnCheckpoint(checkpoint, key, initialTurnId) : [];
        if (prefix.length) {
          for (const event of prefix) handleRunnerEvent(key, event);
          record.client.setResumeState(initialTurnId, prefix.length);
        } else {
          record.client.send({ type: "subscribe_turn", turn_id: initialTurnId, after_seq: 0 });
        }
      } else if (!existing?.finished && initialTurnId !== null && session?.activeTurnId) {
        record.client.setResumeState(session.activeTurnId, session.lastSeq);
      }
      record.client.connect();
      return record;
    },
    [handleRunnerEvent],
  );

  const sendThroughRunner = useCallback(
    async function dispatchToRunner(
      key: string,
      msg: ChatMessage | ClientCommand,
      options: { awaitAck?: boolean; attempt?: number; owner?: SessionRunner;
        guarded?: { runner: SessionRunner; current: () => boolean };
      } = {},
    ): Promise<boolean> {
      const attempt = options.attempt ?? 0;
      if (options.owner && runnersRef.current.get(key) !== options.owner) return false;
      if (options.guarded && !options.guarded.current()) return Promise.resolve(false);
      if (!options.guarded && attempt > 0 && !stateRef.current.sessions[key]?.isStreaming) {
        return Promise.resolve(false);
      }
      const previous = runnersRef.current.get(key);
      const newTurn = msg.type === "start_turn" || msg.type === "message" || msg.type === "regenerate";
      const replaceReadOwner = !options.guarded && newTurn && previous?.recoveryTurnId;
      if (replaceReadOwner && !previous.finished) {
        runnersRef.current.delete(key);
        previous.client.disconnect();
      }
      const runner = options.guarded?.runner ?? ensureRunner(key, undefined, replaceReadOwner ? null : undefined);
      // The transport owns reconnection and queues durable replies. Local
      // connection retries must not end this already-running turn (#1648).
      if (options.awaitAck) {
        return runner.client.sendAwaitingAck(msg as ClientCommand);
      }
      if (!runner.client.connected) {
        if (attempt >= SUBMIT_CONNECT_RETRY_LIMIT) {
          if (options.guarded) return Promise.resolve(false);
          if ("client_submission_id" in msg &&
              pendingSubmissionIdsRef.current.get(key)?.submissionId === msg.client_submission_id) {
            pendingSubmissionIdsRef.current.delete(key);
          }
          console.error("WebSocket failed to connect after retries");
          dispatch({
            type: "STREAM_END",
            key,
            status: "failed",
            errorMessage: i18n.t(
              "Couldn't reach the server. Please check your connection and retry.",
            ),
            // The start_turn command never left this tab — mark the turn
            // as an unsent submission rather than a failed assistant
            // reply (#1594).
            submissionFailed: true,
          });
          // Surfaces the dead-after-N-retries case (different code path
          // from the close-while-streaming handler above). Same user
          // mental model, so same toast copy.
          notify(
            i18n.t(
              "Couldn't reach the server. Please check your connection and retry.",
            ),
            {
              tone: "error",
              durationMs: 6000,
            },
          );
          return Promise.resolve(false);
        }
        return new Promise<boolean>((resolve) => {
          const timerId = setTimeout(() => {
            retryTimersRef.current.delete(timerId);
            resolve(
              dispatchToRunner(key, msg, { ...options, owner: runner, attempt: attempt + 1 }),
            );
          }, SUBMIT_CONNECT_RETRY_INTERVAL_MS);
          retryTimersRef.current.set(timerId, () => { clearTimeout(timerId); resolve(false); });
        });
      }
      if (options.guarded) {
        const guard = options.guarded.current;
        const written = runner.client.sendIfOpen(msg, () => {
          if (!guard() || !runner.companion) return false;
          runner.companion.writtenGeneration = runner.client.openGeneration;
          return true;
        });
        if (!written && runner.companion) runner.companion.writtenGeneration = null;
        return written;
      }
      runner.client.send(msg);
      return Promise.resolve(true);
    },
    [ensureRunner],
  );

  /** Select a session we already hold in memory, if we do.
   *
   *  Lets a caller paint a previously-opened conversation immediately and
   *  refresh it in the background (``loadSession`` with ``revalidate``),
   *  rather than blanking the view behind a spinner for a round-trip whose
   *  result it usually already has. */
  const showCachedSession = useCallback((sessionId: string) => {
    const cached = stateRef.current.sessions[sessionId];
    if (!cached?.messages.length) return false;
    if (stateRef.current.selectedKey !== sessionId) navigationEpoch.current++;
    dispatch({ type: "SELECT_SESSION", key: sessionId });
    return true;
  }, []);

  const releaseMessageTrace = useCallback((sessionId: string, messageId: number) => {
    const key = `${sessionId}:${messageId}`;
    traceRequestsRef.current.get(key)?.abort();
    traceRequestsRef.current.delete(key);
    const preview = traceCacheRef.current.release(key);
    if (!preview) return;
    dispatch({
      type: "SET_MESSAGE_TRACE",
      key: sessionId,
      messageId,
      events: preview.events,
      trace: preview.metadata ?? {},
    });
  }, []);

  const loadMessageTrace = useCallback(
    async (sessionId: string, messageId: number) => {
      const key = `${sessionId}:${messageId}`;
      if (traceCacheRef.current.has(key) || traceRequestsRef.current.has(key)) return;
      const session = stateRef.current.sessions[sessionId];
      if (!session || session.isStreaming || session.status === "running") return;
      const message = session.messages.find(
        (item) => item.id === messageId && item.role === "assistant",
      );
      if (!message?.trace?.turn_id) return;
      // Already holding the whole thing — the turn that just finished keeps
      // its events. Fetching would replace them with an identical list and
      // repaint the trace for nothing.
      if (
        !message.trace.truncated &&
        (message.events?.length ?? 0) >= (message.trace.total ?? 0)
      ) {
        return;
      }

      const controller = new AbortController();
      traceRequestsRef.current.set(key, controller);
      try {
        const events: StreamEvent[] = [];
        let afterSeq = 0;
        let page: MessageTracePage | null = null;
        for (let pageCount = 0; pageCount < 1000; pageCount += 1) {
          page = await getMessageTrace(
            sessionId,
            messageId,
            afterSeq,
            controller.signal,
          );
          if (controller.signal.aborted) return;
          events.push(...page.events);
          if (page.complete || page.next_seq == null) break;
          if (page.next_seq <= afterSeq) return;
          afterSeq = page.next_seq;
        }
        if (!page || controller.signal.aborted) return;
        const metadata: MessageTraceMetadata = {
          turn_id: page.turn_id,
          total: page.total,
          last_seq: page.last_seq,
          truncated: false,
          // The turn's span is measured over the whole stream and the trace
          // pages do not carry it, so dropping it here left the duration to be
          // re-derived from whatever events came back — and a turn that read
          // "11s" while collapsed read "12s" the moment it was opened.
          ...(typeof message.trace.started_at === "number"
            ? { started_at: message.trace.started_at }
            : {}),
          ...(typeof message.trace.ended_at === "number"
            ? { ended_at: message.trace.ended_at }
            : {}),
        };
        const preview = compactTracePreview(message.events ?? []);
        const evicted = traceCacheRef.current.retain(key, {
          events: preview.events,
          metadata: message.trace,
        });
        for (const [evictedKey, snapshot] of evicted) {
          const [evictedSession, evictedMessage] = evictedKey.split(":");
          dispatch({
            type: "SET_MESSAGE_TRACE",
            key: evictedSession,
            messageId: Number(evictedMessage),
            events: snapshot.events,
            trace: snapshot.metadata ?? {},
          });
        }
        dispatch({
          type: "SET_MESSAGE_TRACE",
          key: sessionId,
          messageId,
          events,
          trace: metadata,
        });
      } catch (reason) {
        if (!(reason instanceof DOMException && reason.name === "AbortError")) {
          console.warn("Failed to load message trace", reason);
        }
      } finally {
        if (traceRequestsRef.current.get(key) === controller) {
          traceRequestsRef.current.delete(key);
        }
      }
    },
    [],
  );

  const readSession = useCallback(
    async (
      sessionId: string,
      options?: { signal?: AbortSignal; revalidate?: boolean; observing?: () => boolean },
    ) => {
      const generation = runtimeGeneration.current;
      const recovering = runnersRef.current.get(sessionId);
      const recoveryBinding = recovering?.companion?.binding;
      const wasFinished = recovering?.finished;
      const cachedBinding = !recovering?.scope ? stateRef.current.sessions[sessionId]?.companionBinding : undefined;
      const priorBinding = recoveryBinding ?? cachedBinding;
      const savedDocumentChangeCount = stateRef.current.sessions[sessionId]?.savedDocumentChangeCount;
      const pendingDocumentAtLoad = pendingDocumentCheckpoint(sessionId);
      const pendingBooksAtLoad = pendingDocumentBookmarks(sessionId);
      const session = await getSession(sessionId, options?.signal,
        !recovering && !options?.revalidate && !options?.observing);
      if (options?.signal?.aborted || generation !== runtimeGeneration.current) return;
      const key = session.session_id || session.id;
      const liveOwner = runnersRef.current.get(key);
      if (options?.observing && (key !== sessionId || !options.observing() ||
          liveOwner !== recovering || startSlots.current.has(key) ||
          pendingSubmissionIdsRef.current.has(key) || liveOwner?.client.hasPendingCommands)) return;
      if (cachedBinding && (key !== sessionId || recovering !== liveOwner ||
          stateRef.current.sessions[key]?.companionBinding !== cachedBinding ||
          recoveryPrincipal() !== cachedBinding.principal || activeWorkspaceId() !== cachedBinding.rawWorkspace)) return;
      // A delayed read belongs to the runner/submission it observed at request
      // time. A reducer-only guard would still let it subscribe a successor.
      if ((recovering?.scope || liveOwner?.scope) && (key !== sessionId ||
          liveOwner !== recovering || liveOwner?.companion?.binding !== recoveryBinding ||
          liveOwner?.finished !== wasFinished || liveOwner?.scope?.principal !== recoveryPrincipal() ||
          liveOwner?.scope?.rawWorkspace !== activeWorkspaceId())) return;
      if ((recovering?.recoveryTurnId || liveOwner?.recoveryTurnId) &&
          (liveOwner !== recovering || liveOwner?.finished !== wasFinished || key !== sessionId)) return;
      const activeTurn = Array.isArray(session.active_turns)
        ? session.active_turns[0]
        : undefined;
      const activeTurnId = activeTurn?.turn_id || activeTurn?.id || "";
      if (activeTurn && (!activeTurnId || (activeTurn.session_id && activeTurn.session_id !== key))) return;
      // A lagging summary cannot reopen the same recovery subscription
      // after its own DONE. Later reads can still supply the missing rows.
      if (options?.revalidate && wasFinished && activeTurnId && activeTurnId === recovering?.recoveryTurnId) return;
      const previousTurn = priorBinding?.turnId ?? recovering?.recoveryTurnId;
      if (activeTurnId && (priorBinding || previousTurn) && activeTurnId !== previousTurn) {
        if (options?.revalidate && recovering && !wasFinished) return;
        // The decision comes from the verified active ID, even after the
        // earlier runner retired and only the selected snapshot remains.
        if (recovering && !recovering.finished) {
          runnersRef.current.delete(key);
          recovering.client.disconnect();
        }
        if (priorBinding && pendingSubmissionIdsRef.current.get(key)?.submissionId === priorBinding.submissionId) {
          pendingSubmissionIdsRef.current.delete(key);
        }
      }
      let recoveredMessages: MessageItem[] | undefined;
      if (recoveryBinding?.phase === "unknown" && recovering && !activeTurn) {
        if (runnersRef.current.get(sessionId) !== recovering ||
            recovering.companion?.binding !== recoveryBinding || key !== sessionId) return;
        const users = (session.messages ?? []).filter(row => row.role === "user" &&
          row.metadata?.client_submission_id === recoveryBinding.submissionId);
        const replies = (session.messages ?? []).filter(row => row.role === "assistant" &&
          row.parent_message_id === users[0]?.id && row.trace?.turn_id &&
          (!recoveryBinding.turnId || row.trace.turn_id === recoveryBinding.turnId));
        if (users.length !== 1 || replies.length !== 1) return;
        const reply = replies[0];
        const turnId = reply.trace!.turn_id!;
        const terminal = reply.events?.find(event => event.type === "done" && event.turn_id === turnId);
        const status = terminal?.metadata?.status;
        const proof: CompanionBinding = {
          ...recoveryBinding, turnId, userMessageId: users[0].id, assistantMessageId: reply.id,
          phase: status === "completed" || status === "cancelled" || status === "failed" ? status : "unknown",
        };
        recovering.companion.binding = proof;
        dispatch({ type: "UPDATE_COMPANION", key, binding: proof });
        recoveredMessages = hydrateMessages(session.messages ?? []);
        if (proof.phase !== "unknown" || hasNewerSelectedTurn(recoveredMessages,
            normalizeSelectedBranches(session.preferences?.selected_branches), proof)) {
          pendingSubmissionIdsRef.current.delete(key);
          runnersRef.current.delete(key);
          recovering.client.disconnect();
        }
      }
      if (options?.revalidate) {
        // Background refresh of a session already on screen. Drop the whole
        // snapshot — data *and* the re-subscribe below — once a turn is live
        // locally: this tab is already receiving that turn's events, so
        // re-subscribing from ``after_seq: 0`` would replay them on top of
        // what we have, and the snapshot predates the turn anyway.
        const local = stateRef.current.sessions[key];
        if (!local || ((local.isStreaming || local.status === "running") && recoveryBinding?.phase !== "unknown")) return;
      }
      if (options?.observing && activeTurnId && liveOwner && !wasFinished &&
          !liveOwner.recoveryTurnId && !liveOwner.companion) {
        // A rejected local start can leave an idle writer socket. Give the
        // discovered turn its own replay cursor, preserving the retained send.
        runnersRef.current.delete(key);
        liveOwner.client.disconnect();
      }
      traceCacheRef.current.clear();
      const ownerTurn = !liveOwner?.finished ? liveOwner?.recoveryTurnId : undefined;
      const historyTurn = activeTurnId || ownerTurn;
      const cachedSession = stateRef.current.sessions[key];
      const cachedAssistant = ownerTurn && cachedSession?.recoveryTurnId === ownerTurn
        ? cachedSession.messages[streamAssistantIndex(cachedSession)] : undefined;
      const messages = recoveredMessages ?? hydrateMessages(session.messages ?? [], historyTurn ? {
        turnId: historyTurn,
        assistantId: (activeTurn && "assistant_message_id" in activeTurn ? activeTurn.assistant_message_id : undefined) ??
          (historyTurn === ownerTurn ? cachedAssistant?.id : undefined),
      } : undefined);
      const loadedWorkspaceMode = normalizeWorkspaceMode(
        session.preferences?.workspace_mode,
        session.preferences?.capability,
      );
      const replyLanguageOverride = isResponseLanguage(
        session.preferences?.reply_language_override,
      )
        ? session.preferences.reply_language_override
        : null;
      // A stored `running` is only believable while it is recent — see
      // `resolveLoadedRunStatus`. A turn the backend never got to close out
      // (crash, restart) would otherwise open the conversation into a
      // permanent "answering" state: Stop instead of Send, with no stream to
      // stop and no way back except starting a new conversation.
      const storedStatus = activeTurn?.status ?? session.status ?? (activeTurn ? "running" : "idle");
      const latestActivity = Math.max(Number(session.updated_at) || 0, Number(activeTurn?.updated_at) || 0);
      const loadedStatus = resolveLoadedRunStatus(
        storedStatus === "queued" ? "running" : storedStatus,
        latestActivity * 1_000,
        Date.now(),
        readStoredChatResponseTimeout() * 1000,
      );
      // Restore every pending submission. A matching client_submission_id on
      // a persisted user row is the only evidence that this particular send
      // was accepted; equal text from another tab is not enough.
      let restoredMessages = messages;
      let restoredStatus = loadedStatus;
      const pendingRecords = readFailedSubmissions(key).filter(record => {
        if (!serverContainsFailedSubmission(session.messages ?? [], record)) return true;
        clearFailedSubmission(key, record.submissionId);
        return false;
      });
      // A background refresh must reconcile pending records exactly like a
      // foreground load; otherwise they vanish until the next full reload.
      if (loadedStatus !== "running") {
        for (const failedRecord of pendingRecords) {
          restoredMessages = [
            ...restoredMessages,
            restoredFailedMessage(
              failedRecord,
              tipMessageId(buildVisiblePath(
                restoredMessages,
                normalizeSelectedBranches(session.preferences?.selected_branches),
              ).messages),
            ),
          ];
          restoredStatus = "failed";
        }
      }
      if (loadedStatus !== "running") {
        for (const local of stateRef.current.sessions[key]?.messages ?? []) {
          if (!local.failedSubmission || !local.failedSubmissionNotSaved ||
              !local.failedSubmissionId ||
              serverContainsFailedSubmission(session.messages ?? [], { submissionId: local.failedSubmissionId }) ||
              restoredMessages.some(message => message.failedSubmissionId === local.failedSubmissionId)) continue;
          restoredMessages = [...restoredMessages, {
            ...local,
            parentMessageId: tipMessageId(buildVisiblePath(
              restoredMessages,
              normalizeSelectedBranches(session.preferences?.selected_branches),
            ).messages),
          }];
          restoredStatus = "failed";
        }
      }
      const ownerAtLoad = runnersRef.current.get(key);
      const startRecovery = activeTurnId && (!ownerAtLoad || ownerAtLoad.finished) &&
        (loadedStatus === "running" || loadedStatus === "waiting_input");
      const pendingDocument = pendingDocumentCheckpoint(key);
      const queuedDocument = pendingDocument === undefined ? pendingDocumentAtLoad : pendingDocument;
      const legacyDocument = validSavedDocument(session.preferences?.document_session);
      dispatch({
        type: options?.revalidate ? "REVALIDATE_SESSION" : "LOAD_SESSION",
        recoveryTurnId: startRecovery ? activeTurnId : !ownerAtLoad?.finished ? ownerAtLoad?.recoveryTurnId : undefined,
        key,
        sessionId: key,
        serverActivity: { updated_at: session.updated_at, active_turn_id: activeTurnId || null },
        preserveBranchView: !!options?.observing,
        title: session.title || "",
        messages: restoredMessages,
        activeTurnId: activeTurn?.turn_id || activeTurn?.id || null,
        status: restoredStatus,
        serverStatus: loadedStatus,
        tools: Array.isArray(session.preferences?.tools)
          ? session.preferences.tools
          : [],
        // Old sessions stored Reading/Mastery as the capability itself. Once
        // promoted to a workspace mode, that value means the default Chat
        // action rather than a hidden legacy entry in the action picker.
        capability:
          session.preferences?.capability === loadedWorkspaceMode
            ? null
            : session.preferences?.capability || null,
        workspaceMode: loadedWorkspaceMode,
        knowledgeBases: Array.isArray(session.preferences?.knowledge_bases)
          ? session.preferences.knowledge_bases
          : [],
        llmSelection: asLLMSelection(session.preferences?.llm_selection),
        masteryPathId:
          typeof session.preferences?.mastery_path_id === "string"
            ? session.preferences.mastery_path_id
            : null,
        masterySessionMode:
          typeof session.preferences?.mastery_session_mode === "string"
            ? session.preferences.mastery_session_mode
            : null,
        // The server is the truth for which course a conversation belongs to:
        // it is set from the launch URL, from the composer's pill, and from the
        // sidebar's "move to course", and every one of those writes here.
        workspaceId: session.preferences?.workspace_id || null,
        courseId:
          typeof session.preferences?.course_id === "string"
            ? session.preferences.course_id
            : "",
        personaSelection:
          typeof session.preferences?.persona === "string"
            ? session.preferences.persona
            : "",
        resourceSelection: {
          skills: asStringArray(session.preferences?.skills),
          mcp: asStringArray(session.preferences?.mcp),
        },
        // Historical `preferences.language` is only the last turn's account
        // default. The dedicated selector is the durable conversation choice.
        language: replyLanguageOverride ?? readStoredResponseLanguage(),
        replyLanguageOverride,
        lessonMode: session.preferences?.lesson_mode === true,
        learningExperience: session.preferences?.learning_experience,
        savedDocument: queuedDocument === undefined ? legacyDocument : queuedDocument,
        savedDocuments: {
          ...(legacyDocument ? { [legacyDocument.material_id]: legacyDocument } : {}),
          ...validSavedDocuments(session.preferences?.document_sessions),
          ...pendingBooksAtLoad,
          ...pendingDocumentBookmarks(key),
        },
        hasDocumentSources: Array.isArray(session.preferences?.document_sources?.sources) &&
          session.preferences.document_sources.sources.length > 0,
        savedDocumentChangeCount,
        selectedBranches: normalizeSelectedBranches(
          session.preferences?.selected_branches,
        ),
      });
      if (startRecovery) {
        // Every new read owner starts with this response's ID. A cached
        // unanswered card must never seed the successor's first socket.
        if (loadedStatus === "waiting_input") resumedParkedTurnsRef.current.add(`${key}:${activeTurnId}`);
        ensureRunner(key, undefined, activeTurnId,
          loadedStatus === "running" ? activeTurn?.checkpoint_events : undefined);
      } else if (activeTurnId && recovering && !wasFinished && activeTurnId === recoveryBinding?.turnId &&
          (loadedStatus === "running" || loadedStatus === "waiting_input")) {
        const stillOwned = () => runtimeGeneration.current === generation &&
          runnersRef.current.get(key) === recovering && recovering.companion?.binding === recoveryBinding &&
          !recovering.finished && recoveryBinding.principal === recoveryPrincipal() &&
          recoveryBinding.rawWorkspace === activeWorkspaceId();
        if (stillOwned()) {
          // A closed qualified socket resumes this exact cursor on open. Do
          // not queue a later subscription against whichever runner owns key.
          recovering.client.setResumeState(activeTurnId, 0);
          recovering.client.connect();
          recovering.client.sendIfOpen({ type: "subscribe_turn", turn_id: activeTurnId, after_seq: 0 }, stillOwned);
        }
      } else if (activeTurnId && loadedStatus === "running") {
        // Reached on a revalidate too, when the turn is live on the server but
        // not in this tab (started in another tab, or our socket dropped) —
        // that is exactly the case that still needs a subscribe. A turn we
        // just judged stale is not one of them: subscribing would open a
        // socket for a turn that will never speak again.
        resubscribedAtRef.current.set(key, Date.now() / 1000);
        sendThroughRunner(key, {
          type: "subscribe_turn",
          turn_id: activeTurnId,
          after_seq: 0,
        });
      } else if (activeTurnId && loadedStatus === "waiting_input") {
        // A parked turn still owns the conversation's lease, and its ask_user
        // card only lives in the live event stream: nothing about the pause is
        // persisted as a message until the turn settles. Without a
        // resubscribe, a reload loses the card while the turn keeps waiting —
        // the user can neither answer nor send, and only a backend restart
        // recovers the conversation. Send through the client's durable queue
        // rather than ``sendThroughRunner``: its retry gate drops a command
        // for a session that is not streaming, and a parked turn is exactly
        // that. Once per turn per tab is enough; the reducer de-duplicates a
        // replayed stream anyway.
        const resumeKey = `${key}:${activeTurnId}`;
        if (!resumedParkedTurnsRef.current.has(resumeKey)) {
          resumedParkedTurnsRef.current.add(resumeKey);
          resubscribedAtRef.current.set(key, Date.now() / 1000);
          ensureRunner(key).client.send({
            type: "subscribe_turn",
            turn_id: activeTurnId,
            after_seq: 0,
          });
        }
      }
      return messages;
    },
    [ensureRunner, hydrateMessages, sendThroughRunner],
  );

  const loadSession = useCallback(async (sessionId: string, options?: {
    signal?: AbortSignal; revalidate?: boolean;
  }) => {
    if (options?.revalidate) return readSession(sessionId, options);
    const request = Symbol();
    navigationEpoch.current++;
    selectingSessions.current.add(request);
    try {
      return await readSession(sessionId, options);
    } finally {
      selectingSessions.current.delete(request);
    }
  }, [readSession]);

  useLayoutEffect(() => {
    loadSessionRef.current = loadSession;
  }, [loadSession]);

  const selectedSessionId = state.selectedKey ? state.sessions[state.selectedKey]?.sessionId : null;
  useEffect(() => {
    const route = routePublisher?.route;
    if (!route || !selectedSessionId || route.sessionKey !== selectedSessionId) return;
    const sessionId = selectedSessionId;
    const { pathname, rawWorkspace } = route;
    let request: AbortController | null = null;
    let disposed = false;

    async function observe() {
      const principal = recoveryPrincipal();
      const generation = runtimeGeneration.current;
      const current = () => !disposed && recoveryPrincipal() === principal &&
        runtimeGeneration.current === generation && stateRef.current.selectedKey === sessionId &&
        window.location.pathname === pathname && activeWorkspaceId() === rawWorkspace;
      if (request || !principal || document.visibilityState === "hidden" || !current()) return;
      const controller = new AbortController();
      request = controller;
      const deadline = window.setTimeout(() => controller.abort(), 8_000);
      const observing = () => current() && !controller.signal.aborted;
      try {
        const activity = await getSessionActivity(sessionId, controller.signal);
        if (!observing()) return;
        const local = stateRef.current.sessions[sessionId];
        if (!local) return;
        const runner = runnersRef.current.get(sessionId);
        if (!activity) {
          if (local.sessionUnavailable) return;
          runnersRef.current.delete(sessionId);
          runner?.client.disconnect();
          for (const [tail, timer] of titleTails.current) {
            if (tail.key !== sessionId) continue;
            window.clearTimeout(timer);
            titleTails.current.delete(tail);
            tail.client.disconnect();
          }
          for (const [key, trace] of traceRequestsRef.current) {
            if (!key.startsWith(`${sessionId}:`)) continue;
            trace.abort();
            traceRequestsRef.current.delete(key);
          }
          traceCacheRef.current.clear();
          startSlots.current.delete(sessionId);
          pendingSubmissionIdsRef.current.delete(sessionId);
          pendingRegenerateRef.current.delete(sessionId);
          pendingResendRef.current.delete(sessionId);
          dispatch({ type: "SESSION_UNAVAILABLE", key: sessionId });
          return;
        }
        // Active local turns already have an ordered event stream. Polling
        // only discovers new work and revalidates an idle transcript.
        if (local.isStreaming || startSlots.current.has(sessionId) ||
            (!runner?.finished && runner?.recoveryTurnId === activity.active_turn_id)) return;
        const loaded = local.serverActivity;
        if (loaded?.updated_at === activity.updated_at && loaded.active_turn_id === activity.active_turn_id) return;
        await readSession(sessionId, { signal: controller.signal, revalidate: true, observing });
      } catch {
        // A network failure is not a permission change. The next visible
        // check retries without discarding the transcript or local draft.
      } finally {
        window.clearTimeout(deadline);
        request = null;
      }
    }

    const visibilityChanged = () => {
      if (document.visibilityState === "hidden") request?.abort();
      else void observe();
    };
    const timer = window.setInterval(() => void observe(), 3_000);
    window.addEventListener("focus", observe);
    window.addEventListener("online", observe);
    document.addEventListener("visibilitychange", visibilityChanged);
    return () => {
      disposed = true;
      request?.abort();
      window.clearInterval(timer);
      window.removeEventListener("focus", observe);
      window.removeEventListener("online", observe);
      document.removeEventListener("visibilitychange", visibilityChanged);
    };
  }, [readSession, routePublisher, selectedSessionId]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const current = state.selectedKey
      ? state.sessions[state.selectedKey]
      : null;
    writeStoredActiveSessionId(current?.sessionId ?? null);
  }, [state.selectedKey, state.sessions]);

  useEffect(() => {
    if (typeof window === "undefined") return;

    const syncLanguage = (language: string | null | undefined) => {
      dispatch({
        type: "SET_LANGUAGE",
        lang: resolveResponseLanguage(language, readStoredResponseLanguage()),
      });
    };
    const onResponseLanguage = (event: Event) => {
      const detail = (event as CustomEvent<{ language?: string }>).detail;
      syncLanguage(detail?.language);
    };
    const onStorage = (event: StorageEvent) => {
      if (event.key === RESPONSE_LANGUAGE_STORAGE_KEY)
        syncLanguage(event.newValue);
    };

    window.addEventListener(RESPONSE_LANGUAGE_EVENT, onResponseLanguage);
    window.addEventListener("storage", onStorage);
    return () => {
      window.removeEventListener(RESPONSE_LANGUAGE_EVENT, onResponseLanguage);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  // URL is now the source of truth for session loading.
  // Initialize a draft session, restoring first-message failures before a
  // server session ID exists. A page with a URL-selected session still wins.
  //
  // React flushes a child's effects before its parent's, so any page under
  // this provider has already picked and configured its session by the time
  // this runs — a plain NEW_SESSION here would throw that away (it is what
  // used to silently drop ``/chat?capability=…&mastery_path_id=…``). The
  // reducer decides on live state; this only supplies the key it may need.
  useEffect(() => {
    if (typeof window === "undefined") return;
    dispatch({
      type: "ENSURE_DRAFT_SESSION",
      key: makeDraftKey(),
      failedRecords: readFailedSubmissions(draftFailedSubmissionKey()),
    });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Idle recovery: if a streaming session receives no events for the
  // configured window (default 180s, set in Settings > Network), re-subscribe
  // from the last sequence. A quiet stream is not terminal: long research
  // calls can emit nothing for minutes, while a dropped browser connection
  // leaves the backend turn alive with replayable events.
  useEffect(() => {
    const CHECK_INTERVAL_MS = 10_000;

    const timer = setInterval(() => {
      const timeoutSeconds = readStoredChatResponseTimeout();
      const idleTimeoutMs = timeoutSeconds * 1000;
      const current = stateRef.current;
      for (const [key, session] of Object.entries(current.sessions)) {
        const decision = decideIdleTurnRecovery({
          isStreaming: session.isStreaming,
          hasPendingUserInput: hasPendingAskUserInMessages(
            session.messages,
            session.activeTurnId,
          ),
          activeTurnId: session.activeTurnId,
          lastSeq: session.lastSeq,
          updatedAt: session.updatedAt,
          now: Date.now(),
          idleTimeoutMs,
        });
        if (decision.kind === "none") continue;

        if (decision.kind === "resubscribe") {
          // Avoid retrying on every watchdog tick while the re-subscription is
          // opening. The next event will replace this timestamp naturally.
          dispatch({ type: "STREAM_TOUCH", key });
          sendThroughRunner(key, decision.message);
          continue;
        }

        // A local timeout cannot invent a terminal state. Mark the session as
        // observed so the runtime/session reconciliation path can query the
        // authoritative turn once the server supplies its id.
        dispatch({ type: "STREAM_TOUCH", key });
      }
    }, CHECK_INTERVAL_MS);

    return () => clearInterval(timer);
  }, [sendThroughRunner]);

  const invokeSendMessage = useCallback(
    async (
      content: string,
      attachments?: OutgoingAttachment[],
      config?: Record<string, unknown>,
      notebookReferences?: NotebookReferencePayload[],
      historyReferences?: HistoryReferencePayload,
      options?: SendMessageOptions,
      questionNotebookReferences?: QuestionNotebookReferencePayload,
      persona?: string,
      memoryReferences?: MemoryReferencePayload,
      companion?: { input: CompanionStart; binding: CompanionBinding; runner: SessionRunner;
        current: () => boolean },
    ) => {
      const generation = runtimeGeneration.current;
      const msgAttachments = attachments?.map((a) => ({
        type: a.type,
        filename: a.filename,
        base64: a.base64,
        url: a.url,
        mime_type: a.mime_type,
        // Minted here, not by the server, so the message on screen knows the
        // id its file is stored under (`{id}_{filename}`) from the moment it
        // is sent: "Open in document view" needs it before any reload.
        id: a.id || randomUuid().replace(/-/g, "").slice(0, 12),
      }));
      const currentState = stateRef.current;
      let key = currentState.selectedKey;
      if (companion && (key !== companion.binding.originalKey || !key ||
          !companion.input.current() || !matchesDestination(companion.binding, currentState.sessions[key]))) {
        return false;
      }
      if (!key) {
        key = makeDraftKey();
        dispatch({ type: "NEW_SESSION", key });
      }
      const session = currentState.sessions[key] ?? createSessionEntry(key);
      const replaySnapshot = options?.requestSnapshotOverride;
      const exactReplay = Boolean(replaySnapshot);
      const effectiveCapability =
        exactReplay ? (replaySnapshot?.capability ?? null) :
        replaySnapshot?.capability ??
        options?.capability ??
        session.activeCapability;
      const capabilityOnce = replaySnapshot
        ? replaySnapshot.capabilityOnce === true
        : Boolean(options?.capability);
      const lessonContinue = replaySnapshot
        ? replaySnapshot.lessonContinue
        : options?.lessonContinue;
      const lessonStart = replaySnapshot
        ? replaySnapshot.lessonStart === true
        : options?.lessonStart === true;
      const learningMode = replaySnapshot ? replaySnapshot.learningMode : options?.learningMode;
      const explanationIntent = replaySnapshot ? replaySnapshot.explanationIntent : options?.explanationIntent;
      const effectiveWorkspaceMode =
        exactReplay ? (replaySnapshot?.workspaceMode ?? null) :
        replaySnapshot?.workspaceMode ?? session.workspaceMode;
      const effectiveTools =
        replaySnapshot?.enabledTools ?? session.enabledTools;
      const effectiveKnowledgeBases =
        replaySnapshot?.knowledgeBases ?? session.knowledgeBases;
      const effectiveLLMSelection = companion ? companion.input.selection :
        exactReplay ? (replaySnapshot?.llmSelection ?? null) :
        replaySnapshot && "llmSelection" in replaySnapshot
          ? (replaySnapshot.llmSelection ?? null)
          : session.llmSelection;
      const effectiveMasteryPathId =
        exactReplay ? (replaySnapshot?.masteryPathId ?? null) :
        replaySnapshot?.masteryPathId ?? session.masteryPathId;
      const effectiveMasterySessionMode =
        exactReplay ? (replaySnapshot?.masterySessionMode ?? null) :
        replaySnapshot?.masterySessionMode ?? session.masterySessionMode;
      const effectiveLanguage =
        replaySnapshot?.language ??
        session.replyLanguageOverride ??
        readStoredResponseLanguage();
      // Persona resolution: replay snapshot wins; then an explicit per-call
      // persona (quiz follow-up surface); then the session-level preference.
      // Always a string — "" means Default / no persona.
      const effectivePersona =
        exactReplay ? (replaySnapshot?.persona ?? "") :
        replaySnapshot?.persona ?? persona ?? session.personaSelection ?? "";
      // Replays retain the original resource selection, including one-turn choices.
      const effectiveResources =
        exactReplay ? (replaySnapshot?.resourceSelection ?? emptyResourceSelection()) :
        replaySnapshot?.resourceSelection ?? session.resourceSelection ?? emptyResourceSelection();
      const effectiveMemoryReferences =
        exactReplay ? replaySnapshot?.memoryReferences :
        replaySnapshot?.memoryReferences ?? memoryReferences;
      const effectiveBookReferences =
        exactReplay ? replaySnapshot?.bookReferences :
        replaySnapshot?.bookReferences ?? options?.bookReferences;
      const effectiveReadingReferences =
        exactReplay ? replaySnapshot?.readingReferences :
        replaySnapshot?.readingReferences ?? options?.readingReferences;
      const effectiveAttachments =
        replaySnapshot?.attachments?.map((a) => ({
          type: a.type,
          filename: a.filename,
          base64: a.base64,
          url: a.url,
          mime_type: a.mime_type,
          ...(a.id ? { id: a.id } : {}),
        })) ?? (exactReplay ? undefined : msgAttachments);
      const effectiveConfig = exactReplay ? replaySnapshot?.config : config ?? replaySnapshot?.config;
      const effectiveNotebookReferences =
        exactReplay ? replaySnapshot?.notebookReferences :
        replaySnapshot?.notebookReferences ?? notebookReferences;
      const effectiveHistoryReferences =
        exactReplay ? replaySnapshot?.historyReferences :
        replaySnapshot?.historyReferences ?? historyReferences;
      const effectiveQuestionNotebookReferences =
        exactReplay ? replaySnapshot?.questionNotebookReferences :
        replaySnapshot?.questionNotebookReferences ??
        questionNotebookReferences;
      const chatCapability = (effectiveCapability || "chat") === "chat";
      const documentContext = options?.documentContext;
      const liveReadingFields = exactReplay ? {} : {
        ...(!effectiveWorkspaceMode && chatCapability && documentContext?.sessionId === session.sessionId
          ? documentContext?.fields : undefined),
        ...readingTurnFields(effectiveWorkspaceMode,
          chatCapability && !lessonStart && !lessonContinue && !learningMode ? session.sessionId : null),
      };
      const replaySelection = replaySnapshot?.readingSelection;
      const effectiveReadingTurnFields = exactReplay
        ? (replaySnapshot?.readingTurnFields ?? (replaySnapshot?.readingMaterialId
          ? {
              reading_material_id: replaySnapshot.readingMaterialId,
              ...(replaySnapshot.readingMaterialRevision
                ? { reading_material_revision: replaySnapshot.readingMaterialRevision }
                : {}),
              ...(replaySelection
                ? { reading_viewport: { selection: replaySelection.quote,
                    locator: replaySelection.locator } }
                : {}),
            }
          : {}))
        : replaySnapshot?.readingMaterialId
        ? {
            reading_material_id: replaySnapshot.readingMaterialId,
            ...(replaySnapshot.readingMaterialRevision
              ? {
                  reading_material_revision:
                    replaySnapshot.readingMaterialRevision,
                }
              : {}),
            // A regenerate answers the same passage, not whatever the reader
            // happens to have selected now.
            ...(replaySelection
              ? {
                  reading_viewport: {
                    selection: replaySelection.quote,
                    ...(replaySelection.locator
                      ? { locator: replaySelection.locator }
                      : {}),
                  },
                }
              : {}),
          }
        : liveReadingFields;
      const liveViewport = liveReadingFields.reading_viewport;
      const effectiveReadingSelection: ReadingSelectionSnapshot | undefined =
        replaySelection ??
        (liveReadingFields.reading_material_id && liveViewport?.selection
          ? {
              quote: liveViewport.selection,
              locator: liveViewport.locator ?? 0,
            }
          : undefined);
      const effectiveReadingMaterialId =
        effectiveReadingTurnFields.reading_material_id;
      const effectiveReadingMaterialRevision =
        effectiveReadingTurnFields.reading_material_revision;
      const effectiveTimedMediaId = replaySnapshot?.timedMediaId;
      const effectiveWatchingTurnFields = replaySnapshot?.watchingTurnFields ??
        (effectiveTimedMediaId ? { timed_media_id: effectiveTimedMediaId } : {});
      const requestSnapshot: MessageRequestSnapshot = replaySnapshot ? { ...replaySnapshot } : {
        resourceSelection: {skills:[...effectiveResources.skills],mcp:[...effectiveResources.mcp]},
        content,
        capability: effectiveCapability,
        workspaceMode: effectiveWorkspaceMode,
        workspaceId: companion ? companion.binding.workspace : session.workspaceId ?? null,
        courseId: session.courseId.trim() || null,
        replyLanguageOverride: session.replyLanguageOverride ?? null,
        enabledTools: [...effectiveTools],
        knowledgeBases: [...effectiveKnowledgeBases],
        language: effectiveLanguage,
        ...(effectiveAttachments?.length
          ? { attachments: effectiveAttachments }
          : {}),
        ...(effectiveConfig && Object.keys(effectiveConfig).length > 0
          ? { config: effectiveConfig }
          : {}),
        ...(effectiveNotebookReferences?.length
          ? { notebookReferences: effectiveNotebookReferences }
          : {}),
        ...(effectiveHistoryReferences?.length
          ? { historyReferences: [...effectiveHistoryReferences] }
          : {}),
        ...(effectiveQuestionNotebookReferences?.length
          ? {
              questionNotebookReferences: [
                ...effectiveQuestionNotebookReferences,
              ],
            }
          : {}),
        ...(effectiveBookReferences?.length
          ? { bookReferences: effectiveBookReferences }
          : {}),
        ...(effectiveReadingReferences?.length
          ? { readingReferences: effectiveReadingReferences }
          : {}),
        ...(effectiveMasteryPathId
          ? { masteryPathId: effectiveMasteryPathId }
          : {}),
        ...(effectiveMasterySessionMode
          ? { masterySessionMode: effectiveMasterySessionMode }
          : {}),
        ...(options?.masteryAnswer ? { masteryAnswer: options.masteryAnswer } : {}),
        ...(options?.masterySkip ? { masterySkip: options.masterySkip } : {}),
        ...(effectivePersona ? { persona: effectivePersona } : {}),
        ...(effectiveMemoryReferences?.length
          ? { memoryReferences: [...effectiveMemoryReferences] }
          : {}),
        ...(effectiveLLMSelection
          ? { llmSelection: effectiveLLMSelection }
          : {}),
        ...(effectiveReadingMaterialId
          ? { readingMaterialId: effectiveReadingMaterialId }
          : {}),
        ...(effectiveReadingMaterialId && effectiveReadingMaterialRevision
          ? { readingMaterialRevision: effectiveReadingMaterialRevision }
          : {}),
        ...(effectiveReadingSelection
          ? { readingSelection: effectiveReadingSelection }
          : {}),
        ...(Object.keys(effectiveReadingTurnFields).length
          ? { readingTurnFields: effectiveReadingTurnFields }
          : {}),
        ...(capabilityOnce ? { capabilityOnce: true } : {}),
        ...(lessonContinue ? { lessonContinue } : {}),
        ...(lessonStart ? { lessonStart: true } : {}),
        ...(learningMode ? { learningMode } : {}),
        ...(explanationIntent ? { explanationIntent } : {}),
        ...(effectiveTimedMediaId
          ? { timedMediaId: effectiveTimedMediaId }
          : {}),
        ...(Object.keys(effectiveWatchingTurnFields).length
          ? { watchingTurnFields: effectiveWatchingTurnFields }
          : {}),
      };
      // Default the new message's parent to the tip of the currently-
      // visible path so the local chat tree stays connected during
      // streaming. The wire-level ``parent_message_id`` is computed
      // separately further down: only persisted (positive) ids or an
      // explicit ``null`` (root edit) are sent — optimistic negative ids
      // would be meaningless to the server.
      const visible = buildChatVisiblePath(
        session.messages,
        session.selectedBranches,
      ).messages;
      const tipId = tipMessageId(visible);
      const localParentId =
        options?.parentMessageId !== undefined
          ? options.parentMessageId
          : tipId;
      const wireParentId: number | null | undefined =
        options?.parentMessageId !== undefined
          ? options.parentMessageId
          : tipId !== null && tipId > 0
            ? tipId
            : undefined;
      const trackNewSubmission =
        options?.displayUserMessage !== false &&
        !options?.masteryAnswer &&
        !options?.masterySkip &&
        (content.trim() !== "" || Boolean(effectiveAttachments?.length));
      const submissionId = companion?.binding.submissionId ?? options?.retrySubmissionId ??
        (trackNewSubmission ? randomUuid() : undefined);
      const persistSubmission = Boolean(submissionId) &&
        (trackNewSubmission || Boolean(options?.retrySubmissionId));
      const replacesSubmissionId = options?.replacesSubmissionId ?? replaySnapshot?.replacesSubmissionId;
      if (replacesSubmissionId && !(await supportsSubmissionReplacement())) return false;
      if (generation !== runtimeGeneration.current) return false;
      if (options?.onAdmission) {
        if (!submissionId || currentState.selectedKey !== key || stateRef.current.selectedKey !== key ||
            !startSlots.current.has(key)) return false;
        try {
          if (!options.onAdmission(submissionId)) return false;
        } catch {
          return false;
        }
      }
      const showSubmission = () => {
        if (options?.displayUserMessage !== false) {
        dispatch({
          type: "ADD_USER_MSG",
          key,
          content,
          capability: effectiveCapability,
          attachments: effectiveAttachments,
          requestSnapshot,
          parentMessageId: localParentId,
          failedSubmissionId: submissionId,
        });
        }
        dispatch({ type: "STREAM_START", key, startedAt: Date.now() / 1000, companion: companion?.binding });
      };
      if (!replacesSubmissionId) showSubmission();
      // The server persists lesson mode with the turn; mirror it locally on this
      // session (the draft key is re-keyed to the session id with its fields).
      if (lessonStart) dispatch({ type: "SET_LESSON_MODE", key, enabled: true });
      const {
        _persist_user_message: legacyPersistUserMessage,
        _course_id: _legacyCourseId,
        followup_question_context: followupQuestionContext,
        selection_tutor_context: selectionTutorContext,
        subagent_consult_budget: subagentConsultBudget,
        consult_partner_id: consultPartnerId,
        partner_discussion_group_id: partnerDiscussionGroupId,
        auto_route: autoRoute,
        ...finalTurnConfig
      } = effectiveConfig ?? {};
      const persistUserMessage =
        options?.persistUserMessage === false ||
        legacyPersistUserMessage === false
          ? false
          : undefined;
      // Persist before attempting the socket, including a first turn that
      // has no server session yet. Replays reuse their original identity.
      const submissionStorageKey = session.sessionId ?? draftFailedSubmissionKey();
      if (persistSubmission && submissionId && !replacesSubmissionId) {
        const saved = storeFailedSubmission(submissionStorageKey, {
          content,
          capability: effectiveCapability,
          requestSnapshot,
          submissionId,
        });
        dispatch({
          type: "SET_SUBMISSION_PERSISTENCE", key, submissionId,
          saved: saved !== null,
        });
        if (!saved) {
          notify(i18n.t(
            "This unsent message could not be saved in your browser. Copy it before leaving this page.",
          ), { tone: "error", durationMs: 10_000 });
        }
      }
      if (submissionId) {
        pendingSubmissionIdsRef.current.set(key, {
          storageKey: submissionStorageKey,
          submissionId,
          visibleSubmissionIds: [
            ...session.messages
              .map((message) => message.failedSubmissionId)
              .filter((id): id is string => Boolean(id)),
            submissionId,
          ],
        });
      }
      let command = buildStartTurnInput({
        content,
        clientSubmissionId: submissionId,
        tools: effectiveTools,
        capability: effectiveCapability,
        workspaceMode: effectiveWorkspaceMode ?? "",
        knowledgeBases: effectiveKnowledgeBases,
        skills: effectiveResources.skills,
        mcp: effectiveResources.mcp,
        sessionId: session.sessionId,
        // Existing sessions inherit server ownership; new drafts declare it once.
        ...(companion ? { workspaceId: companion.binding.workspace } : !session.sessionId ? {
          workspaceId: exactReplay
            ? (replaySnapshot?.workspaceId ?? null)
            : (session.workspaceId ?? null),
        } : {}),
        courseId: exactReplay
          ? (replaySnapshot?.courseId ?? null)
          : (session.courseId.trim() || null),
        persistUserMessage,
        followupQuestionContext:
          followupQuestionContext && typeof followupQuestionContext === "object"
            ? (followupQuestionContext as Record<string, unknown>)
            : null,
        selectionTutorContext:
          selectionTutorContext && typeof selectionTutorContext === "object"
            ? (selectionTutorContext as Record<string, unknown>)
            : null,
        consultPartnerId: typeof consultPartnerId === "string" ? consultPartnerId : null,
        partnerDiscussionGroupId: typeof partnerDiscussionGroupId === "string" ? partnerDiscussionGroupId : null,
        subagentConsultBudget:
          typeof subagentConsultBudget === "number"
            ? subagentConsultBudget
            : null,
        autoRoute: typeof autoRoute === "boolean" ? autoRoute : null,
        capabilityOnce,
        ...(lessonContinue ? { lessonContinue } : {}),
        ...(lessonStart ? { lessonStart: true } : {}),
        ...(learningMode ? { learningMode } : {}),
        ...(explanationIntent ? { explanationIntent } : {}),
        attachments: effectiveAttachments,
        language: effectiveLanguage,
        // A draft has no session to PATCH yet. Persist its selector with the
        // first turn; existing sessions use their server-side preference.
        ...(!session.sessionId && (exactReplay
          ? replaySnapshot?.replyLanguageOverride
          : session.replyLanguageOverride)
          ? { replyLanguageOverride: exactReplay
              ? replaySnapshot?.replyLanguageOverride
              : session.replyLanguageOverride }
          : {}),
        notebookReferences: effectiveNotebookReferences,
        historyReferences: effectiveHistoryReferences,
        questionNotebookReferences: effectiveQuestionNotebookReferences,
        bookReferences: effectiveBookReferences,
        readingReferences: effectiveReadingReferences,
        masteryPathId: effectiveMasteryPathId || null,
        masterySessionMode: effectiveMasterySessionMode || null,
        masteryAnswer: options?.masteryAnswer ?? replaySnapshot?.masteryAnswer ?? null,
        masterySkip: options?.masterySkip ?? replaySnapshot?.masterySkip ?? null,
        // Immersive reading. Gated on the stable workspace mode as well as on
        // an open document: the reader outlives action switches and new
        // sessions, so Home must never inherit its source context.
        // Read from a module cell rather than context state so scrolling the
        // reader never re-renders the chat.
        readingWorkspaceId:
          effectiveReadingTurnFields.reading_workspace_id ?? null,
        readingMaterialId:
          effectiveReadingTurnFields.reading_material_id ?? null,
        readingMaterialRevision:
          effectiveReadingTurnFields.reading_material_revision ?? null,
        readingViewport: effectiveReadingTurnFields.reading_viewport ?? null,
        timedMediaId: effectiveTimedMediaId ?? null,
        timedMediaViewport: null,
        // Always sent (possibly ""): an explicit key is the backend's signal
        // to persist the value into session.preferences — "" clears back to
        // Default. Omitting the key would make the backend fall back to the
        // stored preference, so a clear could never propagate.
        persona: effectivePersona,
        memoryReferences: effectiveMemoryReferences,
        llmSelection: effectiveLLMSelection,
        capabilityConfig: finalTurnConfig,
        // Send ``parent_message_id`` only when we have a real (positive)
        // server id to chain under, or when the caller explicitly pinned
        // a parent (incl. ``null`` for editing the session's first
        // message). When the visible tip is still an optimistic
        // negative id, omit the key and let the backend auto-append to
        // the latest persisted row.
        parentMessageId: wireParentId,
        });
      if (replacesSubmissionId && submissionId) {
        command = (replaySnapshot?.replacementRequest ?? command) as typeof command;
        requestSnapshot.replacesSubmissionId = replacesSubmissionId;
        requestSnapshot.replacementRootSubmissionId = options?.replacementRootSubmissionId ??
          replaySnapshot?.replacementRootSubmissionId ?? replacesSubmissionId;
        requestSnapshot.replacementRequest = { ...command };
        // Save the edit and its identity before fencing the original. A lost
        // HTTP receipt then retries the same native reservation after reload.
        if (!storeFailedSubmission(submissionStorageKey, {
          content, capability: effectiveCapability, requestSnapshot, submissionId,
        })) return false;
        const durable = readFailedSubmissions(submissionStorageKey).find((record) => record.submissionId === submissionId);
        if (!durable || durable.retryRequiresReview || JSON.stringify(durable.requestSnapshot) !== JSON.stringify(requestSnapshot)) {
          notify(i18n.t("This unsent message could not be saved in your browser. Copy it before leaving this page."), { tone: "error" });
          return false;
        }
        try {
          const receipt = await replaceSubmission(replacesSubmissionId, { ...command });
          if (generation !== runtimeGeneration.current) return true;
          command.session_id = receipt.session_id;
          // The server receipt, not transcript absence, authorizes retirement
          // of the superseded local copy. The new durable record already exists.
          clearFailedSubmission(submissionStorageKey, replacesSubmissionId);
          if (options?.replacedMessageId != null) {
            const replaced = session.messages.find((message) => message.id === options.replacedMessageId);
            if (replaced?.failedSubmissionId) dispatch({ type: "DISCARD_FAILED_SUBMISSION", key,
              messageId: options.replacedMessageId, submissionId: replaced.failedSubmissionId });
          }
          showSubmission();
          // HTTP acknowledged native admission. Subscribe/replay the same
          // turn; never send another start command for this edit.
          ensureRunner(key).client.send({ type: "subscribe_turn", turn_id: receipt.turn.id, after_seq: 0 });
          return true;
        } catch {
          pendingSubmissionIdsRef.current.delete(key);
          return false;
        }
      }
      return sendThroughRunner(key, command, companion ? {
        guarded: { runner: companion.runner, current: companion.current },
      } : undefined);
    },
    [makeDraftKey, sendThroughRunner, ensureRunner],
  );

  const sendMessage = useCallback(async (...args: Parameters<ChatContextValue["sendMessage"]>) => {
    const key = stateRef.current.selectedKey;
    if (!key) return args[5]?.onAdmission ? false : invokeSendMessage(...args);
    const owner = runnersRef.current.get(key);
    const session = stateRef.current.sessions[key];
    if (startSlots.current.has(key) || session?.isStreaming || session?.sessionUnavailable ||
        (session?.activeTurnId && owner?.recoveryTurnId === session.activeTurnId && !owner.finished) ||
        (owner?.companion && !owner.finished)) return false;
    const slot = Symbol();
    startSlots.current.set(key, slot);
    let sent = false;
    try {
      sent = await invokeSendMessage(...args);
      return sent;
    } finally {
      if (startSlots.current.get(key) === slot && (!sent || stateRef.current.sessions[key]?.isStreaming)) {
        startSlots.current.delete(key);
      }
    }
  }, [invokeSendMessage]);

  const submitCompanionText = useCallback(async (request: CompanionStart): Promise<StartDisposition> => {
    const operationCurrent = request.current;
    const input = { ...request, target: { ...request.target }, selection: { ...request.selection },
      current: () => {
        try { return operationCurrent() === true; } catch { return false; }
      } };
    const target = input.target;
    const key = target.sessionKey;
    const state = stateRef.current;
    const session = state.sessions[key];
    const tail = session && buildChatVisiblePath(session.messages, session.selectedBranches).messages.at(-1);
    if (!input.current() || !input.text.trim() || !input.submissionId.trim() ||
        !input.selection.model_id?.trim() || !input.selection.profile_id?.trim() ||
        state.selectedKey !== key || !matchesDestination(target, session) ||
        selectingSessions.current.size || !session || session.sessionUnavailable || session.workspaceMode ||
        (session.activeCapability && session.activeCapability !== "chat") ||
        session.isStreaming || session.activeTurnId || session.status === "running" ||
        session.status === "failed" || session.status === "rejected" ||
        tail?.failedSubmission || tail?.orphanedFailedTurn || hasPendingUserCard(tail?.events) ||
        hasPendingAskUserInMessages(session.messages, session.activeTurnId) ||
        startSlots.current.has(key) || pendingSubmissionIdsRef.current.has(key) ||
        pendingRegenerateRef.current.has(key) || pendingResendRef.current.has(key) ||
        resolvingResendRef.current.has(key) ||
        Object.values(state.sessions).some(entry =>
          entry.companionBinding?.submissionId === input.submissionId ||
          entry.messages.some(row => row.failedSubmissionId === input.submissionId))) return "blocked";

    const previous = runnersRef.current.get(key);
    if (previous?.client.hasPendingCommands || (!previous?.finished &&
        (previous?.companion?.writtenGeneration != null || previous?.replyCommand))) return "blocked";
    const slot = Symbol();
    startSlots.current.set(key, slot);
    const generation = runtimeGeneration.current;
    const epoch = navigationEpoch.current;
    const binding: CompanionBinding = { ...target, originalKey: key,
      submissionId: input.submissionId, turnId: null, assistantMessageId: null,
      userMessageId: null, phase: "queued" };
    let runner: SessionRunner | undefined;
    let attempted = false;
    let accepted = false;
    try {
      if (previous && !previous.finished && !matchesScope(previous.scope, target)) {
        runnersRef.current.delete(key);
        previous.client.disconnect();
      }
      runner = ensureRunner(key, target);
      const tracked = { binding, writtenGeneration: null as number | null };
      runner.companion = tracked;
      const current = () => {
        const live = stateRef.current;
        const entry = live.sessions[key];
        return input.current() && runtimeGeneration.current === generation &&
          navigationEpoch.current === epoch && !selectingSessions.current.size &&
          live.selectedKey === key && matchesDestination(target, entry) &&
          !entry.workspaceMode && (!entry.activeCapability || entry.activeCapability === "chat") &&
          runnersRef.current.get(key) === runner && runner?.companion === tracked &&
          matchesScope(runner.scope, target) &&
          pendingSubmissionIdsRef.current.get(key)?.submissionId === input.submissionId;
      };
      // The Coworker panel declares its surface so the server mounts no `cron` tool for it (OD-7).
      accepted = await invokeSendMessage(input.text, undefined, { origin_surface: "coworker" }, undefined, undefined,
        undefined, undefined, undefined, undefined, { input, binding, runner, current });
      attempted = tracked.writtenGeneration !== null;
      return accepted ? "locally_queued" : "not_sent";
    } catch {
      attempted = runner?.companion?.writtenGeneration != null;
      return attempted ? "unknown" : "not_sent";
    } finally {
      if (startSlots.current.get(key) === slot && (!accepted || stateRef.current.sessions[key]?.isStreaming)) {
        startSlots.current.delete(key);
      }
      const pending = pendingSubmissionIdsRef.current.get(key);
      if (!accepted && runtimeGeneration.current === generation && pending?.submissionId === binding.submissionId &&
          (!attempted || !runner?.companion?.binding.turnId)) {
        const phase = attempted ? "unknown" : "failed";
        if (runner?.companion) runner.companion.binding = { ...binding, phase };
        dispatch({ type: "UPDATE_COMPANION", key, binding: { ...binding, phase } });
        if (!attempted) {
          dispatch({ type: "STREAM_END", key, status: "failed", submissionFailed: true });
          pendingSubmissionIdsRef.current.delete(key);
          if (runner && runnersRef.current.get(key) === runner) runner.companion = undefined;
        }
      }
    }
  }, [ensureRunner, invokeSendMessage]);

  const cancelCompanionTurn = useCallback(async (bound: CompanionBinding): Promise<CancelDisposition> => {
    const runner = runnersRef.current.get(bound.sessionKey);
    const tracked = runner?.companion;
    const epoch = navigationEpoch.current;
    const current = () => {
      const live = stateRef.current;
      const entry = live.sessions[bound.sessionKey];
      return navigationEpoch.current === epoch && !!runner && !!tracked && runner.companion === tracked &&
        runnersRef.current.get(bound.sessionKey) === runner && matchesScope(runner.scope, bound) &&
        live.selectedKey === bound.sessionKey && matchesDestination(bound, entry) &&
        !!bound.sessionId && !!bound.turnId && entry.activeTurnId === bound.turnId &&
        entry.companionBinding?.phase === "running" && tracked.binding.turnId === bound.turnId &&
        tracked.binding.originalKey === bound.originalKey && tracked.binding.submissionId === bound.submissionId &&
        pendingSubmissionIdsRef.current.get(bound.sessionKey)?.submissionId === bound.submissionId &&
        tracked.writtenGeneration !== null && tracked.writtenGeneration === runner.client.openGeneration;
    };
    if (!bound.turnId || !runner || !current()) return "unavailable";
    try {
      const verdict = await runner.client.sendAwaitingAck({ type: "cancel_turn", turn_id: bound.turnId }, current);
      // DONE, selection and runner replacement are independently observed. An
      // ACK by itself never terminates the native projection.
      if (!current()) return "unknown";
      return verdict ? "acknowledged" : "refused";
    } catch {
      return "unknown";
    }
  }, []);

  const cancelStreamingTurn = useCallback(async () => {
    const generation = runtimeGeneration.current;
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    if (!key) return;
    const session = currentState.sessions[key];
    if (!session) return;
    const turnId = session.activeTurnId;
    const runner = runnersRef.current.get(key);
    if (runner?.companion && session.companionBinding) {
      const outcome = await cancelCompanionTurn(session.companionBinding);
      if (generation === runtimeGeneration.current && runnersRef.current.get(key) === runner &&
          outcome !== "acknowledged") {
        notify(i18n.t("Couldn't reach the server. Please check your connection and retry."), { tone: "error" });
      }
      return;
    }
    if (runner) {
      if (turnId) {
        try {
          if (!await runner.client.sendAwaitingAck({ type: "cancel_turn", turn_id: turnId })) {
            notify(i18n.t("Couldn't reach the server. Please check your connection and retry."), { tone: "error" });
            return;
          }
          if (generation !== runtimeGeneration.current || runnersRef.current.get(key) !== runner ||
              stateRef.current.sessions[key]?.activeTurnId !== turnId) return;
        } catch {
          notify(i18n.t("Couldn't reach the server. Please check your connection and retry."), { tone: "error" });
          return;
        }
      }
      runner.client.disconnect();
      runnersRef.current.delete(key);
    }
    if (session.isStreaming) {
      // Stop is not proof that the server accepted the user row. In
      // particular, before a turn ID exists another tab may have stored a
      // newer attempt with this same logical submission ID. Keep the record
      // until a server transcript or DONE proves acceptance.
      const pendingSubmission = pendingSubmissionIdsRef.current.get(key);
      if (pendingSubmission) pendingSubmissionIdsRef.current.delete(key);
      dispatch({
        type: "STREAM_END", key,
        status: pendingSubmission && !turnId ? "failed" : "cancelled",
        submissionFailed: Boolean(pendingSubmission && !turnId),
      });
      // The cancelled partial is stored server-side with its units; the
      // client only learns them (and the message id) from a refetch. The
      // server stores the partial before it closes the turn, so wait until it
      // lists no active turn: refetching earlier would replace the partial on
      // screen with a transcript that does not have it yet. Bounded; if the
      // server never settles, the partial stays as shown (readable, units not
      // explorable).
      if (turnId && session.sessionId) {
        const sessionId = session.sessionId;
        void (async () => {
          for (const delayMs of CANCEL_REFETCH_DELAYS_MS) {
            if (delayMs) await new Promise((resolve) => setTimeout(resolve, delayMs));
            if (generation !== runtimeGeneration.current) return;
            const snapshot = await getSession(sessionId).catch(() => null);
            if (snapshot && !(Array.isArray(snapshot.active_turns) && snapshot.active_turns.length)) {
              await loadSessionRef.current?.(sessionId, { revalidate: true });
              return;
            }
          }
        })().catch(() => {
          /* non-fatal: the partial stays readable, just not explorable */
        });
      }
    }
  }, [cancelCompanionTurn]);

  const submitUserReply = useCallback(
    async (
      reply:
        | string
        | {
            text?: string;
            answers?: Array<{ questionId: string; text: string }>;
          },
    ): Promise<boolean> => {
      const currentState = stateRef.current;
      const key = currentState.selectedKey;
      if (!key) return false;
      const session = currentState.sessions[key];
      const turnId = session?.activeTurnId;
      const pendingAskUser = session
        ? hasPendingAskUserInMessages(session.messages, turnId)
        : false;
      // Only meaningful while a turn is live. A paused ask_user turn can be
      // silent long enough for the socket to reconnect, so allow submission
      // whenever the unresolved card and active turn id are still present.
      if (!session || !turnId || (!session.isStreaming && !pendingAskUser)) {
        return false;
      }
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
      const runner = ensureRunner(key);
      const fingerprint = JSON.stringify([
        message, pendingAskUserKeyInMessages(session.messages, turnId),
      ]);
      // Retrying an unconfirmed answer reuses its idempotency key. The server
      // may already have accepted it even if its ACK was lost (#1648).
      const commandId = runner.replyCommand?.fingerprint === fingerprint
        ? runner.replyCommand.commandId
        : newCommandId();
      runner.replyCommand = { fingerprint, commandId };
      message.command_id = commandId;
      return sendThroughRunner(key, message, { awaitAck: true });
    },
    [ensureRunner, sendThroughRunner],
  );

  const regenerateLastMessage = useCallback((replaySnapshot = false) => {
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    if (!key) return;
    const session = currentState.sessions[key];
    if (!session || !session.sessionId) return;
    const owner = runnersRef.current.get(key);
    if (session.isStreaming || session.sessionUnavailable || startSlots.current.has(key) ||
        (session.activeTurnId && owner?.recoveryTurnId === session.activeTurnId && !owner.finished) ||
        (owner?.companion && !owner.finished)) return;
    const lastUser = [...session.messages]
      .reverse()
      .find((m) => m.role === "user");
    if (!lastUser) return;
    // Snapshot the trailing assistant (if any) so we can put it back when the
    // server rejects the request. We intentionally keep events/attachments so
    // the restored bubble round-trips identically.
    const lastMessage = session.messages[session.messages.length - 1];
    if (lastMessage && lastMessage.role === "assistant") {
      pendingRegenerateRef.current.set(key, { ...lastMessage });
    } else {
      pendingRegenerateRef.current.delete(key);
    }
    dispatch({ type: "POP_LAST_ASSISTANT", key });
    dispatch({ type: "STREAM_START", key, startedAt: Date.now() / 1000 });
    sendThroughRunner(key, {
      type: "regenerate",
      session_id: session.sessionId,
      overrides: replaySnapshot
        ? { replay_snapshot: true }
        : { language: readStoredResponseLanguage() },
    });
  }, [sendThroughRunner]);

  const resendLastMessage = useCallback(async () => {
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    if (!key) return;
    const session = currentState.sessions[key];
    if (!session) return;
    if (!isFailedTurnVisible(
      session.messages,
      session.selectedBranches,
      session.status,
      session.isStreaming,
    )) return;
    const lastUser = [...session.messages]
      .reverse()
      .find((m) => m.role === "user" && m.requestSnapshot);
    if (!lastUser?.requestSnapshot) return;
    // Retry the failed tail as a new turn, keeping the existing optimistic
    // user row visible (its snapshot is replayed verbatim).
    const retryUnsavedTail = () => {
      const live = stateRef.current;
      const liveSession = live.sessions[key];
      if (
        live.selectedKey !== key ||
        !liveSession ||
        !isFailedTurnVisible(
          liveSession.messages,
          liveSession.selectedBranches,
          liveSession.status,
          liveSession.isStreaming,
        )
      ) return;
      const liveLastUser = [...liveSession.messages]
        .reverse()
        .find((message) => message.role === "user" && message.requestSnapshot);
      if (!liveLastUser?.requestSnapshot) return;
      const lastMessage =
        liveSession.messages[liveSession.messages.length - 1];
      if (lastMessage?.role === "assistant") {
        pendingResendRef.current.set(key, { ...lastMessage });
      }
      // Remove the trailing failed assistant bubble so the new turn's
      // STREAM_START placeholder replaces it rather than stacking below.
      dispatch({ type: "POP_LAST_ASSISTANT", key });
      const snapshot = liveLastUser.requestSnapshot;
      void sendMessage(
        snapshot.content,
        undefined,
        undefined,
        undefined,
        undefined,
        {
          displayUserMessage: false,
          requestSnapshotOverride: snapshot,
          retrySubmissionId: liveLastUser.failedSubmissionId,
          parentMessageId:
            typeof liveLastUser.parentMessageId === "number" &&
            liveLastUser.parentMessageId <= 0
              ? undefined
              : liveLastUser.parentMessageId,
        },
      ).then((sent) => {
        if (sent) return;
        const stash = pendingResendRef.current.get(key);
        pendingResendRef.current.delete(key);
        // A submission failure settles the tail itself (pops the
        // placeholder, flags the user row) — restoring the stash then
        // would resurrect an empty assistant bubble (#1594).
        const tail = stateRef.current.sessions[key]?.messages.at(-1);
        if (!stash || tail?.role === "user") return;
        dispatch({ type: "RESTORE_ASSISTANT", key, message: stash });
      });
    };
    // A draft has no server session to reconcile against — nothing was
    // persisted, so retry directly (#1594).
    if (!session.sessionId) {
      retryUnsavedTail();
      return;
    }
    // A dropped socket can hide a successfully persisted user row before its
    // DONE ids reach this tab. Query the server before deciding whether this
    // is a regenerate or a genuinely unsaved first attempt.
    if (resolvingResendRef.current.has(key)) return;
    resolvingResendRef.current.add(key);
    let remote: Awaited<ReturnType<typeof getSession>>;
    try {
      remote = await getSession(session.sessionId);
    } catch {
      notify(i18n.t("Couldn't reach the server. Please check your connection and retry."), {
        tone: "error",
      });
      return;
    } finally {
      resolvingResendRef.current.delete(key);
    }
    const live = stateRef.current;
    const liveSession = live.sessions[key];
    if (
      live.selectedKey !== key ||
      !liveSession ||
      !isFailedTurnVisible(
        liveSession.messages,
        liveSession.selectedBranches,
        liveSession.status,
        liveSession.isStreaming,
      )
    ) return;
    const liveLastUser = [...liveSession.messages]
      .reverse()
      .find((message) => message.role === "user" && message.requestSnapshot);
    if (!liveLastUser?.requestSnapshot) return;
    const decision = decideFailedTurnReplay(
      liveSession.messages,
      { ...liveLastUser, requestSnapshot: liveLastUser.requestSnapshot },
      remote,
    );
    if (decision.kind === "refresh") {
      void loadSessionRef.current?.(session.sessionId);
      return;
    }
    if (decision.kind === "reconcile_regenerate") {
      dispatch({
        type: "RECONCILE_TURN",
        key,
        turnId: null,
        // Runtime storage can return PocketBase string IDs; the existing
        // reconciliation path preserves them despite its numeric legacy type.
        userMessageId: decision.userId as number,
        assistantMessageId: null,
      });
    }
    if (decision.kind === "regenerate" || decision.kind === "reconcile_regenerate") {
      regenerateLastMessage(true);
      return;
    }
    // The first attempt failed before the user row reached storage.
    retryUnsavedTail();
  }, [regenerateLastMessage, sendMessage]);

  const derivedState = useMemo<ChatState>(() => {
    const current = ensureSelectedSession(state);
    return {
      sessionKey: current.key,
      sessionId: current.sessionId,
      sessionTitle: current.sessionTitle,
      sessionUnavailable: current.sessionUnavailable,
      enabledTools: current.enabledTools,
      activeCapability: current.activeCapability,
      workspaceMode: current.workspaceMode,
      knowledgeBases: current.knowledgeBases,
      llmSelection: current.llmSelection,
      masteryPathId: current.masteryPathId,
      masterySessionMode: current.masterySessionMode,
      promotedDraft: current.promotedDraft,
      workspaceId: current.workspaceId,
      courseId: current.courseId,
      personaSelection: current.personaSelection,
      resourceSelection: current.resourceSelection,
      messages: current.messages,
      isStreaming: current.isStreaming,
      currentStage: current.currentStage,
      language: current.language,
      replyLanguageOverride: current.replyLanguageOverride,
      lessonMode: current.lessonMode,
      learningExperience: current.learningExperience,
      savedDocument: current.savedDocument,
      savedDocuments: current.savedDocuments,
      hasDocumentSources: current.hasDocumentSources,
      selectedBranches: current.selectedBranches,
      lastTurnFailed: isFailedTurnVisible(
        current.messages,
        current.selectedBranches,
        current.status,
        current.isStreaming,
      ),
      submissionFailed: (() => {
        if (current.isStreaming) return false;
        const tail = current.messages[current.messages.length - 1];
        return (
          (current.status === "failed" || current.status === "rejected") &&
          tail?.role === "user" &&
          tail.failedSubmission === true
        );
      })(),
      submissionNeedsReview: (() => {
        const tail = current.messages[current.messages.length - 1];
        return tail?.role === "user" && tail.failedSubmissionNeedsReview === true;
      })(),
      submissionNotSaved: (() => {
        const tail = current.messages[current.messages.length - 1];
        return tail?.role === "user" && tail.failedSubmissionNotSaved === true;
      })(),
    };
  }, [state]);

  const sessionStatuses = useMemo<Record<string, SessionStatusSnapshot>>(() => {
    const entries: Record<string, SessionStatusSnapshot> = {};
    for (const session of Object.values(state.sessions)) {
      if (!session.sessionId || session.status !== "running") continue;
      entries[session.sessionId] = {
        sessionId: session.sessionId,
        status: session.status,
        activeTurnId: session.activeTurnId,
        updatedAt: session.updatedAt,
      };
    }
    return entries;
  }, [state.sessions]);

  const setTools = useCallback((tools: string[]) => {
    dispatch({ type: "SET_TOOLS", tools });
  }, []);

  const setCapability = useCallback((cap: string | null) => {
    dispatch({ type: "SET_CAPABILITY", cap });
  }, []);

  const setKBs = useCallback((kbs: string[]) => {
    dispatch({ type: "SET_KB", kbs });
  }, []);

  const setLLMSelection = useCallback((selection: LLMSelection | null) => {
    dispatch({ type: "SET_LLM_SELECTION", selection });
  }, []);

  const setMasteryPathId = useCallback((masteryPathId: string | null) => {
    const normalized = masteryPathId?.trim() || null;
    dispatch({ type: "SET_MASTERY_PATH_ID", masteryPathId: normalized });
  }, []);

  const setMasterySessionMode = useCallback((mode: string | null) => {
    dispatch({
      type: "SET_MASTERY_SESSION_MODE",
      mode: mode?.trim() || null,
    });
  }, []);

  const setCourseId = useCallback((courseId: string) => {
    dispatch({ type: "SET_COURSE_ID", courseId: courseId.trim() });
  }, []);

  const setPersonaSelection = useCallback((persona: string) => {
    dispatch({ type: "SET_PERSONA_SELECTION", persona });
  }, []);

  const setResourceSelection = useCallback((selection: ResourceSelection) => {
    dispatch({ type: "SET_RESOURCE_SELECTION", selection });
  }, []);

  const setLanguage = useCallback((lang: string) => {
    dispatch({ type: "SET_LANGUAGE", lang });
  }, []);

  const setReplyLanguageOverride = useCallback(async (language: string | null) => {
    if (language !== null && !isResponseLanguage(language)) {
      throw new Error("Unsupported reply language");
    }
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    if (!key) return;
    const session = currentState.sessions[key];
    if (!session) return;
    if (!session.sessionId) {
      dispatch({ type: "SET_REPLY_LANGUAGE_OVERRIDE", key, language });
      return;
    }
    const updated = await updateSessionReplyLanguage(
      session.sessionId,
      language,
      session.workspaceId ?? undefined,
    );
    const saved = updated.preferences?.reply_language_override;
    dispatch({
      type: "SET_REPLY_LANGUAGE_OVERRIDE",
      key,
      language: isResponseLanguage(saved) ? saved : null,
    });
  }, []);

  const saveReadingPlace = useCallback(async (sessionId: string, value: SavedDocument | null) => {
    const current = stateRef.current;
    const key = current.selectedKey;
    if (!key || current.sessions[key]?.sessionId !== sessionId) return;
    dispatch({ type: "SET_SAVED_DOCUMENT", key, value });
    await saveDocumentCheckpoint(sessionId, value);
  }, []);

  const setLessonMode = useCallback(async (enabled: boolean) => {
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    const session = key ? currentState.sessions[key] : undefined;
    if (!key || !session?.sessionId) return;
    const updated = await updateSessionLessonMode(
      session.sessionId,
      enabled,
      session.workspaceId ?? undefined,
    );
    dispatch({ type: "SET_LESSON_MODE", key, enabled: updated.preferences?.lesson_mode === true });
  }, []);

  const renameSessionTitle = useCallback(async (title: string) => {
    const trimmed = title.trim();
    if (!trimmed) return;
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    if (!key) return;
    const session = currentState.sessions[key];
    const sessionId = session?.sessionId;
    if (!sessionId) return;
    const updated = await updateSessionTitle(sessionId, trimmed);
    dispatch({
      type: "SET_SESSION_TITLE",
      key,
      title: updated.title || trimmed,
    });
  }, []);

  const newSession = useCallback(
    (configuration?: SessionConfiguration) => {
      const key = makeDraftKey();
      navigationEpoch.current++;
      dispatch({ type: "NEW_SESSION", key, configuration });
      // The provider stays mounted while /chat pages come and go. Restore
      // unsent first turns every time a page creates a fresh draft, too.
      dispatch({
        type: "ENSURE_DRAFT_SESSION",
        key,
        failedRecords: readFailedSubmissions(draftFailedSubmissionKey()),
      });
      return key;
    },
    [makeDraftKey],
  );

  const configureSession = useCallback(
    (configuration: SessionConfiguration, sessionKey?: string) => {
      dispatch({
        type: "CONFIGURE_SESSION",
        key: sessionKey,
        configuration,
      });
    },
    [],
  );

  const discardFailedSubmission = useCallback((messageId: number): boolean => {
    const currentState = stateRef.current;
    const key = currentState.selectedKey;
    const session = key ? currentState.sessions[key] : undefined;
    if (!key || !session || session.isStreaming) return false;
    const message = session.messages.find((item) => item.id === messageId);
    if (message?.role !== "user" || !message.failedSubmission || messageId >= 0 || !message.failedSubmissionId) return false;
    const storageKey = session.sessionId ?? draftFailedSubmissionKey();
    const rootId = message.requestSnapshot?.replacementRootSubmissionId ?? message.failedSubmissionId;
    const pendingEdits = readFailedSubmissions(storageKey, true).filter((record) => {
      const snapshot = record.requestSnapshot as MessageRequestSnapshot;
      return (snapshot?.replacementRootSubmissionId ?? snapshot?.replacesSubmissionId) === rootId;
    });
    for (const pendingEdit of pendingEdits) {
      if (pendingEdit.submissionId && !clearFailedSubmission(storageKey, pendingEdit.submissionId)) return false;
    }
    if (rootId !== message.failedSubmissionId && !clearFailedSubmission(storageKey, rootId)) return false;
    if (!clearFailedSubmission(storageKey, message.failedSubmissionId) && !message.failedSubmissionNotSaved) return false;
    dispatch({ type: "DISCARD_FAILED_SUBMISSION", key, messageId, submissionId: message.failedSubmissionId });
    return true;
  }, []);

  const editMessage = useCallback(
    async (messageId: number, newContent: string): Promise<boolean> => {
      const generation = runtimeGeneration.current;
      const trimmed = newContent.trim();
      if (!trimmed) return false;
      const currentState = stateRef.current;
      const key = currentState.selectedKey;
      if (!key) return false;
      const session = currentState.sessions[key];
      if (!session) return false;
      // Edits create a new branch via a fresh turn — block while one is
      // already running so we don't queue against an in-flight stream
      // (matches the delete-turn guard).
      if (session.isStreaming) return false;
      const local = session.messages.find((message) => message.id === messageId && message.role === "user");
      if (local?.failedSubmission && local.failedSubmissionId && local.requestSnapshot && !local.failedSubmissionNeedsReview) {
        if (!(await supportsSubmissionReplacement()) || generation !== runtimeGeneration.current) return false;
        const rootId = local.requestSnapshot.replacementRootSubmissionId ?? local.failedSubmissionId;
        const pending = readFailedSubmissions(session.sessionId ?? draftFailedSubmissionKey()).find((record) => {
          const snapshot = record.requestSnapshot as MessageRequestSnapshot;
          return (snapshot?.replacementRootSubmissionId ?? snapshot?.replacesSubmissionId) === rootId;
        });
        const sameEdit = pending?.content === trimmed;
        if (pending && !sameEdit) {
          const priorEdit = pending.requestSnapshot as MessageRequestSnapshot;
          if (!priorEdit.replacesSubmissionId || !priorEdit.replacementRequest) return false;
          try {
            // Before chaining another edit, resolve the uncertain predecessor.
            // It might never have reached the server, so replacing its ID alone
            // would leave the original delayed request free to be admitted.
            await replaceSubmission(priorEdit.replacesSubmissionId, priorEdit.replacementRequest);
            if (generation !== runtimeGeneration.current) return false;
          } catch { return false; }
        }
        const snapshot = { ...(sameEdit ? pending.requestSnapshot as MessageRequestSnapshot : local.requestSnapshot), content: trimmed };
        if (!sameEdit) {
          delete snapshot.replacementRequest;
          delete snapshot.replacesSubmissionId;
        }
        return sendMessage(trimmed, undefined, undefined, undefined, undefined, {
          requestSnapshotOverride: snapshot,
          retrySubmissionId: sameEdit ? pending.submissionId : undefined,
          replacesSubmissionId: sameEdit ? (pending.requestSnapshot as MessageRequestSnapshot).replacesSubmissionId : pending?.submissionId ?? local.failedSubmissionId,
          replacementRootSubmissionId: rootId,
          replacedMessageId: messageId,
          parentMessageId: local.parentMessageId != null && local.parentMessageId > 0 ? local.parentMessageId : null,
        });
      }
      let original: MessageItem | undefined;
      try {
        original = await resolvePersistedMessage(
          session.messages,
          messageId,
          "user",
          async () =>
            session.sessionId
              ? await loadSession(session.sessionId)
              : undefined,
        );
      } catch {
        return false;
      }
      if (!original || generation !== runtimeGeneration.current) return false;
      const parentId = original.parentMessageId ?? null;
      return sendMessage(
        trimmed,
        original.attachments,
        undefined,
        undefined,
        undefined,
        { parentMessageId: parentId,
          requestSnapshotOverride: (local?.requestSnapshot ?? original.requestSnapshot)
            ? { ...(local?.requestSnapshot ?? original.requestSnapshot)!, content: trimmed,
                replacesSubmissionId: undefined, replacementRequest: undefined } : undefined },
        undefined,
        undefined,
        undefined,
      );
    },
    [loadSession, sendMessage],
  );

  const retryFailedSubmission = useCallback(async (messageId: number): Promise<boolean> => {
    const current = stateRef.current;
    const key = current.selectedKey;
    const session = key ? current.sessions[key] : undefined;
    const message = session?.messages.find((item) => item.id === messageId);
    if (!key || !session || session.isStreaming || !message?.failedSubmission ||
      !message.failedSubmissionId || !message.requestSnapshot || message.failedSubmissionNeedsReview) return false;
    if (message.requestSnapshot.replacesSubmissionId && !(await supportsSubmissionReplacement())) return false;
    const rootId = message.requestSnapshot.replacementRootSubmissionId ?? message.failedSubmissionId;
    const pending = readFailedSubmissions(session.sessionId ?? draftFailedSubmissionKey()).find((record) => {
      const snapshot = record.requestSnapshot as MessageRequestSnapshot;
      return (snapshot?.replacementRootSubmissionId ?? snapshot?.replacesSubmissionId) === rootId;
    });
    if (pending && pending.submissionId !== message.failedSubmissionId) return editMessage(messageId, pending.content);
    // Move this exact local row to the active tail while retaining its causal
    // ID; retrying an older draft must never resend the newest row instead.
    dispatch({ type: "DISCARD_FAILED_SUBMISSION", key, messageId, submissionId: message.failedSubmissionId });
    return sendMessage(message.content, undefined, undefined, undefined, undefined, {
      requestSnapshotOverride: message.requestSnapshot, retrySubmissionId: message.failedSubmissionId,
      parentMessageId: message.parentMessageId != null && message.parentMessageId > 0 ? message.parentMessageId : null,
    });
  }, [sendMessage, editMessage]);

  const switchBranch = useCallback(
    (parentMessageId: number | null, childId: number) => {
      const currentState = stateRef.current;
      const key = currentState.selectedKey;
      if (!key) return;
      const session = currentState.sessions[key];
      if (!session || session.sessionUnavailable) return;
      navigationEpoch.current++;
      const parentKey =
        parentMessageId == null ? "null" : String(parentMessageId);
      const sessionId = session.sessionId;
      const nextSelections = sessionId && childId > 0 ? persistedBranchSelections({
        ...(session.branchViewRestored ? session.storedBranches : session.selectedBranches),
        [parentKey]: childId,
      }) : undefined;
      dispatch({
        type: "SET_SELECTED_BRANCH",
        key,
        parentKey,
        childId,
        storedBranches: nextSelections,
      });
      if (!sessionId || !nextSelections || Object.keys(nextSelections).length === 0) return;
      // Fire-and-forget — local state is the source of truth for the UI;
      // the server copy only matters for reload-time hydration.
      updateBranchSelection(sessionId, nextSelections).catch((err) => {
        console.warn("Failed to persist branch selection:", err);
      });
    },
    [],
  );

  const restoreBranchView = useCallback((sessionId: string, branches: Record<string, number>) => {
    dispatch({ type: "RESTORE_BRANCH_VIEW", key: sessionId, branches });
  }, []);

  const deleteTurn = useCallback(
    async (messageId: number) => {
      const generation = runtimeGeneration.current;
      const currentState = stateRef.current;
      const key = currentState.selectedKey;
      if (!key) return;
      const session = currentState.sessions[key];
      if (!session || !session.sessionId) return;
      if (session.isStreaming) return;
      // Same optimistic-id race as editMessage (#739): after loadSession
      // dispatches, stateRef can still hold the negative sentinel until
      // React commits. Resolve from the returned snapshot instead.
      let target: MessageItem | undefined;
      try {
        target = await resolvePersistedMessage(
          session.messages,
          messageId,
          "user",
          async () =>
            session.sessionId
              ? await loadSession(session.sessionId)
              : undefined,
        );
      } catch {
        return;
      }
      if (!target || typeof target.id !== "number" || target.id < 0 || generation !== runtimeGeneration.current) return;
      const effectiveId = target.id;
      try {
        await deleteMessage(session.sessionId, effectiveId);
        dispatch({ type: "DELETE_TURN", key, messageId: effectiveId });
      } catch (err) {
        console.error("Failed to delete turn:", err);
      }
    },
    [loadSession],
  );

  // Memoize the context value so consumers don't re-render on every render of
  // this provider. Without this wrap, every stream-event-driven reducer
  // dispatch produced a fresh object identity, cascading a re-render through
  // every adapter consumer (chat page, composer, sidebar) on each
  // token. The callbacks below are already stable via useCallback; the only
  // things that should change identity are derivedState, sessionStatuses,
  // and sidebarRefreshToken.
  const selectedBinding = state.selectedKey ? state.sessions[state.selectedKey]?.companionBinding : undefined;
  const companionBinding = selectedBinding && matchesDestination(selectedBinding, state.sessions[selectedBinding.sessionKey])
    ? selectedBinding : null;
  const value = useMemo<ChatContextValue>(
    () => ({
      state: derivedState,
      selectedSessionKey: state.selectedKey,
      companionRouteReady: routePublisher?.route ?? null,
      registerCompanionRouteReady,
      setTools,
      setCapability,
      setKBs,
      setLLMSelection,
      setMasteryPathId,
      setMasterySessionMode,
      setCourseId,
      setPersonaSelection,
      setResourceSelection,
      setLanguage,
      setReplyLanguageOverride,
      setLessonMode,
      saveReadingPlace,
      takeReaderActions,
      sendMessage,
      companionBinding,
      submitCompanionText,
      cancelCompanionTurn,
      cancelStreamingTurn,
      submitUserReply,
      regenerateLastMessage,
      resendLastMessage,
      deleteTurn,
      discardFailedSubmission,
      retryFailedSubmission,
      editMessage,
      switchBranch,
      restoreBranchView,
      renameSessionTitle,
      newSession,
      configureSession,
      loadSession,
      showCachedSession,
      loadMessageTrace,
      releaseMessageTrace,
      selectedSessionId: derivedState.sessionId,
      sessionStatuses,
      sidebarRefreshToken: state.sidebarRefreshToken,
    }),
    [
      derivedState,
      state.selectedKey,
      routePublisher,
      registerCompanionRouteReady,
      setTools,
      setCapability,
      setKBs,
      setLLMSelection,
      setMasteryPathId,
      setMasterySessionMode,
      setCourseId,
      setPersonaSelection,
      setResourceSelection,
      setLanguage,
      setReplyLanguageOverride,
      setLessonMode,
      saveReadingPlace,
      takeReaderActions,
      sendMessage,
      companionBinding,
      submitCompanionText,
      cancelCompanionTurn,
      cancelStreamingTurn,
      submitUserReply,
      regenerateLastMessage,
      resendLastMessage,
      deleteTurn,
      discardFailedSubmission,
      retryFailedSubmission,
      editMessage,
      switchBranch,
      restoreBranchView,
      renameSessionTitle,
      newSession,
      configureSession,
      loadSession,
      showCachedSession,
      loadMessageTrace,
      releaseMessageTrace,
      sessionStatuses,
      state.sidebarRefreshToken,
    ],
  );

  return <ChatCtx.Provider value={value}>{children}</ChatCtx.Provider>;
}

/** Transitional state adapter for surfaces that have not moved to store selectors yet. */
export function useChatStateAdapter() {
  const ctx = useContext(ChatCtx);
  if (!ctx)
    throw new Error(
      "useChatStateAdapter must be inside ChatStateAdapterProvider",
    );
  return ctx;
}
