import { openEvaluationTool } from './fixtures/evaluation-navigation'
import { expect as baseExpect, test, type APIRequestContext, type Locator } from '@playwright/test'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import path from 'node:path'
import type {
  SchemaCommandEnvelope, SchemaCommandResult, SchemaHandoffAssignment, SchemaHandoffAttempt,
  SchemaPlanningHandoffView, SchemaResponsibilityDetail, SchemaSnapshot,
} from '../../contracts/generated/api'

// One deep scenario per project against the real backend (native auth, real SQLite
// ledger), the real private worker listener and real worker processes started and
// SIGKILLed by the harness. No clock is faked: the 30 s lease and the 5 s sweep are
// the required limits, so each project waits roughly 40 s for the lapse.
type Account = { username: string; password: string; uid: string }
type Fixture = { alice: Account; bob: Account; instance: string; workspaces: string[] }
const expect = baseExpect.configure({ timeout: 30_000 })
const prefix = '/api/responsibilities/v1'
const scoped = (route: string, ws: string) => `${prefix}/${route}?dt_workspace=${encodeURIComponent(ws)}`
const LEASE_MS = 30_000
const SWEEP_MS = 5_000
const READ_FLOOR_MS = 2_000
test.use({ serviceWorkers: 'block' })
async function read<T>(api: APIRequestContext, url: string): Promise<T> {
  const response = await api.get(url, { maxRedirects: 0 })
  if (!response.ok()) throw Error(url + ' returned ' + response.status() + ' ' + (await response.text()))
  return response.json()
}

