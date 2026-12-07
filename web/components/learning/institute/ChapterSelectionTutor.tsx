'use client'

import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
  type Ref,
  type RefObject,
} from 'react'
import { createPortal } from 'react-dom'
import { GraduationCap } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import {
  isWholeFormula,
  selectionActionsFor,
  SELECTION_ACTION_LABELS,
  SELECTION_ACTION_REQUESTS,
  type SelectionActionId,
} from '@/lib/selection-actions'
import { extractTexAnnotation, normalizeSelectedText, wrapLatexSource } from '@/lib/selection-tutor'
import { Dialog } from '@/shared/ui/Dialog'
import { IconButton } from '@/shared/ui/IconButton'
import { ChapterComposer } from './ChapterComposer'
import { LessonText } from './LessonText'
import type { ChapterLearningAction, ChapterQuestion, Mode } from './model'
import { PacedLesson } from './PacedLesson'
import { useChapterAudio } from './useChapterAudio'
import styles from './ChapterSelectionTutor.module.css'

const tutorName = 'Little AVEN'
const selectionLimit = 1600

type PassageIdentity = { quote: string; sourceQuestionId?: string }
type Passage = PassageIdentity & { range: Range; source: HTMLElement }
type Scope = PassageIdentity & { autoFocus: boolean }
type TutorTurn = {
  text: string
  mode: Mode
  selection: string
  learning_action: ChapterLearningAction
  source_question_id?: string
}
type TurnStatus = { turn: TutorTurn; phase: 'pending' | 'failed' }

type Props = {
  topic: string
  mode: Mode
  questions: readonly ChapterQuestion[]
  availableActions?: readonly string[]
  additionalRoot?: RefObject<HTMLElement | null>
  busy: boolean
  onOpen?: () => void
  onTurn: (turn: TutorTurn) => Promise<boolean>
  children: (openPart: ReactNode, attachLessonRef: Ref<HTMLDivElement>) => ReactNode
}

function tutorTurn(
  passage: PassageIdentity,
  mode: Mode,
  learning_action: ChapterLearningAction,
  text: string
): TutorTurn {
  return {
    text,
    mode,
    selection: passage.quote,
    learning_action,
    ...(passage.sourceQuestionId ? { source_question_id: passage.sourceQuestionId } : {}),
  }
}

function elementFor(node: Node) {
  return node instanceof Element ? node : node.parentElement
}

function selectedFormula(range: Range, renderer: Element): string {
  const formulas = [...renderer.querySelectorAll('.katex')].filter(formula =>
    range.intersectsNode(formula)
  )
  if (formulas.length !== 1) return ''
  const formula = formulas[0]
  const visible = formula.querySelector('.katex-html')
  const tex = extractTexAnnotation(formula)
  if (!visible || !tex) return ''

  // KaTeX also contains hidden MathML. Check the first and last painted text
  // positions so selecting one glyph cannot silently select the whole formula.
  const walker = document.createTreeWalker(visible, NodeFilter.SHOW_TEXT)
  let first: Text | null = null
  let last: Text | null = null
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node as Text
    if (/[^\s\u200b-\u200d\u2060]/.test(text.data)) {
      first ??= text
      last = text
    }
  }
  if (!first || !last) return ''
  const start = first.data.search(/[^\s\u200b-\u200d\u2060]/)
  const end = last.data.replace(/[\s\u200b-\u200d\u2060]+$/, '').length
  if (range.comparePoint(first, start) || range.comparePoint(last, end)) return ''

  const outside = range.cloneRange()
  if (!formula.contains(range.startContainer)) {
    outside.setEndBefore(formula)
    if (outside.toString().trim()) return ''
  }
  if (!formula.contains(range.endContainer)) {
    outside.setStartAfter(formula)
    outside.setEnd(range.endContainer, range.endOffset)
    if (outside.toString().trim()) return ''
  }
  return wrapLatexSource(tex, Boolean(formula.closest('.katex-display')))
}

