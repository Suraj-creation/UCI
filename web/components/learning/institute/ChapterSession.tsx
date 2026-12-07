'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { Mic, Pause, Play } from 'lucide-react'
import { useVoiceRecorder } from '@/hooks/useVoiceRecorder'
import { apiFetch, apiUrl } from '@/lib/api'
import { scopedUrl } from '@/lib/workspace-scope'
import {
  instituteRequest,
  type Chapter,
  type Mode,
  type Session,
  type SessionResponse,
  type Subject,
} from './model'
import { Timeline } from './Timeline'
import styles from './institute.module.css'

const modes: [Mode, string][] = [
  ['chat', 'Chat'],
  ['steps', 'Step by step'],
  ['quiet', 'Quiet'],
  ['interactive', 'Interactive'],
]
type ActionArgs = {
  text?: string
  topic_id?: string
  prerequisite_id?: string
  mode?: Mode
  block_id?: string
  check_id?: string
}
export function ChapterSession({
  subject,
  chapter,
  updateSubject,
}: {
  subject: Subject
  chapter: Chapter
  updateSubject: (s: Subject) => void
}) {
  const path = '/subjects/' + subject.id + '/chapters/' + chapter.id
  const [session, setSession] = useState<Session | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [continuous, setContinuous] = useState(false)
  const [draft, setDraft] = useState('')
  const [reload, setReload] = useState(0)
  const owner = useRef<AbortController | null>(null)
  const locked = useRef(false)
  const retry = useRef<{ signature: string; id: string } | null>(null)
  const audio = useRef<HTMLAudioElement | null>(null)
  const recorder = useVoiceRecorder(setDraft, { enabled: session?.mode === 'interactive' })
  const block = session?.blocks[session.block_index] ?? session?.blocks.at(-1)
  const stop = useCallback(() => {
    setContinuous(false)
    audio.current?.pause()
  }, [])
  useEffect(() => {
    const ctrl = new AbortController()
    owner.current = ctrl
    instituteRequest<SessionResponse>(path + '/open', {}, ctrl.signal)
      .then(data => {
        if (!ctrl.signal.aborted) {
          setSession(data.session)
          updateSubject(data.subject)
          setError('')
        }
      })
      .catch(e => {
        if (!ctrl.signal.aborted) setError(e.message)
      })
    const hidden = () => {
      if (document.hidden) stop()
    }
    document.addEventListener('visibilitychange', hidden)
    return () => {
      ctrl.abort()
      audio.current?.pause()
      document.removeEventListener('visibilitychange', hidden)
    }
  }, [path, reload, stop, updateSubject])
  const act = useCallback(
    async (action: string, args: ActionArgs = {}) => {
      const ctrl = owner.current
      if (!ctrl || ctrl.signal.aborted || !session || locked.current) return false
      locked.current = true
      setBusy(true)
      setError('')
      const signature = JSON.stringify([session.revision, action, args])
      const command =
        retry.current?.signature === signature
          ? retry.current
          : { signature, id: crypto.randomUUID() }
      retry.current = command
      try {
        const data = await instituteRequest<SessionResponse>(
          path + '/actions',
          { action, ...args, expected_revision: session.revision, request_id: command.id },
          ctrl.signal
        )
        if (ctrl.signal.aborted) return false
        setSession(data.session)
        updateSubject(data.subject)
        retry.current = null
        return true
      } catch (e) {
        if (!ctrl.signal.aborted) {
          setError((e as Error).message)
          stop()
        }
        return false
      } finally {
        locked.current = false
        if (!ctrl.signal.aborted) setBusy(false)
      }
    },
    [session, path, stop, updateSubject]
  )
  useEffect(() => {
    if (!continuous || busy || !session || session.pending_check) return
    const ctrl = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined
    let src = ''
    const next = () => {
      if (ctrl.signal.aborted || document.hidden) return
      if (session.completed) {
        stop()
        return
      }
      void act('teach')
    }
    const narrate = async () => {
      const res = await apiFetch(apiUrl(scopedUrl('/api/voice/tts')), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: block?.text }),
        signal: ctrl.signal,
      })
      if (!res.ok)
        throw new Error(
          'Speech is unavailable. Configure a speech provider in Settings, or use Step by step.'
        )
      const blob = await res.blob()
      if (ctrl.signal.aborted) return
      src = URL.createObjectURL(blob)
      const player = new Audio(src)
      audio.current = player
      player.onended = next
      player.onerror = () => {
        if (!ctrl.signal.aborted) {
          setError('Audio playback failed.')
          stop()
        }
      }
      await player.play()
    }
    if (block && (session.mode === 'quiet' || session.mode === 'interactive')) {
      void narrate().catch(e => {
        if (!ctrl.signal.aborted) {
          setError(e.message)
          stop()
        }
      })
    } else {
      timer = setTimeout(next, block ? Math.min(60000, Math.max(6000, block.text.length * 65)) : 0)
    }
    return () => {
      ctrl.abort()
      clearTimeout(timer)
      audio.current?.pause()
      audio.current = null
      if (src) URL.revokeObjectURL(src)
    }
  }, [continuous, busy, session, block, act, stop])
  if (!session)
    return (
      <div role="status">
        {error || 'Opening chapter…'}
        {error && <button onClick={() => setReload(v => v + 1)}>Retry</button>}
      </div>
    )
  const waiting = Boolean(session.pending_check)
  const topic = chapter.topics.find(t => t.id === block?.topic_id)
  const prerequisite = topic?.prerequisites.find(p => p.id === block?.prerequisite_id)
  return (
    <div className={styles.stack}>
      <Timeline
        chapter={chapter}
        evidence={session.evidence}
        activeTopic={block?.topic_id}
        busy={busy}
        teach={(topic, id) => {
          stop()
          void act('teach', { topic_id: topic.id, prerequisite_id: id })
        }}
        practise={(topic, id) => {
          stop()
          void act('practice', { topic_id: topic.id, prerequisite_id: id })
        }}
        correct={(topic, id) => {
          stop()
          void act('correct', {
            topic_id: topic.id,
            prerequisite_id: id,
            text: 'I understand this prerequisite.',
          })
        }}
      />
      <div className={styles.modes} aria-label="Chapter mode">
        {modes.map(([id, name]) => (
          <button
            key={id}
            disabled={busy}
            aria-pressed={session.mode === id}
            onClick={() => {
              stop()
              void act('mode', { mode: id })
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <div className={styles.studyGrid}>
        <section className={styles.panel}>
          <div className={styles.heading}>
            <span className={styles.meta}>
              {session.completed
                ? 'Chapter covered'
                : waiting
                  ? 'Practice check'
                  : 'Chapter session'}
            </span>
            {session.blocks.length > 0 && (
              <span>
                {session.block_index + 1} / {session.blocks.length}
              </span>
            )}
          </div>
          <h2>{prerequisite?.title ?? topic?.title ?? chapter.title}</h2>
          <div className={styles.prose}>
            {block?.text || 'Begin the chapter to study the first topic using your core book.'}
          </div>
          {block?.citations.map((c, i) => (
            <details key={i} className={styles.cite}>
              <summary>
                {c.title} · {c.anchor}
              </summary>
              <blockquote>{c.quote}</blockquote>
            </details>
          ))}
          {session.blocks.length > 1 && (
            <label>
              Return to a teaching block
              <select
                disabled={busy}
                value={block?.id}
                onChange={e => {
                  stop()
                  void act('seek', { block_id: e.target.value })
                }}
              >
                {session.blocks.map((b, i) => (
                  <option key={b.id} value={b.id}>
                    Block {i + 1} · {chapter.topics.find(t => t.id === b.topic_id)?.title}
                  </option>
                ))}
              </select>
            </label>
          )}
          <div className={styles.row}>
            {!waiting && !session.completed && (
              <button
                disabled={busy || continuous}
                className={styles.primary}
                onClick={() => void act('teach')}
              >
                {!block ? 'Begin chapter' : 'Next teaching block'}
              </button>
            )}
            {!waiting &&
              (!session.completed ||
                continuous ||
                session.mode === 'quiet' ||
                session.mode === 'interactive') &&
              (continuous ? (
                <button className={styles.secondary} onClick={stop}>
                  <Pause size={15} />
                  Pause
                </button>
              ) : (
                <button
                  className={styles.secondary}
                  disabled={busy}
                  onClick={() => setContinuous(true)}
                >
                  <Play size={15} />
                  {session.completed ? 'Read last block aloud' : 'Continue automatically'}
                </button>
              ))}
            {!waiting && (
              <button
                className={styles.secondary}
                disabled={busy || !block}
                onClick={() => {
                  stop()
                  void act('practice', {
                    topic_id: block?.topic_id,
                    prerequisite_id: block?.prerequisite_id ?? undefined,
                  })
                }}
              >
                Practice
              </button>
            )}
          </div>
          {waiting && (
            <div className={styles.check}>
              <h3>Practice check</h3>
              <p>{session.pending_check?.prompt}</p>
              <div className={styles.stack}>
                {session.pending_check?.choices?.map(choice => (
                  <label key={choice} className={styles.choice}>
                    <input
                      type="radio"
                      name="institute-answer"
                      checked={draft === choice}
                      onChange={() => setDraft(choice)}
                    />
                    {choice}
                  </label>
                ))}
              </div>
              <button
                disabled={busy}
                className={styles.secondary}
                onClick={() => void act('skip', { check_id: session.pending_check?.id })}
              >
                Skip this check
              </button>
            </div>
          )}
          <form
            onSubmit={async e => {
              e.preventDefault()
              stop()
              if (
                await act(waiting ? 'answer' : 'question', {
                  text: draft,
                  block_id: block?.id,
                  check_id: session.pending_check?.id,
                })
              )
                setDraft('')
            }}
          >
            <label>
              {waiting ? 'Your answer' : 'Ask about this chapter'}
              <textarea
                rows={2}
                required
                value={draft}
                maxLength={4000}
                onFocus={stop}
                onChange={e => setDraft(e.target.value)}
              />
            </label>
            <div className={styles.row}>
              <button disabled={busy || !draft.trim()} className={styles.primary}>
                {waiting ? 'Check answer' : 'Ask question'}
              </button>
              {session.mode === 'interactive' && (
                <button
                  type="button"
                  disabled={busy || recorder.state === 'transcribing'}
                  className={styles.secondary}
                  onClick={() => {
                    stop()
                    recorder.toggle()
                  }}
                >
                  <Mic size={15} />
                  {recorder.state === 'recording' ? 'Finish recording' : 'Record question'}
                </button>
              )}
              <button
                type="button"
                className={styles.secondary}
                disabled={busy || !draft.trim() || !block}
                onClick={async () => {
                  stop()
                  if (await act('note', { text: draft, block_id: block?.id })) setDraft('')
                }}
              >
                Save as note
              </button>
            </div>
          </form>
          {busy && <p role="status">Saving chapter progress…</p>}
          {(error || recorder.error) && (
            <p role="alert">
              {error || recorder.error}{' '}
              <button
                className={styles.secondary}
                onClick={() => {
                  stop()
                  setReload(v => v + 1)
                }}
              >
                Reload chapter
              </button>
            </p>
          )}
        </section>
        <aside className={styles.panel}>
          <div className={styles.heading}>
            <h3>Chapter notes</h3>
            {session.notes.length > 0 && (
              <button
                className={styles.secondary}
                onClick={() => {
                  const content = [
                    '# ' + chapter.title,
                    ...session.notes.map(note => {
                      const source =
                        session.blocks.find(b => b.id === note.block_id)?.citations ?? []
                      return (
                        note.text +
                        '\n\n' +
                        source.map(cite => cite.title + ' · ' + cite.anchor).join(', ')
                      )
                    }),
                  ].join('\n\n')
                  const url = URL.createObjectURL(
                    new Blob([content], { type: 'text/markdown;charset=utf-8' })
                  )
                  const link = document.createElement('a')
                  link.href = url
                  link.download = 'chapter-notes.md'
                  link.click()
                  setTimeout(() => URL.revokeObjectURL(url), 1000)
                }}
              >
                Export notes
              </button>
            )}
          </div>
          {session.notes.length ? (
            session.notes.map(n => (
              <p key={n.id} className={styles.prose}>
                {n.text}
              </p>
            ))
          ) : (
            <p className={styles.meta}>Your notes appear here as you study.</p>
          )}
          <h3>Practice evidence</h3>
          {session.evidence
            .filter(e => typeof e.correct === 'boolean')
            .map(e => (
              <p key={e.id}>
                <strong>{e.correct ? 'Correct' : 'Needs review'}</strong> · {e.reason}
              </p>
            ))}
          {session.questions.length > 0 && <h3>Questions</h3>}
          {session.questions.map(q => (
            <details key={q.id}>
              <summary>{q.text}</summary>
              <p className={styles.prose}>{q.answer}</p>
              {q.block_id && (
                <button
                  className={styles.secondary}
                  disabled={busy}
                  onClick={() => {
                    stop()
                    void act('seek', { block_id: q.block_id })
                  }}
                >
                  Return to teaching block
                </button>
              )}
            </details>
          ))}
        </aside>
      </div>
    </div>
  )
}
