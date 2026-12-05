"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { READING_REVISION_MISMATCH, ReadingProvider, useReading, type ReadingViewportReporter } from "@/context/ReadingContext";
import {
  ReaderPane,
  type ReaderAskDetail,
} from "@/components/reading/ReaderPane";
import {
  normalizeReadingMaterialId,
  normalizeReadingMaterialRevision,
  setReadingAsk,
} from "@/lib/reading-turn-state";
import { labelFor, runsOfMaterial } from "@/lib/reading-page-labels";
import type { MaterialDetail } from "@/lib/reading-api";
import type {
  DrawReport,
  JumpRequest,
} from "@/components/reading/PdfDocumentView";
import type {
  DocumentSessionAction,
  DocumentSessionState,
} from "@/features/chat/model/document-session";

export interface ChatDocumentStageProps {
  session: DocumentSessionState;
  dispatch: (action: DocumentSessionAction) => void;
  /** Paint of the target's page, for the panel's draw receipts. */
  onDraw?: (report: DrawReport) => void;
  onUserOpen?: (material: MaterialDetail) => void;
  onUserPosition?: import("@/components/reading/ReaderPane").ReaderPaneProps["onUserPosition"];
  onViewport?: ReadingViewportReporter;
  /** The chat's session: "Ask about this" belongs to this conversation only. */
  sessionId?: string | null;
}

/**
 * The chat's document tab body: the Reading workspace's own reader, driven by
 * the chat document session (living document, Phase 1).
 *
 * Lazy-loaded by the side panel and mounted once per open document, so
 * focused, workspace and minimised only change the frame around it: the file
 * is not reloaded and the reader keeps its position. Its own
 * `ReadingProvider` keeps the chat's document apart from whatever the
 * workspace layout's reader holds.
 */
const discardViewport: ReadingViewportReporter = () => {};

export default function ChatDocumentStage(props: ChatDocumentStageProps) {
  // An asked passage belongs to the conversation it was asked in: dropped when
  // the conversation changes or the document tab goes. (The send also checks
  // the session, so a missed clear still cannot leak it.)
  const sessionId = props.sessionId ?? null;
  useEffect(() => () => setReadingAsk(null), [sessionId]);
  return (
    <ReadingProvider onViewport={props.onViewport ?? discardViewport}>
      <Stage {...props} />
    </ReadingProvider>
  );
}

