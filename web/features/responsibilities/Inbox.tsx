'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { ArrowRight, ClipboardCheck, FileText, ReceiptText, RefreshCw } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { scopedUrl } from '@/lib/workspace-scope'
import { offersInboxHref } from '@/features/learning-offers/model'
import DueChecks from '@/features/study-review/DueChecks'
import StudyReviewInbox from '@/features/study-review/StudyReviewInbox'
import type { ReviewScope } from '@/features/study-review/model'
import { Button, EmptyState, InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import { get, ReadFailure } from './api'
import { bool, digest, fail, list, nonnegative, nullable, object, one, positive, target, text, utc } from './effectsValidation'
import { uuid } from './model'
import { artifactAccessChanged } from './stream'
import { notifyAvailability, type Qualified } from './useAvailability'
import type { Lifecycle } from './useLifecycle'

type InboxRow = {
  responsibility_id: string
  scope_version: number
  available_at: string
}
export type InboxDecision = InboxRow & {
  kind: 'decision'
  intent_id: string
  action_id: string
  approval_id: string
  review_revision: number
  expires_at: string
  operation: 'message.send' | 'document.update'
  target: string
  audience: string | null
}
type InboxReport = { name: 'decision_report.md'; sha256: string; bytes: number }
type InboxResult = InboxRow & {
  kind: 'result'
  occurrence_id: string
  run_id: string
  notice_id: string
  acknowledged_at: string | null
  report: InboxReport | null
}
type InboxReconciliation = InboxRow & {
  kind: 'reconciliation'
  intent_id: string
  action_id: string
  approval_id: string
  attempt_id: string
  operation: 'message.send' | 'document.update'
  outcome: 'unknown' | 'succeeded' | 'failed' | 'conflicted'
  usage_state: 'unknown' | 'final' | 'conflicted'
  stop_state: 'unknown' | 'stopped' | 'conflicted'
}
type Item = InboxDecision | InboxResult | InboxReconciliation
type View = { read_only: boolean; items: Item[]; has_more: boolean; next_after: string | null }
const base = { responsibility_id: uuid, scope_version: positive, available_at: utc }
const decision = object<InboxDecision>({
  ...base, kind: one('decision'), intent_id: uuid, action_id: uuid,
  approval_id: uuid, review_revision: positive, expires_at: utc,
  operation: one('message.send', 'document.update'), target, audience: nullable(target),
})
const result = object<InboxResult>({
  ...base, kind: one('result'), occurrence_id: uuid, run_id: uuid, notice_id: uuid,
  acknowledged_at: nullable(utc),
  report: nullable(object<InboxReport>({ name: one('decision_report.md'), sha256: digest, bytes: nonnegative })),
})
const reconciliation = object<InboxReconciliation>({
  ...base, kind: one('reconciliation'), intent_id: uuid, action_id: uuid, approval_id: uuid, attempt_id: uuid,
  operation: one('message.send', 'document.update'),
  outcome: one('unknown', 'succeeded', 'failed', 'conflicted'),
  usage_state: one('unknown', 'final', 'conflicted'),
  stop_state: one('unknown', 'stopped', 'conflicted'),
})
function keyOf(item: Item) {
  switch (item.kind) {
    case 'decision': return item.approval_id + ':' + item.review_revision
    case 'result': return item.notice_id
    case 'reconciliation': return item.attempt_id
  }
}
function reconciliationStatus(item: InboxReconciliation) {
  if ([item.outcome, item.usage_state, item.stop_state].includes('conflicted')) return 'operationConflicted'
  return item.outcome === 'unknown' ? 'operationUnknown' : 'operationUnsettled'
}
const shape = object<View>({
  read_only: bool, items: list(row => decision(row) || result(row) || reconciliation(row), 50),
  has_more: bool, next_after: nullable(text(1, 512)),
})

function parse(value: unknown) {
  if (!shape(value)) return fail()
  if (new Set(value.items.map(keyOf)).size !== value.items.length) return fail()
  if (value.read_only && value.items.some(item => item.kind === 'decision')) return fail()
  if (value.has_more !== (value.next_after !== null)) return fail()
  return value
}

const filters = ['decisions', 'results', 'reconciliation'] as const
type Filter = (typeof filters)[number]
type Load = { kind: 'loading' | 'failed' | 'unsupported' } | {
  kind: 'ready'; view: View; sequence: number | undefined; request: string
}
const initial: Load = { kind: 'loading' }
const prefix = 'responsibilitiesInbox.'
type Position = { focus: string | null; scroll: number }
type InboxReturn = { scope: string; filter: Filter; history: boolean; cursors: string[]; position: Position; expiresAt: number }
let inboxReturn: InboxReturn | null = null
const operations = {
  admit: 'responsibilities.accept',
  revise: 'responsibilities.revise',
  pause: 'responsibilities.pause',
  resume: 'responsibilities.resume',
  cancel: 'responsibilities.cancel',
} as const

function subjectLink(item: Item, workspace: string) {
  const query = new URLSearchParams({ responsibility: item.responsibility_id })
  if (item.kind === 'decision') {
    query.set('view', 'review')
    query.set('intent', item.intent_id)
    query.set('action', item.action_id)
    query.set('approval', item.approval_id)
    query.set('revision', String(item.review_revision))
  } else if (item.kind === 'reconciliation') {
    query.set('view', 'reconcile')
    query.set('intent', item.intent_id)
    query.set('action', item.action_id)
    query.set('approval', item.approval_id)
    query.set('attempt', item.attempt_id)
    query.set('inbox_from', 'reconciliation')
  } else {
    query.set('view', 'result')
    query.set('occurrence', item.occurrence_id)
    query.set('notice', item.notice_id)
    query.set('inbox_from', item.acknowledged_at ? 'acknowledged' : 'results')
  }
  return scopedUrl('/responsibilities?' + query.toString(), workspace)
}

type InboxLifecycle = Pick<Lifecycle, 'cut' | 'readCurrent' | 'pending' | 'recover' | 'busy' | 'storageFailed'>
export default function Inbox({ gate, lifecycle, initialFilter = 'decisions', initialHistory = false, studyReviewScope, showOffers }: {
  gate: Qualified; lifecycle: InboxLifecycle; initialFilter?: Filter; initialHistory?: boolean; studyReviewScope?: ReviewScope | null; showOffers?: boolean
}) {
  const { t, i18n } = useTranslation()
  const { owner, availability, current } = gate
  const scope = JSON.stringify([owner.principal, owner.workspace, owner.reviewedContext])
  const [filter, setFilter] = useState(initialFilter)
  const [history, setHistory] = useState(initialHistory)
  const [restored] = useState(() => inboxReturn?.scope === scope && inboxReturn.filter === filter &&
    inboxReturn.history === history && inboxReturn.expiresAt > Date.now() ? inboxReturn : null)
  const [load, setLoad] = useState<Load>(initial)
  const [attempt, setAttempt] = useState(0)
  const [cursors, setCursors] = useState<string[]>(restored?.cursors ?? [])
  const [pageChanged, setPageChanged] = useState(false)
  const cursor = cursors.at(-1)
  const requestFilter = filter === 'results' && history ? 'acknowledged' : filter
  const request = '/inbox?filter=' + requestFilter + (cursor ? '&after=' + encodeURIComponent(cursor) : '')
  const scopeSequence = lifecycle.cut?.last_seq
  const view = load.kind === 'ready' && load.request === request &&
    load.sequence === scopeSequence && lifecycle.readCurrent && current() ? load.view : null
  const phase = load.kind === 'ready' && !view ? 'loading' : load.kind
  const section = useRef<HTMLElement | null>(null)
  const position = useRef<Position | null>(restored?.position ?? null)
  const rememberPosition = useCallback((focus?: string) => {
    const root = section.current
    const active = document.activeElement
    if (!root || (!focus && (!(active instanceof HTMLElement) || !root.contains(active)))) return
    position.current = {
      focus: focus ?? (active as HTMLElement).dataset.inboxFocus ?? null,
      scroll: (root.closest('[data-feature-page]') ?? document.scrollingElement)?.scrollTop ?? 0,
    }
  }, [])
  useEffect(() => {
    if (restored && inboxReturn === restored) inboxReturn = null
  }, [restored])
  useEffect(() => {
    if (!view || !position.current) return
    const frame = requestAnimationFrame(() => {
      const root = section.current
      const saved = position.current
      position.current = null
      if (!root || !saved || !current()) return
      if (document.activeElement !== document.body && !root.contains(document.activeElement)) return
      const scroller = root.closest('[data-feature-page]') ?? document.scrollingElement
      if (scroller) scroller.scrollTop = saved.scroll
      if (document.activeElement !== document.body) return
      const item = Array.from(root.querySelectorAll<HTMLElement>('[data-inbox-focus]')).find(element => element.dataset.inboxFocus === saved.focus && !element.matches(':disabled'))
      const target = item ?? root
      target.focus({ preventScroll: true })
    })
    return () => cancelAnimationFrame(frame)
  }, [current, view])
  useEffect(() => {
    if (!lifecycle.readCurrent) return
    const abort = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined
    let running = false
    let rerun = false
    const live = () => !abort.signal.aborted && current()
    function refresh() {
      if (!live() || document.hidden) return
      clearTimeout(timer)
      rememberPosition()
      setLoad(initial)
      if (running) rerun = true
      else void read()
    }
    async function read() {
      running = true
      try {
        const next = await get(owner, request, parse, abort.signal)
        if (!live() || document.hidden || rerun) return
        if (next.read_only !== availability.read_only || next.items.some(item => {
          if (requestFilter === 'decisions') return item.kind !== 'decision'
          if (requestFilter === 'reconciliation') {
            return item.kind !== 'reconciliation' ||
              ((item.outcome === 'succeeded' || item.outcome === 'failed') &&
                item.usage_state === 'final' && item.stop_state === 'stopped')
          }
          return item.kind !== 'result' || !!item.acknowledged_at !== (requestFilter === 'acknowledged')
        })) {
          setLoad({ kind: 'failed' })
          return
        }
        setLoad({ kind: 'ready', view: next, sequence: scopeSequence, request })
        const deadline = next.items.reduce((soonest, item) => item.kind === 'decision' ? Math.min(soonest, Date.parse(item.expires_at)) : soonest, Date.now() + 30_000)
        timer = setTimeout(refresh, Math.max(250, deadline - Date.now()))
      } catch (error) {
        if (!live() || rerun) return
        if (error instanceof ReadFailure && [401, 403].includes(error.status)) {
          setLoad({ kind: 'failed' })
          notifyAvailability(owner)
        } else if (cursor && error instanceof ReadFailure && error.status === 409 && error.code === 'inbox_cursor_stale') {
          setLoad(initial)
          setCursors([])
          setPageChanged(true)
        } else setLoad({ kind: error instanceof ReadFailure && error.status === 404 ? 'unsupported' : 'failed' })
      } finally {
        running = false
        if (rerun) {
          rerun = false
          if (live() && !document.hidden) void read()
        }
      }
    }
    function invalidated(event: Event) {
      if ((event as CustomEvent).detail === owner.reviewedContext) refresh()
    }
    function visibility() {
      if (document.hidden) {
        clearTimeout(timer)
        setLoad(initial)
      } else refresh()
    }
    if (!document.hidden) void read()
    window.addEventListener(artifactAccessChanged, invalidated)
    document.addEventListener('visibilitychange', visibility)
    return () => {
      abort.abort()
      clearTimeout(timer)
      window.removeEventListener(artifactAccessChanged, invalidated)
      document.removeEventListener('visibilitychange', visibility)
    }
  }, [attempt, availability.read_only, current, cursor, lifecycle.readCurrent, owner, rememberPosition, request, requestFilter, scopeSequence])

  const parents = new Map(lifecycle.cut?.records.map(record => [record.responsibility_id, record]))
  const currentRows = view?.items.filter(item => {
    if (item.kind !== 'decision') return true
    const parent = parents.get(item.responsibility_id)
    return Date.parse(item.expires_at) > Date.now() && (!parent || parent.scope_version === item.scope_version)
  }) ?? []
  const format = (value: string) => new Date(value).toLocaleString(i18n.language, { dateStyle: 'medium', timeStyle: 'short' })
  const refresh = () => { setLoad(initial); setAttempt(n => n + 1) }
  function choose(next: Filter, acknowledged = false) {
    setFilter(next)
    setHistory(acknowledged)
    setPageChanged(false)
    if (cursor || next !== filter || acknowledged !== history) setLoad(initial)
    setCursors([])
    const location = new URL(window.location.href)
    if (location.pathname !== '/responsibilities' || location.searchParams.get('view') !== 'inbox') return
    if (next === 'decisions') location.searchParams.delete('filter')
    else location.searchParams.set('filter', next)
    if (acknowledged) location.searchParams.set('acknowledged', '1')
    else location.searchParams.delete('acknowledged')
    window.history.replaceState(null, '', location.pathname + location.search)
  }
  return (
    <section ref={section} tabIndex={-1} aria-label={t('responsibilitiesInbox.title')} className="space-y-4 outline-offset-4">
      <div className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-b border-border pb-3">
        <div role="group" aria-label={t('responsibilitiesInbox.filter')} className="flex min-w-0 flex-wrap gap-0.5 rounded-lg bg-muted p-1">
          {filters.map(option => (
            <Button key={option} variant="ghost" className="min-h-11 max-w-full whitespace-normal rounded-md px-2.5 text-foreground/75 aria-pressed:bg-background aria-pressed:text-foreground aria-pressed:shadow-sm sm:px-3"
              aria-pressed={filter === option} onClick={() => choose(option)}>
              {t(prefix + option)}
            </Button>
          ))}
        </div>
        <div className="flex min-w-0 flex-wrap items-center gap-1.5">
          {showOffers && <Link href={offersInboxHref(owner.workspace)} prefetch={false}
            className="inline-flex min-h-11 items-center rounded-lg px-3 text-sm font-medium text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
            {t('learningOffers.tab')}
          </Link>}
        {phase !== 'unsupported' && (
          <Button variant="ghost" className="min-h-11 min-w-11 gap-2 px-2 sm:px-3" title={t('responsibilitiesInbox.refresh')} disabled={phase === 'loading'} onClick={refresh}>
            <RefreshCw aria-hidden className="size-4" />
            <span className="sr-only sm:not-sr-only">{t('responsibilitiesInbox.refresh')}</span>
          </Button>
        )}
        </div>
      </div>
      {pageChanged && (
        <InlineAlert>{t('responsibilitiesInbox.pageChanged')}</InlineAlert>
      )}
      {studyReviewScope && filter === 'results' && !history && (
        <DueChecks key={studyReviewScope.principal + ':' + studyReviewScope.workspace} scope={studyReviewScope} />
      )}
      {studyReviewScope && ((filter === 'results' && !history) || filter === 'reconciliation') && (
        <div className="rounded-xl border border-border p-4 sm:p-5">
          <StudyReviewInbox scope={studyReviewScope} filter={filter === 'results' ? 'ready' : 'commands'} />
        </div>
      )}
      {filter === 'reconciliation' && lifecycle.pending.length > 0 && (
          <ul className="divide-y divide-border border-y border-border">
            {lifecycle.pending.map(entry => (
              <li key={entry.command_id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <p className="font-medium">{t(operations[entry.operation])}</p>
                  {entry.target_id && parents.has(entry.target_id) && (
                    <p className="text-sm text-muted-foreground [overflow-wrap:anywhere]">{parents.get(entry.target_id)?.title}</p>
                  )}
                  <details className="text-sm text-muted-foreground">
                    <summary className="w-fit cursor-pointer rounded-sm py-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">{t('Reference')}</summary>
                    <code className="block break-all text-xs">{entry.command_id}</code>
                  </details>
                </div>
                <Button variant="secondary" disabled={lifecycle.busy} onClick={() => void lifecycle.recover(entry.command_id)}>
                  {t('responsibilities.checkReceipt')}
                </Button>
              </li>
            ))}
          </ul>
      )}
      {filter === 'reconciliation' && lifecycle.storageFailed && (
        <InlineAlert tone="warning">{t('responsibilities.storageUnavailable')}</InlineAlert>
      )}
      {phase === 'loading' ? (
        <div role="status"><span className="sr-only">{t('responsibilities.loading')}</span><Skeleton className="h-10 w-full" /></div>
      ) : phase === 'failed' || phase === 'unsupported' ? (
        <InlineAlert tone="warning">
          {t(phase === 'unsupported' ? 'responsibilitiesInbox.notSupported' : 'responsibilitiesInbox.unavailable')}
        </InlineAlert>
      ) : (
        <>
          {filter === 'results' && (
            <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold">{t('responsibilitiesInbox.routineResults')}</h2>
            <Button variant="ghost" className="min-h-11 max-w-full whitespace-normal aria-pressed:bg-muted" aria-pressed={history} onClick={() => choose('results', !history)}>
              {t('responsibilitiesInbox.acknowledged')}
            </Button>
            </div>
          )}
          {currentRows.length ? (
            <ul className="divide-y divide-border border-b border-border">
              {currentRows.map(item => (
                <li key={keyOf(item)} className="grid min-w-0 items-start gap-x-5 gap-y-2 py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center">
                  <div className="min-w-0 space-y-1.5">
                    <p className="text-base font-semibold leading-snug [overflow-wrap:anywhere]">
                      {parents.get(item.responsibility_id)?.title ?? t('responsibilitiesInbox.responsibility')}
                    </p>
                    {item.kind === 'decision' && <StatusChip tone="warning">{t(prefix + 'pendingReview')}</StatusChip>}
                    {item.kind === 'result' && <StatusChip tone={item.report ? 'success' : 'warning'}>{t(prefix + (item.report ? 'resultReady' : 'reportUnavailable'))}</StatusChip>}
                    {item.kind === 'reconciliation' && (
                      <>
                        <StatusChip tone="warning">{t(prefix + reconciliationStatus(item))}</StatusChip>
                        <p className="text-sm">{t(prefix + (item.operation === 'message.send' ? 'operationMessage' : 'operationDocument'))}</p>
                      </>
                    )}
                    {item.kind === 'decision' ? (
                      <>
                        <p className="text-sm [overflow-wrap:anywhere]">{item.operation === 'message.send'
                          ? t('responsibilitiesInbox.reviewMessage', { audience: item.audience, target: item.target })
                          : t('responsibilitiesInbox.reviewDocument', { target: item.target })}</p>
                        <p className="text-xs text-muted-foreground">{t('responsibilitiesInbox.reviewExpires', { time: format(item.expires_at) })}</p>
                      </>
                    ) : (
                      <time dateTime={item.available_at} className="block text-xs text-muted-foreground">{format(item.available_at)}</time>
                    )}
                    <p className="text-xs text-muted-foreground">{t('responsibilities.scopeVersion', { version: item.scope_version })}</p>
                  </div>
                  <Link href={subjectLink(item, owner.workspace)} prefetch={false} data-inbox-focus={keyOf(item)} className="inline-flex min-h-11 max-w-full items-center gap-2 justify-self-start rounded-md border border-border px-3 text-sm font-medium text-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    onClick={event => {
                      if (!current() || (item.kind === 'decision' && Date.parse(item.expires_at) <= Date.now())) {
                        event.preventDefault()
                        return
                      }
                      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
                      rememberPosition(keyOf(item))
                      if (position.current) inboxReturn = { scope, filter, history, cursors, position: position.current, expiresAt: Date.now() + 90_000 }
                    }}>
                    {item.kind === 'decision' && t(prefix + 'reviewAction')}
                    {item.kind === 'result' && t(prefix + 'viewResult')}
                    {item.kind === 'reconciliation' && t(prefix + 'viewOperation')}
                    <ArrowRight aria-hidden className="size-4 shrink-0 rtl:rotate-180" />
                  </Link>
                </li>
              ))}
            </ul>
          ) : !view?.has_more && (
            <>
              {filter === 'decisions' && <EmptyState compact title={t(prefix + 'noDecisions')} icon={<ClipboardCheck aria-hidden className="size-5" />} />}
              {filter === 'results' && <EmptyState compact title={t(prefix + 'noResults')} icon={<FileText aria-hidden className="size-5" />} />}
              {filter === 'reconciliation' && !lifecycle.pending.length && !lifecycle.storageFailed && (
                <EmptyState compact title={t(prefix + 'noReconciliation')} icon={<ReceiptText aria-hidden className="size-5" />} />
              )}
            </>
          )}
          {(cursor || view?.next_after) && (
            <nav aria-label={t('responsibilitiesInbox.pages')} className="flex flex-wrap gap-2">
              <Button data-inbox-focus="previous" variant="secondary" disabled={!cursor} onClick={() => {
                rememberPosition('previous')
                setPageChanged(false)
                setLoad(initial)
                setCursors(pages => pages.slice(0, -1))
              }}>{t('responsibilitiesInbox.previous')}</Button>
              <Button data-inbox-focus="next" variant="secondary" disabled={!view?.next_after || cursors.includes(view.next_after)} onClick={() => {
                if (!view?.next_after || cursors.includes(view.next_after)) return
                const next = view.next_after
                rememberPosition('next')
                setPageChanged(false)
                setLoad(initial)
                setCursors(pages => [...pages, next])
              }}>{t('responsibilitiesInbox.next')}</Button>
            </nav>
          )}
        </>
      )}
    </section>
  )
}
