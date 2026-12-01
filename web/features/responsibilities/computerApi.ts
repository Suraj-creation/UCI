import { withSessionStorage } from '@/shared/storage'
import { apiFetch } from '@/shared/api/client'
import { ReadFailure, url } from './api'
import {
  bool,
  digest,
  fail,
  list,
  nullable,
  object,
  one,
  positive,
  text,
  utc,
} from './effectsValidation'
import { parseError, uuid, type BrowserOwner } from './model'

// Native level-8 validators for data returned by the reviewed context.
const statuses = [
  'queued',
  'executing',
  'stopping',
  'owner_control',
  'completed',
  'cancelled',
  'failed',
  'interrupted',
  'cleanup_required',
] as const
const stages = ['blank', 'opened', 'filled', 'generated'] as const
const actions = ['open', 'fill', 'generate'] as const
const windows = ['morning', 'afternoon'] as const

type RunStatus = (typeof statuses)[number]
type Stage = (typeof stages)[number]
type FixtureAction = (typeof actions)[number]
export type ReadingWindow = (typeof windows)[number]
type RunEvent = {
  sequence: number
  status: RunStatus
  stage: Stage
  action: FixtureAction | null
  at: string
}
type Artifact = { name: 'reading-report.txt'; sha256: string; bytes: number }
type Report = { run_id: string; readable: boolean; artifact: Artifact }
type Runtime = {
  runtime_id: 'windows_appcontainer_worksheet'
  browser_version: string
  windows_build: number
  image_sha256: string
  policy_version: 'closed_worksheet_v1'
  network_policy: 'sealed_fixture'
  qualified_capabilities: string[]
  qualification: string
  available: boolean
}
export type ComputerRun = {
  run_id: string
  revision: number
  status: RunStatus
  mode: 'agent' | 'owner'
  stage: Stage
  in_flight: FixtureAction | null
  draft: string | null
  window: ReadingWindow | null
  reason: string | null
  created_at: string
  updated_at: string
  expires_at: string
  artifact: Artifact | null
  events: RunEvent[]
}
export type ComputerView = {
  responsibility_id: string
  scope_version: number
  control_version: number
  read_only: boolean
  can_start: boolean
  run: ComputerRun | null
  previous_reports: Report[]
  runtime: Runtime
  missing_capabilities: string[]
  start_blocked: string | null
  session_control: { role: 'watch' | 'controller' | 'sign_in'; interval_id: string | null } | null
}

export type ComputerAction =
  | { operation: 'start'; expected_runtime: string }
  | { operation: 'takeover'; run_id: string; expected_revision?: number }
  | { operation: 'cancel' | 'withdraw'; run_id: string }
  | {
      operation: 'fill'
      run_id: string
      expected_revision: number
      draft: string
      window: ReadingWindow
    }
  | { operation: 'generate' | 'handback'; run_id: string; expected_revision: number }
export type ComputerEnvelope = {
  command_id: string
  command: ComputerAction & { expected_scope_version: number; expected_control_version: number }
}
export type ComputerRecovery = {
  command_id: string
  operation: ComputerAction['operation']
  run_id: string | null
}
type Receipt = Omit<ComputerRecovery, 'run_id'> & {
  run_id: string
  duplicate: boolean
  committed_at: string
}

const status = one(...statuses)
const stage = one(...stages)
const action = one(...actions)
const readingWindow = one(...windows)
const operation = one('start', 'takeover', 'cancel', 'withdraw', 'fill', 'generate', 'handback')
const worksheetCapabilities = [
  'browser_semantic', 'scoped_files', 'owner_takeover', 'stop_witness', 'same_host_recovery',
  'artifact_export',
] as const
const capability = one(
  ...worksheetCapabilities, 'browser_visual', 'desktop_observation', 'desktop_input', 'terminal',
  'live_read_only_web', 'persistent_profile', 'profile_handoff', 'agent_resume',
  'hostile_workload_isolation', 'workspace_disk_quota'
)
const runtime = object<Runtime>({
  runtime_id: one('windows_appcontainer_worksheet'),
  browser_version: text(1, 32),
  windows_build: positive,
  image_sha256: digest,
  policy_version: one('closed_worksheet_v1'),
  network_policy: one('sealed_fixture'),
  qualified_capabilities: value => Array.isArray(value) && value.length === worksheetCapabilities.length &&
    worksheetCapabilities.every(required => value.includes(required)),
  qualification: digest,
  available: bool,
})
const event = object<RunEvent>({
  sequence: positive,
  status,
  stage,
  action: nullable(action),
  at: utc,
})
const artifact = object<Artifact>({
  name: one('reading-report.txt'),
  sha256: digest,
  bytes: positive,
})
const run = object<ComputerRun>({
  run_id: uuid,
  revision: positive,
  status,
  mode: one('agent', 'owner'),
  stage,
  in_flight: nullable(action),
  draft: nullable(value => typeof value === 'string' && validComputerDraft(value)),
  window: nullable(readingWindow),
  reason: nullable(text()),
  created_at: utc,
  updated_at: utc,
  expires_at: utc,
  artifact: nullable(artifact),
  events: list(event, 256),
})
const view = object<ComputerView>({
  responsibility_id: uuid,
  scope_version: positive,
  control_version: positive,
  read_only: bool,
  can_start: bool,
  run: nullable(run),
  previous_reports: list(object<Report>({ run_id: uuid, readable: bool, artifact }), 3),
  runtime,
  missing_capabilities: list(capability, 16),
  start_blocked: nullable(text(1, 80)),
  session_control: nullable(object<{ role: string; interval_id: string | null }>({
    role: one('watch', 'controller', 'sign_in'), interval_id: nullable(uuid),
  })),
})
const receipt = object<Receipt>({
  command_id: uuid,
  operation,
  run_id: uuid,
  duplicate: bool,
  committed_at: utc,
})
const recovery = object<ComputerRecovery>({ command_id: uuid, operation, run_id: nullable(uuid) })

