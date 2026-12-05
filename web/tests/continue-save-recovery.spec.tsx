import React from 'react'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import KeepPlaceButton from '@/features/continue/KeepPlaceButton'
import type { ContinuePlace } from '@/features/continue/model'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }))

const conversation: ContinuePlace = { kind: 'conversation', id: 'chat-a', message_id: 12, branch_id: 15, view: 'companion' }
const exact = { kept: true, kind: 'conversation', id: 'chat-a', href: '/chat/chat-a?branch=15&companion=open&message=12&dt_workspace=study' }
const network = vi.fn<typeof fetch>()
const button = (name: string) => screen.getByRole('button', { name })
const replies = (...items: unknown[]) => Response.json({ items })

beforeEach(() => {
  history.replaceState(null, '', '/chat/chat-a?dt_workspace=study')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  vi.stubGlobal('fetch', network.mockReset())
})
afterEach(() => { cleanup(); updateRecoveryPrincipal(null); vi.unstubAllGlobals() })

it('confirms a lost write acknowledgment only from the exact kept target', async () => {
  network.mockRejectedValueOnce(new DOMException('Timed out', 'TimeoutError')).mockResolvedValueOnce(replies(exact))
  render(<KeepPlaceButton workspace="study" place={conversation} />)
  fireEvent.click(button('continue.keepPlace'))
  expect(await screen.findByText('continue.placeSaved')).toBeVisible()
  expect(network.mock.calls.map(([, options]) => options?.method || 'GET')).toEqual(['PUT', 'GET'])
  expect(screen.getByRole('link', { name: 'continue.deviceLink' })).toBeVisible()
})

it('keeps a missing or changed place unconfirmed and rechecks the original without another write', async () => {
  network.mockResolvedValueOnce(new Response(null, { status: 503 })).mockResolvedValueOnce(replies(
    { ...exact, kept: false }, { ...exact, href: exact.href.replace('branch=15', 'branch=16') },
    { ...exact, href: exact.href.replace('message=12', 'message=11') },
    { ...exact, href: exact.href.replace('dt_workspace=study', 'dt_workspace=other') },
    { ...exact, href: exact.href.replace('companion=open&', '') }, { ...exact, place_changed: true },
  )).mockResolvedValueOnce(replies(exact))
  const lookup = vi.fn(() => conversation)
  render(<KeepPlaceButton workspace="study" place={lookup} />)
  fireEvent.click(button('continue.keepPlace'))
  expect(await screen.findByText('continue.placeUnconfirmed')).toBeVisible()
  expect(screen.queryByRole('link')).toBeNull()
  fireEvent.click(button('studyReview.checkSaved'))
  expect(await screen.findByText('continue.placeSaved')).toBeVisible()
  expect(lookup).toHaveBeenCalledTimes(1)
  expect(network.mock.calls.map(([, options]) => options?.method || 'GET')).toEqual(['PUT', 'GET', 'GET'])
})

it('does not accept another review section or revision', async () => {
  const review: ContinuePlace = { kind: 'review', id: 'a', revision: 2, section: 'practice' }
  const href = '/responsibilities?study_review=a&revision=2&dt_workspace=study&section=practice'
  const row = { ...review, kept: true, href }
  network.mockRejectedValueOnce(new TypeError('Lost response')).mockResolvedValueOnce(replies(
    { ...row, revision: 1 }, { ...row, section: 'recap' }, { ...row, href: href.replace('practice', 'recap') },
  )).mockResolvedValueOnce(replies(row))
  render(<KeepPlaceButton workspace="study" place={review} />)
  fireEvent.click(button('continue.keepPlace'))
  expect(await screen.findByText('continue.placeUnconfirmed')).toBeVisible()
  fireEvent.click(button('studyReview.checkSaved'))
  expect(await screen.findByText('continue.placeSaved')).toBeVisible()
})

it('discards an in-flight confirmation when the account changes', async () => {
  let finish!: (response: Response) => void
  network.mockRejectedValueOnce(new TypeError('Lost response')).mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
  render(<KeepPlaceButton workspace="study" place={conversation} />)
  fireEvent.click(button('continue.keepPlace'))
  await waitFor(() => expect(network).toHaveBeenCalledTimes(2))
  await act(async () => {
    updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'bob' })
    finish(replies(exact))
  })
  expect(screen.queryByText('continue.placeSaved')).toBeNull()
  expect(screen.queryByRole('link')).toBeNull()
})

it('treats an explicit refusal as a failure without reconciling', async () => {
  network.mockResolvedValueOnce(new Response(null, { status: 403 }))
  render(<KeepPlaceButton workspace="study" place={conversation} />)
  fireEvent.click(button('continue.keepPlace'))
  expect(await screen.findByText('continue.placeError')).toBeVisible()
  expect(network).toHaveBeenCalledTimes(1)
})

it('uses a new read signal after the applied PUT actually times out', async () => {
  const deadline = new AbortController()
  const timer = vi.spyOn(AbortSignal, 'timeout').mockReturnValueOnce(deadline.signal)
  network.mockImplementationOnce(async (_input, init) => {
    return new Promise((_resolve, reject) => {
      init?.signal?.addEventListener('abort', () => reject(init.signal?.reason), { once: true })
    })
  }).mockImplementationOnce(async (_input, init) => {
    expect(init?.signal?.aborted).toBe(false)
    return replies(exact)
  })
  try {
    render(<KeepPlaceButton workspace="study" place={conversation} />)
    fireEvent.click(button('continue.keepPlace'))
    await act(async () => deadline.abort(new DOMException('Response missed its deadline', 'TimeoutError')))
    expect(await screen.findByText('continue.placeSaved')).toBeVisible()
    expect(network.mock.calls.map(([, options]) => options?.method || 'GET')).toEqual(['PUT', 'GET'])
  } finally { timer.mockRestore() }
})

it('rechecks a repeated keep without resending and drops that read on workspace change', async () => {
  let finish!: (response: Response) => void
  network.mockRejectedValueOnce(new TypeError('Lost response')).mockResolvedValueOnce(replies())
    .mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
  const screenView = render(<KeepPlaceButton workspace="study" place={conversation} />)
  fireEvent.click(button('continue.keepPlace'))
  expect(await screen.findByText('continue.placeUnconfirmed')).toBeVisible()
  fireEvent.click(button('continue.keepPlace'))
  await waitFor(() => expect(network).toHaveBeenCalledTimes(3))
  expect(network.mock.calls.map(([, options]) => options?.method || 'GET')).toEqual(['PUT', 'GET', 'GET'])
  history.replaceState(null, '', '/chat/chat-a?dt_workspace=other')
  screenView.rerender(<KeepPlaceButton workspace="other" place={conversation} />)
  await act(async () => finish(replies(exact)))
  expect(screen.queryByText('continue.placeSaved')).toBeNull()
  expect(screen.queryByRole('link')).toBeNull()
})
