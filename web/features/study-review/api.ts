import { scopedUrl } from '@/lib/workspace-scope'
import { apiFetch } from '@/shared/api/client'
import {
  briefFocuses, guidedReviewPhases, studyLearningSourceHref, type BriefFocus, type BriefWorker, type BriefPlacement, type CheckOpenCommand, type CommandLookup, type CommandReceipt, type DueNotice,
  type GuidedCommand, type GuidedNotice, type GuidedReview,
  type OfferReviewAdmission, type OfferReviewPreview, type OfferReviewTarget,
  type ReviewAction, type ReviewAdmission, type ReviewCustodyView, type ReviewDetail, type ReviewMetadata, type ReviewedSource,
  type ReviewSource, type ReviewTarget, type SourceSelection,
} from './model'

export class StudyReviewHttpError extends Error {
  constructor(readonly status: number, readonly code?: string) {
    super(`Study review request failed (${status})`)
  }
}

export function studyReviewDenied(error: unknown) {
  return error instanceof StudyReviewHttpError && [401, 403, 404].includes(error.status)
}

async function fetchReview(workspace: string, path: string, signal: AbortSignal, data?: object, method: 'POST' | 'PUT' = 'POST') {
  const response = await apiFetch(scopedUrl('/api/study-reviews' + path, workspace), {
    credentials: 'include', cache: 'no-store', skipAuthRedirect: true, signal,
    ...(data ? { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) } : {}),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    const code = typeof error?.detail?.code === 'string' ? error.detail.code : undefined
    throw new StudyReviewHttpError(response.status, code)
  }
  return response
}

async function json<T>(workspace: string, path: string, signal: AbortSignal, data?: object): Promise<T> {
  return (await fetchReview(workspace, path, signal, data)).json()
}

/** The scoped JSON call, shared with the research transport so that its parsers stay out of this module's chunk. */
export { json as reviewJson }

export type PracticeRoutine = {
  id: string
  revision: number
  state: 'active' | 'paused' | 'revoked'
  zone: string
  minute_of_day: number
  expires_at: number
  max_occurrences: number
  pin: { item_id: string }
}

export type PracticeRoutineView = {
  mode: 'enabled' | 'shadow'
  routine: PracticeRoutine | null
}

export type PracticeRoutineSource = {
  practice_entry_id: number
  source_revision: string
  source_label: string
  worker?: BriefWorker
}

export type PracticeRoutineAction = 'pause' | 'resume' | 'revoke'

export async function readPracticeRoutine(workspace: string, signal: AbortSignal) {
  const view = await json<PracticeRoutineView>(workspace, '/routine', signal)
  if (!view || (view.mode !== 'enabled' && view.mode !== 'shadow')) throw new StudyReviewHttpError(404)
  return view
}

export async function previewPracticeRoutineSource(workspace: string, entryId: number, signal: AbortSignal) {
  const source = await json<PracticeRoutineSource>(workspace, '/routine/source', signal, { practice_entry_id: entryId })
  if (!source || source.practice_entry_id !== entryId || !/^[0-9a-f]{64}$/.test(source.source_revision) ||
      typeof source.source_label !== 'string' || !source.source_label.trim()) {
    throw new StudyReviewHttpError(409)
  }
  return source
}

export async function configurePracticeRoutine(workspace: string, command: {
  command_id: string; expected_revision: number; practice_entry_id: number; source_revision: string
  zone: string; minute_of_day: number; grace_minutes: number; expires_at: number; max_occurrences: number
}, signal: AbortSignal) {
  const response = await fetchReview(workspace, '/routine', signal, command, 'PUT')
  return (await response.json() as { routine: PracticeRoutine }).routine
}

export async function controlPracticeRoutine(workspace: string, command: {
  command_id: string; expected_revision: number; action: PracticeRoutineAction
}, signal: AbortSignal) {
  return (await json<{ routine: PracticeRoutine }>(workspace, '/routine/action', signal, command)).routine
}


export type BriefAdmission = Pick<PracticeRoutineSource, 'practice_entry_id' | 'source_revision'> & { command_id: string; placement?: BriefPlacement }
export type BriefAnswer = { command_id: string; revision: number; blocker_id: string; focus: BriefFocus }

export async function practiceBriefEnabled(workspace: string, signal: AbortSignal) {
  return (await json<{ enabled: boolean }>(workspace, '/briefs/availability', signal)).enabled === true
}

export async function previewPracticeBriefSource(workspace: string, entryId: number, signal: AbortSignal) {
  const source = await json<PracticeRoutineSource>(workspace, '/briefs/source', signal, { practice_entry_id: entryId })
  if (!source || source.practice_entry_id !== entryId || !/^[0-9a-f]{64}$/.test(source.source_revision) ||
      typeof source.source_label !== 'string' || !source.source_label.trim()) {
    throw new StudyReviewHttpError(409)
  }
  return source
}

