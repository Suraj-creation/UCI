import type { OfferReviewAdmission, ReviewAdmission, ReviewScope } from './model'

function key(scope: ReviewScope, sessionId: string) {
  return 'deeptutor.study-review.v1.' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, sessionId]))
}

export function readPendingReview(scope: ReviewScope, sessionId: string): ReviewAdmission | null {
  try {
    const raw = sessionStorage.getItem(key(scope, sessionId))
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
  sessionStorage.setItem(key(scope, command.session_id), JSON.stringify(command))
}

export function forgetPendingReview(scope: ReviewScope, command: ReviewAdmission) {
  if (readPendingReview(scope, command.session_id)?.command_id !== command.command_id) return
  try {
    sessionStorage.removeItem(key(scope, command.session_id))
  } catch {
    // The receipt remains checkable with the original identifier.
  }
}

function offerKey(scope: ReviewScope, offerId: string) {
  return 'deeptutor.offer-review.v1.' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, offerId]))
}

export function readPendingOfferReview(scope: ReviewScope, offerId: string): OfferReviewAdmission | null {
  try {
    const raw = sessionStorage.getItem(offerKey(scope, offerId))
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
  sessionStorage.setItem(offerKey(scope, offerId), JSON.stringify(command))
}

export function forgetPendingOfferReview(scope: ReviewScope, offerId: string, command: OfferReviewAdmission) {
  if (readPendingOfferReview(scope, offerId)?.command_id !== command.command_id) return
  try {
    sessionStorage.removeItem(offerKey(scope, offerId))
  } catch {
    // Retaining the same identifier still lets the owner check the original receipt.
  }
}
