"use client";

import { useEffect, useMemo } from "react";
import { Loader2 } from "lucide-react";
import { ReadingProvider, useReading } from "@/context/ReadingContext";
import { ReaderPane } from "@/components/reading/ReaderPane";
import { setReadingMaterial } from "@/lib/reading-turn-state";
import { labelFor, runsOfMaterial } from "@/lib/reading-page-labels";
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
export default function ChatDocumentStage(props: ChatDocumentStageProps) {
  // The nested provider mirrors its document into the module-level turn
  // state. Clear it on the way out so a later Reading-workspace turn is not
  // sent with the chat's document attached.
  useEffect(() => () => setReadingMaterial(null), []);
  return (
    <ReadingProvider>
      <Stage {...props} />
    </ReadingProvider>
  );
}

function Stage({ session, dispatch, onDraw }: ChatDocumentStageProps) {
  const { material, loading, error, openMaterial } = useReading();
  const materialId = session.materialId;

  useEffect(() => {
    if (!materialId || material?.material_id === materialId) return;
    void openMaterial(materialId);
    // `material` is read only to skip a redundant open; opening is keyed on
    // the session's document.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [materialId, openMaterial]);

  const target = session.target;
  const externalJump = useMemo<JumpRequest | null>(
    () =>
      target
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
    [target],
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

  const guided = useMemo(
    () =>
      materialId
        ? {
            materialId,
            follow: session.follow,
            held,
            onFollowChange: (next: boolean) =>
              dispatch({ type: next ? "resume_follow" : "user_navigated" }),
            onUserNavigate: () => dispatch({ type: "user_navigated" }),
          }
        : undefined,
    [materialId, session.follow, held, dispatch],
  );

  if (!materialId) return null;
  // Until the first open starts, the pane would read "could not be opened".
  if (!material && !loading && !error) {
    return (
      <div role="status" className="flex h-full items-center justify-center">
        <Loader2
          aria-hidden="true"
          className="h-5 w-5 animate-spin text-[var(--muted-foreground)]"
        />
      </div>
    );
  }
  return (
    <div className="h-full">
      <ReaderPane
        onClose={() => dispatch({ type: "present", presentation: "closed" })}
        sessionId={null}
        externalJump={externalJump}
        ownAnnotationList={false}
        guided={guided}
        onDraw={onDraw}
      />
    </div>
  );
}
