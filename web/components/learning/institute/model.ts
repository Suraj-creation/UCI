import { apiFetch, apiUrl } from '@/lib/api'
import { scopedUrl } from '@/lib/workspace-scope'
import type { SelectionActionId } from '@/lib/selection-actions'

export type Mode = 'chat' | 'steps' | 'quiet' | 'interactive'
export type Prerequisite = { id: string; title: string; status: string }
export type Topic = Prerequisite & {
  prerequisites: Prerequisite[]
  concepts?: { title: string; locator: number; evidence: string }[]
  source_start?: number
  source_end?: number
}
export type Chapter = { id: string; title: string; anchor: string; topics: Topic[] }
export type Material = {
  id: string
  role: 'core' | 'reference' | 'syllabus' | 'previous_core'
  title: string
  edition?: string
  status?: string
}
export type Subject = {
  id: string
  name: string
  goal: string
  materials: Material[]
  chapters: Chapter[]
  last_chapter_id: string | null
}
export type Cohort = {
  id: string
  name: string
  curriculum: string
  programme: string
  subjects: Subject[]
}
export type Institution = {
  id: string
  kind: 'school' | 'college' | 'other'
  name: string
  cohorts: Cohort[]
}
export type InstituteIndex = { institutions: Institution[]; active_cohort_id: string | null }
export type ChapterLearningAction = 'ask' | SelectionActionId
export type ChapterQuestion = {
  id: string
  text: string
  answer: string
  block_id: string | null
  mode?: Mode
  learning_action?: ChapterLearningAction
  selection?: string
  source_question_id?: string
}
export type Session = {
  id: string
  chapter_id: string
  revision: number
  mode: Mode
  block_index: number
  completed: boolean
  blocks: {
    lesson_version?: number
    part?: { number: number; total: number; title: string }
    mode?: Mode
    unavailable?: boolean
    id: string
    topic_id: string
    prerequisite_id?: string | null
    text: string
    citations: {
      title: string
      anchor: string
      source_id: string
      quote: string
      supporting_quote?: string
    }[]
  }[]
  notes: { id: string; text: string; block_id: string }[]
  questions: ChapterQuestion[]
  pending_check: { id: string; prompt: string; choices?: string[]; topic_id?: string } | null
  evidence: {
    id: string
    kind: string
    reason?: string
    prompt?: string
    text: string
    practice_entry_id?: number
    correct?: boolean
    topic_id: string
  }[]
}
export type SessionResponse = {
  session: Session
  subject: Subject
  can_continue?: boolean
  guided_learning?: boolean
  selection_actions?: string[]
}

export async function instituteRequest<T>(
  path: string,
  body?: unknown,
  signal?: AbortSignal
): Promise<T> {
  const form = body instanceof FormData
  const response = await apiFetch(apiUrl(scopedUrl('/api/institute' + path)), {
    method: body === undefined ? 'GET' : 'POST',
    signal,
    cache: 'no-store',
    headers: form || body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: form ? body : body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(
      typeof error.detail === 'string'
        ? error.detail
        : 'Could not save or load Institute (' + response.status + ').'
    )
  }
  return response.json()
}
export function subjectUrl(subject?: string, chapter?: string) {
  const params = new URLSearchParams()
  if (subject) params.set('subject', subject)
  if (chapter) params.set('chapter', chapter)
  return scopedUrl('/learning/institute' + (params.size ? '?' + params : ''))
}
export function statusLabel(value: string) {
  return value.replaceAll('_', ' ')
}
