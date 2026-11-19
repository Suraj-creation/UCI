'use client'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { InlineAlert, StatusChip } from '@/shared/ui'
import { formatAmount, type CombinedAccounting, type CombinedUnit } from './combinedAccountingModel'
const P = 'responsibilitiesAccounting.'
const unitKeys = {
  attempts: 'accountingUnitAttempts',
  bytes: 'accountingCombinedBytes',
  fixture_units: 'accountingUnitFixtureUnits',
  execution_slots: 'accountingExecutionSlots',
} as const
const sourceKeys = {
  planning: 'accountingSourcePlanning',
  content: 'accountingSourceContent',
  preparation: 'accountingSourcePreparation',
  effect: 'accountingSourceEffect',
  recovery: 'accountingSourceRecovery',
  u2: 'accountingSourceU2',
  computer: 'accountingSourceComputer',
} as const
const cells = [
  ['accountingAllowance', 'allowance'],
  ['accountingUsed', 'consumed'],
  ['accountingCombinedReserved', 'reserved'],
  ['accountingUncertain', 'uncertain'],
  ['accountingRecoveryRemaining', 'recovery_remaining'],
  ['accountingCombinedRemaining', 'remaining'],
  ['accountingOverLimit', 'over_limit'],
] as const
function Unit({ unit }: { unit: CombinedUnit }) {
  const { t, i18n } = useTranslation()
  return (
    <article
      className="min-w-0 space-y-2 rounded-md border border-border p-3"
      aria-label={t(P + unitKeys[unit.unit])}
    >
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="text-sm font-medium">{t(P + unitKeys[unit.unit])}</h4>
        {unit.over_limit !== '0' && (
          <StatusChip tone="danger">{t(P + 'accountingOverLimit')}</StatusChip>
        )}
      </div>
      <dl className="grid min-w-0 grid-cols-2 gap-x-3 gap-y-2 sm:grid-cols-4">
        {cells.map(([label, key]) => (
          <div className="min-w-0" key={key}>
            <dt className="text-xs text-muted-foreground">{t(P + label)}</dt>
            <dd className="break-words text-sm font-medium tabular-nums [overflow-wrap:anywhere]">
              {formatAmount(unit[key], i18n.language)}
            </dd>
          </div>
        ))}
      </dl>
    </article>
  )
}
export function CombinedAccountingSection({
  view,
  stale,
  parentAhead,
}: {
  view: CombinedAccounting
  stale: boolean
  parentAhead: boolean
}) {
  const { t, i18n } = useTranslation()
  const observed = new Date(view.observed_at).toLocaleString(i18n.language)
  return (
    <section className="min-w-0 space-y-3" aria-label={t(P + 'accountingTitle')}>
      <h3 className={PAGE_SECTION_TITLE_CLASS}>{t(P + 'accountingTitle')}</h3>
      <InlineAlert>
        <p>
          {t(
            P +
              (view.coverage === 'planning_preparation_effect_recovery_u2_computer'
                ? 'accountingComputerCoverage'
                : view.coverage === 'planning_preparation_effect_recovery_u2'
                  ? 'accountingU2Coverage'
                  : 'accountingCombinedCoverage')
          )}
        </p>
      </InlineAlert>
      {stale && (
        <InlineAlert tone="warning">{t(P + 'accountingStale', { time: observed })}</InlineAlert>
      )}
      {parentAhead && <InlineAlert tone="warning">{t(P + 'accountingParentAhead')}</InlineAlert>}
      <p className="text-xs text-muted-foreground">
        {t(P + 'accountingObservedAt', { time: observed })}
      </p>
      {view.payer_quarantined && (
        <InlineAlert tone="warning">{t(P + 'accountingPayerQuarantined')}</InlineAlert>
      )}
      {view.provider_quarantined && (
        <InlineAlert tone="warning">{t(P + 'accountingProviderQuarantined')}</InlineAlert>
      )}
      {!!view.waiting.length && !view.payer_quarantined && (
        <InlineAlert tone="warning">
          {t(
            P +
              (view.waiting.includes('shared_capacity_in_use')
                ? 'accountingLimitShared'
                : 'accountingCombinedWaiting')
          )}
        </InlineAlert>
      )}
      <div role="group" aria-label={t(P + 'accountingCombinedTotals')} className="space-y-2">
        {view.units.map(unit => (
          <Unit unit={unit} key={unit.unit} />
        ))}
      </div>
      <p className="text-xs text-muted-foreground">{t(P + 'accountingRecoveryNote')}</p>
      {view.units.some(u => u.uncertain !== '0') && (
        <p className="text-xs text-muted-foreground">{t(P + 'accountingCombinedUncertain')}</p>
      )}
      <div className="space-y-2">
        <h4 className="text-sm font-medium">{t(P + 'accountingAttribution')}</h4>
        {view.attribution.map(source => (
          <details className="min-w-0 rounded-md border border-border p-3" key={source.source}>
            <summary className="cursor-pointer text-sm font-medium">
              {t(P + sourceKeys[source.source])}
            </summary>
            <div className="mt-3 space-y-2">
              {source.units.map(unit => (
                <Unit unit={unit} key={unit.unit} />
              ))}
            </div>
          </details>
        ))}
      </div>
    </section>
  )
}
