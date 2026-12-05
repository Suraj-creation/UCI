'use client'

import Link from 'next/link'
import { ArrowLeft, FlaskConical, LockKeyhole } from 'lucide-react'
import { useCallback, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { FeaturePage, PageHeader } from '@/components/layout/FeaturePage'
import { WorkspaceScopeLabel } from '@/components/workspaces/WorkspaceScopeLabel'
import { newId } from '@/features/responsibilities/pending'
import { Button, InlineAlert } from '@/shared/ui'
import { StudyReviewHttpError, studyReviewDenied } from './api'
import { readResearchConnection, stopResearchConnection } from './researchApi'
import { ResearchDeadlineNote, ResearchProgress, ResearchStatusChip } from './ResearchConnectionCards'
import { ReviewDate, ReviewLoadState } from './ReviewCards'
import { asDate, reviewInboxHref, type ReviewScope, type ReviewTarget } from './model'
import {
  arxivLink, researchReasonKey, researchReturnHref, type ResearchDetail, type ResearchResult, type ResearchSource,
} from './research'
import { invalidateStudyReviews, isReviewScopeCurrent, useStudyReviewRead, type StudyReviewRead } from './useStudyReview'

const textLink = 'inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'

function SourceDate({ value, fetched }: { value: string | number | null; fetched?: boolean }) {
  const { t, i18n } = useTranslation()
  const date = asDate(value)
  if (!date) return null
  const shown = date.toLocaleDateString(i18n.language, { dateStyle: 'medium' })
  return <time dateTime={date.toISOString()}>{fetched ? t('researchConnection.fetched', { date: shown }) : shown}</time>
}

/**
 * The checked connections and the papers they came from. Every field renders as text; a link exists only for a
 * validated arXiv abstract URL. A result with no claim still shows the papers it captured, as dated evidence
 * from abstracts alone, and says nothing was concluded from them.
 */
function Findings({ result }: { result: ResearchResult }) {
  const { t } = useTranslation()
  const claimed = result.claims.length > 0
  const sources = new Map(result.sources.map(source => [source.source_id, source]))
  const identity = (source: ResearchSource) => {
    const href = arxivLink(source)
    const label = `arXiv:${source.versioned_arxiv_id}`
    return href ? <a className="font-medium text-primary underline-offset-4 hover:underline" href={href} target="_blank" rel="noopener noreferrer">{label}</a>
      : <span>{label}</span>
  }
  return <section aria-labelledby="research-findings" className="min-w-0 space-y-4 [overflow-wrap:anywhere]">
    <h2 id="research-findings" className="font-serif text-2xl font-semibold">{t(claimed ? 'researchConnection.claims' : 'researchConnection.sources')}</h2>
    <p className="text-sm text-muted-foreground">{t(claimed ? 'researchConnection.abstractBased' : 'researchConnection.sourcesOnly')}</p>
    {claimed && <ol className="space-y-4">
      {result.claims.map(claim => {
        const source = sources.get(claim.source_id)
        return <li key={claim.claim_id} data-research-claim={claim.claim_id} className="min-w-0 space-y-2 rounded-xl border border-border p-3.5">
          <p className="text-[15px] font-medium leading-relaxed sm:text-base">{claim.text}</p>
          <blockquote className="whitespace-pre-wrap border-l-2 border-primary/50 pl-3 text-sm leading-relaxed">{claim.quote}</blockquote>
          {source && <p className="text-sm text-muted-foreground">{t('researchConnection.from')}: {source.title} · {identity(source)}</p>}
          <p className="text-sm text-muted-foreground"><span className="font-medium">{t('researchConnection.limitation')}:</span> {claim.limitation}</p>
          <p className="text-xs text-muted-foreground">{t('researchConnection.scope')}: {t('researchConnection.scopeAbstract')}</p>
        </li>
      })}
    </ol>}
    {result.sources.length > 0 && <div className="space-y-2">
      {claimed && <h3 className="text-sm font-semibold">{t('researchConnection.sources')}</h3>}
      <ul className="space-y-2">
        {result.sources.map(source => <li key={source.source_id} className="min-w-0 space-y-0.5 rounded-xl border border-border px-3 py-2.5 text-sm">
          <p className="font-medium">{source.title}</p>
          <p className="flex flex-wrap gap-x-2 text-xs text-muted-foreground">{identity(source)}<span aria-hidden>·</span>
            <SourceDate value={source.published_at} /><span aria-hidden>·</span><SourceDate value={source.fetched_at} fetched /></p>
        </li>)}
      </ul>
    </div>}
  </section>
}

function Summary({ detail }: { detail: ResearchDetail }) {
  const { t } = useTranslation()
  const request = detail.request
  if (!request) return null
  return <div className="flex min-w-0 items-start gap-3 rounded-xl border border-border p-3.5">
    <FlaskConical aria-hidden className="mt-0.5 shrink-0 text-muted-foreground" size={19} />
    <dl className="min-w-0 space-y-1 text-sm [overflow-wrap:anywhere]">
      <div><dt className="text-xs text-muted-foreground">{t('researchConnection.searchWords')}</dt><dd className="font-semibold">{request.public_query}</dd></div>
      <div><dt className="text-xs text-muted-foreground">{t('researchConnection.depthLabel')}</dt><dd>{t('researchConnection.depth.' + request.depth)}</dd></div>
      {request.goal && <div><dt className="text-xs text-muted-foreground">{t('researchConnection.goal')}</dt><dd>{request.goal}</dd></div>}
      <p className="flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground"><LockKeyhole aria-hidden size={13} />{t('studyReview.private')}<span aria-hidden>·</span><ReviewDate value={detail.updated_at} /></p>
    </dl>
  </div>
}

export default function ResearchConnectionResult({ scope, target, workspace, checking, canWrite }: {
  scope: ReviewScope | null; target: ReviewTarget | null; workspace: string; checking: boolean; canWrite: boolean
}) {
  const { t } = useTranslation()
  const id = target?.id
  const revision = target?.revision
  const stopCommand = useRef<string | null>(null)
  const stopping = useRef(false)
  const [busy, setBusy] = useState(false)
  const [stopFailure, setStopFailure] = useState<'stopError' | 'stopStale' | null>(null)
  const [active, setActive] = useState(true)
  const read = useCallback((signal: AbortSignal) => readResearchConnection(workspace, { id: id!, revision: revision! }, signal), [id, revision, workspace])
  // A running item is read every 3 s; a settled one is read slowly so a withdrawn source still leaves the screen.
  const onRead = useCallback((next: StudyReviewRead<ResearchDetail>) => {
    setActive(next.kind !== 'ready' || ['queued', 'working', 'stopping'].includes(next.data.status))
  }, [])
  const { view, refresh } = useStudyReviewRead(scope, target ? 'research:' + id + ':' + revision : null, read, active ? 3_000 : 15_000, onRead)
  const detail = !checking && target && scope && view.kind === 'ready' ? view.data : null
  const back = detail ? researchReturnHref(detail.origin, workspace) : null

  async function stop() {
    if (!detail || !scope || stopping.current || !isReviewScopeCurrent(scope)) return
    stopping.current = true
    // One id per explicit click; "Try stopping again" after an unknown outcome sends the same one.
    stopCommand.current ??= newId()
    const request = new AbortController()
    const timeout = setTimeout(() => request.abort(), 10_000)
    setBusy(true)
    setStopFailure(null)
    try {
      await stopResearchConnection(workspace, { id: detail.id, revision: detail.revision }, stopCommand.current, request.signal)
      if (!isReviewScopeCurrent(scope)) return
      stopCommand.current = null
      invalidateStudyReviews(workspace)
      refresh()
    } catch (failure) {
      if (!isReviewScopeCurrent(scope)) return
      // A definite answer ends the command; a 5xx/408 is an unknown outcome, so a retry keeps the same id.
      if (failure instanceof StudyReviewHttpError && failure.status < 500 && failure.status !== 408) stopCommand.current = null
      if (studyReviewDenied(failure)) refresh()
      else setStopFailure(failure instanceof StudyReviewHttpError && failure.status === 409 ? 'stopStale' : 'stopError')
    } finally {
      clearTimeout(timeout)
      stopping.current = false
      setBusy(false)
    }
  }

  const status = detail?.status
  const withdrawn = detail?.source_withdrawn === true
  const reason = detail && !withdrawn ? researchReasonKey(detail.status, detail.result?.reason || detail.reason) : null
  // The owner can still stop running work after its source was withdrawn.
  const stopControl = canWrite && (status === 'queued' || status === 'working') && <div className="flex min-w-0 flex-wrap items-center gap-2 border-t border-border py-2">
    <Button variant="secondary" className="min-h-11" disabled={busy} onClick={() => void stop()}>
      {t(busy ? 'researchConnection.stopping' : stopFailure === 'stopError' ? 'researchConnection.stopAgain' : 'researchConnection.stop')}
    </Button>
  </div>
  return <FeaturePage className="[&>[data-page-container]]:px-4 md:[&>[data-page-container]]:px-9">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-x-4">
      <Link href={reviewInboxHref(workspace)} prefetch={false} className={textLink}><ArrowLeft aria-hidden size={16} />{t('studyReview.backInbox')}</Link>
      {back && <Link href={back} prefetch={false} className={textLink}>{t('researchConnection.back')}</Link>}
    </div>
    <PageHeader title={t('researchConnection.pageTitle')} meta={<span className="text-xs text-muted-foreground [overflow-wrap:anywhere]"><WorkspaceScopeLabel workspace={workspace} /></span>} />
    <ReviewLoadState view={target && checking ? { kind: 'loading' } : scope && target ? view : { kind: 'unavailable' }} refresh={refresh}
      unavailable={t('researchConnection.unavailable')} />
    {detail && withdrawn && <div className="space-y-3">
      <p role="status"><ResearchStatusChip item={detail} /></p>
      <InlineAlert tone="warning">{t('researchConnection.withdrawn')}</InlineAlert>
      {stopControl}
    </div>}
    {detail && !withdrawn && <div data-research-connection-id={detail.id} data-research-connection-revision={detail.revision} className="min-w-0 space-y-5">
      <p className="flex flex-wrap items-center gap-2" role="status">
        <ResearchStatusChip item={detail} />
        <span className="text-xs text-muted-foreground">{t('studyReview.revision', { revision: detail.revision })}</span>
      </p>
      {detail.origin?.older_source && <InlineAlert tone="info">{t('researchConnection.olderSource')}</InlineAlert>}
      {(status === 'stopping' || status === 'stop_not_confirmed') && <InlineAlert tone="warning" action={
        <Button variant="secondary" onClick={refresh}>{t('studyReview.checkStatus')}</Button>
      }>{t(status === 'stopping' ? 'studyReview.notice.stopping' : 'studyReview.notice.stop_not_confirmed')}</InlineAlert>}
      {reason && <InlineAlert tone="warning">{t(reason)}</InlineAlert>}
      {stopFailure && <InlineAlert tone="warning" action={stopFailure === 'stopError'
        ? <Button variant="secondary" onClick={refresh}>{t('studyReview.checkStatus')}</Button> : undefined}>{t('researchConnection.' + stopFailure)}</InlineAlert>}
      <Summary detail={detail} />
      <ResearchProgress item={detail} />
      <ResearchDeadlineNote item={detail} />
      {detail.result && (detail.result.claims.length > 0 || detail.result.sources.length > 0) && <Findings result={detail.result} />}
      {stopControl}
    </div>}
  </FeaturePage>
}
