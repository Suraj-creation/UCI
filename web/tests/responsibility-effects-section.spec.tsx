import React from 'react'
import '@testing-library/jest-dom/vitest'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { EffectsSection } from '@/features/responsibilities/EffectsSection'
import { ensureEffectsStrings } from '@/features/responsibilities/effectsStrings'
import { effectDisposition } from '@/features/responsibilities/effectsApi'
import type { ExactEffectReview } from '@/features/responsibilities/useEffects'
import {
  effectDetail,
  effectsView,
  effectStamp,
  expiredEffectDetail,
  messagePayload,
  intentId,
  actionId,
  approvalId,
  attemptId,
  historyViews,
  testMessageCost,
} from './fixtures/responsibility-effects'
import { availability, owner, parentId, summary } from './fixtures/responsibilities'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import enApp from '@/locales/en/app.json'

// The receipt tests exercise command state and content. Tooltip overlays have their own suite.
vi.mock('@/shared/ui/Tooltip', () => ({
  Tooltip: ({ children }: { children: React.ReactNode }) => children,
}))

let language = createInstance()
let currentDetail = effectDetail()
let currentView = effectsView()
let live = true
let fetch: ReturnType<typeof vi.fn<(url: string, options?: RequestInit) => Promise<Response>>>
let posts: Record<string, unknown>[]
const P = 'responsibilitiesEffects.'
const word = (key: string) => language.t(P + key)
const exactPin = { intent: intentId, action: actionId, approval: approvalId, revision: 1 }
const flush = (ms = 0) =>
  act(async () => {
    await vi.advanceTimersByTimeAsync(ms)
  })
const gate = () => ({ owner, availability, current: () => live })
const result = (command: Record<string, unknown>, outcome = 'applied') => ({
  protocol_version: '1.0',
  command_id: command.command_id,
  operation: (command.command as Record<string, unknown>).operation,
  outcome,
  reason: 'recorded',
  intent_id: intentId,
  generation: 1,
  action_id: actionId,
  approval_id: null,
  attempt_id: null,
  lookup_id: null,
  duplicate: false,
})
function mount(record = summary(1), review?: ExactEffectReview) {
  const g = gate()
  const tree = (r: typeof record, pin = review, context = g) => (
    <I18nextProvider i18n={language}>
      <EffectsSection gate={context} record={r} readCurrent review={pin} />
    </I18nextProvider>
  )
  const out = render(tree(record))
  return { ...out, update: (r: typeof record, pin = review, context = g) =>
    out.rerender(tree(r, pin, context)) }
}
beforeEach(async () => {
  language = createInstance()
  await language.init({
    lng: 'en',
    fallbackLng: 'en',
    ns: ['app'],
    defaultNS: 'app',
    keySeparator: false,
    resources: { en: { app: { ...enApp } } },
    interpolation: { escapeValue: false },
  })
  await ensureEffectsStrings(language, 'en')
  // Dialog autofocus can open the close button's lazy tooltip during a timer flush.
  await import('@/shared/ui/TooltipLayer')
  vi.useFakeTimers({
    toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'],
  })
  vi.setSystemTime(new Date(effectStamp))
  sessionStorage.clear()
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  live = true
  currentDetail = effectDetail()
  currentView = effectsView()
  posts = []
  fetch = vi.fn(async (url: string, options: RequestInit = {}) => {
    if (options.method === 'POST') {
      const env = JSON.parse(String(options.body))
      posts.push(env)
      return Response.json(result(env))
    }
    if (url.includes('/effect-commands/'))
      return Response.json(
        {
          protocol_version: '1.0',
          error: { code: 'original_unresolved', message: 'unresolved', outcome: 'unknown' },
        },
        { status: 503 }
      )
    return Response.json(url.includes('/effects/') ? currentDetail : currentView)
  })
  vi.stubGlobal('fetch', fetch)
})
afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

it('shows all exact content and authority context without rendering markup or claiming real execution', async () => {
  const out = mount()
  await flush()
  expect(screen.getByRole('heading', { name: word('effectsTitle') })).toBeTruthy()
  expect(screen.getByText(word('testOnly'))).toBeTruthy()
  expect(
    screen.getByText(messagePayload().body, { exact: true, normalizer: v => v })
  ).toBeTruthy()
  expect(out.container.querySelector('img,iframe,video,audio,script')).toBeNull()
  for (const text of [
    'alice',
    'ws_test',
    'test-recipient',
    'test-audience',
    'One test message',
    'Exact subject',
  ])
    expect(screen.getAllByText(text).length).toBeGreaterThan(0)
  expect(screen.getByRole('button', { name: word('approveRun') })).not.toBeDisabled()
  expect(screen.queryByRole('button', { name: /^send$/i })).toBeNull()
})
it('explains a scheduled hold on the current review without offering a replacement review', async () => {
  currentDetail = effectDetail({
    approval: { ...effectDetail().approval, review_context: null },
    decision_availability: 'waiting_for_window',
  })
  mount()
  await flush()
  expect(screen.getByText('This review is paused during quiet hours. Check again when quiet hours end.')).toBeVisible()
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  expect(screen.getByRole('button', { name: word('rejectAction') })).toBeDisabled()
  expect(screen.queryByRole('button', { name: word('renewReview') })).toBeNull()
  expect(screen.queryByText(word('staleReview'))).toBeNull()
  expect(fetch.mock.calls.some(([url]) => String(url).includes('include_decision=true'))).toBe(true)
  expect(posts).toHaveLength(0)
})