function readPassage(lesson: HTMLElement | null, other: HTMLElement | null): Passage | null {
  const selection = window.getSelection()
  if (!selection || selection.isCollapsed || selection.rangeCount !== 1) return null
  const range = selection.getRangeAt(0)
  const start = elementFor(range.startContainer)
  const end = elementFor(range.endContainer)
  const renderer = start?.closest('.md-renderer')
  if (!renderer || renderer !== end?.closest('.md-renderer')) return null
  if (start?.closest('button') || end?.closest('button')) return null

  const answer = renderer.closest<HTMLElement>('[data-institute-answer-passage]')
  const fromLesson = lesson?.contains(renderer)
  const sourceQuestionId = !fromLesson && other?.contains(answer)
    ? answer?.dataset.instituteAnswerPassage
    : undefined
  const source = fromLesson ? lesson : sourceQuestionId ? answer : null
  if (!source) return null
  const text = normalizeSelectedText(selectedFormula(range, renderer) || selection.toString())
  const quote = Array.from(text).slice(0, selectionLimit).join('').trim()
  return quote ? { quote, range: range.cloneRange(), source, sourceQuestionId } : null
}

function focusToolbarButton(toolbar: HTMLElement | null) {
  toolbar?.querySelector<HTMLButtonElement>('button:not([disabled])')?.focus()
}

function moveToolbarFocus(event: KeyboardEvent<HTMLDivElement>) {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return
  const buttons = [...event.currentTarget.querySelectorAll<HTMLButtonElement>('button:not([disabled])')]
  const current = buttons.indexOf(document.activeElement as HTMLButtonElement)
  const step = event.key === 'ArrowLeft' ? -1 : 1
  const next = event.key === 'Home' ? 0 : event.key === 'End' ? buttons.length - 1
    : (current + buttons.length + step) % buttons.length
  event.preventDefault()
  buttons[next]?.focus()
}

function SelectionToolbar({
  passage,
  toolbarRef,
  actions,
  busy,
  onAction,
}: {
  passage: Passage
  toolbarRef: RefObject<HTMLDivElement | null>
  actions: readonly SelectionActionId[]
  busy: boolean
  onAction: (action?: SelectionActionId) => void
}) {
  const { t } = useTranslation()
  useLayoutEffect(() => {
    let frame = 0
    const place = () => {
      const toolbar = toolbarRef.current
      if (!toolbar || !passage.source.isConnected) return
      const lineBoxes = passage.range.getClientRects?.()
      const box = (lineBoxes?.length ? lineBoxes[lineBoxes.length - 1] : null)
        ?? passage.range.getBoundingClientRect?.()
        ?? passage.source.getBoundingClientRect()
      const margin = 12
      const gap = 8
      const below = box.bottom + gap
      const height = toolbar.offsetHeight
      const left = Math.max(margin, Math.min(box.left, window.innerWidth - toolbar.offsetWidth - margin))
      const top = below + height <= window.innerHeight - margin
        ? Math.max(margin, below)
        : Math.max(margin, box.top - gap - height)
      toolbar.style.setProperty('--toolbar-left', left + 'px')
      toolbar.style.setProperty('--toolbar-top', top + 'px')
    }
    const update = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(place)
    }
    place()
    window.addEventListener('scroll', update, { capture: true, passive: true })
    window.addEventListener('resize', update)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('scroll', update, true)
      window.removeEventListener('resize', update)
    }
  }, [actions.length, passage, toolbarRef])

  return (
    <div
      ref={toolbarRef}
      role="toolbar"
      aria-label={t('Learning actions')}
      aria-keyshortcuts="Alt+L"
      className={styles.toolbar}
      onPointerDown={event => event.preventDefault()}
      onKeyDown={moveToolbarFocus}
    >
      {actions.map(action => (
        <button
          key={action}
          type="button"
          aria-haspopup="dialog"
          disabled={busy}
          onClick={() => onAction(action)}
        >
          {t(SELECTION_ACTION_LABELS[action])}
        </button>
      ))}
      <button type="button" className={styles.ask} aria-haspopup="dialog" onClick={() => onAction()}>
        <GraduationCap size={17} aria-hidden /> {t('Ask Little Aven').replace('Aven', 'AVEN')}
      </button>
    </div>
  )
}

