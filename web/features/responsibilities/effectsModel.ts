import type {
  SchemaActionView,
  SchemaApprovalView,
  SchemaAttemptView,
  SchemaCanonicalDocumentUpdate,
  SchemaCanonicalMessageSend,
  SchemaEffectAuditEntry,
  SchemaEffectCommandEnvelope,
  SchemaEffectCommandResult,
  SchemaEffectDetail,
  SchemaEffectDetailWithDecision,
  SchemaEffectDetailWithReviewExpiry,
  SchemaEffectMeterAmount,
  SchemaTestMessageCost,
  SchemaEffectsView,
  SchemaEffectTargetView,
  SchemaIntentSummary,
  SchemaLookupView,
  SchemaPermissionView,
} from '@/contracts/generated/api'
import { amount } from './combinedAccountingModel'
import { uuid, type BrowserOwner, type Summary } from './model'
import {
  bool,
  digest,
  fail,
  list,
  nonnegative,
  nullable,
  object,
  one,
  parent,
  positive,
  target,
  text,
  utc,
} from './effectsValidation'

export type EffectsView = SchemaEffectsView & { calendar_target?: "test-aven-study-calendar" }
type Approval = SchemaApprovalView & {
  decision: 'approved' | 'rejected' | null
  decided_at: string | null
  consumed_at: string | null
  review_context: string | null
}
type ActionHistory = Pick<
  SchemaActionView,
  'action_id' | 'intent_id' | 'generation' | 'digest' | 'adopted_at'
>
export type EffectDetail = Omit<
  SchemaEffectDetail,
  'approval' | 'approval_history' | 'historical' | 'action_history'
