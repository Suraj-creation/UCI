import { afterEach, expect, it, vi } from 'vitest'
import { ReadFailure } from '@/features/responsibilities/api'
import { readPlanningHandoff } from '@/features/responsibilities/handoffApi'
import { owner, parentId } from './fixtures/responsibilities'
import { handoffView } from './fixtures/planning-handoff'

afterEach(() => vi.unstubAllGlobals())
const error = (code: string) => ({
  protocol_version: '1.0',
  error: { code, message: code, outcome: 'not_applied' },
})
const stub = (res: Response) => {
  const fetch = vi.fn(async (_url: RequestInfo | URL, _init?: RequestInit) => res.clone())
  vi.stubGlobal('fetch', fetch)
  return fetch
}

it('uses the scoped URL, credentials and reviewed context', async () => {
  const fetch = stub(Response.json(handoffView()))
  const view = await readPlanningHandoff(owner, parentId)
  expect(view).toMatchObject({ kind: 'view', view: { responsibility_id: parentId } })
  const [url, init] = fetch.mock.calls[0]
  if (!init) throw Error('missing init')
  expect(url).toBe(
    '/api/responsibilities/v1/responsibilities/' +
      parentId +
      '/planning-handoff?dt_workspace=ws_test'
  )
  expect(init.method).toBe('GET')
  expect(init.credentials).toBe('include')
  expect(init.cache).toBe('no-store')
  expect(new Headers(init.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)
})
it('maps handoff_unsupported to unsupported', async () => {
  stub(Response.json(error('handoff_unsupported'), { status: 404 }))
  expect(await readPlanningHandoff(owner, parentId)).toEqual({ kind: 'unsupported' })
})
it('maps not_found, 401 and 403 to denied', async () => {
  stub(Response.json(error('not_found'), { status: 404 }))
  expect(await readPlanningHandoff(owner, parentId)).toEqual({ kind: 'denied' })
  stub(Response.json(error('access_denied'), { status: 401 }))
  expect(await readPlanningHandoff(owner, parentId)).toEqual({ kind: 'denied' })
  stub(Response.json(error('access_denied'), { status: 403 }))
  expect(await readPlanningHandoff(owner, parentId)).toEqual({ kind: 'denied' })
})
it('keeps other failures as ReadFailure', async () => {
  stub(Response.json(error('responsibility_unavailable'), { status: 503 }))
  await expect(readPlanningHandoff(owner, parentId)).rejects.toMatchObject({
    status: 503,
    code: 'responsibility_unavailable',
  })
  await expect(readPlanningHandoff(owner, parentId)).rejects.toBeInstanceOf(ReadFailure)
})
