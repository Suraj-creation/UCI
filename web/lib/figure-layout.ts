/**
 * Deterministic layout and text for `process_flow_v1` and `sequence_lanes_v1` (contract `fig1`).
 *
 * Input is a plan that already passed `validateLessonFigures`, so every column
 * is used, every edge joins adjacent columns and every label wraps. The same
 * plan always yields the same numbers. Nothing here measures the DOM.
 *
 * Coordinates are integers in SVG user units, origin top-left; `x`,`y` are the
 * top-left corner of a node box. A node's column fixes `x`. Its row is its
 * order of appearance inside its column; columns with fewer rows are centred
 * against the tallest column. Edges run from the right-middle of the source
 * box to the left-middle of the target box, so they stay in the gap between
 * adjacent columns and never cross a box.
 */

import type { FigureNode, FigurePlan, FigureRole, LanesPlan } from "@/lib/lesson-figures";
import { wrapLabel } from "@/lib/lesson-figures";

export const BOX_W = 152;
export const BOX_H = 48;
export const GAP_X = 56;
export const GAP_Y = 24;
export const PAD = 16;
export const LINE_H = 16;
/** Depth of an input's notched left edge and of an output's pointed right edge. */
export const NOTCH = 10;
export const POINT = 14;

export interface LaidOutNode {
  id: string;
  column: number;
  x: number;
  y: number;
  lines: string[];
  role?: FigureRole;
}
export interface LaidOutEdge {
  from: string;
  to: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}
export interface FigureLayout {
  width: number;
  height: number;
  nodes: LaidOutNode[];
  edges: LaidOutEdge[];
}

export function layoutFigure(plan: FigurePlan): FigureLayout {
  const columnCount = Math.max(...plan.nodes.map((node) => node.column)) + 1;
  const rowsIn = (column: number) => plan.nodes.filter((node) => node.column === column).length;
  const maxRows = Math.max(...Array.from({ length: columnCount }, (_, c) => rowsIn(c)));
  const nextRow = new Array<number>(columnCount).fill(0);
  const nodes: LaidOutNode[] = plan.nodes.map((node: FigureNode) => {
    const row = nextRow[node.column]++;
    const offset = ((maxRows - rowsIn(node.column)) * (BOX_H + GAP_Y)) / 2;
    return {
      id: node.id,
      column: node.column,
      x: PAD + node.column * (BOX_W + GAP_X),
      y: PAD + offset + row * (BOX_H + GAP_Y),
      lines: wrapLabel(node.label) ?? [node.label],
      ...(node.role ? { role: node.role } : {}),
    };
  });
  const byId = new Map(nodes.map((node) => [node.id, node] as const));
  const edges: LaidOutEdge[] = plan.edges.map((edge) => {
    const source = byId.get(edge.from) as LaidOutNode;
    const target = byId.get(edge.to) as LaidOutNode;
    return {
      from: edge.from,
      to: edge.to,
      x1: source.x + BOX_W,
      y1: source.y + BOX_H / 2,
      x2: target.x,
      y2: target.y + BOX_H / 2,
    };
  });
  return {
    width: 2 * PAD + columnCount * BOX_W + (columnCount - 1) * GAP_X,
    height: 2 * PAD + maxRows * BOX_H + (maxRows - 1) * GAP_Y,
    nodes,
    edges,
  };
}

/**
 * A node's outline inside its box. Roles change the outline, never the box, so
 * positions and edges are the same with or without roles. `points` is an SVG
 * polygon (input: notched left edge; output: pointed right edge), or null for a
 * rounded box (a process also draws an inner border). The label is centred in
 * what remains of the box, and `fit` is the widest a label line may be.
 */
export function nodeOutline(node: Pick<LaidOutNode, "x" | "y" | "role">): { points: string | null; textX: number; fit: number } {
  const { x, y } = node;
  const middle = y + BOX_H / 2;
  if (node.role === "input") {
    return {
      points: `${x},${y} ${x + BOX_W},${y} ${x + BOX_W},${y + BOX_H} ${x},${y + BOX_H} ${x + NOTCH},${middle}`,
      textX: x + (BOX_W + NOTCH) / 2,
      fit: BOX_W - 16 - NOTCH,
    };
  }
  if (node.role === "output") {
    return {
      points: `${x},${y} ${x + BOX_W - POINT},${y} ${x + BOX_W},${middle} ${x + BOX_W - POINT},${y + BOX_H} ${x},${y + BOX_H}`,
      textX: x + (BOX_W - POINT) / 2,
      fit: BOX_W - 16 - POINT,
    };
  }
  return { points: null, textX: x + BOX_W / 2, fit: BOX_W - 16 };
}

