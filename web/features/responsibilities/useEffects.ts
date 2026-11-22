'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import { ReadFailure } from './api'
import { EFFECT_READ_INTERVAL_MS, effectDisposition, readEffectDetail, readEffects } from './effectsApi'
import {
  acceptEffectView,
  parentMatches,
  reviewCurrent,
  workCostRefusalKeys,
  type EffectCommand,
  type EffectDetail,
  type EffectsView,
} from './effectsModel'
import {
  forgetEffect,
  listPendingEffects,
  rememberEffect,
  watchEffectsOwner,
  type PendingEffect,
} from './effectsPending'
import { newId } from './pending'
import type { Summary } from './model'
import { notifyAvailability, type Qualified } from './useAvailability'
type EffectIdentity = { intent: string; action: string; approval: string }
const refusalNotices = {
  unsupported_target: 'targetRefused',
  outbound_content_refused: 'outboundContentRefused',
  outbound_attachment_unsupported: 'outboundAttachmentUnsupported',
  occurrence_notice_requires_original: 'noticeRequiresOriginal',
} as const
type RefusalNotice = typeof refusalNotices[keyof typeof refusalNotices]
type CostNotice = typeof workCostRefusalKeys[keyof typeof workCostRefusalKeys]
type Notice = 'applied' | 'rejected' | RefusalNotice | CostNotice | 'unknown' | 'storageFailed'
export function isDraftRefusal(notice: Notice | null): notice is RefusalNotice {
  return notice !== null && Object.values(refusalNotices).some(value => value === notice)
}
export type ExactEffectReview = EffectIdentity & { revision: number }
export type ExactEffectAttempt = EffectIdentity & { attempt: string }
export type EffectFocus = ExactEffectReview | ExactEffectAttempt
type State = {
  status: 'loading' | 'ready' | 'hidden'
  view: EffectsView | null
  detail: EffectDetail | null
  stale: boolean
  parentAhead: boolean
}
const initial: State = {
  status: 'loading',
  view: null,
  detail: null,
  stale: false,
  parentAhead: false,
}
export function useEffects(gate: Qualified, record: Summary, readCurrent: boolean, review?: EffectFocus, initialIntent?: string) {
  const key = JSON.stringify([gate.owner, record.responsibility_id, review ?? null, initialIntent ?? null])
  const [state, setState] = useState<{ key: string; value: State } | null>(null)
  const [selection, setSelection] = useState<{
    key: string
    id: string
    actionId: string | null
    approvalId: string | null
  } | null>(null)
  const [pending, setPending] = useState<PendingEffect[]>([])
  const [storageFailed, setStorageFailed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState<{ key: string; notice: Notice | null } | null>(null)
  const notice = feedback?.key === key ? feedback.notice : null
  const setNotice = (notice: Notice | null) => setFeedback({ key, notice })
  const gateRef = useRef(gate),
    known = useRef(record),
    currentRead = useRef(readCurrent),
    shown = useRef(initial)
  const activeKey = useRef(key)
  const lock = useRef(false),
    refresh = useRef<(() => void) | null>(null)
  const lastStart = useRef<{ key: string; at: number } | null>(null)
  const selected = review?.intent ?? (selection?.key === key ? selection.id : initialIntent)
  const selectedAction = review?.action ?? (selection?.key === key ? selection.actionId : null)
  const selectedApproval = review?.approval ?? (selection?.key === key ? selection.approvalId : null)
  const pinned = !!review
  useEffect(() => {
    gateRef.current = gate
    known.current = record
    currentRead.current = readCurrent
    activeKey.current = key
  }, [gate, record, readCurrent, key])
  const loadPending = useCallback(() => {
    try {
      watchEffectsOwner(gateRef.current.owner.principal)
      setPending(listPendingEffects(gateRef.current.owner))
      setStorageFailed(false)
      return true
    } catch {
      setStorageFailed(true)
      return false
    }
  }, [])
  useEffect(() => {
    let cancelled = false
    void Promise.resolve().then(() => {
      if (!cancelled) loadPending()
    })
    return () => {
      cancelled = true
    }
  }, [key, loadPending])
  useEffect(() => {
    const abort = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined,
      reading = false,
      stopped = false
    let startedAt = lastStart.current?.key === key ? lastStart.current.at : -Infinity
    let view: EffectsView | null = null,
      detail: EffectDetail | null = null
    shown.current = initial
    const live = () => !abort.signal.aborted && gateRef.current.current()
    const publish = (value: State) => {
      if (live()) {
        shown.current = value
        setState({ key, value })
      }
    }
    const schedule = () => {
      clearTimeout(timer)
      if (live() && !stopped)
        timer = setTimeout(() => void read(), Math.max(0, startedAt + EFFECT_READ_INTERVAL_MS - Date.now()))
    }
    async function read() {
      if (!live() || reading || stopped) return
      reading = true
      startedAt = Date.now()
      lastStart.current = { key, at: startedAt }
      try {
        const reply = await readEffects(
          gateRef.current.owner,
          record.responsibility_id,
          abort.signal
        )
        if (!live()) return
        if (reply.kind !== 'view') {
          stopped = true
          publish({ ...initial, status: 'hidden' })
          if (reply.kind === 'denied') notifyAvailability(gateRef.current.owner)
          return
        }
        const accepted = acceptEffectView(view, reply.view, known.current)
        if (!accepted) {
          publish({ ...shown.current, stale: true })
          return
        }
        view = accepted.view
        const id = selected && view.intents.some(i => i.intent_id === selected)
          ? selected
          : pinned || initialIntent ? null : view.intents[0]?.intent_id
        if (id) {
          const candidate = await readEffectDetail(
            gateRef.current.owner,
            record.responsibility_id,
            id,
            abort.signal,
            { actionId: selectedAction, approvalId: selectedApproval }
          )
          if (!live()) return
          const approved = acceptEffectView(
            detail?.intent.intent_id === id ? detail : null,
            candidate,
            known.current
          )
          if (!approved || candidate.revision < view.revision) {
            publish({ ...shown.current, stale: true })
            return
          }
          detail = approved.view
        } else detail = null
        publish({
          status: 'ready',
          view,
          detail,
          stale: false,
          parentAhead:
            accepted.parentAhead || (!!detail && !parentMatches(detail.parent, known.current)),
        })
      } catch (error) {
        if (!live()) return
        if (pinned && error instanceof ReadFailure && error.status === 404) {
          stopped = true
          publish({ ...initial, status: 'hidden' })
          return
        }
        const denied =
          error instanceof ReadFailure &&
          (error.status === 401 || error.status === 403 || error.status === 404)
        if (
          denied ||
          (error instanceof TypeError && error.message === 'invalid_responsibility_protocol')
        ) {
          stopped = true
          publish({ ...initial, status: 'hidden' })
          if (denied) notifyAvailability(gateRef.current.owner)
        } else publish({ ...shown.current, stale: true })
      } finally {
        reading = false
        schedule()
      }
    }
    refresh.current = () => {
      if (!reading) schedule()
    }
    schedule()
    return () => {
      abort.abort()
      clearTimeout(timer)
      refresh.current = null
    }
  }, [key, pinned, initialIntent, selected, selectedAction, selectedApproval, record.responsibility_id])
  useEffect(() => {
    refresh.current?.()
  }, [record])
  const value = state?.key === key ? state.value : initial
  const pinnedAttempt = review && 'attempt' in review ? review.attempt : null
  const matchesPinned = !review || (
    value.detail?.intent.intent_id === review.intent &&
    (value.detail.action?.action_id ?? value.detail.approval?.action_id) === review.action &&
    value.detail.approval?.approval_id === review.approval &&
    ('attempt' in review
      ? value.detail.attempt?.attempt_id === review.attempt
      : value.detail.approval.review_revision === review.revision)
  )
  const exact = !review || (matchesPinned && !!value.detail && !value.detail.historical &&
    (!!pinnedAttempt || reviewCurrent(value.detail, gate.owner, record, Date.now())))
  const attempt = value.detail?.attempt
  const unresolvedAttempt = !!attempt && (attempt.outcome === 'unknown' || attempt.outcome === 'conflicted' ||
    attempt.usage_state !== 'final' || attempt.stop_state !== 'stopped')
  const unresolved = pending.filter(p => p.target_id === record.responsibility_id)
  const writable =
    !busy &&
    !storageFailed &&
    unresolved.length === 0 &&
    readCurrent &&
    !gate.availability.read_only &&
    value.status === 'ready' &&
    !value.stale &&
    !value.parentAhead &&
    !value.detail?.historical &&
    exact &&
    (!pinnedAttempt || unresolvedAttempt) &&
    !!value.view &&
    !value.view.read_only &&
    parentMatches(value.view.parent, record)
  async function settle(entry: PendingEffect, command?: EffectCommand) {
    const owner = gateRef.current.owner
    const { principal, workspace, reviewedContext } = owner
    const currentOwner = () =>
      gateRef.current.current() &&
      activeKey.current === key &&
      gateRef.current.owner.principal === principal &&
      gateRef.current.owner.workspace === workspace &&
      gateRef.current.owner.reviewedContext === reviewedContext
    const reply = await effectDisposition(
      owner,
      entry,
      currentOwner,
      command ? { protocol_version: '1.0', command_id: entry.command_id, command } : undefined
    )
    if (!currentOwner()) return false
    if (reply.kind !== 'unknown') {
      try {
        forgetEffect(owner, entry.command_id)
        loadPending()
      } catch {
        setStorageFailed(true)
        setNotice('storageFailed')
        return false
      }
      const result = reply.kind === 'result' ? reply.result : null

      const reason = result?.reason ?? (reply.kind === 'not_applied' ? reply.code : null)
      const refusal = reason && Object.hasOwn(refusalNotices, reason)
        ? refusalNotices[reason as keyof typeof refusalNotices] : null
      const costRefusal = reason && result?.operation === 'approve' &&
        Object.hasOwn(workCostRefusalKeys, reason)
        ? workCostRefusalKeys[reason as keyof typeof workCostRefusalKeys] : null
      setNotice(result?.outcome === 'applied' ? 'applied' : refusal || costRefusal || 'rejected')
      if (reply.kind === 'result' && reply.result.intent_id)
        setSelection({ key, id: reply.result.intent_id, actionId: null, approvalId: null })
      shown.current = { ...shown.current, stale: true }
      setState({ key, value: shown.current })
      refresh.current?.()
    } else {
      setNotice('unknown')
      if (reply.denied) notifyAvailability(owner)
    }
    return reply.kind === 'result' && reply.result.outcome === 'applied'
  }
  async function submit(command: EffectCommand) {
    if (review) {
      if ('attempt' in review) {
        if (command.operation !== 'lookup' || command.intent_id !== review.intent || command.action_id !== review.action ||
          shown.current.detail?.attempt?.attempt_id !== review.attempt) return false
      } else if (command.operation !== 'approve' && command.operation !== 'reject') return false
    }
    if (
      lock.current ||
      !writable ||
      !gateRef.current.current() ||
      !currentRead.current ||
      !shown.current.view ||
      shown.current.detail?.historical ||
      !parentMatches(shown.current.view.parent, known.current) ||
      command.expected_record_version !== known.current.record_version ||
      command.expected_scope_version !== known.current.scope_version ||
      command.expected_control_version !== known.current.control_version
    )
      return false
    lock.current = true
    setBusy(true)
    setNotice(null)
    try {
      const envelope = { protocol_version: '1.0' as const, command_id: newId(), command }
      const entry = rememberEffect(gateRef.current.owner, record.responsibility_id, envelope)
      loadPending()
      return await settle(entry, command)
    } catch {
      setStorageFailed(true)
      setNotice('storageFailed')
      return false
    } finally {
      lock.current = false
      setBusy(false)
    }
  }
  async function recover(entry?: PendingEffect) {
    if (lock.current || !gateRef.current.current()) return
    lock.current = true
    setBusy(true)
    try {
      if (!loadPending()) return
      if (entry) await settle(entry)
    } finally {
      lock.current = false
      setBusy(false)
    }
  }
  return {
    ...value,
    exact,
    matchesPinned,
    pending: unresolved,
    storageFailed,
    busy,
    notice,
    clearDraftRefusal: () => setFeedback(current =>
      current?.key === key && isDraftRefusal(current.notice) ? null : current
    ),
    writable,
    submit,
    recover,
    retry: () => refresh.current?.(),
    selectIntent: (id: string) => {
      shown.current = { ...shown.current, detail: null, stale: true }
      setState({ key, value: shown.current })
      setSelection({ key, id, actionId: null, approvalId: null })
      setNotice(null)
    },
    selectedAction,
    selectedApproval,
    selectHistory: (actionId: string | null, approvalId: string | null) => {
      const id = shown.current.detail?.intent.intent_id ?? selected
      if (!id) return
      shown.current = { ...shown.current, detail: null, stale: true }
      setState({ key, value: shown.current })
      setSelection({ key, id, actionId, approvalId })
      setNotice(null)
    },
  }
}
export type EffectsController = ReturnType<typeof useEffects>
