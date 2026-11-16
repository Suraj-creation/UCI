import { get, ReadFailure } from './api'
import { parseResponsibilityAccounting, type ResponsibilityAccounting } from './accountingModel'
import type { BrowserOwner } from './model'

// Kept out of api.ts for the same reason as handoffApi.ts: the sidebar reaches api.ts through
// useAvailability and must not carry the accounting validators in every workspace route.
export type AccountingRead =
  { kind: 'view'; view: ResponsibilityAccounting } | { kind: 'unsupported' } | { kind: 'denied' }
export async function readResponsibilityAccounting(
  owner: BrowserOwner,
  id: string,
  signal?: AbortSignal
): Promise<AccountingRead> {
  const path = '/responsibilities/' + encodeURIComponent(id) + '/accounting'
  try {
    const view = await get(owner, path, parseResponsibilityAccounting, signal)
    if (view.responsibility_id !== id) throw new TypeError('invalid_responsibility_protocol')
    return { kind: 'view', view }
  } catch (e) {
    if (e instanceof ReadFailure) {
      if (e.status === 404 && e.code === 'accounting_unsupported') return { kind: 'unsupported' }
      if (e.status === 401 || e.status === 403 || (e.status === 404 && e.code === 'not_found'))
        return { kind: 'denied' }
    }
    throw e
  }
}
