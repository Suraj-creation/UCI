import { activeWorkspaceId } from './workspace-scope'
import { fetchAuthStatus } from './auth'
import { recoveryPrincipal } from './recovery-principal'
import { randomUuid } from './random-uuid'

export type WorkspaceDraft = {
  text: string
  attachments: { filename: string; base64?: string; mimeType?: string }[]
}
async function key(workspaceId = activeWorkspaceId(), pathname = window.location.pathname): Promise<string> {
  const location = `${workspaceId}:${pathname}`
  const status = await fetchAuthStatus()
  if (!status || (status.enabled && (!status.authenticated || !status.user_id)))
    throw new Error('Account identity is unavailable for saving drafts.')
  return `${status.user_id || 'local-admin'}:${location}`
}

async function database(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('deeptutor-workspace-drafts', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('drafts')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

export async function saveWorkspaceDraft(draft: WorkspaceDraft, workspaceId?: string, pathname?: string): Promise<void> {
  const draftKey = await key(workspaceId, pathname)
  const db = await database()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction('drafts', 'readwrite')
      const store = tx.objectStore('drafts')
      if (draft.text || draft.attachments.length) store.put({ ...draft, revision: randomUuid() }, draftKey)
      else store.delete(draftKey)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
      tx.onabort = () => reject(tx.error)
    })
  } finally {
    db.close()
  }
}

export async function readWorkspaceDraft(workspaceId?: string, pathname?: string): Promise<WorkspaceDraft | undefined> {
  const draftKey = await key(workspaceId, pathname)
  const db = await database()
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('drafts', 'readonly')
      const store = tx.objectStore('drafts')
      const request = store.get(draftKey)
      tx.oncomplete = () => resolve(request.result && publicDraft(request.result))
      tx.onerror = () => reject(tx.error)
      tx.onabort = () => reject(tx.error)
    })
  } finally {
    db.close()
  }
}

type StoredDraft = WorkspaceDraft & { revision?: string }

function publicDraft(record: StoredDraft): WorkspaceDraft {
  return { text: record.text, attachments: record.attachments }
}

export interface DraftOwner {
  readonly principal: string
  readonly workspace: string
  readonly pathname: string
}

export interface DraftReceipt {
  readonly owner: DraftOwner
  readonly key: string
  readonly record?: StoredDraft
}

export function captureDraftOwner(): DraftOwner | null {
  const principal = recoveryPrincipal()
  return principal ? Object.freeze({ principal, workspace: activeWorkspaceId(), pathname: window.location.pathname }) : null
}

function currentOwner(owner: DraftOwner, current: () => boolean) {
  return current() && recoveryPrincipal() === owner.principal &&
    activeWorkspaceId() === owner.workspace && window.location.pathname === owner.pathname
}

function ownerKey(owner: DraftOwner): string {
  const account = owner.principal === 'single-user' ? 'local-admin' : owner.principal.slice('user:'.length)
  return `${account}:${owner.workspace}:${owner.pathname}`
}

async function verifiedKey(owner: DraftOwner, current: () => boolean) {
  if (!currentOwner(owner, current)) return null
  const status = await fetchAuthStatus({ force: true })
  const principal = status?.enabled === false ? 'single-user' :
    status?.enabled === true && status.authenticated === true &&
      typeof status.user_id === 'string' && status.user_id.trim() ? 'user:' + status.user_id : null
  if (!status || principal !== owner.principal || !currentOwner(owner, current)) return null
  return ownerKey(owner)
}

function validRecord(record: unknown): record is StoredDraft {
  if (!record || typeof record !== 'object') return false
  const draft = record as Partial<StoredDraft>
  return typeof draft.text === 'string' && Array.isArray(draft.attachments) &&
    draft.attachments.every(a => a && typeof a.filename === 'string' &&
      (a.base64 === undefined || typeof a.base64 === 'string') &&
      (a.mimeType === undefined || typeof a.mimeType === 'string')) &&
    (draft.revision === undefined || (typeof draft.revision === 'string' &&
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(draft.revision)))
}

