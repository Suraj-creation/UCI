import { branchAtMessage, savedMessageId } from '@/features/continue/model'
import { scopedUrl } from '@/lib/workspace-scope'
import type { ReviewTarget } from './model'

/**
 * Research connection: wire types, strict parsers, links and the strict return planner.
 * No React and no fetch. The shapes follow the backend contract exactly; anything else throws.
 */
export const QUERY_LIMIT = 160
export const GOAL_LIMIT = 400

export type ResearchStatus = 'queued' | 'working' | 'stopping' | 'stop_not_confirmed' | 'ready' | 'partial' |
  'failed' | 'blocked' | 'cancelled'
export type ResearchPhase = 'queued' | 'reading' | 'drafting' | 'verifying' | 'verified'
export type ResearchMode = 'chat' | 'lesson' | 'quiet' | 'interactive'
export type ResearchDepth = 'overview' | 'methods'
export type ResearchResultReason = '' | 'no_evidence' | 'source_unavailable' | 'evidence_conflict' | 'insufficient_support'

/** What the learner approves: the normalized words, goal and depth (the server's `request`). */
export type ResearchSettings = { public_query: string; goal: string; depth: ResearchDepth }
export type ResearchRequest = ResearchSettings & { session_id: string; answer_message_id: number }
export type ResearchAdmission = ResearchRequest & { proposal_digest: string; command_id: string }

export type ResearchOrigin = {
  workspace_id: string; session_id: string; question_message_id: number; answer_message_id: number
  branch_id: number; mode: ResearchMode; source_digest: string; older_source: boolean
}
export type ResearchDestination = { kind: 'arxiv' | 'model'; host: string; provider: string; model: string; sends: string[] }
export type ResearchLimits = {
  deadline_seconds: number; retention_days: number; max_papers: number
  max_attempts: number; arxiv_queries_per_attempt: number; model_dispatches: number; max_output_tokens_per_dispatch: number
}
export type ResearchPreview = {
  origin: ResearchOrigin; source_title: string; request: ResearchSettings
  destinations: ResearchDestination[]; limits: ResearchLimits; proposal_digest: string
}
export type ResearchClaim = {
  claim_id: string; text: string; source_id: string; locator: { start: number; end: number; unit: 'unicode_code_point' }
  quote: string; evidence_scope: 'abstract'; limitation: string
}
export type ResearchSource = {
  source_id: string; versioned_arxiv_id: string; canonical_url: string; title: string
  published_at: string | number | null; fetched_at: string | number; abstract_digest: string
}
export type ResearchResult = {
  version: 1; work_id: string; revision: number; status: 'ready' | 'partial'
  claims: ResearchClaim[]; sources: ResearchSource[]; reason: ResearchResultReason
}
/** A saved research connection. A withdrawn one keeps ids, status and times; everything else is null. */
export type ResearchItem = {
  id: string; revision: number; status: ResearchStatus; phase: ResearchPhase | null; reason: string
  created_at: number; updated_at: number; expires_at: number; deadline_at: number
  source_withdrawn: boolean; origin: ResearchOrigin | null; request: ResearchSettings | null; source_title: string | null
}
export type ResearchDetail = ResearchItem & { result: ResearchResult | null }

const statuses: readonly string[] = ['queued', 'working', 'stopping', 'stop_not_confirmed', 'ready', 'partial', 'failed', 'blocked', 'cancelled']
const phases: readonly string[] = ['queued', 'reading', 'drafting', 'verifying', 'verified']
const modes: readonly string[] = ['chat', 'lesson', 'quiet', 'interactive']
const resultReasons: readonly string[] = ['', 'no_evidence', 'source_unavailable', 'evidence_conflict', 'insufficient_support']
const versionedId = /^(\d{4}\.\d{4,5}|[a-z-]+(\.[A-Z]{2})?\/\d{7})v[1-9]\d*$/
const targetId = /^[A-Za-z0-9_-]{1,128}$/

function invalid(): never {
  throw new Error('Invalid research connection')
}
type Obj = Record<string, unknown>
function obj(value: unknown): Obj {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? value as Obj : invalid()
}
function text(value: unknown): string {
  return typeof value === 'string' ? value : invalid()
}
function pos(value: unknown): number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value > 0 ? value : invalid()
}
function num(value: unknown): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : invalid()
}
function oneOf<T extends string>(value: unknown, allowed: readonly string[]): T {
  return typeof value === 'string' && allowed.includes(value) ? value as T : invalid()
}
function depth(value: unknown): ResearchDepth {
  return oneOf<ResearchDepth>(value, ['overview', 'methods'])
}