it.each([false, true])('shows owner-confirmed expiry even with a lagging clock (pinned: %s)', async pinned => {
  currentDetail = expiredEffectDetail()
  mount(summary(1), pinned ? exactPin : undefined)
  await flush()
  const notice = screen.getByText('The decision window for this saved review has ended.')
  expect(notice).toBeVisible()
  expect(screen.getByTestId('effect-full-content')).toBeVisible()
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  expect(screen.queryByRole('button', { name: word('rejectAction') })).toBeNull()
  expect(screen.queryByText(word('approveNote'))).toBeNull()
  expect(screen.queryByText(word('historicalNote'))).toBeNull()
  const fresh = screen.queryByRole('button', { name: word('renewReview') })
  if (pinned) {
    expect(fresh).toBeNull()
    expect(screen.getByRole('heading', { name: word('exactReview') })).toHaveFocus()
  } else expect(fresh).toBeEnabled()
  expect(fetch.mock.calls.some(([url]) => url.includes('include_review_expiry=true'))).toBe(true)
  expect(posts).toHaveLength(0)
})

it.each(['forward grant deadline', 'approval version', 'recorded decision'])(
  'withholds a contradictory expiry reply on the same pin (%s)', async contradiction => {
    const expired = expiredEffectDetail()
    const saved: (typeof expired.approval_history)[number] = {
      ...expired.approval_history[0],
      ...(contradiction === 'approval version'
        ? { control_version: expired.approval.control_version + 1 }
        : { decision: 'rejected', decided_at: effectStamp }),
    }
    currentDetail = {
      ...expired,
      ...(contradiction === 'forward grant deadline'
        ? { permission: { ...expired.permission, forward_expires_at: expired.approval.expires_at } }
        : { approval_history: [saved] }),
    }
    mount(summary(1), exactPin)
    await flush()
    expect(screen.queryByText('The decision window for this saved review has ended.')).toBeNull()
    expect(screen.queryByTestId('effect-full-content')).toBeNull()
    expect(screen.getByText('This review changed or is unavailable. Return to the inbox to check what needs attention.'))
      .toBeVisible()
    expect(posts).toHaveLength(0)
  }
)

it('keeps the existing expired preparation copy in the request form', async () => {
  const out = mount()
  out.update(summary(1), undefined, {
    ...gate(), availability: { ...availability, evaluation_expires_at: effectStamp },
  })
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('newAction') }))
  const dialog = within(screen.getByRole('dialog'))
  expect(dialog.getByText(/This exact review has expired\. Start a fresh review before deciding\./))
    .toBeVisible()
  expect(dialog.queryByText(/The decision window for this saved review has ended\./)).toBeNull()
  expect(posts).toHaveLength(0)
})

it.each(['account', 'workspace', 'epoch'])('withholds an expiry response with another %s', async field => {
  const raw = expiredEffectDetail()
  const payload = {
    ...raw.action.payload,
    ...(field === 'account' ? { account_id: 'other' } : {}),
    ...(field === 'workspace' ? { workspace_id: 'ws_other' } : {}),
    ...(field === 'epoch' ? { store_epoch: attemptId } : {}),
  }
  currentDetail = effectDetail({
    ...raw,
    action: { ...raw.action, payload },
    approval: { ...raw.approval, intended_approver: payload.account_id },
  })
  mount(summary(1), exactPin)
  await flush()
  expect(screen.queryByTestId('effect-full-content')).toBeNull()
  expect(screen.queryByText(word('savedReviewExpired'))).toBeNull()
  expect(posts).toHaveLength(0)
})

it.each(['parent', 'pin', 'scope'])('discards a late expiry GET for a changed %s', async change => {
  let deliver!: (response: Response) => void
  const late = new Promise<Response>(resolve => { deliver = resolve })
  let held = false
  fetch.mockImplementation(async url => {
    if (!url.includes('/effects/')) return Response.json(currentView)
    if (held) return Response.json(expiredEffectDetail())
    held = true
    return late
  })
  const out = mount(summary(1), exactPin)
  await flush()
  expect(held).toBe(true)
  if (change === 'parent') out.update(summary(2))
  else if (change === 'pin') out.update(summary(1), { ...exactPin, revision: 2 })
  else {
    const workspace = 'ws_other'
    out.update(summary(1), exactPin, {
      ...gate(), availability: { ...availability, workspace_id: workspace },
      owner: { ...owner, workspace },
    })
  }
  deliver(Response.json(expiredEffectDetail()))
  await flush(2000)
  expect(screen.queryByText(word('savedReviewExpired'))).toBeNull()
  expect(screen.queryByTestId('effect-full-content')).toBeNull()
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  expect(posts).toHaveLength(0)
})

it('keeps forward browser skew and an old no-context wire response distinct from confirmed expiry', async () => {
  vi.setSystemTime(new Date('2026-11-16T10:06:00Z'))
  mount()
  await flush()
  const notice = 'The decision window for this saved review has ended.'
  expect(screen.queryByText(notice)).toBeNull()
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  currentDetail = effectDetail({ approval: { ...currentDetail.approval, review_context: null },
    decision_availability: 'unavailable' })
  await flush(2000)
  expect(screen.queryByText(notice)).toBeNull()
  expect(screen.getByText(word('staleReview'))).toBeVisible()
  expect(screen.getByRole('button', { name: word('rejectAction') })).toBeDisabled()
  expect(posts).toHaveLength(0)
})

