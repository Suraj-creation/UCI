"use client";

import TaskPanelSection from "@/components/tasks/TaskPanelSection";

import { browserStorage } from "@/shared/storage";

/**
 * SessionViewerPanel — full right-side sidebar with browser-style tabs that
 * can hold (a) attachment previews and (b) embedded web pages clicked from
 * assistant messages.
 *
 * - Tabs across the top of the panel; each closeable.
 * - File tabs use the same lazy previewer set as FilePreviewDrawer.
 * - Web tabs render an iframe of the URL. Cross-origin frames may refuse
 *   to load — we expose an "Open in browser" affordance so the user can
 *   always fall back. The user's network ultimately decides what loads.
 * - Imperative API via ref: openFileTab(att), openWebTab(url).
 */

import {
  forwardRef,
  memo,
  useCallback,
  useEffect,
  useLayoutEffect,
  useImperativeHandle,
  useMemo,
  useReducer,
  useRef,
  useState,
  type ReactNode,
} from "react";
import dynamic from "next/dynamic";
import {
  Activity,
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  ChevronRight,
  Compass,
  Download,
  ExternalLink,
  FileText,
  FileUp,
  Globe,
  GraduationCap,
  Loader2,
  Maximize2,
  Minimize2,
  MessageSquarePlus,
  NotebookPen,
  Paperclip,
  PanelBottomClose,
  Plus,
  X,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import {
  previewKindFor,
  resolveSourceUrl,
  type FilePreviewSource,
} from "@/components/chat/preview/previewerFor";
import {
  ACTIVITY_LABEL,
  ACTIVITY_ROW_HOVER,
  ACTIVITY_TILE,
  ActivityBody,
  type SessionActivity,
} from "@/components/chat/home/SessionActivityPanel";
import QuizFollowupTabBody from "@/components/quiz/QuizFollowupTabBody";
import ConsultationTabBody from "@/components/chat/home/ConsultationTabBody";
import {
  useAllFollowupThreads,
  useOptionalQuizFollowupController,
  loadFollowupThread,
  type QuizFollowupTabContext,
  type TutorAnchorState,
  type TutorNesting,
} from "@/context/QuizFollowupContext";
import type { GeogebraTabPayload } from "@/context/GeogebraTabContext";
import { apiUrl } from "@/lib/api";
import type { MessageAttachment } from "@/features/chat/ChatStateAdapter";
import type { StreamEvent } from "@/features/chat/model/protocol";
import Tooltip from "@/shared/ui/Tooltip";
import {
  getLessonCapabilities,
  listExplorations,
  type LessonCapabilities,
  type SessionExploration,
} from "@/lib/session-api";
import {
  findExplorationForSelection,
  normalizeSelectedText,
  selectionTutorKey,
  type SelectionTutorContext,
} from "@/lib/selection-tutor";
import { buildSelectionTutorConfig } from "@/lib/selection-tutor";
import { SELECTION_ACTION_REQUESTS } from "@/lib/selection-actions";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import { randomUuid } from "@/lib/random-uuid";
import type {
  ReaderActionPayload,
  ReaderGotoPayload,
} from "@/lib/reading-reader-action";
import type { DocumentSource, SavedDocument } from "@/lib/session-api";
import { getMaterial, materialFromAttachment, type MaterialDetail } from "@/lib/reading-api";
import { notify } from "@/lib/notifications";
import { normalizeReadingMaterialId, normalizeReadingMaterialRevision, type ChatDocumentContext } from "@/lib/reading-turn-state";
import type { ReadingViewportReporter } from "@/context/ReadingContext";
import {
  INITIAL_DOCUMENT_SESSION,
  documentSessionReducer,
  hasDocumentTab,
  isPanelPresentation,
  workspaceLayout,
  carryDocumentSession,
  dropCarriedDocumentSession,
  resumableDocumentSession,
  type DocumentSessionAction,
} from "@/features/chat/model/document-session";
import { usePanelDrawReceipts } from "@/lib/reading-draw-receipts";
import type { DrawReport } from "@/components/reading/PdfDocumentView";

const PdfPreview = dynamic(
  () => import("@/components/chat/preview/previewers/PdfPreview"),
);
const ImagePreview = dynamic(
  () => import("@/components/chat/preview/previewers/ImagePreview"),
);
const VideoPreview = dynamic(
  () => import("@/components/chat/preview/previewers/VideoPreview"),
);
const SvgPreview = dynamic(
  () => import("@/components/chat/preview/previewers/SvgPreview"),
);
const MarkdownPreview = dynamic(
  () => import("@/components/chat/preview/previewers/MarkdownPreview"),
);
const TextPreview = dynamic(
  () => import("@/components/chat/preview/previewers/TextPreview"),
);
const DocxPreview = dynamic(
  () => import("@/components/chat/preview/previewers/DocxPreview"),
);
const XlsxPreview = dynamic(
  () => import("@/components/chat/preview/previewers/XlsxPreview"),
);
const OfficePdfPreview = dynamic(
  () => import("@/components/chat/preview/previewers/OfficePdfPreview"),
);
const OfficeTextPreview = dynamic(
  () => import("@/components/chat/preview/previewers/OfficeTextPreview"),
);
const FallbackPreview = dynamic(
  () => import("@/components/chat/preview/previewers/FallbackPreview"),
);
const ChatMarkdownNoteTabBody = dynamic(
  () => import("@/components/chat/home/ChatMarkdownNoteTab"),
  { ssr: false },
);
// The reader (pdf.js, annotations, selection) loads only once a document opens.
const ChatDocumentStage = dynamic(
  () => import("@/components/chat/home/ChatDocumentStage"),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-[var(--muted-foreground)]" />
      </div>
    ),
  },
);
const Geogebra = dynamic(() => import("@/components/Geogebra"), {
  ssr: false,
});

/* Resizable width — the panel overlays from the right and the chat shell
   reserves space for it via the ``--viewer-width`` CSS var (see globals.css).
   Both read the same var so the squeeze and the panel edge stay locked
   together while dragging. */
const VIEWER_WIDTH_VAR = "--viewer-width";
const VIEWER_WIDTH_KEY = "dt:viewer-width";
const VIEWER_WIDTH_DEFAULT = 520;
const VIEWER_WIDTH_MIN = 400;
const VIEWER_WIDTH_MAX = 960;

/**
 * The workspace presentation's width, from the space the chat shell has (the
 * window less the app sidebar), so the chat column stays usable beside it.
 */
function workspaceViewerLayout() {
  const shell = document.querySelector<HTMLElement>(".chat-preview-shell");
  const left = shell ? shell.getBoundingClientRect().left : 0;
  const inset =
    parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--viewer-inset",
      ),
    ) || 0;
  return workspaceLayout(window.innerWidth - left, inset);
}

function clampViewerWidth(px: number): number {
  // Hard floor/ceiling, plus a soft ceiling that always leaves the chat
  // column ~30% of the viewport so the panel can't swallow the conversation.
  const ceiling =
    typeof window !== "undefined"
      ? Math.max(
          VIEWER_WIDTH_MIN,
          Math.min(VIEWER_WIDTH_MAX, window.innerWidth * 0.7),
        )
      : VIEWER_WIDTH_MAX;
  return Math.round(Math.max(VIEWER_WIDTH_MIN, Math.min(px, ceiling)));
}

function readStoredViewerWidth(): number {
  if (typeof window === "undefined") return VIEWER_WIDTH_DEFAULT;
  const raw = browserStorage.readRaw("local", VIEWER_WIDTH_KEY);
  const parsed = raw ? Number(raw) : NaN;
  return Number.isFinite(parsed)
    ? clampViewerWidth(parsed)
    : VIEWER_WIDTH_DEFAULT;
}

/* ------------------------------------------------------------------ */
/*  Tab types                                                          */
/* ------------------------------------------------------------------ */

type ViewerTab =
  | { kind: "file"; id: string; label: string; source: FilePreviewSource }
  | { kind: "web"; id: string; label: string; url: string }
  | { kind: "markdown-note"; id: string; label: string }
  | {
      kind: "quiz-followup";
      id: string;
      label: string;
      context: QuizFollowupTabContext;
    }
  | {
      kind: "selection-tutor";
      id: string;
      label: string;
      context: QuizFollowupTabContext;
    }
  | {
      kind: "geogebra";
      id: string;
      label: string;
      script: string;
    }
  | { kind: "new"; id: string; label: string }
  /** The chat document session's reader; derived, never stored in `tabs`. */
  | { kind: "document"; id: string; label: string }
  | {
      kind: "subagent";
      id: string;
      label: string;
      callId: string;
      events: StreamEvent[];
    };

export type TutorPreparation =
  | { status: "resolved_existing" | "resolved_absent"; tabId: string; context: QuizFollowupTabContext }
  | { status: "failed" | "unsupported" };

export interface SessionViewerPanelHandle {
  openFileTab(a: MessageAttachment): void;
  openWebTab(url: string): void;
  /** Opens the session-scoped inline Markdown editor tab. */
  openMarkdownNoteTab(): void;
  /** Opens (or focuses) the follow-up chat tab for a quiz question. */
  openQuizFollowupTab(context: QuizFollowupTabContext): void;
  /** Opens an independent Little Aven thread grounded in selected chat text. */
  openSelectionTutorTab(
    selection: SelectionTutorContext,
    language: string,
    /** The learner's own question (a figure's "Ask about this"), sent instead of the automatic explanation. */
    question?: string,
  ): void;
  /**
   * Finds the passage's existing Little Aven thread (or places a new tab for
   * it) without opening the panel, for the selection answer window. Resolves
   * with the tab, whose `questionKey` both views share.
   */
  prepareSelectionTutorTab(
    selection: SelectionTutorContext,
    language: string,
  ): Promise<TutorPreparation>;
  /** Opens the panel on a tab that already exists. */
  revealTab(tabId: string): void;
  /** Opens (or focuses) an interactive GeoGebra applet tab. */
  openGeogebraTab(payload: GeogebraTabPayload): void;
  /** Opens (first time) or live-updates a connected subagent's run tab. */
  openSubagentTab(callId: string, label: string, events: StreamEvent[], focus?: boolean): void;
  /** A live reader action from the agent (living document). */
  documentAction(payload: ReaderActionPayload): void;
  readDocumentContext(): ChatDocumentContext | undefined;
  /** The user expanded a peek. */
  openDocumentPeek(
    peek: ReaderGotoPayload,
    presentation: "focused" | "workspace",
  ): void;
  /**
   * The user asked to read a PDF attachment in the document view. Falls back
   * to the attachment's ordinary preview tab if it cannot become a material.
   */
  openDocumentAttachment(
    sessionId: string | null,
    attachment: MessageAttachment,
  ): void;
  openDocumentSource(source: DocumentSource): void;
  /** Opens the panel and switches to the Activity home (where the
   *  capability-config card lives). */
  focusActivityHome(): void;
}

export interface SessionViewerPanelProps {
  savedDocument?: SavedDocument | null;
  savedDocuments?: Record<string, SavedDocument>;
  documentSources?: DocumentSource[];
  onSaveDocument?: (state: SavedDocument | null) => void;
  onDocumentTab?: (sessionId: string | null) => void;
  open: boolean;
  sessionId: string | null;
  onClose: () => void;
  onAutoOpen: () => void;
  /** Aggregated session activity, shown on the Activity home view. */
  activity: SessionActivity;
  streaming?: boolean;
  /** Optional capability-config card appended below the activity sections. */
  configSection?: ReactNode;
  taskDraftIds?: string[];
  onTaskDraftChange?: (ids: string[]) => void;
  /** Ids of the messages the chat currently renders (the visible branch path). */
  visibleMessageIds?: number[];
}

