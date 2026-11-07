/**
 * Instructional units (contract `lu1`), a line-for-line port of
 * `deeptutor/capabilities/lesson/units.py` (spec/egm/design_draft.md TP2).
 *
 * The server's `metadata.lesson_units` is authoritative for settled messages;
 * this port gives provisional units while streaming and units for messages
 * stored before the feature. Spans are Unicode code-point offsets: never pass
 * them to `String.prototype.slice`, use `sliceByCodePoints`. Both sides are
 * checked against `tests/fixtures/lesson_units_cases.json`.
 */

export const LESSON_UNITS_CONTRACT = "lu1";
const SECTION_MAX = 1200;
const LIST_RUN_MAX = 6;
const BOLD_HEADING_MAX = 80;
const CONNECTIVE_MAX = 60;

export type LessonUnitKind =
  | "section"
  | "paragraph"
  | "list"
  | "formula"
  | "code"
  | "table"
  | "quote"
  | "next";

export interface LessonUnit {
  id: string;
  start: number;
  end: number;
  kind: LessonUnitKind;
}

export interface LessonUnitsMeta {
  v: string;
  status: "ok" | "fallback";
  reason: string | null;
  units: LessonUnit[];
}

// The same explicit whitespace set as the Python side (JS \s differs).
export const WS = " \\t\\n\\r\\f\\v\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff";
const WS_RUN = new RegExp(`[${WS}]+`, "g");
const WS_LEAD = new RegExp(`^[${WS}]+`);
const WS_TRAIL = new RegExp(`[${WS}]+$`);
const THINK = /<think>[\s\S]*?<\/think>/g;
const NEXT = /^(?:Next|下一步)[ \t]*[:：]/;
const HEADING = /^#{1,6}(?:[ \t]|$)/;
const BREAK = /^(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$/;
const LIST_ITEM = /^ ?(?:[-*+]|[0-9]{1,9}[.)])(?:[ \t]|$)/;
const BOLD_LINE = /^\*\*[^*]+\*\*[:：]?$/;
const CROSS_REF =
  /^ {0,3}(?:\[[^\]]+\]:[ \t]*[^ \t]|<(?:div|details|summary|table|section|pre|ul|ol|blockquote|figure)(?![a-z]))/i;
const LEAD_END = /(?:[:：]|(?<![a-z])where|(?<![a-z])gives|其中|得到|可得)[,，]?$/i;
const CONNECTIVE =
  /^(?:(?:then|so|thus|hence|therefore|this is|rearranging|substituting|we get)(?![a-z])|于是|所以|因此|因而|整理得|代入|我们得到|即)/i;
const FOLLOW_ON = /^(?:where(?![a-z])|here,|in words|this means|其中|这里|换句话说|这意味着)/i;
const UNIT_ID = /^\d+-[0-9a-f]{8}$/;

const stripWs = (text: string) => text.replace(WS_LEAD, "").replace(WS_TRAIL, "");
const cpLen = (text: string) => Array.from(text).length;
const startsWithAny = (text: string, prefixes: string[]) => prefixes.some((p) => text.startsWith(p));

// ---------------------------------------------------------------- hashing

const K = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]);

