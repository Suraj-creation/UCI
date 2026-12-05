'use client'
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import type { SchemaAvailability } from '@/contracts/generated/api'
import type { AuthStatusState } from '@/hooks/useAuthStatus'
import { fetchAuthStatus } from '@/lib/auth'
import { recoveryPrincipal, recoveryPrincipalSnapshot, RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { RESPONSIBILITY_AVAILABILITY_CHANGED as AVAILABILITY_EVENT } from '@/lib/responsibility-draft'
import { activeWorkspaceId } from '@/lib/workspace-scope'
import { isAvailabilityBusy, ReadFailure, readAvailability } from './api'
import { availableFor, reviewedContext, type BrowserOwner } from './model'
import { watchPendingOwner, clearOtherPrincipals } from './pending'

function subscribePrincipal(fn: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, fn)
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, fn)
}
const serverPrincipal = { principal: null, resolution: 'confirmed' } as const
export function notifyAvailability(owner: BrowserOwner, retry = false, confirmedDenial = true) {
  window.dispatchEvent(
    new CustomEvent(AVAILABILITY_EVENT, {
      detail: { principal: owner.principal, workspace: owner.workspace, retry, confirmedDenial: !retry && confirmedDenial },
    })
  )
}
export interface Qualified {
  owner: BrowserOwner
  availability: SchemaAvailability
  current: () => boolean
}
type Answer = {
  key: string
  status: 'unknown' | 'denied' | 'off' | 'ready'
  qualified?: Qualified
  expired?: boolean
  workspaceUnavailable?: boolean
  evaluationRuntimeRequired?: boolean
}
export function useAvailability(auth: AuthStatusState, workspace = activeWorkspaceId()) {
  const identity = useSyncExternalStore(subscribePrincipal, recoveryPrincipalSnapshot, () => serverPrincipal)
  const principal = identity.resolution === 'confirmed' ? identity.principal : null
  const [answer, setAnswer] = useState<Answer | null>(null)
  const [attempt, setAttempt] = useState(0)
  const key = JSON.stringify([principal, workspace, attempt])
  const { userId, enabled, authenticated, statusAvailable, learningPolicy } = auth
  const policy = !!learningPolicy
  useEffect(() => {
    const abort = new AbortController()
    let expiry: ReturnType<typeof setTimeout> | undefined
    const owner = { principal: principal ?? '', workspace }
    const current = () =>
      !abort.signal.aborted &&
      recoveryPrincipal() === principal &&
      activeWorkspaceId() === workspace
    const unverified = () => setAnswer({ key, status: 'unknown' })
    function broadcastDenial(confirmedDenial = true) {
      window.dispatchEvent(
        new CustomEvent(AVAILABILITY_EVENT, { detail: { ...owner, source: abort, confirmedDenial } })
      )
    }
    async function load() {
      if (!principal?.startsWith('user:')) return
      try {
        if (!current()) return
        try {
          watchPendingOwner(principal)
          clearOtherPrincipals(principal)
        } catch {
          /* A qualified reading session can still report storage failure and refuse submissions. */
        }
        if (attempt > 0 || !statusAvailable || !userId || principal !== 'user:' + userId) {
          const fresh = await fetchAuthStatus()
          if (!current()) return
          if (!fresh) {
            unverified()
            return
          }
          if (
            !fresh.enabled ||
            !fresh.authenticated ||
            'user:' + fresh.user_id !== principal ||
            fresh.learning_policy
          ) {
            broadcastDenial()
            setAnswer({ key, status: 'denied' })
            return
          }
        } else if (!statusAvailable || !enabled || !authenticated || !userId || policy) {
          broadcastDenial()
          setAnswer({ key, status: 'denied' })
          return
        }
        const a = await readAvailability(owner, abort.signal)
        if (!current()) return
        if (!availableFor(a, owner)) {
          if (isAvailabilityBusy(a.reason) || a.reason === 'owner_busy' || a.reason === 'native_source_unavailable' || a.available) {
            unverified()
            return
          }
          const refused = a.reason === 'access_denied' || a.reason === 'scope_denied' || a.reason === 'authentication_required'
          broadcastDenial(refused)
          setAnswer({
            key,
            status: refused ? 'denied' : 'off',
            expired: a.reason === 'inspection_expired' || a.reason === 'evaluation_expired',
            workspaceUnavailable: a.reason === 'workspace_unavailable',
            evaluationRuntimeRequired: a.reason === 'occurrence_clock_unavailable',
          })
          return
        }
        const until = Date.parse((a.read_only ? a.inspection_until : a.evaluation_expires_at)!)
        const remaining = until - Date.now()
        if (remaining <= 0) {
          broadcastDenial(false)
          setAnswer({ key, status: 'off', expired: true })
          return
        }
        const verifiedOwner = { ...owner, reviewedContext: reviewedContext(a, owner) }
        setAnswer({
          key,
          status: 'ready',
          qualified: { owner: verifiedOwner, availability: a, current },
        })
        expiry = setTimeout(() => notifyAvailability(owner, true), Math.min(remaining, 2147483647))
      } catch (error) {
        if (current()) {
          if (error instanceof ReadFailure && (error.status === 401 || error.status === 403)) {
            broadcastDenial()
            setAnswer({ key, status: 'denied' })
          } else unverified()
        }
      }
    }
    function boundary() {
      if (recoveryPrincipal() === principal) return
      abort.abort()
      clearTimeout(expiry)
      unverified()
      setAttempt(n => n + 1)
    }
    function invalidated(event: Event) {
      const hint = (
        event as CustomEvent<BrowserOwner & { retry?: boolean; confirmedDenial?: boolean; source?: AbortController }>
      ).detail
      if (hint?.source === abort) return
      if (hint?.workspace !== workspace || hint.principal !== owner.principal) return
      abort.abort()
      clearTimeout(expiry)
      if (hint.confirmedDenial) setAnswer({ key, status: 'denied' })
      else unverified()
      if (hint.retry) setAttempt(n => n + 1)
    }
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    window.addEventListener(AVAILABILITY_EVENT, invalidated)
    void load()
    return () => {
      abort.abort()
      clearTimeout(expiry)
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
      window.removeEventListener(AVAILABILITY_EVENT, invalidated)
    }
  }, [principal, workspace, key, userId, enabled, authenticated, statusAvailable, policy, attempt])
  const retry = useCallback(() => {
    if (principal?.startsWith('user:')) notifyAvailability({ principal, workspace }, true)
    else void fetchAuthStatus({ force: true })
  }, [principal, workspace])
  const visible = answer?.key === key && answer.qualified?.current() ? answer.qualified : null
  return {
    qualified: visible,
    retry,
    expired: answer?.key === key && answer.expired,
    workspaceUnavailable: answer?.key === key && answer.workspaceUnavailable,
    evaluationRuntimeRequired: answer?.key === key && answer.evaluationRuntimeRequired,
    status: visible
      ? 'ready'
      : identity.resolution === 'unavailable' || (!statusAvailable && !auth.loading && !principal)
        ? 'unknown'
      : !principal?.startsWith('user:') || policy
        ? 'off'
        : answer?.key === key && answer.status !== 'ready'
          ? answer.status
          : 'loading',
  }
}
