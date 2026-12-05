import { withSessionStorage } from '@/shared/storage'
import type {
  SchemaArtifactReference as ArtifactReference,
  SchemaMemoryEnvelope as Envelope,
  SchemaMemoryReceipt as Receipt,
  SchemaMemoryRecord as Record,
  SchemaMemoryView as View,
  SchemaRecallResult,
  SchemaRetainedSource as Source,
  SchemaReview as Review,
} from '@/contracts/generated/api'
import { apiFetch } from '@/shared/api/client'
import { isAvailabilityBusy, ReadFailure, url } from './api'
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
import type { U2Artifact } from './u2Api'

export type { ArtifactReference, Envelope, Review, Source, View }
export type Artifact = View['artifacts'][number]
export type Memory = Record
export type MemoryAction = Envelope['command']
export type Recovery = Pick<Receipt, 'command_id' | 'operation' | 'subject_id'>

const name = one('decision_report.md', 'comparison.csv', 'sources.jsonl', 'verification.md')
const artifactReference = object<ArtifactReference>({
  kind: one('artifact'),
  run_id: uuid,
  name,
  sha256: digest,
})
const noticeReference = object<Extract<Source['reference'], { kind: 'notice' }>>({
  kind: one('notice'),
  run_id: uuid,
  name: one('decision_report.md'),
  sha256: digest,
  notice_id: uuid,
})
const source = object<Source>({
  reference: value => artifactReference(value) || noticeReference(value),
  scope_version: positive,
  occurrence_id: nullable(uuid),
  observed_at: nullable(utc),
  published_at: utc,
  attempt_no: positive,
  checkpoint_sha256: digest,
})
const review = object<Review>({
  review_id: uuid,
  scope_version: positive,
  text: text(1, 4000),
  digest,
  restricted: bool,
  expires_at: nullable(utc),
  source: nullable(source),
  previous_id: nullable(uuid),
  proposed_at: utc,
})
const memory = object<Memory>({
  memory_id: uuid,
  previous_id: nullable(uuid),
  scope_version: positive,
  state: one('active', 'superseded', 'deleted', 'expired', 'expiry_pending', 'withdrawn'),
  text: nullable(text(1, 4000)),
  restricted: bool,
  expires_at: nullable(utc),
  source: nullable(source),
  basis: one('owner_statement', 'owner_interpretation'),
  approved_by: text(1, 255),
  approved_at: utc,
  approval_digest: nullable(digest),
})
const artifact = object<Artifact>({
  run_id: uuid,
  name,
  sha256: digest,
  bytes: positive,
  scope_version: positive,
  occurrence_id: nullable(uuid),
  notice_id: nullable(uuid),
  published_at: utc,
  attempt_no: positive,
  checkpoint_sha256: digest,
  withdrawn: bool,
  intact: bool,
})
const view = object<View>({
  responsibility_id: uuid,
  scope_version: positive,
  read_only: bool,
  pending_review_cleanup: nonnegative,
  reviews: list(review, 24),
  memories: list(memory, 24),
  artifacts: list(artifact, 12),
  next_artifact_offset: nullable(nonnegative),
})
const result = object<SchemaRecallResult>({ memories: list(memory, 10) })
const operation = one('propose', 'approve', 'reject', 'delete', 'withdraw')
const receipt = object<Receipt>({
  command_id: uuid,
  subject_id: uuid,
  committed_at: utc,
  duplicate: bool,
  operation,
})
const isRecovery = object<Recovery>({ command_id: uuid, operation, subject_id: uuid })

export function recoveryFor({ command, command_id }: Envelope): Recovery {
  const subject_id =
    command.operation === 'propose'
      ? command_id
      : 'review_id' in command
        ? command.review_id
        : 'memory_id' in command
          ? command.memory_id
          : command.source.run_id
  return { command_id, operation: command.operation, subject_id }
}

export function recoveryKey(owner: BrowserOwner, epoch: string | null, id: string) {
  return (
    'deeptutor.responsibilities.v1.' +
    [owner.principal, owner.workspace, 'memory', epoch, id]
      .map(part => encodeURIComponent(part ?? ''))
      .join('/')
  )
}