it('offers an explicit revision of withheld text without redisplaying the previous content', async () => {
  const current = effectDetail()
  currentDetail = effectDetail({
    action: null,
    approval: { ...current.approval, review_context: null },
    action_history: current.action_history,
    approval_history: [],
    decision_availability: 'outbound_content_refused',
  })
  mount()
  await flush()
  expect(screen.getByText(word('outboundContentRefused'))).toBeVisible()
  expect(screen.queryByTestId('effect-full-content')).toBeNull()
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: word('reviseAction') }))
  const dialog = within(screen.getByRole('dialog'))
  expect(dialog.getByRole('textbox', { name: word('subject') })).toHaveValue('')
  expect(dialog.getByRole('textbox', { name: word('body') })).toHaveValue('')
  expect(posts).toHaveLength(0)
})

it('focuses saved metadata for an immutable held notice without offering to revise it', async () => {
  const current = effectDetail()
  currentDetail = effectDetail({
    action: null,
    approval: { ...current.approval, review_context: null },
    action_history: current.action_history,
    approval_history: current.approval_history,
    decision_availability: 'outbound_notice_content_refused',
  })
  mount()
  await flush()
  expect(screen.getByText(word('outboundContentRefused'))).toBeVisible()
  expect(screen.queryByRole('button', { name: word('reviseAction') })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: word('viewSavedAction') }))
  expect(screen.getByRole('region', { name: word('actionPermission') })).toHaveFocus()
  expect(posts).toHaveLength(0)
})

it('takes the learner to the current permission after a confirmed refusal', async () => {
  currentDetail = effectDetail({
    permission: { ...effectDetail().permission, forward_active: false },
    approval: { ...effectDetail().approval, status: 'invalidated', review_context: null },
    decision_availability: 'permission_refused',
  })
  mount()
  await flush()
  expect(screen.getByText('AVEN blocked this test action because its permission ended.')).toBeVisible()
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  expect(screen.queryByRole('button', { name: word('renewReview') })).toBeNull()
  expect(screen.queryByText(word('waitingForReviewWindow'))).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'View permission' }))
  expect(screen.getByRole('region', { name: 'Action permission' })).toHaveFocus()
  expect(posts).toHaveLength(0)
})

it('takes the learner to the saved action when the standing policy refused it', async () => {
  currentDetail = effectDetail({
    approval: { ...effectDetail().approval, review_context: null },
    decision_availability: 'occurrence_policy_refused',
  })
  mount()
  await flush()
  expect(screen.getByText(word('occurrencePolicyRefused'))).toBeVisible()
  expect(screen.queryByRole('button', { name: word('viewPermission') })).toBeNull()
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'View saved action' }))
  expect(screen.getByText(word('messageOperation'))).toHaveFocus()
  expect(posts).toHaveLength(0)
})

it('explains a confirmed excluded target in the request form and focuses allowed choices', async () => {
  const original = fetch.getMockImplementation()!
  let complete = () => {}
  const inFlight = new Promise<void>(resolve => { complete = resolve })
  fetch.mockImplementation(async (url: string, options: RequestInit = {}) => {
    if (options.method !== 'POST') return original(url, options)
    const envelope = JSON.parse(String(options.body))
    posts.push(envelope)
    await inFlight
    return Response.json({
      ...result(envelope, 'rejected'),
      reason: 'unsupported_target',
      intent_id: null,
      generation: null,
      action_id: null,
    }, { status: 409 })
  })
  mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('newAction') }))
  await flush()
  const dialog = within(screen.getByRole('dialog'))
  fireEvent.change(dialog.getByRole('textbox', { name: word('permissionName') }), { target: { value: 'New test action' } })
  fireEvent.click(dialog.getByRole('checkbox'))
  fireEvent.click(dialog.getByRole('button', { name: word('prepareAction') }))
  const select = dialog.getByLabelText(word('testTarget'))
  expect(select).toBeDisabled()
  complete()
  await flush()
  expect(dialog.getByText('AVEN blocked this test action because the destination is outside your test permissions.')).toBeVisible()
  fireEvent.click(dialog.getByRole('button', { name: 'View allowed destinations' }))
  expect(select).toHaveFocus()
  const document = dialog.getByRole<HTMLOptionElement>('option', { name: /test-document/ })
  fireEvent.change(select, { target: { value: document.value } })
  expect(dialog.queryByText(word('targetRefused'))).toBeNull()
  expect(posts).toHaveLength(1)
})

it('requires an explicit choice when the selected destination disappears', async () => {
  const catalogue = effectsView().catalogue
  currentView = effectsView({ catalogue: [...catalogue, { ...catalogue[0], audience: 'test-other-audience' }] })
  mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('newAction') }))
  await flush()
  const dialog = within(screen.getByRole('dialog'))
  expect(dialog.getByRole('option', { name: 'Send test message · test-recipient · test-audience' })).toBeVisible()
  expect(dialog.getByRole('option', { name: 'Send test message · test-recipient · test-other-audience' })).toBeVisible()
  fireEvent.change(dialog.getByRole('textbox', { name: word('permissionName') }), { target: { value: 'New test action' } })
  fireEvent.click(dialog.getByRole('checkbox'))
  expect(dialog.getByRole('button', { name: word('prepareAction') })).toBeEnabled()
  currentView = effectsView({ catalogue: [effectsView().catalogue[1]] })
  await flush(2000)
  const select = dialog.getByLabelText(word('testTarget'))
  expect(select).toHaveValue('')
  expect(dialog.getByRole('button', { name: word('prepareAction') })).toBeDisabled()
  fireEvent.change(select, { target: { value: dialog.getByRole<HTMLOptionElement>('option', { name: /test-document/ }).value } })
  expect(dialog.getByRole('button', { name: word('prepareAction') })).toBeEnabled()
  expect(posts).toHaveLength(0)
})

