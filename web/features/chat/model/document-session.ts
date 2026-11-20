/**
 * The chat's one document session (living document, Phase 1).
 *
 * Peek, focused and workspace are presentations of this single state, so
 * changing size never reloads the document or loses its position: the viewer
 * is mounted once per material and only its frame changes.
 *
 * Pure: no React, no DOM. The side panel owns an instance through
 * `useReducer`; everything that moves the document is an action here, which is
 * what makes the manual-control rule testable.
 *
 * Manual control: once the user scrolls or zooms (`user_navigated`), an agent
 * `goto` is remembered as `pending` but does not touch `target`, so the
 * viewport stays where the user put it. `resume_follow` applies the latest
 * pending target and hands navigation back to the agent.
 */

import { anchorFrom } from "@/lib/reading-anchor";
import type { NormalisedRect } from "@/lib/reading-api";
import type {
  ReaderActionPayload,
  ReaderEmphasis,
  ReaderMaterialInfo,
  ReaderPresentation,
  ReaderZoom,
} from "@/lib/reading-reader-action";

export type DocumentPresentation = ReaderPresentation;

export interface DocumentTarget {
  locator: number;
  quote?: string;
  /** False: the passage could not be pinpointed, so nothing is emphasised. */
  verified?: boolean;
  emphasis: ReaderEmphasis;
  zoom?: ReaderZoom;
  /**
   * Where the server located the quote on the page. Drawn as given; when
   * absent (an older event, a text material) the reader looks for the quote.
   */
  rects?: NormalisedRect[];
  /** The rest of a passage that runs on to the next page. */
  continuation?: { locator: number; rects: NormalisedRect[] };
  /** Names the evidence (material, revision, range); equal ids are one passage. */
  evidenceId?: string;
  /** Changes on every request so a repeat of the same target still fires. */
  nonce: number;
}

export interface DocumentSessionState {
  materialId: string | null;
  material: ReaderMaterialInfo | null;
  presentation: DocumentPresentation;
  /** True while agent navigation may move the viewport. */
  follow: boolean;
  /** What the viewer should show; `nonce` changes only when it must move. */
  target: DocumentTarget | null;
  /** The latest agent target held back while the user is in control. */
  pending: DocumentTarget | null;
  /**
   * An agent size request (focused, workspace, minimised) held back while the
   * user is in control: a size the user is reading at is not changed under
   * them. Applied on Follow. `present` closed/minimised is never held.
   */
  pendingPresentation: DocumentPresentation | null;
  /** Bumped whenever the panel should come forward on the document tab. */
  reveal: number;
  seq: number;
}

export type DocumentSessionAction =
  /** A live reader action from the agent (never dispatched on replay). */
  | { type: "agent"; payload: ReaderActionPayload }
  /** The user opened a document (peek expand, attachment). */
  | {
      type: "open";
      materialId: string;
      material?: ReaderMaterialInfo | null;
      target?: Omit<DocumentTarget, "nonce"> | null;
      /** The peek's raw evidence anchor; parsed here, and only for a verified target. */
      anchor?: unknown;
      presentation: "focused" | "workspace";
    }
  /** The user changed the presentation (minimise, close, widen, narrow). */
  | { type: "present"; presentation: DocumentPresentation }
  /** The user scrolled or zoomed the open document themselves. */
  | { type: "user_navigated" }
  /** The user asked to follow the agent again. */
  | { type: "resume_follow" }
  | { type: "reset" };

export const INITIAL_DOCUMENT_SESSION: DocumentSessionState = {
  materialId: null,
  material: null,
  presentation: "closed",
  follow: true,
  target: null,
  pending: null,
  pendingPresentation: null,
  reveal: 0,
  seq: 0,
};

/** Presentations that show the document in the side panel. */
export function isPanelPresentation(
  presentation: DocumentPresentation,
): presentation is "focused" | "workspace" {
  return presentation === "focused" || presentation === "workspace";
}

/** Whether a document tab exists (shown or minimised). */
export function hasDocumentTab(state: DocumentSessionState): boolean {
  return (
    Boolean(state.materialId) &&
    (isPanelPresentation(state.presentation) ||
      state.presentation === "minimized")
  );
}

function present(
  state: DocumentSessionState,
  presentation: DocumentPresentation,
): DocumentSessionState {
  const reveal = isPanelPresentation(presentation)
    ? state.reveal + 1
    : state.reveal;
  return { ...state, presentation, reveal };
}

function targetFrom(
  payload: ReaderActionPayload,
  nonce: number,
): DocumentTarget | null {
  if (!payload.locator) return null;
  const verified = payload.verified;
  // Geometry is only ever attached to a passage the server verified.
  const anchor = verified === false ? null : anchorFrom(payload.anchor);
  return {
    locator: payload.locator,
    // An unverified goto carries no quote worth searching for.
    ...(payload.quote && verified !== false ? { quote: payload.quote } : {}),
    ...(verified !== undefined ? { verified } : {}),
    emphasis: payload.emphasis ?? "highlight",
    ...(payload.zoom ? { zoom: payload.zoom } : {}),
    ...(anchor ? { rects: anchor.rects } : {}),
    ...(anchor?.continuation ? { continuation: anchor.continuation } : {}),
    ...(anchor?.id ? { evidenceId: anchor.id } : {}),
    nonce,
  };
}