/** Open selection-tutor tabs of a session, kept as a per-viewer convenience. */
const viewerTabsKey = (sessionId: string) => `dt:chat:viewer-tabs:${sessionId}`;
// How long Ask Little Aven waits for the thread lookup before opening anyway.
export const TUTOR_LOOKUP_WAIT_MS = 4000;

interface StoredTutorTab {
  sessionId: string;
  quote: string;
  sourceMessageId: number | null;
}

function readStoredTutorTabs(sessionId: string): StoredTutorTab[] {
  const raw = browserStorage.readRaw("local", viewerTabsKey(sessionId));
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed)
      ? parsed.filter((tab) => typeof tab?.sessionId === "string")
      : [];
  } catch {
    return [];
  }
}

function fileTabIdFor(a: MessageAttachment, fallback: number): string {
  return `file:${a.id ?? a.filename ?? `idx-${fallback}`}`;
}

function webTabIdFor(url: string): string {
  return `web:${url}`;
}

const markdownNoteTabId = "markdown-note";
const DOCUMENT_TAB_PREFIX = "document:";
const documentTabId = (materialId: string) => DOCUMENT_TAB_PREFIX + materialId;
const isDocumentTabId = (id: string | null) => id?.startsWith(DOCUMENT_TAB_PREFIX) ?? false;

/** One launcher tab at a time — a second "+" focuses it instead of piling
 *  up blank tabs. */
const newTabId = "new-tab";

function quizFollowupTabIdFor(questionKey: string): string {
  return `quiz-followup:${questionKey}`;
}

function selectionTutorTabIdFor(questionKey: string): string {
  return `selection-tutor:${questionKey}`;
}

function geogebraTabIdFor(payloadId: string): string {
  return `geogebra:${payloadId}`;
}

function subagentTabIdFor(callId: string): string {
  return `subagent:${callId}`;
}

function hostnameFor(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url.slice(0, 32);
  }
}

function attachmentToPreviewSource(a: MessageAttachment): FilePreviewSource {
  return {
    filename: a.filename || "",
    mimeType: a.mime_type,
    type: a.type,
    url: a.url,
    base64: a.base64,
    extractedText: a.extracted_text,
    id: a.id,
  };
}

/* ------------------------------------------------------------------ */
/*  Panel                                                              */
/* ------------------------------------------------------------------ */

