import { get, ReadFailure } from './api'
import { parsePlanningHandoff, type PlanningHandoff } from './handoffModel'
import type { BrowserOwner } from './model'

// Kept out of api.ts: the sidebar reaches api.ts through useAvailability, and must not
// carry the handoff validators in every workspace route.
export type HandoffRead =
  { kind: 'view'; view: PlanningHandoff } | { kind: 'unsupported' } | { kind: 'denied' }
export async function readPlanningHandoff(
  owner: BrowserOwner,
  id: string,
  signal?: AbortSignal
): Promise<HandoffRead> {
  const path = '/responsibilities/' + encodeURIComponent(id) + '/planning-handoff'
  try {
    const view = await get(owner, path, parsePlanningHandoff, signal)
    if (view.responsibility_id !== id) throw new TypeError('invalid_responsibility_protocol')
    return { kind: 'view', view }
  } catch (e) {
    if (e instanceof ReadFailure) {
      if (e.status === 404 && e.code === 'handoff_unsupported') return { kind: 'unsupported' }
      if (e.status === 401 || e.status === 403 || (e.status === 404 && e.code === 'not_found'))
        return { kind: 'denied' }
    }
    throw e
  }
}
