'use client'

import { reviewSection } from '@/features/continue/model'
import { useCallback, useEffect, useRef, useState, type MouseEvent } from 'react'
import Link from 'next/link'
import dynamic from 'next/dynamic'
import { useRouter, useSearchParams } from 'next/navigation'
import { useTranslation } from 'react-i18next'
import { ArrowLeft, ArrowUpRight, ChevronRight, CirclePause, ClipboardCheck, Folder, Inbox as InboxIcon, ListChecks, Plus, ReceiptText } from 'lucide-react'
import type { SchemaResponsibilityDetail, SchemaSnapshot } from '@/contracts/generated/api'
import { FeaturePage, PageHeader, PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { WorkspaceScopeLabel } from '@/components/workspaces/WorkspaceScopeLabel'
import { useAuthStatus, type AuthStatusState } from '@/hooks/useAuthStatus'
import { useLearningOffers } from '@/features/learning-offers/useLearningOffers'
import { offerReviewTarget, reviewTarget, type ReviewScope } from '@/features/study-review/model'
import { researchConnectionTarget } from '@/features/study-review/research'
import { useStudyReviewAvailability, useStudyReviewScope } from '@/features/study-review/useStudyReview'
import { takeResponsibilityDraft, type ResponsibilityDraftReference } from '@/lib/responsibility-draft'
import { scopedUrl } from '@/lib/workspace-scope'
import { Button, EmptyState, InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import { ConfirmControl, ResponsibilityControls, type Confirmation } from './ResponsibilityControls'
import { AccountingSection } from './AccountingSection'
import { DesktopPlacement } from './DesktopPlacement'
import { PlanningHandoffSection } from './PlanningHandoffSection'
import { ResponsibilityForm } from './ResponsibilityForm'
import { EmptyEvaluationTools, EvaluationTool, isEvaluationTool, type EvaluationToolKind } from './EvaluationTool'
import { useAvailability, type Qualified } from './useAvailability'
import { admissionPhaseLabel, canReadOriginalReceipt, useLifecycle } from './useLifecycle'
import { uuid, type Summary } from './model'
import styles from './Responsibilities.module.css'

const ExactReview = dynamic(() => import('./EffectsSection').then(module => module.EffectsSection))
const OccurrencesSection = dynamic(() => import('./OccurrencesSection'))
const MemorySection = dynamic(() => import('./MemorySection'))
const ComputerSection = dynamic(() => import('./ComputerSection'))
const U2Section = dynamic(() => import('./U2Section'))
const Inbox = dynamic(() => import('./Inbox'))
const LearningOffersPage = dynamic(() => import('@/features/learning-offers/LearningOffersPage'))
const StudyReviewInboxPage = dynamic(() => import('@/features/study-review/StudyReviewInbox').then(module => module.StudyReviewInboxPage))
const StudyReviewResultPage = dynamic(() => import('@/features/study-review/StudyReviewResultPage'))
const GuidedReviewPage = dynamic(() => import('@/features/study-review/GuidedReviewPage'))
const ResearchConnectionResult = dynamic(() => import('@/features/study-review/ResearchConnectionResult'))
const detailViews = ['overview', 'activity', 'outputs', 'tools'] as const
type DetailView = (typeof detailViews)[number] | 'computer'
const viewNames = {
  overview: 'responsibilities.overviewView',
  activity: 'responsibilities.activityView',
  outputs: 'responsibilities.outputsView',
  tools: 'responsibilities.toolsView',
} as const
const detailLinkClass = 'inline-flex min-h-11 min-w-0 items-center border-b-2 border-transparent px-2 text-sm font-medium text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring aria-[current=page]:border-primary aria-[current=page]:text-foreground sm:px-3'

const historyKeys: Record<string, string> = {
  tracking_accepted: 'accepted',
  execution_unavailable: 'waitingExecutorUnavailable',
  paused: 'paused',
  resumed: 'resume',
  cancelled: 'cancelled',
  scope_revised: 'revise',
  scope_reopened: 'reopenCancelled',
}
function stateKey(record: Summary) {
  return record.state === 'waiting' ? 'waitingExecutorUnavailable' : record.state
}
function Loading({ checkingAccess = false }: { checkingAccess?: boolean }) {
  const { t } = useTranslation()
  return (
    <div role="status">
      <span className={checkingAccess ? 'mb-2 block text-sm text-muted-foreground' : 'sr-only'}>
        {t(checkingAccess ? 'responsibilities.checkingWorkspaceAccess' : 'responsibilities.loading')}
      </span>
      <Skeleton className="mb-2 h-5 w-48" />
      <Skeleton className="h-4 w-32" />
    </div>
  )
}
type Editor = {
  base: SchemaResponsibilityDetail | null
  route: string
  reference?: ResponsibilityDraftReference | null
}
type ListReturn = {
  id: string
  scroll: number
  opened: boolean
  before?: SchemaSnapshot | null
}
function editorRoute(search: URLSearchParams | Readonly<URLSearchParams> | string) {
  const params = new URLSearchParams(search)
  params.delete('draft')
  return params.toString()
}
function Workspace({ gate, ownerAccount, studyReviewScope, showOffers }: { gate: Qualified; ownerAccount: string; studyReviewScope: ReviewScope | null; showOffers: boolean }) {
  const { t, i18n } = useTranslation()
  const router = useRouter(),
    query = useSearchParams(),
    selected = query.get('responsibility'),
    draftHint = query.get('draft')
  const view = query.get('view')
  const toolParam = query.get('tool')
  const requestedTool = isEvaluationTool(toolParam) ? toolParam : undefined
  const computerFocus = view === 'computer'
  const inboxOpen = !selected && view === 'inbox'
  const reviewFocus = view === 'review'
  const resultFocus = view === 'result'
  const recoveryFocus = view === 'reconcile'
  const fromInbox = reviewFocus || resultFocus || recoveryFocus
  const detailView = !view && uuid(query.get('intent')) ? 'tools'
    : view === 'activity' || view === 'outputs' || view === 'tools' ? view : 'overview'
  const overview = detailView === 'overview' && !fromInbox
  const tools = detailView === 'tools'
  const inboxFrom = query.get('inbox_from')
  const inboxFilter = query.get('filter') === 'results' ? 'results' : query.get('filter') === 'reconciliation' ? 'reconciliation' : 'decisions'
  const acknowledged = inboxFilter === 'results' && query.get('acknowledged') === '1'
  const inboxRoute = '/responsibilities?view=inbox' + (inboxFrom === 'acknowledged'
    ? '&filter=results&acknowledged=1'
    : inboxFrom === 'results' ? '&filter=results'
      : recoveryFocus ? '&filter=reconciliation' : '')
  const inboxHref = scopedUrl(inboxRoute, gate.owner.workspace)
  const intent = query.get('intent'), action = query.get('action'), approval = query.get('approval')
  const originalAttempt = query.get('attempt')
  const recovery = recoveryFocus && uuid(intent) && uuid(action) && uuid(approval) && uuid(originalAttempt)
    ? { intent, action, approval, attempt: originalAttempt } : undefined
  const rawRevision = query.get('revision') ?? ''
  const revision = /^[1-9]\d*$/.test(rawRevision) ? Number(rawRevision) : 0
  const review = reviewFocus && uuid(intent) && uuid(action) && uuid(approval) && Number.isSafeInteger(revision) && revision > 0
    ? { intent, action, approval, revision } : undefined
  const occurrence = query.get('occurrence'), inboxNotice = query.get('notice')
  const result = resultFocus && uuid(occurrence) && uuid(inboxNotice) ? { occurrence, notice: inboxNotice } : undefined
  const lifecycle = useLifecycle(gate, selected)
  const { cut, status, notice, retry: retryLifecycle } = lifecycle
  const route = editorRoute(query)
  const [editor, setEditor] = useState<Editor | null>(null)
  const [confirm, setConfirm] = useState<{ route: string; value: Confirmation } | null>(null)
  const handledDraft = useRef<string | null>(null)
  const [source, setSource] = useState<{ parent: string; conversation: string } | null>(null)
  const [sourceReadFailed, setSourceReadFailed] = useState<string | null>(null)
  const sourceRead = useRef<AbortController | null>(null)
  const listRoot = useRef<HTMLDivElement>(null)
  const listReturn = useRef<ListReturn | null>(null)
  if (editor && editor.route !== route) setEditor(null)
  if (confirm && confirm.route !== route) setConfirm(null)
  const closeEditor = useCallback(() => setEditor(null), [])
  const closeConfirm = useCallback(() => setConfirm(null), [])
  const href = (id: string | null, selectedView?: DetailView, tool?: EvaluationToolKind) =>
    scopedUrl(
      id ? '/responsibilities?responsibility=' + encodeURIComponent(id) + (selectedView ? '&view=' + selectedView : '') + (tool ? '&tool=' + tool : '') : '/responsibilities',
      gate.owner.workspace
    )
  const detail = lifecycle.detail?.record.responsibility_id === selected ? lifecycle.detail : null
  const acceptedParent = lifecycle.accepted?.record?.responsibility_id
  const admissionStatus = lifecycle.admissionPhase ? admissionPhaseLabel[lifecycle.admissionPhase] : null
  const baseDisabled =
    !lifecycle.readCurrent ||
    lifecycle.busy ||
    gate.availability.read_only ||
    lifecycle.storageFailed
  const controlDisabled =
    baseDisabled || lifecycle.loadingDetail || lifecycle.pending.some(p => p.target_id === selected)
  const admitDisabled = baseDisabled || lifecycle.pending.some(p => p.operation === 'admit')
  function chooseTool(tool: EvaluationToolKind | null) {
    if (!gate.current()) return
    const location = new URL(window.location.href)
    const currentView = location.searchParams.get('view')
    if (location.pathname !== '/responsibilities' || location.searchParams.get('responsibility') !== selected ||
      (currentView !== 'tools' && !(currentView === null && uuid(location.searchParams.get('intent'))))) return
    location.searchParams.set('view', 'tools')
    if (tool) location.searchParams.set('tool', tool)
    else if (uuid(location.searchParams.get('intent'))) location.searchParams.set('tool', 'none')
    else location.searchParams.delete('tool')
    window.history.replaceState(null, '', location.pathname + location.search)
  }
  useEffect(() => () => {
    sourceRead.current?.abort()
    sourceRead.current = null
  }, [gate.owner.workspace, selected])
  async function returnToConversation(event: MouseEvent<HTMLAnchorElement>, conversation: string) {
    const current = () => gate.current() && window.location.pathname === '/responsibilities' &&
      new URLSearchParams(window.location.search).get('responsibility') === selected
    if (!current() || !lifecycle.readCurrent || lifecycle.loadingDetail) {
      event.preventDefault()
      return
    }
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    if (sourceRead.current) return
    const request = new AbortController()
    sourceRead.current = request
    setSourceReadFailed(null)
    const timer = setTimeout(() => request.abort(), 8_000)
    try {
      const { getSession, sessionWorkspaceId } = await import('@/lib/session-api')
      if (!current() || sourceRead.current !== request) return
      const session = await getSession(encodeURIComponent(conversation), request.signal)
      if (!current() || sourceRead.current !== request) return
      if (request.signal.aborted || (session.session_id || session.id) !== conversation || sessionWorkspaceId(session) !== gate.owner.workspace)
        throw Error('conversation_scope_changed')
      router.push(scopedUrl('/chat/' + encodeURIComponent(conversation), gate.owner.workspace))
    } catch {
      if (current() && sourceRead.current === request) setSourceReadFailed(conversation)
    } finally {
      clearTimeout(timer)
      if (sourceRead.current === request) sourceRead.current = null
    }
  }
  useEffect(() => {
    const saved = listReturn.current
    if (!saved) return
    if (selected === saved.id) {
      saved.opened = true
      return
    }
    if (inboxOpen || selected) {
      listReturn.current = null
      return
    }
    if (!saved.opened) return
    if (saved.before === undefined) {
      saved.before = cut
      retryLifecycle()
      return
    }
    if (!lifecycle.readCurrent || !cut || cut === saved.before) return
    const frame = requestAnimationFrame(() => {
      if (!gate.current() || listReturn.current !== saved || editorRoute(window.location.search) !== route) return
      listReturn.current = null
      const root = listRoot.current
      const row = root?.querySelector<HTMLAnchorElement>('a[data-responsibility-id="' + saved.id + '"]')
      if (!row || (document.activeElement !== document.body && document.activeElement !== row)) return
      const scroll = root?.closest<HTMLElement>('[data-feature-page]')
      if (scroll) scroll.scrollTop = saved.scroll
      row.focus({ preventScroll: true })
    })
    return () => cancelAnimationFrame(frame)
  }, [cut, gate, inboxOpen, lifecycle.readCurrent, retryLifecycle, route, selected])
  useEffect(() => {
    if (selected || inboxOpen || !uuid(draftHint) || handledDraft.current === draftHint || admitDisabled) return
    let cancelled = false
    void Promise.resolve().then(() => {
      const { owner, availability } = gate
      const next = new URL(window.location.href)
      if (
        cancelled || !owner.reviewedContext || !gate.current() ||
        !(Date.parse(availability.evaluation_expires_at ?? '') > Date.now()) ||
        next.pathname !== '/responsibilities' || next.searchParams.get('draft') !== draftHint
      ) return
      handledDraft.current = draftHint
      const reference = takeResponsibilityDraft({ principal: owner.principal, workspace: owner.workspace, proof: owner.reviewedContext })
      next.searchParams.delete('draft')
      window.history.replaceState(null, '', next.pathname + next.search)
      setEditor({ base: null, route: editorRoute(next.search), reference })
    })
    return () => { cancelled = true }
  }, [admitDisabled, draftHint, gate, inboxOpen, selected])
  return (
    <FeaturePage>
      {!selected && <PageHeader
        title={t(inboxOpen ? 'responsibilitiesInbox.title' : 'responsibilities.title')}
        description={t(inboxOpen ? 'responsibilitiesInbox.intro' : 'responsibilities.intro')}
        meta={<span className="inline-flex max-w-full items-center gap-1.5 text-xs text-muted-foreground [overflow-wrap:anywhere]"><Folder aria-hidden className="size-3.5 shrink-0" /><WorkspaceScopeLabel workspace={gate.owner.workspace} /></span>}
        action={
          !gate.availability.read_only && !inboxOpen && (
            <Button
              className="min-h-11 max-w-full whitespace-normal"
              disabled={admitDisabled}
              onClick={() => setEditor({ base: null, route })}
            >
              <Plus aria-hidden className="size-4 shrink-0" />
              {t('responsibilities.new')}
            </Button>
          )
        }
      />}
      {selected ? (
        <nav aria-label={t('responsibilitiesInbox.navigation')} className="mb-5 flex min-w-0 flex-wrap items-center justify-between gap-x-3 border-b border-border">
          <Link href={fromInbox ? inboxHref : href(null)} prefetch={false}
            className="inline-flex min-h-11 items-center gap-2 rounded-sm text-sm font-medium hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <ArrowLeft aria-hidden className="size-4 shrink-0 rtl:rotate-180" />
            {t(fromInbox ? 'responsibilitiesInbox.backToInbox' : 'responsibilities.backToList')}
          </Link>
          <div className="flex min-w-0 flex-wrap items-center gap-x-4">
            <span className="inline-flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground [overflow-wrap:anywhere]">
              <Folder aria-hidden className="size-3.5 shrink-0" />
              <WorkspaceScopeLabel workspace={gate.owner.workspace} />
            </span>
            <Link href={fromInbox ? href(null) : inboxHref} prefetch={false}
              className="inline-flex min-h-11 min-w-11 items-center justify-center gap-1.5 rounded-sm text-sm font-medium text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
              {fromInbox ? <><ListChecks aria-hidden className="size-4" /><span className="sr-only sm:not-sr-only">{t('responsibilities.title')}</span></> :
                <><InboxIcon aria-hidden className="size-4" />{t('responsibilitiesInbox.title')}</>}
            </Link>
          </div>
        </nav>
      ) : <nav aria-label={t('responsibilitiesInbox.navigation')} className="mb-5 flex min-w-0 flex-wrap gap-x-5 border-b border-border">
        {[
          { label: t('responsibilities.title'), target: href(null), active: !inboxOpen && !fromInbox },
          { label: t('responsibilitiesInbox.title'), target: inboxHref, active: inboxOpen || fromInbox },
        ].map(entry => (
          <Link key={entry.target} href={entry.target} prefetch={false} aria-current={entry.active ? 'page' : undefined}
            className="inline-flex min-h-11 items-center border-b-2 border-transparent px-1 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring motion-reduce:transition-none aria-[current=page]:border-primary aria-[current=page]:text-foreground">
            {entry.target === inboxHref ? <InboxIcon aria-hidden className="me-2 size-4" /> : <ListChecks aria-hidden className="me-2 size-4" />}{entry.label}
          </Link>
        ))}
      </nav>}
      <div className="mb-4 space-y-2">
        {gate.availability.read_only && (
          <InlineAlert>{t('responsibilities.inspectionOnly')}</InlineAlert>
        )}
        {(!selected || lifecycle.readCurrent || !detail) && (status === 'repairing' || status === 'stale') && (
          <InlineAlert
            tone="warning"
            action={
              status === 'stale' && (
                <Button variant="secondary" onClick={lifecycle.retry}>
                  {t('responsibilities.retryRead')}
                </Button>
              )
            }
          >
            {t(
              lifecycle.readCurrent
                ? 'responsibilities.connectionLost'
                : status === 'stale'
                  ? 'responsibilities.stale'
                  : 'responsibilities.reconciling'
            )}
          </InlineAlert>
        )}
        {acceptedParent && (
          <InlineAlert tone="success">
            <span>{t('responsibilities.trackingAccepted')}</span>
            {selected !== acceptedParent && (
              <Link className="ml-2 inline-flex min-h-11 items-center underline underline-offset-4"
                href={href(acceptedParent, 'overview')} prefetch={false}>
                {t('responsibilities.openAccepted')}
              </Link>
            )}
          </InlineAlert>
        )}
        {notice && notice !== 'accepted' && notice !== 'receiptPending' && !admissionStatus && (
          <InlineAlert tone="warning">
            {t('responsibilities.' + notice)}
          </InlineAlert>
        )}
        {admissionStatus && !lifecycle.pending.some(row => row.operation === 'admit') && (
          <InlineAlert tone="warning">{t(admissionStatus)}</InlineAlert>
        )}
        {!inboxOpen && lifecycle.pending.map(p => (
          <InlineAlert
            key={p.command_id}
            tone="warning"
            className="max-sm:grid max-sm:grid-cols-[auto_minmax(0,1fr)] max-sm:[&>div:last-child]:col-start-2"
            action={
              <Button
                variant="secondary"
                className="min-h-11 max-w-full whitespace-normal"
                disabled={lifecycle.busy}
                onClick={() => void lifecycle.recover(p.command_id)}
              >
                {t('responsibilities.checkReceipt')}
              </Button>
            }
          >
            {t((p.operation === 'admit' && admissionStatus) || 'responsibilities.receiptPending')}
            <span className="mt-1 block break-all font-mono text-xs">{p.command_id}</span>
            {p.legacy && <p className="text-xs">{t('responsibilities.legacyReceipt')}</p>}
          </InlineAlert>
        ))}
        {lifecycle.storageFailed && (
          <Button variant="secondary" onClick={() => void lifecycle.recover()}>
            {t('responsibilities.retryRead')}
          </Button>
        )}
      </div>
      {inboxOpen && <Inbox key={inboxFilter + ':' + acknowledged} gate={gate} lifecycle={lifecycle}
        initialFilter={inboxFilter} initialHistory={acknowledged} studyReviewScope={studyReviewScope} showOffers={showOffers} />}
      {!inboxOpen && !cut && status !== 'stale' && <Loading />}
      {!inboxOpen && cut && (
        <div
          className={
            selected ? 'grid min-w-0 gap-6 xl:grid-cols-[minmax(12rem,15.5rem)_minmax(0,1fr)] xl:gap-9' : ''
          }
        >
          <div ref={listRoot} className={`${styles.list} ${selected ? 'hidden min-w-0 xl:block' : 'min-w-0'}`}>
            {!cut.records.length && (
              <EmptyState
                title={t('responsibilities.emptyTitle')}
                description={t('responsibilities.emptyDescription')}
                icon={<ClipboardCheck aria-hidden className="size-5" />}
              />
            )}
            {selected && cut.records.length > 0 && (
              <p className="mb-2 px-3 text-sm font-semibold">{t('responsibilities.title')}</p>
            )}
            {!selected && cut.records.length > 0 && (
              <div aria-hidden="true" className={`${styles.columns} px-3 pb-2 text-xs font-medium text-muted-foreground sm:px-4`}>
                <span>{t('responsibilitiesInbox.responsibility')}</span>
                <span>{t('Status')}</span>
                <span>{t('Updated')}</span>
              </div>
            )}
            <ul className={cut.records.length ? 'divide-y divide-border border-y border-border' : undefined}>
              {cut.records.map(record => (
                <li key={record.responsibility_id}>
                  <Link
                    href={href(record.responsibility_id)}
                    prefetch={false}
                    data-responsibility-id={record.responsibility_id}
                    onClick={event => {
                      if (selected || !lifecycle.readCurrent || !gate.current() ||
                        event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
                      listReturn.current = {
                        id: record.responsibility_id,
                        scroll: listRoot.current?.closest('[data-feature-page]')?.scrollTop ?? 0,
                        opened: false,
                      }
                    }}
                    aria-current={record.responsibility_id === selected ? 'page' : undefined}
                    aria-label={t('responsibilities.openDetail', { title: record.title })}
                    className={`${styles.row} group min-h-16 min-w-0 px-3 py-3.5 text-sm transition-colors hover:bg-muted/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring motion-reduce:transition-none aria-[current=page]:bg-muted sm:px-4`}
                  >
                    <span className={`${styles.title} min-w-0 text-[0.9375rem] font-semibold leading-snug [overflow-wrap:anywhere]`}>{record.title}</span>
                    <span className={styles.facts}>
                      <StatusChip tone={record.state === 'waiting' || record.state === 'paused' ? 'warning' : 'neutral'} className={`${styles.state} max-w-full leading-4`}>{t('responsibilities.' + stateKey(record))}</StatusChip>
                      <time className={`${styles.date} text-xs text-muted-foreground`} dateTime={record.updated_at}>
                        <span className={styles.dateLabel}>{t('Updated')}{' '}</span>
                        {new Date(record.updated_at).toLocaleDateString(i18n.language, { dateStyle: 'medium' })}
                      </time>
                    </span>
                    <ChevronRight aria-hidden className={`${styles.arrow} size-4 shrink-0 text-muted-foreground group-hover:text-foreground rtl:rotate-180`} />
                  </Link>
                </li>
              ))}
            </ul>
          </div>
          {selected && (
            <section className="min-w-0 space-y-5" aria-label={t('responsibilities.currentScope')}>
              {lifecycle.detailError && (
                <InlineAlert
                  tone="warning"
                  action={
                    <Button variant="secondary" onClick={lifecycle.retry}>
                      {t('responsibilities.retryRead')}
                    </Button>
                  }
                >
                  {t('responsibilities.' + lifecycle.detailError)}
                </InlineAlert>
              )}
              {!detail && !lifecycle.detailError && <Loading />}
              {detail && (
                <>
                  <header>
                    <h1 className="max-w-[34ch] break-words font-serif text-[1.75rem] font-semibold leading-tight tracking-tight sm:text-[2.125rem] [overflow-wrap:anywhere]">
                      {detail.scope.title}
                    </h1>
                    <p className="mt-2 text-xs text-muted-foreground">
                      {t('responsibilities.recordVersion', {
                        version: detail.record.record_version,
                      })}{' '}
                      ·{' '}
                      {t('responsibilities.scopeVersion', { version: detail.scope.scope_version })}
                    </p>
                    {source?.parent === selected && lifecycle.readCurrent && !lifecycle.loadingDetail && (
                      <>
                        <Link
                        href={scopedUrl('/chat/' + encodeURIComponent(source.conversation), gate.owner.workspace)}
                        prefetch={false}
                        className="inline-flex min-h-11 items-center gap-2 text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:underline"
                        onClick={event => void returnToConversation(event, source.conversation)}
                      >
                        {t('responsibilities.returnConversation')}
                        <ArrowUpRight aria-hidden className="size-4 shrink-0" />
                        </Link>
                        {sourceReadFailed === source.conversation && (
                          <p role="status" className="text-sm text-muted-foreground">{t('responsibilities.sourceReadFailed')}</p>
                        )}
                      </>
                    )}
                  </header>
                  {!fromInbox && <nav aria-label={t('responsibilities.detailNavigation')} className="flex min-w-0 flex-wrap gap-x-1 border-b border-border sm:gap-x-3">
                    {detailViews.map(section => {
                      const active = (computerFocus ? 'tools' : detailView) === section
                      return (
                        <Link
                          key={section}
                          href={href(selected, section === 'overview' ? undefined : section,
                            requestedTool ?? (computerFocus ? 'computer' : tools && uuid(intent) ? 'actions' : undefined))}
                          prefetch={false}
                          aria-current={active ? 'page' : undefined}
                          className={detailLinkClass}
                        >
                          {t(viewNames[section])}
                        </Link>
                      )
                    })}
                  </nav>}
                  {!lifecycle.readCurrent && (status === 'repairing' || status === 'stale') && (
                    <InlineAlert
                      tone="warning"
                      action={status === 'stale' && <Button variant="secondary" onClick={lifecycle.retry}>{t('responsibilities.retryRead')}</Button>}
                    >
                      {t(status === 'stale' ? 'responsibilities.stale' : 'responsibilities.reconciling')}
                    </InlineAlert>
                  )}
                  {overview && <div className="space-y-5">
                    <section className="space-y-4 border-b border-border pb-5">
                      <div className="space-y-1.5">
                        <h2 className={PAGE_SECTION_TITLE_CLASS}>{t('responsibilities.outcomeLabel')}</h2>
                        <p className="max-w-[68ch] whitespace-pre-wrap text-base leading-7 [overflow-wrap:anywhere]">{detail.scope.outcome}</p>
                      </div>
                      <div className="space-y-1.5">
                        <h3 className={PAGE_SECTION_TITLE_CLASS}>{t('responsibilities.criteriaGroup')}</h3>
                        <ul className="max-w-[72ch] list-disc space-y-1 ps-5 text-sm marker:text-muted-foreground">
                          {detail.scope.completion_criteria.map((criterion, i) => (
                            <li className="whitespace-pre-wrap ps-1 leading-6 [overflow-wrap:anywhere]" key={i}>{criterion}</li>
                          ))}
                        </ul>
                      </div>
                    </section>
                  <div role="status" className={`flex min-w-0 items-start gap-3 rounded-xl border px-4 py-3.5 ${detail.record.state === 'waiting' ? 'border-warning/20 bg-warning-surface text-warning-foreground' : 'border-border bg-muted/40'}`}>
                    <CirclePause aria-hidden className="mt-0.5 size-5 shrink-0 opacity-75" />
                    <div className="min-w-0 space-y-1">
                      <p className="text-sm font-semibold">{t('responsibilities.' + stateKey(detail.record))}</p>
                      <p className="max-w-[66ch] text-sm leading-5 opacity-90">{t(computerFocus
                        ? 'responsibilitiesComputer.parentTracking'
                        : detail.record.state === 'waiting' ? 'responsibilities.waitingExplanation' : 'responsibilities.noExecution')}</p>
                    </div>
                  </div>
                  {!gate.availability.read_only && (
                    <ResponsibilityControls
                      record={detail.record}
                      disabled={controlDisabled}
                      onChoose={op =>
                        op === 'revise'
                          ? setEditor({ base: detail, route })
                          : setConfirm({ route, value: { operation: op, record: detail.record } })
                      }
                    />
                  )}
                  </div>}
                  {computerFocus && <DesktopPlacement gate={gate} id={detail.record.responsibility_id} />}
                  {computerFocus && <ComputerSection
                    gate={gate}
                    record={detail.record}
                    writeDisabled={controlDisabled}
                    viewHref={href(selected)}
                    focused
                  />}
                  {tools && (
                    <section aria-label={t('responsibilities.toolsView')} className="space-y-4">
                      <div className="space-y-1">
                        <h2 className="font-serif text-xl font-semibold leading-tight">{t('responsibilities.evaluationToolsTitle')}</h2>
                        <p className="max-w-[66ch] text-sm leading-5 text-muted-foreground">{t('responsibilities.evaluationToolsDescription')}</p>
                      </div>
                      <div className="min-w-0">
                      <EvaluationTool kind="study" open={requestedTool === 'study'} onChoose={chooseTool}>
                        <U2Section gate={gate} record={detail.record}
                          readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail} startDisabled={controlDisabled} />
                      </EvaluationTool>
                      <EvaluationTool kind="planning" open={requestedTool === 'planning'} onChoose={chooseTool}>
                        <PlanningHandoffSection gate={gate} record={detail.record} expanded={requestedTool === 'planning'} />
                      </EvaluationTool>
                      <EvaluationTool kind="usage" open={requestedTool === 'usage'} onChoose={chooseTool}>
                        <AccountingSection gate={gate} record={detail.record} expanded={requestedTool === 'usage'} />
                      </EvaluationTool>
                      <EvaluationTool kind="actions" open={requestedTool === 'actions' || (toolParam === null && uuid(intent))} onChoose={chooseTool}>
                      <ExactReview
                        gate={gate}
                        record={detail.record}
                        readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                        initialIntent={uuid(intent) ? intent : undefined}
                      />
                      </EvaluationTool>
                      <EvaluationTool kind="routines" open={requestedTool === 'routines'} onChoose={chooseTool}>
                      <OccurrencesSection
                        gate={gate}
                        record={detail.record}
                        readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                        writeDisabled={controlDisabled}
                      />
                      </EvaluationTool>
                      <EvaluationTool kind="memory" open={requestedTool === 'memory'} onChoose={chooseTool}>
                      <MemorySection
                        gate={gate}
                        record={detail.record}
                        writeDisabled={
                          lifecycle.loadingDetail || lifecycle.busy || gate.availability.read_only
                        }
                      />
                      </EvaluationTool>
                      <EvaluationTool kind="computer" open={requestedTool === 'computer'} onChoose={chooseTool}>
                        {requestedTool === 'computer' && <DesktopPlacement gate={gate} id={detail.record.responsibility_id} />}
                        <ComputerSection gate={gate} record={detail.record} writeDisabled={controlDisabled} viewHref={href(selected, 'computer')} />
                      </EvaluationTool>
                      <EmptyEvaluationTools />
                      </div>
                    </section>
                  )}
                  {view === 'outputs' && (
                    <section className="space-y-3" aria-label={t('responsibilities.outputsView')}>
                    <p className="text-sm leading-5 text-muted-foreground">{t('responsibilities.evaluationOutputsDescription')}</p>
                    <U2Section
                      gate={gate}
                      record={detail.record}
                      evidenceRouteQuery={query.toString()}
                      readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                      startDisabled
                      showUnavailable
                    />
                    </section>
                  )}
                  {reviewFocus && (review ? (
                    <ExactReview gate={gate} record={detail.record} readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail} review={review} />
                  ) : <InlineAlert tone="warning">{t('responsibilitiesInbox.changedReview')}</InlineAlert>)}
                  {recoveryFocus && (recovery ? (
                    <ExactReview gate={gate} record={detail.record} readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail} review={recovery} />
                  ) : <InlineAlert tone="warning">{t('responsibilitiesInbox.changedOperation')}</InlineAlert>)}
                  {resultFocus && (result ? (
                    <OccurrencesSection gate={gate} record={detail.record} readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                      writeDisabled={controlDisabled} focus={result} />
                  ) : <InlineAlert tone="warning">{t('responsibilitiesInbox.selectedResultUnavailable')}</InlineAlert>)}
                  {view === 'activity' && (
                  <section className="space-y-4">
                    <h2 className="font-serif text-xl font-semibold leading-tight">{t('responsibilities.history')}</h2>
                    {!detail.history.length && (
                      <p className="text-sm">{t('responsibilities.historyEmpty')}</p>
                    )}
                    <ol className="ms-1.5 border-s border-border">
                      {detail.history.map(h => (
                        <li key={h.transition_seq} className="relative min-w-0 space-y-1 pb-5 ps-5 text-sm last:pb-0 before:absolute before:-start-[4.5px] before:top-1.5 before:size-2 before:rounded-full before:border before:border-muted-foreground before:bg-background first:before:bg-muted-foreground">
                          <p className="font-medium leading-5">
                            {historyKeys[h.reason]
                              ? t('responsibilities.' + historyKeys[h.reason])
                              : h.reason}
                          </p>
                          <div className="flex flex-wrap gap-x-3 text-xs text-muted-foreground">
                            <time className="tabular-nums" dateTime={h.committed_at}>
                              {new Date(h.committed_at).toLocaleString(i18n.language, { dateStyle: 'medium', timeStyle: 'medium' })}
                            </time>
                            <span>
                              {t('responsibilities.scopeVersion', { version: h.scope_version })}
                            </span>
                          </div>
                          {canReadOriginalReceipt(h) && (
                            <div className="space-y-1">
                              <Button variant="ghost" className="min-h-11 gap-2 px-1 text-primary"
                                disabled={!lifecycle.readCurrent || lifecycle.loadingDetail ||
                                  (lifecycle.originalReceipt?.commandId === h.command_id && lifecycle.originalReceipt.phase === 'checking')}
                                onClick={() => void lifecycle.readOriginalReceipt(h)}>
                                <ReceiptText aria-hidden className="size-4" />{t('responsibilities.openOriginalReceipt')}
                              </Button>
                              {lifecycle.originalReceipt?.commandId === h.command_id && lifecycle.readCurrent && (
                                <InlineAlert title={t(
                                  lifecycle.originalReceipt.phase === 'confirmed' ? 'responsibilities.originalReceiptConfirmed' :
                                  lifecycle.originalReceipt.phase === 'checking' ? 'responsibilities.checkReceipt' : 'responsibilities.receiptPending'
                                )}>
                                  <code className="break-all text-xs">{h.command_id}</code>
                                </InlineAlert>
                              )}
                            </div>
                          )}
                        </li>
                      ))}
                    </ol>
                    {detail.history_next_before && (
                      <Button
                        variant="secondary"
                        disabled={lifecycle.loadingDetail}
                        onClick={lifecycle.older}
                      >
                        {t('Load more')}
                      </Button>
                    )}
                  </section>
                  )}
                </>
              )}
            </section>
          )}
        </div>
      )}
      {editor && editor.route === route && (
        <ResponsibilityForm
          initial={editor.base}
          latest={detail}
          lifecycle={lifecycle}
          availability={gate.availability}
          ownerAccount={ownerAccount}
          disabled={editor.base ? controlDisabled : admitDisabled}
          reference={editor.reference}
          onClose={closeEditor}
          onApplied={id => {
            if (gate.current() && window.location.pathname === '/responsibilities' && editorRoute(window.location.search) === editor.route) {
              if (editor.reference?.sessionId) setSource({ parent: id, conversation: editor.reference.sessionId })
              closeEditor()
              router.push(href(id, editor.reference ? 'overview' : undefined))
            }
          }}
        />
      )}
      {confirm && confirm.route === route && confirm.value.record.responsibility_id === selected && (
        <ConfirmControl
          confirmation={confirm.value}
          latest={detail?.record ?? null}
          lifecycle={lifecycle}
          disabled={controlDisabled}
          onClose={closeConfirm}
        />
      )}
    </FeaturePage>
  )
}
export default function ResponsibilitiesPage() {
  const auth = useAuthStatus()
  const query = useSearchParams()
  const workspace = query.get('dt_workspace') ?? query.get('workspace') ?? ''
  const scope = useStudyReviewScope(workspace, auth)
  const target = reviewTarget(query)
  const guided = query.get('guided') === '1'
  const researchTarget = researchConnectionTarget(query)
  const resultAccess = useStudyReviewAvailability(workspace, auth, (target !== null && !guided) || researchTarget !== null)
  if (query.has('research_connection')) return <ResearchConnectionResult key={JSON.stringify([researchTarget, workspace, scope?.principal])}
    scope={scope} target={researchTarget} workspace={workspace} checking={auth.loading}
    canWrite={resultAccess?.canPrepare === true && resultAccess.researchEnabled === true} />
  if (query.has('study_review')) {
    if (guided) return <GuidedReviewPage key={JSON.stringify([target, workspace, scope?.principal])}
      scope={scope} target={target} workspace={workspace} checking={auth.loading} />
    return <StudyReviewResultPage key={JSON.stringify([target, workspace, scope?.principal])} scope={scope} target={target}
      workspace={workspace} section={reviewSection(query.get('section'))} checking={auth.loading} canWrite={resultAccess?.canPrepare === true} />
  }
  return <ResponsibilitiesHome auth={auth} workspace={workspace}
    inbox={query.get('view') === 'inbox' && !query.get('responsibility')} filter={query.get('filter')} />
}

