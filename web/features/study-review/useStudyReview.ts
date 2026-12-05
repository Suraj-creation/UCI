'use client'

import { useCallback, useEffect, useMemo, useState, useSyncExternalStore } from 'react'
import type { AuthStatusState } from '@/hooks/useAuthStatus'
import { RECOVERY_PRINCIPAL_CHANGED, recoveryPrincipalSnapshot } from '@/lib/recovery-principal'
import { activeWorkspaceId } from '@/lib/workspace-scope'
import { reviewEnabled, studyReviewDenied } from './api'
import type { ReviewScope } from './model'

const changeEvent = 'deeptutor:study-reviews-changed'
const noPrincipal = { principal: null, resolution: 'confirmed' } as const

function subscribePrincipal(listener: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, listener)
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, listener)
}

export function isReviewScopeCurrent(scope: ReviewScope) {
  const snapshot = recoveryPrincipalSnapshot()
  return snapshot.resolution === 'confirmed' && snapshot.principal === scope.principal && activeWorkspaceId() === scope.workspace
}

export function useStudyReviewScope(workspace: string, auth?: AuthStatusState): ReviewScope | null {
  const snapshot = useSyncExternalStore(subscribePrincipal, recoveryPrincipalSnapshot, () => noPrincipal)
  const permitted = !auth || (auth.enabled && auth.authenticated && auth.userId && !auth.learningPolicy && snapshot.principal === 'user:' + auth.userId)
  const principal = permitted && snapshot.resolution === 'confirmed' && snapshot.principal?.startsWith('user:') ? snapshot.principal : null
  return useMemo(() => principal ? { principal, workspace } : null, [principal, workspace])
}

export function invalidateStudyReviews(workspace: string) {
  window.dispatchEvent(new CustomEvent(changeEvent, { detail: workspace }))
}

export type StudyReviewRead<T> = { kind: 'loading' | 'unavailable' | 'error' } | { kind: 'ready'; data: T }
const loading = { kind: 'loading' } as const

export function useStudyReviewRead<T>(scope: ReviewScope | null, resource: string | null, read: (signal: AbortSignal) => Promise<T>, pollMs = 0, onRead?: (view: StudyReviewRead<T>) => void) {
  const [attempt, setAttempt] = useState(0)
  const key = scope && resource ? JSON.stringify([scope.principal, scope.workspace, resource, attempt]) : null
  const [received, setReceived] = useState<{ key: string; view: StudyReviewRead<T> } | null>(null)
  const refresh = useCallback(() => setAttempt(value => value + 1), [])

  useEffect(() => {
    if (!scope || !key) return
    let request: AbortController | undefined
    let timer: ReturnType<typeof setTimeout> | undefined

    function load(hide: boolean) {
      clearTimeout(timer)
      request?.abort()
      if (hide) setReceived({ key: key!, view: loading })
      if (document.hidden || !isReviewScopeCurrent(scope!)) return
      const controller = new AbortController()
      request = controller
      const timeout = setTimeout(() => controller.abort(new DOMException('Request timed out', 'TimeoutError')), 10_000)
      const current = () => controller === request && !document.hidden && isReviewScopeCurrent(scope!)
      const receive = (view: StudyReviewRead<T>) => {
        onRead?.(view)
        setReceived({ key: key!, view })
      }
      void read(controller.signal).then(
        data => {
          if (current() && !controller.signal.aborted) receive({ kind: 'ready', data })
        },
        error => {
          if (current()) receive({ kind: studyReviewDenied(error) ? 'unavailable' : 'error' })
        },
      ).finally(() => {
        clearTimeout(timeout)
        if (current() && pollMs) timer = setTimeout(() => load(false), pollMs)
      })
    }

    function onChanged(event: Event) {
      if ((event as CustomEvent<string>).detail === scope!.workspace) load(false)
    }

    const onVisibility = () => load(true)
    load(false)
    window.addEventListener(changeEvent, onChanged)
    window.addEventListener('focus', onVisibility)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      clearTimeout(timer)
      const previous = request
      request = undefined
      previous?.abort()
      window.removeEventListener(changeEvent, onChanged)
      window.removeEventListener('focus', onVisibility)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [key, onRead, pollMs, read, scope])

  return { view: key !== null && received?.key === key ? received.view : loading, refresh }
}

export function useStudyReviewAvailability(workspace: string, auth?: AuthStatusState, active = true) {
  const scope = useStudyReviewScope(workspace, auth)
  const read = useCallback((signal: AbortSignal) => reviewEnabled(workspace, signal), [workspace])
  const { view } = useStudyReviewRead(scope, active ? 'availability' : null, read, 30_000)
  const enabled = view.kind === 'ready' && view.data.enabled
  const canPrepare = view.kind === 'ready' && view.data.canPrepare
  const specialistEnabled = view.kind === 'ready' && view.data.specialistEnabled === true
  const researchEnabled = view.kind === 'ready' && view.data.researchEnabled === true
  return useMemo(() => scope && enabled ? {
    ...scope, canPrepare, ...(specialistEnabled ? { specialistEnabled } : {}), ...(researchEnabled ? { researchEnabled } : {}),
  } : null, [scope, enabled, canPrepare, specialistEnabled, researchEnabled])
}
