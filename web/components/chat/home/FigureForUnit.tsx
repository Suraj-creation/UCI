"use client";

import { useCallback, useState, useSyncExternalStore } from "react";

import { type NarrationSource, type NarrationView, deriveFigureStep } from "@/lib/figure-steps";
import { type LessonUnit, sliceByCodePoints } from "@/lib/lesson-units";
import { type FigureRecord, validateLessonFigures } from "@/lib/lesson-figures";

import FigureView from "./FigureView";

/**
 * The lazily loaded half of the figure layer: validates the stored figures and
 * draws the one bound to this unit, or nothing. Loaded only when a settled
 * message with the flag on actually carries figures (see `LessonUnits`).
 */

// One validation per figure list: every unit of the message asks, only the first computes and logs.
const checked = new WeakMap<object, { content: string; units: readonly LessonUnit[]; accepted: FigureRecord[] }>();

function acceptedFigures(figures: object, content: string, units: readonly LessonUnit[]): FigureRecord[] {
  const hit = checked.get(figures);
  if (hit && hit.content === content && hit.units === units) return hit.accepted;
  const { accepted, rejected } = validateLessonFigures(figures, content, units);
  const dropped = rejected.filter((r) => r.reason.startsWith("steps_")).map((r) => r.reason);
  const refused = rejected.filter((r) => !r.reason.startsWith("steps_")).map((r) => r.reason);
  if (refused.length) console.info(`[lesson-figure] not shown: ${refused.join(",")}`);
  if (dropped.length) console.info(`[lesson-figure] steps dropped, shown complete: ${dropped.join(",")}`);
  checked.set(figures, { content, units, accepted });
  return accepted;
}

const warned = new WeakSet<object>(); // one log per narration source

/**
 * Reads narration state, or returns `fallback` when the read throws. Only the three
 * narration reads go through here (subscribe, getSnapshot, deriveFigureStep); the
 * drawing itself does not, so a genuine render error still reaches the figure boundary.
 */
function readNarration<T>(read: () => T, fallback: T, source: NarrationSource): T {
  try {
    return read();
  } catch (error) {
    if (!warned.has(source)) {
      warned.add(source);
      console.info("[lesson-figure] narration state unreadable, shown complete", error);
    }
    return fallback;
  }
}

/**
 * A figure with steps follows the narration of its message: it reads the
 * coordinator snapshot and never writes to it. The coordinator arrives as the
 * figure gate prop and the message id comes from the enclosing
 * `[data-chat-message-id]` element. Importing the coordinator's React context
 * here instead would cost the static `/chat` bundle about 184 bytes (measured),
 * more than its budget headroom.
 */
/** "Ask about this": the learner's question about one element, sent with its lesson unit. */
export type FigureAskHandler = (unit: LessonUnit, text: string, question: string) => void;

/**
 * Anchor an element's question to the unit that explains it: the unit of the step that
 * reveals it, or the figure's own unit. Its label is grounded in that unit's text, and the
 * unit text is the quote the existing Little Aven path grounds and anchors (`exploreLessonUnit`).
 */
function askFor(figure: FigureRecord, content: string, units: readonly LessonUnit[], onAsk?: FigureAskHandler) {
  if (!onAsk) return undefined;
  return (nodeId: string, question: string) => {
    const unitId = figure.plan.steps?.find((step) => step.reveal.includes(nodeId))?.unit_id ?? figure.unit_id;
    const unit = units.find((candidate) => candidate.id === unitId);
    if (unit) onAsk(unit, sliceByCodePoints(content, unit.start, unit.end), question);
  };
}

function SteppedFigure({ figure, source, ask }: { figure: FigureRecord; source: NarrationSource; ask?: (nodeId: string, question: string) => void }) {
  // A failed subscription cannot follow narration, so the figure stays complete.
  const [unsubscribable, setUnsubscribable] = useState(false);
  const subscribe = useCallback((onChange: () => void) => {
    const unsubscribe = readNarration<(() => void) | null>(() => source.subscribe(onChange), null, source);
    if (typeof unsubscribe === "function") return unsubscribe;
    setUnsubscribable(true);
    return () => undefined;
  }, [source]);
  // A throwing snapshot reads as "no narration" (the complete figure) until a later read succeeds.
  const getSnapshot = useCallback(() => readNarration<NarrationView | null>(() => source.getSnapshot(), null, source), [source]);
  const view = useSyncExternalStore(subscribe, getSnapshot, getSnapshot);
  const [messageId, setMessageId] = useState<string | null>(null);
  const figureRef = useCallback((element: HTMLElement | null) => {
    if (element) setMessageId(element.closest("[data-chat-message-id]")?.getAttribute("data-chat-message-id") ?? null);
  }, []);
  const stepUnitIds = (figure.plan.steps ?? []).map((step) => step.unit_id);
  const narrated = unsubscribable ? null : readNarration(() => deriveFigureStep(stepUnitIds, messageId, view), null, source);
  // A learner's own step (Previous/Next) holds until narration moves to another step;
  // it is view state only, never written to the coordinator or persisted.
  const [own, setOwn] = useState<{ base: number | null; step: number | null } | null>(null);
  const chosen = own && own.base === narrated ? own : null;
  return (
    <FigureView
      figure={figure}
      step={chosen ? chosen.step : narrated}
      // The learner pressed a control: announce the step even while a clip plays.
      announce={chosen !== null || view?.phase !== "playing"}
      figureRef={figureRef}
      onStep={(step) => setOwn({ base: narrated, step })}
      onAsk={ask}
    />
  );
}

export default function FigureForUnit({
  figures,
  content,
  units,
  unitId,
  source,
  onAsk,
}: {
  figures: object;
  content: string;
  units: readonly LessonUnit[];
  unitId: string;
  source: NarrationSource;
  /** Present only when the unit can be explored now (the same rule as "Explore this part"). */
  onAsk?: FigureAskHandler;
}) {
  const figure = acceptedFigures(figures, content, units).find((candidate) => candidate.unit_id === unitId);
  if (!figure) return null;
  const ask = askFor(figure, content, units, onAsk);
  return figure.plan.steps ? <SteppedFigure figure={figure} source={source} ask={ask} /> : <FigureView figure={figure} onAsk={ask} />;
}