function ResponsibilitiesHome({ auth, workspace, inbox, filter }: { auth: AuthStatusState; workspace: string; inbox: boolean; filter: string | null }) {
  const query = useSearchParams()
  const access = useAvailability(auth, workspace)
  const studyReviewScope = useStudyReviewAvailability(workspace, auth, inbox)
  const scope = useStudyReviewScope(workspace, auth)
  const offers = useLearningOffers(workspace, inbox ? scope?.principal : null)
  const { t } = useTranslation()
  if (inbox && filter === 'offers') return <LearningOffersPage key={JSON.stringify([workspace, scope?.principal])}
    workspace={workspace} controller={offers} nativeInbox={!!access.qualified} reviewInbox={!!studyReviewScope} checking={auth.loading}
    reviewScope={scope} canPrepareReview={studyReviewScope?.canPrepare === true}
    prepareOffer={query.has('prepare_offer') ? offerReviewTarget(query) : undefined} />
  const showOffers = offers.view.kind === 'ready'
  if (access.qualified)
    return (
      <Workspace
        gate={access.qualified}
        studyReviewScope={studyReviewScope}
        showOffers={showOffers}
        ownerAccount={
          (access.qualified.availability.principal_id === auth.userId ? auth.username?.trim() : undefined) ||
          access.qualified.availability.principal_id!
        }
        key={JSON.stringify([access.qualified.owner, access.qualified.availability.store_epoch])}
      />
    )
  if (studyReviewScope) return <StudyReviewInboxPage scope={studyReviewScope} filter={filter === 'reconciliation' ? 'commands' : 'ready'}
    showOffers={showOffers} />
  if (showOffers) return <LearningOffersPage key={JSON.stringify([workspace, scope?.principal])} workspace={workspace} controller={offers} />
  return (
    <FeaturePage>
      <PageHeader title={t('responsibilities.title')} />
      {auth.loading || access.status === 'loading' ? (
        <Loading checkingAccess />
      ) : (
        <EmptyState
          title={t(
            access.status === 'unknown' ? 'responsibilities.accessCheckFailed' :
            access.status === 'denied' ? 'responsibilities.accessDeniedTitle' :
            access.workspaceUnavailable ? 'Workspace unavailable' : 'responsibilities.unavailableTitle'
          )}
          description={t(
            access.evaluationRuntimeRequired
              ? 'responsibilities.evaluationRuntimeRequired'
              : access.expired
              ? 'responsibilities.expiredProfile'
              : access.status === 'unknown'
                ? 'responsibilities.availabilityUnknown'
                : access.status === 'denied'
                  ? 'responsibilities.accessDeniedDescription'
                : 'responsibilities.unavailableDescription'
          )}
          action={
            <Button variant="secondary" onClick={access.retry}>
              {t('responsibilities.retryRead')}
            </Button>
          }
        />
      )}
    </FeaturePage>
  )
}