export async function admitPracticeBrief(workspace: string, command: BriefAdmission, signal: AbortSignal) {
  const target = await json<ReviewTarget>(workspace, '/briefs', signal, command)
  if (!target || typeof target.id !== 'string' || !/^[A-Za-z0-9_-]{1,128}$/.test(target.id) ||
      !Number.isSafeInteger(target.revision) || target.revision < 1) throw new Error('Invalid brief receipt')
  return { id: target.id, revision: target.revision }
}

export async function answerPracticeBrief(workspace: string, target: ReviewTarget, command: BriefAnswer, signal: AbortSignal) {
  const saved = await json<ReviewTarget & Pick<BriefAnswer, 'blocker_id' | 'focus'>>(
    workspace, '/' + encodeURIComponent(target.id) + '/brief-answer', signal, command,
  )
  if (!saved || saved.id !== target.id || saved.revision !== target.revision ||
      saved.blocker_id !== command.blocker_id || saved.focus !== command.focus) throw new Error('Invalid brief answer receipt')
  return saved
}


export type ProposalSource = { workspace_id: string; workspace_name: string; filename: string; source_revision: string }
export type ProposalAdmission = Pick<ProposalSource, 'filename' | 'source_revision'> & { command_id: string }

export async function previewProposalSource(workspace: string, filename: string, signal: AbortSignal) {
  const source = await json<ProposalSource>(workspace, '/proposals/source', signal, { filename })
  if (source.workspace_id !== workspace || source.filename !== filename || typeof source.workspace_name !== 'string' ||
      !/^[a-f0-9]{64}$/.test(source.source_revision)) throw new Error('Invalid proposal source')
  return source
}

export async function admitProposal(workspace: string, command: ProposalAdmission, signal: AbortSignal) {
  const saved = await json<ReviewTarget>(workspace, '/proposals', signal, command)
  if (!saved || typeof saved.id !== 'string' || !/^[A-Za-z0-9_-]{1,128}$/.test(saved.id) ||
      !Number.isSafeInteger(saved.revision) || saved.revision < 1) throw new Error('Invalid proposal receipt')
  return { id: saved.id, revision: saved.revision }
}

export type AvailabilityReason = '' | 'not_member' | 'unavailable' | 'auth_disabled' | 'unsupported_topology' |
  'unsupported_sqlite_runtime' | 'unsupported_storage' | 'store_incompatible' | 'store_busy'

export async function reviewEnabled(workspace: string, signal: AbortSignal) {
  const status = await json<{enabled: boolean; can_prepare?: boolean; specialist_enabled?: boolean; research_enabled?: boolean; reason?: string}>(workspace, '/availability', signal)
  // A learner only ever sees '', 'not_member' or 'unavailable'; the operator reasons reach an admin alone.
  return {
    enabled: status.enabled === true,
    canPrepare: status.enabled === true && status.can_prepare !== false,
    ...(status.specialist_enabled === true ? { specialistEnabled: true } : {}),
    // Present only when every research gate passes; an absent key means no research entry anywhere.
    ...(status.enabled === true && status.research_enabled === true ? { researchEnabled: true } : {}),
    reason: (typeof status.reason === 'string' ? status.reason : '') as AvailabilityReason,
  }
}

export async function readReviewSource(workspace: string, sessionId: string, branchId: number | undefined, signal: AbortSignal) {
  const query = new URLSearchParams({ session_id: sessionId })
  if (branchId !== undefined) query.set('branch_id', String(branchId))
  const source = await json<ReviewSource>(workspace, '/source?' + query.toString(), signal)
  if (source.session_id !== sessionId || !Array.isArray(source.messages)) throw new StudyReviewHttpError(404)
  return source
}

export function previewStudyReview(workspace: string, source: SourceSelection, signal: AbortSignal) {
  return json<ReviewedSource>(workspace, '/preview', signal, source)
}

export function admitStudyReview(workspace: string, command: ReviewAdmission, signal: AbortSignal) {
  return json<ReviewMetadata>(workspace, '', signal, command)
}

function offerPath(id: string) {
  return '/offers/' + encodeURIComponent(id)
}