function SessionViewerPanelInner(
  {
    open,
    sessionId,
    onClose,
    onAutoOpen,
    activity,
    streaming = false,
    configSection,
    taskDraftIds,
    onTaskDraftChange,
    visibleMessageIds,
    savedDocument,
    savedDocuments,
    documentSources,
    onSaveDocument,
    onDocumentTab,
  }: SessionViewerPanelProps,
  ref: React.Ref<SessionViewerPanelHandle>,
) {
  const { t, i18n } = useTranslation();
  const followup = useOptionalQuizFollowupController();
  const panelScope = JSON.stringify([sessionId, recoveryPrincipal(), activeWorkspaceId()]);
  const scopeRef = useRef(panelScope); scopeRef.current = panelScope;
  const activationRef = useRef(0);
  const fileOpenToken = useRef(0);
  const mountedRef = useRef(true);
  const pendingActivation = useRef<string | null>(null);
  const [preparation, setPreparation] = useState<{ error: boolean; message?: string; retry(): void } | null>(null);
  // The lazy ref may deliver an action before StrictMode replays effects.
  // Replay preserves that intent; actual unmount still fences its callbacks.
  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);
  const [tabs, setTabs] = useState<ViewerTab[]>([]);
  const [activeTabId, setActiveTabId] = useState<string | null>(null);
  // One document session for every presentation (living document). Owned
  // here, in the lazy chunk, so `/chat` itself carries none of it.
  const [documentSession, reduceDocument] = useReducer(
    documentSessionReducer,
    INITIAL_DOCUMENT_SESSION,
  );
  const checkpointRef = useRef(savedDocument);
  const bookmarks = useRef<{ scope: string; values: Record<string, SavedDocument> }>({ scope: panelScope, values: {} });
  useLayoutEffect(() => {
    checkpointRef.current = savedDocument;
    bookmarks.current = {
      scope: panelScope,
      values: {
        ...(bookmarks.current.scope === panelScope ? bookmarks.current.values : {}),
        ...savedDocuments,
        ...(savedDocument ? { [savedDocument.material_id]: savedDocument } : {}),
      },
    };
  }, [panelScope, savedDocument, savedDocuments]);
  const preferredSize = useRef<{ scope: string; values: Record<string, "focused" | "workspace"> }>({ scope: panelScope, values: {} });
  const userDestination = useRef<{ scope: string; id: string; locator: number; expectedRevision?: number } | null>(null);
  const currentDocument = useRef(documentSession);
  currentDocument.current = documentSession;
  const documentViewport = useRef<{
    scope: string;
    id: string;
    revision: number;
    locator?: number;
    selection?: { locator: number; text: string };
  } | null>(null);
  const reportDocumentViewport = useCallback<ReadingViewportReporter>((material, update) => {
    const id = normalizeReadingMaterialId(material.material_id);
    const revision = normalizeReadingMaterialRevision(material.revision);
    if (!id || !revision || material.material_id !== currentDocument.current.materialId ||
        panelScope !== scopeRef.current) return;

    const previous = documentViewport.current;
    const viewport: NonNullable<typeof previous> = previous?.scope === panelScope && previous.id === id && previous.revision === revision
      ? previous : { scope: panelScope, id, revision };
    const validLocator = (value: number | undefined): value is number =>
      value !== undefined && Number.isSafeInteger(value) && value > 0 && value <= material.unit_count;
    if (validLocator(update.locator)) viewport.locator = update.locator;
    if (update.selection !== undefined) {
      const text = update.selection.trim();
      viewport.selection = text && validLocator(update.selectionLocator)
        ? { locator: update.selectionLocator, text } : undefined;
    }
    documentViewport.current = viewport;
  }, [panelScope]);
  useLayoutEffect(() => {
    const viewport = documentViewport.current;
    if (viewport && (viewport.scope !== panelScope || viewport.id !== documentSession.materialId)) {
      documentViewport.current = null;
    }
  }, [documentSession.materialId, panelScope]);
  const savePosition = useCallback((material: MaterialDetail, locator: number) => {
    if (!sessionId || !material.revision || locator < 1 || locator > material.unit_count ||
        material.material_id !== currentDocument.current.materialId) return;
    const previous = bookmarks.current.values[material.material_id];
    const chosen = preferredSize.current.scope === panelScope ? preferredSize.current.values[material.material_id] : undefined;
    const sameBook = previous?.revision === material.revision;
    const priorSize = sameBook ? previous.presentation : "focused";
    const size = chosen ?? (priorSize === "workspace" ? "workspace" : "focused");
    if (sameBook && previous.locator === locator && previous.presentation === size &&
        checkpointRef.current?.material_id === material.material_id) return;
    const next = { material_id: material.material_id, revision: material.revision, locator, presentation: size } as const;
    checkpointRef.current = next;
    bookmarks.current.values[material.material_id] = next;
    onSaveDocument?.(next);
  }, [sessionId, panelScope, onSaveDocument]);
  const confirmUserOpen = useCallback((book: MaterialDetail) => {
    const chosen = userDestination.current;
    if (chosen && chosen.scope === panelScope && chosen.id === book.material_id) {
      userDestination.current = null;
      if (chosen.expectedRevision === undefined || chosen.expectedRevision === book.revision) {
        savePosition(book, chosen.locator);
      }
    }
  }, [panelScope, savePosition]);
  const checkpointHost = useRef({ panelScope, onSaveDocument });
  checkpointHost.current = { panelScope, onSaveDocument };
  const dispatchDocument = useCallback((action: DocumentSessionAction) => {
    const { panelScope, onSaveDocument } = checkpointHost.current;
    const current = currentDocument.current;
    const id = action.type === "open" || action.type === "history_source" || action.type === "select_source"
      ? action.materialId : current.materialId;
    const previous = id ? bookmarks.current.values[id] : undefined;
    if (preferredSize.current.scope !== panelScope) preferredSize.current = { scope: panelScope, values: {} };
    if (action.type === "reset") {
      fileOpenToken.current++;
      documentViewport.current = null;
      userDestination.current = null;
    }
    if (action.type === "present" && action.presentation === "closed") {
      fileOpenToken.current++;
      documentViewport.current = null;
      userDestination.current = null;
      const replacement = Object.keys(current.opened).filter(book => book !== current.materialId).at(-1);
      if (replacement) {
        const fallback = bookmarks.current.values[replacement];
        action = { ...action, fallback };
        if (fallback) userDestination.current = {
          scope: panelScope, id: replacement, locator: fallback.locator, expectedRevision: fallback.revision,
        };
      }
      if (!replacement || checkpointRef.current?.material_id === current.materialId) {
        checkpointRef.current = null;
        onSaveDocument?.(null);
      }
    } else if (action.type === "history_source") {
      userDestination.current = {
        scope: panelScope, id: action.materialId, locator: action.locator, expectedRevision: action.revision,
      };
      action = { ...action, presentation: previous?.presentation === "workspace" ? "workspace" : "focused" };
    } else if (action.type === "select_source") {
      userDestination.current = previous ? {
        scope: panelScope, id: action.materialId, locator: previous.locator, expectedRevision: previous.revision,
      } : null;
    } else if ((action.type === "present" || action.type === "open") && isPanelPresentation(action.presentation)) {
      if (action.type === "open") {
        userDestination.current = action.target ? {
          scope: panelScope, id: action.materialId, locator: action.target.locator,
          expectedRevision: action.target.expectedRevision,
        } : null;
      }
      if (id) preferredSize.current.values[id] = action.presentation;
      if ((action.type !== "open" || action.target?.expectedRevision === undefined) &&
          previous && previous.material_id === id && previous.presentation !== action.presentation) {
        const next = { ...previous, presentation: action.presentation };
        checkpointRef.current = next;
        bookmarks.current.values[previous.material_id] = next;
        onSaveDocument?.(next);
      }
    }
    reduceDocument(action);
  }, []);
  const identityScope = JSON.stringify([recoveryPrincipal(), activeWorkspaceId()]);
  const [trackedIdentity, setTrackedIdentity] = useState(identityScope);
  if (trackedIdentity !== identityScope) {
    setTrackedIdentity(identityScope); setTabs([]); setActiveTabId(null); setPreparation(null);
    dispatchDocument({ type: "reset" });
  }
  const tabsRef = useRef(tabs);
  useEffect(() => {
    tabsRef.current = tabs;
  }, [tabs]);
  const leaveTutor = useCallback(() => {
    activationRef.current++; pendingActivation.current = null; setPreparation(null);
    followup?.getTutorExplanationObserver?.()?.navigate(null);
  }, [followup]);

  // Drag-to-resize width. The width is NOT React state — the panel reads it
  // from the ``--viewer-width`` CSS var (so does the chat shell's squeeze),
  // and the drag writes that var directly. This keeps the inline style a
  // constant string (no SSR/client hydration mismatch) and means a drag
  // re-styles one DOM node per frame instead of re-rendering the whole panel
  // every pointer move — the difference between janky and buttery.
  const widthRef = useRef(VIEWER_WIDTH_DEFAULT);
  useEffect(() => {
    // Restore the persisted width after mount (kept out of the initial render
    // so server and client agree on the fallback width).
    widthRef.current = readStoredViewerWidth();
    document.documentElement.style.setProperty(
      VIEWER_WIDTH_VAR,
      `${widthRef.current}px`,
    );
  }, []);

  const startResize = useCallback((e: React.PointerEvent) => {
    e.preventDefault();
    document.documentElement.dataset.viewerResizing = "true";
    document.body.style.userSelect = "none";
    document.body.style.cursor = "col-resize";

    // The panel's right edge sits ``--viewer-inset`` in from the window edge.
    const inset =
      parseFloat(
        getComputedStyle(document.documentElement).getPropertyValue(
          "--viewer-inset",
        ),
      ) || 0;
    let rafId = 0;
    let pendingX = e.clientX;
    const apply = () => {
      rafId = 0;
      const w = clampViewerWidth(window.innerWidth - inset - pendingX);
      widthRef.current = w;
      document.documentElement.style.setProperty(VIEWER_WIDTH_VAR, `${w}px`);
    };
    const onMove = (ev: PointerEvent) => {
      // Coalesce to one var write per frame — pointermove can fire faster
      // than the display refreshes.
      pendingX = ev.clientX;
      if (!rafId) rafId = requestAnimationFrame(apply);
    };
    const onUp = () => {
      if (rafId) cancelAnimationFrame(rafId);
      delete document.documentElement.dataset.viewerResizing;
      document.body.style.userSelect = "";
      document.body.style.cursor = "";
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      browserStorage.writeRaw(
        "local",
        VIEWER_WIDTH_KEY,
        String(widthRef.current),
      );
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  }, []);

  // Wipe tabs whenever the session changes — preview/web state belongs to
  // the conversation that triggered it.
  const [trackedSessionId, setTrackedSessionId] = useState<string | null>(
    sessionId,
  );
  if (trackedSessionId !== sessionId) {
    setTrackedSessionId(sessionId);
    // A draft (null) getting its first persisted id is the same conversation:
    // keep tabs opened while the first reply settled instead of wiping them.
    if (trackedSessionId !== null) {
      setTabs([]);
      setActiveTabId(null);
      dispatchDocument({ type: "reset" });
    }
  }

  const openFileTab = useCallback(
    (a: MessageAttachment) => {
      leaveTutor();
      setTabs((prev) => {
        const id = fileTabIdFor(a, prev.length);
        const existingIdx = prev.findIndex((tab) => tab.id === id);
        if (existingIdx >= 0) {
          setActiveTabId(id);
          return prev;
        }
        const label = a.filename || "Attachment";
        const next: ViewerTab = {
          kind: "file",
          id,
          label,
          source: attachmentToPreviewSource(a),
        };
        setActiveTabId(id);
        return [...prev, next];
      });
      onAutoOpen();
    },
    [leaveTutor, onAutoOpen],
  );

  const openWebTab = useCallback(
    (url: string) => {
      leaveTutor();
      setTabs((prev) => {
        const id = webTabIdFor(url);
        const existingIdx = prev.findIndex((tab) => tab.id === id);
        if (existingIdx >= 0) {
          setActiveTabId(id);
          return prev;
        }
        const next: ViewerTab = {
          kind: "web",
          id,
          label: hostnameFor(url),
          url,
        };
        setActiveTabId(id);
        return [...prev, next];
      });
      onAutoOpen();
    },
    [leaveTutor, onAutoOpen],
  );

  const openNewTab = useCallback(() => {
    leaveTutor();
    setTabs((prev) =>
      prev.some((tab) => tab.id === newTabId)
        ? prev
        : [...prev, { kind: "new", id: newTabId, label: t("New tab") }],
    );
    setActiveTabId(newTabId);
  }, [leaveTutor, t]);

  /** The launcher tab becomes whatever it opens, browser-style: drop it,
   *  then open (or focus) the target, which lands where it stood. */
  const openFromNewTab = useCallback((openTarget: () => void) => {
    setTabs((prev) => prev.filter((tab) => tab.id !== newTabId));
    openTarget();
  }, []);

  const openMarkdownNoteTab = useCallback(() => {
    leaveTutor();
    setTabs((prev) => {
      const existingIdx = prev.findIndex((tab) => tab.id === markdownNoteTabId);
      if (existingIdx >= 0) {
        setActiveTabId(markdownNoteTabId);
        return prev;
      }
      const next: ViewerTab = {
        kind: "markdown-note",
        id: markdownNoteTabId,
        label: t("Markdown note"),
      };
      setActiveTabId(markdownNoteTabId);
      return [...prev, next];
    });
    onAutoOpen();
  }, [leaveTutor, onAutoOpen, t]);

  const openQuizFollowupTab = useCallback(
    (context: QuizFollowupTabContext) => {
      leaveTutor();
      setTabs((prev) => {
        const id = quizFollowupTabIdFor(context.questionKey);
        const existingIdx = prev.findIndex((tab) => tab.id === id);
        // When the tab already exists, refresh its pinned context (answer
        // text, judgment, etc.) since the learner may have updated it
        // since the tab was first opened.
        if (existingIdx >= 0) {
          const refreshed: ViewerTab = {
            kind: "quiz-followup",
            id,
            label: context.tabLabel,
            context,
          };
          const next = [...prev];
          next[existingIdx] = refreshed;
          setActiveTabId(id);
          return next;
        }
        const next: ViewerTab = {
          kind: "quiz-followup",
          id,
          label: context.tabLabel,
          context,
        };
        setActiveTabId(id);
        return [...prev, next];
      });
      onAutoOpen();
    },
    [leaveTutor, onAutoOpen],
  );

  // Threads already created for this session, found again by anchor so a
  // selection reopens its child instead of creating a duplicate.
  const threads = useAllFollowupThreads();
  const threadsRef = useRef(threads);
  useEffect(() => {
    threadsRef.current = threads;
  }, [threads]);
  const [explorations, setExplorations] = useState<SessionExploration[]>([]);
  const [lessonCaps, setLessonCaps] = useState<LessonCapabilities | null>(null);
  const lessonCapsRef = useRef<LessonCapabilities | null>(null);
  const explorationsCacheRef = useRef<{
    sessionId: string;
    data: Promise<{ caps: LessonCapabilities; rows: SessionExploration[]; failed?: boolean }>;
  } | null>(null);
  const cacheScopeRef = useRef(panelScope);
  if (cacheScopeRef.current !== panelScope) {
    cacheScopeRef.current = panelScope;
    lessonCapsRef.current = null;
    explorationsCacheRef.current = null;
    pendingActivation.current = null;
  }
  const loadExplorations = useCallback(
    (force = false) => {
      const cached = explorationsCacheRef.current;
      if (!force && cached && cached.sessionId === sessionId) return cached.data;
      const entry: NonNullable<typeof explorationsCacheRef.current> = {
        sessionId: sessionId ?? "",
      data: Promise.resolve().then(async () => {
          const caps = await getLessonCapabilities();
          if (scopeRef.current === panelScope) lessonCapsRef.current = caps;
          let rows: SessionExploration[] = [];
          let failed = false;
          if (caps.explorations && sessionId) {
            try {
              rows = await listExplorations(sessionId);
            } catch {
              failed = true;
              // Do not cache a failure: the next open asks again.
              if (explorationsCacheRef.current === entry) {
                explorationsCacheRef.current = null;
              }
            }
          }
          if (explorationsCacheRef.current === entry) {
            setLessonCaps(caps);
            setExplorations(rows);
          }
          return { caps, rows, failed };
        }),
      };
      explorationsCacheRef.current = entry;
      return entry.data;
    },
    [sessionId, panelScope],
  );

  const buildSelectionTutorTab = useCallback(
    (
      selection: SelectionTutorContext,
      language: string,
      followupSessionId: string | null,
      grounded: boolean,
      nesting?: TutorNesting,
    ): ViewerTab => {
      const selectedText = normalizeSelectedText(selection.selectedText);
      // A nested selection is a child of the tutor thread, not of the lesson.
      const questionKey = selectionTutorKey(
        selectedText,
        selection.parentSessionId ?? sessionId,
        selection.sourceMessageId,
        selection.unitId,
      );
      return {
        kind: "selection-tutor",
        id: selectionTutorTabIdFor(questionKey),
        label: t("Little Aven"),
        context: {
          questionKey,
          question: {
            question_id: questionKey,
            question: selectedText,
            question_type: "concept",
            correct_answer: "",
            explanation: "",
          },
          userAnswer: "",
          isCorrect: null,
          answerImages: [],
          aiJudgment: "",
          parentQuizSessionId: null,
          notebookEntryId: null,
          followupSessionId,
          language,
          tabLabel: t("Little Aven"),
          tutorNesting: nesting ?? {
            depth: 1,
            crumbs: [],
            parentTabId: null,
            root: {
              messageId: selection.sourceMessageId,
              unitId: selection.unitId ?? null,
            },
          },
          tutorSelection: {
            selectedText,
            parentSessionId: selection.parentSessionId ?? sessionId,
            sourceMessageId: selection.sourceMessageId,
            sourceMessageText: selection.sourceMessageText,
            sourceMessageRole: selection.sourceMessageRole,
            // PocketBase cannot check units against the source: never send them.
            ...(grounded
              ? {
                  unitContract: selection.unitContract,
                  unitId: selection.unitId,
                  unitHash: selection.unitHash,
                }
              : {}),
          },
        },
      };
    },
    [sessionId, t],
  );

  // `parent` is set when the selection was made inside an open tutor tab: the
  // new tab then continues that tab's chain one level deeper.
  const openTutorTab = useCallback(
    (
      selection: SelectionTutorContext,
      language: string,
      parent?: { tabId: string; context: QuizFollowupTabContext },
      // A figure's "Ask about this": sent instead of the automatic explanation, as a follow-up
      // even when the thread already has answers. Kept in every retry, so a failure loses no draft.
      question?: string,
    ): void => {
      if (!normalizeSelectedText(selection.selectedText)) return;
      const key = selectionTutorKey(normalizeSelectedText(selection.selectedText), selection.parentSessionId ?? sessionId, selection.sourceMessageId, selection.unitId);
      const pending = question ? `${key}
${question}` : key;
      if (pendingActivation.current === pending) return;
      pendingActivation.current = pending;
      const sequence = ++activationRef.current;
      const scope = panelScope;
      const observer = followup?.getTutorExplanationObserver?.()?.begin(selection);
      const current = () => mountedRef.current && activationRef.current === sequence && scopeRef.current === scope && (!observer || observer.current());
      setPreparation({ error: false, retry: () => openTutorTab(selection, language, parent, question) });
      onAutoOpen();
      const lookup = loadExplorations().then(async ({ caps, rows, failed }) => {
        if (failed && caps.explainer === true) throw new Error("Exploration lookup failed");
        // The list holds only direct children, so a nested selection asks
        // for the children of its own (tutor) parent session.
        let candidates = rows;
        if (parent && selection.parentSessionId && selection.parentSessionId !== sessionId) {
          try { candidates = await listExplorations(selection.parentSessionId); }
          catch (error) { if (caps.explainer === true) throw error; candidates = []; }
        }
        const existing = findExplorationForSelection(candidates, {
          selectedText: selection.selectedText,
          sourceMessageId: selection.sourceMessageId,
          unitId: selection.unitId,
        });
        return { caps, existing };
      });
      const place = (grounded: boolean, existing: SessionExploration | undefined) => {
        if (!current()) return null;
        const parentNesting = parent?.context.tutorNesting;
        const tab = buildSelectionTutorTab(
          existing ? { ...selection, unitContract: existing.anchor.unit_contract,
            unitId: existing.anchor.unit_id, unitHash: existing.anchor.unit_hash } : selection,
          language,
          existing?.session_id ?? null,
          grounded,
          parent && parentNesting
            ? {
                depth: existing?.anchor.depth ?? parentNesting.depth + 1,
                crumbs: [...parentNesting.crumbs, parent.context.question.question],
                parentTabId: parent.tabId,
                root: parentNesting.root,
              }
            : undefined,
        );
        setTabs((prev) => {
          const existingIdx = prev.findIndex((item) => item.id === tab.id);
          setActiveTabId(tab.id);
          if (existingIdx < 0) return [...prev, tab];
          const next = [...prev];
          next[existingIdx] = tab;
          return next;
        });
        onAutoOpen();
        return tab;
      };
      // A slow or stalled thread lookup must not swallow the click: after a
      // bounded wait the tab opens as a new thread, without unit fields (they
      // need the server's grounding capability, which is not known yet).
      let fallbackTabId: string | null = null;
      const timer = setTimeout(() => {
        // Only the explicitly disabled legacy manual path may speculate, and never with a
        // figure question: it is sent once the lookup says where (below), so it is never lost.
        if (!question && lessonCapsRef.current && lessonCapsRef.current.explainer !== true) fallbackTabId = place(false, undefined)?.id ?? null;
      }, TUTOR_LOOKUP_WAIT_MS);
      void lookup.then(async ({ caps, existing }) => {
        clearTimeout(timer);
        if (!current()) return;
        pendingActivation.current = null;
        setPreparation(null);
        if (caps.explainer === true) {
          const tab = place(caps.grounded_exploration_anchors, existing);
          if (!tab || tab.kind !== "selection-tutor") return;
          if (!followup || !caps.reader || !caps.explorations || !caps.grounded_exploration_anchors
            || !question && !caps.selection_actions?.includes("explain") || selection.sourceMessageRole !== "assistant"
            || !selection.sourceMessageId || !parent && visibleMessageIds && !visibleMessageIds.includes(selection.sourceMessageId)
            || existing && existing.anchor_state !== "source_present") {
            observer?.failed();
            // A figure question was typed already, so "ask in text" would be wrong advice: say the thread did not open.
            setPreparation({ error: true, message: question ? undefined : t("Automatic explanation is unavailable for this passage. You can ask Little Aven in text."),
              retry: () => openTutorTab(selection, language, parent, question) });
            return;
          }
          if (existing) await loadFollowupThread(followup, tab.context.questionKey, existing.session_id, current);
          if (!current()) return;
          observer?.ready(tab.context);
          const thread = followup.getThread(tab.context.questionKey);
          if (question && thread.isStreaming) {
            observer?.failed();
            setPreparation({ error: true, message: t("Little Aven is still answering about this passage. Wait for that answer, then try again."),
              retry: () => openTutorTab(selection, language, parent, question) });
            return;
          }
          // Reopen/repeated activation uses the existing answer or pending work.
          if (!question && (thread.isStreaming || thread.messages.some(message => message.role === "assistant" && message.content.trim()))) return;
          const fresh = await getLessonCapabilities({ fresh: true });
          if (!current()) return;
          if (!fresh.explainer || !fresh.reader || !fresh.explorations || !fresh.grounded_exploration_anchors
            || !question && !fresh.selection_actions?.includes("explain")) throw new Error("Automatic expansion unavailable");
          if (!followup.sendMessage({ questionKey: tab.context.questionKey, sessionId: existing?.session_id,
            clientSubmissionId: randomUuid(),
            content: question ?? t(SELECTION_ACTION_REQUESTS.explain), attachments: [], language,
            config: buildSelectionTutorConfig(tab.context.tutorSelection!, question ? undefined : "explain") })) throw new Error("Expansion refused");
          return;
        }
        if (fallbackTabId === null) {
          const tab = place(caps.grounded_exploration_anchors, existing);
          if (!question) return;
          // Without the explainer the tab is the manual path; a figure question is still sent from it,
          // and a question that cannot be sent shows an error with Retry instead of vanishing.
          if (!followup || tab?.kind !== "selection-tutor") throw new Error("Question thread unavailable");
          if (existing) await loadFollowupThread(followup, tab.context.questionKey, existing.session_id, current);
          if (!current()) return;
          if (followup.getThread(tab.context.questionKey).isStreaming) {
            setPreparation({ error: true, message: t("Little Aven is still answering about this passage. Wait for that answer, then try again."),
              retry: () => openTutorTab(selection, language, parent, question) });
            return;
          }
          if (!followup.sendMessage({ questionKey: tab.context.questionKey, sessionId: existing?.session_id,
            clientSubmissionId: randomUuid(), content: question, attachments: [], language,
            config: buildSelectionTutorConfig(tab.context.tutorSelection!) })) throw new Error("Question refused");
          return;
        }
        // Already opened as a new thread: adopt the existing one only while
        // nothing has been sent from that tab, so no duplicate is created.
        const adoptInto = fallbackTabId;
        if (!existing) return;
        setTabs((prev) =>
          prev.map((item) =>
            item.id === adoptInto &&
            item.kind === "selection-tutor" &&
            !item.context.followupSessionId &&
            !threadsRef.current[item.context.questionKey]?.sessionId &&
            !threadsRef.current[item.context.questionKey]?.messages.length
              ? { ...item, context: { ...item.context, followupSessionId: existing.session_id } }
              : item,
          ),
        );
      }).catch(() => {
        clearTimeout(timer);
        if (!current()) return;
        pendingActivation.current = null;
        observer?.failed();
        setPreparation({ error: true, retry: () => openTutorTab(selection, language, parent, question) });
      });
    },
    [buildSelectionTutorTab, followup, loadExplorations, onAutoOpen, panelScope, sessionId, t, visibleMessageIds],
  );
  // Unlike openTutorTab this waits for the thread lookup (no fallback timer):
  // an action is sent at once, so adopting the old thread later is not
  // possible, and a guess here would create a duplicate thread.
  const prepareSelectionTutorTab = useCallback(
    async (selection: SelectionTutorContext, language: string): Promise<TutorPreparation> => {
      const scope = panelScope;
      try {
      const { caps, rows, failed } = await loadExplorations();
      if (scopeRef.current !== scope || failed) return { status: "failed" };
      if (!caps.explorations || !caps.grounded_exploration_anchors) return { status: "unsupported" };
      const candidates = selection.parentSessionId && selection.parentSessionId !== sessionId
        ? await listExplorations(selection.parentSessionId) : rows;
      if (scopeRef.current !== scope) return { status: "failed" };
      const existing = findExplorationForSelection(candidates, {
        selectedText: selection.selectedText,
        sourceMessageId: selection.sourceMessageId,
        unitId: selection.unitId,
      });
      const built = buildSelectionTutorTab(
        existing ? { ...selection, unitContract: existing.anchor.unit_contract,
          unitId: existing.anchor.unit_id, unitHash: existing.anchor.unit_hash } : selection,
        language,
        existing?.session_id ?? null,
        caps.grounded_exploration_anchors,
      );
      // An open tab for the passage keeps its own context (it may already
      // know its child session); otherwise the new tab joins quietly.
      const open = tabsRef.current.find((item) => item.id === built.id);
      const tab = open ?? built;
      if (tab.kind !== "selection-tutor") throw new Error("Not a Little Aven tab");
      if (!open) setTabs((prev) => (prev.some((item) => item.id === tab.id) ? prev : [...prev, tab]));
      return { status: existing ? "resolved_existing" : "resolved_absent", tabId: tab.id, context: tab.context };
      } catch { return { status: "failed" }; }
    },
    [buildSelectionTutorTab, loadExplorations, panelScope, sessionId],
  );
  const revealTab = useCallback(
    (tabId: string) => {
      setActiveTabId(tabId);
      onAutoOpen();
    },
    [onAutoOpen],
  );
  const openSelectionTutorTab = useCallback(
    (selection: SelectionTutorContext, language: string, question?: string) =>
      openTutorTab(selection, language, undefined, question),
    [openTutorTab],
  );

  // Restore the tutor tabs that were open for this session, but only those
  // whose child thread the server still lists. Tabs are still wiped on a
  // session change above; this refills them for the session now showing.
  const restoredForRef = useRef<string | null>(null);
  useEffect(() => {
    if (!sessionId) return;
    let cancelled = false;
    void loadExplorations().then(({ caps, rows }) => {
      if (cancelled) return;
      restoredForRef.current = sessionId;
      const restored = readStoredTutorTabs(sessionId).flatMap((stored) => {
        const row = rows.find((item) => item.session_id === stored.sessionId);
        if (!row) return [];
        return [
          buildSelectionTutorTab(
            {
              selectedText: row.anchor.quote,
              parentSessionId: sessionId,
              sourceMessageId: row.anchor.source_message_id,
              // The server re-reads the authoritative source message per turn.
              sourceMessageText: "",
              sourceMessageRole: "assistant",
              unitContract: row.anchor.unit_contract,
              unitId: row.anchor.unit_id,
              unitHash: row.anchor.unit_hash,
            },
            i18n.language,
            row.session_id,
            caps.grounded_exploration_anchors,
          ),
        ];
      });
      if (restored.length === 0) return;
      setTabs((prev) => [
        ...prev,
        ...restored.filter((tab) => !prev.some((item) => item.id === tab.id)),
      ]);
    }).catch(() => { /* Restore is passive; an explicit activation exposes retry. */ });
    return () => {
      cancelled = true;
    };
  }, [sessionId, loadExplorations, buildSelectionTutorTab, i18n.language]);

  // Persist the open tutor tabs (child thread id + quote + source message).
  const storedTutorTabsJson = useMemo(
    () =>
      JSON.stringify(
        tabs.flatMap((tab): StoredTutorTab[] => {
          // Nested tabs are not restored: the list holds direct children only.
          if (tab.kind !== "selection-tutor" || tab.context.tutorNesting?.parentTabId) {
            return [];
          }
          const { context } = tab;
          const child =
            context.followupSessionId ?? threads[context.questionKey]?.sessionId;
          return child && context.tutorSelection
            ? [
                {
                  sessionId: child,
                  quote: context.question.question,
                  sourceMessageId: context.tutorSelection.sourceMessageId,
                },
              ]
            : [];
        }),
      ),
    [tabs, threads],
  );
  const explorationsEnabled = lessonCaps?.explorations === true;
  useEffect(() => {
    if (!sessionId || !explorationsEnabled) return;
    if (restoredForRef.current !== sessionId) return;
    browserStorage.writeRaw("local", viewerTabsKey(sessionId), storedTutorTabsJson);
  }, [sessionId, explorationsEnabled, storedTutorTabsJson]);

  // A tutor thread's first message creates its child session: refresh the list
  // so the new thread is found again (and survives a reload).
  useEffect(() => {
    if (!explorationsEnabled) return;
    const stored = JSON.parse(storedTutorTabsJson) as StoredTutorTab[];
    if (stored.length === 0) return;
    void loadExplorations().then(({ rows }) => {
      if (stored.some((tab) => !rows.some((row) => row.session_id === tab.sessionId))) {
        void loadExplorations(true).catch(() => undefined);
      }
    }).catch(() => undefined);
  }, [explorationsEnabled, storedTutorTabsJson, loadExplorations]);

  const openGeogebraTab = useCallback(
    (payload: GeogebraTabPayload) => {
      setTabs((prev) => {
        const id = geogebraTabIdFor(payload.id);
        const existingIdx = prev.findIndex((tab) => tab.id === id);
        if (existingIdx >= 0) {
          // Refresh the script in case the assistant produced an updated
          // version under the same payload id (e.g. a refined figure).
          const refreshed: ViewerTab = {
            kind: "geogebra",
            id,
            label: payload.title || "GeoGebra",
            script: payload.script,
          };
          const next = [...prev];
          next[existingIdx] = refreshed;
          setActiveTabId(id);
          return next;
        }
        const next: ViewerTab = {
          kind: "geogebra",
          id,
          label: payload.title || "GeoGebra",
          script: payload.script,
        };
        setActiveTabId(id);
        return [...prev, next];
      });
      onAutoOpen();
    },
    [onAutoOpen],
  );

  // A connected subagent's run streams into its own tab. The first call (when
  // the consult starts) reveals + focuses the tab; later calls only refresh its
  // events, so live streaming never yanks the user off whatever they're viewing.
  const subagentSeenRef = useRef<Set<string>>(new Set());
  const openSubagentTab = useCallback(
    (callId: string, label: string, events: StreamEvent[], focus = false) => {
      const id = subagentTabIdFor(callId);
      const isNew = !subagentSeenRef.current.has(callId);
      subagentSeenRef.current.add(callId);
      setTabs((prev) => {
        const existingIdx = prev.findIndex((tab) => tab.id === id);
        const tab: ViewerTab = { kind: "subagent", id, label, callId, events };
        if (existingIdx >= 0) {
          const next = [...prev];
          next[existingIdx] = tab;
          return next;
        }
        return [...prev, tab];
      });
      if (isNew || focus) {
        setActiveTabId(id);
        onAutoOpen();
      }
    },
    [onAutoOpen],
  );

  // -- document session (living document) ----------------------------------

  const documentAction = useCallback((payload: ReaderActionPayload) => {
    dispatchDocument({ type: "agent", payload });
  }, [dispatchDocument]);
  const openDocumentPeek = useCallback(
    (peek: ReaderGotoPayload, presentation: "focused" | "workspace") => {
      fileOpenToken.current++;
      dispatchDocument({
        type: "open",
        materialId: peek.material_id,
        material: peek.material,
        presentation,
        anchor: peek.anchor,
        target: {
          locator: peek.locator,
          ...(peek.expectedRevision !== undefined ? { expectedRevision: peek.expectedRevision } : {}),
          ...(peek.verified !== false && peek.quote ? { quote: peek.quote } : {}),
          ...(peek.verified !== undefined ? { verified: peek.verified } : {}),
          emphasis: peek.emphasis ?? "highlight",
          ...(peek.zoom ? { zoom: peek.zoom } : {}),
        },
      });
    },
    [dispatchDocument],
  );
  const openLoadedDocument = useCallback((detail: MaterialDetail) => {
    const id = detail.material_id;
    const previous = bookmarks.current.values[id];
    const position = previous?.revision === detail.revision ? previous : undefined;
    dispatchDocument({
      type: "open",
      materialId: id,
      material: { title: detail.title, filename: detail.filename, kind: detail.render_mode, unit_count: detail.unit_count },
      presentation: position?.presentation === "workspace" ? "workspace" : "focused",
      target: {
        locator: position?.locator ?? 1,
        expectedRevision: detail.revision,
        verified: false,
        emphasis: "highlight",
      },
    });
  }, [dispatchDocument]);
  const openDocumentSource = useCallback((source: DocumentSource) => {
    const token = ++fileOpenToken.current;
    const scope = scopeRef.current;
    const current = () => mountedRef.current && scopeRef.current === scope && fileOpenToken.current === token;
    const loading = source.revision === null && sessionId && source.attachment_id
      ? materialFromAttachment(sessionId, source.attachment_id)
      : getMaterial(source.material_id);
    void loading.then(detail => {
      if (!current()) return;
      if (detail.material_id === source.material_id) openLoadedDocument(detail);
      else notify(t("This document has changed."));
    }, () => {
      if (current()) notify(t("Could not open document. Try again."));
    });
  }, [sessionId, openLoadedDocument, t]);
  const openDocumentAttachment = useCallback(
    (attachmentSessionId: string | null, attachment: MessageAttachment) => {
      // Older messages may carry only the stored URL:
      // /files/attachments/{session}/{attachment_id}/{filename}.
      let attachmentId = attachment.id;
      try {
        attachmentId ||= decodeURIComponent(
          /\/files\/attachments\/[^/?#]+\/([^/?#]+)\//.exec(attachment.url ?? "")?.[1] ?? "",
        );
      } catch {
        openFileTab(attachment);
        return;
      }
      if (!attachmentSessionId || !attachmentId) {
        openFileTab(attachment);
        return;
      }
      const token = ++fileOpenToken.current;
      const scope = scopeRef.current;
      const current = () => mountedRef.current && scopeRef.current === scope && fileOpenToken.current === token;
      void materialFromAttachment(attachmentSessionId, attachmentId).then(
        detail => { if (current()) openLoadedDocument(detail); },
        // Endpoint unavailable or ingest refused: the preview still works.
        () => { if (current()) openFileTab(attachment); },
      );
    },
    [openFileTab, openLoadedDocument],
  );

  // Coming forward is a transition, not a state: a later agent goto that only
  // updates the open document must not drag the user back to its tab.
  const revealSeen = useRef(0);
  useEffect(() => {
    const id = documentSession.materialId;
    if (documentSession.reveal === revealSeen.current) return;
    revealSeen.current = documentSession.reveal;
    if (!id) return;
    leaveTutor();
    setActiveTabId(documentTabId(id));
    onAutoOpen();
  }, [documentSession.materialId, documentSession.reveal, leaveTutor, onAutoOpen]);
  const visibleDocumentId = hasDocumentTab(documentSession) ? documentSession.materialId : null;
  useLayoutEffect(() => {
    if (visibleDocumentId) {
      const id = documentTabId(visibleDocumentId);
      setActiveTabId(current => isDocumentTabId(current) ? id : current);
    }
  }, [visibleDocumentId]);
  // Across the first-session remount (see `carryDocumentSession`). Resumed
  // once per panel, before anything acts on the session: in a layout effect
  // declared ahead of the imperative handle (the lazy wrapper replays its
  // queued calls as that handle attaches), and again in the passive effect in
  // case the unmounted panel carried it only then. Not revealed again: it was
  // brought forward before the remount (`resume_carried` zeroes `reveal`).
  const carryRef = useRef({ scope: panelScope, session: documentSession, shown: false });
  useEffect(() => {
    carryRef.current = { scope: panelScope, session: documentSession, shown: isDocumentTabId(activeTabId) };
  }, [panelScope, documentSession, activeTabId]);
  const resumeTried = useRef(false);
  const resumeCarried = useCallback(() => {
    const carried = resumeTried.current ? undefined : resumableDocumentSession(scopeRef.current);
    if (!carried) return;
    resumeTried.current = true;
    dropCarriedDocumentSession();
    dispatchDocument({ type: "resume_carried", session: carried.session });
    if (carried.shown && carried.session.materialId) setActiveTabId(documentTabId(carried.session.materialId));
  }, [dispatchDocument]);
  useLayoutEffect(resumeCarried, [resumeCarried]);
  useEffect(() => {
    resumeCarried();
    resumeTried.current = true;
    dropCarriedDocumentSession();
    return () => carryDocumentSession(carryRef.current);
  }, [resumeCarried]);

  // Minimised: the panel steps aside but keeps the reader mounted. Closed:
  // the tab goes; the panel closes too if the document was what it showed.
  const presentation = documentSession.presentation;
  const presentationRef = useRef(presentation);
  useEffect(() => {
    presentationRef.current = presentation;
  }, [presentation]);
  const activeTabIdRef = useRef(activeTabId);
  useEffect(() => {
    activeTabIdRef.current = activeTabId;
  }, [activeTabId]);
  const previousPresentation = useRef(presentation);
  useEffect(() => {
    const previous = previousPresentation.current;
    previousPresentation.current = presentation;
    if (previous === presentation) return;
    const showing = isDocumentTabId(activeTabIdRef.current);
    if (presentation === "minimized" && showing) onClose();
    if ((presentation === "closed" || presentation === "peek") && showing) {
      setActiveTabId(null);
      if (previous === "focused" || previous === "workspace") onClose();
    }
  }, [presentation, onClose]);

  // Reopening the panel on a minimised document brings it back to focused.
  // Both are user acts: the agent's own `reveal` is never bumped while the
  // user has put the document away (`userHidden`), so it cannot get here.
  const wasOpen = useRef(open);
  useEffect(() => {
    const reopened = open && !wasOpen.current;
    const closedFromOutside = !open && wasOpen.current;
    wasOpen.current = open;
    // Closed by the chat header's panel button (not through `closePanel`):
    // the user put the document away, as with minimise. A minimise or close
    // already applied reads as minimised/closed here (the ref updates first).
    if (closedFromOutside && isPanelPresentation(presentationRef.current)) {
      dispatchDocument({ type: "present", presentation: "minimized" });
      return;
    }
    if (
      reopened &&
      presentationRef.current === "minimized" &&
      isDocumentTabId(activeTabIdRef.current)
    ) {
      dispatchDocument({ type: "present", presentation: "focused" });
    }
  }, [dispatchDocument, open]);

  // Workspace is the same tab at a wide width. The width is written to the
  // shared CSS var (so the chat column squeezes with it) but never persisted:
  // leaving workspace restores the user's own width.
  useEffect(() => {
    if (presentation !== "workspace") return;
    const root = document.documentElement;
    const apply = () => {
      const layout = workspaceViewerLayout();
      root.style.setProperty(VIEWER_WIDTH_VAR, `${layout.width}px`);
      // Too narrow for both: cover the chat shell as a sheet (no squeeze)
      // rather than crush the chat column beside it.
      if (layout.sheet) root.dataset.viewerSheet = "true";
      else delete root.dataset.viewerSheet;
    };
    apply();
    window.addEventListener("resize", apply);
    return () => {
      window.removeEventListener("resize", apply);
      delete root.dataset.viewerSheet;
      root.style.setProperty(VIEWER_WIDTH_VAR, `${widthRef.current}px`);
    };
  }, [presentation]);

  // Open the panel and return to the Activity home (where the
  // capability-config card surfaces). Used by the send-gate.
  const focusActivityHome = useCallback(() => {
    leaveTutor();
    setActiveTabId(null);
    onAutoOpen();
  }, [leaveTutor, onAutoOpen]);

  const readDocumentContext = useCallback((): ChatDocumentContext | undefined => {
    const viewport = documentViewport.current;
    const { materialId, presentation, target } = currentDocument.current;
    if (!open || !materialId || activeTabId !== documentTabId(materialId) || !isPanelPresentation(presentation) || !sessionId ||
        !viewport || viewport.scope !== JSON.stringify([sessionId, recoveryPrincipal(), activeWorkspaceId()]) ||
        viewport.id !== materialId || (target?.expectedRevision !== undefined && target.expectedRevision !== viewport.revision)) return;
    const locator = viewport.selection?.locator ?? viewport.locator;
    return { sessionId, fields: {
      reading_material_id: viewport.id,
      reading_material_revision: viewport.revision,
      ...(locator ? { reading_viewport: { locator, ...(viewport.selection ? { selection: viewport.selection.text } : {}) } } : {}),
    } };
  }, [activeTabId, open, sessionId]);

  useImperativeHandle(
    ref,
    () => ({
      openFileTab,
      openWebTab,
      openMarkdownNoteTab,
      openQuizFollowupTab,
      openSelectionTutorTab,
      prepareSelectionTutorTab,
      revealTab,
      openGeogebraTab,
      openSubagentTab,
      focusActivityHome,
      documentAction,
      readDocumentContext,
      openDocumentPeek,
      openDocumentAttachment,
      openDocumentSource,
    }),
    [
      openFileTab,
      openWebTab,
      openMarkdownNoteTab,
      openQuizFollowupTab,
      openSelectionTutorTab,
      prepareSelectionTutorTab,
      revealTab,
      openGeogebraTab,
      openSubagentTab,
      focusActivityHome,
      documentAction,
      readDocumentContext,
      openDocumentPeek,
      openDocumentAttachment,
      openDocumentSource,
    ],
  );

  const closeTab = useCallback(
    (id: string) => {
      if (isDocumentTabId(id)) {
        const materialId = id.slice(DOCUMENT_TAB_PREFIX.length);
        if (currentDocument.current.materialId === materialId) {
          dispatchDocument({ type: "present", presentation: "closed" });
        } else {
          dispatchDocument({ type: "close_source", materialId });
        }
        return;
      }
      const prev = tabsRef.current;
      const idx = prev.findIndex(tab => tab.id === id);
      if (idx < 0) return;
      const next = prev.filter(tab => tab.id !== id);
      if (activeTabId === id) {
        const destination = next[Math.max(0, idx - 1)] ?? next[0];
        activationRef.current++; pendingActivation.current = null; setPreparation(null);
        followup?.getTutorExplanationObserver?.()?.navigate(destination?.kind === "selection-tutor" ? destination.context : null, "panel");
        setActiveTabId(destination?.id ?? null);
      }
      tabsRef.current = next; setTabs(next);
    },
    [activeTabId, dispatchDocument, followup],
  );
  const selectTab = useCallback((id: string | null) => {
    fileOpenToken.current++;
    activationRef.current++; pendingActivation.current = null; setPreparation(null);
    const destination = tabsRef.current.find(tab => tab.id === id);
    followup?.getTutorExplanationObserver?.()?.navigate(destination?.kind === "selection-tutor" ? destination.context : null);
    setActiveTabId(id);
    // Picking a minimised document's tab shows it: the user's act, like reopening.
    if (id && isDocumentTabId(id)) {
      const materialId = id.slice(DOCUMENT_TAB_PREFIX.length);
      const position = bookmarks.current.values[materialId];
      if (currentDocument.current.materialId !== materialId) {
        dispatchDocument({ type: "select_source", materialId, position });
      } else if (presentationRef.current === "minimized") {
        dispatchDocument({ type: "present", presentation: position?.presentation === "workspace" ? "workspace" : "focused" });
      }
    }
  }, [dispatchDocument, followup]);
  const closePanel = useCallback(() => {
    fileOpenToken.current++;
    activationRef.current++; pendingActivation.current = null; setPreparation(null);
    // Closing the panel over the document minimises it: later agent gotos
    // with `peek` then stay inline instead of reopening the panel.
    if (isPanelPresentation(presentationRef.current)) {
      dispatchDocument({ type: "present", presentation: "minimized" });
    }
    followup?.getTutorExplanationObserver?.()?.navigate(null, "panel");
    onClose();
  }, [dispatchDocument, followup, onClose]);

  // ESC closes the panel.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        closePanel();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, closePanel]);

  // The panel is lazy: it usually mounts *because* it was just opened, so its
  // first render is already open and would pop in with no slide. Hold one
  // closed frame after mount so the transition has a start state to run from.
  const [entered, setEntered] = useState(false);
  useEffect(() => {
    let inner = 0;
    const outer = requestAnimationFrame(() => {
      inner = requestAnimationFrame(() => setEntered(true));
    });
    return () => {
      cancelAnimationFrame(outer);
      cancelAnimationFrame(inner);
    };
  }, []);

  // The viewer is visible whenever it's open — even with no tabs. The
  // tabs.length === 0 case renders a "Landing" page where the user can
  // paste a URL or pick a local file to open as the first tab.
  const visible = open && entered;
  const documentTabOpen = hasDocumentTab(documentSession);
  const anyDocumentTab = Object.keys(documentSession.opened).length > 0;
  useEffect(() => {
    onDocumentTab?.(anyDocumentTab ? sessionId : null);
    return () => onDocumentTab?.(null);
  }, [onDocumentTab, anyDocumentTab, sessionId]);
  const displayTabs = useMemo<ViewerTab[]>(
    () => [
      ...tabs,
      ...Object.entries(documentSession.opened).map(([id, book]): ViewerTab => ({
        kind: "document",
        id: documentTabId(id),
        label: book.material?.title || book.material?.filename ||
          documentSources?.find(source => source.material_id === id)?.title || t("Document"),
      })),
    ],
    [tabs, documentSession.opened, documentSources, t],
  );
  const activeTab = displayTabs.find((tab) => tab.id === activeTabId) ?? null;

  // Draw receipts for the panel surface: the shown target is measured, a held
  // one reported as held; a target that never reached a document tab (a peek
  // only) gets nothing from the panel.
  const panelRef = useRef<HTMLDivElement | null>(null);
  const [drawReport, setDrawReport] = useState<DrawReport | null>(null);
  const shownTarget = documentTabOpen ? documentSession.target : null;
  const heldTarget = documentTabOpen ? documentSession.pending : null;
  const drawTarget = useMemo(
    () => (shownTarget?.evidenceId ? { id: shownTarget.evidenceId, nonce: shownTarget.nonce } : null),
    [shownTarget],
  );
  const drawHeld = useMemo(
    () => (heldTarget?.evidenceId ? { id: heldTarget.evidenceId, nonce: heldTarget.nonce } : null),
    [heldTarget],
  );
  usePanelDrawReceipts({
    root: panelRef,
    sessionId,
    target: drawTarget,
    held: drawHeld,
    shown: visible && activeTab?.kind === "document" && isPanelPresentation(documentSession.presentation),
    report: drawReport,
  });

  // The server never reports "ok": for `source_present` the browser checks
  // whether the source message is on the branch path it is rendering.
  const activeTutorContext = useMemo(() => {
    if (activeTab?.kind !== "selection-tutor") return null;
    const context = activeTab.context;
    const childId =
      context.followupSessionId ?? threads[context.questionKey]?.sessionId;
    const row = explorations.find((item) => item.session_id === childId);
    let anchorState: TutorAnchorState | undefined;
    if (row) {
      const sourceId = row.anchor.source_message_id;
      anchorState =
        row.anchor_state !== "source_present"
          ? row.anchor_state
          : visibleMessageIds &&
              sourceId !== null &&
              !visibleMessageIds.includes(sourceId)
            ? "off_branch"
            : "ok";
    } else if (lessonCaps?.explorations && !lessonCaps.grounded_exploration_anchors) {
      anchorState = "source_unverified";
    }
    const depth = row?.anchor.depth;
    const tutorNesting =
      context.tutorNesting && depth !== undefined && depth !== context.tutorNesting.depth
        ? { ...context.tutorNesting, depth }
        : context.tutorNesting;
    return anchorState === context.anchorState && tutorNesting === context.tutorNesting
      ? context
      : { ...context, anchorState, tutorNesting };
  }, [activeTab, threads, explorations, lessonCaps, visibleMessageIds]);

  const openLocalFile = useCallback(
    (file: File) => {
      const url = URL.createObjectURL(file);
      openFileTab({
        type: file.type.startsWith("image/") ? "image" : "file",
        filename: file.name,
        mime_type: file.type,
        url,
      });
    },
    [openFileTab],
  );

  /* Below the drawer breakpoint the panel is a full-screen sheet, not a side
     panel: there is no chat column left to sit beside, and VIEWER_WIDTH_MIN is
     wider than the phone it would overlay. That override lives in CSS
     (`max-md:!w-full`) rather than `useDevice()` so it is right on the first
     paint and follows an orientation change for free — the var-driven width
     and its drag handle stay desktop-only machinery. The slide, the inset
     sheet shape, and the shadow live in `.dt-viewer-panel` (globals.css),
     sharing one curve with the chat column's squeeze. */
  return (
    <div
      ref={panelRef}
      role="dialog"
      aria-hidden={!visible}
      data-open={visible ? "true" : "false"}
      className="dt-viewer-panel fixed right-0 top-0 z-[30] flex h-dvh flex-col bg-[var(--card)] max-md:!w-full md:max-w-[92vw]"
      style={{
        // Constant string (not a state value) so SSR and the first client
        // render agree; the real width lives in the var, updated imperatively.
        width: `var(${VIEWER_WIDTH_VAR}, ${VIEWER_WIDTH_DEFAULT}px)`,
        willChange: "transform",
      }}
    >
      {/* Left-edge resize handle. A narrow invisible hit-area whose grip pill
          shows on hover — drag left/right to set the panel width. */}
      <div
        onPointerDown={startResize}
        role="separator"
        aria-orientation="vertical"
        aria-label={t("Resize viewer")}
        className="group/resize absolute inset-y-0 left-0 z-10 w-2 cursor-col-resize max-md:hidden"
      >
        <span className="absolute left-[3px] top-1/2 h-10 w-[3px] -translate-y-1/2 rounded-full bg-transparent transition-colors group-hover/resize:bg-[color-mix(in_srgb,var(--muted-foreground)_35%,transparent)]" />
      </div>
      <TabBar
        tabs={displayTabs}
        activeTabId={activeTabId}
        homeActive={activeTab === null}
        onSelectHome={() => selectTab(null)}
        onSelect={selectTab}
        onCloseTab={closeTab}
        onNewTab={openNewTab}
        onClosePanel={closePanel}
        actions={
          activeTab?.kind === "file" ? (
            <FileTabActions source={activeTab.source} />
          ) : activeTab?.kind === "document" ? (
            <DocumentTabActions
              wide={presentation === "workspace"}
              dispatch={dispatchDocument}
              onMinimize={closePanel}
            />
          ) : null
        }
      />
      <div className="relative min-h-0 flex-1 overflow-hidden bg-[var(--card)]">
        {preparation ? (
          <div role={preparation.error ? "alert" : "status"} className="border-b border-[var(--border)] px-4 py-3 text-sm">
            {preparation.message ?? (preparation.error ? t("Little Aven could not open this passage's thread. Try again.") : t("Preparing explanation…"))}
            {preparation.error ? <button type="button" className="ml-3 underline" onClick={preparation.retry}>{t("Retry")}</button> : null}
          </div>
        ) : null}
        {documentTabOpen ? (
          // Mounted while the tab exists, shown only while it is active:
          // switching tabs or presentations never reloads the document.
          <div
            // Invisible rather than display:none, so the reader keeps its
            // measured size and scroll position while another tab is shown.
            className={
              activeTab?.kind === "document"
                ? "absolute inset-0"
                : "invisible pointer-events-none absolute inset-0"
            }
            aria-hidden={activeTab?.kind === "document" ? undefined : true}
          >
            <ChatDocumentStage
              session={documentSession}
              dispatch={dispatchDocument}
              onDraw={setDrawReport}
              onUserPosition={savePosition}
              onUserOpen={confirmUserOpen}
              onViewport={reportDocumentViewport}
              sessionId={sessionId}
            />
          </div>
        ) : null}
        {activeTab?.kind === "document" ? null : activeTab?.kind === "file" ? (
          <FileTabBody source={activeTab.source} />
        ) : activeTab?.kind === "web" ? (
          <WebTabBody key={activeTab.url} url={activeTab.url} />
        ) : activeTab?.kind === "markdown-note" ? (
          <ChatMarkdownNoteTabBody
            key={`${activeTab.id}:${sessionId ?? "pending"}`}
            sessionId={sessionId}
          />
        ) : activeTab?.kind === "quiz-followup" ? (
          <QuizFollowupTabBody
            key={activeTab.context.questionKey}
            context={activeTab.context}
          />
        ) : activeTab?.kind === "selection-tutor" && activeTutorContext ? (
          <QuizFollowupTabBody
            key={activeTab.context.questionKey}
            context={activeTutorContext}
            lessonReader={lessonCaps?.reader === true}
            onOpenDocument={lessonCaps?.living_document ? openDocumentPeek : undefined}
            onOpenNested={
              explorationsEnabled
                ? (selection) =>
                    openTutorTab(selection, activeTutorContext.language, {
                      tabId: activeTab.id,
                      context: activeTutorContext,
                    })
                : undefined
            }
            onBack={
              activeTutorContext.tutorNesting?.parentTabId &&
              tabs.some((tab) => tab.id === activeTutorContext.tutorNesting?.parentTabId)
                ? () => selectTab(activeTutorContext.tutorNesting?.parentTabId ?? null)
                : undefined
            }
          />
        ) : activeTab?.kind === "geogebra" ? (
          <GeogebraTabBody key={activeTab.id} script={activeTab.script} />
        ) : activeTab?.kind === "new" ? (
          <div className="h-full overflow-y-auto px-3 pb-8 pt-1 sm:px-3.5">
            <ActivityOpener
              autoFocus
              onOpenWebTab={(url) => openFromNewTab(() => openWebTab(url))}
              onOpenLocalFile={(file) =>
                openFromNewTab(() => openLocalFile(file))
              }
              onOpenMarkdownNote={() => openFromNewTab(openMarkdownNoteTab)}
            />
          </div>
        ) : activeTab?.kind === "subagent" ? (
          <ConsultationTabBody
            key={activeTab.id}
            tabEvents={activeTab.events}
            sessionId={sessionId}
          />
        ) : (
          <ActivityHome
            key={panelScope}
            sessionId={sessionId}
            evidenceSessionId={lessonCaps?.living_document ? sessionId : null}
            streaming={streaming}
            onOpenEvidence={peek => openDocumentPeek(peek, "focused")}
            taskDraftIds={taskDraftIds}
            onTaskDraftChange={onTaskDraftChange}
            activity={activity}
            open={visible}
            configSection={configSection}
            onOpenAttachment={openFileTab}
            onOpenWebTab={openWebTab}
            onOpenLocalFile={openLocalFile}
            onClose={closePanel}
          />
        )}
      </div>
    </div>
  );
}

const SessionViewerPanel = memo(forwardRef(SessionViewerPanelInner));
export default SessionViewerPanel;

/* ------------------------------------------------------------------ */
/*  Tab bar                                                            */
/* ------------------------------------------------------------------ */

/**
 * Pill tab bar. No band behind it and no browser-tab chrome: the header is
 * the panel's own surface, the focused tab is a soft filled pill and the
 * rest are quiet text that tint on hover. The Activity home is always first
 * and never closeable; a tab's close button stays visible on the focused tab
 * and appears on hover for the others.
 */
const TAB_PILL =
  "inline-flex h-7 shrink-0 items-center rounded-lg text-[12.5px] font-medium transition-colors";
const TAB_ACTIVE =
  "bg-[color-mix(in_srgb,var(--muted)_85%,transparent)] text-[var(--foreground)]";
const TAB_IDLE =
  "text-[var(--muted-foreground)] hover:bg-[color-mix(in_srgb,var(--muted)_55%,transparent)] hover:text-[var(--foreground)]";
const TAB_FOCUS =
  "focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--ring)]";
const HEADER_ICON = `inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-[var(--muted-foreground)] transition-colors hover:bg-[color-mix(in_srgb,var(--muted)_70%,transparent)] hover:text-[var(--foreground)] disabled:pointer-events-none disabled:opacity-40 ${TAB_FOCUS}`;

function TabBar({
  tabs,
  activeTabId,
  homeActive,
  onSelectHome,
  onSelect,
  onCloseTab,
  onNewTab,
  onClosePanel,
  actions,
}: {
  tabs: ViewerTab[];
  activeTabId: string | null;
  homeActive: boolean;
  onSelectHome: () => void;
  onSelect: (id: string) => void;
  onCloseTab: (id: string) => void;
  onNewTab: () => void;
  onClosePanel: () => void;
  /** The focused tab's own actions (download, open in browser), kept in the
   *  header so they don't cost the content a row of their own. */
  actions?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="flex h-12 shrink-0 items-center gap-1 pl-2.5 pr-2">
      <div className="flex min-w-0 flex-1 items-center gap-0.5 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
        <button
          type="button"
          onClick={onSelectHome}
          aria-pressed={homeActive}
          className={`${TAB_PILL} ${TAB_FOCUS} gap-1.5 px-2.5 ${homeActive ? TAB_ACTIVE : TAB_IDLE}`}
        >
          <Activity size={13} strokeWidth={1.8} className="shrink-0" />
          <span>{t("Activity")}</span>
        </button>
        {tabs.map((tab) => {
          const active = tab.id === activeTabId;
          const Icon =
            tab.kind === "web"
              ? Globe
              : tab.kind === "markdown-note"
                ? NotebookPen
                : tab.kind === "selection-tutor"
                  ? GraduationCap
                  : tab.kind === "quiz-followup"
                    ? MessageSquarePlus
                    : tab.kind === "geogebra"
                      ? Compass
                      : tab.kind === "new"
                        ? Plus
                        : tab.kind === "document"
                          ? FileText
                          : Paperclip;
          return (
            <div
              key={tab.id}
              className={`group ${TAB_PILL} max-w-[190px] ${active ? TAB_ACTIVE : TAB_IDLE}`}
            >
              <button
                type="button"
                onClick={() => onSelect(tab.id)}
                aria-pressed={active}
                aria-label={tab.label}
                className={`inline-flex h-full min-w-0 flex-1 items-center gap-1.5 rounded-lg pl-2.5 pr-1 text-left ${TAB_FOCUS}`}
              >
                <Icon size={13} strokeWidth={1.8} className="shrink-0" />
                <span className="truncate">{tab.label}</span>
              </button>
              <Tooltip label={t("Close tab")} side="bottom">
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onCloseTab(tab.id);
                  }}
                  className={`mr-1 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md text-[var(--muted-foreground)] transition-[opacity,background-color,color] hover:bg-[color-mix(in_srgb,var(--foreground)_8%,transparent)] hover:text-[var(--foreground)] focus-visible:opacity-100 ${TAB_FOCUS} ${
                    active ? "opacity-70" : "opacity-0 group-hover:opacity-70"
                  }`}
                  aria-label={t("Close tab")}
                >
                  <X size={12} strokeWidth={2} />
                </button>
              </Tooltip>
            </div>
          );
        })}
      </div>
      {actions ? (
        <>
          {actions}
          <span
            aria-hidden="true"
            className="mx-1 h-4 w-px shrink-0 bg-[color-mix(in_srgb,var(--border)_85%,transparent)]"
          />
        </>
      ) : null}
      <Tooltip label={t("New tab")} side="bottom">
        <button
          type="button"
          onClick={onNewTab}
          className={HEADER_ICON}
          aria-label={t("New tab")}
        >
          <Plus size={16} strokeWidth={1.8} />
        </button>
      </Tooltip>
      <Tooltip label={t("Close viewer")} side="bottom">
        <button
          type="button"
          onClick={onClosePanel}
          className={HEADER_ICON}
          aria-label={t("Close viewer")}
        >
          <X size={15} strokeWidth={1.8} />
        </button>
      </Tooltip>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Activity home — the panel's default view (no tab focused)          */
/* ------------------------------------------------------------------ */

/**
 * The merged Activity landing: the session-activity sections (tools, KBs,
 * Space refs, attachments — see ``ActivityBody``) plus a compact opener for
 * a URL or a local file. Clicking an attachment opens it as a file tab in
 * this same panel.
 */
function ActivityHome({
  sessionId,
  evidenceSessionId,
  streaming,
  onOpenEvidence,
  taskDraftIds,
  onTaskDraftChange,
  activity,
  open,
  configSection,
  onOpenAttachment,
  onOpenWebTab,
  onOpenLocalFile,
  onClose,
}: {
  sessionId: string | null;
  evidenceSessionId: string | null;
  streaming: boolean;
  onOpenEvidence: (peek: ReaderGotoPayload) => void;
  taskDraftIds?: string[];
  onTaskDraftChange?: (ids: string[]) => void;
  activity: SessionActivity;
  open: boolean;
  configSection?: ReactNode;
  onOpenAttachment: (a: MessageAttachment) => void;
  onOpenWebTab: (url: string) => void;
  onOpenLocalFile: (file: File) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="h-full space-y-5 overflow-y-auto px-3 pb-8 pt-1 sm:px-3.5">
      <div className="sticky top-0 z-10 -mx-3 flex justify-start border-b border-[var(--border)] bg-[color-mix(in_srgb,var(--card)_94%,transparent)] px-3 py-2 backdrop-blur-sm sm:-mx-3.5 sm:px-3.5">
        <button
          type="button"
          onClick={onClose}
          className="inline-flex h-9 items-center gap-2 rounded-lg px-2.5 text-sm font-medium text-[var(--muted-foreground)] transition-colors hover:bg-[var(--muted)] hover:text-[var(--foreground)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]"
          aria-label={t("Back to conversation")}
        >
          <ArrowLeft size={16} strokeWidth={1.8} />
          <span>{t("Back to conversation")}</span>
        </button>
      </div>
      <TaskPanelSection
        sessionId={sessionId}
        draftTaskIds={taskDraftIds}
        onDraftChange={onTaskDraftChange}
      />
      <ActivityBody
        evidenceSessionId={evidenceSessionId}
        streaming={streaming}
        onOpenEvidence={onOpenEvidence}
        activity={activity}
        open={open}
        onOpenAttachment={onOpenAttachment}
        configSection={configSection}
      />
      <ActivityOpener
        onOpenWebTab={onOpenWebTab}
        onOpenLocalFile={onOpenLocalFile}
      />
    </div>
  );
}

// A URL is not translatable — and routed through t() its "https:" prefix
// reads as an i18next namespace separator and is eaten ("//example.com").
const URL_PLACEHOLDER = "https://example.com";

/** Two quiet action rows for opening a URL or local file as a viewer tab. */
function ActivityOpener({
  onOpenWebTab,
  onOpenLocalFile,
  onOpenMarkdownNote,
  autoFocus = false,
}: {
  onOpenWebTab: (url: string) => void;
  onOpenLocalFile: (file: File) => void;
  /** Offered on the "+" launcher tab; the Activity home has its own route to
   *  the note (the chat header's note button). */
  onOpenMarkdownNote?: () => void;
  autoFocus?: boolean;
}) {
  const { t } = useTranslation();
  const [urlInput, setUrlInput] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const submitUrl = useCallback(() => {
    const trimmed = urlInput.trim();
    if (!trimmed) return;
    const href = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
    onOpenWebTab(href);
    setUrlInput("");
  }, [urlInput, onOpenWebTab]);

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) onOpenLocalFile(file);
      e.target.value = "";
    },
    [onOpenLocalFile],
  );

  return (
    <section>
      <h2 className={ACTIVITY_LABEL}>{t("Open")}</h2>
      <div className={`${ACTIVITY_TILE} p-1`}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitUrl();
          }}
          className={`flex min-h-10 items-center gap-2.5 rounded-lg px-2.5 transition-colors ${ACTIVITY_ROW_HOVER} focus-within:bg-[var(--card)] focus-within:shadow-[0_0_0_1px_color-mix(in_srgb,var(--ring)_55%,transparent)]`}
        >
          <Globe
            size={15}
            strokeWidth={1.7}
            aria-hidden="true"
            className="shrink-0 text-[var(--muted-foreground)]"
          />
          <input
            type="text"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            aria-label={t("Open URL")}
            placeholder={URL_PLACEHOLDER}
            autoFocus={autoFocus}
            className="min-w-0 flex-1 bg-transparent text-[12.5px] text-[var(--foreground)] outline-none placeholder:text-[color-mix(in_srgb,var(--muted-foreground)_75%,transparent)]"
          />
          <button
            type="submit"
            disabled={!urlInput.trim()}
            className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-[var(--primary)] text-[var(--primary-foreground)] transition-[opacity,background-color] hover:opacity-85 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ring)] disabled:bg-transparent disabled:text-[var(--muted-foreground)] disabled:opacity-50"
            aria-label={t("Open URL")}
          >
            <ArrowRight size={13} strokeWidth={2} />
          </button>
        </form>
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          className={`group flex min-h-10 w-full items-center gap-2.5 rounded-lg px-2.5 text-left text-[12.5px] font-medium text-[var(--foreground)] transition-colors ${ACTIVITY_ROW_HOVER} focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--ring)]`}
        >
          <FileUp size={15} strokeWidth={1.7} aria-hidden="true" className="shrink-0 text-[var(--muted-foreground)]" />
          <span className="min-w-0 flex-1 truncate">{t("Open a local file")}</span>
          <ChevronRight size={14} strokeWidth={1.7} aria-hidden="true" className="shrink-0 text-[var(--muted-foreground)] opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" />
        </button>
        {onOpenMarkdownNote ? (
          <button
            type="button"
            onClick={onOpenMarkdownNote}
            className={`group flex min-h-10 w-full items-center gap-2.5 rounded-lg px-2.5 text-left text-[12.5px] font-medium text-[var(--foreground)] transition-colors ${ACTIVITY_ROW_HOVER} focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--ring)]`}
          >
            <NotebookPen size={15} strokeWidth={1.7} aria-hidden="true" className="shrink-0 text-[var(--muted-foreground)]" />
            <span className="min-w-0 flex-1 truncate">{t("Markdown note")}</span>
            <ChevronRight size={14} strokeWidth={1.7} aria-hidden="true" className="shrink-0 text-[var(--muted-foreground)] opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" />
          </button>
        ) : null}
      </div>
      <input
        ref={fileInputRef}
        type="file"
        className="hidden"
        onChange={handleFileSelect}
        aria-hidden="true"
        tabIndex={-1}
      />
    </section>
  );
}

