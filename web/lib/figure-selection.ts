/** Marks the figure root so a text selection that touches it never opens the tutor popover. */
export const FIGURE_SELECTION_IGNORE = "data-selection-ignore";

/**
 * True when `range` starts in, ends in or spans a figure. Figure text is not
 * part of the stored lesson text, so the server could not ground a question on
 * it; the learner can still select and copy it as usual. Kept apart from the
 * validator so the static chat bundle does not carry the validator.
 */
export function selectionTouchesFigure(range: Range, container: ParentNode): boolean {
  return Array.from(container.querySelectorAll(`[${FIGURE_SELECTION_IGNORE}]`)).some((element) =>
    range.intersectsNode(element),
  );
}
