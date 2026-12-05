import type {
  SchemaCombinedAccountingView,
  SchemaCombinedAttribution,
  SchemaCombinedUnit,
} from '@/contracts/generated/api'
import { uuid } from './model'
import type { Summary } from './model'
import {
  acceptView,
  parseResponsibilityAccounting,
  type ResponsibilityAccounting,
} from './accountingModel'
import { bool, fail, list, object, one, ordered, parent, positive, utc } from './effectsValidation'
export type CombinedAccounting = SchemaCombinedAccountingView
export type CombinedUnit = SchemaCombinedUnit
export type AccountingView = ResponsibilityAccounting | CombinedAccounting
export const amount = (v: unknown): v is string =>
  typeof v === 'string' && /^(0|[1-9][0-9]{0,18})$/.test(v) && BigInt(v) <= 9223372036854775806n
const unit = (name: string) =>
  object<CombinedUnit>({
    unit: one(name),
    allowance: amount,
    consumed: amount,
    reserved: amount,
    uncertain: amount,
    recovery_remaining: amount,
    remaining: amount,
    over_limit: amount,
  })
const names = ['attempts', 'bytes', 'fixture_units', 'execution_slots']
const sources = ['planning', 'content', 'preparation', 'effect', 'recovery']
const waiting = one(
  'payer_evidence_conflict',
  'provider_evidence_conflict',
  'attempts_used_up',
  'saved_progress_space_used_up',
  'test_units_used_up',
  'test_units_uncertain',
  'overrun_recorded',
  'shared_capacity_in_use',
  'no_payer',
  'more_than_one_payer',
  'recovery_exhausted'
)
const shape = (coverage: string, attribution: readonly string[]) =>
  object<CombinedAccounting>({
    protocol_version: one('1.1'),
    responsibility_id: uuid,
    observed_at: utc,
    synthetic_exercise: one(true),
    parent,
    accounting_revision: positive,
    coverage: one(coverage),
    units: ordered(names.map(unit)),
    attribution: ordered(
      attribution.map(source =>
        object<SchemaCombinedAttribution>({
          source: one(source),
          units: ordered(names.map(unit)),
        })
      )
    ),
    payer_quarantined: bool,
    provider_quarantined: bool,
    waiting: list(waiting),
  })
const effectsAccounting = shape('planning_preparation_effect_recovery', sources)
const u2Accounting = shape('planning_preparation_effect_recovery_u2', [...sources, 'u2'])
const computerAccounting = shape('planning_preparation_effect_recovery_u2_computer', [
  ...sources,
  'u2',
  'computer',
])
export function parseCombinedAccounting(v: unknown): CombinedAccounting {
  return effectsAccounting(v) || u2Accounting(v) || computerAccounting(v) ? v : fail()
}
export function formatAmount(v: string, language: string) {
  return BigInt(v).toLocaleString(language)
}
export function parseAccountingView(v: unknown): AccountingView {
  return !!v && typeof v === 'object' && 'protocol_version' in v && v.protocol_version === '1.1'
    ? parseCombinedAccounting(v)
    : parseResponsibilityAccounting(v)
}
export function acceptAccountingView(
  previous: AccountingView | null,
  next: AccountingView,
  known: Summary | null
): { view: AccountingView; parentAhead: boolean } | null {
  if (next.protocol_version === '1.0' && (!previous || previous.protocol_version === '1.0'))
    return acceptView(previous, next, known)
  if (
    (known && next.responsibility_id !== known.responsibility_id) ||
    (previous && previous.responsibility_id !== next.responsibility_id)
  )
    fail()
  const cut = next.parent
  if (known && (cut.last_seq < known.last_seq || cut.record_version < known.record_version))
    return null
  if (
    previous &&
    (cut.last_seq < previous.parent.last_seq ||
      cut.record_version < previous.parent.record_version ||
      (cut.last_seq === previous.parent.last_seq &&
        cut.record_version === previous.parent.record_version &&
        next.accounting_revision < previous.accounting_revision))
  )
    return null
  return {
    view: next,
    parentAhead:
      !!known && (cut.last_seq > known.last_seq || cut.record_version > known.record_version),
  }
}
