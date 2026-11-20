/**
 * Typed lesson figures (contract `fig1`): validation, word wrap and the selection guard.
 *
 * A line-for-line port of `deeptutor/capabilities/lesson/figures.py`; both run
 * `tests/fixtures/lesson_figure_cases.json`. The server may have written a
 * record, but the browser still checks it before drawing anything (the record
 * is untrusted data on this side too). Layout and text live in
 * `figure-layout.ts`, which only the lazily loaded view imports.
 *
 * Check order, first failure wins: list-level `not_a_list`, `too_large`,
 * `too_many`; per figure `bad_shape`, `unknown_contract`, `unknown_template`,
 * `units_unavailable`, `unit_not_found`, `unit_not_allowed`,
 * `unit_hash_mismatch`, `duplicate_unit`, `title_invalid`, the plan codes, and
 * last `label_not_in_unit`. Optional node roles: `role_invalid` after
 * `label_unfit`, `role_layout` after `column_layout` (see figures.py).
 * `sequence_lanes_v1` has its own plan codes, in the order listed in figures.py.
 */

import { type LessonUnit, WS, sliceByCodePoints, unitHash } from "@/lib/lesson-units";

export const FIGURE_CONTRACT = "fig1";
export const FIGURE_TEMPLATE = "process_flow_v1";
export const LANES_TEMPLATE = "sequence_lanes_v1";

const MAX_FIGURES = 4;
const MAX_BYTES = 16 * 1024;
const NODES: [number, number] = [2, 8];
const EDGES: [number, number] = [1, 12];
const MAX_COLUMN = 3;
const MAX_PER_COLUMN = 3;
const LABEL_MAX = 36;
export const LINE_MAX = 18;
const LINES_MAX = 2;
const TITLE_MAX = 60;
const MARKUP = "<>&{}";

const UNIT_ID = /^[0-9]{1,4}-[0-9a-f]{8}$/;
const HASH = /^[0-9a-f]{64}$/;
const NODE_ID = /^[a-z][a-z0-9_]{0,15}$/;
const WS_RUN = new RegExp(`[${WS}]+`, "g");

export type FigureRole = "input" | "process" | "output";
const ROLES: readonly string[] = ["input", "process", "output"];

export interface FigureNode {
  id: string;
  label: string;
  column: number;
  /** What the text says this node is; absent draws the plain box. */
  role?: FigureRole;
}
export interface FigureEdge {
  from: string;
  to: string;
}
/** One narrated unit's share of a figure: the nodes it adds and the ones it points at. */
export interface FigureStep {
  unit_id: string;
  reveal: string[];
  highlight: string[];
}
export interface FigurePlan {
  nodes: FigureNode[];
  edges: FigureEdge[];
  /** Optional progressive reveal, one step per consecutive concept unit. */
  steps?: FigureStep[];
}
/** An actor in a `sequence_lanes_v1` figure, drawn as a heading over a lifeline. */
export interface FigureLane {
  id: string;
  label: string;
}
/** One message, sent by lane `from` to lane `to`; list order is the order of the exchange. */
export interface FigureMessage {
  id: string;
  from: string;
  to: string;
  label: string;
}
export interface LanesPlan {
  lanes: FigureLane[];
  messages: FigureMessage[];
  /** Optional progressive reveal of whole messages, in message order. */
  steps?: FigureStep[];
}
interface RecordBase {
  v: "fig1";
  unit_id: string;
  unit_hash: string;
  title: string;
}
export interface FlowRecord extends RecordBase {
  template: "process_flow_v1";
  plan: FigurePlan;
}
export interface LanesRecord extends RecordBase {
  template: "sequence_lanes_v1";
  plan: LanesPlan;
}
export type FigureRecord = FlowRecord | LanesRecord;
export interface FigureRejection {
  /** Position in the list, or -1 for the list as a whole. */
  index: number;
  reason: string;
}

const FIGURE_KEYS = ["v", "unit_id", "unit_hash", "template", "title", "plan"];
const PLAN_KEYS = ["nodes", "edges"];
const NODE_KEYS = ["id", "label", "column"];
const EDGE_KEYS = ["from", "to"];
const STEP_KEYS = ["unit_id", "reveal", "highlight"];
const STEPS: [number, number] = [2, 4];
const MAX_HIGHLIGHT = 3;
const LANES: [number, number] = [2, 3];
const MESSAGES: [number, number] = [1, 8];
const LANES_PLAN_KEYS = ["lanes", "messages"];
const LANE_KEYS = ["id", "label"];
const MESSAGE_KEYS = ["id", "from", "to", "label"];

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function hasExactKeys(value: Record<string, unknown>, keys: string[]): boolean {
  const own = Object.keys(value);
  return own.length === keys.length && keys.every((key) => Object.prototype.hasOwnProperty.call(value, key));
}