/** Synchronous SHA-256 (ids are needed during render; crypto.subtle is async). */
function sha256Hex(text: string): string {
  const bytes = new TextEncoder().encode(text);
  const bitLen = bytes.length * 8;
  const padded = new Uint8Array(((bytes.length + 9 + 63) >> 6) << 6);
  padded.set(bytes);
  padded[bytes.length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(padded.length - 8, Math.floor(bitLen / 0x100000000));
  view.setUint32(padded.length - 4, bitLen >>> 0);
  const h = new Uint32Array([
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
  ]);
  const w = new Uint32Array(64);
  const rotr = (x: number, n: number) => (x >>> n) | (x << (32 - n));
  for (let off = 0; off < padded.length; off += 64) {
    for (let i = 0; i < 16; i++) w[i] = view.getUint32(off + i * 4);
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      const s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
    }
    let [a, b, c, d, e, f, g, hh] = h;
    for (let i = 0; i < 64; i++) {
      const t1 = (hh + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) >>> 0;
      const t2 = ((rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) >>> 0;
      hh = g;
      g = f;
      f = e;
      e = (d + t1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (t1 + t2) >>> 0;
    }
    h[0] += a;
    h[1] += b;
    h[2] += c;
    h[3] += d;
    h[4] += e;
    h[5] += f;
    h[6] += g;
    h[7] += hh;
  }
  return Array.from(h, (x) => x.toString(16).padStart(8, "0")).join("");
}

/** Integrity hash of a unit's text (TP2.2): NFC, think tags and all whitespace removed. */
export function unitHash(text: string): string {
  return sha256Hex(text.replace(THINK, "").normalize("NFC").replace(WS_RUN, ""));
}

export function unitId(ordinal: number, text: string): string {
  return `${ordinal}-${unitHash(text).slice(0, 8)}`;
}

// ---------------------------------------------------------------- splitting

type Block = { kind: string; start: number; end: number; brk: boolean; led: boolean };

function splitBlocks(cps: string[]): Block[] {
  const lines: string[] = [];
  const offs = [0];
  let lineStart = 0;
  for (let i = 0; i <= cps.length; i++) {
    if (i === cps.length || cps[i] === "\n") {
      lines.push(cps.slice(lineStart, i).join(""));
      offs.push(i + 1);
      lineStart = i + 1;
    }
  }
  const n = lines.length;
  const stripped = lines.map(stripWs);
  let last = -1;
  stripped.forEach((s, i) => {
    if (s) last = i;
  });
  const nextLine = last >= 0 && NEXT.test(stripped[last]) ? last : -1;

  const startsBlock = (i: number) => {
    const s = stripped[i];
    return (
      i === nextLine ||
      startsWithAny(s, ["```", "~~~", "$$", "\\[", "|", ">"]) ||
      HEADING.test(s) ||
      BREAK.test(s) ||
      LIST_ITEM.test(lines[i])
    );
  };

  const blocks: Block[] = [];
  // A thematic break opens the span of the block after it (see units.py).
  let brk: number | null = null;
  const add = (kind: string, a: number, b: number, led = false) => {
    const raw = (b < n ? cps.slice(offs[a], offs[b] - 1) : cps.slice(offs[a])).join("");
    const body = stripWs(raw);
    if (!body) return;
    const start = offs[a] + cpLen(raw) - cpLen(raw.replace(WS_LEAD, ""));
    blocks.push({ kind, start: brk ?? start, end: start + cpLen(body), brk: brk !== null, led });
    brk = null;
  };

  let i = 0;
  while (i < n) {
    const s = stripped[i];
    if (!s) {
      i += 1;
    } else if (i === nextLine) {
      add("next", i, i + 1);
      i += 1;
    } else if (BREAK.test(s)) {
      if (brk === null) brk = offs[i] + cpLen(lines[i]) - cpLen(lines[i].replace(WS_LEAD, ""));
      i += 1;
    } else if (startsWithAny(s, ["```", "~~~"])) {
      const fence = s.slice(0, 3);
      let j = i + 1;
      while (j < n && !stripped[j].startsWith(fence)) j += 1;
      add("code", i, Math.min(j + 1, n));
      i = j + 1;
    } else if (startsWithAny(s, ["$$", "\\["])) {
      const close = s.startsWith("$$") ? "$$" : "\\]";
      let j = i;
      if (!(s.length > 2 && s.endsWith(close))) {
        j = i + 1;
        while (j < n && !stripped[j].includes(close)) j += 1;
      }
      add("formula", i, Math.min(j + 1, n));
      i = j + 1;
    } else if (HEADING.test(s)) {
      add("heading", i, i + 1);
      i += 1;
    } else if (startsWithAny(s, ["|", ">"])) {
      const mark = s[0];
      let j = i + 1;
      while (j < n && stripped[j].startsWith(mark)) j += 1;
      add(mark === "|" ? "table" : "quote", i, j);
      i = j;
    } else if (LIST_ITEM.test(lines[i])) {
      let j = i + 1;
      while (j < n) {
        if (stripped[j] && !startsBlock(j)) {
          j += 1;
          continue;
        }
        let k = j;
        while (k < n && !stripped[k]) k += 1;
        if (k < n && k !== nextLine && startsWithAny(lines[k], ["  ", "\t"])) {
          j = k + 1;
          continue;
        }
        break;
      }
      add("list", i, j);
      i = j;
    } else {
      let j = i + 1;
      while (j < n && stripped[j] && !startsBlock(j)) j += 1;
      const bold = BOLD_LINE.test(s) && cpLen(s) <= BOLD_HEADING_MAX;
      if (bold && j === i + 1) add("heading", i, j);
      else add("paragraph", i, j, bold);
      i = j;
    }
  }
  return blocks;
}

function leadIn(text: string): boolean {
  const t = stripWs(text);
  return LEAD_END.test(t) || (cpLen(t) <= CONNECTIVE_MAX && CONNECTIVE.test(t));
}

type Group = { kind: string; blocks: Block[] };

function joins(cur: Group, block: Block, cps: string[]): boolean {
  const last = cur.blocks[cur.blocks.length - 1];
  const { kind } = block;
  if (block.brk || kind === "next" || kind === "heading" || block.led) return false;
  if (last.kind === "heading" && cur.blocks.length === 1) return true; // R1
  if (kind === "formula" && last.kind === "paragraph") {
    if (leadIn(cps.slice(last.start, last.end).join(""))) return true; // R2 lead-in
  }
  if (last.kind === "formula" && kind === "paragraph") {
    if (FOLLOW_ON.test(cps.slice(block.start, block.end).join(""))) return true; // R2 follow-on
  }
  if (cur.kind === "list" && kind === "list") {
    return cur.blocks.filter((b) => b.kind === "list").length < LIST_RUN_MAX; // R3
  }
  if (cur.kind === "section" && ["paragraph", "list", "formula"].includes(kind)) {
    return block.end - cur.blocks[0].start <= SECTION_MAX; // R6
  }
  return false;
}

export function splitUnits(content: string): LessonUnit[] {
  const cps = Array.from(content);
  const groups: Group[] = [];
  for (const block of splitBlocks(cps)) {
    if (groups.length && joins(groups[groups.length - 1], block, cps)) {
      groups[groups.length - 1].blocks.push(block);
      continue;
    }
    const kind = block.kind === "heading" || block.led ? "section" : block.kind;
    groups.push({ kind, blocks: [block] });
  }
  return groups.map((group, index) => {
    const start = group.blocks[0].start;
    const end = group.blocks[group.blocks.length - 1].end;
    return {
      id: unitId(index + 1, cps.slice(start, end).join("")),
      start,
      end,
      kind: group.kind as LessonUnitKind,
    };
  });
}

/** Same result as the server's `lesson_units_metadata`. Never throws. */
export function lessonUnitsMetadata(content: string): LessonUnitsMeta {
  const base = { v: LESSON_UNITS_CONTRACT };
  try {
    const text = content || "";
    if (text.split("\n").some((line) => CROSS_REF.test(line))) {
      return { ...base, status: "fallback", reason: "cross_unit_refs", units: [] };
    }
    const units = splitUnits(text);
    if (!units.length) return { ...base, status: "fallback", reason: "empty", units: [] };
    return { ...base, status: "ok", reason: null, units };
  } catch {
    return { ...base, status: "fallback", reason: "splitter_error", units: [] };
  }
}

// ---------------------------------------------------------------- spans

let indexCache: { content: string; map: number[] } | null = null;

/** UTF-16 index of every code-point offset (length + 1 entries), cached per message. */
function codePointIndex(content: string): number[] {
  if (indexCache?.content === content) return indexCache.map;
  const map = [0];
  for (const ch of content) map.push(map[map.length - 1] + ch.length);
  indexCache = { content, map };
  return map;
}

/** `content[start:end]` in code points, exactly as Python slices it. */
export function sliceByCodePoints(content: string, start: number, end: number): string {
  const map = codePointIndex(content);
  return content.slice(map[start], map[end]);
}

// ---------------------------------------------------------------- validation and reconciliation

export type LessonUnitsValidation =
  | { ok: true; units: LessonUnit[] }
  | { ok: false; reason: string };

/** TP2.6: accept server units only when they are well formed for this content. */
export function validateLessonUnits(meta: unknown, content: string): LessonUnitsValidation {
  const m = meta as Partial<LessonUnitsMeta> | null | undefined;
  if (!m || m.v !== LESSON_UNITS_CONTRACT) return { ok: false, reason: "unknown_contract" };
  if (m.status !== "ok") return { ok: false, reason: m.reason || "fallback" };
  const units = Array.isArray(m.units) ? m.units : [];
  if (!units.length) return { ok: false, reason: "no_units" };
  const total = codePointIndex(content).length - 1;
  const ids = new Set<string>();
  let prevEnd = 0;
  let covered = "";
  for (const u of units) {
    if (
      !u ||
      typeof u.id !== "string" ||
      !UNIT_ID.test(u.id) ||
      ids.has(u.id) ||
      !Number.isInteger(u.start) ||
      !Number.isInteger(u.end) ||
      u.start < prevEnd ||
      u.end <= u.start ||
      u.end > total
    ) {
      return { ok: false, reason: "malformed" };
    }
    covered += sliceByCodePoints(content, prevEnd, u.start);
    ids.add(u.id);
    prevEnd = u.end;
  }
  covered += sliceByCodePoints(content, prevEnd, total);
  if (covered.replace(WS_RUN, "")) return { ok: false, reason: "uncovered_text" };
  return { ok: true, units };
}

/** TP2.6 rule 1 vs 2: ids carry the text hash, so equal id lists mean equal text. */
export function reconcileUnits(provisional: LessonUnit[], settled: LessonUnit[]): "match" | "rebuild" {
  return provisional.length === settled.length && provisional.every((u, i) => u.id === settled[i].id)
    ? "match"
    : "rebuild";
}
