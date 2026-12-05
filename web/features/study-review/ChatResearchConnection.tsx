'use client'

import Link from 'next/link'
import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { newId } from '@/features/responsibilities/pending'
import { Button, Field, InlineAlert } from '@/shared/ui'
import { StudyReviewHttpError } from './api'
import { admitResearchConnection, checkResearchCommand, listResearchConnections, previewResearchConnection } from './researchApi'
import { ResearchConnectionCards } from './ResearchConnectionCards'
import { ReviewLoadState } from './ReviewCards'
import { reviewInboxHref, type ReviewScope } from './model'
import { forgetPendingResearch, readPendingResearch, rememberPendingResearch } from './pending'
import {
  GOAL_LIMIT, QUERY_LIMIT, normalizeDraft, type ResearchAdmission, type ResearchDepth, type ResearchPreview,
} from './research'
import { invalidateStudyReviews, isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

/** The reply the learner chose and the saved question shown with it (from this browser's own transcript). */
export type ResearchLaunch = { answerMessageId: number; question: { id: number; text: string } }
type Refusal = 'stale' | 'capacity' | 'conflict' | 'refused' | 'expired'
type Outcome = 'applied' | 'unknown' | 'storage' | Refusal
type Recovery = 'sending' | 'unknown' | 'checking' | 'notSent' | Refusal
type ResearchScope = ReviewScope & { canPrepare: boolean }
const refusals = [400, 401, 403, 404, 409, 422]
const admissionRefusals: readonly Recovery[] = ['stale', 'capacity', 'conflict', 'refused', 'expired']

/**
 * A definite refusal of an admission, or null when the outcome is unknown. A 409 is told apart by its code:
 * only a changed proposal or source means "review again"; a full queue and any other conflict say what they are.
 */
function refusalOf(error: unknown): Refusal | null {
  if (error instanceof StudyReviewHttpError && error.status === 410 && error.code === 'receipt_expired') return 'expired'
  if (!(error instanceof StudyReviewHttpError) || !refusals.includes(error.status)) return null
  if (error.status !== 409) return 'refused'
  if (error.code === 'proposal_changed' || error.code === 'source_changed') return 'stale'
  return error.code === 'capacity_reached' ? 'capacity' : 'conflict'
}
const inputClass = 'min-h-11 w-full rounded-lg border border-border bg-background px-3 py-2 text-base disabled:opacity-60 sm:text-sm'

export default function ChatResearchConnection({ scope, sessionId, launch, close }: {
  scope: ResearchScope; sessionId: string; launch: ResearchLaunch | null; close: () => void
}) {
  const { t } = useTranslation()
  const { workspace, canPrepare } = scope
  const [pending, setPending] = useState(() => readPendingResearch(scope, sessionId))
  const [recovery, setRecovery] = useState<Recovery | null>(() => pending ? 'unknown' : null)
  const active = useRef<AbortController | null>(null)
  const read = useCallback((signal: AbortSignal) => listResearchConnections(workspace, { sessionId }, signal), [workspace, sessionId])
  const { view, refresh } = useStudyReviewRead(scope, 'research:chat:' + sessionId, read, 3_000)
  useEffect(() => () => {
    const request = active.current
    active.current = null
    request?.abort()
  }, [])

  // One approval is one command id. A lost answer is recovered with that id and never with a new one.
  async function send(command: ResearchAdmission): Promise<Outcome> {
    if (active.current || !isReviewScopeCurrent(scope) || !canPrepare) return 'refused'
    try {
      rememberPendingResearch(scope, command)
    } catch {
      return 'storage'
    }
    const request = new AbortController()
    active.current = request
    const timeout = setTimeout(() => request.abort(), 10_000)
    setPending(command)
    setRecovery('sending')
    try {
      const saved = await admitResearchConnection(workspace, command, request.signal)
      if (!isReviewScopeCurrent(scope) || active.current !== request) return 'unknown'
      request.signal.throwIfAborted()
      if (saved.origin?.session_id !== sessionId || saved.origin.answer_message_id !== command.answer_message_id) {
        throw new Error('Receipt does not identify this reply')
      }
      forgetPendingResearch(scope, command)
      setPending(null)
      setRecovery(null)
      close()
      invalidateStudyReviews(workspace)
      return 'applied'
    } catch (error) {
      if (!isReviewScopeCurrent(scope) || active.current !== request) return 'unknown'
      const refusal = refusalOf(error)
      if (refusal) {
        forgetPendingResearch(scope, command)
        setPending(null)
        setRecovery(refusal)
        if (refusal === 'expired') close()
        return refusal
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
      const saved = await checkResearchCommand(workspace, pending.command_id, request.signal)
      if (!isReviewScopeCurrent(scope) || active.current !== request) return
      request.signal.throwIfAborted()
      if (!saved.source_withdrawn && saved.origin?.session_id !== sessionId) throw new Error('Receipt does not identify this conversation')
      forgetPendingResearch(scope, pending)
      setPending(null)
      setRecovery(null)
      invalidateStudyReviews(workspace)
    } catch (error) {
      if (isReviewScopeCurrent(scope) && active.current === request) {
        if (refusalOf(error) === 'expired') {
          forgetPendingResearch(scope, pending)
          setPending(null)
          setRecovery('expired')
          close()
          invalidateStudyReviews(workspace)
        } else {
          setRecovery(error instanceof StudyReviewHttpError && error.status === 404 && error.code === 'receipt_missing' ? 'notSent' : 'unknown')
        }
      }
    } finally {
      clearTimeout(timeout)
      if (active.current === request) active.current = null
    }
  }

  const items = view.kind === 'ready' ? view.data : []
  const admissionError = !launch && recovery !== null && admissionRefusals.includes(recovery)
  const showStatus = items.length > 0 || view.kind === 'error' || view.kind === 'unavailable' || !!pending || admissionError
  return (
    <>
      {showStatus && <section aria-label={t('researchConnection.chatRegion')} className="min-w-0 space-y-3 sm:ml-auto sm:max-w-md">
        <div className="flex flex-wrap items-center justify-between gap-x-3">
          <h2 className="text-sm font-semibold">{t('researchConnection.heading')}</h2>
          <Link className="inline-flex min-h-11 items-center text-sm font-medium text-primary underline-offset-4 hover:underline" prefetch={false}
            href={reviewInboxHref(workspace)}>{t('researchConnection.inboxLink')}</Link>
        </div>
        <ReviewLoadState view={view} refresh={refresh} unavailable={t('researchConnection.unavailable')} />
        {items.length > 0 && <ResearchConnectionCards items={items} workspace={workspace} />}
        {admissionError && <InlineAlert role="alert" tone="warning">{t('researchConnection.' + recovery)}</InlineAlert>}
        {pending && recovery && <InlineAlert tone={recovery === 'unknown' || recovery === 'notSent' ? 'warning' : 'info'} action={
          recovery === 'unknown' ? <Button variant="secondary" onClick={() => void check()}>{t('researchConnection.checkSaved')}</Button>
            : recovery === 'notSent' && canPrepare ? <Button variant="secondary" onClick={() => void send(pending)}>{t('researchConnection.tryAgain')}</Button> : null
        }>{t('researchConnection.recovery.' + recovery)}</InlineAlert>}
      </section>}
      {launch && canPrepare && (pending && recovery !== 'sending' ? (
        <InlineAlert tone="info" action={<Button variant="secondary" onClick={close}>{t('researchConnection.cancel')}</Button>}>
          {t('researchConnection.recoverFirst')}
        </InlineAlert>
      ) : <ResearchReview scope={scope} sessionId={sessionId} launch={launch} close={close} onAdmit={send} />)}
    </>
  )
}

function Sent({ token, preview }: { token: string; preview: ResearchPreview }) {
  const { t } = useTranslation()
  const { request } = preview
  if (token === 'public_query') return <><span className="text-muted-foreground">{t('researchConnection.searchWords')}: </span><span data-research-sent="public_query" className="font-medium">{request.public_query}</span></>
  if (token === 'goal') return <><span className="text-muted-foreground">{t('researchConnection.goal')}: </span><span data-research-sent="goal">{request.goal || t('researchConnection.noGoal')}</span></>
  if (token === 'depth') return <><span className="text-muted-foreground">{t('researchConnection.depthLabel')}: </span><span>{t('researchConnection.depth.' + request.depth)}</span></>
  if (token === 'public_evidence') return <span>{t('researchConnection.sends.public_evidence')}</span>
  return <span>{token}</span>
}

/** The inline two-step review: Review request shows what will be sent; only Start research approves it. */
function ResearchReview({ scope, sessionId, launch, close, onAdmit }: {
  scope: ResearchScope; sessionId: string; launch: ResearchLaunch; close: () => void; onAdmit: (command: ResearchAdmission) => Promise<Outcome>
}) {
  const { t } = useTranslation()
  const { workspace } = scope
  const headingId = useId()
  const disclosureId = useId()
  const depthName = useId()
  const [query, setQuery] = useState('')
  const [goal, setGoal] = useState('')
  const [depth, setDepth] = useState<ResearchDepth>('overview')
  const [preview, setPreview] = useState<ResearchPreview | null>(null)
  const [busy, setBusy] = useState<'review' | 'start' | null>(null)
  const [invalid, setInvalid] = useState<'queryRequired' | 'queryInvalid' | null>(null)
  const [cleared, setCleared] = useState(false)
  const [error, setError] = useState<'previewError' | 'storageError' | Refusal | null>(null)
  const active = useRef<AbortController | null>(null)
  const starting = useRef(false)
  const heading = useRef<HTMLHeadingElement>(null)
  const disclosure = useRef<HTMLHeadingElement>(null)
  const queryInput = useRef<HTMLInputElement>(null)
  useEffect(() => {
    heading.current?.focus()
    heading.current?.scrollIntoView?.({ block: 'nearest' })
    return () => {
      const request = active.current
      active.current = null
      request?.abort()
    }
  }, [])
  useEffect(() => { if (preview) disclosure.current?.focus() }, [preview])

  // Any change to the words, goal or depth withdraws the disclosure, so a stale one is never on screen.
  function edit(change: () => void) {
    change()
    setInvalid(null)
    setError(null)
    if (preview) {
      setPreview(null)
      setCleared(true)
    }
  }

  async function review() {
    if (busy || !isReviewScopeCurrent(scope)) return
    const draft = normalizeDraft(query, goal)
    if (!draft) {
      setInvalid(query.trim() ? 'queryInvalid' : 'queryRequired')
      queryInput.current?.focus()
      return
    }
    const request = new AbortController()
    const timeout = setTimeout(() => request.abort(), 10_000)
    active.current = request
    setBusy('review')
    setInvalid(null)
    setError(null)
    setCleared(false)
    try {
      const value = await previewResearchConnection(workspace, {
        session_id: sessionId, answer_message_id: launch.answerMessageId, public_query: draft.query, goal: draft.goal, depth,
      }, request.signal)
      if (!isReviewScopeCurrent(scope) || request.signal.aborted || active.current !== request) return
      // The question shown above must be the one the server resolved, or the learner would approve a different one.
      if (value.origin.question_message_id !== launch.question.id) setError('stale')
      else setPreview(value)
    } catch (failure) {
      if (isReviewScopeCurrent(scope) && active.current === request) {
        setError(failure instanceof StudyReviewHttpError && refusals.includes(failure.status) ? 'refused' : 'previewError')
      }
    } finally {
      clearTimeout(timeout)
      if (active.current === request) {
        active.current = null
        setBusy(null)
      }
    }
  }

  async function start() {
    if (!preview || busy || starting.current || !preview.request.public_query.trim()) return
    starting.current = true
    setBusy('start')
    setError(null)
    const command: ResearchAdmission = {
      session_id: sessionId, answer_message_id: launch.answerMessageId, ...preview.request,
      proposal_digest: preview.proposal_digest, command_id: newId(),
    }
    try {
      const outcome = await onAdmit(command)
      if (outcome === 'stale') {
        setPreview(null)
        setError('stale')
      } else if (outcome === 'storage') setError('storageError')
      // A full queue or another conflict keeps the form and the preview, so a later explicit Start can try again.
      else if (outcome !== 'applied' && outcome !== 'unknown') setError(outcome)
    } finally {
      starting.current = false
      setBusy(null)
    }
  }

  const pause = busy !== null
  return (
    <section role="region" aria-labelledby={headingId} data-research-review="true" className="min-w-0 space-y-3 rounded-xl border border-border bg-card p-3.5 sm:ml-auto sm:max-w-md sm:p-4">
      <h2 id={headingId} ref={heading} tabIndex={-1} className="rounded-sm text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
        {t('researchConnection.replyAction')}
      </h2>
      <div className="min-w-0 space-y-0.5 [overflow-wrap:anywhere]">
        <p className="text-xs font-medium text-muted-foreground">{t('researchConnection.yourQuestion')}</p>
        <p className="line-clamp-3 whitespace-pre-wrap text-sm">{launch.question.text}</p>
      </div>
      <form noValidate className="min-w-0 space-y-3" onSubmit={event => { event.preventDefault(); void review() }}>
        <Field label={t('researchConnection.queryLabel')} hint={t('researchConnection.queryHelp')} error={invalid ? t('researchConnection.' + invalid) : undefined}>
          <input ref={queryInput} className={inputClass} type="text" maxLength={QUERY_LIMIT} required autoComplete="off" value={query} disabled={pause}
            onChange={event => edit(() => setQuery(event.target.value))} />
        </Field>
        <Field label={t('researchConnection.goalLabel')} hint={t('researchConnection.goalHelp')}>
          <textarea className={inputClass} rows={2} maxLength={GOAL_LIMIT} value={goal} disabled={pause}
            onChange={event => edit(() => setGoal(event.target.value))} />
        </Field>
        <fieldset className="min-w-0">
          <legend className="text-sm font-medium">{t('researchConnection.depthLabel')}</legend>
          <div className="mt-1.5 flex flex-wrap gap-2">
            {(['overview', 'methods'] as const).map(option => <label key={option}
              className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-border px-3 text-sm has-[:checked]:border-primary has-[:checked]:bg-info-surface">
              <input type="radio" name={depthName} value={option} checked={depth === option} disabled={pause}
                className="h-4 w-4 accent-primary focus-visible:outline focus-visible:outline-ring"
                onChange={() => edit(() => setDepth(option))} />
              {t('researchConnection.depth.' + option)}
            </label>)}
          </div>
        </fieldset>
        <p role="status" className={cleared && !preview ? 'text-sm text-muted-foreground' : 'sr-only'}>{cleared && !preview ? t('researchConnection.previewCleared') : ''}</p>
        {error && <InlineAlert role="alert" tone="warning">{t('researchConnection.' + error)}</InlineAlert>}
        <div className="flex flex-wrap items-center gap-2">
          <Button type="submit" variant={preview ? 'secondary' : 'primary'} className="min-h-11" loading={busy === 'review'} disabled={pause}>{t('researchConnection.review')}</Button>
          <Button variant="ghost" className="min-h-11" disabled={busy === 'start'} onClick={close}>{t('researchConnection.cancel')}</Button>
        </div>
      </form>
      {preview && <section role="region" aria-labelledby={disclosureId} data-research-disclosure="true" className="min-w-0 space-y-2 rounded-xl border border-border p-3 [overflow-wrap:anywhere]">
        <h3 id={disclosureId} ref={disclosure} tabIndex={-1} className="rounded-sm text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">{t('researchConnection.sharedHeading')}</h3>
        <dl className="space-y-2 text-sm">
          {preview.destinations.map(destination => <div key={destination.kind} data-research-destination={destination.kind}>
            <dt className="font-medium">{t(destination.kind === 'arxiv' ? 'researchConnection.toArxiv' : 'researchConnection.toModel')}
              {' '}<span className="font-normal text-muted-foreground">({[destination.host, destination.provider, destination.model].filter(Boolean).join(' · ')})</span></dt>
            <dd><ul className="ml-4 list-disc">{destination.sends.map(token => <li key={token}><Sent token={token} preview={preview} /></li>)}</ul></dd>
          </div>)}
          <div><dt className="font-medium">{t('researchConnection.staysPrivate')}</dt><dd>{t('researchConnection.staysPrivateValue')}</dd></div>
        </dl>
        <p className="text-sm text-muted-foreground">{t('researchConnection.limits', {
          papers: preview.limits.max_papers, minutes: Math.max(1, Math.round(preview.limits.deadline_seconds / 60)), days: preview.limits.retention_days,
        })}</p>
        <dl className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1 text-sm">
          <dt>{t('researchConnection.attemptLimit')}</dt><dd>{preview.limits.max_attempts}</dd>
          <dt>{t('researchConnection.searchesPerAttempt')}</dt><dd>{preview.limits.arxiv_queries_per_attempt}</dd>
          <dt>{t('researchConnection.modelCallLimit')}</dt><dd>{preview.limits.model_dispatches}</dd>
          <dt>{t('researchConnection.outputTokensPerCall')}</dt><dd>{preview.limits.max_output_tokens_per_dispatch}</dd>
        </dl>
        <Button className="min-h-11" loading={busy === 'start'} disabled={pause} onClick={() => void start()}>{t('researchConnection.start')}</Button>
      </section>}
    </section>
  )
}
