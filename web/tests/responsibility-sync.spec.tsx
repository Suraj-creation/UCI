import React from 'react'
import ResponsibilitiesPage from '@/features/responsibilities/ResponsibilitiesPage'
import * as authSource from '@/lib/auth'
import { SidebarNav } from '@/components/sidebar/SidebarNav'
import { writeNavLayout } from '@/lib/sidebar-layout'
import { ResponsibilityForm } from '@/features/responsibilities/ResponsibilityForm'
import type { Lifecycle } from '@/features/responsibilities/useLifecycle'
import { act, fireEvent, render, renderHook, screen, waitFor } from '@testing-library/react'
import { useAvailability } from '@/features/responsibilities/useAvailability'
import { recoveryPrincipal, updateRecoveryPrincipal } from '@/lib/recovery-principal'
import { useLifecycle } from '@/features/responsibilities/useLifecycle'
import { remember, listPending } from '@/features/responsibilities/pending'
import { afterEach, expect, it, vi } from 'vitest'
import { watchFeed } from '@/features/responsibilities/stream'
import { readAvailability } from '@/features/responsibilities/api'
import {
  availability,
  change,
  cursor,
  detail,
  commandId,
  requestId,
  parentId,
  receipt,
  instance,
  epoch,
  owner,
  snapshot,
} from './fixtures/responsibilities'
const nativeAuth = vi.hoisted(() => ({
  enabled: true,
  authenticated: true,
  isAdmin: false,
  userId: 'alice',
  statusAvailable: true,
  loading: false,
  learningPolicy: null,
}))
vi.mock('@/hooks/useAuthStatus', () => ({ useAuthStatus: () => nativeAuth }))
vi.mock('next/navigation', () => ({
  usePathname: () => '/responsibilities',
  useRouter: () => ({ push: vi.fn() }),
  useSearchParams: () => new URLSearchParams(window.location.search),
}))
vi.mock('next/link', () => ({
  default: ({ prefetch, ...props }: React.ComponentProps<'a'> & { prefetch?: boolean }) => (
    <a {...props} data-prefetch={String(prefetch)} />
  ),
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}))
class Source extends EventTarget {
  static all: Source[] = []
  closed = false
  constructor(
    public url: string,
    public options: EventSourceInit
  ) {
    super()
    Source.all.push(this)
  }
  close() {
    this.closed = true
  }
  change(seq: number, data = change(seq)) {
    this.dispatchEvent(
      new MessageEvent('responsibility_changed', {
        data: JSON.stringify(data),
        lastEventId: data.cursor,
      })
    )
  }
}
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
  Source.all = []
})
async function flush() {
  await vi.advanceTimersByTimeAsync(0)
}
function setup() {
  vi.useFakeTimers()
  vi.stubGlobal('EventSource', Source)
  const read = vi.fn(async () => snapshot())
  const verify = vi.fn(async () => availability)
  const current = vi.fn(() => true)
  const publish = vi.fn()
  const status = vi.fn()
  const invalidateRead = vi.fn()
  const feed = watchFeed({
    owner,
    availability,
    isCurrent: current,
    read,
    verify,
    publish,
    status,
    invalidateRead,
  })
  return { read, verify, current, publish, status, invalidateRead, feed }
}
it('subscribes from the snapshot cut, ignores duplicates and repairs gaps without late events or capacity leaks', async () => {
  const h = setup()
  await flush()
  const first = Source.all[0]
  expect(first.url).toContain(encodeURIComponent(cursor(1)))
  expect(first.options.withCredentials).toBe(true)
  first.change(2)
  first.change(2)
  expect(h.publish.mock.calls.at(-1)?.[0].last_seq).toBe(2)
  h.read.mockResolvedValue(snapshot(4))
  first.change(4)
  expect(first.closed).toBe(true)
  first.change(3)
  await vi.advanceTimersByTimeAsync(1000)
  expect(Source.all).toHaveLength(2)
  expect(h.publish.mock.calls.at(-1)?.[0].last_seq).toBe(4)
  Source.all[1].change(5, { ...change(5), cursor: cursor(5, instance) })
  expect(Source.all[1].closed).toBe(true)
  h.feed.close()
  await vi.runAllTimersAsync()
  expect(Source.all).toHaveLength(2)
})
it('three controlled read repairs back off 1/2/4 s, and manual retry rechecks the source', async () => {
  const h = setup()
  await flush()
  h.read.mockRejectedValue(Error('offline'))
  Source.all[0].dispatchEvent(new Event('error'))
  for (const wait of [1000, 2000, 4000]) {
    const n = h.read.mock.calls.length
    await vi.advanceTimersByTimeAsync(wait - 1)
    expect(h.read).toHaveBeenCalledTimes(n)
    await vi.advanceTimersByTimeAsync(1)
    expect(h.read).toHaveBeenCalledTimes(n + 1)
  }
  await vi.advanceTimersByTimeAsync(60000)
  expect(h.read).toHaveBeenCalledTimes(4)
  expect(h.status.mock.calls.at(-1)?.[0]).toBe('stale')
  h.read.mockResolvedValue(snapshot())
  h.feed.retry()
  await flush()
  expect(Source.all).toHaveLength(2)
  h.feed.close()
})