it.each([0, 1])('preserves the original outcome and distinguishes a recorded call (%s)', async observed => {
  const current = effectDetail()
  currentDetail = effectDetail({
    approval: { ...current.approval, status: 'consumed', decision: 'approved', decided_at: effectStamp, consumed_at: effectStamp, review_context: null },
    attempt: {
      attempt_id: attemptId, action_id: actionId, admitted_at: effectStamp,
      outcome: 'failed', usage_state: 'final', stop_state: 'stopped',
      possible_invocations: 1, observed_invocations: observed, committed_effects: 0,
    },
    decision_availability: observed ? 'unavailable' : 'blocked_before_invocation',
  })
  mount()
  await flush()
  const original = screen.getByRole('region', { name: word('outcomeTitle') })
  expect(within(original).getByText(word('outcomeFailed'))).toBeVisible()
  const saved = screen.queryByRole('button', { name: 'View saved outcome' })
  if (observed) {
    expect(saved).toBeNull()
  } else {
    expect(screen.getByText('AVEN blocked this test action before the test receiver recorded a call.')).toBeVisible()
    fireEvent.click(saved!)
    expect(original).toHaveFocus()
  }
  expect(posts).toHaveLength(0)
})

it('approves the exact displayed review once and blocks a replacement occurrence after a lost reply', async () => {
  const first = fetch.getMockImplementation()!
  fetch.mockImplementation(async (url: string, opts?: RequestInit) => {
    if (opts?.method === 'POST') {
      posts.push(JSON.parse(String(opts.body)))
      throw Error('lost response')
    }
    return first(url, opts)
  })
  mount()
  await flush()
  const approve = screen.getByRole('button', { name: word('approveRun') })
  fireEvent.click(approve)
  fireEvent.click(approve)
  await flush()
  expect(posts).toHaveLength(1)
  expect(posts[0]).toMatchObject({
    command: {
      operation: 'approve',
      intent_id: intentId,
      action_id: actionId,
      digest: 'a'.repeat(64),
      approval_id: currentDetail.approval.approval_id,
      review_revision: 1,
      review_context: 'original-session-context',
      expected_record_version: 2,
      expected_scope_version: 1,
      expected_control_version: 1,
    },
  })
  expect(screen.getByText(word('receiptPending'))).toBeTruthy()
  expect(screen.getByRole('button', { name: word('newAction') })).toBeDisabled()
  const saved = Array.from({ length: sessionStorage.length }, (_, i) =>
    sessionStorage.getItem(sessionStorage.key(i)!)
  ).join('')
  expect(saved).toContain(String(posts[0].command_id))
  expect(saved).not.toContain('original-session-context')
  expect(saved).not.toContain('Exact subject')
  fireEvent.click(screen.getByRole('button', { name: word('inspectReceipt') }))
  await flush()
  expect(posts).toHaveLength(1)
  expect(screen.getByText(word('receiptPending'))).toBeTruthy()
})

it('settles a correlated native no-apply 503 and waits for an explicit human retry', async () => {
  const original = fetch.getMockImplementation()!
  fetch.mockImplementation(async (url: string, options?: RequestInit) => {
    if (options?.method !== 'POST') return original(url, options)
    const env = JSON.parse(String(options.body))
    posts.push(env)
    if (posts.length === 1)
      return Response.json(
        {
          protocol_version: '1.0',
          error: {
            code: 'transaction_deadline',
            message: 'Transaction deadline.',
            outcome: 'not_applied',
            command_id: env.command_id,
          },
        },
        { status: 503 }
      )
    return Response.json(result(env))
  })
  mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('approveRun') }))
  await flush()
  expect(screen.getByText(word('rejected'))).toBeTruthy()
  expect(screen.queryByText(word('receiptPending'))).toBeNull()
  expect(sessionStorage.length).toBe(0)
  await flush(2000)
  expect(screen.getByRole('button', { name: word('approveRun') })).not.toBeDisabled()
  expect(posts).toHaveLength(1)
  fireEvent.click(screen.getByRole('button', { name: word('approveRun') }))
  await flush()
  expect(posts).toHaveLength(2)
  expect(posts[1].command_id).not.toBe(posts[0].command_id)
})

