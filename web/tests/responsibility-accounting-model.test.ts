import test from 'node:test'
import assert from 'node:assert/strict'
import {
  acceptView,
  parseResponsibilityAccounting,
} from '../features/responsibilities/accountingModel'
import { summary } from './fixtures/responsibilities'

// The accounting view of the slice 3 design (section 10.1), built here so this suite does not
// depend on a generated contract: the backend endpoint is coded against that table.
type Json = Record<string, unknown>
const unitNames = ['attempts', 'checkpoint_bytes', 'fixture_units'] as const
const unitRow = (unit: string, over: Json = {}): Json => ({
  unit,
  measured_by: unit === 'fixture_units' ? 'work_report' : 'owner',
  allowance: unit === 'attempts' ? 4 : unit === 'checkpoint_bytes' ? 1048576 : 40,
  used: 1,
  in_use_now: 0,
  uncertain: 0,
  set_aside_for_recovery: unit === 'fixture_units' ? 8 : 0,
  remaining: 2,
  overrun: 0,
  ...over,
})
const legRow = (unit: string, over: Json = {}): Json => ({
  unit,
  reserved: 16,
  consumed: 1,
  settled: 1,
  uncertain: 0,
  released: 15,
  overrun: 0,
  ...over,
})
const attemptRow = (over: Json = {}): Json => ({
  scope_version: 1,
  attempt_no: 1,
  state: 'settled',
  outcome: 'reported',
  units: unitNames.map(unit => legRow(unit)),
  ...over,
})
function accountingView(over: Json = {}): unknown {
  const { state, blocker, record_version, scope_version, control_version, last_seq } = summary(1)
  return {
    protocol_version: '1.0',
    responsibility_id: summary(1).responsibility_id,
    observed_at: '2026-11-15T10:00:00Z',
    synthetic_exercise: true,
    parent: { state, blocker, record_version, scope_version, control_version, last_seq },
    accounting_revision: 3,
    units: unitNames.map(unit => unitRow(unit)),
    attempts: [attemptRow()],
    waiting: [],
    constraint: null,
    uncertain_resolution: 'original_work_report_only',
    ...over,
  }
}
const parsed = (over: Json = {}) => parseResponsibilityAccounting(accountingView(over))
const withParent = (last_seq: number, record_version: number, extra: Json = {}) => {
  const base = accountingView() as { parent: object }
  return parsed({ parent: { ...base.parent, last_seq, record_version }, ...extra })
}

