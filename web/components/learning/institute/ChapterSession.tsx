'use client'

import { useCallback, useEffect, useRef, useState, type ReactNode, type Ref } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  ListChecks,
  NotebookPen,
} from 'lucide-react'
import { Dialog } from '@/shared/ui/Dialog'
import dynamic from 'next/dynamic'
import { scopedUrl } from '@/lib/workspace-scope'
import {
  instituteRequest,
  type Chapter,
  type ChapterLearningAction,
  type Mode,
  type Session,
  type SessionResponse,
  type Subject,
} from './model'
import { ChapterNotes } from './ChapterNotes'
import { ChapterCheck } from './ChapterCheck'
import { ChapterComposer, chapterModeNames } from './ChapterComposer'
import { LessonText } from './LessonText'
import { LessonCitations } from './LessonCitations'
import ChapterSelectionTutor from './ChapterSelectionTutor'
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
  learning_action?: ChapterLearningAction
  selection?: string
  source_question_id?: string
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
  const [canContinue, setCanContinue] = useState<boolean>()
  const [guidedLearning, setGuidedLearning] = useState(true)
  const [selectionActions, setSelectionActions] = useState<string[]>([])
  const [notesOpen, setNotesOpen] = useState(false)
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
  const conversationRoot = useRef<HTMLElement | null>(null)
  const lessonHeading = useRef<HTMLHeadingElement | null>(null)
  const focusNextPart = useRef(false)
  const block = session?.blocks[session.block_index] ?? session?.blocks.at(-1)
  useEffect(() => {
    const ctrl = new AbortController()
    owner.current = ctrl
    instituteRequest<SessionResponse>(path + '/open', {}, ctrl.signal)
      .then(data => {
        if (!ctrl.signal.aborted) {
          setSession(data.session)
          setCanContinue(data.can_continue)
          setGuidedLearning(data.guided_learning !== false)
          setSelectionActions(data.selection_actions ?? [])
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
      const regularQuestion = action === 'question' && !args.learning_action
      if (regularQuestion) setPendingQuestion(args.text ?? '')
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
        const current = data.session.blocks[data.session.block_index]
        if (current && (action === 'continue' || action === 'seek' || action === 'teach')) {
          focusNextPart.current = current.id !== session.blocks[session.block_index]?.id
        }
        setSession(data.session)
        setCanContinue(data.can_continue)
        setGuidedLearning(data.guided_learning !== false)
        setSelectionActions(data.selection_actions ?? [])
        const reply = regularQuestion ? data.session.questions.at(-1) : null
        if (reply) setLatestReply(reply.id)
        if (action === 'answer') setGraded(data.session.evidence.at(-1)?.id ?? null)
        if (data.session.mode === 'quiet' || data.session.mode === 'interactive') {
          const newlyTaught =
            (action === 'teach' || action === 'continue') &&
            data.session.blocks.length > session.blocks.length
              ? current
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
          if (regularQuestion) setPendingQuestion('')
        }
      }
    },
    [session, path, updateSubject]
  )
  const ask = useCallback(
    (text: string) =>
      block
        ? act('question', { text: text.trim().slice(0, 4000), block_id: block.id })
        : Promise.resolve(false),
    [act, block]
  )
  const speech = useChapterAudio(ask, busy)
  const { play, stop, disarm } = speech
  const stopSpeech = () => {
    setNarration(null)
    stop()
    disarm()
    speech.clearTranscript()
    speech.clearError()
  }
  useEffect(() => {
    if (narration) void play(narration.text)
  }, [narration, play])
  useEffect(() => {
    if (latestReply) latestTurn.current?.scrollIntoView?.({ block: 'start' })
  }, [latestReply])
  useEffect(() => {
    if (!focusNextPart.current) return
    focusNextPart.current = false
    lessonHeading.current?.focus({ preventScroll: true })
    lessonHeading.current?.scrollIntoView?.({ block: 'start' })
  }, [block?.id])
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
  const topic = chapter.topics.find(t => t.id === block?.topic_id)
  const prerequisite = topic?.prerequisites.find(p => p.id === block?.prerequisite_id)
  const title = prerequisite?.title ?? topic?.title ?? chapter.title
  const topicNumber = topic ? chapter.topics.indexOf(topic) + 1 : 1
  const savedLessons = session.blocks
    .filter(b => !b.unavailable)
    .sort(
      (left, right) =>
        chapter.topics.findIndex(t => t.id === left.topic_id) -
        chapter.topics.findIndex(t => t.id === right.topic_id)
    )
  const savedTopics = new Set(savedLessons.filter(b => !b.prerequisite_id).map(b => b.topic_id))
  const pointer = savedLessons.findIndex(saved => saved.id === block?.id)
  const previous = pointer > 0 ? savedLessons[pointer - 1] : undefined
  const nextSaved = pointer >= 0 ? savedLessons[pointer + 1] : undefined
  const blockQuestions = block ? session.questions.filter(q => q.block_id === block.id) : []
  const conversation = blockQuestions.filter(q => !q.learning_action)
  const lastQuestion = conversation.at(-1)
  const canAsk = Boolean(
    guidedLearning && block && !block.unavailable && block.citations.length && !oldExcerpt
  )
  const canPractise = session.blocks.some(
    b => b.lesson_version === 2 && b.citations.length && !b.unavailable
  )
  const beginGuidedTopic = Boolean(topic && block && !block.part && !block.unavailable)
  const hasNext =
    guidedLearning &&
    (beginGuidedTopic || (canContinue ?? (!block || !session.completed || Boolean(nextSaved))))
  const evidence = session.evidence.find(e => e.id === graded)
  const reviewIds = [
    ...new Set(session.evidence.flatMap(e => (e.practice_entry_id ? [e.practice_entry_id] : []))),
  ]

  const seek = (id: string) => {
    stopSpeech()
    void act('seek', { block_id: id })
  }
  const lesson = (openPart?: ReactNode, selectionRef?: Ref<HTMLDivElement>) => (
    <div className={styles.lessonBody}>
      <div className={styles.lessonTitle}>
        <h2 ref={lessonHeading} tabIndex={-1}>
          {title}
        </h2>
        {openPart}
      </div>
      {block?.part && <h3 className={styles.partTitle}>{block.part.title}</h3>}
      <div
        ref={selectionRef}
        tabIndex={selectionRef ? -1 : undefined}
        className={styles.lessonPassage}
      >
        {oldExcerpt ? (
          <p className={styles.meta}>Continue to study this source in short parts.</p>
        ) : block ? (
          <LessonText text={block.text} title={title} />
        ) : (
          <p className={styles.meta}>
            {guidedLearning
              ? 'Start with the first idea. You can ask questions before each new part.'
              : 'No saved lessons in this chapter.'}
          </p>
        )}
      </div>
      {block && <LessonCitations key={block.id} citations={block.citations} />}
    </div>
  )

  return (
    <div className={styles.stack}>
      <Timeline
        chapter={chapter}
        evidence={session.evidence}
        activeTopic={block?.topic_id}
        savedTopics={savedTopics}
        canStartTopic={guidedLearning}
        openTopic={target => {
          const opened = [...savedLessons]
            .reverse()
            .find(b => b.topic_id === target.id && !b.prerequisite_id)
          if (opened) seek(opened.id)
          else {
            stopSpeech()
            void act('continue', { topic_id: target.id })
          }
        }}
        busy={busy}
        teach={
          guidedLearning
            ? (topic, id) => {
                stopSpeech()
                void act('continue', { topic_id: topic.id, prerequisite_id: id })
              }
            : undefined
        }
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
          <div className={styles.chapterToolbar}>
            <div className={styles.readingPosition} aria-label="Lesson position">
              <span>
                Topic {topicNumber} of {chapter.topics.length}
              </span>
              {block?.part && (
                <span>
                  Part {block.part.number} of {block.part.total}
                </span>
              )}
            </div>
            <button
              type="button"
              className={styles.secondary}
              aria-haspopup="dialog"
              aria-expanded={notesOpen}
              onClick={() => {
                stopSpeech()
                setNotesOpen(true)
              }}
            >
              <NotebookPen size={16} aria-hidden="true" /> Notes
            </button>
          </div>
          {savedLessons.length > 1 && (
            <nav className={styles.savedNavigation} aria-label="Saved sections">
              <button
                type="button"
                className={styles.navArrow}
                aria-label="Previous saved section"
                disabled={busy || !previous}
                onClick={() => previous && seek(previous.id)}
              >
                <ChevronLeft size={17} aria-hidden="true" />
              </button>
              <select
                aria-label="Go to a saved section"
                value={block?.id ?? ''}
                disabled={busy}
                onChange={event => seek(event.target.value)}
              >
                {!savedLessons.some(b => b.id === block?.id) && (
                  <option value="" disabled>
                    Go to a saved section
                  </option>
                )}
                {savedLessons.map(b => {
                  const section = chapter.topics.find(t => t.id === b.topic_id)
                  const objective =
                    section?.prerequisites.find(item => item.id === b.prerequisite_id)?.title ??
                    section?.title ??
                    chapter.title
                  return (
                    <option key={b.id} value={b.id}>
                      {objective} ·{' '}
                      {b.part
                        ? 'Part ' + b.part.number + ' · ' + b.part.title
                        : b.mode
                          ? chapterModeNames[b.mode]
                          : 'Saved lesson'}
                    </option>
                  )
                })}
              </select>
              <button
                type="button"
                className={styles.navArrow}
                aria-label="Next saved section"
                disabled={busy || !nextSaved}
                onClick={() => nextSaved && seek(nextSaved.id)}
              >
                <ChevronRight size={17} aria-hidden="true" />
              </button>
            </nav>
          )}
          {canAsk && block ? (
            <ChapterSelectionTutor
              key={'lesson:' + block.id}
              topic={block.part ? title + ' · ' + block.part.title : title}
              mode={session.mode}
              questions={blockQuestions}
              busy={busy}
              availableActions={selectionActions}
              additionalRoot={conversationRoot}
              onOpen={stopSpeech}
              onTurn={input => act('question', { ...input, block_id: block.id })}
            >
              {lesson}
            </ChapterSelectionTutor>
          ) : (
            lesson()
          )}
          {canPractise && !waiting && (
            <div className={styles.lessonActions} aria-label="Lesson controls">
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
          )}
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
          {(conversation.length > 0 || pendingQuestion) && (
            <section
              ref={conversationRoot}
              className={styles.conversation}
              aria-label="Conversation for this part"
            >
              <h3>Conversation for this part</h3>
              {conversation.map(q => (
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
                    <div
                      className={styles.lessonPassage}
                      data-institute-answer-passage={q.id}
                      tabIndex={-1}
                    >
                      {q.mode === 'steps' && q.id === lastQuestion?.id ? (
                        <PacedLesson text={q.answer} />
                      ) : (
                        <LessonText text={q.answer} />
                      )}
                    </div>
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
          {canAsk && block && (
            <ChapterComposer
              key={'composer:' + block.id}
              mode={session.mode}
              busy={busy}
              speech={speech}
              playback={
                narration?.text ??
                (lastQuestion?.mode === session.mode &&
                lastQuestion.block_id === (block?.id ?? null)
                  ? lastQuestion.answer
                  : (block?.text ?? ''))
              }
              onQuestion={ask}
              onNote={text => act('note', { text, block_id: block.id })}
              onMode={mode => {
                stopSpeech()
                void act('mode', { mode })
              }}
            />
          )}
          <div className={styles.continuation}>
            {previous && (
              <button
                type="button"
                className={styles.secondary}
                disabled={busy}
                onClick={() => seek(previous.id)}
              >
                <ArrowLeft size={15} aria-hidden="true" /> Previous section
              </button>
            )}
            {hasNext && (
              <button
                type="button"
                className={styles.primary}
                disabled={busy || waiting}
                onClick={() => {
                  stopSpeech()
                  setGraded(null)
                  setReviewing(false)
                  void act(
                    'continue',
                    beginGuidedTopic
                      ? {
                          topic_id: topic?.id,
                          prerequisite_id: block?.prerequisite_id ?? undefined,
                        }
                      : {}
                  )
                }}
              >
                {!block ? 'Start lesson' : 'Continue'} <ArrowRight size={16} aria-hidden="true" />
              </button>
            )}
            {!hasNext && session.completed && <span className={styles.meta}>Chapter complete</span>}
          </div>
        </section>
        <Dialog
          open={notesOpen}
          title="Chapter notes"
          closeLabel="Close chapter notes"
          className={styles.notesDialog}
          onClose={() => setNotesOpen(false)}
        >
          <aside className={styles.notesBody}>
            <ChapterNotes
              path={path}
              chapter={chapter}
              session={session}
              showHeading={false}
              goToBlock={id => {
                setNotesOpen(false)
                seek(id)
              }}
            />
            {reviewIds.length > 0 && <h3>Practice evidence</h3>}
            {reviewIds.length > 0 && (
              <button
                type="button"
                className={styles.secondary}
                disabled={busy || Boolean(check)}
                onClick={() => {
                  stopSpeech()
                  setNotesOpen(false)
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
        </Dialog>
      </div>
    </div>
  )
}