export function validComputerDraft(draft: string) {
  return /^[A-Za-z0-9 .-]{1,80}$/.test(draft) && draft === draft.trim()
}

export function computerRecoveryKey(owner: BrowserOwner, epoch: string | null, id: string) {
  return (
    'deeptutor.responsibilities.v1.' +
    [owner.principal, owner.workspace, 'computer', epoch, id]
      .map(part => encodeURIComponent(part ?? ''))
      .join('/')
  )
}

export function readComputerRecovery(key: string): ComputerRecovery | null {
  const raw = withSessionStorage(storage => storage.getItem(key))
  if (raw === null) return null
  const value: unknown = JSON.parse(raw)
  if (!recovery(value) || (value.operation === 'start') !== (value.run_id === null)) return fail()
  return value
}

export function rememberComputerCommand(key: string, envelope: ComputerEnvelope) {
  if (readComputerRecovery(key)) return fail()
  const { command_id, command } = envelope
  const original: ComputerRecovery = {
    command_id,
    operation: command.operation,
    run_id: 'run_id' in command ? command.run_id : null,
  }
  withSessionStorage(storage => storage.setItem(key, JSON.stringify(original)))
  return original
}

export function forgetComputerCommand(key: string, original: ComputerRecovery) {
  if (readComputerRecovery(key)?.command_id === original.command_id)
    withSessionStorage(storage => storage.removeItem(key))
}

function request(
  owner: BrowserOwner,
  id: string,
  path: string,
  signal: AbortSignal,
  body?: ComputerEnvelope | { run_id: string; interval_id: string }
) {
  if (!owner.reviewedContext) throw new ReadFailure(403, 'scope_denied')
  return apiFetch(url(owner, '/responsibilities/' + encodeURIComponent(id) + '/computer' + path), {
    method: body ? 'POST' : 'GET',
    credentials: 'include',
    cache: 'no-store',
    mode: 'same-origin',
    redirect: 'error',
    skipAuthRedirect: true,
    signal: AbortSignal.any([signal, AbortSignal.timeout(10_000)]),
    headers: {
      'X-Responsibility-Context': owner.reviewedContext,
      ...(body ? { 'Content-Type': 'application/json' } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  })
}

export const computerAccessDenied = (error: unknown) =>
  error instanceof ReadFailure && (error.status === 401 || error.status === 403)

export async function keepComputerControl(
  owner: BrowserOwner, id: string, runId: string, intervalId: string, signal: AbortSignal
) {
  const reply = await request(owner, id, '/control-heartbeat', signal, {
    run_id: runId, interval_id: intervalId,
  })
  if (!reply.ok) throw new ReadFailure(reply.status, 'control_contact_lost')
}

export async function readComputer(owner: BrowserOwner, id: string, signal: AbortSignal) {
  const reply = await request(owner, id, '/runtime', signal)
  if (!reply.ok) throw new ReadFailure(reply.status, 'computer_read_failed')
  const value: unknown = await reply.json()
  if (!view(value) || value.responsibility_id !== id) return fail()
  if (value.run?.status === 'owner_control' && value.run.mode !== 'owner') return fail()
  if (value.can_start && (value.read_only || !value.runtime.available || value.start_blocked !== null || value.missing_capabilities.length)) return fail()
  return value
}

export async function computerDisposition(
  owner: BrowserOwner,
  id: string,
  original: ComputerRecovery,
  signal: AbortSignal,
  envelope?: ComputerEnvelope
): Promise<'confirmed' | 'refused' | 'unresolved' | 'denied'> {
  try {
    const reply = await request(
      owner,
      id,
      '/commands' + (envelope ? '' : '/' + encodeURIComponent(original.command_id)),
      signal,
      envelope
    )
    if (reply.status === 401 || reply.status === 403) return 'denied'
    const value: unknown = await reply.json()
    if (reply.ok) {
      if (
        receipt(value) &&
        value.command_id === original.command_id &&
        value.operation === original.operation &&
        value.run_id === (original.run_id ?? original.command_id)
      )
        return 'confirmed'
    } else if (envelope) {
      const error = parseError(value)
      if (
        error.outcome === 'not_applied' &&
        error.code !== 'original_unresolved' &&
        (error.command_id === original.command_id ||
          (reply.status === 422 && error.command_id === null))
      )
        return 'refused'
    }
  } catch (error) {
    if (computerAccessDenied(error)) return 'denied'
  }
  return 'unresolved'
}

export async function readComputerArtifact(
  owner: BrowserOwner,
  id: string,
  runId: string,
  artifact: Artifact,
  signal: AbortSignal
) {
  const reply = await request(owner, id, '/runs/' + encodeURIComponent(runId) + '/artifact', signal)
  if (!reply.ok) throw new ReadFailure(reply.status, 'computer_download_failed')
  if (
    reply.headers.get('ETag') !== '"' + artifact.sha256 + '"' ||
    artifact.bytes > 160 ||
    reply.headers.get('Content-Length') !== String(artifact.bytes) ||
    !/^attachment(?:;|$)/i.test(reply.headers.get('Content-Disposition') ?? '')
  )
    return fail()
  const blob = await reply.blob()
  const subtle = globalThis.crypto?.subtle
  if (blob.size !== artifact.bytes || !subtle) return fail()
  const checksum = await subtle.digest('SHA-256', await blob.arrayBuffer())
  const sha256 = Array.from(new Uint8Array(checksum), byte =>
    byte.toString(16).padStart(2, '0')
  ).join('')
  if (sha256 !== artifact.sha256) return fail()
  return blob
}
