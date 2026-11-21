'use client'
import { useEffect, useMemo, useSyncExternalStore } from 'react'
import type {
  SchemaCommandEnvelope,
  SchemaCommandResult,
  SchemaHistoryEntry,
  SchemaResponsibilityDetail,
  SchemaSnapshot,
} from '@/contracts/generated/api'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import {
  commandDisposition,
  lookupDisposition,
  ReadFailure,
  readAvailability,
  readDetail,
  readSnapshot,
  type Disposition,
} from './api'
import { detailMatches, guardCursor, uuid, type Summary } from './model'
import { forget, listPending, newId, remember, type Pending } from './pending'
import { watchFeed, type FeedStatus } from './stream'
import { notifyAvailability, type Qualified } from './useAvailability'

type Command = SchemaCommandEnvelope['command']
const historyOperations: Record<string, Command['operation']> = {
  tracking_accepted: 'admit',
  paused: 'pause',
  resumed: 'resume',
  cancelled: 'cancel',
  scope_revised: 'revise',
  scope_reopened: 'revise',
}
export const canReadOriginalReceipt = (entry: SchemaHistoryEntry) => Object.hasOwn(historyOperations, entry.reason)
export type AdmissionPhase = 'submitting' | 'checking' | 'unknown' | 'refused'
export const admissionPhaseLabel: Record<AdmissionPhase, string> = {
  submitting: 'responsibilities.submittingAcceptance',
  checking: 'responsibilities.checkingAcceptance',
  unknown: 'responsibilities.acceptanceUnknown',
  refused: 'responsibilities.commandRefused',
}
type OriginalReceipt = {
  commandId: string
  phase: 'checking' | 'unknown' | 'confirmed'
}
export type ReviewedCommand =
  | Exclude<Command, { operation: 'admit' }>
  | Omit<Extract<Command, { operation: 'admit' }>, 'request_id'>
