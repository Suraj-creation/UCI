'use client'

import Link from 'next/link'
import { ArrowRight, ClipboardCheck } from 'lucide-react'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Button, InlineAlert, StatusChip } from '@/shared/ui'
import { asDate, hasReviewResult, reviewHref, type ReviewMetadata, type ReviewStatus } from './model'
import type { StudyReviewRead } from './useStudyReview'

const statusTones = {
  queued: 'info', working: 'info', ready: 'success', partial: 'warning', failed: 'danger', blocked: 'warning',
  stopping: 'warning', stop_not_confirmed: 'warning', cancelled: 'neutral', completed: 'success',
  accepted_partial: 'success', withdrawn: 'neutral',
} as const satisfies Record<ReviewStatus, string>

export function ReviewStatusChip({ status }: { status: ReviewStatus }) {
  const { t } = useTranslation()
  return <StatusChip tone={statusTones[status]}>{t('studyReview.status.' + status)}</StatusChip>
}

export function ReviewDate({ value }: { value: number | string | null }) {
  const { i18n } = useTranslation()
  const date = asDate(value)
  return date ? <time dateTime={date.toISOString()}>{date.toLocaleString(i18n.language, { dateStyle: 'medium', timeStyle: 'short' })}</time> : null
}

export function ReviewProgress({ item }: { item: ReviewMetadata }) {
  const { t } = useTranslation()
  const steps = ['queued', 'reading', 'drafting', 'verifying'] as const
  const phase = item.status === 'queued' ? 'queued' : item.phase
  const index = steps.findIndex(step => step === phase)
  if ((item.status !== 'queued' && item.status !== 'working') || index < 0) return null
  return (
    <ol aria-label={t('studyReview.progress')} className="space-y-1 text-sm text-muted-foreground">
      {steps.map((step, i) => (
        <li key={step} aria-current={i === index ? 'step' : undefined} className="flex items-center gap-2 aria-[current=step]:font-semibold aria-[current=step]:text-foreground">
          <span aria-hidden className={`h-2 w-2 shrink-0 rounded-full border border-current ${i <= index ? 'bg-current' : ''}`} />
          {t('studyReview.phase.' + step)}
        </li>
      ))}
    </ol>
  )
}

export function ReviewCards({ items, workspace }: { items: ReviewMetadata[]; workspace: string }) {
  const { t } = useTranslation()
  const listId = useId()
  return (
    <ul className="space-y-3">
      {items.map(item => (
        <li key={item.id + ':' + item.revision} data-study-review-id={item.id} data-study-review-revision={item.revision}
          className="min-w-0 space-y-3 rounded-xl border border-border bg-card p-3.5 sm:p-4">
          <div className="flex min-w-0 items-start gap-3">
            <span className="mt-0.5 shrink-0 rounded-lg bg-muted p-2 text-foreground"><ClipboardCheck aria-hidden size={19} /></span>
            <div className="min-w-0 flex-1 space-y-0.5 [overflow-wrap:anywhere]">
              {item.status === 'withdrawn' ? <h3 className="font-semibold leading-snug">{item.title || t('studyReview.title')}</h3> :
                <Link href={reviewHref(item, workspace)} prefetch={false}
                  aria-label={t(item.status === 'partial' ? 'studyReview.openPartial' : hasReviewResult(item.status) ? 'studyReview.open' : 'studyReview.activity')}
                  aria-describedby={`${listId}-${item.id}-${item.revision}`}
                  className="group flex min-h-11 min-w-0 items-center justify-between gap-2 rounded-sm text-foreground hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                  <h3 id={`${listId}-${item.id}-${item.revision}`} className="font-semibold leading-snug group-hover:underline underline-offset-4">{item.title || t('studyReview.title')}</h3>
                  <ArrowRight aria-hidden size={18} className="shrink-0 text-primary" />
                </Link>}
              {item.status !== 'withdrawn' && item.source_label && <p className="text-sm text-muted-foreground">{item.source_label}</p>}
              {item.status !== 'withdrawn' && item.source_title && <p className="text-sm text-muted-foreground">{item.source_title}</p>}
            </div>
          </div>
          <p role="status"><ReviewStatusChip status={item.status} /></p>
          {item.status === 'withdrawn' ? <p className="text-sm text-muted-foreground">{t('studyReview.withdrawn')}</p> : (
            <>
              <p className="flex flex-wrap gap-x-2 gap-y-0.5 text-xs text-muted-foreground">
                <span>{t('studyReview.revision', { revision: item.revision })}</span><span aria-hidden>·</span><ReviewDate value={item.updated_at} />
              </p>
              {item.older_source && <p className="text-sm text-muted-foreground">{t('studyReview.olderSource')}</p>}
              <ReviewProgress item={item} />
            </>
          )}
        </li>
      ))}
    </ul>
  )
}

export function ReviewLoadState({ view, refresh, empty, unavailable }: { view: StudyReviewRead<unknown>; refresh: () => void; empty?: string; unavailable?: string }) {
  const { t } = useTranslation()
  if (view.kind === 'loading') return <p role="status" className="text-sm text-muted-foreground">{t('studyReview.checkingAccess')}</p>
  if (view.kind === 'unavailable') return <p role="status" className="text-sm text-muted-foreground">{unavailable ?? t('studyReview.unavailable')}</p>
  if (view.kind === 'error') return <InlineAlert tone="warning" action={
    <Button variant="secondary" onClick={refresh}>{t('studyReview.checkStatus')}</Button>
  }>{t('studyReview.readError')}</InlineAlert>
  return empty ? <p className="text-sm text-muted-foreground">{empty}</p> : null
}
