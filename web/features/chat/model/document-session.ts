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
 * pending target and hands navigation back to the agent. A goto to another
 * document is held the same way (with its source in `pendingSource`):
 * switching sources never turns follow back on by itself.
 *
 * Minimising or closing is the user taking control too (`userHidden`): every
 * agent goto is then held, its size request with it, so the reader under a
 * minimised panel does not move and the agent never reopens what the user put
 * away. With no tab left (closed), a goto only draws the inline card. Only a
 * user act that shows the document again clears it.
 */

import { anchorFrom } from "@/lib/reading-anchor";
import type { NormalisedRect } from "@/lib/reading-api";
import type { SavedDocument } from "@/lib/session-api";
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
  /** Reopen or evidence locators are valid only for this source revision. */
  expectedRevision?: number;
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

interface OpenedDocument {
  material: ReaderMaterialInfo | null;
  presentation: "focused" | "workspace";
  target: DocumentTarget | null;
}

export interface DocumentSessionState {
  materialId: string | null;
  material: ReaderMaterialInfo | null;
  presentation: DocumentPresentation;
  /** True while agent navigation may move the viewport. */
  follow: boolean;
  /** What the viewer should show; `nonce` changes only when it must move. */
  target: DocumentTarget | null;
  /** Targets and presentation of the books that have a reader tab. */
  opened: Record<string, OpenedDocument>;
  /** The latest agent target held back while the user is in control. */
  pending: DocumentTarget | null;
  /**
   * Set when `pending` belongs to another document than the open one: the
   * document Follow switches to. Null when it is on the open document.
   */
  pendingSource: {
    materialId: string;
    material: ReaderMaterialInfo | null;
  } | null;
  /**
   * An agent size request (focused, workspace, minimised) held back while the
   * user is in control: a size the user is reading at is not changed under
   * them. Applied on Follow. `present` closed/minimised is never held.
   */
  pendingPresentation: DocumentPresentation | null;
  /** Bumped whenever the panel should come forward on the document tab. */
  reveal: number;
  seq: number;
  /**
   * The user minimised or closed the document and has not shown it again
   * (their own size choice, reopening the panel, Open document, Show). While
   * set, no agent action applies a panel size or bumps `reveal`.
   */
  userHidden: boolean;
  /** Agent targets held in `pending` since it was last empty (the chip's count). */
  heldCount: number;
  /**
   * Whether the user was following when they minimised. A reopen with nothing
   * held restores it (owner decision, 2026-12-01): putting the panel away and
   * back is not a reason to stop following, and never overrides a scroll the
   * user made before minimising.
   */
  followBeforeHide: boolean;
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
  | { type: "present"; presentation: DocumentPresentation; fallback?: SavedDocument }
  | { type: "select_source"; materialId: string; position?: SavedDocument }
  | { type: "close_source"; materialId: string }
  /** The user scrolled or zoomed the open document themselves. */
  | { type: "user_navigated" }
  /** The reader finished opening a source selected in its history. */
  | {
      type: "history_source";
      materialId: string;
      material: ReaderMaterialInfo;
      revision?: number;
      locator: number;
      presentation?: "focused" | "workspace";
    }
  /** The user asked to follow the agent again. */
  | { type: "resume_follow" }
  /** The session carried across the first-session remount (`carryDocumentSession`). */
  | { type: "resume_carried"; session: DocumentSessionState }
  | { type: "reset" };

export const INITIAL_DOCUMENT_SESSION: DocumentSessionState = {
  materialId: null,
  material: null,
  presentation: "closed",
  follow: true,
  target: null,
  opened: {},
  pending: null,
  pendingSource: null,
  pendingPresentation: null,
  reveal: 0,
  seq: 0,
  userHidden: false,
  heldCount: 0,
  followBeforeHide: false,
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
    ...(payload.expectedRevision !== undefined ? { expectedRevision: payload.expectedRevision } : {}),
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
    // The user closed the document: there is no tab to size, and nothing the
    // agent asks brings one back.
    if (state.userHidden && !hasDocumentTab(state)) return state;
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
  if (state.userHidden && !hasDocumentTab(state)) {
    // The user closed the document: whatever the agent asks for, the goto is
    // the inline card only. Follow stays off, nothing is revealed, and there
    // is no tab to hold a target or show a chip in.
    return {
      ...base,
      presentation: "peek",
      target,
      pending: null,
      pendingSource: null,
      pendingPresentation: null,
      heldCount: 0,
    };
  }
  // `peek` (or nothing) only draws the inline card; an open panel still
  // follows along. A goto never closes the document: that is `present`.
  const withPresentation =
    requested && requested !== "peek" && requested !== "closed"
      ? present(base, requested)
      : hasDocumentTab(state)
        ? switching && state.opened[materialId]
          ? { ...base, presentation: state.opened[materialId].presentation }
          : base
        : { ...base, presentation: "peek" as const };
  const heldPresentation =
    requested && requested !== "peek" && requested !== "closed"
      ? requested
      : state.pendingPresentation;
  if (switching && !state.follow && hasDocumentTab(state)) {
    // The user is reading another document: switching sources never forces
    // follow back on. The goto is held like one on the open document, with
    // its source, and the Follow pill applies it.
    return {
      ...state,
      seq,
      pending: target,
      pendingSource: {
        materialId,
        material: payload.material ?? null,
      },
      pendingPresentation: heldPresentation,
      heldCount: state.heldCount + 1,
    };
  }
  if (switching) {
    // Nothing is open yet (or the user is following): the new document
    // starts under the agent's guidance.
    return {
      ...withPresentation,
      follow: true,
      target,
      pending: null,
      pendingSource: null,
      pendingPresentation: null,
      heldCount: 0,
    };
  }
  if (!state.follow) {
    // Neither the viewport nor the size moves under the user. The latest
    // target supersedes one held for another document.
    return {
      ...base,
      presentation: state.presentation,
      reveal: state.reveal,
      pending: target,
      pendingSource: null,
      pendingPresentation: heldPresentation,
      heldCount: state.heldCount + 1,
    };
  }
  return { ...withPresentation, target, pending: null, pendingSource: null, heldCount: 0 };
}

function selectSource(
  state: DocumentSessionState,
  materialId: string,
  position: SavedDocument | undefined,
): DocumentSessionState {
  const opened = state.opened[materialId];
  if (!opened) return state;
  const seq = state.seq + 1;
  const bookmark = position?.material_id === materialId ? position : undefined;
  const savedTarget = opened.target;
  const target = bookmark && (!savedTarget || bookmark.locator !== savedTarget.locator ||
                              bookmark.revision !== savedTarget.expectedRevision)
    ? { locator: bookmark.locator, expectedRevision: bookmark.revision, verified: false, emphasis: "highlight" as const, nonce: seq }
    : savedTarget && { ...savedTarget, nonce: seq };
  const held = state.pending
    ? state.pendingSource ?? (state.materialId ? { materialId: state.materialId, material: state.material } : null)
    : null;
  return present({
    ...state,
    materialId,
    material: opened.material,
    seq,
    target,
    follow: false,
    userHidden: false,
    pendingSource: held?.materialId === materialId ? null : held,
    pendingPresentation: null,
  }, bookmark && isPanelPresentation(bookmark.presentation) ? bookmark.presentation : opened.presentation);
}

function reduceActiveDocument(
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
          pendingSource: null,
          pendingPresentation: null,
          userHidden: false,
          heldCount: 0,
        },
        action.presentation,
      );
    }
    case "present":
      if (!state.materialId) return state;
      if (action.presentation === "closed") {
        const { [state.materialId]: _closed, ...opened } = state.opened;
        const replacement = Object.keys(opened).at(-1);
        if (replacement) {
          return selectSource({
            ...state, opened, heldCount: 0, pending: null, pendingSource: null,
          }, replacement, action.fallback);
        }
        return {
          ...INITIAL_DOCUMENT_SESSION,
          seq: state.seq,
          reveal: state.reveal,
          follow: false,
          userHidden: true,
        };
      }
      if (action.presentation === "minimized") {
        return present(
          {
            ...state,
            pendingPresentation: null,
            follow: false,
            userHidden: true,
            // A second minimise (already hidden) keeps what the first saw.
            followBeforeHide: state.userHidden ? state.followBeforeHide : state.follow,
          },
          "minimized",
        );
      }
      // The user's own choice of size (or reopening the panel) shows the
      // document again and supersedes any held agent request. What was held
      // while hidden is offered (the chip), not applied, so follow stays off;
      // with nothing held, a reopen restores following as it was before the
      // minimise.
      return present(
        {
          ...state,
          pendingPresentation: null,
          userHidden: false,
          ...(state.userHidden && !state.pending
            ? { follow: state.followBeforeHide }
            : {}),
        },
        action.presentation,
      );
    case "select_source":
      return selectSource(state, action.materialId, action.position);
    case "close_source": {
      const { [action.materialId]: _closed, ...opened } = state.opened;
      return { ...state, opened };
    }
    case "user_navigated":
      return state.follow && state.materialId
        ? { ...state, follow: false }
        : state;
    case "history_source": {
      if (!state.materialId || state.materialId === action.materialId) return state;
      const heldSource = state.pending
        ? state.pendingSource ?? { materialId: state.materialId, material: state.material }
        : null;
      return {
        ...state,
        materialId: action.materialId,
        material: action.material,
        presentation: action.presentation ?? state.presentation,
        follow: false,
        target: null,
        pendingSource: heldSource?.materialId === action.materialId ? null : heldSource,
      };
    }
    case "resume_follow": {
      if (!state.materialId) return state;
      const seq = state.seq + 1;
      const next = state.pending ?? state.target;
      const source = state.pending ? state.pendingSource : null;
      const resumed: DocumentSessionState = {
        ...state,
        seq,
        // A target held for another document switches to it now.
        ...(source
          ? { materialId: source.materialId, material: source.material }
          : {}),
        follow: true,
        userHidden: false,
        heldCount: 0,
        pending: null,
        pendingSource: null,
        pendingPresentation: null,
        target: next ? { ...next, nonce: seq } : null,
      };
      return state.pendingPresentation
        ? present(resumed, state.pendingPresentation)
        : resumed;
    }
    case "resume_carried":
      // Only into an untouched session: anything already applied is newer.
      // `reveal` restarts: the session was brought forward before the remount.
      return state === INITIAL_DOCUMENT_SESSION ? { ...action.session, reveal: 0 } : state;
    case "reset":
      return INITIAL_DOCUMENT_SESSION;
    default:
      return state;
  }
}

