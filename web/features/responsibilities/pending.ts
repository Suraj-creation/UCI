import type { SchemaCommandEnvelope } from '@/contracts/generated/api'
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED, type RecoveryPrincipalResolution } from '@/lib/recovery-principal'
import { uuid, type BrowserOwner } from './model'
export type Pending = {
  command_id: string
  request_id?: string
  target_id?: string
  operation: SchemaCommandEnvelope['command']['operation']
  created_at: number
  legacy?: true
}
function prefix(principal: string) {
  return 'deeptutor.responsibilities.v1.' + encodeURIComponent(principal) + '/'
}
function key(owner: BrowserOwner) {
  return prefix(owner.principal) + encodeURIComponent(owner.workspace)
}
function storage<T>(fn: (store: Storage) => T): T {
  try {
    return fn(window.sessionStorage)
  } catch {
    throw Error('storageUnavailable')
  }
}
export function newId() {
  const source = globalThis.crypto
  let bytes: Uint8Array
  try {
    if (source?.randomUUID) {
      const id = source.randomUUID()
      if (uuid(id)) return id
    }
    if (!source?.getRandomValues) throw Error()
    bytes = source.getRandomValues(new Uint8Array(16))
  } catch {
    throw Error('randomnessUnavailable')
  }
  bytes[6] = (bytes[6] & 15) | 64
  bytes[8] = (bytes[8] & 63) | 128
  const hex = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('')
  return [
    hex.slice(0, 8),
    hex.slice(8, 12),
    hex.slice(12, 16),
    hex.slice(16, 20),
    hex.slice(20),
  ].join('-')
}
function valid(v: unknown): v is Pending {
  if (
    !v ||
    typeof v !== 'object' ||
    !('operation' in v) ||
    !('command_id' in v) ||
    !uuid(v.command_id) ||
    !('created_at' in v) ||
    !Number.isSafeInteger(v.created_at) ||
    Object.keys(v).length !== 4
  )
    return false
  if (v.operation === 'admit') return 'request_id' in v && uuid(v.request_id)
  return (
    ['pause', 'resume', 'revise', 'cancel'].some(op => op === v.operation) &&
    'target_id' in v &&
    uuid(v.target_id)
  )
}
function readRows(store: Storage, itemKey: string): Pending[] {
  const raw = store.getItem(itemKey)
  if (raw === null) return []
  const values: unknown = JSON.parse(raw)
  if (
    !Array.isArray(values) ||
    values.length > 8 ||
    !values.every(valid) ||
    new Set(values.map(row => row.command_id)).size !== values.length
  )
    throw Error('storageUnavailable')
  return values
}
function lifecycleKey(owner: BrowserOwner, epoch: string | null) {
  if (!uuid(epoch)) throw Error('storageUnavailable')
  return key(owner) + '/lifecycle/' + epoch
}
export function listPending(owner: BrowserOwner, epoch: string | null): Pending[] {
  const itemKey = lifecycleKey(owner, epoch)
  return storage(store => {
    const scoped = readRows(store, itemKey)
    // The old format has no evidence of its originating store. Keep its
    // exact receipt recoverable without writing it to any newer scope.
    const legacy = readRows(store, key(owner)).map(row => ({ ...row, legacy: true as const }))
    const rows = [...legacy, ...scoped]
    if (new Set(rows.map(row => row.command_id)).size !== rows.length)
      throw Error('storageUnavailable')
    return rows
  })
}
export function remember(owner: BrowserOwner, env: SchemaCommandEnvelope, epoch: string | null): Pending {
  const rows = listPending(owner, epoch)
  if (rows.length >= 8 || rows.some(p => p.command_id === env.command_id))
    throw Error('pendingLimit')
  const cmd = env.command
  const pending = {
    command_id: env.command_id,
    operation: cmd.operation,
    created_at: Date.now(),
    ...(cmd.operation === 'admit'
      ? { request_id: cmd.request_id }
      : { target_id: cmd.responsibility_id }),
  }
  if (!valid(pending)) throw Error('randomnessUnavailable')
  const scoped = rows.filter(row => !row.legacy)
  storage(store => store.setItem(lifecycleKey(owner, epoch), JSON.stringify([...scoped, pending])))
  return pending
}
export function forget(owner: BrowserOwner, original: Pending, epoch: string | null) {
  const itemKey = original.legacy ? key(owner) : lifecycleKey(owner, epoch)
  storage(store => {
    const left = readRows(store, itemKey).filter(row => row.command_id !== original.command_id)
    if (left.length) store.setItem(itemKey, JSON.stringify(left))
    else store.removeItem(itemKey)
  })
}
export function clearPrincipal(principal: string) {
  storage(store => {
    const owned = prefix(principal)
    for (let i = store.length - 1; i >= 0; i--) {
      const k = store.key(i)
      if (k?.startsWith(owned)) store.removeItem(k)
    }
  })
}
// Keep the logout listener alive across route unmounts. Only the verified owner
// string is captured in this browser tab; a principal event releases the listener.
let watchedPrincipal: string | null = null
export function watchPendingOwner(principal: string) {
  if (
    typeof window === 'undefined' ||
    watchedPrincipal === principal ||
    recoveryPrincipal() !== principal
  )
    return
  watchedPrincipal = principal
  const boundary = (event: Event) => {
    if (recoveryPrincipal() === principal ||
      (event as CustomEvent<RecoveryPrincipalResolution>).detail === 'unavailable') return
    window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    if (watchedPrincipal === principal) watchedPrincipal = null
    try {
      clearPrincipal(principal)
    } catch {
      /* Retry removal on the next verified owner boundary. */
    }
  }
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
}
export function clearOtherPrincipals(principal: string) {
  storage(store => {
    for (let i = store.length - 1; i >= 0; i--) {
      const k = store.key(i)
      if (k?.startsWith('deeptutor.responsibilities.v1.') && !k.startsWith(prefix(principal)))
        store.removeItem(k)
    }
  })
}

