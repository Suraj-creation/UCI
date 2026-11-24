import type { SchemaAvailability, SchemaSnapshot } from '@/contracts/generated/api'
import { isAvailabilityBusy, ReadFailure, ReadTransportFailure, url } from './api'
import {
  acceptSnapshot,
  applyChange,
  availableFor,
  guardCursor,
  parseAccessLost,
  parseChange,
  type BrowserOwner,
} from './model'

export type FeedStatus = 'loading' | 'ready' | 'repairing' | 'stale' | 'unavailable'
export const artifactAccessChanged = 'deeptutor:responsibility-artifact-access-changed'
const silenceLimitMs = 45_000 // The supported owner sends an idle heartbeat every 15 seconds.
interface FeedOptions {
  owner: BrowserOwner
  availability: SchemaAvailability
  isCurrent: () => boolean
  read: (signal: AbortSignal) => Promise<SchemaSnapshot>
  verify: (signal: AbortSignal) => Promise<SchemaAvailability>
  invalidateRead: () => void
  publish: (cut: SchemaSnapshot) => void
  status: (state: FeedStatus) => void
}
export function watchFeed(options: FeedOptions) {
  const { owner, availability, isCurrent, publish, status } = options
  let cut: SchemaSnapshot | null = null
  let source: EventSource | null = null
  let timer: ReturnType<typeof setTimeout> | undefined
  let silence: ReturnType<typeof setTimeout> | undefined
  let abort: AbortController | null = null
  let generation = 0,
    attempts = 0,
    heartbeatObserved = false,
    stopped = false
  function disconnect() {
    generation++
    clearTimeout(timer)
    clearTimeout(silence)
    abort?.abort()
    source?.close()
    source = null
  }
  function alive(version: number) {
    if (stopped || version !== generation) return false
    if (!isCurrent()) {
      disconnect()
      return false
    }
    return true
  }
  function repair(staleRead = false) {
    if (staleRead) options.invalidateRead()
    disconnect()
    if (stopped || !isCurrent()) return
    if (attempts === 3) {
      options.invalidateRead()
      status('stale')
      return
    }
    status('repairing')
    timer = setTimeout(() => void connect(true), 1000 * 2 ** attempts++)
  }
  function unavailable() {
    disconnect()
    status('unavailable')
  }
  async function connect(probe: boolean) {
    disconnect()
    const version = generation
    if (!alive(version)) return
    abort = new AbortController()
    const signal = abort.signal
    function watchSilence() {
      if (!heartbeatObserved) return
      clearTimeout(silence)
      silence = setTimeout(() => { if (alive(version)) repair(true) }, silenceLimitMs)
    }
    if (probe) {
      options.invalidateRead()
      try {
        const current = await options.verify(signal)
        if (!alive(version)) return
        if (!current.available && isAvailabilityBusy(current.reason)) {
          repair()
          return
        }
        if (
          !availableFor(current, owner) ||
          current.store_epoch !== availability.store_epoch ||
          current.instance_id !== availability.instance_id ||
          current.read_only !== availability.read_only
        ) {
          unavailable()
          return
        }
      } catch (error) {
        if (!alive(version)) return
        if (error instanceof ReadTransportFailure ||
          (error instanceof ReadFailure && error.status === 503 && isAvailabilityBusy(error.code))) repair()
        else unavailable()
        return
      }
    }
    let receivedCurrentCut = false
    try {
      const next = await options.read(signal)
      if (!alive(version)) return
      if (
        next.store_epoch !== availability.store_epoch ||
        next.instance_id !== availability.instance_id
      ) {
        unavailable()
        return
      }
      guardCursor(next.cursor, owner, next.store_epoch, next.last_seq)
      if (cut && next.last_seq < cut.last_seq) throw Error('stale_snapshot')
      cut = acceptSnapshot(cut, next)
      receivedCurrentCut = true
      publish(cut)
      source = new EventSource(url(owner, '/events?cursor=' + encodeURIComponent(cut.cursor)), {
        withCredentials: true,
      })
      source.addEventListener('open', () => {
        if (alive(version)) {
          status('ready')
          watchSilence()
        }
      })
      source.addEventListener('stream_heartbeat', e => {
        if (!alive(version) || (e as MessageEvent<string>).data !== '{}') return
        heartbeatObserved = true
        attempts = 0
        watchSilence()
      })
      source.addEventListener('responsibility_changed', e => {
        if (!alive(version) || !cut) return
        try {
          const frame = e as MessageEvent<string>
          const event = parseChange(JSON.parse(frame.data))
          if (frame.lastEventId !== event.cursor) throw Error('invalid_cursor')
          const next = applyChange(cut, event, owner)
          if (cut !== next) {
            cut = next
            publish(next)
            attempts = 0
            watchSilence()
          }
        } catch {
          repair(true)
        }
      })
      source.addEventListener('access_lost', e => {
        if (!alive(version)) return
        // Even a malformed access loss hint must close and hide the old view.
        try {
          parseAccessLost(JSON.parse((e as MessageEvent<string>).data))
        } catch {
          /* A malformed control frame grants no access. */
        }
        unavailable()
      })
      source.addEventListener('computer_changed', () => {
        if (alive(version)) window.dispatchEvent(new Event('deeptutor:responsibility-computer-changed'))
      })
      source.addEventListener('artifact_access_changed', e => {
        if (alive(version) && (e as MessageEvent<string>).data === '{}')
          window.dispatchEvent(new CustomEvent(artifactAccessChanged, { detail: owner.reviewedContext }))
      })
      // Close this instance before scheduling repair. Its browser-native reconnect
      // cannot race our fresh current-auth snapshot and cursor.
      source.addEventListener('error', () => {
        if (alive(version)) repair()
      })
    } catch (e) {
      if (!alive(version)) return
      if (e instanceof ReadFailure && [401, 403].includes(e.status)) unavailable()
      else repair(!receivedCurrentCut)
    }
  }
  void connect(false)
  return {
    retry() {
      if (stopped) return
      attempts = 0
      // Commands also request a fresh cut. A deliberate refresh is not a
      // transport failure, even while the replacement feed is opening.
      status('loading')
      void connect(true)
    },
    close() {
      stopped = true
      disconnect()
    },
  }
}
