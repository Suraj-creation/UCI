'use client'

import { useEffect, useId, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useTranslation } from 'react-i18next'
import { ArrowRight, ChevronDown, GraduationCap, ListChecks } from 'lucide-react'
import { Button, StatusChip } from '@/shared/ui'
import { offerReviewHref } from '@/features/study-review/model'
import type { OfferAction, StudyOffer } from './model'

export const offerLinkClass = 'inline-flex min-h-11 max-w-full items-center gap-2 rounded-lg px-2 text-sm font-medium text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
const disclosureClass = 'flex min-h-11 cursor-pointer list-none items-center justify-between gap-2 rounded-lg font-medium text-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring [&::-webkit-details-marker]:hidden'

export function OfferDate({ value, timezone }: { value: number; timezone: string }) {
  const { i18n } = useTranslation()
  const date = new Date(value * 1000)
  if (!Number.isFinite(date.getTime())) return null
  const format = (timeZone: string) => date.toLocaleString(i18n.language, { timeZone, dateStyle: 'medium', timeStyle: 'short' })
  let label
  try { label = format(timezone) }
  catch { label = format('UTC') + ' UTC' }
  return <time dateTime={date.toISOString()}>{label}</time>
}

const choices = ['snooze_hour', 'snooze_tomorrow', 'dismiss', 'already_know', 'wrong_topic', 'stop_kind'] as const