it.each([
  'unknown',
  'wrong_id',
  'missing_id',
  'unknown_code',
  'storage_outcome_unknown',
  'operation_unfinished',
  'unfinished_operation',
  'original_unresolved',
  'malformed_protocol',
  'extra_key',
  'disconnected',
] as const)(
  'keeps an unqualified native failure unresolved after remount (%s)',
  async failure => {
    const original = fetch.getMockImplementation()!
    fetch.mockImplementation(async (url: string, options?: RequestInit) => {
      if (options?.method !== 'POST') return original(url, options)
      const env = JSON.parse(String(options.body))
      posts.push(env)
      if (failure === 'disconnected') throw Error('lost response')
      const error = {
        code:
          failure === 'unknown_code'
            ? 'proxy_guessed_no_apply'
            : [
                  'storage_outcome_unknown',
                  'operation_unfinished',
                  'unfinished_operation',
                  'original_unresolved',
                ].includes(failure)
              ? failure
              : 'transaction_deadline',
        message: 'Transaction deadline.',
        outcome: failure === 'unknown' ? 'unknown' : 'not_applied',
        ...(failure === 'missing_id'
          ? {}
          : {
              command_id:
                failure === 'wrong_id'
                  ? '00000000-0000-4000-8000-000000000099'
                  : env.command_id,
            }),
      }
      return Response.json(
        {
          protocol_version: failure === 'malformed_protocol' ? '2.0' : '1.0',
          error,
          ...(failure === 'extra_key' ? { untrusted: true } : {}),
        },
        { status: 503 }
      )
    })
    const first = mount()
    await flush()
    fireEvent.click(screen.getByRole('button', { name: word('approveRun') }))
    await flush()
    expect(screen.getByText(word('receiptPending'))).toBeTruthy()
    first.unmount()
    mount()
    await flush()
    expect(screen.getByText(word('receiptPending'))).toBeTruthy()
    expect(screen.getByRole('button', { name: word('newAction') })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: word('inspectReceipt') }))
    await flush()
    expect(screen.getByText(word('receiptPending'))).toBeTruthy()
    expect(posts).toHaveLength(1)
  }
)

it('settles pre-body 422 invalid_request without an ID for an oversized UTF-8 request and preserves an editable draft', async () => {
  currentView = effectsView({ intents: [] })
  const original = fetch.getMockImplementation()!
  fetch.mockImplementation(async (url: string, options?: RequestInit) => {
    if (options?.method !== 'POST') return original(url, options)
    const body = String(options.body)
    expect(new TextEncoder().encode(body).byteLength).toBeGreaterThan(32768)
    posts.push(JSON.parse(body))
    return Response.json(
      {
        protocol_version: '1.0',
        error: { code: 'invalid_request', message: 'Invalid request.', outcome: 'not_applied' },
      },
      { status: 422 }
    )
  })
  mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('newAction') }))
  const dialog = screen.getByRole('dialog')
  fireEvent.change(within(dialog).getByLabelText(word('permissionName')), {
    target: { value: 'One bounded draft' },
  })
  fireEvent.change(within(dialog).getByLabelText(word('body')), {
    target: { value: '汉'.repeat(12000) },
  })
  fireEvent.click(within(dialog).getByLabelText(word('acceptPreparation')))
  fireEvent.click(within(dialog).getByRole('button', { name: word('prepareAction') }))
  await flush()
  expect(within(dialog).getByText(word('rejected'))).toBeTruthy()
  expect(screen.queryByText(word('receiptPending'))).toBeNull()
  expect(sessionStorage.length).toBe(0)
  expect(
    (within(dialog).getByLabelText(word('body')) as HTMLTextAreaElement).value
  ).toHaveLength(12000)
  fireEvent.change(within(dialog).getByLabelText(word('body')), {
    target: { value: 'Shorter explicit revision' },
  })
  await flush(2000)
  expect(within(dialog).getByRole('button', { name: word('prepareAction') })).not.toBeDisabled()
  expect(posts).toHaveLength(1)
})

