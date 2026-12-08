'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { apiFetch, apiUrl } from '@/lib/api'
import { openInteractiveVoiceCapture } from '@/lib/interactive-voice-capture'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { speechPlayback, type SpeechLease } from '@/lib/speech-playback'
import { scopedUrl } from '@/lib/workspace-scope'

export function useChapterAudio(onQuestion: (text: string) => Promise<boolean>, busy: boolean) {
  const lease = useRef<SpeechLease | null>(null)
  const microphone = useRef<AbortController | null>(null)
  const [audio, setAudio] = useState<'idle' | 'loading' | 'playing' | 'paused'>('idle')
  const [voice, setVoice] = useState<
    'off' | 'permission' | 'listening' | 'transcribing' | 'answering'
  >('off')
  const [error, setError] = useState('')
  const [transcript, setTranscript] = useState('')
  const latest = useRef({ onQuestion, busy })
  latest.current = { onQuestion, busy }

  const stop = useCallback(() => {
    lease.current?.stop()
  }, [])
  const disarm = useCallback(() => {
    microphone.current?.abort()
    microphone.current = null
    setVoice('off')
  }, [])

  useEffect(() => {
    const reset = () => {
      stop()
      disarm()
    }
    const hidden = () => {
      if (document.hidden) reset()
    }
    document.addEventListener('visibilitychange', hidden)
    window.addEventListener('pagehide', reset)
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, reset)
    return () => {
      reset()
      document.removeEventListener('visibilitychange', hidden)
      window.removeEventListener('pagehide', reset)
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, reset)
    }
  }, [stop, disarm])

  const play = useCallback(
    async (text: string, onEnd?: () => void) => {
      if (!text.trim() || document.hidden) return
      stop()
      setError('')
      const reset = () => {
        lease.current = null
        setAudio('idle')
      }
      const next = speechPlayback.claim(lease, 'teaching', {
        onStarted: () => setAudio('playing'),
        onEnded: coverage => {
          reset()
          if (coverage === 'whole') onEnd?.()
        },
        onStopped: reset,
        onError: reason => {
          reset()
          setError(
            reason === 'autoplay_blocked'
              ? 'Your browser blocked audio. Select Listen to try again.'
              : 'Audio playback failed. Check your speech settings.'
          )
        },
      })
      if (!next) return
      lease.current = next
      setAudio('loading')
      try {
        const response = await apiFetch(apiUrl(scopedUrl('/api/voice/tts')), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text }),
          signal: next.signal,
        })
        if (!response.ok) throw new Error('Speech playback is unavailable. Check Settings → Voice.')
        const audioFile = await response.blob()
        if (!audioFile.size) throw new Error('The speech provider returned empty audio.')
        await next.play(audioFile)
      } catch (error) {
        if (next.signal.aborted) return
        next.stop()
        setError((error as Error).message)
      }
    },
    [stop]
  )

  const arm = async () => {
    if (microphone.current || document.hidden) return
    const controller = new AbortController()
    microphone.current = controller
    setError('')
    setVoice('permission')
    let routing = false
    const fail = (message: string) => {
      if (controller.signal.aborted) return
      disarm()
      setError(message)
    }
    try {
      await openInteractiveVoiceCapture({
        signal: controller.signal,
        onOnset: () => !lease.current && !latest.current.busy && !routing,
        onDiscard: () => {},
        onFailure: code =>
          fail(
            code === 'capture_backgrounded'
              ? 'Listening stopped when this tab lost focus.'
              : 'The microphone stopped. Enable listening to try again.'
          ),
        onClip: async clip => {
          if (controller.signal.aborted || lease.current || latest.current.busy || routing) return
          routing = true
          setVoice('transcribing')
          try {
            const form = new FormData()
            form.append('file', clip, 'question.wav')
            const response = await apiFetch(apiUrl(scopedUrl('/api/voice/stt')), {
              method: 'POST',
              body: form,
              signal: controller.signal,
            })
            if (!response.ok)
              throw new Error('Transcription is unavailable. Check Settings → Voice.')
            const result = await response.json()
            if (controller.signal.aborted) return
            const text = typeof result.text === 'string' ? result.text.trim() : ''
            if (!text) {
              setError('No speech was recognized. Try again or type your question.')
              return
            }
            setError('')
            setVoice('answering')
            if (!(await latest.current.onQuestion(text)) && !controller.signal.aborted)
              setTranscript(text)
          } catch (error) {
            fail((error as Error).message)
          } finally {
            routing = false
            if (!controller.signal.aborted) setVoice('listening')
          }
        },
      })
      if (!controller.signal.aborted) setVoice('listening')
    } catch {
      fail('Could not start the microphone. Check browser permission or type your question.')
    }
  }

  return {
    audio,
    voice,
    error,
    transcript,
    clearTranscript: () => setTranscript(''),
    clearError: () => setError(''),
    play,
    stop,
    arm,
    disarm,
    pause: () => {
      lease.current?.pause()
      if (lease.current) setAudio('paused')
    },
    resume: () => void lease.current?.resume(),
  }
}