test('rejects extra keys and unknown units or reasons', () => {
  assert.equal(parsed().units.length, 3)
  // No key beyond the table: nothing about a shared payer or another responsibility can ride along.
  for (const extra of ['payer_id', 'payer_balance', 'other_responsibility_count', 'worker_id'])
    assert.throws(() => parsed({ [extra]: 1 }), extra)
  const units = (i: number, over: Json) =>
    unitNames.map((unit, at) => unitRow(unit, at === i ? over : {}))
  assert.throws(() => parsed({ units: units(0, { extra: 1 }) }))
  assert.throws(() => parsed({ attempts: [attemptRow({ extra: 1 })] }))
  assert.throws(() =>
    parsed({ attempts: [attemptRow({ units: unitNames.map(u => legRow(u, { extra: 1 })) })] })
  )
  // Exactly three units, in order; the payer-only concurrency unit is never shown.
  assert.throws(() =>
    parsed({ units: [unitRow('attempts'), unitRow('open_attempts'), unitRow('fixture_units')] })
  )
  assert.throws(() =>
    parsed({ units: [unitRow('checkpoint_bytes'), unitRow('attempts'), unitRow('fixture_units')] })
  )
  assert.throws(() => parsed({ units: unitNames.slice(0, 2).map(u => unitRow(u)) }))
  assert.throws(() => parsed({ units: [...unitNames.map(u => unitRow(u)), unitRow('attempts')] }))
  assert.throws(() => parsed({ attempts: [attemptRow({ units: [legRow('attempts')] })] }))
  assert.throws(() => parsed({ units: units(2, { measured_by: 'owner' }) }))
  assert.throws(() => parsed({ units: units(0, { measured_by: 'work_report' }) }))
  // Closed sets: waiting reasons, constraint, state, outcome, protocol and literals.
  const reasons = [
    'attempts_used_up',
    'saved_progress_space_used_up',
    'test_units_used_up',
    'test_units_uncertain',
    'overrun_recorded',
    'shared_capacity_in_use',
    'no_payer',
    'more_than_one_payer',
  ]
  const waiting = { constraint: 'shared' } // a constraint is named whenever something waits
  for (const reason of reasons)
    assert.deepEqual(parsed({ ...waiting, waiting: [reason] }).waiting, [reason])
  assert.throws(() => parsed({ ...waiting, waiting: ['payer_open_attempts_in_use'] }))
  assert.throws(() => parsed({ ...waiting, waiting: ['worker_busy'] }))
  assert.throws(() => parsed({ ...waiting, waiting: ['attempts_used_up', 'attempts_used_up'] }))
  assert.throws(() => parsed({ ...waiting, waiting: 'attempts_used_up' }))
  for (const constraint of ['own_allowance', 'shared', 'setup'])
    assert.equal(parsed({ waiting: ['attempts_used_up'], constraint }).constraint, constraint)
  assert.equal(parsed({ waiting: [], constraint: null }).constraint, null)
  // The constraint is named exactly when something is waiting (the backend's own rule).
  assert.throws(() => parsed({ waiting: [], constraint: 'own_allowance' }))
  assert.throws(() => parsed({ waiting: ['no_payer'], constraint: null }))
  assert.throws(() => parsed({ ...waiting, waiting: ['attempts_used_up'], constraint: 'payer' }))
  assert.throws(() => parsed({ constraint: undefined }))
  assert.throws(() => parsed({ attempts: [attemptRow({ state: 'closed' })] }))
  assert.throws(() => parsed({ attempts: [attemptRow({ outcome: 'fenced' })] }))
  assert.throws(() => parsed({ attempts: [attemptRow({ state: 'open', outcome: 'reported' })] }))
  assert.throws(() =>
    parsed({ attempts: [attemptRow({ state: 'settled', outcome: 'in_progress' })] })
  )
  assert.equal(
    parsed({ attempts: [attemptRow({ state: 'open', outcome: 'in_progress' })] }).attempts.length,
    1
  )
  for (const outcome of [
    'reported',
    'stopped_without_full_report',
    'reported_later',
    'reported_more_than_set_aside',
  ])
    assert.equal(parsed({ attempts: [attemptRow({ outcome })] }).attempts[0].outcome, outcome)
  assert.throws(() => parsed({ protocol_version: '1.1' }))
  assert.throws(() => parsed({ synthetic_exercise: false }))
  assert.throws(() => parsed({ uncertain_resolution: 'operator' }))
  assert.throws(() => parsed({ attempts: Array.from({ length: 101 }, () => attemptRow()) }))
  // Amounts are exact browser integers; recovery is only ever set aside for test units.
  for (const bad of [-1, 1.5, 2 ** 53, '1', null])
    assert.throws(() => parsed({ units: units(2, { used: bad }) }), String(bad))
  assert.equal(
    parsed({ units: units(2, { allowance: 2 ** 53 - 1 }) }).units[2].allowance,
    2 ** 53 - 1
  )
  assert.throws(() => parsed({ units: units(0, { set_aside_for_recovery: 1 }) }))
  assert.throws(() => parsed({ units: units(1, { set_aside_for_recovery: 1 }) }))
  // The backend's own bounds: an allowance and a revision are at least 1, and only test units,
  // which the work reports itself, can be uncertain.
  assert.throws(() => parsed({ units: units(2, { allowance: 0 }) }))
  assert.throws(() => parsed({ accounting_revision: 0 }))
  assert.throws(() => parsed({ units: units(0, { uncertain: 1 }) }))
  assert.throws(() => parsed({ units: units(1, { uncertain: 1 }) }))
  assert.equal(parsed({ units: units(2, { uncertain: 15 }) }).units[2].uncertain, 15)
})

test('discards an older parent cut or lower revision', () => {
  const known = summary(5)
  assert.equal(acceptView(null, withParent(4, 6), known), null)
  assert.equal(acceptView(null, withParent(5, 5), known), null)
  assert.ok(acceptView(null, withParent(5, 6), known))
  assert.throws(() =>
    acceptView(null, parsed({ responsibility_id: '00000000-0000-4000-8000-0000000000ff' }), known)
  )
  // The same parent cut: the accounting revision never goes down.
  const first = summary(1)
  const shown = acceptView(null, parsed({ accounting_revision: 5 }), first)!
  assert.equal(shown.parentAhead, false)
  assert.equal(acceptView(shown.view, parsed({ accounting_revision: 4 }), first), null)
  assert.ok(acceptView(shown.view, parsed({ accounting_revision: 5 }), first))
  assert.ok(acceptView(shown.view, parsed({ accounting_revision: 6 }), first))
  // An older parent cut than the one already shown is discarded whatever its revision.
  const ahead = acceptView(shown.view, withParent(2, 3, { accounting_revision: 9 }), first)!
  assert.equal(ahead.parentAhead, true)
  assert.equal(acceptView(ahead.view, parsed({ accounting_revision: 99 }), first), null)
  assert.equal(acceptView(ahead.view, withParent(2, 2, { accounting_revision: 99 }), first), null)
  // Only the same cut compares revisions: a newer cut is accepted and flagged.
  assert.equal(
    acceptView(ahead.view, withParent(3, 4, { accounting_revision: 1 }), first)!.parentAhead,
    true
  )
  assert.throws(() =>
    acceptView(
      shown.view,
      parsed({ responsibility_id: '00000000-0000-4000-8000-0000000000ff' }),
      null
    )
  )
})
