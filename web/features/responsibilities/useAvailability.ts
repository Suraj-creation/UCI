'use client'
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import type { SchemaAvailability } from '@/contracts/generated/api'
import type { AuthStatusState } from '@/hooks/useAuthStatus'
import { fetchAuthStatus } from '@/lib/auth'
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { RESPONSIBILITY_AVAILABILITY_CHANGED as AVAILABILITY_EVENT } from '@/lib/responsibility-draft'
import { activeWorkspaceId } from '@/lib/workspace-scope'
import { readAvailability } from './api'
import { availableFor, reviewedContext, type BrowserOwner } from './model'
import { watchPendingOwner, clearOtherPrincipals } from './pending'

function subscribePrincipal(fn: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, fn)
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, fn)
}
export function notifyAvailability(owner: BrowserOwner, retry = false) {
  window.dispatchEvent(
    new CustomEvent(AVAILABILITY_EVENT, {
      detail: { principal: owner.principal, workspace: owner.workspace, retry },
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
  status: 'unknown' | 'off' | 'ready'
  qualified?: Qualified
  expired?: boolean
}
export function useAvailability(auth: AuthStatusState, workspace = activeWorkspaceId()) {
  const principal = useSyncExternalStore(subscribePrincipal, recoveryPrincipal, () => null)
  const key = JSON.stringify([principal, workspace])
  const [answer, setAnswer] = useState<Answer | null>(null)
  const [attempt, setAttempt] = useState(0)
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
    const denied = () => setAnswer({ key, status: 'unknown' })
    function broadcastDenial() {
      window.dispatchEvent(
        new CustomEvent(AVAILABILITY_EVENT, { detail: { ...owner, source: abort } })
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
          if (
            !fresh?.enabled ||
            !fresh.authenticated ||
            'user:' + fresh.user_id !== principal ||
            fresh.learning_policy
          ) {
            denied()
            return
          }
        } else if (!statusAvailable || !enabled || !authenticated || !userId || policy) {
          denied()
          return
        }
        const a = await readAvailability(owner, abort.signal)
        if (!current()) return
        if (!availableFor(a, owner)) {
          broadcastDenial()
          setAnswer({
            key,
            status: 'off',
            expired: a.reason === 'inspection_expired' || a.reason === 'evaluation_expired',
          })
          return
        }
        const until = Date.parse((a.read_only ? a.inspection_until : a.evaluation_expires_at)!)
        const remaining = until - Date.now()
        if (remaining <= 0) {
          broadcastDenial()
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
      } catch {
        if (current()) {
          broadcastDenial()
          denied()
        }
      }
    }
    function boundary() {
      if (recoveryPrincipal() === principal) return
      abort.abort()
      clearTimeout(expiry)
      denied()
      setAttempt(n => n + 1)
    }
    function invalidated(event: Event) {
      const hint = (
        event as CustomEvent<BrowserOwner & { retry?: boolean; source?: AbortController }>
      ).detail
      if (hint?.source === abort) return
      if (hint?.workspace !== workspace || hint.principal !== owner.principal) return
      abort.abort()
      clearTimeout(expiry)
      denied()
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
    else void fetchAuthStatus()
  }, [principal, workspace])
  const visible = answer?.key === key && answer.qualified?.current() ? answer.qualified : null
  return {
    qualified: visible,
    retry,
    expired: answer?.key === key && answer.expired,
    status: visible
      ? 'ready'
      : !principal?.startsWith('user:') || policy
        ? 'off'
        : answer?.key === key && answer.status !== 'ready'
          ? answer.status
          : 'loading',
  }
}
