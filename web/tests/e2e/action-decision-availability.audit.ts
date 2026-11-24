import { expect, test } from '@playwright/test'
import { actionId, approvalId, effectDetail, effectsView, intentId } from '../fixtures/responsibility-effects'
import { availability, detail, owner, parentId, snapshot } from '../fixtures/responsibilities'

const exactContent = 'The exact test message stays available for inspection.'
const quietNotice = 'This review is paused during quiet hours. Check again when quiet hours end.'
const future = '2099-01-01T00:00:00Z'
const apiRoot = '/api/responsibilities/v1'
const parentPath = apiRoot + '/responsibilities/' + parentId
const preview = effectDetail()

for (const [device, width, height] of [
  ['desktop', 1440, 900],
  ['tablet', 820, 1180],
  ['phone', 360, 740],
] as const) {
  test('explains and clears the quiet-hours hold on ' + device, async ({ page, baseURL }) => {
    test.setTimeout(150_000)
    if (!baseURL) throw new Error('The audit requires the AVEN frontend URL')
    const origin = new URL(baseURL).origin
    let held = true
    let commandCount = 0
    let matchingReads = 0
    await page.setViewportSize({ width, height })
    await page.addInitScript(() => localStorage.setItem('deeptutor-language', 'en'))

    await page.route('**/*', route => {
      const req = route.request()
      const url = new URL(req.url())
      if (url.origin !== origin) return route.abort('blockedbyclient')
      const path = url.pathname
      if (!path.startsWith('/api/')) return route.continue()
      if (path.startsWith(parentPath + '/effect-commands') && req.method() === 'POST') {
        commandCount += 1
        return route.fulfill({ status: 409, json: { detail: 'Unexpected fixture command' } })
      }
      if (path === '/api/auth/status') {
        return route.fulfill({ json: { enabled: true, authenticated: true, role: 'user', user_id: 'alice' } })
      }
      if (path === apiRoot + '/availability') return route.fulfill({ json: availability })
      if (path === apiRoot + '/snapshot') return route.fulfill({ json: snapshot() })
      if (path === parentPath) return route.fulfill({ json: detail() })
      if (path === parentPath + '/effects') return route.fulfill({ json: effectsView() })
      if (path === parentPath + '/effects/' + intentId) {
        if (url.searchParams.get('include_decision') !== 'true' ||
            url.searchParams.get('action_id') !== actionId ||
            url.searchParams.get('approval_id') !== approvalId ||
            url.searchParams.get('dt_workspace') !== owner.workspace ||
            req.headers()['x-responsibility-context'] !== owner.reviewedContext) {
          return route.fulfill({ status: 404, json: { detail: 'Fixture scope mismatch' } })
        }
        matchingReads += 1
        return route.fulfill({ json: {
          ...preview,
          action: { ...preview.action, payload: { ...preview.action.payload, body: exactContent } },
          permission: { ...preview.permission, forward_expires_at: future, recovery_expires_at: future },
          approval: { ...preview.approval, expires_at: future, review_context: held ? null : 'current-test-context' },
          decision_availability: held ? 'waiting_for_window' : 'review_required',
        } })
      }
      if (path === apiRoot + '/events') return route.fulfill({ contentType: 'text/event-stream', body: 'event: stream_heartbeat\ndata: {}\n\n' })
      if (path === '/api/sessions') return route.fulfill({ json: { sessions: [], total: 0 } })
      return route.fulfill({ json: { workspaces: [], courses: [], sessions: [], items: [], capabilities: [] } })
    })

    const params = new URLSearchParams({
      responsibility: parentId, view: 'review', intent: intentId, action: actionId,
      approval: approvalId, revision: '1', dt_workspace: owner.workspace,
    })
    await page.bringToFront()
    await page.goto('/responsibilities?' + params, { waitUntil: 'domcontentloaded', timeout: 100_000 })
    const review = page.getByRole('article', { name: 'Exact action review' })
    await expect(review.getByText(quietNotice, { exact: true })).toBeVisible({ timeout: 45_000 })
    await expect(review.getByTestId('effect-full-content')).toHaveText(exactContent)
    await expect(review.getByText(/Historical action and review/)).toHaveCount(0)
    const approve = review.getByRole('button', { name: 'Approve and run test action', exact: true })
    const reject = review.getByRole('button', { name: 'Reject exact action', exact: true })
    await expect(approve).toBeDisabled()
    await expect(reject).toBeDisabled()
    await expect(review.getByRole('button', { name: 'Start a fresh review' })).toHaveCount(0)
    expect(commandCount).toBe(0)

    const readsBefore = matchingReads
    await review.getByRole('button', { name: 'Refresh current view', exact: true }).click()
    held = false
    await expect(approve).toBeEnabled({ timeout: 20_000 })
    await expect(reject).toBeEnabled()
    await expect(review.getByText(quietNotice, { exact: true })).toHaveCount(0)
    await expect(review.getByTestId('effect-full-content')).toHaveText(exactContent)
    expect(matchingReads).toBeGreaterThan(readsBefore)
    expect(commandCount).toBe(0)
    expect(await review.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
  })
}
