import { uuid, type Summary } from './model'

// Wire shape of the accounting read (slice 3 design, section 10.1). Validated field by field with
// the same exact-key style as handoffModel.ts; nothing here changes an existing validator.
type Check = (value: unknown) => boolean
type Fields<T> = { [K in keyof Required<T>]: Check }
export type AccountingUnitName = 'attempts' | 'checkpoint_bytes' | 'fixture_units'
export type AccountingParent = {
  state: string
  blocker: string | null
  record_version: number
  scope_version: number
  control_version: number
  last_seq: number
}
export type AccountingUnit = {
  unit: AccountingUnitName
  measured_by: 'owner' | 'work_report'
  allowance: number
  used: number
  in_use_now: number
  uncertain: number
  set_aside_for_recovery: number
  remaining: number
  overrun: number
}
export type AccountingLeg = {
  unit: AccountingUnitName
  reserved: number
  consumed: number
  settled: number
  uncertain: number
  released: number
  overrun: number
}
export type AccountingOutcome =
  | 'in_progress'
  | 'reported'
  | 'stopped_without_full_report'
  | 'reported_later'
  | 'reported_more_than_set_aside'
export type AccountingAttempt = {
  scope_version: number
  attempt_no: number
  state: 'open' | 'settled'
  outcome: AccountingOutcome
  units: AccountingLeg[]
}
export type WaitingReason =
  | 'attempts_used_up'
  | 'saved_progress_space_used_up'
  | 'test_units_used_up'
  | 'test_units_uncertain'
  | 'overrun_recorded'
  | 'shared_capacity_in_use'
  | 'no_payer'
  | 'more_than_one_payer'
export type ResponsibilityAccounting = {
  protocol_version: '1.0'
  responsibility_id: string
  observed_at: string
  synthetic_exercise: true
  parent: AccountingParent
  accounting_revision: number
  units: AccountingUnit[]
  attempts: AccountingAttempt[]
  waiting: WaitingReason[]
  constraint: 'own_allowance' | 'shared' | 'setup' | null
  uncertain_resolution: 'original_work_report_only'
}

const fail = (): never => {
  throw new TypeError('invalid_responsibility_protocol')
}
function object<T>(fields: Fields<T>) {
  const checks = Object.entries<Check>(fields)
  return (v: unknown): v is T =>
    typeof v === 'object' &&
    !!v &&
    !Array.isArray(v) &&
    Object.keys(v).length === checks.length &&
    checks.every(([k, check]) => Object.hasOwn(v, k) && check(Reflect.get(v, k)))
}
const one =
  (...values: readonly unknown[]): Check =>
  v =>
    values.includes(v)
const nullable =
  (check: Check): Check =>
  v =>
    v === null || check(v)
const list =
  (check: Check, min = 0, max = Infinity): Check =>
  v =>
    Array.isArray(v) && v.length >= min && v.length <= max && v.every(check)
// Unique members of a closed set.
const set =
  (...values: readonly string[]): Check =>
  v =>
    Array.isArray(v) && v.every(x => values.includes(x)) && new Set(v).size === v.length
const text =
  (min: number, max: number): Check =>
  v =>
    typeof v === 'string' && [...v].length >= min && [...v].length <= max
const nonnegative: Check = v => typeof v === 'number' && Number.isSafeInteger(v) && v >= 0
const positive: Check = v => nonnegative(v) && (v as number) > 0
const utc: Check = v => {
  if (
    typeof v !== 'string' ||
    !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)$/.test(v) ||
    v.startsWith('0000')
  )
    return false
  const time = Date.parse(v)
  return Number.isFinite(time) && new Date(time).toISOString().slice(0, 19) === v.slice(0, 19)
}

