import { epoch, parentId, summary } from './responsibilities'

export const intentId = '00000000-0000-4000-8000-000000000011'
export const permissionId = '00000000-0000-4000-8000-000000000012'
export const actionId = '00000000-0000-4000-8000-000000000013'
export const approvalId = '00000000-0000-4000-8000-000000000014'
export const attemptId = '00000000-0000-4000-8000-000000000015'
export const effectStamp = '2026-11-16T10:00:00Z'
export const digest = 'a'.repeat(64)
type Json = Record<string, unknown>
export const parentCut = () => {
  const { state, blocker, record_version, scope_version, control_version, last_seq } =
    summary(1)
  return { state, blocker, record_version, scope_version, control_version, last_seq }
}
export const intent = (over: Json = {}) => ({
  intent_id: intentId,
  generation: 1,
  status: 'prepared',
  operation: 'message.send',
  target: 'test-recipient',
  created_at: effectStamp,
  ...over,
})
export const messagePayload = (over: Json = {}) => ({
  schema_version: '1.0',
  provider: 'fake-effects-v1',
  catalogue_version: 'fake-effects-v1',
  account_id: 'alice',
  workspace_id: 'ws_test',
  responsibility_id: parentId,
  store_epoch: epoch,
  scope_version: 1,
  permission_id: permissionId,
  permission_version: 1,
  operation: 'message.send',
  target: 'test-recipient',
  audience: 'test-audience',
  subject: 'Exact subject',
  body: '  Full content\n<img src="https://invalid.test/media" onerror="alert(1)">\nlast line  ',
  ...over,
})
export const effectsView = (over: Json = {}) => ({
  protocol_version: '1.0',
  responsibility_id: parentId,
  parent: parentCut(),
  revision: 1,
  synthetic_exercise: true,
  capability: 'test_exercise',
  catalogue: [
    { operation: 'message.send', target: 'test-recipient', audience: 'test-audience' },
    { operation: 'document.update', target: 'test-document', audience: null },
  ],
  intents: [intent()],
  provider_quarantined: false,
  provider_available: true,
  provider_reason: null,
  read_only: false,
  ...over,
})
export const effectDetail = (over: Json = {}) => {
  const value = {
    protocol_version: '1.0',
    responsibility_id: parentId,
    parent: parentCut(),
    revision: 1,
    synthetic_exercise: true,
    intent: intent(),
    permission: {
      permission_id: permissionId,
      name: 'One test message',
      version: 1,
      operation: 'message.send',
      target: 'test-recipient',
      audience: 'test-audience',
      forward_active: true,
      recovery_active: true,
      forward_expires_at: '2026-11-16T10:10:00Z',
      recovery_expires_at: '2026-11-16T10:10:00Z',
    },
    action: {
      action_id: actionId,
      intent_id: intentId,
      generation: 1,
      digest,
      payload: messagePayload(),
      adopted_at: effectStamp,
    },
    approval: {
      approval_id: approvalId,
      action_id: actionId,
      review_revision: 1,
      status: 'pending',
      created_at: effectStamp,
      expires_at: '2026-11-16T10:05:00Z',
      intended_approver: 'alice',
      record_version: 2,
      scope_version: 1,
      control_version: 1,
      review_context: 'original-session-context',
      decision: null as 'approved' | 'rejected' | null,
      decided_at: null as string | null,
      consumed_at: null as string | null,
    },
    attempt: null,
    lookups: [],
    audit: [
      {
        sequence: 1,
        event: 'action_adopted',
        actor_role: 'preparer',
        actor_id: 'test-preparer',
        recorded_at: effectStamp,
      },
    ],
    ...over,
  }
  return {
    ...value,
    historical: false,
    action_history: value.action
      ? [
          {
            action_id: value.action.action_id,
            intent_id: value.action.intent_id,
            generation: value.action.generation,
            digest: value.action.digest,
            adopted_at: value.action.adopted_at,
          },
        ]
      : [],
    approval_history: value.approval ? [{ ...value.approval, review_context: null }] : [],
    ...over,
  }
}
export const combinedUnit = (unit: string, over: Json = {}) => ({
  unit,
  allowance: '9223372036854775806',
  consumed: '9007199254740993',
  reserved: '0',
  uncertain: '0',
  recovery_remaining: '0',
  remaining: '9214364837600034813',
  over_limit: '0',
  ...over,
})

export function expiredEffectDetail() {
  return effectDetail({
    approval: { ...effectDetail().approval, review_context: null },
    decision_availability: 'review_expired',
  })
}

