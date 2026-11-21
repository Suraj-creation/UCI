'use client'

import Link from 'next/link'
import { ArrowRight, LockKeyhole, MessageSquareText } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { newId } from '@/features/responsibilities/pending'
import { Button, Field, InlineAlert } from '@/shared/ui'
import { admitStudyReview, checkReviewCommand, listStudyReviews, previewStudyReview, readReviewSource, StudyReviewHttpError } from './api'
import { ReviewCards, ReviewDate, ReviewLoadState } from './ReviewCards'
import { ReviewDialog } from './ReviewDialog'
import { selectedMessageIds, reviewInboxHref, type ReviewAdmission, type ReviewedSource, type ReviewScope, type SourceSelection } from './model'
import { forgetPendingReview, readPendingReview, rememberPendingReview } from './pending'
import { invalidateStudyReviews, isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

export type ReviewLaunch = { messageId: number; branchId?: number }
type AdmissionOutcome = 'applied' | 'unknown' | 'stale' | 'refused' | 'storage'
type Recovery = 'sending' | 'checking' | 'unknown' | 'notSent' | 'refused' | 'stale'
const selectionLimit = 20

export default function ChatStudyReview({ scope, sessionId, launch, close, canPrepare }: {
  scope: ReviewScope; sessionId: string; launch: ReviewLaunch | null; close: () => void; canPrepare: boolean
}) {
  const { t } = useTranslation()
  const { workspace } = scope
  const [pending, setPending] = useState(() => readPendingReview(scope, sessionId))
  const [recovery, setRecovery] = useState<Recovery | null>(() => pending ? 'unknown' : null)
  const active = useRef<AbortController | null>(null)
  const read = useCallback((signal: AbortSignal) => listStudyReviews(workspace, { sessionId }, signal), [workspace, sessionId])
  const { view, refresh } = useStudyReviewRead(scope, 'chat:' + sessionId, read, 3_000)
  useEffect(() => () => {
    const request = active.current
    active.current = null
    request?.abort()
  }, [])

  async function send(command: ReviewAdmission): Promise<AdmissionOutcome> {
    if (active.current || !isReviewScopeCurrent(scope) || !canPrepare) return 'refused'
    try {
      rememberPendingReview(scope, command)
    } catch {
      return 'storage'
    }
    const request = new AbortController()
    active.current = request
    const timeout = setTimeout(() => request.abort(), 10_000)
    setPending(command)
    setRecovery('sending')
    try {
      const receipt = await admitStudyReview(workspace, command, request.signal)
      if (!isReviewScopeCurrent(scope) || active.current !== request) return 'unknown'
      request.signal.throwIfAborted()
      if (!receipt.id || receipt.session_id !== sessionId) throw new Error('Receipt does not identify this conversation')
      forgetPendingReview(scope, command)
      setPending(null)
      setRecovery(null)
      close()
      invalidateStudyReviews(workspace)
      return 'applied'
    } catch (error) {
      if (!isReviewScopeCurrent(scope) || active.current !== request) return 'unknown'
      if (error instanceof StudyReviewHttpError && [400, 401, 403, 404, 409, 422].includes(error.status)) {
        forgetPendingReview(scope, command)
        setPending(null)
        const reason = error.status === 409 ? 'stale' : 'refused'
        setRecovery(reason)
        return reason
      }
      setRecovery('unknown')
      close()
      return 'unknown'
    } finally {
      clearTimeout(timeout)
      if (active.current === request) active.current = null
    }
  }

  async function check() {
    if (!pending || active.current || !isReviewScopeCurrent(scope)) return
    const request = new AbortController()
    const timeout = setTimeout(() => request.abort(), 10_000)
    active.current = request
    setRecovery('checking')
    try {
      const receipt = await checkReviewCommand(workspace, pending.command_id, request.signal)
      if (!isReviewScopeCurrent(scope) || active.current !== request) return
      request.signal.throwIfAborted()
      if (!receipt.id || receipt.session_id !== sessionId) throw new Error('Receipt does not identify this conversation')
      forgetPendingReview(scope, pending)
      setPending(null)
      setRecovery(null)
      invalidateStudyReviews(workspace)
    } catch (error) {
      if (isReviewScopeCurrent(scope) && active.current === request) {
        setRecovery(error instanceof StudyReviewHttpError && error.status === 404 && error.code === 'receipt_missing' ? 'notSent' : 'unknown')
      }
    } finally {
      clearTimeout(timeout)
      if (active.current === request) active.current = null
    }
  }

  const items = view.kind === 'ready' ? view.data : []
  const admissionError = !launch && (recovery === 'stale' || recovery === 'refused')
  const showStatus = items.length > 0 || view.kind === 'error' || view.kind === 'unavailable' || !!pending || admissionError
  return (
    <>
      {showStatus && <section aria-label={t('studyReview.chatRegion')} className="min-w-0 space-y-3 sm:ml-auto sm:max-w-md">
        <div className="flex flex-wrap items-center justify-between gap-x-3">
          <h2 className="text-sm font-semibold">{t('studyReview.studyReviews')}</h2>
          <Link className="inline-flex min-h-11 items-center text-sm font-medium text-primary underline-offset-4 hover:underline" prefetch={false}
            href={reviewInboxHref(workspace)}>{t('studyReview.inboxReady')}</Link>
        </div>
        <ReviewLoadState view={view} refresh={refresh} />
        {items.length > 0 && <ReviewCards items={items} workspace={workspace} />}
        {admissionError && <InlineAlert role="alert" tone="warning">{t(recovery === 'stale' ? 'studyReview.staleSelection' : 'studyReview.admitError')}</InlineAlert>}
        {pending && recovery && <InlineAlert tone={recovery === 'unknown' || recovery === 'notSent' ? 'warning' : 'info'} action={
          recovery === 'unknown' ? <Button variant="secondary" onClick={() => void check()}>{t('studyReview.checkSaved')}</Button>
            : recovery === 'notSent' && canPrepare ? <Button variant="secondary" onClick={() => void send(pending)}>{t('studyReview.tryAgain')}</Button> : null
        }>{t('studyReview.recovery.' + recovery)}</InlineAlert>}
      </section>}
      {launch && canPrepare && (pending && recovery !== 'sending' ? (
        <ReviewDialog open title={t('studyReview.checkSaved')} onClose={close} footer={<Button onClick={close}>{t('studyReview.close')}</Button>}>
          <p>{t('studyReview.recoverFirst')}</p>
        </ReviewDialog>
      ) : <ReviewBriefDialog scope={scope} sessionId={sessionId} launch={launch} close={close} onAdmit={send} />)}
    </>
  )
}

export function ReviewBriefDialog({ scope, sessionId, launch, close, onAdmit }: {
  scope: ReviewScope; sessionId: string; launch: ReviewLaunch; close: () => void
  onAdmit: (command: ReviewAdmission) => Promise<AdmissionOutcome>
}) {
  const { t } = useTranslation()
  const [selection, setSelection] = useState<number[] | null>(null)
  const [brief, setBrief] = useState<{ preview: ReviewedSource; selection: SourceSelection } | null>(null)
  const [title, setTitle] = useState('')
  const [criteria, setCriteria] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const active = useRef<AbortController | null>(null)
  const titleInput = useRef<HTMLInputElement>(null)
  const { workspace } = scope
  const read = useCallback((signal: AbortSignal) => readReviewSource(workspace, sessionId, launch.branchId, signal), [workspace, sessionId, launch.branchId])
  const { view, refresh } = useStudyReviewRead(scope, 'source:' + sessionId + ':' + launch.branchId, read)
  useEffect(() => () => {
    const request = active.current
    active.current = null
    request?.abort()
  }, [])
  useEffect(() => { if (brief) titleInput.current?.focus() }, [brief])

  const source = view.kind === 'ready' ? view.data : null
  const items = source?.messages ?? []
  const defaultId = items.find(message => message.id === launch.messageId)?.id ?? items.at(-1)?.id
  const ids = selectedMessageIds(items, selection ?? (defaultId === undefined ? [] : [defaultId]))
  const chosen = new Set(ids)
  const chosenMessages = items.filter(message => chosen.has(message.id))
  const valid = !!title.trim() && criteria.length > 0 && criteria.every(value => value.trim())

  async function onPreview() {
    if (!source || !ids.length || active.current || !isReviewScopeCurrent(scope)) return
    const request = new AbortController()
    const timeout = setTimeout(() => request.abort(), 10_000)
    active.current = request
    setBusy(true)
    setError(null)
    const selected: SourceSelection = { session_id: sessionId, message_ids: ids, ...(source.branch_id ? { branch_id: source.branch_id } : {}) }
    try {
      const value = await previewStudyReview(workspace, selected, request.signal)
      if (!isReviewScopeCurrent(scope) || request.signal.aborted) return
      if (value.message_count !== ids.length || !value.source_revision || !Array.isArray(value.criteria)) throw new Error('Preview selection changed')
      setBrief({ preview: value, selection: selected })
      setTitle(value.title)
      setCriteria(value.criteria)
    } catch (failure) {
      if (isReviewScopeCurrent(scope)) {
        if (failure instanceof StudyReviewHttpError && failure.status === 409) refresh()
        setError('previewError')
      }
    } finally {
      clearTimeout(timeout)
      if (active.current === request) {
        active.current = null
        setBusy(false)
      }
    }
  }

  async function onConfirm() {
    if (!brief || !valid || busy || !source || !isReviewScopeCurrent(scope)) return
    setBusy(true)
    setError(null)
    try {
      const result = await onAdmit({ ...brief.selection, source_revision: brief.preview.source_revision,
        command_id: newId(), title: title.trim(), criteria: criteria.map(value => value.trim()) })
      if (result === 'stale') {
        setBrief(null)
        refresh()
        setError('staleSelection')
      } else if (result === 'refused' || result === 'storage') setError(result === 'refused' ? 'admitError' : 'storageError')
    } catch {
      setError('storageError')
    } finally {
      setBusy(false)
    }
  }

  return (
    <ReviewDialog open title={t(brief ? 'studyReview.brief' : 'studyReview.select')} busy={busy} onClose={close}
      description={t(brief ? 'studyReview.briefHint' : 'studyReview.selectHint')} size={brief ? 'lg' : 'xl'}
      className="[&>footer]:px-4 [&>footer]:pb-[max(1rem,env(safe-area-inset-bottom))]"
      footer={<div className="flex w-full flex-wrap items-center justify-between gap-2">
        {brief ? <Button variant="ghost" onClick={() => { setBrief(null); setError(null) }} disabled={busy}>{t('studyReview.editSource')}</Button> : (
          <span className="text-sm text-muted-foreground" role="status">{t('studyReview.selected', { count: ids.length })}</span>
        )}
        <Button className="min-h-11" disabled={busy || !source || (brief ? !valid : ids.length === 0)} onClick={() => void (brief ? onConfirm() : onPreview())}>
          {t(brief ? 'studyReview.prepare' : 'studyReview.brief')}<ArrowRight aria-hidden size={16} />
        </Button>
      </div>}>
      <div className="space-y-4">
        {error && <InlineAlert role="alert" tone="warning">{t('studyReview.' + error)}</InlineAlert>}
        <ReviewLoadState view={view} refresh={refresh} empty={!items.length ? t('studyReview.emptySource') : undefined} />
        {source && !brief && <div className="grid min-w-0 gap-4 md:grid-cols-[minmax(0,1fr)_13rem]">
          <fieldset className="min-w-0 space-y-2">
            <legend className="mb-2 font-semibold">{t('studyReview.thisConversation')}</legend>
            {items.length > selectionLimit && <p className="text-sm text-muted-foreground">{t('studyReview.selectionLimit', { count: selectionLimit })}</p>}
            {items.map((message, i) => <label key={message.id} className="flex min-h-11 cursor-pointer items-start gap-3 rounded-xl border border-border px-3 py-2.5 hover:bg-muted has-[:checked]:border-primary has-[:checked]:bg-info-surface">
              <input type="checkbox" checked={chosen.has(message.id)} disabled={busy || (ids.length >= selectionLimit && !chosen.has(message.id))} className="mt-1 h-4 w-4 shrink-0 accent-primary focus-visible:outline focus-visible:outline-ring" data-autofocus={i === 0 ? true : undefined}
                onChange={event => setSelection(event.target.checked ? [...ids, message.id] : ids.filter(id => id !== message.id))} />
              <span className="block min-w-0 space-y-1 [overflow-wrap:anywhere]">
                <span className="flex flex-wrap gap-x-2 text-xs text-muted-foreground"><strong>{t(message.role === 'user' ? 'studyReview.you' : 'studyReview.aven')}</strong><ReviewDate value={message.created_at} /></span>
                <span className="block text-sm leading-relaxed">{message.text.split(/\r?\n/).find(line => line.trim())?.slice(0, 220)}</span>
              </span>
            </label>)}
          </fieldset>
          <aside className="hidden min-w-0 self-start space-y-2 rounded-xl border border-border p-3.5 md:block">
            <p className="text-sm font-semibold">{t('studyReview.selectedSource')}</p>
            <p className="text-sm text-muted-foreground [overflow-wrap:anywhere]">{source.source_title}</p>
            <p className="text-sm text-muted-foreground">{t('studyReview.selected', { count: ids.length })}</p>
          </aside>
        </div>}
        {source && brief && <>
          <div className="flex items-start gap-3 rounded-xl bg-info-surface p-3 text-info-foreground"><LockKeyhole className="mt-0.5 shrink-0" size={18} aria-hidden />
            <div><p className="text-sm font-semibold">{t('studyReview.private')}</p><p className="mt-1 text-sm">{t('studyReview.privateHint')}</p></div>
          </div>
          <Field label={t('studyReview.reviewTitle')}><input ref={titleInput} className="min-h-11 w-full rounded-lg border border-border bg-background px-3 py-2" maxLength={120} value={title} onChange={event => setTitle(event.target.value)} disabled={busy} required /></Field>
          <div className="flex min-w-0 items-start gap-3 rounded-xl border border-border px-3 py-2.5"><MessageSquareText aria-hidden size={18} className="mt-0.5 shrink-0" />
            <div className="min-w-0 [overflow-wrap:anywhere]"><p className="text-sm font-semibold">{brief.preview.source_title}</p>
              <p className="text-xs text-muted-foreground">{t(brief.preview.message_count === 1 ? 'studyReview.oneMessage' : 'studyReview.messageCount', { count: brief.preview.message_count })}</p>
              <p className="text-xs text-muted-foreground"><ReviewDate value={chosenMessages[0]?.created_at ?? null} /></p></div>
          </div>
          <div className="space-y-1"><p className="text-sm font-semibold">{t('studyReview.deliverable')}</p><p className="text-sm leading-relaxed text-muted-foreground">{t('studyReview.deliverableHint')}</p></div>
          <fieldset className="space-y-2">
            <legend className="mb-2 text-sm font-semibold">{t('studyReview.criteria')}</legend>
            {criteria.map((criterion, index) => <div key={index} className="flex items-start gap-2">
              <div className="min-w-0 flex-1"><Field label={t('studyReview.criterion', { index: index + 1 })}>
                <textarea rows={2} className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" value={criterion} maxLength={500} disabled={busy} required
                  onChange={event => setCriteria(criteria.map((value, i) => i === index ? event.target.value : value))} />
              </Field></div>
              {criteria.length > 1 && <Button variant="ghost" className="mt-4" aria-label={t('studyReview.removeCriterion', { index: index + 1 })} disabled={busy}
                onClick={() => setCriteria(criteria.filter((_, i) => i !== index))}>{t('studyReview.remove')}</Button>}
            </div>)}
            {criteria.length < 20 && <Button variant="secondary" disabled={busy} onClick={() => setCriteria([...criteria, ''])}>{t('studyReview.addCriterion')}</Button>}
          </fieldset>
          <p className="text-sm text-muted-foreground">{t('studyReview.returnHint')}</p>
        </>}
      </div>
    </ReviewDialog>
  )
}
