import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import MemorySection from '@/features/responsibilities/MemorySection'
import { artifactAccessChanged } from '@/features/responsibilities/stream'
import messages from '@/locales/en/app.json'
import {
  availability,
  commandId,
  owner,
  parentId,
  stamp,
  summary,
} from './fixtures/responsibilities'

const i18n = createInstance()
const fetchMock = vi.fn<(url: string, options: RequestInit) => Promise<Response>>()
const view = (reviews: unknown[] = [], artifacts: unknown[] = []) =>
  Response.json({
    responsibility_id: parentId,
    scope_version: 1,
    read_only: false,
    pending_review_cleanup: 0,
    reviews,
    memories: [],
    artifacts,
    next_artifact_offset: null,
  })

function panel(current = () => true) {
  return (
    <I18nextProvider i18n={i18n}>
      <MemorySection
        gate={{ owner, availability, current }}
        record={summary()}
        writeDisabled={false}
      />
    </I18nextProvider>
  )
}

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
  vi.unstubAllGlobals()
})

it('retries the identical memory read after an explicit owner queue refusal', async () => {
  fetchMock
    .mockResolvedValueOnce(Response.json({
      protocol_version: '1.0',
      error: { code: 'queue_full', message: 'Queue full.', outcome: 'not_applied' },
    }, { status: 503 }))
    .mockResolvedValueOnce(view())
  render(panel())
  expect(await screen.findByRole('button', { name: 'Propose a memory' })).toBeEnabled()
  expect(fetchMock.mock.calls.map(([url, options]) => [url, options.method])).toEqual([
    [fetchMock.mock.calls[0][0], 'GET'], [fetchMock.mock.calls[0][0], 'GET'],
  ])
})

it('requires a separate deliberate approval for the exact server review', async () => {
  const digest = 'a'.repeat(64)
  const text = 'Keep the exact   spacing.'
  const preview = {
    review_id: commandId,
    scope_version: 1,
    text,
    digest,
    restricted: false,
    expires_at: null,
    source: null,
    previous_id: null,
    proposed_at: stamp,
  }
  let approved = false
  fetchMock.mockImplementation(async (_url, options) => {
    if (options.method === 'GET') return view(approved ? [] : [preview])
    const original = JSON.parse(String(options.body))
    approved = true
    return Response.json({
      command_id: original.command_id,
      subject_id: commandId,
      committed_at: stamp,
      operation: 'approve',
      duplicate: false,
    })
  })
  render(panel())
  await screen.findByRole('region', { name: 'Governed memory' })
  await screen.findByRole('button', { name: 'Approve memory' })
  expect(screen.getByText(/Keep the exact/).textContent).toBe(text)
  expect(fetchMock.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: 'Approve memory' }))
  await waitFor(() =>
    expect(fetchMock.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1)
  )
  const [path, request] = fetchMock.mock.calls.find(([, init]) => init.method === 'POST')!
  expect(path).toContain('/memory/commands')
  expect(new Headers(request.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)
  expect(JSON.parse(String(request.body)).command).toEqual({
    operation: 'approve',
    review_id: commandId,
    review_digest: digest,
    expected_scope_version: 1,
  })
  expect(await screen.findByText('Memory change confirmed.')).toBeVisible()
})

it('hides private drafts after scope denial', async () => {
  const preview = {
    review_id: commandId,
    scope_version: 1,
    text: 'Private draft to remove from the screen.',
    digest: 'b'.repeat(64),
    restricted: true,
    expires_at: null,
    source: null,
    previous_id: null,
    proposed_at: stamp,
  }
  fetchMock.mockImplementationOnce(async () => view([preview]))
  fetchMock.mockImplementation(async () => Response.json({}, { status: 403 }))
  render(panel())
  expect(await screen.findByText(preview.text)).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Refresh memory' }))
  await waitFor(() => expect(screen.queryByText(preview.text)).toBeNull())
  expect(screen.queryByRole('region', { name: 'Governed memory' })).toBeNull()
})