> & {
  historical: boolean
  action_history: ActionHistory[]
  approval_history: Approval[]
  approval: Approval | null
  decision_availability?: SchemaEffectDetailWithDecision['decision_availability'] |
    SchemaEffectDetailWithReviewExpiry['decision_availability']
  work_cost?: SchemaTestMessageCost
}
export type EffectEnvelope = SchemaEffectCommandEnvelope
export type EffectCommand = EffectEnvelope['command']
export type EffectResult = SchemaEffectCommandResult
export type Draft = Extract<EffectCommand, { operation: 'request_intent' }>['draft']
const operation = one('message.send', 'document.update')
const intent = object<SchemaIntentSummary>({
  intent_id: uuid,
  generation: positive,
  status: one(
    'queued',
    'preparing',
    'prepared',
    'approved',
    'admitted',
    'invalidated',
    'rejected',
    'cancelled'
  ),
  operation,
  target,
  created_at: utc,
})
const context = {
  schema_version: one('1.0'),
  provider: one('fake-effects-v1'),
  catalogue_version: one('fake-effects-v1'),
  account_id: text(1, 255),
  workspace_id: text(0, 255),
  responsibility_id: uuid,
  store_epoch: uuid,
  scope_version: positive,
  permission_id: uuid,
  permission_version: positive,
}
const message = object<SchemaCanonicalMessageSend>({
  ...context,
  operation: one('message.send'),
  target,
  audience: target,
  subject: text(),
  body: text(),
})
const document = object<SchemaCanonicalDocumentUpdate>({
  ...context,
  provider: one('fake-effects-v1', 'sandbox-calendar-v1', 'paired-notes-v1', 'synthetic-classroom-v1'),
  operation: one('document.update'),
  target,
  expected_version: positive,
  content: text(),
})
const permission = object<SchemaPermissionView>({
  permission_id: uuid,
  name: text(1, 160),
  version: positive,
  operation,
  target,
  audience: nullable(target),
  forward_active: bool,
  recovery_active: bool,
  forward_expires_at: utc,
  recovery_expires_at: utc,
})
const action = object<SchemaActionView>({
  action_id: uuid,
  intent_id: uuid,
  generation: positive,
  digest,
  payload: v => message(v) || document(v),
  adopted_at: utc,
})
const approval = object<Approval>({
  approval_id: uuid,
  action_id: uuid,
  review_revision: positive,
  status: one(
    'pending',
    'approved',
    'rejected',
    'consumed',
    'invalidated',
    'needs_fresh_review'
  ),
  created_at: utc,
  expires_at: utc,
  intended_approver: text(1, 255),
  record_version: positive,
  scope_version: positive,
  control_version: positive,
  review_context: nullable(text(1, 4096)),
  decision: nullable(one('approved', 'rejected')),
  decided_at: nullable(utc),
  consumed_at: nullable(utc),
})
const actionHistory = object<ActionHistory>({
  action_id: uuid,
  intent_id: uuid,
  generation: positive,
  digest,
  adopted_at: utc,
})
const attemptFields = {
  attempt_id: uuid,
  action_id: uuid,
  admitted_at: utc,
  outcome: one('unknown', 'succeeded', 'failed', 'conflicted'),
  usage_state: one('unknown', 'final', 'conflicted'),
  stop_state: one('unknown', 'stopped', 'conflicted'),
  possible_invocations: one(1),
  observed_invocations: nonnegative,
  committed_effects: nonnegative,
}
const attempt = object<SchemaAttemptView>(attemptFields)
const calendarAttempt = object<SchemaAttemptView & { calendar_receipt_id: string }>({ ...attemptFields, calendar_receipt_id: uuid })
const pairedAttempt = object<SchemaAttemptView & { paired_notes_receipt_id: string }>({ ...attemptFields, paired_notes_receipt_id: uuid })
const lookup = object<SchemaLookupView>({
  lookup_id: uuid,
  attempt_id: uuid,
  number: positive,
  state: one('pending', 'completed', 'unknown'),
  requested_at: utc,
})
const audit = object<SchemaEffectAuditEntry>({
  sequence: positive,
  event: text(1, 160),
  actor_role: one('human', 'preparer', 'owner', 'receiver'),
  actor_id: text(1, 160),
  recorded_at: utc,
})
const catalogue = object<SchemaEffectTargetView>({
  operation,
  target,
  audience: nullable(target),
})
const common = {
  protocol_version: one('1.0'),
  responsibility_id: uuid,
  parent,
  revision: positive,
  synthetic_exercise: one(true),
}
const viewFields = {
  ...common,
  capability: one('test_exercise'),
  catalogue: list(catalogue, 200),
  intents: list(intent),
  provider_quarantined: bool,
  provider_available: bool,
  provider_reason: nullable(text(1, 160)),
  read_only: bool,
}
const view = object<SchemaEffectsView>(viewFields)
const calendarView = object<EffectsView>({ ...viewFields, calendar_target: one("test-aven-study-calendar") })
const detailFields = {
  ...common,
  intent,
  permission,
  action: nullable(action),
  approval: nullable(approval),
  attempt: nullable(value => attempt(value) || calendarAttempt(value) || pairedAttempt(value)),
  lookups: list(lookup),
  audit: list(audit),
  historical: bool,
  action_history: list(actionHistory),
  approval_history: list(approval),
}
export const workCostRefusalKeys = {
  payer_unresolved: 'workCostNoPayer',
  payer_ambiguous: 'workCostAmbiguousPayer',
  payer_evidence_conflict: 'workCostPayerConflict',
  provider_evidence_conflict: 'workCostReceiverConflict',
  parent_overrun_recorded: 'workCostOverrun',
  parent_attempts_exhausted: 'workCostAttemptsExhausted',
  parent_checkpoint_bytes_exhausted: 'workCostBytesExhausted',
  parent_fixture_units_exhausted: 'workCostUnitsExhausted',
  payer_open_attempts_in_use: 'workCostSharedSlots',
  payer_fixture_units_exhausted: 'workCostSharedUnits',
  handoff_capacity_exhausted: 'workCostStoreExhausted',
  receiver_unavailable: 'workCostReceiverUnavailable',
} as const satisfies Record<NonNullable<SchemaTestMessageCost['refusal']>, string>

