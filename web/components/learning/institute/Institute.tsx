'use client'

import { useCallback, useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { ArrowRight, BookOpen, Building2, Plus } from 'lucide-react'
import Link from 'next/link'
import { LearningShell, LearningErrorState } from '../LearningShell'
import { Setup } from './Setup'
import { SubjectView } from './SubjectView'
import { ChapterSession } from './ChapterSession'
import { instituteRequest, subjectUrl, type InstituteIndex, type Subject } from './model'
import styles from './institute.module.css'

export function Institute() {
  const params = useSearchParams()
  const workspace = params.get('dt_workspace') ?? params.get('workspace') ?? ''
  return (
    <InstituteWorkspace
      key={workspace}
      subjectId={params.get('subject')}
      chapterId={params.get('chapter')}
    />
  )
}

function InstituteWorkspace({
  subjectId,
  chapterId,
}: {
  subjectId: string | null
  chapterId: string | null
}) {
  const router = useRouter()
  const [index, setIndex] = useState<InstituteIndex | null>(null)
  const [error, setError] = useState('')
  const [creating, setCreating] = useState<'institution' | 'cohort' | null>(null)
  const [version, setVersion] = useState(0)
  const [newSubject, setNewSubject] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    const ctrl = new AbortController()
    instituteRequest<InstituteIndex>('', undefined, ctrl.signal)
      .then(data => {
        if (!ctrl.signal.aborted) {
          setIndex(data)
          setError('')
        }
      })
      .catch(e => {
        if (!ctrl.signal.aborted) setError(e.message)
      })
    return () => ctrl.abort()
  }, [version])
  const updateSubject = useCallback(
    (subject: Subject) =>
      setIndex(
        old =>
          old && {
            ...old,
            institutions: old.institutions.map(inst => ({
              ...inst,
              cohorts: inst.cohorts.map(c => ({
                ...c,
                subjects: c.subjects.map(s => (s.id === subject.id ? subject : s)),
              })),
            })),
          }
      ),
    []
  )
  const cohorts =
    index?.institutions.flatMap(inst => inst.cohorts.map(cohort => ({ inst, cohort }))) ?? []
  const selected =
    (subjectId && cohorts.find(({ cohort }) => cohort.subjects.some(s => s.id === subjectId))) ||
    cohorts.find(({ cohort }) => cohort.id === index?.active_cohort_id) ||
    cohorts[0]
  const subject = selected?.cohort.subjects.find(s => s.id === subjectId)
  const chapter = subject?.chapters.find(c => c.id === chapterId)
  const breadcrumbs = selected
    ? [
        selected.inst.name,
        selected.cohort.programme,
        selected.cohort.name,
        selected.cohort.curriculum,
      ]
        .filter(Boolean)
        .join(' / ')
    : ''
  async function switchCohort(id: string) {
    setBusy(true)
    try {
      setIndex(await instituteRequest<InstituteIndex>('/cohorts/' + id + '/activate', {}))
      setError('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  async function addSubject() {
    if (!selected || !newSubject.trim()) return
    setBusy(true)
    try {
      const { subject } = await instituteRequest<{ subject: Subject }>(
        '/cohorts/' + selected.cohort.id + '/subjects',
        { name: newSubject.trim() }
      )
      setIndex(
        old =>
          old && {
            ...old,
            institutions: old.institutions.map(inst => ({
              ...inst,
              cohorts: inst.cohorts.map(c =>
                c.id === selected.cohort.id
                  ? { ...c, subjects: [...c.subjects.filter(s => s.id !== subject.id), subject] }
                  : c
              ),
            })),
          }
      )
      setNewSubject('')
      setError('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <LearningShell
      title={chapter?.title ?? subject?.name ?? 'Institute'}
      subtitle={subject ? breadcrumbs : 'Study your subjects chapter by chapter.'}
    >
      <div className={styles.page}>
        {error && <LearningErrorState message={error} onRetry={() => setVersion(v => v + 1)} />}
        {!index ? (
          !error && <p role="status">Loading your institute…</p>
        ) : creating || !selected ? (
          <Setup
            initial={creating === 'cohort' ? selected?.inst : undefined}
            cancel={selected ? () => setCreating(null) : undefined}
            saved={v => {
              setIndex(v)
              setCreating(null)
            }}
          />
        ) : subjectId && (!subject || (chapterId && !chapter)) ? (
          <p>
            Course or chapter unavailable. <Link href={subjectUrl()}>Return to Institute</Link>
          </p>
        ) : subject ? (
          <>
            <nav className={styles.row} aria-label="Institute navigation">
              <Link href={subjectUrl()}>Institute</Link>
              <span>/</span>
              <Link href={subjectUrl(subject.id)}>{subject.name}</Link>
              {chapter && (
                <>
                  <span>/</span>
                  <span>Chapter session</span>
                </>
              )}
            </nav>
            {chapter ? (
              <ChapterSession
                key={chapter.id}
                subject={subject}
                chapter={chapter}
                updateSubject={updateSubject}
              />
            ) : (
              <SubjectView
                key={subject.id}
                subject={subject}
                update={updateSubject}
                open={id => router.push(subjectUrl(subject.id, id))}
              />
            )}
          </>
        ) : (
          <>
            <div className={styles.heading}>
              <div>
                <span className={styles.meta}>{selected.inst.kind}</span>
                <h2>{selected.inst.name}</h2>
              </div>
              <div className={styles.row}>
                <button className={styles.secondary} onClick={() => setCreating('cohort')}>
                  {selected.inst.kind === 'school' ? 'Add class' : 'Add cohort'}
                </button>
                <button className={styles.secondary} onClick={() => setCreating('institution')}>
                  <Building2 size={16} />
                  Add institute
                </button>
              </div>
            </div>
            <label>
              Active class or cohort
              <select
                disabled={busy}
                value={selected.cohort.id}
                onChange={e => void switchCohort(e.target.value)}
              >
                {cohorts.map(({ inst, cohort }) => (
                  <option key={cohort.id} value={cohort.id}>
                    {[inst.name, cohort.programme, cohort.name, cohort.curriculum]
                      .filter(Boolean)
                      .join(' · ')}
                  </option>
                ))}
              </select>
            </label>
            <h3>Subjects</h3>
            <div className={styles.grid}>
              {selected.cohort.subjects.map(s => (
                <Link key={s.id} href={subjectUrl(s.id)} className={styles.courseCard}>
                  <BookOpen size={20} />
                  <strong>{s.name}</strong>
                  <span>{s.chapters.length} chapters</span>
                  <ArrowRight size={16} />
                </Link>
              ))}
            </div>
            <form
              className={styles.row}
              onSubmit={e => {
                e.preventDefault()
                void addSubject()
              }}
            >
              <label>
                New subject
                <input
                  maxLength={80}
                  required
                  value={newSubject}
                  onChange={e => setNewSubject(e.target.value)}
                />
              </label>
              <button className={styles.secondary} disabled={busy || !newSubject.trim()}>
                <Plus size={15} />
                Add subject
              </button>
            </form>
          </>
        )}
      </div>
    </LearningShell>
  )
}
