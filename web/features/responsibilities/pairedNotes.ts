import { apiFetch } from '@/shared/api/client'
import { url } from './api'
import type { BrowserOwner } from './model'
import { uuid } from './model'
import { digest, nonnegative, object, one, positive, text } from './effectsValidation'

export const pairedNotesTarget = 'test-aven-paired-notes'

type CopyProposal = {
  format: 'aven-paired-copy-v1'
  proposal_id: string
  responsibility_id: string
  device: string
  grant_id: string
  generation: number
  directory: string
  source: 'study-notes.txt'
  destination: 'study-notes-copy.txt'
  source_identity: string
  source_revision: string
  byte_length: number
}

const copyProposal = object<CopyProposal>({
  format: one('aven-paired-copy-v1'),
  proposal_id: uuid,
  responsibility_id: uuid,
  device: digest,
  grant_id: uuid,
  generation: positive,
  directory: v => text(1, 255)(v) && !/[\\/]/.test(v as string),
  source: one('study-notes.txt'),
  destination: one('study-notes-copy.txt'),
  source_identity: v => typeof v === 'string' && /^[a-f0-9]{8}\.[a-f0-9]{16}$/.test(v),
  source_revision: digest,
  byte_length: nonnegative,
})

export function parsePairedCopy(raw: string): CopyProposal | null {
  try {
    const value: unknown = JSON.parse(raw)
    return copyProposal(value) && value.byte_length <= 65536 ? value : null
  } catch {
    return null
  }
}

export async function pairedNotes(
  owner: BrowserOwner,
  responsibility: string,
  action: 'proposal' | 'revoke'
) {
  if (!owner.reviewedContext) throw new Error('scope_denied')
  const path = '/responsibilities/' + encodeURIComponent(responsibility) + '/effects/paired-notes/'
  const response = await apiFetch(url(owner, path + action), {
    method: 'POST',
    credentials: 'include',
    cache: 'no-store',
    skipAuthRedirect: true,
    headers: { 'X-Responsibility-Context': owner.reviewedContext },
  })
  if (!response.ok) throw new Error('paired_device_unavailable')
  if (action === 'revoke') {
    if ((await response.json()).revoked !== true) throw new Error('revocation_unconfirmed')
    return ''
  }
  const raw = await response.text()
  if (parsePairedCopy(raw)?.responsibility_id !== responsibility)
    throw new Error('paired_device_unavailable')
  return raw
}