test('planning handoff shows ownership, freshness and proposal through kill and replacement', async (
  { page, context, browser, playwright, baseURL }, info
) => {
  test.setTimeout(420_000)
  page.setDefaultTimeout(45_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(path.join(home, 'browser-fixture.json'), 'utf8'))
  const project = info.project.name
  const ws = fixture.workspaces[project === 'handoff-desktop' ? 0 : 1]
  const separate = fixture.workspaces.find(id => id !== ws)!
  const flag = (name: string) => path.join(home, name)
  const api = context.request
  const operations: SchemaCommandEnvelope[] = []
  const forbidden: string[] = []
  const routes = new Set<string>()
  const trace: object[] = []
  const handoffReads: { at: number; epoch: number }[] = []
  // Moments that legitimately re-qualify the page (and so restart its handoff hook).
  const triggers: number[] = []
  let epoch = 0
  let storeEpoch = ''
  const t0 = Date.now()
  const log = (label: string, data: object = {}) => {
    trace.push({ label, at: Date.now() - t0, ...data })
    writeFileSync(info.outputPath('observations.json'), JSON.stringify(trace, null, 2))
  }
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  // The app shell scrolls inside its own container, so a plain full-page shot is only one
  // viewport. Keep what the person sees (section scrolled into view), then the whole section
  // on a tall viewport of the same width (the layout is width-driven, so it does not change).
  async function capture(name: string) {
    const shown = await section.count() > 0
    if (shown) await section.scrollIntoViewIfNeeded({ timeout: 5_000 }).catch(() => {})
    await page.screenshot({ path: info.outputPath(name + '.png'), scale: 'css', animations: 'disabled' })
    const size = page.viewportSize()
    if (!shown || !size) return
    await page.setViewportSize({ width: size.width, height: 3200 })
    try {
      await section.screenshot({ path: info.outputPath(name + '-section.png'), scale: 'css', animations: 'disabled' })
    } catch { /* evidence only */ } finally {
      await page.setViewportSize(size)
    }
  }
  async function ready(locator: Locator, enabled = true, timeout = 60_000) {
    await expect.poll(async () => (await locator.isVisible()) && (!enabled || (await locator.isEnabled())), {
      timeout, intervals: [200, 500, 1000],
    }).toBe(true)
  }
  async function choose(name: string) {
    await ready(button(name))
    await button(name).click()
  }
  // A harness signal: the file is created here and removed by the harness only after
  // it has acted (worker running and holding, killed, or exited with status 0).
  async function signal(name: string, timeout = 120_000) {
    writeFileSync(flag(name), '', { flag: 'wx' })
    const asked = Date.now()
    await expect.poll(() => existsSync(flag(name)), { timeout, intervals: [100, 250, 500] }).toBe(false)
    log('harness acknowledged ' + name, { ms: Date.now() - asked })
    return Date.now()
  }

  // ---- No external request, no /ws, no unreviewed API route (as the lifecycle audit).
  const owned = new URL(baseURL!)
  const hmr = new URL('/_next/webpack-hmr', owned)
  hmr.protocol = 'ws:'
  const isHmr = (url: URL) => url.origin === hmr.origin && url.pathname === hmr.pathname
    && !url.username && !url.password && [...url.searchParams.keys()].every(k => k === 'id')
  const probes = new Set<string>()
  const denied = (url: string) => { if (!probes.has(url)) forbidden.push(url) }
  await context.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin, route => {
    denied(route.request().url())
    return route.abort('blockedbyclient')
  })
  await context.routeWebSocket(url => !isHmr(url), socket => {
    denied(socket.url())
    return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
  })
  const shellOnly: Record<string, object> = {
    '/api/settings/ui': { language: 'en' },
    '/api/settings': {},
    '/api/settings/llm-options': { active: null, options: [] },
    '/api/sessions': { sessions: [] },
    '/api/courses': { courses: [] },
    '/api/mastery-paths/topics/index': { topics: [] },
    '/api/reading/workspaces/index': { collections: [] },
    // Sidebar study-review availability probe (SidebarNav): disabled shell, GET only.
    '/api/study-reviews/availability': { enabled: false, can_prepare: false },
  }
  await context.route(url => url.origin === baseURL && Object.hasOwn(shellOnly, url.pathname), route => {
    if (route.request().method() !== 'GET') throw Error('Unexpected shell mutation')
    return route.fulfill({ json: shellOnly[new URL(route.request().url()).pathname],
      headers: { 'x-evaluation-fixture': 'disabled-shell' } })
  })
  page.on('requestfailed', r => {
    if (new URL(r.url()).pathname.startsWith(prefix)) log('failed transport', { path: new URL(r.url()).pathname, error: r.failure() })
  })
  page.on('framenavigated', frame => { if (frame === page.mainFrame()) { epoch++; triggers.push(Date.now()) } })
  page.on('request', req => {
    const url = new URL(req.url())
    if (['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin) denied(url.href)
    if (url.pathname.startsWith('/api/')) {
      const readAllowed = Object.hasOwn(shellOnly, url.pathname) ||
        ['/api/auth/status', '/api/auth/is_first_user', '/api/task-board', '/api/task-board/events',
          '/api/system/update', '/api/settings/workspace/registrations'].includes(url.pathname) ||
        url.pathname.startsWith(prefix + '/')
      const allowed = req.method() === 'GET' ? readAllowed : req.method() === 'POST' &&
        [prefix + '/commands', '/api/auth/login'].includes(url.pathname)
      if (url.origin !== baseURL || !allowed) forbidden.push(req.method() + ' ' + url.pathname)
      routes.add(req.method() + ' ' + url.pathname)
    }
    if (req.method() === 'GET' && url.pathname.endsWith('/planning-handoff')) handoffReads.push({ at: Date.now(), epoch })
    if (url.pathname === prefix + '/availability' || url.pathname === prefix + '/commands') triggers.push(Date.now())
    if (url.pathname === prefix + '/commands' && req.method() === 'POST') operations.push(req.postDataJSON())
    if (/^\/ws(?:\/|$)/.test(url.pathname)) forbidden.push(req.method() + ' ' + url.pathname)
  })
  const network = await context.newCDPSession(page)
  await network.send('Network.enable')
  await network.send('Network.setBlockedURLs', { urlPatterns: [
    { urlPattern: owned.origin + '/*', block: false },
    { urlPattern: 'http://*:*/*', block: true }, { urlPattern: 'https://*:*/*', block: true },
  ] })
  async function verifyNetworkGuard() {
    let connections = 0
    const listener = createServer((_, res) => res.end('probe'))
    listener.on('connection', () => connections++)
    listener.on('upgrade', (_, socket) => socket.destroy())
    await new Promise<void>((resolve, reject) => {
      listener.once('error', reject)
      listener.listen(0, '127.0.0.1', resolve)
    })
    try {
      const address = listener.address()
      if (!address || typeof address === 'string') throw Error('Missing probe port')
      const http = `http://127.0.0.1:${address.port}/ordinary-page`
      const wsUrl = `ws://127.0.0.1:${address.port}/_next/webpack-hmr`
      probes.add(http)
      probes.add(wsUrl)
      const httpBlocked = await page.evaluate(url => fetch(url, { mode: 'no-cors' }).then(() => false, () => true), http)
      const closeCode = await page.evaluate(url => new Promise<number>(resolve => {
        new WebSocket(url).onclose = e => resolve(e.code)
      }), wsUrl)
      expect(httpBlocked).toBe(true)
      expect(closeCode).toBe(1008)
      expect(connections).toBe(0)
      log('foreign HTTP and WS refused', { httpBlocked, closeCode, connections })
    } finally {
      await new Promise<void>((resolve, reject) => listener.close(e => e ? reject(e) : resolve()))
      probes.clear()
    }
  }

  // ---- Page and API readers.
  const title = 'Plan a study week · ' + (project.endsWith('mobile') ? 'mobile' : 'desktop')
  // Tailwind `lg` (1024 px): below it a selected record hides the list (ResponsibilitiesPage.tsx).
  const narrow = (page.viewportSize()?.width ?? 0) < 1024
  const section = page.getByRole('region', { name: 'Synthetic planning exercise' })
  const article = section.locator('article')
  const attemptRow = (n: number) => article.getByRole('listitem').filter({
    has: page.getByText('Attempt ' + n, { exact: true }),
  })
  const scope = page.getByRole('region', { name: 'Current scope' })
  // The parent's own state banner (history rows repeat the same words, so scope by its explanation).
  const waitingBanner = scope.getByRole('status').filter({ hasText: 'Automatic execution is unavailable, so work has not started.' })
  const pausedBanner = scope.getByRole('status').filter({ hasText: 'Automatic execution is unavailable for tracked outcomes.' })
  const observed = async () => (await section.getByText(/^Observed /).innerText()).trim()
  const view = (id: string) => read<SchemaPlanningHandoffView>(api, scoped(`responsibilities/${id}/planning-handoff`, ws))
  const detail = (id: string) => read<SchemaResponsibilityDetail>(api, scoped('responsibilities/' + id, ws))
  const assignment = async (id: string): Promise<SchemaHandoffAssignment> => {
    const v = await view(id)
    expect(v.assignments).toHaveLength(1)
    return v.assignments[0]
  }
  const attempt = (a: SchemaHandoffAssignment, n: number): SchemaHandoffAttempt => {
    const found = a.attempts.find(x => x.attempt_no === n)
    if (!found) throw Error('Missing attempt ' + n + ': ' + JSON.stringify(a.attempts.map(x => x.attempt_no)))
    return found
  }
  const progress = (a: SchemaHandoffAttempt) => a.checkpoints.filter(c => c.kind === 'progress')
  const realLogin = async (client: APIRequestContext, account: Account) => {
    const response = await client.post('/api/auth/login', {
      maxRedirects: 0, data: { username: account.username, password: account.password },
    })
    expect(response.ok()).toBe(true)
    expect((await read<{ user_id: string }>(client, '/api/auth/status')).user_id).toBe(account.uid)
  }
  async function submit(label: string, state: string) {
    const dialog = page.getByRole('dialog')
    await expect(dialog.getByRole('button', { name: label, exact: true })).toBeEnabled({ timeout: 30_000 })
    const reply = page.waitForResponse(r => new URL(r.url()).pathname === prefix + '/commands'
      && r.request().method() === 'POST')
    await dialog.getByRole('button', { name: label, exact: true }).click()
    const r = await reply
    const body = await r.json()
    expect(r.status(), JSON.stringify(body)).toBe(200)
    const result = body as SchemaCommandResult
    expect(result.outcome).toBe('applied')
    expect(result.record?.state).toBe(state)
    expect(result.command_id).toBe(operations.at(-1)?.command_id)
    const condition = await r.request().headerValue('x-responsibility-context')
    expect(JSON.parse(Buffer.from(condition!, 'base64url').toString('utf8')))
      .toEqual([1, fixture.alice.uid, ws, fixture.instance, storeEpoch])
    await expect(dialog).toHaveCount(0)
    log('applied', { operation: operations.at(-1)!.command.operation, state })
    return result
  }
  // The parent is never moved by the exercise: the same record, in the API and on the page.
  async function parentUnchanged(id: string, recordVersion: number, where: string) {
    const d = await detail(id)
    expect(d.record, where).toMatchObject({ state: 'waiting', blocker: 'execution_unavailable', record_version: recordVersion })
    expect((await view(id)).parent, where).toMatchObject({
      state: 'waiting', blocker: 'execution_unavailable', record_version: recordVersion,
    })
    await expect(scope.getByText('Record version ' + recordVersion + ' ·')).toBeVisible()
    const entry = page.getByRole('link', { name: 'View ' + title, exact: true })
    if (narrow) {
      // Below lg the detail pane replaces the list (1699e29, features-responsibilities.md
      // "Small screens use a separate detail pane with a scoped list return"). Take that
      // return, check the exact row, then reopen the same parent from it.
      await expect(entry).toBeHidden()
      await scope.getByRole('link', { name: 'All responsibilities', exact: true }).click()
      await expect(scope).toHaveCount(0)
      await expect(entry).toContainText('Waiting for execution support')
      await expect(entry).toHaveAttribute('data-responsibility-id', id)
      await entry.click()
      await expect.poll(() => new URL(page.url()).searchParams.get('responsibility')).toBe(id)
      expect(new URL(page.url()).searchParams.get('dt_workspace')).toBe(ws)
      await ready(page.getByRole('heading', { name: title }), false)
      await expect(waitingBanner.getByText('Waiting for execution support', { exact: true })).toBeVisible()
      await expect(scope.getByText('Record version ' + recordVersion + ' ·')).toBeVisible()
      // The reopened detail remounts the handoff section; let its first read land.
      await openEvaluationTool(page, 'Sample plan')
      await expect(section.getByText(/^Observed /)).toBeVisible()
      await expect(article).toHaveCount(1)
    } else {
      await expect(entry).toContainText('Waiting for execution support')
      await expect(entry).toHaveAttribute('data-responsibility-id', id)
    }
    log('parent unchanged', { where, recordVersion, listReturn: narrow })
  }
  const sectionText = async () => (await section.innerText()).split('\n').filter(l => !l.startsWith('Observed ')).join('\n')

  try {
    // ---- 1. Sign in as the fixture user and admit a responsibility.
    let id = ''
    let baseline = 0
    await test.step('sign in as the fixture user and admit a responsibility', async () => {
      await page.goto('/login?next=' + encodeURIComponent('/responsibilities?dt_workspace=' + ws),
        { waitUntil: 'domcontentloaded', timeout: 180_000 })
      await verifyNetworkGuard()
      await page.getByLabel('Email or username').fill(fixture.alice.username, { timeout: 150_000 })
      await page.getByLabel('Password', { exact: true }).fill(fixture.alice.password)
      await button('Sign in').click()
      await ready(button('Accept a responsibility'), true, 150_000)
      const initial = await read<SchemaSnapshot>(api, scoped('snapshot', ws))
      storeEpoch = initial.store_epoch
      expect(initial.records).toEqual([])
      expect(await read(api, scoped('availability', ws))).toMatchObject({
        principal_id: fixture.alice.uid, execution_supported: false, workspace_id: ws,
      })
      await choose('Accept a responsibility')
      await page.getByLabel('Title', { exact: true }).fill(title)
      await page.getByLabel('Outcome', { exact: true }).fill('Plan a revision week for the chapter.')
      await page.getByLabel('Criterion 1', { exact: true }).fill('A day-by-day outline')
      await button('Add criterion').click()
      await page.getByLabel('Criterion 2', { exact: true }).fill('A list of open questions')
      const accepted = await submit('Accept and track', 'waiting')
      id = accepted.record!.responsibility_id
      baseline = accepted.record!.record_version
      await ready(page.getByRole('heading', { name: title }), false)
      await ready(button('Pause tracking'))
      await expect(waitingBanner.getByText('Waiting for execution support', { exact: true })).toBeVisible()
      await openEvaluationTool(page, 'Sample plan')
    })

    // ---- 2. The section is labelled as a synthetic exercise; the assignment is queued.
    await test.step('the handoff section is labelled synthetic with the assignment queued and no owner', async () => {
      await expect(section).toBeVisible()
      await expect(section.getByRole('heading', { name: 'Synthetic planning exercise' })).toBeVisible()
      await expect(section.getByText('This is a synthetic planning exercise. Its plan is not adopted and nothing is executed.')).toBeVisible()
      await expect(section.getByText("The responsibility's state shown above is unchanged by this exercise.")).toBeVisible()
      await expect(article).toHaveCount(1)
      await expect(article.getByText('Queued', { exact: true })).toBeVisible()
      await expect(article.getByText('No owner', { exact: true })).toBeVisible()
      await expect(article.getByText('Fence version 0', { exact: true })).toBeVisible()
      await expect(article.getByText('No checkpoint yet', { exact: true })).toBeVisible()
      await expect(article.getByRole('heading', { name: 'Attempts (0 of 3)' })).toBeVisible()
      await expect(article.getByText('No proposal recorded.', { exact: true })).toBeVisible()
      const queued = await assignment(id)
      expect(queued).toMatchObject({ status: 'queued', ownership: 'absent', fence_version: 0, attempt_count: 0, proposal: null })
      expect((await view(id))).toMatchObject({ synthetic_exercise: true, plan_adopted: false })
      await parentUnchanged(id, baseline, 'queued')
      // The browser re-reads: the observation time moves while nothing else does.
      const first = await observed()
      await expect.poll(observed, { timeout: 15_000 }).not.toBe(first)
      log('observation time moves while queued', { first, next: await observed() })
      await capture('01-queued')
    })

    // ---- 3. Worker 1 (a real process) claims and checkpoints: ownership active.
    let claimedAt = 0
    await test.step('worker 1 claims and checkpoints: attempt 1 active with ownership, fence and checkpoint', async () => {
      claimedAt = await signal('handoff-start-a')
      // The held worker never renews: its 30 s lease is already running. Assert promptly.
      await expect(article.getByText('Active', { exact: true })).toBeVisible()
      await expect(article.getByText('Ownership active', { exact: true })).toBeVisible()
      await expect(article.getByText('Holder: w_alpha', { exact: true })).toBeVisible()
      await expect(article.getByText('Fence version 1', { exact: true })).toBeVisible()
      await expect(article.getByText(/^Last checkpoint 1 of attempt 1 at /)).toBeVisible()
      await expect(article.getByText(/^Last contact /)).toBeVisible()
      await expect(article.getByRole('heading', { name: 'Attempts (1 of 3)' })).toBeVisible()
      const one = attemptRow(1)
      await expect(one.getByText('Open', { exact: true })).toBeVisible()
      await expect(one.getByText('No external effect dispatched', { exact: true })).toBeVisible()
      await expect(one.getByText(/^Fence version 1 · w_alpha · /)).toBeVisible()
      const held = await assignment(id)
      expect(held).toMatchObject({
        status: 'active', holder_worker_id: 'w_alpha', fence_version: 1, attempt_count: 1,
        last_checkpoint_seq: 1, last_checkpoint_attempt: 1,
      })
      expect(['active']).toContain(held.ownership)
      expect(held.last_checkpoint_at).toBeTruthy()
      expect(held.last_contact_at).toBeTruthy()
      expect(attempt(held, 1)).toMatchObject({ status: 'open', worker_id: 'w_alpha', fence: 1, effect_certainty: 'not_dispatched' })
      expect(progress(attempt(held, 1)).map(c => c.seq)).toEqual([1])
      const first = await observed()
      await expect.poll(observed, { timeout: 15_000 }).not.toBe(first)
      log('worker 1 active', { observedFirst: first, observedNext: await observed(), assignment: held })
      await capture('02-active-attempt-1')
      await parentUnchanged(id, baseline, 'worker 1 active')
    })

    // ---- 4. SIGKILL worker 1 after its checkpoint; the lease lapses; the owner closes the attempt.
    let closedSeconds = 0
    await test.step('worker 1 is SIGKILLed: ownership expires, then attempt 1 closes as lease-expired', async () => {
      const killedAt = await signal('handoff-kill-a')
      const sequence: { seconds: number; ownership: string; closed: boolean }[] = []
      let expiredShot = false
      const ownershipOf = (text: string) =>
        /Ownership active/.test(text) ? 'active' : /Ownership expired/.test(text) ? 'expired'
          : /Ownership unknown/.test(text) ? 'unknown' : /No owner/.test(text) ? 'absent' : 'none'
      const deadline = Date.now() + 100_000
      let closed = false
      while (!closed) {
        if (Date.now() > deadline) throw Error('Attempt 1 never showed lease-expired closure: ' + JSON.stringify(sequence))
        const text = await article.innerText()
        const ownership = ownershipOf(text)
        closed = /Lease expired and fenced/.test(text)
        const last = sequence.at(-1)
        if (!last || last.ownership !== ownership || last.closed !== closed) {
          sequence.push({ seconds: Math.round((Date.now() - killedAt) / 100) / 10, ownership, closed })
        }
        if (ownership === 'expired' && !expiredShot) {
          expiredShot = true
          await capture('03-expired-before-closure')
        }
        if (!closed) await page.waitForTimeout(250)
      }
      closedSeconds = (Date.now() - claimedAt) / 1000
      // The lapse was real (never shortened): closure cannot precede the 30 s lease
      // by more than the claim-to-acknowledgement gap, and it follows the sweep.
      expect(closedSeconds).toBeGreaterThanOrEqual(LEASE_MS / 1000 - 10)
      expect(closedSeconds).toBeLessThanOrEqual((LEASE_MS + SWEEP_MS) / 1000 + 3 * READ_FLOOR_MS / 1000 + 20)
      log('lease lapse observed', { secondsSinceClaimAck: closedSeconds, sequence, expiredChipSeen: expiredShot })
      const one = attemptRow(1)
      await expect(one.getByText('Interrupted', { exact: true })).toBeVisible()
      await expect(one.getByText('Lease expired and fenced', { exact: true })).toBeVisible()
      await expect(article.getByText('Queued', { exact: true })).toBeVisible()
      await expect(article.getByText('No owner', { exact: true })).toBeVisible()
      await expect(article.getByText('Fence version 2', { exact: true })).toBeVisible()
      await expect(article.getByRole('heading', { name: 'Attempts (1 of 3)' })).toBeVisible()
      await expect(article.getByText(/^Last checkpoint 1 of attempt 1 at /)).toBeVisible()
      const closedView = await assignment(id)
      expect(closedView).toMatchObject({ status: 'queued', ownership: 'absent', fence_version: 2, attempt_count: 1 })
      expect(attempt(closedView, 1)).toMatchObject({
        status: 'interrupted', close_basis: 'lease_expired_fenced', effect_certainty: 'not_dispatched', fence: 1,
      })
      expect(progress(attempt(closedView, 1)).map(c => c.seq)).toEqual([1])
      await capture('04-attempt-1-closed')
      await parentUnchanged(id, baseline, 'after lease expiry')
    })

    // ---- 5. Worker 2 (a real process) claims attempt 2, continues from checkpoint 1 and proposes.
    await test.step('worker 2 replaces: attempt 2 is linked, continues from checkpoint 1 and the proposal is read-only', async () => {
      const before = await assignment(id)
      const checkpointOne = progress(attempt(before, 1))[0]
      await signal('handoff-start-b')
      await expect(article.getByRole('heading', { name: 'Attempts (2 of 3)' })).toBeVisible()
      const two = attemptRow(2)
      await expect(two.getByText('Succeeded', { exact: true })).toBeVisible()
      await expect(two.getByText(/^Fence version 3 · w_beta · /)).toBeVisible()
      await expect(attemptRow(1).getByText('Lease expired and fenced', { exact: true })).toBeVisible()
      await expect(article.getByText('Awaiting validation', { exact: true })).toBeVisible()
      await expect(article.getByText('No owner', { exact: true })).toBeVisible()
      await expect(article.getByText('No proposal recorded.')).toHaveCount(0)
      await expect(article.getByText('Proposal recorded, not adopted', { exact: true })).toBeVisible()
      for (const track of ['research-1 · Research', 'research-2 · Research', 'synthesis · Synthesis', 'challenge · Challenge']) {
        await expect(article.getByText(track, { exact: true })).toBeVisible()
      }
      await expect(article.getByText('Author-proposed fixture values for this exercise, not policy.', { exact: true })).toBeVisible()
      // Read-only: the section offers no control of any kind.
      await expect(section.locator('button, input, textarea, select, a, [role=button]')).toHaveCount(0)
      const done = await assignment(id)
      expect(done).toMatchObject({ status: 'awaiting_result_validation', ownership: 'absent', fence_version: 3, attempt_count: 2 })
      expect(attempt(done, 1)).toEqual(attempt(before, 1))
      const second = attempt(done, 2)
      expect(second).toMatchObject({ status: 'succeeded', worker_id: 'w_beta', fence: 3, close_basis: null })
      // Linked and resumed: attempt 2 wrote only the steps after checkpoint 1, none of attempt 1's.
      expect(progress(second).map(c => c.seq)).toEqual([1, 2])
      expect(progress(second).map(c => c.digest)).not.toContain(checkpointOne.digest)
      expect(done.proposal).toMatchObject({ attempt_no: 2, adopted: false })
      expect(done.proposal!.plan.tracks.map(t => t.track_id)).toEqual(['research-1', 'research-2', 'synthesis', 'challenge'])
      expect(done.proposal!.plan.not_adopted).toBe(true)
      expect(await view(id)).toMatchObject({ synthetic_exercise: true, plan_adopted: false })
      log('attempt 2 and proposal', { assignment: done })
      await capture('05-proposal-recorded')
      await parentUnchanged(id, baseline, 'proposal recorded')
      if (project.endsWith('mobile')) {
        const widths = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth])
        expect(widths[0], 'no horizontal page scroll').toBeLessThanOrEqual(widths[1])
      }
    })

    // ---- 6. Reload shows the same.
    await test.step('a reload shows the same section and the same parent', async () => {
      const apiBefore = { ...(await view(id)), observed_at: '' }
      const pageBefore = await sectionText()
      await page.reload({ waitUntil: 'domcontentloaded' })
      await ready(page.getByRole('heading', { name: title }), false)
      await expect(article.getByText('Proposal recorded, not adopted', { exact: true })).toBeVisible()
      await expect(article.getByRole('heading', { name: 'Attempts (2 of 3)' })).toBeVisible()
      expect(await sectionText()).toBe(pageBefore)
      expect({ ...(await view(id)), observed_at: '' }).toEqual(apiBefore)
      await parentUnchanged(id, baseline, 'after reload')
      await capture('06-after-reload')
    })

    // ---- 7. Existing controls still work; a pause then resume does not re-offer after the proposal.
    await test.step('pause then resume leaves the recorded proposal and offers no new attempt', async () => {
      const proposed = await assignment(id)
      await page.getByRole('link', { name: 'Overview', exact: true }).click()
      await choose('Pause tracking')
      await submit('Pause tracking', 'paused')
      await expect(pausedBanner.getByText('Paused', { exact: true })).toBeVisible()
      await openEvaluationTool(page, 'Sample plan')
      await expect(article.getByText('Awaiting validation', { exact: true })).toBeVisible()
      await expect(article.getByRole('heading', { name: 'Attempts (2 of 3)' })).toBeVisible()
      await capture('07-paused')
      await page.getByRole('link', { name: 'Overview', exact: true }).click()
      await choose('Resume tracking')
      await submit('Resume tracking', 'waiting')
      await expect(waitingBanner.getByText('Waiting for execution support', { exact: true })).toBeVisible()
      await openEvaluationTool(page, 'Sample plan')
      // A real worker looks for work after the resume and is offered nothing.
      await signal('handoff-start-c')
      const settled = await observed()
      await expect.poll(observed, { timeout: 15_000 }).not.toBe(settled)
      await expect(article.getByText('Awaiting validation', { exact: true })).toBeVisible()
      await expect(article.getByRole('heading', { name: 'Attempts (2 of 3)' })).toBeVisible()
      await expect(article.getByText('Queued', { exact: true })).toHaveCount(0)
      await expect(article.getByText('Proposal recorded, not adopted', { exact: true })).toBeVisible()
      await expect(section.getByText(/The last refresh failed/)).toHaveCount(0)
      await expect(section.getByText(/The responsibility changed after this view/)).toHaveCount(0)
      const after = await assignment(id)
      expect(after).toEqual(proposed)
      const d = await detail(id)
      expect(d.record).toMatchObject({ state: 'waiting', blocker: 'execution_unavailable' })
      expect(d.record.record_version).toBeGreaterThan(baseline)
      expect((await view(id)).parent).toMatchObject({ state: 'waiting', record_version: d.record.record_version })
      log('pause then resume', { proposed, after, record: d.record })
      await capture('08-resumed')
    })

    // ---- 8. Another account receives no section data; no external request was made.
    await test.step('Bob receives no section data and the page made no external request', async () => {
      const bob = await playwright.request.newContext({ baseURL })
      try {
        await realLogin(bob, fixture.bob)
        const route = `responsibilities/${id}/planning-handoff`
        const results: Record<string, number> = {}
        for (const [name, client, workspace] of [
          ['bob-common', bob, ''], ['bob-workspace', bob, ws], ['alice-other-workspace', api, separate],
        ] as const) {
          const response = await client.get(scoped(route, workspace), { maxRedirects: 0 })
          const text = await response.text()
          results[name] = response.status()
          expect(response.status(), name).not.toBe(200)
          expect(text, name).not.toContain('assignments')
          expect(text, name).not.toContain(id)
        }
        expect(results['bob-common']).toBe(404)
        expect(results['bob-workspace']).toBe(403)
        expect(results['alice-other-workspace']).toBe(404)
        log('other scopes receive no handoff data', results)
      } finally {
        await bob.dispose()
      }
      expect(forbidden).toEqual([])
      expect([...routes].filter(r => r.startsWith('POST'))).toEqual(
        expect.arrayContaining(['POST /api/auth/login', 'POST ' + prefix + '/commands']))
      expect(operations.map(op => op.command.operation)).toEqual(['admit', 'pause', 'resume'])
      // The steady poll never ran faster than the 2 s floor. A shorter gap is accepted only
      // right after the page was re-qualified (navigation, availability read, command): the
      // hook restarts when its gate object is replaced and then reads at once (recorded, not hidden).
      const gaps: { gap: number; at: number }[] = []
      handoffReads.forEach((entry, i) => {
        if (i && handoffReads[i - 1].epoch === entry.epoch) gaps.push({ gap: entry.at - handoffReads[i - 1].at, at: entry.at })
      })
      const early = gaps.filter(g => g.gap < READ_FLOOR_MS - 250)
      const steady = gaps.filter(g => g.gap >= READ_FLOOR_MS - 250)
      const unexplained = early.filter(g => !triggers.some(t => t <= g.at && g.at - t <= 5_000))
      log('handoff read cadence', { reads: handoffReads.length, steadyReads: steady.length,
        earlyGapsMs: early.map(g => g.gap), unexplained: unexplained.map(g => g.gap),
        steadyMinMs: Math.min(...steady.map(g => g.gap)), steadyMaxMs: Math.max(...steady.map(g => g.gap)) })
      expect(steady.length).toBeGreaterThan(15)
      expect(unexplained).toEqual([])
      log('qualification', { project, browser: browser.version(), viewport: page.viewportSize(),
        operations: operations.map(op => op.command.operation), forbidden, routes: [...routes].sort(),
        secondsFromClaimToClosure: closedSeconds })
    })
  } catch (error) {
    await capture('failure').catch(() => {})
    log('failure', { location: page.url(), text: (await page.locator('body').innerText().catch(() => '')).slice(0, 3000),
      routes: [...routes], forbidden })
    throw error
  }
})