const parent = object<AccountingParent>({
  state: one(
    'proposed',
    'accepted',
    'planning',
    'running',
    'waiting',
    'paused',
    'completed',
    'partially_completed',
    'failed',
    'cancelled'
  ),
  blocker: nullable(text(1, 256)),
  record_version: positive,
  scope_version: positive,
  control_version: positive,
  last_seq: nonnegative,
})
// Exactly three units, in this order (design 10.1); the payer-only concurrency unit is never shown.
const unitOrder: readonly AccountingUnitName[] = ['attempts', 'checkpoint_bytes', 'fixture_units']
const unitChecks = unitOrder.map(name =>
  object<AccountingUnit>({
    unit: one(name),
    measured_by: one(name === 'fixture_units' ? 'work_report' : 'owner'),
    allowance: positive,
    used: nonnegative,
    in_use_now: nonnegative,
    // Only test units are reported by the work itself, so only they can be uncertain or set aside.
    uncertain: name === 'fixture_units' ? nonnegative : one(0),
    // Recovery is only ever set aside for test units.
    set_aside_for_recovery: name === 'fixture_units' ? nonnegative : one(0),
    remaining: nonnegative,
    overrun: nonnegative,
  })
)
const legChecks = unitOrder.map(name =>
  object<AccountingLeg>({
    unit: one(name),
    reserved: nonnegative,
    consumed: nonnegative,
    settled: nonnegative,
    uncertain: nonnegative,
    released: nonnegative,
    overrun: nonnegative,
  })
)
const inOrder =
  (checks: Check[]): Check =>
  v =>
    Array.isArray(v) && v.length === checks.length && checks.every((check, i) => check(v[i]))
const attempt = object<AccountingAttempt>({
  scope_version: positive,
  attempt_no: positive,
  state: one('open', 'settled'),
  outcome: one(
    'in_progress',
    'reported',
    'stopped_without_full_report',
    'reported_later',
    'reported_more_than_set_aside'
  ),
  units: inOrder(legChecks),
})
const view = object<ResponsibilityAccounting>({
  protocol_version: one('1.0'),
  responsibility_id: uuid,
  observed_at: utc,
  synthetic_exercise: one(true),
  parent,
  accounting_revision: positive,
  units: inOrder(unitChecks),
  attempts: list(attempt, 0, 100),
  waiting: set(
    'attempts_used_up',
    'saved_progress_space_used_up',
    'test_units_used_up',
    'test_units_uncertain',
    'overrun_recorded',
    'shared_capacity_in_use',
    'no_payer',
    'more_than_one_payer'
  ),
  constraint: nullable(one('own_allowance', 'shared', 'setup')),
  uncertain_resolution: one('original_work_report_only'),
})

export function parseResponsibilityAccounting(v: unknown): ResponsibilityAccounting {
  if (!view(v)) return fail()
  // A try is open exactly while it is in progress.
  if (v.attempts.some(a => (a.state === 'open') !== (a.outcome === 'in_progress'))) fail()
  // A constraint is named exactly when something is waiting.
  if ((v.constraint === null) !== (v.waiting.length === 0)) fail()
  return v
}

export type AcceptedAccounting = { view: ResponsibilityAccounting; parentAhead: boolean }
// Returns the view to show, or null when `next` is older than what the browser already holds.
export function acceptView(
  previous: ResponsibilityAccounting | null,
  next: ResponsibilityAccounting,
  known: Summary | null
): AcceptedAccounting | null {
  if (
    (known && next.responsibility_id !== known.responsibility_id) ||
    (previous && next.responsibility_id !== previous.responsibility_id)
  )
    fail()
  const cut = next.parent
  if (known && (cut.last_seq < known.last_seq || cut.record_version < known.record_version))
    return null
  if (previous) {
    const was = previous.parent
    if (cut.last_seq < was.last_seq || cut.record_version < was.record_version) return null
    if (
      cut.last_seq === was.last_seq &&
      cut.record_version === was.record_version &&
      next.accounting_revision < previous.accounting_revision
    )
      return null
  }
  return {
    view: next,
    parentAhead:
      !!known && (cut.last_seq > known.last_seq || cut.record_version > known.record_version),
  }
}
