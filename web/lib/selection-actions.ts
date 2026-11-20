/**
 * Learning actions offered on a selection (spec/egm/concepts_brief.md, Slice 2).
 *
 * The server owns what each action asks of the model
 * (deeptutor/services/session/selection_actions.py); the browser only picks
 * which ids to show for a selection, from the ids the server says it accepts.
 */

export type SelectionActionId = "explain" | "simplify" | "example" | "analogy" | "derive";

/** i18n keys: short menu label and the name shown on the answer window. */
export const SELECTION_ACTION_LABELS: Record<SelectionActionId, string> = {
  explain: "Explain",
  simplify: "Simplify",
  example: "Example",
  analogy: "Analogy",
  derive: "Derive step by step",
};

/**
 * i18n keys for the learner's message in the thread. They match the labels the
 * server stores for the turn, so the live thread and a reloaded one agree.
 */
export const SELECTION_ACTION_REQUESTS: Record<SelectionActionId, string> = {
  explain: "Explain this",
  simplify: "Simplify this",
  example: "Give an example",
  analogy: "Give an analogy",
  derive: "Derive step by step",
};

const PHRASE_MAX_WORDS = 6;

/**
 * Same rule as the server's `_selected_latex_body`: a whole `$...$` or
 * `$$...$$` selection whose body looks like maths. Derive is offered only then.
 */
export function isWholeFormula(selectedText: string): boolean {
  const match = /^\$\$([\s\S]+?)\$\$$|^\$([\s\S]+?)\$$/.exec(selectedText.trim());
  if (!match) return false;
  const body = (match[1] ?? match[2] ?? "").split(/\s+/).join(" ").trim();
  return Boolean(body) && /\\[A-Za-z]+|[_^=+*/<>-]/.test(body);
}

/** Ordered actions for this selection, limited to what the server accepts. */
export function selectionActionsFor(
  selectedText: string,
  available: readonly string[],
): SelectionActionId[] {
  const text = selectedText.trim();
  let order: SelectionActionId[];
  if (isWholeFormula(text)) {
    order = ["derive", "explain", "example", "simplify", "analogy"];
  } else if (text.split(/\s+/).length <= PHRASE_MAX_WORDS) {
    order = ["explain", "example", "analogy", "simplify"];
  } else {
    order = ["explain", "simplify", "example", "analogy"];
  }
  return order.filter((id) => available.includes(id));
}