const codePoints = (text: string): number => Array.from(text).length;

/** NFC, lower case, whitespace runs collapsed: the grounding comparison. */
export function fold(text: string): string {
  return text.normalize("NFC").toLowerCase().replace(WS_RUN, " ").replace(/^ +| +$/g, "");
}

function textOk(text: unknown, maxLen: number): text is string {
  if (typeof text !== "string") return false;
  const length = codePoints(text);
  if (length < 1 || length > maxLen) return false;
  if (text.normalize("NFC") !== text) return false;
  if (text.includes("  ") || text.startsWith(" ") || text.endsWith(" ")) return false;
  for (const ch of text) {
    if (/\p{C}/u.test(ch)) return false;
    if (ch !== " " && /[\p{Zs}\p{Zl}\p{Zp}]/u.test(ch)) return false;
    if (MARKUP.includes(ch)) return false;
  }
  return true;
}

// Same ranges as `_WIDE` in figures.py (not Intl or a library, so both languages agree exactly).
const WIDE: [number, number][] = [
  [0x1100, 0x115f], [0x2e80, 0xa4cf], [0xac00, 0xd7a3], [0xf900, 0xfaff],
  [0xfe30, 0xfe6f], [0xff00, 0xff60], [0xffe0, 0xffe6], [0x20000, 0x3fffd],
];

/** Display width in units: East Asian wide and fullwidth code points count 2, the rest 1. */
export function widthUnits(text: string): number {
  let units = 0;
  for (const ch of text) {
    const code = ch.codePointAt(0) as number;
    units += WIDE.some(([low, high]) => code >= low && code <= high) ? 2 : 1;
  }
  return units;
}

/** Greedy word wrap into at most two lines of at most 18 width units; null if it does not fit. */
export function wrapLabel(label: string): string[] | null {
  const lines: string[] = [];
  for (const word of label.split(" ")) {
    if (widthUnits(word) > LINE_MAX) return null;
    if (lines.length && widthUnits(lines[lines.length - 1]) + 1 + widthUnits(word) <= LINE_MAX) {
      lines[lines.length - 1] += ` ${word}`;
    } else {
      lines.push(word);
    }
  }
  return lines.length <= LINES_MAX ? lines : null;
}

