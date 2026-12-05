"use client";

import { COMMAND_CONFIRMATION_FAILED } from "@/features/chat/transport/command-delivery";

import { ResourceReuseContext, useResourceReusePolicy } from "@/components/chat/home/ResourceReuse";
import { retainedKnowledgeBases } from "@/lib/resource-reuse";
import { knowledgeBaseRef } from "@/lib/knowledge-helpers";
import { scopedUrl } from "@/lib/workspace-scope";
import { watchingRoute } from "@/lib/learning-routes";

import { useChatWorkspaces } from "@/hooks/useChatWorkspaces";
import { useComposerResources } from "@/hooks/useComposerResources";
import { useWorkspaceBinding } from "@/hooks/useWorkspaceBinding";
import { useStudyReviewAvailability } from "@/features/study-review/useStudyReview";
import type { ReviewLaunch } from "@/features/study-review/ChatStudyReview";
import {
  focusResearchQuestion,
  planResearchReturn,
  researchPair,
  researchReturnAnchor,
  lastResearchReply,
} from "@/features/study-review/research";
import { branchAtMessage, messageAtReadingPosition, savedMessageId } from "@/features/continue/model";
import KeepPlaceButton from "@/features/continue/KeepPlaceButton";
import { useSearchParams } from "next/navigation";
import dynamic from "next/dynamic";
import {
  type KeyboardEvent,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import {
  RECOVERY_PRINCIPAL_CHANGED,
  recoveryAccountRevision,
  recoveryPrincipal,
} from "@/lib/recovery-principal";
import { useChatRouteSession } from "@/features/chat/controllers/useChatRouteSession";
import { getReadingAsk, subscribeReadingAsk } from "@/lib/reading-turn-state";
import { waitForReplyLanguageSave } from "@/features/chat/controllers/reply-language-save";

import {
  AlertCircle,
  ClipboardCheck,
  GraduationCap,
  NotebookPen,
  PenLine,
  type LucideIcon,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import type { DocumentSource, SavedDocument } from "@/lib/session-api";
import { useDocumentSources } from "@/features/chat/controllers/use-document-sources";
import type { SelectedRecord } from "@/lib/notebook-selection-types";
import type { SelectedHistorySession } from "@/components/chat/HistorySessionPicker";
import type { SelectedQuestionEntry } from "@/components/chat/QuestionBankPicker";
import ChatComposer, { type ComposerClaim } from "@/components/chat/home/ChatComposer";
import {
  LazyChatMessageList,
  preloadChatMessageList,
} from "@/features/chat/messages/LazyChatMessageList";
import { TurnNavigator } from "@/components/chat/home/TurnNavigator";
import SessionLoadingView from "@/components/chat/home/SessionLoadingView";
import {
  SESSION_LOAD_TIMEOUT_MS,
  shouldSurfaceLoadFailure,
} from "@/lib/session-load";
import StarterSuggestions from "@/components/chat/home/StarterSuggestions";
import { buildSessionActivity } from "@/lib/session-activity";
import Tooltip from "@/shared/ui/Tooltip";
import SessionViewerPanel, {
  type SessionViewerPanelHandle,
} from "@/components/chat/home/LazySessionViewerPanel";
import SelectionLearningLayer from "@/components/chat/home/SelectionLearningLayer";
import {
  QuizFollowupProvider,
  useQuizFollowupController,
} from "@/context/QuizFollowupContext";
import { ExplanationProvider } from "@/context/ExplanationContext";
import { LittleAvenExplanationBridge } from "@/features/chat/components/LittleAvenExplanationBridge";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
import { useQuietFoundation } from "@/hooks/useQuietFoundation";
import { audioPolicyEnabled, quietPolicyEnabled } from "@/lib/explanation-policy";
import {
  GeogebraTabProvider,
  useGeogebraTabOpener,
} from "@/context/GeogebraTabContext";
import { BookmarkPlus, BookOpenCheck, ChevronRight, Download, FolderOpen, PanelRight } from "lucide-react";
import Link from "next/link";
import {
  useChatStateAdapter,
  type MessageAttachment,
  type MessageItem,
  type MessageRequestSnapshot,
} from "@/features/chat/ChatStateAdapter";
import { useAppShell } from "@/context/AppShellContext";
import { readStoredResponseLanguage } from "@/context/app-shell-storage";
import { RESPONSE_LANGUAGE_OPTIONS } from "@/lib/response-language-options";

import type { FilePreviewSource } from "@/components/chat/preview/previewerFor";
import type { LLMSelection, StreamEvent } from "@/features/chat/model/protocol";
import { selectAttachmentProcessing } from "@/features/chat/selectors/attachment-processing";
import {
  extractBase64FromDataUrl,
  readFileAsDataUrl,
} from "@/lib/file-attachments";
import {
  fileToPendingAttachment,
  selectAttachmentFiles,
  type PendingAttachment,
} from "@/features/chat/controllers/pending-attachments";
import { readChatLaunchIntent } from "@/lib/chat-launch-intent";
import { useAttachmentLimits } from "@/lib/attachment-limits";
import {
  hasPendingAskUser,
  hasPendingUserCard,
  pendingAskUserKeyInMessages,
  REPLY_SENT_AS_NEW_MESSAGE,
} from "@/lib/ask-user-state";
import { notify } from "@/lib/notifications";
import { copyText } from "@/lib/clipboard";
import { useChatAutoScroll } from "@/hooks/useChatAutoScroll";
import { useContextBudget } from "@/hooks/useContextBudget";
import { useMeasuredHeight } from "@/hooks/useMeasuredHeight";
import { useSetupSync } from "@/hooks/useSetupSync";
import { listCourses, type StudyCourse } from "@/lib/courses-api";
import { consumePendingPrompt } from "@/lib/pending-prompt";
import {
  fetchSessionAskHint,
  getLessonCapabilities,
  updateSessionOrganization,
} from "@/lib/session-api";
import { type LessonUnit, unitHash } from "@/lib/lesson-units";
import {
  DEFAULT_QUIZ_CONFIG,
  buildQuizWSConfig,
  type DeepQuestionFormConfig,
} from "@/lib/quiz-types";
import {
  DEFAULT_VISUALIZE_CONFIG,
  buildVisualizeWSConfig,
  type VisualizeFormConfig,
} from "@/lib/visualize-types";
import {
  buildResearchWSConfig,
  createEmptyResearchConfig,
  validateResearchConfig,
  type DeepResearchFormConfig,
  type OutlineItem,
} from "@/lib/research-types";
import { listKnowledgeBases } from "@/features/knowledge/api/catalog";
import { getSubagentSettings } from "@/lib/subagents-api";
import { useLLMOptions } from "@/hooks/useLLMOptions";
import {
  getEnabledOptionalTools,
  invalidateEnabledOptionalToolsCache,
} from "@/lib/tools-settings";
import {
  ALL_TOOLS,
  getChatCapability,
  type ToolName,
} from "@/features/capabilities/presentation";
import { useCapabilityCatalog } from "@/features/capabilities/useCapabilityCatalog";
import { browserStorage } from "@/shared/storage";
import { downloadChatMarkdown } from "@/lib/chat-export";
import { buildChatOutline, scrollToChatTurn } from "@/lib/chat-outline";
import { buildVisiblePath } from "@/lib/message-branches";
import { buildConversationNotebookSave } from "@/lib/conversation-notebook-save";
import { isPlaceholderSessionTitle } from "@/lib/session-title";
import type { SpaceMemoryFile } from "@/lib/space-items";
import {
  selectedBooksToPayload,
  type SelectedBookReference,
} from "@/lib/book-references";
import {
  selectedReadingsToPayload,
  type SelectedReadingReference,
} from "@/lib/reading-references";
import {
  READER_ACTION_EVENT,
  type ReaderActionPayload,
  type ReaderGotoPayload,
} from "@/lib/reading-reader-action";
import {
  normalizeSelectedText,
  textFromDomSelection,
  verifiedSelectionUnit,
  type SelectionTutorContext,
} from "@/lib/selection-tutor";
import { selectionTouchesFigure } from "@/lib/figure-selection";
import { shouldReturnToChatAfterResearch } from "@/lib/deep-research-report";

// Shown only while a Quiet or Interactive lesson plays, so it loads on demand and
// stays out of the static /chat bundle (route budget, scripts/route_budgets.mjs).
const QuietLessonPlayer = dynamic(
  () => import("@/features/chat/components/QuietLessonPlayer").then((m) => m.QuietLessonPlayer),
  { ssr: false },
);
const FilePreviewDrawer = dynamic(() => import("@/components/chat/preview/FilePreviewDrawer"), { ssr: false });
// "Ask about this" from the document panel: loaded once a passage is asked about.
const ContinueReading = dynamic(() => import("@/components/chat/home/ContinueReading"), { ssr: false });
const ReadingAskChip = dynamic(() => import("@/components/chat/home/ReadingAskChip"), { ssr: false });
const DocumentSourceControls = dynamic(() => import("@/components/chat/home/DocumentSourceControls"), { ssr: false });
const NotebookRecordPicker = dynamic(
  () => import("@/components/notebook/NotebookRecordPicker"),
  {
    ssr: false,
  },
);
const HistorySessionPicker = dynamic(
  () => import("@/components/chat/HistorySessionPicker"),
  {
    ssr: false,
  },
);
const MyAgentsPicker = dynamic(
  () => import("@/components/chat/MyAgentsPicker"),
  {
    ssr: false,
  },
);
const QuestionBankPicker = dynamic(
  () => import("@/components/chat/QuestionBankPicker"),
  {
    ssr: false,
  },
);
const MemoryPicker = dynamic(() => import("@/components/chat/MemoryPicker"), {
  ssr: false,
});
const BookReferencePicker = dynamic(
  () => import("@/components/chat/BookReferencePicker"),
  {
    ssr: false,
  },
);
const ReadingReferencePicker = dynamic(
  () => import("@/components/chat/ReadingReferencePicker"),
  {
    ssr: false,
  },
);
const SaveToNotebookModal = dynamic(
  () => import("@/components/notebook/SaveToNotebookModal"),
  {
    ssr: false,
  },
);
// Activity-panel config card hosts the capability-specific form (Quiz /
// Animator / Visualize / Research). Lazy-loaded so capabilities that
// don't need a form (Chat / Solve) don't ship the form JS.
const CapabilityConfigCard = dynamic(
  () => import("@/components/chat/home/CapabilityConfigCard"),
  {
    ssr: false,
  },
);
const QuizConfigPanel = dynamic(
  () => import("@/components/quiz/QuizConfigPanel"),
  { ssr: false },
);
const VisualizeConfigPanel = dynamic(
  () => import("@/components/visualize/VisualizeConfigPanel"),
  {
    ssr: false,
  },
);
const ResearchConfigPanel = dynamic(
  () => import("@/components/research/ResearchConfigPanel"),
  {
    ssr: false,
  },
);

/* ------------------------------------------------------------------ */
/*  Type & data definitions                                           */
/* ------------------------------------------------------------------ */

interface KnowledgeBase {
  name: string;
  is_default?: boolean;
  metadata?: {
    /** Connected-source kind, e.g. "obsidian" | "subagent". */
    type?: string;
    /** Backend of a connected subagent: "claude_code" | "codex" | "partner". */
    agent_kind?: string;
    rag_provider?: string;
  };
  statistics?: {
    rag_provider?: string;
  };
}

/* ------------------------------------------------------------------ */
/*  Helpers                                                           */
/* ------------------------------------------------------------------ */


/* ------------------------------------------------------------------ */
/*  Chat page                                                         */
/* ------------------------------------------------------------------ */

const InteractiveLessonControls = dynamic(
  () => import("./InteractiveLessonControls").then(module => module.InteractiveLessonControls),
  { ssr: false },
);

function subscribeRecoveryPrincipal(listener: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, listener);
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, listener);
}

const ChatStudyReview = dynamic(() => import("@/features/study-review/ChatStudyReview"), { ssr: false });
const ChatResearchConnection = dynamic(() => import("@/features/study-review/ChatResearchConnection"), { ssr: false });
const ContinueCard = dynamic(() => import("@/features/continue/ContinueCard"), { ssr: false });
const LearningOfferPreview = dynamic(() => import("@/features/learning-offers/LearningOfferPreview"), { ssr: false });

// The last living_document flag read. The first reply's /chat -> /chat/<id> hop
// remounts this page; starting from it keeps the reader-action listener up
// while the remounted page re-reads its capabilities.
let livingDocumentFlag: boolean | undefined;

export default function ChatWorkspace() {
  const account = useSyncExternalStore(subscribeRecoveryPrincipal, recoveryAccountRevision, () => 0);
  return <AccountChatWorkspace key={account} />;
}

