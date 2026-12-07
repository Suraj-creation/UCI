'use client'

import { useEffect, useState, type FormEvent } from 'react'
import { apiFetch, apiUrl } from '@/lib/api'
import { scopedUrl } from '@/lib/workspace-scope'
import { instituteRequest, type Material, type Subject } from './model'
import styles from './institute.module.css'

export function Materials({
  subject,
  update,
}: {
  subject: Subject
  update: (subject: Subject) => void
}) {
  const [role, setRole] = useState<Material['role']>(
    subject.materials.some(m => m.role === 'core') ? 'reference' : 'core'
  )
  const [kind, setKind] = useState('file')
  const [title, setTitle] = useState('')
  const [edition, setEdition] = useState('')
  const [text, setText] = useState('')
  const [url, setUrl] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [coverage, setCoverage] = useState<
    {
      source_id: string
      title: string
      status: string
      section_count: number
      reviewed_sections: number
      unmapped_count: number
      matched_chapters: string[]
      unmapped_sections: string[]
    }[]
  >([])
  const [coverageError, setCoverageError] = useState('')
  useEffect(() => {
    const ctrl = new AbortController()
    instituteRequest<{ rows: typeof coverage }>(
      '/subjects/' + subject.id + '/coverage',
      undefined,
      ctrl.signal
    )
      .then(data => {
        if (!ctrl.signal.aborted) {
          setCoverage(data.rows)
          setCoverageError('')
        }
      })
      .catch(e => {
        if (!ctrl.signal.aborted) setCoverageError(e.message)
      })
    return () => ctrl.abort()
  }, [subject])
  async function remove(id: string) {
    if (!window.confirm('Remove this reference from the course?')) return
    setBusy(true)
    setMessage('')
    try {
      const response = await apiFetch(
        apiUrl(scopedUrl('/api/institute/subjects/' + subject.id + '/materials/' + id)),
        { method: 'DELETE' }
      )
      if (!response.ok) throw new Error('Could not remove the reference.')
      update((await response.json()).subject)
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    if (busy) return
    setBusy(true)
    setMessage('')
    try {
      let materialId: string | undefined
      if (kind !== 'text') {
        const body = new FormData()
        if (kind === 'file' && !file) throw new Error('Choose a file.')
        if (file) body.append('file', file)
        const isUrl = kind === 'url'
        const res = await apiFetch(
          apiUrl(scopedUrl('/api/reading/' + (isUrl ? 'library/import-urls' : 'materials'))),
          {
            method: 'POST',
            body: isUrl ? JSON.stringify({ urls: [url], workspace_title: subject.name }) : body,
            headers: isUrl ? { 'Content-Type': 'application/json' } : undefined,
          }
        )
        if (!res.ok) {
          const problem = await res.json().catch(() => ({}))
          throw new Error(
            typeof problem.detail === 'string'
              ? problem.detail
              : 'The reading library could not import this material.'
          )
        }
        const data = await res.json()
        materialId = isUrl ? data.materials?.[0]?.material_id : data.material_id
        if (!materialId) throw new Error('The reading library returned no material ID.')
      }
      const res = await instituteRequest<{ subject: Subject }>(
        '/subjects/' + subject.id + '/materials',
        {
          role,
          title: title.trim() || file?.name || url,
          edition,
          ...(materialId ? { material_id: materialId } : { text }),
          ...(kind === 'url' ? { url } : {}),
        }
      )
      update(res.subject)
      setMessage('Material attached.')
      setTitle('')
      setText('')
      setUrl('')
      setFile(null)
      setEdition('')
      setRole('reference')
      form.reset()
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className={styles.stack}>
      {(['core', 'reference', 'syllabus', 'previous_core'] as const)
        .filter(r => r !== 'previous_core' || subject.materials.some(m => m.role === r))
        .map(role => (
          <section key={role}>
            <h3>
              {
                {
                  core: 'Core book',
                  reference: 'Additional references',
                  syllabus: 'Syllabus',
                  previous_core: 'Earlier core editions',
                }[role]
              }
            </h3>
            {subject.materials.filter(m => m.role === role).length ? (
              <ul>
                {subject.materials
                  .filter(m => m.role === role)
                  .map(m => (
                    <li key={m.id}>
                      <strong>{m.title}</strong> {[m.edition, m.status].filter(Boolean).join(' · ')}{' '}
                      {(m.role === 'reference' || m.role === 'syllabus') && (
                        <button
                          type="button"
                          disabled={busy}
                          className={styles.secondary}
                          onClick={() => void remove(m.id)}
                        >
                          Remove
                        </button>
                      )}
                    </li>
                  ))}
              </ul>
            ) : (
              <p className={styles.meta}>
                No{' '}
                {role === 'core' ? 'core book' : role === 'reference' ? 'references' : 'syllabus'}{' '}
                attached.
              </p>
            )}
          </section>
        ))}
      {coverage.length > 0 && (
        <section className={styles.panel}>
          <h3>Reference coverage</h3>
          {coverage.map(row => (
            <details key={row.source_id}>
              <summary>
                {row.title} · {row.reviewed_sections} of {row.section_count} sections compared
              </summary>
              <p>Possible chapter matches · {row.matched_chapters.join(', ') || 'None yet'}</p>
              <p>
                Sections needing review ·{' '}
                {row.unmapped_sections.join(', ') || 'None in the scanned sections'}
              </p>
            </details>
          ))}
        </section>
      )}
      {coverageError && <p role="status">{coverageError}</p>}
      <form className={styles.panel} onSubmit={submit}>
        <h3>Attach material</h3>
        <div className={styles.columns}>
          <label>
            Use as
            <select value={role} onChange={e => setRole(e.target.value as Material['role'])}>
              <option value="core">Core book</option>
              <option value="reference">Additional reference</option>
              <option value="syllabus">Syllabus</option>
            </select>
          </label>
          <label>
            Source
            <select aria-label="Source" value={kind} onChange={e => setKind(e.target.value)}>
              <option value="file">Upload file</option>
              <option value="url">Article or video link</option>
              <option value="text">Paste source text</option>
            </select>
          </label>
        </div>
        <label>
          Title
          <input
            required={kind === 'text'}
            maxLength={150}
            value={title}
            onChange={e => setTitle(e.target.value)}
            placeholder={kind === 'file' ? 'Defaults to file name' : undefined}
          />
        </label>
        {role === 'core' && subject.materials.some(m => m.role === 'core') && (
          <label className={styles.choice}>
            <input type="checkbox" required />
            Replace the core edition and review its chapter outline.
          </label>
        )}
        {role === 'core' && (
          <label>
            Edition (optional)
            <input value={edition} onChange={e => setEdition(e.target.value)} />
          </label>
        )}
        {kind === 'file' ? (
          <label>
            Source file
            <input type="file" required onChange={e => setFile(e.target.files?.[0] ?? null)} />
          </label>
        ) : kind === 'url' ? (
          <label>
            Source URL
            <input type="url" required value={url} onChange={e => setUrl(e.target.value)} />
          </label>
        ) : (
          <label>
            Source text
            <textarea required rows={6} value={text} onChange={e => setText(e.target.value)} />
          </label>
        )}
        <button className={styles.primary} disabled={busy}>
          {busy ? 'Attaching…' : 'Attach material'}
        </button>
        {message && <p role="status">{message}</p>}
      </form>
    </div>
  )
}