/* ------------------------------------------------------------------ */
/*  File tab body                                                      */
/* ------------------------------------------------------------------ */

/** Where a file tab's bytes can be fetched: the served URL, or a data URL
 *  for a pending (un-sent) base64 attachment so download / open-in-browser
 *  still work before it is uploaded. */
function fileUrlFor(source: FilePreviewSource): string | null {
  const previewUrl = resolveSourceUrl(source, apiUrl);
  if (previewUrl) return previewUrl;
  if (source.base64) {
    const mime = source.mimeType || "application/octet-stream";
    return `data:${mime};base64,${source.base64}`;
  }
  return null;
}

/** Download + open-in-browser for the focused file tab, shown in the tab
 *  bar. The tab already names the file, so these are bare icons. */
/** Presentation controls for the document tab: widen/narrow, minimise. */
function DocumentTabActions({
  wide,
  dispatch,
  onMinimize,
}: {
  wide: boolean;
  dispatch: (action: DocumentSessionAction) => void;
  /** Steps the panel aside; the session becomes minimised. */
  onMinimize: () => void;
}) {
  const { t } = useTranslation();
  const widthLabel = wide ? t("Back to side panel") : t("Wide view");
  return (
    <>
      <Tooltip label={widthLabel} side="bottom">
        <button
          type="button"
          onClick={() =>
            dispatch({
              type: "present",
              presentation: wide ? "focused" : "workspace",
            })
          }
          className={`${HEADER_ICON} max-md:hidden`}
          aria-label={widthLabel}
        >
          {wide ? (
            <Minimize2 size={14} strokeWidth={1.8} />
          ) : (
            <Maximize2 size={14} strokeWidth={1.8} />
          )}
        </button>
      </Tooltip>
      <Tooltip label={t("Minimize document")} side="bottom">
        <button
          type="button"
          onClick={onMinimize}
          className={HEADER_ICON}
          aria-label={t("Minimize document")}
        >
          <PanelBottomClose size={14} strokeWidth={1.8} />
        </button>
      </Tooltip>
    </>
  );
}

