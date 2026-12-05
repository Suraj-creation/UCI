"use client";

import { Fragment, memo, useEffect, useMemo, useRef, useState, type MouseEvent } from "react";
import { useTranslation } from "react-i18next";

import MarkdownRenderer from "@/components/common/MarkdownRenderer";
import ModelThinkingCard from "@/components/common/ModelThinkingCard";
import { useReading } from "@/context/ReadingContext";
import type { StreamEvent } from "@/features/chat/model/protocol";
import {
  hasVisibleMarkdownContent,
  repairChineseEmphasis,
  repairMalformedStrongEmphasis,
  stripArtifactAnnotations,
} from "@/lib/markdown-display";
import {
  linkifyLocatorCitations,
  linkifyQualifiedCitations,
  verifiedCitationEvidence,
  verifiedReadingLocators,
} from "@/lib/reading-citations";
import type { ReaderGotoPayload } from "@/lib/reading-reader-action";
import { linkifyMediaTimestamps } from "@/lib/reading-media-citations";
import { parseModelThinkingSegments } from "@/lib/think-segments";
import { useSmoothStreamText } from "@/hooks/useSmoothStreamText";

interface AssistantResponseProps {
  content: string;
  className?: string;
  /**
   * When true, the renderer drives the visible text through a rAF
   * typewriter (``useSmoothStreamText``) so the markdown grows at a
   * steady, frame-aligned pace even when the upstream LLM emits
   * uneven chunks. Pass ``false`` for completed turns and any non-
   * streaming surface — the hook short-circuits to a pass-through
   * in that case.
   */
  isStreaming?: boolean;
  readingMaterialId?: string;
  readingMaterialRevision?: number;
  events?: StreamEvent[];
  turnId?: string;
  onOpenDocument?: (peek: ReaderGotoPayload, presentation: "focused") => void;
  variant?: "compact" | "prose";
  language?: string;
}