it('keeps a late native no-apply proof unresolved after the qualified owner becomes stale', async () => {
  const original = fetch.getMockImplementation()!
  let release: (reply: Response) => void = () => undefined
  fetch.mockImplementation(async (url: string, options?: RequestInit) => {
    if (options?.method !== 'POST') return original(url, options)
    const env = JSON.parse(String(options.body))
    posts.push(env)
    return new Promise<Response>(resolve => {
      release = resolve
    })
  })
  const first = mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('approveRun') }))
  await flush()
  live = false
  await act(async () =>
    release(
      Response.json(
        {
          protocol_version: '1.0',
          error: {
            code: 'transaction_deadline',
            message: 'Transaction deadline.',
            outcome: 'not_applied',
            command_id: posts[0].command_id,
          },
        },
        { status: 503 }
      )
    )
  )
  await act(async () => {
    first.unmount()
    live = true
    mount()
  })
  await flush()
  expect(screen.getByText(word('receiptPending'))).toBeTruthy()
  expect(screen.getByRole('button', { name: word('newAction') })).toBeDisabled()
  expect(posts).toHaveLength(1)
})
it('keeps native no-apply API proofs unknown for a stale owner and original GET', async () => {
  const pending = {
    command_id: '00000000-0000-4000-8000-000000000002',
    target_id: parentId,
    operation: 'approve' as const,
    created_at: Date.now(),
  }
  const envelope = {
    protocol_version: '1.0' as const,
    command_id: pending.command_id,
    command: {
      operation: 'approve' as const,
      expected_record_version: 2,
      expected_scope_version: 1,
      expected_control_version: 1,
      intent_id: intentId,
      action_id: actionId,
      approval_id: currentDetail.approval.approval_id,
      digest: 'a'.repeat(64),
      review_revision: 1,
      review_context: 'original-session-context',
    },
  }
  fetch.mockImplementation(async (_url: string, options?: RequestInit) => {
    if (options?.method === 'POST') live = false
    return Response.json(
      {
        protocol_version: '1.0',
        error: {
          code: 'transaction_deadline',
          message: 'Transaction deadline.',
          outcome: 'not_applied',
          command_id: pending.command_id,
        },
      },
      { status: 503 }
    )
  })
  expect((await effectDisposition(owner, pending, () => live, envelope)).kind).toBe('unknown')
  live = true
  expect((await effectDisposition(owner, pending, () => live)).kind).toBe('unknown')
})
it('suppresses a stale review immediately on a newer parent cut and on expiry', async () => {
  const out = mount()
  await flush()
  out.update(summary(2))
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  out.update(summary(1))
  await flush(5 * 60 * 1000)
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  expect(screen.getByRole('button', { name: word('renewReview') })).toBeTruthy()
})
it('keeps confirmed effect, unknown usage and stop evidence separate and only queries the original', async () => {
  currentDetail = effectDetail({
    attempt: {
      attempt_id: attemptId,
      action_id: actionId,
      admitted_at: effectStamp,
      outcome: 'succeeded',
      usage_state: 'unknown',
      stop_state: 'unknown',
      possible_invocations: 1,
      observed_invocations: 1,
      committed_effects: 1,
    },
    approval: {
      ...currentDetail.approval,
      status: 'consumed',
      decision: 'approved',
      decided_at: effectStamp,
      consumed_at: effectStamp,
      review_context: null,
    },
  })
  mount()
  await flush()
  expect(screen.getByText(word('outcomeSucceeded'))).toBeTruthy()
  expect(screen.getByText(word('usageUnknown'))).toBeTruthy()
  expect(screen.getByText(word('stopUnknown'))).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: word('lookupOriginal') }))
  await flush()
  expect(posts[0]).toMatchObject({
    command: { operation: 'lookup', intent_id: intentId, action_id: actionId },
  })
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
})
it.each([
  [
    'en',
    'The original test operation is recorded as failed.',
    'Final usage is recorded for the original operation.',
    'A definitive stop is recorded for the original test operation.',
  ],
  [
    'zh',
    '原测试操作已记录为失败。',
    '原操作的最终用量已记录。',
    '原测试操作已记录为确定停止。',
  ],
  [
    'fr',
    "L'opération de test d'origine est enregistrée comme ayant échoué.",
    "L'usage final de l'opération d'origine est enregistré.",
    "Un arrêt définitif est enregistré pour l'opération de test d'origine.",
  ],
  [
    'de',
    'Der ursprüngliche Testvorgang ist als fehlgeschlagen erfasst.',
    'Die endgültige Nutzung des ursprünglichen Vorgangs ist erfasst.',
    'Ein endgültiger Stopp des ursprünglichen Testvorgangs ist erfasst.',
  ],
  [
    'uk',
    'Початкову тестову операцію записано як невдалу.',
    'Остаточне використання початкової операції записано.',
    'Остаточну зупинку початкової тестової операції записано.',
  ],
  [
    'pl',
    'Pierwotną operację testową zapisano jako nieudaną.',
    'Zapisano ostateczne zużycie pierwotnej operacji.',
    'Zapisano ostateczne zatrzymanie pierwotnej operacji testowej.',
  ],
] as const)(
  'renders locally recorded failure, final usage and stop without attributing zero calls to a receiver (%s)',
  async (locale, failure, finalUsage, stop) => {
    await ensureEffectsStrings(language, locale)
    await language.changeLanguage(locale)
    currentDetail = effectDetail({
      attempt: {
        attempt_id: attemptId,
        action_id: actionId,
        admitted_at: effectStamp,
        outcome: 'failed',
        usage_state: 'final',
        stop_state: 'stopped',
        possible_invocations: 1,
        observed_invocations: 0,
        committed_effects: 0,
      },
      approval: {
        ...currentDetail.approval,
        status: 'consumed',
        decision: 'approved',
        decided_at: effectStamp,
        consumed_at: effectStamp,
        review_context: null,
      },
    })
    mount()
    await flush()
    const outcome = screen.getByRole('region', { name: word('outcomeTitle') })
    expect(within(outcome).getByText(failure)).toBeTruthy()
    expect(within(outcome).getByText(finalUsage)).toBeTruthy()
    expect(within(outcome).getByText(stop)).toBeTruthy()
    expect(
      within(outcome).getByText(
        language.t(P + 'invocations', { possible: 1, observed: 0, effects: 0 })
      )
    ).toBeTruthy()
    expect(
      within(outcome).queryByText(/failed by the test receiver|test receiver has confirmed/i)
    ).toBeNull()
    expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  }
)
it('submits a named explicit one-occurrence preparation with untouched draft text and clipped deadlines', async () => {
  currentView = effectsView({ intents: [] })
  mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('newAction') }))
  const dialog = screen.getByRole('dialog')
  fireEvent.change(within(dialog).getByLabelText(word('permissionName')), {
    target: { value: 'One bounded message' },
  })
  fireEvent.change(within(dialog).getByLabelText(word('subject')), {
    target: { value: '  subject  ' },
  })
  fireEvent.change(within(dialog).getByLabelText(word('body')), {
    target: { value: '  body\nend  ' },
  })
  expect(within(dialog).getByRole('button', { name: word('prepareAction') })).toBeDisabled()
  fireEvent.click(within(dialog).getByLabelText(word('acceptPreparation')))
  fireEvent.click(within(dialog).getByRole('button', { name: word('prepareAction') }))
  await flush()
  expect(posts).toHaveLength(1)
  expect(posts[0]).toMatchObject({
    command: {
      operation: 'request_intent',
      permission_name: 'One bounded message',
      accept_preparation: true,
      draft: {
        operation: 'message.send',
        target: 'test-recipient',
        audience: 'test-audience',
        subject: '  subject  ',
        body: '  body\nend  ',
      },
      forward_expires_at: '2026-11-16T10:10:00.000Z',
      recovery_expires_at: '2026-11-16T10:10:00.000Z',
    },
  })
})
it('shows canonical review but fails closed when receiver availability or access is lost', async () => {
  currentView = effectsView({
    provider_available: false,
    provider_reason: 'receiver_unavailable',
  })
  mount()
  await flush()
  expect(screen.getByText('Exact subject')).toBeTruthy()
  expect(screen.getByText(word('providerUnavailable'))).toBeTruthy()
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  live = false
  await flush(2000)
  expect(posts).toHaveLength(0)
})
it('retains unresolved command IDs across remounts and clears them on native account change', async () => {
  fetch.mockImplementation(async (url: string, opts?: RequestInit) => {
    if (opts?.method === 'POST') {
      posts.push(JSON.parse(String(opts.body)))
      throw Error('lost')
    }
    return Response.json(url.includes('/effects/') ? currentDetail : currentView)
  })
  const first = mount()
  await flush()
  fireEvent.click(screen.getByRole('button', { name: word('approveRun') }))
  await flush()
  first.unmount()
  mount()
  await flush()
  expect(screen.getByText(word('receiptPending'))).toBeTruthy()
  expect(screen.getByRole('button', { name: word('newAction') })).toBeDisabled()
  expect(posts).toHaveLength(1)
  act(() => updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'bob' }))
  expect(sessionStorage.length).toBe(0)
})
it('renders a full document precondition and rejects unexpected deferred detail after unmount', async () => {
  const raw = effectDetail()
  const { audience: _audience, subject: _subject, body: _body, ...common } = messagePayload()
  currentDetail = effectDetail({
    intent: { ...raw.intent, operation: 'document.update', target: 'test-document' },
    permission: {
      ...raw.permission,
      operation: 'document.update',
      target: 'test-document',
      audience: null,
    },
    action: {
      ...raw.action,
      payload: {
        ...common,
        operation: 'document.update',
        target: 'test-document',
        expected_version: 7,
        content: '  complete replacement\nlast  ',
      },
    },
  })
  const out = mount()
  await flush()
  expect(
    screen.getByText('  complete replacement\nlast  ', { exact: true, normalizer: v => v })
  ).toBeTruthy()
  expect(screen.getByText('7')).toBeTruthy()
  let resolve: (reply: Response) => void = () => undefined
  fetch.mockImplementation(async (url: string) =>
    url.includes('/effects/')
      ? new Promise<Response>(r => {
          resolve = r
        })
      : Response.json(currentView)
  )
  await flush(2000)
  out.unmount()
  await act(async () => resolve(Response.json(effectDetail())))
  expect(screen.queryByRole('heading', { name: word('effectsTitle') })).toBeNull()
})
it('disables the prior review immediately while selecting another occurrence', async () => {
  const otherId = '00000000-0000-4000-8000-000000000077'
  currentView = effectsView({
    intents: [
      currentDetail.intent,
      { ...currentDetail.intent, intent_id: otherId, target: 'test-other' },
    ],
  })
  mount()
  await flush()
  expect(screen.getByRole('button', { name: word('approveRun') })).not.toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: /test-other/ }))
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  expect(posts).toHaveLength(0)
})