type View = {
  cut: SchemaSnapshot | null
  detail: SchemaResponsibilityDetail | null
  detailError: string | null
  loadingDetail: boolean
  readCurrent: boolean
  status: FeedStatus
  pending: Pending[]
  busy: boolean
  notice: string | null
  admissionPhase: AdmissionPhase | null
  accepted: SchemaCommandResult | null
  originalReceipt: OriginalReceipt | null
  storageFailed: boolean
}
const empty: View = {
  cut: null,
  detail: null,
  detailError: null,
  loadingDetail: false,
  readCurrent: false,
  status: 'loading',
  pending: [],
  busy: false,
  notice: null,
  admissionPhase: null,
  accepted: null,
  originalReceipt: null,
  storageFailed: false,
}
function createLifecycle(gate: Qualified) {
  const { owner, availability } = gate
  let view = empty,
    selection: string | null = null,
    floor: SchemaResponsibilityDetail | null = null
  let lifetime: AbortController | null = null,
    detailRead: AbortController | null = null,
    feed: ReturnType<typeof watchFeed> | null = null
  let refreshDetail = false
  const listeners = new Set<() => void>()
  const appliedCallbacks = new Map<string, (record: Summary) => void>()
  function current(signal?: AbortSignal) {
    return !!lifetime && !lifetime.signal.aborted && gate.current() && !signal?.aborted
  }
  function update(patch: Partial<View>) {
    view = { ...view, ...patch }
    listeners.forEach(fn => fn())
  }
  function stop() {
    lifetime?.abort()
    lifetime = null
    detailRead?.abort()
    feed?.close()
    feed = null
    floor = null
    view = empty
    appliedCallbacks.clear()
    window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
  }
  function boundary() {
    if (!gate.current()) {
      stop()
      update(empty)
    }
  }
  function disable(confirmedDenial = true) {
    stop()
    update(empty)
    notifyAvailability(owner, false, confirmedDenial)
  }
  function pending() {
    try {
      const rows = listPending(owner, availability.store_epoch)
      update({ pending: rows, storageFailed: false })
      return rows
    } catch {
      update({ storageFailed: true, notice: 'storageUnavailable' })
      return []
    }
  }
  function verifiedDisposition(value: Disposition): Disposition {
    if (value.kind === 'result') {
      const result = value.result
      if (!result.cursor || result.last_seq === null) return { kind: 'unknown' }
      try {
        guardCursor(result.cursor, owner, availability.store_epoch!, result.last_seq)
      } catch {
        return { kind: 'unknown' }
      }
    }
    return value
  }
  function finish(original: Pending, raw: Disposition): Disposition {
    const value = verifiedDisposition(raw)
    if (value.kind !== 'unknown') {
      try {
        forget(owner, original, availability.store_epoch)
        pending()
      } catch {
        update({ storageFailed: true, notice: 'receiptPending' })
        return { kind: 'unknown' }
      }
      const applied = appliedCallbacks.get(original.command_id)
      appliedCallbacks.delete(original.command_id)
      if (value.kind === 'result' && value.result.outcome === 'applied' && value.result.record)
        applied?.(value.result.record)
    }
    // A historical receipt settles only this operation. Snapshot + feed own the view.
    return value
  }
  function showAdmission(disposition: Disposition) {
    if (disposition.kind === 'unknown') {
      update({ admissionPhase: 'unknown', accepted: null })
    } else if (disposition.kind === 'result' && disposition.result.outcome === 'applied') {
      update({ admissionPhase: null, accepted: disposition.result })
    } else {
      update({ admissionPhase: 'refused', accepted: null })
    }
  }
  async function recover(originalId?: string) {
    if (!current() || view.busy) return
    const signal = lifetime!.signal
    const saved = pending()
    const rows = originalId ? saved.filter(p => p.command_id === originalId) : saved
    if (!rows.length) return
    update({ busy: true })
    let notice: string | null = null
    for (const item of rows) {
      if (item.operation === 'admit') update({ admissionPhase: 'checking', accepted: null })
      const raw = await lookupDisposition(owner, item, signal)
      if (!current(signal)) return
      const d = finish(item, raw)
      if (raw.kind !== 'result' && raw.denied) {
        disable()
        return
      }
      if (item.operation === 'admit') {
        showAdmission(d)
        continue
      }
      if (d.kind === 'unknown') notice = 'receiptPending'
      else if (d.kind === 'not_applied' || d.result.outcome === 'rejected')
        notice ??= 'commandRefused'
    }
    update({ busy: false, notice: view.storageFailed ? 'receiptPending' : notice })
    if (saved.length > view.pending.length) feed?.retry()
  }
  async function readOriginalReceipt(entry: SchemaHistoryEntry) {
    const id = selection
    if (
      !current() || !id || !view.readCurrent || view.loadingDetail ||
      view.detail?.record.responsibility_id !== id ||
      !view.detail.history.includes(entry) || !canReadOriginalReceipt(entry)
    ) return
    const signal = lifetime!.signal
    const checking: OriginalReceipt = { commandId: entry.command_id, phase: 'checking' }
    update({ originalReceipt: checking })
    const raw = await lookupDisposition(owner, {
      command_id: entry.command_id,
      operation: historyOperations[entry.reason],
      target_id: id,
    }, signal)
    if (!current(signal) || selection !== id || view.originalReceipt !== checking) return
    if (raw.kind !== 'result' && raw.denied) {
      disable()
      return
    }
    const disposition = verifiedDisposition(raw)
    const confirmed = disposition.kind === 'result' &&
      disposition.result.outcome === 'applied' &&
      disposition.result.scope_version === entry.scope_version &&
      disposition.result.transition_ids.includes(entry.transition_seq)
    update({ originalReceipt: { commandId: entry.command_id, phase: confirmed ? 'confirmed' : 'unknown' } })
  }
  async function loadDetail(before?: number) {
    detailRead?.abort()
    detailRead = new AbortController()
    const signal = detailRead.signal,
      id = selection
    if (!current(signal) || !id || !uuid(id)) return
    const previous = view.detail
    const latest = view.cut?.records.find(r => r.responsibility_id === id)
    update({
      loadingDetail: true,
      detailError: null,
      detail: previous && (!latest || detailMatches(previous, latest)) ? previous : null,
    })
    try {
      const d = await readDetail(owner, id, signal, before)
      if (!current(signal) || selection !== id) return
      const known = view.cut?.records.find(r => r.responsibility_id === id)
      if (
        d.scope.instance_id !== availability.instance_id ||
        (known && !detailMatches(d, known)) ||
        (floor && !detailMatches(d, floor.record))
      )
        throw Error('stale')
      if (before && previous && d.record.record_version !== previous.record.record_version) {
        void loadDetail()
        return
      }
      floor = d
      update({
        detail: before && previous ? { ...d, history: [...previous.history, ...d.history] } : d,
        loadingDetail: false,
      })
    } catch (e) {
      if (!current(signal)) return
      if (e instanceof ReadFailure && [401, 403].includes(e.status)) {
        disable()
        return
      }
      update({
        loadingDetail: false,
        detail: before ? previous : null,
        detailError: e instanceof ReadFailure && e.status === 404 ? 'notFound' : 'loadError',
      })
    }
  }
  function receive(cut: SchemaSnapshot) {
    if (!current()) return
    const known = cut.records.find(r => r.responsibility_id === selection)
    const old = view.cut?.records.find(r => r.responsibility_id === selection)
    const needsDetail =
      selection &&
      (refreshDetail ||
        !view.cut ||
        (known &&
          (!old || known.record_version !== old.record_version) &&
          (!view.detail || !detailMatches(view.detail, known))))
    refreshDetail = false
    update({ cut, readCurrent: true, ...(needsDetail ? { detail: null } : {}) })
    if (needsDetail) void loadDetail()
  }
  function start() {
    lifetime = new AbortController()
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    if (!gate.current()) return
    feed = watchFeed({
      owner,
      availability,
      isCurrent: () => current(),
      read: s => readSnapshot(owner, s),
      verify: s => readAvailability(owner, s),
      invalidateRead: () => {
        if (current()) update({ readCurrent: false })
      },
      publish: receive,
      status: s => {
        if (s === 'unavailable') disable(false)
        else if (current()) update({ status: s })
      },
    })
    void recover()
  }
  function select(id: string | null) {
    if (selection === id && (view.detail || view.loadingDetail)) return
    selection = id
    floor = null
    detailRead?.abort()
    update({ detail: null, loadingDetail: false, detailError: id && !uuid(id) ? 'notFound' : null, originalReceipt: null })
    if (id && uuid(id) && view.cut) void loadDetail()
  }
  async function submit(reviewed: ReviewedCommand, onApplied?: (record: Summary) => void) {
    if (
      !current() ||
      view.busy ||
      availability.read_only ||
      Date.now() >= Date.parse(availability.evaluation_expires_at!) ||
      view.storageFailed ||
      !view.readCurrent
    ) {
      return null
    }
    const rows = pending()
    if (view.storageFailed) return null
    if (
      rows.some(p =>
        reviewed.operation === 'admit'
          ? p.operation === 'admit'
          : p.target_id === reviewed.responsibility_id
      )
    ) {
      update({ notice: 'pendingLimit' })
      return null
    }
    if (reviewed.operation !== 'admit') {
      const d = view.detail
      if (
        !d ||
        view.loadingDetail ||
        !d.record.allowed_commands.includes(reviewed.operation) ||
        d.record.responsibility_id !== reviewed.responsibility_id ||
        selection !== reviewed.responsibility_id ||
        d.record.record_version !== reviewed.expected_record_version ||
        d.record.scope_version !== reviewed.expected_scope_version ||
        d.record.control_version !== reviewed.expected_control_version
      ) {
        update({ notice: 'versionConflict' })
        return null
      }
    }
    const signal = lifetime!.signal
    let env: SchemaCommandEnvelope, item: Pending
    try {
      env = {
        protocol_version: '1.0',
        command_id: newId(),
        command: reviewed.operation === 'admit' ? { ...reviewed, request_id: newId() } : reviewed,
      }
      if (new TextEncoder().encode(JSON.stringify(env)).length > 32768) {
        update({ notice: 'commandRefused' })
        return null
      }
      item = remember(owner, env, availability.store_epoch)
    } catch (e) {
      const code =
        e instanceof Error && ['randomnessUnavailable', 'pendingLimit'].includes(e.message)
          ? e.message
          : 'storageUnavailable'
      update({ notice: code, storageFailed: code === 'storageUnavailable' })
      return null
    }
    if (onApplied) appliedCallbacks.set(item.command_id, onApplied)
    update({
      busy: true,
      pending: [...rows, item],
      notice: null,
      ...(item.operation === 'admit'
        ? { admissionPhase: 'submitting', accepted: null }
        : { admissionPhase: null }),
    })
    const raw = await commandDisposition(owner, env, signal)
    if (!current(signal)) return null
    const d = finish(item, raw)
    if (raw.kind !== 'result' && raw.denied) {
      disable()
      return null
    }
    if (item.operation === 'admit') showAdmission(d)
    const applied = d.kind === 'result' && d.result.outcome === 'applied'
    const notice =
      d.kind === 'unknown'
        ? 'deliveryUnknown'
        : applied
          ? reviewed.operation === 'admit'
            ? 'accepted'
            : null
          : d.kind === 'result' && d.result.reason === 'version_conflict'
            ? 'versionConflict'
            : 'commandRefused'
    update({ busy: false, notice: view.storageFailed ? 'receiptPending' : notice })
    if (d.kind === 'unknown') void recover()
    else {
      refreshDetail = true
      feed?.retry()
    }
    return applied ? d.result.record : null
  }
  return {
    start,
    stop,
    select,
    submit,
    recover,
    readOriginalReceipt,
    retry() {
      if (current()) {
        pending()
        refreshDetail = true
        feed?.retry()
      }
    },
    older() {
      if (view.detail?.history_next_before && !view.loadingDetail)
        void loadDetail(view.detail.history_next_before)
    },
    subscribe: (listener: () => void) => {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    },
    snapshot: () => view,
  }
}
export function useLifecycle(gate: Qualified, selection: string | null) {
  const lifecycle = useMemo(() => createLifecycle(gate), [gate])
  const view = useSyncExternalStore(lifecycle.subscribe, lifecycle.snapshot, () => empty)
  useEffect(() => {
    lifecycle.start()
    return lifecycle.stop
  }, [lifecycle])
  useEffect(() => {
    lifecycle.select(selection)
  }, [lifecycle, selection])
  return {
    ...view,
    submit: lifecycle.submit,
    recover: lifecycle.recover,
    readOriginalReceipt: lifecycle.readOriginalReceipt,
    retry: lifecycle.retry,
    older: lifecycle.older,
  }
}
export type Lifecycle = ReturnType<typeof useLifecycle>