function AssistantResponseImpl({
  content,
  className = "text-[16px] leading-[1.75]",
  isStreaming = false,
  readingMaterialId,
  readingMaterialRevision,
  events,
  turnId,
  onOpenDocument,
  variant = "prose",
  language,
}: AssistantResponseProps) {
  const { t } = useTranslation();
  const displayContent = useSmoothStreamText(content, isStreaming);
  // A locator becomes interactive only when this turn's persisted reading-tool
  // events prove it belongs to the material that was open for the turn. The
  // currently open material is used only for an extra range check; it never
  // supplies identity for a historical answer.
  const { material } = useReading();
  const citationEvidence = useMemo(
    () => verifiedCitationEvidence(events, turnId, readingMaterialId, readingMaterialRevision),
    [events, turnId, readingMaterialId, readingMaterialRevision],
  );
  const verifiedLocators = useMemo(
    () =>
      verifiedReadingLocators(
        events,
        readingMaterialId,
        readingMaterialRevision,
      ),
    [events, readingMaterialId, readingMaterialRevision],
  );
  const citedContent = useMemo(() => {
    if (
      material?.unit === "segment" &&
      (!readingMaterialId || material.material_id === readingMaterialId) &&
      (!readingMaterialRevision ||
        material.revision === readingMaterialRevision)
    ) {
      return linkifyMediaTimestamps(displayContent);
    }
    const legacy = !citationEvidence.multiSource &&
      (verifiedLocators.size > 0 || (onOpenDocument && citationEvidence.pages.size > 0))
      ? linkifyLocatorCitations(displayContent, {
          materialId: readingMaterialId,
          materialRevision: readingMaterialRevision,
          allowedLocators: onOpenDocument ? [...verifiedLocators, ...citationEvidence.pages.keys()] : verifiedLocators,
          exactHrefs: onOpenDocument ? citationEvidence.pages : undefined,
          ...(material && material.material_id === readingMaterialId &&
          (!readingMaterialRevision ||
            material.revision === readingMaterialRevision)
            ? { maxLocator: material.unit_count }
            : {}),
        })
      : displayContent;
    return onOpenDocument ? linkifyQualifiedCitations(legacy, citationEvidence.qualified) : legacy;
  }, [
    displayContent,
    material,
    readingMaterialId,
    readingMaterialRevision,
    verifiedLocators,
    citationEvidence,
    onOpenDocument,
  ]);
  const request = useRef<AbortController | null>(null);
  const [citationStatus, setCitationStatus] = useState<string | null>(null);
  useEffect(() => () => request.current?.abort(), [turnId]);

  const openCitation = (event: MouseEvent<HTMLElement>) => {
    if (!onOpenDocument || event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const link = (event.target as HTMLElement | null)?.closest?.("a[href]");
    const href = link?.getAttribute("href");
    const passage = href && citationEvidence.targets.get(href);
    if (!passage) return;
    event.preventDefault();
    event.stopPropagation();
    const label = link?.textContent?.trim().toLowerCase();
    if (label && /^d\d+\s+p\./.test(label) && citationEvidence.qualified.get(label) !== href) return;

    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setCitationStatus(t("Checking passage…"));
    void import("@/lib/reading-activity-evidence").then(async ({ resolveVerifiedPassage }) => {
      const result = await resolveVerifiedPassage(passage, controller.signal);
      if (controller.signal.aborted) return;
      if (result.status === "current") {
        setCitationStatus(null);
        onOpenDocument(result.peek, "focused");
      } else {
        setCitationStatus(result.status === "stale"
          ? t("This document has changed since this passage was shown.")
          : result.status === "forbidden" ? t("This document is unavailable.") : t("This passage could not be found."));
      }
    }).catch(() => {
      if (!controller.signal.aborted) setCitationStatus(t("Could not open this passage. Try again."));
    });
  };
  const segments = useMemo(
    () => parseModelThinkingSegments(stripArtifactAnnotations(citedContent)),
    [citedContent],
  );

  // Decide whether the message has anything worth rendering. We consider both
  // ordinary markdown segments and model-thinking blocks: a turn that only
  // ever produced a <think> scratchpad should still render the collapsed card
  // instead of dropping the assistant bubble entirely.
  const hasRenderableSegment = useMemo(() => {
    return segments.some((segment) => {
      if (segment.kind === "think") return segment.content.trim().length > 0;
      return hasVisibleMarkdownContent(segment.content);
    });
  }, [segments]);

  if (!hasRenderableSegment) return null;

  // role="article" lets screen-reader users locate each assistant turn as a
  // structured landmark. aria-live="polite" + aria-atomic="false" announces
  // streamed-in content as the user pauses, without re-reading the whole
  // bubble each token. Together this is the minimal pattern that turns a
  // silent stream into an audible one.
  return (
    <div
      role="article"
      aria-live="polite"
      aria-atomic="false"
      className={className}
      onClickCapture={onOpenDocument ? openCitation : undefined}
    >
      {segments.map((segment, index) => {
        if (segment.kind === "think") {
          return (
            <ModelThinkingCard
              key={`think-${index}`}
              content={segment.content}
              closed={segment.closed}
            />
          );
        }
        const repairedContent = isStreaming
          ? repairMalformedStrongEmphasis(segment.content)
          : repairChineseEmphasis(
              repairMalformedStrongEmphasis(segment.content),
              language,
            );

        if (!hasVisibleMarkdownContent(repairedContent)) {
          return <Fragment key={`text-${index}`} />;
        }

        return (
          <MarkdownRenderer
            key={`text-${index}`}
            content={repairedContent}
            variant={variant}
            className="text-[var(--foreground)]"
          />
        );
      })}
      {citationStatus && <p role="status" className="mt-1 text-sm text-[var(--muted-foreground)]">{citationStatus}</p>}
    </div>
  );
}

// Memoize so completed messages don't re-parse markdown when an
// unrelated streaming sibling updates the parent — the streaming
// message gets a fresh ``msg.content`` per delta and re-renders
// naturally, but every other bubble keeps its previous render output.
const AssistantResponse = memo(AssistantResponseImpl);
AssistantResponse.displayName = "AssistantResponse";
export default AssistantResponse;
