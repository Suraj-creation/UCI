import { withSessionStorage } from '@/shared/storage'
import { apiFetch } from '@/shared/api/client'
import { ReadFailure, url } from './api'
import {
  bool,
  digest,
  fail,
  list,
  nonnegative,
  nullable,
  object,
  one,
  positive,
  target,
  text,
  utc,
  type Check,
} from './effectsValidation'
import { parseError, uuid, type BrowserOwner } from './model'
import { readU2Artifact, type U2Artifact } from './u2Api'

export const triggers = ['schedule', 'event', 'context'] as const
const grantKinds = ['named', 'reusable'] as const
const operations = [
  'configure',
  'pause',
  'resume',
  'revoke',
  'signal',
  'acknowledge',
  'prepare_fake',
] as const
const workStates = ['queued', 'running', 'blocked', 'complete', 'cancelled', 'paused'] as const
const policyStates = [
  'active',
  'paused',
  'revoked',
  'superseded',
  'expired',
  'attention_required',
] as const
const noticeStates = ['deferred', 'available', 'acknowledged', 'suppressed'] as const

type Trigger = (typeof triggers)[number]
export type Schedule = {
  zone: string
  minute_of_day: number
  grace_minutes: number
  triggers: Trigger[]
  quiet_start_minute: number | null
  quiet_end_minute: number | null
  max_notices_per_day: number
}
type GrantKind = (typeof grantKinds)[number]
type Policy = {
  policy_id: string
  revision: number
  state: (typeof policyStates)[number]
  grant_id: string
  grant_kind: GrantKind
  admissions_used: number
  max_occurrences: number
  expires_at: string
  schedule: Schedule
}
type Fake = {
  intent_id: string
  status: string
  operation_id: string | null
  effect_certainty: string | null
}
type Notice = {
  notice_id: string
  state: (typeof noticeStates)[number]
  reason: string | null
  digest: string
  available_at: string | null
  acknowledged_at: string | null
  fake: Fake | null
}
export type Occurrence = {
  occurrence_id: string
  policy_revision: number
  scope_version: number
  slot_at: string
  trigger: Trigger
  disposition: 'admitted' | 'suppressed'
  reason: string | null
  run_id: string | null
  work_state: (typeof workStates)[number] | null
  notice: Notice | null
}
type FakeTarget = { target: string; audience: string }
export type OccurrencesView = {
  responsibility_id: string
  scope_version: number
  control_version: number
  read_only: boolean
  observed_at: string
  due_slot: string | null
  policy: Policy | null
  occurrences: Occurrence[]
  fake_targets: FakeTarget[]
}
export type OccurrenceBinding = {
  expected_scope_version: number
  expected_control_version: number
  expected_policy_revision: number
}
export type Configure = {
  operation: 'configure'
  grant_kind: GrantKind
  reuse_grant_id: string | null
  max_occurrences: number
  expires_at: string
  schedule: Schedule
}
export type OccurrenceAction =
  | Configure
  | { operation: 'pause' | 'resume' | 'revoke' }
  | {
      operation: 'signal'
      trigger: Exclude<Trigger, 'schedule'>
      event_id: string
      slot_at: string
    }
  | { operation: 'acknowledge'; notice_id: string }
  | ({ operation: 'prepare_fake'; notice_id: string } & FakeTarget)
export type OriginalOccurrenceCommand = {
  command_id: string
  command: OccurrenceBinding & OccurrenceAction
}
type Receipt = {
  command_id: string
  operation: OccurrenceAction['operation']
  duplicate: boolean
  policy_id: string | null
  occurrence_id: string | null
  notice_id: string | null
  intent_id: string | null
}

const interval =
  (min: number, max: number): Check =>
  value =>
    typeof value === 'number' && Number.isSafeInteger(value) && value >= min && value <= max
