'use client'

import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react'
import { RECOVERY_PRINCIPAL_CHANGED, recoveryPrincipalSnapshot } from '@/lib/recovery-principal'
import { activeWorkspaceId, scopedUrl } from '@/lib/workspace-scope'
import { apiFetch } from '@/shared/api/client'
import { offerDestination, readOfferView, type LearningOffersView, type OfferAction, type OfferPreferences } from './model'

type Read = { kind: 'loading' | 'unavailable' | 'error' } | { kind: 'ready'; data: LearningOffersView }
type Feedback = { key: string; tone: 'status' | 'warning' }
type OfferScope = { key: string }
const loading: Read = { kind: 'loading' }
const unavailable: Read = { kind: 'unavailable' }
const emptyPrincipal = { principal: null, resolution: 'confirmed' } as const
const path = '/api/learning-offers'
const changed = 'deeptutor:learning-offers-changed'
const pollDelay = 8_000
const previewReadDeadline = 8_000
const inboxReadDeadline = 20_000
const unauthorized = (status: number) => [401, 403, 404].includes(status)

function subscribePrincipal(listener: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, listener)
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, listener)
}

export function useLearningOffers(workspace: string, principal: string | null | undefined, summary = false) {
  const identity = useSyncExternalStore(subscribePrincipal, recoveryPrincipalSnapshot, () => emptyPrincipal)
  const scope = useMemo<OfferScope | null>(() => {
    if (!principal?.startsWith('user:') || identity.resolution !== 'confirmed' || identity.principal !== principal) return null
    return { key: JSON.stringify([principal, workspace]) }
  }, [identity, principal, workspace])
  const [stored, setStored] = useState<{ scope: OfferScope; view: Read } | null>(null)
  const [busy, setBusy] = useState<OfferScope | null>(null)
  const [message, setMessage] = useState<{ scope: OfferScope; feedback: Feedback } | null>(null)
  const mutation = useRef<AbortController | null>(null)
  const read = useRef<{ load: () => Promise<void>; replace: (data: LearningOffersView) => void } | null>(null)
  const observer = useRef(Symbol())
  const current = useCallback(() => !!scope && recoveryPrincipalSnapshot() === identity &&
    activeWorkspaceId() === workspace, [identity, scope, workspace])

  useEffect(() => {
    if (!scope) return
    const requestScope = scope
    const observerId = observer.current
    let retired = false
    let pending: AbortController | null = null
    let timer: ReturnType<typeof setTimeout> | undefined
    const cancel = () => {
      clearTimeout(timer)
      pending?.abort()
      pending = null
    }
    async function load() {
      cancel()
      if (retired || document.hidden || !current()) return
      const request = new AbortController()
      pending = request
      let poll = true
      // The full Inbox also rechecks the native sources behind its retained history.
      const deadline = setTimeout(() => request.abort(), summary ? previewReadDeadline : inboxReadDeadline)
      const live = () => !retired && pending === request && !document.hidden && current()
      try {
        const response = await apiFetch(scopedUrl(summary ? path + '?summary=true' : path, workspace), {
          cache: 'no-store', skipAuthRedirect: true, signal: request.signal,
        })
        if (unauthorized(response.status)) {
          poll = false
          if (live()) setStored({ scope: requestScope, view: unavailable })
          return
        }
        if (!response.ok) throw new Error('Study suggestions read failed')
        const data = readOfferView(await response.json())
        if (live() && !request.signal.aborted) setStored({ scope: requestScope, view: { kind: 'ready', data } })
      } catch {
        if (live()) setStored({ scope: requestScope, view: { kind: 'error' } })
      } finally {
        clearTimeout(deadline)
        if (live() && poll) timer = setTimeout(() => void load(), pollDelay)
        if (pending === request) pending = null
      }
    }
    const listeners = {
      load,
      replace(data: LearningOffersView) {
        cancel()
        if (retired || !current()) return
        setStored({ scope: requestScope, view: { kind: 'ready', data } })
        timer = setTimeout(() => void load(), pollDelay)
      },
    }
    read.current = listeners
    const onFocus = () => {
      if (!pending) void load()
    }
    const onVisibility = () => {
      if (document.hidden) cancel()
      else onFocus()
    }
    const onChanged = (event: Event) => {
      const detail = (event as CustomEvent<{ scope: string; observer: symbol }>).detail
      if (detail?.scope === requestScope.key && detail.observer !== observerId) void load()
    }
    void load()
    window.addEventListener('focus', onFocus)
    window.addEventListener('online', onFocus)
    window.addEventListener(changed, onChanged)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      retired = true
      cancel()
      mutation.current?.abort()
      mutation.current = null
      if (read.current === listeners) read.current = null
      window.removeEventListener('focus', onFocus)
      window.removeEventListener('online', onFocus)
      window.removeEventListener(changed, onChanged)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [current, scope, summary, workspace])

  async function apply(operation: { preferences: OfferPreferences } | { id: string; version: number; action: OfferAction }) {
    if (!scope || !current() || mutation.current) return false
    const request = new AbortController()
    mutation.current = request
    const isPreference = 'preferences' in operation
    setBusy(scope)
    setMessage(null)
    const live = () => mutation.current === request && current()
    const feedback = (key: string, tone: Feedback['tone'] = 'status') => {
      if (live()) setMessage({ scope, feedback: { key, tone } })
    }
    const announce = () => window.dispatchEvent(new CustomEvent(changed, { detail: { scope: scope.key, observer: observer.current } }))
    const endpoint = isPreference ? '/preferences' : '/' + encodeURIComponent(operation.id) + '/action'
    const requestBody = JSON.stringify(isPreference
      ? operation.preferences
      : { action: operation.action, version: operation.version })
    async function send() {
      const signal = AbortSignal.any([request.signal, AbortSignal.timeout(8_000)])
      const response = await apiFetch(scopedUrl(path + endpoint, workspace), {
        method: isPreference ? 'PUT' : 'POST', cache: 'no-store', skipAuthRedirect: true, signal,
        headers: { 'Content-Type': 'application/json' }, body: requestBody,
      })
      return { response, body: response.ok ? await response.json() as unknown : null }
    }
    try {
      let attempt
      try { attempt = await send() }
      catch (error) {
        // The owner can replay the exact saved open after an interrupted response.
        if (isPreference || operation.action !== 'open' || !live() || request.signal.aborted) throw error
        attempt = await send()
      }
      const { response, body } = attempt
      if (!live() || request.signal.aborted) return false
      if (response.status === 409) {
        await read.current?.load()
        feedback('conflict', 'warning')
        if (live()) announce()
        return false
      }
      if (unauthorized(response.status)) {
        setStored({ scope, view: unavailable })
        await read.current?.load()
        if (live()) announce()
        return false
      }
      if (!response.ok) throw new Error('Study suggestions action failed')
      if (isPreference) {
        const data = readOfferView(body)
        read.current?.replace(data)
        feedback('saved')
        announce()
        return true
      }
      if (operation.action === 'open') {
        const href = offerDestination((body as { href?: unknown } | null)?.href, workspace)
        if (!href) throw new Error('Study suggestion destination is unavailable')
        feedback('opened')
        void read.current?.load()
        announce()
        return href
      }
      await read.current?.load()
      if (!live()) return false
      feedback(operation.action)
      announce()
      return true
    } catch {
      feedback('actionError', 'warning')
      if (live()) void read.current?.load()
      return false
    } finally {
      if (mutation.current === request) {
        mutation.current = null
        setBusy(null)
      }
    }
  }

  return {
    view: scope ? (stored?.scope === scope ? stored.view : loading) : unavailable,
    busy: scope !== null && busy === scope,
    feedback: message?.scope === scope ? message.feedback : null,
    refresh: () => void read.current?.load(),
    save: (preferences: OfferPreferences) => apply({ preferences }),
    act: (id: string, version: number, action: OfferAction) => apply({ id, version, action }),
  }
}

export type LearningOfferController = ReturnType<typeof useLearningOffers>
