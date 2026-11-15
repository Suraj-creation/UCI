import { uuid, type Summary } from './model'

// Wire shapes of the planning-handoff read (slice 2 plan, section 3.2). Validated field by field
// with the same exact-key style as model.ts; nothing here changes a responsibility validator.
type Check = (value: unknown) => boolean
type Fields<T> = { [K in keyof Required<T>]: Check }
export type HandoffParent = {
  state: string
  blocker: string | null
  record_version: number
  scope_version: number
  control_version: number
  last_seq: number
}
export type HandoffTrack = {
  track_id: string
  role: 'research' | 'synthesis' | 'challenge'
  objective: string
  expected_evidence: string[]
  fixture_limits: {
    author_proposed_not_policy: true
    replacements_max: 1
    delegation_depth_max: 1
    invocations_per_attempt: 10 | null
  }
}
export type HandoffPlan = {
  plan_version: 1
  planner: 'synthetic-deterministic-v1'
  scope_version: number
  scope_digest: string
  not_adopted: true
  fixture_limits: {
    author_proposed_not_policy: true
    total_invocations: 60
    tokens: 60000
    active_execution_minutes: 30
    retained_artifact_bytes: 20971520
    completion_notifications_per_audience_and_version: 1
  }
  tracks: HandoffTrack[]
}
export type HandoffAttempt = {
  attempt_no: number
  worker_id: string
  status: 'open' | 'succeeded' | 'failed' | 'interrupted' | 'cancelled'
  close_basis: string | null
  effect_certainty: 'not_dispatched'
  fence: number
  opened_at: string
  closed_at: string | null
  usage: {
    commands: number
    renewals: number
    discovery_calls: number
    checkpoints: number
    checkpoint_bytes: number
  }
  checkpoints: { seq: number; kind: string; digest: string; bytes: number; committed_at: string }[]
}
export type HandoffProposal = {
  attempt_no: number
  seq: number
  digest: string
  recorded_at: string
  adopted: false
  plan: HandoffPlan
}
export type HandoffAssignment = {
  assignment_id: string
  scope_version: number
  kind: 'synthetic_plan'
  status: 'queued' | 'active' | 'awaiting_result_validation' | 'blocked' | 'cancelled'
  blocked_reason: 'parent_not_eligible' | 'attempt_limit_reached' | null
  attempt_count: number
  attempt_limit: number
  fence_version: number
  handoff_version: number
  ownership: 'active' | 'expired' | 'absent' | 'unknown'
  holder_worker_id: string | null
  last_contact_at: string | null
  last_checkpoint_at: string | null
  last_checkpoint_seq: number | null
  last_checkpoint_attempt: number | null
  attempts: HandoffAttempt[]
  proposal: HandoffProposal | null
}
export type PlanningHandoff = {
  protocol_version: '1.0'
  responsibility_id: string
  parent: HandoffParent
  handoff_version: number
  observed_at: string
  synthetic_exercise: true
  plan_adopted: false
  min_read_interval_ms: number
  assignments: HandoffAssignment[]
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
const text =
  (min: number, max: number): Check =>
  v =>
    typeof v === 'string' && [...v].length >= min && [...v].length <= max
const nonnegative: Check = v => typeof v === 'number' && Number.isSafeInteger(v) && v >= 0
const positive: Check = v => nonnegative(v) && (v as number) > 0
const digest: Check = v => typeof v === 'string' && /^[a-f0-9]{64}$/.test(v)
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
const worker = text(1, 255)

const parent = object<HandoffParent>({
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
const trackLimits = (invocations: 10 | null) =>
  object<HandoffTrack['fixture_limits']>({
    author_proposed_not_policy: one(true),
    replacements_max: one(1),
    delegation_depth_max: one(1),
    invocations_per_attempt: one(invocations),
  })
const track = (id: string, role: HandoffTrack['role'], invocations: 10 | null) =>
  object<HandoffTrack>({
    track_id: one(id),
    role: one(role),
    objective: text(1, 500),
    expected_evidence: list(text(1, 300), 1, 4),
    fixture_limits: trackLimits(invocations),
  })
const trackChecks = [
  track('research-1', 'research', 10),
  track('research-2', 'research', 10),
  track('synthesis', 'synthesis', null),
  track('challenge', 'challenge', null),
]
const plan = object<HandoffPlan>({
  plan_version: one(1),
  planner: one('synthetic-deterministic-v1'),
  scope_version: positive,
  scope_digest: digest,
  not_adopted: one(true),
  fixture_limits: object<HandoffPlan['fixture_limits']>({
    author_proposed_not_policy: one(true),
    total_invocations: one(60),
    tokens: one(60000),
    active_execution_minutes: one(30),
    retained_artifact_bytes: one(20971520),
    completion_notifications_per_audience_and_version: one(1),
  }),
  tracks: v => Array.isArray(v) && v.length === 4 && trackChecks.every((check, i) => check(v[i])),
})
const basis = one(
  'worker_released',
  'lease_expired_fenced',
  'owner_restart',
  'owner_control',
  'proposal_rejected',
  'account_access_lost'
)
const attempt = object<HandoffAttempt>({
  attempt_no: positive,
  worker_id: worker,
  status: one('open', 'succeeded', 'failed', 'interrupted', 'cancelled'),
  close_basis: nullable(basis),
  effect_certainty: one('not_dispatched'),
  fence: positive,
  opened_at: utc,
  closed_at: nullable(utc),
  usage: object<HandoffAttempt['usage']>({
    commands: nonnegative,
    renewals: nonnegative,
    discovery_calls: nonnegative,
    checkpoints: nonnegative,
    checkpoint_bytes: nonnegative,
  }),
  checkpoints: list(
    object<HandoffAttempt['checkpoints'][number]>({
      seq: positive,
      kind: one('progress', 'plan_proposal'),
      digest,
      bytes: nonnegative,
      committed_at: utc,
    }),
    0,
    16
  ),
})
// Plan 3.3: the closed status and close-basis pairing.
const pairs: Record<string, readonly (string | null)[]> = {
  open: [null],
  succeeded: [null],
  failed: ['proposal_rejected'],
  interrupted: ['worker_released', 'lease_expired_fenced', 'owner_restart', 'account_access_lost'],
  cancelled: ['owner_control'],
}
const proposal = object<HandoffProposal>({
  attempt_no: positive,
  seq: positive,
  digest,
  recorded_at: utc,
  adopted: one(false),
  plan,
})
const assignment = object<HandoffAssignment>({
  assignment_id: uuid,
  scope_version: positive,
  kind: one('synthetic_plan'),
  status: one('queued', 'active', 'awaiting_result_validation', 'blocked', 'cancelled'),
  blocked_reason: nullable(one('parent_not_eligible', 'attempt_limit_reached')),
  attempt_count: nonnegative,
  attempt_limit: positive,
  fence_version: nonnegative,
  handoff_version: positive,
  ownership: one('active', 'expired', 'absent', 'unknown'),
  holder_worker_id: nullable(worker),
  last_contact_at: nullable(utc),
  last_checkpoint_at: nullable(utc),
  last_checkpoint_seq: nullable(positive),
  last_checkpoint_attempt: nullable(positive),
  attempts: list(attempt, 0, 16),
  proposal: nullable(proposal),
})
const view = object<PlanningHandoff>({
  protocol_version: one('1.0'),
  responsibility_id: uuid,
  parent,
  handoff_version: nonnegative,
  observed_at: utc,
  synthetic_exercise: one(true),
  plan_adopted: one(false),
  min_read_interval_ms: positive,
  assignments: list(assignment, 0, 100),
})

export function parsePlanningHandoff(v: unknown): PlanningHandoff {
  if (!view(v)) return fail()
  for (const a of v.assignments) {
    if (
      (a.status === 'blocked') !== (a.blocked_reason !== null) ||
      a.attempts.some(t => !pairs[t.status].includes(t.close_basis))
    )
      fail()
  }
  return v
}

export type AcceptedHandoff = { view: PlanningHandoff; parentAhead: boolean }
// Returns the view to show, or null when `next` is older than what the browser already holds.
export function acceptView(
  previous: PlanningHandoff | null,
  next: PlanningHandoff,
  known: Summary | null
): AcceptedHandoff | null {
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
      next.handoff_version < previous.handoff_version
    )
      return null
  }
  return {
    view: next,
    parentAhead:
      !!known && (cut.last_seq > known.last_seq || cut.record_version > known.record_version),
  }
}
