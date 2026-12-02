'use client'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { InlineAlert, Skeleton, StatusChip } from '@/shared/ui'
import type {
  AccountingAttempt,
  AccountingOutcome,
  AccountingUnit,
  AccountingUnitName,
  ResponsibilityAccounting,
  WaitingReason,
} from './accountingModel'
import { useAccountingStrings } from './accountingStrings'
import type { Summary } from './model'
import { useAccounting } from './useAccounting'
import type { Qualified } from './useAvailability'
import { CombinedAccountingSection } from './CombinedAccountingSection'

const P = 'responsibilitiesAccounting.'
// Every wire value is mapped to a string key here. Nothing renders a wire value itself, so a
// value without a key cannot leak the backend's own vocabulary into the page.
const unitTitle: Record<AccountingUnitName, string> = {
  attempts: 'accountingUnitAttempts',
  checkpoint_bytes: 'accountingUnitCheckpointBytes',
  fixture_units: 'accountingUnitFixtureUnits',
}
const measuredBy: Record<AccountingUnit['measured_by'], string> = {
  owner: 'accountingMeasuredByOwner',
  work_report: 'accountingMeasuredByReport',
}
const outcome: Record<
  AccountingOutcome,
  { key: string; tone: 'info' | 'success' | 'warning' | 'danger' }
> = {
  in_progress: { key: 'accountingOutcomeInProgress', tone: 'info' },
  reported: { key: 'accountingOutcomeReported', tone: 'success' },
  stopped_without_full_report: { key: 'accountingOutcomeStopped', tone: 'warning' },
  reported_later: { key: 'accountingOutcomeReportedLater', tone: 'success' },
  reported_more_than_set_aside: { key: 'accountingOutcomeOverrun', tone: 'danger' },
}
const waiting: Record<WaitingReason, string> = {
  attempts_used_up: 'accountingWaitingAttemptsUsedUp',
  saved_progress_space_used_up: 'accountingWaitingSavedProgressUsedUp',
  test_units_used_up: 'accountingWaitingTestUnitsUsedUp',
  test_units_uncertain: 'accountingWaitingTestUnitsUncertain',
  overrun_recorded: 'accountingWaitingOverrunRecorded',
  shared_capacity_in_use: 'accountingWaitingSharedCapacityInUse',
  no_payer: 'accountingWaitingNoAccount',
  more_than_one_payer: 'accountingWaitingMoreThanOneAccount',
}
const limit: Record<NonNullable<ResponsibilityAccounting['constraint']>, string> = {
  own_allowance: 'accountingLimitOwn',
  shared: 'accountingLimitShared',
  setup: 'accountingLimitSetup',
}

