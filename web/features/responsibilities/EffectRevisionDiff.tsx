'use client'

import { useId, useLayoutEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { InlineAlert } from '@/shared/ui'
import { EFFECT_READ_INTERVAL_MS, readEffectDetail } from './effectsApi'
import { parentMatches, reviewCurrent, type EffectDetail } from './effectsModel'
import type { Summary } from './model'
import type { Qualified } from './useAvailability'

const P = 'responsibilitiesEffects.'
const reviewLabels = {
  pending: 'reviewPending',
  approved: 'reviewApproved',
  rejected: 'reviewRejected',
  consumed: 'reviewConsumed',
  invalidated: 'reviewInvalidated',
  needs_fresh_review: 'reviewFresh',
} as const

type Props = { prior: EffectDetail; gate: Qualified; record: Summary; now: number }
type ExactDetail = EffectDetail & { action: NonNullable<EffectDetail['action']> }
type Read = { kind: 'checking' | 'unavailable' | 'hidden' } | { kind: 'ready'; value: ExactDetail }

function inScope(detail: EffectDetail, gate: Qualified, record: Summary): detail is ExactDetail {
  const payload = detail.action?.payload
  return (
    !!payload &&
    !!gate.owner.reviewedContext &&
    detail.responsibility_id === record.responsibility_id &&
    payload.responsibility_id === record.responsibility_id &&
    parentMatches(detail.parent, record) &&
    gate.owner.principal === 'user:' + payload.account_id &&
    payload.workspace_id === gate.owner.workspace &&
    payload.store_epoch === gate.availability.store_epoch &&
    payload.scope_version <= record.scope_version
  )
}

export function EffectRevisionDiff({ prior, gate, record, now }: Props) {
  if (!gate.current() || !prior.historical || !inScope(prior, gate, record)) return null
  const key = JSON.stringify([
    gate.owner.principal, gate.owner.workspace, gate.owner.reviewedContext, gate.availability.store_epoch,
    record.responsibility_id, record.last_seq, record.record_version, record.scope_version,
    record.control_version, prior.revision, prior.intent.intent_id, prior.action.action_id, prior.action.digest,
  ])
  return <Comparison key={key} prior={prior} gate={gate} record={record} now={now} />
}

function Comparison({ prior, gate, record, now }: Omit<Props, 'prior'> & { prior: ExactDetail }) {
  const { t } = useTranslation()
  const heading = useId()
  const [read, setRead] = useState<Read>({ kind: 'checking' })
  const [binding] = useState(() => ({ gate, record }))
  const { intent_id: intentId, generation } = prior.intent
  const { generation: priorGeneration } = prior.action
  const { revision } = prior
  const expected = prior.action_history.find(entry => entry.generation === generation)
  const expectedAction = expected?.action_id
  const expectedDigest = expected?.digest
  const isCurrent = gate.current

  useLayoutEffect(() => {
    const abort = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined
    const live = () => !abort.signal.aborted && isCurrent()
    const onPrincipalChanged = () => {
      if (isCurrent()) return
      abort.abort()
      setRead({ kind: 'hidden' })
    }
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, onPrincipalChanged)
    const refresh = () => {
      void readEffectDetail(binding.gate, binding.record.responsibility_id, intentId, abort.signal)
        .then(current => {

          if (!live()) return
          if (
            !inScope(current, binding.gate, binding.record) ||
            current.revision !== revision ||
            current.action.generation <= priorGeneration ||
            current.action.action_id !== expectedAction ||
            current.action.digest !== expectedDigest
          ) {
            setRead({ kind: 'unavailable' })
            return
          }
          setRead({ kind: 'ready', value: current })
        })
        .catch(() => {
          if (live()) setRead({ kind: 'unavailable' })
        })
        .finally(() => {
          if (live()) timer = setTimeout(refresh, EFFECT_READ_INTERVAL_MS)
        })
    }
    refresh()
    return () => {
      clearTimeout(timer)
      abort.abort()
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, onPrincipalChanged)
    }
  }, [binding, expectedAction, expectedDigest, intentId, isCurrent, priorGeneration, revision])

  if (read.kind === 'hidden' || !gate.current()) return null
  const current = read.kind === 'ready' ? read.value : null
  return (
    <section aria-labelledby={heading} className="min-w-0 space-y-3 border-t border-border pt-4">
      <h4 className="text-sm font-medium" id={heading}>{t(P + 'diffTitle')}</h4>
      {current ? (
        <DiffFields prior={prior} current={current} gate={gate} record={record} now={now} />
      ) : (
        <InlineAlert tone={read.kind === 'checking' ? 'info' : 'warning'}>
          {t(P + (read.kind === 'checking' ? 'diffChecking' : 'diffUnavailable'))}
        </InlineAlert>
      )}
    </section>
  )
}

