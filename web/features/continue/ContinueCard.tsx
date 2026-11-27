'use client'

import Link from 'next/link'
import { useEffect, useId, useState } from 'react'
import { ArrowRight, ClipboardCheck, ListTodo, MessageSquareText } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { recoveryPrincipal } from '@/lib/recovery-principal'
import { activeWorkspaceId, scopedUrl } from '@/lib/workspace-scope'
import { apiFetch } from '@/shared/api/client'
import { StatusChip } from '@/shared/ui'
import { ReviewDate, ReviewStatusChip } from '@/features/study-review/ReviewCards'
import { formatMoment } from '@/features/study-review/guidedFormat'
import { hasReviewResult, type ReviewStatus } from '@/features/study-review/model'
import type { components } from '@/contracts/generated/api'

type Target = components['schemas']['ContinueTarget']

function actionFor(item: Target) {
  if (item.kind === 'question') return 'continue.answer'
  if (item.kind === 'decision') return 'continue.reviewDecision'
  if (item.kind !== 'review') return item.kind === 'conversation' ? 'continue.openChat' : 'continue.openWork'
  if (item.status === 'withdrawn') return 'continue.viewStatus'
  if (item.guided === 'due') return 'continue.guided.check'
  if (item.guided === 'in_progress') return 'continue.guided.resume'
  return hasReviewResult(item.status as ReviewStatus) ? 'studyReview.open' : 'continue.viewProgress'
}

/**
 * What a later check says about itself (FIRST_SLICE.md 6.4, AC-67): the label follows the Practice
 * link's true state, never a guess, so a pending write is never shown as recorded.
 */
function checkLabel(item: Target) {
  if (item.guided === 'due') return 'continue.guided.due'
  if (item.guided !== 'submitted') return null
  if (item.check_outcome === 'pending') return 'studyReview.guided.outcome.saving'
  if (item.check_outcome === 'refused') return 'studyReview.guided.outcome.refused'
  return item.check_outcome === 'recorded' ? null : 'studyReview.guided.submitted'
}

export default function ContinueCard({ workspace, principal }: { workspace: string; principal: string }) {
  const { t, i18n } = useTranslation()
  const titleId = useId()
  const [items, setItems] = useState<Target[]>([])
  useEffect(() => {
    const scope = new AbortController()
    let pending = false
    async function refresh() {
      if (pending || scope.signal.aborted || document.visibilityState === 'hidden') return
      pending = true
      try {
        const response = await apiFetch(scopedUrl('/api/continue', workspace), {
          cache: 'no-store', signal: AbortSignal.any([scope.signal, AbortSignal.timeout(8_000)]),
        })
        const data: components['schemas']['ContinueList'] | null = response.ok ? await response.json() : null
        const next = Array.isArray(data?.items) ? data.items : []
        if (!scope.signal.aborted && recoveryPrincipal() === principal && activeWorkspaceId() === workspace) setItems(next)
      } catch {
        if (!scope.signal.aborted) setItems([])
      } finally { pending = false }
    }
    const listener = () => void refresh()
    listener()
    const timer = window.setInterval(listener, 8_000)
    window.addEventListener('focus', listener)
    document.addEventListener('visibilitychange', listener)
    return () => {
      scope.abort()
      window.clearInterval(timer)
      window.removeEventListener('focus', listener)
      document.removeEventListener('visibilitychange', listener)
    }
  }, [principal, workspace])

  if (!items.length) return null
  return <section aria-labelledby={titleId} className="mx-auto w-full min-w-0 max-w-[960px] px-6 pb-4">
    <div className="rounded-xl border border-border bg-card px-3 pb-1 pt-2.5 sm:px-4">
      <h2 id={titleId} className="mb-1 font-serif text-xl font-semibold leading-snug tracking-tight text-foreground">{t('Continue')}</h2>
      <ul className="divide-y divide-border">
        {items.map(item => {
          const isReview = item.kind === 'review'
          const checkDue = item.guided === 'due'
          const Icon = isReview ? ClipboardCheck : item.kind === 'conversation' || item.kind === 'question' ? MessageSquareText : ListTodo
          const label = checkDue ? t('continue.guided.title') : item.title || t(isReview ? 'studyReview.title' : 'Untitled conversation')
          const action = t(actionFor(item))
          const checkKey = checkLabel(item)
          return <li key={`${item.kind}:${item.id}:${item.revision ?? 0}`} className="flex min-w-0 items-start gap-2.5 py-2.5 sm:items-center sm:gap-3">
            <span className="mt-1 shrink-0 rounded-lg bg-muted p-2 text-primary sm:mt-0"><Icon aria-hidden size={17} /></span>
            <div className="flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-4 gap-y-1.5">
              <div className="min-w-0 flex-1 basis-44 space-y-0.5 [overflow-wrap:anywhere]">
                <h3 className="text-sm font-semibold leading-snug text-foreground">{label}</h3>
                {item.source_title && <p className="text-xs text-muted-foreground">{item.source_title}</p>}
                <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                  {isReview && !item.guided && <ReviewStatusChip status={item.status as ReviewStatus} />}
                  {checkKey && <StatusChip tone={item.check_outcome === 'refused' ? 'warning' : 'info'}>{t(checkKey)}</StatusChip>}
                  {item.kind === 'question' && <StatusChip tone="warning">{t('continue.waiting')}</StatusChip>}
                  {item.kind === 'decision' && <StatusChip tone="warning">{t('continue.decision')}</StatusChip>}
                  {item.kind === 'work' && <StatusChip tone="neutral">{t('responsibilities.' + (item.status === 'waiting' ? 'waitingExecutorUnavailable' : item.status))}</StatusChip>}
                  {item.section && item.section !== 'overview' ? <span>{t('studyReview.' + item.section)}</span>
                    : item.kept && !isReview ? <span>{t('continue.savedMessage')}</span> : null}
                  {item.revision != null && item.status !== 'withdrawn' && <span>{t('studyReview.revision', { revision: item.revision })}</span>}
                  <ReviewDate value={item.updated_at} />
                </div>
                {item.guided === 'due' && item.practised_at != null && <p className="text-xs text-muted-foreground">
                  {t('studyReview.guided.practisedNote', { date: formatMoment(i18n.language, item.practised_at) })}
                </p>}
                {item.place_changed && <p className="text-xs text-muted-foreground">{t('continue.placeChanged')}</p>}
                {isReview && item.status === 'withdrawn' && <p className="text-xs text-muted-foreground">{t('studyReview.withdrawn')}</p>}
                {item.older_source && <p className="text-xs text-muted-foreground">{t('studyReview.olderSource')}</p>}
              </div>
              <Link href={isReview && checkDue ? item.href + '&entry=continue' : item.href} prefetch={false}
                aria-label={checkDue ? action : `${action} — ${label}`}
                className="inline-flex min-h-11 max-w-full items-center gap-1.5 rounded-lg px-2 text-sm font-semibold text-primary [overflow-wrap:anywhere] hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:px-3">
                {action}<ArrowRight aria-hidden className="shrink-0" size={15} />
              </Link>
            </div>
          </li>
        })}
      </ul>
    </div>
  </section>
}