it('does not report a disconnected feed during a requested refresh', async () => {
  const h = setup()
  await flush()
  Source.all[0].dispatchEvent(new Event('open'))
  h.feed.retry()
  await flush()
  expect(h.status).not.toHaveBeenCalledWith('repairing')
  expect(Source.all[1].closed).toBe(false)
  Source.all[1].dispatchEvent(new Event('error'))
  expect(h.status).toHaveBeenLastCalledWith('repairing')
  h.feed.close()
})
it('retries a busy availability probe without reopening the stream or reading a stale cut', async () => {
  const h = setup()
  await flush()
  h.verify.mockResolvedValueOnce({ ...availability, available: false, reason: 'operation_unfinished' })
  Source.all[0].dispatchEvent(new Event('error'))
  await vi.advanceTimersByTimeAsync(1000)
  expect(Source.all).toHaveLength(1)
  expect(h.read).toHaveBeenCalledTimes(1)
  expect(h.status).not.toHaveBeenCalledWith('unavailable')
  await vi.advanceTimersByTimeAsync(2000)
  expect(Source.all).toHaveLength(2)
  expect(h.read).toHaveBeenCalledTimes(2)
  h.feed.close()
})

it.each(['offline', 'gateway'])('preserves the cut through a %s availability failure and reconnects', async kind => {
  const h = setup()
  const fetch = vi.fn()
  if (kind === 'offline') fetch.mockRejectedValueOnce(new TypeError('Failed to fetch'))
  else fetch.mockResolvedValueOnce(new Response('Internal Server Error', { status: 500 }))
  fetch.mockResolvedValueOnce(Response.json(availability))
  vi.stubGlobal('fetch', fetch)
  h.verify.mockImplementation(() => readAvailability(owner))
  await flush()
  Source.all[0].dispatchEvent(new Event('error'))
  await vi.advanceTimersByTimeAsync(1000)
  expect(h.status.mock.calls.at(-1)?.[0]).toBe('repairing')
  expect(h.invalidateRead).toHaveBeenCalled()
  expect(h.publish).toHaveBeenCalledTimes(1)
  await vi.advanceTimersByTimeAsync(2000)
  expect(Source.all).toHaveLength(2)
  expect(h.publish).toHaveBeenCalledTimes(2)
  h.feed.close()
})

