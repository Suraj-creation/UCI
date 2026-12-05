import { expect as baseExpect, test, type APIRequestContext, type Locator } from '@playwright/test'
import { existsSync, readFileSync, unlinkSync, writeFileSync } from 'node:fs'
import { randomUUID } from 'node:crypto'
import { createServer } from 'node:http'
import path from 'node:path'
import type {
  SchemaChangeEnvelope, SchemaCommandEnvelope, SchemaCommandResult, SchemaResponsibilityDetail, SchemaSnapshot,
} from '../../contracts/generated/api'

type Account = { username: string; password: string; uid: string }
type Fixture = { alice: Account; bob: Account; instance: string; workspaces: string[] }
const expect = baseExpect.configure({ timeout: 30_000 })
const prefix = '/api/responsibilities/v1'
const scoped = (route: string, ws: string) => `${prefix}/${route}?dt_workspace=${encodeURIComponent(ws)}`
test.use({ serviceWorkers: 'block' })
async function read<T>(api: APIRequestContext, url: string): Promise<T> {
  const response = await api.get(url, { maxRedirects: 0 })
  if (!response.ok()) throw Error(url + " returned " + response.status() + " " + await response.text())
  return response.json()
}

test('retains native scoped tracking, receipts and feed across process restart', async (
  { page, context, browser, playwright, baseURL }, info
) => {
  test.setTimeout(540_000)
  page.setDefaultTimeout(45_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(path.join(home, 'browser-fixture.json'), 'utf8'))
  const project = info.project.name
  const desktop = project === 'responsibilities-desktop'
  const ws = fixture.workspaces[desktop ? 0 : 1]
  const workspaceName = desktop ? 'Tracking' : 'Separate workspace'
  const separate = fixture.workspaces.find(id => id !== ws)!
  const flag = (name: string) => path.join(home, name)
  const arm = (name: string) => writeFileSync(flag(name), '', { flag: 'wx' })
  const api = context.request
  const probe = async () => {
    const value = await read<{ instance: string; pid: number }>(api, '/api/evaluation-instance')
    expect(value.instance).toBe(fixture.instance)
    return value.pid
  }
  await probe()
  const operations: SchemaCommandEnvelope[] = []
  const receipts: SchemaCommandResult[] = []
  let storeEpoch: string
  const frames: { requestId: string; lastEventId: string; change: SchemaChangeEnvelope }[] = []
  const forbidden: string[] = []
  const routes = new Set<string>()
  const trace: object[] = []
  const log = (label: string, data: object) => {
    trace.push({ label, ...data })
    writeFileSync(info.outputPath('observations.json'), JSON.stringify(trace, null, 2))
  }
  const snap = () => read<SchemaSnapshot>(api, scoped('snapshot', ws))
  async function receipt(id: string): Promise<SchemaCommandResult> {
    // An unknown lookup can be retried by its original identity. Surface
    // every refusal; never replay a command to recover a missing reply.
    const url = scoped('commands/' + id, ws)
    for (const delay of [0, 1000, 2000, 4000]) {
      if (delay) await new Promise(resolve => setTimeout(resolve, delay))
      const response = await api.get(url, { maxRedirects: 0 })
      const body = await response.json()
      if (response.status() === 200) return body
      expect(response.status(), JSON.stringify(body)).toBe(503)
      expect(body.error.outcome).toBe('unknown')
      log('original lookup refused', { id, code: body.error.code, delay })
    }
    throw Error('Original receipt remained unresolved: ' + id)
  }
  const detail = (id: string) => read<SchemaResponsibilityDetail>(api, scoped('responsibilities/' + id, ws))
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  async function ready(locator: Locator, enabled = true, timeout = 60_000) {
    const posts = operations.length
    let attempts = 0
    let nextRetry = Date.now() + 1000
    await expect.poll(async () => {
      if (await locator.isVisible() && (!enabled || await locator.isEnabled())) return true
      // The real UI explicitly offers a read-only repair after an unavailable
      // snapshot/detail. Exercise that control, with bounded 1/2/4s backoff.
      const retry = button('Retry loading').first()
      if (attempts < 3 && Date.now() >= nextRetry && await retry.isVisible() && await retry.isEnabled()) {
        attempts++
        nextRetry = Date.now() + 1000 * 2 ** attempts
        await retry.click({ timeout: 3000 })
        log('explicit read-only retry', { attempts, location: page.url(), time: Date.now() })
        expect(operations).toHaveLength(posts)
      }
      return false
    }, { timeout, intervals: [200, 500, 1000] }).toBe(true)
  }
  async function choose(name: string) {
    const action = button(name)
    await ready(action)
    await action.click()
  }
  const capture = (name: string) => page.screenshot({ path: info.outputPath(name + '.png'), scale: 'css', animations: 'disabled' })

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
  // Empty surrounding sidebar indexes and disabled capability discovery. An
  // exact path allowlist leaves every native, task and tracking URL untouched.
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
  page.on('response', async r => {
    const url = new URL(r.url())
    if (url.pathname === prefix + '/availability') {
      const data = await r.json().catch(() => null)
      if (data && !data.available) log('unavailable', { status: r.status(), reason: data.reason })
    }
  })
  page.on('requestfailed', r => {
    if (new URL(r.url()).pathname.startsWith(prefix)) log('failed transport', { path: new URL(r.url()).pathname, error: r.failure() })
  })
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
    }
    if (url.pathname.startsWith('/api/')) routes.add(req.method() + ' ' + url.pathname)
    if (url.pathname === prefix + '/commands' && req.method() === 'POST') operations.push(req.postDataJSON())
    if (/^\/ws(?:\/|$)/.test(url.pathname))
      forbidden.push(req.method() + ' ' + url.pathname)
  })
  const network = await context.newCDPSession(page)
  await network.send('Network.enable')
  // Chromium applies this rule to redirect hops as well. The installed
  // Playwright route API by itself only handles the first URL of a redirect.
  await network.send('Network.setBlockedURLs', { urlPatterns: [
    { urlPattern: owned.origin + '/*', block: false },
    { urlPattern: 'http://*:*/*', block: true }, { urlPattern: 'https://*:*/*', block: true },
  ] })
  const openFeeds = new Map<string, string>()
  const scopedFeed = (url: URL) => url.origin === owned.origin && url.pathname === prefix + '/events'
    && url.searchParams.get('dt_workspace') === ws
  network.on('Network.responseReceived', event => {
    if (event.type === 'EventSource' && event.response.status === 200 && scopedFeed(new URL(event.response.url))) {
      const since = new URL(event.response.url).searchParams.get('cursor')!
      openFeeds.set(event.requestId, since)
      log('route stream opened', { requestId: event.requestId, since })
    }
  })
  network.on('Network.loadingFailed', event => openFeeds.delete(event.requestId))
  network.on('Network.loadingFinished', event => openFeeds.delete(event.requestId))
  network.on('Network.eventSourceMessageReceived', event => {
    if (event.eventName === 'responsibility_changed') {
      const frame = { requestId: event.requestId, lastEventId: event.eventId, change: JSON.parse(event.data) }
      frames.push(frame)
      log('received change frame', { requestId: frame.requestId, cursor: frame.lastEventId, commandId: frame.change.command_id })
    }
  })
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
      const httpBlocked = await page.evaluate(url =>
        fetch(url, { mode: 'no-cors' }).then(() => false, () => true), http)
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
  const title = 'Review a chapter · ' + (project.endsWith('mobile') ? 'mobile' : 'desktop')
  const initialRoute = '/responsibilities?dt_workspace=' + ws
  const realLogin = async (client: APIRequestContext, account: Account) => {
    const response = await client.post('/api/auth/login', {
      maxRedirects: 0,
      data: { username: account.username, password: account.password },
    })
    expect(response.ok()).toBe(true)
    const status = await read<{ user_id: string }>(client, '/api/auth/status')
    expect(status.user_id).toBe(account.uid)
  }
  async function submit(label: string, state: string) {
    const dialog = page.getByRole('dialog')
    await expect(dialog.getByRole('button', { name: label, exact: true })).toBeEnabled({ timeout: 30_000 })
    const reply = page.waitForResponse(r => new URL(r.url()).pathname === prefix + '/commands'
      && r.request().method() === 'POST')
    await dialog.getByRole('button', { name: label, exact: true }).click()
    const r = await reply
    const contentType = r.headers()['content-type'] || ''
    if (!contentType.toLowerCase().includes('application/json')) {
      log('non-JSON command transport', { status: r.status(), contentType, timing: r.request().timing(),
        commandId: operations.at(-1)?.command_id, operation: operations.at(-1)?.command.operation })
      throw Error('Non-JSON command response; see transport observations')
    }
    const body = await r.json()
    const commandId = operations.at(-1)!.command_id
    let result: SchemaCommandResult
    if (r.status() === 200) {
      result = body
    } else {
      log('command response refused', { commandId, operation: operations.at(-1)!.command.operation,
        status: r.status(), timing: r.request().timing(), body })
      // A timed-out operation may already have committed. Count it only if
      // the original identity and applied receipt are proved on real storage.
      expect(r.status(), JSON.stringify(body)).toBe(503)
      expect(body.error.outcome, JSON.stringify(body)).toBe('unknown')
      result = await receipt(commandId)
    }
    expect(result.outcome).toBe('applied')
    expect(result.record?.state).toBe(state)
    expect(result.command_id).toBe(operations.at(-1)?.command_id)
    const condition = await r.request().headerValue('x-responsibility-context')
    expect(condition).toBeTruthy()
    expect(JSON.parse(Buffer.from(condition!, 'base64url').toString('utf8'))).toEqual(
      [1, fixture.alice.uid, ws, fixture.instance, storeEpoch]
    )
    receipts.push(result)
    await expect(dialog).toHaveCount(0)
    log('applied', result)
    return result
  }
  async function verifyRestart(id: string, state: string) {
    const before = await snap()
    const d = await detail(id)
    expect(d.record.state).toBe(state)
    const old = await probe()
    const count = operations.length
    arm('restart-server')
    await expect.poll(() => existsSync(flag('restart-server')), { timeout: 90_000 }).toBe(false)
    const current = await probe()
    expect(current).not.toBe(old)
    await realLogin(api, fixture.alice)
    await page.reload({ waitUntil: 'domcontentloaded' })
    await ready(page.getByRole('heading', { name: d.scope.title }), false)
    expect(new URL(page.url()).searchParams.get('responsibility')).toBe(id)
    expect(await snap()).toEqual(before)
    expect(await detail(id)).toEqual(d)
    for (const original of receipts) expect(await receipt(original.command_id)).toEqual(original)
    await page.getByRole('link', { name: 'Activity', exact: true }).click()
    await expect(page.locator('section[aria-label="Current scope"] ol li')).toHaveCount(d.history.length)
    await page.getByRole('link', { name: 'Overview', exact: true }).click()
    expect(operations).toHaveLength(count)
    log('retained-store restart', { old, current, state, snapshot: before, detail: d, receipts: receipts.length })
  }
  try {
    await page.goto('/login?next=' + encodeURIComponent(initialRoute), { waitUntil: 'domcontentloaded', timeout: 180_000 })
    await verifyNetworkGuard()
    await page.getByLabel('Email or username').fill(fixture.alice.username, { timeout: 150_000 })
    await page.getByLabel('Password', { exact: true }).fill(fixture.alice.password)
    await button('Sign in').click()
    await ready(button('Accept a responsibility'), true, 150_000)
    const initial = await snap()
    storeEpoch = initial.store_epoch
    expect(initial.records).toEqual([])
    await expect.poll(() => [...openFeeds.values()].includes(initial.cursor), {
      timeout: 8_000,
      message: 'The idle event stream opens before its first periodic heartbeat',
    }).toBe(true)
    const a = await read<{ principal_id: string; execution_supported: boolean }>(api, scoped('availability', ws))
    expect(a).toMatchObject({ principal_id: fixture.alice.uid, execution_supported: false, workspace_id: ws })
    const board = await api.post('/api/task-board/cards', { maxRedirects: 0, data: { title: 'Manual card · ' + project } })
    expect(board.status()).toBe(201)
    const manualBoard = await board.json()
    expect(await snap()).toEqual(initial)

    await choose('Accept a responsibility')
    await expect(page.getByRole('dialog').getByText('Workspace ' + workspaceName, { exact: true })).toBeVisible()
    await page.getByLabel('Title', { exact: true }).fill(title)
    await page.getByLabel('Outcome', { exact: true }).fill('Explain the chapter in my own words.')
    const criteria = ['Write a summary\nList two questions', 'Explain 🪴']
    await page.getByLabel('Criterion 1', { exact: true }).fill(criteria[0])
    await button('Add criterion').click()
    await page.getByLabel('Criterion 2', { exact: true }).fill(criteria[1])
    await expect(page.getByLabel('Criterion 1', { exact: true })).toHaveValue(criteria[0])
    await capture('review')
    const firstCriterion = page.getByLabel('Criterion 1', { exact: true })
    await firstCriterion.focus()
    await expect(firstCriterion).toBeFocused()
    await firstCriterion.press('Tab')
    const removeFirst = button('Remove criterion 1')
    await expect(removeFirst).toBeFocused()
    const bounds = await removeFirst.boundingBox()
    expect(bounds).toBeTruthy()
    expect(bounds!.x).toBeGreaterThanOrEqual(0)
    expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(page.viewportSize()!.width)
    await capture('criteria-focus')
    log('criterion controls', { count: criteria.length, multiline: true, keyboardFocus: 'Remove criterion 1', bounds })
    const accepted = await submit('Accept and track', 'waiting')
    const id = accepted.record!.responsibility_id
    await ready(page.getByRole('heading', { name: title }), false)
    await ready(button('Pause tracking'))
    const selectedDetail = page.getByRole('region', { name: 'Current scope', exact: true })
    await expect(selectedDetail.getByRole('status').filter({ hasText: 'Waiting for execution support' })).toBeVisible()
    await capture('accepted')

    // Commit a real pause and lose only its acknowledgement. With driver
    // lookup still unavailable the original identity survives a page reload.
    await choose('Pause tracking')
    // The applied admission deliberately replaces the pre-admission feed.
    // Pin the route connection opened from its exact accepted HTTP cut.
    const fromAcceptedCut = () => [...openFeeds].filter(([, since]) => since === accepted.cursor)
    await expect.poll(() => fromAcceptedCut().length).toBe(1)
    const [[originalFeed]] = fromAcceptedCut()
    log('route stream before pause', { requestId: originalFeed, since: accepted.cursor })
    arm('cut-reply')
    arm('cut-lookup')
    const unknown = page.waitForResponse(r => r.url().includes('/commands/') && r.status() === 503)
    await page.getByRole('dialog').getByRole('button', { name: 'Pause tracking' }).click()
    const firstLookup = await unknown
    const lost = operations.at(-1)!.command_id
    expect(new URL(firstLookup.url()).pathname).toBe(prefix + '/commands/' + lost)
    const pauseFrame = () => frames.find(frame => frame.requestId === originalFeed
      && frame.change.command_id === lost && frame.change.record.responsibility_id === id
      && frame.change.record.state === 'paused' && frame.change.cursor === frame.lastEventId)
    await expect.poll(pauseFrame, { timeout: 20_000 }).toBeTruthy()
    expect(existsSync(flag('cut-lookup'))).toBe(true)
    log('original route pause frame', { originalFeed, ...pauseFrame()!, lookupStatus: firstLookup.status() })
    // The unknown command does not refresh the cut. Only the real route-owned
    // feed can publish its committed pause while the original lookup is down.
    await expect(selectedDetail.getByRole('status').filter({ hasText: 'Paused' })).toBeVisible({ timeout: 20_000 })
    const pending = page.waitForResponse(r => new URL(r.url()).pathname === prefix + '/commands/' + lost && r.status() === 503)
    await page.reload({ waitUntil: 'domcontentloaded' })
    await pending
    await expect(page.getByText(lost, { exact: true })).toBeVisible()
    // Keep the fault armed until the owner can explicitly check the receipt.
    const checkSaved = button('Check saved result')
    await ready(checkSaved)
    await capture('unknown')
    const resolved = page.waitForResponse(r => new URL(r.url()).pathname === prefix + '/commands/' + lost && r.status() === 200)
    unlinkSync(flag('cut-lookup'))
    // A concurrent automatic lookup can remove the button after the release.
    // In either path the exact successful GET and unchanged POST count are required.
    const [recovered] = await Promise.all([resolved, checkSaved.click({ timeout: 5_000 }).catch(error => {
      if (error.name !== 'TimeoutError') throw error
    })])
    const paused: SchemaCommandResult = await recovered.json()
    expect(paused.record?.state).toBe('paused')
    expect(paused.command_id).toBe(lost)
    receipts.push(paused)
    expect(operations).toHaveLength(2)
    await expect(page.getByText(lost, { exact: true })).toHaveCount(0)
    log('original recovered after reload', paused)

    await choose('Revise scope')
    await expect(page.getByRole('checkbox', { name: 'Resume after this scope revision.' })).not.toBeChecked()
    await page.getByLabel('Outcome', { exact: true }).fill('Explain two examples from the chapter.')
    await submit('Save revised scope', 'paused')
    await verifyRestart(id, 'paused')
    await choose('Resume tracking')
    await submit('Resume tracking', 'waiting')
    await choose('Cancel responsibility')
    await submit('Cancel responsibility', 'cancelled')
    await verifyRestart(id, 'cancelled')
    await capture('cancelled')
    await choose('Revise scope')
    const reopen = page.getByRole('checkbox', { name: /Reopen this cancelled responsibility/ })
    await expect(reopen).not.toBeChecked()
    await expect(button('Save revised scope')).toBeDisabled()
    await page.getByLabel('Title', { exact: true }).fill(title + ' (reopened)')
    await reopen.check()
    await submit('Save revised scope', 'waiting')
    await ready(page.getByRole('heading', { name: title + ' (reopened)' }), false)
    const final = await detail(id)
    expect(final.scope.completion_criteria).toEqual(criteria)
    expect(final.scope.scope_version).toBe(3)
    expect(final.history.map(h => h.reason)).toEqual(expect.arrayContaining([
      'tracking_accepted', 'execution_unavailable', 'paused', 'scope_revised', 'resumed', 'cancelled', 'scope_reopened',
    ]))
    const last = receipts.at(-1)!
    // Successful commands trigger a fresh snapshot that can supersede their own feed frame.
    expect(await read(api, '/api/task-board')).toEqual(manualBoard)
    await ready(button('Pause tracking'))
    await capture('reopened')
    await page.getByRole('link', { name: 'Activity', exact: true }).click()
    await page.getByRole('heading', { name: 'History' }).scrollIntoViewIfNeeded()
    await capture('history')
    expect(operations.map(x => x.command.operation)).toEqual(['admit', 'pause', 'revise', 'resume', 'cancel', 'revise'])

    // Replay committed changes from a cursor issued before both restarts.
    const replay = await page.evaluate(async ({ url, finalCursor }) => {
      return new Promise<string[]>((resolve, reject) => {
        const s = new EventSource(url)
        const seen: string[] = []
        const timeout = setTimeout(() => { s.close(); reject(Error('replay timed out')) }, 15_000)
        s.addEventListener('responsibility_changed', e => {
          seen.push(e.lastEventId)
          if (e.lastEventId === finalCursor) {
            clearTimeout(timeout); s.close(); resolve(seen)
          }
        })
        s.onerror = () => { clearTimeout(timeout); s.close(); reject(Error('replay failed')) }
      })
    }, { url: scoped('events', ws) + '&cursor=' + initial.cursor, finalCursor: last.cursor })
    expect(replay).toEqual(receipts.map(r => r.cursor))
    const bob = await playwright.request.newContext({ baseURL })
    try {
      await realLogin(bob, fixture.bob)
      const reviewed = await read<SchemaSnapshot>(api, scoped('snapshot', ''))
      const condition = Buffer.from(JSON.stringify([1, fixture.alice.uid, '', reviewed.instance_id, reviewed.store_epoch])).toString('base64url')
      const checked = { 'X-Responsibility-Context': condition }
      const nativeBefore = await read<SchemaSnapshot>(bob, scoped('snapshot', ''))
      const correct = await api.get(scoped('snapshot', ''), { headers: checked, maxRedirects: 0 })
      expect(await correct.json()).toEqual(reviewed)
      const stale = await bob.get(scoped('snapshot', ''), { headers: checked, maxRedirects: 0 })
      expect(stale.status()).toBe(403)
      expect((await stale.json()).error.code).toBe('scope_denied')
      const stalePost = await bob.post(scoped('commands', ''), {
        headers: checked, maxRedirects: 0,
        data: { ...operations[0], command_id: randomUUID() },
      })
      expect(stalePost.status()).toBe(403)
      expect((await stalePost.json()).error).toMatchObject({ code: 'scope_denied', outcome: 'not_applied' })
      expect(await read<SchemaSnapshot>(bob, scoped('snapshot', ''))).toEqual(nativeBefore)
      log('reviewed condition through Next', { correct: correct.status(), staleRead: stale.status(), stalePost: stalePost.status(), commonWorkspace: '', unchanged: true })
      for (const [client, other] of [[api, separate], [bob, '']] as const) {
        const otherSnapshot = await read<SchemaSnapshot>(client, scoped('snapshot', other))
        expect(otherSnapshot.records.map(r => r.responsibility_id)).not.toContain(id)
        for (const route of ['responsibilities/' + id, 'commands/' + lost]) {
          const denied = await client.get(scoped(route, other), { maxRedirects: 0 })
          expect(denied.status()).toBe(route.startsWith('commands/') ? 503 : 404)
        }
        const deniedControl = await client.post(scoped('commands', other), {
          maxRedirects: 0,
          data: { ...operations[1], command_id: randomUUID() },
        })
        expect(deniedControl.status()).toBe(404)
        const deniedFeed = await client.get(scoped('events', other) + '&cursor=' + last.cursor, { maxRedirects: 0 })
        expect(deniedFeed.status()).toBe(403)
        expect((await deniedFeed.json()).error.code).toBe('scope_denied')
      }
      expect((await bob.get(scoped('snapshot', ws), { maxRedirects: 0 })).status()).toBe(403)
      expect((await detail(id))).toEqual(final)
    } finally {
      await bob.dispose()
    }
    expect(forbidden).toEqual([])
    log('qualification', { project, browser: browser.version(), viewport: page.viewportSize(),
      operations: operations.map(op => op.command.operation), replay, forbidden, routes: [...routes].sort() })
  } catch (error) {
    await capture('failure').catch(() => {})
    log('failure', { location: page.url(), text: (await page.locator('body').innerText().catch(() => '')).slice(0, 2000),
      routes: [...routes], forbidden })
    throw error
  }
})

