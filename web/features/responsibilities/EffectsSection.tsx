'use client'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { Button, Field, InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import { EffectRequestForm } from './EffectRequestForm'
import { EffectReview } from './EffectReview'
import { EffectRevisionDiff } from './EffectRevisionDiff'
import U2Section from './U2Section'
import { isOutboundHold, parentMatches } from './effectsModel'
import { useEffectsStrings } from './effectsStrings'
import { isDraftRefusal, useEffects, type EffectFocus } from './useEffects'
import type { Summary } from './model'
import type { Qualified } from './useAvailability'
const P = 'responsibilitiesEffects.'
const statusKeys = {
  queued: 'statusQueued',
  preparing: 'statusPreparing',
  prepared: 'statusPrepared',
  approved: 'statusApproved',
  admitted: 'statusAdmitted',
  invalidated: 'statusInvalidated',
  rejected: 'statusRejected',
  cancelled: 'statusCancelled',
} as const
export function EffectsSection({
  gate,
  record,
  readCurrent,
  review,
  initialIntent,
}: {
  gate: Qualified
  record: Summary
  readCurrent: boolean
  review?: EffectFocus
  initialIntent?: string
}) {
  const { t } = useTranslation()
  const strings = useEffectsStrings()
  const controller = useEffects(gate, record, readCurrent, review, initialIntent)
  const [form, setForm] = useState<'new' | 'revise' | null>(null)
  const [compared, setCompared] = useState<string | null>(null)
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const { view, detail, status } = controller
  if (!strings) return null
  const pinnedRecovery = !!review && 'attempt' in review
  const changed = pinnedRecovery ? 'responsibilitiesInbox.changedOperation' : 'responsibilitiesInbox.changedReview'
  if (status === 'hidden') return review ? <InlineAlert tone="warning">{t(changed)}</InlineAlert> : null
  const previousAction = !review && readCurrent && !controller.stale && !controller.parentAhead &&
    detail?.historical && !controller.selectedApproval && detail.action?.action_id === controller.selectedAction
    ? detail.action : null
  const currentRead = readCurrent && !controller.stale && !controller.parentAhead
  const reviewMatches = !review || (controller.exact && currentRead)
  const canInspectPinned = !!review && controller.matchesPinned && currentRead
  const reviewExpired = detail?.decision_availability === 'review_expired' &&
    !pinnedRecovery && controller.matchesPinned && currentRead && gate.current() &&
    !gate.availability.read_only && !!view && !view.read_only &&
    parentMatches(detail.parent, record) && parentMatches(view.parent, record)
  const canShowCurrentRead = canInspectPinned && !pinnedRecovery && !detail?.historical &&
    (reviewExpired || detail?.decision_availability === 'waiting_for_window' ||
      detail?.decision_availability === 'permission_refused' ||
      detail?.decision_availability === 'occurrence_policy_refused' ||
      isOutboundHold(detail?.decision_availability))
  const openForm = (next: 'new' | 'revise') => {
    controller.clearDraftRefusal()
    setForm(next)
  }
  return (
    <section
      className="min-w-0 space-y-3 border-t border-border pt-5"
      aria-label={t(P + 'effectsTitle')}
    >
      <h3 className={PAGE_SECTION_TITLE_CLASS}>{t(P + 'effectsTitle')}</h3>
      <InlineAlert>{t(P + 'testOnly')}</InlineAlert>
      {!view && (
        <div role="status">
          <span className="sr-only">{t(P + 'loading')}</span>
          <Skeleton className="h-4 w-40" />
        </div>
      )}
      {view && (
        <>
          <p className="break-words text-xs text-muted-foreground">
            {t(P + 'context', {
              account: gate.availability.principal_id,
              workspace: gate.owner.workspace,
              parent: record.responsibility_id,
            })}
          </p>
          <p className="text-xs text-muted-foreground">
            {t(P + 'versions', {
              record: view.parent.record_version,
              scope: view.parent.scope_version,
              control: view.parent.control_version,
            })}
          </p>
          {controller.stale && (
            <InlineAlert
              tone="warning"
              action={
                <Button variant="secondary" onClick={controller.retry}>
                  {t(P + 'refresh')}
                </Button>
              }
            >
              {t(P + 'staleRead')}
            </InlineAlert>
          )}
          {controller.parentAhead && (
            <InlineAlert tone="warning">{t(P + 'parentAhead')}</InlineAlert>
          )}
          {!view.provider_available && (
            <InlineAlert tone="warning">{t(P + 'providerUnavailable')}</InlineAlert>
          )}
          {view.provider_quarantined && (
            <InlineAlert tone="warning">{t(P + 'providerQuarantined')}</InlineAlert>
          )}
          {(view.read_only || gate.availability.read_only) && (
            <InlineAlert>{t(P + 'inspectionOnly')}</InlineAlert>
          )}
          {!review && <Button
            variant="secondary"
            disabled={
              !controller.writable ||
              !view.provider_available ||
              view.provider_quarantined ||
              record.state !== 'waiting'
            }
            onClick={() => openForm('new')}
          >
            {t(P + 'newAction')}
          </Button>}
          {controller.pending.map(entry => (
            <InlineAlert
              key={entry.command_id}
              tone="warning"
              action={
                <Button
                  variant="secondary"
                  disabled={controller.busy}
                  onClick={() => void controller.recover(entry)}
                >
                  {t(P + 'inspectReceipt')}
                </Button>
              }
            >
              <p>{t(P + 'receiptPending')}</p>
              <span className="break-all text-xs">{entry.command_id}</span>
            </InlineAlert>
          ))}
          {controller.storageFailed && (
            <InlineAlert
              tone="warning"
              action={
                <Button
                  variant="secondary"
                  disabled={controller.busy}
                  onClick={() => void controller.recover()}
                >
                  {t(P + 'refresh')}
                </Button>
              }
            >
              {t(P + 'storageFailed')}
            </InlineAlert>
          )}
          {controller.notice && (!isDraftRefusal(controller.notice) || !form) && (
            <InlineAlert tone={controller.notice === 'applied' ? 'success' : 'warning'}>
              {t(P + controller.notice)}
            </InlineAlert>
          )}
          {!review && !view.intents.length && <p className="text-sm">{t(P + 'empty')}</p>}
          {!review && !!view.intents.length && (
            <ul className="flex min-w-0 flex-wrap gap-2" aria-label={t(P + 'actionHistory')}>
              {view.intents.map(item => (
                <li key={item.intent_id}>
                  <Button
                    variant="secondary"
                    aria-pressed={detail?.intent.intent_id === item.intent_id}
                    onClick={() => { setCompared(null); controller.selectIntent(item.intent_id) }}
                  >
                    <span className="break-all">{item.target}</span>
                    <StatusChip>{t(P + statusKeys[item.status])}</StatusChip>
                  </Button>
                </li>
              ))}
            </ul>
          )}
          {!review && (detail?.historical || controller.selectedAction || controller.selectedApproval) && (
            <Button
              variant="secondary"
              disabled={controller.busy}
              onClick={() => {
                setForm(null)
                setCompared(null)
                controller.selectHistory(null, null)
              }}
            >
              {t(P + 'returnCurrent')}
            </Button>
          )}
          {!review && detail && (
            <div className="min-w-0 space-y-3">
              <p className="text-xs text-muted-foreground">{t(P + 'historyBounded')}</p>
              {!!detail.action_history.length && (
                <Field label={t(P + 'versionHistory')}>
                  <select
                    className="w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm"
                    disabled={controller.busy}
                    value={controller.selectedAction ?? ''}
                    onChange={event => {
                      setForm(null)
                      setCompared(null)
                      controller.selectHistory(event.target.value || null, null)
                    }}
                  >
                    <option value="">{t(P + 'currentActionReview')}</option>
                    {detail.action_history.map(item => (
                      <option key={item.action_id} value={item.action_id}>
                        {t(P + 'historyActionOption', {
                          version: item.generation,
                          id: item.action_id,
                        })}
                      </option>
                    ))}
                  </select>
                </Field>
              )}
              {!!detail.approval_history.length && (
                <Field label={t(P + 'reviewHistory')}>
                  <select
                    className="w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm"
                    disabled={controller.busy}
                    value={controller.selectedApproval ?? ''}
                    onChange={event => {
                      setForm(null)
                      setCompared(null)
                      controller.selectHistory(
                        controller.selectedAction ?? detail.action?.action_id ?? detail.approval?.action_id ?? null,
                        event.target.value || null
                      )
                    }}
                  >
                    <option value="">{t(P + 'latestReview')}</option>
                    {detail.approval_history.map(item => (
                      <option key={item.approval_id} value={item.approval_id}>
                        {t(P + 'historyReviewOption', {
                          version: item.review_revision,
                          id: item.approval_id,
                        })}
                      </option>
                    ))}
                  </select>
                </Field>
              )}
            </div>
          )}
          {detail && (reviewMatches || canInspectPinned) && (
            <EffectReview
              detail={reviewMatches || canShowCurrentRead ? detail : { ...detail, historical: true }}
              controller={controller}
              gate={gate}
              record={record}
              now={now}
              reviewExpired={reviewExpired}
              decisionOnly={!!review && !pinnedRecovery}
              recoveryOnly={pinnedRecovery}
              focusHeading={currentRead && (canInspectPinned && !pinnedRecovery ||
                !!initialIntent && detail.intent.intent_id === initialIntent)}
              onRevise={() => openForm('revise')}
            />
          )}
          {review && !canShowCurrentRead && !controller.exact && !controller.stale && !controller.parentAhead && readCurrent && controller.notice !== 'applied' && (
            <InlineAlert tone="warning">
              <p>{t(changed)}</p>
              {'revision' in review && <p className="text-xs">{t(P + 'reviewRevision')} {review.revision}</p>}
            </InlineAlert>
          )}
          {previousAction && detail && (
            <>
              <Button variant="secondary" aria-expanded={compared === previousAction.action_id}
                onClick={() => setCompared(old => old === previousAction.action_id ? null : previousAction.action_id)}>
                {t(P + 'compareWithCurrent')}
              </Button>
              {compared === previousAction.action_id && <EffectRevisionDiff prior={detail} gate={gate} record={record} now={now} />}
            </>
          )}
          {form && reviewMatches && (
            <EffectRequestForm
              gate={gate}
              view={view}
              controller={controller}
              revision={form === 'revise' ? detail : null}
              now={now}
              onClose={() => setForm(null)}
            />
          )}
        </>
      )}
    </section>
  )
}

export default function ReviewedEffectsSections({ gate, record, readCurrent, startDisabled, initialIntent }: {
  gate: Qualified
  record: Summary
  readCurrent: boolean
  startDisabled: boolean
  initialIntent?: string
}) {
  return (
    <>
      <EffectsSection gate={gate} record={record} readCurrent={readCurrent} initialIntent={initialIntent} />
      <U2Section gate={gate} record={record} readCurrent={readCurrent} startDisabled={startDisabled} />
    </>
  )
}
