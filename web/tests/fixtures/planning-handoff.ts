import { parentId, stamp, summary } from './responsibilities'

export const assignmentId = '00000000-0000-4000-8000-0000000000a1'
export const attemptStamp = '2026-11-15T10:00:05Z'
const digest = 'b'.repeat(64)

export type Json = Record<string, unknown>
export function track(id: string, role: string, invocations: number | null): Json {
  return {
    track_id: id,
    role,
    objective: 'Objective for ' + id,
    expected_evidence: ['Evidence for ' + id],
    fixture_limits: {
      author_proposed_not_policy: true,
      replacements_max: 1,
      delegation_depth_max: 1,
      invocations_per_attempt: invocations,
    },
  }
}
export function plan(): Json {
  return {
    plan_version: 1,
    planner: 'synthetic-deterministic-v1',
    scope_version: 1,
    scope_digest: digest,
    not_adopted: true,
    fixture_limits: {
      author_proposed_not_policy: true,
      total_invocations: 60,
      tokens: 60000,
      active_execution_minutes: 30,
      retained_artifact_bytes: 20971520,
      completion_notifications_per_audience_and_version: 1,
    },
    tracks: [
      track('research-1', 'research', 10),
      track('research-2', 'research', 10),
      track('synthesis', 'synthesis', null),
      track('challenge', 'challenge', null),
    ],
  }
}
export function attempt(over: Json = {}): Json {
  return {
    attempt_no: 1,
    worker_id: 'synthetic-planner-1',
    status: 'open',
    close_basis: null,
    effect_certainty: 'not_dispatched',
    fence: 1,
    opened_at: attemptStamp,
    closed_at: null,
    usage: { commands: 3, renewals: 2, discovery_calls: 1, checkpoints: 1, checkpoint_bytes: 120 },
    checkpoints: [{ seq: 1, kind: 'progress', digest, bytes: 120, committed_at: attemptStamp }],
    ...over,
  }
}
export function assignment(over: Json = {}): Json {
  return {
    assignment_id: assignmentId,
    scope_version: 1,
    kind: 'synthetic_plan',
    status: 'active',
    blocked_reason: null,
    attempt_count: 1,
    attempt_limit: 3,
    fence_version: 1,
    handoff_version: 3,
    ownership: 'active',
    holder_worker_id: 'synthetic-planner-1',
    last_contact_at: attemptStamp,
    last_checkpoint_at: attemptStamp,
    last_checkpoint_seq: 1,
    last_checkpoint_attempt: 1,
    attempts: [attempt()],
    proposal: null,
    ...over,
  }
}
export function proposal(): Json {
  return { attempt_no: 1, seq: 2, digest, recorded_at: attemptStamp, adopted: false, plan: plan() }
}
export function handoffView(over: Json = {}): Json {
  const s = summary(1)
  return {
    protocol_version: '1.0',
    responsibility_id: parentId,
    parent: {
      state: s.state,
      blocker: s.blocker,
      record_version: s.record_version,
      scope_version: s.scope_version,
      control_version: s.control_version,
      last_seq: s.last_seq,
    },
    handoff_version: 3,
    observed_at: stamp,
    synthetic_exercise: true,
    plan_adopted: false,
    min_read_interval_ms: 2000,
    assignments: [assignment()],
    ...over,
  }
}
