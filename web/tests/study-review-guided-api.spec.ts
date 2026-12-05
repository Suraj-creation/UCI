import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import {
  acknowledgeNotice, listDueNotices, readCommand, readGuidedReview, reviewEnabled, StudyReviewHttpError,
  stopNotice, submitGuidedReviewAction,
} from '@/features/study-review/api'

const { fetch } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>() }))
const target = { id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 2 }
const commandId = '4b0d3a9e-5d9c-4d3e-8d5f-3f6f7a1b2c3d'
const view = {
  ...target, version: 5, phase: 'due', source_kind: 'practice', position: 1, total: 1, used_help: false,
  title: 'Leak', source_title: 'Leak', source_label: 'Leak', source_href: '/learning/practice?x=1', question: 'Q?',
  hint: 'H', answer: 'A', reference: 'R', due_at: 1, answered: 1, assisted: 0, can_write: true, can_remind: true,
  binding: 'practice', check: { kind: 'objective', options: { A: 'One' }, multi: false },
  outcome: { state: 'recorded', refusal: null, rating: 'good', correct: true, self_report: false, recorded_at: 1, native_due_at: 2, preceded_by_native: false },
  practised_at: 3, needs_rating: true, self_assessment: 'got_it', submitted_at: 4,
}
const signal = new AbortController().signal

beforeEach(() => {
  fetch.mockReset()
  vi.stubGlobal('fetch', fetch)
})
afterEach(() => vi.unstubAllGlobals())

it('keeps every cue, the outcome and the practice time out of a due projection', async () => {
  fetch.mockResolvedValue(Response.json(view))
  const due = await readGuidedReview('lab', target, signal)
  expect(due).toMatchObject({
    title: null, source_title: null, source_label: null, source_href: null, hint: null, answer: null, reference: null,
    outcome: null, practised_at: null, needs_rating: false, self_assessment: null, question: 'Q?',
    check: { kind: 'objective', options: { A: 'One' }, multi: false },
  })
})

it('drops the answer options of a private binding and fills the fields an older server does not send', async () => {
  const { binding, check, outcome, practised_at, needs_rating, self_assessment, submitted_at, can_remind, ...old } = view
  void binding, check, outcome, practised_at, needs_rating, self_assessment, submitted_at, can_remind
  fetch.mockResolvedValueOnce(Response.json({ ...old, phase: 'checked' }))
  expect(await readGuidedReview('lab', target, signal)).toMatchObject({
    binding: 'private', check: null, outcome: null, needs_rating: false, notice: null, remind: false, can_remind: false, window: null,
    scheduled_at: null, submitted_at: null, self_assessment: null, practised_at: null,
  })
  fetch.mockResolvedValueOnce(Response.json({ ...view, binding: 'private', phase: 'checked' }))
  expect((await readGuidedReview('lab', target, signal)).check).toBeNull()
})

it('rejects an unknown outcome or notice state instead of guessing one', async () => {
  fetch.mockResolvedValueOnce(Response.json({ ...view, phase: 'checked', outcome: { ...view.outcome, state: 'saved' } }))
  await expect(readGuidedReview('lab', target, signal)).rejects.toThrow('Invalid guided review')
  fetch.mockResolvedValueOnce(Response.json({ ...view, phase: 'checked', notice: { state: 'sent', reason: null, available_at: null } }))
  await expect(readGuidedReview('lab', target, signal)).rejects.toThrow('Invalid guided review')
})

it('posts the whole command, command id included, and refuses a command for another revision', async () => {
  fetch.mockResolvedValue(Response.json({ ...view, phase: 'checked' }))
  await submitGuidedReviewAction('lab', target, {
    command_id: commandId, revision: 2, version: 5, action: 'check', answer: 'A', confidence: 3,
  }, signal)
  const [url, init] = fetch.mock.calls[0]
  expect(String(url)).toContain('/api/study-reviews/' + target.id + '/guided?revision=2')
  expect(JSON.parse(String(init?.body))).toEqual({ command_id: commandId, revision: 2, version: 5, action: 'check', answer: 'A', confidence: 3 })
  await expect(submitGuidedReviewAction('lab', target, { revision: 3, version: 5, action: 'help' }, signal)).rejects.toThrow('mismatch')
})

