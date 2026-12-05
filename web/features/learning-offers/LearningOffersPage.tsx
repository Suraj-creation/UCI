'use client'

import { useEffect, useId, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useTranslation } from 'react-i18next'
import { Settings2 } from 'lucide-react'
import { FeaturePage, PageHeader } from '@/components/layout/FeaturePage'
import { WorkspaceScopeLabel } from '@/components/workspaces/WorkspaceScopeLabel'
import { scopedUrl } from '@/lib/workspace-scope'
import { Button, InlineAlert, StatusChip } from '@/shared/ui'
import OfferReviewBrief from '@/features/study-review/OfferReviewBrief'
import type { OfferReviewTarget, ReviewScope } from '@/features/study-review/model'
import { OfferCard, OfferDate } from './OfferCard'
import { OffersFeedback } from './LearningOfferPreview'
import { OfferPreferencesForm } from './OfferPreferencesForm'
import { offersInboxHref, type OfferHistory, type OfferSourceCheck } from './model'
import type { LearningOfferController } from './useLearningOffers'

const tabClass = 'inline-flex min-h-11 min-w-0 items-center justify-center rounded-lg px-1 text-center text-sm font-medium leading-tight [overflow-wrap:anywhere] hover:bg-muted aria-[current=page]:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:px-3'
const historyReasons = new Set([
  'shadow', 'holdout', 'quiet_hours', 'daily_cap', 'duplicate_objective', 'available', 'snooze_hour',
  'snooze_tomorrow', 'dismissed', 'already_know', 'wrong_topic', 'stopped_kind', 'opened', 'undone', 'stale',
])

function SourceChecks({ sources, timezone }: { sources: OfferSourceCheck[]; timezone: string }) {
  const { t } = useTranslation()
  if (!sources.length) return null
  return <section aria-label={t('learningOffers.sourceChecks')} className="space-y-1">
    <h3 className="text-sm font-medium">{t('learningOffers.sourceChecks')}</h3>
    <ul className="flex flex-wrap gap-x-5 gap-y-1.5">
      {sources.map(source => <li key={source.kind} className="min-w-0 text-sm text-muted-foreground">
        <span className={source.status === 'unavailable' ? 'font-medium text-foreground' : ''}>
          {t('learningOffers.check.' + source.status, { source: t('learningOffers.source.' + source.kind) })}
        </span>
        {source.checked_at !== null && <>{' · '}<OfferDate value={source.checked_at} timezone={timezone} /></>}
      </li>)}
    </ul>
  </section>
}

