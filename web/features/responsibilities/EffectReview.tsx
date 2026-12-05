'use client'
import Link from 'next/link'
import { useEffect, useRef, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { scopedUrl } from '@/lib/workspace-scope'
import { Button, InlineAlert, StatusChip } from '@/shared/ui'
import { formatAmount } from './combinedAccountingModel'
import { buildDecision, commandCut, isOutboundHold, reviewCurrent, workCostRefusalKeys, type EffectDetail } from './effectsModel'
import { parseCalendar, studyCalendarTarget } from './studyCalendar'
import { parseClassroomShare } from './classroomShare'
import { PairedCopyFacts } from './PairedCopyFacts'
import { pairedNotesTarget, parsePairedCopy } from './pairedNotes'
import type { EffectsController } from './useEffects'
import type { Summary } from './model'
import type { Qualified } from './useAvailability'
const P = 'responsibilitiesEffects.'
const approvalKeys = {
  pending: 'reviewPending',
  approved: 'reviewApproved',
  rejected: 'reviewRejected',
  consumed: 'reviewConsumed',
  invalidated: 'reviewInvalidated',
  needs_fresh_review: 'reviewFresh',
} as const
const outcomeKeys = {
  unknown: 'outcomeUnknown',
  succeeded: 'outcomeSucceeded',
  failed: 'outcomeFailed',
  conflicted: 'outcomeConflicted',
} as const
const usageKeys = {
  unknown: 'usageUnknown',
  final: 'usageFinal',
  conflicted: 'usageConflicted',
} as const
const stopKeys = {
  unknown: 'stopUnknown',
  stopped: 'stopConfirmed',
  conflicted: 'stopConflicted',
} as const
const lookupKeys = {
  pending: 'lookupPending',
  completed: 'lookupCompleted',
  unknown: 'lookupUnknown',
} as const
const auditKeys: Record<string, string> = {
  intent_requested: 'eventRequested',
  intent_revised: 'eventRevised',
  action_adopted: 'eventPrepared',
  approved: 'eventApproved',
  rejected: 'eventRejected',
  review_renewed: 'eventRenewed',
  dispatch_admitted: 'eventAdmitted',
  original_evidence_recorded: 'eventEvidence',
  original_lookup_requested: 'eventLookup',
  forward_permission_revoked: 'eventRevoked',
  outcome_checks_stopped: 'eventChecksStopped',
  needs_fresh_review: 'eventFresh',
  parent_pause: 'eventPaused',
  parent_cancel: 'eventCancelled',
  parent_revise: 'eventParentRevised',
  parent_resume: 'eventResumed',
}
const actorKeys = {
  human: 'actorHuman',
  preparer: 'actorPreparation',
  owner: 'actorOwner',
  receiver: 'actorReceiver',
} as const
const refusalCopy = {
  permission_refused: { message: 'permissionRefused', label: 'viewPermission' },
  occurrence_policy_refused: { message: 'occurrencePolicyRefused', label: 'viewSavedAction' },
  blocked_before_invocation: { message: 'blockedBeforeInvocation', label: 'viewSavedOutcome' },
} as const
function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="whitespace-pre-wrap break-words text-sm [overflow-wrap:anywhere]">
        {children}
      </dd>
    </div>
  )
}
const meterLabels = {
  limit: 'workCostMax',
  counted: 'workCostConfirmed',
  reserved: 'workCostReserved',
  held: 'workCostHeld',
} as const

