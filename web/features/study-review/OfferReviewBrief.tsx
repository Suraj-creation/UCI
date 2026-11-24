'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ArrowRight, GraduationCap, ListChecks, LockKeyhole } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { newId } from '@/features/responsibilities/pending'
import { recoveryPrincipalSnapshot } from '@/lib/recovery-principal'
import { Button, Field, InlineAlert } from '@/shared/ui'
import { admitOfferReview, checkReviewCommand, readOfferReview, StudyReviewHttpError } from './api'
import { ReviewLoadState } from './ReviewCards'
import { ReviewCriteriaFields } from './ReviewCriteriaFields'
import { ReviewDialog } from './ReviewDialog'
import { reviewHref, type OfferReviewAdmission, type OfferReviewTarget, type ReviewMetadata, type ReviewScope } from './model'
import { forgetPendingOfferReview, readPendingOfferReview, rememberPendingOfferReview } from './pending'
import { invalidateStudyReviews, isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

type Resolution = 'sending' | 'checking' | 'unknown' | 'notSent'
type Issue = 'offerStale' | 'admitError' | 'storageError'
type Draft = { revision: string; title: string; criteria: string[] }

export default function OfferReviewBrief({ scope, target, close }: {
  scope: ReviewScope | null; target: OfferReviewTarget | null; close: () => void
}) {
  const { t } = useTranslation()
  const router = useRouter()
  const workspace = scope?.workspace
  const offerId = target?.id
  const offerVersion = target?.version
  const [pending, setPending] = useState(() => scope && offerId ? readPendingOfferReview(scope, offerId) : null)
  const [resolution, setResolution] = useState<Resolution | null>(pending ? 'unknown' : null)
  const [issue, setIssue] = useState<Issue | null>(null)
  const [acceptedHref, setAcceptedHref] = useState<string | null>(null)
  const [edit, setEdit] = useState<Draft | null>(null)
  const active = useRef<AbortController | null>(null)
  const busy = resolution === 'sending' || resolution === 'checking'
  const terminal = issue === 'offerStale'
  const read = useCallback(async (signal: AbortSignal) => {
    if (workspace === undefined || !offerId || !offerVersion) return null
    try {
      return await readOfferReview(workspace, { id: offerId, version: offerVersion }, signal)
    } catch (error) {
      if (error instanceof StudyReviewHttpError && error.status === 409) return null
      throw error
    }
  }, [offerId, offerVersion, workspace])
  const { view, refresh } = useStudyReviewRead(scope, offerId && !pending && !terminal && !acceptedHref
    ? 'offer-brief:' + offerId + ':' + offerVersion : null, read)
  useEffect(() => () => {
    const request = active.current
    active.current = null
    request?.abort()
  }, [])

  const preview = scope && !pending && !terminal && !acceptedHref && view.kind === 'ready' ? view.data : null
  const draft = preview && (edit?.revision === preview.source_revision ? edit : {
    revision: preview.source_revision, title: preview.title, criteria: preview.criteria,
  })
  const valid = !!draft?.title.trim() && draft.criteria.length > 0 && draft.criteria.every(value => value.trim())
  const stale = issue === 'offerStale' || (view.kind === 'ready' && view.data === null)
  const unavailable = !scope || !target || view.kind === 'unavailable'
  const Icon = preview?.source_kind === 'mastery' ? GraduationCap : ListChecks

  async function settle(command: OfferReviewAdmission, operation: 'send' | 'check') {
    if (!scope || !offerId || active.current || !isReviewScopeCurrent(scope)) return
    if (operation === 'send') {
      try { rememberPendingOfferReview(scope, offerId, command) }
      catch { setIssue('storageError'); return }
      setPending(command)
    }
    const request = new AbortController()
    const identity = recoveryPrincipalSnapshot()
    const live = () => active.current === request && recoveryPrincipalSnapshot() === identity &&
      isReviewScopeCurrent(scope)
    active.current = request
    const timeout = setTimeout(() => request.abort(), 10_000)
    setIssue(null)
    setResolution(operation === 'send' ? 'sending' : 'checking')
    function release() {
      forgetPendingOfferReview(scope!, offerId!, command)
      setPending(null)
      setResolution(null)
    }
    try {
      const receipt: ReviewMetadata = operation === 'send'
        ? await admitOfferReview(scope.workspace, offerId, command, request.signal)
        : await checkReviewCommand(scope.workspace, command.command_id, request.signal)
      if (!live()) return
      request.signal.throwIfAborted()
      if (!receipt || typeof receipt.id !== 'string' || !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(receipt.id) ||
          !Number.isSafeInteger(receipt.revision) || receipt.revision <= 0 || receipt.session_id !== null ||
          (receipt.source_kind !== 'mastery' && receipt.source_kind !== 'practice')) throw new Error('Invalid learning review receipt')
      release()
      const href = reviewHref(receipt, scope.workspace)
      setAcceptedHref(href)
      invalidateStudyReviews(scope.workspace)
      router.replace(href)
    } catch (error) {
      if (!live()) return
      if (operation === 'check') {
        setResolution(error instanceof StudyReviewHttpError && error.status === 404 &&
          error.code === 'receipt_missing' ? 'notSent' : 'unknown')
      } else if (error instanceof StudyReviewHttpError && [400, 409, 422].includes(error.status)) {
        release()
        setIssue(error.status === 409 ? 'offerStale' : 'admitError')
      } else {
        // An access check can withhold the response after the review was saved.
        setResolution('unknown')
      }
    } finally {
      clearTimeout(timeout)
      if (active.current === request) active.current = null
    }
  }

  function confirm() {
    if (!preview || !draft || !valid || pending || active.current) return
    let commandId
    try { commandId = newId() }
    catch { setIssue('storageError'); return }
    void settle({ offer_version: preview.offer_version, source_revision: preview.source_revision,
      command_id: commandId, title: draft.title.trim(), criteria: draft.criteria.map(value => value.trim()) }, 'send')
  }

  return <ReviewDialog open title={t('studyReview.brief')} description={preview ? t('studyReview.briefHint') : undefined}
    onClose={close} busy={busy} size="lg"
    className="[&>footer]:px-4 [&>footer]:pb-[max(1rem,env(safe-area-inset-bottom))]"
    footer={<div className="flex w-full min-w-0 flex-wrap items-center justify-between gap-2">
      <Button variant="ghost" className="min-h-11" disabled={busy} onClick={close}>
        {t(acceptedHref ? 'studyReview.close' : 'Cancel')}
      </Button>
      {acceptedHref && <Link href={acceptedHref} prefetch={false}
        className="inline-flex min-h-11 items-center rounded-lg bg-primary px-3 text-sm font-medium text-primary-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
        {t('studyReview.open')}
      </Link>}
      {pending && resolution === 'unknown' && <Button variant="secondary" className="min-h-11"
        onClick={() => void settle(pending, 'check')}>{t('studyReview.checkSaved')}</Button>}
      {pending && resolution === 'notSent' && <Button className="min-h-11"
        onClick={() => void settle(pending, 'send')}>{t('studyReview.tryAgain')}</Button>}
      {preview && <Button className="min-h-11" disabled={!valid || busy} onClick={confirm}>
        {t('studyReview.prepare')}<ArrowRight aria-hidden size={16} />
      </Button>}
    </div>}>
    <div data-autofocus tabIndex={-1} className="min-w-0 space-y-4 [overflow-wrap:anywhere] outline-none">
      {pending && resolution && <InlineAlert tone={busy ? 'info' : 'warning'}>
        {t('studyReview.recovery.' + resolution)}
      </InlineAlert>}
      {!pending && !acceptedHref && (unavailable ? <InlineAlert tone="warning">{t('studyReview.offerUnavailable')}</InlineAlert>
        : stale ? <InlineAlert tone="warning">{t('studyReview.offerStale')}</InlineAlert>
          : <ReviewLoadState view={view} refresh={refresh} />)}
      {issue && !terminal && <InlineAlert role="alert" tone="warning">{t('studyReview.' + issue)}</InlineAlert>}
      {preview && draft && <>
        <section aria-label={t('studyReview.selectedSource')} className="flex min-w-0 items-start gap-3 rounded-xl border border-border px-3 py-2.5">
          <Icon aria-hidden size={18} className="mt-0.5 shrink-0 text-primary" />
          <div className="min-w-0 space-y-1">
            <p className="text-xs font-medium text-muted-foreground">{t(preview.source_kind === 'mastery' ? 'studyReview.sourceMastery' : 'studyReview.sourcePractice')}</p>
            <p className="text-sm font-semibold">{preview.source_label}</p>
            <p className="text-sm text-muted-foreground">{preview.source_title}</p>
          </div>
        </section>
        <div className="flex min-w-0 items-start gap-3 rounded-xl bg-info-surface p-3 text-info-foreground">
          <LockKeyhole className="mt-0.5 shrink-0" size={18} aria-hidden />
          <div className="min-w-0"><p className="text-sm font-semibold">{t('studyReview.private')}</p>
            <p className="mt-1 text-sm">{t('studyReview.offerPrivacy')}</p></div>
        </div>
        <Field label={t('studyReview.reviewTitle')}>
          <input className="min-h-11 w-full rounded-lg border border-border bg-background px-3 py-2"
            maxLength={120} value={draft.title} disabled={busy} required
            onChange={event => setEdit({ ...draft, title: event.target.value })} />
        </Field>
        <div className="space-y-1">
          <p className="text-sm font-semibold">{t('studyReview.deliverable')}</p>
          <p className="text-sm leading-relaxed text-muted-foreground">{t('studyReview.offerDeliverable')}</p>
        </div>
        <ReviewCriteriaFields criteria={draft.criteria} change={criteria => setEdit({ ...draft, criteria })} disabled={busy} />
        <p className="text-sm text-muted-foreground">{t('studyReview.offerReturn')}</p>
      </>}
    </div>
  </ReviewDialog>
}