function FileTabActions({ source }: { source: FilePreviewSource }) {
  const { t } = useTranslation();
  const fileUrl = useMemo(() => fileUrlFor(source), [source]);
  const filename = source.filename || t("Attachment");
  return (
    <>
      {fileUrl ? (
        <Tooltip label={t("Download")} side="bottom">
          <a
            href={fileUrl}
            download={filename}
            className={HEADER_ICON}
            aria-label={t("Download")}
          >
            <Download size={15} strokeWidth={1.8} />
          </a>
        </Tooltip>
      ) : null}
      <Tooltip label={t("Open in browser")} side="bottom">
        <button
          type="button"
          onClick={() => {
            if (fileUrl) window.open(fileUrl, "_blank", "noopener,noreferrer");
          }}
          disabled={!fileUrl}
          className={HEADER_ICON}
          aria-label={t("Open in browser")}
        >
          <ExternalLink size={14} strokeWidth={1.8} />
        </button>
      </Tooltip>
    </>
  );
}

function FileTabBody({ source }: { source: FilePreviewSource }) {
  const previewUrl = useMemo(() => resolveSourceUrl(source, apiUrl), [source]);
  const kind = previewKindFor(source);
  return (
    <div className="relative h-full overflow-hidden">
      <PreviewBody source={source} previewUrl={previewUrl} kind={kind} />
    </div>
  );
}