it('uses authenticated idle heartbeats to keep quiet streams reconnectable and detect silence', async () => {
  const h = setup()
  await flush()
  for (let i = 0; i < 5; i++) {
    const source = Source.all.at(-1)!
    source.dispatchEvent(new Event('open'))
    source.dispatchEvent(new MessageEvent('stream_heartbeat', { data: '{}' }))
    source.dispatchEvent(new Event('error'))
    await vi.advanceTimersByTimeAsync(1000)
  }
  expect(Source.all).toHaveLength(6)
  const quiet = Source.all.at(-1)!
  quiet.dispatchEvent(new Event('open'))
  quiet.dispatchEvent(new MessageEvent('stream_heartbeat', { data: '{}' }))
  await vi.advanceTimersByTimeAsync(45_000)
  expect(quiet.closed).toBe(true)
  expect(h.status.mock.calls.at(-1)?.[0]).toBe('repairing')
  expect(h.invalidateRead).toHaveBeenCalled()
  h.feed.close()
})
it('a stale generation and denied probes cannot open or publish a stream', async () => {
  const h = setup()
  await flush()
  const first = Source.all[0]
  h.current.mockReturnValue(false)
  first.change(2)
  expect(h.publish).toHaveBeenCalledTimes(1)
  expect(first.closed).toBe(true)
  h.feed.close()
  const b = setup()
  await flush()
  b.verify.mockResolvedValue({ ...availability, available: false })
  Source.all.at(-1)!.dispatchEvent(
    new MessageEvent('access_lost', {
      data: JSON.stringify({ protocol_version: '1.0', event: 'access_lost' }),
    })
  )
  await vi.advanceTimersByTimeAsync(7000)
  expect(b.read).toHaveBeenCalledTimes(1)
  expect(b.status).toHaveBeenCalledWith('unavailable')
  b.feed.close()
})

it('revision invalidates selected detail until the latest read arrives and ignores the older HTTP reply', async () => {
  vi.stubGlobal('EventSource', Source)
  let release!: () => void
  const wait = new Promise<void>(resolve => {
    release = resolve
  })
  let revision = 1
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => {
      if (url.includes('/snapshot')) return Response.json(snapshot(1))
      if (url.includes('/responsibilities/' + parentId)) {
        const seq = revision
        if (seq === 1) await wait
        return Response.json(detail(seq))
      }
      throw Error('unexpected read')
    })
  )
  const gate = { availability, owner, current: () => true }
  const { result, unmount } = renderHook(() => useLifecycle(gate, parentId))
  await waitFor(() => expect(Source.all).toHaveLength(1))
  expect(result.current.detail).toBeNull()
  revision = 2
  act(() => Source.all[0].change(2))
  await waitFor(() => expect(result.current.detail?.scope.scope_version).toBe(2))
  await act(async () => {
    release()
    await wait
  })
  expect(result.current.detail?.record.record_version).toBe(3)
  unmount()
  expect(Source.all[0].closed).toBe(true)
})

it('reload resolves an old original receipt with reads only while keeping newer records', async () => {
  sessionStorage.clear()
  const pending = remember(owner, {
    protocol_version: '1.0',
    command_id: commandId,
    command: {
      operation: 'admit',
      request_id: requestId,
      scope: {
        execution_policy: 'tracking_only',
        title: 'draft',
        outcome: 'review',
        completion_criteria: ['read'],
      },
      accept_tracking: true,
    },
  }, epoch)
  vi.stubGlobal('EventSource', Source)
  let release!: () => void
  const wait = new Promise<void>(resolve => {
    release = resolve
  })
  const fetch = vi.fn(async (url: string, _init: RequestInit) => {
    if (url.includes('/commands/' + pending.command_id)) {
      await wait
      return Response.json(receipt(1))
    }
    if (url.includes('/snapshot')) return Response.json(snapshot(4))
    if (url.includes('/availability')) return Response.json(availability)
    throw Error('unexpected route')
  })
  vi.stubGlobal('fetch', fetch)
  const gate = { availability, owner, current: () => true }
  const { result, unmount } = renderHook(() => useLifecycle(gate, null))
  await waitFor(() => expect(result.current.cut?.last_seq).toBe(4))
  await act(async () => {
    release()
    await wait
  })
  await waitFor(() => expect(listPending(owner, epoch)).toEqual([]))
  expect(result.current.cut?.records[0].scope_version).toBe(4)
  expect(fetch.mock.calls.every(args => args[1].method === 'GET')).toBe(true)
  unmount()
})

