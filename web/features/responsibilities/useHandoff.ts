'use client'
import { useEffect, useMemo, useRef, useState } from 'react'
import { readPlanningHandoff } from './handoffApi'
import { acceptView, type PlanningHandoff } from './handoffModel'
import type { Summary } from './model'
import type { Qualified } from './useAvailability'

// The browser enforces this floor; the server does not rate-limit the read.
export const HANDOFF_FLOOR_MS = 2000
export type HandoffState = {
  status: 'loading' | 'ready' | 'hidden'
  view: PlanningHandoff | null
  stale: boolean
  parentAhead: boolean
}
const initial: HandoffState = { status: 'loading', view: null, stale: false, parentAhead: false }

export function useHandoff(gate: Qualified, selected: string, known: Summary, expanded: boolean) {
  const key = JSON.stringify([gate.owner, selected])
  const observation = useMemo(() => ({ key, expanded }), [key, expanded])
  const [state, setState] = useState<{ observation: typeof observation; value: HandoffState } | null>(null)
  const knownRef = useRef(known)
  const kick = useRef<(() => void) | null>(null)
  // A fresh availability read hands in a new `gate` object for the same principal;
  // that must not restart the reader, or the read floor would not hold.
  const gateRef = useRef(gate)
  const lastStart = useRef<{ key: string; at: number; interval: number } | null>(null)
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
    let interval = lastStart.current?.key === key ? lastStart.current.interval : HANDOFF_FLOOR_MS
    let shown: PlanningHandoff | null = null
    let reading = false
    const live = () => !abort.signal.aborted && gateRef.current.current()
    const publish = (value: HandoffState) => live() && setState({ observation, value })
    function schedule(delay: number) {
      clearTimeout(timer)
      timer = setTimeout(() => void read(), Math.max(0, delay))
    }
    const due = () => startedAt + interval - Date.now()
    async function read() {
      if (!live() || reading) return
      reading = true
      startedAt = Date.now()
      lastStart.current = { key, at: startedAt, interval }
      try {
        const reply = await readPlanningHandoff(gateRef.current.owner, selected, abort.signal)
        if (!live()) return
        if (reply.kind !== 'view') {
          publish({ status: 'hidden', view: null, stale: false, parentAhead: false })
          return
        }
        const accepted = acceptView(shown, reply.view, knownRef.current)
        if (accepted) {
          shown = accepted.view
          interval = Math.max(HANDOFF_FLOOR_MS, shown.min_read_interval_ms)
          lastStart.current.interval = interval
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