const PreviewBody = memo(function PreviewBody({
  source,
  previewUrl,
  kind,
}: {
  source: FilePreviewSource;
  previewUrl: string | null;
  kind: ReturnType<typeof previewKindFor> | null;
}) {
  const filename = source.filename;

  if (kind === "office-text") {
    const fallback = (
      <OfficeTextPreview
        filename={filename}
        extractedText={source.extractedText}
        url={previewUrl}
      />
    );
    if (previewUrl) {
      return (
        <OfficePdfPreview url={previewUrl} filename={filename} fallback={fallback} />
      );
    }
    return fallback;
  }

  if (!previewUrl) {
    return <FallbackPreview filename={filename} url={null} reason="legacy" />;
  }

  switch (kind) {
    case "pdf":
      return <PdfPreview url={previewUrl} filename={filename} />;
    case "docx":
      return (
        <OfficePdfPreview
          url={previewUrl}
          filename={filename}
          fallback={<DocxPreview url={previewUrl} />}
        />
      );
    case "xlsx":
      return (
        <OfficePdfPreview
          url={previewUrl}
          filename={filename}
          fallback={<XlsxPreview url={previewUrl} />}
        />
      );
    case "image":
      return <ImagePreview url={previewUrl} filename={filename} />;
    case "video":
      return <VideoPreview url={previewUrl} filename={filename} />;
    case "svg":
      return <SvgPreview url={previewUrl} filename={filename} />;
    case "markdown":
      return (
        <div className="h-full overflow-y-auto">
          <MarkdownPreview url={previewUrl} />
        </div>
      );
    case "code":
    case "text":
      return (
        <div className="h-full overflow-y-auto">
          <TextPreview url={previewUrl} filename={filename} />
        </div>
      );
    case "fallback":
    default:
      return <FallbackPreview filename={filename} url={previewUrl} />;
  }
});

