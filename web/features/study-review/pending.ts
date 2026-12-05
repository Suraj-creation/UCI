import type { PracticeRating } from '@/lib/practice-api'
import { browserStorage, withSessionStorage } from '@/shared/storage'
import type { OfferReviewAdmission, ReviewAdmission, ReviewScope, ReviewTarget } from './model'
import type { ResearchAdmission } from './research'

function key(scope: ReviewScope, sessionId: string) {
  return 'deeptutor.study-review.v1.' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, sessionId]))
}

export function readPendingReview(scope: ReviewScope, sessionId: string): ReviewAdmission | null {
  try {
    const raw = withSessionStorage(storage => storage.getItem(key(scope, sessionId)))
    const command = raw && JSON.parse(raw) as ReviewAdmission
    if (!command || command.session_id !== sessionId || typeof command.command_id !== 'string' ||
      typeof command.source_revision !== 'string' || typeof command.title !== 'string' ||
      !Array.isArray(command.criteria) || !Array.isArray(command.message_ids)) return null
    return command
  } catch {
    return null
  }
}

export function rememberPendingReview(scope: ReviewScope, command: ReviewAdmission) {
  withSessionStorage(storage => storage.setItem(key(scope, command.session_id), JSON.stringify(command)))
}

export function forgetPendingReview(scope: ReviewScope, command: ReviewAdmission) {
  if (readPendingReview(scope, command.session_id)?.command_id !== command.command_id) return
  try {
    withSessionStorage(storage => storage.removeItem(key(scope, command.session_id)))
  } catch {
    // The receipt remains checkable with the original identifier.
  }
}

function offerKey(scope: ReviewScope, offerId: string) {
  return 'deeptutor.offer-review.v1.' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, offerId]))
}

export function readPendingOfferReview(scope: ReviewScope, offerId: string): OfferReviewAdmission | null {
  try {
    const raw = withSessionStorage(storage => storage.getItem(offerKey(scope, offerId)))
    const command = raw && JSON.parse(raw) as OfferReviewAdmission
    if (!command || !Number.isSafeInteger(command.offer_version) || command.offer_version <= 0 ||
      typeof command.command_id !== 'string' || typeof command.source_revision !== 'string' ||
      !/^[0-9a-f]{64}$/.test(command.source_revision) || typeof command.title !== 'string' ||
      !Array.isArray(command.criteria) || command.criteria.some(value => typeof value !== 'string')) return null
    return command
  } catch {
    return null
  }
}

export function rememberPendingOfferReview(scope: ReviewScope, offerId: string, command: OfferReviewAdmission) {
  withSessionStorage(storage => storage.setItem(offerKey(scope, offerId), JSON.stringify(command)))
}

export function forgetPendingOfferReview(scope: ReviewScope, offerId: string, command: OfferReviewAdmission) {
  if (readPendingOfferReview(scope, offerId)?.command_id !== command.command_id) return
  try {
    withSessionStorage(storage => storage.removeItem(offerKey(scope, offerId)))
  } catch {
    // Retaining the same identifier still lets the owner check the original receipt.
  }
}

function researchKey(scope: ReviewScope, sessionId: string) {
  return 'deeptutor.research-connection.v1.' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, sessionId]))
}

/** The one saved admission whose answer was lost. It holds only what the preview already showed. */
export function readPendingResearch(scope: ReviewScope, sessionId: string): ResearchAdmission | null {
  try {
    const raw = withSessionStorage(storage => storage.getItem(researchKey(scope, sessionId)))
    const command = raw && JSON.parse(raw) as ResearchAdmission
    if (!command || command.session_id !== sessionId || typeof command.command_id !== 'string' ||
      !/^[0-9a-f-]{32,36}$/i.test(command.command_id) || !/^[0-9a-f]{64}$/.test(command.proposal_digest) ||
      typeof command.public_query !== 'string' || !command.public_query || typeof command.goal !== 'string' ||
      (command.depth !== 'overview' && command.depth !== 'methods') ||
      !Number.isSafeInteger(command.answer_message_id) || command.answer_message_id <= 0) return null
    return command
  } catch {
    return null
  }
}

export function rememberPendingResearch(scope: ReviewScope, command: ResearchAdmission) {
  withSessionStorage(storage => storage.setItem(researchKey(scope, command.session_id), JSON.stringify(command)))
}

export function forgetPendingResearch(scope: ReviewScope, command: ResearchAdmission) {
  if (readPendingResearch(scope, command.session_id)?.command_id !== command.command_id) return
  try {
    withSessionStorage(storage => storage.removeItem(researchKey(scope, command.session_id)))
  } catch {
    // The receipt remains checkable with the original identifier.
  }
}

/** A guided check or rating that was sent and has no answer yet (FIRST_SLICE.md 8.3). */
export type PendingGuidedCommand = {
  command_id: string
  action: 'check' | 'rate'
  version: number
  answer?: string
  confidence?: 1 | 2 | 3 | 4
  rating?: PracticeRating
}

function checkKey(scope: ReviewScope, target: ReviewTarget) {
  return 'aven.check:' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, target.id, target.revision]))
}

export function readPendingCheck(scope: ReviewScope, target: ReviewTarget): PendingGuidedCommand | null {
  try {
    const raw = withSessionStorage(storage => storage.getItem(checkKey(scope, target)))
    const command = raw && JSON.parse(raw) as PendingGuidedCommand
    if (!command || typeof command.command_id !== 'string' || !/^[0-9a-f-]{32,36}$/i.test(command.command_id) ||
      (command.action !== 'check' && command.action !== 'rate') || !Number.isSafeInteger(command.version) ||
      (command.answer !== undefined && typeof command.answer !== 'string') ||
      (command.confidence !== undefined && ![1, 2, 3, 4].includes(command.confidence)) ||
      (command.rating !== undefined && !['again', 'hard', 'good', 'easy'].includes(command.rating))) return null
    return command
  } catch {
    return null
  }
}

/** Returns false when the browser would not keep it: the caller then has no way to recover the draft. */
export function rememberPendingCheck(scope: ReviewScope, target: ReviewTarget, command: PendingGuidedCommand) {
  try {
    withSessionStorage(storage => storage.setItem(checkKey(scope, target), JSON.stringify(command)))
    return true
  } catch {
    return false
  }
}

export function forgetPendingCheck(scope: ReviewScope, target: ReviewTarget, commandId?: string) {
  try {
    if (commandId && readPendingCheck(scope, target)?.command_id !== commandId) return
    withSessionStorage(storage => storage.removeItem(checkKey(scope, target)))
  } catch {
    // The receipt stays checkable with the original identifier.
  }
}

const hoursKey = 'aven.check-hours'

/** The reminder hours this browser used last, as a convenience only (never a saved preference). */
export function readReminderHours(): { start: number; end: number } | null {
  try {
    const hours = JSON.parse(browserStorage.readRaw('local', hoursKey) ?? 'null')
    return hours && Number.isSafeInteger(hours.start) && Number.isSafeInteger(hours.end) && hours.start >= 0 &&
      hours.end <= 1440 && hours.end - hours.start >= 60 ? { start: hours.start, end: hours.end } : null
  } catch {
    return null
  }
}

export function rememberReminderHours(hours: { start: number; end: number }) {
  browserStorage.writeRaw('local', hoursKey, JSON.stringify(hours))
}
