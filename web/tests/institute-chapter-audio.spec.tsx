import { act, renderHook, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { useChapterAudio } from '@/components/learning/institute/useChapterAudio'
import { apiFetch } from '@/lib/api'
import {
  openInteractiveVoiceCapture,
  type InteractiveCaptureOptions,
} from '@/lib/interactive-voice-capture'
import { speechPlayback } from '@/lib/speech-playback'

vi.mock('@/lib/api', () => ({ apiFetch: vi.fn(), apiUrl: (path: string) => path }))
vi.mock('@/lib/interactive-voice-capture', () => ({ openInteractiveVoiceCapture: vi.fn() }))

it('routes hands-free questions only while listening and silences capture during playback', async () => {
  let capture: InteractiveCaptureOptions | undefined
  vi.mocked(openInteractiveVoiceCapture).mockImplementation(async options => {
    capture = options
    return {
      stop: vi.fn(),
      settings: {
        sampleRate: 16000,
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    }
  })
  vi.mocked(apiFetch).mockImplementation(async url =>
    String(url).includes('/stt')
      ? Response.json({ text: 'How does that rule work again?' })
      : new Response('test audio', { headers: { 'Content-Type': 'audio/wav' } })
  )
  const claim = vi.spyOn(speechPlayback, 'claim').mockImplementation((_owner, _kind, callbacks) => {
    const controller = new AbortController()
    return {
      signal: controller.signal,
      play: async () => {
        callbacks.onStarted?.()
      },
      stop: () => {
        controller.abort()
        callbacks.onStopped?.()
      },
      pause: vi.fn(),
      resume: async () => {
        callbacks.onStarted?.()
      },
    }
  })
  try {
    const send = vi.fn().mockResolvedValue(true)
    const { result, unmount } = renderHook(() => useChapterAudio(send, false))
    expect(openInteractiveVoiceCapture).not.toHaveBeenCalled()
    await act(() => result.current.arm())
    expect(capture?.onOnset()).toBe(true)
    await act(() => result.current.play('A spoken chapter explanation.'))
    expect(result.current.error).toBe('')
    expect(result.current.audio).toBe('playing')
    expect(capture?.onOnset()).toBe(false)
    act(() => result.current.pause())
    expect(result.current.audio).toBe('paused')
    act(() => result.current.resume())
    expect(result.current.audio).toBe('playing')
    act(() => result.current.stop())
    const clip = new Blob(['test speech'], { type: 'audio/wav' })
    await act(async () => {
      await capture?.onClip(clip)
    })
    await waitFor(() => expect(send).toHaveBeenCalledWith('How does that rule work again?'))
    unmount()
    expect(capture?.signal.aborted).toBe(true)
    await act(async () => {
      await capture?.onClip(clip)
    })
    expect(send).toHaveBeenCalledTimes(1)
  } finally {
    claim.mockRestore()
  }
})
