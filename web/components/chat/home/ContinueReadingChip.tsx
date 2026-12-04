"use client";

import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { BookOpen, X } from "lucide-react";
import { useTranslation } from "react-i18next";

import {
  continueOffer,
  getContinuity,
  parseStoredDocument,
  subscribeContinuity,
} from "@/features/chat/model/document-continuity";
import { getMaterial } from "@/lib/reading-api";
import type { ReaderGotoPayload } from "@/lib/reading-reader-action";
import Tooltip from "@/shared/ui/Tooltip";

/**
 * "Continue reading <title> · p. N": on reopening a conversation whose user
 * left a document, one click reopens it where they were (their own page and
 * size). Never opens anything by itself, and goes away once a document is
 * open, the user closed it, or they dismiss it (for this visit: the stored
 * place is kept). Not offered for a material the user can no longer open or
 * one that is image-only. Lazy: the chat loads it only when the conversation
 * has a stored document.
 */
export default function ContinueReadingChip({
  sessionId,
  stored,
  onOpen,
}: {
  sessionId: string;
  /** `preferences.document_session` as loaded with the conversation. */
  stored: unknown;
  /** The panel's `openDocumentPeek`: a user open at the page and size. */
  onOpen: (peek: ReaderGotoPayload, presentation: "focused" | "workspace") => void;
}) {
  const { t } = useTranslation();
  const continuity = useSyncExternalStore(
    subscribeContinuity,
    () => getContinuity(sessionId),
    () => getContinuity(sessionId),
  );
  // What this page wrote since (a close clears it) is newer than what loaded.
  const record = useMemo(
    () =>
      continuity.written !== undefined
        ? continuity.written
        : parseStoredDocument(stored),
    [continuity.written, stored],
  );
  const materialId = record?.material_id ?? null;
  const [detail, setDetail] = useState<{ id: string; value: unknown } | null>(null);
  const [gone, setGone] = useState(false);

  useEffect(() => {
    if (!materialId) return;
    let cancelled = false;
    getMaterial(materialId).then(
      (value) => {
        if (!cancelled) setDetail({ id: materialId, value });
      },
      // No longer there, or not the user's to open: nothing to offer.
      () => {
        if (!cancelled) setDetail({ id: materialId, value: null });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [materialId]);

  const offer = useMemo(
    () =>
      record && detail?.id === record.material_id
        ? continueOffer(record, detail.value)
        : null,
    [record, detail],
  );
  if (!offer || continuity.open || gone) return null;

  const label = offer.page
    ? t("Continue reading {{title}} · p. {{page}}", { title: offer.title, page: offer.page })
    : t("Continue reading {{title}}", { title: offer.title });
  return (
    <div
      data-continue-reading-chip=""
      data-material-id={offer.materialId}
      data-page={offer.page || undefined}
      className="flex items-center gap-1.5 px-4 pt-3"
    >
      <button
        type="button"
        onClick={() => {
          setGone(true);
          onOpen(
            {
              reader_action: "goto",
              material_id: offer.materialId,
              locator: offer.locator,
              // A page, not a passage: nothing to search for or emphasise.
              verified: false,
              material: offer.material,
            },
            offer.presentation,
          );
        }}
        className="inline-flex min-h-8 min-w-0 max-w-full items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--background)] px-3 text-left text-[12.5px] font-medium text-[var(--foreground)] transition hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--ring)]"
      >
        <BookOpen size={13} className="shrink-0 text-[var(--primary)]" aria-hidden="true" />
        <span className="truncate">{label}</span>
      </button>
      <Tooltip label={t("Dismiss")}>
        <button
          type="button"
          aria-label={t("Dismiss")}
          onClick={() => setGone(true)}
          className="inline-flex size-6 shrink-0 items-center justify-center rounded-md text-[var(--muted-foreground)] transition hover:bg-[var(--muted)] hover:text-[var(--foreground)]"
        >
          <X size={12} />
        </button>
      </Tooltip>
    </div>
  );
}