export function documentSessionReducer(
  state: DocumentSessionState,
  action: DocumentSessionAction,
): DocumentSessionState {
  const next = reduceActiveDocument(state, action);
  if (next === state || !next.materialId) return next;
  const materialId = next.materialId;
  const previous = next.opened[materialId];
  if (!hasDocumentTab(next)) {
    if (action.type !== "agent" || !previous) return next;
    const { [materialId]: _closed, ...opened } = next.opened;
    return { ...next, opened };
  }
  const presentation = isPanelPresentation(next.presentation) ? next.presentation : previous?.presentation ?? "focused";
  if (previous?.material === next.material && previous.presentation === presentation && previous.target === next.target) {
    return next;
  }
  return {
    ...next,
    opened: { ...next.opened, [materialId]: { material: next.material, presentation, target: next.target } },
  };
}

/**
 * The session as the last panel unmounted. The first reply's /chat ->
 * /chat/<id> hop remounts the page and its panel; a panel mounted again with
 * the same scope within `CARRY_MS` resumes it as it was (target, follow, held
 * target), so a goto that landed just before the hop is not lost and one held
 * for the user stays held. A later mount starts empty: reopening a chat moves
 * nothing. The only module state here; the reducer stays pure.
 */
export interface CarriedDocumentSession {
  scope: string;
  session: DocumentSessionState;
  /** The document tab was the panel's active tab. */
  shown: boolean;
}
const CARRY_MS = 2000;
let carried: (CarriedDocumentSession & { at: number }) | undefined;

export function carryDocumentSession(value: CarriedDocumentSession, now = Date.now()): void {
  carried = { ...value, at: now };
}

/** The carried session for *scope* if it is fresh; consumes nothing. */
export function resumableDocumentSession(
  scope: string,
  now = Date.now(),
): CarriedDocumentSession | undefined {
  return carried?.scope === scope && now - carried.at < CARRY_MS ? carried : undefined;
}

/** A panel mounted: whatever was carried has had its one chance. */
export function dropCarriedDocumentSession(): void {
  carried = undefined;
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
