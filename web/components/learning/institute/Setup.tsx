'use client'

import { useEffect, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Building2 } from 'lucide-react'
import { instituteRequest, type InstituteIndex, type Institution } from './model'
import { recoveryPrincipal } from '@/lib/recovery-principal'
import { activeWorkspaceId } from '@/lib/workspace-scope'
import { browserStorage } from '@/shared/storage'
import styles from './institute.module.css'

export function Setup({
  saved,
  cancel,
  initial,
}: {
  initial?: Institution
  saved: (index: InstituteIndex) => void
  cancel?: () => void
}) {
  const [step, setStep] = useState(0)
  const [kind, setKind] = useState<Institution['kind']>(initial?.kind ?? 'school')
  const [name, setName] = useState(initial?.name ?? '')
  const [cohort, setCohort] = useState('')
  const [curriculum, setCurriculum] = useState('')
  const [custom, setCustom] = useState('')
  const [programme, setProgramme] = useState('')
  const [subjects, setSubjects] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [draftKey] = useState(() => {
    const principal = recoveryPrincipal()
    return principal
      ? JSON.stringify(['institute-setup', principal, activeWorkspaceId(), initial?.id ?? ''])
      : ''
  })
  const [loaded, setLoaded] = useState(false)
  useEffect(() => {
    try {
      const raw = draftKey && browserStorage.readRaw('session', draftKey)
      if (raw) {
        const v = JSON.parse(raw)
        if (['school', 'college', 'other'].includes(v.kind)) setKind(v.kind)
        for (const [key, apply] of Object.entries({
          name: setName,
          cohort: setCohort,
          curriculum: setCurriculum,
          custom: setCustom,
          programme: setProgramme,
          subjects: setSubjects,
        })) {
          if (typeof v[key] === 'string') apply(v[key])
        }
        if (v.step === 1) setStep(1)
      }
    } catch {
      /* A draft is optional when browser storage is unavailable. */
    }
    setLoaded(true)
  }, [draftKey])
  useEffect(() => {
    if (loaded && draftKey) {
      browserStorage.writeRaw(
        'session',
        draftKey,
        JSON.stringify({ kind, name, cohort, curriculum, custom, programme, subjects, step })
      )
    }
  }, [loaded, draftKey, kind, name, cohort, curriculum, custom, programme, subjects, step])
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    setError('')
    if (!name.trim() || !cohort.trim()) {
      setError('Enter an institution and class or cohort.')
      return
    }
    if (step === 0) {
      setStep(1)
      return
    }
    const names = [
      ...new Set(
        subjects
          .split(/[\n,]/)
          .map(s => s.trim())
          .filter(Boolean)
      ),
    ]
    if (!names.length) {
      setError('Add at least one subject.')
      return
    }
    setBusy(true)
    try {
      const result = await instituteRequest<InstituteIndex>('', {
        name: name.trim(),
        kind,
        cohort: cohort.trim(),
        curriculum: curriculum === 'Other' ? custom : curriculum,
        programme: kind === 'college' ? programme : '',
        subjects: names,
      })
      if (draftKey) browserStorage.removeRaw('session', draftKey)
      saved(result)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className={styles.setup} onSubmit={submit}>
      <div className={styles.setupTitle}>
        <Building2 size={23} />
        <span>Step {step + 1} of 2</span>
      </div>
      <h2>{step === 0 ? 'Where are you studying?' : 'Which subjects are you studying?'}</h2>
      {step === 0 ? (
        <>
          <label>
            Institution type
            <select value={kind} onChange={e => setKind(e.target.value as Institution['kind'])}>
              <option value="school">School</option>
              <option value="college">College or university</option>
              <option value="other">Other institution</option>
            </select>
          </label>
          <label>
            {kind === 'school'
              ? 'School name'
              : kind === 'college'
                ? 'College or university name'
                : 'Institution name'}
            <input required maxLength={100} value={name} onChange={e => setName(e.target.value)} />
          </label>
          {kind === 'college' && (
            <label>
              Programme
              <input
                value={programme}
                maxLength={100}
                onChange={e => setProgramme(e.target.value)}
              />
            </label>
          )}
          <div className={styles.columns}>
            <label>
              {kind === 'school' ? 'Class or grade' : 'Year, semester or cohort'}
              <input
                required
                maxLength={80}
                value={cohort}
                onChange={e => setCohort(e.target.value)}
              />
            </label>
            <label>
              Board or curriculum
              <select value={curriculum} onChange={e => setCurriculum(e.target.value)}>
                <option value="">Unspecified</option>
                {['CBSE', 'ICSE / ISC', 'IB', 'Other'].map(x => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
          </div>
          {curriculum === 'Other' && (
            <label>
              Curriculum name
              <input
                required
                maxLength={100}
                value={custom}
                onChange={e => setCustom(e.target.value)}
              />
            </label>
          )}
        </>
      ) : (
        <>
          <p>
            {[name, programme, cohort, curriculum === 'Other' ? custom : curriculum]
              .filter(Boolean)
              .join(' · ')}
          </p>
          <label>
            Subjects or courses
            <textarea
              autoFocus
              required
              rows={4}
              value={subjects}
              onChange={e => setSubjects(e.target.value)}
              placeholder="One per line, for example Physics"
            />
          </label>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      <div className={styles.row}>
        {(step > 0 || cancel) && (
          <button
            className={styles.secondary}
            type="button"
            disabled={busy}
            onClick={() => (step > 0 ? setStep(0) : cancel?.())}
          >
            <ArrowLeft size={15} />
            Back
          </button>
        )}
        <button className={styles.primary} disabled={busy}>
          {busy ? 'Saving…' : step ? 'Create institute' : 'Continue'}
          <ArrowRight size={15} />
        </button>
      </div>
    </form>
  )
}
