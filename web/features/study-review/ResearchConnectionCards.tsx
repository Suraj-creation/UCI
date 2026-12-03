'use client'

import Link from 'next/link'
import { ArrowRight, Microscope } from 'lucide-react'
import { useCallback, useEffect, useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { listResearchConnections } from './researchApi'
import { ReviewDate, ReviewLoadState, ReviewStatusChip } from './ReviewCards'
import type { ReviewScope } from './model'
import { researchConnectionHref, researchReasonKey, type ResearchItem } from './research'
import { useStudyReviewRead } from './useStudyReview'

/** Queued and running items show where they are; every other status shows its own chip only. */
export function ResearchProgress({ item }: { item: Pick<ResearchItem, 'status' | 'phase'> }) {
  const { t } = useTranslation()
  const steps = ['queued', 'reading', 'drafting', 'verifying'] as const
  const phase = item.status === 'queued' ? 'queued' : item.phase === 'verified' ? 'verifying' : item.phase
  const index = steps.findIndex(step => step === phase)
  if ((item.status !== 'queued' && item.status !== 'working') || index < 0) return null
  return (
    <ol aria-label={t('researchConnection.progress')} className="space-y-1 text-sm text-muted-foreground">
      {steps.map((step, i) => (
        <li key={step} aria-current={i === index ? 'step' : undefined} className="flex items-center gap-2 aria-[current=step]:font-semibold aria-[current=step]:text-foreground">
          <span aria-hidden className={`h-2 w-2 shrink-0 rounded-full border border-current ${i <= index ? 'bg-current' : ''}`} />
          {t('researchConnection.phase.' + step)}
        </li>
      ))}
    </ol>
  )
}

/**
 * One line once a queued or running item is past its time limit. It only reads the clock, re-checking at the
 * deadline itself, and never sends a request: the server ends the item.
 */
export function ResearchDeadlineNote({ item }: { item: Pick<ResearchItem, 'status' | 'deadline_at'> }) {
  const { t } = useTranslation()
  // The deadline (ms) the clock has reached; the clock is read only in the timer, never during render.
  const [passed, setPassed] = useState<number | null>(null)
  const running = item.status === 'queued' || item.status === 'working' || item.status === 'stopping'
  const deadline = item.deadline_at * 1000
  useEffect(() => {
    if (!running) return
    const timer = setTimeout(() => setPassed(deadline), Math.max(0, deadline - Date.now()) + 1)
    return () => clearTimeout(timer)
  }, [running, deadline])
  return running && passed === deadline ? <p className="text-sm text-muted-foreground">{t('researchConnection.pastDeadline')}</p> : null
}

/** The status chip, or the withdrawn chip when the learner's source is gone. */
export function ResearchStatusChip({ item }: { item: Pick<ResearchItem, 'status' | 'source_withdrawn'> }) {
  return <ReviewStatusChip status={item.source_withdrawn ? 'withdrawn' : item.status} />
}

export function ResearchConnectionCards({ items, workspace }: { items: ResearchItem[]; workspace: string }) {
  const { t } = useTranslation()
  const listId = useId()
  return (
    <ul className="space-y-3">
      {items.map(item => {
        const headingId = `${listId}-${item.id}-${item.revision}`
        const hasResult = item.status === 'ready' || item.status === 'partial'
        const reason = item.source_withdrawn ? null : researchReasonKey(item.status, item.reason)
        return (
          <li key={item.id + ':' + item.revision} data-research-connection-id={item.id} data-research-connection-revision={item.revision}
            className="min-w-0 space-y-3 rounded-xl border border-border bg-card p-3.5 sm:p-4">
            <div className="flex min-w-0 items-start gap-3">
              <span className="mt-0.5 shrink-0 rounded-lg bg-muted p-2 text-foreground"><Microscope aria-hidden size={19} /></span>
              <div className="min-w-0 flex-1 space-y-0.5 [overflow-wrap:anywhere]">
                {item.source_withdrawn ? <h3 className="font-semibold leading-snug">{t('researchConnection.title')}</h3> :
                  <Link href={researchConnectionHref(item, workspace)} prefetch={false}
                    aria-label={t(item.status === 'partial' ? 'researchConnection.openPartial' : hasResult ? 'researchConnection.open' : 'researchConnection.activity')}
                    aria-describedby={headingId}
                    className="group flex min-h-11 min-w-0 items-center justify-between gap-2 rounded-sm text-foreground hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                    <h3 id={headingId} className="font-semibold leading-snug group-hover:underline underline-offset-4">{item.request?.public_query || t('researchConnection.title')}</h3>
                    <ArrowRight aria-hidden size={18} className="shrink-0 text-primary" />
                  </Link>}
                {item.origin && <p className="text-sm text-muted-foreground">
                  {t('researchConnection.fromMode', { mode: t('researchConnection.mode.' + item.origin.mode) })}
                </p>}
              </div>
            </div>
            <p role="status"><ResearchStatusChip item={item} /></p>
            {item.source_withdrawn ? <p className="text-sm text-muted-foreground">{t('researchConnection.withdrawn')}</p> : (
              <>
                <p className="flex flex-wrap gap-x-2 gap-y-0.5 text-xs text-muted-foreground">
                  <span>{t('studyReview.revision', { revision: item.revision })}</span><span aria-hidden>·</span><ReviewDate value={item.updated_at} />
                </p>
                {item.origin?.older_source && <p className="text-sm text-muted-foreground">{t('researchConnection.olderSource')}</p>}
                {reason && <p className="text-sm text-muted-foreground">{t(reason)}</p>}
                <ResearchProgress item={item} />
                <ResearchDeadlineNote item={item} />
              </>
            )}
          </li>
        )
      })}
    </ul>
  )
}

/** Inbox Ready: every research connection of this member, from its own read so it never crowds the reviews. */
export function ResearchConnectionInbox({ scope }: { scope: ReviewScope }) {
  const { t } = useTranslation()
  const { workspace } = scope
  const read = useCallback((signal: AbortSignal) => listResearchConnections(workspace, 'all', signal), [workspace])
  const { view, refresh } = useStudyReviewRead(scope, 'research:inbox', read, 3_000)
  const items = view.kind === 'ready' ? view.data : []
  return <section aria-label={t('researchConnection.region')} className="space-y-3">
    <h2 className="text-sm font-semibold">{t('researchConnection.heading')}</h2>
    <ReviewLoadState view={view} refresh={refresh} empty={items.length ? undefined : t('researchConnection.empty')}
      unavailable={t('researchConnection.unavailable')} />
    {items.length > 0 && <ResearchConnectionCards items={items} workspace={workspace} />}
  </section>
}