function Unit({ unit }: { unit: AccountingUnit }) {
  const { t, i18n } = useTranslation()
  const title = t(P + unitTitle[unit.unit])
  const cells: [string, number][] = [
    ['accountingUsed', unit.used],
    ['accountingInUseNow', unit.in_use_now],
    ['accountingUncertain', unit.uncertain],
    ...(unit.set_aside_for_recovery > 0
      ? [['accountingSetAside', unit.set_aside_for_recovery] as [string, number]]
      : []),
    ['accountingRemaining', unit.remaining],
  ]
  return (
    <article aria-label={title} className="space-y-2 rounded-md border border-border p-3">
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="text-sm font-medium">{title}</h4>
        <span className="text-xs text-muted-foreground">{t(P + measuredBy[unit.measured_by])}</span>
        {unit.overrun > 0 && (
          <StatusChip tone="danger">{t(P + 'accountingOutcomeOverrun')}</StatusChip>
        )}
      </div>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-5">
        {cells.map(([key, value]) => (
          <div key={key}>
            <dt className="text-xs text-muted-foreground">{t(P + key)}</dt>
            <dd className="text-sm font-medium tabular-nums">
              {value.toLocaleString(i18n.language)}
            </dd>
          </div>
        ))}
      </dl>
    </article>
  )
}
function Attempt({ attempt }: { attempt: AccountingAttempt }) {
  const { t, i18n } = useTranslation()
  const n = (v: number) => v.toLocaleString(i18n.language)
  const result = outcome[attempt.outcome]
  return (
    <li className="space-y-1 py-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">
          {t(P + 'accountingAttemptLabel', {
            number: attempt.attempt_no,
            version: attempt.scope_version,
          })}
        </span>
        <StatusChip tone={result.tone} data-outcome="">
          {t(P + result.key)}
        </StatusChip>
      </div>
      {attempt.units.map(leg => (
        <p key={leg.unit} className="text-xs text-muted-foreground">
          {t(P + 'accountingAttemptLine', {
            unit: t(P + unitTitle[leg.unit]),
            setAside: n(leg.reserved),
            used: n(leg.consumed),
            uncertain: n(leg.uncertain),
            givenBack: n(leg.released),
          })}
          {leg.overrun > 0 && (
            <>
              {' '}
              <span className="font-medium text-destructive">{t(P + 'accountingAttemptOver')}</span>
            </>
          )}
        </p>
      ))}
    </li>
  )
}
export function AccountingSection({ gate, record, expanded = true }: { gate: Qualified; record: Summary; expanded?: boolean }) {
  const { t, i18n } = useTranslation()
  const stringsReady = useAccountingStrings()
  const { status, view, stale, parentAhead } = useAccounting(gate, record.responsibility_id, record, expanded)
  if (!stringsReady || status === 'hidden') return null
  if (view?.protocol_version === '1.1')
    return <CombinedAccountingSection view={view} stale={stale} parentAhead={parentAhead} />
  const observed = view && new Date(view.observed_at).toLocaleString(i18n.language)
  return (
    <section className="space-y-3" aria-label={t(P + 'accountingTitle')}>
      <h3 className={PAGE_SECTION_TITLE_CLASS}>{t(P + 'accountingTitle')}</h3>
      {!view && (
        <div role="status">
          <span className="sr-only">{t(P + 'accountingLoading')}</span>
          <Skeleton className="h-4 w-40" />
        </div>
      )}
      {view && (
        <>
          <InlineAlert>
            <p>{t(P + 'accountingTestUnitsNote')}</p>
          </InlineAlert>
          {stale && (
            <InlineAlert tone="warning">{t(P + 'accountingStale', { time: observed })}</InlineAlert>
          )}
          {parentAhead && (
            <InlineAlert tone="warning">{t(P + 'accountingParentAhead')}</InlineAlert>
          )}
          <p className="text-xs text-muted-foreground">
            {t(P + 'accountingObservedAt', { time: observed })}
          </p>
          {view.waiting.length > 0 && (
            <InlineAlert tone="warning" title={t(P + 'accountingWaitingHeading')}>
              {view.constraint && <p>{t(P + limit[view.constraint])}</p>}
              {view.waiting.map(reason => (
                <p key={reason}>{t(P + waiting[reason])}</p>
              ))}
            </InlineAlert>
          )}
          <div className="space-y-2">
            {view.units.map(unit => (
              <Unit key={unit.unit} unit={unit} />
            ))}
          </div>
          {view.units.some(unit => unit.uncertain > 0) && (
            <p className="text-xs text-muted-foreground">{t(P + 'accountingUncertainNote')}</p>
          )}
          <div className="space-y-1">
            <h4 className="text-xs font-medium">{t(P + 'accountingAttemptsHeading')}</h4>
            {!view.attempts.length && <p className="text-sm">{t(P + 'accountingNoAttempts')}</p>}
            {view.attempts.length > 0 && (
              <ol
                aria-label={t(P + 'accountingAttemptsHeading')}
                className="divide-y divide-border"
              >
                {view.attempts.map(attempt => (
                  <Attempt
                    key={attempt.scope_version + ':' + attempt.attempt_no}
                    attempt={attempt}
                  />
                ))}
              </ol>
            )}
          </div>
        </>
      )}
    </section>
  )
}
