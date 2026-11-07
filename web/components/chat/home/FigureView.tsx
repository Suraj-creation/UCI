"use client";

import { type Ref, useId, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import {
  BOX_H,
  BOX_W,
  LINE_H,
  type LanesLayout,
  figureTextLines,
  lanesTextLines,
  layoutFigure,
  layoutLanes,
  nodeOutline,
} from "@/lib/figure-layout";
import { type FigureRecord, type FigureRole, LANES_TEMPLATE } from "@/lib/lesson-figures";

/**
 * One `process_flow_v1` or `sequence_lanes_v1` figure, loaded on demand through `FigureForUnit`.
 * The record has already passed `validateLessonFigures`; this component only
 * draws it. Every string comes from the plan (the lesson's own words) or from
 * the `t()` frame, and is rendered as a text node, never as markup.
 *
 * `step` (1-based) draws a stepped figure part-way: the nodes revealed by steps
 * 1..step, the edges between them, and step `step`'s highlights. `null` or no
 * steps draws the complete figure exactly as the static slice does. Positions
 * always come from the complete plan, so revealing a step moves nothing. For a
 * `sequence_lanes_v1` figure a step reveals whole messages; the lanes are always drawn.
 */
export default function FigureView({
  figure,
  step = null,
  announce = true,
  figureRef,
  onStep,
  onAsk,
}: {
  figure: FigureRecord;
  step?: number | null;
  /** False while a narration clip is playing, so the step status does not talk over it. */
  announce?: boolean;
  figureRef?: Ref<HTMLElement>;
  /** Learner step controls (stepped figures only): a 1-based step, or `null` for the complete figure. */
  onStep?: (step: number | null) => void;
  /** "Ask about this" (O14 option 1): the element asked about and the learner's question, already
   *  framed with the element's name and the step shown. Absent: no Ask control renders. */
  onAsk?: (nodeId: string, question: string) => void;
}) {
  const { t, i18n } = useTranslation();
  const id = useId();
  const lanesPlan = figure.template === LANES_TEMPLATE ? figure.plan : null;
  const flowPlan = figure.template === LANES_TEMPLATE ? null : figure.plan;
  const layout = flowPlan ? layoutFigure(flowPlan) : null;
  const lanesLayout = lanesPlan ? layoutLanes(lanesPlan) : null;
  const size = (layout ?? lanesLayout) as { width: number; height: number };
  const steps = figure.plan.steps;
  const stepped = steps && step !== null ? Math.min(Math.max(step, 1), steps.length) : null;
  const shown =
    steps && stepped !== null ? new Set(steps.slice(0, stepped).flatMap((s) => s.reveal)) : null;
  const highlighted = new Set(steps && stepped !== null ? steps[stepped - 1].highlight : []);
  const visible = (itemId: string) => !shown || shown.has(itemId);
  const shownPlan = flowPlan && shown
    ? {
        nodes: flowPlan.nodes.filter((node) => visible(node.id)),
        edges: flowPlan.edges.filter((edge) => visible(edge.from) && visible(edge.to)),
      }
    : flowPlan;
  const shownMessages = lanesPlan ? lanesPlan.messages.filter((message) => visible(message.id)) : [];
  const svgRef = useRef<SVGSVGElement>(null);
  // The wrap rule counts display units, not pixels, so a line of wide glyphs can
  // still exceed its box. Compress such a line to fit rather than let it spill out.
  useLayoutEffect(() => {
    svgRef.current?.querySelectorAll("tspan").forEach((line) => {
      const max = Number(line.parentElement?.getAttribute("data-fit")) || BOX_W - 16;
      if (typeof line.getComputedTextLength === "function" && line.getComputedTextLength() > max) {
        line.setAttribute("textLength", String(max));
        line.setAttribute("lengthAdjust", "spacingAndGlyphs");
      }
    });
  }, [layout, lanesLayout]);
  // The description and the text version follow the step, so text and drawing agree.
  const sentences = shownPlan
    ? figureTextLines(
        shownPlan,
        (from, to) => t("{{from}} leads to {{to}}", { from, to }),
        (label, role) =>
          role === "input"
            ? t("{{label}} (input)", { label })
            : role === "process"
              ? t("{{label}} (process)", { label })
              : t("{{label}} (output)", { label }),
      )
    : lanesTextLines({ lanes: lanesPlan?.lanes ?? [], messages: shownMessages }, (from, message, to) =>
        t("{{from}} sends {{message}} to {{to}}", { from, message, to }),
      );
  // An exchange names its actors first, so a screen reader knows who takes part before any message.
  const participants = lanesPlan
    ? t("Participants: {{names}}", {
        names: new Intl.ListFormat(i18n.language || "en", { type: "conjunction" }).format(
          lanesPlan.lanes.map((lane) => lane.label),
        ),
      })
    : null;
  const roles = (["input", "process", "output"] as const).filter((role) => shownPlan?.nodes.some((node) => node.role === role));
  // What "Ask about this" offers: the shown nodes, or the actors and the shown messages. A message
  // is named by its sentence ("browser sends query to resolver"), since message labels may repeat.
  const elements: readonly { id: string; label: string }[] = shownPlan
    ? shownPlan.nodes
    : [...(lanesPlan?.lanes ?? []), ...shownMessages.map((message, index) => ({ id: message.id, label: sentences[index] }))];
  const titleId = `${id}-title`;
  const descId = `${id}-desc`;
  const arrowId = `${id}-arrow`;

  return (
    <figure
      ref={figureRef}
      data-selection-ignore=""
      data-lesson-figure={figure.unit_id}
      data-figure-step={stepped ?? undefined}
      className="my-3 rounded-lg border border-[var(--border)] bg-[var(--background)] p-3"
    >
      <figcaption id={titleId} className="mb-2 text-sm font-medium text-[var(--foreground)]">
        {figure.title}
      </figcaption>
      {steps ? (
        <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-[var(--muted-foreground)]">
          {/* Mounted for every stepped figure, so a step change is announced even when stepping starts. */}
          <p aria-live={announce ? "polite" : "off"} className="min-w-0">
            {stepped !== null ? t("Step {{current}} of {{total}}", { current: stepped, total: steps.length }) : null}
          </p>
          {onStep ? (
            // Both buttons always render (stable keys) and use aria-disabled, so keyboard focus
            // never drops when a direction becomes unavailable.
            <div role="group" aria-labelledby={titleId} className="ml-auto flex gap-1">
              {[
                { key: "previous", label: t("Previous"), target: stepped !== null && stepped > 1 ? stepped - 1 : undefined },
                {
                  key: "next",
                  label: stepped === null ? t("Step through") : t("Next"),
                  // Next on the last step returns to the complete figure.
                  target: stepped === null ? 1 : stepped < steps.length ? stepped + 1 : null,
                },
              ].map(({ key, label, target }) => (
                <button
                  key={key}
                  type="button"
                  data-figure-control={key}
                  aria-disabled={target === undefined || undefined}
                  onClick={() => { if (target !== undefined) onStep(target); }}
                  className="inline-flex min-h-11 min-w-11 items-center justify-center rounded border border-[var(--border)] px-3 text-[var(--foreground)] aria-disabled:cursor-not-allowed aria-disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2"
                >
                  {label}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}
      {/* Wide figures scroll sideways on narrow screens instead of shrinking the text. */}
      <div
        role="region"
        aria-labelledby={titleId}
        tabIndex={0}
        className="overflow-x-auto rounded outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]/40"
      >
        <svg
          ref={svgRef}
          role="img"
          aria-label={figure.title}
          aria-describedby={descId}
          width={size.width}
          height={size.height}
          viewBox={`0 0 ${size.width} ${size.height}`}
          className="block max-w-none text-[var(--foreground)]"
        >
          <desc id={descId}>{[participants, ...sentences].filter(Boolean).join("; ")}</desc>
          <defs>
            <marker id={arrowId} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
              <path d="M0 0L10 5L0 10z" fill="currentColor" />
            </marker>
          </defs>
          {lanesLayout ? (
            <LanesDrawing layout={lanesLayout} visible={visible} highlighted={highlighted} arrowId={arrowId} newLabel={t("New")} />
          ) : null}
          {layout?.edges.filter((edge) => visible(edge.from) && visible(edge.to)).map((edge) => (
            <line
              key={`${edge.from}-${edge.to}`}
              data-figure-edge={`${edge.from}-${edge.to}`}
              x1={edge.x1}
              y1={edge.y1}
              x2={edge.x2}
              y2={edge.y2}
              stroke="currentColor"
              strokeWidth={1.5}
              markerEnd={`url(#${arrowId})`}
            />
          ))}
          {layout?.nodes.filter((node) => visible(node.id)).map((node) => {
            const outline = nodeOutline(node);
            const stroke = highlighted.has(node.id) ? 3 : 1.5;
            return (
              <g key={node.id} data-figure-node={node.id} data-figure-role={node.role} data-figure-new={highlighted.has(node.id) || undefined} aria-hidden="true">
                {/* The role is drawn by outline (and said in the text version), never by colour. */}
                {outline.points ? (
                  <polygon points={outline.points} fill="var(--background)" stroke="currentColor" strokeWidth={stroke} strokeLinejoin="round" />
                ) : (
                  <rect x={node.x} y={node.y} width={BOX_W} height={BOX_H} rx={8} fill="var(--background)" stroke="currentColor" strokeWidth={stroke} />
                )}
                {node.role === "process" ? (
                  <rect x={node.x + 4} y={node.y + 4} width={BOX_W - 8} height={BOX_H - 8} rx={5} fill="none" stroke="currentColor" strokeWidth={1} />
                ) : null}
                {/* A highlight is a heavier outline plus a word, never colour alone. */}
                {highlighted.has(node.id) ? (
                  // Sits just above the box (in the padding or row gap), so it never covers a label.
                  <text x={node.x + BOX_W} y={node.y - 4} textAnchor="end" fontSize={10} fontWeight={600} fill="currentColor">
                    {t("New")}
                  </text>
                ) : null}
                <text x={outline.textX} y={node.y + BOX_H / 2} textAnchor="middle" fontSize={13} fill="currentColor" data-fit={outline.fit}>
                  {node.lines.map((line, index) => (
                    <tspan
                      key={index}
                      x={outline.textX}
                      dy={index === 0 ? ((1 - node.lines.length) * LINE_H) / 2 + 5 : LINE_H}
                    >
                      {line}
                    </tspan>
                  ))}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
      {roles.length ? (
        // A key for the outlines; the text version says each node's role as well.
        <ul data-figure-legend="" className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-[var(--muted-foreground)]">
          {roles.map((role) => (
            <li key={role} className="flex items-center gap-1">
              <RoleGlyph role={role} />
              {role === "input" ? t("figure.legend.input") : role === "process" ? t("figure.legend.process") : t("figure.legend.output")}
            </li>
          ))}
        </ul>
      ) : null}
      <details className="mt-2 text-sm text-[var(--muted-foreground)]">
        <summary className="min-h-11 cursor-pointer rounded py-3 text-[var(--foreground)] focus-visible:outline-2 focus-visible:outline-offset-2">
          {t("Text version")}
        </summary>
        {participants ? <p className="mt-1">{participants}</p> : null}
        <ol className="mt-1 list-decimal space-y-0.5 pl-5">
          {sentences.map((sentence, index) => (
            <li key={index}>{sentence}</li>
          ))}
        </ol>
      </details>
      {onAsk && elements.length ? (
        <FigureAsk
          nodes={elements}
          onAsk={(nodeId, question) => {
            const label = elements.find((element) => element.id === nodeId)?.label ?? "";
            // The element's name (and the step shown) travel with the question, so the
            // learner's edits can never drop which part of the figure it is about.
            onAsk(
              nodeId,
              steps && stepped !== null
                ? t("About “{{label}}” (step {{current}} of {{total}}): {{question}}", {
                    label, current: stepped, total: steps.length, question,
                  })
                : t("About “{{label}}”: {{question}}", { label, question }),
            );
          }}
        />
      ) : null}
    </figure>
  );
}

/**
 * The body of a `sequence_lanes_v1` figure: a heading and a dashed lifeline per actor,
 * then the revealed messages as arrows from sender to recipient, each labelled above
 * its arrow. Labels get a background halo so a lifeline they cross stays behind them.
 */
function LanesDrawing({
  layout,
  visible,
  highlighted,
  arrowId,
  newLabel,
}: {
  layout: LanesLayout;
  visible: (id: string) => boolean;
  highlighted: ReadonlySet<string>;
  arrowId: string;
  newLabel: string;
}) {
  const halo = { stroke: "var(--background)", strokeWidth: 4, strokeLinejoin: "round" as const, paintOrder: "stroke" };
  return (
    <>
      {layout.lanes.map((lane) => (
        <g key={lane.id} data-figure-lane={lane.id} aria-hidden="true">
          <line x1={lane.x} y1={layout.lifeline.y1} x2={lane.x} y2={layout.lifeline.y2} stroke="currentColor" strokeWidth={1} strokeDasharray="4 4" />
          <rect x={lane.x - BOX_W / 2} y={layout.headY} width={BOX_W} height={BOX_H} rx={8} fill="var(--background)" stroke="currentColor" strokeWidth={1.5} />
          <text x={lane.x} y={layout.headY + BOX_H / 2} textAnchor="middle" fontSize={13} fontWeight={600} fill="currentColor" data-fit={BOX_W - 16}>
            {lane.lines.map((line, index) => (
              <tspan key={index} x={lane.x} dy={index === 0 ? ((1 - lane.lines.length) * LINE_H) / 2 + 5 : LINE_H}>
                {line}
              </tspan>
            ))}
          </text>
        </g>
      ))}
      {layout.messages.filter((message) => visible(message.id)).map((message) => {
        const isNew = highlighted.has(message.id);
        return (
          <g key={message.id} data-figure-message={message.id} data-figure-new={isNew || undefined} aria-hidden="true">
            <line
              x1={message.x1}
              y1={message.y}
              x2={message.x2}
              y2={message.y}
              stroke="currentColor"
              strokeWidth={isNew ? 3 : 1.5}
              markerEnd={`url(#${arrowId})`}
            />
            <text
              x={message.labelX}
              y={message.y - 6 - (message.lines.length - 1) * LINE_H}
              textAnchor="middle"
              fontSize={13}
              fontWeight={isNew ? 600 : undefined}
              fill="currentColor"
              data-fit={message.fit}
              {...halo}
            >
              {message.lines.map((line, index) => (
                <tspan key={index} x={message.labelX} dy={index === 0 ? 0 : LINE_H}>
                  {line}
                </tspan>
              ))}
            </text>
            {/* A highlight is a heavier arrow plus a word below it, never colour alone. */}
            {isNew ? (
              <text x={message.labelX} y={message.y + 14} textAnchor="middle" fontSize={10} fontWeight={600} fill="currentColor" {...halo}>
                {newLabel}
              </text>
            ) : null}
          </g>
        );
      })}
    </>
  );
}

/** The legend's small copy of a role outline (same shapes as `nodeOutline`, scaled down). */
function RoleGlyph({ role }: { role: FigureRole }) {
  const shape = { fill: "none", stroke: "currentColor", strokeWidth: 1.2, strokeLinejoin: "round" as const };
  return (
    <svg aria-hidden="true" width={22} height={12} viewBox="0 0 22 12" className="shrink-0">
      {role === "input" ? <polygon points="1,1 21,1 21,11 1,11 4,6" {...shape} /> : null}
      {role === "output" ? <polygon points="1,1 17,1 21,6 17,11 1,11" {...shape} /> : null}
      {role === "process" ? (
        <>
          <rect x={1} y={1} width={20} height={10} rx={2.5} {...shape} />
          <rect x={3} y={3} width={16} height={6} rx={1.5} {...shape} strokeWidth={0.8} />
        </>
      ) : null}
    </svg>
  );
}

/** A small form: pick a shown element, type a question, send it to Little Aven. */
function FigureAsk({
  nodes,
  onAsk,
}: {
  nodes: readonly { id: string; label: string }[];
  onAsk: (nodeId: string, question: string) => void;
}) {
  const { t } = useTranslation();
  const id = useId();
  const [picked, setPicked] = useState(nodes[0].id);
  const [question, setQuestion] = useState("");
  // A step change can remove the picked element; fall back to the first shown one.
  const nodeId = nodes.some((node) => node.id === picked) ? picked : nodes[0].id;
  const field = "min-h-11 w-full rounded border border-[var(--border)] bg-[var(--background)] px-2 py-1 text-[var(--foreground)]";
  return (
    <details className="mt-2 text-sm text-[var(--muted-foreground)]">
      <summary className="min-h-11 cursor-pointer rounded py-3 text-[var(--foreground)] focus-visible:outline-2 focus-visible:outline-offset-2">
        {t("Ask about this")}
      </summary>
      <form
        className="mt-2 flex flex-col gap-1.5"
        onSubmit={(event) => {
          event.preventDefault();
          const text = question.trim();
          if (!text) return;
          onAsk(nodeId, text);
          setQuestion("");
        }}
      >
        <label htmlFor={`${id}-element`} className="text-xs">{t("Figure element")}</label>
        <select id={`${id}-element`} value={nodeId} onChange={(event) => setPicked(event.target.value)} className={field}>
          {nodes.map((node) => (
            <option key={node.id} value={node.id}>{node.label}</option>
          ))}
        </select>
        <label htmlFor={`${id}-question`} className="text-xs">{t("Your question about this element")}</label>
        <textarea
          id={`${id}-question`}
          rows={2}
          maxLength={2000}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          className={field}
        />
        <p className="text-xs">{t("Questions about this part continue the same Little Aven thread.")}</p>
        <button
          type="submit"
          disabled={!question.trim()}
          className="inline-flex min-h-11 min-w-11 items-center justify-center self-start rounded border border-[var(--border)] px-3 text-[var(--foreground)] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2"
        >
          {t("Ask Little Aven")}
        </button>
      </form>
    </details>
  );
}