/** Trim and collapse whitespace. Null when the query is blank or over its limit, or either field holds control characters. */
export function normalizeDraft(query: string, goal: string): { query: string; goal: string } | null {
  const controls = /[\u0000-\u001f\u007f-\u009f]/
  const spaced = (value: string) => value.replace(/[\t\n\r]/g, ' ')
  if (controls.test(spaced(query)) || controls.test(spaced(goal))) return null
  const clean = (value: string) => value.replace(/\s+/g, ' ').trim()
  const normalized = { query: clean(query), goal: clean(goal) }
  return normalized.query && normalized.query.length <= QUERY_LIMIT && normalized.goal.length <= GOAL_LIMIT ? normalized : null
}

function parseSettings(value: unknown): ResearchSettings {
  const raw = obj(value)
  return { public_query: text(raw.public_query), goal: text(raw.goal), depth: depth(raw.depth) }
}

function parseOrigin(value: unknown): ResearchOrigin {
  const raw = obj(value)
  const origin = {
    workspace_id: text(raw.workspace_id), session_id: text(raw.session_id), question_message_id: pos(raw.question_message_id),
    answer_message_id: pos(raw.answer_message_id), branch_id: pos(raw.branch_id), mode: oneOf<ResearchMode>(raw.mode, modes),
    source_digest: text(raw.source_digest), older_source: raw.older_source === true || raw.older_source === false ? raw.older_source : invalid(),
  }
  return origin.session_id && origin.branch_id === origin.answer_message_id ? origin : invalid()
}

/** The item every list, command lookup and stop returns. Fields the page never shows are dropped here. */
export function parseResearchItem(value: unknown): ResearchItem {
  const raw = obj(value)
  const id = text(raw.id)
  if (!targetId.test(id) || typeof raw.source_withdrawn !== 'boolean') invalid()
  const withdrawn = raw.source_withdrawn === true
  const phase = raw.phase === null || raw.phase === '' || raw.phase === undefined ? null : oneOf<ResearchPhase>(raw.phase, phases)
  return {
    id, revision: pos(raw.revision), status: oneOf<ResearchStatus>(raw.status, statuses), phase, reason: text(raw.reason),
    created_at: num(raw.created_at), updated_at: num(raw.updated_at), expires_at: num(raw.expires_at), deadline_at: num(raw.deadline_at),
    source_withdrawn: withdrawn,
    // A withdrawn item never carries content, even if a server sent some by mistake.
    origin: withdrawn || raw.origin === null ? null : parseOrigin(raw.origin),
    request: withdrawn || raw.request === null ? null : parseSettings(raw.request),
    source_title: withdrawn || raw.source_title === null ? null : text(raw.source_title),
  }
}

function parseClaim(value: unknown): ResearchClaim {
  const raw = obj(value)
  const locator = obj(raw.locator)
  const start = locator.start
  const end = locator.end
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || (start as number) < 0 || (end as number) < (start as number)) invalid()
  return {
    claim_id: oneOf(raw.claim_id, ['C1', 'C2']), text: text(raw.text), source_id: oneOf(raw.source_id, ['S1', 'S2', 'S3']),
    locator: { start: start as number, end: end as number, unit: oneOf(locator.unit, ['unicode_code_point']) },
    quote: text(raw.quote), evidence_scope: oneOf(raw.evidence_scope, ['abstract']), limitation: text(raw.limitation),
  }
}

function parseSource(value: unknown): ResearchSource {
  const raw = obj(value)
  const published = raw.published_at
  const fetched = raw.fetched_at
  if (published !== null && typeof published !== 'string' && typeof published !== 'number') invalid()
  if (typeof fetched !== 'string' && typeof fetched !== 'number') invalid()
  return {
    source_id: oneOf(raw.source_id, ['S1', 'S2', 'S3']), versioned_arxiv_id: text(raw.versioned_arxiv_id),
    canonical_url: text(raw.canonical_url), title: text(raw.title), published_at: published, fetched_at: fetched,
    abstract_digest: text(raw.abstract_digest),
  }
}

function parseResult(value: unknown, item: ResearchItem): ResearchResult {
  const raw = obj(value)
  const origin = obj(raw.origin)
  if (raw.version !== 1 || raw.work_id !== item.id || raw.revision !== item.revision || raw.status !== item.status ||
      !Array.isArray(raw.claims) || raw.claims.length > 2 || !Array.isArray(raw.sources) || raw.sources.length > 3) invalid()
  const claims = raw.claims.map(parseClaim)
  const sources = raw.sources.map(parseSource)
  const ids = new Set(sources.map(source => source.source_id))
  if (ids.size !== sources.length || claims.some(claim => !ids.has(claim.source_id))) invalid()
  // The result and its item must name the same approved question, or the return link would mislead.
  const bound = item.origin
  if (bound && (origin.session_id !== bound.session_id || origin.question_message_id !== bound.question_message_id ||
      origin.branch_id !== bound.branch_id)) invalid()
  return {
    version: 1, work_id: item.id, revision: item.revision, status: item.status as 'ready' | 'partial',
    claims, sources, reason: oneOf<ResearchResultReason>(raw.reason, resultReasons),
  }
}