export function savedRecovery(key: string): Recovery | null {
  try {
    const value: unknown = JSON.parse(withSessionStorage(storage => storage.getItem(key)) ?? 'null')
    return isRecovery(value) ? value : null
  } catch {
    return null
  }
}

export function saveRecovery(key: string, value: Recovery | null) {
  try {
    if (value) withSessionStorage(storage => storage.setItem(key, JSON.stringify(value)))
    else withSessionStorage(storage => storage.removeItem(key))
  } catch {
    // Restricted browser storage still permits in-page receipt recovery.
  }
}

export const artifactReferenceFor = (artifact: U2Artifact, run_id: string): ArtifactReference => ({
  kind: 'artifact',
  run_id,
  name: artifact.name,
  sha256: artifact.sha256,
})
export const artifactSourceFor = (artifact: Artifact): Source['reference'] =>
  artifact.notice_id
    ? {
        kind: 'notice',
        run_id: artifact.run_id,
        name: 'decision_report.md',
        sha256: artifact.sha256,
        notice_id: artifact.notice_id,
      }
    : artifactReferenceFor(artifact, artifact.run_id)

function request(
  owner: BrowserOwner,
  id: string,
  path: string,
  signal: AbortSignal,
  body?: object
) {
  if (!owner.reviewedContext) throw new ReadFailure(403, 'scope_denied')
  return apiFetch(url(owner, '/responsibilities/' + encodeURIComponent(id) + '/memory' + path), {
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

export const memoryDenied = (error: unknown) =>
  error instanceof ReadFailure &&
  (error.status === 401 || error.status === 403 || error.status === 404)

export async function readMemory(
  owner: BrowserOwner,
  id: string,
  offset: number,
  signal: AbortSignal
) {
  const path = '?artifact_offset=' + offset
  async function read() {
    const reply = await request(owner, id, path, signal)
    if (!reply.ok) {
      let code = 'memory_read_failed'
      if (reply.status === 503) {
        try { code = parseError(await reply.json()).code } catch { /* Unknown responses are not retried. */ }
      }
      throw new ReadFailure(reply.status, code)
    }
    const value: unknown = await reply.json()
    if (!view(value) || value.responsibility_id !== id) return fail()
    return value
  }
  for (const delay of [150, 350]) {
    try { return await read() } catch (error) {
      if (!(error instanceof ReadFailure && error.status === 503 && isAvailabilityBusy(error.code))) throw error
    }
    await new Promise(resolve => setTimeout(resolve, delay))
    signal.throwIfAborted()
  }
  return read()
}

export async function recallMemory(
  owner: BrowserOwner,
  id: string,
  query: string,
  signal: AbortSignal
) {
  const reply = await request(owner, id, '/recall', signal, { query })
  if (!reply.ok) throw new ReadFailure(reply.status, 'memory_recall_failed')
  const value: unknown = await reply.json()
  if (!result(value)) return fail()
  return value.memories
}

export async function memoryDisposition(
  owner: BrowserOwner,
  id: string,
  original: Recovery,
  signal: AbortSignal,
  body?: Envelope
): Promise<'confirmed' | 'refused' | 'unresolved' | 'denied'> {
  try {
    const { command_id, operation, subject_id } = original
    const reply = await request(
      owner,
      id,
      '/commands' + (body ? '' : '/' + command_id),
      signal,
      body
    )
    if (reply.status === 401 || reply.status === 403) return 'denied'
    const value: unknown = await reply.json()
    if (reply.ok) {
      if (
        receipt(value) &&
        value.command_id === command_id &&
        value.operation === operation &&
        value.subject_id === subject_id
      )
        return 'confirmed'
    } else if (body) {
      const error = parseError(value)
      if (
        error.outcome === 'not_applied' &&
        (error.command_id === command_id || reply.status === 422)
      )
        return 'refused'
    }
  } catch (error) {
    if (memoryDenied(error)) return 'denied'
  }
  return 'unresolved'
}
