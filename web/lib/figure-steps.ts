/**
 * Which step of a stepped figure to show, derived from the narration coordinator's
 * snapshot. Pure and read-only: nothing is written back to the coordinator, nothing
 * is persisted here, so stale work can never push a step into a figure.
 *
 * Rules (owner decisions of 2026-11-06):
 * - Steps follow narration only. One step per narrated unit.
 * - Not narrating this message (reading mode, audio off, another message, a new
 *   lesson): the complete figure, as the static slice draws it.
 * - Narrating this message: at least step 1 from the start; step k once unit k's
 *   clip has started (or is the active target). Progress is durable, so going back
 *   to an earlier unit never hides a later step, and a reload restores the step.
 * - Narration stopped or paused part-way: the current step stays.
 * - The last unit's clip completed: the complete figure.
 *
 * Structural type, not an import, so `lib/` keeps no dependency on the chat feature.
 */
export type NarrationView = Readonly<{
  batch: Readonly<{ messageId: string }> | null;
  homeTargets: readonly Readonly<{ key: string; source: Readonly<{ messageId: string; unitId: string }> }>[];
  progress: Readonly<Record<string, Readonly<{ state: string }> | undefined>>;
  target: Readonly<{ source: Readonly<{ messageId: string; unitId: string }> }> | null;
  phase: string;
}>;

/**
 * What a figure reads narration from: the chat's own coordinator, passed down as
 * the figure gate prop (present = figures on). Read-only by type.
 */
export type NarrationSource = Readonly<{
  subscribe: (listener: () => void) => () => void;
  getSnapshot: () => NarrationView | null;
}>;

const HEARD = new Set(["started", "completed", "uncertain"]);
const ACTIVE = new Set(["preparing", "narrating", "synthesizing", "ready", "playing"]);

/** `null` means the complete figure (no step, no highlight); otherwise a 1-based step. */
export function deriveFigureStep(
  stepUnitIds: readonly string[],
  messageId: string | null,
  view: NarrationView | null,
): number | null {
  if (!stepUnitIds.length || !view || !messageId || view.batch?.messageId !== messageId) return null;
  const keyFor = new Map(
    view.homeTargets.filter((t) => t.source.messageId === messageId).map((t) => [t.source.unitId, t.key] as const),
  );
  const stateOf = (unitId: string) => view.progress[keyFor.get(unitId) ?? ""]?.state;
  if (stateOf(stepUnitIds[stepUnitIds.length - 1]) === "completed") return null;
  const active = view.target?.source.messageId === messageId && ACTIVE.has(view.phase) ? view.target.source.unitId : null;
  let step = 1;
  stepUnitIds.forEach((unitId, index) => {
    if (HEARD.has(stateOf(unitId) ?? "") || unitId === active) step = Math.max(step, index + 1);
  });
  return step;
}