it('opening briefly between failures does not grant another automatic attempt', async () => {
  const h = setup()
  await flush()
  for (const delay of [1000, 2000, 4000]) {
    const source = Source.all.at(-1)!
    source.dispatchEvent(new Event('open'))
    source.dispatchEvent(new Event('error'))
    await vi.advanceTimersByTimeAsync(delay)
  }
  Source.all.at(-1)!.dispatchEvent(new Event('open'))
  Source.all.at(-1)!.dispatchEvent(new Event('error'))
  await vi.advanceTimersByTimeAsync(60000)
  expect(Source.all).toHaveLength(4)
  expect(h.status.mock.calls.at(-1)?.[0]).toBe('stale')
  h.feed.close()
})

it('source and recovery identity must match before granting access, and logout clears only the previous principal', async () => {
  const auth = {
    enabled: true,
    authenticated: true,
    isAdmin: false,
    userId: 'alice',
    statusAvailable: true,
    loading: false,
    learningPolicy: null,
  }
  updateRecoveryPrincipal(null)
  sessionStorage.clear()
  window.history.replaceState(null, '', '/?dt_workspace=ws_test')
  let release!: () => void
  const wait = new Promise<void>(resolve => {
    release = resolve
  })
  const fetch = vi.fn(async () => {
    await wait
    return Response.json(availability)
  })
  vi.stubGlobal('fetch', fetch)
  const { result, unmount } = renderHook(() => useAvailability(auth))
  expect(result.current.qualified).toBeNull()
  expect(fetch).not.toHaveBeenCalled()
  act(() => updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' }))
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1))
  remember(owner, {
    protocol_version: '1.0',
    command_id: commandId,
    command: {
      operation: 'pause',
      responsibility_id: parentId,
      expected_control_version: 1,
      expected_record_version: 2,
      expected_scope_version: 1,
    },
  }, epoch)
  sessionStorage.setItem('unrelated', 'keep')
  act(() => updateRecoveryPrincipal(null))
  await act(async () => {
    release()
    await wait
  })
  expect(result.current.qualified).toBeNull()
  expect(recoveryPrincipal()).toBeNull()
  expect(listPending(owner, epoch)).toEqual([])
  expect(sessionStorage.getItem('unrelated')).toBe('keep')
  unmount()
  const denied = { ...availability, principal_id: 'bob' }
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json(denied))
  )
  const mismatch = renderHook(() => useAvailability(auth))
  await waitFor(() => expect(mismatch.result.current.status).toBe('unknown'))
  expect(mismatch.result.current.qualified).toBeNull()
  mismatch.unmount()
  updateRecoveryPrincipal(null)
  window.history.replaceState(null, '', '/')
})

function scopedBrowser() {
  sessionStorage.clear()
  window.history.replaceState(null, '', '/?dt_workspace=ws_test')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  vi.stubGlobal('EventSource', Source)
}
function resetBrowser() {
  updateRecoveryPrincipal(null)
  window.history.replaceState(null, '', '/')
}
it('keeps a mounted access check unresolved after an auth transport loss and retries fresh', async () => {
  authSource.invalidateAuthStatusCache()
  scopedBrowser()
  const restoredAuth = { enabled: true, authenticated: true, user_id: 'alice' }
  const authRequests = vi.fn()
    .mockRejectedValueOnce(new TypeError('auth transport lost'))
    .mockResolvedValueOnce(Response.json(restoredAuth))
  const requests = vi.fn(async (path: string) => {
    if (path.includes('/auth/status')) return authRequests()
    if (path.includes('/availability')) return Response.json(availability)
    throw Error('Unexpected responsibility access request')
  })
  vi.stubGlobal('fetch', requests)
  const mounted = renderHook(() => useAvailability(nativeAuth))
  try {
    await waitFor(() => expect(mounted.result.current.qualified).not.toBeNull())
    const previous = mounted.result.current.qualified!
    const saved = remember(owner, {
      protocol_version: '1.0',
      command_id: commandId,
      command: {
        operation: 'pause', responsibility_id: parentId,
        expected_record_version: 2, expected_scope_version: 1, expected_control_version: 1,
      },
    }, epoch)
    await act(async () => { expect(await authSource.fetchAuthStatus({ force: true })).toBeNull() })
    expect(previous.current()).toBe(false)
    expect(mounted.result.current.qualified).toBeNull()
    expect(mounted.result.current.status).toBe('unknown')
    expect(listPending(owner, epoch)).toEqual([saved])
    expect(requests.mock.calls.filter(([path]) => path.includes('/availability'))).toHaveLength(1)
    act(() => mounted.result.current.retry())
    await waitFor(() => expect(mounted.result.current.status).toBe('ready'))
    expect(authRequests).toHaveBeenCalledTimes(2)
    expect(requests.mock.calls.filter(([path]) => path.includes('/availability'))).toHaveLength(2)
    expect(listPending(owner, epoch)).toEqual([saved])
  } finally {
    mounted.unmount()
    authSource.invalidateAuthStatusCache()
    resetBrowser()
  }
})