function Stage({ session, dispatch, onDraw, sessionId, onUserPosition, onUserOpen }: ChatDocumentStageProps) {
  const { t } = useTranslation();
  const { material, loading, error, openMaterial } = useReading();
  const materialId = session.materialId;
  const target = session.target;
  const [releasedRevisionNonce, setReleasedRevisionNonce] = useState<number>();
  const revisionNonce = target?.expectedRevision !== undefined ? target.nonce : undefined;
  const targetReleased = revisionNonce !== undefined && revisionNonce === releasedRevisionNonce;
  const expectedRevision = targetReleased ? undefined : target?.expectedRevision;
  const isCurrentMaterial = material?.material_id === materialId &&
    (expectedRevision === undefined || material.revision === expectedRevision);
  const loadMaterial = useCallback(() => {
    if (materialId) void openMaterial(materialId, expectedRevision);
  }, [materialId, expectedRevision, openMaterial]);

  // "Ask about this": the passage waits above the chat composer (the chip)
  // and goes with the next chat turn as the selection, with this document
  // named explicitly. The words are the document's own; the server wraps them
  // as untrusted quoted text.
  const onAsk = useCallback(
    (detail: ReaderAskDetail) => {
      const selection = detail.quote.trim();
      const id = normalizeReadingMaterialId(material?.material_id);
      if (!material || !id || !selection || !sessionId) return;
      const locator = detail.locator > 0 ? Math.floor(detail.locator) : 0;
      const revision = normalizeReadingMaterialRevision(material.revision);
      setReadingAsk({
        sessionId,
        page:
          locator && material.unit === "page"
            ? labelFor(runsOfMaterial(material), locator) || String(locator)
            : "",
        fields: {
          reading_material_id: id,
          ...(revision ? { reading_material_revision: revision } : {}),
          reading_viewport: { ...(locator ? { locator } : {}), selection },
        },
      });
    },
    [material, sessionId],
  );

  useEffect(() => {
    if (!isCurrentMaterial || (expectedRevision !== undefined && loading)) loadMaterial();
    // The open is keyed on the requested source. The loaded material can be
    // reused only if an in-flight open cannot replace it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadMaterial]);

  useEffect(() => {
    if (material && isCurrentMaterial) onUserOpen?.(material);
  }, [material, isCurrentMaterial, target?.nonce, onUserOpen]);
  const externalJump = useMemo<JumpRequest | null>(
    () =>
      target && !targetReleased
        ? {
            locator: target.locator,
            nonce: target.nonce,
            emphasis: target.emphasis,
            ...(target.quote ? { quote: target.quote } : {}),
            ...(target.zoom ? { zoom: target.zoom } : {}),
            ...(target.verified !== undefined
              ? { verified: target.verified }
              : {}),
            ...(target.rects ? { rects: target.rects } : {}),
            ...(target.continuation
              ? { continuation: target.continuation }
              : {}),
            // The anchor id is the target id the receipts are keyed by.
            ...(target.evidenceId ? { targetId: target.evidenceId } : {}),
          }
        : null,
    [target, targetReleased],
  );

  // The latest target held while the user is in control, for the reader's
  // "Found on p. N · Show (n)" chip. The open document's printed labels and
  // unit describe only a target on it: one held for another source (whose
  // labels are not loaded) is named by its PDF page.
  const pending = session.pending;
  const heldElsewhere = Boolean(session.pendingSource);
  const heldCount = session.heldCount;
  const held = useMemo(() => {
    if (!pending) return null;
    const own = !heldElsewhere && material?.material_id === materialId ? material : null;
    const unit = own?.unit;
    const label = unit === "page" ? labelFor(runsOfMaterial(own), pending.locator) : "";
    return {
      page: label || String(pending.locator),
      count: Math.max(1, heldCount),
      ...(unit && unit !== "page" ? { unit } : {}),
    };
  }, [pending, heldElsewhere, heldCount, material, materialId]);

  const onHistorySource = useCallback((book: MaterialDetail, locator: number) => {
    dispatch({
      type: "history_source",
      materialId: book.material_id,
      material: { title: book.title, filename: book.filename, kind: book.render_mode, unit_count: book.unit_count },
      revision: book.revision,
      locator,
    });
  }, [dispatch]);
  const guided = useMemo(
    () =>
      materialId
        ? {
            materialId,
            follow: session.follow,
            held,
            onFollowChange: (next: boolean) =>
              dispatch({ type: next ? "resume_follow" : "user_navigated" }),
            onUserNavigate: (historyMaterialId = materialId) => {
              if (historyMaterialId === materialId && revisionNonce !== undefined && isCurrentMaterial) {
                setReleasedRevisionNonce(revisionNonce);
              }
              dispatch({ type: "user_navigated" });
            },
            onHistorySource,
          }
        : undefined,
    [materialId, session.follow, held, revisionNonce, isCurrentMaterial, dispatch, onHistorySource],
  );

  if (!materialId) return null;
  const waitingForRevision = expectedRevision !== undefined && !isCurrentMaterial;
  const initialOpen = !material && !loading && !error;
  let placeholder = null;
  if (waitingForRevision && !loading && error) {
    const changed = error === READING_REVISION_MISMATCH;
    placeholder = (
      <div className="flex h-full flex-col items-center justify-center gap-2 px-6 text-center text-xs text-[var(--muted-foreground)]">
        <p role="alert">{changed ? t("This document has changed.") : t("Could not open document. Try again.")}</p>
        {!changed && (
          <button type="button" onClick={loadMaterial} className="min-h-11 px-3 font-medium text-[var(--primary)] underline focus-visible:outline-2 focus-visible:outline-[var(--ring)]">
            {t("Retry")}
          </button>
        )}
      </div>
    );
  } else if (waitingForRevision || initialOpen) {
    placeholder = (
      <div role="status" aria-label={t("Opening document…")} className="flex h-full items-center justify-center">
        <Loader2
          aria-hidden="true"
          className="h-5 w-5 animate-spin text-[var(--muted-foreground)]"
        />
      </div>
    );
  }
  return (
    <div className="h-full">
      {placeholder}
      <div hidden={placeholder !== null} className="h-full">
        <ReaderPane
          onClose={() => dispatch({ type: "present", presentation: "closed" })}
          sessionId={null}
          externalJump={waitingForRevision ? null : externalJump}
          ownAnnotationList={false}
          guided={guided}
          onUserPosition={onUserPosition}
          onDraw={onDraw}
          onAsk={onAsk}
        />
      </div>
    </div>
  );
}