export function OfferCard({ item, timezone, busy, act, chatInboxHref, prepareWorkspace }: {
  item: StudyOffer
  timezone: string
  busy: boolean
  act: (id: string, version: number, action: OfferAction) => Promise<boolean | string>
  chatInboxHref?: string
  prepareWorkspace?: string
}) {
  const { t } = useTranslation()
  const router = useRouter()
  const titleId = useId()
  const [confirmStop, setConfirmStop] = useState(false)
  const stopButton = useRef<HTMLButtonElement>(null)
  const cancelButton = useRef<HTMLButtonElement>(null)
  const returnToStop = useRef(false)
  useEffect(() => {
    if (confirmStop) cancelButton.current?.focus()
    else if (returnToStop.current) {
      returnToStop.current = false
      stopButton.current?.focus()
    }
  }, [confirmStop])
  const snoozed = item.status === 'snoozed'
  const compact = !!chatInboxHref
  const Icon = item.kind === 'mastery' ? GraduationCap : ListChecks
  const Heading = compact ? 'h2' : 'h3'
  const prepareHref = !snoozed && prepareWorkspace !== undefined ? offerReviewHref(item, prepareWorkspace) : ''
  const prepare = prepareHref && <Link href={prepareHref} prefetch={false} data-prepare-offer={item.id} className={offerLinkClass}>
    {t('studyReview.offerPrepare')}
  </Link>
  const run = async (action: OfferAction) => {
    const result = await act(item.id, item.version, action)
    if (action === 'open' && typeof result === 'string') router.push(result)
  }
  return <article aria-labelledby={titleId} data-learning-offer-id={item.id} data-testid={'offer-' + item.id}
    className={'min-w-0 rounded-xl border border-border bg-card ' + (compact ? 'px-3 pt-2.5' : 'p-3.5 sm:px-4')}>
    <div className={'flex min-w-0 items-start ' + (compact ? 'gap-2.5' : 'gap-3')}>
      <span className={'mt-0.5 flex shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary ' + (compact ? 'p-1.5' : 'p-2')}>
        <Icon aria-hidden size={compact ? 16 : 19} />
      </span>
      <div className="min-w-0 flex-1 [overflow-wrap:anywhere]">
        <Heading id={titleId} className={compact ? 'text-sm font-semibold leading-snug text-foreground' : 'font-serif text-xl font-semibold leading-snug text-foreground'}>{item.title}</Heading>
        {compact ? <p className="mt-0.5 text-xs text-muted-foreground">{t('learningOffers.source.' + item.kind)}</p> : <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">
          <StatusChip tone={snoozed ? 'neutral' : 'info'}>{t('learningOffers.source.' + item.kind)}</StatusChip>
          {snoozed && item.wake_at !== null && <span className="text-xs text-muted-foreground">
            {t('learningOffers.snoozedUntil')}{' '}<OfferDate value={item.wake_at} timezone={timezone} />
          </span>}
        </div>}
      </div>
    </div>
    {!snoozed && <div className={compact ? 'mt-2' : 'my-3 flex flex-wrap items-center gap-2'}>
      <Button className={'min-h-11 whitespace-normal ' + (compact ? 'px-3' : 'w-full sm:w-auto')}
        disabled={busy} onClick={() => void run('open')}>
        {t('learningOffers.open.' + item.kind)}<ArrowRight aria-hidden size={compact ? 14 : 16} />
      </Button>
      {!compact && prepare}
    </div>}
    <div className={compact ? 'grid min-w-0 grid-cols-2 items-start gap-x-2' : undefined}>
      <details className={'group ' + (compact ? 'min-w-0 open:col-span-2' : snoozed ? 'mt-3' : '')}>
        <summary className={disclosureClass + (compact ? ' px-1 text-xs' : ' px-2 text-sm')}>
          {t('learningOffers.why')}<ChevronDown aria-hidden size={compact ? 13 : 16} className="shrink-0 group-open:rotate-180" />
        </summary>
        <div className="mx-2 mb-2 space-y-2 border-l border-border pb-1 pl-3 text-sm text-muted-foreground [overflow-wrap:anywhere]">
          <p>{t('learningOffers.reason.' + item.kind)}</p>
          <dl className="grid gap-x-4 gap-y-1 sm:grid-cols-[minmax(6.5rem,auto)_minmax(0,1fr)]">
            {item.source_title && <><dt className="font-medium text-foreground">{t('learningOffers.sourceLabel')}</dt>
              <dd>{item.source_title}</dd></>}
            <dt className="font-medium text-foreground">{t('learningOffers.due')}</dt>
            <dd><OfferDate value={item.due_at} timezone={timezone} /></dd>
            <dt className="font-medium text-foreground">{t('learningOffers.checked')}</dt>
            <dd><OfferDate value={item.checked_at} timezone={timezone} /></dd>
            {item.evidence_at !== null && <><dt className="font-medium text-foreground">{t('learningOffers.evidence')}</dt>
              <dd><OfferDate value={item.evidence_at} timezone={timezone} /></dd></>}
          </dl>
          {compact && prepare}
        </div>
      </details>
      {chatInboxHref && <Link href={chatInboxHref} prefetch={false}
        className="col-start-2 inline-flex min-h-11 min-w-0 items-center justify-end gap-1 rounded-lg px-1 text-right text-xs font-medium text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
        {t('learningOffers.all')}<ArrowRight aria-hidden size={13} className="shrink-0" />
      </Link>}
    </div>
    {!compact && !snoozed && <details className="group border-t border-border">
      <summary className={disclosureClass + ' px-2 text-sm'}>{t('learningOffers.manage')}<ChevronDown aria-hidden size={16} className="shrink-0 group-open:rotate-180" /></summary>
      {confirmStop ? <div role="group" aria-labelledby={titleId + '-stop'}
        className="space-y-2 rounded-lg border border-border bg-muted/50 p-3">
        <p id={titleId + '-stop'} className="text-sm font-semibold">
          {t('learningOffers.confirmStop', { source: t('learningOffers.source.' + item.kind) })}
        </p>
        <p className="text-sm text-muted-foreground">{t('learningOffers.resumeSource')}</p>
        <div className="flex flex-wrap gap-2">
          <Button ref={cancelButton} variant="secondary" className="min-h-11" disabled={busy} onClick={() => {
            returnToStop.current = true
            setConfirmStop(false)
          }}>{t('Cancel')}</Button>
          <Button variant="danger" className="min-h-11" disabled={busy}
            onClick={() => void run('stop_kind')}>{t('learningOffers.confirmStopAction')}</Button>
        </div>
      </div> : <div className="flex flex-wrap gap-1 pt-1">
        {choices.map(action => (
          <Button key={action} variant="ghost" size="sm" className="min-h-11 whitespace-normal text-left"
            ref={action === 'stop_kind' ? stopButton : undefined}
            disabled={busy} onClick={() => action === 'stop_kind' ? setConfirmStop(true) : void run(action)}>
            {t(action === 'stop_kind' ? 'learningOffers.stop.' + item.kind : 'learningOffers.action.' + action)}
          </Button>
        ))}
      </div>}
    </details>}
  </article>
}
