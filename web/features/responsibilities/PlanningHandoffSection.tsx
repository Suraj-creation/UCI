'use client'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import type { HandoffAssignment, HandoffAttempt, HandoffPlan } from './handoffModel'
import { useHandoffStrings } from './handoffStrings'
import type { Summary } from './model'
import { useHandoff } from './useHandoff'
import type { Qualified } from './useAvailability'

const P = 'responsibilitiesHandoff.'
const camel = (s: string) => s.replace(/(^|_)(\w)/g, (_, __, c: string) => c.toUpperCase())
const assignmentStatus: Record<string, string> = {
  queued: 'Queued',
  active: 'Active',
  awaiting_result_validation: 'AwaitingValidation',
  blocked: 'Blocked',
  cancelled: 'Cancelled',
}
const ownershipTone = {
  active: 'success',
  expired: 'warning',
  absent: 'neutral',
  unknown: 'warning',
} as const

function Plan({ plan }: { plan: HandoffPlan }) {
  const { t } = useTranslation()
  return (
    <div className="space-y-2">
      <ul className="space-y-2">
        {plan.tracks.map(track => (
          <li key={track.track_id} className="rounded-md border border-border p-3 text-sm">
            <p className="font-medium">
              {track.track_id} · {t(P + 'handoffTrack' + camel(track.role))}
            </p>
            <p className="break-words">{track.objective}</p>
            <p className="mt-1 text-xs text-muted-foreground">{t(P + 'handoffExpectedEvidence')}</p>
            <ul className="list-disc pl-5 text-xs">
              {track.expected_evidence.map((e, i) => (
                <li key={i} className="break-words">
                  {e}
                </li>
              ))}
            </ul>
            <p className="mt-1 text-xs text-muted-foreground">
              {t(P + 'handoffFixtureLimits')}:{' '}
              {Object.entries(track.fixture_limits)
                .filter(([k, v]) => k !== 'author_proposed_not_policy' && v !== null)
                .map(([k, v]) => k + ' ' + v)
                .join(', ')}
            </p>
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">
        {t(P + 'handoffFixtureLimits')}:{' '}
        {Object.entries(plan.fixture_limits)
          .filter(([k]) => k !== 'author_proposed_not_policy')
          .map(([k, v]) => k + ' ' + v)
          .join(', ')}
      </p>
      <p className="text-xs text-muted-foreground">{t(P + 'handoffFixtureLimitsNote')}</p>
    </div>
  )
}
function Attempt({ attempt }: { attempt: HandoffAttempt }) {
  const { t, i18n } = useTranslation()
  const when = (v: string) => new Date(v).toLocaleString(i18n.language)
  return (
    <li className="space-y-1 py-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">
          {t(P + 'handoffAttemptLabel', { number: attempt.attempt_no })}
        </span>
        <StatusChip>{t(P + 'handoffAttempt' + camel(attempt.status))}</StatusChip>
        {attempt.close_basis && (
          <StatusChip>{t(P + 'handoffBasis' + camel(attempt.close_basis))}</StatusChip>
        )}
        <StatusChip>{t(P + 'handoffEffectNotDispatched')}</StatusChip>
      </div>
      <p className="text-xs text-muted-foreground">
        {t(P + 'handoffFence', { version: attempt.fence })} · {attempt.worker_id} ·{' '}
        <time dateTime={attempt.opened_at}>{when(attempt.opened_at)}</time>
      </p>
      <p className="text-xs text-muted-foreground">
        {t(P + 'handoffUsage', {
          commands: attempt.usage.commands,
          renewals: attempt.usage.renewals,
          discovery: attempt.usage.discovery_calls,
          checkpoints: attempt.usage.checkpoints,
          bytes: attempt.usage.checkpoint_bytes,
        })}
      </p>
    </li>
  )
}
function Assignment({ a }: { a: HandoffAssignment }) {
  const { t, i18n } = useTranslation()
  const when = (v: string) => new Date(v).toLocaleString(i18n.language)
  return (
    <article className="space-y-3 rounded-md border border-border p-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="font-medium">
          {t(P + 'handoffAssignment', { version: a.scope_version })}
        </span>
        <StatusChip>{t(P + 'handoffStatus' + assignmentStatus[a.status])}</StatusChip>
        {a.blocked_reason && (
          <StatusChip tone="warning">
            {t(
              P +
                (a.blocked_reason === 'parent_not_eligible'
                  ? 'handoffBlockedParentNotEligible'
                  : 'handoffBlockedAttemptLimit')
            )}
          </StatusChip>
        )}
        <StatusChip tone={ownershipTone[a.ownership]}>
          {t(P + 'handoffOwnership' + camel(a.ownership))}
        </StatusChip>
      </div>
      <div className="space-y-1 text-xs text-muted-foreground">
        <p>{t(P + 'handoffFence', { version: a.fence_version })}</p>
        {a.holder_worker_id && <p>{t(P + 'handoffHolder', { worker: a.holder_worker_id })}</p>}
        {a.last_contact_at && (
          <p>{t(P + 'handoffLastContact', { time: when(a.last_contact_at) })}</p>
        )}
        <p>
          {a.last_checkpoint_at && a.last_checkpoint_seq && a.last_checkpoint_attempt
            ? t(P + 'handoffLastCheckpoint', {
                seq: a.last_checkpoint_seq,
                attempt: a.last_checkpoint_attempt,
                time: when(a.last_checkpoint_at),
              })
            : t(P + 'handoffNoCheckpoint')}
        </p>
      </div>
      <div>
        <h4 className="text-xs font-medium">
          {t(P + 'handoffAttempts', { count: a.attempt_count, limit: a.attempt_limit })}
        </h4>
        <ol className="divide-y divide-border">
          {a.attempts.map(attempt => (
            <Attempt key={attempt.attempt_no} attempt={attempt} />
          ))}
        </ol>
      </div>
      <div className="space-y-2">
        <h4 className="text-xs font-medium">{t(P + 'handoffProposal')}</h4>
        {a.proposal ? (
          <>
            <p className="text-sm">{t(P + 'handoffProposalRecorded')}</p>
            <Plan plan={a.proposal.plan} />
          </>
        ) : (
          <p className="text-sm">{t(P + 'handoffNoProposal')}</p>
        )}
      </div>
    </article>
  )
}
export function PlanningHandoffSection({ gate, record, expanded = true }: { gate: Qualified; record: Summary; expanded?: boolean }) {
  const { t, i18n } = useTranslation()
  const stringsReady = useHandoffStrings()
  const { status, view, stale, parentAhead } = useHandoff(gate, record.responsibility_id, record, expanded)
  if (!stringsReady || status === 'hidden') return null
  const observed = view && new Date(view.observed_at).toLocaleString(i18n.language)
  return (
    <section className="space-y-3" aria-label={t(P + 'handoffTitle')}>
      <h3 className={PAGE_SECTION_TITLE_CLASS}>{t(P + 'handoffTitle')}</h3>
      {!view && (
        <div role="status">
          <span className="sr-only">{t(P + 'handoffLoading')}</span>
          <Skeleton className="h-4 w-40" />
        </div>
      )}
      {view && (
        <>
          <InlineAlert>
            <p>{t(P + 'handoffSyntheticNotice')}</p>
            <p>{t(P + 'handoffNotAdopted')}</p>
            <p>{t(P + 'handoffParentUnchanged')}</p>
          </InlineAlert>
          {stale && (
            <InlineAlert tone="warning">{t(P + 'handoffStale', { time: observed })}</InlineAlert>
          )}
          {parentAhead && <InlineAlert tone="warning">{t(P + 'handoffParentAhead')}</InlineAlert>}
          <p className="text-xs text-muted-foreground">
            {t(P + 'handoffObservedAt', { time: observed })}
          </p>
          {!view.assignments.length && <p className="text-sm">{t(P + 'handoffEmpty')}</p>}
          {view.assignments.map(a => (
            <Assignment key={a.assignment_id} a={a} />
          ))}
        </>
      )}
    </section>
  )
}
