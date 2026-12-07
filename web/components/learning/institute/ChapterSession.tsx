'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowRight, ListChecks, Mic, Pause, Play } from 'lucide-react'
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
import { ChapterNotes } from './ChapterNotes'
import InlineMarkdown from '@/components/common/InlineMarkdown'
import { LessonText } from './LessonText'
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
  const [focus, setFocus] = useState('apply')
  const [expandedQuestion, setExpandedQuestion] = useState<string | null>(null)
  const [draft, setDraft] = useState('')
  const [choiceAnswer, setChoiceAnswer] = useState({ checkId: '', value: '' })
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
        if (action === 'question') setExpandedQuestion(data.session.questions.at(-1)?.id ?? null)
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
      player.onended = session.mode === 'interactive' ? stop : next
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
  const check = session.pending_check
  const choiceOnly = Boolean(check?.choices?.length)
  const answer = choiceOnly ? (choiceAnswer.checkId === check?.id ? choiceAnswer.value : '') : draft
  const oldExcerpt = Boolean(
    block &&
    !block.lesson_version &&
    block.text.includes(
      'Explain the central idea in your own words, then compare it with the passage.'
    )
  )
  const offerRendition = Boolean(
    block && !block.unavailable && (oldExcerpt || block.mode !== session.mode)
  )
  const blockTitle = chapter.topics.find(t => t.id === block?.topic_id)?.title ?? chapter.title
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
          const taught = [...session.blocks]
            .reverse()
            .find(b => b.topic_id === topic.id && b.prerequisite_id === id && !b.unavailable)
          if (!taught) {
            setError('Explain this prerequisite before checking it.')
            return
          }
          void act('practice', { block_id: taught.id, topic_id: topic.id, prerequisite_id: id })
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
      <a
        className={styles.outlineLink}
        href={scopedUrl('/learning/institute?subject=' + subject.id + '&section=Chapters')}
      >
        Review chapter outline
      </a>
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
          {oldExcerpt ? (
            <p className={styles.meta}>
              This saved block contains a source excerpt. Generate a lesson for the selected mode.
            </p>
          ) : block ? (
            <LessonText text={block.text} title={prerequisite?.title ?? blockTitle} />
          ) : (
            <p>
              Begin with the first idea in this chapter. Your tutor will explain it and work through
              an example.
            </p>
          )}
          {offerRendition && !waiting && (
            <button
              className={styles.secondary}
              disabled={busy}
              onClick={() => {
                stop()
                void act('teach', {
                  topic_id: block?.topic_id,
                  prerequisite_id: block?.prerequisite_id ?? undefined,
                  block_id: block?.id,
                })
              }}
            >
              Teach this topic in {modes.find(([id]) => id === session.mode)?.[1]}
            </button>
          )}
          {block?.citations.map((c, i) => (
            <details key={i} className={styles.cite}>
              <summary>
                {c.title} · {c.anchor}
              </summary>
              <blockquote>{c.supporting_quote || c.quote}</blockquote>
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
          <div className={styles.lessonActions} aria-label="Lesson controls">
            {!waiting && !session.completed && (
              <button
                disabled={busy || continuous}
                className={styles.primary}
                onClick={() => void act('teach')}
              >
                {!block ? 'Begin chapter' : 'Next topic'}
                <ArrowRight size={16} />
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
                  {session.mode === 'interactive'
                    ? 'Listen and respond'
                    : session.completed
                      ? 'Read aloud'
                      : session.mode === 'quiet'
                        ? 'Listen continuously'
                        : 'Auto-advance'}
                </button>
              ))}
            {!waiting && (
              <div className={styles.practiceActions}>
                <label>
                  Practice focus
                  <select disabled={busy} value={focus} onChange={e => setFocus(e.target.value)}>
                    <option value="apply">Apply the idea</option>
                    <option value="diagnose">Find the mistake</option>
                    <option value="compare">Compare cases</option>
                    <option value="explain">Explain why</option>
                  </select>
                </label>
                <button
                  className={styles.secondary}
                  disabled={busy || !block}
                  onClick={() => {
                    stop()
                    void act('practice', {
                      text: focus,
                      block_id: block?.id,
                      topic_id: block?.topic_id,
                      prerequisite_id: block?.prerequisite_id ?? undefined,
                    })
                  }}
                >
                  <ListChecks size={16} />
                  Practice
                </button>
              </div>
            )}
          </div>
          {waiting && (
            <div className={styles.check}>
              <h3>Practice check</h3>
              <LessonText text={session.pending_check?.prompt ?? ''} />
              <div className={styles.stack}>
                {session.pending_check?.choices?.map(choice => (
                  <label key={choice} className={styles.choice}>
                    <input
                      type="radio"
                      name="institute-answer"
                      checked={answer === choice}
                      onChange={() =>
                        check && setChoiceAnswer({ checkId: check.id, value: choice })
                      }
                    />
                    <span>
                      <InlineMarkdown content={choice} />
                    </span>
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
                  text: answer,
                  block_id: block?.id,
                  check_id: session.pending_check?.id,
                })
              ) {
                if (!choiceOnly) setDraft('')
                setChoiceAnswer({ checkId: '', value: '' })
              }
            }}
          >
            {!choiceOnly && (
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
            )}
            <div className={styles.row}>
              <button disabled={busy || !answer.trim()} className={styles.primary}>
                {waiting ? 'Check answer' : 'Ask question'}
              </button>
              {!choiceOnly && session.mode === 'interactive' && (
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
              {!choiceOnly && (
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
              )}
            </div>
          </form>
          {session.questions
            .filter(q => q.block_id === block?.id || (!q.block_id && !block))
            .map(q => (
              <details
                className={styles.clarification}
                key={q.id}
                open={expandedQuestion === q.id}
                onToggle={event => {
                  if (event.currentTarget.open) setExpandedQuestion(q.id)
                  else setExpandedQuestion(current => (current === q.id ? null : current))
                }}
              >
                <summary>{q.text}</summary>
                <LessonText text={q.answer} />
              </details>
            ))}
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
          <ChapterNotes
            path={path}
            chapter={chapter}
            session={session}
            goToBlock={id => {
              stop()
              void act('seek', { block_id: id })
            }}
          />
          <h3>Practice evidence</h3>
          {session.evidence
            .filter(e => typeof e.correct === 'boolean')
            .map(e => (
              <div key={e.id}>
                <details>
                  <summary>{e.correct ? 'Correct' : 'Needs review'} · Show explanation</summary>
                  <LessonText text={e.reason || e.text} />
                </details>
                {e.practice_entry_id && (
                  <a
                    className={styles.practiceLink}
                    href={scopedUrl('/learning/practice?question=' + e.practice_entry_id)}
                  >
                    Open in Practice
                  </a>
                )}
              </div>
            ))}
          {session.questions.some(q => q.block_id && q.block_id !== block?.id) && (
            <details>
              <summary>Earlier questions</summary>
              {session.questions
                .filter(q => q.block_id && q.block_id !== block?.id)
                .map(q => (
                  <button
                    key={q.id}
                    className={styles.secondary}
                    disabled={busy}
                    onClick={async () => {
                      stop()
                      if (await act('seek', { block_id: q.block_id })) setExpandedQuestion(q.id)
                    }}
                  >
                    {q.text}
                  </button>
                ))}
            </details>
          )}
        </aside>
      </div>
    </div>
  )
}