it('renders and submits a reviewed admission from a fresh authorized HTTP cut while SSE open is withheld', async () => {
  scopedBrowser()
  const posts = vi.fn()
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit) => {
      if (url.includes('/availability')) return Response.json(availability)
      if (url.includes('/snapshot')) return Response.json(snapshot())
      if (init.method === 'POST') {
        posts(JSON.parse(String(init.body)))
        return Response.json({ ...receipt(), command_id: posts.mock.calls[0][0].command_id })
      }
      throw Error('unexpected read')
    })
  )
  const page = render(<ResponsibilitiesPage />)
  try {
    await waitFor(() => expect(Source.all).toHaveLength(1))
    const open = screen.getByRole('button', { name: 'responsibilities.new' })
    expect(open).toBeEnabled()
    fireEvent.click(open)
    for (const [label, value] of [
      ['titleLabel', 'My scope'],
      ['outcomeLabel', 'Outcome'],
      ['criterion', 'Criterion'],
    ]) {
      fireEvent.change(screen.getByLabelText('responsibilities.' + label), { target: { value } })
    }
    fireEvent.click(screen.getByRole('button', { name: 'responsibilities.accept' }))
    await waitFor(() => expect(posts).toHaveBeenCalledTimes(1))
  } finally {
    page.unmount()
    resetBrowser()
  }
})
it.each([true, false])(
  'permits a versioned HTTP control exactly when socket-only repair obtains a valid cut (%s)',
  async success => {
    scopedBrowser()
    let reads = 0
    const post = vi.fn()
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init: RequestInit) => {
        if (url.includes('/availability')) return Response.json(availability)
        if (url.includes('/snapshot')) {
          reads++
          if (reads > 1 && !success) throw Error('offline')
          return Response.json(snapshot(reads))
        }
        if (url.includes('/responsibilities/' + parentId)) return Response.json(detail(reads))
        if (init.method === 'POST') {
          post(JSON.parse(String(init.body)))
          return Response.json(
            {
              protocol_version: '1.0',
              error: { code: 'invalid_request', message: 'Invalid', outcome: 'not_applied' },
            },
            { status: 422 }
          )
        }
        throw Error('unexpected read')
      })
    )
    const gate = { availability, owner, current: () => true }
    const hook = renderHook(() => useLifecycle(gate, parentId))
    try {
      await waitFor(() => expect(hook.result.current.detail).not.toBeNull())
      act(() => Source.all[0].dispatchEvent(new Event('error')))
      await waitFor(() => expect(reads).toBe(2), { timeout: 3000 })
      if (success)
        await waitFor(() => expect(hook.result.current.detail?.scope.scope_version).toBe(2))
      const r = hook.result.current.detail!.record
      await act(() =>
        hook.result.current
          .submit({
            operation: 'pause',
            responsibility_id: parentId,
            expected_record_version: r.record_version,
            expected_scope_version: r.scope_version,
            expected_control_version: r.control_version,
          })
          .then(() => {})
      )
      expect(post).toHaveBeenCalledTimes(success ? 1 : 0)
    } finally {
      hook.unmount()
      resetBrowser()
    }
  }
)
it('manual Retry recovers an initially unavailable mount-only native status without a remount', async () => {
  scopedBrowser()
  updateRecoveryPrincipal(null)
  const failed = {
    ...nativeAuth,
    statusAvailable: false,
    enabled: false,
    authenticated: false,
    userId: null,
  }
  const status = vi.spyOn(authSource, 'fetchAuthStatus').mockImplementation(async () => {
    const fresh = { enabled: true, authenticated: true, user_id: 'alice' }
    updateRecoveryPrincipal(fresh)
    return fresh
  })
  const fetch = vi.fn(async () => Response.json(availability))
  vi.stubGlobal('fetch', fetch)
  const hook = renderHook(() => useAvailability(failed))
  try {
    expect(hook.result.current.qualified).toBeNull()
    await act(async () => hook.result.current.retry())
    await waitFor(() => expect(hook.result.current.qualified?.owner).toEqual(owner))
    expect(status).toHaveBeenCalled()
    expect(fetch).toHaveBeenCalledTimes(1)
  } finally {
    hook.unmount()
    status.mockRestore()
    resetBrowser()
  }
})
it('all three sidebar destinations preserve the verified workspace, including folded rail More', async () => {
  scopedBrowser()
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json(availability))
  )
  const props = { onHomeClick: vi.fn(), onNavigate: vi.fn() }
  const page = render(<SidebarNav {...props} collapsed={false} />)
  try {
    const href = '/responsibilities?dt_workspace=ws_test'
    expect(await screen.findByRole('link', { name: 'responsibilities.title' })).toHaveAttribute(
      'href',
      href
    )
    page.rerender(<SidebarNav {...props} collapsed />)
    expect(screen.getByRole('link', { name: 'responsibilities.title' })).toHaveAttribute(
      'href',
      href
    )
    writeNavLayout({ order: ['/responsibilities'], collapsed: ['/responsibilities'] })
    page.rerender(<SidebarNav key="folded" {...props} collapsed />)
    await waitFor(() =>
      expect(screen.queryByRole('link', { name: 'responsibilities.title' })).toBeNull()
    )
    fireEvent.click(screen.getByRole('button', { name: 'More' }))
    expect(await screen.findByRole('menuitem', { name: 'responsibilities.title' })).toHaveAttribute(
      'href',
      href
    )
  } finally {
    page.unmount()
    localStorage.clear()
    resetBrowser()
  }
})
it('presents the concurrent accepted scope alongside a preserved draft before binding new revision versions', () => {
  const first = detail(),
    latest = detail(2)
  const current = {
    ...latest,
    scope: {
      ...latest.scope,
      title: 'New accepted title',
      outcome: 'Concurrent outcome',
      completion_criteria: ['Concurrent criterion'],
    },
    record: { ...latest.record, title: 'New accepted title' },
  }
  const submit = vi.fn(async () => null)
  const lifecycle = {
    busy: false,
    pending: [],
    notice: null,
    submit,
    retry: vi.fn(),
  } as unknown as Lifecycle
  const props = {
    initial: first,
    availability,
    lifecycle,
    disabled: false,
    onClose: vi.fn(),
    onApplied: vi.fn(),
  }
  const page = render(<ResponsibilityForm {...props} latest={first} />)
  fireEvent.change(screen.getByLabelText('responsibilities.titleLabel'), {
    target: { value: 'My new title' },
  })
  page.rerender(<ResponsibilityForm {...props} latest={current} />)
  const save = screen.getByRole('button', { name: 'responsibilities.saveRevision' })
  expect(save).toBeDisabled()
  for (const text of [
    current.scope.title,
    current.scope.outcome,
    ...current.scope.completion_criteria,
  ])
    expect(screen.getByText(text)).toBeVisible()
  expect(screen.getByLabelText('responsibilities.titleLabel')).toHaveValue('My new title')
  expect(screen.getByLabelText('responsibilities.outcomeLabel')).toHaveValue(first.scope.outcome)
  fireEvent.click(screen.getByRole('button', { name: 'responsibilities.refresh' }))
  expect(submit).not.toHaveBeenCalled()
  expect(save).toBeEnabled()
  fireEvent.click(save)
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({
      operation: 'revise',
      expected_scope_version: 2,
      expected_record_version: 3,
      expected_control_version: 2,
      scope: expect.objectContaining({ title: 'My new title', outcome: first.scope.outcome }),
    }),
    expect.any(Function)
  )
})

