import { expect, test } from '@playwright/test'

const reviewId = '0fd57293-1f5e-478d-ad6c-d217a9315fe4'
const revision = 2
const workspace = 'biology_lab'
const quote = 'The original source explains how leaves use light.'
const recap = 'Checked recap for this revision.'
const result = {
  id: reviewId,
  revision,
  title: 'Light reactions review',
  session_id: 'biology-chat',
  branch_id: 43,
  source_title: 'Biology class',
  source_revision: 'b'.repeat(64),
  status: 'ready',
  older_source: false,
  created_at: 1700000000,
  updated_at: 1700000001,
  result: {
    recap: [{ text: recap, citations: [{ message_id: 12, quote }] }],
    worked_example: { text: 'A checked example', citations: [] },
    questions: [],
    checks: [{ criterion: 'Cite the source', status: 'met', detail: 'Checked' }],
  },
}

for (const [device, width, height] of [
  ['desktop', 1440, 900],
  ['tablet', 820, 1180],
  ['phone', 360, 740],
] as const) {
  test('closes withdrawn citations until explicitly reopened on ' + device, async ({ page, baseURL }) => {
    test.setTimeout(150_000)
    if (!baseURL) throw new Error('The audit requires the AVEN frontend URL')
    const origin = new URL(baseURL).origin
    let withdrawn = false
    await page.setViewportSize({ width, height })
    await page.addInitScript(() => {
      localStorage.setItem('deeptutor-language', 'en')
    })
    await page.route('**/*', async route => {
      const url = new URL(route.request().url())
      if (url.origin !== origin) return route.abort('blockedbyclient')
      if (!url.pathname.startsWith('/api/')) return route.continue()
      if (url.pathname === '/api/auth/status') {
        return route.fulfill({ json: { enabled: true, authenticated: true, role: 'user', user_id: 'fixture-user' } })
      }
      if (url.pathname === '/api/study-reviews/availability') {
        return route.fulfill({ json: { enabled: true, can_prepare: true } })
      }
      if (url.pathname === '/api/study-reviews/' + reviewId) {
        if (url.searchParams.get('dt_workspace') !== workspace || url.searchParams.get('revision') !== String(revision)) {
          return route.fulfill({ status: 404, json: { detail: 'Not found' } })
        }
        return route.fulfill({ json: withdrawn
          ? { ...result, status: 'withdrawn', source_title: '', source_revision: null, result: null }
          : result })
      }
      if (url.pathname === '/api/sessions') return route.fulfill({ json: { sessions: [], total: 0 } })
      return route.fulfill({ json: { workspaces: [], courses: [], sessions: [], items: [], capabilities: [] } })
    })

    const route = '/responsibilities?study_review=' + reviewId + '&revision=' + revision + '&dt_workspace=' + workspace
    await page.bringToFront()
    await page.goto(route, { waitUntil: 'domcontentloaded', timeout: 100_000 })
    const openCitation = page.getByRole('button', { name: 'Open source message 12', exact: true })
    const dialog = page.getByRole('dialog', { name: 'Source message', exact: true })
    await openCitation.click({ timeout: 35_000 })
    await expect(dialog).toContainText(quote)

    withdrawn = true
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(page.getByText('The source is no longer available.', { exact: true })).toBeVisible()
    await expect(dialog).toHaveCount(0)
    await expect(page.getByText(quote, { exact: true })).toHaveCount(0)

    withdrawn = false
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(page.getByText(recap)).toBeVisible()
    await expect(dialog).toHaveCount(0)
    await expect(page.getByText(quote, { exact: true })).toHaveCount(0)
    await openCitation.click()
    await expect(dialog).toContainText(quote)
    const href = await dialog.getByRole('link', { name: 'Open conversation', exact: true }).getAttribute('href')
    const destination = new URL(href!, baseURL)
    expect(destination.pathname).toBe('/chat/biology-chat')
    expect(destination.searchParams.get('study_message')).toBe('12')
    expect(destination.searchParams.get('branch')).toBe('43')
    expect(destination.searchParams.get('dt_workspace')).toBe(workspace)
    const box = await dialog.boundingBox()
    expect(box?.x).toBeGreaterThanOrEqual(0)
    expect((box?.x ?? width) + (box?.width ?? width)).toBeLessThanOrEqual(width)
  })
}