function agent(
  state: DocumentSessionState,
  payload: ReaderActionPayload,
): DocumentSessionState {
  if (payload.visible === false) return state;
  const action = payload.reader_action;
  if (action === "present") {
    if (!payload.presentation) return state;
    const materialId = payload.material_id || state.materialId;
    if (!materialId) return state;
    if (materialId !== state.materialId) {
      // A different document cannot be presented without knowing its pages.
      return state;
    }
    // While the user is in control, only tidying up (close, minimise) is
    // applied at once; a size change waits for Follow.
    if (!state.follow && isPanelPresentation(payload.presentation)) {
      return { ...state, pendingPresentation: payload.presentation };
    }
    return present(state, payload.presentation);
  }
  // An annotate is shown like a goto (its saved mark arrives in the reader
  // through `mergeMark`); it is verified by construction.
  if ((action !== "goto" && action !== "annotate") || !payload.material_id) {
    return state;
  }
  const materialId = payload.material_id;
  const seq = state.seq + 1;
  const target = targetFrom(
    action === "annotate" && payload.verified === undefined
      ? { ...payload, verified: true }
      : payload,
    seq,
  );
  if (!target) return state;
  const switching = materialId !== state.materialId;
  const requested = payload.presentation;
  const base: DocumentSessionState = {
    ...state,
    seq,
    materialId,
    material: payload.material ?? (switching ? null : state.material),
  };
  // `peek` (or nothing) only draws the inline card; an open panel still
  // follows along. A goto never closes the document: that is `present`.
  const withPresentation =
    requested && requested !== "peek" && requested !== "closed"
      ? present(base, requested)
      : hasDocumentTab(state)
        ? base
        : { ...base, presentation: "peek" as const };
  if (switching) {
    // A new document starts under the agent's guidance.
    return {
      ...withPresentation,
      follow: true,
      target,
      pending: null,
      pendingPresentation: null,
    };
  }
  if (!state.follow) {
    // Neither the viewport nor the size moves under the user.
    return {
      ...base,
      presentation: state.presentation,
      reveal: state.reveal,
      pending: target,
      pendingPresentation:
        requested && requested !== "peek" && requested !== "closed"
          ? requested
          : state.pendingPresentation,
    };
  }
  return { ...withPresentation, target, pending: null };
}

export function documentSessionReducer(
  state: DocumentSessionState,
  action: DocumentSessionAction,
): DocumentSessionState {
  switch (action.type) {
    case "agent":
      return agent(state, action.payload);
    case "open": {
      const seq = state.seq + 1;
      const switching = action.materialId !== state.materialId;
      const anchor =
        action.target && action.target.verified !== false
          ? anchorFrom(action.anchor)
          : null;
      const target = action.target
        ? {
            ...action.target,
            ...(anchor ? { rects: anchor.rects } : {}),
            ...(anchor?.continuation ? { continuation: anchor.continuation } : {}),
            ...(anchor?.id ? { evidenceId: anchor.id } : {}),
            nonce: seq,
          }
        : switching
          ? null
          : state.target;
      return present(
        {
          ...state,
          seq,
          materialId: action.materialId,
          material:
            action.material ?? (switching ? null : state.material),
          follow: true,
          target,
          pending: null,
          pendingPresentation: null,
        },
        action.presentation,
      );
    }
    case "present":
      if (!state.materialId) return state;
      if (action.presentation === "closed") {
        return { ...INITIAL_DOCUMENT_SESSION, seq: state.seq, reveal: state.reveal };
      }
      // The user's own choice of size supersedes any held agent request.
      return present(
        { ...state, pendingPresentation: null },
        action.presentation,
      );
    case "user_navigated":
      return state.follow && state.materialId
        ? { ...state, follow: false }
        : state;
    case "resume_follow": {
      if (!state.materialId) return state;
      const seq = state.seq + 1;
      const next = state.pending ?? state.target;
      const resumed: DocumentSessionState = {
        ...state,
        seq,
        follow: true,
        pending: null,
        pendingPresentation: null,
        target: next ? { ...next, nonce: seq } : null,
      };
      return state.pendingPresentation
        ? present(resumed, state.pendingPresentation)
        : resumed;
    }
    case "reset":
      return INITIAL_DOCUMENT_SESSION;
    default:
      return state;
  }
}

/** Below this, a chat column beside the document is not usable. */
export const MIN_CHAT_COLUMN = 400;
/** The ordinary (focused) panel width; workspace must be wider to be worth it. */
const FOCUSED_WIDTH = 520;

/**
 * Width of the workspace presentation, from the space the chat shell actually
 * has (the window less the app sidebar). Leaves the chat at least
 * `MIN_CHAT_COLUMN` wide; when that leaves no more room than the focused
 * panel, the document covers the chat shell as a sheet instead of crushing it.
 */
export function workspaceLayout(
  available: number,
  inset = 0,
): { width: number; sheet: boolean } {
  const width = Math.round(
    Math.min(available - MIN_CHAT_COLUMN - inset, available * 0.72),
  );
  if (width <= FOCUSED_WIDTH) {
    return {
      width: Math.max(0, Math.round(available - 2 * inset)),
      sheet: true,
    };
  }
  return { width, sheet: false };
}
