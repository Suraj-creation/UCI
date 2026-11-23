'use client'

import Link from 'next/link'
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, BookOpen, CalendarClock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { FeaturePage, PAGE_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { recoveryPrincipalSnapshot } from '@/lib/recovery-principal'
import { Button, Field, InlineAlert, StatusChip } from '@/shared/ui'
import { readGuidedReview, StudyReviewHttpError, submitGuidedReviewAction } from './api'
import { guidedSourceHref, reviewHref, reviewInboxHref, type GuidedReviewAction, type ReviewScope, type ReviewTarget } from './model'
import { ReviewDate, ReviewLoadState } from './ReviewCards'
import { isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

const prefix = 'studyReview.guided.'
const navLink = 'inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
const screenTitle = {
  question: 'title', comparison: 'compare', scheduled: 'scheduled',
  due: 'check', checked: 'checked', finished: 'finished',
} as const

export default function GuidedReviewPage({ scope, target, workspace, checking = false }: {
  scope: ReviewScope | null; target: ReviewTarget | null; workspace: string; checking?: boolean
}) {
  const { t } = useTranslation()
  const id = target?.id
  const revision = target?.revision
  const read = useCallback((signal: AbortSignal) =>
    readGuidedReview(workspace, { id: id!, revision: revision! }, signal), [id, revision, workspace])
  const { view, refresh } = useStudyReviewRead(scope, target ? 'guided:' + id + ':' + revision : null, read, 5_000)
  const [draft, setDraft] = useState<{ key: string; value: string } | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<'changed' | 'uncertain' | null>(null)
  const active = useRef<AbortController | null>(null)
  const focusHeading = useRef<HTMLHeadingElement>(null)
  const focused = useRef<string | null>(null)
  useEffect(() => () => {
    const request = active.current
    active.current = null
    request?.abort()
  }, [])

  const state = !checking && scope && target && view.kind === 'ready' ? view.data : null
  const phase = state?.phase
  const due = phase === 'due'
  const inputPhase = phase === 'question' || due
  const compared = phase === 'comparison' || phase === 'checked'
  const interactive = inputPhase || phase === 'comparison'
  const question = state && (inputPhase || compared) ? state.question : null
  const promptKey = state ? JSON.stringify([scope?.principal, workspace, id, revision, phase, state.position]) : null
  const focusKey = promptKey ? promptKey + ':' + Boolean(state?.hint) : null
  const text = draft && draft.key === promptKey ? draft.value : ''
  const href = state && !due ? guidedSourceHref(state, workspace) : null
  const source = state && !due ? state.source_label || state.source_title : null
  const title = t(prefix + (phase ? screenTitle[phase] : 'title'))
  useEffect(() => {
    if (focusKey === null) {
      focused.current = null
      return
    }
    if (focused.current === focusKey) return
    focused.current = focusKey
    focusHeading.current?.focus({ preventScroll: true })
    focusHeading.current?.scrollIntoView?.({ block: 'nearest' })
  }, [focusKey])

  async function send(action: GuidedReviewAction, answer?: string) {
    if (!scope || !target || !state?.can_write || active.current || !isReviewScopeCurrent(scope)) return
    const request = new AbortController()
    const identity = recoveryPrincipalSnapshot()
    const timeout = setTimeout(() => request.abort(), 10_000)
    active.current = request
    const live = () => active.current === request && recoveryPrincipalSnapshot() === identity && isReviewScopeCurrent(scope)
    setBusy(true)
    setError(null)
    try {
      await submitGuidedReviewAction(workspace, target, state.version, action, request.signal, answer)
      if (!live()) return
      request.signal.throwIfAborted()
    } catch (failure) {
      if (live()) setError(failure instanceof StudyReviewHttpError && failure.status === 409 ? 'changed' : 'uncertain')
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

  function answer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (text.trim()) void send(due ? 'check' : 'answer', text.trim())
  }

  return <FeaturePage className="[&>[data-page-container]]:px-4 md:[&>[data-page-container]]:px-9">
    <div className="mx-auto max-w-3xl space-y-4 pb-[max(1rem,env(safe-area-inset-bottom))]"
      aria-busy={busy || undefined} data-guided-review-phase={phase}>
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
          <h1 ref={question ? undefined : focusHeading} tabIndex={question ? undefined : -1} className={PAGE_TITLE_CLASS}>{title}</h1>
          {target && <span className="text-sm text-muted-foreground">{t('studyReview.revision', { revision: target.revision })}</span>}
        </div>
        {state && !due && state.title && <p className="text-sm font-medium">{state.title}</p>}
        {source && source !== state?.title && <p className="text-sm text-muted-foreground">{source}</p>}
      </header>
      {!state && <ReviewLoadState
        view={checking ? { kind: 'loading' } : target && scope ? view : { kind: 'unavailable' }}
        refresh={refresh} unavailable={t(prefix + 'unavailable')} />}
      {state && <>
        {error && <InlineAlert tone="warning" role="alert">{t(prefix + error)}</InlineAlert>}
        {interactive && !state.can_write && <InlineAlert>{t(prefix + 'readOnly')}</InlineAlert>}
        {question && <section className="space-y-4 rounded-xl border border-border bg-card px-4 py-4 sm:p-6 [overflow-wrap:anywhere]">
          {!due && phase !== 'checked' && <p className="text-sm font-medium text-muted-foreground">{t(prefix + 'progress', {
            position: state.position, total: state.total,
          })}</p>}
          <h2 ref={focusHeading} tabIndex={-1} className="scroll-mt-5 whitespace-pre-wrap rounded-sm font-serif text-xl font-semibold leading-snug text-foreground focus-visible:outline-ring sm:text-2xl">{question}</h2>
          {state.hint && phase === 'question' && <div className="space-y-1.5 rounded-xl bg-muted p-3 text-sm">
            <h3 className="flex items-center gap-2 font-semibold"><BookOpen aria-hidden size={16} />{t('studyReview.example')}</h3>
            <p className="whitespace-pre-wrap leading-relaxed text-muted-foreground">{state.hint}</p>
          </div>}
          {phase === 'question' && state.used_help && !state.hint && <p className="text-sm text-muted-foreground">
            {t(prefix + 'exampleUnavailable')}
          </p>}
          {inputPhase && state.can_write && promptKey && <form onSubmit={answer} className="space-y-3">
            <Field label={t(prefix + 'response')}>
              <textarea rows={4} maxLength={3000} required disabled={busy} value={text}
                onChange={event => setDraft({ key: promptKey, value: event.target.value })}
                className="min-h-28 w-full resize-y rounded-lg border border-border bg-background px-3 py-2.5 text-base leading-relaxed text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
            </Field>
            <Button type="submit" className="min-h-11 w-full sm:w-auto" disabled={!text.trim() || busy}>
              {t(prefix + (due ? 'submit' : 'compareAction'))}<ArrowRight aria-hidden size={16} />
            </Button>
          </form>}
          {phase === 'question' && state.can_write && <div className="flex min-w-0 flex-wrap gap-1 border-t border-border pt-2">
            {!state.used_help && <Button variant="ghost" className="min-h-11 whitespace-normal text-left" disabled={busy} onClick={() => void send('help')}>
              {t(prefix + 'help')}
            </Button>}
            <Button variant="ghost" className="min-h-11 whitespace-normal text-left" disabled={busy} onClick={() => void send('reveal')}>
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
          <p className="text-sm text-muted-foreground">{t(prefix + 'savedPractice')}</p>
          {phase === 'comparison' && state.can_write && <Button className="min-h-11 w-full sm:w-auto"
            disabled={busy} onClick={() => void send('advance')}>
            {t(prefix + (state.position < state.total ? 'next' : 'finish'))}<ArrowRight aria-hidden size={16} />
          </Button>}
        </section>}
        {phase === 'scheduled' && <div className="flex min-w-0 items-start gap-3 rounded-xl border border-border bg-card p-4">
          <CalendarClock aria-hidden size={20} className="mt-0.5 shrink-0 text-primary" />
          <div className="min-w-0 space-y-1">
            <p className="text-sm font-semibold">{t(prefix + 'available')}{' '}<ReviewDate value={state.due_at} /></p>
            <p className="text-sm text-muted-foreground">{t(prefix + 'comeBack')}</p>
          </div>
        </div>}
        {phase === 'finished' && <p className="text-sm text-muted-foreground">{t(prefix + 'savedPractice')}</p>}
      </>}
    </div>
  </FeaturePage>
}