/** Parse one exact revision. Pass the requested target to refuse a response about anything else. */
export function parseResearchDetail(value: unknown, target?: ReviewTarget): ResearchDetail {
  const item = parseResearchItem(value)
  if (target && (item.id !== target.id || item.revision !== target.revision)) invalid()
  const result = (value as Obj).result
  if (item.source_withdrawn || result === null || result === undefined) return { ...item, result: null }
  if (item.status !== 'ready' && item.status !== 'partial') invalid()
  return { ...item, result: parseResult(result, item) }
}

export function parseResearchPreview(value: unknown, request: ResearchRequest, workspace: string): ResearchPreview {
  const raw = obj(value)
  const origin = parseOrigin(raw.origin)
  if (origin.workspace_id !== workspace || origin.session_id !== request.session_id ||
      origin.answer_message_id !== request.answer_message_id) invalid()
  const limits = obj(raw.limits)
  if (!Array.isArray(raw.destinations) || !/^[0-9a-f]{64}$/.test(text(raw.proposal_digest))) invalid()
  const settings = parseSettings(raw.request)
  if (!settings.public_query.trim() || settings.public_query.length > QUERY_LIMIT || settings.goal.length > GOAL_LIMIT) invalid()
  return {
    origin, source_title: text(raw.source_title), request: settings, proposal_digest: raw.proposal_digest as string,
    destinations: raw.destinations.map(entry => {
      const destination = obj(entry)
      if (!Array.isArray(destination.sends) || destination.sends.some(send => typeof send !== 'string')) invalid()
      return {
        kind: oneOf<'arxiv' | 'model'>(destination.kind, ['arxiv', 'model']), host: text(destination.host),
        provider: text(destination.provider), model: text(destination.model), sends: destination.sends as string[],
      }
    }),
    limits: {
      deadline_seconds: pos(limits.deadline_seconds), retention_days: pos(limits.retention_days), max_papers: pos(limits.max_papers),
      max_attempts: pos(limits.max_attempts), arxiv_queries_per_attempt: pos(limits.arxiv_queries_per_attempt),
      model_dispatches: pos(limits.model_dispatches), max_output_tokens_per_dispatch: pos(limits.max_output_tokens_per_dispatch),
    },
  }
}

const reasonKeys: Record<string, string> = {
  no_evidence: 'researchConnection.reason.no_evidence',
  source_unavailable: 'researchConnection.reason.source_unavailable',
  evidence_conflict: 'researchConnection.reason.evidence_conflict',
  insufficient_support: 'researchConnection.reason.insufficient_support',
  owner_cancelled: 'researchConnection.reason.owner_cancelled',
  deadline_expired: 'researchConnection.reason.deadline_expired',
  dispatch_outcome_unknown: 'researchConnection.reason.dispatch_outcome_unknown',
  verification_failed: 'researchConnection.reason.verification_failed',
  access_changed: 'researchConnection.reason.access_changed',
  research_unavailable: 'researchConnection.reason.research_unavailable',
}
const genericReason = 'researchConnection.reason.generic'

/**
 * Learner copy for why a connection is partial, failed or ended. It speaks only of AVEN's own state.
 * A reason this build does not know reads generically; a queued or running item has none to show.
 */
export function researchReasonKey(status: ResearchStatus, reason: string): string | null {
  if (status === 'queued' || status === 'working' || status === 'stopping' || status === 'stop_not_confirmed') return null
  if (reason && Object.hasOwn(reasonKeys, reason)) return reasonKeys[reason]
  return reason || status === 'failed' ? genericReason : null
}

export function researchConnectionHref(target: ReviewTarget, workspace: string): string {
  const params = new URLSearchParams({ research_connection: target.id, revision: String(target.revision), dt_workspace: workspace })
  return scopedUrl('/responsibilities?' + params.toString(), workspace)
}

export function researchConnectionTarget(query: Pick<URLSearchParams, 'get'>): ReviewTarget | null {
  const id = query.get('research_connection')
  const rawRevision = query.get('revision') ?? ''
  if (!id || !targetId.test(id) || !/^[1-9]\d*$/.test(rawRevision)) return null
  const revision = Number(rawRevision)
  return Number.isSafeInteger(revision) ? { id, revision } : null
}

/**
 * The exact research return. It names the approved question and answer leaf and never the legacy
 * `message`, `study_message` or `branch` parameters, so the legacy anchor (and its own-path fallback) stays idle.
 */
