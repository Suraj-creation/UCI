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
  text,
  utc,
} from './effectsValidation'
import { parseError, uuid, type BrowserOwner } from './model'
import type { U2Original } from './pending'

const statuses = ['not_started', 'queued', 'running', 'paused', 'blocked', 'complete', 'cancelled'] as const
const stages = ['learning', 'access', 'synthesis', 'challenge'] as const
const attemptStatuses = ['running', 'done', 'interrupted', 'blocked'] as const
const artifactNames = ['decision_report.md', 'comparison.csv', 'sources.jsonl', 'verification.md'] as const

type Assumptions = {
  background: string
  goal: string
  language: string
  accessibility: string
  time_minutes: number
}
type Attempt = {
  stage: (typeof stages)[number]
  attempt_no: number
  status: (typeof attemptStatuses)[number]
  started_at: string
  finished_at: string | null
  reason: string | null
  checkpoint_sha256: string | null
  worker_id: string
  worker_instance_id: string
}
export type U2Artifact = {
  name: (typeof artifactNames)[number]
  sha256: string
  bytes: number
}
type Verification = {
  mechanical: 'passed'
  substantive: 'fixture_supported' | 'inconclusive'
  human_acceptance: 'not_recorded'
  delivery: 'owner_download_available' | 'owner_download_partial' | 'owner_download_withdrawn'
}
export type U2View = {
  responsibility_id: string
  scope_version: number
  control_version: number
  read_only: boolean
  execution_authority: 'frozen' | 'expired' | null
  retained_execution_slots: number
  status: (typeof statuses)[number]
  reason: string | null
  run_id: string | null
  started_at: string | null
  deadline_at: string | null
  assumptions: Assumptions
  attempts: Attempt[]
  artifacts: U2Artifact[]
  verification: Verification | null
}
type Receipt = Pick<U2Original, 'command_id' | 'scope_version'> & {
  responsibility_id: string
  run_id: string
}

const runId = (value: unknown) =>
  typeof value === 'string' && text(1)(value) && !/^[.]{1,2}$|[/\\]/.test(value)
const isView = object<U2View>({
  responsibility_id: uuid,
  scope_version: positive,
  control_version: positive,
  read_only: bool,
  execution_authority: nullable(one('frozen', 'expired')),
  retained_execution_slots: nonnegative,
  status: one(...statuses),
  reason: nullable(text()),
  run_id: nullable(runId),
  started_at: nullable(utc),
  deadline_at: nullable(utc),
  assumptions: object<Assumptions>({
    background: text(),
    goal: text(),
    language: text(),
    accessibility: text(),
    time_minutes: nonnegative,
  }),
  attempts: list(
    object<Attempt>({
      stage: one(...stages),
      attempt_no: positive,
      status: one(...attemptStatuses),
      started_at: utc,
      finished_at: nullable(utc),
      reason: nullable(text()),
      checkpoint_sha256: nullable(digest),
      worker_id: one('w_u2-learning', 'w_u2-access', 'w_u2-synthesis', 'w_u2-challenge'),
      worker_instance_id: uuid,
    })
  ),
  artifacts: list(
    object<U2Artifact>({
      name: one(...artifactNames),
      sha256: digest,
      bytes: nonnegative,
    }),
    artifactNames.length
  ),
  verification: nullable(
    object<Verification>({
      mechanical: one('passed'),
      substantive: one('fixture_supported', 'inconclusive'),
      human_acceptance: one('not_recorded'),
      delivery: one('owner_download_available', 'owner_download_partial', 'owner_download_withdrawn'),
    })
  ),
})
const isReceipt = object<Receipt>({
  command_id: uuid,
  responsibility_id: uuid,
  scope_version: positive,
  run_id: runId,
})

const path = (responsibility: string) =>
  '/responsibilities/' + encodeURIComponent(responsibility) + '/u2'

function request(owner: BrowserOwner, path: string, signal: AbortSignal, body?: object) {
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

export async function readU2(owner: BrowserOwner, responsibility: string, signal: AbortSignal) {
  const response = await request(owner, path(responsibility) + '?delivery=current', signal)
  if (response.status === 404) return null
  if (!response.ok) throw new ReadFailure(response.status, 'u2_read_failed')
  const body: unknown = await response.json()
  if (
    !isView(body) ||
    body.responsibility_id !== responsibility ||
    new Set(body.artifacts.map(artifact => artifact.name)).size !== body.artifacts.length ||
    new Set(body.attempts.map(attempt => attempt.stage + ':' + attempt.attempt_no)).size !==
      body.attempts.length
  )
    return fail()
  const delivery = body.verification?.delivery
  if ((delivery === 'owner_download_withdrawn' && body.artifacts.length !== 0) ||
    (delivery === 'owner_download_partial' && (!body.artifacts.length || body.artifacts.length === artifactNames.length)))
    return fail()
  return body
}

export async function u2Disposition(
  owner: BrowserOwner,
  responsibility: string,
  original: U2Original,
  signal: AbortSignal,
  post = false
): Promise<'confirmed' | 'refused' | 'unresolved' | 'denied'> {
  if (post && original.control_version === undefined) return 'unresolved'
  try {
    const response = await request(
      owner,
      path(responsibility) + '/commands' + (post ? '' : '/' + encodeURIComponent(original.command_id)),
      signal,
      post
        ? {
            command_id: original.command_id,
            expected_scope_version: original.scope_version,
            expected_control_version: original.control_version,
          }
        : undefined
    )
    if (response.status === 401 || response.status === 403) return 'denied'
    const body: unknown = await response.json()
    if (response.ok) {
      if (
        isReceipt(body) &&
        body.command_id === original.command_id &&
        body.responsibility_id === responsibility &&
        body.scope_version === original.scope_version
      )
        return 'confirmed'
    } else if (post && response.status >= 400 && response.status < 500) {
      const error = parseError(body)
      if (
        error.command_id === original.command_id &&
        error.outcome === 'not_applied' &&
        error.code !== 'original_unresolved'
      )
        return 'refused'
    }
  } catch {
    return 'unresolved'
  }
  return 'unresolved'
}

export async function readU2Artifact(
  owner: BrowserOwner,
  responsibility: string,
  run: string,
  artifact: U2Artifact,
  signal: AbortSignal
) {
  const response = await request(
    owner,
    path(responsibility) + '/' + encodeURIComponent(run) + '/artifacts/' + encodeURIComponent(artifact.name),
    signal
  )
  if (!response.ok) throw new ReadFailure(response.status, 'u2_download_failed')
  const blob = await response.blob()
  if (blob.size !== artifact.bytes || await sha256Hex(await blob.arrayBuffer()) !== artifact.sha256)
    return fail()
  return blob
}

export async function sha256Hex(bytes: BufferSource) {
  const subtle = globalThis.crypto?.subtle
  if (!subtle) return fail()
  const checksum = await subtle.digest('SHA-256', bytes)
  return Array.from(new Uint8Array(checksum), byte => byte.toString(16).padStart(2, '0')).join('')
}
