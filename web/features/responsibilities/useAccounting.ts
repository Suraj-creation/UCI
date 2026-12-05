'use client'
import { useEffect, useMemo, useRef, useState } from 'react'
import { readResponsibilityAccounting } from './accountingApi'
import { acceptAccountingView, type AccountingView } from './combinedAccountingModel'
import type { Summary } from './model'
import type { Qualified } from './useAvailability'

// The browser enforces this floor; the server does not rate-limit the read, and the accounting
// view carries no interval of its own.
export const ACCOUNTING_FLOOR_MS = 2000
export type AccountingState = {
  status: 'loading' | 'ready' | 'hidden'
  view: AccountingView | null
  stale: boolean
  parentAhead: boolean
}
const initial: AccountingState = { status: 'loading', view: null, stale: false, parentAhead: false }

export function useAccounting(gate: Qualified, selected: string, known: Summary, expanded: boolean) {
  const key = JSON.stringify([gate.owner, selected])
  const observation = useMemo(() => ({ key, expanded }), [key, expanded])
  const [state, setState] = useState<{ observation: typeof observation; value: AccountingState } | null>(null)
  const knownRef = useRef(known)
  const kick = useRef<(() => void) | null>(null)
  // A fresh availability read hands in a new `gate` object for the same principal;
  // that must not restart the reader, or the read floor would not hold.
  const gateRef = useRef(gate)
  const lastStart = useRef<{ key: string; at: number } | null>(null)
  useEffect(() => {
    gateRef.current = gate
  }, [gate])
  useEffect(() => {
    knownRef.current = known
    kick.current?.()
  }, [known])
  useEffect(() => {
    const abort = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined
    let startedAt = lastStart.current?.key === key ? lastStart.current.at : -Infinity
    let shown: AccountingView | null = null
    let reading = false
    const live = () => !abort.signal.aborted && gateRef.current.current()
    const publish = (value: AccountingState) => live() && setState({ observation, value })
    function schedule(delay: number) {
      clearTimeout(timer)
      timer = setTimeout(() => void read(), Math.max(0, delay))
    }
    const due = () => startedAt + ACCOUNTING_FLOOR_MS - Date.now()
    async function read() {
      if (!live() || reading) return
      reading = true
      startedAt = Date.now()
      lastStart.current = { key, at: startedAt }
      try {
        const reply = await readResponsibilityAccounting(
          gateRef.current.owner,
          selected,
          abort.signal
        )
        if (!live()) return
        if (reply.kind !== 'view') {
          publish({ status: 'hidden', view: null, stale: false, parentAhead: false })
          return
        }
        const accepted = acceptAccountingView(shown, reply.view, knownRef.current)
        if (accepted) {
          shown = accepted.view
          publish({
            status: 'ready',
            view: expanded ? shown : null,
            stale: false,
            parentAhead: accepted.parentAhead,
          })
        }
      } catch (e) {
        if (!live()) return
        if (e instanceof TypeError && e.message === 'invalid_responsibility_protocol') {
          publish({ status: 'hidden', view: null, stale: false, parentAhead: false })
          return
        }
        if (shown) publish({ status: 'ready', view: expanded ? shown : null, stale: true, parentAhead: false })
      } finally {
        reading = false
      }
      if (live() && (expanded || !shown)) schedule(due())
    }
    kick.current = () => {
      // The feed advanced the parent: read at the earliest moment the floor allows.
      if (live() && !reading && shown) schedule(due())
    }
    if (due() > 0) schedule(due())
    else void read()
    return () => {
      abort.abort()
      clearTimeout(timer)
      kick.current = null
    }
    // `key` covers the principal and the selection; `gate` is read through its ref.
  }, [selected, key, expanded, observation])
  return state?.observation === observation ? state.value : initial
}