export function researchReturnHref(origin: ResearchOrigin | null, workspace: string): string | null {
  if (!origin || origin.workspace_id !== workspace || !origin.session_id) return null
  const { question_message_id: question, branch_id: branch } = origin
  if (![question, branch].every(id => Number.isSafeInteger(id) && id > 0)) return null
  const params = new URLSearchParams({ research_question: String(question), research_branch: String(branch) })
  return scopedUrl(`/chat/${encodeURIComponent(origin.session_id)}?${params}`, workspace)
}

export function researchReturnAnchor(query: Pick<URLSearchParams, 'get'>): { question: number; branch: number } | null {
  const question = savedMessageId(query.get('research_question'))
  const branch = savedMessageId(query.get('research_branch'))
  return question && branch ? { question, branch } : null
}

/** A link only for a server-captured versioned arXiv id whose URL is exactly the canonical abstract page. */
export function arxivLink(source: Pick<ResearchSource, 'versioned_arxiv_id' | 'canonical_url'>): string | null {
  const id = source.versioned_arxiv_id
  return typeof id === 'string' && versionedId.test(id) && source.canonical_url === 'https://arxiv.org/abs/' + id
    ? source.canonical_url : null
}

type PlanMessage = { id?: number; role: string; parentMessageId?: number | null; lessonContinue?: boolean }
export type ResearchReturnPlan = { kind: 'focus' } | { kind: 'restore'; branches: Record<string, number> } | { kind: 'unavailable' }

/**
 * Decide the exact return. The approved answer must be a persisted assistant message and the question a
 * persisted learner question (not a lesson Continue turn). Both must be on the visible path, or the answer's
 * own chain must restore to a path that shows both. The question's own path is never a substitute: an adjacent
 * branch is a different learning context.
 */
export function planResearchReturn(
  messages: readonly PlanMessage[], visibleIds: readonly number[],
  anchor: { question: number; branch: number }, restoreAttempted: boolean,
): ResearchReturnPlan {
  const byId = new Map(messages.flatMap(message => message.id === undefined ? [] : [[message.id, message] as const]))
  const leaf = byId.get(anchor.branch)
  const question = byId.get(anchor.question)
  if (leaf?.role !== 'assistant' || question?.role !== 'user' || question.lessonContinue) return { kind: 'unavailable' }
  const visible = new Set(visibleIds)
  if (visible.has(anchor.branch) && visible.has(anchor.question)) return { kind: 'focus' }
  if (restoreAttempted) return { kind: 'unavailable' }
  const branches = branchAtMessage([...messages], anchor.branch, anchor.question)
  return branches ? { kind: 'restore', branches } : { kind: 'unavailable' }
}

function pairAt<M extends PlanMessage>(path: readonly M[], index: number, settled: (message: M) => boolean) {
  const reply = path[index]
  const question = path[index - 1]
  const persisted = (id: number | undefined) => id !== undefined && Number.isSafeInteger(id) && id > 0
  return index > 0 && reply.role === 'assistant' && persisted(reply.id) && settled(reply) && question.role === 'user' &&
    !question.lessonContinue && persisted(question.id) ? { answer: reply, question } : undefined
}

const visiblePath = <M extends PlanMessage>(messages: readonly M[], visibleIds: readonly number[]) => {
  const visible = new Set(visibleIds)
  return messages.filter(message => message.id !== undefined && visible.has(message.id))
}

/**
 * The approved pair for one reply: the reply itself and the nearest preceding visible message, which must be a
 * persisted learner question that is not a lesson Continue turn. `settled` is the caller's own filter (failed,
 * cancelled and empty turns).
 */
export function researchPair<M extends PlanMessage>(
  messages: readonly M[], visibleIds: readonly number[], answer: number, settled: (message: M) => boolean,
): { answer: M; question: M } | undefined {
  const path = visiblePath(messages, visibleIds)
  return pairAt(path, path.findIndex(message => message.id === answer), settled)
}

/** The newest reply on the visible path that has an approved pair; a Continue stretch is skipped. */
export function lastResearchReply<M extends PlanMessage>(
  messages: readonly M[], visibleIds: readonly number[], settled: (message: M) => boolean,
): { answer: number; question: number } | undefined {
  const path = visiblePath(messages, visibleIds)
  for (let index = path.length - 1; index > 0; index--) {
    const pair = pairAt(path, index, settled)
    if (pair) return { answer: pair.answer.id!, question: pair.question.id! }
  }
  return undefined
}

/** Focus the original question, marked so the focus ring shows. False when it is not on the page. */
export function focusResearchQuestion(container: HTMLElement | null, question: number): boolean {
  const node = container?.querySelector<HTMLElement>(`[data-chat-message-id="${question}"]`)
  if (!container || !node) return false
  container.querySelectorAll('[data-research-return]').forEach(other => other.removeAttribute('data-research-return'))
  node.tabIndex = -1
  node.dataset.researchReturn = 'question'
  node.focus({ preventScroll: true })
  node.scrollIntoView?.({ block: 'start' })
  return true
}