export async function readOfferReview(workspace: string, target: OfferReviewTarget, signal: AbortSignal) {
  const preview = await json<OfferReviewPreview>(workspace, offerPath(target.id) + '?version=' + target.version, signal)
  const href = studyLearningSourceHref(preview?.source_href, preview?.source_kind, workspace)
  if (!preview || !href || preview.offer_id !== target.id || preview.offer_version !== target.version ||
      typeof preview.source_title !== 'string' || typeof preview.source_label !== 'string' ||
      typeof preview.title !== 'string' || typeof preview.source_revision !== 'string' ||
      !/^[0-9a-f]{64}$/.test(preview.source_revision) || !Array.isArray(preview.criteria) ||
      !preview.criteria.length || preview.criteria.some(value => typeof value !== 'string')) {
    throw new Error('Invalid learning review brief')
  }
  return { ...preview, source_href: href }
}

export function admitOfferReview(workspace: string, offerId: string, command: OfferReviewAdmission, signal: AbortSignal) {
  return json<ReviewMetadata>(workspace, offerPath(offerId), signal, command)
}

export async function listStudyReviews(workspace: string, query: { sessionId: string } | 'ready' | 'commands', signal: AbortSignal) {
  const path = query === 'ready' ? '?ready_only=true' : query === 'commands' ? '/commands'
    : '?' + new URLSearchParams({ session_id: query.sessionId }).toString()
  const response = await json<{items: ReviewMetadata[]}>(workspace, path, signal)
  if (!Array.isArray(response.items)) throw new Error('Invalid study review list')
  return typeof query === 'object' ? response.items.filter(item => item.session_id === query.sessionId) : response.items
}

export function checkReviewCommand(workspace: string, commandId: string, signal: AbortSignal) {
  return json<ReviewMetadata>(workspace, '/commands/' + encodeURIComponent(commandId), signal)
}

function reviewPath(target: ReviewTarget, suffix = '') {
  return '/' + encodeURIComponent(target.id) + suffix + '?revision=' + target.revision
}

export async function readStudyReview(workspace: string, target: ReviewTarget, signal: AbortSignal): Promise<ReviewCustodyView> {
  const payload = await json<{
    id: unknown; revision: unknown; custody?: { state?: unknown; expires_at?: unknown }; review: ReviewDetail | null
  }>(workspace, reviewPath(target) + '&include_custody=true', signal)
  if (payload?.id !== target.id || payload.revision !== target.revision) throw new StudyReviewHttpError(404)
  const { custody, review } = payload
  if (Object.keys(payload).length !== 4 || !custody || Object.keys(custody).length !== 2 ||
      typeof custody.expires_at !== 'number' || !Number.isFinite(custody.expires_at)) {
    throw new Error('Invalid study review custody')
  }
  const expiresAt = new Date(custody.expires_at * 1000)
  if (Number.isNaN(expiresAt.getTime())) throw new Error('Invalid study review deadline')
  const { state } = custody
  if (state === 'available' && review?.id === target.id && review.revision === target.revision &&
      typeof review.status === 'string' && review.status !== 'withdrawn' && Object.hasOwn(review, 'result')) {
    const brief = review.brief
    if (brief !== undefined && (!brief || typeof brief.blocker_id !== 'string' ||
        typeof brief.question !== 'string' || (brief.focus !== null && !briefFocuses.includes(brief.focus)))) {
      throw new Error('Invalid brief focus state')
    }
    return { state, expiresAt, review }
  }
  if (review === null && (state === 'source_withdrawn' || state === 'expired_cleanup_pending' || state === 'expired_removed')) {
    return { state, expiresAt, review }
  }
  throw new Error('Invalid study review custody')
}

const bindings = ['private', 'practice']
const outcomeStates = ['pending', 'recorded', 'refused']
const noticeStates = ['pending', 'deferred', 'available', 'acknowledged', 'suppressed']

function guidedProjection(raw: GuidedReview, target: ReviewTarget): GuidedReview {
  if (!raw || raw.id !== target.id || raw.revision !== target.revision) throw new StudyReviewHttpError(404)
  const binding = raw.binding ?? 'private'
  if (!guidedReviewPhases.includes(raw.phase) || !Number.isSafeInteger(raw.version) || raw.version < 0 ||
      !Number.isSafeInteger(raw.position) || raw.position < 1 || !Number.isSafeInteger(raw.total) ||
      !['chat', 'mastery', 'practice'].includes(raw.source_kind) || typeof raw.can_write !== 'boolean' ||
      !bindings.includes(binding) || (raw.outcome && !outcomeStates.includes(raw.outcome.state)) ||
      (raw.notice && !noticeStates.includes(raw.notice.state))) {
    throw new Error('Invalid guided review')
  }
  // Fields an older server does not send take their neutral value, so the page never guesses a state.
  const view: GuidedReview = {
    ...raw, binding,
    // The answer options exist only for a Practice-bound check; a private check never carries them.
    check: binding === 'practice' ? raw.check ?? null : null,
    outcome: raw.outcome ?? null, needs_rating: raw.needs_rating === true, notice: raw.notice ?? null,
    remind: raw.remind === true, can_remind: raw.can_remind === true, window: raw.window ?? null, scheduled_at: raw.scheduled_at ?? null,
    submitted_at: raw.submitted_at ?? null, self_assessment: raw.self_assessment ?? null,
    practised_at: raw.practised_at ?? null,
  }
  if (view.phase === 'due') {
    // Keep the delayed check question-only even if a response carries extra fields.
    return {
      ...view, title: null, source_title: null, source_label: null, source_href: null,
      hint: null, answer: null, reference: null, used_help: false,
      outcome: null, practised_at: null, needs_rating: false, self_assessment: null,
    }
  }
  return view
}

