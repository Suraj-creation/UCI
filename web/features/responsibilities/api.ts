import type { SchemaCommandEnvelope, SchemaCommandResult } from '@/contracts/generated/api'
import { scopedUrl } from '@/lib/workspace-scope'
import { apiFetch } from '@/shared/api/client'
import {
  parseAvailability,
  parseDetail,
  parseError,
  parseResult,
  parseSnapshot,
  type BrowserOwner,
} from './model'
import type { Pending } from './pending'
export function url(owner: BrowserOwner, path: string) {
  return scopedUrl('/api/responsibilities/v1' + path, owner.workspace)
}
export class ReadFailure extends Error {
  constructor(
    readonly status: number,
    readonly code: string
  ) {
    super(code)
  }
}
export class ReadTransportFailure extends Error {}
function condition(owner: BrowserOwner) {
  if (!owner.reviewedContext) throw new ReadFailure(403, 'scope_denied')
  return { 'X-Responsibility-Context': owner.reviewedContext }
}
export async function get<T>(
  owner: BrowserOwner,
  path: string,
  parse: (v: unknown) => T,
  signal?: AbortSignal
) {
  const target = url(owner, path)
  const headers = path === '/availability' ? undefined : condition(owner)
  let res: Response
  try {
    res = await apiFetch(target, {
      method: 'GET', headers, cache: 'no-store', credentials: 'include', skipAuthRedirect: true, signal,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ReadTransportFailure('responsibility_read_disconnected', { cause: error })
  }
  if (res.status === 401 || res.status === 403) throw new ReadFailure(res.status, 'access_denied')
  let text: string
  try {
    text = await res.text()
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ReadTransportFailure('responsibility_read_disconnected', { cause: error })
  }
  try {
    const body: unknown = JSON.parse(text)
    if (!res.ok) throw new ReadFailure(res.status, parseError(body).code)
    return parse(body)
  } catch (error) {
    // A proxy can return its own HTML/plain-text response when the owner is down.
    if (res.status >= 500 && !(error instanceof ReadFailure))
      throw new ReadTransportFailure('responsibility_read_disconnected', { cause: error })
    throw error
  }
}
const availabilityBusy = new Set([
  'queue_full',
  'queue_expired',
  'control_busy',
  'operation_unfinished',
])
export const isAvailabilityBusy = (reason: string | null) => reason !== null && availabilityBusy.has(reason)
export async function readAvailability(owner: BrowserOwner, signal?: AbortSignal) {
  for (const backoff of [150, 350]) {
    try {
      const value = await get(owner, '/availability', parseAvailability, signal)
      if (value.available || !isAvailabilityBusy(value.reason)) return value
    } catch (error) {
      if (!(
        error instanceof ReadFailure &&
        error.status === 503 &&
        isAvailabilityBusy(error.code)
      ))
        throw error
    }
    await new Promise(resolve => setTimeout(resolve, backoff))
    signal?.throwIfAborted()
  }
  return get(owner, '/availability', parseAvailability, signal)
}
export const readSnapshot = (owner: BrowserOwner, signal?: AbortSignal) =>
  get(owner, '/snapshot', parseSnapshot, signal)
export async function readDetail(
  owner: BrowserOwner,
  id: string,
  signal?: AbortSignal,
  before?: number
) {
  const d = await get(
    owner,
    '/responsibilities/' + encodeURIComponent(id) + (before ? '?history_before=' + before : ''),
    parseDetail,
    signal
  )
  if (d.record.responsibility_id !== id) throw Error('invalid_detail')
  return d
}
export type Disposition =
  | { kind: 'result'; result: SchemaCommandResult }
  | { kind: 'unknown'; denied?: boolean }
  | { kind: 'not_applied'; code: string; denied?: boolean }
type ReceiptIdentity = Pick<Pending, 'operation' | 'command_id' | 'target_id'>
const beforeDispatchBusy = new Set(['queue_full', 'queue_expired', 'control_busy'])
async function disposition(
  owner: BrowserOwner,
  original: ReceiptIdentity,
  env?: SchemaCommandEnvelope,
  signal?: AbortSignal
): Promise<Disposition> {
  let denied = false
  try {
    const path = env ? '/commands' : '/commands/' + original.command_id
    const res = await apiFetch(url(owner, path), {
      method: env ? 'POST' : 'GET',
      credentials: 'include',
      cache: 'no-store',
      skipAuthRedirect: true,
      signal,
      headers: { ...condition(owner), ...(env ? { 'Content-Type': 'application/json' } : {}) },
      body: env ? JSON.stringify(env) : undefined,
    })
    denied = res.status === 401 || res.status === 403
    const body: unknown = await res.json()
    if (
      res.status === 200 ||
      (env && res.status === 409 && body && typeof body === 'object' && 'outcome' in body)
    ) {
      const result = parseResult(body)
      if (
        result.command_id !== original.command_id ||
        result.operation !== original.operation ||
        (original.target_id &&
          result.record &&
          original.target_id !== result.record.responsibility_id) ||
        (env && (res.status === 409) !== (result.outcome === 'rejected'))
      )
        return { kind: 'unknown' }
      return { kind: 'result', result }
    }
    const error = parseError(body)
    if (
      (error.command_id && error.command_id !== original.command_id) ||
      error.outcome !== 'not_applied'
    )
      return { kind: 'unknown', denied }
    const confirmedBusy = res.status === 503 && error.command_id === original.command_id && beforeDispatchBusy.has(error.code)
    if (env && (confirmedBusy || (res.status >= 400 && res.status < 500)))
      return { kind: 'not_applied', code: error.code, denied }
  } catch (error) {
    if (error instanceof ReadFailure && error.status === 403) denied = true
    /* Aborts, malformed replies and transport failures have no durable disposition. */
  }
  return { kind: 'unknown', denied }
}
export function commandDisposition(
  owner: BrowserOwner,
  env: SchemaCommandEnvelope,
  signal?: AbortSignal
) {
  return disposition(
    owner,
    {
      operation: env.command.operation,
      command_id: env.command_id,
      target_id: env.command.operation === 'admit' ? undefined : env.command.responsibility_id,
    },
    env,
    signal
  )
}
export function lookupDisposition(owner: BrowserOwner, original: ReceiptIdentity, signal?: AbortSignal) {
  return disposition(owner, original, undefined, signal)
}
