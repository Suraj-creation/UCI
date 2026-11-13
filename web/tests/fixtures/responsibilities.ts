import type {
  SchemaAvailability,
  SchemaResponsibilityDetail,
  SchemaResponsibilitySummary,
  SchemaSnapshot,
  SchemaChangeEnvelope,
  SchemaCommandResult,
} from '@/contracts/generated/api'

export const parentId = '00000000-0000-4000-8000-000000000001'
export const commandId = '00000000-0000-4000-8000-000000000002'
export const requestId = '00000000-0000-4000-8000-000000000003'
export const epoch = '00000000-0000-4000-8000-000000000004'
export const instance = '00000000-0000-4000-8000-000000000005'
export const stamp = '2026-11-07T12:00:00Z'
export const owner = {
  principal: 'user:alice',
  workspace: 'ws_test',
  reviewedContext: btoa(JSON.stringify([1, 'alice', 'ws_test', instance, epoch])).replace(
    /=+$/,
    ''
  ),
}
export const availability: SchemaAvailability = {
  protocol_version: '1.0',
  mode: 'evaluation',
  available: true,
  enabled: true,
  read_only: false,
  reason: null,
  principal_id: 'alice',
  workspace_id: owner.workspace,
  store_epoch: epoch,
  instance_id: instance,
  evaluation_expires_at: '2099-01-01T00:00:00Z',
  inspection_until: '2099-01-01T00:30:00Z',
  tracking_supported: true,
  execution_supported: false,
}
export function cursor(seq: number, store_epoch = epoch) {
  return btoa(
    JSON.stringify({ account_id: 'alice', seq, store_epoch, v: 1, workspace_id: owner.workspace })
  )
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replace(/=+$/, '')
}
export function summary(seq = 1): SchemaResponsibilitySummary {
  return {
    responsibility_id: parentId,
    title: 'Read chapter',
    state: 'waiting',
    blocker: 'execution_unavailable',
    record_version: seq + 1,
    scope_version: seq,
    control_version: seq,
    created_at: stamp,
    updated_at: stamp,
    last_seq: seq,
    allowed_commands: ['pause', 'cancel', 'revise'],
  }
}
export function snapshot(seq = 1): SchemaSnapshot {
  return {
    protocol_version: '1.0',
    records: seq ? [summary(seq)] : [],
    last_seq: seq,
    instance_id: instance,
    store_epoch: epoch,
    cursor: cursor(seq),
  }
}
export function detail(seq = 1): SchemaResponsibilityDetail {
  return {
    protocol_version: '1.0',
    record: summary(seq),
    scope: {
      scope_version: seq,
      title: 'Read chapter',
      outcome: 'Review chapter',
      completion_criteria: ['Summarize ideas'],
      execution_policy: 'tracking_only',
      instance_id: instance,
      evaluation_profile_id: 'evaluation-v1',
      evaluation_profile_fingerprint: 'a'.repeat(64),
      evaluation_expires_at: availability.evaluation_expires_at!,
    },
    history_next_before: null,
    history: [],
  }
}
export function change(seq: number): SchemaChangeEnvelope {
  return {
    protocol_version: '1.0',
    event: 'responsibility_changed',
    command_id: commandId,
    seq,
    cursor: cursor(seq),
    record: summary(seq),
  }
}
export function receipt(seq = 1): SchemaCommandResult {
  return {
    protocol_version: '1.0',
    command_id: commandId,
    operation: 'admit',
    outcome: 'applied',
    reason: 'tracking_accepted_execution_unavailable',
    record: summary(seq),
    scope_version: seq,
    cursor: cursor(seq),
    last_seq: seq,
    transition_ids: [1, 2],
  }
}