it.each([
  { enabled: true, authenticated: true, user_id: 'other' },
  {
    enabled: true,
    authenticated: true,
    user_id: 'alice',
    learning_policy: {
      age_band: 'teen',
      locked_persona: 'locked',
      allowed_capabilities: [],
      default_capability: 'chat',
    },
  },
])(
  'manual auth verification denies a mismatched or policy-limited result before lifecycle reads',
  async fresh => {
    scopedBrowser()
    const failed = {
      ...nativeAuth,
      statusAvailable: false,
      enabled: false,
      authenticated: false,
      userId: null,
    }
    const status = vi.spyOn(authSource, 'fetchAuthStatus').mockResolvedValue(fresh)
    const fetch = vi.fn()
    vi.stubGlobal('fetch', fetch)
    const page = renderHook(() => useAvailability(failed))
    try {
      await waitFor(() => expect(page.result.current.status).toBe('denied'))
      act(() => page.result.current.retry())
      await waitFor(() => expect(status).toHaveBeenCalledTimes(2))
      await waitFor(() => expect(page.result.current.status).toBe('denied'))
      expect(page.result.current.qualified).toBeNull()
      expect(fetch).not.toHaveBeenCalled()
    } finally {
      page.unmount()
      status.mockRestore()
      resetBrowser()
    }
  }
)

