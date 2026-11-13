'use client'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { SchemaAvailability, SchemaResponsibilityDetail } from '@/contracts/generated/api'
import { Button, Dialog, Field, InlineAlert } from '@/shared/ui'
import { buildScope, trimCriterionText, trimScopeText } from './model'
import type { Lifecycle } from './useLifecycle'

const inputClass =
  'w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
export function ResponsibilityForm({
  initial,
  latest,
  availability,
  lifecycle,
  disabled,
  onClose,
  onApplied,
}: {
  initial: SchemaResponsibilityDetail | null
  latest: SchemaResponsibilityDetail | null
  availability: SchemaAvailability
  lifecycle: Lifecycle
  disabled: boolean
  onClose: () => void
  onApplied: (id: string) => void
}) {
  const { t, i18n } = useTranslation()
  const mounted = useRef(false)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])
  const [base, setBase] = useState(initial)
  const [title, setTitle] = useState(initial?.scope.title ?? '')
  const [outcome, setOutcome] = useState(initial?.scope.outcome ?? '')
  const [criteria, setCriteria] = useState([...(initial?.scope.completion_criteria ?? [''])])
  const [resume, setResume] = useState(false)
  const [reopen, setReopen] = useState(false)
  const [clock, setClock] = useState(() => Date.now())
  useEffect(() => {
    const interval = setInterval(() => setClock(Date.now()), 1000)
    return () => clearInterval(interval)
  }, [])
  const scope = buildScope(title, outcome, criteria)
  const characterCount = (value: string) => [...trimScopeText(value)].length
  const countError = (used: number, limit: number) =>
    t('{{used}} / {{limit}} characters', { used, limit })
  const titleLength = characterCount(title),
    outcomeLength = characterCount(outcome)
  const record = base?.record
  const changed =
    !!record &&
    (!latest ||
      latest.record.record_version !== record.record_version ||
      latest.record.scope_version !== record.scope_version ||
      latest.record.control_version !== record.control_version)
  const blocked =
    disabled ||
    lifecycle.busy ||
    !scope ||
    changed ||
    (record?.state === 'cancelled' && !reopen) ||
    (!!record && !latest?.record.allowed_commands.includes('revise'))
  async function save() {
    if (!scope || blocked) return
    await lifecycle.submit(
      record
        ? {
            operation: 'revise',
            responsibility_id: record.responsibility_id,
            expected_record_version: record.record_version,
            expected_scope_version: record.scope_version,
            expected_control_version: record.control_version,
            scope,
            resume_after_revision: record.state === 'paused' && resume,
            reopen_cancelled: record.state === 'cancelled' && reopen,
          }
        : { operation: 'admit', accept_tracking: true, scope },
      applied => {
        if (mounted.current) onApplied(applied.responsibility_id)
      }
    )
  }
  const format = (value: string) => new Date(value).toLocaleString(i18n.language)
  return (
    <Dialog
      open
      title={t(record ? 'responsibilities.reviseTitle' : 'responsibilities.formTitle')}
      description={t(
        record ? 'responsibilities.reviseExplanation' : 'responsibilities.reviewScope'
      )}
      onClose={onClose}
      closeLabel={t('responsibilities.close')}
      busy={lifecycle.busy}
      closeOnBackdrop={false}
      footer={
        <>
          <Button variant="secondary" disabled={lifecycle.busy} onClick={onClose}>
            {t('responsibilities.close')}
          </Button>
          <Button
            form="responsibility-scope"
            type="submit"
            disabled={!!blocked}
            loading={lifecycle.busy}
          >
            {t(record ? 'responsibilities.saveRevision' : 'responsibilities.accept')}
          </Button>
        </>
      }
    >
      <form
        id="responsibility-scope"
        className="space-y-4"
        onSubmit={e => {
          e.preventDefault()
          void save()
        }}
      >
        <Field
          label={t('responsibilities.titleLabel')}
          error={titleLength > 160 ? countError(titleLength, 160) : undefined}
        >
          <input
            required
            className={inputClass}
            value={title}
            onChange={e => setTitle(e.target.value)}
          />
        </Field>
        <Field
          label={t('responsibilities.outcomeLabel')}
          error={outcomeLength > 4000 ? countError(outcomeLength, 4000) : undefined}
        >
          <textarea
            required
            rows={3}
            className={inputClass}
            value={outcome}
            onChange={e => setOutcome(e.target.value)}
          />
        </Field>
        <fieldset className="min-w-0 space-y-3">
          <legend className="text-sm font-medium">{t('responsibilities.criteriaGroup')}</legend>
          {criteria.map((criterion, index) => {
            const length = [...trimCriterionText(criterion)].length
            return (
              <div key={index} className="space-y-1">
                <Field
                  label={t('responsibilities.criterion', { number: index + 1 })}
                  error={
                    length > 1000 || (criterion && !length) ? countError(length, 1000) : undefined
                  }
                >
                  <textarea
                    required
                    rows={2}
                    className={inputClass}
                    value={criterion}
                    onChange={e =>
                      setCriteria(
                        criteria.map((value, i) => (i === index ? e.target.value : value))
                      )
                    }
                  />
                </Field>
                <Button
                  variant="ghost"
                  disabled={criteria.length === 1}
                  onClick={() => setCriteria(criteria.filter((_, i) => i !== index))}
                >
                  {t('responsibilities.removeCriterion', { number: index + 1 })}
                </Button>
              </div>
            )
          })}
          <Button
            variant="secondary"
            disabled={criteria.length >= 20}
            onClick={() => setCriteria([...criteria, ''])}
          >
            {t('responsibilities.addCriterion')}
          </Button>
        </fieldset>
        {record && (
          <p className="text-sm text-muted-foreground">
            {t('responsibilities.scopeVersion', { version: record.scope_version })} →{' '}
            {t('responsibilities.scopeVersion', { version: record.scope_version + 1 })}
          </p>
        )}
        {record?.state === 'paused' && (
          <label className="flex min-h-10 items-center gap-2 text-sm">
            <input type="checkbox" checked={resume} onChange={e => setResume(e.target.checked)} />
            {t('responsibilities.resumeAfterRevision')}
          </label>
        )}
        {record?.state === 'cancelled' && (
          <label className="flex min-h-10 items-center gap-2 text-sm">
            <input type="checkbox" checked={reopen} onChange={e => setReopen(e.target.checked)} />
            {t('responsibilities.reopenCancelled')}
          </label>
        )}
        <InlineAlert title={t('responsibilities.noExecution')}>
          {t('responsibilities.planningOnly')}
        </InlineAlert>
        <dl className="space-y-2 text-xs text-muted-foreground">
          <div>
            <dt>
              {t('Expires in {{seconds}} seconds', {
                seconds: Math.max(
                  0,
                  Math.ceil((Date.parse(availability.evaluation_expires_at!) - clock) / 1000)
                ),
              })}
            </dt>
            <dd>
              <time dateTime={availability.evaluation_expires_at!}>
                {format(availability.evaluation_expires_at!)}
              </time>
            </dd>
          </div>
          <div>
            <dt>{t('Read only')}</dt>
            <dd>
              {format(availability.evaluation_expires_at!)} –{' '}
              <time dateTime={availability.inspection_until!}>
                {format(availability.inspection_until!)}
              </time>
            </dd>
          </div>
        </dl>
        {latest && record && (changed || base !== initial) && (
          <section
            aria-label={t('responsibilities.currentScope')}
            className="space-y-3 rounded-lg border border-border p-3 text-sm"
          >
            <h3 className="font-semibold">{t('responsibilities.currentScope')}</h3>
            <p className="text-xs text-muted-foreground">
              {t('responsibilities.scopeVersion', { version: latest.scope.scope_version })}
            </p>
            <dl className="space-y-2">
              <div>
                <dt className="font-medium">{t('responsibilities.titleLabel')}</dt>
                <dd className="break-words">{latest.scope.title}</dd>
              </div>
              <div>
                <dt className="font-medium">{t('responsibilities.outcomeLabel')}</dt>
                <dd className="whitespace-pre-wrap break-words">{latest.scope.outcome}</dd>
              </div>
              <div>
                <dt className="font-medium">{t('responsibilities.criteriaGroup')}</dt>
                <dd>
                  <ul className="list-disc pl-5">
                    {latest.scope.completion_criteria.map((criterion, i) => (
                      <li key={i} className="whitespace-pre-wrap break-words">
                        {criterion}
                      </li>
                    ))}
                  </ul>
                </dd>
              </div>
            </dl>
          </section>
        )}
        {changed && (
          <InlineAlert
            tone="warning"
            action={
              <Button
                variant="secondary"
                onClick={() => {
                  if (latest) {
                    setBase(latest)
                    setReopen(false)
                    setResume(false)
                  } else lifecycle.retry()
                }}
              >
                {t('responsibilities.refresh')}
              </Button>
            }
          >
            {t('responsibilities.versionConflict')}
          </InlineAlert>
        )}
        {lifecycle.notice && (
          <InlineAlert tone="warning">{t('responsibilities.' + lifecycle.notice)}</InlineAlert>
        )}
        {lifecycle.pending.length > 0 && !lifecycle.busy && (
          <Button variant="secondary" onClick={() => void lifecycle.recover()}>
            {t('responsibilities.checkReceipt')}
          </Button>
        )}
      </form>
    </Dialog>
  )
}
