import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { PracticeRoutineControls } from '@/features/study-review/PracticeRoutineControls'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const request = vi.fn<typeof globalThis.fetch>()
const sourceRevision = 'a'.repeat(64)
const savedRoutine = {
  id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 1, state: 'active',
  zone: 'UTC', minute_of_day: 1080, grace_minutes: 15, expires_at: 2_000_000_000,
  max_occurrences: 5, pin: { item_id: '8' },
}

beforeEach(() => {
  window.history.replaceState(null, '', '/learning/practice?question=8&dt_workspace=lab')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  request.mockReset()
  vi.stubGlobal('fetch', request)
})

afterEach(() => {
  act(() => updateRecoveryPrincipal(null))
  vi.unstubAllGlobals()
})

it('renders nothing when the current workspace does not have routine access', async () => {
  request.mockResolvedValue(new Response(null, { status: 404 }))
  const { container } = render(<PracticeRoutineControls entryId={8} workspace="lab" />)
  await waitFor(() => expect(request).toHaveBeenCalled())
  expect(container).toBeEmptyDOMElement()
})

it('rechecks the chosen source, requires explicit consent, and pauses the saved revision', async () => {
  request.mockImplementation(async (url, init) => {
    const path = new URL(String(url), 'http://localhost').pathname
    if (path === '/api/study-reviews/routine/source') {
      return Response.json({ practice_entry_id: 8, source_revision: sourceRevision, source_label: 'Which ocean?' })
    }
    if (path === '/api/study-reviews/routine/action') {
      return Response.json({ routine: { ...savedRoutine, revision: 2, state: 'paused' } })
    }
    if (init?.method === 'PUT') return Response.json({ routine: savedRoutine })
    return Response.json({ mode: 'enabled', routine: null })
  })
  render(<PracticeRoutineControls entryId={8} workspace="lab" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Use this Practice question' }))
  const save = await screen.findByRole('button', { name: 'Save weekday routine' })
  expect(save).toBeDisabled()
  expect(request.mock.calls.filter(([, init]) => init?.method === 'PUT')).toHaveLength(0)
  fireEvent.change(screen.getByLabelText('Time zone'), { target: { value: 'UTC' } })
  fireEvent.click(screen.getByRole('checkbox', { name: /Allow AVEN to prepare/ }))
  fireEvent.click(save)
  await screen.findByText('Routine active')
  fireEvent.click(screen.getByRole('button', { name: 'Pause routine' }))
  await screen.findByText('Routine paused')

  const body = (init: RequestInit | undefined) => JSON.parse(String(init?.body))
  const preview = request.mock.calls.find(([url]) => String(url).includes('/routine/source'))
  const configure = request.mock.calls.find(([, init]) => init?.method === 'PUT')
  const pause = request.mock.calls.find(([url]) => String(url).includes('/routine/action'))
  for (const call of [preview, configure, pause]) expect(String(call?.[0])).toContain('dt_workspace=lab')
  expect(body(preview?.[1])).toEqual({ practice_entry_id: 8 })
  expect(body(configure?.[1])).toMatchObject({
    expected_revision: 0, practice_entry_id: 8, source_revision: sourceRevision,
    command_id: expect.any(String), zone: 'UTC', minute_of_day: 1080, max_occurrences: 5,
  })
  expect(body(pause?.[1])).toMatchObject({ expected_revision: 1, action: 'pause' })
})
