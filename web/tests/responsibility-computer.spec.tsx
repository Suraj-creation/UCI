import '@testing-library/jest-dom/vitest'
import { webcrypto } from 'node:crypto'
import type { ComponentProps } from 'react'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import ComputerSection from '@/features/responsibilities/ComputerSection'
import messages from '@/locales/en/app.json'
import {
  availability,
  owner,
  parentId,
  requestId,
  stamp,
  summary,
} from './fixtures/responsibilities'

const i18n = createInstance()
const fetchMock = vi.fn<(url: string, options: RequestInit) => Promise<Response>>()
const gate = { availability, owner, current: () => true }
const runId = requestId
const agentRun = {
  run_id: runId,
  revision: 1,
  status: 'executing',
  mode: 'agent',
  stage: 'opened',
  in_flight: null,
  draft: null,
  window: null,
  reason: null,
  created_at: stamp,
  updated_at: stamp,
  expires_at: '2099-01-01T00:00:00Z',
  artifact: null,
  events: [{ sequence: 1, status: 'executing', stage: 'opened', action: 'open', at: stamp }],
}
const ownerRun = {
  ...agentRun,
  revision: 3,
  status: 'owner_control',
  mode: 'owner',
  stage: 'blank',
}
const qualification = '1'.repeat(64)
const view = (run: object | null, scope = 1, readOnly = false, available = true, sessionControl: object | null = null) =>
  Response.json({
    responsibility_id: parentId,
    scope_version: scope,
    control_version: scope,
    read_only: readOnly,
    session_control: sessionControl,
    can_start: run === null && !readOnly && available,
    start_blocked: readOnly ? 'read_only' : !available ? 'computer_runtime_unavailable' : run === null ? null : 'computer_busy',
    missing_capabilities: [],
    runtime: {
      runtime_id: 'windows_appcontainer_worksheet',
      browser_version: '143.0.7499.4',
      windows_build: 26200,
      image_sha256: '2'.repeat(64),
      policy_version: 'closed_worksheet_v1',
      network_policy: 'sealed_fixture',
      qualified_capabilities: [
        'browser_semantic', 'scoped_files', 'owner_takeover', 'stop_witness', 'same_host_recovery', 'artifact_export',
      ],
      qualification,
      available,
    },
    previous_reports: [],
    run,
  })
const receipt = (command_id: string, operation: string) =>
  Response.json({
    command_id,
    operation,
    run_id: operation === 'start' ? command_id : runId,
    duplicate: false,
    committed_at: stamp,
  })

function panel(props: Partial<ComponentProps<typeof ComputerSection>> = {}) {
  return (
    <I18nextProvider i18n={i18n}>
      <ComputerSection gate={gate} record={summary()} writeDisabled={false} {...props} />
    </I18nextProvider>
  )
}

const posted = ({ body }: RequestInit) => JSON.parse(String(body))
const posts = () => fetchMock.mock.calls.filter(([, request]) => request.method === 'POST')
const button = (name: string) => screen.getByRole('button', { name })
const findButton = (name: string) => screen.findByRole('button', { name })
const region = () => screen.queryByRole('region', { name: 'Computer supervision' })
const version = { expected_scope_version: 1, expected_control_version: 1 }

