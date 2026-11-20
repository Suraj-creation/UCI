import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import {
  commandDisposition,
  lookupDisposition,
  readAvailability,
  readSnapshot,
  readDetail,
} from '@/features/responsibilities/api'
import { remember, listPending, forget, clearPrincipal, newId, watchPendingOwner } from '@/features/responsibilities/pending'
import { fetchAuthStatus } from '@/lib/auth'
import { recoveryPrincipal, updateRecoveryPrincipal } from '@/lib/recovery-principal'
import { availability, commandId, requestId, owner, receipt, epoch } from './fixtures/responsibilities'
const command = {
  protocol_version: '1.0',
  command_id: commandId,
  command: {
    operation: 'admit',
    request_id: requestId,
    scope: {
      title: 'secret title',
      outcome: 'private goal',
      completion_criteria: ['criterion'],
      execution_policy: 'tracking_only',
    },
    accept_tracking: true,
  },
} as const
beforeEach(() => sessionStorage.clear())
afterEach(() => vi.unstubAllGlobals())
it('keeps a pending command across owner replacement within one store and excludes it from another store', () => {
  const saved = remember(owner, command, epoch)
  const replacementOwner = { ...owner, reviewedContext: 'new reviewed owner context for the same store' }
  expect(listPending(replacementOwner, epoch)).toEqual([saved])
  expect(listPending(owner, newId())).toEqual([])
  expect(sessionStorage.length).toBe(1)
  expect(sessionStorage.key(0)).not.toContain(owner.reviewedContext)
})

it('keeps an unbound legacy original inspectable without attributing it to a new store', () => {
  const legacyKey = 'deeptutor.responsibilities.v1.' + encodeURIComponent(owner.principal) + '/' + owner.workspace
  const saved = { command_id: commandId, request_id: requestId, operation: 'admit', created_at: Date.now() } as const
  sessionStorage.setItem(legacyKey, JSON.stringify([saved]))
  const original = listPending(owner, epoch)[0]
  expect(original).toEqual({ ...saved, legacy: true })
  expect(sessionStorage.getItem(legacyKey)).toBe(JSON.stringify([saved]))
  forget(owner, original, epoch)
  expect(listPending(owner, epoch)).toEqual([])
  expect(sessionStorage.getItem(legacyKey)).toBeNull()
})

it('treats only a matching pre-application busy response on the POST as a confirmed refusal', async () => {
  const busy = (id: string, code = 'queue_full') => Response.json({
    protocol_version: '1.0', error: { code, message: 'Busy', outcome: 'not_applied', command_id: id },
  }, { status: 503 })
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(busy(commandId))
    .mockResolvedValueOnce(busy(requestId))
    .mockResolvedValueOnce(busy(commandId, 'operation_unfinished'))
    .mockResolvedValueOnce(busy(commandId)))
  expect(await commandDisposition(owner, command)).toMatchObject({ kind: 'not_applied', code: 'queue_full' })
  expect(await commandDisposition(owner, command)).toMatchObject({ kind: 'unknown' })
  expect(await commandDisposition(owner, command)).toMatchObject({ kind: 'unknown' })
  expect(await lookupDisposition(owner, remember(owner, command, epoch))).toMatchObject({ kind: 'unknown' })
})

it('retains recovery IDs across an unverified auth read and clears them on confirmed logout', async () => {
  const authenticated = { enabled: true, authenticated: true, user_id: 'alice' }
  updateRecoveryPrincipal(authenticated)
  watchPendingOwner(owner.principal)
  const saved = remember(owner, command, epoch)
  vi.stubGlobal('fetch', vi.fn()
    .mockRejectedValueOnce(new TypeError('transport failed'))
    .mockResolvedValueOnce(Response.json(authenticated))
    .mockRejectedValueOnce(new TypeError('transport failed')))
  expect(await fetchAuthStatus({ force: true })).toBeNull()
  expect(recoveryPrincipal()).toBeNull()
  expect(listPending(owner, epoch)).toEqual([saved])
  expect(await fetchAuthStatus({ force: true })).toEqual(authenticated)
  expect(recoveryPrincipal()).toBe(owner.principal)
  expect(listPending(owner, epoch)).toEqual([saved])
  expect(await fetchAuthStatus({ force: true })).toBeNull()
  updateRecoveryPrincipal(null)
  expect(listPending(owner, epoch)).toEqual([])
})