it('inspects complete old action and decision history without commands, then freshly returns to current', async () => {
  const history = historyViews()
  currentDetail = history.current
  currentView = effectsView({ intents: [history.current.intent] })
  fetch.mockImplementation(async (url: string, options?: RequestInit) => {
    if (options?.method === 'POST') {
      const env = JSON.parse(String(options.body))
      posts.push(env)
      return Response.json(result(env))
    }
    const query = new URL(url, 'http://localhost').searchParams
    return Response.json(
      url.includes('/effects/')
        ? query.get('approval_id')
          ? history.rejected
          : query.get('action_id')
            ? history.historical
            : currentDetail
        : currentView
    )
  })
  const out = mount()
  await flush()
  fireEvent.change(screen.getByLabelText(word('versionHistory')), {
    target: { value: actionId },
  })
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  await flush(2000)
  const review = within(screen.getByTestId('effect-review'))
  expect(
    review.getByText(messagePayload().body, { exact: true, normalizer: value => value })
  ).toBeTruthy()
  expect(review.getByText('a'.repeat(64))).toBeTruthy()
  expect(review.getByText('One test message')).toBeTruthy()
  expect(review.getByText(word('decisionApproved'))).toBeTruthy()
  expect(review.getByText(word('reviewInvalidated'))).toBeTruthy()
  expect(review.getByText(word('historicalNote'))).toBeTruthy()
  expect(screen.queryByRole('region', { name: word('diffTitle') })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: word('compareWithCurrent') }))
  await flush()
  const diff = within(screen.getByRole('region', { name: word('diffTitle') }))
  expect(diff.getByText('Current complete content')).toBeTruthy()
  expect(diff.getByText(messagePayload().body, { exact: true, normalizer: value => value })).toBeTruthy()
  for (const key of [
    'approveRun',
    'rejectAction',
    'renewReview',
    'reviseAction',
    'revokeForward',
    'stopRecovery',
    'lookupOriginal',
  ])
    expect(screen.queryByRole('button', { name: word(key) })).toBeNull()
  expect(screen.getByRole('button', { name: word('newAction') })).toBeDisabled()
  expect(out.container.querySelector('img,iframe,video,audio,script')).toBeNull()
  const elapsedApproval = { ...history.current.approval, review_context: null }
  currentDetail = effectDetail({
    ...history.current, approval: elapsedApproval, approval_history: [elapsedApproval],
    decision_availability: 'unavailable',
  })
  await flush(2000)
  expect(diff.getByText(word('reviewFresh'))).toBeVisible()
  expect(diff.queryByText(word('savedReviewExpired'))).toBeNull()
  currentDetail = effectDetail({ ...currentDetail, decision_availability: 'review_expired' })
  await flush(2000)
  expect(diff.getByText(word('savedReviewExpired'))).toBeVisible()
  currentDetail = effectDetail({
    ...history.current,
    action: null,
    approval: { ...history.current.approval, review_context: null },
    approval_history: [],
    decision_availability: 'outbound_content_refused',
  })
  await flush(2000)
  expect(diff.getByText(word('diffUnavailable'))).toBeVisible()
  expect(diff.queryByText('Current complete content')).toBeNull()
  currentDetail = history.current
  fireEvent.change(screen.getByLabelText(word('reviewHistory')), {
    target: { value: history.rejected.approval.approval_id },
  })
  await flush(2000)
  expect(screen.getByText(word('decisionRejected'))).toBeTruthy()
  expect(screen.queryByRole('region', { name: word('diffTitle') })).toBeNull()
  expect(screen.queryByRole('region', { name: word('outcomeTitle') })).toBeNull()
  expect(posts).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: word('returnCurrent') }))
  expect(screen.queryByRole('button', { name: word('approveRun') })).toBeNull()
  await flush(2000)
  expect(screen.getByText('Current complete content')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: word('approveRun') }))
  await flush()
  expect(posts[0]).toMatchObject({
    command: {
      action_id: history.current.action.action_id,
      review_context: 'fresh-current-context',
    },
  })
})

