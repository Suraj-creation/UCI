'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowRight, ListChecks } from 'lucide-react'
import dynamic from 'next/dynamic'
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
import { ChapterCheck } from './ChapterCheck'
import { ChapterComposer, chapterModeNames } from './ChapterComposer'
import { LessonText } from './LessonText'
import { PacedLesson } from './PacedLesson'
import { Timeline } from './Timeline'
import { useChapterAudio } from './useChapterAudio'
import styles from './institute.module.css'

const PracticeSession = dynamic(() =>
  import('@/components/learning/practice/PracticeSession').then(module => module.PracticeSession)
)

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
  const [reload, setReload] = useState(0)
  const [latestReply, setLatestReply] = useState<string | null>(null)
  const [pendingQuestion, setPendingQuestion] = useState('')
  const [graded, setGraded] = useState<string | null>(null)
  const [reviewing, setReviewing] = useState(false)
  const [narration, setNarration] = useState<{ id: string; text: string } | null>(null)
  const owner = useRef<AbortController | null>(null)
  const locked = useRef(false)
  const retry = useRef<{ signature: string; id: string } | null>(null)
  const latestTurn = useRef<HTMLElement | null>(null)
  const block = session?.blocks[session.block_index] ?? session?.blocks.at(-1)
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
    return () => ctrl.abort()
  }, [path, reload, updateSubject])
  const act = useCallback(
    async (action: string, args: ActionArgs = {}) => {
      const ctrl = owner.current
      if (!ctrl || ctrl.signal.aborted || !session || locked.current) return false
      locked.current = true
      setBusy(true)
      if (action === 'question') setPendingQuestion(args.text ?? '')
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
        const reply = action === 'question' ? data.session.questions.at(-1) : null
        if (reply) setLatestReply(reply.id)
        if (action === 'answer') setGraded(data.session.evidence.at(-1)?.id ?? null)
        if (data.session.mode === 'quiet' || data.session.mode === 'interactive') {
          const newlyTaught =
            action === 'teach' && data.session.blocks.length > session.blocks.length
              ? data.session.blocks.at(-1)
              : null
          if (reply) setNarration({ id: reply.id, text: reply.answer })
          else if (newlyTaught) setNarration({ id: newlyTaught.id, text: newlyTaught.text })
        }
        updateSubject(data.subject)
        retry.current = null
        return true
      } catch (e) {
        if (!ctrl.signal.aborted) {
          setError((e as Error).message)
        }
        return false
      } finally {
        locked.current = false
        if (!ctrl.signal.aborted) {
          setBusy(false)
          if (action === 'question') setPendingQuestion('')
        }
      }
    },
    [session, path, updateSubject]
  )
  const ask = useCallback(
    (text: string) => act('question', { text: text.trim().slice(0, 4000) }),
    [act]
  )
  const speech = useChapterAudio(ask, busy)
  const { play, stop, disarm } = speech
  const stopSpeech = () => {
    setNarration(null)
    stop()
    disarm()
  }
  useEffect(() => {
    if (narration) void play(narration.text)
  }, [narration, play])
  useEffect(() => {
    if (latestReply) latestTurn.current?.scrollIntoView?.({ block: 'start' })
  }, [latestReply])
  if (!session)
    return (
      <div role="status">
        {error || 'Opening chapter…'}
        {error && <button onClick={() => setReload(v => v + 1)}>Retry</button>}
      </div>
    )
  const check = session.pending_check
  const waiting = Boolean(check)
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
  const canPractise = session.blocks.some(
    b => b.lesson_version === 2 && b.citations.length && !b.unavailable
  )
  const lastQuestion = session.questions.at(-1)
  const evidence = session.evidence.find(e => e.id === graded)
  const reviewIds = [
    ...new Set(session.evidence.flatMap(e => (e.practice_entry_id ? [e.practice_entry_id] : []))),
  ]
  return (
    <div className={styles.stack}>
      <Timeline
        chapter={chapter}
        evidence={session.evidence}
        activeTopic={block?.topic_id}
        busy={busy}
        teach={(topic, id) => {
          stopSpeech()
          void act('teach', { topic_id: topic.id, prerequisite_id: id })
        }}
        practise={(topic, id) => {
          stopSpeech()
          const taught = [...session.blocks]
            .reverse()
            .find(b => b.topic_id === topic.id && b.prerequisite_id === id && !b.unavailable)
          if (!taught) {
            setError('Explain this prerequisite before checking it.')
            return
          }
          setGraded(null)
          setReviewing(false)
          void act('practice', { block_id: taught.id, topic_id: topic.id, prerequisite_id: id })
        }}
        correct={(topic, id) => {
          stopSpeech()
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
          ) : block?.mode === 'steps' ? (
            <PacedLesson
              key={block.id}
              text={block.text}
              title={prerequisite?.title ?? blockTitle}
            />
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
                stopSpeech()
                void act('teach', {
                  topic_id: block?.topic_id,
                  prerequisite_id: block?.prerequisite_id ?? undefined,
                  block_id: block?.id,
                })
              }}
            >
              Teach this topic in {chapterModeNames[session.mode]}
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
                  stopSpeech()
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
                className={styles.primary}
                disabled={busy}
                onClick={() => {
                  stopSpeech()
                  void act('teach')
                }}
              >
                {!block ? 'Begin chapter' : 'Next topic'} <ArrowRight size={16} />
              </button>
            )}
            <button
              type="button"
              className={styles.secondary}
              disabled={busy || waiting || !canPractise}
              onClick={() => {
                stopSpeech()
                setGraded(null)
                setReviewing(false)
                void act('practice', { text: 'session' })
              }}
            >
              <ListChecks size={16} /> {evidence ? 'Next practice question' : 'Practice'}
            </button>
          </div>
          {check && (
            <ChapterCheck
              key={check.id}
              check={check}
              busy={busy}
              topic={chapter.topics.find(topic => topic.id === check.topic_id)?.title}
              onSkip={() => void act('skip', { check_id: check.id })}
              onAnswer={text => void act('answer', { text, check_id: check.id })}
            />
          )}
          {evidence && !check && (
            <section className={styles.check} aria-label="Practice feedback">
              <h3>{evidence.correct ? 'Correct' : 'Needs review'}</h3>
              {evidence.prompt && <LessonText text={evidence.prompt} />}
              <LessonText text={evidence.reason ?? evidence.text} />
            </section>
          )}
          {reviewing && (
            <PracticeSession
              ids={reviewIds}
              backLabel="Back to chapter"
              onClose={() => setReviewing(false)}
            />
          )}
          {(session.questions.length > 0 || pendingQuestion) && (
            <section className={styles.conversation} aria-label="Chapter conversation">
              <h3>Chapter conversation</h3>
              {session.questions.map(q => (
                <article
                  key={q.id}
                  ref={q.id === latestReply ? latestTurn : undefined}
                  className={styles.turn}
                >
                  <div className={styles.learnerMessage}>
                    <span className={styles.meta}>You</span>
                    <p>{q.text}</p>
                  </div>
                  <div className={styles.tutorMessage}>
                    <span className={styles.meta}>
                      Tutor{q.mode && q.mode !== 'chat' ? ' · ' + chapterModeNames[q.mode] : ''}
                    </span>
                    {q.mode === 'steps' && q.id === lastQuestion?.id ? (
                      <PacedLesson text={q.answer} />
                    ) : (
                      <LessonText text={q.answer} />
                    )}
                  </div>
                </article>
              ))}
              {pendingQuestion && (
                <article className={styles.turn}>
                  <div className={styles.learnerMessage}>
                    <span className={styles.meta}>You</span>
                    <p>{pendingQuestion}</p>
                  </div>
                  <p className={styles.meta} role="status">
                    Preparing your reply…
                  </p>
                </article>
              )}
            </section>
          )}
          {busy && !pendingQuestion && <p role="status">Working on your chapter…</p>}
          {error && (
            <p role="alert">
              {error}
              {/reopen|changed/i.test(error) && (
                <button
                  type="button"
                  className={styles.secondary}
                  onClick={() => {
                    stopSpeech()
                    setReload(v => v + 1)
                  }}
                >
                  Reload chapter
                </button>
              )}
            </p>
          )}
          <ChapterComposer
            mode={session.mode}
            busy={busy}
            speech={speech}
            playback={
              narration?.text ??
              (lastQuestion?.mode === session.mode && lastQuestion.block_id === (block?.id ?? null)
                ? lastQuestion.answer
                : (block?.text ?? ''))
            }
            onQuestion={ask}
            onNote={block ? text => act('note', { text, block_id: block.id }) : undefined}
            onMode={mode => {
              stopSpeech()
              speech.clearTranscript()
              void act('mode', { mode })
            }}
          />
        </section>
        <aside className={styles.panel}>
          <ChapterNotes
            path={path}
            chapter={chapter}
            session={session}
            goToBlock={id => {
              stopSpeech()
              void act('seek', { block_id: id })
            }}
          />
          <h3>Practice evidence</h3>
          {reviewIds.length > 0 && (
            <button
              type="button"
              className={styles.secondary}
              disabled={busy || Boolean(check)}
              onClick={() => {
                stopSpeech()
                setReviewing(true)
                setGraded(null)
              }}
            >
              Review chapter questions
            </button>
          )}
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
        </aside>
      </div>
    </div>
  )
}
