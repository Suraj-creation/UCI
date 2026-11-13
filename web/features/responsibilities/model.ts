import type {
  SchemaAcceptedScope,
  SchemaAccessLost,
  SchemaAvailability,
  SchemaChangeEnvelope,
  SchemaCommandResult,
  SchemaCurrentVersions,
  SchemaHistoryEntry,
  SchemaResponsibilityDetail,
  SchemaResponsibilityErrorDetail,
  SchemaResponsibilitySummary,
  SchemaResponsibilityTransportError,
  SchemaScopeInput,
  SchemaSnapshot,
} from '@/contracts/generated/api'

export type BrowserOwner = {
  principal: string
  workspace: string
  readonly reviewedContext?: string
}
export type Summary = SchemaResponsibilitySummary
export type Control = Summary['allowed_commands'][number]
type Check = (value: unknown) => boolean
const fail = (): never => {
  throw new TypeError('invalid_responsibility_protocol')
}
function object<T>(fields: { [K in keyof Required<T>]: Check }) {
  const checks = Object.entries<Check>(fields)
  return (v: unknown): v is T => {
    if (typeof v !== 'object' || !v || Array.isArray(v)) return false
    return (
      Object.keys(v).length === checks.length &&
      checks.every(([k, check]) => Object.hasOwn(v, k) && check(Reflect.get(v, k)))
    )
  }
}
function parse<T>(guard: (v: unknown) => v is T, v: unknown): T {
  return guard(v) ? v : fail()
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
const nonnegative = (v: unknown): v is number =>
  typeof v === 'number' && Number.isSafeInteger(v) && v >= 0
const positive = (v: unknown) => nonnegative(v) && v > 0
export const uuid = (v: unknown): v is string =>
  typeof v === 'string' &&
  /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(v)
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
const native =
  (min: number): Check =>
  v =>
    typeof v === 'string' &&
    text(min, 255)(v) &&
    v !== '.' &&
    v !== '..' &&
    !/[\\/]/.test(v) &&
    [...v].every(c => c.charCodeAt(0) >= 32)
const title = text(1, 160)
const reason = text(1, 256)
const protocol = one('1.0')
const cursorText: Check = v => typeof v === 'string' && /^[A-Za-z0-9_-]{1,1024}$/.test(v)
const control = one('pause', 'resume', 'cancel', 'revise')
const state = one(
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
)
const versionFields = {
  record_version: positive,
  scope_version: positive,
  control_version: positive,
}
const scopeFields = {
  title,
  outcome: text(1, 4000),
  completion_criteria: list(text(1, 1000), 1, 20),
  execution_policy: one('tracking_only'),
}
const scopeInput = object<SchemaScopeInput>(scopeFields)
const scope = object<SchemaAcceptedScope>({
  ...scopeFields,
  scope_version: positive,
  instance_id: uuid,
  evaluation_profile_id: one('evaluation-v1'),
  evaluation_profile_fingerprint: v => typeof v === 'string' && /^[a-f0-9]{64}$/.test(v),
  evaluation_expires_at: utc,
})
const summary = object<Summary>({
  ...versionFields,
  responsibility_id: uuid,
  title,
  // This tracking-only profile can expose three current states. History retains
  // the full v1 state vocabulary, including the intermediate accepted edge.
  state: one('waiting', 'paused', 'cancelled'),
  blocker: nullable(reason),
  last_seq: nonnegative,
  created_at: utc,
  updated_at: utc,
  allowed_commands: list(control, 0, 4),
})
const history = object<SchemaHistoryEntry>({
  ...versionFields,
  transition_seq: positive,
  from_state: state,
  to_state: state,
  actor_id: native(1),
  command_id: uuid,
  reason,
  committed_at: utc,
})
const availability = object<SchemaAvailability>({
  protocol_version: protocol,
  available: one(true, false),
  enabled: one(true, false),
  read_only: one(true, false),
  reason: nullable(reason),
  principal_id: nullable(native(1)),
  workspace_id: nullable(native(0)),
  instance_id: nullable(uuid),
  store_epoch: nullable(uuid),
  evaluation_expires_at: nullable(utc),
  inspection_until: nullable(utc),
  tracking_supported: one(true, false),
  execution_supported: one(false),
  mode: one(null, 'off', 'inspection', 'evaluation'),
})
const snapshot = object<SchemaSnapshot>({
  protocol_version: protocol,
  instance_id: uuid,
  store_epoch: uuid,
  cursor: cursorText,
  last_seq: nonnegative,
  records: list(summary, 0, 100),
})
const detail = object<SchemaResponsibilityDetail>({
  protocol_version: protocol,
  record: summary,
  scope,
  history: list(history, 0, 100),
  history_next_before: nullable(positive),
})
const result = object<SchemaCommandResult>({
  protocol_version: protocol,
  command_id: uuid,
  operation: one('admit', 'pause', 'resume', 'cancel', 'revise'),
  outcome: one('applied', 'rejected'),
  reason,
  record: nullable(summary),
  scope_version: nullable(positive),
  transition_ids: list(positive),
  cursor: nullable(cursorText),
  last_seq: nullable(nonnegative),
})
const change = object<SchemaChangeEnvelope>({
  protocol_version: protocol,
  event: one('responsibility_changed'),
  cursor: cursorText,
  seq: positive,
  command_id: uuid,
  record: summary,
})
const accessLost = object<SchemaAccessLost>({
  protocol_version: protocol,
  event: one('access_lost'),
})
const error = object<SchemaResponsibilityTransportError>({
  protocol_version: protocol,
  error: object<SchemaResponsibilityErrorDetail>({
    code: text(1, 256),
    message: text(0, 4096),
    outcome: one('unknown', 'not_applied'),
    command_id: nullable(uuid),
    current_versions: nullable(object<SchemaCurrentVersions>(versionFields)),
  }),
})

// Unicode White_Space plus Python str.strip's information separators.
export const trimScopeText = (s: string) =>
  s.replace(/^[\p{White_Space}\u001c-\u001f]+|[\p{White_Space}\u001c-\u001f]+$/gu, '')
// Pydantic's constrained strings strip Unicode White_Space, and preserve U+001C–001F.
export const trimCriterionText = (s: string) =>
  s.replace(/^\p{White_Space}+|\p{White_Space}+$/gu, '')
export function buildScope(
  title: string,
  outcome: string,
  criteria: readonly string[]
): SchemaScopeInput | null {
  const value = {
    title: trimScopeText(title),
    outcome: trimScopeText(outcome),
    completion_criteria: criteria.map(trimCriterionText),
    execution_policy: 'tracking_only',
  }
  return scopeInput(value) ? value : null
}
export const parseAvailability = (v: unknown) => parse(availability, v)
export function availableFor(a: SchemaAvailability, owner: BrowserOwner) {
  return (
    a.enabled &&
    a.available &&
    a.tracking_supported &&
    (a.mode === 'evaluation' || (a.mode === 'inspection' && a.read_only)) &&
    !!a.principal_id &&
    owner.principal === 'user:' + a.principal_id &&
    a.workspace_id === owner.workspace &&
    !!a.instance_id &&
    !!a.store_epoch &&
    !!a.evaluation_expires_at &&
    !!a.inspection_until
  )
}
export function reviewedContext(a: SchemaAvailability, owner: BrowserOwner) {
  if (!availableFor(a, owner)) return fail()
  const bytes = new TextEncoder().encode(
    JSON.stringify([1, a.principal_id, a.workspace_id, a.instance_id, a.store_epoch])
  )
  const value = btoa(String.fromCharCode(...bytes))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replace(/=+$/, '')
  if (value.length > 2048) return fail()
  return value
}
export function parseError(v: unknown) {
  if (!v || typeof v !== 'object' || !('error' in v) || !v.error || typeof v.error !== 'object')
    return fail()
  // The HTTP error adapter omits optional null fields.
  return parse(error, { ...v, error: { command_id: null, current_versions: null, ...v.error } })
    .error
}
export const parseAccessLost = (v: unknown) => parse(accessLost, v)
export function parseSnapshot(v: unknown) {
  const cut = parse(snapshot, v)
  if (
    new Set(cut.records.map(r => r.responsibility_id)).size !== cut.records.length ||
    cut.records.some(r => r.last_seq > cut.last_seq)
  )
    fail()
  return cut
}
export function parseDetail(v: unknown) {
  const d = parse(detail, v)
  if (
    d.scope.scope_version !== d.record.scope_version ||
    d.scope.title !== d.record.title ||
    d.history.some(
      h =>
        h.scope_version > d.record.scope_version ||
        h.record_version > d.record.record_version ||
        h.control_version > d.record.control_version
    )
  )
    fail()
  return d
}
export function parseResult(v: unknown) {
  const r = parse(result, v)
  if (
    (r.outcome === 'applied' && !r.record) ||
    (r.record &&
      (r.record.scope_version !== r.scope_version ||
        (r.last_seq !== null && r.record.last_seq > r.last_seq))) ||
    (r.cursor === null) !== (r.last_seq === null)
  )
    fail()
  return r
}
export const parseChange = (v: unknown) => parse(change, v)
export function guardCursor(value: string, owner: BrowserOwner, epoch: string, seq: number) {
  if (!cursorText(value) || !owner.principal.startsWith('user:')) fail()
  const raw = atob(value.replaceAll('-', '+').replaceAll('_', '/'))
  if (btoa(raw).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '') !== value) fail()
  const decoded = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(
    Uint8Array.from(raw, c => c.charCodeAt(0))
  )
  // Compare canonical JSON only inside the wire guard. Feed URLs echo the original cursor.
  if (
    decoded !==
    JSON.stringify({
      account_id: owner.principal.slice(5),
      seq,
      store_epoch: epoch,
      v: 1,
      workspace_id: owner.workspace,
    })
  )
    fail()
}
function dominates(next: Summary, old: Summary) {
  return (
    next.responsibility_id === old.responsibility_id &&
    next.record_version >= old.record_version &&
    next.scope_version >= old.scope_version &&
    next.control_version >= old.control_version &&
    next.last_seq >= old.last_seq
  )
}
export function detailMatches(d: SchemaResponsibilityDetail, known: Summary) {
  return dominates(d.record, known) && d.scope.scope_version === d.record.scope_version
}
export function acceptSnapshot(old: SchemaSnapshot | null, next: SchemaSnapshot): SchemaSnapshot {
  if (!old) return next
  if (old.store_epoch !== next.store_epoch || old.instance_id !== next.instance_id) fail()
  if (next.last_seq < old.last_seq) return old
  for (const record of old.records) {
    const replacement = next.records.find(r => r.responsibility_id === record.responsibility_id)
    if (!replacement || !dominates(replacement, record)) fail()
  }
  return next
}
export function applyChange(
  cut: SchemaSnapshot,
  event: SchemaChangeEnvelope,
  owner: BrowserOwner
): SchemaSnapshot {
  guardCursor(event.cursor, owner, cut.store_epoch, event.seq)
  if (event.record.last_seq !== event.seq) fail()
  if (event.seq <= cut.last_seq) return cut
  if (event.seq !== cut.last_seq + 1) fail()
  const old = cut.records.find(r => r.responsibility_id === event.record.responsibility_id)
  if ((old && !dominates(event.record, old)) || (!old && cut.records.length >= 100)) fail()
  return {
    ...cut,
    last_seq: event.seq,
    cursor: event.cursor,
    records: [event.record, ...cut.records.filter(r => r !== old)],
  }
}
