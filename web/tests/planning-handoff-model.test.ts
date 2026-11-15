import test from 'node:test'
import assert from 'node:assert/strict'
import { acceptView, parsePlanningHandoff } from '../features/responsibilities/handoffModel'
import { summary } from './fixtures/responsibilities'
import {
  assignment,
  attempt,
  attemptStamp,
  handoffView,
  plan,
  proposal,
  track,
} from './fixtures/planning-handoff'

const parsed = (v = handoffView()) => parsePlanningHandoff(v)
const withParent = (last_seq: number, record_version: number, extra = {}) => {
  const base = handoffView() as { parent: object }
  return parsed(handoffView({ parent: { ...base.parent, last_seq, record_version }, ...extra }))
}

test('rejects extra keys and unknown status, basis or ownership', () => {
  assert.equal(parsed().assignments.length, 1)
  assert.throws(() => parsed(handoffView({ extra: 1 })))
  assert.throws(() => parsed(handoffView({ assignments: [assignment({ extra: 1 })] })))
  assert.throws(() => parsed(handoffView({ assignments: [assignment({ status: 'done' })] })))
  assert.throws(() => parsed(handoffView({ assignments: [assignment({ ownership: 'mine' })] })))
  assert.throws(() =>
    parsed(handoffView({ assignments: [assignment({ attempts: [attempt({ status: 'weird' })] })] }))
  )
  assert.throws(() =>
    parsed(
      handoffView({
        assignments: [
          assignment({ attempts: [attempt({ status: 'interrupted', close_basis: 'because' })] }),
        ],
      })
    )
  )
  const closed = attempt({
    status: 'interrupted',
    close_basis: 'owner_restart',
    closed_at: '2026-11-15T10:01:00Z',
  })
  assert.equal(
    parsed(handoffView({ assignments: [assignment({ attempts: [closed] })] })).assignments.length,
    1
  )
})
test('requires plan_adopted false and not_dispatched', () => {
  assert.throws(() => parsed(handoffView({ plan_adopted: true })))
  assert.throws(() => parsed(handoffView({ synthetic_exercise: false })))
  assert.throws(() =>
    parsed(
      handoffView({
        assignments: [assignment({ attempts: [attempt({ effect_certainty: 'dispatched' })] })],
      })
    )
  )
  assert.throws(() =>
    parsed(
      handoffView({ assignments: [assignment({ proposal: { ...proposal(), adopted: true } })] })
    )
  )
  assert.equal(
    parsed(handoffView({ assignments: [assignment({ proposal: proposal() })] })).assignments[0]
      .proposal?.adopted,
    false
  )
})
test('validates the four-track plan and fixture values', () => {
  const view = (p: unknown) =>
    handoffView({ assignments: [assignment({ proposal: { ...proposal(), plan: p } })] })
  const good = plan() as { tracks: unknown[]; fixture_limits: object }
  assert.doesNotThrow(() => parsed(view(good)))
  assert.throws(() => parsed(view({ ...good, tracks: good.tracks.slice(0, 3) })))
  assert.throws(() => parsed(view({ ...good, tracks: [...good.tracks].reverse() })))
  assert.throws(() =>
    parsed(
      view({ ...good, tracks: [track('research-1', 'research', 11), ...good.tracks.slice(1)] })
    )
  )
  assert.throws(() =>
    parsed(view({ ...good, fixture_limits: { ...good.fixture_limits, tokens: 1 } }))
  )
  assert.throws(() => parsed(view({ ...good, planner: 'other' })))
  assert.throws(() => parsed(view({ ...good, not_adopted: false })))
})
test('discards a view older than the known parent cut', () => {
  const known = summary(5)
  const old = withParent(4, 6)
  assert.equal(acceptView(null, old, known), null)
  assert.equal(acceptView(null, withParent(5, 5), known), null)
  assert.ok(acceptView(null, withParent(5, 6), known))
  assert.throws(() =>
    acceptView(
      null,
      parsed({ ...handoffView(), responsibility_id: '00000000-0000-4000-8000-0000000000ff' }),
      known
    )
  )
})
test('discards a lower handoff_version for the same parent cut', () => {
  const known = summary(1)
  const shown = acceptView(null, parsed(), known)!.view
  assert.equal(acceptView(shown, parsed(handoffView({ handoff_version: 2 })), known), null)
  assert.ok(acceptView(shown, parsed(handoffView({ handoff_version: 3 })), known))
  assert.ok(acceptView(shown, parsed(handoffView({ handoff_version: 4 })), known))
})
test('accepts and flags a newer parent cut', () => {
  const known = summary(1)
  const shown = acceptView(null, parsed(), known)!
  assert.equal(shown.parentAhead, false)
  const next = acceptView(shown.view, withParent(2, 3, { handoff_version: 3 }), known)
  assert.ok(next)
  assert.equal(next.parentAhead, true)
  assert.equal(next.view.parent.last_seq, 2)
})
test('requires a checkpoint of at least one byte, as the backend schema does', () => {
  const step = (bytes: number) =>
    attempt({
      checkpoints: [
        { seq: 1, kind: 'progress', digest: 'a'.repeat(64), bytes, committed_at: attemptStamp },
      ],
    })
  assert.equal(
    parsed(handoffView({ assignments: [assignment({ attempts: [step(1)] })] })).assignments.length,
    1
  )
  assert.throws(() => parsed(handoffView({ assignments: [assignment({ attempts: [step(0)] })] })))
})