it('rechecks an explicit busy availability read without retrying account denial', async () => {
  const busy = {
    ...availability,
    available: false,
    read_only: true,
    tracking_supported: false,
    principal_id: null,
    workspace_id: null,
    instance_id: null,
    store_epoch: null,
    evaluation_expires_at: null,
    inspection_until: null,
    reason: 'queue_full',
  }
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json(busy))
    .mockResolvedValueOnce(Response.json(availability))
    .mockResolvedValueOnce(new Response(null, { status: 403 }))
  vi.stubGlobal('fetch', fetch)
  expect(await readAvailability(owner)).toEqual(availability)
  await expect(readAvailability(owner)).rejects.toMatchObject({ status: 403 })
  expect(fetch).toHaveBeenCalledTimes(3)
  expect(fetch.mock.calls.every(([, init]) => init.method === 'GET')).toBe(true)
})
it('losing a POST reply retains only scoped IDs and checks only the original receipt', async () => {
  const fetch = vi
    .fn()
    .mockRejectedValueOnce(new TypeError('lost'))
    .mockResolvedValueOnce(Response.json(receipt()))
  vi.stubGlobal('fetch', fetch)
  const pending = remember(owner, command, epoch)
  expect(await commandDisposition(owner, command)).toMatchObject({ kind: 'unknown' })
  expect(listPending(owner, epoch)).toEqual([pending])
  expect(Object.keys(pending).sort()).toEqual([
    'command_id',
    'created_at',
    'operation',
    'request_id',
  ])
  expect(listPending({ ...owner, workspace: '' }, epoch)).toEqual([])
  const stored = sessionStorage.getItem(sessionStorage.key(0)!)!
  expect(JSON.parse(stored)).toEqual([pending])
  expect(stored).not.toMatch(/secret title|private goal|criterion/)
  expect(await lookupDisposition(owner, pending)).toMatchObject({
    kind: 'result',
    result: receipt(),
  })
  expect(fetch.mock.calls.map(([url, init]) => [url, init.method, init.credentials])).toEqual([
    ['/api/responsibilities/v1/commands?dt_workspace=ws_test', 'POST', 'include'],
    ['/api/responsibilities/v1/commands/' + commandId + '?dt_workspace=ws_test', 'GET', 'include'],
  ])
})
it('a legacy absent receipt preserves the original identity', async () => {
  const pending = remember(owner, command, epoch)
  const error = {
    protocol_version: '1.0',
    error: {
      code: 'not_found',
      message: 'missing',
      outcome: 'not_applied',
      command_id: commandId,
    },
  }
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json(error, { status: 403 }))
    .mockResolvedValueOnce(Response.json(error, { status: 404 }))
    .mockResolvedValueOnce(Response.json({ ...receipt(), command_id: requestId }))
  vi.stubGlobal('fetch', fetch)
  expect((await lookupDisposition(owner, pending)).kind).toBe('unknown')
  expect((await lookupDisposition(owner, pending)).kind).toBe('unknown')
  expect((await lookupDisposition(owner, pending)).kind).toBe('unknown')
})
it('eight-entry cap, storage errors and unavailable crypto fail closed; cleanup is principal-specific', () => {
  for (let i = 0; i < 8; i++) remember(owner, { ...command, command_id: newId() }, epoch)
  expect(() => remember(owner, command, epoch)).toThrow('pendingLimit')
  remember({ ...owner, principal: 'user:bob' }, command, epoch)
  sessionStorage.setItem('unrelated', 'kept')
  clearPrincipal(owner.principal)
  expect(listPending(owner, epoch)).toHaveLength(0)
  expect(listPending({ ...owner, principal: 'user:bob' }, epoch)).toHaveLength(1)
  expect(sessionStorage.getItem('unrelated')).toBe('kept')
  vi.spyOn(sessionStorage, 'setItem').mockImplementation(() => {
    throw Error('quota')
  })
  expect(() => remember(owner, command, epoch)).toThrow('storageUnavailable')
  vi.stubGlobal('crypto', undefined)
  expect(() => newId()).toThrow('randomnessUnavailable')
})

it('distinguishes a durable rejection from uncertain transport and never overwrites unreadable pending storage', async () => {
  const rejected = {
    ...receipt(),
    outcome: 'rejected',
    reason: 'version_conflict',
    transition_ids: [],
  }
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json(rejected, { status: 409 }))
    .mockResolvedValueOnce(
      Response.json(
        {
          protocol_version: '1.0',
          error: { code: 'owner_busy', message: 'Busy', outcome: 'not_applied' },
        },
        { status: 503 }
      )
    )
  vi.stubGlobal('fetch', fetch)
  expect(await commandDisposition(owner, command)).toMatchObject({
    kind: 'result',
    result: rejected,
  })
  expect(await commandDisposition(owner, command)).toMatchObject({ kind: 'unknown' })
  const item = remember(owner, command, epoch)
  const get = vi.spyOn(sessionStorage, 'getItem').mockImplementation(() => {
    throw Error('denied')
  })
  expect(() => remember(owner, { ...command, command_id: requestId }, epoch)).toThrow('storageUnavailable')
  get.mockRestore()
  expect(listPending(owner, epoch)).toEqual([item])
  vi.stubGlobal('crypto', { getRandomValues: (bytes: Uint8Array) => bytes.fill(255) })
  expect(newId()).toBe('ffffffff-ffff-4fff-bfff-ffffffffffff')
})

it('refuses context-dependent fetches locally without verified qualification', async () => {
  const unverified = { principal: owner.principal, workspace: owner.workspace }
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)
  const item = remember(unverified, command, epoch)
  expect(await commandDisposition(unverified, command)).toMatchObject({
    kind: 'unknown',
    denied: true,
  })
  expect(await lookupDisposition(unverified, item)).toMatchObject({ kind: 'unknown', denied: true })
  await expect(readSnapshot(unverified)).rejects.toThrow('scope_denied')
  await expect(readDetail(unverified, commandId)).rejects.toThrow('scope_denied')
  expect(fetch).not.toHaveBeenCalled()
})
