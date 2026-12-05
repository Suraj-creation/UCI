import { scopedUrl } from '@/lib/workspace-scope'
import type { ReviewSection } from '@/features/continue/model'
import { offerDestination, type OfferSource } from '@/features/learning-offers/model'
import type { PracticeRating } from '@/lib/practice-api'
import { normalizeInternalReturnPath } from '@/shared/auth/return-url'

export type ReviewTarget = { id: string; revision: number }
export type ReviewScope = { principal: string; workspace: string; specialistEnabled?: boolean; researchEnabled?: boolean }
export type ReviewStatus = 'queued' | 'working' | 'ready' | 'partial' | 'failed' | 'blocked' |
  'stopping' | 'stop_not_confirmed' | 'cancelled' | 'completed' | 'accepted_partial' | 'withdrawn'

export const briefFocuses = ['explain', 'apply', 'compare'] as const
export type BriefFocus = typeof briefFocuses[number]
export type BriefWorker = { worker_id: string; generation: number }
export type BriefPlacement = BriefWorker & { host: 'managed' | 'local' }
export type StudyBrief = { blocker_id: string; question: string; focus: BriefFocus | null }

export type ReviewMetadata = ReviewTarget & {
  brief?: StudyBrief
  specialist?: boolean
  placement?: BriefPlacement
  title: string | null
  session_id: string | null
  source_title: string | null
  status: ReviewStatus
  phase?: string | null
  reason?: string | null
  created_at: string | number
  updated_at: string | number
  older_source: boolean
  source_revision?: string | null
  source_kind?: 'chat' | 'workspace_file' | OfferSource | null
  source_label?: string | null
  source_href?: string | null
  branch_id?: number | null
  message_ids?: number[]
}

export type SourceMessage = { id: number; role: 'user' | 'assistant'; text: string; created_at: number | null }
export type ReviewSource = {
  session_id: string; source_title: string; branch_id: number | null; messages: SourceMessage[]
}
export type SourceSelection = { session_id: string; branch_id?: number; message_ids: number[] }
export type ReviewedSource = {
  source_revision: string; title: string; source_title: string; criteria: string[]; message_count: number
}
export type ReviewAdmission = SourceSelection & {
  source_revision: string; command_id: string; title: string; criteria: string[]
}
export type OfferReviewTarget = { id: string; version: number }
export type OfferReviewPreview = {
  offer_id: string; offer_version: number; source_kind: OfferSource
  source_title: string; source_label: string; source_revision: string; source_href: string
  title: string; criteria: string[]
}
export type OfferReviewAdmission = Pick<OfferReviewPreview, 'offer_version' | 'source_revision' | 'title' | 'criteria'> & {
  command_id: string
}
export type ReviewAction = 'complete' | 'accept_partial' | 'request_changes' | 'cancel' | 'retry'
export type Citation = { message_id: number; quote: string }
export type CitedText = { text: string; citations: Citation[] }
export type ReviewResult = {
  recap: CitedText[]
  questions: { question: string; answer: string; citations: Citation[] }[]
  worked_example: CitedText | null
  checks: { criterion: string; status: 'met' | 'not_met' | 'unchecked'; detail: string }[]
}
export type ReviewDetail = ReviewMetadata & {
  result: ReviewResult | null; latest_revision?: number
  /** 1 while a private check question is withheld from the result until the check is done. */
  held_back?: 0 | 1
}
export type ReviewCustodyState = 'source_withdrawn' | 'expired_cleanup_pending' | 'expired_removed'
export type ReviewCustodyView = { state: 'available'; expiresAt: Date; review: ReviewDetail } |
  { state: ReviewCustodyState; expiresAt: Date; review: null }

export const guidedReviewPhases = ['question', 'comparison', 'scheduled', 'due', 'submitted', 'checked', 'finished'] as const
export type GuidedReviewPhase = typeof guidedReviewPhases[number]
export type GuidedReviewAction = 'help' | 'reveal' | 'answer' | 'advance' | 'check' | 'rate' | 'self_assess' | 'remind'
export type GuidedWindow = { tz: string; start: number; end: number }
export type GuidedSelfAssessment = 'got_it' | 'partly' | 'not_yet'
export type GuidedOutcome = {
  state: 'pending' | 'recorded' | 'refused'
  refusal: 'native_conflict' | 'native_source_unavailable' | 'access_lost' | null
  rating: PracticeRating
  correct: boolean | null
  self_report: boolean
  recorded_at: number | null
  native_due_at: number | null
  preceded_by_native: boolean
}
export type GuidedNotice = {
  state: 'pending' | 'deferred' | 'available' | 'acknowledged' | 'suppressed'
  reason: string | null
  available_at: number | null
}
export type GuidedCheckItem = { kind: 'objective' | 'prose'; options: Record<string, string> | null; multi: boolean }
export type GuidedReview = ReviewTarget & {
  version: number
  phase: GuidedReviewPhase
  source_kind: 'chat' | OfferSource
  position: number
  total: number
  used_help: boolean
  title: string | null
  source_title: string | null
  source_label: string | null
  source_href: string | null
  question: string | null
  hint: string | null
  answer: string | null
  reference: string | null
  due_at: number | null
  answered: number
  assisted: number
  can_write: boolean
  binding: 'private' | 'practice'
  check: GuidedCheckItem | null
  outcome: GuidedOutcome | null
  needs_rating: boolean
  notice: GuidedNotice | null
  remind: boolean
  can_remind: boolean
  window: GuidedWindow | null
  scheduled_at: number | null
  submitted_at: number | null
  self_assessment: GuidedSelfAssessment | null
  practised_at: number | null
}
export type GuidedCommand = {
  command_id?: string
  revision: number
  version: number
  action: GuidedReviewAction
  answer?: string
  confidence?: 1 | 2 | 3 | 4
  rating?: PracticeRating
  self_assessment?: GuidedSelfAssessment
  remind?: boolean
  window?: GuidedWindow
}
export type CheckOpenEntry = 'due_checks' | 'continue' | 'direct'
export type CheckOpenCommand = { command_id: string; revision: number; entry: CheckOpenEntry }
export type DueNotice = {
  notice_id: string
  review_id: string
  revision: number
  due_at: number
  available_at: number
  href: string
  why: Record<string, unknown>
}
/** What `GET /commands/{id}` says about a guided or notice command (FIRST_SLICE.md 6.1.3). */
export type CommandReceipt = {
  command_id: string
  action: string
  review_id: string
  revision: number
  accepted_at: number
  available: boolean
}
/** The truth about a command id: committed and live, committed but gone, or never committed. */
export type CommandLookup = { state: 'saved'; receipt: CommandReceipt } | { state: 'unavailable' } | { state: 'missing' }