const meterAmount = object<SchemaEffectMeterAmount>({
  limit: amount,
  counted: amount,
  reserved: amount,
  held: amount,
})
const workCost = object<SchemaTestMessageCost>({
  meter: one('test_message_v1'),
  pricing: one('unavailable'),
  deadline: utc,
  attempt_id: nullable(uuid),
  attempt_limit: amount,
  slot_limit: amount,
  accounted_bytes: meterAmount,
  test_units: meterAmount,
  protected_recovery: amount,
  refusal: nullable(one(...Object.keys(workCostRefusalKeys))),
})
type LegacyDetail = Omit<EffectDetail, 'work_cost'>
const detail = object<Omit<LegacyDetail, 'decision_availability'>>(detailFields)
const decisionAvailability = one(
  'review_required', 'waiting_for_window', 'permission_refused',
  'occurrence_policy_refused', 'outbound_content_refused', 'outbound_notice_content_refused',
  'blocked_before_invocation', 'unavailable'
)
const detailWithDecision = object<LegacyDetail>({
  ...detailFields,
  decision_availability: decisionAvailability,
})
const detailWithCost = object<EffectDetail>({
  ...detailFields,
  decision_availability: decisionAvailability,
  work_cost: workCost,
})
const detailWithReviewExpiry = object<LegacyDetail>({
  ...detailFields,
  decision_availability: one('review_expired'),
})
const detailWithReviewExpiryAndCost = object<EffectDetail>({
  ...detailFields,
  decision_availability: one('review_expired'),
  work_cost: workCost,
})
const result = object<EffectResult>({
  protocol_version: one('1.0'),
  command_id: uuid,
  operation: one(
    'request_intent',
    'revise_intent',
    'renew_review',
    'approve',
    'reject',
    'revoke_permission',
    'stop_outcome_checks',
    'lookup'
  ),
  outcome: one('applied', 'rejected'),
  reason: text(1, 160),
  intent_id: nullable(uuid),
  generation: nullable(positive),
  action_id: nullable(uuid),
  approval_id: nullable(uuid),
  attempt_id: nullable(uuid),
  lookup_id: nullable(uuid),
  duplicate: bool,
})

export function parseEffectsView(v: unknown): EffectsView {
  if (!view(v) && !calendarView(v)) return fail()
  if (new Set(v.intents.map(i => i.intent_id)).size !== v.intents.length) fail()
  for (const item of v.catalogue)
    if ((item.operation === 'message.send') !== (item.audience !== null)) fail()
  return v
}
export function isOutboundHold(availability: EffectDetail['decision_availability']) {
  return availability === 'outbound_content_refused' || availability === 'outbound_notice_content_refused'
}

function utcOrderKey(stamp: string): string {
  // Validated UTC timestamps sort by seconds and then by their exact fraction.
  const [seconds, fraction = ''] = stamp.replace(/(?:Z|\+00:00)$/, '').split('.')
  return seconds + '.' + fraction.replace(/0+$/, '')
}

function matchesPendingApprovalSnapshot(selected: Approval, saved: Approval): boolean {
  // The two strict views describe the same ledger row. Its decision timestamps are null.
  const { created_at, expires_at, ...facts } = selected
  return (
    utcOrderKey(created_at) === utcOrderKey(saved.created_at) &&
    utcOrderKey(expires_at) === utcOrderKey(saved.expires_at) &&
    (Object.keys(facts) as (keyof typeof facts)[]).every(field => facts[field] === saved[field])
  )
}