it('recovers a rejected draft after a lost reply and remount using its content-free command receipt', async () => {
  const preview = {
    review_id: commandId,
    scope_version: 1,
    text: 'Private draft whose response was lost.',
    digest: 'a'.repeat(64),
    restricted: false,
    expires_at: null,
    source: null,
    previous_id: null,
    proposed_at: stamp,
  }
  let committed: { command_id: string } | undefined
  fetchMock.mockImplementation(async (path, options) => {
    if (options.method === 'POST') {
      committed = JSON.parse(String(options.body))
      throw new Error('lost response')
    }
    if (committed && path.includes('/commands/' + committed.command_id)) {
      return Response.json({
        command_id: committed.command_id,
        subject_id: commandId,
        committed_at: stamp,
        operation: 'reject',
        duplicate: false,
      })
    }
    return view(committed ? [] : [preview])
  })
  const first = render(panel())
  fireEvent.click(await screen.findByRole('button', { name: 'Reject proposal' }))
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'Check original result' })).toBeEnabled()
  )
  expect(window.sessionStorage.length).toBe(1)
  const saved = window.sessionStorage.getItem(window.sessionStorage.key(0)!)
  expect(JSON.parse(saved!)).toEqual({
    command_id: committed?.command_id,
    subject_id: commandId,
    operation: 'reject',
  })
  first.unmount()
  render(panel())
  expect(screen.queryByText(preview.text)).toBeNull()
  fireEvent.click(await screen.findByRole('button', { name: 'Check original result' }))
  expect(await screen.findByText('Memory change confirmed.')).toBeVisible()
  expect(fetchMock.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1)
  expect(window.sessionStorage.length).toBe(0)
})

it('keeps the durable disposition and a refresh control when the follow-up read fails', async () => {
  const preview = {
    review_id: commandId,
    scope_version: 1,
    text: 'An approved note.',
    digest: 'a'.repeat(64),
    restricted: false,
    expires_at: null,
    source: null,
    previous_id: null,
    proposed_at: stamp,
  }
  let reloadFailed = false
  fetchMock.mockImplementation(async (_path, options) => {
    if (options.method === 'GET') {
      return reloadFailed ? Response.json({}, { status: 503 }) : view([preview])
    }
    reloadFailed = true
    const original = JSON.parse(String(options.body))
    return Response.json({
      command_id: original.command_id,
      operation: 'approve',
      subject_id: commandId,
      committed_at: stamp,
      duplicate: false,
    })
  })
  render(panel())
  fireEvent.click(await screen.findByRole('button', { name: 'Approve memory' }))
  expect(await screen.findByText('Memory change confirmed.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Refresh memory' })).toBeEnabled()
  expect(screen.queryByText(preview.text)).toBeNull()
})

it('invalidates report access when a lost withdrawal receipt is recovered', async () => {
  const artifact = {
    run_id: commandId,
    name: 'decision_report.md',
    sha256: 'a'.repeat(64),
    bytes: 42,
    scope_version: 1,
    occurrence_id: null,
    notice_id: null,
    published_at: stamp,
    attempt_no: 1,
    checkpoint_sha256: 'b'.repeat(64),
    intact: true,
  }
  let committed: { command_id: string } | undefined
  let refresh!: (response: Response) => void
  fetchMock.mockImplementation(async (path, options) => {
    if (options.method === 'POST') {
      committed = JSON.parse(String(options.body))
      throw new Error('lost response')
    }
    if (committed && path.includes('/commands/' + committed.command_id)) {
      return Response.json({
        command_id: committed.command_id,
        subject_id: commandId,
        committed_at: stamp,
        operation: 'withdraw',
        duplicate: false,
      })
    }
    if (committed)
      return new Promise(resolve => {
        refresh = resolve
      })
    return view([], [{ ...artifact, withdrawn: false }])
  })
  const seen: unknown[] = []
  const listener = (event: Event) => seen.push((event as CustomEvent).detail)
  window.addEventListener(artifactAccessChanged, listener)
  try {
    render(panel())
    fireEvent.click(await screen.findByText('Retained artifacts'))
    fireEvent.click(screen.getByRole('button', { name: 'Withdraw artifact access' }))
    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(refresh).toBeDefined())
    expect(seen).toEqual([])
    refresh(view([], [{ ...artifact, withdrawn: true }]))
    const check = await screen.findByRole('button', { name: 'Check original result' })
    await waitFor(() => expect(check).toBeEnabled())
    fireEvent.click(check)
    await waitFor(() => expect(seen).toEqual([owner.reviewedContext]))
    refresh(view([], [{ ...artifact, withdrawn: true }]))
    expect(await screen.findByText('Memory change confirmed.')).toBeVisible()
    expect(fetchMock.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1)
  } finally {
    window.removeEventListener(artifactAccessChanged, listener)
  }
})

it('matches a recall hit to the authenticated owner ID from availability', async () => {
  fetchMock.mockImplementation(async (_path, options) =>
    options.method === 'GET' ? view() : Response.json({
      memories: [{
        memory_id: commandId, previous_id: null, scope_version: 1, state: 'active',
        text: 'Keep short reading notes.', restricted: false, expires_at: null, source: null,
        basis: 'owner_statement', approved_by: availability.principal_id,
        approved_at: stamp, approval_digest: 'b'.repeat(64),
      }],
    }),
  )
  render(panel())
  fireEvent.change(await screen.findByRole('textbox', { name: 'Search approved memory' }), {
    target: { value: 'short reading' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Recall' }))
  expect(await screen.findByText('Keep short reading notes.')).toBeVisible()
})
