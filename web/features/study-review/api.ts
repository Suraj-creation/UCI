import { scopedUrl } from '@/lib/workspace-scope'
import { apiFetch } from '@/shared/api/client'
import {
  guidedReviewPhases, studyLearningSourceHref, type GuidedReview, type GuidedReviewAction,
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

async function fetchReview(workspace: string, path: string, signal: AbortSignal, data?: object) {
  const response = await apiFetch(scopedUrl('/api/study-reviews' + path, workspace), {
    credentials: 'include', cache: 'no-store', skipAuthRedirect: true, signal,
    ...(data ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) } : {}),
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

export async function reviewEnabled(workspace: string, signal: AbortSignal) {
  const status = await json<{enabled: boolean; can_prepare?: boolean}>(workspace, '/availability', signal)
  return { enabled: status.enabled === true, canPrepare: status.enabled === true && status.can_prepare !== false }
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
    return { state, expiresAt, review }
  }
  if (review === null && (state === 'source_withdrawn' || state === 'expired_cleanup_pending' || state === 'expired_removed')) {
    return { state, expiresAt, review }
  }
  throw new Error('Invalid study review custody')
}

function guidedProjection(raw: GuidedReview, target: ReviewTarget): GuidedReview {
  if (!raw || raw.id !== target.id || raw.revision !== target.revision) throw new StudyReviewHttpError(404)
  if (!guidedReviewPhases.includes(raw.phase) || !Number.isSafeInteger(raw.version) || raw.version < 0 ||
      !Number.isSafeInteger(raw.position) || raw.position < 1 || !Number.isSafeInteger(raw.total) ||
      !['chat', 'mastery', 'practice'].includes(raw.source_kind) || typeof raw.can_write !== 'boolean') {
    throw new Error('Invalid guided review')
  }
  if (raw.phase === 'due') {
    // Keep the delayed check question-only even if a response carries extra fields.
    return {
      ...raw, title: null, source_title: null, source_label: null, source_href: null,
      hint: null, answer: null, reference: null, used_help: false,
    }
  }
  return raw
}

export async function readGuidedReview(workspace: string, target: ReviewTarget, signal: AbortSignal) {
  return guidedProjection(await json<GuidedReview>(workspace, reviewPath(target, '/guided'), signal), target)
}

export async function submitGuidedReviewAction(
  workspace: string, target: ReviewTarget, version: number, action: GuidedReviewAction, signal: AbortSignal, answer?: string,
) {
  const command = { revision: target.revision, version, action, ...(answer === undefined ? {} : { answer }) }
  return guidedProjection(await json<GuidedReview>(workspace, reviewPath(target, '/guided'), signal, command), target)
}

export function submitReviewAction(workspace: string, target: ReviewTarget, action: ReviewAction, signal: AbortSignal, note?: string) {
  return json<ReviewMetadata>(workspace, '/' + encodeURIComponent(target.id) + '/action', signal, {
    revision: target.revision, action, ...(note ? { note } : {}),
  })
}

export async function downloadStudyReview(workspace: string, target: ReviewTarget, signal: AbortSignal) {
  return (await fetchReview(workspace, reviewPath(target, '/download'), signal)).blob()
}