const minute = interval(0, 1439)
const batch = interval(1, 3)
const zone: Check = value => {
  if (
    typeof value !== 'string' ||
    !/^[a-z][a-z0-9_+/-]{0,127}$/i.test(value) ||
    /^(?:localtime$|posixrules$|posix\/|right\/)/i.test(value)
  )
    return false
  try {
    new Intl.DateTimeFormat('en', { timeZone: value })
    return true
  } catch {
    return false
  }
}
const unique = <T>(items: T[]) => new Set(items).size === items.length
const scheduleShape = object<Schedule>({
  zone,
  minute_of_day: minute,
  grace_minutes: interval(1, 120),
  triggers: list(one(...triggers), triggers.length),
  quiet_start_minute: nullable(minute),
  quiet_end_minute: nullable(minute),
  max_notices_per_day: batch,
})
const schedule = (value: unknown) => {
  if (!scheduleShape(value) || !value.triggers.length || !unique(value.triggers)) return false
  const { quiet_start_minute: start, quiet_end_minute: end } = value
  return start === null ? end === null : end !== null && start !== end
}
const policy = object<Policy>({
  policy_id: uuid,
  revision: positive,
  state: one(...policyStates),
  grant_id: uuid,
  grant_kind: one(...grantKinds),
  admissions_used: nonnegative,
  max_occurrences: batch,
  expires_at: utc,
  schedule,
})
const notice = object<Notice>({
  notice_id: uuid,
  state: one(...noticeStates),
  reason: nullable(text()),
  digest,
  available_at: nullable(utc),
  acknowledged_at: nullable(utc),
  fake: nullable(
    object<Fake>({
      intent_id: uuid,
      status: text(),
      operation_id: nullable(uuid),
      effect_certainty: nullable(text()),
    })
  ),
})
const occurrence = object<Occurrence>({
  occurrence_id: uuid,
  policy_revision: positive,
  scope_version: positive,
  slot_at: utc,
  trigger: one(...triggers),
  disposition: one('admitted', 'suppressed'),
  reason: nullable(text()),
  run_id: nullable(uuid),
  work_state: nullable(one(...workStates)),
  notice: nullable(notice),
})
const isView = object<OccurrencesView>({
  responsibility_id: uuid,
  scope_version: positive,
  control_version: positive,
  read_only: bool,
  observed_at: utc,
  due_slot: nullable(utc),
  policy: nullable(policy),
  occurrences: list(occurrence),
  fake_targets: list(object<FakeTarget>({ target, audience: target })),
})
const isReceipt = object<Receipt>({
  command_id: uuid,
  operation: one(...operations),
  duplicate: bool,
  policy_id: nullable(uuid),
  occurrence_id: nullable(uuid),
  notice_id: nullable(uuid),
  intent_id: nullable(uuid),
})
const binding = {
  expected_scope_version: positive,
  expected_control_version: positive,
  expected_policy_revision: nonnegative,
}
const configureShape = object<OccurrenceBinding & Configure>({
  ...binding,
  operation: one('configure'),
  grant_kind: one(...grantKinds),
  reuse_grant_id: nullable(uuid),
  max_occurrences: batch,
  expires_at: utc,
  schedule,
})
export function validConfiguration(command: unknown): command is OccurrenceBinding & Configure {
  return (
    configureShape(command) &&
    (command.grant_kind === 'reusable' || command.reuse_grant_id === null)
  )
}
const command = (value: unknown) =>
  validConfiguration(value) ||
  object<
    OccurrenceBinding & Extract<OccurrenceAction, { operation: 'pause' | 'resume' | 'revoke' }>
  >({
    ...binding,
    operation: one('pause', 'resume', 'revoke'),
  })(value) ||
  object<OccurrenceBinding & Extract<OccurrenceAction, { operation: 'signal' }>>({
    ...binding,
    operation: one('signal'),
    trigger: one('event', 'context'),
    event_id: uuid,
    slot_at: utc,
  })(value) ||
  object<OccurrenceBinding & Extract<OccurrenceAction, { operation: 'acknowledge' }>>({
    ...binding,
    operation: one('acknowledge'),
    notice_id: uuid,
  })(value) ||
  object<OccurrenceBinding & Extract<OccurrenceAction, { operation: 'prepare_fake' }>>({
    ...binding,
    operation: one('prepare_fake'),
    notice_id: uuid,
    target,
    audience: target,
  })(value)
const isOriginal = object<OriginalOccurrenceCommand>({ command_id: uuid, command })

export const occurrenceBinding = (view: OccurrencesView): OccurrenceBinding => ({
  expected_scope_version: view.scope_version,
  expected_control_version: view.control_version,
  expected_policy_revision: view.policy?.revision ?? 0,
})
export function matchesOccurrenceBinding(command: OccurrenceBinding, view: OccurrencesView) {
  return (
    command.expected_scope_version === view.scope_version &&
    command.expected_control_version === view.control_version &&
    command.expected_policy_revision === (view.policy?.revision ?? 0)
  )
}