it('discards a historical reply that arrives after returning to the current selection', async () => {
  const history = historyViews()
  currentDetail = history.current
  currentView = effectsView({ intents: [history.current.intent] })
  let release: (value: Response) => void = () => undefined
  fetch.mockImplementation(async (url: string) => {
    if (url.includes('action_id='))
      return new Promise<Response>(resolve => {
        release = resolve
      })
    return Response.json(url.includes('/effects/') ? history.current : currentView)
  })
  mount()
  await flush()
  fireEvent.change(screen.getByLabelText(word('versionHistory')), {
    target: { value: actionId },
  })
  await flush(2000)
  fireEvent.click(screen.getByRole('button', { name: word('returnCurrent') }))
  await flush(2000)
  await act(async () => release(Response.json(history.historical)))
  expect(screen.getByText('Current complete content')).toBeTruthy()
  expect(screen.queryByText(word('historicalNote'))).toBeNull()
  expect(screen.getByRole('button', { name: word('approveRun') })).not.toBeDisabled()
  expect(posts).toHaveLength(0)
})

it('shows exact test-message limits and a shared slot hold before approval without writing', async () => {
  currentDetail = effectDetail({
    decision_availability: 'review_required',
    work_cost: testMessageCost,
  })
  mount()
  await flush()
  const budget = within(screen.getByRole('region', { name: 'Test message limits and usage' }))
  expect(budget.getByText('278,528')).toBeVisible()
  expect(budget.getByText('16')).toBeVisible()
  expect(budget.getByText('8')).toBeVisible()
  expect(budget.getByText('Pricing is unavailable for this local test.')).toBeVisible()
  expect(budget.getByText('The shared execution slot is in use.')).toBeVisible()
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  expect(screen.getByRole('button', { name: word('rejectAction') })).toBeEnabled()
  expect(fetch.mock.calls.some(([url]) => String(url).includes('include_cost=true'))).toBe(true)
  expect(posts).toHaveLength(0)
})


it('keeps Reject available when the metered message receiver cannot run', async () => {
  currentView = effectsView({ provider_available: false, provider_reason: 'receiver_unavailable' })
  currentDetail = effectDetail({
    decision_availability: 'review_required',
    work_cost: { ...testMessageCost, refusal: 'receiver_unavailable' },
  })
  mount()
  await flush()
  expect(screen.getByRole('button', { name: word('approveRun') })).toBeDisabled()
  expect(screen.getByRole('button', { name: word('rejectAction') })).toBeEnabled()
  expect(posts).toHaveLength(0)
})


it('shows conflicting usage as counted exposure rather than confirmed use', async () => {
  const current = effectDetail()
  currentDetail = effectDetail({
    approval: {
      ...current.approval, status: 'consumed', decision: 'approved',
      decided_at: effectStamp, consumed_at: effectStamp, review_context: null,
    },
    attempt: {
      attempt_id: attemptId, action_id: actionId, admitted_at: effectStamp,
      outcome: 'succeeded', usage_state: 'conflicted', stop_state: 'stopped',
      possible_invocations: 1, observed_invocations: 1, committed_effects: 1,
    },
    decision_availability: 'unavailable',
    work_cost: {
      ...testMessageCost, attempt_id: attemptId, refusal: null,
      test_units: { limit: '16', counted: '30', reserved: '0', held: '15' },
      accounted_bytes: { limit: '278528', counted: '200', reserved: '0', held: '0' },
    },
  })
  mount()
  await flush()
  const budget = within(screen.getByRole('region', { name: 'Test message limits and usage' }))
  expect(budget.getAllByText('Counted from reports')).toHaveLength(2)
  expect(budget.queryByText('Confirmed')).toBeNull()
  expect(budget.getByText('30')).toBeVisible()
  expect(budget.getByText('15')).toBeVisible()
})