function sameRecord(actual: unknown, expected?: StoredDraft) {
  if (actual === undefined || !expected) return actual === expected
  if (!validRecord(actual) || actual.revision !== expected.revision) return false
  if (expected.revision !== undefined) return true
  return actual.text === expected.text && actual.attachments.length === expected.attachments.length &&
    actual.attachments.every((a, i) => {
      const b = expected.attachments[i]
      return a.filename === b.filename && a.base64 === b.base64 && a.mimeType === b.mimeType
    })
}

/** Compare two observed receipts without transferring mutation authority. */
export function sameDraftReceipt(previous: DraftReceipt, observed: DraftReceipt): boolean {
  return previous.key === observed.key && previous.owner.principal === observed.owner.principal &&
    previous.owner.workspace === observed.owner.workspace && previous.owner.pathname === observed.owner.pathname &&
    sameRecord(observed.record, previous.record)
}

export async function readOwnedWorkspaceDraft(owner: DraftOwner, current: () => boolean): Promise<DraftReceipt | null> {
  const key = await verifiedKey(owner, current)
  if (key === null || !currentOwner(owner, current)) return null
  const db = await database()
  try {
    if (!currentOwner(owner, current)) return null
    return await new Promise<DraftReceipt | null>((resolve, reject) => {
      const tx = db.transaction('drafts', 'readonly')
      const get = tx.objectStore('drafts').get(key)
      tx.oncomplete = () => {
        const record: unknown = get.result
        resolve(currentOwner(owner, current) && (record === undefined || validRecord(record))
          ? { owner, key, record } : null)
      }
      tx.onerror = tx.onabort = () => reject(tx.error)
    })
  } finally {
    db.close()
  }
}

/** Compare and change this exact observed record in one store transaction. */
export async function writeOwnedWorkspaceDraft(
  expected: DraftReceipt, draft: WorkspaceDraft, current: () => boolean,
  onPutStaged?: (candidate: DraftReceipt) => void
): Promise<DraftReceipt | null> {
  const { owner, key } = expected
  // The receipt was read under a verified account. Recheck the local owner
  // and compare the stored revision without a network dependency.
  if (!currentOwner(owner, current) || key !== ownerKey(owner)) return null
  const db = await database()
  try {
    if (!currentOwner(owner, current)) return null
    return await new Promise<DraftReceipt | null>((resolve, reject) => {
      const tx = db.transaction('drafts', 'readwrite')
      const store = tx.objectStore('drafts')
      const get = store.get(key)
      let next: DraftReceipt | null = null
      get.onsuccess = () => {
        if (!currentOwner(owner, current) || !sameRecord(get.result, expected.record)) return
        if (draft.text || draft.attachments.length) {
          const record = { ...draft, revision: randomUuid() }
          store.put(record, key)
          next = { owner, key, record }
          // Candidate identity only; completion or abort determines the verdict.
          onPutStaged?.(next)
        } else {
          if (expected.record !== undefined) store.delete(key)
          next = { owner, key }
        }
      }
      tx.oncomplete = () => resolve(next)
      tx.onerror = tx.onabort = () => reject(tx.error)
    })
  } finally {
    db.close()
  }
}

/** Move the current unsent message with an explicit composer assignment. */
export async function transferWorkspaceDraft(destination: string): Promise<void> {
  const source = activeWorkspaceId()
  if (source === destination) return
  const draft = await readWorkspaceDraft()
  if (!draft || (!draft.text && !draft.attachments.length)) return
  const prior = await readWorkspaceDraft(destination, '/chat')
  await saveWorkspaceDraft({
    text: [prior?.text, draft.text].filter(Boolean).join('\n\n'),
    attachments: [...(prior?.attachments || []), ...draft.attachments],
  }, destination, '/chat')
  await saveWorkspaceDraft({ text: '', attachments: [] })
}