function DiffFields({ prior, current, gate, record, now }: {
  prior: ExactDetail; current: ExactDetail; gate: Qualified; record: Summary; now: number
}) {
  const { t } = useTranslation()
  const before = prior.action.payload
  const after = current.action.payload
  const priorMessage = before.operation === 'message.send' ? before : null
  const currentMessage = after.operation === 'message.send' ? after : null
  const priorDocument = before.operation === 'document.update' ? before : null
  const currentDocument = after.operation === 'document.update' ? after : null
  const operation = (value: typeof before.operation) =>
    t(P + (value === 'message.send' ? 'messageOperation' : 'documentOperation'))
  function status(detail: ExactDetail) {
    const review = detail.approval
    if (!review) return t(P + 'noDecision')
    if (review.status === 'pending') {
      if (!detail.historical && !gate.availability.read_only &&
          detail.decision_availability === 'review_expired') return t(P + 'savedReviewExpired')
      if (detail.historical || !reviewCurrent(detail, gate.owner, record, now))
        return t(P + 'reviewFresh')
    }
    return t(P + reviewLabels[review.status])
  }
  const fields = [
    { label: 'diffReviewStatus', before: status(prior), after: status(current) },
    { label: 'diffOperation', before: operation(before.operation), after: operation(after.operation) },
    { label: 'target', before: before.target, after: after.target },
    { label: 'audience', before: priorMessage?.audience, after: currentMessage?.audience },
    { label: 'subject', before: priorMessage?.subject, after: currentMessage?.subject },
    { label: 'body', before: priorMessage?.body, after: currentMessage?.body },
    { label: 'expectedVersion', before: priorDocument?.expected_version, after: currentDocument?.expected_version },
    { label: 'replacementContent', before: priorDocument?.content, after: currentDocument?.content },
    { label: 'scopeVersion', before: before.scope_version, after: after.scope_version },
    { label: 'actionPermissionVersion', before: before.permission_version, after: after.permission_version },
  ]
  const versionLabels = [
    t(P + 'diffPrior', { version: prior.action.generation }),
    t(P + 'diffCurrent', { version: current.action.generation }),
  ]
  return (
    <dl className="min-w-0 divide-y divide-border">
      {fields.filter(field => field.before !== undefined || field.after !== undefined).map(field => (
        <div className="space-y-2 py-3" key={field.label}>
          <dt className="flex flex-wrap gap-x-2 text-sm font-medium">
            {t(P + field.label)}
            {field.before !== field.after && (
              <span className="text-xs text-muted-foreground">{t(P + 'diffChanged')}</span>
            )}
          </dt>
          <dd className="grid min-w-0 gap-3 sm:grid-cols-2">
            {[field.before, field.after].map((value, index) => (
              <div key={versionLabels[index]} className="min-w-0">
                <p className="text-xs text-muted-foreground">{versionLabels[index]}</p>
                <p className="whitespace-pre-wrap break-words text-sm [overflow-wrap:anywhere]">
                  {value ?? t(P + 'diffNotApplicable')}
                </p>
              </div>
            ))}
          </dd>
        </div>
      ))}
    </dl>
  )
}