beforeEach(async () => {
  await i18n.init({
    lng: 'en',
    defaultNS: 'app',
    keySeparator: false,
    interpolation: { escapeValue: false },
    resources: { en: { app: messages } },
  })
  fetchMock.mockReset()
  window.sessionStorage.clear()
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

it('hides the panel and stops polling on an unsupported store', async () => {
  vi.useFakeTimers()
  fetchMock.mockImplementation(async () => new Response(null, { status: 404 }))
  render(panel())
  await act(async () => vi.advanceTimersByTimeAsync(30_000))
  expect(fetchMock).toHaveBeenCalledTimes(1)
  expect(region()).toBeNull()
})

it('keeps the confirmed controller in contact when status reads are busy, and stops on scope loss', async () => {
  vi.useFakeTimers()
  const intervalId = parentId
  let runtimeReads = 0
  fetchMock.mockImplementation(async (path, request) => {
    if (path.includes('/control-heartbeat')) {
      expect(posted(request)).toEqual({ run_id: runId, interval_id: intervalId })
      return new Response(null, { status: 204 })
    }
    return ++runtimeReads === 1
      ? view(ownerRun, 1, false, true, { role: 'controller', interval_id: intervalId })
      : new Response(null, { status: 503 })
  })
  const screenTree = render(panel())
  await act(async () => vi.advanceTimersByTimeAsync(13_000))
  expect(posts()).toHaveLength(4)
  expect(runtimeReads).toBeGreaterThan(1)

  screenTree.rerender(panel({ gate: { ...gate, current: () => false } }))
  await act(async () => vi.advanceTimersByTimeAsync(20_000))
  expect(posts()).toHaveLength(4)
})

it('hides the previous worksheet as soon as a heartbeat confirms access was withdrawn', async () => {
  vi.useFakeTimers()
  let replyToHeartbeat: (reply: Response) => void = () => { throw new Error('Expected a pending heartbeat') }
  fetchMock.mockImplementation(async (path) => {
    if (path.includes('/control-heartbeat')) {
      return new Promise<Response>(resolve => { replyToHeartbeat = resolve })
    }
    return view({ ...ownerRun, draft: 'Private draft' }, 1, false, true, { role: 'controller', interval_id: parentId })
  })
  render(panel())
  await act(async () => vi.advanceTimersByTimeAsync(0))
  expect(screen.getByDisplayValue('Private draft')).toBeVisible()
  await act(async () => { replyToHeartbeat(new Response(null, { status: 403 })) })
  expect(region()).toBeNull()
  expect(screen.queryByDisplayValue('Private draft')).toBeNull()
  await act(async () => vi.advanceTimersByTimeAsync(20_000))
  expect(fetchMock).toHaveBeenCalledTimes(2)
})

it('waits for confirmed takeover and generates only after the server saves the fixture form', async () => {
  vi.useFakeTimers()
  const tick = (ms = 0) => act(async () => vi.advanceTimersByTimeAsync(ms))
  let run: object = agentRun
  fetchMock.mockImplementation(async (_path, request) => {
    if (request.method === 'GET') return view(run)
    const { command_id, command } = posted(request)
    if (command.operation === 'takeover') run = { ...agentRun, status: 'stopping', reason: 'owner_takeover' }
    if (command.operation === 'fill')
      run = {
        ...ownerRun,
        revision: 4,
        stage: 'filled',
        draft: command.draft,
        window: command.window,
      }
    if (command.operation === 'generate')
      run = { ...ownerRun, revision: 5, status: 'completed', stage: 'generated' }
    return receipt(command_id, command.operation)
  })
  render(panel())
  await tick()
  const takeOver = button('Take over')
  takeOver.focus()
  fireEvent.click(takeOver)
  await tick()
  expect(screen.getByText('Takeover request saved.')).toBeVisible()
  expect(screen.getByText('Stopping')).toBeVisible()
  expect(screen.getByText('The runtime is still confirming that computer input has stopped.')).toBeVisible()
  expect(screen.queryByLabelText('Report draft')).toBeNull()
  expect(screen.queryByText('Owner control confirmed')).toBeNull()
  expect(takeOver).not.toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Computer supervision' })).toHaveFocus()
  const [path, takeover] = posts()[0]
  expect(path).toBe(
    '/api/responsibilities/v1/responsibilities/' +
      parentId +
      '/computer/commands?dt_workspace=ws_test'
  )
  expect(takeover).toMatchObject({
    credentials: 'include',
    mode: 'same-origin',
    redirect: 'error',
    cache: 'no-store',
  })
  expect(new Headers(takeover.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)

  run = ownerRun
  await tick(2_000)
  const draft = screen.getByLabelText('Report draft')
  expect(screen.getByText('Owner control confirmed')).toBeVisible()
  expect(screen.queryByText('The runtime is still confirming that computer input has stopped.')).toBeNull()
  expect(draft).toHaveValue('North reading room')
  expect(screen.getByLabelText('Reading window')).toHaveValue('morning')
  fireEvent.change(draft, { target: { value: 'Invalid / draft' } })
  expect(button('Save form')).toBeDisabled()
  fireEvent.change(draft, { target: { value: 'Chapter 8  - notes.' } })
  fireEvent.change(screen.getByLabelText('Reading window'), { target: { value: 'afternoon' } })
  fireEvent.click(button('Save form'))
  await tick()
  fireEvent.click(button('Generate report'))
  await tick()
  expect(screen.getByText('Completed')).toBeVisible()
  expect(posts().map(([, request]) => posted(request).command)).toEqual([
    { ...version, operation: 'takeover', run_id: runId },
    {
      ...version,
      operation: 'fill',
      run_id: runId,
      expected_revision: 3,
      draft: 'Chapter 8  - notes.',
      window: 'afternoon',
    },
    { ...version, operation: 'generate', run_id: runId, expected_revision: 4 },
  ])
})

it('stores only recovery identifiers before sending and checks a lost reply without reposting', async () => {
  let committedId = ''
  let receiptAvailable = false
  let savedAtPost: string | null = null
  fetchMock.mockImplementation(async (path, request) => {
    if (request.method === 'POST') {
      committedId = posted(request).command_id
      savedAtPost = window.sessionStorage.getItem(window.sessionStorage.key(0)!)
      throw Error('response lost')
    }
    if (path.includes('/commands/')) {
      return receiptAvailable ? receipt(committedId, 'fill') : new Response(null, { status: 404 })
    }
    return view(ownerRun)
  })
  const mounted = render(panel())
  fireEvent.change(await screen.findByLabelText('Report draft'), {
    target: { value: 'Private draft' },
  })
  fireEvent.change(screen.getByLabelText('Reading window'), { target: { value: 'morning' } })
  fireEvent.click(button('Save form'))
  expect(await findButton('Check original receipt')).toBeEnabled()
  expect(JSON.parse(savedAtPost!)).toEqual({
    command_id: committedId,
    operation: 'fill',
    run_id: runId,
  })
  expect(
    fetchMock.mock.calls.filter(([path]) => path.includes('/commands/' + committedId))
  ).toHaveLength(1)
  expect(button('Save form')).toBeDisabled()
  mounted.unmount()

  receiptAvailable = true
  render(panel())
  fireEvent.click(await findButton('Check original receipt'))
  expect(await screen.findByText('Command confirmed.')).toBeVisible()
  expect(window.sessionStorage.length).toBe(0)
  expect(posts()).toHaveLength(1)
})

it('aborts the old workspace read and revalidates the new parent scope', async () => {
  let releaseOldView!: (value: Response) => void
  const oldRead = new Promise<Response>(resolve => {
    releaseOldView = resolve
  })
  fetchMock.mockReturnValueOnce(oldRead)
  fetchMock.mockImplementation(async () => view({ ...ownerRun, draft: 'Old scope draft' }))
  const mounted = render(panel())
  const oldSignal = fetchMock.mock.calls[0][1].signal
  mounted.rerender(
    panel({ gate: { ...gate, owner: { ...owner, workspace: 'other' } }, record: summary(2) })
  )
  await act(async () => releaseOldView(view({ ...ownerRun, draft: 'Old workspace draft' })))
  expect(oldSignal?.aborted).toBe(true)
  expect(fetchMock.mock.calls[1][0]).toContain('dt_workspace=other')
  expect(screen.queryByLabelText('Report draft')).toBeNull()
  fetchMock.mockImplementation(async (_path, request) =>
    request.method === 'POST' ? receipt(posted(request).command_id, 'start') : view(null, 2)
  )
  fireEvent.click(button('Refresh run'))
  fireEvent.click(await findButton('Start sandbox run'))
  expect(posted(posts()[0][1]).command).toEqual({
    operation: 'start',
    expected_runtime: qualification,
    expected_scope_version: 2,
    expected_control_version: 2,
  })
  expect(await screen.findByText('Command confirmed.')).toBeVisible()
})

it('refreshes on a computer change event and hides on native account invalidation', async () => {
  let current = true
  fetchMock.mockImplementation(async () => view(null))
  render(panel({ gate: { ...gate, current: () => current } }))
  expect(await findButton('Start sandbox run')).toBeEnabled()
  fetchMock.mockImplementation(async () =>
    view({ ...ownerRun, status: 'executing', in_flight: 'fill' })
  )
  act(() => window.dispatchEvent(new Event('deeptutor:responsibility-computer-changed')))
  expect(await screen.findByText('Owner-requested step')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Take over' })).toBeNull()
  expect(screen.queryByLabelText('Report draft')).toBeNull()
  act(() => {
    current = false
    window.dispatchEvent(new Event('deeptutor:recovery-principal-changed'))
  })
  expect(region()).toBeNull()
})

it('discards an invalidated poll and keeps the unsaved draft within the same holder', async () => {
  let release!: (value: Response) => void
  let revalidate!: (value: Response) => void
  fetchMock
    .mockResolvedValueOnce(view(ownerRun))
    .mockReturnValueOnce(new Promise(resolve => { release = resolve }))
    .mockReturnValueOnce(new Promise(resolve => { revalidate = resolve }))
    .mockImplementation(async () => view(ownerRun))
  render(panel())
  const input = await screen.findByLabelText('Report draft')
  input.focus()
  fireEvent.change(input, { target: { value: 'My unsaved room' } })
  const change = () => window.dispatchEvent(new Event('deeptutor:responsibility-computer-changed'))
  act(change)
  act(change)
  await act(async () => release(view({ ...agentRun, status: 'executing' })))
  expect(fetchMock).toHaveBeenCalledTimes(3)
  expect(screen.queryByRole('button', { name: 'Take over' })).toBeNull()
  expect(button('Save form')).toBeDisabled()
  expect(input).toHaveValue('My unsaved room')
  expect(input).toHaveFocus()
  await act(async () => revalidate(view(ownerRun)))
  expect(button('Save form')).toBeEnabled()
  expect(input).toHaveFocus()
  expect(input).toHaveValue('My unsaved room')
})

it('blocks submission when the browser cannot persist a recovery identifier', async () => {
  fetchMock.mockImplementation(async () => view(null))
  render(panel())
  const start = await findButton('Start sandbox run')
  vi.spyOn(window.sessionStorage, 'setItem').mockImplementationOnce(() => {
    throw Error('storage full')
  })
  fireEvent.click(start)
  expect(await screen.findByText('Command recovery storage is unavailable.')).toBeVisible()
  expect(start).toBeDisabled()
  expect(posts()).toHaveLength(0)
  fireEvent.click(button('Refresh run'))
  expect(await findButton('Start sandbox run')).toBeEnabled()
})

it('offers explicit cleanup through cancel only in a writable view', async () => {
  let readOnly = true
  const run = { ...agentRun, status: 'cleanup_required' }
  fetchMock.mockImplementation(async (_path, request) => {
    if (request.method === 'GET') return view(run, 1, readOnly)
    return receipt(posted(request).command_id, 'cancel')
  })
  render(panel())
  expect(await screen.findByText('Cleanup required')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Retry cleanup and cancel run' })).toBeNull()
  readOnly = false
  fireEvent.click(button('Refresh run'))
  const cleanup = await findButton('Retry cleanup and cancel run')
  expect(cleanup).toHaveAccessibleDescription(/cancels this run once cleanup is confirmed/i)
  fireEvent.click(cleanup)
  expect(await screen.findByText('Cancellation request saved.')).toBeVisible()
  expect(posted(posts()[0][1]).command).toEqual({ ...version, operation: 'cancel', run_id: runId })
})

it('shows confirmed cleanup witnesses and recovers a lost cancellation response by its original ID', async () => {
  let run = { ...agentRun, status: 'cleanup_required', reason: 'profile_cleanup_unconfirmed' }
  let cancelId = ''
  let receiptAvailable = false
  fetchMock.mockImplementation(async (path, request) => {
    if (request.method === 'POST') {
      const { command_id, command } = posted(request)
      expect(command.operation).toBe('cancel')
      cancelId = command_id
      run = { ...run, status: 'stopping', reason: 'cleanup_retry_in_progress' }
      throw Error('cleanup response lost')
    }
    if (path.includes('/commands/')) {
      expect(path).toContain('/commands/' + cancelId + '?')
      return receiptAvailable ? receipt(cancelId, 'cancel') : new Response(null, { status: 503 })
    }
    return view(run)
  })
  render(panel())
  expect(await screen.findByText(/Job stop and scratch cleanup confirmed/i)).toBeVisible()
  expect(screen.getByText(/Profile cleanup is unconfirmed/i)).toBeVisible()
  expect(screen.queryByLabelText('Report draft')).toBeNull()
  const retry = button('Retry cleanup and cancel run')
  retry.focus()
  fireEvent.click(retry)
  const refresh = button('Refresh run')
  refresh.focus()
  expect(await screen.findByText('Cleanup retry in progress')).toBeVisible()
  expect(retry).not.toBeInTheDocument()
  expect(refresh).toHaveFocus()
  const lookup = await findButton('Check cancellation receipt')
  expect(screen.queryByLabelText('Report draft')).toBeNull()
  expect(screen.queryByText('Owner control confirmed')).toBeNull()
  run = { ...run, status: 'cancelled', reason: 'owner_cancelled' }
  receiptAvailable = true
  fireEvent.click(lookup)
  expect(await screen.findByText('Cancellation request saved.')).toBeVisible()
  expect(await screen.findByText('Cancelled', { exact: true })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Check cancellation receipt' })).toBeNull()
  expect(posts()).toHaveLength(1)
})

it('verifies downloaded bytes and withdraws access through the reviewed run command', async () => {
  vi.stubGlobal('crypto', webcrypto)
  const sha256 = '2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824'
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
  vi.stubGlobal(
    'URL',
    class extends URL {
      static createObjectURL = vi.fn(() => 'blob:report')
      static revokeObjectURL = vi.fn()
    }
  )
  let artifact: object | null = { name: 'reading-report.txt', sha256, bytes: 5 }
  let body = 'wrong'
  fetchMock.mockImplementation(async (path, request) => {
    if (request.method === 'POST') {
      artifact = null
      return receipt(posted(request).command_id, 'withdraw')
    }
    if (path.includes('/artifact?'))
      return new Response(body, {
        headers: {
          ETag: '"' + sha256 + '"',
          'Content-Length': String(body.length),
          'Content-Disposition': 'attachment; filename="reading-report.txt"',
        },
      })
    return view({ ...ownerRun, status: 'completed', stage: 'generated', artifact })
  })
  render(panel())
  fireEvent.click(await findButton('Download report'))
  expect(await screen.findByText('The report could not be verified or downloaded.')).toBeVisible()
  expect(click).not.toHaveBeenCalled()
  body = 'hello'
  fireEvent.click(await findButton('Download report'))
  await waitFor(() => expect(click).toHaveBeenCalledTimes(1))
  expect(fetchMock.mock.calls.find(([path]) => path.includes('/artifact?'))?.[0]).toContain(
    '/computer/runs/' + runId + '/artifact?dt_workspace=ws_test'
  )
  fireEvent.click(button('Withdraw report access'))
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Download report' })).toBeNull())
  expect(posted(posts()[0][1]).command).toEqual({
    ...version,
    operation: 'withdraw',
    run_id: runId,
  })
})

it('keeps cancellation available when a takeover has no original receipt', async () => {
  let run: object = agentRun
  fetchMock.mockImplementation(async (path, request) => {
    if (request.method === 'GET') {
      return path.includes('/commands/') ? new Response(null, { status: 503 }) : view(run)
    }
    const { command_id, command } = posted(request)
    if (command.operation === 'takeover') throw Error('response lost before dispatch')
    expect(command.operation).toBe('cancel')
    run = { ...agentRun, status: 'cancelled', revision: 3, reason: 'owner_cancelled' }
    return receipt(command_id, 'cancel')
  })
  render(panel())
  fireEvent.click(await findButton('Take over'))
  expect(await findButton('Check original receipt')).toBeVisible()
  expect(screen.getByText('The takeover result is unknown. Check the original receipt.')).toBeVisible()
  await waitFor(() => expect(button('Cancel run')).toBeEnabled())
  fireEvent.click(button('Cancel run'))
  expect(await screen.findByText('Cancelled', { exact: true })).toBeVisible()
  expect(posts()).toHaveLength(2)
  expect(button('Check original receipt')).toBeVisible()
})

it('keeps artifact withdrawal when the image is unavailable and ignores an invalidated download error', async () => {
  let failDownload!: (response: Response) => void
  let artifact: object | null = { name: 'reading-report.txt', sha256: 'a'.repeat(64), bytes: 5 }
  fetchMock.mockImplementation(async (path, request) => {
    if (path.includes('/artifact?')) return new Promise(resolve => { failDownload = resolve })
    if (request.method === 'POST') {
      artifact = null
      return receipt(posted(request).command_id, 'withdraw')
    }
    return view({ ...ownerRun, status: 'completed', stage: 'generated', artifact }, 1, false, false)
  })
  render(panel())
  fireEvent.click(await findButton('Download report'))
  await act(async () => window.dispatchEvent(new Event('deeptutor:responsibility-computer-changed')))
  await act(async () => failDownload(new Response(null, { status: 403 })))
  expect(region()).toBeVisible()
  expect(screen.queryByText('The report could not be verified or downloaded.')).toBeNull()
  fireEvent.click(button('Withdraw report access'))
  expect(await screen.findByText('Command confirmed.')).toBeVisible()
  expect(posts()).toHaveLength(1)
  expect(posted(posts()[0][1]).command.operation).toBe('withdraw')
})

it('can request a protected stop during a lost forward command and look up both receipts', async () => {
  let loseTakeover!: () => void
  fetchMock.mockImplementation(async (path, request) => {
    if (request.method === 'GET')
      return path.includes('/commands/') ? new Response(null, { status: 503 }) : view(agentRun)
    if (posted(request).command.operation === 'takeover')
      await new Promise<void>(resolve => { loseTakeover = resolve })
    throw Error('response lost')
  })
  render(panel())
  fireEvent.click(await findButton('Take over'))
  expect(button('Cancel run')).toBeEnabled()
  fireEvent.click(button('Cancel run'))
  await act(async () => loseTakeover())
  expect(await findButton('Check original receipt')).toBeEnabled()
  expect(await findButton('Check cancellation receipt')).toBeEnabled()
  expect(posts()).toHaveLength(2)
})
