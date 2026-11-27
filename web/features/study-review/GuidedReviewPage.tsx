'use client'

import Link from 'next/link'
import { useCallback, useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { ArrowLeft, ArrowRight, BookOpen } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { FeaturePage, PAGE_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { PracticeAnswerField } from '@/components/learning/practice/PracticeAnswerField'
import { randomUuid } from '@/lib/random-uuid'
import { recoveryPrincipalSnapshot } from '@/lib/recovery-principal'
import { Button, Field, InlineAlert, StatusChip } from '@/shared/ui'
import { openGuidedCheck, readCommand, readGuidedReview, StudyReviewHttpError, submitGuidedReviewAction } from './api'
import { ConfidenceChips, OutcomeLine, RatingGroup, SelfAssessment, confidenceLevels } from './GuidedCheck'
import { ScheduledView, ScheduleStep } from './GuidedSchedule'
import { formatDue, formatMoment, formatTime } from './guidedFormat'
import {
  guidedSourceHref, reviewHref, reviewInboxHref, reviewTarget,
  type CheckOpenEntry, type GuidedCommand, type GuidedReview, type ReviewScope, type ReviewTarget,
} from './model'
import { forgetPendingCheck, readPendingCheck, rememberPendingCheck, type PendingGuidedCommand } from './pending'
import { ReviewLoadState } from './ReviewCards'
import { isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

const prefix = 'studyReview.guided.'
const navLink = 'inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
const headingFocus = 'scroll-mt-5 rounded-sm focus-visible:outline-ring'
const screenTitle = {
  question: 'title', comparison: 'compare', scheduled: 'scheduled',
  due: 'check', submitted: 'submitted', checked: 'checked', finished: 'finished',
} as const

type Confidence = typeof confidenceLevels[number]
type Fields = Omit<GuidedCommand, 'command_id' | 'revision' | 'version'>
type ErrorKind = 'changed' | 'uncertain' | 'practice' | 'rejected' | 'remind' | 'remindSchedule'
/** What the learner may know about a check or rating that was sent: never a guess about whether it committed. */
type Recovery = { kind: 'checking' | 'saved' | 'gone' | 'unconfirmed'; version: number } | { kind: 'missing'; command: PendingGuidedCommand }
/** The review version the recovered command was sent against: once the view moves past it, its controls are free again. */
const recoveredVersion = (recovery: Recovery) => recovery.kind === 'missing' ? recovery.command.version : recovery.version
/** A command that never committed can be sent again only while the view still asks for exactly that action. */
const accepts = (state: GuidedReview, command: PendingGuidedCommand) => state.version === command.version &&
  (command.action === 'check' ? state.phase === 'due' : state.phase === 'submitted' && state.needs_rating)

/** State that belongs to one review revision: it falls back to its initial value when the page moves to another. */
function useScoped<T>(key: string | null, initial: T) {
  const [slot, setSlot] = useState<{ key: string | null; value: T }>({ key, value: initial })
  const set = useCallback((value: T) => setSlot({ key, value }), [key])
  return [slot.key === key ? slot.value : initial, set] as const
}

function pendingOf(command: GuidedCommand): PendingGuidedCommand {
  return {
    command_id: command.command_id!, action: command.action as 'check' | 'rate', version: command.version,
    ...(command.answer === undefined ? {} : { answer: command.answer }),
    ...(command.confidence === undefined ? {} : { confidence: command.confidence }),
    ...(command.rating === undefined ? {} : { rating: command.rating }),
  }
}

export default function GuidedReviewPage({ scope, target, workspace, checking = false }: {
  scope: ReviewScope | null; target: ReviewTarget | null; workspace: string; checking?: boolean
}) {
  const { t, i18n } = useTranslation()
  const id = target?.id
  const revision = target?.revision
  const targetKey = scope && target ? JSON.stringify([scope.principal, workspace, id, revision]) : null
  const initialRead = useRef<{ signal: AbortSignal; projection?: GuidedReview } | null>(null)
  // Reset before the shared reader starts its first request for this destination.
  useEffect(() => { initialRead.current = null }, [targetKey])
  const read = useCallback(async (signal: AbortSignal) => {
    if (!initialRead.current) initialRead.current = { signal }
    const projection = await readGuidedReview(workspace, { id: id!, revision: revision! }, signal)
    if (initialRead.current?.signal === signal && !signal.aborted) initialRead.current.projection = projection
    return projection
  }, [id, revision, workspace])
  const { view, refresh } = useStudyReviewRead(scope, target ? 'guided:' + id + ':' + revision : null, read, 5_000)
  const [draft, setDraft] = useState<{ key: string; value: string } | null>(null)
  const [confidenceChoice, setConfidenceChoice] = useState<{ key: string; value: Confidence | null } | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useScoped<ErrorKind | null>(targetKey, null)
  const [stale, setStale] = useScoped(targetKey, false)
  const [recovery, setRecovery] = useScoped<Recovery | null>(targetKey, null)
  const [reminderRefusals, setReminderRefusals] = useScoped(targetKey, 0)
  const [announcement, announce] = useScoped(targetKey, '')
  const active = useRef<AbortController | null>(null)
  const looking = useRef<AbortController | null>(null)
  const titleHeading = useRef<HTMLHeadingElement>(null)
  const questionHeading = useRef<HTMLHeadingElement>(null)
  const staleHeading = useRef<HTMLHeadingElement>(null)
  const ratingHeading = useRef<HTMLHeadingElement>(null)
  const outcomeLine = useRef<HTMLParagraphElement>(null)
  const focused = useRef<string | null>(null)
  const ratingFocused = useRef(false)
  const acted = useRef<string | null>(null)
  const seenOutcome = useRef<string | null>(null)
  const navigation = useRef<{ key: string; entry: CheckOpenEntry; settled: boolean } | null>(null)
  useEffect(() => () => {
    const request = active.current
    active.current = null
    request?.abort()
    looking.current?.abort()
  }, [])

  const state = !checking && scope && target && view.kind === 'ready' ? view.data : null
  const phase = state?.phase
  const due = phase === 'due'
  const practice = state?.binding === 'practice'
  const item = practice ? state?.check ?? null : null
  const objective = item?.kind === 'objective' && item.options && Object.keys(item.options).length > 0 ? item : null
  const needsRating = phase === 'submitted' && state?.needs_rating === true
  const inputPhase = phase === 'question' || due
  const compared = phase === 'comparison' || phase === 'submitted' || phase === 'checked'
  const interactive = inputPhase || phase === 'comparison' || needsRating
  const question = state && (inputPhase || compared) ? state.question : null
  const outcome = state?.outcome ?? null
  const staleVisible = stale && (phase === 'submitted' || phase === 'checked') && state?.submitted_at != null
  const promptKey = state ? JSON.stringify([scope?.principal, workspace, id, revision, phase, state.position]) : null
  const focusKey = promptKey ? JSON.stringify([promptKey, Boolean(state?.hint), staleVisible, needsRating, Boolean(outcome)]) : null
  const text = draft && draft.key === promptKey ? draft.value : ''
  const confidence = confidenceChoice && confidenceChoice.key === promptKey ? confidenceChoice.value : null
  const href = state && !due ? guidedSourceHref(state, workspace) : null
  const source = state && !due ? state.source_label || state.source_title : null
  const title = t(prefix + (phase === 'due' && practice ? 'practiceCheck' : phase ? screenTitle[phase] : 'title'))
  const recoveryShown = recovery?.kind === 'missing' && state && !accepts(state, recovery.command) ? null : recovery
  const formLocked = recoveryShown !== null && !(state && state.version !== recoveredVersion(recoveryShown))
  const staleMessage = staleVisible ? t(prefix + 'stale', { time: formatTime(i18n.language, state?.submitted_at) }) : null
  const readKind = view.kind

  useEffect(() => {
    if (checking || !targetKey || !scope || !id || revision === undefined || !isReviewScopeCurrent(scope)) return
    if (navigation.current?.key === targetKey && navigation.current.settled) return
    const url = new URL(window.location.href)
    const destination = reviewTarget(url.searchParams)
    if (url.searchParams.get('guided') !== '1' || destination?.id !== id || destination.revision !== revision) return
    if (navigation.current?.key !== targetKey) {
      const entries = url.searchParams.getAll('entry')
      const [marker] = entries
      const entry = entries.length === 1 && (marker === 'due_checks' || marker === 'continue') ? marker : 'direct'
      navigation.current = { key: targetKey, entry, settled: false }
      if (entries.length > 0) {
        url.searchParams.delete('entry')
        window.history.replaceState(null, '', url.pathname + url.search + url.hash)
      }
    }

    const visit = navigation.current
    if (readKind === 'loading') return
    // Only the projection for the arrival can record an open. A check becoming due in the background cannot.
    visit.settled = true
    if (state?.phase === 'due' && state.can_write && state === initialRead.current?.projection) {
      void openGuidedCheck(workspace, id, { command_id: randomUuid(), revision, entry: visit.entry }, AbortSignal.timeout(10_000))
        .catch(() => undefined)
    }
  }, [checking, id, readKind, revision, scope, state, targetKey, workspace])

  useEffect(() => {
    if (focusKey === null) {
      focused.current = null
      return
    }
    if (focused.current === focusKey) return
    focused.current = focusKey
    const element = staleVisible ? staleHeading.current
      : needsRating ? ratingHeading.current
      : ratingFocused.current && outcome ? outcomeLine.current
      : inputPhase ? questionHeading.current : titleHeading.current
    ratingFocused.current = needsRating && !staleVisible
    const target = element ?? titleHeading.current
    target?.focus({ preventScroll: true })
    target?.scrollIntoView?.({ block: 'nearest' })
  }, [focusKey, inputPhase, needsRating, outcome, staleVisible])

  // The stale-tab message is announced once, when it replaces the check control.
  useEffect(() => {
    if (staleMessage) announce(staleMessage)
  }, [staleMessage, announce])

  // The outcome is announced when it changes after the learner's own check or rating, never on a plain page load.
  const outcomeState = outcome?.state ?? null
  const outcomeText = !outcome || outcome.state === 'pending' ? null
    : outcome.state === 'refused' ? t(prefix + 'announce.notRecorded')
    : t(prefix + 'announce.recorded' + (outcome.native_due_at ? '' : 'NoDue'), {
      rating: t(prefix + 'rating.' + outcome.rating), due: formatDue(i18n.language, outcome.native_due_at),
    })
  useEffect(() => {
    if (seenOutcome.current === outcomeState) return
    seenOutcome.current = outcomeState
    if (acted.current === targetKey && outcomeText && !staleVisible) announce(outcomeText)
  }, [outcomeState, outcomeText, targetKey, staleVisible, announce])

  const lookup = useCallback(async (pending: PendingGuidedCommand) => {
    if (!scope || !target) return
    looking.current?.abort()
    const request = new AbortController()
    looking.current = request
    const timeout = setTimeout(() => request.abort(), 10_000)
    const live = () => looking.current === request && isReviewScopeCurrent(scope)
    acted.current = targetKey
    setRecovery({ kind: 'checking', version: pending.version })
    try {
      const found = await readCommand(workspace, pending.command_id, request.signal)
      if (!live()) return
      if (found.state === 'saved') {
        forgetPendingCheck(scope, target, pending.command_id)
        setRecovery({ kind: 'saved', version: pending.version })
        announce(t(prefix + 'announce.saved'))
        refresh()
      } else if (found.state === 'unavailable') {
        forgetPendingCheck(scope, target, pending.command_id)
        setRecovery({ kind: 'gone', version: pending.version })
        refresh()
      } else {
        setRecovery({ kind: 'missing', command: pending })
      }
    } catch (failure) {
      if (!live()) return
      // Only a 404 says the check is gone; an expired session (401, 403) proves nothing about the receipt.
      if (failure instanceof StudyReviewHttpError && failure.status === 404) {
        forgetPendingCheck(scope, target, pending.command_id)
        setRecovery({ kind: 'gone', version: pending.version })
        refresh()
      } else {
        setRecovery({ kind: 'unconfirmed', version: pending.version })
      }
    } finally {
      clearTimeout(timeout)
      if (looking.current === request) looking.current = null
    }
  }, [scope, target, targetKey, workspace, refresh, announce, setRecovery, t])

  // A check or rating sent before this page loaded (or whose reply was lost) is looked up, never resent.
  // Only the review's identity restarts this: a parent that rebuilds `target` each render must not repeat the lookup.
  const latest = useRef({ lookup, scope, target })
  useEffect(() => { latest.current = { lookup, scope, target } })
  useEffect(() => {
    const { lookup: ask, scope: current, target: review } = latest.current
    if (checking || !targetKey || !current || !review) return
    const pending = readPendingCheck(current, review)
    if (pending) void ask(pending)
  }, [checking, targetKey])

  // A command that never committed, for a view another command has already settled, is forgotten rather than offered again.
  const staleMissing = recovery?.kind === 'missing' && recoveryShown === null ? recovery.command : null
  useEffect(() => {
    if (!staleMissing || !scope || !target) return
    forgetPendingCheck(scope, target, staleMissing.command_id)
    setRecovery(null)
  }, [staleMissing, scope, target, setRecovery])

  // Back online with an unconfirmed command: ask again, still without resending.
  const unconfirmed = recovery?.kind === 'unconfirmed'
  useEffect(() => {
    if (!unconfirmed || !targetKey) return
    const retry = () => {
      const { lookup: ask, scope: current, target: review } = latest.current
      const pending = current && review && readPendingCheck(current, review)
      if (pending) void ask(pending)
    }
    window.addEventListener('online', retry)
    return () => window.removeEventListener('online', retry)
  }, [unconfirmed, targetKey])

  async function send(command: GuidedCommand) {
    if (!scope || !target || !state?.can_write || active.current || !isReviewScopeCurrent(scope)) return
    const native = command.action === 'check' || command.action === 'rate'
    const request = new AbortController()
    const identity = recoveryPrincipalSnapshot()
    const timeout = setTimeout(() => request.abort(), 10_000)
    active.current = request
    const live = () => active.current === request && recoveryPrincipalSnapshot() === identity && isReviewScopeCurrent(scope)
    setBusy(true)
    setError(null)
    setRecovery(null)
    if (native) {
      // Kept until the reply or the receipt lookup says what happened, so a lost reply is never resent blindly.
      rememberPendingCheck(scope, target, pendingOf(command))
      acted.current = targetKey
      if (practice) announce(t(prefix + 'announce.saving'))
    }
    try {
      const next = await submitGuidedReviewAction(workspace, target, command, request.signal)
      if (!live()) return
      request.signal.throwIfAborted()
      if (native) forgetPendingCheck(scope, target, command.command_id)
      announceResult(command, next)
    } catch (failure) {
      if (live()) fail(failure, command)
    } finally {
      clearTimeout(timeout)
      if (active.current === request) {
        const shouldRefresh = live()
        active.current = null
        setBusy(false)
        if (shouldRefresh) refresh()
      }
    }
  }

  function announceResult(command: GuidedCommand, next: GuidedReview) {
    if (command.action === 'advance' && next.phase === 'scheduled') {
      const scheduled = t(prefix + 'announce.scheduled', { date: formatMoment(i18n.language, next.due_at) })
      announce(next.remind ? scheduled + ' ' + t(prefix + 'announce.reminderOn') : scheduled)
    } else if (command.action === 'remind') {
      announce(t(prefix + (next.remind ? 'announce.reminderOn' : 'announce.reminderStopped')))
    }
  }

  function fail(failure: unknown, command: GuidedCommand) {
    if (!scope || !target) return
    const native = command.action === 'check' || command.action === 'rate'
    const status = failure instanceof StudyReviewHttpError ? failure.status : null
    const rejected = () => native && forgetPendingCheck(scope, target, command.command_id)
    if (status === 409) {
      rejected()
      if (command.action === 'check') setStale(true)
      if (command.action === 'advance' && command.remind) {
        // The server refuses a reminder it has not enabled, or the review moved: nothing was scheduled either way.
        setReminderRefusals(reminderRefusals + 1)
        setError('remindSchedule')
      } else {
        setError(command.action === 'remind' ? 'remind' : 'changed')
      }
    } else if (status === 503 && failure instanceof StudyReviewHttpError && failure.code === 'native_source_unavailable') {
      rejected()
      setError('practice')
    } else if (status === 404) {
      rejected()
    } else if (status !== null && status >= 400 && status < 500) {
      rejected()
      setError('rejected')
    } else if (native) {
      void lookup(pendingOf(command))
    } else {
      setError('uncertain')
    }
  }

  function build(fields: Fields): GuidedCommand {
    return { ...fields, command_id: randomUuid(), revision: target!.revision, version: state!.version }
  }

  function resubmit(pending: PendingGuidedCommand) {
    const { command_id, action, version, answer, confidence: sure, rating } = pending
    void send({
      command_id, revision: target!.revision, version, action,
      ...(answer === undefined ? {} : { answer }), ...(sure === undefined ? {} : { confidence: sure }),
      ...(rating === undefined ? {} : { rating }),
    })
  }

  function answer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = text.trim()
    if (!value || !state) return
    if (!due) return void send(build({ action: 'answer', answer: value }))
    void send(build({ action: 'check', answer: value, ...(objective && confidence ? { confidence } : {}) }))
  }

  function submitWithKeyboard(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  const lastQuestion = state ? state.position >= state.total : false
  const compareActions = phase === 'comparison' && state?.can_write

  return <FeaturePage className="[&>[data-page-container]]:px-4 md:[&>[data-page-container]]:px-9">
    <div className="mx-auto max-w-3xl space-y-4 pb-[max(1rem,env(safe-area-inset-bottom))]"
      aria-busy={busy || undefined} data-guided-review-phase={phase}>
      <p role="status" aria-live="polite" aria-atomic="true" className="sr-only">{announcement}</p>
      <div className="flex min-w-0 flex-wrap items-center justify-between gap-x-5">
        <Link href={target && state && !due ? reviewHref(target, workspace) : reviewInboxHref(workspace)} prefetch={false} className={navLink}>
          <ArrowLeft aria-hidden size={16} />
          {t(target && state && !due ? prefix + 'back' : 'studyReview.backInbox')}
        </Link>
        {href && <Link href={href} prefetch={false} className={navLink}>
          {t(state?.source_kind === 'chat' ? 'studyReview.openConversation' : 'studyReview.openLearningSource')}
        </Link>}
      </div>
      <header className="min-w-0 space-y-2 border-b border-border pb-4 [overflow-wrap:anywhere]">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
          <h1 ref={titleHeading} tabIndex={-1} className={PAGE_TITLE_CLASS}>{title}</h1>
          {target && <span className="text-sm text-muted-foreground">{t('studyReview.revision', { revision: target.revision })}</span>}
        </div>
        {state && !due && state.title && <p className="text-sm font-medium">{state.title}</p>}
        {source && source !== state?.title && <p className="text-sm text-muted-foreground">{source}</p>}
      </header>
      {!state && <ReviewLoadState
        view={checking ? { kind: 'loading' } : target && scope ? view : { kind: 'unavailable' }}
        refresh={refresh} unavailable={t(prefix + 'unavailable')} />}
      {state && <>
        {error && !staleVisible && <InlineAlert tone="warning">{t(prefix + (error === 'changed' || error === 'uncertain' ? error : 'error.' + error))}</InlineAlert>}
        {staleMessage && <h2 ref={staleHeading} tabIndex={-1} className={'font-serif text-lg font-semibold ' + headingFocus}>{staleMessage}</h2>}
        {recoveryShown && <RecoveryNotice recovery={recoveryShown} busy={busy}
          onResubmit={resubmit} onCheckAgain={() => {
            const pending = scope && target && readPendingCheck(scope, target)
            if (pending) void lookup(pending)
          }} />}
        {interactive && !state.can_write && <InlineAlert>{t(prefix + 'readOnly')}</InlineAlert>}
        {question && <section className="space-y-4 rounded-xl border border-border bg-card px-4 py-4 sm:p-6 [overflow-wrap:anywhere]">
          {inputPhase && !due && <p className="text-sm font-medium text-muted-foreground">{t(prefix + 'progress', {
            position: state.position, total: state.total,
          })}</p>}
          {due && practice && <p className="text-sm text-muted-foreground">{t(prefix + 'practiceNote')}</p>}
          <h2 ref={inputPhase ? questionHeading : undefined} tabIndex={-1} className={'whitespace-pre-wrap font-serif text-xl font-semibold leading-snug text-foreground sm:text-2xl ' + headingFocus}>{question}</h2>
          {state.hint && phase === 'question' && <div className="space-y-1.5 rounded-xl bg-muted p-3 text-sm">
            <h3 className="flex items-center gap-2 font-semibold"><BookOpen aria-hidden size={16} />{t('studyReview.example')}</h3>
            <p className="whitespace-pre-wrap leading-relaxed text-muted-foreground">{state.hint}</p>
          </div>}
          {phase === 'question' && state.used_help && !state.hint && <p className="text-sm text-muted-foreground">
            {t(prefix + 'exampleUnavailable')}
          </p>}
          {inputPhase && state.can_write && promptKey && !formLocked && <form onSubmit={answer} className="space-y-3">
            {due && objective ? <>
              <PracticeAnswerField id={'check-' + id} multi={objective.multi} options={objective.options} answer={text}
                onChange={value => setDraft({ key: promptKey, value })} disabled={busy} />
              <ConfidenceChips name={'confidence-' + id} value={confidence} disabled={busy}
                onChange={value => setConfidenceChoice({ key: promptKey, value })} />
            </> : <Field label={t(prefix + 'response')}>
              <textarea rows={4} maxLength={3000} required disabled={busy} value={text}
                onKeyDown={submitWithKeyboard}
                onChange={event => setDraft({ key: promptKey, value: event.target.value })}
                className="min-h-28 w-full resize-y rounded-lg border border-border bg-background px-3 py-2.5 text-base leading-relaxed text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
            </Field>}
            <Button type="submit" className="min-h-11 w-full sm:w-auto" disabled={!text.trim() || busy}>
              {t(prefix + (due ? 'submitCheck' : 'compareAction'))}<ArrowRight aria-hidden size={16} />
            </Button>
          </form>}
          {phase === 'question' && state.can_write && <div className="flex min-w-0 flex-wrap gap-1 border-t border-border pt-2">
            {!state.used_help && <Button variant="ghost" className="min-h-11 whitespace-normal text-left" disabled={busy} onClick={() => void send(build({ action: 'help' }))}>
              {t(prefix + 'help')}
            </Button>}
            <Button variant="ghost" className="min-h-11 whitespace-normal text-left" disabled={busy} onClick={() => void send(build({ action: 'reveal' }))}>
              {t(prefix + 'reveal')}
            </Button>
          </div>}
        </section>}
        {compared && <section className="space-y-4 rounded-xl border border-border bg-card p-4 [overflow-wrap:anywhere] sm:p-6">
          {phase === 'comparison' && state.used_help && <StatusChip tone="neutral">{t(prefix + 'assisted')}</StatusChip>}
          <div className={'grid min-w-0 gap-4' + (state.answer && state.reference ? ' sm:grid-cols-2' : '')}>
            {state.answer && <div className="min-w-0 space-y-1.5">
              <h3 className="text-sm font-semibold">{t(prefix + 'response')}</h3>
              <p className="whitespace-pre-wrap text-sm leading-relaxed">{state.answer}</p>
            </div>}
            {state.reference && <div className="min-w-0 space-y-1.5">
              <h3 className="text-sm font-semibold">{t(prefix + 'reference')}</h3>
              <p className="whitespace-pre-wrap text-sm leading-relaxed">{state.reference}</p>
            </div>}
          </div>
          {!(practice && phase !== 'comparison') && <p className="text-sm text-muted-foreground">{t(prefix + 'savedPractice')}</p>}
          {needsRating && state.can_write && !formLocked && <RatingGroup ref={ratingHeading} disabled={busy}
            onRate={rating => void send(build({ action: 'rate', rating }))} />}
          {outcome && <OutcomeLine ref={outcomeLine} outcome={outcome} />}
          {phase === 'checked' && state.binding === 'private' && state.can_write && <SelfAssessment
            value={state.self_assessment} disabled={busy}
            onChoose={choice => void send(build({ action: 'self_assess', self_assessment: choice }))} />}
          {phase === 'checked' && state.binding === 'private' && !state.can_write && state.self_assessment && <SelfAssessment
            value={state.self_assessment} disabled onChoose={() => undefined} />}
          {compareActions && !lastQuestion && <Button className="min-h-11 w-full sm:w-auto"
            disabled={busy} onClick={() => void send(build({ action: 'advance' }))}>
            {t(prefix + 'next')}<ArrowRight aria-hidden size={16} />
          </Button>}
          {compareActions && lastQuestion && <ScheduleStep practice={practice} total={state.total} busy={busy} refusals={reminderRefusals}
            remindable={state.can_remind}
            onSchedule={({ remind, window }) => void send(build({ action: 'advance', window, ...(remind ? { remind: true } : {}) }))} />}
        </section>}
        {phase === 'scheduled' && <ScheduledView state={state} busy={busy}
          onRemind={window => void send(build({ action: 'remind', remind: true, window }))}
          onStop={() => void send(build({ action: 'remind', remind: false }))} />}
        {phase === 'finished' && <p className="text-sm text-muted-foreground">{t(prefix + 'savedPractice')}</p>}
      </>}
    </div>
  </FeaturePage>
}

function RecoveryNotice({ recovery, busy, onResubmit, onCheckAgain }: {
  recovery: Recovery; busy: boolean; onResubmit: (command: PendingGuidedCommand) => void; onCheckAgain: () => void
}) {
  const { t } = useTranslation()
  if (recovery.kind === 'checking') return <p className="text-sm text-muted-foreground">{t(prefix + 'recovery.checking')}</p>
  if (recovery.kind === 'saved') return <p className="text-sm font-medium">{t(prefix + 'recovery.saved')}</p>
  if (recovery.kind === 'gone') return <InlineAlert tone="warning">{t(prefix + 'recovery.gone')}</InlineAlert>
  if (recovery.kind === 'missing') {
    return <InlineAlert tone="warning" action={<Button variant="secondary" className="min-h-11" disabled={busy}
      onClick={() => onResubmit(recovery.command)}>{t(prefix + 'recovery.submitAgain')}</Button>}>
      {t(prefix + 'recovery.missing')}
    </InlineAlert>
  }
  return <InlineAlert tone="warning" action={<Button variant="secondary" className="min-h-11" onClick={onCheckAgain}>
    {t(prefix + 'recovery.checkAgain')}
  </Button>}>{t(prefix + 'recovery.unconfirmed')}</InlineAlert>
}