const parentPath = (id: string) => '/responsibilities/' + encodeURIComponent(id)
function request(
  owner: BrowserOwner,
  path: string,
  signal: AbortSignal,
  body?: OriginalOccurrenceCommand
) {
  if (!owner.reviewedContext) throw new ReadFailure(403, 'scope_denied')
  return apiFetch(url(owner, path), {
    method: body ? 'POST' : 'GET',
    credentials: 'include',
    cache: 'no-store',
    mode: 'same-origin',
    redirect: 'error',
    skipAuthRedirect: true,
    signal,
    headers: {
      'X-Responsibility-Context': owner.reviewedContext,
      ...(body ? { 'Content-Type': 'application/json' } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  })
}
export function occurrenceAccessDenied(error: unknown) {
  return error instanceof ReadFailure && (error.status === 401 || error.status === 403)
}
export async function readOccurrences(owner: BrowserOwner, id: string, signal: AbortSignal) {
  const response = await request(owner, parentPath(id) + '/occurrences', signal)
  if (response.status === 404) return null
  if (!response.ok) throw new ReadFailure(response.status, 'occurrences_read_failed')
  const value: unknown = await response.json()
  if (
    !isView(value) ||
    value.responsibility_id !== id ||
    !unique(value.occurrences.map(row => row.occurrence_id)) ||
    !unique(value.occurrences.flatMap(row => (row.notice ? [row.notice.notice_id] : []))) ||
    !unique(value.fake_targets.map(row => JSON.stringify([row.target, row.audience])))
  )
    return fail()
  return value
}
export async function occurrenceDisposition(
  owner: BrowserOwner,
  id: string,
  original: OriginalOccurrenceCommand,
  signal: AbortSignal,
  post: boolean
): Promise<'confirmed' | 'refused' | 'unresolved' | 'denied'> {
  try {
    if (!isOriginal(original)) return fail()
    const path =
      parentPath(id) +
      '/occurrences/commands' +
      (post ? '' : '/' + encodeURIComponent(original.command_id))
    const response = await request(owner, path, signal, post ? original : undefined)
    if (response.status === 401 || response.status === 403) return 'denied'
    const value: unknown = await response.json()
    if (response.ok) {
      const { command } = original
      if (
        isReceipt(value) &&
        value.command_id === original.command_id &&
        value.operation === command.operation &&
        (!('notice_id' in command) || value.notice_id === command.notice_id)
      )
        return 'confirmed'
    } else if (post && response.status >= 400 && response.status < 500) {
      const error = parseError(value)
      if (
        error.command_id === original.command_id &&
        error.outcome === 'not_applied' &&
        error.code !== 'original_unresolved'
      )
        return 'refused'
    }
  } catch (error) {
    if (occurrenceAccessDenied(error)) return 'denied'
  }
  return 'unresolved'
}

export function occurrenceStorage(owner: BrowserOwner, epoch: string | null, id: string) {
  if (!owner.reviewedContext || !uuid(epoch) || !uuid(id)) return fail()
  const key =
    'deeptutor.responsibilities.v1.' +
    encodeURIComponent(owner.principal) +
    '/' +
    encodeURIComponent(owner.workspace) +
    '/occurrences/' +
    epoch +
    '/' +
    encodeURIComponent(owner.reviewedContext) +
    '/' +
    id
  function read() {
    const raw = withSessionStorage(storage => storage.getItem(key))
    if (raw === null) return null
    const value: unknown = JSON.parse(raw)
    if (!isOriginal(value)) return fail()
    return value
  }
  return {
    read,
    remember(original: OriginalOccurrenceCommand) {
      if (!isOriginal(original) || read()) return fail()
      withSessionStorage(storage => storage.setItem(key, JSON.stringify(original)))
    },
    forget(id: string) {
      if (read()?.command_id === id) withSessionStorage(storage => storage.removeItem(key))
    },
  }
}

const isArtifact = object<U2Artifact>({
  name: one('decision_report.md', 'comparison.csv', 'sources.jsonl', 'verification.md'),
  sha256: digest,
  bytes: nonnegative,
})

export async function readOccurrenceReport(
  owner: BrowserOwner,
  id: string,
  occurrence: Occurrence,
  signal: AbortSignal
) {
  const run = occurrence.run_id
  if (!run || occurrence.work_state !== 'complete') return fail()
  const response = await request(owner, parentPath(id) + '/u2/' + encodeURIComponent(run), signal)
  if (!response.ok) throw new ReadFailure(response.status, 'u2_history_failed')
  const history: unknown = await response.json()
  if (
    !history ||
    typeof history !== 'object' ||
    !('responsibility_id' in history) ||
    history.responsibility_id !== id ||
    !('run_id' in history) ||
    history.run_id !== run ||
    !('scope_version' in history) ||
    history.scope_version !== occurrence.scope_version ||
    !('status' in history) ||
    history.status !== 'complete' ||
    !('artifacts' in history) ||
    !Array.isArray(history.artifacts) ||
    history.artifacts.length > 4 ||
    !history.artifacts.every(isArtifact) ||
    !unique(history.artifacts.map(artifact => artifact.name))
  )
    return fail()
  const report = history.artifacts.find(artifact => artifact.name === 'decision_report.md')
  if (!report || (occurrence.notice && report.sha256 !== occurrence.notice.digest)) return fail()
  return readU2Artifact(owner, id, run, report, signal)
}
