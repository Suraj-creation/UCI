import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import {
  observeResponsibilityDraftRoute,
  RESPONSIBILITY_AVAILABILITY_CHANGED,
  retireResponsibilityDraftSource,
  stageResponsibilityDraft,
  takeResponsibilityDraft,
} from '@/lib/responsibility-draft'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const scope = { principal: 'user:alice', workspace: 'ws_test', proof: 'reviewed store A' }
const source = '/chat/session_a?dt_workspace=ws_test'
const reference = { sessionId: 'session_a', title: 'Reading conversation', reply: 'A private reply' }

beforeEach(() => {
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  window.history.replaceState(null, '', source)
  sessionStorage.clear()
})

afterEach(() => {
  updateRecoveryPrincipal(null)
  vi.useRealTimers()
})

it('carries one selected reply only to the exact reviewed destination and consumes it once', () => {
  const href = stageResponsibilityDraft(scope, reference)
  expect(href).toMatch(/^\/responsibilities\?draft=[\da-f-]+&dt_workspace=ws_test$/)
  expect(href).not.toContain(reference.reply)
  expect(sessionStorage.length).toBe(0)
  window.history.replaceState(null, '', href!)
  observeResponsibilityDraftRoute('/responsibilities')
  expect(takeResponsibilityDraft(scope)).toEqual(reference)
  expect(takeResponsibilityDraft(scope)).toBeNull()
})

it.each(['store', 'owner', 'route', 'query', 'workspace', 'access', 'deadline'])(
  'discards the private reference after a %s change',
  change => {
    vi.useFakeTimers()
    const href = stageResponsibilityDraft(scope, reference)!
    if (change === 'route') {
      window.history.replaceState(null, '', '/profile?dt_workspace=ws_test')
      observeResponsibilityDraftRoute('/profile')
    }
    if (change === 'owner') updateRecoveryPrincipal(null)
    if (change === 'access') window.dispatchEvent(new CustomEvent(RESPONSIBILITY_AVAILABILITY_CHANGED, { detail: scope }))
    if (change === 'query') {
      window.history.replaceState(null, '', source + '&unexpected=1')
      observeResponsibilityDraftRoute('/chat/session_a')
    }
    if (change === 'workspace') window.dispatchEvent(new Event('deeptutor:before-workspace-switch'))
    if (change === 'deadline') vi.advanceTimersByTime(90_000)
    window.history.replaceState(null, '', href)
    expect(takeResponsibilityDraft(change === 'store' ? { ...scope, proof: 'store B' } : scope)).toBeNull()
    expect(takeResponsibilityDraft(scope)).toBeNull()
  }
)

it('rejects a source conversation that does not match the live native URL', () => {
  expect(stageResponsibilityDraft(scope, { ...reference, sessionId: 'session_b' })).toBeNull()
})

it('drops the staged reference when the source generation changes before the handoff commits', () => {
  const generation = Symbol()
  const href = stageResponsibilityDraft(scope, reference, generation)!
  retireResponsibilityDraftSource(Symbol())
  retireResponsibilityDraftSource(generation)
  window.history.replaceState(null, '', href)
  expect(takeResponsibilityDraft(scope)).toBeNull()
})

it('keeps the exact handoff when the source unmounts after that destination commits', () => {
  const generation = Symbol()
  const href = stageResponsibilityDraft(scope, reference, generation)!
  window.history.replaceState(null, '', href)
  retireResponsibilityDraftSource(generation)
  expect(takeResponsibilityDraft(scope)).toEqual(reference)
})
