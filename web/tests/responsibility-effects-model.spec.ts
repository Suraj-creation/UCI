import { describe, expect, it } from 'vitest'
import {
  acceptEffectView,
  buildDecision,
  parseEffectDetail,
  parseEffectsView,
  reviewCurrent,
} from '@/features/responsibilities/effectsModel'
import { parseCombinedAccounting } from '@/features/responsibilities/combinedAccountingModel'
import {
  actionId,
  attemptId,
  digest,
  effectDetail,
  effectStamp,
  effectsView,
  expiredEffectDetail,
  combinedView,
  messagePayload,
  parentCut,
  planningHeldView,
  testMessageCost,
} from './fixtures/responsibility-effects'
import { owner, summary } from './fixtures/responsibilities'

describe('exact scoped effect review', () => {
  it('keeps a classroom permission withdrawal visible without restoring its worksheet or exact approval', () => {
    const original = effectDetail()
    const target = 'test-aven-classroom-share'
    const redacted = {
      ...original,
      action: null,
      approval: null,
      approval_history: [],
      decision_availability: 'permission_refused',
      intent: { ...original.intent, operation: 'document.update', target },
      permission: { ...original.permission, operation: 'document.update', target, audience: null },
    }
    expect(parseEffectDetail(redacted).decision_availability).toBe('permission_refused')
    expect(parseEffectDetail({ ...redacted, historical: true }).action).toBeNull()
    expect(() => parseEffectDetail({ ...redacted, permission: original.permission })).toThrow()
  })
  it('accepts only a coherent, undecided exact review in the expiry arms', () => {
    const expired = expiredEffectDetail()
    expect(parseEffectDetail(expired).decision_availability).toBe('review_expired')
    const work_cost = { ...testMessageCost, deadline: expired.approval.expires_at }
    expect(parseEffectDetail({ ...expired, work_cost }).work_cost).toEqual(work_cost)
    expect(parseEffectDetail({ ...expired, decision_availability: 'unavailable' }).decision_availability)
      .toBe('unavailable')
    for (const change of [
      { surplus: true },
      { historical: true },
      { action: null },
      { approval: null },
      { decision_availability: 'expired' },
      { attempt: { attempt_id: attemptId } },
      { intent: { ...expired.intent, status: 'approved' } },
      { intent: { ...expired.intent, intent_id: attemptId } },
      { approval: { ...expired.approval, action_id: attemptId } },
      { approval: { ...expired.approval, approval_id: attemptId } },
      { action: { ...expired.action, action_id: attemptId } },
      { approval: { ...expired.approval, review_context: 'unexpected' } },
      { approval: { ...expired.approval, status: 'invalidated' } },
      { approval: { ...expired.approval, decision: 'rejected', decided_at: effectStamp } },
      { approval: { ...expired.approval, expires_at: 'yesterday' } },
      { approval: { ...expired.approval, record_version: 1 } },
      { approval: { ...expired.approval, scope_version: 2 } },
      { approval: { ...expired.approval, control_version: 2 } },
      { parent: { ...expired.parent, state: 'paused' } },
      { permission: { ...expired.permission, forward_active: false } },
      { permission: { ...expired.permission, version: 2 } },
      { action: { ...expired.action, payload: messagePayload({ scope_version: 2 }) } },
      { work_cost: { ...work_cost, deadline: expired.permission.forward_expires_at } },
    ]) expect(() => parseEffectDetail({ ...expired, ...change })).toThrow()
  })

  it.each([
    '2026-11-16T10:05:00Z',
    '2026-11-16T10:05:00.000000+00:00',
    '2026-11-16T10:04:59.999999Z',
  ])('rejects a forward grant deadline at or before the saved review deadline (%s)', deadline => {
    const expired = expiredEffectDetail()
    const reply = { ...expired, permission: { ...expired.permission, forward_expires_at: deadline } }
    expect(() => parseEffectDetail(reply)).toThrow('invalid_responsibility_protocol')
    expect(parseEffectDetail({ ...reply, decision_availability: 'permission_refused' })
      .decision_availability).toBe('permission_refused')
  })

  it.each(['record_version', 'scope_version', 'control_version'] as const)(
    'rejects a conflicting %s in the same approval snapshot', field => {
      const expired = expiredEffectDetail()
      const reply = { ...expired, approval_history: [
        { ...expired.approval_history[0], [field]: expired.approval[field] + 1 },
      ] }
      expect(() => parseEffectDetail(reply)).toThrow('invalid_responsibility_protocol')
      expect(parseEffectDetail({ ...reply, decision_availability: 'unavailable' })
        .decision_availability).toBe('unavailable')
    }
  )

  it('requires one consistent, undecided snapshot for a saved expired approval', () => {
    const expired = expiredEffectDetail()
    const selected = { ...expired.approval, review_revision: 2 }
    const old = {
      ...expired.approval_history[0],
      approval_id: attemptId,
      status: 'rejected',
      decision: 'rejected',
      decided_at: effectStamp,
    }
    const current = { ...expired, approval: selected, approval_history: [selected, old] }
    expect(parseEffectDetail(current).decision_availability).toBe('review_expired')
    const rejectedSnapshot = { ...selected, decision: 'rejected', decided_at: effectStamp }
    expect(parseEffectDetail({
      ...current, approval_history: [rejectedSnapshot, old], decision_availability: 'unavailable',
    }).decision_availability).toBe('unavailable')
    for (const mismatch of [
      { decision: 'rejected', decided_at: effectStamp },
      { decision: 'approved', decided_at: effectStamp, consumed_at: effectStamp },
      { decided_at: effectStamp },
      { consumed_at: effectStamp },
      { intended_approver: 'different-approver' },
      { action_id: attemptId },
      { status: 'rejected' },
      { review_context: 'different-context' },
      { created_at: '2026-11-16T10:00:00.000001Z' },
      { expires_at: '2026-11-16T10:05:00.000001+00:00' },
    ]) {
      expect(() => parseEffectDetail({
        ...current, approval_history: [{ ...selected, ...mismatch }, old],
      })).toThrow('invalid_responsibility_protocol')
    }
  })

  it('keeps fractional ordering and accepts equivalent UTC spellings in the expiry arms', () => {
    const expired = expiredEffectDetail()
    const reply = {
      ...expired,
      permission: { ...expired.permission, forward_expires_at: '2026-11-16T10:05:00.000002Z' },
      approval: {
        ...expired.approval,
        created_at: '2026-11-16T10:00:00.000000+00:00',
        expires_at: '2026-11-16T10:05:00.000001+00:00',
      },
      approval_history: [
        { ...expired.approval_history[0], expires_at: '2026-11-16T10:05:00.0000010Z' },
      ],
      work_cost: { ...testMessageCost, deadline: '2026-11-16T10:05:00.000001Z' },
    }
    expect(parseEffectDetail(reply).decision_availability).toBe('review_expired')
    expect(() => parseEffectDetail({
      ...reply,
      work_cost: { ...reply.work_cost, deadline: '2026-11-16T10:05:00Z' },
    })).toThrow('invalid_responsibility_protocol')
    expect(() => parseEffectDetail({
      ...reply,
      approval: { ...reply.approval, created_at: '2026-11-16T10:05:00.000002Z' },
    })).toThrow('invalid_responsibility_protocol')
  })

  it('accepts the opt-in test message meter and rejects incoherent or leaking quotes', () => {
    const detail = {
      ...effectDetail(),
      decision_availability: 'review_required',
      work_cost: testMessageCost,
    }
    expect(parseEffectDetail(detail).work_cost).toEqual(testMessageCost)
    for (const change of [
      { attempt_id: attemptId },
      { payer_id: 'p_other' },
      { pricing: 'USD' },
      { deadline: '2099-01-01T00:00:00Z' },
      { test_units: { ...testMessageCost.test_units, held: '16' } },
      { accounted_bytes: { ...testMessageCost.accounted_bytes, limit: '0278528' } },
      { refusal: 'unqualified_reason' },
    ]) {
      expect(() => parseEffectDetail({ ...detail, work_cost: { ...testMessageCost, ...change } })).toThrow()
    }
    expect(buildDecision('approve', parseEffectDetail(detail), owner, summary(1), Date.parse(effectStamp))).toBeNull()
    expect(buildDecision('reject', parseEffectDetail(detail), owner, summary(1), Date.parse(effectStamp))).not.toBeNull()
  })
  it('accepts a typed quiet hold only for a current pending review without a context', () => {
    const current = effectDetail()
    const held = {
      ...current,
      decision_availability: 'waiting_for_window',
      approval: { ...current.approval, review_context: null },
    }
    expect(parseEffectDetail(held).decision_availability).toBe('waiting_for_window')
    expect(() => parseEffectDetail({ ...held, approval: current.approval })).toThrow()
    expect(() => parseEffectDetail({ ...held, historical: true })).toThrow()
    expect(() => parseEffectDetail({ ...held, decision_availability: 'review_required' })).toThrow()
    expect(parseEffectDetail(current).decision_availability).toBeUndefined()
  })

  it('requires a withheld outbound review to carry only current metadata', () => {
    const current = effectDetail()
    const held = {
      ...current,
      action: null,
      approval: { ...current.approval, review_context: null },
      approval_history: [],
      decision_availability: 'outbound_content_refused',
    }
    expect(parseEffectDetail(held).action).toBeNull()
    expect(() => parseEffectDetail({ ...held, historical: true })).toThrow()
    expect(() => parseEffectDetail({ ...held, action: current.action })).toThrow()
    expect(() => parseEffectDetail({ ...held, approval: current.approval })).toThrow()
    expect(() => parseEffectDetail({ ...held, action_history: [] })).toThrow()
  })

  it('requires proven zero-call attempt details for a stored pre-invocation refusal', () => {
    const current = effectDetail()
    const attempt = {
      attempt_id: attemptId, action_id: actionId, admitted_at: current.approval.created_at,
      outcome: 'failed', usage_state: 'final', stop_state: 'stopped',
      possible_invocations: 1, observed_invocations: 0, committed_effects: 0,
    }
    const refusal = effectDetail({
      approval: { ...current.approval, status: 'consumed', decision: 'approved',
        decided_at: attempt.admitted_at, consumed_at: attempt.admitted_at, review_context: null },
      attempt,
      decision_availability: 'blocked_before_invocation',
    })
    expect(parseEffectDetail(refusal).decision_availability).toBe('blocked_before_invocation')
    for (const inconsistent of [{ outcome: 'unknown' }, { observed_invocations: 1 }])
      expect(() => parseEffectDetail({ ...refusal, attempt: { ...attempt, ...inconsistent } })).toThrow()
    expect(() => parseEffectDetail({ ...refusal, historical: true })).toThrow()
  })

  it('accepts old complete actions only as read-only historical detail without a decision context', () => {
    const old = effectDetail()
    const historical = effectDetail({
      historical: true,
      intent: { ...old.intent, generation: 2, target: 'test-new-target' },
      approval: {
        ...old.approval,
        status: 'invalidated',
        decision: 'approved',
        decided_at: '2026-11-16T10:01:00Z',
        review_context: null,
      },
    })
    const parsed = parseEffectDetail(historical)
    expect(parsed.action?.payload).toEqual(messagePayload())
    expect(parsed.approval?.decision).toBe('approved')
    const sameActionEarlierReview = parseEffectDetail(
      effectDetail({
        historical: true,
        approval: {
          ...old.approval,
          status: 'rejected',
          decision: 'rejected',
          decided_at: '2026-11-16T10:01:00Z',
          review_context: null,
        },
      })
    )
    expect(sameActionEarlierReview.action?.generation).toBe(
      sameActionEarlierReview.intent.generation
    )
    expect(
      buildDecision(
        'approve',
        sameActionEarlierReview,
        owner,
        summary(1),
        Date.parse('2026-11-16T10:02:00Z')
      )
    ).toBeNull()
    expect(() =>
      parseEffectDetail({
        ...sameActionEarlierReview,
        attempt: {
          attempt_id: '00000000-0000-4000-8000-000000000015',
          action_id: old.action.action_id,
          admitted_at: '2026-11-16T10:01:00Z',
          outcome: 'unknown',
          usage_state: 'unknown',
          stop_state: 'unknown',
          possible_invocations: 1,
          observed_invocations: 0,
          committed_effects: 0,
        },
      })
    ).toThrow()
    expect(
      buildDecision('approve', parsed, owner, summary(1), Date.parse('2026-11-16T10:02:00Z'))
    ).toBeNull()
    expect(() => parseEffectDetail({ ...historical, historical: false })).toThrow()
    expect(() =>
      parseEffectDetail({
        ...historical,
        approval: { ...historical.approval, review_context: 'not-valid-in-history' },
      })
    ).toThrow()
    expect(() =>
      parseEffectDetail({
        ...historical,
        action_history: Array.from({ length: 101 }, () => historical.action_history[0]),
      })
    ).toThrow()
    expect(() =>
      parseEffectDetail({
        ...historical,
        approval_history: Array.from({ length: 101 }, () => historical.approval_history[0]),
      })
    ).toThrow()
    expect(() =>
      parseEffectDetail({
        ...historical,
        approval_history: [
          { ...historical.approval, action_id: '00000000-0000-4000-8000-000000000099' },
        ],
      })
    ).toThrow()
  })
  it('accepts configured catalogues through 200 targets and rejects a 201st target', () => {
    const catalogue = (length: number) =>
      Array.from({ length }, (_, i) => ({
        operation: 'message.send',
        target: 'test-recipient-' + i,
        audience: 'test-audience',
      }))
    expect(parseEffectsView(effectsView({ catalogue: catalogue(101) })).catalogue).toHaveLength(
      101
    )
    expect(parseEffectsView(effectsView({ catalogue: catalogue(200) })).catalogue).toHaveLength(
      200
    )
    expect(() => parseEffectsView(effectsView({ catalogue: catalogue(201) }))).toThrow()
  })
  it('keeps complete consequence text inert and rejects open or mismatched payloads', () => {
    const parsed = parseEffectDetail(effectDetail())
    expect(parsed.action?.payload).toEqual(messagePayload())
    for (const extra of [
      { unsupported: true },
      { synthetic_exercise: false },
      { protocol_version: '1.1' },
    ])
      expect(() => parseEffectDetail(effectDetail(extra))).toThrow()
    const raw = effectDetail()
    for (const change of [
      { account_id: 'mallory' },
      { workspace_id: 'foreign' },
      { permission_id: '00000000-0000-4000-8000-000000000099' },
      { operation: 'arbitrary.execute' },
      { target: 'https://remote.test' },
      { body: 'x'.repeat(16385) },
      { hidden_parameter: 'value' },
    ]) {
      const changed = { ...raw, action: { ...raw.action, payload: messagePayload(change) } }
      if ('account_id' in change || 'workspace_id' in change)
        expect(
          reviewCurrent(
            parseEffectDetail(changed),
            owner,
            summary(1),
            Date.parse('2026-11-16T10:01:00Z')
          )
        ).toBe(false)
      else expect(() => parseEffectDetail(changed)).toThrow()
    }
  })
  it('requires the current exact review, session, cut, permission and deadline for decisions', () => {
    const detail = parseEffectDetail(effectDetail())
    const now = Date.parse('2026-11-16T10:01:00Z')
    expect(reviewCurrent(detail, owner, summary(1), now)).toBe(true)
    expect(buildDecision('approve', detail, owner, summary(1), now)).toEqual({
      operation: 'approve',
      expected_record_version: 2,
      expected_scope_version: 1,
      expected_control_version: 1,
      intent_id: detail.intent.intent_id,
      action_id: detail.action!.action_id,
      digest,
      approval_id: detail.approval!.approval_id,
      review_revision: 1,
      review_context: 'original-session-context',
    })
    expect(buildDecision('approve', detail, owner, summary(2), now)).toBeNull()
    expect(
      buildDecision('approve', detail, owner, summary(1), Date.parse('2026-11-16T10:05:00Z'))
    ).toBeNull()
    for (const approval of [
      { ...detail.approval!, review_context: null },
      { ...detail.approval!, status: 'consumed' },
    ])
      expect(
        reviewCurrent(parseEffectDetail(effectDetail({ approval })), owner, summary(1), now)
      ).toBe(false)
  })
  it('keeps the immutable action inspectable after its permission is revoked', () => {
    const raw = effectDetail()
    const detail = parseEffectDetail({
      ...raw,
      permission: { ...raw.permission, version: 2, forward_active: false },
      approval: { ...raw.approval, status: 'invalidated', review_context: null },
    })
    expect(detail.action?.payload.permission_version).toBe(1)
    expect(reviewCurrent(detail, owner, summary(1), Date.parse('2026-11-16T10:01:00Z'))).toBe(
      false
    )
  })
  it('rejects unknown closed statuses and discards old parent cuts and revisions', () => {
    for (const key of ['status', 'operation'])
      expect(() =>
        parseEffectsView(
          effectsView({ intents: [{ ...effectDetail().intent, [key]: 'unsupported' }] })
        )
      ).toThrow()
    expect(() => parseEffectsView(effectsView({ revision: 0 }))).toThrow()
  })
  it('accepts all explicit outcome dimensions without treating approval as success', () => {
    const raw = effectDetail()
    for (const outcome of ['unknown', 'succeeded', 'failed', 'conflicted'])
      for (const usage_state of ['unknown', 'final', 'conflicted'])
        for (const stop_state of ['unknown', 'stopped', 'conflicted']) {
          expect(
            parseEffectDetail({
              ...raw,
              approval: {
                ...raw.approval,
                status: 'consumed',
                decision: 'approved',
                decided_at: '2026-11-16T10:01:00Z',
                consumed_at: '2026-11-16T10:01:00Z',
                review_context: null,
              },
              attempt: {
                attempt_id: '00000000-0000-4000-8000-000000000015',
                action_id: raw.action.action_id,
                admitted_at: '2026-11-16T10:01:00Z',
                outcome,
                usage_state,
                stop_state,
                possible_invocations: 1,
                observed_invocations: 0,
                committed_effects: 0,
              },
            }).attempt?.outcome
          ).toBe(outcome)
        }
    expect(() => parseEffectsView(effectsView({ provider_available: 'yes' }))).toThrow()
    expect(
      acceptEffectView(
        null,
        parseEffectsView(effectsView({ parent: { ...parentCut(), record_version: 1 } })),
        summary(1)
      )
    ).toBeNull()
    expect(
      acceptEffectView(
        parseEffectsView(effectsView({ revision: 3 })),
        parseEffectsView(effectsView({ revision: 2 })),
        summary(1)
      )
    ).toBeNull()
  })
})
describe('combined accounting 1.1', () => {
  it('retains an open planning claim in both the parent execution places and planning attribution', () => {
    const parsed = parseCombinedAccounting(planningHeldView())
    expect(parsed.units[3]).toEqual({
      unit: 'execution_slots',
      allowance: '1',
      consumed: '0',
      reserved: '1',
      uncertain: '0',
      recovery_remaining: '0',
      remaining: '0',
      over_limit: '0',
    })
    expect(parsed.attribution[0].source).toBe('planning')
    expect(parsed.attribution[0].units[3]).toEqual({
      unit: 'execution_slots',
      allowance: '1',
      consumed: '0',
      reserved: '1',
      uncertain: '0',
      recovery_remaining: '0',
      remaining: '0',
      over_limit: '0',
    })
    expect(() =>
      parseCombinedAccounting({
        ...parsed,
        attribution: parsed.attribution.map(source =>
          source.source === 'planning' ? { ...source, units: source.units.slice(0, 3) } : source
        ),
      })
    ).toThrow()
  })
  it('preserves exact signed-64-bit decimal strings across totals and attribution', () => {
    const value = parseCombinedAccounting(combinedView())
    expect(value.units[0].consumed).toBe('9007199254740993')
    expect(value.attribution[3].units[0].allowance).toBe('9223372036854775806')
    for (const consumed of [
      9007199254740992,
      '01',
      '-1',
      '1.5',
      '9223372036854775807',
      '9223372036854775808',
    ])
      expect(() =>
        parseCombinedAccounting(
          combinedView({ units: value.units.map((u, i) => (i ? u : { ...u, consumed })) })
        )
      ).toThrow()
    expect(() =>
      parseCombinedAccounting(combinedView({ units: value.units.slice(1) }))
    ).toThrow()
    expect(() =>
      parseCombinedAccounting(combinedView({ waiting: ['unknown_reason'] }))
    ).toThrow()
  })
})
