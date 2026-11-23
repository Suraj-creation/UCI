import { apiFetch } from '@/shared/api/client'
import { get, ReadFailure, url } from './api'
import { parseError, type BrowserOwner } from './model'
import {
  parseEffectDetail,
  parseEffectResult,
  parseEffectsView,
  type EffectEnvelope,
  type EffectResult,
} from './effectsModel'
import type { PendingEffect } from './effectsPending'
import type { Qualified } from './useAvailability'
export const EFFECT_READ_INTERVAL_MS = 2000
const path = (id: string) => '/responsibilities/' + encodeURIComponent(id)
// Positive preapplication refusals, not the whole native error vocabulary. Inherently
// uncertain storage/unfinished/original-unresolved reasons can never prove no apply.
const preApplicationRefusals = new Set(
  `
  authentication_required access_denied scope_denied not_found
  effects_unsupported command_conflict request_conflict invalid_request
  disabled owner_busy control_busy queue_full queue_expired read_only
  capacity_exhausted evaluation_expired inspection_expired
  profile_out_of_window profile_binding_mismatch transaction_deadline
  receiver_unavailable receiver_capacity receiver_anchor_mismatch
  approval_capacity lookup_busy
`
    .trim()
    .split(/\s+/)
)
export type EffectSelection = { actionId?: string | null; approvalId?: string | null }
export async function readEffects(owner: BrowserOwner, id: string, signal?: AbortSignal) {
  try {
    const view = await get(owner, path(id) + '/effects', parseEffectsView, signal)
    if (view.responsibility_id !== id) throw new TypeError('invalid_responsibility_protocol')
    return { kind: 'view' as const, view }
  } catch (error) {
    if (error instanceof ReadFailure) {
      if (error.status === 404 && error.code === 'effects_unsupported')
        return { kind: 'unsupported' as const }
      if (
        error.status === 401 ||
        error.status === 403 ||
        (error.status === 404 && error.code === 'not_found')
      )
        return { kind: 'denied' as const }
    }
    throw error
  }
}
export async function readEffectDetail(
  { owner, availability }: Qualified,
  id: string,
  intent: string,
  signal?: AbortSignal,
  selection: EffectSelection = {}
) {
  const query = new URLSearchParams({
    include_decision: 'true',
    include_cost: 'true',
    include_review_expiry: 'true',
  })
  if (selection.actionId) query.set('action_id', selection.actionId)
  if (selection.approvalId) query.set('approval_id', selection.approvalId)
  const detail = await get(
    owner,
    path(id) +
      '/effects/' +
      encodeURIComponent(intent) +
      '?' + query.toString(),
    parseEffectDetail,
    signal
  )
  if (
    detail.responsibility_id !== id ||
    detail.intent.intent_id !== intent ||
    (selection.actionId && (detail.action?.action_id ?? detail.approval?.action_id) !== selection.actionId) ||
    (selection.approvalId && detail.approval?.approval_id !== selection.approvalId) ||
    (!selection.actionId && !selection.approvalId && detail.historical)
  )
    throw new TypeError('invalid_responsibility_protocol')
  if (detail.decision_availability === 'review_expired') {
    const payload = detail.action?.payload
    if (!payload || !owner.reviewedContext || owner.principal !== 'user:' + payload.account_id ||
        payload.workspace_id !== owner.workspace || payload.store_epoch !== availability.store_epoch)
      throw new TypeError('invalid_responsibility_protocol')
  }
  return detail
}
export type EffectDisposition =
  | { kind: 'result'; result: EffectResult }
  | { kind: 'unknown'; denied?: boolean }
  | { kind: 'not_applied'; code: string; denied?: boolean }
export async function effectDisposition(
  owner: BrowserOwner,
  pending: PendingEffect,
  currentOwner: () => boolean,
  env?: EffectEnvelope,
  signal?: AbortSignal
): Promise<EffectDisposition> {
  let denied = false
  try {
    if (!owner.reviewedContext) return { kind: 'unknown', denied: true }
    if (
      !currentOwner() ||
      signal?.aborted ||
      (env &&
        (env.command_id !== pending.command_id || env.command.operation !== pending.operation))
    )
      return { kind: 'unknown' }
    const res = await apiFetch(
      url(
        owner,
        path(pending.target_id) +
          '/effect-commands' +
          (env ? '' : '/' + encodeURIComponent(pending.command_id))
      ),
      {
        method: env ? 'POST' : 'GET',
        credentials: 'include',
        cache: 'no-store',
        skipAuthRedirect: true,
        signal,
        headers: {
          'X-Responsibility-Context': owner.reviewedContext,
          ...(env ? { 'Content-Type': 'application/json' } : {}),
        },
        body: env ? JSON.stringify(env) : undefined,
      }
    )
    denied = res.status === 401 || res.status === 403
    const body: unknown = await res.json()
    if (!currentOwner() || signal?.aborted) return { kind: 'unknown', denied }
    if (
      res.status === 200 ||
      (env && res.status === 409 && !!body && typeof body === 'object' && 'outcome' in body)
    ) {
      const result = parseEffectResult(body)
      if (
        result.command_id !== pending.command_id ||
        result.operation !== pending.operation ||
        (env && (res.status === 409) !== (result.outcome === 'rejected'))
      )
        return { kind: 'unknown' }
      return { kind: 'result', result }
    }
    const error = parseError(body)
    if (env && error.outcome === 'not_applied') {
      const correlated =
        res.status >= 400 &&
        res.status < 600 &&
        preApplicationRefusals.has(error.code) &&
        error.command_id === pending.command_id
      // Native bounded-body/typed-envelope validation rejects before the owner is
      // called and before request.state receives a validated command ID. No other
      // missing-ID status/reason establishes a disposition.
      const rejectedBeforeDispatch =
        res.status === 422 && error.command_id === null &&
        (error.code === 'invalid_request' || error.code === 'outbound_attachment_unsupported')
      if (correlated || rejectedBeforeDispatch)
        return { kind: 'not_applied', code: error.code, denied }
    }
  } catch {
    /* A lost/malformed/aborted reply never proves that the command did not apply. */
  }
  return { kind: 'unknown', denied }
}
