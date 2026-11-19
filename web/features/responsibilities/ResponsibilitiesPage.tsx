'use client'
import { useCallback, useState } from 'react'
import Link from 'next/link'
import dynamic from 'next/dynamic'
import { useRouter, useSearchParams } from 'next/navigation'
import { useTranslation } from 'react-i18next'
import type { SchemaResponsibilityDetail } from '@/contracts/generated/api'
import { FeaturePage, PageHeader, PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { useAuthStatus } from '@/hooks/useAuthStatus'
import { scopedUrl } from '@/lib/workspace-scope'
import { Button, EmptyState, InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import { ConfirmControl, ResponsibilityControls, type Confirmation } from './ResponsibilityControls'
import { AccountingSection } from './AccountingSection'
import { PlanningHandoffSection } from './PlanningHandoffSection'
import { ResponsibilityForm } from './ResponsibilityForm'
import { useAvailability, type Qualified } from './useAvailability'
import { useLifecycle } from './useLifecycle'
import type { Summary } from './model'

const EffectsSection = dynamic(() => import('./EffectsSection'))
const OccurrencesSection = dynamic(() => import('./OccurrencesSection'))
const MemorySection = dynamic(() => import('./MemorySection'))
const ComputerSection = dynamic(() => import('./ComputerSection'))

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
type Editor = { base: SchemaResponsibilityDetail | null; selection: string | null }
function Workspace({ gate }: { gate: Qualified }) {
  const { t, i18n } = useTranslation()
  const router = useRouter(),
    query = useSearchParams(),
    selected = query.get('responsibility'),
    computerFocus = query.get('view') === 'computer'
  const lifecycle = useLifecycle(gate, selected)
  const { cut, status, notice } = lifecycle
  const [editor, setEditor] = useState<Editor | null>(null)
  const [confirm, setConfirm] = useState<Confirmation | null>(null)
  const closeEditor = useCallback(() => setEditor(null), [])
  const closeConfirm = useCallback(() => setConfirm(null), [])
  const href = (id: string | null) =>
    scopedUrl(
      id ? '/responsibilities?responsibility=' + encodeURIComponent(id) : '/responsibilities',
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
  return (
    <FeaturePage>
      <PageHeader
        title={t('responsibilities.title')}
        description={t('responsibilities.intro')}
        action={
          !gate.availability.read_only && (
            <Button
              disabled={admitDisabled}
              onClick={() => setEditor({ base: null, selection: selected })}
            >
              {t('responsibilities.new')}
            </Button>
          )
        }
      />
      <div className="mb-4 space-y-2">
        {gate.availability.read_only && (
          <InlineAlert>{t('responsibilities.inspectionOnly')}</InlineAlert>
        )}
        {(status === 'repairing' || status === 'stale') && (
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
        {notice && (
          <InlineAlert tone={notice === 'accepted' ? 'success' : 'warning'}>
            {t('responsibilities.' + notice)}
          </InlineAlert>
        )}
        {lifecycle.pending.map(p => (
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
            {t('responsibilities.receiptPending')}{' '}
            <span className="break-all text-xs">{p.command_id}</span>
          </InlineAlert>
        ))}
        {lifecycle.storageFailed && (
          <Button variant="secondary" onClick={() => void lifecycle.recover()}>
            {t('responsibilities.retryRead')}
          </Button>
        )}
      </div>
      {!cut && status !== 'stale' && <Loading />}
      {cut && (
        <div
          className={
            selected ? 'grid min-w-0 gap-6 lg:grid-cols-[minmax(12rem,1fr)_minmax(0,2fr)]' : ''
          }
        >
          <div className="min-w-0">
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
                    className="flex min-h-12 flex-wrap items-center justify-between gap-x-3 gap-y-1 rounded-md px-2 py-3 text-sm hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring aria-[current=page]:bg-muted"
                  >
                    <span className="min-w-0 break-words font-medium [overflow-wrap:anywhere]">
                      {record.title}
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
                href={href(null)}
                prefetch={false}
                className="inline-block py-2 text-sm underline underline-offset-4"
              >
                {t('responsibilities.backToList')}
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
                    <h2 className="break-words font-serif text-xl font-semibold [overflow-wrap:anywhere]">
                      {detail.scope.title}
                    </h2>
                    <p className="mt-2 text-xs text-muted-foreground">
                      {t('responsibilities.recordVersion', {
                        version: detail.record.record_version,
                      })}{' '}
                      ·{' '}
                      {t('responsibilities.scopeVersion', { version: detail.scope.scope_version })}
                    </p>
                  </header>
                  <InlineAlert title={t('responsibilities.' + stateKey(detail.record))}>
                    {t(
                      detail.record.state === 'waiting'
                        ? computerFocus
                          ? 'responsibilitiesComputer.parentTracking'
                          : 'responsibilities.waitingExplanation'
                        : 'responsibilities.noExecution'
                    )}
                  </InlineAlert>
                  <div className="space-y-2">
                    <h3 className={PAGE_SECTION_TITLE_CLASS}>
                      {t('responsibilities.outcomeLabel')}
                    </h3>
                    <p className="whitespace-pre-wrap break-words text-sm">
                      {detail.scope.outcome}
                    </p>
                  </div>
                  <div className="space-y-2">
                    <h3 className={PAGE_SECTION_TITLE_CLASS}>
                      {t('responsibilities.criteriaGroup')}
                    </h3>
                    <ul className="list-disc space-y-1 pl-5 text-sm">
                      {detail.scope.completion_criteria.map((criterion, i) => (
                        <li className="whitespace-pre-wrap break-words" key={i}>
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
                  <ComputerSection
                    gate={gate}
                    record={detail.record}
                    writeDisabled={controlDisabled}
                    viewHref={computerFocus ? href(selected) : href(selected) + '&view=computer'}
                    focused={computerFocus}
                  />
                  {!computerFocus && (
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
          onClose={closeEditor}
          onApplied={id => {
            if (gate.current()) {
              closeEditor()
              router.push(href(id))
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