export function parseEffectDetail(v: unknown): EffectDetail {
  if (!detailWithCost(v) && !detailWithDecision(v) && !detail(v) &&
      !detailWithReviewExpiryAndCost(v) && !detailWithReviewExpiry(v)) return fail()
  const parsed: EffectDetail = v
  const { intent: i, action: a, permission: p, approval: r, attempt: t, decision_availability: availability } = parsed
  const cost = parsed.work_cost
  if (cost) {
    if (
      v.historical ||
      p.operation !== 'message.send' ||
      !r ||
      Date.parse(cost.deadline) > Date.parse(r.expires_at) ||
      cost.attempt_id !== (t?.attempt_id ?? null) ||
      [cost.attempt_limit, cost.slot_limit, cost.accounted_bytes.limit, cost.test_units.limit].includes('0')
    ) return fail()
    if (t ? cost.refusal !== null : (
      !a || (r.status !== 'pending' && r.status !== 'approved') ||
      [cost.accounted_bytes, cost.test_units].some(m =>
        m.counted !== '0' || m.reserved !== '0' || m.held !== '0'
      )
    )) fail()
  }
  if (availability !== undefined && (availability === 'review_required') !== !!r?.review_context) fail()
  if (availability === 'review_expired') {
    if (!r) return fail()
    const cut = v.parent
    const saved = v.approval_history[0]
    const action = v.action_history[0]
    const deadline = utcOrderKey(r.expires_at)
    if (
      v.historical || !a || t || i.status !== 'prepared' || r.status !== 'pending' ||
      r.decision !== null || r.decided_at !== null || r.consumed_at !== null ||
      cut.state !== 'waiting' || cut.blocker !== 'execution_unavailable' ||
      r.record_version !== cut.record_version || r.scope_version !== cut.scope_version ||
      r.control_version !== cut.control_version || !p.forward_active ||
      a.payload.permission_version !== p.version || a.payload.scope_version !== cut.scope_version ||
      a.payload.account_id !== r.intended_approver ||
      action?.action_id !== a.action_id || action.digest !== a.digest ||
      !saved || !matchesPendingApprovalSnapshot(r, saved) ||
      deadline < utcOrderKey(r.created_at) ||
      deadline >= utcOrderKey(p.forward_expires_at) ||
      (cost && utcOrderKey(cost.deadline) !== deadline)
    ) fail()
  }
  if (availability === 'waiting_for_window' && (v.historical || !a || r?.status !== 'pending' || t)) fail()
  // Classroom withdrawals keep content-free original operation and receipt
  // metadata usable while dropping the worksheet, audience and exact approval.
  const classroomWithdrawn = availability === 'permission_refused' &&
    p.operation === 'document.update' && p.target === 'test-aven-classroom-share' &&
    p.target === i.target && i.operation === p.operation && !a && !r && v.approval_history.length === 0
  if ((availability === 'permission_refused' || availability === 'occurrence_policy_refused') &&
      !classroomWithdrawn && (v.historical || !a || !r || t || r.status === 'rejected' || r.status === 'consumed')) fail()
  const withheld = isOutboundHold(availability)

  if (withheld && (v.historical || a || t || p.operation !== 'message.send' ||
      (v.action_history.find(h => h.generation === i.generation)?.action_id ?? null) !==
        (r?.action_id ?? null))) fail()

  const withheldRecord = !a && !!r && p.operation === 'message.send' && (v.historical || !!t) &&
    v.action_history.some(h => h.action_id === r.action_id && (v.historical || h.generation === i.generation))
  if (availability === 'blocked_before_invocation' &&
      (v.historical || !t || t.outcome !== 'failed' || t.usage_state !== 'final' ||
        t.stop_state !== 'stopped' || t.observed_invocations !== 0 || t.committed_effects !== 0)) fail()
  if (
    (!v.historical && (i.operation !== p.operation || i.target !== p.target)) ||
    (p.operation === 'message.send') !== (p.audience !== null)
  )
    fail()
  if (
    a &&
    (a.intent_id !== i.intent_id ||
      a.generation > i.generation ||
      (!v.historical && a.generation !== i.generation) ||
      a.payload.responsibility_id !== v.responsibility_id ||
      a.payload.permission_id !== p.permission_id ||
      a.payload.permission_version > p.version ||
      a.payload.operation !== p.operation ||
      a.payload.target !== p.target ||
      (a.payload.operation === 'message.send' && a.payload.audience !== p.audience))
  )
    fail()
  if (v.historical && ((!a && !withheldRecord && !classroomWithdrawn) || r?.review_context)) fail()
  if (
    v.action_history.some(h => h.intent_id !== i.intent_id || h.generation > i.generation) ||
    new Set(v.action_history.map(h => h.action_id)).size !== v.action_history.length
  )
    fail()
  if (
    v.approval_history.some(
      h => h.action_id !== (a?.action_id ?? r?.action_id) || h.review_context !== null
    ) ||
    new Set(v.approval_history.map(h => h.approval_id)).size !== v.approval_history.length
  )
    fail()
  for (const review of [...v.approval_history, ...(r ? [r] : [])]) {
    if (
      (review.decision === null) !== (review.decided_at === null) ||
      (review.consumed_at !== null && review.decision !== 'approved')
    )
      fail()
  }
  if (t && !classroomWithdrawn && (!r || r.decision !== 'approved' || r.consumed_at === null)) fail()
  if (t && classroomWithdrawn && !v.action_history.some(h => h.action_id === t.action_id)) fail()
  if (
    (r && !withheld && !withheldRecord && (!a || r.action_id !== a.action_id)) ||
    (t && !classroomWithdrawn && (withheldRecord ? r?.action_id !== t.action_id : t.action_id !== a?.action_id)) ||
    v.lookups.some(l => !t || l.attempt_id !== t.attempt_id)
  )
    fail()
  return v
}
export function parseEffectResult(v: unknown): EffectResult {
  return result(v) ? v : fail()
}
export const parentMatches = (a: EffectDetail['parent'], b: EffectDetail['parent']) =>
  a.record_version === b.record_version &&
  a.scope_version === b.scope_version &&
  a.control_version === b.control_version &&
  a.last_seq === b.last_seq
