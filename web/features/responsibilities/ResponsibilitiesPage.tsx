'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import dynamic from 'next/dynamic'
import { useRouter, useSearchParams } from 'next/navigation'
import { useTranslation } from 'react-i18next'
import type { SchemaResponsibilityDetail } from '@/contracts/generated/api'
import { FeaturePage, PageHeader, PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { WorkspaceScopeLabel } from '@/components/workspaces/WorkspaceScopeLabel'
import { useAuthStatus } from '@/hooks/useAuthStatus'
import { takeResponsibilityDraft, type ResponsibilityDraftReference } from '@/lib/responsibility-draft'
import { scopedUrl } from '@/lib/workspace-scope'
import { Button, EmptyState, InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import { ConfirmControl, ResponsibilityControls, type Confirmation } from './ResponsibilityControls'
import { AccountingSection } from './AccountingSection'
import { PlanningHandoffSection } from './PlanningHandoffSection'
import { ResponsibilityForm } from './ResponsibilityForm'
import { useAvailability, type Qualified } from './useAvailability'
import { useLifecycle } from './useLifecycle'
import { uuid, type Summary } from './model'

const EffectsSection = dynamic(() => import('./EffectsSection'))
const ExactReview = dynamic(() => import('./EffectsSection').then(module => module.EffectsSection))
const OccurrencesSection = dynamic(() => import('./OccurrencesSection'))
const MemorySection = dynamic(() => import('./MemorySection'))
const ComputerSection = dynamic(() => import('./ComputerSection'))
const U2Section = dynamic(() => import('./U2Section'))
const Inbox = dynamic(() => import('./Inbox'))
const detailViews = ['overview', 'activity', 'outputs', 'tools'] as const
type DetailView = (typeof detailViews)[number] | 'computer'
const viewNames = {
  overview: 'responsibilities.overviewView',
  activity: 'responsibilities.activityView',
  outputs: 'responsibilities.outputsView',
  tools: 'responsibilities.toolsView',
} as const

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
function Loading() {
  const { t } = useTranslation()
  return (
    <div role="status">
      <span className="sr-only">{t('responsibilities.loading')}</span>
      <Skeleton className="mb-2 h-5 w-48" />
      <Skeleton className="h-4 w-32" />
    </div>
  )
}
type Editor = {
  base: SchemaResponsibilityDetail | null
  selection: string | null
  reference?: ResponsibilityDraftReference | null
}
function Workspace({ gate }: { gate: Qualified }) {
  const { t, i18n } = useTranslation()
  const router = useRouter(),
    query = useSearchParams(),
    selected = query.get('responsibility'),
    draftHint = query.get('draft')
  const view = query.get('view')
  const computerFocus = view === 'computer'
  const inboxOpen = !selected && view === 'inbox'
  const reviewFocus = view === 'review'
  const resultFocus = view === 'result'
  const fromInbox = reviewFocus || resultFocus
  const overview = view !== 'activity' && view !== 'outputs' && !fromInbox
  const tools = overview && view !== 'overview'
  const inboxFrom = query.get('inbox_from')
  const inboxFilter = query.get('filter') === 'results' ? 'results' : query.get('filter') === 'reconciliation' ? 'reconciliation' : 'decisions'
  const acknowledged = inboxFilter === 'results' && query.get('acknowledged') === '1'
  const inboxRoute = '/responsibilities?view=inbox' + (inboxFrom === 'acknowledged'
    ? '&filter=results&acknowledged=1' : inboxFrom === 'results' ? '&filter=results' : '')
  const inboxHref = scopedUrl(inboxRoute, gate.owner.workspace)
  const intent = query.get('intent'), action = query.get('action'), approval = query.get('approval')
  const rawRevision = query.get('revision') ?? ''
  const revision = /^[1-9]\d*$/.test(rawRevision) ? Number(rawRevision) : 0
  const review = reviewFocus && uuid(intent) && uuid(action) && uuid(approval) && Number.isSafeInteger(revision) && revision > 0
    ? { intent, action, approval, revision } : undefined
  const occurrence = query.get('occurrence'), inboxNotice = query.get('notice')
  const result = resultFocus && uuid(occurrence) && uuid(inboxNotice) ? { occurrence, notice: inboxNotice } : undefined
  const lifecycle = useLifecycle(gate, selected)
  const { cut, status, notice } = lifecycle
  const [editor, setEditor] = useState<Editor | null>(null)
  const [confirm, setConfirm] = useState<Confirmation | null>(null)
  const handledDraft = useRef<string | null>(null)
  const [source, setSource] = useState<{ parent: string; conversation: string } | null>(null)
  const closeEditor = useCallback(() => setEditor(null), [])
  const closeConfirm = useCallback(() => setConfirm(null), [])
  const href = (id: string | null, selectedView?: DetailView) =>
    scopedUrl(
      id ? '/responsibilities?responsibility=' + encodeURIComponent(id) + (selectedView ? '&view=' + selectedView : '') : '/responsibilities',
      gate.owner.workspace
    )
  const detail = lifecycle.detail?.record.responsibility_id === selected ? lifecycle.detail : null
  const baseDisabled =
    !lifecycle.readCurrent ||
    lifecycle.busy ||
    gate.availability.read_only ||
    lifecycle.storageFailed
  const controlDisabled =
    baseDisabled || lifecycle.loadingDetail || lifecycle.pending.some(p => p.target_id === selected)
  const admitDisabled = baseDisabled || lifecycle.pending.some(p => p.operation === 'admit')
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
      setEditor({ base: null, selection: null, reference })
    })
    return () => { cancelled = true }
  }, [admitDisabled, draftHint, gate, inboxOpen, selected])
  return (
    <FeaturePage>
      <PageHeader
        title={t('responsibilities.title')}
        description={t('responsibilities.intro')}
        meta={<span className="max-w-full text-xs text-muted-foreground [overflow-wrap:anywhere]"><WorkspaceScopeLabel workspace={gate.owner.workspace} /></span>}
        action={
          !gate.availability.read_only && !inboxOpen && (
            <Button
              disabled={admitDisabled}
              onClick={() => setEditor({ base: null, selection: selected })}
            >
              {t('responsibilities.new')}
            </Button>
          )
        }
      />
      <nav aria-label={t('responsibilitiesInbox.navigation')} className="mb-4 flex min-w-0 flex-wrap gap-x-4 border-b border-border">
        {[
          { label: t('responsibilities.title'), target: href(null), active: !inboxOpen && !fromInbox },
          { label: t('responsibilitiesInbox.title'), target: inboxHref, active: inboxOpen || fromInbox },
        ].map(entry => (
          <Link key={entry.target} href={entry.target} prefetch={false} aria-current={entry.active ? 'page' : undefined}
            className="inline-flex min-h-11 items-center border-b-2 border-transparent text-sm font-medium text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring aria-[current=page]:border-primary aria-[current=page]:text-foreground">
            {entry.label}
          </Link>
        ))}
      </nav>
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
        {notice && notice !== 'receiptPending' && (
          <InlineAlert tone={notice === 'accepted' ? 'success' : 'warning'}>
            {t('responsibilities.' + (notice === 'accepted' ? 'trackingAccepted' : notice))}
          </InlineAlert>
        )}
        {!inboxOpen && lifecycle.pending.map(p => (
          <InlineAlert
            key={p.command_id}
            tone="warning"
            action={
              <Button
                variant="secondary"
                disabled={lifecycle.busy}
                onClick={() => void lifecycle.recover(p.command_id)}
              >
                {t('responsibilities.checkReceipt')}
              </Button>
            }
          >
            {t(p.operation === 'admit' ? 'responsibilities.checkingAcceptance' : 'responsibilities.receiptPending')}{' '}
            <span className="break-all text-xs">{p.command_id}</span>
          </InlineAlert>
        ))}
        {lifecycle.storageFailed && (
          <Button variant="secondary" onClick={() => void lifecycle.recover()}>
            {t('responsibilities.retryRead')}
          </Button>
        )}
      </div>
      {inboxOpen && <Inbox key={inboxFilter + ':' + acknowledged} gate={gate} lifecycle={lifecycle}
        initialFilter={inboxFilter} initialHistory={acknowledged} />}
      {!inboxOpen && !cut && status !== 'stale' && <Loading />}
      {!inboxOpen && cut && (
        <div
          className={
            selected ? 'grid min-w-0 gap-6 lg:grid-cols-[minmax(12rem,1fr)_minmax(0,2fr)]' : ''
          }
        >
          <div className={selected ? 'hidden min-w-0 lg:block' : 'min-w-0'}>
            {!cut.records.length && (
              <EmptyState
                title={t('responsibilities.emptyTitle')}
                description={t('responsibilities.emptyDescription')}
              />
            )}
            <ul className="divide-y divide-border">
              {cut.records.map(record => (
                <li key={record.responsibility_id}>
                  <Link
                    href={href(record.responsibility_id)}
                    prefetch={false}
                    aria-current={record.responsibility_id === selected ? 'page' : undefined}
                    aria-label={t('responsibilities.openDetail', { title: record.title })}
                      className="flex min-h-14 flex-wrap items-center justify-between gap-x-3 gap-y-1 rounded-md px-3 py-3 text-sm hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring aria-[current=page]:bg-muted"
                  >
                    <span className="min-w-0 space-y-1 [overflow-wrap:anywhere]">
                      <span className="block font-medium">{record.title}</span>
                      <time className="block text-xs text-muted-foreground" dateTime={record.updated_at}>
                        {t('responsibilities.updatedAt', { date: new Date(record.updated_at).toLocaleDateString(i18n.language) })}
                      </time>
                    </span>
                    <StatusChip>{t('responsibilities.' + stateKey(record))}</StatusChip>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
          {selected && (
            <section className="min-w-0 space-y-5" aria-label={t('responsibilities.currentScope')}>
              <Link
                href={fromInbox ? inboxHref : href(null)}
                prefetch={false}
                className="inline-block py-2 text-sm underline underline-offset-4"
              >
                {t(fromInbox ? 'responsibilitiesInbox.backToInbox' : 'responsibilities.backToList')}
              </Link>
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
                    <h2 className="break-words font-serif text-2xl font-semibold leading-tight [overflow-wrap:anywhere]">
                      {detail.scope.title}
                    </h2>
                    <p className="mt-2 text-xs text-muted-foreground">
                      {t('responsibilities.recordVersion', {
                        version: detail.record.record_version,
                      })}{' '}
                      ·{' '}
                      {t('responsibilities.scopeVersion', { version: detail.scope.scope_version })}
                    </p>
                    {source?.parent === selected && lifecycle.readCurrent && (
                      <Link
                        href={scopedUrl('/chat/' + encodeURIComponent(source.conversation), gate.owner.workspace)}
                        prefetch={false}
                        className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4"
                        onClick={event => { if (!gate.current()) event.preventDefault() }}
                      >
                        {t('responsibilities.returnConversation')}
                      </Link>
                    )}
                  </header>
                  {!fromInbox && <nav aria-label={t('responsibilities.detailNavigation')} className="flex flex-wrap gap-x-4 border-b border-border">
                    {detailViews.map(section => {
                      const active = (tools ? 'tools' : view) === section
                      return (
                        <Link
                          key={section}
                          href={href(selected, section === 'tools' ? undefined : section)}
                          prefetch={false}
                          aria-current={active ? 'page' : undefined}
                          className="inline-flex min-h-11 items-center border-b-2 border-transparent text-sm font-medium text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring aria-[current=page]:border-primary aria-[current=page]:text-foreground"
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
                  <InlineAlert title={t('responsibilities.' + stateKey(detail.record))}>
                    {t(
                      detail.record.state === 'waiting'
                        ? computerFocus
                          ? 'responsibilitiesComputer.parentTracking'
                          : 'responsibilities.waitingExplanation'
                        : 'responsibilities.noExecution'
                    )}
                  </InlineAlert>
                  {overview && <>
                  <div className="space-y-2">
                    <h3 className={PAGE_SECTION_TITLE_CLASS}>
                      {t('responsibilities.outcomeLabel')}
                    </h3>
                    <p className="max-w-[70ch] whitespace-pre-wrap text-sm leading-6 [overflow-wrap:anywhere]">
                      {detail.scope.outcome}
                    </p>
                  </div>
                  <div className="space-y-2">
                    <h3 className={PAGE_SECTION_TITLE_CLASS}>
                      {t('responsibilities.criteriaGroup')}
                    </h3>
                    <ul className="list-disc space-y-1 pl-5 text-sm">
                      {detail.scope.completion_criteria.map((criterion, i) => (
                        <li className="whitespace-pre-wrap [overflow-wrap:anywhere]" key={i}>
                          {criterion}
                        </li>
                      ))}
                    </ul>
                  </div>
                  {!gate.availability.read_only && (
                    <ResponsibilityControls
                      record={detail.record}
                      disabled={controlDisabled}
                      onChoose={op =>
                        op === 'revise'
                          ? setEditor({ base: detail, selection: selected })
                          : setConfirm({ operation: op, record: detail.record })
                      }
                    />
                  )}
                  {tools && <ComputerSection
                    gate={gate}
                    record={detail.record}
                    writeDisabled={controlDisabled}
                    viewHref={computerFocus ? href(selected) : href(selected, 'computer')}
                    focused={computerFocus}
                  />}
                  {tools && !computerFocus && (
                    <>
                      <PlanningHandoffSection gate={gate} record={detail.record} />
                      <AccountingSection gate={gate} record={detail.record} />
                      <EffectsSection
                        gate={gate}
                        record={detail.record}
                        readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                        startDisabled={controlDisabled}
                      />
                      <OccurrencesSection
                        gate={gate}
                        record={detail.record}
                        readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                        writeDisabled={controlDisabled}
                      />
                      <MemorySection
                        gate={gate}
                        record={detail.record}
                        writeDisabled={
                          lifecycle.loadingDetail || lifecycle.busy || gate.availability.read_only
                        }
                      />
                    </>
                  )}
                  </>}
                  {view === 'outputs' && (
                    <U2Section
                      gate={gate}
                      record={detail.record}
                      readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                      startDisabled
                      showUnavailable
                    />
                  )}
                  {reviewFocus && (review ? (
                    <ExactReview gate={gate} record={detail.record} readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail} review={review} />
                  ) : <InlineAlert tone="warning">{t('responsibilitiesInbox.changedReview')}</InlineAlert>)}
                  {resultFocus && (result ? (
                    <OccurrencesSection gate={gate} record={detail.record} readCurrent={lifecycle.readCurrent && !lifecycle.loadingDetail}
                      writeDisabled={controlDisabled} focus={result} />
                  ) : <InlineAlert tone="warning">{t('responsibilitiesInbox.selectedResultUnavailable')}</InlineAlert>)}
                  {!fromInbox && view !== 'outputs' && view !== 'overview' && (
                  <section className="space-y-2">
                    <h3 className={PAGE_SECTION_TITLE_CLASS}>{t('responsibilities.history')}</h3>
                    {!detail.history.length && (
                      <p className="text-sm">{t('responsibilities.historyEmpty')}</p>
                    )}
                    <ol className="divide-y divide-border">
                      {detail.history.map(h => (
                        <li key={h.transition_seq} className="space-y-1 py-3 text-sm">
                          <p>
                            {historyKeys[h.reason]
                              ? t('responsibilities.' + historyKeys[h.reason])
                              : h.reason}
                          </p>
                          <div className="flex flex-wrap gap-x-3 text-xs text-muted-foreground">
                            <span>
                              {t('responsibilities.scopeVersion', { version: h.scope_version })}
                            </span>
                            <time dateTime={h.committed_at}>
                              {new Date(h.committed_at).toLocaleString(i18n.language)}
                            </time>
                          </div>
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
      {editor && editor.selection === selected && (
        <ResponsibilityForm
          initial={editor.base}
          latest={detail}
          lifecycle={lifecycle}
          availability={gate.availability}
          disabled={editor.base ? controlDisabled : admitDisabled}
          reference={editor.reference}
          onClose={closeEditor}
          onApplied={id => {
            if (gate.current()) {
              if (editor.reference) setSource({ parent: id, conversation: editor.reference.sessionId })
              closeEditor()
              router.push(href(id, editor.reference ? 'overview' : undefined))
            }
          }}
        />
      )}
      {confirm && confirm.record.responsibility_id === selected && (
        <ConfirmControl
          confirmation={confirm}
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
  const auth = useAuthStatus(),
    access = useAvailability(auth),
    { t } = useTranslation()
  if (access.qualified)
    return (
      <Workspace
        gate={access.qualified}
        key={JSON.stringify([access.qualified.owner, access.qualified.availability.store_epoch])}
      />
    )
  return (
    <FeaturePage>
      <PageHeader title={t('responsibilities.title')} />
      {auth.loading || access.status === 'loading' ? (
        <Loading />
      ) : (
        <EmptyState
          title={t('responsibilities.unavailableTitle')}
          description={t(
            access.expired
              ? 'responsibilities.expiredProfile'
              : access.status === 'unknown'
                ? 'responsibilities.availabilityUnknown'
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