function TestMessageUsage({
  cost,
  usage,
}: {
  cost: NonNullable<EffectDetail['work_cost']>
  usage: NonNullable<EffectDetail['attempt']>['usage_state'] | undefined
}) {
  const { t, i18n } = useTranslation()
  const amount = (value: string) => formatAmount(value, i18n.language)
  return (
    <section
      className="min-w-0 space-y-3 rounded-md border border-border p-3"
      aria-label={t(P + 'workCostTitle')}
    >
      <h5 className="text-sm font-medium">{t(P + 'workCostTitle')}</h5>
      <p className="text-xs text-muted-foreground">{t(P + 'workCostPricing')}</p>
      <dl className="grid min-w-0 grid-cols-2 gap-3">
        <Fact label={t(P + 'workCostAttempts')}>{amount(cost.attempt_limit)}</Fact>
        <Fact label={t(P + 'workCostSlots')}>{amount(cost.slot_limit)}</Fact>
        <Fact label={t(P + 'workCostRecovery')}>{amount(cost.protected_recovery)}</Fact>
        <Fact label={t(P + 'workCostDeadline')}>
          {new Date(cost.deadline).toLocaleString(i18n.language)}
        </Fact>
      </dl>
      {(['accounted_bytes', 'test_units'] as const).map(unit => (
        <div key={unit} className="space-y-1">
          <h6 className="text-sm font-medium">
            {t(P + (unit === 'accounted_bytes' ? 'workCostBytes' : 'workCostTestUnits'))}
          </h6>
          <dl className="grid min-w-0 grid-cols-2 gap-2 sm:grid-cols-4">
            {(Object.keys(meterLabels) as (keyof typeof meterLabels)[]).map(key => (
              <Fact
                key={key}
                label={t(P + (key === 'counted' && usage && usage !== 'final'
                  ? 'workCostCounted' : meterLabels[key]))}
              >
                {amount(cost[unit][key])}
              </Fact>
            ))}
          </dl>
        </div>
      ))}
      {cost.refusal && (
        <InlineAlert tone="warning">{t(P + workCostRefusalKeys[cost.refusal])}</InlineAlert>
      )}
    </section>
  )
}