// Inline Markdown emphasis and code marks do not count (mirrors figures.py `_grounded`).
const plain = (text: string) => text.replace(/[*`]/g, "");

function grounded(labels: string[], text: string): boolean {
  const folded = fold(plain(text));
  return labels.every((label) => folded.includes(fold(plain(label))));
}

const isStringList = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === "string");

/** Rules for the optional `steps`; same order and codes as `_check_steps` in figures.py. */
function checkSteps(
  plan: { steps?: unknown },
  items: readonly { id: string; label: string }[],
  inOrder: boolean,
  ordered: readonly LessonUnit[],
  first: number,
  content: string,
): string | null {
  const steps: unknown = plan.steps;
  if (!Array.isArray(steps)) return "steps_shape";
  if (steps.length < STEPS[0] || steps.length > STEPS[1]) return "steps_count";
  for (const step of steps) {
    if (!isObject(step) || !hasExactKeys(step, STEP_KEYS) || typeof step.unit_id !== "string") return "steps_shape";
    if (!isStringList(step.reveal) || !isStringList(step.highlight)) return "steps_shape";
  }
  const typed = steps as FigureStep[];
  for (let offset = 0; offset < typed.length; offset++) {
    const unit = ordered[first + offset];
    if (!unit || unit.id !== typed[offset].unit_id || unit.kind === "next") return "steps_units";
  }
  const labels = new Map(items.map((item) => [item.id, item.label] as const));
  const revealed = typed.flatMap((step) => step.reveal);
  if (
    typed.some((step) => !step.reveal.length) ||
    new Set(revealed).size !== revealed.length ||
    revealed.length !== labels.size ||
    revealed.some((id) => !labels.has(id)) ||
    (inOrder && revealed.some((id, index) => id !== items[index].id))
  ) {
    return "steps_reveal";
  }
  for (const step of typed) {
    if (step.highlight.length > MAX_HIGHLIGHT || step.highlight.some((id) => !step.reveal.includes(id))) {
      return "steps_highlight";
    }
  }
  for (let offset = 0; offset < typed.length; offset++) {
    const unit = ordered[first + offset];
    const text = sliceByCodePoints(content, unit.start, unit.end);
    if (!grounded(typed[offset].reveal.map((id) => labels.get(id) as string), text)) return "steps_label_not_in_unit";
  }
  return null;
}

/** Structure, limits and layout of a plan; grounding is checked by the caller. */
function checkPlan(plan: unknown): string | null {
  if (!isObject(plan) || !(hasExactKeys(plan, PLAN_KEYS) || hasExactKeys(plan, [...PLAN_KEYS, "steps"]))) {
    return "plan_shape";
  }
  const { nodes, edges } = plan;
  if (!Array.isArray(nodes) || !Array.isArray(edges)) return "plan_shape";
  if (nodes.length < NODES[0] || nodes.length > NODES[1]) return "node_count";
  const columns = new Map<string, number>();
  const labels: string[] = [];
  for (const node of nodes) {
    if (!isObject(node) || !(hasExactKeys(node, NODE_KEYS) || hasExactKeys(node, [...NODE_KEYS, "role"]))) {
      return "plan_shape";
    }
    const { id, label, column } = node;
    if (typeof id !== "string" || !NODE_ID.test(id)) return "node_id";
    if (typeof column !== "number" || !Number.isInteger(column) || column < 0 || column > MAX_COLUMN) {
      return "column_range";
    }
    if (!textOk(label, LABEL_MAX)) return "label_invalid";
    if (wrapLabel(label) === null) return "label_unfit";
    if ("role" in node && !(typeof node.role === "string" && ROLES.includes(node.role))) return "role_invalid";
    if (columns.has(id)) return "duplicate_id";
    if (labels.includes(fold(label))) return "duplicate_label";
    columns.set(id, column);
    labels.push(fold(label));
  }
  const values = [...columns.values()];
  const used = [...new Set(values)].sort((a, b) => a - b);
  const perColumn = used.map((c) => values.filter((v) => v === c).length);
  if (used.some((c, i) => c !== i) || Math.max(...perColumn) > MAX_PER_COLUMN) return "column_layout";
  // A role is the text's claim, never inferred from the column; it must agree with it.
  const last = used[used.length - 1];
  for (const node of nodes as FigureNode[]) {
    if ((node.role === "input" && node.column !== 0) || (node.role === "output" && node.column !== last)) {
      return "role_layout";
    }
  }
  if (edges.length < EDGES[0] || edges.length > EDGES[1]) return "edge_count";
  const seen = new Set<string>();
  const touched = new Set<string>();
  for (const edge of edges) {
    if (!isObject(edge) || !hasExactKeys(edge, EDGE_KEYS)) return "plan_shape";
    const { from, to } = edge;
    if (typeof from !== "string" || typeof to !== "string" || !columns.has(from) || !columns.has(to)) {
      return "edge_unknown_node";
    }
    if (columns.get(to) !== (columns.get(from) as number) + 1) return "edge_not_adjacent";
    const key = `${from}\u0000${to}`;
    if (seen.has(key)) return "edge_duplicate";
    seen.add(key);
    touched.add(from);
    touched.add(to);
  }
  if (touched.size !== columns.size) return "node_unconnected";
  return null;
}

/** Structure and limits of a `sequence_lanes_v1` plan; same order and codes as `_check_lanes`. */
function checkLanes(plan: unknown): string | null {
  if (!isObject(plan) || !(hasExactKeys(plan, LANES_PLAN_KEYS) || hasExactKeys(plan, [...LANES_PLAN_KEYS, "steps"]))) {
    return "plan_shape";
  }
  const { lanes, messages } = plan;
  if (!Array.isArray(lanes) || !Array.isArray(messages)) return "plan_shape";
  if (lanes.length < LANES[0] || lanes.length > LANES[1]) return "lane_count";
  const laneIds: string[] = [];
  const laneLabels: string[] = [];
  for (const lane of lanes) {
    if (!isObject(lane) || !hasExactKeys(lane, LANE_KEYS)) return "plan_shape";
    const { id, label } = lane;
    if (
      typeof id !== "string" || !NODE_ID.test(id) || laneIds.includes(id) ||
      !textOk(label, LABEL_MAX) || wrapLabel(label) === null || laneLabels.includes(fold(label))
    ) {
      return "lane_invalid";
    }
    laneIds.push(id);
    laneLabels.push(fold(label));
  }
  if (messages.length < MESSAGES[0] || messages.length > MESSAGES[1]) return "message_count";
  const messageIds: string[] = [];
  const used = new Set<string>();
  for (const message of messages) {
    if (!isObject(message) || !hasExactKeys(message, MESSAGE_KEYS)) return "plan_shape";
    const { id, from, to, label } = message;
    if (typeof id !== "string" || !NODE_ID.test(id) || messageIds.includes(id) || laneIds.includes(id)) {
      return "message_invalid";
    }
    if (typeof from !== "string" || typeof to !== "string" || !laneIds.includes(from) || !laneIds.includes(to)) {
      return "message_unknown_lane";
    }
    if (from === to) return "message_self";
    if (!textOk(label, LABEL_MAX)) return "label_invalid";
    if (wrapLabel(label) === null) return "label_unfit";
    messageIds.push(id);
    used.add(from);
    used.add(to);
  }
  if (used.size !== laneIds.length) return "lane_invalid";
  return null;
}

type Checked = { record: FigureRecord | null; reason: string | null };

/**
 * `{record, null}` accepted; `{null, reason}` rejected; `{record without steps,
 * steps reason}` when only the steps are invalid and the figure stands as static.
 */
function checkFigure(figure: unknown, units: readonly LessonUnit[] | null, content: string, taken: Set<string>): Checked {
  const reject = (reason: string): Checked => ({ record: null, reason });
  if (!isObject(figure) || !hasExactKeys(figure, FIGURE_KEYS)) return reject("bad_shape");
  for (const key of ["v", "unit_id", "unit_hash", "template", "title"]) {
    if (typeof figure[key] !== "string") return reject("bad_shape");
  }
  const { v, unit_id: unitId, unit_hash: hash, template, title } = figure as Record<string, string>;
  const plan: unknown = figure.plan;
  if (v !== FIGURE_CONTRACT) return reject("unknown_contract");
  if (template !== FIGURE_TEMPLATE && template !== LANES_TEMPLATE) return reject("unknown_template");
  if (!units) return reject("units_unavailable");
  const index = UNIT_ID.test(unitId) ? units.findIndex((unit) => unit.id === unitId) : -1;
  if (index < 0) return reject("unit_not_found");
  const unit = units[index];
  if (unit.kind === "next") return reject("unit_not_allowed");
  const unitText = sliceByCodePoints(content, unit.start, unit.end);
  if (!HASH.test(hash) || hash !== unitHash(unitText)) return reject("unit_hash_mismatch");
  if (taken.has(unitId)) return reject("duplicate_unit");
  if (!textOk(title, TITLE_MAX)) return reject("title_invalid");
  const lanes = template === LANES_TEMPLATE;
  const planReason = lanes ? checkLanes(plan) : checkPlan(plan);
  if (planReason !== null) return reject(planReason);
  const record = figure as unknown as FigureRecord;
  const items: readonly { id: string; label: string }[] =
    record.template === LANES_TEMPLATE ? record.plan.messages : record.plan.nodes;
  // Lanes are drawn from the first step on, so their labels always come from the figure's unit.
  const fixed = record.template === LANES_TEMPLATE ? record.plan.lanes.map((lane) => lane.label) : [];
  const labels = [...fixed, ...items.map((item) => item.label)];
  if ("steps" in record.plan) {
    const stepsReason = checkSteps(record.plan, items, lanes, units, index, content);
    if (stepsReason === null) {
      if (!grounded(fixed, unitText)) return reject("label_not_in_unit");
      taken.add(unitId);
      return { record, reason: null };
    }
    // Bad steps drop only the steps: the figure stands as a static figure if it can.
    if (!grounded(labels, unitText)) return reject(stepsReason);
    taken.add(unitId);
    const { steps: _dropped, ...rest } = record.plan;
    return { record: { ...record, plan: rest } as FigureRecord, reason: stepsReason };
  }
  if (!grounded(labels, unitText)) return reject("label_not_in_unit");
  taken.add(unitId);
  return { record, reason: null };
}

/**
 * Split `figures` (the stored `metadata.lesson_figures`) into accepted records
 * and rejections. Never throws. `units` are the already validated units of the
 * same message (null when they are unusable); `content` is the raw stored text.
 */
export function validateLessonFigures(
  figures: unknown,
  content: string,
  units: readonly LessonUnit[] | null,
): { accepted: FigureRecord[]; rejected: FigureRejection[] } {
  const none = (reason: string) => ({ accepted: [], rejected: [{ index: -1, reason }] });
  if (!Array.isArray(figures)) return none("not_a_list");
  let json: string | undefined;
  try {
    json = JSON.stringify(figures);
  } catch {
    return none("bad_shape");
  }
  if (typeof json !== "string") return none("bad_shape");
  if (new TextEncoder().encode(json).length > MAX_BYTES) return none("too_large");
  if (figures.length > MAX_FIGURES) return none("too_many");
  const accepted: FigureRecord[] = [];
  const rejected: FigureRejection[] = [];
  const taken = new Set<string>();
  figures.forEach((figure, index) => {
    try {
      const { record, reason } = checkFigure(figure, units, content, taken);
      if (record) accepted.push(record);
      if (reason !== null) rejected.push({ index, reason });
    } catch {
      rejected.push({ index, reason: "bad_shape" });
    }
  });
  return { accepted, rejected };
}
