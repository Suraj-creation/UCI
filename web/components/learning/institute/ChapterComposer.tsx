'use client'

import { useRef, useState } from 'react'
import { ArrowUp, CircleStop, Mic, Pause, Play } from 'lucide-react'
import { LearningModePicker, type LearningChoice } from '@/components/chat/home/LearningModePicker'
import type { Mode } from './model'
import type { useChapterAudio } from './useChapterAudio'
import styles from './institute.module.css'

const choices: Record<Mode, LearningChoice> = {
  chat: 'chat',
  steps: 'lesson',
  quiet: 'quiet',
  interactive: 'interactive',
}

const available = { chat: true, lesson: true, quiet: true, interactive: true }

export const chapterModeNames: Record<Mode, string> = {
  chat: 'Chat',
  steps: 'Step by step',
  quiet: 'Quiet',
  interactive: 'Interactive',
}

export function ChapterComposer({
  mode,
  busy,
  playback,
  speech,
  onMode,
  onQuestion,
  onNote,
  label = 'Ask about this part',
  formLabel = 'Chapter composer',
  autoFocus = false,
}: {
  mode: Mode
  busy: boolean
  playback: string
  speech: ReturnType<typeof useChapterAudio>
  onMode: (mode: Mode) => void
  onQuestion: (text: string) => Promise<boolean>
  onNote?: (text: string) => Promise<boolean>
  label?: string
  formLabel?: string
  autoFocus?: boolean
}) {
  const [draft, setDraft] = useState('')
  const form = useRef<HTMLFormElement>(null)
  const field = useRef<HTMLTextAreaElement>(null)
  const audioMode = mode === 'quiet' || mode === 'interactive'
  const listening = speech.voice !== 'off'
  const playing = speech.audio !== 'idle'
  return (
    <form
      ref={form}
      className={styles.composer}
      aria-label={formLabel}
      onSubmit={async event => {
        event.preventDefault()
        const text = draft.trim()
        if (!text || busy) return
        speech.stop()
        if (await onQuestion(text)) setDraft(value => (value.trim() === text ? '' : value))
      }}
    >
      <label className={styles.composerField}>
        <span>{label}</span>
        <textarea
          ref={field}
          data-autofocus={autoFocus || undefined}
          value={draft}
          rows={2}
          maxLength={4000}
          placeholder="Ask a question or work through an example…"
          onChange={event => setDraft(event.target.value)}
          onKeyDown={event => {
            if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return
            event.preventDefault()
            form.current?.requestSubmit()
          }}
        />
      </label>
      <div className={styles.composerBar}>
        <div className={styles.composerMode}>
          <LearningModePicker
            value={choices[mode]}
            available={available}
            disabled={busy}
            onChange={choice => onMode(choice === 'lesson' ? 'steps' : choice)}
          />
          <span className={styles.meta}>{chapterModeNames[mode]}</span>
        </div>
        <div className={styles.composerActions}>
          {onNote && !audioMode && (
            <button
              type="button"
              disabled={busy || !draft.trim()}
              className={styles.noteAction}
              onClick={async () => {
                const text = draft.trim()
                if (await onNote(text)) setDraft(value => (value.trim() === text ? '' : value))
              }}
            >
              Save note
            </button>
          )}
          <button
            className={styles.send}
            disabled={busy || !draft.trim()}
            aria-label="Send question"
          >
            <ArrowUp size={19} />
          </button>
        </div>
      </div>
      {audioMode && (
        <div
          className={styles.audioControls}
          aria-label={mode === 'quiet' ? 'Quiet controls' : 'Interactive controls'}
        >
          {playing && (
            <>
              <button
                type="button"
                className={styles.secondary}
                disabled={speech.audio === 'loading'}
                onClick={speech.audio === 'paused' ? speech.resume : speech.pause}
              >
                {speech.audio === 'paused' ? <Play size={15} /> : <Pause size={15} />}
                {speech.audio === 'paused' ? 'Resume' : 'Pause'}
              </button>
              <button type="button" className={styles.secondary} onClick={speech.stop}>
                <CircleStop size={15} /> Stop
              </button>
            </>
          )}
          {!playing && (
            <button
              type="button"
              className={styles.secondary}
              disabled={busy || !playback}
              onClick={() => void speech.play(playback)}
            >
              <Play size={15} /> Listen
            </button>
          )}
          {mode === 'interactive' && (
            <button
              type="button"
              className={styles.secondary}
              aria-pressed={listening}
              disabled={busy && !listening}
              onClick={() => (listening ? speech.disarm() : void speech.arm())}
            >
              <Mic size={15} /> {listening ? 'Disable listening' : 'Enable listening'}
            </button>
          )}
          <span className={styles.meta} role="status">
            {speech.audio === 'loading'
              ? 'Preparing audio…'
              : speech.voice === 'permission'
                ? 'Waiting for microphone permission…'
                : speech.voice === 'transcribing'
                  ? 'Transcribing…'
                  : speech.voice === 'answering'
                    ? 'Waiting for the tutor…'
                    : speech.audio === 'playing'
                      ? 'Playing explanation'
                      : listening
                        ? 'Listening for a question'
                        : 'Microphone off'}
          </span>
        </div>
      )}
      {audioMode && speech.error && (
        <p className={styles.meta} role="alert">
          {speech.error}
        </p>
      )}
      {mode === 'interactive' && speech.transcript && (
        <button
          type="button"
          className={styles.secondary}
          onClick={() => {
            setDraft(value =>
              [value.trim(), speech.transcript].filter(Boolean).join('\n').slice(0, 4000)
            )
            speech.clearTranscript()
            field.current?.focus()
          }}
        >
          Edit recognized question
        </button>
      )}
    </form>
  )
}
