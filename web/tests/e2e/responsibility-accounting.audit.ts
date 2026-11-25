import { openEvaluationTool } from './fixtures/evaluation-navigation'
import { expect as baseExpect, test, type APIRequestContext, type Locator } from '@playwright/test'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import path from 'node:path'
import type {
  SchemaAccountingUnitView, SchemaCommandEnvelope, SchemaCommandResult, SchemaPlanningHandoffView,
  SchemaResponsibilityAccountingView, SchemaSnapshot,
} from '../../contracts/generated/api'

// One deep scenario per project against the real backend (native auth, a real level 3 SQLite
// ledger), the real private worker listener and real worker processes started and SIGKILLed by
// the harness. No clock is faked: the 30 s lease and the 5 s sweep are the required limits, so
// each project waits roughly 40 s for the lapse. Both projects share one store, so they sign in
// under different payers: desktop as alice (shared with bob), Pixel 7 as carol (her own). Carol
// owns no workspace, so she works in the common workspace.
type Account = { username: string; password: string; uid: string }
type Fixture = {
  alice: Account; bob: Account; carol: Account; no_payer: Account; instance: string; workspaces: string[]
}
const expect = baseExpect.configure({ timeout: 30_000 })
const prefix = '/api/responsibilities/v1'
const scoped = (route: string, ws: string) => `${prefix}/${route}?dt_workspace=${encodeURIComponent(ws)}`
const LEASE_MS = 30_000
const SWEEP_MS = 5_000
test.use({ serviceWorkers: 'block' })
async function read<T>(api: APIRequestContext, url: string): Promise<T> {
  const response = await api.get(url, { maxRedirects: 0 })
  if (!response.ok()) throw Error(url + ' returned ' + response.status() + ' ' + (await response.text()))
  return response.json()
}

// What the person sees (English strings of web/locales/en/accounting.json) and the accepted
// evaluation numbers of the fixture: 4 tries, 1 MiB of saved progress, 40 test units of which
// 8 are set aside for recovery; one try sets aside 1 try, 278,528 bytes and 16 test units.
const UNITS = ['Tries', 'Saved progress (bytes)', 'Test units'] as const
type UnitTitle = (typeof UNITS)[number]
const WIRE: Record<UnitTitle, SchemaAccountingUnitView['unit']> = {
  Tries: 'attempts', 'Saved progress (bytes)': 'checkpoint_bytes', 'Test units': 'fixture_units',
}
const ALLOWANCE: Record<UnitTitle, number> = { Tries: 4, 'Saved progress (bytes)': 1_048_576, 'Test units': 40 }
const LABELS = ['Used', 'In use now', 'Uncertain', 'Set aside for recovery', 'Remaining for new work']
const OUTCOME: Record<string, string> = {
  in_progress: 'In progress', reported: 'Finished and reported',
  stopped_without_full_report: 'Stopped before reporting everything',
  reported_later: 'Reported after it was stopped', reported_more_than_set_aside: 'Reported more than was set aside',
}
const UNITS_NOTE = 'Test units are a stand-in measure reported by the planning exercise. They are not tokens or money.'
const UNCERTAIN_NOTE = 'If work stops without reporting (for example because it crashed), the unreported part stays counted as possibly used. If the same work reports later, the amount is corrected once.'
const WAITING_HEADING = 'Why new work is waiting'
type Cells = { used: number; inUse: number; uncertain: number; setAside: number; remaining: number }
type Shown = Record<string, Cells>
const cells = (used: number, inUse: number, uncertain: number, setAside: number, remaining: number): Cells =>
  ({ used, inUse, uncertain, setAside, remaining })
const grouped = (n: number) => n.toLocaleString('en')