it('retains the original while its lookup is missing or its reviewed account is denied', async () => {
  scopedBrowser()
  const admission = {
    operation: 'admit' as const,
    accept_tracking: true as const,
    scope: {
      title: 'Title',
      outcome: 'Goal',
      completion_criteria: ['Done'],
      execution_policy: 'tracking_only' as const,
    },
  }
  const original = remember(owner, {
    protocol_version: '1.0',
    command_id: commandId,
    command: { ...admission, request_id: requestId },
  }, epoch)
  let staleCookie = false
  const lookups: string[] = []
  const fetch = vi.fn(async (path: string, init: RequestInit) => {
    if (path.includes('/snapshot')) return Response.json(snapshot())
    if (path.includes('/commands/' + commandId)) {
      lookups.push(new Headers(init.headers).get('X-Responsibility-Context')!)
      return Response.json(
        {
          protocol_version: '1.0',
          error: {
            code: staleCookie ? 'scope_denied' : 'not_found',
            message: 'Unavailable',
            outcome: staleCookie ? 'unknown' : 'not_applied',
            command_id: commandId,
          },
        },
        { status: staleCookie ? 403 : 404 }
      )
    }
    throw Error('Unexpected request')
  })
  vi.stubGlobal('fetch', fetch)
  const gate = { availability, owner, current: () => true }
  const hook = renderHook(() => useLifecycle(gate, null))
  try {
    await waitFor(() => expect(hook.result.current.admissionPhase).toBe('unknown'))
    expect(listPending(owner, epoch)).toEqual([original])
    await act(async () => {
      await hook.result.current.submit(admission)
    })
    expect(hook.result.current.notice).toBe('pendingLimit')
    // Synthetic cookie change without a local principal-change event.
    staleCookie = true
    await act(async () => {
      await hook.result.current.recover(commandId)
    })
    expect(lookups).toEqual([owner.reviewedContext, owner.reviewedContext])
    expect(hook.result.current.readCurrent).toBe(false)
    expect(listPending(owner, epoch)).toEqual([original])
    expect(fetch.mock.calls.every(([, init]) => init.method === 'GET')).toBe(true)
  } finally {
    hook.unmount()
    resetBrowser()
  }
})
