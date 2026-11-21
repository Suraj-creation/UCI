import { sliceByCodePoints, unitHash, validateLessonUnits } from "./lesson-units";

const MAX_SELECTED_TEXT_LENGTH = 12_000;
const MAX_SOURCE_MESSAGE_LENGTH = 24_000;
/** The server stores at most this many characters of the quote. */
const MAX_ANCHOR_QUOTE_LENGTH = 500;

export interface SelectionTutorContext {
  selectedText: string;
  parentSessionId: string | null;
  sourceMessageId: number | null;
  sourceMessageText: string;
  sourceMessageRole: "user" | "assistant" | "system";
  /** Optional unit anchor; absent for free selections. */
  unitContract?: string | null;
  unitId?: string | null;
  unitHash?: string | null;
}

/** A containing unit is context only when both endpoints are in the same
 * authoritative rendered unit. Cross-unit/provisional selections stay quotes. */
export function verifiedSelectionUnit(range: Range, rawContent: string, metadata: unknown):
  Pick<SelectionTutorContext, "unitContract" | "unitId" | "unitHash"> {
  const host = (node: Node) => (node.nodeType === Node.ELEMENT_NODE ? node as Element : node.parentElement)?.closest<HTMLElement>("[data-unit-id]");
  const start = host(range.startContainer), end = host(range.endContainer);
  if (!start || start !== end) return {};
  const validated = validateLessonUnits(metadata, rawContent);
  if (!validated.ok) return {};
  const unit = validated.units.find(item => item.id === start.dataset.unitId && item.kind !== "next");
  return unit ? { unitContract: "lu1", unitId: unit.id, unitHash: unitHash(sliceByCodePoints(rawContent, unit.start, unit.end)) } : {};
}