export function EffectReview({
  detail: d,
  controller: c,
  gate,
  record,
  now,
  onRevise,
  decisionOnly = false,
  recoveryOnly = false,
  focusHeading = false,
  reviewExpired = false,
}: {
  detail: EffectDetail
  controller: EffectsController
  gate: Qualified
  record: Summary
  now: number
  onRevise: () => void
  decisionOnly?: boolean
  recoveryOnly?: boolean
  focusHeading?: boolean
  reviewExpired?: boolean
}) {
  const { t, i18n } = useTranslation()
  const heading = useRef<HTMLHeadingElement>(null)
  const focusedIntent = useRef<string>(null)
  const intentId = d.intent.intent_id
  useEffect(() => {
    if (focusHeading && focusedIntent.current !== intentId) {
      heading.current?.focus()
      focusedIntent.current = intentId
    }
  }, [focusHeading, intentId])
  const a = d.action,
    r = d.approval,
    p = d.permission,
    attempt = d.attempt
  const savedIdentity = a ?? d.action_history.find(item => item.action_id === r?.action_id)
  const permissionRecord = useRef<HTMLElement>(null)
  const savedAction = useRef<HTMLParagraphElement>(null)
  const outcomeRecord = useRef<HTMLElement>(null)
  const format = (value: string) => new Date(value).toLocaleString(i18n.language)
  const pairedCopy = a?.payload.operation === 'document.update' && a.payload.provider === 'paired-notes-v1' &&
    parsePairedCopy(a.payload.content) ? a.payload.content : null
  const calendar = a?.payload.operation === 'document.update' && a.payload.provider === 'sandbox-calendar-v1' ? parseCalendar(a.payload.content) : null
  const classroomShare = p.target === 'test-aven-classroom-share'
  const classroom = a?.payload.operation === 'document.update' && a.payload.provider === 'synthetic-classroom-v1'
    ? parseClassroomShare(a.payload.content) : null
  const canReview = !d.historical && c.writable
  const runnable = canReview && !!c.view?.provider_available && !c.view?.provider_quarantined
  const waitingForWindow = !d.historical && d.decision_availability === 'waiting_for_window'
  const availability = !d.historical && !c.stale && !c.parentAhead ? d.decision_availability : undefined
  const policyRefusal = availability === 'permission_refused' || availability === 'occurrence_policy_refused'
  const outboundRefused = isOutboundHold(availability)
  const immutableNotice = availability === 'outbound_notice_content_refused'
  const refusal = policyRefusal || availability === 'blocked_before_invocation' ? availability : null
  const decision =
    !waitingForWindow &&
    !policyRefusal &&
    !recoveryOnly &&
    canReview &&
    a?.payload.store_epoch === gate.availability.store_epoch &&
    reviewCurrent(d, gate.owner, record, now)
  const cost = d.work_cost
  const approveBlocked = !!cost && (!!cost.refusal || now >= Date.parse(cost.deadline))
  const canApprove = decision && runnable && !approveBlocked &&
    (!classroomShare || !!classroom) &&
    (p.target !== studyCalendarTarget || !!calendar) &&
    (p.target !== pairedNotesTarget || !!pairedCopy)
  const canReject = decision && (runnable || !!cost)
  const deadlinePassed = !!r && now >= Date.parse(r.expires_at)
  const forward = p.forward_active && now < Date.parse(p.forward_expires_at)
  const recovery = p.recovery_active && now < Date.parse(p.recovery_expires_at)
  const cut = commandCut(d.parent)
  const act = (operation: 'approve' | 'reject') => {
    const command = buildDecision(operation, d, gate.owner, record, Date.now())
    if (command && (operation === 'approve' ? canApprove : canReject)) void c.submit(command)
  }
  return (
    <article
      className="min-w-0 space-y-4"
      aria-label={t(P + 'exactReview')}
      data-testid="effect-review"
    >
      <h4 ref={heading} tabIndex={-1} className="font-serif text-xl font-semibold leading-tight outline-offset-4">{t(P + 'exactReview')}</h4>
      {d.historical && <InlineAlert>{t(P + 'historicalNote')}</InlineAlert>}
      {outboundRefused && (
        <InlineAlert tone="warning">
          <p>{t(P + 'outboundContentRefused')}</p>
          {immutableNotice ? (
            <Button
              variant="secondary"
              className="mt-2 h-auto min-h-11 max-w-full whitespace-normal"
              onClick={() => permissionRecord.current?.focus()}
            >
              {t(P + 'viewSavedAction')}
            </Button>
          ) : decisionOnly ? (
            <Link
              href={scopedUrl('/responsibilities?' + new URLSearchParams({
                responsibility: d.responsibility_id, intent: d.intent.intent_id,
              }), gate.owner.workspace)}
              prefetch={false}
              className="mt-2 inline-flex min-h-11 items-center text-sm underline underline-offset-4"
            >
              {t(P + 'openSavedWork')}
            </Link>
          ) : (
            <Button
              variant="secondary"
              className="mt-2 h-auto min-h-11 max-w-full whitespace-normal"
              disabled={!runnable || record.state !== 'waiting'}
              onClick={onRevise}
            >
              {t(P + 'reviseAction')}
            </Button>
          )}
        </InlineAlert>
      )}
      {refusal && (
        <InlineAlert tone="warning">
          <p>{t(P + refusalCopy[refusal].message)}</p>
          <Button
            variant="secondary"
            className="mt-2 h-auto min-h-11 max-w-full whitespace-normal"
            onClick={() => {
              const targets = {
                permission_refused: permissionRecord,
                occurrence_policy_refused: savedAction,
                blocked_before_invocation: outcomeRecord,
              }
              targets[refusal].current?.focus()
            }}
          >
            {t(P + refusalCopy[refusal].label)}
          </Button>
        </InlineAlert>
      )}
      {!forward && availability !== 'permission_refused' && <InlineAlert tone="warning">{t(P + 'forwardStopped')}</InlineAlert>}
      {!recovery && <InlineAlert tone="warning">{t(P + 'recoveryStopped')}</InlineAlert>}
      {a && (
        <section className="space-y-3 rounded-lg border border-border bg-muted/25 p-4">
          <p ref={savedAction} tabIndex={-1} className="text-base font-semibold outline-offset-4">
            {classroomShare ? t('classroomWorksheet.approveShare') : calendar ? t('Study session') : t(
              P +
                (a.payload.operation === 'message.send'
                  ? 'messageOperation'
                  : 'documentOperation')
            )}
          </p>
          <dl className="grid min-w-0 gap-3 border-b border-border pb-3 sm:grid-cols-2">
            <Fact label={t(P + (p.operation === 'message.send' ? 'approvedRecipient' : 'target'))}>{p.target}</Fact>
            {p.audience && <Fact label={t(P + 'audience')}>{p.audience}</Fact>}
          </dl>
          <dl className="space-y-3">
            {a.payload.operation === 'message.send' ? (
              <>
                <Fact label={t(P + 'subject')}>{a.payload.subject}</Fact>
                <Fact label={t(P + 'body')}>
                  <span data-testid="effect-full-content">{a.payload.body}</span>
                </Fact>
                <Fact label={t(P + 'attachments')}>{t(P + 'noAttachments')}</Fact>
              </>
            ) : classroom ? (
              <>
                <Fact label={t('classroomWorksheet.revision')}>{classroom.worksheet.revision}</Fact>
                <Fact label={t('classroomWorksheet.worksheetTitle')}>{classroom.worksheet.title}</Fact>
                <Fact label={t('classroomWorksheet.worksheetBody')}>
                  <span data-testid="effect-full-content">{classroom.worksheet.body}</span>
                </Fact>
                <Fact label={t('classroomWorksheet.audience', { name: classroom.class_name, revision: classroom.roster_revision })}>
                  <ul className="list-inside list-disc">
                    {classroom.recipients.map(name => <li key={name}>{name}</li>)}
                  </ul>
                </Fact>
              </>
            ) : calendar ? (
              <Fact label={t('Study session and calendar operation ID')}>
                <span data-testid="effect-full-content">{calendar.title} · {calendar.start_utc} – {calendar.end_utc} · {a.action_id}</span>
              </Fact>
            ) : pairedCopy ? (
              <>
                <PairedCopyFacts content={pairedCopy} />
                <Fact label={t('File operation ID')}>{a.action_id}</Fact>
              </>
            ) : (
              <>
                <Fact label={t(P + 'expectedVersion')}>{a.payload.expected_version}</Fact>
                <Fact label={t(P + 'replacementContent')}>
                  <span data-testid="effect-full-content">{a.payload.content}</span>
                </Fact>
              </>
            )}
          </dl>
        </section>
      )}
      <section ref={permissionRecord} tabIndex={-1} aria-label={t(P + 'actionPermission')} className="outline-offset-4">
        <dl className="grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2">
          <Fact label={t(P + 'permissionName')}>{p.name}</Fact>
          <Fact label={t(P + 'permissionVersion')}>{p.version}</Fact>
          <Fact label={t(P + 'permissionIdentity')}>{p.permission_id}</Fact>
          <Fact label={t(P + 'intentIdentity')}>{d.intent.intent_id}</Fact>
          <Fact label={t(P + 'actionVersion')}>{savedIdentity?.generation ?? d.intent.generation}</Fact>
          {!a && savedIdentity && (
            <>
              <Fact label={t(P + 'actionIdentity')}>{savedIdentity.action_id}</Fact>
              <Fact label={t(P + 'digest')}>{savedIdentity.digest}</Fact>
            </>
          )}
          {!a && <Fact label={t(P + (p.operation === 'message.send' ? 'approvedRecipient' : 'target'))}>{p.target}</Fact>}
          {!a && p.audience && <Fact label={t(P + 'audience')}>{p.audience}</Fact>}
          <Fact label={t(P + 'forwardDeadline')}>{format(p.forward_expires_at)}</Fact>
          <Fact label={t(P + 'recoveryDeadline')}>{format(p.recovery_expires_at)}</Fact>
        </dl>
      </section>
      {a && (
        <details className="rounded-md border border-border px-3">
          <summary className="min-h-11 cursor-pointer py-3 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">{t('Reference')}</summary>
          <dl className="grid min-w-0 grid-cols-1 gap-3 border-t border-border py-3 sm:grid-cols-2">
            <Fact label={t(P + 'account')}>{a.payload.account_id}</Fact>
            <Fact label={t(P + 'workspace')}>{a.payload.workspace_id}</Fact>
            <Fact label={t(P + 'parentIdentity')}>{a.payload.responsibility_id}</Fact>
            <Fact label={t(P + 'storeIdentity')}>{a.payload.store_epoch}</Fact>
            <Fact label={t(P + 'scopeVersion')}>{a.payload.scope_version}</Fact>
            <Fact label={t(P + 'actionIdentity')}>{a.action_id}</Fact>
            <Fact label={t(P + 'provider')}>{a.payload.provider}</Fact>
            <Fact label={t(P + 'catalogue')}>{a.payload.catalogue_version}</Fact>
            <Fact label={t(P + 'schemaVersion')}>{a.payload.schema_version}</Fact>
            <Fact label={t(P + 'actionPermissionVersion')}>{a.payload.permission_version}</Fact>
            <Fact label={t(P + 'digest')}>{a.digest}</Fact>
          </dl>
        </details>
      )}
      {!a && d.historical && <InlineAlert>{t(P + 'outboundSavedTextHidden')}</InlineAlert>}
      {!a && !d.historical && !attempt && !isOutboundHold(d.decision_availability) && (
        <InlineAlert>{t(P + 'preparingNote')}</InlineAlert>
      )}
      {cost && <TestMessageUsage cost={cost} usage={attempt?.usage_state} />}
      {r && (
        <div className="space-y-2">
          <StatusChip
            tone={
              r.status === 'rejected' || r.status === 'invalidated' || reviewExpired
                ? 'warning'
                : 'info'
            }
          >
            {t(P + approvalKeys[r.status])}
          </StatusChip>
          <dl className="grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2">
            <Fact label={t(P + 'approver')}>{r.intended_approver}</Fact>
            <Fact label={t(P + 'reviewIdentity')}>{r.approval_id}</Fact>
            <Fact label={t(P + 'reviewRevision')}>{r.review_revision}</Fact>
            <Fact label={t(P + 'recordedDecision')}>
              {t(
                P +
                  (r.decision === 'approved'
                    ? 'decisionApproved'
                    : r.decision === 'rejected'
                      ? 'decisionRejected'
                      : 'noDecision')
              )}
            </Fact>
            {r.decided_at && <Fact label={t(P + 'decidedAt')}>{format(r.decided_at)}</Fact>}
            {r.consumed_at && <Fact label={t(P + 'consumedAt')}>{format(r.consumed_at)}</Fact>}
            <Fact label={t(P + 'reviewDeadline')}>{format(r.expires_at)}</Fact>
            <Fact label={t(P + 'reviewCut')}>
              {t(P + 'versions', {
                record: r.record_version,
                scope: r.scope_version,
                control: r.control_version,
              })}
            </Fact>
          </dl>
          {reviewExpired && (
            <InlineAlert tone="warning">{t(P + 'savedReviewExpired')}</InlineAlert>
          )}
          {waitingForWindow ? (
            <InlineAlert action={
              <Button variant="secondary" onClick={c.retry}>{t(P + 'refresh')}</Button>
            }>{t(P + 'waitingForReviewWindow')}</InlineAlert>
          ) : !d.historical && !attempt && !canReject && !policyRefusal && !outboundRefused && !reviewExpired && (
            <p className="text-xs text-muted-foreground">{t(P + 'staleReview')}</p>
          )}
        </div>
      )}
      {!d.historical && !attempt && a && !policyRefusal && !(reviewExpired && decisionOnly) && (
        <div className="space-y-2">
          {!reviewExpired && !waitingForWindow && !approveBlocked && <p className="text-sm">{t(P + 'approveNote')}</p>}
          <div className="flex flex-wrap gap-2">
            {!reviewExpired && <>
              <Button disabled={!canApprove} loading={c.busy} onClick={() => act('approve')}>
                {classroomShare ? t('classroomWorksheet.approveShare') : t(P + 'approveRun')}
              </Button>
              <Button variant="secondary" disabled={!canReject} onClick={() => act('reject')}>
                {t(P + 'rejectAction')}
              </Button>
            </>}
            {!waitingForWindow && !decisionOnly && !recoveryOnly && (!r || r.status !== 'pending' || deadlinePassed || !r.review_context) && (
              <Button
                variant="secondary"
                disabled={
                  !runnable ||
                  !forward ||
                  record.state !== 'waiting' ||
                  a.payload.scope_version !== record.scope_version
                }
                onClick={() =>
                  void c.submit({
                    operation: 'renew_review',
                    ...cut,
                    intent_id: d.intent.intent_id,
                    action_id: a.action_id,
                  })
                }
              >
                {t(P + 'renewReview')}
              </Button>
            )}
          </div>
        </div>
      )}
      {attempt && (
        <section ref={outcomeRecord} tabIndex={-1} className="space-y-2 outline-offset-4" aria-label={t(P + 'outcomeTitle')}>
          <h4 className="text-sm font-medium">{t(P + 'outcomeTitle')}</h4>
          {!a && <p className="text-sm">{t(P + 'outboundSavedTextHidden')}</p>}
          <dl className="grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2">
            <Fact label={t(P + 'attemptIdentity')}>{attempt.attempt_id}</Fact>
            {'paired_notes_receipt_id' in attempt && (
              <Fact label={t('Paired device receipt')}>{attempt.paired_notes_receipt_id}</Fact>
            )}
            {'calendar_receipt_id' in attempt && (
              <Fact label={t('Calendar provider receipt')}>{attempt.calendar_receipt_id}</Fact>
            )}
            <Fact label={t(P + 'admittedAt')}>{format(attempt.admitted_at)}</Fact>
          </dl>
          <InlineAlert tone={attempt.outcome === 'succeeded' ? 'success' : 'warning'}>
            {t(P + outcomeKeys[attempt.outcome])}
          </InlineAlert>
          <p className="text-sm">{t(P + usageKeys[attempt.usage_state])}</p>
          <p className="text-sm">{t(P + stopKeys[attempt.stop_state])}</p>
          <p className="text-xs text-muted-foreground">
            {t(P + 'invocations', {
              possible: attempt.possible_invocations,
              observed: attempt.observed_invocations,
              effects: attempt.committed_effects,
            })}
          </p>
          <p className="text-xs text-muted-foreground">{t(P + 'unknownNote')}</p>
          {d.lookups.map(l => (
            <p className="text-xs" key={l.lookup_id}>
              {t(P + lookupKeys[l.state])} · {format(l.requested_at)}
            </p>
          ))}
          {!d.historical && !decisionOnly && (
            <>
              <Button
                variant="secondary"
                disabled={
                  !c.writable ||
                  !c.view?.provider_available ||
                  !recovery ||
                  d.lookups.some(l => l.state === 'pending')
                }
                onClick={() =>
                  void c.submit({
                    operation: 'lookup',
                    ...cut,
                    intent_id: d.intent.intent_id,
                    action_id: attempt.action_id,
                  })
                }
              >
                {t(P + 'lookupOriginal')}
              </Button>
              <p className="text-xs text-muted-foreground">{t(P + 'lookupNote')}</p>
            </>
          )}
        </section>
      )}
      {!d.historical && !decisionOnly && !recoveryOnly && (
        <div className="space-y-2">
          <div className="flex flex-wrap gap-2">
            {!classroomShare && !attempt && !outboundRefused && availability !== 'occurrence_policy_refused' && (
              <Button
                variant="secondary"
                disabled={!runnable || record.state !== 'waiting'}
                onClick={onRevise}
              >
                {t(P + 'reviseAction')}
              </Button>
            )}
            <Button
              variant="secondary"
              disabled={!c.writable || !p.forward_active}
              onClick={() =>
                void c.submit({
                  operation: 'revoke_permission',
                  ...cut,
                  intent_id: d.intent.intent_id,
                  permission_id: p.permission_id,
                  stop_recovery: false,
                })
              }
            >
              {t(P + 'revokeForward')}
            </Button>
            <Button
              variant="secondary"
              disabled={!c.writable || !p.recovery_active}
              onClick={() =>
                void c.submit({
                  operation: 'stop_outcome_checks',
                  ...cut,
                  intent_id: d.intent.intent_id,
                  permission_id: p.permission_id,
                })
              }
            >
              {t(P + 'stopRecovery')}
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">{t(P + 'revocationNote')}</p>
        </div>
      )}
      <details className="min-w-0">
        <summary className="cursor-pointer py-2 text-sm font-medium">
          {t(P + 'auditTitle')}
        </summary>
        <ol className="divide-y divide-border">
          {d.audit.map(item => (
            <li className="space-y-1 py-2 text-sm" key={item.sequence}>
              <p>{t(P + (auditKeys[item.event] ?? 'eventRecorded'))}</p>
              <p className="break-words text-xs text-muted-foreground">
                {t(P + actorKeys[item.actor_role])} · {item.actor_id} ·{' '}
                <time dateTime={item.recorded_at}>{format(item.recorded_at)}</time>
              </p>
            </li>
          ))}
        </ol>
      </details>
    </article>
  )
}