/* ------------------------------------------------------------------ */
/*  Web tab body — iframe with safety fallback                         */
/* ------------------------------------------------------------------ */

/**
 * Web preview tab. Many sites set `X-Frame-Options: DENY` or a CSP
 * `frame-ancestors` directive that flat-out refuses iframe embedding — a
 * browser-enforced anti-clickjacking measure we can't bypass from the
 * frontend. We can't *detect* the failure reliably either (cross-origin
 * iframes are opaque to JS), so we lean on UX honesty:
 *
 *  • A persistent info banner at the top tells the user upfront that some
 *    sites won't load, and exposes "Open in browser" as a big primary
 *    action right next to it.
 *  • A loading spinner is overlaid until either `onLoad` fires or a soft
 *    timeout (4.5 s) elapses. After the timeout we switch the banner copy
 *    to a more explicit "site likely refused embedding" warning so the
 *    user knows the spinner isn't a real load-in-progress.
 */
function WebTabBody({ url }: { url: string }) {
  const { t } = useTranslation();
  const [loaded, setLoaded] = useState(false);
  const [timedOut, setTimedOut] = useState(false);
  const host = hostnameFor(url);

  const openInBrowser = useCallback(() => {
    window.open(url, "_blank", "noopener,noreferrer");
  }, [url]);

  useEffect(() => {
    const timer = window.setTimeout(() => setTimedOut(true), 4500);
    return () => window.clearTimeout(timer);
  }, []);

  const blocked = timedOut && !loaded;

  return (
    <div className="flex h-full flex-col">
      <div className="flex shrink-0 items-center gap-2 border-b border-[color-mix(in_srgb,var(--border)_40%,transparent)] bg-[var(--card)] px-4 py-2.5">
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-[color-mix(in_srgb,var(--muted)_55%,transparent)]">
          <Globe
            size={14}
            strokeWidth={1.7}
            className="text-[var(--muted-foreground)]"
          />
        </div>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[12.5px] font-semibold text-[var(--foreground)]">
            {host}
          </div>
          <div className="truncate text-[10px] text-[var(--muted-foreground)]">
            {url}
          </div>
        </div>
        <button
          type="button"
          onClick={openInBrowser}
          className={`inline-flex shrink-0 items-center gap-1 rounded-md px-2.5 py-1 text-[11px] font-semibold transition-colors ${
            blocked
              ? "bg-[var(--primary)] text-[var(--primary-foreground)] hover:bg-[color-mix(in_srgb,var(--primary)_90%,transparent)]"
              : "border border-[color-mix(in_srgb,var(--border)_55%,transparent)] text-[var(--muted-foreground)] hover:border-[color-mix(in_srgb,var(--primary)_35%,transparent)] hover:text-[var(--primary)]"
          }`}
        >
          <ExternalLink size={11} strokeWidth={1.9} />
          {t("Open in browser")}
        </button>
      </div>

      {/* Persistent info banner — explains the iframe limitation. Swaps to
          a louder warning once we suspect the site has refused to embed. */}
      <div
        className={`flex shrink-0 items-start gap-2 border-b border-[color-mix(in_srgb,var(--border)_30%,transparent)] px-4 py-2 text-[11px] leading-snug ${
          blocked
            ? "bg-[color-mix(in_srgb,var(--primary)_8%,var(--card))] text-[var(--foreground)]"
            : "bg-[color-mix(in_srgb,var(--muted)_45%,var(--card))] text-[var(--muted-foreground)]"
        }`}
      >
        <AlertCircle
          size={12}
          strokeWidth={1.9}
          className={`mt-[1px] shrink-0 ${
            blocked ? "text-[var(--primary)]" : "text-[var(--muted-foreground)]"
          }`}
        />
        <span>
          {blocked
            ? t(
                "This site looks like it refused to embed (its security headers block iframes). Use “Open in browser” to view it in a real tab.",
              )
            : t(
                "Many sites refuse to embed for security reasons. If the page below stays blank, use “Open in browser”.",
              )}
        </span>
      </div>

      <div className="relative flex-1 overflow-hidden bg-[var(--background)]">
        <iframe
          key={url}
          src={url}
          title={host}
          onLoad={() => setLoaded(true)}
          className="h-full w-full border-0"
          sandbox="allow-scripts allow-same-origin allow-forms allow-popups"
          referrerPolicy="no-referrer"
        />
        {!loaded && !timedOut ? (
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-2 bg-[color-mix(in_srgb,var(--card)_70%,transparent)] text-[12px] text-[var(--muted-foreground)] backdrop-blur-sm">
            <Loader2
              size={18}
              strokeWidth={1.7}
              className="animate-spin text-[color-mix(in_srgb,var(--primary)_80%,transparent)]"
            />
            <span>{t("Loading {{host}}…", { host })}</span>
          </div>
        ) : null}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Geogebra tab body                                                  */
/* ------------------------------------------------------------------ */

/**
 * Renders an interactive GeoGebra applet for a ggbscript payload. The
 * heavy lifting (deployggb.js load + applet mount + evalCommand loop)
 * lives in the shared ``Geogebra`` component; this body just gives it
 * the right size and chrome inside the tab.
 */
function GeogebraTabBody({ script }: { script: string }) {
  return (
    <div className="h-full w-full overflow-auto bg-[var(--card)] p-3">
      <Geogebra
        script={script}
        width={560}
        height={520}
        className="m-0 border-0 bg-transparent"
      />
    </div>
  );
}
