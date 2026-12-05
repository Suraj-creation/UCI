"use client";

import {
  Component,
  type KeyboardEvent,
  type ReactNode,
  Suspense,
  lazy,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { GraduationCap } from "lucide-react";
import { useTranslation } from "react-i18next";

import AssistantResponse from "@/components/common/AssistantResponse";
import type { NarrationSource } from "@/lib/figure-steps";
import type { StreamEvent } from "@/features/chat/model/protocol";
import {
  type LessonUnit,
  type LessonUnitsMeta,
  lessonUnitsMetadata,
  reconcileUnits,
  sliceByCodePoints,
  validateLessonUnits,
} from "@/lib/lesson-units";
import { normalizeMarkdownForDisplay } from "@/lib/markdown-display";
import Tooltip from "@/shared/ui/Tooltip";

// The figure validator and drawing code load on demand: a lesson without a
// figure never fetches them. Plain React.lazy (not next/dynamic) so a failed
// load behaves the same under every Next flavour: it rejects at render time and
// the figure's own boundary, which must sit here outside the lazy module, drops it.
const FigureForUnit = lazy(() => import("./FigureForUnit"));

export interface LessonUnitsProps {
  /** Raw stored (or live) text. Unit spans index this, never the display text. */
  rawContent: string;
  /** Display text, rendered whole whenever units cannot be used. */
  content: string;
  lessonUnits?: LessonUnitsMeta;
  /** Raw stored `metadata.lesson_figures`; untrusted until validated here. */
  lessonFigures?: unknown;
  /**
   * Present only while the server flag `lesson_experience.figures` and the reader
   * are on: the narration coordinator a stepped figure follows. Absent or false,
   * no figure is read, loaded or drawn.
   */
  figureSource?: NarrationSource | false;
  streaming: boolean;
  /** Called for settled, non-`next` units only. */
  /** `question` is set by a figure's "Ask about this": the learner's own question about that unit. */
  onExplore?: (unit: LessonUnit, text: string, question?: string) => void;
  /** Runs after a successful commit of authoritative, settled concept units. */
  onDisplayed?: (units: readonly LessonUnit[]) => void;
  /** Why explore is unavailable right now (shown on the disabled button). */
  exploreDisabledReason?: string;
  /** Text size/leading for each rendered unit; the chat default when omitted. */
  className?: string;
  language?: string;
  events?: StreamEvent[];
  readingMaterialId?: string;
  readingMaterialRevision?: number;
  turnId?: string;
  onOpenDocument?: React.ComponentProps<typeof AssistantResponse>["onOpenDocument"];
}

type Plan = {
  units: LessonUnit[] | null;
  provisional: boolean;
  /** Settled units differ from what was on screen: remount instead of reuse. */
  rebuilt: boolean;
  reason: string | null;
};

function WholeMessage({ content, streaming, ...rest }: LessonUnitsProps) {
  return (
    <AssistantResponse
      content={content}
      isStreaming={streaming}
      className={rest.className}
      language={rest.language}
      events={rest.events}
      readingMaterialId={rest.readingMaterialId}
      readingMaterialRevision={rest.readingMaterialRevision}
      turnId={rest.turnId}
      onOpenDocument={rest.onOpenDocument}
    />
  );
}

class UnitsBoundary extends Component<
  { fallback: ReactNode; children: ReactNode; log?: string },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: unknown) {
    console.info(this.props.log ?? "[lesson-units] render failed, showing the whole message", error);
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

function LessonUnitsBody(props: LessonUnitsProps) {
  const { rawContent, lessonUnits, streaming, onExplore, onDisplayed, exploreDisabledReason } = props;
  const { t } = useTranslation();
  const rootRef = useRef<HTMLDivElement>(null);
  const focusOffsetRef = useRef<number | null>(null);
  const loggedRef = useRef<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);

  const provisional = useMemo(() => lessonUnitsMetadata(rawContent), [rawContent]);
  const plan = useMemo<Plan>(() => {
    if (streaming && rawContent.includes("<think")) {
      return { units: null, provisional: true, rebuilt: false, reason: "think_tags" };
    }
    if (!streaming && lessonUnits) {
      const valid = validateLessonUnits(lessonUnits, rawContent);
      if (!valid.ok) {
        return { units: null, provisional: false, rebuilt: false, reason: valid.reason };
      }
      const match =
        provisional.status === "ok" && reconcileUnits(provisional.units, valid.units) === "match";
      return { units: valid.units, provisional: false, rebuilt: !match, reason: null };
    }
    if (provisional.status !== "ok") {
      return { units: null, provisional: true, rebuilt: false, reason: provisional.reason };
    }
    return { units: provisional.units, provisional: true, rebuilt: false, reason: null };
  }, [streaming, rawContent, lessonUnits, provisional]);

  useEffect(() => {
    if (!plan.reason || loggedRef.current === plan.reason) return;
    loggedRef.current = plan.reason;
    console.info(`[lesson-units] rendering the whole message: ${plan.reason}`);
  }, [plan.reason]);

  const units = plan.units;
  useEffect(() => {
    if (!streaming && !plan.provisional && units && rootRef.current?.isConnected) {
      const concepts = units.filter(unit => unit.kind !== "next");
      if (concepts.length) onDisplayed?.(concepts);
    }
  }, [streaming, plan.provisional, units, onDisplayed]);
  // Figures: flag on, message settled, units authoritative, and a non-empty list
  // stored. Anything else (flag off, no record) mounts nothing and loads nothing;
  // a rejected record draws nothing (see `FigureForUnit`) and the unit is unchanged.
  const { lessonFigures, figureSource } = props;
  const figureList =
    figureSource && !streaming && !plan.provisional && Array.isArray(lessonFigures) && lessonFigures.length
      ? lessonFigures
      : null;
  const unitElement = (index: number) =>
    rootRef.current?.querySelector<HTMLElement>(`[data-unit-index="${index}"]`) ?? null;

  // On a rebuild the unit boundaries move: if focus was in a unit, follow its
  // code-point offset to the settled unit that now holds it.
  useLayoutEffect(() => {
    const offset = focusOffsetRef.current;
    if (offset == null || !units || plan.provisional || !plan.rebuilt) return;
    const active = document.activeElement;
    if (active && active !== document.body && !rootRef.current?.contains(active)) return;
    const index = units.findIndex((unit) => offset >= unit.start && offset < unit.end);
    const target = index >= 0 ? unitElement(index) : rootRef.current;
    focusOffsetRef.current = index >= 0 ? units[index].start : null;
    if (target && target !== active) target.focus();
  }, [units, plan.provisional, plan.rebuilt]);

  if (!units) return <WholeMessage {...props} />;

  const reason = streaming ? t("Available when this part finishes") : exploreDisabledReason;
  const canExplore = !reason && !plan.provisional && Boolean(onExplore);
  // Ordinal keys, also on a rebuild: units keep their DOM nodes, so unchanged
  // units keep their text (and any selection in it) and the browser's scroll
  // anchoring keeps the viewport steady while the boundaries move.
  const keyFor = (_unit: LessonUnit, index: number) => `u-${index}`;
  const active = Math.min(activeIndex, units.length - 1);

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>, index: number, unit: LessonUnit, text: string) => {
    if (event.target !== event.currentTarget) return;
    const move = event.key === "ArrowDown" ? 1 : event.key === "ArrowUp" ? -1 : 0;
    if (move) {
      const target = unitElement(index + move);
      if (!target) return;
      event.preventDefault();
      target.focus();
    } else if (event.key === "Enter" && canExplore && unit.kind !== "next") {
      event.preventDefault();
      onExplore?.(unit, text);
    }
  };

  return (
    <div
      ref={rootRef}
      tabIndex={-1}
      data-lesson-units={plan.provisional ? "provisional" : "settled"}
      className="outline-none"
      onBlur={(event) => {
        const next = event.relatedTarget as Node | null;
        if (next && !rootRef.current?.contains(next)) focusOffsetRef.current = null;
      }}
    >
      {units.map((unit, index) => {
        const text = sliceByCodePoints(rawContent, unit.start, unit.end);
        const showButton = unit.kind !== "next" && Boolean(onExplore) && (Boolean(reason) || canExplore);
        return (
          <div
            key={keyFor(unit, index)}
            data-unit-id={unit.id}
            data-unit-kind={unit.kind}
            data-unit-index={index}
            tabIndex={index === active ? 0 : -1}
            onFocus={(event) => {
              if (event.target !== event.currentTarget) return;
              setActiveIndex(index);
              focusOffsetRef.current = unit.start;
            }}
            onKeyDown={(event) => onKeyDown(event, index, unit, text)}
            className="group/unit relative rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]/40"
          >
            <AssistantResponse
              content={normalizeMarkdownForDisplay(text)}
              isStreaming={streaming && index === units.length - 1}
              className={props.className}
              language={props.language}
              events={props.events}
              readingMaterialId={props.readingMaterialId}
              readingMaterialRevision={props.readingMaterialRevision}
              turnId={props.turnId}
              onOpenDocument={props.onOpenDocument}
            />
            {figureList ? (
              // No space is reserved: a figure may move the text below it when it arrives.
              // A `next` unit never has one (the validator refuses it), so it mounts nothing visible.
              <UnitsBoundary fallback={null} log="[lesson-figure] render_failed">
                <Suspense fallback={null}>
                  <FigureForUnit figures={figureList} content={rawContent} units={units} unitId={unit.id} source={figureSource as NarrationSource} onAsk={canExplore ? onExplore : undefined} />
                </Suspense>
              </UnitsBoundary>
            ) : null}
            {showButton ? (
              <Tooltip label={reason || t("Explore this part")} side="top">
                <button
                  type="button"
                  tabIndex={-1}
                  aria-label={reason || t("Explore this part")}
                  aria-disabled={!canExplore}
                  onClick={() => {
                    if (canExplore) onExplore?.(unit, text);
                  }}
                  className="absolute right-0 top-0 inline-flex h-7 w-7 items-center justify-center rounded-lg border border-[var(--border)] bg-[var(--background)] text-[var(--muted-foreground)] opacity-0 shadow-sm transition hover:text-[var(--foreground)] focus-visible:opacity-100 group-focus-within/unit:opacity-100 group-hover/unit:opacity-100 aria-disabled:cursor-not-allowed aria-disabled:text-[var(--muted-foreground)]/50"
                >
                  <GraduationCap size={14} strokeWidth={1.8} />
                </button>
              </Tooltip>
            ) : null}
          </div>
        );
      })}
    </div>
  );
}

/** Renders an assistant answer as instructional units; the whole message on any doubt. */
export default function LessonUnits(props: LessonUnitsProps) {
  return (
    <UnitsBoundary fallback={<WholeMessage {...props} />}>
      <LessonUnitsBody {...props} />
    </UnitsBoundary>
  );
}
