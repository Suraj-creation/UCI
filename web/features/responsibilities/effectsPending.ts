import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { uuid, type BrowserOwner } from './model'
import type { EffectEnvelope } from './effectsModel'
export type PendingEffect = {
  command_id: string
  target_id: string
  operation: EffectEnvelope['command']['operation']
  created_at: number
}
const base = 'deeptutor.responsibility-effects.v1.'
const prefix = (principal: string) => base + encodeURIComponent(principal) + '/'
const key = (owner: BrowserOwner) =>
  prefix(owner.principal) + encodeURIComponent(owner.workspace)
function storage<T>(fn: (store: Storage) => T) {
  try {
    return fn(window.sessionStorage)
  } catch {
    throw Error('storageUnavailable')
  }
}
const operations = [
  'request_intent',
  'revise_intent',
  'renew_review',
  'approve',
  'reject',
  'revoke_permission',
  'stop_outcome_checks',
  'lookup',
]
function valid(v: unknown): v is PendingEffect {
  return (
    !!v &&
    typeof v === 'object' &&
    Object.keys(v).length === 4 &&
    'command_id' in v &&
    uuid(v.command_id) &&
    'target_id' in v &&
    uuid(v.target_id) &&
    'operation' in v &&
    operations.includes(String(v.operation)) &&
    'created_at' in v &&
    Number.isSafeInteger(v.created_at) &&
    Number(v.created_at) >= 0
  )
}
export function listPendingEffects(owner: BrowserOwner): PendingEffect[] {
  return storage(store => {
    const raw = store.getItem(key(owner)),
      rows: unknown = raw === null ? [] : JSON.parse(raw)
    if (
      !Array.isArray(rows) ||
      rows.length > 8 ||
      !rows.every(valid) ||
      new Set(rows.map(r => r.command_id)).size !== rows.length
    )
      throw Error('storageUnavailable')
    return rows
  })
}
export function rememberEffect(owner: BrowserOwner, id: string, env: EffectEnvelope) {
  const rows = listPendingEffects(owner)
  if (rows.length >= 8 || rows.some(r => r.command_id === env.command_id))
    throw Error('storageUnavailable')
  const entry = {
    command_id: env.command_id,
    target_id: id,
    operation: env.command.operation,
    created_at: Date.now(),
  }
  if (!valid(entry)) throw Error('storageUnavailable')
  storage(store => store.setItem(key(owner), JSON.stringify([...rows, entry])))
  return entry
}
export function forgetEffect(owner: BrowserOwner, command: string) {
  const rows = listPendingEffects(owner).filter(r => r.command_id !== command)
  storage(store =>
    rows.length ? store.setItem(key(owner), JSON.stringify(rows)) : store.removeItem(key(owner))
  )
}
let watched: string | null = null
export function watchEffectsOwner(principal: string) {
  storage(store => {
    for (let i = store.length - 1; i >= 0; i--) {
      const k = store.key(i)
      if (k?.startsWith(base) && !k.startsWith(prefix(principal))) store.removeItem(k)
    }
  })
  if (watched === principal || recoveryPrincipal() !== principal) return
  watched = principal
  const boundary = () => {
    if (recoveryPrincipal() === principal) return
    window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    if (watched === principal) watched = null
    try {
      storage(store => {
        for (let i = store.length - 1; i >= 0; i--) {
          const k = store.key(i)
          if (k?.startsWith(prefix(principal))) store.removeItem(k)
        }
      })
    } catch {
      /* Retry at the next verified owner boundary. */
    }
  }
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
}