/**
 * The text version: one sentence per edge, in plan order. Every node is on at
 * least one edge (a validator rule), so this names every box. `sentence`
 * supplies the localised frame; the labels are the lesson's own words. A node
 * with a role is named with it (`withRole`) the first time it is mentioned, so
 * the role is said once, in words, not by shape alone.
 */
export function figureTextLines(
  plan: FigurePlan,
  sentence: (from: string, to: string) => string,
  withRole: (label: string, role: FigureRole) => string = (label) => label,
): string[] {
  const byId = new Map(plan.nodes.map((node) => [node.id, node] as const));
  const named = new Set<string>();
  const name = (id: string) => {
    const node = byId.get(id) as FigureNode;
    if (!node.role || named.has(id)) return node.label;
    named.add(id);
    return withRole(node.label, node.role);
  };
  return plan.edges.map((edge) => {
    const from = name(edge.from);
    return sentence(from, name(edge.to));
  });
}

/*
 * `sequence_lanes_v1`: one lane per actor, equally spaced, each a heading box over
 * a vertical lifeline; one row per message, in message order, each a horizontal
 * arrow from the sender's lifeline to the recipient's, labelled above the arrow.
 * Everything is computed from the complete plan, so revealing messages moves nothing.
 */

/** Distance between neighbouring lifelines (a heading box plus the flow gap). */
export const LANE_GAP = BOX_W + GAP_X;
/** Height of one message row: up to two label lines above the arrow, a "New" mark below it. */
export const ROW_H = 60;
/** Where the arrow sits inside its row. */
export const ARROW_Y = 44;

export interface LaidOutLane {
  id: string;
  /** Centre of the heading box and x of the lifeline. */
  x: number;
  lines: string[];
}
export interface LaidOutMessage {
  id: string;
  from: string;
  to: string;
  /** Arrow from the sender's lifeline (x1) to the recipient's (x2), at height y. */
  x1: number;
  x2: number;
  y: number;
  /** Centre of the label, which sits above the arrow; `fit` is the widest a label line may be. */
  labelX: number;
  fit: number;
  lines: string[];
}
export interface LanesLayout {
  width: number;
  height: number;
  /** Top of the heading boxes and the span of every lifeline. */
  headY: number;
  lifeline: { y1: number; y2: number };
  lanes: LaidOutLane[];
  messages: LaidOutMessage[];
}

export function layoutLanes(plan: LanesPlan): LanesLayout {
  const lanes: LaidOutLane[] = plan.lanes.map((lane, index) => ({
    id: lane.id,
    x: PAD + BOX_W / 2 + index * LANE_GAP,
    lines: wrapLabel(lane.label) ?? [lane.label],
  }));
  const at = new Map(lanes.map((lane) => [lane.id, lane.x] as const));
  const top = PAD + BOX_H + GAP_Y / 2;
  const messages: LaidOutMessage[] = plan.messages.map((message, row) => {
    const x1 = at.get(message.from) as number;
    const x2 = at.get(message.to) as number;
    return {
      id: message.id,
      from: message.from,
      to: message.to,
      x1,
      x2,
      y: top + row * ROW_H + ARROW_Y,
      labelX: (x1 + x2) / 2,
      fit: Math.abs(x2 - x1) - 24,
      lines: wrapLabel(message.label) ?? [message.label],
    };
  });
  const height = top + plan.messages.length * ROW_H + PAD / 2;
  return {
    width: 2 * PAD + BOX_W + (lanes.length - 1) * LANE_GAP,
    height,
    headY: PAD,
    lifeline: { y1: PAD + BOX_H, y2: height - PAD / 2 },
    lanes,
    messages,
  };
}

/**
 * The text version of an exchange: one sentence per message, in message order,
 * naming the sender, the message and the recipient, so the direction never rests
 * on an arrowhead alone.
 */
export function lanesTextLines(
  plan: Pick<LanesPlan, "lanes" | "messages">,
  sentence: (from: string, message: string, to: string) => string,
): string[] {
  const label = new Map(plan.lanes.map((lane) => [lane.id, lane.label] as const));
  return plan.messages.map((message) =>
    sentence(label.get(message.from) as string, message.label, label.get(message.to) as string),
  );
}