it('maps a command receipt lookup to saved, unavailable or missing, and rejects anything it cannot confirm', async () => {
  const receipt = { command_id: commandId, action: 'guided:check', review_id: target.id, revision: 2, accepted_at: 1, available: true }
  fetch.mockResolvedValueOnce(Response.json(receipt))
  expect(await readCommand('lab', commandId, signal)).toEqual({ state: 'saved', receipt })
  fetch.mockResolvedValueOnce(Response.json({ ...receipt, available: false }))
  expect(await readCommand('lab', commandId, signal)).toEqual({ state: 'unavailable' })
  fetch.mockResolvedValueOnce(Response.json({ detail: { code: 'review_unavailable', message: 'x' } }, { status: 404 }))
  expect(await readCommand('lab', commandId, signal)).toEqual({ state: 'unavailable' })
  fetch.mockResolvedValueOnce(Response.json({ detail: { code: 'receipt_missing', message: 'x' } }, { status: 404 }))
  expect(await readCommand('lab', commandId, signal)).toEqual({ state: 'missing' })
  // A source that cannot be read for a moment, a generic 404 and a receipt for another command all stay unconfirmed.
  fetch.mockResolvedValueOnce(new Response(null, { status: 503 }))
  await expect(readCommand('lab', commandId, signal)).rejects.toBeInstanceOf(StudyReviewHttpError)
  fetch.mockResolvedValueOnce(Response.json({ detail: 'This review is unavailable.' }, { status: 404 }))
  await expect(readCommand('lab', commandId, signal)).rejects.toMatchObject({ status: 404 })
  fetch.mockResolvedValueOnce(Response.json({ ...receipt, command_id: 'other' }))
  await expect(readCommand('lab', commandId, signal)).rejects.toThrow('Invalid command receipt')
  fetch.mockResolvedValueOnce(Response.json({ ...receipt, action: 'admit' }))
  await expect(readCommand('lab', commandId, signal)).rejects.toThrow('Invalid command receipt')
  expect(String(fetch.mock.calls[0][0])).toContain('/api/study-reviews/commands/' + commandId)
})

it('lists due notices and acknowledges or stops one with a command id', async () => {
  const notice = { notice_id: 'a'.repeat(32), review_id: target.id, revision: 2, due_at: 1, available_at: 2, href: '/responsibilities?x=1', why: { trigger: 'check_due' } }
  fetch.mockResolvedValueOnce(Response.json({ items: [notice], count: 1 }))
  expect(await listDueNotices('lab', signal)).toEqual([notice])
  fetch.mockResolvedValueOnce(Response.json({ items: [{ ...notice, href: 5 }], count: 1 }))
  await expect(listDueNotices('lab', signal)).rejects.toThrow('Invalid due check list')
  fetch.mockResolvedValueOnce(Response.json({ state: 'acknowledged', reason: null, available_at: 2 }))
  await acknowledgeNotice('lab', notice.notice_id, { command_id: commandId, reason: 'not_now' }, signal)
  fetch.mockResolvedValueOnce(Response.json({ state: 'suppressed', reason: 'opt_in_off', available_at: null }))
  await stopNotice('lab', notice.notice_id, { command_id: commandId }, signal)
  const calls = fetch.mock.calls.slice(2)
  expect(String(calls[0][0])).toContain('/api/study-reviews/notices/' + notice.notice_id + '/acknowledge')
  expect(JSON.parse(String(calls[0][1]?.body))).toEqual({ command_id: commandId, reason: 'not_now' })
  expect(String(calls[1][0])).toContain('/notices/' + notice.notice_id + '/stop')
  fetch.mockResolvedValueOnce(Response.json({ state: 'sent' }))
  await expect(stopNotice('lab', notice.notice_id, { command_id: commandId }, signal)).rejects.toThrow('Invalid due check notice')
})

it('carries the availability reason through', async () => {
  fetch.mockResolvedValueOnce(Response.json({ enabled: false, can_prepare: false, reason: 'unavailable' }))
  expect(await reviewEnabled('lab', signal)).toEqual({ enabled: false, canPrepare: false, reason: 'unavailable' })
  fetch.mockResolvedValueOnce(Response.json({ enabled: true, can_prepare: true }))
  expect(await reviewEnabled('lab', signal)).toEqual({ enabled: true, canPrepare: true, reason: '' })
})
