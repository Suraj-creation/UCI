import type { ReviewAdmission, ReviewScope } from './model'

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