function History({ entries, timezone, controller }: {
  entries: OfferHistory[]; timezone: string; controller: LearningOfferController
}) {
  const { t } = useTranslation()
  const heading = useId()
  const [offset, setOffset] = useState(8)
  if (!entries.length) return null
  return <section aria-labelledby={heading} className="space-y-2">
    <h3 id={heading} className="font-serif text-lg font-semibold">{t('learningOffers.history')}</h3>
    <ul className="divide-y divide-border rounded-xl border border-border bg-card px-3.5 sm:px-4">
      {entries.slice(0, offset).map(entry => <li key={entry.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
        <div className="min-w-0 flex-1 basis-44 [overflow-wrap:anywhere]">
          <p className="text-sm font-medium">{entry.title || t('learningOffers.source.' + entry.kind)}</p>
          <p className="text-xs leading-5 text-muted-foreground">
            {t('learningOffers.historyReason.' + (historyReasons.has(entry.reason) ? entry.reason : 'saved'))}
            {' · '}<OfferDate value={entry.at} timezone={timezone} />
          </p>
        </div>
        {entry.undo_version !== null && <Button variant="secondary" className="min-h-11" disabled={controller.busy}
          onClick={() => void controller.act(entry.offer_id, entry.undo_version!, 'undo')}>{t('learningOffers.undo')}</Button>}
      </li>)}
    </ul>
    {offset < entries.length && <Button variant="ghost" className="min-h-11"
      onClick={() => setOffset(previous => previous + 8)}>{t('learningOffers.moreHistory')}</Button>}
  </section>
}

export default function LearningOffersPage({
  workspace, controller, nativeInbox = false, reviewInbox = false, checking = false,
  reviewScope, canPrepareReview, prepareOffer,
}: {
  workspace: string; controller: LearningOfferController; nativeInbox?: boolean; reviewInbox?: boolean; checking?: boolean
  reviewScope?: ReviewScope | null; canPrepareReview?: boolean; prepareOffer?: OfferReviewTarget | null
}) {
  const { t } = useTranslation()
  const router = useRouter()
  const settingsId = useId()
  const settingsButton = useRef<HTMLButtonElement>(null)
  const inboxTitle = useRef<HTMLSpanElement>(null)
  const offersRegion = useRef<HTMLDivElement>(null)
  const returnOffer = useRef<string | null>(null)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const { view, busy, save, act, feedback } = controller
  const data = view.kind === 'ready' ? view.data : null
  const showOffers = data?.phase === 'visible' && data.preferences.enabled
  const current = showOffers ? data.items.filter(item => item.status === 'available') : []
  const snoozed = showOffers ? data.items.filter(item => item.status === 'snoozed') : []
  const history = data?.history.filter(entry => data.phase === 'visible' || !['proposed', 'suppressed'].includes(entry.status)) ?? []
  const home = '/responsibilities?view=inbox'
  const briefOpen = prepareOffer !== undefined
  useEffect(() => {
    if (briefOpen || view.kind === 'loading' || returnOffer.current === null) return
    const id = returnOffer.current
    const frame = requestAnimationFrame(() => {
      returnOffer.current = null
      const trigger = offersRegion.current?.querySelector<HTMLElement>('[data-prepare-offer="' + id + '"]')
      const destination = trigger ?? settingsButton.current ?? inboxTitle.current
      destination?.focus({ preventScroll: true })
    })
    return () => cancelAnimationFrame(frame)
  }, [briefOpen, view.kind])
  return <FeaturePage>
    <PageHeader title={<span ref={inboxTitle} tabIndex={-1}>{t('responsibilitiesInbox.title')}</span>}
      meta={<span className="text-xs text-muted-foreground [overflow-wrap:anywhere]"><WorkspaceScopeLabel workspace={workspace} /></span>} />
    <nav aria-label={t('responsibilitiesInbox.filter')} className="mb-4 grid min-w-0 grid-cols-[repeat(auto-fit,minmax(min(100%,4.25rem),1fr))] gap-0.5 border-b border-border pb-2 sm:flex sm:flex-wrap sm:gap-1">
      {nativeInbox && <Link className={tabClass} href={scopedUrl(home, workspace)} prefetch={false}>{t('responsibilitiesInbox.decisions')}</Link>}
      {(nativeInbox || reviewInbox) && <>
        <Link className={tabClass} href={scopedUrl(home + '&filter=results', workspace)} prefetch={false}>
          {t(nativeInbox ? 'responsibilitiesInbox.results' : 'studyReview.ready')}
        </Link>
        <Link className={tabClass} href={scopedUrl(home + '&filter=reconciliation', workspace)} prefetch={false}>{t('responsibilitiesInbox.reconciliation')}</Link>
      </>}
      {data && <Link className={tabClass} href={offersInboxHref(workspace)} prefetch={false} aria-current="page">{t('learningOffers.tab')}</Link>}
    </nav>
    {(checking || view.kind === 'loading') && <p role="status" className="text-sm text-muted-foreground">{t('learningOffers.loading')}</p>}
    {!checking && view.kind === 'unavailable' && <p role="status" className="text-sm text-muted-foreground">{t('learningOffers.unavailable')}</p>}
    {view.kind === 'error' && <InlineAlert tone="warning" action={<Button variant="secondary" onClick={controller.refresh}>
      {t('learningOffers.retry')}
    </Button>}>{t('learningOffers.readError')}</InlineAlert>}
    {data && <div ref={offersRegion} className="max-w-4xl space-y-5">
      <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
        <div className="min-w-0 space-y-1">
          <h2 className="font-serif text-xl font-semibold tracking-tight sm:text-2xl">{t('learningOffers.title')}</h2>
          {data.phase !== 'visible' && <StatusChip tone="neutral">{t('learningOffers.mode.' + data.phase)}</StatusChip>}
        </div>
        <Button ref={settingsButton} variant="secondary" className="min-h-11" aria-label={t('learningOffers.settings')} aria-expanded={settingsOpen}
          aria-controls={settingsId} onClick={() => setSettingsOpen(open => !open)}>
          <Settings2 size={16} aria-hidden /><span className="sm:hidden">{t('Settings')}</span><span className="hidden sm:inline">{t('learningOffers.settings')}</span>
        </Button>
      </div>
      <OffersFeedback feedback={feedback} />
      <div id={settingsId} hidden={!settingsOpen}>
        {settingsOpen && <OfferPreferencesForm preferences={data.preferences} phase={data.phase} busy={busy} save={save}
          onSaved={() => {
            setSettingsOpen(false)
            settingsButton.current?.focus()
          }} />}
      </div>
      {!data.preferences.enabled
        ? <p className="text-sm text-muted-foreground">{t('learningOffers.off')}</p>
        : data.phase !== 'visible'
          ? <p className="max-w-prose text-sm text-muted-foreground">{t('learningOffers.phase.' + data.phase)}</p>
          : current.length === 0
            ? <p className="rounded-xl border border-border px-3.5 py-3 text-sm text-muted-foreground">{t('learningOffers.empty')}</p>
            : null}
      {current.length > 0 && <div className="space-y-3">
        {current.map(item => <OfferCard key={item.id} item={item} timezone={data.preferences.timezone} busy={busy} act={act}
          prepareWorkspace={canPrepareReview ? workspace : undefined} />)}
      </div>}
      <SourceChecks sources={data.preferences.enabled ? data.sources : []} timezone={data.preferences.timezone} />
      {snoozed.length > 0 && <section className="space-y-2">
        <h3 className="font-serif text-lg font-semibold">{t('learningOffers.snoozed')}</h3>
        {snoozed.map(item => <OfferCard key={item.id} item={item} timezone={data.preferences.timezone} busy={busy} act={act} />)}
      </section>}
      <History entries={history} timezone={data.preferences.timezone} controller={controller} />
    </div>}
    {briefOpen && !checking && <OfferReviewBrief key={JSON.stringify([reviewScope?.principal, workspace, prepareOffer])}
      scope={reviewScope ?? null} target={prepareOffer ?? null} close={() => {
        returnOffer.current = prepareOffer?.id ?? ''
        router.replace(offersInboxHref(workspace), { scroll: false })
      }} />}
  </FeaturePage>
}