/** Collapse selection-only whitespace while preserving paragraph breaks. */
export function normalizeSelectedText(value: string): string {
  return value
    .replace(/\r\n?/g, "\n")
    .replace(/[\t\f\v ]+/g, " ")
    .replace(/ *\n */g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim()
    .slice(0, MAX_SELECTED_TEXT_LENGTH);
}

/** Keep Markdown/code layout intact while bounding the containing message. */
export function normalizeSourceMessageText(value: string): string {
  return value
    .replace(/\r\n?/g, "\n")
    .trim()
    .slice(0, MAX_SOURCE_MESSAGE_LENGTH);
}

/** Small deterministic id so selecting the same passage reuses its tutor tab. */
export function selectionTutorKey(
  selectedText: string,
  parentSessionId: string | null,
  sourceMessageId: number | null = null,
  unitId: string | null = null,
): string {
  let hash = 2166136261;
  const source = `${parentSessionId ?? "draft"}\u0000${sourceMessageId ?? "live"}\u0000${selectedText}${unitId ? `\u0000${unitId}` : ""}`;
  for (let i = 0; i < source.length; i += 1) {
    hash ^= source.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return `selection-tutor:${parentSessionId ?? "draft"}:${(hash >>> 0).toString(36)}`;
}

/**
 * `action` is a learning-action id (lib/selection-actions). It is not part of
 * the tab key: every action on a passage runs in that passage's one thread.
 */
export function buildSelectionTutorConfig(
  context: SelectionTutorContext,
  action?: string,
): Record<string, unknown> {
  return {
    selection_tutor_context: {
      ...(action ? { action } : {}),
      selected_text: normalizeSelectedText(context.selectedText),
      parent_session_id: context.parentSessionId ?? "",
      source_message_id: context.sourceMessageId,
      source_message_text: normalizeSourceMessageText(
        context.sourceMessageText,
      ),
      source_message_role: context.sourceMessageRole,
      ...(context.unitContract ? { unit_contract: context.unitContract } : {}),
      ...(context.unitId ? { unit_id: context.unitId } : {}),
      ...(context.unitHash ? { unit_hash: context.unitHash } : {}),
    },
  };
}

/** The existing thread for this selection, so reopening never creates a duplicate child. */
export function findExplorationForSelection<
  T extends {
    anchor: {
      source_message_id: number | null;
      quote: string;
      unit_id: string | null;
    };
  },
>(
  explorations: T[],
  selection: { selectedText: string; sourceMessageId: number | null; unitId?: string | null },
): T | undefined {
  const quote = normalizeSelectedText(selection.selectedText).slice(
    0,
    MAX_ANCHOR_QUOTE_LENGTH,
  );
  return explorations.find(
    ({ anchor }) =>
      anchor.source_message_id === selection.sourceMessageId &&
      anchor.quote === quote &&
      (anchor.unit_id ?? null) === (selection.unitId ?? null),
  );
}

/** Wrap KaTeX's raw TeX annotation in the Markdown math delimiters we store. */
export function wrapLatexSource(tex: string, display: boolean): string {
  const body = tex.trim();
  if (!body) return "";
  return display ? `$$${body}$$` : `$${body}$`;
}

/** Read the original TeX embedded by KaTeX's default htmlAndMathml output. */
export function extractTexAnnotation(root: ParentNode): string | null {
  const annotation = root.querySelector(
    'annotation[encoding="application/x-tex"]',
  );
  const text = annotation?.textContent?.trim() ?? "";
  return text || null;
}

/** Test helper for the annotation emitted by KaTeX renderToString. */
export function extractTexAnnotationFromHtml(html: string): string | null {
  const match = html.match(
    /<annotation\b[^>]*\bencoding\s*=\s*["']application\/x-tex["'][^>]*>([\s\S]*?)<\/annotation>/i,
  );
  if (!match) return null;
  return decodeXmlText(match[1]).trim() || null;
}

/**
 * Prefer original LaTeX over rendered KaTeX glyphs in a DOM selection.
 * Rendered Unicode cannot be grounded reliably against stored Markdown.
 */
export function textFromDomSelection(selection: Selection | null): string {
  if (!selection || selection.isCollapsed || selection.rangeCount === 0) {
    return "";
  }
  return normalizeSelectedText(
    rewriteRangePreferringKatexLatex(selection.getRangeAt(0)),
  );
}

function rewriteRangePreferringKatexLatex(range: Range): string {
  const roots = intersectingKatexRoots(range);
  if (roots.length === 0) return range.toString();

  if (roots.length === 1) {
    const root = roots[0];
    const start = nodeElement(range.startContainer);
    const end = nodeElement(range.endContainer);
    if (start && end && root.contains(start) && root.contains(end)) {
      const tex = extractTexAnnotation(root);
      if (tex) return wrapLatexSource(tex, isDisplayKatex(root));
    }
  }

  const holder = document.createElement("div");
  holder.appendChild(range.cloneContents());
  const cloned = Array.from(
    holder.querySelectorAll(".katex-display, .katex"),
  ).filter(
    (element) =>
      !(
        element.classList.contains("katex") && element.closest(".katex-display")
      ),
  );

  cloned.forEach((element, index) => {
    const live = roots[index] ?? null;
    const tex =
      (live ? extractTexAnnotation(live) : null) ||
      extractTexAnnotation(element);
    if (!tex) return;
    element.replaceWith(
      document.createTextNode(
        wrapLatexSource(tex, isDisplayKatex(live ?? element)),
      ),
    );
  });

  return holder.textContent ?? range.toString();
}

function intersectingKatexRoots(range: Range): Element[] {
  const scope = nodeElement(range.commonAncestorContainer);
  if (!scope) return [];
  const searchRoot =
    scope.closest("[data-chat-message-id], .md-renderer, .prose") ?? scope;
  return Array.from(
    searchRoot.querySelectorAll(".katex-display, .katex"),
  ).filter((element) => {
    if (
      element.classList.contains("katex") &&
      element.closest(".katex-display")
    ) {
      return false;
    }
    try {
      return range.intersectsNode(element);
    } catch {
      return false;
    }
  });
}

function isDisplayKatex(root: Element): boolean {
  return (
    root.classList.contains("katex-display") ||
    Boolean(root.closest(".katex-display"))
  );
}

function nodeElement(node: Node): Element | null {
  return node.nodeType === Node.ELEMENT_NODE
    ? (node as Element)
    : node.parentElement;
}

function decodeXmlText(value: string): string {
  return value
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&amp;/g, "&");
}