export function reviewHref(target: ReviewTarget, workspace: string, section?: ReviewSection): string {
  const params = new URLSearchParams({ study_review: target.id, revision: String(target.revision), dt_workspace: workspace })
  if (section && section !== 'overview') params.set('section', section)
  return scopedUrl('/responsibilities?' + params.toString(), workspace)
}

export function guidedReviewHref(target: ReviewTarget, workspace: string, entry?: Exclude<CheckOpenEntry, 'direct'>) {
  return reviewHref(target, workspace) + '&guided=1' + (entry ? '&entry=' + entry : '')
}

export function reviewTarget(query: Pick<URLSearchParams, 'get'>): ReviewTarget | null {
  const id = query.get('study_review')
  const rawRevision = query.get('revision') ?? ''
  if (!id || !/^[A-Za-z0-9_-]{1,128}$/.test(id) || !/^[1-9]\d*$/.test(rawRevision)) return null
  const revision = Number(rawRevision)
  return Number.isSafeInteger(revision) ? { id, revision } : null
}

export function reviewInboxHref(workspace: string, filter: 'results' | 'reconciliation' = 'results') {
  return scopedUrl('/responsibilities?view=inbox&filter=' + filter, workspace)
}

function validOfferTarget(id: string | null, version: number): id is string {
  return !!id && /^[0-9a-f]{32}$/.test(id) && Number.isSafeInteger(version) && version > 0
}

export function offerReviewTarget(query: Pick<URLSearchParams, 'get'>): OfferReviewTarget | null {
  const id = query.get('prepare_offer')
  const raw = query.get('offer_version') ?? ''
  const version = /^[1-9]\d*$/.test(raw) ? Number(raw) : 0
  return validOfferTarget(id, version) ? { id, version } : null
}

export function offerReviewHref({ id, version }: OfferReviewTarget, workspace: string): string {
  if (!validOfferTarget(id, version)) return ''
  return scopedUrl('/responsibilities?' + new URLSearchParams({
    view: 'inbox', filter: 'offers', prepare_offer: id, offer_version: String(version),
  }), workspace)
}

export function studyLearningSourceHref(href: unknown, kind: unknown, workspace: string) {
  const path = offerDestination(href, workspace)
  if (kind === 'mastery' && path?.startsWith('/learning/mastery/')) return path
  if (kind === 'practice' && path?.startsWith('/learning/practice?')) return path
  return null
}

export function guidedSourceHref(review: GuidedReview, workspace: string) {
  if (review.phase === 'due' || !review.source_href) return null
  if (review.source_kind !== 'chat') return studyLearningSourceHref(review.source_href, review.source_kind, workspace)
  const href = normalizeInternalReturnPath(review.source_href, '')
  if (!href) return null
  const target = new URL(href, 'https://deeptutor.invalid')
  const scopes = target.searchParams.getAll('dt_workspace')
  return /^\/chat\/[\w-]+\/?$/.test(target.pathname) && scopes.length === 1 && scopes[0] === workspace &&
    !target.searchParams.has('workspace') ? href : null
}

export function studyConversationHref(sessionId: string, workspace: string, messageId?: number, branchId?: number | null) {
  const path = '/chat/' + encodeURIComponent(sessionId)
  const params = new URLSearchParams()
  if (messageId !== undefined) params.set('study_message', String(messageId))
  if (branchId && messageId !== undefined) params.set('branch', String(branchId))
  return scopedUrl(params.size ? `${path}?${params}` : path, workspace)
}

export function selectedMessageIds(messages: readonly SourceMessage[], selection: readonly number[]) {
  const remaining = new Set(selection)
  return messages.filter(message => Number.isSafeInteger(message.id) && message.id > 0 && remaining.delete(message.id))
    .map(message => message.id)
}

export function hasReviewResult(status: ReviewStatus) {
  return status === 'ready' || status === 'partial' || status === 'completed' || status === 'accepted_partial'
}

export function asDate(value: number | string | null | undefined): Date | null {
  if (value == null) return null
  const date = new Date(typeof value === 'number' && value < 1e12 ? value * 1000 : value)
  return Number.isNaN(date.getTime()) ? null : date
}