export const commandCut = (p: EffectDetail['parent']) => ({
  expected_record_version: p.record_version,
  expected_scope_version: p.scope_version,
  expected_control_version: p.control_version,
})
export function acceptEffectView<T extends EffectsView | EffectDetail>(
  previous: T | null,
  next: T,
  known: Summary
): { view: T; parentAhead: boolean } | null {
  if (
    next.responsibility_id !== known.responsibility_id ||
    (previous && previous.responsibility_id !== next.responsibility_id)
  )
    return fail()
  if (
    next.parent.last_seq < known.last_seq ||
    next.parent.record_version < known.record_version
  )
    return null
  if (
    previous &&
    (next.parent.last_seq < previous.parent.last_seq ||
      next.parent.record_version < previous.parent.record_version ||
      (parentMatches(next.parent, previous.parent) && next.revision < previous.revision))
  )
    return null
  return { view: next, parentAhead: !parentMatches(next.parent, known) }
}
export function reviewCurrent(
  d: EffectDetail,
  owner: BrowserOwner,
  known: Summary,
  now: number
): boolean {
  const a = d.action,
    r = d.approval,
    p = d.permission
  return (
    !!a &&
    !!r &&
    !d.historical &&
    !d.attempt &&
    d.intent.status === 'prepared' &&
    parentMatches(d.parent, known) &&
    r.record_version === known.record_version &&
    r.scope_version === known.scope_version &&
    r.control_version === known.control_version &&
    r.status === 'pending' &&
    !!r.review_context &&
    r.intended_approver === owner.principal.slice(5) &&
    owner.principal.startsWith('user:') &&
    a.payload.account_id === r.intended_approver &&
    a.payload.workspace_id === owner.workspace &&
    a.payload.scope_version === known.scope_version &&
    a.payload.permission_version === p.version &&
    p.forward_active &&
    now < Date.parse(r.expires_at) &&
    now < Date.parse(p.forward_expires_at) &&
    known.state === 'waiting'
  )
}
export function buildDecision(
  operation: 'approve' | 'reject',
  d: EffectDetail,
  owner: BrowserOwner,
  known: Summary,
  now: number
): Extract<EffectCommand, { operation: 'approve' | 'reject' }> | null {
  if (
    !reviewCurrent(d, owner, known, now) ||
    !d.action ||
    !d.approval?.review_context ||
    (operation === 'approve' && d.work_cost &&
      (d.work_cost.refusal || now >= Date.parse(d.work_cost.deadline)))
  )
    return null
  return {
    operation,
    ...commandCut(d.parent),
    intent_id: d.intent.intent_id,
    action_id: d.action.action_id,
    digest: d.action.digest,
    approval_id: d.approval.approval_id,
    review_revision: d.approval.review_revision,
    review_context: d.approval.review_context,
  }
}
export function permissionDeadlines(evaluationExpiry: string, now = Date.now()) {
  const expires = Math.min(now + 10 * 60 * 1000, Date.parse(evaluationExpiry))
  return expires > now
    ? {
        forward_expires_at: new Date(expires).toISOString(),
        recovery_expires_at: new Date(expires).toISOString(),
      }
    : null
}