function AccountChatWorkspace() {
  const [explanationCoordinator] = useState(() => createExplanationCoordinator());
  const [quietAllowed, setQuietAllowed] = useState(false);
  const [interactiveAllowed, setInteractiveAllowed] = useState(false);
  // Warm the on-demand lesson player once a lesson mode can start, so starting one never waits for it.
  useEffect(() => {
    if (quietAllowed || interactiveAllowed) void import("@/features/chat/components/QuietLessonPlayer");
  }, [quietAllowed, interactiveAllowed]);
  const availableAudioModes = useMemo(() => [
    ...(quietAllowed ? ["quiet" as const] : []),
    ...(interactiveAllowed ? ["interactive" as const] : []),
  ], [quietAllowed, interactiveAllowed]);
  const { router, sessionId: sessionIdParam } = useChatRouteSession();
  const searchParams = useSearchParams();
  const requestedWorkspaceId = searchParams.get("dt_workspace") ?? searchParams.get("workspace") ?? null;
  const reviewWorkspace = requestedWorkspaceId ?? "";
  const principal = useSyncExternalStore(subscribeRecoveryPrincipal, recoveryPrincipal, () => null);
  const continueEnabled = principal?.startsWith("user:") === true;
  const reviewScope = useStudyReviewAvailability(reviewWorkspace);
  const [reviewLaunch, setReviewLaunch] = useState<(ReviewLaunch & { sessionId: string; workspace: string }) | null>(null);
  const closeReview = useCallback(() => setReviewLaunch(null), []);
  const { t } = useTranslation();
  const {
    capabilities,
    visibleCapabilities,
    isLoading: isCapabilityCatalogLoading,
  } = useCapabilityCatalog();
  const { setActiveSessionId, language: appLanguage } = useAppShell();

  const {
    state,
    setTools,
    setCapability,
    configureSession,
    setKBs,
    setLLMSelection,
    setPersonaSelection,
    setResourceSelection,
    setReplyLanguageOverride,
    setLessonMode,
    saveReadingPlace,
    takeReaderActions,
    sendMessage,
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
    newSession,
    loadSession,
    showCachedSession,
    selectedSessionKey,
    registerCompanionRouteReady,
    loadMessageTrace,
    releaseMessageTrace,
    renameSessionTitle,
    setCourseId,
  } = useChatStateAdapter();
  const inputSessionKey = useRef(state.sessionKey);
  inputSessionKey.current = state.sessionKey;
  const viewerPanelRef = useRef<SessionViewerPanelHandle | null>(null);
  const [livingDocument, setLivingDocument] = useState(livingDocumentFlag === true);
  const sourceSessionId = livingDocument && !state.workspaceMode && (
    state.hasDocumentSources || state.messages.some(message =>
      message.attachments?.some(({ filename, mime_type }) => mime_type === "application/pdf" || /\.pdf$/i.test(filename ?? "")),
    )
  ) ? state.sessionId : null;
  const {
    sources: documentSources, updating: updatingSources, hasError: sourceUpdateError,
    update: updateSource, pendingUpdate: pendingSourceUpdate, isExcluded: isExcludedSource,
  } = useDocumentSources(sourceSessionId, state.isStreaming, state.messages.at(-1)?.id);
  const readDocumentContext = useCallback(() => {
    if (!livingDocument || state.workspaceMode || !state.sessionId) return undefined;
    const context = viewerPanelRef.current?.readDocumentContext?.();
    if (context?.sessionId !== state.sessionId || isExcludedSource(context.fields.reading_material_id)) return undefined;
    return context;
  }, [isExcludedSource, livingDocument, state.sessionId, state.workspaceMode]);
  const canUseVoiceDocument = useCallback(async (materialId: string | null | undefined) => {
    const changingSource = pendingSourceUpdate();
    if (changingSource && !await changingSource) return false;
    return !materialId || !isExcludedSource(materialId);
  }, [isExcludedSource, pendingSourceUpdate]);

  const quiet = useQuietFoundation({ coordinator: explanationCoordinator, sessionId: state.sessionId ?? null,
    available: quietAllowed || interactiveAllowed, availableModes: availableAudioModes, checkpoint: state.learningExperience,
    workspaceId: state.workspaceId || "", continueBatch: async (messageId, intent, mode, isCurrent) => {
      const changingSource = pendingSourceUpdate();
      if ((changingSource && !await changingSource) || inputSessionKey.current !== state.sessionKey || !isCurrent()) return false;
      const documentContext = readDocumentContext();
      return sendMessage(t("Continue the lesson."), undefined, undefined, undefined, undefined,
        { lessonContinue: { stretchMessageId: messageId }, learningMode: mode, explanationIntent: intent,
          ...(documentContext ? { documentContext } : {}) });
    } });
  const { onDisplayed: displayQuietBatch, snapshot: { restorationSequence: quietRestorationSequence }, prepareStart: prepareQuietStart,
    beforeInput: retireQuietInput, captureInputFence: captureQuietInputFence } = quiet;
  const onLessonDisplayed = useCallback((messageId: number, units: readonly LessonUnit[]) => {
    if (state.isStreaming) return;
    const message = state.messages.find(item => item.id === messageId);
    if (!message || message.role !== "assistant") return;
    const index = state.messages.indexOf(message);
    const question = state.messages.find(item => item.id === message.parentMessageId)
      ?? state.messages.slice(0, index).findLast(item => item.role === "user");
    const intent = question?.requestSnapshot?.explanationIntent;
    if (!intent && quietRestorationSequence === 0) return;
    const done = message.events?.findLast(event => event.type === "done");
    const turnId = done?.turn_id || message.turnId || message.trace?.turn_id;
    const completed = done?.metadata?.status === "completed" || message.turnStatus === "completed";
    if (!question?.id || !turnId || !completed) return;
    void displayQuietBatch({ messageId, questionMessageId: question.id, questionIntent: intent ?? undefined,
      rawContent: message.rawContent ?? message.content, units, turnId, completed: true,
      language: question.requestSnapshot?.replyLanguageOverride || state.language }).catch(() => {
        explanationCoordinator.dispatch({ type: "STOP" });
      });
  }, [explanationCoordinator, displayQuietBatch, quietRestorationSequence, state.isStreaming, state.messages, state.language]);

  const entrySessionId = useRef(state.sessionId);
  const [replyLanguageSavingKey, setReplyLanguageSavingKey] = useState<string | null>(null);
  const replyLanguageSaveRef = useRef<{ key: string; pending: Promise<void> } | null>(null);
  const handleReplyLanguageChange = useCallback((value: string) => {
    const language = value || null;
    const key = state.sessionKey;
    const pending = setReplyLanguageOverride(language);
    replyLanguageSaveRef.current = { key, pending };
    setReplyLanguageSavingKey(key);
    void pending
      .catch((error: unknown) => {
        notify(error instanceof Error ? error.message : t("Action failed"));
      })
      .finally(() => {
        if (replyLanguageSaveRef.current?.pending === pending) {
          replyLanguageSaveRef.current = null;
          setReplyLanguageSavingKey(null);
        }
      });
  }, [setReplyLanguageOverride, state.sessionKey, t]);

  // Lesson mode is an internal, per-conversation opt-in: the toggle exists only
  // while the server's reader flag is on, and units render only when both hold.
  const [lessonReaderFlag, setLessonReaderFlag] = useState(false);
  // Typed lesson figures: a server flag (off by default), honoured only with the reader.
  const [lessonFiguresFlag, setLessonFiguresFlag] = useState(false);
  useEffect(() => {
    let live = true;
    let pending = false;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let controller: AbortController | undefined;
    const refresh = async () => {
      if (!live || pending) return;
      pending = true;
      if (retry) clearTimeout(retry);
      controller = new AbortController();
      const deadline = setTimeout(() => controller?.abort(), 5000);
      try {
        const caps = await getLessonCapabilities({ fresh: true, signal: controller.signal });
        if (!live) return;
        setLessonReaderFlag(caps.reader);
        setLessonFiguresFlag(caps.figures === true);
        setLivingDocument((livingDocumentFlag = caps.living_document === true));
        setLessonGenerationFlag(caps.generation);
        setQuietAllowed(quietPolicyEnabled(caps) && caps.reader && caps.grounded_exploration_anchors);
        setInteractiveAllowed(audioPolicyEnabled(caps, "interactive") && caps.reader && caps.grounded_exploration_anchors);
        setSelectionActions(caps.selection_actions ?? []);
      } catch {
        // A cold server or temporary disconnect must not hide modes until reload.
        if (live) retry = setTimeout(() => void refresh(), 5000);
      } finally {
        clearTimeout(deadline);
        pending = false;
      }
    };
    const onAvailable = () => { void refresh(); };
    onAvailable();
    window.addEventListener("online", onAvailable);
    window.addEventListener("focus", onAvailable);
    return () => {
      live = false;
      controller?.abort();
      if (retry) clearTimeout(retry);
      window.removeEventListener("online", onAvailable);
      window.removeEventListener("focus", onAvailable);
    };
  }, []);
  const [lessonGenerationFlag, setLessonGenerationFlag] = useState(false);
  // Learning actions the server accepts on a selection; empty keeps today's
  // single "Ask Little Aven" button (feature flag off).
  const [selectionActions, setSelectionActions] = useState<string[]>([]);
  const lessonReader = lessonReaderFlag && state.lessonMode === true;
  const toggleLessonMode = useCallback(() => {
    void setLessonMode(!state.lessonMode).catch((error: unknown) => {
      notify(error instanceof Error ? error.message : t("Action failed"));
    });
  }, [setLessonMode, state.lessonMode, t]);

  const resourceReuse = useResourceReusePolicy(state.sessionKey || "draft", state.messages[0]?.id);
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[]>([]);
  const [knowledgeBasesLoaded, setKnowledgeBasesLoaded] = useState(false);
  const availableKbNames = useMemo(
    () => new Set(knowledgeBases.map(knowledgeBaseRef)),
    [knowledgeBases],
  );
  // Sent-message reference chips show the readable KB name; the snapshot
  // stores the qualified ref, so the label is resolved through this map.
  const kbDisplayNames = useMemo(
    () => Object.fromEntries(knowledgeBases.map((kb) => [knowledgeBaseRef(kb), kb.name])),
    [knowledgeBases],
  );
  // A connected agent to preselect once it loads, from `?agent=<name>` on the
  // URL (the partner list page links here to drop straight into a chat with a
  // partner). Captured once at first client render — the URL is rewritten to
  // `/chat/<sessionId>` as soon as the new session is created, dropping the
  // query — so we can't read it later from the live search params.
  const pendingAgentRef = useRef<string | null | undefined>(undefined);
  if (pendingAgentRef.current === undefined) {
    pendingAgentRef.current =
      typeof window === "undefined"
        ? null
        : new URLSearchParams(window.location.search).get("agent");
  }
  // Which course this conversation belongs to. Lives in chat state (not a
  // one-shot ref) because the binding is now visible and changeable in the
  // composer for the whole life of the conversation, not only on the turn that
  // created it: a `?course=` link seeds it, the pill edits it, and the server's
  // session preferences are the truth whenever an existing session is opened.
  const courseId = state.courseId;
  const [courses, setCourses] = useState<StudyCourse[]>([]);
  // Which workspace's files this conversation shares. The list is shared with
  // the sidebar groups and the settings page through one hook, so a workspace
  // created or renamed elsewhere shows up here without a reload.
  const { workspaces, error: workspaceListError, status: workspaceListStatus } = useChatWorkspaces();
  const { selectWorkspace: handleSelectWorkspace, error: workspaceError, pending: workspacePending } = useWorkspaceBinding(state, configureSession);
  // What the composer's skill / MCP pickers may offer, clipped to what this
  // conversation's workspace already allows.
  const resourceCatalog = useComposerResources(state.workspaceId, workspaces);
  const [draftTaskSelections, setDraftTaskSelections] = useState<Record<string, string[]>>({});
  const draftTaskIds = useMemo(
    () => draftTaskSelections[state.sessionKey] ?? [],
    [draftTaskSelections, state.sessionKey],
  );
  const activeWorkspace = useMemo(
    () =>
      state.workspaceId
        ? (workspaces.find(
            (row) => row.workspace_id === state.workspaceId,
          ) ?? null)
        : null,
    [state.workspaceId, workspaces],
  );
  // The course this conversation was *launched* into, and whether its defaults
  // have been applied. A course declares the mode and persona its conversations
  // start in; applying them to an existing transcript would silently rewrite
  // how an ongoing conversation behaves, so they only ever seed a fresh one.
  const launchCourseRef = useRef<string | null>(null);
  const launchIntentAppliedRef = useRef(false);
  const courseDefaultsAppliedRef = useRef(false);
  useEffect(() => {
    void listCourses()
      .then(setCourses)
      // No courses to offer is a legitimate answer, and the pill degrades to
      // an empty menu with a link to make one.
      .catch(() => setCourses([]));
  }, []);
  const agentPreselectDoneRef = useRef(false);
  const {
    options: llmOptions,
    activeDefault: activeLLMDefault,
    loading: llmOptionsLoading,
    error: llmOptionsError,
    refresh: refreshLLMOptions,
  } = useLLMOptions();
  // User-toggleable tools the user has enabled in /settings#tools. This is
  // the single source of truth for which optional tools the chat agent may
  // use; the chat composer no longer exposes a picker.
  const [userEnabledTools, setUserEnabledTools] = useState<string[] | null>(
    null,
  );
  const [attachments, setAttachments] = useState<PendingAttachment[]>([]);
  const attachmentLimits = useAttachmentLimits();
  const [dragging, setDragging] = useState(false);
  const [attachmentError, setAttachmentError] = useState<string | null>(null);
  const [previewRequest, setPreviewRequest] = useState<FilePreviewSource | null>(null);
  const [previewDrawerPhase, setPreviewDrawerPhase] = useState<"idle" | "loading" | "ready">("idle");
  const previewSource = previewDrawerPhase === "ready" ? previewRequest : null;
  // Right-side panels — Activity (floating cards) and Viewer (full sidebar
  // with tabs for file previews + web pages). Each independently togglable
  // and persisted across reloads.
  //
  // We initialise both to `false` so the SSR-rendered HTML matches the
  // first client render exactly (no hydration mismatch). The persisted
  // preference is then applied in a post-mount effect below.
  // Single right-side panel: the Activity/Viewer. Its home view is the
  // session activity; files and web pages open as tabs alongside it.
  const [viewerPanelOpen, setViewerPanelOpen] = useState(false);
  const [selectionTutorPrompt, setSelectionTutorPrompt] = useState<{
    text: string;
    sourceMessageId: number;
    sourceMessageText: string;
    sourceMessageRole: SelectionTutorContext["sourceMessageRole"];
    unitContract?: string | null;
    unitId?: string | null;
    unitHash?: string | null;
    left: number;
    top: number;
    /** The selection's bounding box, for the learning-action menu. */
    rect: { left: number; top: number; right: number; bottom: number };
  } | null>(null);
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (browserStorage.readRaw("local", "dt:chat:viewer-panel") === "1") {
      setViewerPanelOpen(true);
    }
  }, []);
  const setViewerOpen = useCallback((next: boolean) => {
    setViewerPanelOpen(next);
    if (typeof window !== "undefined") {
      browserStorage.writeRaw(
        "local",
        "dt:chat:viewer-panel",
        next ? "1" : "0",
      );
    }
  }, []);
  const toggleViewerPanel = useCallback(() => {
    setViewerPanelOpen((prev) => {
      const next = !prev;
      if (typeof window !== "undefined") {
        browserStorage.writeRaw(
          "local",
          "dt:chat:viewer-panel",
          next ? "1" : "0",
        );
      }
      return next;
    });
  }, []);
  /**
   * Force the panel open on its Activity home. Used by the send-gate when the
   * user tries to send while the active capability still needs its config
   * confirmed — the config card lives on the Activity home, so we open the
   * panel and switch to it. Also used by the capability-switch auto-open
   * effect below.
   */
  const [openDocumentSession, setOpenDocumentSession] = useState<string | null>(null);
  const savedDocument = state.savedDocument;
  const readingAsk = useSyncExternalStore(subscribeReadingAsk, getReadingAsk, () => null);
  const ensureActivityPanelOpen = useCallback(() => {
    setViewerOpen(true);
    viewerPanelRef.current?.focusActivityHome();
  }, [setViewerOpen]);
  const attachmentErrorTimer = useRef<ReturnType<typeof setTimeout> | null>(
    null,
  );
  const [capMenuOpen, setCapMenuOpen] = useState(false);
  const [quizConfig, setQuizConfig] = useState<DeepQuestionFormConfig>({
    ...DEFAULT_QUIZ_CONFIG,
  });
  const [quizValidationErrors, setQuizValidationErrors] = useState<string[]>(
    [],
  );
  const [quizPdf, setQuizPdf] = useState<File | null>(null);
  const [visualizeConfig, setVisualizeConfig] = useState<VisualizeFormConfig>({
    ...DEFAULT_VISUALIZE_CONFIG,
  });
  const [researchConfig, setResearchConfig] = useState<DeepResearchFormConfig>(
    createEmptyResearchConfig(),
  );
  // Capability-config confirmation gate.
  //
  // For capabilities that need explicit configuration (Quiz, Visualize,
  // Research), the user must click *Confirm* in the right-side Activity
  // panel before sending. Any subsequent edit to the underlying config
  // invalidates the confirmation, so the user re-confirms once they've
  // adjusted settings. Capability switches also reset this flag.
  const [capabilityConfigConfirmed, setCapabilityConfigConfirmed] =
    useState(false);
  // Per-session persistence of the capability-config form. The form lives
  // in local React state, so anything that remounts the page (browser
  // back/forward to /chat/<id>, URL-driven session swap, etc.) would
  // otherwise wipe a confirmed-and-already-sent setup back to defaults.
  // Storing the form by sessionId in localStorage keeps the selections —
  // and the Confirmed badge — stable for the rest of the session.
  // The entry can hold free text (a quiz topic, a paper path), so it is kept
  // per account: another account on the same browser never reads it.
  const storagePrincipal = useSyncExternalStore(
    subscribeRecoveryPrincipal,
    recoveryPrincipal,
    () => null,
  );
  const capabilityConfigStorageKey = useMemo(() => {
    const sid = state.sessionId || sessionIdParam || "";
    return sid && storagePrincipal
      ? `dt:chat:capability-config:${encodeURIComponent(storagePrincipal)}:${sid}`
      : null;
  }, [state.sessionId, sessionIdParam, storagePrincipal]);
  useEffect(() => {
    // Entries written before they were scoped have no known owner: drop them.
    const sid = state.sessionId || sessionIdParam || "";
    if (sid) browserStorage.removeRaw("local", `dt:chat:capability-config:${sid}`);
  }, [state.sessionId, sessionIdParam]);
  const lastHydratedConfigKeyRef = useRef<string | null>(null);
  // Hydrate the form configs on first encounter of each session id, so
  // the user's prior selections come back when they return to a session.
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!capabilityConfigStorageKey) return;
    if (lastHydratedConfigKeyRef.current === capabilityConfigStorageKey) return;
    lastHydratedConfigKeyRef.current = capabilityConfigStorageKey;
    const raw = browserStorage.readRaw("local", capabilityConfigStorageKey);
    if (!raw) return;
    try {
      const parsed = JSON.parse(raw) as {
        quizConfig?: DeepQuestionFormConfig;
        visualizeConfig?: VisualizeFormConfig;
        researchConfig?: DeepResearchFormConfig;
        capabilityConfigConfirmed?: boolean;
      };
      if (parsed.quizConfig) setQuizConfig(parsed.quizConfig);
      if (parsed.visualizeConfig) setVisualizeConfig(parsed.visualizeConfig);
      if (parsed.researchConfig) setResearchConfig(parsed.researchConfig);
      if (typeof parsed.capabilityConfigConfirmed === "boolean") {
        setCapabilityConfigConfirmed(parsed.capabilityConfigConfirmed);
      }
    } catch {
      /* corrupted entry — ignore */
    }
  }, [capabilityConfigStorageKey]);
  // Persist on every change. Write is synchronous and small, and
  // localStorage already de-dupes identical writes at the browser level.
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!capabilityConfigStorageKey) return;
    browserStorage.writeRaw(
      "local",
      capabilityConfigStorageKey,
      JSON.stringify({
        quizConfig,
        visualizeConfig,
        researchConfig,
        capabilityConfigConfirmed,
      }),
    );
  }, [
    capabilityConfigStorageKey,
    quizConfig,
    visualizeConfig,
    researchConfig,
    capabilityConfigConfirmed,
  ]);
  const [showSaveModal, setShowSaveModal] = useState(false);
  const [showNotebookPicker, setShowNotebookPicker] = useState(false);
  const [showBookPicker, setShowBookPicker] = useState(false);
  const [showReadingPicker, setShowReadingPicker] = useState(false);
  const [showHistoryPicker, setShowHistoryPicker] = useState(false);
  const [showAgentsPicker, setShowAgentsPicker] = useState(false);
  const [showQuestionBankPicker, setShowQuestionBankPicker] = useState(false);
  // Session persona selector (toolbar chip / `/persona` / @space entry all
  // open the same dropdown). The selection itself lives in the unified chat
  // context (state.personaSelection) so it follows the session.
  const [personaSelectorOpen, setPersonaSelectorOpen] = useState(false);
  const [showMemoryPicker, setShowMemoryPicker] = useState(false);
  const [spaceMenuOpen, setSpaceMenuOpen] = useState(false);
  const [selectedNotebookRecords, setSelectedNotebookRecords] = useState<
    SelectedRecord[]
  >([]);
  const [selectedBookReferences, setSelectedBookReferences] = useState<
    SelectedBookReference[]
  >([]);
  const [selectedReadingReferences, setSelectedReadingReferences] = useState<
    SelectedReadingReference[]
  >([]);
  const [selectedHistorySessions, setSelectedHistorySessions] = useState<
    SelectedHistorySession[]
  >([]);
  // Imported-agent conversation references. Same shape as history sessions —
  // they fold into the same history_references payload (see below), so the
  // backend treats them identically; the separate state only keeps the
  // composer's "My Agents" group distinct from "Chat History".
  const [selectedAgentSessions, setSelectedAgentSessions] = useState<
    SelectedHistorySession[]
  >([]);
  const [selectedQuestionEntries, setSelectedQuestionEntries] = useState<
    SelectedQuestionEntry[]
  >([]);
  const [selectedMemoryFiles, setSelectedMemoryFiles] = useState<
    SpaceMemoryFile[]
  >([]);
  const dragCounter = useRef(0);
  const capMenuRef = useRef<HTMLDivElement>(null);
  const capBtnRef = useRef<HTMLButtonElement>(null);
  const spaceMenuRef = useRef<HTMLDivElement>(null);
  const spaceBtnRef = useRef<HTMLButtonElement>(null);
  const initialLoadRef = useRef(false);
  // Session-loading overlay: shown while navigating from chat-history →
  // session detail. Holds an AbortController so the user can cancel.
  const [sessionLoading, setSessionLoading] = useState(false);
  // A load that ended without a session: terminal, and retryable. Kept
  // separate from `sessionLoading` so the overlay can tell "still
  // arriving" apart from "never arrived".
  const [sessionLoadFailed, setSessionLoadFailed] = useState(false);
  const loadAbortRef = useRef<AbortController | null>(null);
  /** The session this page selected for its current route (null route = /chat). */
  const [routeSelection, setRouteSelection] = useState<{ route: string | null; key: string } | null>(null);
  // Bridge ref: ``ChatComposer`` writes a prefill function into this on
  // mount; ``ChatMessageList`` reads it via ``handlePrefillComposer`` so an
  // ``AskUserOptions`` chip click can drop text into the composer textarea.
  const prefillInputRef = useRef<((text: string) => void) | null>(null);
  const handlePrefillComposer = useCallback((text: string) => {
    prefillInputRef.current?.(text);
  }, []);

  // A message handed over by another page (Settings' "set up with AVEN"
  // button). Prefilled rather than sent: the user reads what will be asked and
  // presses enter themselves. Consumed once, so a refresh does not retype it.
  //
  // Retried on a short bounded schedule rather than fired once: the composer
  // installs its prefill bridge from its own effect, and it is not mounted at
  // all while a session is still loading. A single attempt would land on a null
  // ref and drop the message silently — the user arrives from Settings at an
  // empty box with no idea the button did anything.
  useEffect(() => {
    // Two producers: the Settings hub writes the unscoped slot, and a Course
    // Study hand-off to chat writes the "chat" one.
    const pending = consumePendingPrompt() || consumePendingPrompt("chat");
    if (!pending) return;
    let attempts = 0;
    let timer: ReturnType<typeof setTimeout>;
    const attempt = () => {
      if (prefillInputRef.current) {
        handlePrefillComposer(pending);
        return;
      }
      if (attempts++ >= 20) return; // ~2s, then give up quietly
      timer = setTimeout(attempt, 100);
    };
    timer = setTimeout(attempt, 0);
    return () => clearTimeout(timer);
  }, [handlePrefillComposer]);

  // A clickable node inside an inlined visualization SVG (data-prompt) — and the
  // html widget's sendPrompt bridge — dispatch this window event; mirror it into
  // the composer as a prefilled follow-up (user confirms before sending).
  useEffect(() => {
    const onVizPrompt = (e: Event) => {
      const text = (e as CustomEvent<string>).detail;
      if (typeof text === "string" && text) handlePrefillComposer(text);
    };
    window.addEventListener("dt:visualize-prompt", onVizPrompt);
    return () => window.removeEventListener("dt:visualize-prompt", onVizPrompt);
  }, [handlePrefillComposer]);

  const activeCap = useMemo(
    () =>
      capabilities.find(
        (capability) => capability.value === (state.activeCapability || ""),
      ) ?? getChatCapability(state.activeCapability),
    [capabilities, state.activeCapability],
  );
  const isQuizMode = activeCap.value === "deep_question";
  const isVisualizeMode = activeCap.value === "visualize";
  const isResearchMode = activeCap.value === "deep_research";
  useEffect(() => {
    if (sessionIdParam && state.sessionId === sessionIdParam && state.activeCapability === "immersive_watching") {
      router.replace(watchingRoute(sessionIdParam, state.workspaceId || ""), { scroll: false });
    }
  }, [state.activeCapability, state.sessionId, state.workspaceId, sessionIdParam, router]);
  const capabilityNeedsConfig = isQuizMode || isVisualizeMode || isResearchMode;
  const returnedResearchTurnRef = useRef<string | null>(null);

  // Deep Research is a one-shot workflow: once its confirmed-outline turn
  // reaches a terminal event, ordinary composer messages should discuss the
  // report in chat context. Keeping the mode selected caused follow-ups such
  // as "why did this stop?" to become brand-new research outlines. The Retry
  // button still submits the preserved outline explicitly as deep_research.
  useEffect(() => {
    if (state.isStreaming || state.activeCapability !== "deep_research") return;
    const latestAssistant = [...state.messages]
      .reverse()
      .find((message) => message.role === "assistant");
    if (
      !latestAssistant ||
      !shouldReturnToChatAfterResearch(latestAssistant.events)
    ) {
      return;
    }
    const terminal = [...(latestAssistant.events ?? [])]
      .reverse()
      .find((event) => event.type === "done");
    const turnKey = String(terminal?.turn_id || latestAssistant.id || "");
    if (!turnKey || returnedResearchTurnRef.current === turnKey) return;
    returnedResearchTurnRef.current = turnKey;
    setCapability(null);
    setCapabilityConfigConfirmed(false);
  }, [
    setCapability,
    state.activeCapability,
    state.isStreaming,
    state.messages,
  ]);

  // Edit-invalidates-confirm wrappers — flipping any field after the user
  // hit *Confirm* should restore the gate so they re-confirm intentionally.
  // `useCallback` keeps identities stable so the memoized ChatComposer /
  // CapabilityConfigCard don't churn on every keystroke.
  const handleChangeQuizConfig = useCallback((next: DeepQuestionFormConfig) => {
    setQuizConfig(next);
    setQuizValidationErrors([]);
    setCapabilityConfigConfirmed(false);
  }, []);
  const handleUploadQuizPdf = useCallback((file: File | null) => {
    setQuizPdf(file);
    setCapabilityConfigConfirmed(false);
  }, []);
  const handleChangeVisualizeConfig = useCallback(
    (next: VisualizeFormConfig) => {
      setVisualizeConfig(next);
      setCapabilityConfigConfirmed(false);
    },
    [],
  );
  const handleChangeResearchConfig = useCallback(
    (next: DeepResearchFormConfig) => {
      setResearchConfig(next);
      setCapabilityConfigConfirmed(false);
    },
    [],
  );
  const handleConfirmCapabilityConfig = useCallback(() => {
    setCapabilityConfigConfirmed(true);
  }, []);

  /**
   * Auto-open the right-side Activity panel when the user switches into a
   * capability that requires manual configuration (Quiz / Animator /
   * Visualize / Research). We only fire on the transition from "doesn't
   * need config" → "needs config" so we don't fight the user if they
   * close the panel themselves while still in a config-needing mode.
   *
   * Tracking via a ref (instead of deps) avoids re-firing whenever the
   * panel toggles — the open-state flip should be one-shot per cap
   * transition.
   */
  const lastCapabilityNeedsConfigRef = useRef(capabilityNeedsConfig);
  useEffect(() => {
    const prev = lastCapabilityNeedsConfigRef.current;
    lastCapabilityNeedsConfigRef.current = capabilityNeedsConfig;
    if (!prev && capabilityNeedsConfig) {
      ensureActivityPanelOpen();
    }
  }, [capabilityNeedsConfig, ensureActivityPanelOpen]);
  // Adopt UI preferences the assistant changed mid-conversation: the browser
  // otherwise keeps serving its own cached language/theme and the user is told
  // "done" while nothing visibly changes.
  useSetupSync(state.messages);
  const hasMessages = state.messages.length > 0;
  const [transcriptReady, setTranscriptReady] = useState(false);
  const attachmentProcessing = useMemo(
    () => selectAttachmentProcessing(state.messages, state.isStreaming),
    [state.isStreaming, state.messages],
  );
  // A line the user might type next, written by the task model against the
  // conversation's own tail — general prediction, not a question to ask,
  // unlike the mastery/reading composers' hint. Empty conversations already
  // get their own richer suggestions from StarterSuggestions below, so this
  // only ever runs once there is something to continue. Cleared on session
  // switch so a prior chat's guess never lingers as this one's placeholder.
  const [askHint, setAskHint] = useState("");
  useEffect(() => {
    setAskHint("");
  }, [state.sessionId]);
  // Following a research return link starts no model call: the hint stays off for that page visit only.
  const researchReturn = useMemo(() => researchReturnAnchor(searchParams), [searchParams]);
  const researchReturning = researchReturn !== null;
  useEffect(() => {
    if (state.isStreaming || !hasMessages || !state.sessionId || researchReturning) return;
    let cancelled = false;
    void fetchSessionAskHint(state.sessionId).then((hint) => {
      if (!cancelled) setAskHint(hint);
    });
    return () => {
      cancelled = true;
    };
  }, [state.isStreaming, hasMessages, state.sessionId, state.messages.length, researchReturning]);
  // Time-of-day greeting: seeded once on mount from the user's local clock so
  // the heading stays stable while they're on the page. State (not useMemo)
  // because the random pick would otherwise mismatch SSR ↔ client hydration.
  const [welcomeGreeting, setWelcomeGreeting] = useState<string>(
    "What would you like to learn?",
  );
  useEffect(() => {
    const hour = new Date().getHours();
    let bucket: string[];
    if (hour >= 5 && hour < 12) {
      bucket = [
        "Good morning.",
        "Morning — let's learn something.",
        "What would you like to learn?",
      ];
    } else if (hour >= 12 && hour < 17) {
      bucket = [
        "Good afternoon.",
        "Afternoon — what's on your mind?",
        "What would you like to learn?",
      ];
    } else if (hour >= 17 && hour < 22) {
      bucket = [
        "Good evening.",
        "Evening — what shall we explore?",
        "What would you like to learn?",
      ];
    } else {
      bucket = [
        "It's late today.",
        "Burning the midnight oil?",
        "What would you like to learn?",
      ];
    }
    setWelcomeGreeting(bucket[Math.floor(Math.random() * bucket.length)]);
  }, []);
  const firstUserTitle = useMemo(
    () =>
      state.messages
        .find((msg) => msg.role === "user")
        ?.content.trim()
        .replace(/\s+/g, " ")
        .slice(0, 80) || "",
    [state.messages],
  );
  const persistedSessionTitle = state.sessionTitle.trim();
  const displaySessionTitle = isPlaceholderSessionTitle(persistedSessionTitle)
    ? firstUserTitle || t("New chat")
    : persistedSessionTitle;
  const canRenameSession = Boolean(state.sessionId);
  const titleInputRef = useRef<HTMLInputElement | null>(null);
  const skipTitleCommitRef = useRef(false);
  const [sessionTitleDraft, setSessionTitleDraft] =
    useState(displaySessionTitle);
  const [sessionTitleEditing, setSessionTitleEditing] = useState(false);
  const [sessionTitleSaving, setSessionTitleSaving] = useState(false);
  const [sessionTitleError, setSessionTitleError] = useState<string | null>(
    null,
  );
  useEffect(() => {
    if (sessionTitleEditing) return;
    setSessionTitleDraft(displaySessionTitle);
  }, [displaySessionTitle, sessionTitleEditing]);
  useEffect(() => {
    if (!sessionTitleEditing) return;
    window.requestAnimationFrame(() => {
      titleInputRef.current?.focus();
      titleInputRef.current?.select();
    });
  }, [sessionTitleEditing]);
  const startSessionTitleEdit = useCallback(() => {
    if (!canRenameSession) return;
    skipTitleCommitRef.current = false;
    setSessionTitleError(null);
    setSessionTitleDraft(displaySessionTitle);
    setSessionTitleEditing(true);
  }, [canRenameSession, displaySessionTitle]);
  const cancelSessionTitleEdit = useCallback(() => {
    skipTitleCommitRef.current = true;
    setSessionTitleDraft(displaySessionTitle);
    setSessionTitleError(null);
    setSessionTitleEditing(false);
  }, [displaySessionTitle]);
  const commitSessionTitleEdit = useCallback(async () => {
    if (skipTitleCommitRef.current) {
      skipTitleCommitRef.current = false;
      return;
    }
    const next = sessionTitleDraft.trim();
    if (!next) {
      setSessionTitleDraft(displaySessionTitle);
      setSessionTitleEditing(false);
      return;
    }
    if (!canRenameSession || next === persistedSessionTitle) {
      setSessionTitleDraft(next || displaySessionTitle);
      setSessionTitleEditing(false);
      return;
    }
    setSessionTitleSaving(true);
    setSessionTitleError(null);
    try {
      await renameSessionTitle(next);
      setSessionTitleEditing(false);
    } catch (error) {
      console.error("Failed to rename session:", error);
      setSessionTitleError(t("Rename failed"));
      titleInputRef.current?.focus();
    } finally {
      setSessionTitleSaving(false);
    }
  }, [
    canRenameSession,
    displaySessionTitle,
    persistedSessionTitle,
    renameSessionTitle,
    sessionTitleDraft,
    t,
  ]);
  const handleSessionTitleKeyDown = useCallback(
    (event: KeyboardEvent<HTMLInputElement>) => {
      if (event.key === "Enter") {
        event.preventDefault();
        void commitSessionTitleEdit();
      } else if (event.key === "Escape") {
        event.preventDefault();
        cancelSessionTitleEdit();
      }
    },
    [cancelSessionTitleEdit, commitSessionTitleEdit],
  );
  const { ref: composerRef, height: composerHeight } =
    useMeasuredHeight<HTMLDivElement>();
  const researchValidation = useMemo(
    () => validateResearchConfig(researchConfig),
    [researchConfig],
  );
  const notebookReferenceGroups = useMemo(() => {
    const groups = new Map<string, { notebookName: string; count: number }>();
    selectedNotebookRecords.forEach((record) => {
      const existing = groups.get(record.notebookId);
      if (existing) {
        existing.count += 1;
      } else {
        groups.set(record.notebookId, {
          notebookName: record.notebookName,
          count: 1,
        });
      }
    });
    return Array.from(groups.entries()).map(([notebookId, value]) => ({
      notebookId,
      ...value,
    }));
  }, [selectedNotebookRecords]);
  const notebookReferencesPayload = useMemo(() => {
    const grouped = new Map<string, string[]>();
    selectedNotebookRecords.forEach((record) => {
      const current = grouped.get(record.notebookId) || [];
      current.push(record.id);
      grouped.set(record.notebookId, current);
    });
    return Array.from(grouped.entries()).map(([notebook_id, record_ids]) => ({
      notebook_id,
      record_ids,
    }));
  }, [selectedNotebookRecords]);
  const bookReferencesPayload = useMemo(
    () => selectedBooksToPayload(selectedBookReferences),
    [selectedBookReferences],
  );
  const readingReferencesPayload = useMemo(
    () => selectedReadingsToPayload(selectedReadingReferences),
    [selectedReadingReferences],
  );
  // Chat-history and imported-agent references are both just session ids and
  // share one backend field. Merge + de-dupe them here.
  const historyReferencesPayload = useMemo(
    () =>
      Array.from(
        new Set([
          ...selectedHistorySessions.map((session) => session.sessionId),
          ...selectedAgentSessions.map((session) => session.sessionId),
        ]),
      ),
    [selectedHistorySessions, selectedAgentSessions],
  );
  const questionNotebookReferencesPayload = useMemo(
    () => selectedQuestionEntries.map((entry) => entry.id),
    [selectedQuestionEntries],
  );
  const memoryReferencesPayload = useMemo(
    () => [...selectedMemoryFiles],
    [selectedMemoryFiles],
  );
  const { modalMessages: chatSaveMessages, payload: chatSavePayload } =
    useMemo(
      () =>
        buildConversationNotebookSave(state.messages, {
          source: "chat",
          fallbackTitle: "Chat Session",
          activeCapability: state.activeCapability,
          language: state.language,
          sessionId: state.sessionId,
        }),
      [
        state.activeCapability,
        state.language,
        state.messages,
        state.sessionId,
      ],
    );
  const lastMessage = state.messages[state.messages.length - 1];
  const {
    containerRef: messagesContainerRef,
    endRef: messagesEndRef,
    shouldAutoScrollRef,
    scrollToBottom,
    handleScroll: handleMessagesScroll,
  } = useChatAutoScroll({
    hasMessages: hasMessages && transcriptReady,
    isStreaming: state.isStreaming,
    composerHeight,
    messageCount: state.messages.length,
    lastMessageContent: lastMessage?.content,
    lastEventCount: lastMessage?.events?.length,
  });

  // ─── Turn navigator ───
  // One tick per question the user asked, rendered in the transcript's
  // left gutter (see ``TurnNavigator``). The outline is derived from the
  // same visible-path walk the message list uses, so switching an edit
  // branch reshapes both together.
  const chatOutline = useMemo(
    () => buildChatOutline(state.messages, state.selectedBranches),
    [state.messages, state.selectedBranches],
  );
  // Ids on the branch path the transcript renders; tutor threads anchored to
  // any other message are "off branch".
  const visibleMessageIds = useMemo(
    () =>
      buildVisiblePath(state.messages, state.selectedBranches).messages.flatMap(
        (message) => (message.id === undefined ? [] : [message.id]),
      ),
    [state.messages, state.selectedBranches],
  );
  /** Bring a question back on screen and mark where the user landed. */
  const jumpToTurn = useCallback(
    (key: string) => {
      const container = messagesContainerRef.current;
      // 56 px clears the scrollport's top fade so the bubble lands fully
      // opaque rather than half-dissolved under the mask.
      if (scrollToChatTurn(container, key, { topOffset: 56, flash: true })) {
        // Release the streaming pin: otherwise the next content delta snaps
        // the reader straight back to the bottom they just left.
        shouldAutoScrollRef.current = false;
      }
    },
    [messagesContainerRef, shouldAutoScrollRef],
  );
  /** Leave history and start following the live end of the turn again. */
  const resumeFollowingLatest = useCallback(() => {
    shouldAutoScrollRef.current = true;
    scrollToBottom("instant");
  }, [scrollToBottom, shouldAutoScrollRef]);

  /* A card waiting on the user is the one thing that MUST be on screen: the
     turn cannot continue until they act on it. Reading the question that
     precedes it normally scrolls up, which releases the streaming pin — so a
     quiz card would appear below the fold, under the composer, and the
     conversation looked stalled. Re-arm the pin and land on the card. */
  /* Two questions, and a mastery card answers them differently. It must be on
     screen — it is the learner's move — but it did not pause its turn, so
     their next message is a new turn, not a reply into a finished one. Hence
     the wider predicate for the pin and the pause-only one for routing. */
  const awaitingUserCard = hasPendingUserCard(lastMessage?.events);
  const awaitingUserReply = hasPendingAskUser(lastMessage?.events);
  // Read inside ``handleSend`` without adding a dependency that would rebuild
  // the callback (and so the composer) on every streamed event.
  const awaitingUserReplyRef = useRef(awaitingUserReply);
  awaitingUserReplyRef.current = awaitingUserReply;
  useEffect(() => {
    if (!awaitingUserCard) return;
    shouldAutoScrollRef.current = true;
    // One frame later: the card has to be laid out before the bottom it
    // defines exists.
    const frame = requestAnimationFrame(() => scrollToBottom("instant"));
    return () => cancelAnimationFrame(frame);
  }, [awaitingUserCard, scrollToBottom, shouldAutoScrollRef]);

  // Deliberately does not catch. `CopyActionButton` renders 已复制 off this
  // promise resolving, so swallowing the failure here is what made the button
  // announce a success that never happened — to screen readers included.
  const copyAssistantMessage = useCallback(
    (content: string) => copyText(content),
    [],
  );
  /* ---- URL-driven session loading ---- */

  const navigateToHome = useCallback(() => {
    router.replace(scopedUrl("/chat"), { scroll: false });
  }, [router]);

  /** Abort in-flight load + navigate home. */
  const cancelSessionLoad = useCallback(() => {
    loadAbortRef.current?.abort();
    loadAbortRef.current = null;
    setSessionLoading(false);
    setSessionLoadFailed(false);
    navigateToHome();
  }, [navigateToHome]);

  /**
   * Shared helper: kick off a load. The user can cancel via the ✕ button.
   *
   * A session we already hold in memory is painted right away and refreshed
   * in the background — switching back to a conversation read earlier in this
   * visit costs nothing, and the overlay is reserved for the case where we
   * genuinely have nothing to show.
   *
   * The wait is bounded. A fetch that never settles used to leave the overlay
   * spinning forever with no way out but abandoning the conversation, and a
   * fetch that *failed* used to replace the URL with /chat — dropping the
   * session id, so a transient error read as "my history is gone". Both now
   * end in the same terminal, retryable state with the id still in the URL.
   */
  const startSessionLoad = useCallback(
    (sid: string) => {
      preloadChatMessageList();
      loadAbortRef.current?.abort();
      const ctrl = new AbortController();
      loadAbortRef.current = ctrl;
      const cached = showCachedSession(sid);
      // A cold selection follows the newly committed transcript. Background
      // revalidation must preserve a reader who has already scrolled away.
      if (!cached) shouldAutoScrollRef.current = true;
      // A cached selection is this route's session already; a cold load owns
      // nothing until its own fetch settles as the current load.
      setRouteSelection(cached ? { route: sid, key: sid } : null);
      setSessionLoading(!cached);
      setSessionLoadFailed(false);

      // Aborting is how the timeout stops waiting, so it has to be
      // distinguishable from the user's ✕ and from a newer load taking over:
      // those two own the resulting state, a timeout does not.
      let timedOut = false;
      const timeout = setTimeout(() => {
        timedOut = true;
        ctrl.abort();
      }, SESSION_LOAD_TIMEOUT_MS);

      void loadSession(sid, { signal: ctrl.signal, revalidate: cached })
        .then(() => {
          clearTimeout(timeout);
          if (!ctrl.signal.aborted) {
            loadAbortRef.current = null;
            setSessionLoading(false);
            setRouteSelection({ route: sid, key: sid });
          }
        })
        .catch(() => {
          clearTimeout(timeout);
          const surface = shouldSurfaceLoadFailure({
            aborted: ctrl.signal.aborted,
            timedOut,
            cached,
          });
          // A newer load (or the user's ✕) owns the state from here, and a
          // failed background refresh leaves the cached copy on screen.
          if (!surface) return;
          loadAbortRef.current = null;
          setSessionLoading(false);
          setSessionLoadFailed(true);
        });
    },
    [loadSession, showCachedSession, shouldAutoScrollRef],
  );

  const retrySessionLoad = useCallback(() => {
    if (sessionIdParam) startSessionLoad(sessionIdParam);
  }, [sessionIdParam, startSessionLoad]);

  // Initial mount — load the session from the URL.
  // Uses a ref-based flag so Strict Mode double-mount doesn't break the flow:
  // when React tears down + re-mounts in dev, we reset initialLoadRef in
  // cleanup so the second mount restarts the load cleanly. The abort is
  // deliberately OMITTED from cleanup — cancelSessionLoad handles
  // user-initiated cancellation.
  useEffect(() => {
    if (initialLoadRef.current) return;
    initialLoadRef.current = true;
    if (sessionIdParam) {
      startSessionLoad(sessionIdParam);
    } else {
      setRouteSelection({ route: null, key: newSession({ workspaceId: requestedWorkspaceId }) });
    }
    return () => {
      initialLoadRef.current = false;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // When URL param changes (sidebar navigation), load the corresponding session
  const prevWorkspaceParam = useRef(requestedWorkspaceId);
  useEffect(() => {
    if (prevWorkspaceParam.current === requestedWorkspaceId) return;
    prevWorkspaceParam.current = requestedWorkspaceId;
    if (!sessionIdParam && state.workspaceId !== requestedWorkspaceId) {
      setRouteSelection({ route: null, key: newSession({ workspaceId: requestedWorkspaceId }) });
    }
  }, [requestedWorkspaceId, sessionIdParam, newSession, state.workspaceId]);

  const prevSessionIdParam = useRef(sessionIdParam);
  useEffect(() => {
    if (sessionIdParam === prevSessionIdParam.current) return;
    prevSessionIdParam.current = sessionIdParam;
    // Abort any in-flight session load from the previous param
    loadAbortRef.current?.abort();
    loadAbortRef.current = null;
    if (sessionIdParam) {
      if (sessionIdParam === state.sessionId) {
        setRouteSelection({ route: sessionIdParam, key: sessionIdParam });
        setSessionLoading(false);
        setSessionLoadFailed(false);
        return;
      }
      startSessionLoad(sessionIdParam);
    } else {
      setRouteSelection({ route: null, key: newSession({ workspaceId: requestedWorkspaceId }) });
      setSessionLoading(false);
      setSessionLoadFailed(false);
    }
  }, [sessionIdParam, startSessionLoad, newSession, state.sessionId, requestedWorkspaceId]);

  // Companion route readiness (C5). Published only for the session this page
  // itself selected: the exact local key native newSession returned on /chat,
  // or the cached/loaded session of the current /chat/<id> load. The adapter's
  // synthesized unselected draft never qualifies, and only this publication's
  // own disposer may withdraw it.
  const routeReadyKey =
    routeSelection &&
    routeSelection.route === sessionIdParam &&
    routeSelection.key === selectedSessionKey &&
    (sessionIdParam === null
      ? state.sessionId === null
      : state.sessionId === sessionIdParam && !sessionLoadFailed && !state.sessionUnavailable)
      ? routeSelection.key
      : null;
  const reviewSession = routeReadyKey && sessionIdParam && (state.workspaceId ?? "") === reviewWorkspace && reviewScope
    ? sessionIdParam : null;
  const reviewBranchId = visibleMessageIds.filter(id => Number.isSafeInteger(id) && id > 0).at(-1);
  const canStartReview = !!reviewScope?.canPrepare && !!reviewSession && !state.isStreaming && !quiet.active;
  const lastReviewReply = useMemo(() => {
    if (!canStartReview) return undefined;
    const visible = new Set(visibleMessageIds);
    return state.messages.filter(message => message.role === "assistant" && message.content.trim() &&
      typeof message.id === "number" && Number.isSafeInteger(message.id) && message.id > 0 && visible.has(message.id) &&
      !["failed", "cancelled", "rejected"].includes(message.turnStatus ?? "") &&
      !message.events?.some(event => event.type === "error" && event.stage === "turn_terminal")).at(-1)?.id;
  }, [canStartReview, state.messages, visibleMessageIds]);
  if (reviewLaunch && (reviewLaunch.sessionId !== sessionIdParam || reviewLaunch.workspace !== reviewWorkspace ||
    (reviewBranchId !== undefined && reviewLaunch.branchId !== reviewBranchId))) setReviewLaunch(null);
  const openStudyReview = useCallback((messageId: number) => {
    if (reviewSession && reviewScope?.canPrepare) {
      setReviewLaunch({ sessionId: reviewSession, workspace: reviewWorkspace, branchId: reviewBranchId, messageId });
    }
  }, [reviewBranchId, reviewScope, reviewSession, reviewWorkspace]);
  const researchScope = reviewScope?.researchEnabled ? reviewScope : null;
  const [researchLaunch, setResearchLaunch] = useState<
    { sessionId: string; workspace: string; answerMessageId: number; question: { id: number; text: string } } | null
  >(null);
  const closeResearch = useCallback(() => setResearchLaunch(null), []);
  // Not gated on quiet.active: Quiet and Interactive have their own entry beside the player.
  const canStartResearch = !!researchScope?.canPrepare && !!reviewSession && !state.isStreaming;
  const settledResearchReply = useCallback((message: MessageItem) =>
    !!message.content.trim() && !["failed", "cancelled", "rejected"].includes(message.turnStatus ?? "") &&
    !message.events?.some(event => event.type === "error" && event.stage === "turn_terminal"), []);
  const researchReply = useMemo(
    () => canStartResearch ? lastResearchReply(state.messages, visibleMessageIds, settledResearchReply) : undefined,
    [canStartResearch, settledResearchReply, state.messages, visibleMessageIds],
  );
  if (researchLaunch && (researchLaunch.sessionId !== sessionIdParam || researchLaunch.workspace !== reviewWorkspace)) setResearchLaunch(null);
  const openResearch = useCallback((answerMessageId: number) => {
    const pair = reviewSession && researchScope?.canPrepare
      ? researchPair(state.messages, visibleMessageIds, answerMessageId, settledResearchReply) : undefined;
    if (reviewSession && pair?.question.id !== undefined) {
      setResearchLaunch({ sessionId: reviewSession, workspace: reviewWorkspace, answerMessageId,
        question: { id: pair.question.id, text: pair.question.content } });
    }
  }, [researchScope, reviewSession, reviewWorkspace, settledResearchReply, state.messages, visibleMessageIds]);
  const continueAnchor = savedMessageId(searchParams.get("message"));
  const messageAnchor = continueAnchor ?? savedMessageId(searchParams.get("study_message"));
  const anchorBranch = savedMessageId(searchParams.get("branch"));
  const restored = useRef<{ key: string; branch: boolean; focused: boolean } | null>(null);
  const [unavailablePlace, setUnavailablePlace] = useState<string | null>(null);
  const anchorKey = routeReadyKey && messageAnchor ? `${routeReadyKey}:${messageAnchor}:${anchorBranch ?? ""}` : null;
  useEffect(() => {
    if (!anchorKey || !sessionIdParam || !messageAnchor) { restored.current = null; return; }
    if (!transcriptReady || sessionLoading) return;
    if (restored.current?.key !== anchorKey) restored.current = { key: anchorKey, branch: false, focused: false };
    const attempt = restored.current;
    if (attempt.focused) return;
    if (!attempt.branch && (!visibleMessageIds.includes(messageAnchor) ||
      (anchorBranch && !visibleMessageIds.includes(anchorBranch)))) {
      attempt.branch = true;
      const choices = branchAtMessage(state.messages, anchorBranch ?? messageAnchor, messageAnchor) ??
        branchAtMessage(state.messages, messageAnchor, messageAnchor);
      if (choices && restoreBranchView) {
        restoreBranchView(sessionIdParam, choices);
        return;
      }
    }
    const node = messagesContainerRef.current?.querySelector<HTMLElement>(`[data-chat-message-id="${messageAnchor}"]`);
    if (!node) { setUnavailablePlace(anchorKey); return; }
    attempt.focused = true;
    setUnavailablePlace(null);
    shouldAutoScrollRef.current = false;
    node.tabIndex = -1;
    node.focus({ preventScroll: true });
    node.scrollIntoView?.({ block: "start" });
  }, [anchorKey, anchorBranch, messageAnchor, messagesContainerRef, restoreBranchView, sessionIdParam, sessionLoading,
    shouldAutoScrollRef, state.messages, transcriptReady, visibleMessageIds]);

  // Strict research return: the approved answer leaf must restore (at most once, locally) and show the original
  // question, or the return is unavailable. It never falls back to the question's own path, and it sends no
  // request and touches no audio, microphone or Quiet state.
  const researchQuestion = researchReturn?.question ?? null;
  const researchBranch = researchReturn?.branch ?? null;
  const researchKey = routeReadyKey && researchQuestion && researchBranch
    ? `${routeReadyKey}:research:${researchQuestion}:${researchBranch}` : null;
  const researchAttempt = useRef<{ key: string; restored: boolean; done: boolean } | null>(null);
  const [researchPlace, setResearchPlace] = useState<{ key: string; state: "focused" | "unavailable" } | null>(null);
  const [researchRestores, setResearchRestores] = useState(0);
  useEffect(() => {
    if (!researchKey || !sessionIdParam || !researchQuestion || !researchBranch) { researchAttempt.current = null; return; }
    if (!transcriptReady || sessionLoading) return;
    if (researchAttempt.current?.key !== researchKey) researchAttempt.current = { key: researchKey, restored: false, done: false };
    const attempt = researchAttempt.current;
    if (attempt.done) return;
    const anchor = { question: researchQuestion, branch: researchBranch };
    const plan = planResearchReturn(state.messages, visibleMessageIds, anchor, attempt.restored);
    if (plan.kind === "restore" && restoreBranchView) {
      attempt.restored = true;
      restoreBranchView(sessionIdParam, plan.branches);
      // Judge the restored view on the next render, even if the restore changed nothing.
      setResearchRestores(count => count + 1);
      return;
    }
    attempt.done = true;
    if (plan.kind === "focus") {
      shouldAutoScrollRef.current = false;
      if (focusResearchQuestion(messagesContainerRef.current, researchQuestion)) {
        setResearchPlace({ key: researchKey, state: "focused" });
        return;
      }
    }
    setResearchPlace({ key: researchKey, state: "unavailable" });
  }, [researchKey, researchQuestion, researchBranch, sessionIdParam, transcriptReady, sessionLoading, state.messages,
    visibleMessageIds, restoreBranchView, messagesContainerRef, shouldAutoScrollRef, researchRestores]);

  const keepConversationPlace = () => {
    const messageId = messageAtReadingPosition(messagesContainerRef.current);
    return sessionIdParam && messageId ? {
      kind: "conversation" as const, id: sessionIdParam, message_id: messageId, branch_id: reviewBranchId,
    } : undefined;
  };
  useLayoutEffect(() => {
    if (!routeReadyKey) return;
    const pathname = window.location.pathname;
    const routed = /^\/chat(?:\/([^/]+))?\/?$/.exec(pathname);
    if (!routed) return;
    let routedId: string | null = null;
    try {
      routedId = routed[1] === undefined ? null : decodeURIComponent(routed[1]);
    } catch {
      return;
    }
    if (routedId !== sessionIdParam) return;
    return registerCompanionRouteReady({
      pathname,
      rawWorkspace: requestedWorkspaceId ?? "",
      sessionKey: routeReadyKey,
    });
  }, [routeReadyKey, sessionIdParam, requestedWorkspaceId, registerCompanionRouteReady]);

  // When a new session_id is assigned by the server, update the URL
  useEffect(() => {
    if (
      state.sessionId &&
      !sessionIdParam &&
      state.sessionId !== entrySessionId.current
    ) {
      const url = scopedUrl(`/chat/${encodeURIComponent(state.sessionId)}`, state.workspaceId || "");
      // Naming the live Quiet conversation must preserve its pending intent,
      // coordinator and player. App Router's first-session hop remounts them.
      if (quiet.active) window.history.replaceState(null, "", url);
      else router.replace(url, { scroll: false });
    }
  }, [state.sessionId, state.workspaceId, sessionIdParam, router, quiet.active]);

  useEffect(() => {
    setActiveSessionId(state.sessionId || sessionIdParam || null);
  }, [state.sessionId, sessionIdParam, setActiveSessionId]);

  const refreshKnowledgeBases = useCallback(
    async (options?: { force?: boolean }) => {
      try {
        const list = await listKnowledgeBases({ force: options?.force });
        setKnowledgeBases(list);
        setKnowledgeBasesLoaded(true);
      } catch {
        setKnowledgeBasesLoaded(false);
        setKnowledgeBases([]);
      }
    },
    [],
  );

  /* Load KBs.
   *
   * Switching sessions remounts this page (the session id is a route
   * segment), so these mount-time loads run again on every switch. They read
   * through the shared client cache rather than forcing a refetch: forcing
   * would put a handful of session-independent requests on the wire in
   * parallel with the session fetch itself, and they'd compete for the same
   * six connections — that, not the conversation's length, is what used to
   * make opening a chat feel slow. The focus/visibility listener below is
   * what keeps these values fresh. */
  useEffect(() => {
    void refreshKnowledgeBases();
  }, [refreshKnowledgeBases]);

  // A physical KB delete does not cascade into persisted session preferences.
  // Reconcile only after a successful fetch: an empty result then means every
  // KB was deleted, while a failed request must keep the existing selection.
  useEffect(() => {
    if (!knowledgeBasesLoaded) return;
    const selected = state.knowledgeBases;
    const pruned = selected.filter((name) => availableKbNames.has(name));
    if (pruned.length !== selected.length) setKBs(pruned);
  }, [availableKbNames, knowledgeBasesLoaded, state.knowledgeBases, setKBs]);

  const refreshUserEnabledTools = useCallback(
    async (options?: { force?: boolean }) => {
      try {
        const list = await getEnabledOptionalTools({ force: options?.force });
        setUserEnabledTools(list);
      } catch {
        setUserEnabledTools([]);
      }
    },
    [],
  );

  /* Load user tool prefs */
  useEffect(() => {
    void refreshUserEnabledTools();
  }, [refreshUserEnabledTools]);

  useEffect(() => {
    if (state.llmSelection || !activeLLMDefault) return;
    setLLMSelection(activeLLMDefault);
  }, [activeLLMDefault, setLLMSelection, state.llmSelection]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const refresh = () => {
      void refreshKnowledgeBases({ force: true });
      void refreshLLMOptions({ force: true, background: true });
      // Picks up toggles the user changed in another tab (/settings#tools).
      invalidateEnabledOptionalToolsCache();
      void refreshUserEnabledTools({ force: true });
    };
    const refreshWhenVisible = () => {
      if (document.visibilityState === "visible") refresh();
    };
    window.addEventListener("focus", refresh);
    window.addEventListener("pageshow", refresh);
    document.addEventListener("visibilitychange", refreshWhenVisible);
    return () => {
      window.removeEventListener("focus", refresh);
      window.removeEventListener("pageshow", refresh);
      document.removeEventListener("visibilitychange", refreshWhenVisible);
    };
  }, [refreshKnowledgeBases, refreshLLMOptions, refreshUserEnabledTools]);

  /* Composer setup requested by the URL that opened this page. Runs once:
     from here on the composer is the user's to change. */
  useEffect(() => {
    if (typeof window === "undefined" || launchIntentAppliedRef.current) return;
    const intent = readChatLaunchIntent(window.location.search);
    const launchCourse = new URLSearchParams(window.location.search)
      .get("course")
      ?.trim();
    if (launchCourse) {
      setCourseId(launchCourse);
      launchCourseRef.current = launchCourse;
    }
    // Capability identity is backend-owned. Do not resolve a deep link against
    // the temporary chat-only fallback while the catalog request is in flight.
    if (intent.capability !== null && isCapabilityCatalogLoading) return;
    launchIntentAppliedRef.current = true;
    if (intent.capability !== null) handleSelectCapability(intent.capability);
    else if (intent.tools.length) {
      const valid = intent.tools.filter((t): t is ToolName =>
        ALL_TOOLS.some((d) => d.name === t),
      );
      if (valid.length) setTools(Array.from(new Set(valid)));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isCapabilityCatalogLoading]);

  /* What a conversation inherits from the course it opens in: its mode, its
     persona, and its material.

     The server has always been willing to supply these (`_apply_course_defaults`
     in turn_runtime) — but only for a payload that omits the fields, and this
     composer always sends all three, so the branch never ran for anyone using
     the app. Doing it here instead also puts the inheritance where the learner
     can see it: the mode chip and the knowledge-base selection visibly become
     the course's before they type, and stay theirs to override.

     Applied once, and only to a conversation launched into the course with
     nothing said yet: an explicit `?capability=` is the learner being specific
     and outranks the course, and a transcript already underway keeps whatever
     it has been running as. */
  useEffect(() => {
    if (courseDefaultsAppliedRef.current) return;
    const launched = launchCourseRef.current;
    if (!launched || !courses.length || hasMessages) return;
    const course = courses.find((item) => item.id === launched);
    if (!course) return;
    courseDefaultsAppliedRef.current = true;
    const explicitCapability = readChatLaunchIntent(
      window.location.search,
    ).capability;
    if (explicitCapability === null && course.default_capability) {
      handleSelectCapability(course.default_capability);
    }
    if (course.default_persona) setPersonaSelection(course.default_persona);
    // The course's own reading is what a conversation inside it should be able
    // to search. Only seeds an untouched selection — never clears one the
    // learner already made.
    const courseKbs = course.resources
      .filter((resource) => resource.kind === "knowledge_base")
      .map((resource) => resource.ref_id);
    if (courseKbs.length && state.knowledgeBases.length === 0) {
      setKBs(courseKbs);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [courses, hasMessages]);

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      const t = e.target as Node;
      if (
        capMenuRef.current &&
        !capMenuRef.current.contains(t) &&
        capBtnRef.current &&
        !capBtnRef.current.contains(t)
      )
        setCapMenuOpen(false);
      if (
        spaceMenuRef.current &&
        !spaceMenuRef.current.contains(t) &&
        spaceBtnRef.current &&
        !spaceBtnRef.current.contains(t)
      )
        setSpaceMenuOpen(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  // Keep state.enabledTools = (user's toggleable set) ∩ (capability's allowed
  // set). Re-runs when the user flips a toggle in /settings#tools or when
  // the active capability changes. The composer no longer owns this — the
  // /settings#tools page is the single switchboard.
  useEffect(() => {
    if (userEnabledTools === null) return;
    const allowed = new Set(activeCap.allowedTools);
    const next = userEnabledTools.filter((tool) =>
      allowed.has(tool as ToolName),
    );
    const current = state.enabledTools;
    const same =
      current.length === next.length &&
      current.every((tool, idx) => tool === next[idx]);
    if (!same) setTools(next);
  }, [activeCap.allowedTools, setTools, state.enabledTools, userEnabledTools]);

  /* ---- handlers ---- */

  /* Changing the course from the composer. An existing conversation is moved
     right away rather than at the next turn: the sidebar groups by this, so a
     move the learner made but never "confirmed" by typing would look like it
     did not take. A conversation with no session yet has nothing to write to —
     its binding rides along with the first turn's `_course_id`. */
  const handleSelectCourse = useCallback(
    (nextCourseId: string) => {
      setCourseId(nextCourseId);
      const sid = state.sessionId;
      if (!sid) return;
      void updateSessionOrganization(sid, {
        course_id: nextCourseId,
      }).catch(() => {
        // The turn's own `_course_id` still carries the change, so a failed
        // eager write costs the sidebar an immediate regroup, nothing more.
      });
    },
    [setCourseId, state.sessionId],
  );

  const handleSelectCapability = useCallback(
    (value: string) => {
      quiet.exit();
      const cap =
        capabilities.find((capability) => capability.value === value) ??
        capabilities[0] ??
        getChatCapability("");
      setCapability(cap.value || null);
      // Per-capability tool selection now derives from the user's saved
      // settings (/settings#tools) intersected with the capability's
      // allow-list.
      const baseline =
        userEnabledTools === null ? cap.allowedTools : userEnabledTools;
      const enabledToolsForCap = baseline.filter((tool) =>
        cap.allowedTools.includes(tool as ToolName),
      );
      setTools(enabledToolsForCap);
      // Switching capability invalidates any prior config confirmation —
      // the new capability has its own form that needs explicit confirm.
      setCapabilityConfigConfirmed(false);
      setCapMenuOpen(false);
    },
    [capabilities, setCapability, setTools, userEnabledTools, quiet.exit],
  );

  const fileToAttachment = fileToPendingAttachment;

  const showAttachmentError = useCallback((message: string) => {
    setAttachmentError(message);
    if (attachmentErrorTimer.current) {
      clearTimeout(attachmentErrorTimer.current);
    }
    attachmentErrorTimer.current = setTimeout(() => {
      setAttachmentError(null);
      attachmentErrorTimer.current = null;
    }, 4000);
  }, []);

  const filterAndReportFiles = useCallback(
    (files: File[]): File[] => {
      const { accepted, rejected } = selectAttachmentFiles(
        files,
        attachments.reduce((total, item) => total + (item.size ?? 0), 0),
        attachmentLimits,
      );
      if (rejected.length) {
        const first = rejected[0];
        let msg: string;
        if (first.reason === "too_large") {
          msg = t("File too large: {{name}}", { name: first.name });
        } else if (first.reason === "quota") {
          msg = t("Too many files, skipped some");
        } else {
          msg = t("Unsupported file type: {{name}}", { name: first.name });
        }
        showAttachmentError(msg);
      }
      return accepted;
    },
    [attachments, attachmentLimits, showAttachmentError, t],
  );

  const handlePaste = useCallback(
    async (event: React.ClipboardEvent) => {
      const items = Array.from(event.clipboardData.items);
      const files = items
        .filter((item) => item.kind === "file")
        .map((item) => item.getAsFile())
        .filter((f): f is File => f !== null);
      const accepted = filterAndReportFiles(files);
      if (!accepted.length) return;
      event.preventDefault();
      const next = await Promise.all(accepted.map(fileToAttachment));
      setAttachments((prev) => [...prev, ...next]);
    },
    [fileToAttachment, filterAndReportFiles],
  );

  const removeAttachment = useCallback((index: number) => {
    setAttachments((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const handlePreviewPendingAttachment = useCallback(
    (index: number) => {
      const a = attachments[index];
      if (!a) return;
      setPreviewDrawerPhase(phase => phase === "idle" ? "loading" : phase);
      setPreviewRequest({
        filename: a.filename,
        mimeType: a.mimeType,
        type: a.type,
        base64: a.base64,
        size: a.size,
      });
    },
    [attachments],
  );

  // Fold all messages once per state.messages change to power the
  // SessionActivityPanel on the right (tools, KBs, space refs, attachments).
  const sessionActivity = useMemo(
    () =>
      buildSessionActivity(state.messages, {
        availableKbNames: knowledgeBasesLoaded ? availableKbNames : undefined,
      }),
    [state.messages, availableKbNames, knowledgeBasesLoaded],
  );

  // Context-window readout for the composer chip: the newest turn that was
  // actually measured. Walking newest-first is what keeps the number steady
  // while a new turn streams — the in-flight assistant message has no result
  // event yet, so the walk falls through to the last completed turn and the
  // chip flips exactly once, when the new measurement lands.
  const contextBudget = useContextBudget(state.messages);

  /**
   * Capability-config card rendered at the bottom of the Activity panel.
   *
   * Returns null for capabilities that don't need explicit configuration
   * (Chat / Solve) — the Activity panel falls back to its standard
   * sections (tools, KBs, space, attachments) plus the empty-state card.
   *
   * For Quiz / Animator / Visualize / Research, we wrap the matching bare
   * ConfigPanel in a `CapabilityConfigCard` that provides the header,
   * Confirm button, and validation-error display. The Confirm gate is
   * wired through `capabilityConfigConfirmed` / `handleConfirmCapabilityConfig`.
   */
  const capabilityConfigSection = useMemo(() => {
    if (!capabilityNeedsConfig) return null;
    if (isQuizMode) {
      return (
        <CapabilityConfigCard
          capability="deep_question"
          confirmed={capabilityConfigConfirmed}
          canConfirm={quizValidationErrors.length === 0}
          validationErrors={quizValidationErrors}
          onConfirm={handleConfirmCapabilityConfig}
        >
          <QuizConfigPanel
            value={quizConfig}
            onChange={handleChangeQuizConfig}
            uploadedPdf={quizPdf}
            onUploadPdf={handleUploadQuizPdf}
          />
        </CapabilityConfigCard>
      );
    }
    if (isVisualizeMode) {
      return (
        <CapabilityConfigCard
          capability="visualize"
          confirmed={capabilityConfigConfirmed}
          canConfirm
          onConfirm={handleConfirmCapabilityConfig}
        >
          <VisualizeConfigPanel
            value={visualizeConfig}
            onChange={handleChangeVisualizeConfig}
          />
        </CapabilityConfigCard>
      );
    }
    // Research: forward validation errors so the user sees what's missing
    // before they hit Confirm. `canConfirm` only flips false when there's
    // an actual error (e.g. mode/depth not selected).
    const researchErrorMessages = Object.values(researchValidation.errors);
    return (
      <CapabilityConfigCard
        capability="deep_research"
        confirmed={capabilityConfigConfirmed}
        canConfirm={researchErrorMessages.length === 0}
        validationErrors={researchErrorMessages}
        onConfirm={handleConfirmCapabilityConfig}
      >
        <ResearchConfigPanel
          value={researchConfig}
          errors={researchValidation.errors}
          onChange={handleChangeResearchConfig}
        />
      </CapabilityConfigCard>
    );
  }, [
    capabilityNeedsConfig,
    isQuizMode,
    isVisualizeMode,
    capabilityConfigConfirmed,
    handleConfirmCapabilityConfig,
    quizConfig,
    quizValidationErrors,
    quizPdf,
    handleChangeQuizConfig,
    handleUploadQuizPdf,
    visualizeConfig,
    handleChangeVisualizeConfig,
    researchConfig,
    researchValidation.errors,
    handleChangeResearchConfig,
  ]);

  // Clicking an attachment (from the Activity home or from a chat message)
  // routes into the panel as a new file tab. It auto-opens and the
  // preference is persisted so a follow-up click feels instant.
  const handlePreviewMessageAttachment = useCallback((a: MessageAttachment) => {
    viewerPanelRef.current?.openFileTab(a);
  }, []);

  // Living document. Live reader actions go to the panel's document session;
  // replayed history never dispatches them, so loading a chat moves nothing.
  useEffect(() => {
    const onAction = (event: Event) => {
      const detail = (event as CustomEvent<ReaderActionPayload>).detail;
      if (!detail || detail.visible === false || detail.reader_action === "switch_tab" ||
          (detail.sessionId && detail.sessionId !== state.sessionId)) return;
      const viewer = viewerPanelRef.current;
      if (livingDocument && viewer) {
        event.preventDefault();
        viewer.documentAction(detail);
      } else if (livingDocumentFlag === false) {
        event.preventDefault();
      }
    };
    window.addEventListener(READER_ACTION_EVENT, onAction);
    if (livingDocument && state.sessionId && viewerPanelRef.current) {
      for (const action of takeReaderActions(state.sessionId)) viewerPanelRef.current.documentAction(action);
    }
    return () => window.removeEventListener(READER_ACTION_EVENT, onAction);
  }, [livingDocument, state.sessionId, takeReaderActions]);
  const saveDocument = useCallback((value: SavedDocument | null) => {
    if (!state.sessionId) return;
    void saveReadingPlace(state.sessionId, value).catch(() => showAttachmentError(t("Could not save your reading position.")));
  }, [state.sessionId, saveReadingPlace, showAttachmentError, t]);
  const openDocumentPeek = useCallback(
    (peek: ReaderGotoPayload, presentation: "focused" | "workspace") =>
      viewerPanelRef.current?.openDocumentPeek(peek, presentation),
    [],
  );
  const openDocumentAttachment = useCallback(
    (a: MessageAttachment) =>
      viewerPanelRef.current?.openDocumentAttachment(state.sessionId, a),
    [state.sessionId],
  );
  const openDocumentSource = useCallback((source: DocumentSource) => {
    viewerPanelRef.current?.openDocumentSource(source);
  }, []);

  // Event-delegated link interception inside the messages container. When
  // the user clicks an http(s) link in an assistant message, we open it as
  // a Viewer tab instead of letting the browser navigate / open a new tab.
  // Cmd/ctrl/shift + click keep their standard meaning (open in browser).
  const handleMessagesClick = useCallback((event: React.MouseEvent) => {
    if (event.defaultPrevented) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
      return;
    if (event.button !== 0) return;
    const target = event.target as HTMLElement | null;
    if (!target) return;
    const anchor = target.closest<HTMLAnchorElement>("a[href]");
    if (!anchor) return;
    const href = anchor.getAttribute("href");
    if (!href) return;
    if (!/^https?:\/\//i.test(href)) return;
    event.preventDefault();
    viewerPanelRef.current?.openWebTab(href);
  }, []);

  const handleMessagesSelection = useCallback(() => {
    const container = messagesContainerRef.current;
    const selection = window.getSelection();
    if (
      !container ||
      !selection ||
      selection.isCollapsed ||
      !selection.rangeCount
    ) {
      setSelectionTutorPrompt(null);
      return;
    }
    const range = selection.getRangeAt(0);
    if (!container.contains(range.commonAncestorContainer)) {
      setSelectionTutorPrompt(null);
      return;
    }
    // Figure text is not part of the stored lesson text, so a question cannot be
    // grounded on it; selecting and copying it still work, only the popover is withheld.
    if (selectionTouchesFigure(range, container)) {
      setSelectionTutorPrompt(null);
      return;
    }
    const text = textFromDomSelection(selection);
    if (text.length < 2) {
      setSelectionTutorPrompt(null);
      return;
    }

    const messageElementForNode = (node: Node | null): HTMLElement | null => {
      const element =
        node instanceof HTMLElement ? node : (node?.parentElement ?? null);
      return element?.closest<HTMLElement>("[data-chat-message-id]") ?? null;
    };
    const anchorMessage = messageElementForNode(selection.anchorNode);
    const focusMessage = messageElementForNode(selection.focusNode);
    if (!anchorMessage || anchorMessage !== focusMessage) {
      setSelectionTutorPrompt(null);
      return;
    }
    const sourceMessageId = Number(anchorMessage.dataset.chatMessageId);
    const sourceMessage = state.messages.find(
      (message) => message.id === sourceMessageId,
    );
    if (!Number.isInteger(sourceMessageId) || !sourceMessage) {
      setSelectionTutorPrompt(null);
      return;
    }

    const rects = range.getClientRects();
    const rect =
      rects.length > 0
        ? rects[rects.length - 1]
        : range.getBoundingClientRect();
    const buttonWidth = 118;
    const buttonHeight = 38;
    const left = Math.max(
      12,
      Math.min(rect.right - buttonWidth, window.innerWidth - buttonWidth - 12),
    );
    const below = rect.bottom + 8;
    const top =
      below + buttonHeight <= window.innerHeight - 12
        ? below
        : Math.max(12, rect.top - buttonHeight - 8);
    const box = range.getBoundingClientRect();
    setSelectionTutorPrompt({
      text,
      sourceMessageId,
      sourceMessageText: sourceMessage.rawContent ?? sourceMessage.content,
      sourceMessageRole: sourceMessage.role,
      ...verifiedSelectionUnit(range, sourceMessage.rawContent ?? sourceMessage.content, sourceMessage.lessonUnits),
      left,
      top,
      rect: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
    });
  }, [messagesContainerRef, state.messages]);

  // Touch long-press and keyboard selection fire neither mouseup nor keyup, so
  // also follow `selectionchange` (debounced), but only inside the messages.
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const onSelectionChange = () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        const selection = window.getSelection();
        const container = messagesContainerRef.current;
        if (
          container &&
          selection?.rangeCount &&
          container.contains(selection.getRangeAt(0).commonAncestorContainer)
        ) {
          handleMessagesSelection();
        }
      }, 150);
    };
    document.addEventListener("selectionchange", onSelectionChange);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("selectionchange", onSelectionChange);
    };
  }, [messagesContainerRef, handleMessagesSelection]);

  const openSelectionTutor = useCallback(() => {
    if (!selectionTutorPrompt) return;
    viewerPanelRef.current?.openSelectionTutorTab(
      {
        selectedText: selectionTutorPrompt.text,
        parentSessionId: state.sessionId,
        sourceMessageId: selectionTutorPrompt.sourceMessageId,
        sourceMessageText: selectionTutorPrompt.sourceMessageText,
        sourceMessageRole: selectionTutorPrompt.sourceMessageRole,
      },
      state.language,
    );
    setSelectionTutorPrompt(null);
    window.getSelection()?.removeAllRanges();
  }, [selectionTutorPrompt, state.language, state.sessionId]);
  const dismissSelectionPrompt = useCallback(() => setSelectionTutorPrompt(null), []);
  // Learning actions need the reply the passage came from to be finished and
  // saved (the server checks the stored text); a live reply says so instead.
  const selectionPromptActions =
    selectionTutorPrompt?.sourceMessageRole === "assistant" ? selectionActions : [];
  const selectionActionsUnavailable = (() => {
    if (!selectionTutorPrompt) return null;
    const last = state.messages[state.messages.length - 1];
    const live =
      selectionTutorPrompt.sourceMessageId <= 0 ||
      (state.isStreaming && last?.id === selectionTutorPrompt.sourceMessageId);
    return live ? t("Available when this reply finishes") : null;
  })();

  const exploreLessonUnit = useCallback(
    // `question`: a figure's "Ask about this" sends the learner's question instead of the automatic explanation.
    (messageId: number, unit: LessonUnit, text: string, question?: string) => {
      const source = state.messages.find((message) => message.id === messageId);
      if (!source) return;
      viewerPanelRef.current?.openSelectionTutorTab(
        {
          // The server keeps at most 500 characters of the quote.
          selectedText: Array.from(normalizeSelectedText(text)).slice(0, 500).join(""),
          parentSessionId: state.sessionId,
          sourceMessageId: messageId,
          sourceMessageText: source.content,
          sourceMessageRole: source.role,
          unitContract: "lu1",
          unitId: unit.id,
          unitHash: unitHash(text),
        },
        state.language,
        question,
      );
    },
    [state.language, state.messages, state.sessionId],
  );

  const handleMessagesCopy = useCallback(
    (event: React.ClipboardEvent<HTMLDivElement>) => {
      const selection = window.getSelection();
      const container = messagesContainerRef.current;
      if (!selection || !container || selection.isCollapsed) return;
      if (
        !selection.rangeCount ||
        !container.contains(selection.getRangeAt(0).commonAncestorContainer)
      ) {
        return;
      }
      const remapped = textFromDomSelection(selection);
      const raw = normalizeSelectedText(selection.toString());
      if (!remapped || remapped === raw) return;
      event.clipboardData.setData("text/plain", remapped);
      event.preventDefault();
    },
    [messagesContainerRef],
  );

  const handleClosePreview = useCallback(() => {
    setPreviewRequest(null);
  }, []);
  const markPreviewDrawerReady = useCallback(() => setPreviewDrawerPhase("ready"), []);
  useEffect(() => {
    if (!previewRequest || previewDrawerPhase !== "loading") return;
    const cancelPreview = (event: DocumentEventMap["keydown"]) => {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      handleClosePreview();
    };
    document.addEventListener("keydown", cancelPreview, true);
    return () => document.removeEventListener("keydown", cancelPreview, true);
  }, [handleClosePreview, previewDrawerPhase, previewRequest]);

  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    dragCounter.current += 1;
    if (e.dataTransfer.types.includes("Files")) setDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    dragCounter.current -= 1;
    if (dragCounter.current === 0) setDragging(false);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback(
    async (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragging(false);
      dragCounter.current = 0;
      const accepted = filterAndReportFiles(Array.from(e.dataTransfer.files));
      if (!accepted.length) return;
      const next = await Promise.all(accepted.map(fileToAttachment));
      setAttachments((prev) => [...prev, ...next]);
    },
    [fileToAttachment, filterAndReportFiles],
  );

  const handleAddFiles = useCallback(
    async (files: File[], current?: () => boolean) => {
      if (current && !current()) return [];
      const accepted = filterAndReportFiles(files);
      if (!accepted.length) return [];
      const next = await Promise.all(accepted.map(fileToAttachment));
      if (current && !current()) return [];
      setAttachments((prev) => [...prev, ...next]);
      return accepted;
    },
    [fileToAttachment, filterAndReportFiles],
  );

  // Connected subagents are stored as ``type: subagent`` KBs. Derive the
  // selected one before the send callback so the callback can depend on the
  // current selection instead of capturing an undeclared-later value.
  const agentNameSet = useMemo(
    () =>
      new Set(
        knowledgeBases
          .filter((kb) => kb.metadata?.type === "subagent" && kb.metadata?.agent_kind !== "partner")
          .map((kb) => kb.name),
      ),
    [knowledgeBases],
  );
  const selectedAgent = useMemo(
    () => state.knowledgeBases.find((name) => agentNameSet.has(name)) ?? null,
    [state.knowledgeBases, agentNameSet],
  );
  // How many times AVEN may consult the selected agent this turn. Seeded
  // from the configured default; the composer's stepper overrides it per turn.
  const [subagentBudget, setSubagentBudget] = useState<number | null>(null);
  const [selectedPartner, setSelectedPartner] = useState<string | null>(null);
  const [selectedPartnerGroup, setSelectedPartnerGroup] = useState<string | null>(null);

  useEffect(() => {
    void getSubagentSettings()
      .then((settings) => setSubagentBudget(settings.consult_budget))
      .catch(() => undefined);
  }, []);

  const questionIdentity = awaitingUserReply
    ? pendingAskUserKeyInMessages(state.messages) + (lastMessage?.events?.at(-1)?.turn_id ?? "") : "";
  const editorContext = useMemo(() => ({
    key: state.sessionKey, sessionId: state.sessionId, route: sessionIdParam, questionIdentity,
    attachments, selectedBookReferences, selectedReadingReferences, selectedHistorySessions,
    selectedAgentSessions, selectedNotebookRecords, selectedQuestionEntries, selectedMemoryFiles,
    selectedPartner, selectedPartnerGroup, selectedAgent, subagentBudget, resourceReuse, draftTaskIds,
    tools: state.enabledTools, kbs: state.knowledgeBases, resources: state.resourceSelection,
    capability: state.activeCapability, mode: state.workspaceMode, model: state.llmSelection,
    persona: state.personaSelection, language: state.replyLanguageOverride,
    branches: state.selectedBranches, courseId, quizConfig, quizPdf, visualizeConfig, researchConfig,
  }), [state.sessionKey, state.sessionId, sessionIdParam, questionIdentity, attachments,
    selectedBookReferences, selectedReadingReferences, selectedHistorySessions, selectedAgentSessions,
    selectedNotebookRecords, selectedQuestionEntries, selectedMemoryFiles, selectedPartner,
    selectedPartnerGroup, selectedAgent, subagentBudget, resourceReuse, draftTaskIds, state.enabledTools,
    state.knowledgeBases, state.resourceSelection, state.activeCapability, state.workspaceMode,
    state.llmSelection, state.personaSelection, state.replyLanguageOverride, state.selectedBranches,
    courseId, quizConfig, quizPdf, visualizeConfig, researchConfig]);
  const liveEditor = useRef<typeof editorContext | null>(null);
  useLayoutEffect(() => {
    liveEditor.current = editorContext;
    return () => { liveEditor.current = null; };
  }, [editorContext]);

  const handleSend = useCallback(
    async (content: string, claim?: ComposerClaim, lessonStart = false, audioStart?: "quiet" | "interactive") => {
      const current = () => !claim || (claim.current() && liveEditor.current === editorContext &&
        (!sessionIdParam || sessionIdParam === state.sessionId));
      if (!current()) return false;
      const changingSource = pendingSourceUpdate();
      if (changingSource && (!await changingSource || !current() || inputSessionKey.current !== state.sessionKey)) return false;
      preloadChatMessageList();
      const attachesPdf = attachments.some(({ mimeType, filename }) => mimeType === "application/pdf" || /\.pdf$/i.test(filename));
      const documentContext = attachesPdf ? undefined : readDocumentContext();
      let explanationIntent: Awaited<ReturnType<typeof prepareQuietStart>> | undefined;
      let inputCurrent: () => boolean;
      const fence = () => {
        const quietCurrent = captureQuietInputFence();
        return () => current() && quietCurrent() && inputSessionKey.current === state.sessionKey;
      };
      if (audioStart) {
        const starting = prepareQuietStart(audioStart); inputCurrent = fence();
        explanationIntent = await starting;
        if (!inputCurrent()) return false;
        if (!explanationIntent) { notify(t("Voice input failed. Enable listening again or type your question.")); return false; }
      } else {
        const retiring = retireQuietInput(); inputCurrent = fence();
        if (!await retiring) return false;
      }
      if (!inputCurrent()) return false;
      // An existing session saves its selector before the next turn starts.
      // The composer may be used immediately after changing the dropdown.
      if (!(await waitForReplyLanguageSave(
        replyLanguageSaveRef.current?.key === state.sessionKey
          ? replyLanguageSaveRef.current.pending
          : null,
        content,
        (draft) => { if (!claim && inputCurrent()) prefillInputRef.current?.(draft); },
      ))) return false;
      if (!inputCurrent()) return false;
      // A turn paused on a question: what the user typed is their answer, not
      // a new message. Routing it here means the card is one way to answer,
      // not the only one — and a card that never rendered no longer strands
      // the learner with a turn they can only cancel.
      if (awaitingUserReplyRef.current) {
        if (!content.trim()) return false;
        try {
          const accepted = await submitUserReply({ text: content });
          if (!inputCurrent()) return false;
          if (accepted) return claim ? claim.consume() : true;
        } catch {
          if (inputCurrent()) {
            notify(t(COMMAND_CONFIRMATION_FAILED), { tone: "error" });
            if (!claim) prefillInputRef.current?.(content);
          }
          return false;
        }
        // Try this text as a fresh turn if the original question is gone.
        notify(t(REPLY_SENT_AS_NEW_MESSAGE));
      }
      if (
        (!content &&
          !attachments.length &&
          !selectedBookReferences.length &&
          !selectedReadingReferences.length &&
          !selectedNotebookRecords.length &&
          !selectedHistorySessions.length &&
          !selectedQuestionEntries.length &&
          !selectedMemoryFiles.length) ||
        state.isStreaming
      )
        return false;

      const quizPrompt = content.trim().toLowerCase();
      const isPlaceholderQuizPrompt = new Set([
        "开始",
        "开始生成",
        "生成",
        "生成题目",
        "start",
        "generate",
      ]).has(quizPrompt);
      const hasQuizSource = Boolean(content.trim()) && !isPlaceholderQuizPrompt;
      if (
        isQuizMode &&
        quizConfig.mode === "custom" &&
        !hasQuizSource &&
        !attachments.length &&
        !selectedBookReferences.length &&
        !selectedNotebookRecords.length &&
        !selectedHistorySessions.length &&
        !selectedQuestionEntries.length &&
        !selectedMemoryFiles.length
      ) {
        setQuizValidationErrors([
          t(
            "Please provide a topic, for example: generate questions about limits.",
          ),
        ]);
        ensureActivityPanelOpen();
        return false;
      }

      let extraAttachments = attachments.map((a) => ({
        type: a.type,
        filename: a.filename,
        base64: a.base64,
        mime_type: a.mimeType,
      }));
      let config: Record<string, unknown> | undefined;

      if (isQuizMode) {
        config = buildQuizWSConfig(quizConfig);
        if (quizConfig.mode === "mimic" && quizPdf) {
          const b64 = extractBase64FromDataUrl(
            await readFileAsDataUrl(quizPdf),
          );
          extraAttachments = [
            ...extraAttachments,
            {
              type: "pdf",
              filename: quizPdf.name,
              base64: b64,
              mime_type: "application/pdf",
            },
          ];
        }
      }
      if (isVisualizeMode) config = buildVisualizeWSConfig(visualizeConfig);
      if (isResearchMode) {
        if (!researchValidation.valid) return false;
        config = buildResearchWSConfig(researchConfig);
      }
      // When a connected agent is selected, carry the per-turn consult budget
      // (how many times AVEN may ask it) so the subagent capability uses it.
      if (selectedAgent && subagentBudget) {
        config = { ...(config ?? {}), subagent_consult_budget: subagentBudget };
      }
      if (selectedPartner) config = { ...(config ?? {}), consult_partner_id: selectedPartner };
      if (selectedPartnerGroup) config = { ...(config ?? {}), partner_discussion_group_id: selectedPartnerGroup };
      // Sent on every turn, including empty to mean "not in a course". The
      // server treats the key's presence as explicit and writes it to the
      // session's preferences, so the pill's state and the conversation's real
      // binding can never drift apart — and detaching actually detaches.
      config = { ...(config ?? {}), _course_id: courseId,
        _resource_reuse: resourceReuse.policy,
        _persistent_knowledge_bases: retainedKnowledgeBases(state.knowledgeBases, agentNameSet, resourceReuse.policy),
      };

      if (!state.sessionId && draftTaskIds.length) {
        config = { ...(config ?? {}), linked_task_ids: draftTaskIds };
      }
      const memoryPayload = [...memoryReferencesPayload];
      const messageContent =
        content ||
        (selectedNotebookRecords.length ||
        selectedBookReferences.length ||
        selectedReadingReferences.length ||
        selectedHistorySessions.length ||
        selectedAgentSessions.length ||
        selectedQuestionEntries.length ||
        memoryPayload.length
          ? t("Please use the selected context to help with this request.")
          : "") ||
        (attachments.some((a) => a.type === "image")
          ? t("Please analyze the attached image(s).")
          : "");
      // Persona is NOT passed per-call here: it is a session-level
      // preference (state.personaSelection) that sendMessage resolves and
      // sends with every turn.
      if (!inputCurrent()) return false;
      const releaseSelections = () => {
        setKBs(retainedKnowledgeBases(state.knowledgeBases, agentNameSet, resourceReuse.policy));
        if (!resourceReuse.policy.persona) setPersonaSelection("");
        setResourceSelection({skills: resourceReuse.policy.skills ? state.resourceSelection.skills : [], mcp: resourceReuse.policy.mcp ? state.resourceSelection.mcp : []});
        shouldAutoScrollRef.current = true;
        if (!resourceReuse.policy.partner) setSelectedPartner(null);
        if (!resourceReuse.policy.partner_group) setSelectedPartnerGroup(null);
        if (!resourceReuse.policy.attachments) setAttachments([]);
        if (!resourceReuse.policy.books) setSelectedBookReferences([]);
        if (!resourceReuse.policy.reading) setSelectedReadingReferences([]);
        if (!resourceReuse.policy.notebooks) setSelectedNotebookRecords([]);
        if (!resourceReuse.policy.chat_history) setSelectedHistorySessions([]);
        if (!resourceReuse.policy.my_agents) setSelectedAgentSessions([]);
        if (!resourceReuse.policy.question_bank) setSelectedQuestionEntries([]);
        if (!resourceReuse.policy.memory) setSelectedMemoryFiles([]);
      };
      const accepted = await sendMessage(
        messageContent,
        extraAttachments,
        config,
        notebookReferencesPayload,
        historyReferencesPayload,
        {
          bookReferences: bookReferencesPayload,
          readingReferences: readingReferencesPayload,
          ...(documentContext ? { documentContext } : {}),
          ...(lessonStart ? { lessonStart: true } : {}),
          ...(explanationIntent && audioStart ? { learningMode: audioStart, explanationIntent } : {}),
          ...(claim ? { onAdmission: (submissionId: string) => {
            if (!inputCurrent() || !claim.consume(submissionId)) return false;
            releaseSelections();
            return true;
          } } : {}),
        },
        questionNotebookReferencesPayload,
        undefined,
        memoryPayload,
      );
      if (accepted && !claim && inputCurrent()) releaseSelections();
      return accepted;
    },
    [
      editorContext, sessionIdParam, draftTaskIds, state.sessionId, resourceReuse, state.knowledgeBases, state.resourceSelection, agentNameSet, setKBs, setPersonaSelection, setResourceSelection,
      attachments,
      bookReferencesPayload,
      courseId,
      readingReferencesPayload,
      historyReferencesPayload,
      isQuizMode,
      isResearchMode,
      isVisualizeMode,
      memoryReferencesPayload,
      notebookReferencesPayload,
      questionNotebookReferencesPayload,
      quizConfig,
      quizPdf,
      researchConfig,
      researchValidation,
      ensureActivityPanelOpen,
      selectedAgent,
      selectedHistorySessions.length,
      selectedAgentSessions.length,
      selectedMemoryFiles.length,
      selectedBookReferences.length,
      selectedReadingReferences.length,
      selectedNotebookRecords.length,
      selectedQuestionEntries.length,
      sendMessage,
      shouldAutoScrollRef,
      state.isStreaming,
      state.sessionKey,
      subagentBudget,
      selectedPartnerGroup,
      selectedPartner,
      submitUserReply,
      t,
      visualizeConfig,
      retireQuietInput, prepareQuietStart, captureQuietInputFence, readDocumentContext, pendingSourceUpdate,
    ],
  );

  const handleConfirmOutline = useCallback(
    (
      outline: OutlineItem[],
      _topic: string,
      originalConfig?: Record<string, unknown> | null,
      originalSnapshot?: MessageRequestSnapshot | null,
    ) => {
      const config: Record<string, unknown> = {
        ...(originalConfig ?? {
          mode: researchConfig.mode,
          depth: researchConfig.depth,
        }),
        confirmed_outline: outline,
      };
      const requestSnapshotOverride: MessageRequestSnapshot | undefined =
        originalSnapshot
          ? {
              ...originalSnapshot,
              content: _topic,
              capability: "deep_research",
              config,
            }
          : undefined;
      sendMessage(
        _topic,
        originalSnapshot?.attachments ?? [],
        config,
        originalSnapshot?.notebookReferences,
        originalSnapshot?.historyReferences,
        {
          displayUserMessage: false,
          persistUserMessage: false,
          requestSnapshotOverride,
          bookReferences: originalSnapshot?.bookReferences,
          readingReferences: originalSnapshot?.readingReferences,
        },
        originalSnapshot?.questionNotebookReferences,
        originalSnapshot?.persona,
        originalSnapshot?.memoryReferences,
      );
      shouldAutoScrollRef.current = true;
    },
    [researchConfig, sendMessage, shouldAutoScrollRef],
  );

  // Answering a mastery card starts the next turn rather than resuming a
  // paused one: posing the question ended its turn. The learner's pick is the
  // message (a bare "C" reads fine directly under the card that offered it),
  // and ``masteryAnswer`` tells the backend which question it settles so the
  // engine has the answer committed before the tutor reads anything.
  const answerMasteryQuestion = useCallback(
    (answer: { questionId: string; text: string; answers?: Array<{ questionId: string; text: string }> }) => {
      const text = answer.text.trim();
      // One live turn per path: submitting into a running one is refused, and
      // ``false`` reopens the card rather than surfacing that refusal.
      if (!text || state.isStreaming) return false;
      sendMessage(
        text,
        undefined,
        undefined,
        undefined,
        undefined,
        {
          masteryAnswer: {
            question_id: answer.questionId,
            text,
            ...(answer.answers ? { answers: Object.fromEntries(answer.answers.map((item) => [item.questionId, item.text])) } : {}),
          },
        },
      );
      shouldAutoScrollRef.current = true;
      return true;
    },
    [sendMessage, shouldAutoScrollRef, state.isStreaming],
  );

  // Declining one is the same kind of move, and has to be a turn for the same
  // reason: the engine holds one open question per path, so a question left
  // open is the one the tutor's next ``mastery_quiz`` re-presents. The message
  // says out loud what the learner did, so the transcript still reads.
  const skipMasteryQuestion = useCallback(
    (questionId: string) => {
      if (!questionId || state.isStreaming) return false;
      sendMessage(
        t("Let's skip this question."),
        undefined,
        undefined,
        undefined,
        undefined,
        { masterySkip: { question_id: questionId } },
      );
      shouldAutoScrollRef.current = true;
      return true;
    },
    [sendMessage, shouldAutoScrollRef, state.isStreaming, t],
  );

  // Continue the lesson: a normal turn through the composer's send path. The
  // server builds the summary from the stretch id; the client sends none.
  const continueLesson = useCallback(
    async (stretchMessageId: number) => {
      if (state.isStreaming) return;
      const explanation = explanationCoordinator.getSnapshot();
      if (quiet.active && explanation.batch) {
        if (explanation.target?.kind === "exploration_answer") {
          explanationCoordinator.dispatch({ type: "RETURN_HOME", intentId: `continue-return-${Date.now()}` });
        }
        explanationCoordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: explanation.batch.contentRevision,
          intentId: `continue-${Date.now()}` });
        return;
      }
      const changingSource = pendingSourceUpdate();
      if (changingSource && (!await changingSource || inputSessionKey.current !== state.sessionKey ||
          explanationCoordinator.getSnapshot().epoch !== explanation.epoch)) return;
      const documentContext = readDocumentContext();
      sendMessage(
        t("Continue the lesson."),
        undefined,
        undefined,
        undefined,
        undefined,
        { lessonContinue: { stretchMessageId }, ...(documentContext ? { documentContext } : {}) },
      );
      shouldAutoScrollRef.current = true;
    },
    [explanationCoordinator, pendingSourceUpdate, quiet.active, readDocumentContext, sendMessage, shouldAutoScrollRef,
      state.isStreaming, state.sessionKey, t],
  );

  const handleRegenerateMessage = useCallback(() => {
    if (quiet.active) return;
    regenerateLastMessage();
  }, [quiet.active, regenerateLastMessage]);

  const handleResendMessage = useCallback(() => {
    if (quiet.active) return;
    resendLastMessage();
  }, [quiet.active, resendLastMessage]);

  const handleToggleKB = useCallback(
    (name: string) => {
      const current = state.knowledgeBases;
      const providerOf = (kbName: string) => {
        const kb = knowledgeBases.find((item) => knowledgeBaseRef(item) === kbName);
        return kb?.metadata?.rag_provider || kb?.statistics?.rag_provider || "";
      };
      const selectingOss = providerOf(name) === "pageindex-oss";
      setKBs(
        current.includes(name)
          ? current.filter((kb) => kb !== name)
          : [
              ...(selectingOss
                ? current.filter((kb) => providerOf(kb) !== "pageindex-oss")
                : current),
              name,
            ],
      );
    },
    [knowledgeBases, setKBs, state.knowledgeBases],
  );

  // Real knowledge bases and connected subagents render as separate composer
  // controls even though both travel through the knowledge_bases request path.
  const kbOptions = useMemo(
    () => knowledgeBases.filter((kb) => kb.metadata?.type !== "subagent"),
    [knowledgeBases],
  );
  const agentOptions = useMemo(
    () =>
      knowledgeBases
        .filter((kb) => kb.metadata?.type === "subagent" && kb.metadata?.agent_kind !== "partner")
        .map((kb) => ({ name: kb.name, kind: kb.metadata?.agent_kind })),
    [knowledgeBases],
  );
  const selectedKbOnly = useMemo(
    () => state.knowledgeBases.filter((n) => !agentNameSet.has(n)),
    [state.knowledgeBases, agentNameSet],
  );
  const handleSelectAgent = useCallback(
    (name: string | null) => {
      // Single-select: clear any selected agent, then set the new one (if any).
      const withoutAgents = state.knowledgeBases.filter(
        (n) => !agentNameSet.has(n),
      );
      setKBs(name ? [...withoutAgents, name] : withoutAgents);
    },
    [setKBs, state.knowledgeBases, agentNameSet],
  );
  const handleSelectPartnerGroup = useCallback((id: string | null) => {
    setSelectedPartnerGroup(id);
    if (id) { setSelectedPartner(null); handleSelectAgent(null); }
  }, [handleSelectAgent]);
  const handleSelectPartner = useCallback((id: string | null) => {
    setSelectedPartner(id);
    if (id) { setSelectedPartnerGroup(null); handleSelectAgent(null); }
  }, [handleSelectAgent]);

  // Honor `?agent=<name>` once its connection KB has loaded: preselect it so a
  // partner opened from the partner list starts the chat already targeting it.
  useEffect(() => {
    if (agentPreselectDoneRef.current) return;
    const name = pendingAgentRef.current;
    if (!name || !agentNameSet.has(name)) return;
    agentPreselectDoneRef.current = true;
    handleSelectAgent(name);
  }, [agentNameSet, handleSelectAgent]);
  const handleSelectNotebookPicker = useCallback(() => {
    setShowNotebookPicker(true);
  }, []);
  const handleSelectBookPicker = useCallback(() => {
    setShowBookPicker(true);
  }, []);
  const handleSelectReadingPicker = useCallback(() => {
    setShowReadingPicker(true);
  }, []);
  const handleSelectHistoryPicker = useCallback(() => {
    setShowHistoryPicker(true);
  }, []);
  const handleSelectAgentsPicker = useCallback(() => {
    setShowAgentsPicker(true);
  }, []);
  const handleSelectQuestionBankPicker = useCallback(() => {
    setShowQuestionBankPicker(true);
  }, []);
  const handleSelectPersonaPicker = useCallback(() => {
    // The @space "Persona" entry now opens the session persona selector.
    setPersonaSelectorOpen(true);
  }, []);
  const handleSelectMemoryPicker = useCallback(() => {
    setShowMemoryPicker(true);
  }, []);
  const handleRemoveHistory = useCallback((sessionId: string) => {
    setSelectedHistorySessions((prev) =>
      prev.filter((item) => item.sessionId !== sessionId),
    );
  }, []);
  const handleRemoveAgent = useCallback((sessionId: string) => {
    setSelectedAgentSessions((prev) =>
      prev.filter((item) => item.sessionId !== sessionId),
    );
  }, []);
  const handleRemoveNotebook = useCallback((notebookId: string) => {
    setSelectedNotebookRecords((prev) =>
      prev.filter((record) => record.notebookId !== notebookId),
    );
  }, []);
  const handleRemoveBookReference = useCallback((bookId: string) => {
    setSelectedBookReferences((prev) =>
      prev.filter((record) => record.bookId !== bookId),
    );
  }, []);
  const handleRemoveReadingReference = useCallback((materialId: string) => {
    setSelectedReadingReferences((previous) =>
      previous.filter((record) => record.materialId !== materialId),
    );
  }, []);
  const handleRemoveQuestion = useCallback((entryId: number) => {
    setSelectedQuestionEntries((prev) =>
      prev.filter((entry) => entry.id !== entryId),
    );
  }, []);
  const handleClearPersona = useCallback(() => {
    setPersonaSelection("");
  }, [setPersonaSelection]);

  const handleToggleMemoryFile = useCallback((file: SpaceMemoryFile) => {
    setSelectedMemoryFiles((prev) =>
      prev.includes(file)
        ? prev.filter((item) => item !== file)
        : [...prev, file],
    );
  }, []);

  const handleCloseNotebookPicker = useCallback(() => {
    setShowNotebookPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleCloseBookPicker = useCallback(() => {
    setShowBookPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleCloseReadingPicker = useCallback(() => {
    setShowReadingPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleApplyBookReferences = useCallback(
    (references: SelectedBookReference[]) => {
      setSelectedBookReferences(references);
    },
    [],
  );
  const handleApplyReadingReferences = useCallback(
    (references: SelectedReadingReference[]) => {
      setSelectedReadingReferences(references);
    },
    [],
  );
  const handleApplyNotebookRecords = useCallback(
    (records: SelectedRecord[]) => {
      setSelectedNotebookRecords(records);
    },
    [],
  );
  const handleCloseHistoryPicker = useCallback(() => {
    setShowHistoryPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleApplyHistorySessions = useCallback(
    (sessions: SelectedHistorySession[]) => {
      setSelectedHistorySessions(sessions);
    },
    [],
  );
  const handleCloseAgentsPicker = useCallback(() => {
    setShowAgentsPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleApplyAgentSessions = useCallback(
    (sessions: SelectedHistorySession[]) => {
      setSelectedAgentSessions(sessions);
    },
    [],
  );
  const handleCloseQuestionBankPicker = useCallback(() => {
    setShowQuestionBankPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleApplyQuestionEntries = useCallback(
    (entries: SelectedQuestionEntry[]) => {
      setSelectedQuestionEntries(entries);
    },
    [],
  );
  const handleCloseMemoryPicker = useCallback(() => {
    setShowMemoryPicker(false);
    setSpaceMenuOpen(true);
  }, []);
  const handleApplyMemoryFiles = useCallback((files: SpaceMemoryFile[]) => {
    setSelectedMemoryFiles(files);
  }, []);
  const handleCloseSaveModal = useCallback(() => {
    setShowSaveModal(false);
  }, []);

  const handleDownloadMarkdown = useCallback(() => {
    if (!state.messages.length) return;
    const title =
      state.messages
        .find((msg) => msg.role === "user")
        ?.content.trim()
        .slice(0, 80) || "Chat Session";
    downloadChatMarkdown(state.messages, { title });
  }, [state.messages]);

  return (
    <ResourceReuseContext.Provider value={resourceReuse}>
    <QuizFollowupProvider>
      <ExplanationProvider coordinator={explanationCoordinator}>
      <GeogebraTabProvider>
        <QuizFollowupBridge viewerPanelRef={viewerPanelRef} />
        <LittleAvenExplanationBridge quiet={quiet} />
        <GeogebraTabBridge viewerPanelRef={viewerPanelRef} />
        <SubagentTabWatcher
          messages={state.messages}
          viewerPanelRef={viewerPanelRef}
        />
        <div className="relative h-full overflow-hidden">
          <div
            // When the preview drawer is open AND the viewport is wide enough,
            // push the chat content to the left by the drawer's width so the two
            // panels live side-by-side (matches Claude desktop). On smaller
            // screens the drawer overlays — squeezing a phone-width chat into
            // the remaining ~30 px would be useless. The actual padding +
            // transition lives in `chat-preview-shell` (globals.css) so we can
            // hand-tune it without fighting Tailwind's arbitrary-value parser.
            data-preview-open={previewSource ? "true" : "false"}
            data-viewer-open={viewerPanelOpen ? "true" : "false"}
            className="chat-preview-shell flex h-full flex-col overflow-hidden bg-[var(--background)]"
          >
            <div className="mx-auto flex w-full max-w-[960px] flex-wrap items-center justify-between gap-x-3 gap-y-1.5 px-6 pt-3 pb-0">
              <div className="group/title flex w-full min-w-0 items-center gap-1.5 sm:w-auto sm:flex-1 sm:gap-2">
                {/* Where this conversation lives, ahead of its title — the same
                    breadcrumb the composer pill writes, so an opened
                    conversation says which workspace's files it can see without
                    the learner opening a menu to find out. */}
                {activeWorkspace ? (
                  <Tooltip label={activeWorkspace.path} side="bottom" className="min-w-0 max-w-[40%] shrink-0">
                    <Link
                      href="/settings/workspace"
                      className="inline-flex min-w-0 items-center gap-1 rounded-lg px-1.5 py-1 text-[12.5px] text-[var(--muted-foreground)] transition-colors hover:bg-[var(--muted)]/55 hover:text-[var(--foreground)]"
                    >
                      <FolderOpen size={13} strokeWidth={1.7} className="shrink-0" />
                      <span className="min-w-0 max-w-[140px] truncate">
                        {activeWorkspace.display_name}
                      </span>
                      <ChevronRight
                        size={12}
                        strokeWidth={2}
                        className="-mr-1 shrink-0 opacity-60"
                      />
                    </Link>
                  </Tooltip>
                ) : null}
                {sessionTitleEditing ? (
                  <input
                    ref={titleInputRef}
                    value={sessionTitleDraft}
                    onChange={(event) =>
                      setSessionTitleDraft(event.target.value)
                    }
                    onBlur={() => void commitSessionTitleEdit()}
                    onKeyDown={handleSessionTitleKeyDown}
                    disabled={sessionTitleSaving}
                    aria-label={t("Session title")}
                    className="min-w-0 flex-1 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3 py-1.5 font-serif text-[17px] font-semibold tracking-[-0.01em] text-[var(--foreground)] shadow-sm outline-none transition focus:border-[var(--ring)] focus:ring-2 focus:ring-[var(--ring)]/20 disabled:opacity-60"
                    maxLength={100}
                  />
                ) : (
                  <Tooltip
                    label={canRenameSession
                      ? t("Click to rename session")
                      : t("Start a conversation to rename")}
                    side="bottom"
                    // Lets a long title truncate in a narrow chat column
                    // (document workspace) instead of running under the icons.
                    className="min-w-0"
                  >
                    <button
                      type="button"
                      onClick={startSessionTitleEdit}
                      disabled={!canRenameSession}
                      className="inline-flex min-w-0 max-w-full items-center gap-2 rounded-xl px-2 py-1 text-left font-serif text-[17px] font-semibold tracking-[-0.01em] text-[var(--foreground)] transition hover:bg-[var(--muted)]/55 disabled:cursor-default disabled:hover:bg-transparent"
                    >
                      <span className="min-w-0 truncate">{displaySessionTitle}</span>
                      {canRenameSession ? (
                        <PenLine className="h-3.5 w-3.5 shrink-0 text-[var(--muted-foreground)] opacity-0 transition-opacity group-hover/title:opacity-100" />
                      ) : null}
                    </button>
                  </Tooltip>
                )}
                {sessionTitleSaving ? (
                  <span className="shrink-0 text-xs text-[var(--muted-foreground)]">
                    {t("Saving...")}
                  </span>
                ) : null}
                {sessionTitleError ? (
                  <span className="shrink-0 text-xs text-[var(--destructive)]">
                    {sessionTitleError}
                  </span>
                ) : null}
              </div>
              <div className="flex shrink-0 items-center gap-0.5">
                {lessonReaderFlag ? (
                  <HeaderActionButton
                    onClick={toggleLessonMode}
                    disabled={!state.sessionId}
                    active={state.lessonMode === true}
                    icon={GraduationCap}
                    label={t("Lesson mode")}
                    title={t("Explore replies part by part")}
                  />
                ) : null}
                <HeaderActionButton
                  onClick={() => setShowSaveModal(true)}
                  disabled={!chatSavePayload}
                  icon={BookmarkPlus}
                  label={t("Save to Notebook")}
                />
                <HeaderActionButton
                  onClick={handleDownloadMarkdown}
                  disabled={!state.messages.length}
                  icon={Download}
                  label={t("Download Markdown")}
                  title={t("Download chat history as Markdown")}
                />
                <HeaderActionButton
                  onClick={() => viewerPanelRef.current?.openMarkdownNoteTab()}
                  icon={NotebookPen}
                  label={t("Markdown note")}
                  title={t("Write Markdown in chat")}
                />
                <HeaderActionButton
                  onClick={toggleViewerPanel}
                  active={viewerPanelOpen}
                  icon={PanelRight}
                  label={t("Activity")}
                  title={t("Session activity, attachments & previews")}
                />
              </div>
            </div>
            <div className={`flex w-full flex-1 min-h-0 flex-col ${!sessionIdParam && !hasMessages ? "overflow-y-auto" : ""}`}>
              {((continueEnabled && routeReadyKey && sessionIdParam && hasMessages && !quiet.active) || lastReviewReply !== undefined) && (
                <div className="mx-auto flex w-full max-w-[960px] shrink-0 flex-wrap items-center justify-end gap-x-3 px-6">
                  {continueEnabled && routeReadyKey && sessionIdParam && hasMessages && !quiet.active && (
                    <KeepPlaceButton key={routeReadyKey} workspace={reviewWorkspace} place={keepConversationPlace} />
                  )}
                  {lastReviewReply !== undefined && <button type="button" onClick={() => openStudyReview(lastReviewReply)}
                    className="inline-flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-medium text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                    <ClipboardCheck size={17} aria-hidden />{t("studyReview.openPicker")}
                  </button>}
                </div>
              )}
              {anchorKey && unavailablePlace === anchorKey && (
                <p role="status" className="mx-auto w-full max-w-[960px] px-6 py-2 text-sm text-muted-foreground">{t("continue.placeChanged")}</p>
              )}
              {researchKey && researchPlace?.key === researchKey && researchPlace.state === "focused" && (
                <p role="status" className="sr-only">{t("researchConnection.returned")}</p>
              )}
              {researchKey && researchPlace?.key === researchKey && researchPlace.state === "unavailable" && (
                <div className="mx-auto flex w-full max-w-[960px] flex-wrap items-center gap-x-3 px-6 py-2 text-sm text-muted-foreground">
                  <p role="status">{t("researchConnection.placeUnavailable")}</p>
                  {sessionIdParam && <Link href={scopedUrl("/chat/" + encodeURIComponent(sessionIdParam), reviewWorkspace || undefined)}
                    className="inline-flex min-h-11 items-center font-medium text-primary hover:underline">{t("researchConnection.openConversation")}</Link>}
                </div>
              )}
              {quiet.active ? (
                <QuietLessonPlayer
                  snapshot={quiet.snapshot}
                  mode={quiet.mode}
                  onPause={() => { quiet.stop(); explanationCoordinator.dispatch({ type: "PAUSE" }); }}
                  onResume={() => explanationCoordinator.dispatch({ type: "RESUME", intentId: `resume-${Date.now()}` })}
                  onStop={quiet.stop}
                  onExit={quiet.exit}
                />
              ) : null}
              {quiet.active && quiet.mode === "interactive" ? (
                <InteractiveLessonControls coordinator={explanationCoordinator} foundation={quiet}
                  available={interactiveAllowed && quiet.snapshot.experience?.mode === "interactive"}
                  viewerPanelRef={viewerPanelRef} readDocumentContext={readDocumentContext} canUseDocument={canUseVoiceDocument}
                  requestTemplate={{ type: "start_turn", capability: "chat",
                    tools: state.enabledTools, attachments: [], knowledge_bases: state.knowledgeBases,
                    persona: state.personaSelection, llm_selection: state.llmSelection, language: state.language }} />
              ) : null}
              {quiet.active && researchReply !== undefined && (
                <div className="mx-auto flex w-full max-w-[960px] shrink-0 justify-end px-6">
                  <button type="button" data-research-action="audio" onClick={() => openResearch(researchReply.answer)}
                    className="inline-flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-medium text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                    <BookOpenCheck size={17} aria-hidden />{t("researchConnection.replyAction")}
                  </button>
                </div>
              )}
              {state.sessionUnavailable ? (
                <div className="mx-auto w-full max-w-[960px] flex-1 px-6 py-10">
                  <p role="status" className="text-sm text-muted-foreground">{t("continue.chatUnavailable")}</p>
                  <Link href={scopedUrl("/chat", reviewWorkspace)} className="mt-3 inline-flex min-h-11 items-center text-sm font-medium text-primary hover:underline">{t("continue.backToChat")}</Link>
                </div>
              ) : sessionLoading || sessionLoadFailed ? (
                <div className="flex w-full flex-1 min-h-0 justify-center px-6">
                  <div className="h-full w-full max-w-[960px]">
                    <SessionLoadingView
                      onCancel={cancelSessionLoad}
                      failed={sessionLoadFailed}
                      onRetry={retrySessionLoad}
                    />
                  </div>
                </div>
              ) : !hasMessages ? (
                <div className="flex w-full flex-1 min-h-[104px] items-end justify-center px-6 pb-5 pt-6 animate-fade-in sm:pb-14">
                  <div className="w-full max-w-[960px] flex items-center justify-center gap-4">
                    <img
                      src="/logo_black.png"
                      alt="AVEN"
                      width={40}
                      height={40}
                      className="h-10 w-10 select-none"
                      draggable={false}
                    />
                    <h1 className="font-serif text-[30px] font-medium leading-[1.1] tracking-[-0.015em] text-[var(--foreground)] sm:text-[40px]">
                      {t(welcomeGreeting)}
                    </h1>
                  </div>
                </div>
              ) : (
                // Positioned wrapper spanning exactly the scrollport, so the
                // turn navigator can overlay the left gutter without living
                // inside the masked scroll container (its top/bottom fade
                // would clip the rail's ends).
                <div className="relative flex w-full flex-1 min-h-0 flex-col">
                  <div
                    ref={messagesContainerRef}
                    data-chat-scroll-root="true"
                    onScroll={() => {
                      setSelectionTutorPrompt(null);
                      handleMessagesScroll();
                    }}
                    onClick={handleMessagesClick}
                    onCopy={handleMessagesCopy}
                    onMouseUp={handleMessagesSelection}
                    onPointerUp={handleMessagesSelection}
                    onKeyUp={handleMessagesSelection}
                    // `both-edges` reserves the scrollbar gutter on both sides so
                    // the inner mx-auto column centers on the same axis as the
                    // header and composer (siblings outside this scrollport) on
                    // classic-scrollbar platforms; plain `stable` would shift it
                    // ~half a scrollbar-width left of them.
                    className={`w-full flex-1 min-h-0 overflow-y-auto [scrollbar-gutter:stable_both-edges] ${hasMessages ? "pt-6" : "pt-2 pb-6"}`}
                    style={
                      hasMessages
                        ? (() => {
                            // The bottom 40 px of the messages area fades to
                            // transparent so content "dissolves" into the composer
                            // gutter. Without enough bottom padding, the fade
                            // overlaps the last assistant paragraph and looks like
                            // a stuck scroll — the user reaches scrollHeight but
                            // can still see only a faded sliver of text. paddingBottom
                            // is sized so the fade falls over empty space.
                            const maskImage =
                              "linear-gradient(to bottom, transparent 0px, #000 32px, #000 calc(100% - 40px), transparent 100%)";
                            return {
                              paddingBottom: "48px",
                              WebkitMaskImage: maskImage,
                              maskImage,
                            };
                          })()
                        : undefined
                    }
                  >
                    <div
                      data-chat-column="true"
                      className="mx-auto w-full max-w-[960px] space-y-9 px-6"
                    >
                      <LazyChatMessageList
                        onReady={setTranscriptReady}
                        messages={state.messages}
                        isStreaming={state.isStreaming}
                        sessionId={state.sessionId}
                        language={state.language}
                        onCopyAssistantMessage={copyAssistantMessage}
                        onRegenerateMessage={handleRegenerateMessage}
                        onPrepareReview={canStartReview ? openStudyReview : undefined}
                        onFindResearch={canStartResearch && !quiet.active ? openResearch : undefined}
                        allowSourceChanges={!quiet.active}
                        canResendLastTurn={state.lastTurnFailed && !quiet.active}
                        onResendLastTurn={quiet.active ? undefined : handleResendMessage}
                        onConfirmOutline={handleConfirmOutline}
                        onPreviewAttachment={handlePreviewMessageAttachment}
                        onOpenDocument={livingDocument ? openDocumentPeek : undefined}
                        onOpenDocumentAttachment={livingDocument ? openDocumentAttachment : undefined}
                        onQuestionEvidence={livingDocument ? handlePrefillComposer : undefined}
                        onOpenConsultation={(events) => {
                          const meta = events[0]?.metadata ?? {};
                          const key = String(meta.turn_id || meta.call_id || meta.trace_id || "");
                          if (key) viewerPanelRef.current?.openSubagentTab(
                            key, String(meta.subagent_name || t("Subagent")), events, true,
                          );
                        }}
                        onDeleteTurn={quiet.active ? undefined : deleteTurn}
                        onDiscardFailedSubmission={discardFailedSubmission}
                        onRetryFailedSubmission={quiet.active ? undefined : retryFailedSubmission}
                        lessonReader={lessonReader}
                        figureSource={lessonReader && lessonFiguresFlag && explanationCoordinator}
                        onExploreUnit={exploreLessonUnit}
                        onLessonDisplayed={onLessonDisplayed}
                        lessonGeneration={lessonGenerationFlag}
                        lessonMode={state.lessonMode === true}
                        onContinueLesson={continueLesson}
                        selectedBranches={state.selectedBranches}
                        onEditMessage={quiet.active ? undefined : editMessage}
                        onSwitchBranch={quiet.active ? undefined : switchBranch}
                        onSubmitUserReply={submitUserReply}
                        onAnswerMasteryQuestion={answerMasteryQuestion}
                        onSkipMasteryQuestion={skipMasteryQuestion}
                        onChallengeMasteryQuestion={(questionId) => handleSend(t('Please review assessment {{questionId}} against its original source evidence. If it is unsupported, invalidate it and recompute learning state. Do not grant mastery merely because I challenged it.', { questionId }))}
                        onLoadMessageTrace={(messageId) =>
                          state.sessionId
                            ? loadMessageTrace(state.sessionId, messageId)
                            : Promise.resolve()
                        }
                        onReleaseMessageTrace={(messageId) => {
                          if (state.sessionId) {
                            releaseMessageTrace(state.sessionId, messageId);
                          }
                        }}
                        availableKbNames={
                          knowledgeBasesLoaded ? availableKbNames : undefined
                        }
                        kbDisplayNames={
                          knowledgeBasesLoaded ? kbDisplayNames : undefined
                        }
                      />
                      {reviewScope && reviewSession && <ChatStudyReview key={reviewScope.principal + ':' + reviewWorkspace + ':' + reviewSession}
                        scope={reviewScope} sessionId={reviewSession} canPrepare={reviewScope.canPrepare}
                        launch={reviewLaunch?.sessionId === reviewSession && reviewLaunch.workspace === reviewWorkspace ? reviewLaunch : null}
                        close={closeReview} />}
                      {researchScope && reviewSession && <ChatResearchConnection key={'research:' + researchScope.principal + ':' + reviewWorkspace + ':' + reviewSession}
                        scope={researchScope} sessionId={reviewSession}
                        launch={researchLaunch?.sessionId === reviewSession && researchLaunch.workspace === reviewWorkspace
                          ? { answerMessageId: researchLaunch.answerMessageId, question: researchLaunch.question } : null}
                        close={closeResearch} />}
                      <div
                        ref={messagesEndRef}
                        className="h-px w-full shrink-0"
                      />
                    </div>
                  </div>
                  {selectionActions.length > 0 ? (
                    <SelectionLearningLayer
                      prompt={selectionTutorPrompt}
                      sessionId={state.sessionId}
                      language={state.language}
                      availableActions={selectionPromptActions}
                      unavailableReason={selectionActionsUnavailable}
                      viewerPanelRef={viewerPanelRef}
                      onAsk={openSelectionTutor}
                      onDismissPrompt={dismissSelectionPrompt}
                    />
                  ) : selectionTutorPrompt ? (
                    <button
                      type="button"
                      onPointerDown={(event) => event.preventDefault()}
                      onClick={openSelectionTutor}
                      aria-label={t("Ask Little Aven")}
                      className="fixed z-[45] inline-flex h-[38px] items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--foreground)] px-3 text-[12px] font-medium text-[var(--background)] shadow-lg transition-transform hover:-translate-y-0.5"
                      style={{
                        left: selectionTutorPrompt.left,
                        top: selectionTutorPrompt.top,
                      }}
                    >
                      <GraduationCap size={15} strokeWidth={1.8} />
                      {t("Ask Little Aven")}
                    </button>
                  ) : null}
                  <TurnNavigator
                    entries={transcriptReady ? chatOutline : []}
                    scrollRootRef={messagesContainerRef}
                    onJump={jumpToTurn}
                    onJumpToBottom={resumeFollowingLatest}
                  />
                </div>
              )}

              {/* Submission failure banner (#1594): the server never received
                 the message, so the error belongs next to the composer — not
                 rendered as an assistant reply — with the message's text kept
                 above, marked unsent, and retryable. */}
              {state.submissionFailed ? (
                <div
                  role="alert"
                  data-submission-error="true"
                  className="mx-auto w-full max-w-[960px] px-6 pb-1"
                >
                  <div className="flex w-full items-center gap-2 rounded-xl border border-[var(--destructive)]/30 bg-[var(--destructive)]/5 px-3 py-2">
                    <AlertCircle
                      className="h-4 w-4 shrink-0 text-[var(--destructive)]"
                      aria-hidden="true"
                    />
                    <span className="min-w-0 flex-1 text-[12px] leading-[1.5] text-[var(--foreground)]">
                      {state.submissionNotSaved
                        ? t("This unsent message could not be saved in your browser. Copy it before leaving this page.")
                        : state.submissionNeedsReview
                        ? t("Message text was saved, but its attachments or settings could not be restored. Copy it and send again.")
                        : t("Couldn't reach the server. Please check your connection and retry.")}
                    </span>
                    {!state.submissionNeedsReview ? (
                      <button
                        type="button"
                        onClick={handleResendMessage}
                        className="shrink-0 rounded-md px-2 py-1 text-[11.5px] font-medium text-[var(--foreground)] hover:bg-[var(--muted)]"
                      >
                        {t("Resend")}
                      </button>
                    ) : null}
                  </div>
                </div>
              ) : null}
              {!sessionIdParam && !hasMessages && continueEnabled && principal && (
                <div key={principal + "\0" + reviewWorkspace}>
                  <ContinueCard workspace={reviewWorkspace} principal={principal} />
                  <LearningOfferPreview workspace={reviewWorkspace} principal={principal}
                    canPrepareReview={reviewScope?.canPrepare === true} />
                </div>
              )}
              <ChatComposer
                composerRef={composerRef}
                capMenuRef={capMenuRef}
                capBtnRef={capBtnRef}
                spaceMenuRef={spaceMenuRef}
                spaceBtnRef={spaceBtnRef}
                dragCounter={dragCounter}
                dragging={dragging}
                capMenuOpen={capMenuOpen}
                courses={courses}
                courseId={courseId}
                // onSelectCourse intentionally omitted: hides the CoursePill
                // entry point while courseId keeps flowing to the backend for
                // conversations already bound (e.g. via a course deep link).
                workspaces={workspaces}
                workspaceId={state.workspaceId || ""}
                workspaceError={workspaceError || workspaceListError}
                workspaceListStatus={workspaceListStatus}
                workspacePending={workspacePending}
                // Immersive modes own their own material; a workspace binding
                // there would compete with it, so they get no pill.
                onSelectWorkspace={
                  !state.workspaceMode
                    ? handleSelectWorkspace
                    : undefined
                }
                spaceMenuOpen={spaceMenuOpen}
                hasMessages={hasMessages}
                attachments={attachments}
                attachmentError={attachmentError}
                attachmentProcessing={attachmentProcessing}
                activeCap={activeCap}
                knowledgeBases={kbOptions}
                connectedAgents={agentOptions}
                selectedAgent={selectedPartnerGroup || selectedPartner ? null : selectedAgent}
                onSelectAgent={(name) => { if (name) { setSelectedPartnerGroup(null); setSelectedPartner(null); } handleSelectAgent(name); }}
        selectedPartnerGroup={selectedPartnerGroup}
        onSelectPartnerGroup={handleSelectPartnerGroup}
        selectedPartner={selectedPartner}
        onSelectPartner={handleSelectPartner}
                subagentBudget={subagentBudget}
                onSubagentBudgetChange={setSubagentBudget}
                llmOptions={llmOptions}
                activeLLMDefault={activeLLMDefault}
                llmSelection={state.llmSelection}
                llmOptionsLoading={llmOptionsLoading}
                llmOptionsError={llmOptionsError}
                onRefreshLLMOptions={() =>
                  void refreshLLMOptions({ force: true })
                }
                contextBudget={contextBudget}
                selectedBookReferences={selectedBookReferences}
                selectedReadingReferences={selectedReadingReferences}
                selectedNotebookRecords={selectedNotebookRecords}
                selectedHistorySessions={selectedHistorySessions}
                selectedAgentSessions={selectedAgentSessions}
                selectedQuestionEntries={selectedQuestionEntries}
                notebookReferenceGroups={notebookReferenceGroups}
                selectedPersona={null}
                selectedMemoryFiles={selectedMemoryFiles}
                selectedKnowledgeBases={selectedKbOnly}
                isStreaming={state.isStreaming}
                isVisualizeMode={isVisualizeMode}
                capabilityNeedsConfig={capabilityNeedsConfig}
                capabilityConfigConfirmed={capabilityConfigConfirmed}
                onRequestConfigConfirm={ensureActivityPanelOpen}
                capabilities={visibleCapabilities}
                onSetCapMenuOpen={setCapMenuOpen}
                onSetSpaceMenuOpen={setSpaceMenuOpen}
                onToggleKB={handleToggleKB}
                onSelectLLM={setLLMSelection}
                taskSessionId={state.sessionId}
                draftTaskIds={draftTaskIds}
                onDraftTaskIdsChange={ids => setDraftTaskSelections(value => ({ ...value, [state.sessionKey]: ids }))}
                onTasksLinked={ensureActivityPanelOpen}
                onSelectNotebookPicker={handleSelectNotebookPicker}
                onSelectBookPicker={handleSelectBookPicker}
                onSelectReadingPicker={handleSelectReadingPicker}
                onSelectHistoryPicker={handleSelectHistoryPicker}
                onSelectAgentsPicker={handleSelectAgentsPicker}
                onSelectQuestionBankPicker={handleSelectQuestionBankPicker}
                onSelectPersonaPicker={handleSelectPersonaPicker}
                onSelectMemoryPicker={handleSelectMemoryPicker}
                onClearPersona={handleClearPersona}
                personaSelection={state.personaSelection}
                onPersonaSelectionChange={setPersonaSelection}
                personaSelectorOpen={personaSelectorOpen}
                onPersonaSelectorOpenChange={setPersonaSelectorOpen}
                replyLanguageOverride={state.replyLanguageOverride}
                replyLanguageOptions={RESPONSE_LANGUAGE_OPTIONS}
                replyLanguageDefaultLabel={RESPONSE_LANGUAGE_OPTIONS.find(
                  (option) => option.value === readStoredResponseLanguage(),
                )?.label ?? "English"}
                replyLanguageDisabled={replyLanguageSavingKey === state.sessionKey || state.isStreaming}
                onReplyLanguageChange={handleReplyLanguageChange}
                resourceCatalog={resourceCatalog}
                resourceSelection={state.resourceSelection}
                onResourceSelectionChange={setResourceSelection}
                onToggleMemoryFile={handleToggleMemoryFile}
                onSend={handleSend}
                onSendWithAdmission={handleSend}
                managedSessionKey={state.sessionKey}
                promotedDraft={state.promotedDraft}
                onSendLessonStart={
                  lessonGenerationFlag &&
                  !state.workspaceMode &&
                  (activeCap.value === "" || activeCap.value === "chat")
                    ? (content, claim) => handleSend(content, claim, true)
                    : undefined
                }
                onSendQuietLesson={quietAllowed && !state.workspaceMode && (activeCap.value === "" || activeCap.value === "chat")
                  ? (content, claim) => handleSend(content, claim, true, "quiet") : undefined}
                onSendInteractiveLesson={interactiveAllowed && !state.workspaceMode && (activeCap.value === "" || activeCap.value === "chat")
                  ? (content, claim) => handleSend(content, claim, true, "interactive") : undefined}
                showLearningModes={!state.workspaceMode && (activeCap.value === "" || activeCap.value === "chat")}
                audioMode={quiet.active ? quiet.mode : undefined}
                onLearningModeChange={quiet.exit}
                quietMode={quiet.active}
                awaitingUserReply={awaitingUserReply}
                onRemoveAttachment={removeAttachment}
                onPreviewAttachment={handlePreviewPendingAttachment}
                onRemoveHistory={handleRemoveHistory}
                onRemoveAgent={handleRemoveAgent}
                onRemoveBookReference={handleRemoveBookReference}
                onRemoveReadingReference={handleRemoveReadingReference}
                onRemoveNotebook={handleRemoveNotebook}
                onRemoveQuestion={handleRemoveQuestion}
                onDragEnter={handleDragEnter}
                onDragLeave={handleDragLeave}
                onDragOver={handleDragOver}
                onDrop={handleDrop}
                onPaste={handlePaste}
                onAddFiles={handleAddFiles}
                onSelectCapability={handleSelectCapability}
                onCancelStreaming={cancelStreamingTurn}
                prefillInputRef={prefillInputRef}
                inputPlaceholder={askHint || undefined}
                inputPlaceholderCompletion={askHint}
                inputHeader={<>
                  {documentSources.length > 1 && <DocumentSourceControls
                    sources={documentSources}
                    disabled={updatingSources || state.isStreaming}
                    hasError={sourceUpdateError}
                    onUpdate={updateSource}
                    onOpen={openDocumentSource}
                  />}
                  {readingAsk?.sessionId === state.sessionId && !state.workspaceMode
                    ? <ReadingAskChip ask={readingAsk} />
                    : livingDocument && !state.workspaceMode && state.sessionId && savedDocument && openDocumentSession !== state.sessionId
                      ? <ContinueReading key={state.sessionKey + "/" + savedDocument.material_id + "/" + savedDocument.revision}
                          saved={savedDocument} onOpen={openDocumentPeek} onDismiss={() => saveDocument(null)} />
                      : null}
                </>}
              />
              {/* Starter chips sit between the composer and the spacer, so they
                ride up with the composer on the empty screen and disappear the
                moment the conversation has a first message. Clicking one sends
                it through the normal send path: this page is already a draft
                session when it has no messages, so that both creates the
                session and starts it on the topic. */}
              {!hasMessages && !state.sessionUnavailable ? (
                <StarterSuggestions
                  workspaceId={state.workspaceId || ""}
                  onPick={(prompt) => void handleSend(prompt)}
                  disabled={state.isStreaming}
                />
              ) : null}
              <div
                aria-hidden="true"
                className="shrink-0"
                style={{
                  flexGrow: hasMessages ? 0 : 1.4,
                  transition: "flex-grow 650ms cubic-bezier(0.16, 1, 0.3, 1)",
                }}
              />
            </div>
            <NotebookRecordPicker
              open={showNotebookPicker}
              onClose={handleCloseNotebookPicker}
              onApply={handleApplyNotebookRecords}
            />
            <BookReferencePicker
              open={showBookPicker}
              initialReferences={selectedBookReferences}
              onClose={handleCloseBookPicker}
              onApply={handleApplyBookReferences}
            />
            <ReadingReferencePicker
              open={showReadingPicker}
              initialReferences={selectedReadingReferences}
              onClose={handleCloseReadingPicker}
              onApply={handleApplyReadingReferences}
            />
            <HistorySessionPicker
              open={showHistoryPicker}
              onClose={handleCloseHistoryPicker}
              onApply={handleApplyHistorySessions}
            />
            <MyAgentsPicker
              open={showAgentsPicker}
              onClose={handleCloseAgentsPicker}
              onApply={handleApplyAgentSessions}
            />
            <QuestionBankPicker
              open={showQuestionBankPicker}
              initialSelected={selectedQuestionEntries}
              onClose={handleCloseQuestionBankPicker}
              onApply={handleApplyQuestionEntries}
            />
            <MemoryPicker
              open={showMemoryPicker}
              initialFiles={selectedMemoryFiles}
              onClose={handleCloseMemoryPicker}
              onApply={handleApplyMemoryFiles}
            />
            <SaveToNotebookModal
              open={showSaveModal}
              payload={chatSavePayload}
              messages={chatSaveMessages}
              onClose={handleCloseSaveModal}
            />
            {previewDrawerPhase !== "idle" && (
              <FilePreviewDrawer
                open={previewSource !== null}
                source={previewSource}
                onClose={handleClosePreview}
                onReady={previewDrawerPhase === "loading" ? markPreviewDrawerReady : undefined}
              />
            )}
            <SessionViewerPanel
              taskDraftIds={draftTaskIds}
              onTaskDraftChange={ids => setDraftTaskSelections(value => ({ ...value, [state.sessionKey]: ids }))}
              ref={viewerPanelRef}
              open={viewerPanelOpen && previewSource === null}
              sessionId={state.sessionId}
              savedDocument={savedDocument}
              savedDocuments={state.savedDocuments}
              documentSources={documentSources}
              onSaveDocument={saveDocument}
              onDocumentTab={setOpenDocumentSession}
              visibleMessageIds={visibleMessageIds}
              activity={sessionActivity}
              streaming={state.isStreaming}
              configSection={capabilityConfigSection}
              onClose={() => setViewerOpen(false)}
              onAutoOpen={() => setViewerOpen(true)}
            />
          </div>
        </div>
      </GeogebraTabProvider>
      </ExplanationProvider>
    </QuizFollowupProvider>
    </ResourceReuseContext.Provider>
  );
}

/**
 * Bridges the SessionViewerPanel's imperative ``openQuizFollowupTab`` into
 * the QuizFollowupController so descendants (QuizViewer) can call
 * ``controller.openFollowupTab(...)`` without prop-drilling the panel ref
 * through several layers of components.
 */
function QuizFollowupBridge({
  viewerPanelRef,
}: {
  viewerPanelRef: React.MutableRefObject<SessionViewerPanelHandle | null>;
}) {
  const controller = useQuizFollowupController();
  useEffect(() => {
    controller.setOpenTabHandler((ctx) => {
      viewerPanelRef.current?.openQuizFollowupTab(ctx);
    });
    return () => controller.setOpenTabHandler(null);
  }, [controller, viewerPanelRef]);
  return null;
}

/**
 * Same shape as QuizFollowupBridge, for the GeoGebra-tab opener exposed
 * to in-message CTAs (the ``ggbscript`` markdown fence becomes a card
 * that calls ``controller.openTab(...)`` here).
 */
function GeogebraTabBridge({
  viewerPanelRef,
}: {
  viewerPanelRef: React.MutableRefObject<SessionViewerPanelHandle | null>;
}) {
  const controller = useGeogebraTabOpener();
  useEffect(() => {
    if (!controller) return;
    controller.setOpenHandler((payload) => {
      viewerPanelRef.current?.openGeogebraTab(payload);
    });
    return () => controller.setOpenHandler(null);
  }, [controller, viewerPanelRef]);
  return null;
}

/**
 * Watches the turn's messages for connected-subagent runs and mirrors each
 * (grouped by the consult's call id) into its own side-viewer tab — opening +
 * focusing the panel when a consult starts, then live-refreshing as the
 * agent's native events stream in. Keeps the chat trace compact while the full
 * run shows in the sidebar.
 */
function SubagentTabWatcher({
  messages,
  viewerPanelRef,
}: {
  messages: { events?: StreamEvent[] }[];
  viewerPanelRef: React.MutableRefObject<SessionViewerPanelHandle | null>;
}) {
  useEffect(() => {
    // Group by turn so all of one turn's consults (AVEN may ask the agent
    // several questions in a row, each its own tool call) land in one tab as a
    // single running dialogue; fall back to the call id when no turn is set.
    const groups = new Map<string, { label: string; events: StreamEvent[] }>();
    for (const msg of messages) {
      for (const ev of msg.events ?? []) {
        const meta = (ev.metadata ?? {}) as Record<string, unknown>;
        if (meta.trace_kind !== "subagent_event") continue;
        const key = String(meta.turn_id || meta.call_id || meta.trace_id || "");
        if (!key) continue;
        const existing = groups.get(key);
        const label = String(
          meta.subagent_name || existing?.label || "Subagent",
        );
        if (existing) {
          existing.label = label;
          existing.events.push(ev);
        } else {
          groups.set(key, { label, events: [ev] });
        }
      }
    }
    for (const [key, group] of groups) {
      viewerPanelRef.current?.openSubagentTab(key, group.label, group.events);
    }
  }, [messages, viewerPanelRef]);
  return null;
}

/**
 * Header action button that auto-collapses to icon-only when the chat
 * column gets squeezed (Viewer panel open, narrow viewport, etc.). The
 * The shared tooltip keeps the full hint available on pointer, keyboard and
 * touch. Optional `active` paints the button with a primary tint, used by the
 * panel-toggle buttons to surface their on/off state.
 */
// Claude-style icon-only header action: bare 16px glyph, function revealed
// by an instant tooltip; active state gets a primary tint.
function HeaderActionButton({
  onClick,
  disabled,
  active,
  icon: Icon,
  label,
  title,
}: {
  onClick: () => void;
  disabled?: boolean;
  active?: boolean;
  icon: LucideIcon;
  label: string;
  title?: string;
}) {
  return (
    <Tooltip label={title ?? label} side="bottom">
      <button
        onClick={onClick}
        disabled={disabled}
        aria-label={label}
        aria-pressed={active}
        className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg transition-[background-color,color,transform] duration-150 active:scale-90 disabled:cursor-not-allowed disabled:opacity-40 ${
          active
            ? "bg-[var(--primary)]/10 text-[var(--primary)]"
            : "text-[var(--muted-foreground)] hover:bg-[var(--muted)]/55 hover:text-[var(--foreground)] disabled:hover:bg-transparent disabled:hover:text-[var(--muted-foreground)]"
        }`}
      >
        <Icon size={16} strokeWidth={1.7} className="shrink-0" />
      </button>
    </Tooltip>
  );
}