function u2Key(owner: BrowserOwner, epoch: string | null, target: string) {
  if (!owner.reviewedContext || !uuid(epoch) || !uuid(target)) throw Error('storageUnavailable')
  return key(owner) + '/u2/' + epoch + '/' + encodeURIComponent(owner.reviewedContext) + '/' + target
}

export type U2Original = Readonly<{
  command_id: string
  scope_version: number
  control_version?: number
}>

export function readU2Original(owner: BrowserOwner, epoch: string | null, target: string): U2Original | null {
  return storage(store => {
    const raw = store.getItem(u2Key(owner, epoch, target))
    if (raw === null) return null
    const saved: unknown = JSON.parse(raw)
    if (
      !saved ||
      typeof saved !== 'object' ||
      !('command_id' in saved) ||
      !uuid(saved.command_id) ||
      !('scope_version' in saved) ||
      typeof saved.scope_version !== 'number' ||
      !Number.isSafeInteger(saved.scope_version) ||
      saved.scope_version < 1
    )
      throw Error('storageUnavailable')
    const original = { command_id: saved.command_id, scope_version: saved.scope_version }
    const count = Object.keys(saved).length
    // Older saved commands can still be looked up, but lack an exact POST body.
    if (count === 2) return original
    if (
      count === 3 &&
      'control_version' in saved &&
      typeof saved.control_version === 'number' &&
      Number.isSafeInteger(saved.control_version) &&
      saved.control_version > 0
    )
      return { ...original, control_version: saved.control_version }
    throw Error('storageUnavailable')
  })
}

export function rememberU2(
  owner: BrowserOwner,
  epoch: string | null,
  target: string,
  original: U2Original & { readonly control_version: number }
) {
  if (readU2Original(owner, epoch, target)) throw Error('storageUnavailable')
  storage(store => store.setItem(u2Key(owner, epoch, target), JSON.stringify(original)))
}

export function forgetU2(owner: BrowserOwner, epoch: string | null, target: string, command: string) {
  if (readU2Original(owner, epoch, target)?.command_id === command)
    storage(store => store.removeItem(u2Key(owner, epoch, target)))
}
