'use client'

import Link from 'next/link'
import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { FeaturePage, PageHeader } from '@/components/layout/FeaturePage'
import { WorkspaceScopeLabel } from '@/components/workspaces/WorkspaceScopeLabel'
import { offersInboxHref } from '@/features/learning-offers/model'
import { listStudyReviews } from './api'
import DueChecks from './DueChecks'
import WorkspaceProposal from './WorkspaceProposal'
import { ResearchConnectionInbox } from './ResearchConnectionCards'
import { ReviewCards, ReviewLoadState } from './ReviewCards'
import { reviewInboxHref, type ReviewScope } from './model'
import { useStudyReviewRead } from './useStudyReview'

export default function StudyReviewInbox({ scope, filter, showHeading = true }: {
  scope: ReviewScope; filter: 'ready' | 'commands'; showHeading?: boolean
}) {
  const { t } = useTranslation()
  const { workspace } = scope
  const read = useCallback((signal: AbortSignal) => listStudyReviews(workspace, filter, signal), [filter, workspace])
  const { view, refresh } = useStudyReviewRead(scope, 'inbox:' + filter, read, 3_000)
  const items = view.kind === 'ready' ? view.data : []
  return <section aria-label={t(filter === 'ready' ? 'studyReview.readyRegion' : 'studyReview.savedRegion')} className="space-y-3">
    {scope.specialistEnabled && filter === 'ready' && <WorkspaceProposal key={JSON.stringify([scope.principal, workspace])} scope={scope} refresh={refresh} />}
    {showHeading && <h2 className="text-sm font-semibold">{t(filter === 'ready' ? 'studyReview.studyReviews' : 'studyReview.recentlySaved')}</h2>}
    <ReviewLoadState view={view} refresh={refresh} empty={items.length ? undefined : t(filter === 'ready' ? 'studyReview.emptyReady' : 'studyReview.emptySaved')} />
    {items.length > 0 && <ReviewCards items={items} workspace={workspace} />}
    {filter === 'ready' && scope.researchEnabled && <ResearchConnectionInbox scope={scope} />}
  </section>
}

export function StudyReviewInboxPage({ scope, filter, showOffers }: { scope: ReviewScope; filter: 'ready' | 'commands'; showOffers?: boolean }) {
  const { t } = useTranslation()
  return (
    <FeaturePage>
      <PageHeader title={t('responsibilitiesInbox.title')} meta={<span className="text-xs text-muted-foreground [overflow-wrap:anywhere]"><WorkspaceScopeLabel workspace={scope.workspace} /></span>} />
      <nav aria-label={t('responsibilitiesInbox.filter')} className="mb-4 flex flex-wrap gap-2 border-b border-border pb-2">
        {(['ready', 'commands'] as const).map(option => <Link key={option} prefetch={false}
          href={reviewInboxHref(scope.workspace, option === 'ready' ? 'results' : 'reconciliation')}
          aria-current={filter === option ? 'page' : undefined}
          className="inline-flex min-h-11 items-center rounded-lg px-3 text-sm font-medium hover:bg-muted aria-[current=page]:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
          {t(option === 'ready' ? 'studyReview.ready' : 'responsibilitiesInbox.reconciliation')}
        </Link>)}
        {showOffers && <Link href={offersInboxHref(scope.workspace)} prefetch={false}
          className="inline-flex min-h-11 items-center rounded-lg px-3 text-sm font-medium hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
          {t('learningOffers.tab')}
        </Link>}
      </nav>
      <div className="space-y-4">
        {filter === 'ready' && <DueChecks key={scope.principal + ':' + scope.workspace} scope={scope} />}
        <StudyReviewInbox filter={filter} scope={scope} showHeading={filter === 'commands'} />
      </div>
    </FeaturePage>
  )
}