function ChapterTutorDialog({
  scope,
  topic,
  initialMode,
  questions,
  status,
  busy,
  onClose,
  send,
}: {
  scope: Scope
  topic: string
  initialMode: Mode
  questions: readonly ChapterQuestion[]
  status: TurnStatus | null
  busy: boolean
  onClose: () => void
  send: (turn: TutorTurn) => Promise<boolean>
}) {
  const { t } = useTranslation()
  const [mode, setMode] = useState(initialMode)
  const passageKey = scope.quote.replace(/\s+/g, ' ').trim()
  const thread = questions.filter(question =>
    question.learning_action &&
    (question.source_question_id ?? undefined) === scope.sourceQuestionId &&
    (question.selection ?? '').replace(/\s+/g, ' ').trim() === passageKey
  )
  const latest = thread.at(-1)
  const heard = useRef(latest?.id)
  const lastMessage = useRef<HTMLLIElement>(null)
  const ask = (text: string) => send(tutorTurn(scope, mode, 'ask', text.trim().slice(0, 4000)))
  const speech = useChapterAudio(ask, busy)
  const { play, stop, disarm } = speech
  useEffect(() => {
    if (!latest || latest.id === heard.current) return
    heard.current = latest.id
    lastMessage.current?.scrollIntoView?.({ block: 'start' })
    if (latest.mode === 'quiet' || latest.mode === 'interactive') void play(latest.answer)
  }, [latest, play])

  return (
    <Dialog
      open
      title={tutorName}
      description={[scope.quote ? t('Selected passage') : t('Whole part'), topic].join(' · ')}
      closeLabel={t('Close Little AVEN')}
      onClose={onClose}
      className={styles.dialog}
      footer={
        <div className={styles.composer}>
          <ChapterComposer
            mode={mode}
            busy={busy}
            playback={latest?.answer ?? ''}
            speech={speech}
            label={t('Ask Little Aven').replace('Aven', 'AVEN')}
            formLabel={t('Little AVEN composer')}
            autoFocus={scope.autoFocus}
            onMode={value => {
              stop()
              disarm()
              setMode(value)
            }}
            onQuestion={ask}
          />
        </div>
      }
    >
      {scope.quote && (
        <blockquote
          className={styles.quote}
          tabIndex={0}
          data-autofocus={scope.autoFocus ? undefined : true}
        >
          {isWholeFormula(scope.quote) ? <LessonText text={scope.quote} /> : scope.quote}
        </blockquote>
      )}
      <div role="log" aria-label={t('Little AVEN conversation')}>
        {thread.length > 0 && (
          <ol className={styles.turns}>
            {thread.map(reply => (
              <li key={reply.id} ref={reply.id === latest?.id ? lastMessage : undefined}>
                <p className={styles.question}>{reply.text}</p>
                {reply.mode === 'steps'
                  ? <PacedLesson text={reply.answer} title={topic} />
                  : <LessonText text={reply.answer} />}
              </li>
            ))}
          </ol>
        )}
        {status?.phase === 'pending' && (
          <div className={styles.status}>
            <p className={styles.question}>{status.turn.text}</p>
            <p role="status">{t('Little AVEN is answering…')}</p>
          </div>
        )}
        {status?.phase === 'failed' && (
          <div className={styles.status}>
            <p role="alert">{t('Little AVEN could not answer. Try again.')}</p>
            {status.turn.learning_action !== 'ask' && (
              <button type="button" disabled={busy} onClick={() => void send(status.turn)}>
                {t('Retry')}
              </button>
            )}
          </div>
        )}
      </div>
    </Dialog>
  )
}