export async function readGuidedReview(workspace: string, target: ReviewTarget, signal: AbortSignal) {
  return guidedProjection(await json<GuidedReview>(workspace, reviewPath(target, '/guided'), signal), target)
}

export function openGuidedCheck(workspace: string, reviewId: string, command: CheckOpenCommand, signal: AbortSignal) {
  return json<{ counted: boolean }>(workspace, '/' + encodeURIComponent(reviewId) + '/guided/open', signal, command)
}

export async function submitGuidedReviewAction(workspace: string, target: ReviewTarget, command: GuidedCommand, signal: AbortSignal) {
  if (command.revision !== target.revision) throw new Error('Guided command revision mismatch')
  return guidedProjection(await json<GuidedReview>(workspace, reviewPath(target, '/guided'), signal, command), target)
}

export async function listDueNotices(workspace: string, signal: AbortSignal): Promise<DueNotice[]> {
  const response = await json<{items: DueNotice[]; count: number}>(workspace, '/notices', signal)
  if (!Array.isArray(response?.items) || response.items.some(item => typeof item?.notice_id !== 'string' ||
      typeof item.review_id !== 'string' || !Number.isSafeInteger(item.revision) || typeof item.href !== 'string')) {
    throw new Error('Invalid due check list')
  }
  return response.items
}

async function noticeAction(workspace: string, noticeId: string, verb: 'acknowledge' | 'stop', signal: AbortSignal, command: object) {
  const notice = await json<GuidedNotice>(workspace, '/notices/' + encodeURIComponent(noticeId) + '/' + verb, signal, command)
  if (!notice || !noticeStates.includes(notice.state)) throw new Error('Invalid due check notice')
  return notice
}

export function acknowledgeNotice(
  workspace: string, noticeId: string, command: { command_id: string; reason: 'opened' | 'not_now' }, signal: AbortSignal,
) {
  return noticeAction(workspace, noticeId, 'acknowledge', signal, command)
}

export function stopNotice(workspace: string, noticeId: string, command: { command_id: string }, signal: AbortSignal) {
  return noticeAction(workspace, noticeId, 'stop', signal, command)
}

/**
 * Ask whether a guided or notice command committed (FIRST_SLICE.md 6.1.3). Only `missing` means it
 * never did; `unavailable` (a live receipt whose check is gone, or a retired review) and `saved`
 * both mean it did, so neither is ever a reason to send the command again. Anything else rejects:
 * the caller must say it could not confirm and still offer no resubmit.
 */
export async function readCommand(workspace: string, commandId: string, signal: AbortSignal): Promise<CommandLookup> {
  let receipt: CommandReceipt
  try {
    receipt = await json<CommandReceipt>(workspace, '/commands/' + encodeURIComponent(commandId), signal)
  } catch (failure) {
    if (failure instanceof StudyReviewHttpError && failure.status === 404) {
      if (failure.code === 'receipt_missing') return { state: 'missing' }
      if (failure.code === 'review_unavailable') return { state: 'unavailable' }
    }
    throw failure
  }
  if (receipt?.command_id !== commandId || typeof receipt.action !== 'string' || typeof receipt.available !== 'boolean' ||
      !/^(guided|notice):/.test(receipt.action)) {
    throw new Error('Invalid command receipt')
  }
  return receipt.available ? { state: 'saved', receipt } : { state: 'unavailable' }
}

export function submitReviewAction(workspace: string, target: ReviewTarget, action: ReviewAction, signal: AbortSignal, note?: string) {
  return json<ReviewMetadata>(workspace, '/' + encodeURIComponent(target.id) + '/action', signal, {
    revision: target.revision, action, ...(note ? { note } : {}),
  })
}

export async function downloadStudyReview(workspace: string, target: ReviewTarget, signal: AbortSignal) {
  return (await fetchReview(workspace, reviewPath(target, '/download'), signal)).blob()
}