export function historyViews() {
  const old = effectDetail()
  const currentActionId = '00000000-0000-4000-8000-000000000031'
  const currentReviewId = '00000000-0000-4000-8000-000000000032'
  const invalidatedReviewId = '00000000-0000-4000-8000-000000000034'
  const currentIntent = { ...old.intent, generation: 2, target: 'test-new-target' }
  const currentPermission = {
    ...old.permission,
    permission_id: '00000000-0000-4000-8000-000000000033',
    target: 'test-new-target',
    name: 'Current permission',
  }
  const currentAction = {
    ...old.action,
    action_id: currentActionId,
    generation: 2,
    digest: 'b'.repeat(64),
    payload: messagePayload({
      target: 'test-new-target',
      permission_id: currentPermission.permission_id,
      body: 'Current complete content',
    }),
  }
  const currentApproval = {
    ...old.approval,
    approval_id: currentReviewId,
    action_id: currentActionId,
    review_context: 'fresh-current-context',
  }
  const action_history = [currentAction, old.action].map(
    ({ action_id, intent_id, generation, digest, adopted_at }) => ({
      action_id,
      intent_id,
      generation,
      digest,
      adopted_at,
    })
  )
  const invalidated = {
    ...old.approval,
    approval_id: invalidatedReviewId,
    status: 'invalidated',
    decision: 'approved',
    decided_at: '2026-11-16T10:01:00Z',
    review_context: null,
  }
  const rejected = {
    ...old.approval,
    status: 'rejected',
    decision: 'rejected',
    decided_at: '2026-11-16T10:00:30Z',
    review_context: null,
  }
  return {
    current: effectDetail({
      intent: currentIntent,
      permission: currentPermission,
      action: currentAction,
      approval: currentApproval,
      action_history,
    }),
    historical: effectDetail({
      historical: true,
      intent: currentIntent,
      approval: invalidated,
      action_history,
      approval_history: [invalidated, rejected],
    }),
    rejected: effectDetail({
      historical: true,
      intent: currentIntent,
      approval: rejected,
      action_history,
      approval_history: [invalidated, rejected],
    }),
  }
}
export const combinedView = (over: Json = {}) => ({
  protocol_version: '1.1',
  responsibility_id: parentId,
  observed_at: effectStamp,
  synthetic_exercise: true,
  parent: parentCut(),
  accounting_revision: 1,
  coverage: 'planning_preparation_effect_recovery',
  units: ['attempts', 'bytes', 'fixture_units', 'execution_slots'].map(u => combinedUnit(u)),
  attribution: ['planning', 'content', 'preparation', 'effect', 'recovery'].map(source => ({
    source,
    units: ['attempts', 'bytes', 'fixture_units', 'execution_slots'].map(u => combinedUnit(u)),
  })),
  payer_quarantined: false,
  provider_quarantined: false,
  waiting: [],
  ...over,
})

// Hand-counted N3 planning claim under level 4: one attempt, its bounded bytes/test
// units, and the payer's sole execution place are still held by this parent.
export function planningHeldView() {
  const units = [
    {
      unit: 'attempts',
      allowance: '4',
      consumed: '1',
      reserved: '0',
      uncertain: '0',
      recovery_remaining: '0',
      remaining: '3',
      over_limit: '0',
    },
    {
      unit: 'bytes',
      allowance: '1048576',
      consumed: '0',
      reserved: '278528',
      uncertain: '0',
      recovery_remaining: '0',
      remaining: '770048',
      over_limit: '0',
    },
    {
      unit: 'fixture_units',
      allowance: '40',
      consumed: '0',
      reserved: '16',
      uncertain: '0',
      recovery_remaining: '8',
      remaining: '24',
      over_limit: '0',
    },
    {
      unit: 'execution_slots',
      allowance: '1',
      consumed: '0',
      reserved: '1',
      uncertain: '0',
      recovery_remaining: '0',
      remaining: '0',
      over_limit: '0',
    },
  ]
  return combinedView({
    units,
    attribution: ['planning', 'content', 'preparation', 'effect', 'recovery'].map(source => ({
      source,
      units:
        source === 'planning'
          ? units
          : units.map(unit => ({
              ...unit,
              consumed: '0',
              reserved: '0',
              recovery_remaining: '0',
              remaining: unit.allowance,
            })),
    })),
  })
}

export const testMessageCost = {
  meter: 'test_message_v1',
  pricing: 'unavailable',
  deadline: '2026-11-16T10:03:00Z',
  attempt_id: null,
  attempt_limit: '1',
  slot_limit: '1',
  accounted_bytes: { limit: '278528', counted: '0', reserved: '0', held: '0' },
  test_units: { limit: '16', counted: '0', reserved: '0', held: '0' },
  protected_recovery: '8',
  refusal: 'payer_open_attempts_in_use',
} as const