export default function ChapterSelectionTutor({
  topic,
  mode,
  questions,
  availableActions = [],
  additionalRoot,
  busy,
  onOpen,
  onTurn,
  children,
}: Props) {
  const { t } = useTranslation()
  const lessonRef = useRef<HTMLDivElement>(null)
  const toolbarRef = useRef<HTMLDivElement>(null)
  const focusReturn = useRef<HTMLElement | null>(null)
  const requesting = useRef(false)
  const [passage, setPassage] = useState<Passage | null>(null)
  const [scope, setScope] = useState<Scope | null>(null)
  const [status, setStatus] = useState<TurnStatus | null>(null)

  useEffect(() => {
    if (scope) return
    let frame = 0
    const read = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        if (toolbarRef.current?.contains(document.activeElement) && window.getSelection()?.isCollapsed)
          return
        setPassage(readPassage(lessonRef.current, additionalRoot?.current ?? null))
      })
    }
    document.addEventListener('selectionchange', read)
    return () => {
      cancelAnimationFrame(frame)
      document.removeEventListener('selectionchange', read)
    }
  }, [additionalRoot, scope])

  useEffect(() => {
    if (!passage) return
    const keyDown = (event: globalThis.KeyboardEvent) => {
      if (event.altKey && event.key.toLowerCase() === 'l') {
        event.preventDefault()
        focusToolbarButton(toolbarRef.current)
      } else if (event.key === 'Escape') {
        event.stopPropagation()
        if (toolbarRef.current?.contains(document.activeElement)) {
          passage.source.focus({ preventScroll: true })
        }
        window.getSelection()?.removeAllRanges()
        setPassage(null)
      }
    }
    const outsidePress = (event: PointerEvent) => {
      if (event.target instanceof Node && !toolbarRef.current?.contains(event.target)) {
        setPassage(null)
      }
    }
    window.addEventListener('keydown', keyDown, true)
    document.addEventListener('pointerdown', outsidePress, true)
    return () => {
      window.removeEventListener('keydown', keyDown, true)
      document.removeEventListener('pointerdown', outsidePress, true)
    }
  }, [passage])

  const send = async (turn: TutorTurn) => {
    if (!turn.text || busy || requesting.current) return false
    requesting.current = true
    setStatus({ turn, phase: 'pending' })
    let accepted = false
    try {
      accepted = await onTurn(turn)
      return accepted
    } catch {
      return false
    } finally {
      requesting.current = false
      setStatus(accepted ? null : { turn, phase: 'failed' })
    }
  }

  const openThread = (source: HTMLElement, selection?: PassageIdentity, action?: SelectionActionId) => {
    focusReturn.current = source
    onOpen?.()
    if (passage) window.getSelection()?.removeAllRanges()
    setPassage(null)
    const next = { quote: selection?.quote ?? '', sourceQuestionId: selection?.sourceQuestionId, autoFocus: !action }
    setScope(next)
    if (action) void send(tutorTurn(next, mode, action, t(SELECTION_ACTION_REQUESTS[action])))
  }

  const closeThread = () => {
    setScope(null)
    const target = focusReturn.current
    focusReturn.current = null
    requestAnimationFrame(() => {
      if (target?.isConnected) target.focus({ preventScroll: true })
    })
  }

  return (
    <>
      {children(
        <IconButton
          label={t('Ask Little AVEN about this part')}
          icon={<GraduationCap size={20} aria-hidden />}
          aria-haspopup="dialog"
          className={styles.cap}
          onClick={event => openThread(event.currentTarget)}
        />,
        lessonRef
      )}
      <span className="sr-only" role="status">
        {passage ? t('Learning actions available. Press Alt+L to reach them.') : ''}
      </span>
      {passage && !scope && createPortal(
        <SelectionToolbar
          passage={passage}
          toolbarRef={toolbarRef}
          actions={selectionActionsFor(passage.quote, availableActions)}
          busy={busy}
          onAction={action => openThread(passage.source, passage, action)}
        />,
        document.body
      )}
      {scope && createPortal(
        <ChapterTutorDialog
          scope={scope}
          topic={topic}
          initialMode={mode}
          questions={questions}
          status={status?.turn.selection === scope.quote &&
            status.turn.source_question_id === scope.sourceQuestionId ? status : null}
          busy={busy || status?.phase === 'pending'}
          onClose={closeThread}
          send={send}
        />,
        document.body
      )}
    </>
  )
}
