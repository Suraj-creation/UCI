import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import {
  commandDisposition,
  lookupDisposition,
  readAvailability,
  readSnapshot,
  readDetail,
} from '@/features/responsibilities/api'
import { remember, listPending, clearPrincipal, newId } from '@/features/responsibilities/pending'
import { availability, commandId, requestId, owner, receipt } from './fixtures/responsibilities'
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
  const pending = remember(owner, command)
  expect(await commandDisposition(owner, command)).toMatchObject({ kind: 'unknown' })
  expect(listPending(owner)).toEqual([pending])
  expect(Object.keys(pending).sort()).toEqual([
    'command_id',
    'created_at',
    'operation',
    'request_id',
  ])
  expect(listPending({ ...owner, workspace: '' })).toEqual([])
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
  const pending = remember(owner, command)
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
  for (let i = 0; i < 8; i++) remember(owner, { ...command, command_id: newId() })
  expect(() => remember(owner, command)).toThrow('pendingLimit')
  remember({ ...owner, principal: 'user:bob' }, command)
  sessionStorage.setItem('unrelated', 'kept')
  clearPrincipal(owner.principal)
  expect(listPending(owner)).toHaveLength(0)
  expect(listPending({ ...owner, principal: 'user:bob' })).toHaveLength(1)
  expect(sessionStorage.getItem('unrelated')).toBe('kept')
  vi.spyOn(sessionStorage, 'setItem').mockImplementation(() => {
    throw Error('quota')
  })
  expect(() => remember(owner, command)).toThrow('storageUnavailable')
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
  const item = remember(owner, command)
  const get = vi.spyOn(sessionStorage, 'getItem').mockImplementation(() => {
    throw Error('denied')
  })
  expect(() => remember(owner, { ...command, command_id: requestId })).toThrow('storageUnavailable')
  get.mockRestore()
  expect(listPending(owner)).toEqual([item])
  vi.stubGlobal('crypto', { getRandomValues: (bytes: Uint8Array) => bytes.fill(255) })
  expect(newId()).toBe('ffffffff-ffff-4fff-bfff-ffffffffffff')
})

it('refuses context-dependent fetches locally without verified qualification', async () => {
  const unverified = { principal: owner.principal, workspace: owner.workspace }
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)
  const item = remember(unverified, command)
  expect(await commandDisposition(unverified, command)).toMatchObject({
    kind: 'unknown',
    denied: true,
  })
  expect(await lookupDisposition(unverified, item)).toMatchObject({ kind: 'unknown', denied: true })
  await expect(readSnapshot(unverified)).rejects.toThrow('scope_denied')
  await expect(readDetail(unverified, commandId)).rejects.toThrow('scope_denied')
  expect(fetch).not.toHaveBeenCalled()
})
