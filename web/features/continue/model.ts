import { scopedUrl } from '@/lib/workspace-scope'
import type { BranchMessage } from '@/lib/message-branches'
import { apiFetch } from '@/shared/api/client'

const reviewSections = ['overview', 'recap', 'example', 'practice', 'checks'] as const
export type ReviewSection = typeof reviewSections[number]

export type ContinuePlace =
  | { kind: 'conversation'; id: string; message_id: number; branch_id?: number; view?: 'companion' }
  | { kind: 'review'; id: string; revision: number; section: ReviewSection }

export function reviewSection(value: string | null): ReviewSection | undefined {
  return reviewSections.find(section => section === value)
}

function placePath(workspace: string, place: ContinuePlace): string {
  const path = place.kind === 'conversation' ? '/chat/' + encodeURIComponent(place.id) : '/responsibilities'
  const params = new URLSearchParams({ dt_workspace: workspace })
  if (place.kind === 'conversation') {
    params.set('message', String(place.message_id))
    if (place.branch_id) params.set('branch', String(place.branch_id))
    if (place.view === 'companion') params.set('companion', 'open')
  } else {
    params.set('study_review', place.id)
    params.set('revision', String(place.revision))
    if (place.section !== 'overview') params.set('section', place.section)
  }
  return `${path}?${params}`
}

export function deviceLink(workspace: string, place: ContinuePlace): string {
  return '/session-handoff?' + new URLSearchParams({ next: placePath(workspace, place) })
}

export function savedMessageId(value: string | null): number | undefined {
  if (!value || !/^[1-9][0-9]*$/.test(value)) return undefined
  const id = Number(value)
  return Number.isSafeInteger(id) ? id : undefined
}

/** Restore a path locally. The caller still owns the saved server preferences. */
export function branchAtMessage(messages: BranchMessage[], leaf: number, anchor: number) {
  const byId = new Map(messages.map(message => [message.id, message]))
  const branches: Record<string, number> = {}
  const visited = new Set<number>()
  let id: number | null = leaf
  while (id !== null) {
    if (visited.has(id)) return null
    const message = byId.get(id)
    if (!message) break
    visited.add(id)
    id = message.parentMessageId ?? null
    branches[id === null ? 'null' : String(id)] = message.id!
  }
  return visited.has(anchor) ? branches : null
}

/** Pick the persisted message at the reader's eye line inside the scrollport. */
export function messageAtReadingPosition(container: HTMLElement | null): number | undefined {
  if (!container) return undefined
  const bounds = container.getBoundingClientRect()
  const readingLine = bounds.top + bounds.height * 0.25
  let closest: number | undefined
  let distance = Infinity
  for (const row of container.querySelectorAll<HTMLElement>('[data-chat-message-id]')) {
    const id = savedMessageId(row.dataset.chatMessageId ?? null)
    if (!id) continue
    const rect = row.getBoundingClientRect()
    if (!rect.height || rect.bottom <= bounds.top || rect.top >= bounds.bottom) continue
    const delta = Math.max(rect.top - readingLine, readingLine - rect.bottom, 0)
    if (delta < distance) {
      distance = delta
      closest = id
    }
  }
  return closest
}

export type PlaceOutcome = 'saved' | 'unconfirmed' | 'rejected'

export async function keepPlace(workspace: string, place: ContinuePlace, signal: AbortSignal): Promise<PlaceOutcome> {
  const response = await apiFetch(scopedUrl('/api/continue/place', workspace), {
    method: 'PUT', cache: 'no-store', signal, skipAuthRedirect: true,
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(place),
  })
  if (response.status === 204) return 'saved'
  return response.status >= 400 && response.status < 500 && response.status !== 408 ? 'rejected' : 'unconfirmed'
}

export async function checkPlace(workspace: string, place: ContinuePlace, signal: AbortSignal): Promise<PlaceOutcome> {
  const response = await apiFetch(scopedUrl('/api/continue', workspace), {
    cache: 'no-store', signal, skipAuthRedirect: true,
  })
  if ([401, 403, 404].includes(response.status)) return 'rejected'
  if (!response.ok) return 'unconfirmed'
  const data: unknown = await response.json()
  if (!data || typeof data !== 'object' || !('items' in data) || !Array.isArray(data.items)) return 'unconfirmed'
  const expected = new URL(placePath(workspace, place), window.location.origin)
  expected.searchParams.sort()
  for (const row of data.items) {
    if (!row || row.kept !== true || row.place_changed === true || row.id !== place.id || row.kind !== place.kind || typeof row.href !== 'string') continue
    if (place.kind === 'review' && (row.revision !== place.revision || row.section !== place.section)) continue
    if (!row.href.startsWith('/') || row.href.startsWith('//')) continue
    const actual = new URL(row.href, window.location.origin)
    actual.searchParams.sort()
    if (actual.href === expected.href) return 'saved'
  }
  // Continue is a ranked projection. An absent entry cannot establish that the write failed.
  return 'unconfirmed'
}
