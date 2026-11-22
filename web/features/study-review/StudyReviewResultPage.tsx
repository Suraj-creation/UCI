'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ArrowLeft, ArrowRight, Check, ChevronDown, Download, GraduationCap, ListChecks, LockKeyhole, MessageSquareText, Pencil } from 'lucide-react'
import { useCallback, useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { FeaturePage, PageHeader } from '@/components/layout/FeaturePage'
import KeepPlaceButton from '@/features/continue/KeepPlaceButton'
import type { ReviewSection } from '@/features/continue/model'
import { Button, Field, InlineAlert, StatusChip } from '@/shared/ui'
import { downloadStudyReview, readStudyReview, StudyReviewHttpError, studyReviewDenied, submitReviewAction } from './api'
import { ReviewDate, ReviewLoadState, ReviewProgress, ReviewStatusChip } from './ReviewCards'
import { ReviewDialog } from './ReviewDialog'
import { guidedReviewHref, hasReviewResult, reviewHref, reviewInboxHref, studyConversationHref, studyLearningSourceHref, type Citation, type ReviewAction, type ReviewResult, type ReviewScope, type ReviewStatus, type ReviewTarget } from './model'
import { invalidateStudyReviews, isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

type OpenCitation = (citation: Citation) => void
const textLink = 'inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'

function References({ citations, open, isLearning }: { citations: Citation[]; open: OpenCitation; isLearning: boolean }) {
  const { t } = useTranslation()
  return citations.map((citation, i) => <button key={i} type="button" tabIndex={0}
    className="inline-flex min-h-11 min-w-8 items-center justify-center rounded-md px-1 align-baseline text-xs font-semibold text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
    aria-label={t(isLearning ? 'studyReview.openSourcePassage' : 'studyReview.openSource', { id: citation.message_id })}
    onClick={() => open(citation)}>[{i + 1}]</button>)
}

function Question({ entry, open, isLearning }: { entry: ReviewResult['questions'][number]; open: OpenCitation; isLearning: boolean }) {
  const { t } = useTranslation()
  const [revealed, setRevealed] = useState(false)
  const answerId = useId()
  return <li className="min-w-0 rounded-xl border border-border p-3.5 [overflow-wrap:anywhere]">
    <p className="text-sm font-medium leading-relaxed">{entry.question}</p>
    <Button variant="ghost" className="-ml-2 mt-1" aria-controls={answerId} aria-expanded={revealed} onClick={() => setRevealed(value => !value)}>
      {t(revealed ? 'studyReview.hideAnswer' : 'studyReview.showAnswer')}<ChevronDown aria-hidden size={16} className={revealed ? 'rotate-180' : ''} />
    </Button>
    <p id={answerId} hidden={!revealed} className="whitespace-pre-wrap text-sm leading-relaxed text-muted-foreground">
      {revealed && <><span>{entry.answer}</span> <References citations={entry.citations} open={open} isLearning={isLearning} /></>}
    </p>
  </li>
}

function SectionHeading({ section, id, keep }: { section: ReviewSection; id?: string; keep?: ReactNode }) {
  const { t } = useTranslation()
  return <div className="flex flex-wrap items-center justify-between gap-x-2">
    <h2 id={id} data-continue-section={section} tabIndex={-1} className="scroll-mt-5 rounded-sm font-serif text-2xl font-semibold focus-visible:outline-ring">
      {t('studyReview.' + section)}
    </h2>
    {keep}
  </div>
}

function Checks({ items, keep }: { items: ReviewResult['checks']; keep?: ReactNode }) {
  const { t } = useTranslation()
  const id = useId()
  return <section aria-labelledby={id} className="min-w-0 rounded-xl border border-border p-4 [overflow-wrap:anywhere]">
    <div className="mb-3"><SectionHeading section="checks" id={id} keep={keep} /></div>
    <ol className="divide-y divide-border text-sm">
      {items.map((check, i) => <li className="space-y-2 py-3 first:pt-0 last:pb-0" key={i}>
        <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1"><p className="font-medium">{check.criterion}</p>
          <StatusChip tone={check.status === 'met' ? 'success' : 'warning'}>{t('studyReview.check.' + check.status)}</StatusChip>
        </div>
        {check.detail && <p className="leading-relaxed text-muted-foreground">{check.detail}</p>}
      </li>)}
    </ol>
  </section>
}

function ResultSections({ result, open, keep, isLearning }: {
  result: ReviewResult; open: OpenCitation; keep: (section: ReviewSection) => ReactNode; isLearning: boolean
}) {
  return <div className="grid min-w-0 items-start gap-6 [overflow-wrap:anywhere] lg:grid-cols-[minmax(0,1fr)_18rem]">
    <div className="min-w-0 space-y-6">
    <section className="space-y-2">
      <SectionHeading section="recap" keep={keep('recap')} />
      {result.recap.map((part, i) => <p key={i} className="whitespace-pre-wrap text-[15px] leading-relaxed sm:text-base">{part.text} <References citations={part.citations} open={open} isLearning={isLearning} /></p>)}
    </section>
    <section className="space-y-2">
      <SectionHeading section="example" keep={keep('example')} />
      {result.worked_example?.text && <p className="whitespace-pre-wrap text-[15px] leading-relaxed sm:text-base">{result.worked_example.text} <References citations={result.worked_example.citations} open={open} isLearning={isLearning} /></p>}
    </section>
    </div>
    <aside className="lg:col-start-2 lg:row-start-1 lg:row-span-2"><Checks items={result.checks} keep={keep('checks')} /></aside>
    <section className="space-y-3 lg:col-start-1">
      <SectionHeading section="practice" keep={keep('practice')} />
      <ol className="space-y-2.5">
        {result.questions.map((entry, i) => <Question entry={entry} open={open} isLearning={isLearning} key={i} />)}
      </ol>
    </section>
  </div>
}

function noticeKey(status: ReviewStatus) {
  if (status === 'blocked' || status === 'failed' || status === 'stopping' || status === 'stop_not_confirmed') return 'studyReview.notice.' + status
  return null
}

export default function StudyReviewResultPage({ scope, target, workspace, section, checking = false, canWrite = true }: {
  scope: ReviewScope | null; target: ReviewTarget | null; workspace: string; section?: ReviewSection; checking?: boolean; canWrite?: boolean
}) {
  const { t } = useTranslation()
  const router = useRouter()
  const id = target?.id
  const revision = target?.revision
  const read = useCallback((signal: AbortSignal) => readStudyReview(workspace, { id: id!, revision: revision! }, signal), [id, revision, workspace])
  const { view, refresh } = useStudyReviewRead(scope, target ? 'review:' + id + ':' + revision : null, read, 3_000)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [changes, setChanges] = useState(false)
  const [note, setNote] = useState('')
  const [citation, setCitation] = useState<Citation | null>(null)
  const controller = useRef<AbortController | null>(null)
  const scrollRoot = useRef<HTMLElement | null>(null)
  const focusedSection = useRef<ReviewSection | undefined>(undefined)
  useEffect(() => () => {
    const operation = controller.current
    controller.current = null
    operation?.abort()
  }, [])

  const detail = target && scope && view.kind === 'ready' ? view.data : null
  const result = detail && hasReviewResult(detail.status) ? detail.result : null
  const status = detail?.status
  const notice = status && noticeKey(status)
  const conversation = detail?.session_id && status !== 'withdrawn' ? studyConversationHref(detail.session_id, workspace) : null
  const isLearning = detail?.session_id === null
  const learningSource = isLearning && status !== 'withdrawn'
    ? studyLearningSourceHref(detail?.source_href, detail?.source_kind, workspace) : null
  const SourceIcon = detail?.source_kind === 'mastery' ? GraduationCap
    : detail?.source_kind === 'practice' ? ListChecks : MessageSquareText
  const latestRevision = detail?.latest_revision ?? 0
  const canChange = canWrite && !!detail && latestRevision <= detail.revision
  const resultReady = !!result
  useEffect(() => {
    if (!section || !resultReady || focusedSection.current === section) return
    const heading = scrollRoot.current?.querySelector<HTMLElement>(`[data-continue-section="${section}"]`)
    if (!heading) return
    focusedSection.current = section
    heading.focus({ preventScroll: true })
    heading.scrollIntoView?.({ block: 'start' })
  }, [resultReady, section])

  async function run(action: ReviewAction | 'download') {
    if (!scope || !target || !detail || controller.current || !isReviewScopeCurrent(scope) || (action !== 'download' && !canChange)) return
    const operation = new AbortController()
    controller.current = operation
    const timeout = setTimeout(() => operation.abort(), 10_000)
    setBusy(true)
    setError(null)
    try {
      if (action === 'download') {
        const blob = await downloadStudyReview(workspace, target, operation.signal)
        if (operation.signal.aborted || !isReviewScopeCurrent(scope)) return
        const objectUrl = URL.createObjectURL(blob)
        try {
          const anchor = document.createElement('a')
          anchor.href = objectUrl
          anchor.download = `study-review-${target.id}-r${target.revision}.md`
          anchor.click()
        } finally {
          setTimeout(() => URL.revokeObjectURL(objectUrl), 1_000)
        }
      } else {
        const saved = await submitReviewAction(workspace, target, action, operation.signal, action === 'request_changes' ? note.trim() : undefined)
        if (operation.signal.aborted || !isReviewScopeCurrent(scope)) return
        if (saved.id !== target.id) throw new Error('Action response identifies a different review')
        setChanges(false)
        setNote('')
        invalidateStudyReviews(workspace)
        if (saved.revision !== target.revision) router.replace(reviewHref(saved, workspace))
        else refresh()
      }
    } catch (failure) {
      if (controller.current !== operation || !isReviewScopeCurrent(scope)) return
      setChanges(false)
      if (studyReviewDenied(failure)) refresh()
      else setError(failure instanceof StudyReviewHttpError && failure.status === 409 ? 'actionStale' : 'actionError')
    } finally {
      clearTimeout(timeout)
      if (controller.current === operation) controller.current = null
      setBusy(false)
    }
  }

  return <FeaturePage scrollRef={scrollRoot} className="[&>[data-page-container]]:px-4 md:[&>[data-page-container]]:px-9">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-x-4">
      <Link href={reviewInboxHref(workspace)} prefetch={false} className={textLink}><ArrowLeft aria-hidden size={16} />{t('studyReview.backInbox')}</Link>
      {conversation && <Link href={conversation} prefetch={false} className={textLink}>{t('studyReview.backConversation')}</Link>}
      {learningSource && <Link href={learningSource} prefetch={false} className={textLink}>{t('studyReview.openLearningSource')}</Link>}
    </div>
    <PageHeader title={detail?.title || t('studyReview.title')} description={detail && status !== 'withdrawn' ? t('studyReview.revision', { revision: detail.revision }) : undefined} />
    <ReviewLoadState view={target && checking ? { kind: 'loading' } : scope && target ? view : { kind: 'unavailable' }} refresh={refresh} unavailable={t('studyReview.resultUnavailable')} />
    {detail && <div data-study-review-id={detail.id} data-study-review-revision={detail.revision} className="min-w-0 space-y-5">
      <p role="status"><ReviewStatusChip status={detail.status} /></p>
      {status === 'withdrawn' ? <InlineAlert tone="warning">{t('studyReview.withdrawn')}</InlineAlert> : <>
        {latestRevision > detail.revision && <InlineAlert tone="info" action={
          <Link href={reviewHref({ id: detail.id, revision: latestRevision }, workspace, section)} prefetch={false} className={textLink}>{t('continue.openNewRevision', { revision: latestRevision })}</Link>
        }><span role="status">{t('continue.newRevision', { revision: latestRevision })}</span></InlineAlert>}
        {detail.older_source && <InlineAlert tone="info">{t('studyReview.olderSource')}</InlineAlert>}
        {notice && <InlineAlert tone="warning">{t(notice)}</InlineAlert>}
        {error && <InlineAlert tone="warning" action={<Button variant="secondary" onClick={refresh}>{t('studyReview.checkStatus')}</Button>}>{t('studyReview.' + error)}</InlineAlert>}
        <div className="flex min-w-0 items-start gap-3 rounded-xl border border-border p-3.5">
          <SourceIcon aria-hidden className="mt-0.5 shrink-0 text-muted-foreground" size={19} />
          <div className="min-w-0 space-y-1 text-sm [overflow-wrap:anywhere]">
            {(detail.source_label || detail.source_title) && <p className="font-semibold">{detail.source_label || detail.source_title}</p>}
            {detail.source_label && detail.source_title && <p className="text-xs text-muted-foreground">{detail.source_title}</p>}
            <p className="flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground"><LockKeyhole aria-hidden size={13} />{t('studyReview.private')}<span aria-hidden>·</span><ReviewDate value={detail.updated_at} />
              {detail.message_ids && <><span aria-hidden>·</span>{t('studyReview.selected', { count: detail.message_ids.length })}</>}
            </p>
            {detail.source_revision && <p className="text-xs text-muted-foreground" title={detail.source_revision}>{t('studyReview.sourceVersion', { revision: detail.source_revision.slice(0, 12) })}</p>}
          </div>
        </div>
        <ReviewProgress item={detail} />
        {canWrite && result && result.questions.length > 0 && <Link href={guidedReviewHref(detail, workspace)} prefetch={false}
          className="inline-flex min-h-11 w-fit items-center gap-2 rounded-xl bg-primary px-4 text-sm font-medium text-primary-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
          {t('studyReview.guided.start')}<ArrowRight aria-hidden size={16} />
        </Link>}
        {result && <ResultSections result={result} open={setCitation} isLearning={isLearning} keep={value => scope && (
          <KeepPlaceButton workspace={workspace} place={{ kind: 'review', id: detail.id, revision: detail.revision, section: value }} />
        )} />}
        <div className="sticky bottom-0 flex min-w-0 flex-wrap items-center gap-2 border-t border-border bg-background pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] [&>button]:min-h-11">
          {canChange && (status === 'ready' || status === 'partial') && <>
            <Button onClick={() => void run(status === 'ready' ? 'complete' : 'accept_partial')} disabled={busy}>
              <Check aria-hidden size={16} />{t(status === 'ready' ? 'studyReview.complete' : 'studyReview.acceptPartial')}
            </Button>
            <Button variant="secondary" onClick={() => setChanges(true)} disabled={busy}><Pencil aria-hidden size={15} />{t('studyReview.changes')}</Button>
          </>}
          {result && <Button variant="ghost" onClick={() => void run('download')} disabled={busy}><Download aria-hidden size={16} />{t('studyReview.markdown')}</Button>}
          {canChange && (status === 'queued' || status === 'working' || status === 'blocked' || status === 'partial') && <Button variant="secondary" onClick={() => void run('cancel')} disabled={busy}>{t('studyReview.cancel')}</Button>}
          {canChange && status === 'failed' && <Button onClick={() => void run('retry')} disabled={busy}>{t('studyReview.tryAgain')}</Button>}
          {(status === 'stopping' || status === 'stop_not_confirmed') && <Button variant="secondary" onClick={refresh}>{t('studyReview.checkStatus')}</Button>}
        </div>
        {changes && result && <ReviewDialog open title={t('studyReview.changes')} onClose={() => setChanges(false)} busy={busy}
          footer={<Button disabled={busy || !canChange} onClick={() => void run('request_changes')}>{t('studyReview.sendChanges')}</Button>}>
          {!canChange && latestRevision > detail.revision && <InlineAlert tone="info">{t('continue.newRevision', { revision: latestRevision })}</InlineAlert>}
          <Field label={t('studyReview.changeNote')}><textarea data-autofocus rows={4} maxLength={600} value={note} onChange={event => setNote(event.target.value)}
            className="w-full rounded-lg border border-border bg-background p-3" disabled={busy} /></Field>
        </ReviewDialog>}
        {citation && result && <ReviewDialog open title={t(isLearning ? 'studyReview.sourcePassage' : 'studyReview.sourceMessage')} onClose={() => setCitation(null)}>
          <blockquote className="whitespace-pre-wrap leading-relaxed [overflow-wrap:anywhere]">{citation.quote}</blockquote>
          {detail.session_id && <Link href={studyConversationHref(detail.session_id, workspace, citation.message_id, detail.branch_id)} prefetch={false} className={textLink}>{t('studyReview.openConversation')}</Link>}
          {learningSource && <Link href={learningSource} prefetch={false} className={textLink}>{t('studyReview.openLearningSource')}</Link>}
        </ReviewDialog>}
      </>}
    </div>}
  </FeaturePage>
}