test('responsibility accounting shows used, in use, uncertain and remaining through a kill', async (
  { page, context, browser, playwright, baseURL }, info
) => {
  test.setTimeout(420_000)
  page.setDefaultTimeout(45_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(path.join(home, 'browser-fixture.json'), 'utf8'))
  const project = info.project.name
  const mobile = project === 'accounting-mobile'
  const account = mobile ? fixture.carol : fixture.alice
  const ws = mobile ? '' : fixture.workspaces[0]
  const flag = (name: string) => path.join(home, name)
  const api = context.request
  const operations: SchemaCommandEnvelope[] = []
  const forbidden: string[] = []
  const routes = new Set<string>()
  const trace: object[] = []
  let accountingReads = 0
  let storeEpoch = ''
  const t0 = Date.now()
  const log = (label: string, data: object = {}) => {
    trace.push({ label, at: Date.now() - t0, ...data })
    writeFileSync(info.outputPath('observations.json'), JSON.stringify(trace, null, 2))
  }
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const section = page.getByRole('region', { name: 'Usage and limits (test exercise)', exact: true })
  // The app shell scrolls inside its own container, so a plain full-page shot is only one
  // viewport. Keep what the person sees (section scrolled into view), then the whole section
  // on a tall viewport of the same width (the layout is width-driven, so it does not change).
  async function capture(name: string) {
    const visible = await section.count() > 0
    if (visible) await section.scrollIntoViewIfNeeded({ timeout: 5_000 }).catch(() => {})
    await page.screenshot({ path: info.outputPath(name + '.png'), scale: 'css', animations: 'disabled' })
    const size = page.viewportSize()
    if (!visible || !size) return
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
  // A harness signal (the controls are those of the handoff scenario): the file is created here
  // and removed by the harness only after it has acted (worker holding, killed, or exited 0).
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
    if (req.method() === 'GET' && url.pathname.endsWith('/accounting')) accountingReads++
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
  const title = 'Plan a study week · ' + (mobile ? 'mobile' : 'desktop')
  let id = ''
  let assignmentId = ''
  const tries = section.getByRole('list', { name: 'Tries so far', exact: true })
  const tryRows = tries.getByRole('listitem')
  const waitingHeading = section.getByText(WAITING_HEADING, { exact: true })
  const uncertainNote = section.getByText(UNCERTAIN_NOTE, { exact: true })
  const observed = async () => (await section.getByText(/^Observed /).innerText()).trim()
  const accounting = () => read<SchemaResponsibilityAccountingView>(api, scoped(`responsibilities/${id}/accounting`, ws))
  const handoff = () => read<SchemaPlanningHandoffView>(api, scoped(`responsibilities/${id}/planning-handoff`, ws))
  const realLogin = async (client: APIRequestContext, who: Account) => {
    const response = await client.post('/api/auth/login', {
      maxRedirects: 0, data: { username: who.username, password: who.password },
    })
    expect(response.ok()).toBe(true)
    expect((await read<{ user_id: string }>(client, '/api/auth/status')).user_id).toBe(who.uid)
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
      .toEqual([1, account.uid, ws, fixture.instance, storeEpoch])
    await expect(dialog).toHaveCount(0)
    log('applied', { operation: operations.at(-1)!.command.operation, state })
    return result
  }

  // The visible numbers: every unit card of the section as {used, in use now, uncertain, set
  // aside for recovery, remaining}. "Set aside for recovery" is only drawn when it is above 0.
  async function shown(): Promise<Shown> {
    const cards = await section.locator('article').evaluateAll(els => els.map(el => ({
      title: el.getAttribute('aria-label') ?? '',
      rows: [...el.querySelectorAll('dl > div')].map(row =>
        [row.querySelector('dt')?.textContent ?? '', row.querySelector('dd')?.textContent ?? ''] as [string, string]),
    })))
    const result: Shown = {}
    for (const card of cards) {
      expect(card.rows.map(r => r[0]), card.title)
        .toEqual(card.title === 'Test units' ? LABELS : LABELS.filter(l => l !== 'Set aside for recovery'))
      const value: Record<string, number> = {}
      for (const [label, text] of card.rows) {
        if (!/^\d{1,3}(,\d{3})*$/.test(text)) throw Error(`${card.title} ${label} is not a plain number: ${text}`)
        value[label] = Number(text.replaceAll(',', ''))
      }
      result[card.title] = cells(value['Used'], value['In use now'], value['Uncertain'],
        value['Set aside for recovery'] ?? 0, value['Remaining for new work'])
    }
    return result
  }
  const fromApi = (view: SchemaResponsibilityAccountingView): Shown => Object.fromEntries(UNITS.map(unit => {
    const u = view.units.find(x => x.unit === WIRE[unit])!
    return [unit, cells(u.used, u.in_use_now, u.uncertain, u.set_aside_for_recovery, u.remaining)]
  }))
  // used + in use now + uncertain + set aside for recovery + remaining = allowance, for every unit shown.
  function conserve(snapshot: Shown, where: string) {
    expect(Object.keys(snapshot), where + ': the three units, in order').toEqual([...UNITS])
    for (const unit of UNITS) {
      const c = snapshot[unit]
      expect(c.used + c.inUse + c.uncertain + c.setAside + c.remaining,
        `${where}: ${unit} ${JSON.stringify(c)}`).toBe(ALLOWANCE[unit])
    }
  }
  // Plain language: the section's own text never carries the backend's vocabulary or an id.
  async function plain(where: string) {
    const text = await section.innerText()
    const banned: [string, RegExp][] = [
      ['worker', /\bworkers?\b/i], ['lease', /\bleas(?:e|es|ed|ing)\b/i], ['fence', /\bfenc(?:e|es|ed|ing)\b/i],
      ['payer', /\bpayers?\b/i], ['reservation', /\breserv/i],
      ['worker or payer handle', /\b[wp]_[a-z0-9-]+/i], ['wire value', /\b[a-z]+(?:_[a-z]+)+\b/],
      ['attempt id', /\battempt[-_ ]?(?:id|[0-9a-f]{6,})\b/i],
      ['uuid', /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i],
      ['long hex token', /\b[0-9a-f]{12,}\b/i],
    ]
    for (const [name, pattern] of banned) expect(text, `${where}: ${name} in the section text`).not.toMatch(pattern)
    for (const known of [id, assignmentId, account.uid, fixture.bob.uid]) {
      if (known) expect(text, `${where}: an id in the section text`).not.toContain(known)
    }
    return text
  }
  async function observe(where: string) {
    const snapshot = await shown()
    conserve(snapshot, where)
    await plain(where)
    log(where, { units: snapshot })
    return snapshot
  }
  // The page and the API agree on every number (polled: the page reads every 2 s), and every
  // try lists, in plain words, what was set aside, used, uncertain and given back per unit.
  async function agree(where: string) {
    await expect.poll(async () => {
      const onPage = await shown()
      const fromServer = fromApi(await accounting())
      return JSON.stringify(onPage) === JSON.stringify(fromServer) ? 'same' : JSON.stringify({ onPage, fromServer })
    }, { timeout: 30_000, intervals: [500, 1000] }).toBe('same')
    const view = await accounting()
    expect(view.units.map(u => u.allowance), where).toEqual(UNITS.map(u => ALLOWANCE[u]))
    expect(view).toMatchObject({ synthetic_exercise: true, uncertain_resolution: 'original_work_report_only' })
    const limits = {
      own_allowance: "The limit is this responsibility's own allowance.",
      shared: 'The limit is shared capacity.',
      setup: 'Usage limits need to be set up for your account. Ask the operator.',
    }
    if (view.constraint) await expect(section.getByText(limits[view.constraint], { exact: true })).toBeVisible()
    if (view.waiting.includes('shared_capacity_in_use')) {
      await expect(section.getByText(
        'Shared capacity is at its limit. New work cannot start with the capacity currently available.',
        { exact: true }
      )).toBeVisible()
    }
    await expect(section).not.toContainText('This will continue when it is free.')
    await expect(tryRows).toHaveCount(view.attempts.length)
    for (const [i, attempt] of view.attempts.entries()) {
      const row = tryRows.nth(i)
      await expect(row.getByText(`Try ${attempt.attempt_no} · Scope version ${attempt.scope_version}`, { exact: true })).toBeVisible()
      await expect(row.getByText(OUTCOME[attempt.outcome], { exact: true })).toBeVisible()
      await expect(row.locator('p')).toHaveText(attempt.units.map(leg =>
        `${UNITS.find(u => WIRE[u] === leg.unit)}: ${grouped(leg.reserved)} set aside, ${grouped(leg.consumed)} used, ` +
        `${grouped(leg.uncertain)} uncertain, ${grouped(leg.released)} given back`))
    }
    log(where + ' (server view)', { view })
    return view
  }

  try {
    // ---- 1. Sign in as the fixture user (alice on desktop, carol on Pixel 7) and admit a responsibility.
    let baseline = 0
    await test.step('sign in under this project\'s own payer and admit a responsibility', async () => {
      await page.goto('/login?next=' + encodeURIComponent('/responsibilities' + (ws ? '?dt_workspace=' + ws : '')),
        { waitUntil: 'domcontentloaded', timeout: 180_000 })
      await verifyNetworkGuard()
      await page.getByLabel('Email or username').fill(account.username, { timeout: 150_000 })
      await page.getByLabel('Password', { exact: true }).fill(account.password)
      await button('Sign in').click()
      await ready(button('Accept a responsibility'), true, 150_000)
      const initial = await read<SchemaSnapshot>(api, scoped('snapshot', ws))
      storeEpoch = initial.store_epoch
      expect(initial.records).toEqual([])
      expect(await read(api, scoped('availability', ws))).toMatchObject({ principal_id: account.uid, workspace_id: ws })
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
      await openEvaluationTool(page, 'Usage and limits')
      assignmentId = (await handoff()).assignments[0].assignment_id
      expect(baseline).toBeGreaterThan(0)
    })

    // ---- 2. The whole allowance is remaining and nothing is in use.
    let revision = 0
    await test.step('the section shows the whole allowance remaining and nothing in use', async () => {
      await expect(section).toBeVisible()
      await expect(section.getByRole('heading', { name: 'Usage and limits (test exercise)', exact: true })).toBeVisible()
      await expect(section.getByText(UNITS_NOTE, { exact: true })).toBeVisible()
      for (const unit of UNITS) await expect(section.getByRole('article', { name: unit, exact: true })).toBeVisible()
      await expect(section.getByText('Counted by the system', { exact: true })).toHaveCount(2)
      await expect(section.getByText('Reported by the planning exercise', { exact: true })).toHaveCount(1)
      await expect(section.getByText('No tries yet.', { exact: true })).toBeVisible()
      await expect.poll(shown, { timeout: 30_000 }).toEqual({
        Tries: cells(0, 0, 0, 0, 4),
        'Saved progress (bytes)': cells(0, 0, 0, 0, 1_048_576),
        'Test units': cells(0, 0, 0, 8, 32),
      })
      await observe('queued: whole allowance remaining')
      await expect(uncertainNote).toHaveCount(0)
      await expect(waitingHeading).toHaveCount(0)
      await expect(tryRows).toHaveCount(0)
      const view = await agree('queued')
      expect(view.waiting).toEqual([])
      expect(view.constraint).toBeNull()
      revision = view.accounting_revision
      // The browser re-reads: the observation time moves while nothing else does.
      const first = await observed()
      await expect.poll(observed, { timeout: 15_000 }).not.toBe(first)
      await capture('01-allowance')
    })

    // ---- 3. Worker A (a real process) claims and checkpoints: "in use now" appears.
    let claimedAt = 0
    await test.step('a worker starts: in use now appears and remaining drops by the same amount', async () => {
      claimedAt = await signal('handoff-start-a')
      // The held worker never renews: its 30 s lease is already running. Assert promptly.
      await expect.poll(shown, { timeout: 30_000 }).toEqual({
        Tries: cells(0, 1, 0, 0, 3),
        'Saved progress (bytes)': cells(0, 278_528, 0, 0, 1_048_576 - 278_528),
        'Test units': cells(0, 16, 0, 8, 16),
      })
      await observe('worker holding: in use now')
      await expect(tryRows).toHaveCount(1)
      await expect(tryRows.first().getByText('Try 1 · Scope version 1', { exact: true })).toBeVisible()
      await expect(tryRows.first().getByText('In progress', { exact: true })).toBeVisible()
      await expect(tryRows.first().getByText('Test units: 16 set aside, 1 used, 0 uncertain, 0 given back', { exact: true })).toBeVisible()
      await expect(uncertainNote).toHaveCount(0)
      await expect(waitingHeading).toHaveCount(0)
      const view = await agree('worker holding')
      expect(view.accounting_revision).toBeGreaterThanOrEqual(revision)
      revision = view.accounting_revision
      await capture('02-in-use-now')
    })

    // ---- 4. SIGKILL worker A after its checkpoint; the lease lapses; the unreported part is uncertain.
    let closedSeconds = 0
    let usedBytes = 0
    await test.step('the worker is SIGKILLed: after the lease lapses the unreported amount is uncertain', async () => {
      const killedAt = await signal('handoff-kill-a')
      const held = cells(0, 16, 0, 8, 16)
      const lapsed = cells(1, 0, 15, 8, 16)
      const sequence: { seconds: number; units: Shown }[] = []
      const deadline = Date.now() + 100_000
      let units: Shown = {}
      for (;;) {
        if (Date.now() > deadline) throw Error('The page never showed the uncertain amount: ' + JSON.stringify(sequence))
        units = await shown()
        conserve(units, 'while waiting for the lapse')
        if (JSON.stringify(units) !== JSON.stringify(sequence.at(-1)?.units)) {
          sequence.push({ seconds: Math.round((Date.now() - killedAt) / 100) / 10, units })
        }
        if (units['Test units']?.uncertain) break
        await page.waitForTimeout(250)
      }
      closedSeconds = (Date.now() - claimedAt) / 1000
      // The lapse was real (never shortened): the unreported amount appears only after the 30 s
      // lease and the sweep, and never before the lease could have lapsed.
      expect(closedSeconds).toBeGreaterThanOrEqual(LEASE_MS / 1000 - 10)
      expect(closedSeconds).toBeLessThanOrEqual((LEASE_MS + SWEEP_MS) / 1000 + 6 + 20)
      // Used, in use and uncertain moved together, in one step: in use -> used + uncertain.
      expect(sequence.slice(0, -1).map(s => s.units['Test units'])).toEqual(sequence.slice(0, -1).map(() => held))
      expect(sequence.at(-1)!.units['Test units']).toEqual(lapsed)
      log('lease lapse observed', { secondsSinceClaimAck: closedSeconds, sequence })
      await expect.poll(shown, { timeout: 30_000 }).toMatchObject({
        Tries: cells(1, 0, 0, 0, 3), 'Test units': lapsed,
      })
      const bytes = (await shown())['Saved progress (bytes)']
      usedBytes = bytes.used
      expect(usedBytes).toBeGreaterThan(0)
      expect(usedBytes).toBeLessThan(278_528)
      expect(bytes).toEqual(cells(usedBytes, 0, 0, 0, 1_048_576 - usedBytes))
      await observe('after the lapse: uncertain')
      // In plain words, attributed to the try that stopped.
      await expect(uncertainNote).toBeVisible()
      await expect(tryRows).toHaveCount(1)
      const one = tryRows.first()
      await expect(one.getByText('Try 1 · Scope version 1', { exact: true })).toBeVisible()
      await expect(one.getByText('Stopped before reporting everything', { exact: true })).toBeVisible()
      await expect(one.getByText('Test units: 16 set aside, 1 used, 15 uncertain, 0 given back', { exact: true })).toBeVisible()
      await expect(section.getByText('In progress', { exact: true })).toHaveCount(0)
      // 16 test units still fit, so nothing blocks a replacement: no waiting reason is drawn.
      await expect(waitingHeading).toHaveCount(0)
      const view = await agree('after the lapse')
      expect(view.waiting).toEqual([])
      expect(view.accounting_revision).toBeGreaterThan(revision)
      revision = view.accounting_revision
      await capture('03-uncertain')
    })

    // ---- 5. Worker B (a real process) replaces it, resumes from the saved progress and finishes.
    await test.step('a second worker replaces it and finishes: its unused capacity returns to remaining', async () => {
      const seen = new Map<string, Shown>()
      let running = true
      let sampling: unknown = null
      const sampler = (async () => {
        while (running && !sampling) {
          try {
            const snapshot = await shown()
            conserve(snapshot, 'while the replacement runs')
            seen.set(JSON.stringify(snapshot), snapshot)
          } catch (error) {
            sampling = error
          }
          await page.waitForTimeout(250)
        }
      })()
      try {
        await signal('handoff-start-b')
      } finally {
        running = false
        await sampler
      }
      if (sampling) throw sampling
      await expect.poll(shown, { timeout: 30_000 }).toMatchObject({
        Tries: cells(2, 0, 0, 0, 2), 'Test units': cells(4, 0, 15, 8, 13),
      })
      const final = await observe('after the replacement finished')
      expect(final['Saved progress (bytes)'].used).toBeGreaterThan(usedBytes)
      expect(final['Saved progress (bytes)'].inUse).toBe(0)
      await expect(tryRows).toHaveCount(2)
      await expect(tryRows.nth(0).getByText('Try 2 · Scope version 1', { exact: true })).toBeVisible()
      await expect(tryRows.nth(0).getByText('Finished and reported', { exact: true })).toBeVisible()
      await expect(tryRows.nth(0).getByText('Test units: 16 set aside, 3 used, 0 uncertain, 13 given back', { exact: true })).toBeVisible()
      // The uncertain amount stays with the try that stopped; the replacement does not inherit it.
      await expect(tryRows.nth(1).getByText('Stopped before reporting everything', { exact: true })).toBeVisible()
      await expect(tryRows.nth(1).getByText('Test units: 16 set aside, 1 used, 15 uncertain, 0 given back', { exact: true })).toBeVisible()
      await expect(uncertainNote).toBeVisible()
      await expect(waitingHeading).toHaveCount(0)
      const view = await agree('after the replacement')
      expect(view.attempts.map(a => [a.attempt_no, a.outcome])).toEqual([[2, 'reported'], [1, 'stopped_without_full_report']])
      expect(view.accounting_revision).toBeGreaterThan(revision)
      const during = [...seen.values()]
      log('states seen while the replacement ran', { states: during.map(s => s['Test units']) })
      if (mobile) {
        const widths = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth])
        expect(widths[0], 'no horizontal page scroll').toBeLessThanOrEqual(widths[1])
        const box = await section.boundingBox()
        expect(box!.x + box!.width, 'the section fits the viewport').toBeLessThanOrEqual(page.viewportSize()!.width + 1)
      }
      await capture('04-replacement-finished')
    })

    // ---- 6. A reload shows the same numbers: they are the server's, not the browser's.
    await test.step('a reload shows the same numbers', async () => {
      const before = await shown()
      await page.reload({ waitUntil: 'domcontentloaded' })
      await ready(page.getByRole('heading', { name: title }), false)
      await expect.poll(shown, { timeout: 30_000 }).toEqual(before)
      await observe('after reload')
      await agree('after reload')
      await capture('05-after-reload')
    })

    // ---- 7. Another account receives no accounting data; no external request was made.
    await test.step('another account receives no accounting data and the page made no external request', async () => {
      const bob = await playwright.request.newContext({ baseURL })
      try {
        await realLogin(bob, fixture.bob)
        const route = `responsibilities/${id}/accounting`
        const results: Record<string, number> = {}
        // Carol works in the common workspace; Alice's catalog workspaces are foreign to Carol and Bob.
        const targets: [string, APIRequestContext, string][] = mobile
          ? [['bob-common', bob, ''], ['bob-foreign-workspace', bob, fixture.workspaces[0]],
            ['carol-foreign-workspace', api, fixture.workspaces[0]]]
          : [['bob-common', bob, ''], ['bob-workspace', bob, ws], ['alice-other-workspace', api, fixture.workspaces[1]]]
        for (const [name, client, workspace] of targets) {
          const response = await client.get(scoped(route, workspace), { maxRedirects: 0 })
          const text = await response.text()
          results[name] = response.status()
          expect([403, 404], name).toContain(response.status())
          expect(text, name).not.toContain('fixture_units')
          expect(text, name).not.toContain(id)
        }
        log('other scopes receive no accounting data', results)
      } finally {
        await bob.dispose()
      }
      expect(forbidden).toEqual([])
      expect([...routes].filter(r => r.startsWith('POST'))).toEqual(
        expect.arrayContaining(['POST /api/auth/login', 'POST ' + prefix + '/commands']))
      expect(operations.map(op => op.command.operation)).toEqual(['admit'])
      expect(accountingReads).toBeGreaterThan(10)
      log('qualification', { project, account: account.username, workspace: ws || 'common', browser: browser.version(),
        viewport: page.viewportSize(), operations: operations.map(op => op.command.operation), forbidden,
        accountingReads, routes: [...routes].sort(), secondsFromClaimToUncertain: closedSeconds })
    })
  } catch (error) {
    await capture('failure').catch(() => {})
    log('failure', { location: page.url(), text: (await page.locator('body').innerText().catch(() => '')).slice(0, 3000),
      routes: [...routes], forbidden })
    throw error
  }
})
