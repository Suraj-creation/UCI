import {
  expect as baseExpect, test,
  type APIRequestContext, type Frame as BrowserFrame, type Locator, type Page, type Request as BrowserRequest, type TestInfo,
} from '@playwright/test'
import { readFileSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import path from 'node:path'

/**
 * One full scenario per project (companion-desktop, companion-mobile) against the
 * opt-in `--mode companion` fixture: real native accounts, catalog, grant, settings,
 * sessions, voice (guarded, never called), unified WebSocket, turn service and
 * SQLite. Only the engine leaf is deterministic test code. No provider, no speech
 * hardware, no network. Pixel 7 emulation is not a physical keyboard/mic test.
 */
type Account = { username: string; password: string; uid: string }
type Fixture = {
  alice: Account; bob: Account; instance: string; workspaces: string[]
  companion: { profile_id: string; model_id: string; reply: string; model_name: string; profile_name: string }
}
type Counters = { outbound_attempts: number; outbound: string[]; engine_turns: number; patches_restored: boolean | null }
type Frame = { dir: 'sent' | 'received'; json: Record<string, unknown> }
type Socket = { query: string[]; frames: Frame[]; closed: boolean }
type Json = Record<string, any>

const expect = baseExpect.configure({ timeout: 30_000 })
test.use({ serviceWorkers: 'block' })
const WORKSPACE_NAMES = ['Tracking', 'Separate workspace']
const DRAFTS_DB = 'deeptutor-workspace-drafts'
const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i
// The only account-state writes the scenario may cause. Everything else fails the run.
const EXPECTED_MUTATIONS = new Set([
  'POST /api/auth/login', 'POST /api/auth/logout',
  'PUT /api/settings/draft', 'PUT /api/settings/ui', 'DELETE /api/settings/draft',
])
// Paths served by routers the fixture really mounts. Anything else under /api is a legacy shell
// read the fixture does not serve: FastAPI answers it with exactly {"detail":"Not Found"}.
const UPDATE_STATUS_PATH = '/api/system/update'
const MOUNTED = /^\/api\/(auth|settings|sessions|voice|responsibilities|task-board|evaluation-)/
type Failure = { phase: string; method: string; path: string; status: number; detail: string; auditedCapability?: true; auditedLogoutDenial?: true }
const key = (f: Failure) => `${f.phase}: ${f.method} ${f.path} ${f.status}${f.detail ? ' ' + f.detail : ''}`
// Candidate only: it is proven unrouted below by probing the path (FastAPI's exact unrouted body).
const isLegacyUnrouted = (f: Failure) => f.method === 'GET' && !MOUNTED.test(f.path) &&
  f.path !== UPDATE_STATUS_PATH && f.status === 404
const isProjection503 = (f: Failure) => f.method === 'GET' && f.path === '/api/settings/llm-options' && f.status === 503
const isResources400 = (f: Failure) => f.method === 'GET' && f.path === '/api/settings/workspace/resources' && f.status === 400
// Denials the scenario itself provokes (account switch step), by exact path and status only.
// Bob visits Alice's workspace: the real routes deny it. Exact phase, method, path and status;
// the 404 additionally carries the native reason.
const EXPECTED_DENIALS = new Set<string>(['bob: GET /api/sessions 404'])
const MAX_RESOURCES_400 = 4
// Expected unrouted shell reads, including the three pilot reads below.
// A new unmounted call fails.
const EXPECTED_LEGACY = new Set([
  '/api/capabilities/registered', '/api/courses', '/api/dashboard/suggestions', '/api/knowledge-bases/list',
  '/api/mastery-paths/topics/index', '/api/partner-groups', '/api/partners', '/api/reading/workspaces/index',
  '/api/subagents/connections', '/api/subagents/settings', '/api/system/status', '/api/tools',
  // Pilot reads the companion fixture leaves unmounted: the Inbox study suggestions (d372af2), Chat home
  // Continue (43c5ead) and the sidebar study-review availability (4ce974e). Each is still probed below.
  '/api/learning-offers', '/api/continue', '/api/study-reviews/availability',
])
// The projection 503 and Bob's denials are not quality thresholds. The gate is functional: every wait for
// the launcher or panel must succeed without a reload, so a read that exhausts the page's own retries
// (two retries, so up to three answers per access cycle) fails the scenario by itself. The raw count and
// the longest streak of consecutive 503 answers are reported per project. This guard only detects a loop.
const RUNAWAY_GUARD = 50
const BOB_REASON = 'The workspace is no longer registered for this user.'
const SESSION_CAPABILITIES_PATH = '/api/sessions/capabilities'
const WORKSPACE_RESOURCES_PATH = '/api/settings/workspace/resources'
const LOGOUT_DENIAL_PATHS = new Set([WORKSPACE_RESOURCES_PATH, SESSION_CAPABILITIES_PATH])
const LOGGED_OUT_REASON = 'Not authenticated'
const ANONYMOUS_DENIAL_HEADER = 'x-aven-evaluation-anonymous'

async function read<T = Json>(api: APIRequestContext, url: string): Promise<T> {
  const response = await api.get(url, { maxRedirects: 0 })
  if (!response.ok()) throw Error(url + ' returned ' + response.status())
  return response.json()
}

function watchSockets(page: Page): Socket[] {
  const sockets: Socket[] = []
  page.on('websocket', ws => {
    const url = new URL(ws.url())
    if (url.pathname !== '/ws') return
    const entry: Socket = { query: [...url.searchParams.keys()].sort(), frames: [], closed: false }
    sockets.push(entry)
    const keep = (dir: Frame['dir']) => (frame: { payload: string | Buffer }) => {
      try { entry.frames.push({ dir, json: JSON.parse(String(frame.payload)) }) } catch { /* not JSON */ }
    }
    ws.on('framesent', keep('sent'))
    ws.on('framereceived', keep('received'))
    ws.on('close', () => { entry.closed = true })
  })
  return sockets
}
const frames = (sockets: Socket[]) => sockets.flatMap(s => s.frames)
const starts = (sockets: Socket[]) => frames(sockets).filter(f => f.dir === 'sent' && f.json.type === 'start_turn')

type Box = { x: number; y: number; width: number; height: number }
const intersects = (a: Box, b: Box) =>
  Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x) > 0.5 &&
  Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) > 0.5

test('companion conversation: native auth, sessions, WebSocket, storage and layout', async (
  { page, context, browser, playwright, baseURL }, info: TestInfo
) => {
  test.setTimeout(1_500_000)
  page.setDefaultTimeout(45_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(path.join(home, 'browser-fixture.json'), 'utf8'))
  const project = info.project.name
  const mobile = project.endsWith('mobile')
  const ws = fixture.workspaces[mobile ? 1 : 0]
  const other = fixture.workspaces[mobile ? 0 : 1]
  const [wsName, otherName] = mobile ? [WORKSPACE_NAMES[1], WORKSPACE_NAMES[0]] : WORKSPACE_NAMES
  const pair = { profile_id: fixture.companion.profile_id, model_id: fixture.companion.model_id }
  const owned = new URL(baseURL!)
  const api = context.request
  const trace: object[] = []
  const log = (label: string, data: object = {}) => {
    trace.push({ label, ...data })
    writeFileSync(info.outputPath('observations.json'), JSON.stringify(trace, null, 2))
  }
  // A picture is evidence only of what is on screen: a visible landmark of the real content is
  // required first, so a blank or loading page cannot be recorded silently.
  const capture = async (name: string, landmark: Locator | null, target: Page = page, masks: Locator[] = []) => {
    if (landmark) await expect(landmark, `capture ${name}: landmark`).toBeVisible({ timeout: 60_000 })
    await target.screenshot({
      path: info.outputPath(name + '.png'), scale: 'css', animations: 'disabled', mask: masks,
      // The Next development overlay is not product UI. It is hidden for every picture.
      style: 'nextjs-portal { display: none !important }',
    })
  }

  // ---- Isolation observers: foreign network, mutations, voice, canonical feed, console.
  const external: string[] = []
  const mutations: string[] = []
  const failures: Failure[] = []
  const projectionAnswers: number[] = [] // status of every companion-projection answer, in arrival order
  let phase = 'alice'
  let bobNavigated = false
  const consoleKinds: Record<string, number> = {}
  const voice: string[] = []
  const canonical: { events: number; commands: number; availability: number } = { events: 0, commands: 0, availability: 0 }
  const ledger: { method: string; path: string; query: Record<string, string> }[] = []
  const pageErrors: string[] = []
  let consoleErrors = 0
  const probes = new Set<string>()
  const denied = (url: string) => { if (!probes.has(url)) external.push(url) }
  const auditedCapabilities = new WeakSet<BrowserRequest>()
  const loggedOutReads = new WeakSet<BrowserRequest>()
  let awaitingLogout = false
  let signedOutByAudit = false
  let logoutOracleChecked = false
  const scopedCapabilityRead = (method: string, url: URL) =>
    method === 'GET' && url.pathname === SESSION_CAPABILITIES_PATH &&
    url.searchParams.size === 1 && url.searchParams.get('dt_workspace') === ws
  const observe = (target: Page) => {
    target.on('request', req => {
      const url = new URL(req.url())
      if (['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin) denied(url.href)
      if (!url.pathname.startsWith('/api/')) return
      // Chromium can dispatch the first credential-free read before Playwright observes the
      // logout response. signOut still requires the native logout to succeed.
      if (target === page && url.origin === owned.origin && (awaitingLogout || signedOutByAudit) &&
        req.method() === 'GET' && LOGOUT_DENIAL_PATHS.has(url.pathname)) loggedOutReads.add(req)
      if (target === page && phase === 'bob' && bobNavigated && scopedCapabilityRead(req.method(), url) &&
        !req.isNavigationRequest() && req.frame().url() === new URL(chatUrl(sessionId), owned).href)
        auditedCapabilities.add(req)
      ledger.push({ method: req.method(), path: url.pathname, query: Object.fromEntries(url.searchParams) })
      if (req.method() !== 'GET') mutations.push(req.method() + ' ' + url.pathname)
      if (url.pathname.startsWith('/api/voice')) voice.push(req.method() + ' ' + url.pathname)
      if (url.pathname === '/api/responsibilities/v1/events') canonical.events++
      if (url.pathname === '/api/responsibilities/v1/commands') canonical.commands++
      if (url.pathname === '/api/responsibilities/v1/availability') canonical.availability++
    })
    target.on('response', async response => {
      const url = new URL(response.url())
      const request = response.request()
      if (target === page && url.origin === owned.origin && request.method() === 'POST' && response.status() === 200) {
        if (url.pathname === '/api/auth/logout' && awaitingLogout) signedOutByAudit = true
        if (url.pathname === '/api/auth/login') signedOutByAudit = false
      }
      if (url.pathname === '/api/settings/llm-options' && url.searchParams.has('companion_workspace'))
        projectionAnswers.push(response.status())
      if (!url.pathname.startsWith('/api/') || response.status() < 400) return
      const responsePhase = phase
      const auditedCapability = auditedCapabilities.has(request)
      // The fixture reports what the backend received even if navigation discards the body.
      const logoutRead = loggedOutReads.has(request) && response.status() === 401
      const logoutEvidence = logoutRead ? Promise.all([
        response.headerValue(ANONYMOUS_DENIAL_HEADER).catch(() => null),
        response.headerValue('www-authenticate').catch(() => null),
      ]) : null
      let detail = ''
      try {
        const body = await response.json()
        detail = String(body?.detail ?? body?.error?.code ?? '').slice(0, 80)
      } catch { /* not JSON */ }
      const [anonymous, challenge] = (await logoutEvidence) ?? [null, null]
      const auditedLogoutDenial = anonymous === '1' && challenge === 'Bearer' && (!detail || detail === LOGGED_OUT_REASON)
      failures.push({
        phase: auditedCapability ? 'bob' : responsePhase,
        method: request.method(), path: url.pathname, status: response.status(), detail,
        ...(auditedCapability ? { auditedCapability: true } : {}),
        ...(auditedLogoutDenial ? { auditedLogoutDenial: true } : {}),
      })
    })
    target.on('pageerror', error => pageErrors.push(error.message.slice(0, 200)))
    target.on('console', message => {
      if (message.type() !== 'error') return
      consoleErrors++
      // A failed resource names its URL; group those by path so the dominant cause is visible.
      const source = message.location().url
      const kind = /Failed to load resource/.test(message.text()) && source
        ? 'resource ' + new URL(source).pathname + ' ' + message.text().replace(/^.*status of /, '').slice(0, 24)
        : message.text().slice(0, 100)
      consoleKinds[kind] = (consoleKinds[kind] ?? 0) + 1
    })
  }
  observe(page)
  // The page retries a busy (503) projection itself. The audit adds no reload recovery: a wait that
  // still fails fails the run. The 503 answers and their longest streak are reported per project; a streak
  // of three would mean the page's retries were exhausted and is asserted against below.
  const projection503 = () => failures.filter(isProjection503).length
  const longest503Streak = () => {
    let best = 0
    let run = 0
    for (const status of projectionAnswers) { run = status === 503 ? run + 1 : 0; best = Math.max(best, run) }
    return best
  }
  const hmr = new URL('/_next/webpack-hmr', owned)
  hmr.protocol = 'ws:'
  const turnSocket = new URL('/ws', owned)
  turnSocket.protocol = 'ws:'
  const isHmr = (url: URL) => url.origin === hmr.origin && url.pathname === hmr.pathname
  await context.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin, route => {
    denied(route.request().url())
    return route.abort('blockedbyclient')
  })
  // Only the owned turn socket and Next's own HMR socket may open.
  await context.routeWebSocket(url => !isHmr(url) && !(url.origin === turnSocket.origin && url.pathname === '/ws'), socket => {
    denied(socket.url())
    return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
  })
  const network = await context.newCDPSession(page)
  await network.send('Network.enable')
  // Why does Bob's page ask for Alice's data at all? Record the document and initiator of every
  // Bob-phase sessions/responsibilities request, and whether it came after the audit's own navigation.
  const bobTrace: { path: string; document: string; initiator: string; frame: string; afterAuditNavigation: boolean; scopedCapabilityRead: boolean }[] = []
  network.on('Network.requestWillBeSent', event => {
    if (phase !== 'bob') return
    const url = new URL(event.request.url)
    if (!/^\/api\/(sessions|responsibilities)/.test(url.pathname)) return
    const top = event.initiator.stack?.callFrames?.[0]
    const document = new URL(event.documentURL)
    bobTrace.push({
      path: url.pathname, document: document.pathname, initiator: event.initiator.type,
      frame: top ? `${top.functionName || '(anonymous)'} ${new URL(top.url, owned).pathname}:${top.lineNumber}` : '',
      afterAuditNavigation: bobNavigated,
      scopedCapabilityRead: scopedCapabilityRead(event.request.method, url) && document.searchParams.get('dt_workspace') === ws,
    })
  })
  await network.send('Network.setBlockedURLs', { urlPatterns: [
    { urlPattern: owned.origin + '/*', block: false },
    { urlPattern: 'http://*:*/*', block: true }, { urlPattern: 'https://*:*/*', block: true },
  ] })
  // Observation only: count microphone prompts and IndexedDB writes; both call through.
  await context.addInitScript(() => {
    const w = window as unknown as { __mic: number; __idbOps: [string, string, string | null][] }
    w.__mic = 0
    w.__idbOps = []
    const media = navigator.mediaDevices
    if (media?.getUserMedia) {
      const original = media.getUserMedia.bind(media)
      media.getUserMedia = (...args: Parameters<typeof original>) => { w.__mic++; return original(...args) }
    }
    for (const method of ['put', 'delete', 'add', 'clear'] as const) {
      const original = IDBObjectStore.prototype[method] as (...args: unknown[]) => IDBRequest
      IDBObjectStore.prototype[method] = function (this: IDBObjectStore, ...args: unknown[]) {
        w.__idbOps.push([method, this.name, typeof args[1] === 'string' ? args[1] : method === 'delete' ? String(args[0]) : null])
        return original.apply(this, args)
      } as never
    }
    // Next's development badge sits where the fixed launcher is; it is not product UI.
    document.addEventListener('DOMContentLoaded', () => {
      const style = document.createElement('style')
      style.textContent = 'nextjs-portal { display: none !important }'
      document.head.appendChild(style)
    })
  })

  // ---- Locators.
  const launcher = (target: Page = page) => target.getByRole('button', { name: 'Open coworker', exact: true })
  const panel = (target: Page = page) => target.locator('[data-companion-dialog-owner] [role="dialog"]')
  const draftBox = (target: Page = page) => panel(target).getByRole('textbox', { name: 'Message draft' })
  // The panel's own live composer status. Since 43c5ead the shown reply also carries
  // Keep my place, whose save confirmation is a second role=status region in the dialog.
  const composerStatus = (target: Page = page) =>
    panel(target).getByRole('status').and(panel(target).locator('[aria-live="polite"]'))
  const keepPlace = (target: Page = page) => panel(target).getByRole('button', { name: 'Keep my place', exact: true })
  const model = (target: Page = page) => panel(target).getByLabel('Conversation model')
  const sendButton = (target: Page = page) => panel(target).getByRole('button', { name: 'Send', exact: true })
  const closeButton = (target: Page = page) => panel(target).getByRole('button', { name: 'Close coworker' }).first()
  const pageComposer = (target: Page = page) => target.getByRole('textbox', { name: 'How can I help you today?' })
  const pageSend = (target: Page = page) => target.locator('main').getByRole('button', { name: 'Send', exact: true })
  const counters = () => read<Counters>(api, '/api/evaluation-companion')
  const login = async (account: Account, next: string, target: Page = page) => {
    await target.goto('/login?next=' + encodeURIComponent(next), { waitUntil: 'domcontentloaded', timeout: 180_000 })
    await target.getByLabel('Email or username').fill(account.username, { timeout: 150_000 })
    await target.getByLabel('Password', { exact: true }).fill(account.password)
    await target.getByRole('button', { name: 'Sign in', exact: true }).click()
    await expect(target).not.toHaveURL(/\/login/, { timeout: 120_000 })
  }
  const signOut = async () => {
    const menu = page.getByRole('button', { name: 'Open navigation' })
    if (await menu.isVisible()) await menu.click()
    awaitingLogout = true
    try {
      const result = page.waitForResponse(response => {
        const url = new URL(response.url())
        return url.origin === owned.origin && url.pathname === '/api/auth/logout' && response.request().method() === 'POST'
      })
      await page.getByRole('button', { name: 'Sign out' }).click()
      expect((await result).status()).toBe(200)
      await expect(page).toHaveURL(/\/login/)
    } finally {
      awaitingLogout = false
    }
    if (!logoutOracleChecked) {
      // Exercise the same mounted routes from the signed-out page. This
      // proves both denials even when the previous shell finishes quickly.
      for (const path of LOGOUT_DENIAL_PATHS) {
        const params = new URLSearchParams({ dt_workspace: ws })
        if (path === WORKSPACE_RESOURCES_PATH) params.set('workspace_id', ws)
        const denied = await page.evaluate(async ({ url, anonymousHeader }) => {
          const response = await fetch(url, { cache: 'no-store' })
          return { status: response.status, challenge: response.headers.get('www-authenticate'),
            anonymous: response.headers.get(anonymousHeader), body: await response.json() }
        }, { url: path + '?' + params.toString(), anonymousHeader: ANONYMOUS_DENIAL_HEADER })
        expect(denied).toEqual({ status: 401, challenge: 'Bearer', anonymous: '1', body: { detail: LOGGED_OUT_REASON } })
      }
      logoutOracleChecked = true
    }
  }
  const sidebar = async (name: string, target: Page = page) => {
    const menu = target.getByRole('button', { name: 'Open navigation' })
    if (await menu.isVisible()) await menu.click()
    await target.getByRole('link', { name, exact: true }).first().click()
  }
  const ensureLauncher = (target: Page = page) => expect(launcher(target)).toBeVisible({ timeout: 25_000 })
  const openPanel = async (target: Page = page) => {
    await expect(launcher(target)).toBeVisible({ timeout: 25_000 })
    await launcher(target).click()
    await expect(draftBox(target)).toBeVisible({ timeout: 25_000 })
  }
  const savedDrafts = (target: Page = page) => target.evaluate(name => new Promise<{
    version: number; stores: string[]; rows: [string, Json][]
  }>((resolve, reject) => {
    const request = indexedDB.open(name)
    request.onerror = () => reject(request.error)
    request.onsuccess = () => {
      const db = request.result
      const stores = [...db.objectStoreNames]
      const out = { version: db.version, stores, rows: [] as [string, Json][] }
      if (!stores.includes('drafts')) { db.close(); resolve(out); return }
      const tx = db.transaction('drafts')
      const cursor = tx.objectStore('drafts').openCursor()
      cursor.onsuccess = () => {
        const item = cursor.result
        if (item) { out.rows.push([String(item.key), item.value as Json]); item.continue() }
      }
      tx.oncomplete = () => { db.close(); resolve(out) }
    }
  }), DRAFTS_DB)
  // A second document in the same browser profile writes the same store directly.
  const rawDraftWrite = async (key: string, value: Json | null) => {
    const writer = await context.newPage()
    try {
      await writer.goto('/login', { waitUntil: 'domcontentloaded' })
      await writer.evaluate(({ name, key, value }) => new Promise<void>((resolve, reject) => {
        const request = indexedDB.open(name, 1)
        request.onupgradeneeded = () => request.result.createObjectStore('drafts')
        request.onerror = () => reject(request.error)
        request.onsuccess = () => {
          const db = request.result
          const tx = db.transaction('drafts', 'readwrite')
          if (value) tx.objectStore('drafts').put(value, key); else tx.objectStore('drafts').delete(key)
          tx.oncomplete = () => { db.close(); resolve() }
          tx.onerror = tx.onabort = () => reject(tx.error)
        }
      }), { name: DRAFTS_DB, key, value })
    } finally { await writer.close() }
  }
  const draftOps = (target: Page = page) => target.evaluate(() =>
    (window as unknown as { __idbOps: [string, string, string | null][] }).__idbOps.filter(op => op[1] === 'drafts'))
  const clearOps = (target: Page = page) => target.evaluate(() => {
    (window as unknown as { __idbOps: unknown[] }).__idbOps.length = 0
  })

  const sockets = watchSockets(page)
  // The conditional draft write starts with a forced account check. Wait for that positive signal,
  // queue a read behind any write transaction on the same store, then a short bounded settle.
  const authReads = () => ledger.filter(r => r.path === '/api/auth/status').length
  const settledAfterWrite = async (authBefore: number) => {
    await expect.poll(authReads, { timeout: 30_000 }).toBeGreaterThan(authBefore)
    await savedDrafts()
    await page.evaluate(() => new Promise(resolve => setTimeout(resolve, 500)))
  }
  const chatUrl = (id = '') => `/chat${id ? '/' + encodeURIComponent(id) : ''}?dt_workspace=${encodeURIComponent(ws)}`
  const draftKey = (account: Account, workspace: string, route = '/chat') => `${account.uid}:${workspace}:${route}`
  const baseline = { turns: 0 }
  let bobAvailabilityDetail = ''
  const text = 'Please summarise photosynthesis.'
  const edit = ' Keep it short.'
  let sessionId = ''

  try {
    await test.step('probe the loopback instance and marker, with zero outbound baseline', async () => {
      const instance = await read<{ instance: string; pid: number }>(api, '/api/evaluation-instance')
      expect(instance.instance).toBe(fixture.instance)
      const marker = JSON.parse(readFileSync(path.join(home, 'data/system/aven/evaluation.json'), 'utf8'))
      expect(marker.instance_id).toBe(fixture.instance)
      expect(marker.profile).toBe('evaluation-v1')
      const state = await counters()
      expect(state.outbound_attempts).toBe(0)
      baseline.turns = state.engine_turns
      log('instance', { pid: instance.pid, outbound: state.outbound_attempts, turnsBefore: baseline.turns })
    })

    await test.step('foreign HTTP and WebSocket canaries are refused before any account loads', async () => {
      await page.goto('/login', { waitUntil: 'domcontentloaded', timeout: 180_000 })
      let connections = 0
      const listener = createServer((_, res) => res.end('probe'))
      listener.on('connection', () => connections++)
      listener.on('upgrade', (_, socket) => socket.destroy())
      await new Promise<void>((resolve, reject) => { listener.once('error', reject); listener.listen(0, '127.0.0.1', resolve) })
      try {
        const address = listener.address()
        if (!address || typeof address === 'string') throw Error('Missing probe port')
        const httpUrl = `http://127.0.0.1:${address.port}/ordinary-page`
        const wsUrl = `ws://127.0.0.1:${address.port}/_next/webpack-hmr`
        probes.add(httpUrl); probes.add(wsUrl)
        const blocked = await page.evaluate(url => fetch(url, { mode: 'no-cors' }).then(() => false, () => true), httpUrl)
        const closeCode = await page.evaluate(url => new Promise<number>(resolve => {
          new WebSocket(url).onclose = e => resolve(e.code)
        }), wsUrl)
        expect(blocked).toBe(true)
        expect(closeCode).toBe(1008)
        expect(connections).toBe(0)
        log('foreign HTTP and WS refused', { blocked, closeCode, connections })
      } finally {
        await new Promise<void>((resolve, reject) => listener.close(e => e ? reject(e) : resolve()))
        probes.clear()
      }
    })

    await test.step('logged out: private route redirects to login; no launcher; options refused', async () => {
      const anonymous = await playwright.request.newContext({ baseURL })
      try {
        const options = await anonymous.get(`/api/settings/llm-options?companion_workspace=${ws}`, { maxRedirects: 0 })
        expect(options.status()).toBe(401)
        expect((await options.text()).includes(fixture.companion.reply)).toBe(false)
      } finally { await anonymous.dispose() }
      const anonymousRoute = new URL(chatUrl(), owned).href
      const loginDocument = await page.goto(anonymousRoute, { waitUntil: 'domcontentloaded' })
      expect(loginDocument?.request().redirectedFrom()?.url(), 'the proxy redirects the private document before hydration')
        .toBe(anonymousRoute)
      await expect(page).toHaveURL(/\/login/)
      // The sign-in form is the positive readiness signal; only then is "no launcher" meaningful.
      const form = page.getByLabel('Email or username')
      await expect(form).toBeVisible({ timeout: 90_000 })
      await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()
      await expect(launcher()).toHaveCount(0)
      await capture('login-denied', form, page, [form, page.getByLabel('Password', { exact: true })])
    })

    await test.step('native login with a temporary account; settings shows one launcher and an explicit handoff', async () => {
      await login(fixture.alice, '/settings/general?dt_workspace=' + ws)
      await ensureLauncher()
      await expect(launcher()).toHaveCount(1)
      await expect(launcher()).toBeVisible()
      expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain(fixture.alice.password)
      await expect(page.locator('[data-companion-dialog-owner]')).toHaveCount(0)
      await expect(page.getByRole('textbox', { name: 'Message draft' })).toHaveCount(0)
      await launcher().click()
      const handoff = panel()
      await expect(handoff).toHaveCount(1)
      await expect(handoff.getByRole('button', { name: 'Open conversation', exact: true })).toBeVisible()
      await expect(handoff.getByRole('textbox')).toHaveCount(0)
      await expect(launcher()).toHaveCount(0)
      expect(sockets).toHaveLength(0)
      expect(ledger.some(r => r.path === '/api/settings/llm-options' && r.query.companion_workspace === ws && r.query.dt_workspace === ws)).toBe(true)
      expect(mutations.filter(m => m.includes('/api/sessions'))).toEqual([])
      // The two footer buttons of the handoff dialog are 44 px targets (measured on both projects).
      const handoffButtons: Record<string, number> = {}
      for (const [name, button] of [
        ['Open conversation', handoff.getByRole('button', { name: 'Open conversation', exact: true })],
        ['Close coworker (footer)', handoff.getByRole('button', { name: 'Close coworker' }).last()],
      ] as const) {
        const box = (await button.boundingBox())!
        expect(box.height, `handoff ${name} height`).toBeGreaterThanOrEqual(43.99)
        handoffButtons[name] = box.height
      }
      log('handoff button heights', handoffButtons)
      await capture('settings-handoff', panel())
      await closeButton().click()
      await expect(panel()).toHaveCount(0)
      await expect(launcher()).toBeFocused()
      log('settings handoff', { launchers: 1, socketsOpened: sockets.length })
    })

    await test.step('scoped Profile hydrates and offers the same single launcher and handoff', async () => {
      const profileUrl = new URL('/profile?dt_workspace=' + ws, owned).href
      const started = performance.now()
      const response = await page.goto(profileUrl, { waitUntil: 'domcontentloaded' })
      expect(response?.status()).toBe(200)
      await expect(page).toHaveURL(profileUrl)
      const loaded = performance.now()
      log('profile document', { loadMs: Math.round(loaded - started) })
      await Promise.all([
        expect(page.locator('main').getByText(fixture.alice.username, { exact: true }).first(),
          'native Profile content after hydration').toBeVisible({ timeout: 25_000 }).then(() => {
          log('profile content ready', { hydrationMs: Math.round(performance.now() - loaded) })
        }),
        ensureLauncher().then(() => {
          log('profile launcher ready', { hydrationMs: Math.round(performance.now() - loaded) })
        }),
      ])
      await expect(launcher()).toHaveCount(1)
      await launcher().click()
      await expect(panel().getByRole('button', { name: 'Open conversation', exact: true })).toBeVisible()
      await expect(panel().getByRole('textbox')).toHaveCount(0)
      await capture('utility-handoff', panel())
      await closeButton().click()
      expect(sockets).toHaveLength(0)
    })

    await test.step('handoff opens the workspace dialog ready, once, with the actual query scope', async () => {
      await page.goto('/settings/general?dt_workspace=' + ws, { waitUntil: 'domcontentloaded' })
      await expect(launcher()).toBeVisible({ timeout: 25_000 })
      await launcher().click()
      await panel().getByRole('button', { name: 'Open conversation', exact: true }).click()
      await expect(draftBox()).toBeVisible({ timeout: 30_000 })
      await expect(page).toHaveURL(new RegExp('/chat\\?dt_workspace=' + ws + '$'))
      expect(new URL(page.url()).searchParams.has('companion')).toBe(false)
      await expect(panel()).toHaveCount(1)
      await expect(launcher()).toHaveCount(0)
      expect(ledger.filter(r => r.path === '/api/settings/llm-options' && r.query.companion_workspace === ws).length).toBeGreaterThan(0)
      expect(sockets).toHaveLength(0)
      log('workspace dialog ready', { url: new URL(page.url()).pathname, sockets: sockets.length })
    })

    await test.step('model choice, missing speech reasons and the scoped tracking link', async () => {
      const select = model()
      const pairValue = JSON.stringify([pair.profile_id, pair.model_id])
      const preselected = (await select.inputValue()) === pairValue
      // A model choice is required: with text but no model Send stays disabled.
      await draftBox().fill('Model choice probe')
      await select.selectOption('')
      await expect(select).toHaveValue('')
      await expect(sendButton()).toBeDisabled()
      await select.selectOption(pairValue)
      await expect(sendButton()).toBeEnabled()
      await draftBox().fill('')
      await expect(select).toHaveValue(pairValue)
      log('model choice required', { nativelyPreselected: preselected, sendDisabledWithoutModel: true })
      await expect(select.locator('option:checked')).toHaveText(`${fixture.companion.model_name} · ${fixture.companion.profile_name}`)
      await expect(panel().getByText('Recording is unavailable for this account')).toBeVisible()
      await expect(panel().getByRole('button', { name: 'Record a message' })).toHaveCount(0)
      await expect(panel().getByRole('button', { name: 'Play aloud' })).toHaveCount(0)
      const tracking = panel().getByRole('link', { name: 'View tracked responsibilities' })
      await expect(tracking).toBeVisible()
      expect(await tracking.getAttribute('href')).toBe(`/responsibilities?dt_workspace=${ws}`)
      expect(canonical.availability).toBeGreaterThan(0)
      expect(canonical.events).toBe(0)
      expect(canonical.commands).toBe(0)
      expect(voice).toEqual([])
      expect(await page.evaluate(() => (window as unknown as { __mic: number }).__mic)).toBe(0)
      log('options and link', { availabilityReads: canonical.availability, events: canonical.events, commands: canonical.commands })
    })

    await test.step('focus: autofocus, trapped Tab cycle, Escape closes and restores the launcher', async () => {
      await expect(draftBox()).toBeFocused()
      const seen = new Set<string>()
      for (let i = 0; i < 8; i++) {
        await page.keyboard.press('Tab')
        const active = await page.evaluate(() => {
          const el = document.activeElement as HTMLElement | null
          return { inside: !!el?.closest('[role="dialog"]'), name: el?.getAttribute('aria-label') || el?.textContent?.trim() || el?.tagName || '' }
        })
        expect(active.inside).toBe(true)
        seen.add(active.name)
      }
      await page.keyboard.press('Shift+Tab')
      expect(await page.evaluate(() => !!document.activeElement?.closest('[role="dialog"]'))).toBe(true)
      for (const name of ['Close coworker', 'View tracked responsibilities']) expect([...seen]).toContain(name)
      log('keyboard cycle', { reachable: [...seen].sort() })
      // Opened by the hint (no launcher click): focus must not be lost to the document body.
      await page.keyboard.press('Escape')
      await expect(panel()).toHaveCount(0)
      const afterHint = await page.evaluate(() => {
        const el = document.activeElement as HTMLElement | null
        return el && el !== document.body ? (el.getAttribute('aria-label') || el.tagName) : 'body'
      })
      expect(afterHint).not.toBe('body')
      // Opened by the launcher: Escape returns focus to that launcher.
      await launcher().click()
      await expect(draftBox()).toBeFocused()
      await page.keyboard.press('Escape')
      await expect(panel()).toHaveCount(0)
      await expect(launcher()).toBeFocused()
      log('focus return', { afterHintOpen: afterHint, afterLauncherOpen: 'launcher' })
      await launcher().click()
      await expect(draftBox()).toBeFocused()
    })

    await test.step('refocus keeps the open panel and its draft: focus and visibilitychange, same proof, no turn', async () => {
      const kept = 'Draft that must survive a refocus'
      await draftBox().fill(kept)
      const turns = (await counters()).engine_turns
      const startFrames = starts(sockets).length
      const socketCount = sockets.length
      for (const [label, dispatch] of [
        ['window focus', () => page.evaluate(() => window.dispatchEvent(new Event('focus')))],
        ['visibilitychange (document visible)', () => page.evaluate(() => {
          if (document.visibilityState !== 'visible') throw Error('document is not visible')
          document.dispatchEvent(new Event('visibilitychange'))
        })],
      ] as const) {
        const answers = projectionAnswers.length
        await dispatch()
        // The recheck really ran (a new projection answer), then the same view returns: panel, draft, focus target.
        await expect.poll(() => projectionAnswers.length, { timeout: 30_000 }).toBeGreaterThan(answers)
        await expect(panel()).toBeVisible({ timeout: 30_000 })
        await expect(draftBox()).toHaveValue(kept)
        await expect(panel()).toHaveCount(1)
        log('refocus', { event: label, panelVisible: true, draftKept: true })
      }
      expect(starts(sockets).length).toBe(startFrames)
      expect(sockets.length).toBe(socketCount)
      expect((await counters()).engine_turns).toBe(turns)
      await draftBox().fill('')
    })

    await test.step('type, edit and send: exactly one real WebSocket start, provider-free leaf', async () => {
      await draftBox().fill(text)
      await draftBox().press('End')
      await draftBox().pressSequentially(edit)
      await expect(draftBox()).toHaveValue(text + edit)
      await expect(composerStatus()).toContainText('Draft ready')
      expect(starts(sockets)).toHaveLength(0)
      const before = await counters()
      await capture('draft', panel())
      await sendButton().click()
      await expect.poll(() => starts(sockets).length).toBe(1)
      const start = starts(sockets)[0].json
      expect(start).toMatchObject({ type: 'start_turn', content: text + edit, workspace_id: ws, llm_selection: pair })
      expect(typeof start.client_submission_id).toBe('string')
      expect(start.attachments).toEqual([])
      await expect.poll(() => frames(sockets).filter(f => f.dir === 'received' && f.json.type === 'done').length).toBe(1)
      const session = frames(sockets).find(f => f.dir === 'received' && f.json.type === 'session')!.json as Json
      sessionId = String(session.metadata.session_id)
      expect(sockets).toHaveLength(1)
      expect(sockets[0].query).toEqual(['dt_workspace', 'expected_principal', 'expected_workspace'])
      const after = await counters()
      expect(after.engine_turns - before.engine_turns).toBe(1)
      expect(after.outbound_attempts).toBe(0)
      log('start_turn', { frames: frames(sockets).length, sessionBound: !!sessionId, engineTurns: after.engine_turns - before.engine_turns })
    })

    await test.step('own-BIND promotion reopens the panel at /chat/<id> with the reply and an empty editor', async () => {
      await expect(page).toHaveURL(new RegExp(`/chat/${sessionId}\\?dt_workspace=${ws}$`), { timeout: 90_000 })
      await expect(panel()).toHaveCount(1)
      await expect(panel().getByText(fixture.companion.reply, { exact: true })).toBeVisible()
      await expect(draftBox()).toHaveValue('')
      await expect(composerStatus()).toContainText('Ready')
      // The promoted reply offers Keep my place; nothing is saved until it is pressed.
      await expect(keepPlace()).toBeVisible()
      await expect(panel().getByRole('status')).toHaveCount(2)
      await expect(panel().getByRole('status').and(panel().locator(':not([aria-live])'))).toHaveText('')
      await expect(panel().getByText('Recording is unavailable for this account')).toBeVisible()
      await expect(panel().getByText('Speech playback is unavailable for this account')).toBeVisible()
      await capture('reply-promoted', panel().getByText(fixture.companion.reply, { exact: true }))
      expect(starts(sockets)).toHaveLength(1)
    })

    await test.step('native evidence: one persisted user row and reply, same text in ordinary chat', async () => {
      const detail = await read(api, `/api/sessions/${sessionId}?dt_workspace=${ws}`)
      const rows: Json[] = detail.messages
      expect(rows.filter(r => r.role === 'user').map(r => r.content)).toEqual([text + edit])
      expect(rows.filter(r => r.role === 'assistant').map(r => r.content)).toEqual([fixture.companion.reply])
      expect(detail.preferences.llm_selection).toEqual(pair)
      expect(detail.status).toBe('completed')
      const list = await read<{ sessions: Json[] }>(api, `/api/sessions?dt_workspace=${ws}`)
      expect(list.sessions.map(s => s.id)).toContain(sessionId)
      await closeButton().click()
      await expect(panel()).toHaveCount(0)
      const main = page.locator('main')
      // The conversation title repeats the first message; the transcript bubble is the second match.
      await expect(main.getByText(text + edit, { exact: true }).last()).toBeVisible()
      await expect(main.getByText(fixture.companion.reply, { exact: true }).first()).toBeVisible()
      expect(voice).toEqual([])
      expect(await page.evaluate(() => (window as unknown as { __mic: number }).__mic)).toBe(0)
      await capture('ordinary-chat', main.getByText(text + edit, { exact: true }).last())
      log('native rows', { user: 1, assistant: 1, sessionStatus: detail.status })
    })

    await test.step('an explicitly selected reply opens the scoped review without submitting a command', async () => {
      await openPanel()
      const startsBefore = starts(sockets).length
      const draftWritesBefore = (await draftOps()).length
      const destinations: URL[] = []
      const observeDestination = (frame: BrowserFrame) => {
        if (frame === page.mainFrame()) destinations.push(new URL(frame.url()))
      }
      page.on('framenavigated', observeDestination)
      try {
        await panel().getByRole('button', { name: 'Use this reply as a starting point', exact: true }).click()
        const review = page.getByRole('dialog', { name: 'Review and accept', exact: true })
        await expect(review).toBeVisible()
        await expect(page).toHaveURL(new URL('/responsibilities?dt_workspace=' + ws, owned).href)
        await expect(review.getByText(`Workspace ${wsName}`, { exact: true })).toBeVisible()
        await expect(review.getByText(`Owner account ${fixture.alice.username}`, { exact: true })).toBeVisible()
        await expect(review.getByText(/^From the conversation “.+”$/)).toBeVisible()
        await expect(review.getByRole('textbox', { name: 'Title', exact: true })).toBeFocused()
        await expect(review.getByRole('textbox', { name: 'Outcome', exact: true })).toHaveValue('')
        await expect(review.getByRole('button', { name: 'Accept and track', exact: true })).toBeDisabled()
        const reply = review.getByText(fixture.companion.reply, { exact: true })
        await expect(reply).toBeHidden()
        await capture('review-blank', review)
        await review.getByText('Selected reply', { exact: true }).click()
        await expect(reply).toBeVisible()
        await capture('review-selected-reply', reply)
        const hinted = destinations.find(url => url.pathname === '/responsibilities' && url.searchParams.has('draft'))
        if (!hinted) throw new Error('The review route did not receive an opaque draft hint')
        expect([...hinted.searchParams.keys()].sort()).toEqual(['draft', 'dt_workspace'])
        expect(hinted.searchParams.get('draft')).toMatch(UUID_V4)
        expect(hinted.searchParams.get('dt_workspace')).toBe(ws)
        expect(hinted.hash).toBe('')
        expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage])))
          .not.toContain(fixture.companion.reply)
        expect(await draftOps()).toHaveLength(draftWritesBefore)
        expect(canonical.commands).toBe(0)
        expect(starts(sockets)).toHaveLength(startsBefore)
        await review.getByRole('button', { name: 'Close', exact: true }).last().click()
        await expect(review).toHaveCount(0)
        await page.goBack()
        await expect(page).toHaveURL(new URL(chatUrl(sessionId), owned).href)
        await ensureLauncher()
        await expect(review).toHaveCount(0)
        await expect(panel()).toHaveCount(0)
        log('selected reply review', { scoped: true, blankOutcome: true, opaqueHint: true, commands: canonical.commands })
      } finally {
        page.off('framenavigated', observeDestination)
      }
    })

    await test.step('the responsibility link opens only the route-owned surface; no canonical command', async () => {
      await openPanel()
      const eventsBefore = canonical.events
      const destination = '/responsibilities?dt_workspace=' + ws
      const tracking = panel().getByRole('link', { name: 'View tracked responsibilities' })
      await expect(tracking).toHaveAttribute('href', destination)
      const started = performance.now()
      await tracking.click()
      await expect(page).toHaveURL(new URL(destination, owned).href)
      log('tracking destination', { transitionMs: Math.round(performance.now() - started) })
      await expect(page.getByRole('heading', { name: 'Responsibilities', exact: true, level: 1 })).toBeVisible()
      await expect(panel()).toHaveCount(0)
      await expect.poll(() => canonical.events, { message: 'responsibility feed opens at the destination' })
        .toBeGreaterThan(eventsBefore)
      expect(canonical.commands).toBe(0)
      log('tracking link followed', { eventsOnPanel: eventsBefore, eventsAfter: canonical.events, commands: canonical.commands })
      await page.goBack()
      await expect(page).toHaveURL(new RegExp(`/chat/${sessionId}`))
      await ensureLauncher()
      await expect(panel()).toHaveCount(0)
    })

    await test.step('workspace switch drops the in-memory draft and does not revive it on return', async () => {
      await openPanel()
      await draftBox().fill('private panel draft')
      await closeButton().click()
      await openPanel()
      await expect(draftBox()).toHaveValue('private panel draft')
      await closeButton().click()
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      await page.evaluate(() => {
        const trace: { event: string; saves?: (string | null)[] }[] = []
        Object.assign(window, { __avenWorkspaceSwitchTrace: trace })
        window.addEventListener('click', event => {
          if (event.target instanceof Element && event.target.closest('[role="menuitemradio"]')) {
            trace.push({ event: 'menu click' })
          }
        }, true)
        window.addEventListener('deeptutor:before-workspace-switch', event => {
          const pending = (event as CustomEvent<Promise<void>[]>).detail
          const entry: (typeof trace)[number] = { event: 'draft persistence' }
          trace.push(entry)
          queueMicrotask(() => {
            void Promise.allSettled(pending).then(results => {
              entry.saves = results.map(result => result.status === 'fulfilled' ? null :
                result.reason instanceof Error ? result.reason.message.slice(0, 100) : 'Draft save rejected')
            })
          })
        })
        window.addEventListener('deeptutor:workspace-switch-error', () => { trace.push({ event: 'switch refused' }) })
      })
      try {
        await page.getByRole('button', { name: 'Conversation workspace' }).click()
        await page.getByRole('menuitemradio', { name: otherName }).click()
        await expect(page).toHaveURL(new RegExp('dt_workspace=' + other), { timeout: 90_000 })
      } finally {
        log('workspace switch persistence', { trace: await page.evaluate(() =>
          (window as unknown as { __avenWorkspaceSwitchTrace?: unknown }).__avenWorkspaceSwitchTrace).catch(() => null) })
      }
      await openPanel()
      await expect(draftBox()).toHaveValue('')
      await closeButton().click()
      await page.getByRole('button', { name: 'Conversation workspace' }).click()
      await page.getByRole('menuitemradio', { name: wsName }).click()
      await expect(page).toHaveURL(new RegExp('dt_workspace=' + ws), { timeout: 90_000 })
      await openPanel()
      await expect(draftBox()).toHaveValue('')
      expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain('private panel draft')
      expect((await savedDrafts()).rows.some(([, row]) => String(row.text).includes('private panel draft'))).toBe(false)
      await closeButton().click()
      log('workspace switch', { from: wsName, to: otherName, draftRevived: false })
    })

    await test.step('layout: project size and 200% equivalent, hit targets, overlap, safe area, visual viewport', async () => {
      const project = page.viewportSize()!
      const zoom200 = { width: Math.floor(project.width / 2), height: Math.floor(project.height / 2) }
      await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
      await ensureLauncher()
      const rows: object[] = []
      for (const [label, size] of [['project', project], ['zoom200', zoom200]] as const) {
        await page.setViewportSize(size)
        const launcherBox = (await launcher().boundingBox())!
        expect(launcherBox.width).toBeGreaterThanOrEqual(43.99)
        expect(launcherBox.height).toBeGreaterThanOrEqual(43.99)
        await openPanel()
        // A disabled Send has pointer-events none by design: measure it enabled.
        await draftBox().fill('Layout probe')
        await expect(sendButton()).toBeEnabled()
        const targets: Record<string, Locator> = {
          close: closeButton(), model: model(), draft: draftBox(), send: sendButton(),
          tracking: panel().getByRole('link', { name: 'View tracked responsibilities' }),
        }
        const boxes: Record<string, Box> = {}
        const dialog = (await panel().boundingBox())!
        const checkSharedLayout = async (position: string) => {
          const controls = Object.entries(targets)
          const elements = await Promise.all(controls.map(async ([name, control]) => {
            const element = await control.elementHandle()
            if (!element) throw Error(`${label} after ${position}: ${name} is missing`)
            return element
          }))
          try {
            // All rectangles must describe the same layout. A scrolled control
            // can extend behind the header while its overflow clips that part.
            const visible = await page.evaluate(elements => elements.map(element => {
              const rect = element.getBoundingClientRect()
              let left = Math.max(0, rect.left), right = Math.min(innerWidth, rect.right)
              let top = Math.max(0, rect.top), bottom = Math.min(innerHeight, rect.bottom)
              for (let parent = element.parentElement; parent; parent = parent.parentElement) {
                const { overflowX, overflowY } = getComputedStyle(parent)
                if (overflowX === 'visible' && overflowY === 'visible') continue
                const boundary = parent.getBoundingClientRect()
                const x = boundary.left + parent.clientLeft, y = boundary.top + parent.clientTop
                if (overflowX !== 'visible') {
                  left = Math.max(left, x)
                  right = Math.min(right, x + parent.clientWidth)
                }
                if (overflowY !== 'visible') {
                  top = Math.max(top, y)
                  bottom = Math.min(bottom, y + parent.clientHeight)
                }
              }
              return left < right && top < bottom ? { x: left, y: top, width: right - left, height: bottom - top } : null
            }), elements)
            for (const [index, first] of visible.entries()) {
              if (!first) continue
              for (const [offset, second] of visible.slice(index + 1).entries()) {
                if (!second) continue
                expect(intersects(first, second),
                  `${label} after ${position}: ${controls[index][0]} overlaps ${controls[index + offset + 1][0]}`).toBe(false)
              }
            }
          } finally {
            await Promise.all(elements.map(element => element.dispose()))
          }
        }
        if (label === 'project') await checkSharedLayout('opening the dialog')
        // The dialog body scrolls at short heights. Bring each control into view, then
        // require it to lie inside the dialog and to own the point at its centre.
        for (const [name, locator] of Object.entries(targets)) {
          await locator.scrollIntoViewIfNeeded()
          const box = (await locator.boundingBox())!
          boxes[name] = box
          expect(box.x, `${label} ${name} left`).toBeGreaterThanOrEqual(dialog.x - 0.5)
          expect(box.x + box.width, `${label} ${name} right`).toBeLessThanOrEqual(dialog.x + dialog.width + 0.5)
          expect(box.y + box.height, `${label} ${name} bottom`).toBeLessThanOrEqual(size.height + 0.5)
          expect(await locator.evaluate(el => {
            const r = el.getBoundingClientRect()
            const top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)
            return !!top && (top === el || el.contains(top))
          }), `${label}: ${name} owns its centre point`).toBe(true)
          if (label === 'project') await checkSharedLayout(`showing ${name}`)
        }
        for (const name of ['close', 'send']) {
          expect(boxes[name].width, `${label} ${name} width`).toBeGreaterThanOrEqual(43.99)
          expect(boxes[name].height, `${label} ${name} height`).toBeGreaterThanOrEqual(43.99)
        }
        expect(dialog.x).toBeGreaterThanOrEqual(0)
        expect(dialog.x + dialog.width).toBeLessThanOrEqual(size.width + 0.5)
        expect(dialog.y + dialog.height).toBeLessThanOrEqual(size.height + 0.5)
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
        await capture('layout-' + label, panel())
        rows.push({ label, size, dialog, close: boxes.close, send: boxes.send, launcher: launcherBox })
        await draftBox().fill('')
        await closeButton().click()
      }
      await page.setViewportSize(project)
      // Safe area: Chromium's own inset override, when this build offers it.
      const cdp = await context.newCDPSession(page)
      let insetOutcome = 'unavailable'
      try {
        await cdp.send('Emulation.setSafeAreaInsetsOverride' as never, { insets: { top: 0, left: 0, right: 0, bottom: 34 } } as never)
        await openPanel()
        const padding = await panel().evaluate(el => parseFloat(getComputedStyle(el).paddingBottom))
        expect(padding).toBeGreaterThanOrEqual(34)
        insetOutcome = `bottom 34px inset applied; dialog padding-bottom ${padding}px`
        await capture('layout-safe-area', panel())
        await closeButton().click()
        await cdp.send('Emulation.setSafeAreaInsetsOverride' as never, { insets: { top: 0, left: 0, right: 0, bottom: 0 } } as never)
      } catch (error) {
        if (insetOutcome === 'unavailable') insetOutcome = 'not supported by this browser: ' + String(error).slice(0, 120)
        else throw error
      }
      // Non-hardware visual viewport observation: shrink the height as a software keyboard would.
      await openPanel()
      await draftBox().focus()
      const shrunk = { width: project.width, height: Math.floor(project.height * 0.5) }
      await page.setViewportSize(shrunk)
      const observed = await page.evaluate(() => ({
        inner: window.innerHeight, visual: window.visualViewport?.height ?? null,
      }))
      // A resize alone does not scroll (a physical keyboard's browser would). Record
      // where the field is, then require it and Send to be reachable by scrolling the dialog.
      const fieldBefore = (await draftBox().boundingBox())!
      const dialog = (await panel().boundingBox())!
      expect(dialog.y + dialog.height).toBeLessThanOrEqual(shrunk.height + 0.5)
      await draftBox().scrollIntoViewIfNeeded()
      const field = (await draftBox().boundingBox())!
      expect(field.y).toBeGreaterThanOrEqual(0)
      expect(field.y + field.height).toBeLessThanOrEqual(shrunk.height + 0.5)
      await draftBox().fill('Visible while shrunk')
      await sendButton().scrollIntoViewIfNeeded()
      const send = (await sendButton().boundingBox())!
      expect(send.y + send.height).toBeLessThanOrEqual(shrunk.height + 0.5)
      await draftBox().fill('')
      await expect(draftBox()).toBeFocused()
      await capture('layout-visual-viewport', panel())
      await page.setViewportSize(project)
      await closeButton().click()
      await cdp.detach().catch(() => {})
      log('layout', { rows, safeArea: insetOutcome, visualViewport: observed, shrunk, fieldBeforeScroll: fieldBefore, recordButtons: 0,
        note: 'Record is absent because speech-to-text is unset; its 44px target is not measurable here' })
    })

    await test.step('long translated labels fit at the project size and at 200%', async () => {
      const project = page.viewportSize()!
      const sizes = [project, { width: Math.floor(project.width / 2), height: Math.floor(project.height / 2) }]
      const results: object[] = []
      const applyLanguage = async (code: string) => {
        await page.goto('/settings/general?dt_workspace=' + ws, { waitUntil: 'domcontentloaded' })
        await expect(page.locator('[data-companion-rail] button')).toHaveCount(1, { timeout: 25_000 })
        const select = page.getByRole('combobox').first()
        await select.selectOption(code)
        const bar = page.locator('[data-tour="tour-actions"]')
        await expect(bar).toBeVisible()
        const toolbar = await bar.locator('button').evaluateAll(buttons => buttons.map(b => {
          const r = b.getBoundingClientRect()
          return { x: r.x, y: r.y, width: r.width, height: r.height }
        }))
        const rail = (await page.locator('[data-companion-rail] button').boundingBox())!
        for (const button of toolbar) expect(intersects(button, rail), 'unsaved toolbar versus launcher').toBe(false)
        const viewport = page.viewportSize()!
        for (const button of toolbar) expect(button.x + button.width).toBeLessThanOrEqual(viewport.width + 0.5)
        await capture(`settings-unsaved-${code}`, bar)
        await bar.locator('button').last().click()
        await expect(bar).toHaveCount(0, { timeout: 60_000 })
        // Applying reloads the settings; capture only the loaded page (its selector is back).
        await expect(select).toBeVisible({ timeout: 60_000 })
        await expect(select).toHaveValue(code)
        await capture(`settings-saved-${code}`, page.getByRole('heading', { level: 1 }))
        const label = (await page.locator('[data-companion-rail] button').getAttribute('aria-label')) ?? ''
        return { toolbar: toolbar.length, rail, label }
      }
      for (const code of ['de', 'pl', 'uk']) {
        const settings = await applyLanguage(code)
        await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
        // The launcher's translated accessible name was read from the settings rail.
        const opener = page.getByRole('button', { name: settings.label, exact: true })
        for (const size of sizes) {
          await page.setViewportSize(size)
          await expect(opener).toBeVisible({ timeout: 25_000 })
          await opener.click()
          await expect(panel()).toHaveCount(1)
          const fit = await panel().evaluate(el => {
            const box = el.getBoundingClientRect()
            const outside = [...el.querySelectorAll<HTMLElement>('*')].filter(child => {
              const r = child.getBoundingClientRect()
              return r.width > 0 && (r.right > box.right + 0.5 || r.left < box.left - 0.5)
            })
            // Name each offender so a failure says which element left the dialog.
            const offenders = outside.map(child => {
              const r = child.getBoundingClientRect()
              return `${child.tagName.toLowerCase()}.${child.className} [${Math.round(r.left)},${Math.round(r.right)}] ${(child.textContent ?? '').trim().slice(0, 40)}`
            })
            return { over: outside.length, offenders, scrollOverflow: el.scrollWidth > el.clientWidth + 1, right: box.right, width: box.width }
          })
          expect(fit.over, `${code} ${size.width}: children outside the dialog: ${fit.offenders.join(' | ')}`).toBe(0)
          expect(fit.scrollOverflow, `${code} ${size.width}: horizontal scroll inside the dialog`).toBe(false)
          expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
          for (const button of await panel().getByRole('button').all()) {
            const b = (await button.boundingBox())!
            expect(b.x).toBeGreaterThanOrEqual(0)
            expect(b.x + b.width).toBeLessThanOrEqual(size.width + 0.5)
          }
          await capture(`translated-${code}-${size.width}`, panel())
          results.push({ code, size, fit, settings })
          await panel().getByRole('button').first().click()
          await expect(panel()).toHaveCount(0)
        }
        await page.setViewportSize(project)
      }
      await applyLanguage('en')
      log('translated labels', { results })
      await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
      await ensureLauncher()
    })

    await test.step('minimise right after Send, then leave the page before the write: no turn starts', async () => {
      const raced = await context.newPage()
      observe(raced)
      const racedSockets = watchSockets(raced)
      let release!: () => void
      const gate = new Promise<void>(resolve => { release = resolve })
      await raced.routeWebSocket(url => url.origin === turnSocket.origin && url.pathname === '/ws', async route => {
        await gate
        route.connectToServer()
      })
      try {
        const turnsBefore = (await counters()).engine_turns
        await raced.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
        await openPanel(raced)
        await draftBox(raced).fill('Race probe message')
        await sendButton(raced).click()
        await expect(composerStatus(raced)).toContainText('Sending message')
        await expect(draftBox(raced)).toHaveValue('')
        await closeButton(raced).click()
        await expect(panel(raced)).toHaveCount(0)
        await sidebar('Responsibilities', raced)
        await expect(raced).toHaveURL(/\/responsibilities/)
        // While gated no socket exists on the page (the event fires when the server connection is made);
        // after release exactly one opens, and a bounded 500 ms settle then shows it carried no start frame.
        expect(racedSockets).toHaveLength(0)
        release()
        await expect.poll(() => racedSockets.length, { timeout: 30_000 }).toBe(1)
        await raced.evaluate(() => new Promise(resolve => setTimeout(resolve, 500)))
        expect(starts(racedSockets)).toHaveLength(0)
        expect((await counters()).engine_turns).toBe(turnsBefore)
        const list = await read<{ sessions: Json[] }>(api, `/api/sessions?dt_workspace=${ws}`)
        expect(JSON.stringify(list)).not.toContain('Race probe message')
        log('minimise then navigate before the write', { startFrames: starts(racedSockets).length, engineTurnsDelta: 0 })
      } finally {
        release()
        await raced.close()
      }
      // The refused write is not lost: the native conversation keeps it as an unsent row.
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      const main = page.locator('main')
      await expect(main.getByText('Race probe message').first()).toBeVisible({ timeout: 90_000 })
      await expect(main.getByText('Not sent')).toBeVisible()
      await expect(main.getByRole('button', { name: 'Retry' })).toBeVisible()
      await capture('unsent-native-row', main.getByText('Not sent'))
      await main.getByRole('button', { name: 'Discard unsent draft' }).click()
      await expect(main.getByText('Race probe message')).toHaveCount(0)
      log('unsent native row', { retained: true, discardedByUser: true })
    })

    await test.step('real Chromium IndexedDB (A7): known absent, versioned CAS write, legacy read, exact commit, stale abort', async () => {
      const key = draftKey(fixture.alice, ws)
      const otherKey = draftKey(fixture.alice, other)
      // 1. Known absent: nothing is written when a managed composer mounts on an absent record.
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toBeVisible({ timeout: 90_000 })
      await clearOps()
      await page.reload({ waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toBeVisible({ timeout: 90_000 })
      // No positive completion signal exists for "nothing happened": a short bounded settle.
      await page.evaluate(() => new Promise(resolve => setTimeout(resolve, 1000)))
      expect(await draftOps()).toEqual([])
      const first = await savedDrafts()
      expect(first.version).toBe(1)
      expect(first.stores).toEqual(['drafts'])
      expect(first.rows.filter(([k]) => k.startsWith(fixture.alice.uid + ':' + ws + ':/chat'))).toEqual([])

      // 2. Managed save on a real workspace switch: one fresh-revision CAS put, one transfer put, one delete.
      await pageComposer().fill('Draft A')
      await clearOps()
      await page.getByRole('button', { name: 'Conversation workspace' }).click()
      await page.getByRole('menuitemradio', { name: otherName }).click()
      await expect(page).toHaveURL(new RegExp('dt_workspace=' + other), { timeout: 90_000 })
      await expect(pageComposer()).toHaveValue('Draft A', { timeout: 60_000 })
      const afterSwitch = await savedDrafts()
      expect(afterSwitch.rows.map(([k]) => k)).toEqual([otherKey])
      const moved = afterSwitch.rows[0][1]
      expect(moved).toMatchObject({ text: 'Draft A', attachments: [] })
      expect(moved.revision).toMatch(UUID_V4)
      log('A7 save/transfer', { revision: 'uuid v4', sourceAbsent: true, stores: afterSwitch.stores })

      // 3. Restoring reads the record without patching it, in a later lifetime.
      await clearOps()
      await page.reload({ waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toHaveValue('Draft A', { timeout: 60_000 })
      expect(await draftOps()).toEqual([])
      expect((await savedDrafts()).rows).toEqual(afterSwitch.rows)

      // 4. Round trip back: a new revision each hop, one copy only.
      await page.getByRole('button', { name: 'Conversation workspace' }).click()
      await page.getByRole('menuitemradio', { name: wsName }).click()
      await expect(page).toHaveURL(new RegExp('dt_workspace=' + ws), { timeout: 90_000 })
      await expect(pageComposer()).toHaveValue('Draft A', { timeout: 60_000 })
      const roundTrip = await savedDrafts()
      expect(roundTrip.rows.map(([k]) => k)).toEqual([key])
      expect(roundTrip.rows[0][1].revision).toMatch(UUID_V4)
      expect(roundTrip.rows[0][1].revision).not.toBe(moved.revision)
      expect(roundTrip.rows[0][1].text).toBe('Draft A')

      // 5. A legacy unversioned record is read without patching, then cleared by the exact commit at admission.
      await rawDraftWrite(key, { text: 'Legacy draft', attachments: [] })
      await page.reload({ waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toHaveValue('Legacy draft', { timeout: 60_000 })
      await clearOps()
      const legacy = await savedDrafts()
      expect(legacy.rows).toEqual([[key, { text: 'Legacy draft', attachments: [] }]])
      expect(legacy.version).toBe(1)
      expect(legacy.stores).toEqual(['drafts'])
      const turnsBeforeCommit = (await counters()).engine_turns
      await expect(pageSend()).toBeEnabled()
      await pageSend().click()
      await expect.poll(async () => (await counters()).engine_turns, { timeout: 60_000 }).toBe(turnsBeforeCommit + 1)
      await expect.poll(async () => (await savedDrafts()).rows.length).toBe(0)
      expect(await draftOps()).toEqual([['delete', 'drafts', key]])
      log('A7 legacy commit', { deletes: 1, rowsAfter: 0 })

      // 6. Stale abort: another document rewrites the same words (new revision) after this lifetime restored it.
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      const original = { text: 'Same words', attachments: [], revision: '11111111-1111-4111-8111-111111111111' }
      await rawDraftWrite(key, original)
      await page.reload({ waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toHaveValue('Same words', { timeout: 60_000 })
      const rewrite = { ...original, revision: '22222222-2222-4222-8222-222222222222' }
      await rawDraftWrite(key, rewrite)
      await clearOps()
      const turnsBeforeAbort = (await counters()).engine_turns
      const authBeforeAbort = authReads()
      await pageSend().click()
      await expect.poll(async () => (await counters()).engine_turns, { timeout: 60_000 }).toBe(turnsBeforeAbort + 1)
      await settledAfterWrite(authBeforeAbort)
      expect(await draftOps()).toEqual([])
      expect((await savedDrafts()).rows).toEqual([[key, rewrite]])
      log('A7 stale revision abort', { deletes: 0, survivingRevision: 'newer rewrite' })

      // 7. Delete then recreate with the same text: also stale.
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      await rawDraftWrite(key, original)
      await page.reload({ waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toHaveValue('Same words', { timeout: 60_000 })
      await rawDraftWrite(key, null)
      await rawDraftWrite(key, rewrite)
      await clearOps()
      const turnsBeforeRecreate = (await counters()).engine_turns
      const authBeforeRecreate = authReads()
      await pageSend().click()
      await expect.poll(async () => (await counters()).engine_turns, { timeout: 60_000 }).toBe(turnsBeforeRecreate + 1)
      await settledAfterWrite(authBeforeRecreate)
      expect(await draftOps()).toEqual([])
      expect((await savedDrafts()).rows).toEqual([[key, rewrite]])
      log('A7 delete and recreate abort', { deletes: 0 })
      await rawDraftWrite(key, null)
    })

    await test.step('account switch and back: another account neither sees nor changes a saved draft', async () => {
      const queryProjection = async (workspace: string) => {
        const request = () => api.get('/api/settings/llm-options?companion_workspace=' + encodeURIComponent(workspace),
          { maxRedirects: 0 })
        let response = await request()
        const statuses = [response.status()]
        // This direct, read-only oracle shares the native account-policy lock
        // with the newly hydrated shell. Bound the same busy reply as the UI.
        for (const delay of [300, 1000]) {
          if (response.status() !== 503) break
          expect(await response.json()).toEqual({ detail: 'Account policy unavailable.' })
          await new Promise(resolve => setTimeout(resolve, delay))
          response = await request()
          statuses.push(response.status())
        }
        log('direct projection oracle', { scoped: workspace !== '', statuses })
        return response
      }
      const aliceKey = draftKey(fixture.alice, ws)
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      await expect(pageComposer()).toBeVisible({ timeout: 90_000 })
      await pageComposer().fill('Alice draft')
      await page.getByRole('button', { name: 'Conversation workspace' }).click()
      await page.getByRole('menuitemradio', { name: otherName }).click()
      await expect(page).toHaveURL(new RegExp('dt_workspace=' + other), { timeout: 90_000 })
      await expect(pageComposer()).toHaveValue('Alice draft', { timeout: 60_000 })
      const before = (await savedDrafts()).rows
      expect(before.map(([k]) => k)).toEqual([draftKey(fixture.alice, other)])
      await signOut()
      phase = 'bob'
      // Bob: no assignment, so no launcher on his own workspace, and nothing of Alice's content.
      await login(fixture.bob, '/chat')
      await page.goto('/chat', { waitUntil: 'domcontentloaded' })
      const bobResponse = await queryProjection('')
      expect(bobResponse.status()).toBe(200)
      const bobProjection = await bobResponse.json()
      expect(bobProjection.companion.chatAllowed).toBe(false)
      expect(bobProjection.options).toEqual([])
      // Native lock screen for an account without a model assignment: no composer, no launcher.
      await expect(page.getByText("Your account doesn't have an LLM model assigned yet.")).toBeVisible({ timeout: 90_000 })
      await expect(pageComposer()).toHaveCount(0)
      await expect(launcher()).toHaveCount(0)
      // Which browser-storage keys still name Alice's session after the account switch? Every one
      // must be namespaced by her principal: the failed-submission markers and, since the
      // 2026-11-15 fix, the chat page's capability-config entry. Nothing unscoped may remain.
      const aliceOwner = 'deeptutor.failedSubmissions.owner.' + encodeURIComponent('user:' + fixture.alice.uid) + '.'
      const aliceConfig = 'dt:chat:capability-config:' + encodeURIComponent('user:' + fixture.alice.uid) + ':'
      const storage = await page.evaluate(() => [localStorage, sessionStorage].flatMap(store =>
        Object.keys(store).map(name => [name, store.getItem(name) ?? ''] as [string, string])))
      const naming = storage.filter(([name]) => name.includes(sessionId))
      const crossing = naming.filter(([name]) => !name.startsWith(aliceOwner) && !name.startsWith(aliceConfig))
      expect(crossing.map(([name]) => name.replace(sessionId, '<alice session>'))).toEqual([])
      for (const [, value] of storage) expect(value).not.toContain(text)
      expect((await savedDrafts()).rows.map(([k]) => k).join('|')).not.toContain(sessionId)
      log('storage naming alice session after account switch', {
        principalNamespaced: naming.length - crossing.length, unscopedKeys: crossing.map(([name]) => name.replace(sessionId, '<alice session>')),
      })
      // Bob's own pages asked for none of Alice's session before the audit navigated him there.
      expect(bobTrace.filter(t => t.path.includes(sessionId))).toEqual([])
      await capture('bob-locked', page.getByText("Your account doesn't have an LLM model assigned yet."))
      expect((await savedDrafts()).rows).toEqual(before)
      for (const route of [`/api/sessions/${sessionId}?dt_workspace=${ws}`, `/api/sessions?dt_workspace=${ws}`]) {
        const denial = await api.get(route, { maxRedirects: 0 })
        expect([403, 404], route).toContain(denial.status())
        const denialText = await denial.text()
        expect(denialText).not.toContain(text)
        // The oracle for the page-side details below: the real routes' own answers to Bob.
        expect(JSON.parse(denialText).detail, route).toBe(BOB_REASON)
      }
      const capabilityDenial = await api.get(SESSION_CAPABILITIES_PATH + '?dt_workspace=' + encodeURIComponent(ws), { maxRedirects: 0 })
      expect(capabilityDenial.status()).toBe(404)
      expect(await capabilityDenial.json()).toEqual({ detail: BOB_REASON })
      const deniedProjection = await queryProjection(ws)
      expect([403, 404]).toContain(deniedProjection.status())
      expect(await deniedProjection.text()).not.toContain(text)
      // The oracle for Bob's availability denial: what the real route answers him for Alice's workspace.
      const availabilityProbe = await api.get(`/api/responsibilities/v1/availability?dt_workspace=${ws}`, { maxRedirects: 0 })
      expect(availabilityProbe.status()).toBe(403)
      const availabilityBody = await availabilityProbe.json().catch(() => ({}))
      bobAvailabilityDetail = String(availabilityBody?.detail ?? availabilityBody?.error?.code ?? '').slice(0, 80)
      expect(bobAvailabilityDetail).toBe('access_denied')
      // The audit itself now navigates Bob to Alice's conversation URL; that page requests that session.
      bobNavigated = true
      const statusResponse = page.waitForResponse(response => {
        const url = new URL(response.url())
        return url.origin === owned.origin && url.pathname === UPDATE_STATUS_PATH && response.request().method() === 'GET'
      })
      await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
      const installationStatus = await statusResponse
      expect(installationStatus.status()).toBe(200)
      expect(new URL(installationStatus.url()).searchParams.get('dt_workspace')).toBe('')
      await expect(page.getByText("Your account doesn't have an LLM model assigned yet.")).toBeVisible({ timeout: 90_000 })
      await expect(launcher()).toHaveCount(0)
      expect(await page.locator('body').innerText()).not.toContain(text + edit)
      await capture('denied-private-route', page.getByText("Your account doesn't have an LLM model assigned yet."))
      await signOut()
      phase = 'alice'
      await login(fixture.alice, chatUrl(sessionId))
      await ensureLauncher()
      await expect(panel()).toHaveCount(0)
      await openPanel()
      await expect(panel().getByText(fixture.companion.reply, { exact: true })).toBeVisible()
      await expect(draftBox()).toHaveValue('')
      await closeButton().click()
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      await page.getByRole('button', { name: 'Conversation workspace' }).click()
      await page.getByRole('menuitemradio', { name: otherName }).click()
      await expect(pageComposer()).toHaveValue('Alice draft', { timeout: 60_000 })
      await rawDraftWrite(draftKey(fixture.alice, other), null)
      log('account switch', { bobLauncher: 0, aliceDraftUntouched: true, aliceBack: 'panel closed, native reply present' })
    })

    await test.step('final isolation facts', async () => {
      const finalState = await counters()
      expect(finalState.outbound_attempts).toBe(0)
      expect(finalState.outbound).toEqual([])
      expect(external).toEqual([])
      expect(voice).toEqual([])
      expect(await page.evaluate(() => (window as unknown as { __mic: number }).__mic)).toBe(0)
      expect(canonical.commands).toBe(0)
      expect(pageErrors).toEqual([])
      expect([...new Set(mutations)].filter(m => !EXPECTED_MUTATIONS.has(m))).toEqual([])
      // Every non-2xx answer is itemised by phase, method, path, status and detail. Allowed: (a) GETs of
      // the pinned unrouted paths no mounted router serves (each probed to answer exactly the unrouted
      // body); (b) the projection 503, retried by the page and gated by its longest streak (below 3); (c) a capped legacy 400;
      // (d) Bob's denials when the audit navigates him to Alice's conversation: GET /api/sessions 404,
      // GET /api/sessions/<alice's id> 404 (both with the verbatim native reason) and the availability
      // 403 (detail equal to what the real route answers him), each bounded. The session capabilities
      // denial also requires the exact foreign query, audited route initiator and native denial body.
      // (e) credential-free 401s from the two mounted GETs during a confirmed
      // deliberate logout before the next successful login. Everything else fails.
      await page.evaluate(() => new Promise(resolve => setTimeout(resolve, 300))) // plumbing: let in-flight response bodies be read
      const shellBusy = failures.filter(isResources400).length
      const bobList = (f: Failure) => EXPECTED_DENIALS.has(`${f.phase}: ${f.method} ${f.path} ${f.status}`)
      const bobDetail = (f: Failure) => f.phase === 'bob' && f.method === 'GET' && f.status === 404 && f.path === `/api/sessions/${sessionId}`
      const bobAvailability = (f: Failure) => f.phase === 'bob' && f.method === 'GET' && f.status === 403
        && f.path === '/api/responsibilities/v1/availability'
      const capabilityInitiations = bobTrace.filter(t => t.scopedCapabilityRead && t.afterAuditNavigation &&
        t.document === `/chat/${sessionId}` && t.initiator === 'script')
      const bobCapabilities = (f: Failure) => f.auditedCapability === true && f.status === 404 &&
        f.detail === BOB_REASON && capabilityInitiations.length > 0
      const explained = (f: Failure) => (isLegacyUnrouted(f) && EXPECTED_LEGACY.has(f.path)) || isProjection503(f)
        || isResources400(f) || bobList(f) || bobDetail(f) || bobAvailability(f) || bobCapabilities(f)
        || f.auditedLogoutDenial === true
      // Prove, per distinct path, that the legacy candidates are really unrouted: the exact FastAPI body.
      const legacyPaths = [...new Set(failures.filter(isLegacyUnrouted).map(f => f.path))].sort()
      const unrouted: Record<string, string> = {}
      for (const legacy of legacyPaths) {
        const probe = await api.get(legacy + '?dt_workspace=' + ws, { maxRedirects: 0 })
        unrouted[legacy] = probe.status() + ' ' + (await probe.text())
        expect(unrouted[legacy], legacy).toBe('404 {"detail":"Not Found"}')
      }
      const bobDenials = failures.filter(f => bobList(f) || bobDetail(f) || bobAvailability(f) || bobCapabilities(f))
      expect(failures.filter(bobCapabilities).length, 'denials traced to the audited capabilities read')
        .toBeLessThanOrEqual(capabilityInitiations.length)
      // A body the browser could no longer read (the page navigated away) has an empty detail; a readable
      // detail must equal the oracle. Unreadable ones are counted and reported.
      const unreadable = bobDenials.filter(f => f.detail === '').length
      for (const f of bobDenials.filter(f => f.status === 404 && f.detail !== '')) expect(f.detail, key(f)).toBe(BOB_REASON)
      for (const f of bobDenials.filter(f => f.status === 403 && f.detail !== '')) expect(f.detail, key(f)).toBe(bobAvailabilityDetail)
      expect(bobDenials.length, 'runaway guard').toBeLessThanOrEqual(RUNAWAY_GUARD)
      // Cause of Bob's requests, from the CDP initiator trace: only the audit's own navigation.
      // Observable before the navigation: Bob's pages made requests (so the trace works) and none named
      // Alice's session. After it, a request naming her session, when one fires, must come from her route's
      // document; a detail denial in `failures` therefore requires such a traced request. Whether that
      // request fires at all is timing: it did not fire in any traced run, so its allowance is verified by
      // reading the code, not by observation (reported below as `sessionDetailRequestsTraced`).
      expect(bobTrace.some(t => !t.afterAuditNavigation), 'Bob pages made traced requests before navigation').toBe(true)
      const bobRequests = bobTrace.filter(t => t.path.includes(sessionId))
      for (const t of bobRequests) {
        expect(t.afterAuditNavigation, 'session request before the audit navigation').toBe(true)
        expect(t.document).toBe(`/chat/${sessionId}`)
      }
      if (failures.some(bobDetail)) expect(bobRequests.length, 'detail denial has a traced request').toBeGreaterThan(0)
      log('bob request trace', { sessionDetailRequestsTraced: bobRequests.length, requests: bobTrace, availabilityDetail: bobAvailabilityDetail, bobDenials: bobDenials.map(key), unreadableDetails: unreadable })
      const unexplained = failures.filter(f => !explained(f)).map(key)
      const itemised: Record<string, number> = {}
      for (const f of failures) itemised[key(f)] = (itemised[key(f)] ?? 0) + 1
      const logoutDenials = failures.filter(f => f.auditedLogoutDenial)
      log('non-2xx responses itemised', { itemised, legacyUnroutedProbe: unrouted, logoutDenials: logoutDenials.map(key) })
      expect([...new Set(logoutDenials.map(f => f.path))].sort()).toEqual([...LOGOUT_DENIAL_PATHS].sort())
      expect(unexplained).toEqual([])
      expect(shellBusy).toBeLessThanOrEqual(MAX_RESOURCES_400)
      expect(projection503(), 'runaway guard').toBeLessThanOrEqual(RUNAWAY_GUARD)
      // Three consecutive 503 answers would mean one access cycle exhausted the page's own two retries.
      expect(longest503Streak(), 'consecutive projection 503 answers').toBeLessThan(3)
      const counts = {
        project, engineTurns: finalState.engine_turns - baseline.turns, outbound: finalState.outbound_attempts,
        external: external.length, voice: voice.length, commands: canonical.commands, consoleErrors,
        transientProjection503: projection503(), longestProjection503Streak: longest503Streak(), projectionAnswers: projectionAnswers.length, resources400: shellBusy, reloadRecoveries: 0,
        legacyUnrouted404: failures.filter(isLegacyUnrouted).length, bobDenials: bobDenials.length, bobDenialDetailUnreadable: unreadable, otherNon2xx: failures.filter(f => !isLegacyUnrouted(f)).map(key),
      }
      // The runner prints this line per project from the JSON report.
      console.log('COMPANION_COUNTS ' + JSON.stringify(counts))
      log('qualification', {
        project, browser: browser.version(), viewport: page.viewportSize(), engineTurns: finalState.engine_turns - baseline.turns,
        outbound: finalState.outbound_attempts, external, voice, canonical, mutations: [...new Set(mutations)].sort(),
        consoleErrors, consoleKinds: Object.entries(consoleKinds).sort((x, y) => y[1] - x[1]).slice(0, 8),
        transientProjection503: projection503(), longestProjection503Streak: longest503Streak(), transientWorkspaceResources400: shellBusy, reloadRecoveries: 0,
      })
    })

    await test.step('one deliberate draft acceptance opens its native receipt and returns to the source chat', async () => {
      const prior = canonical.commands
      phase = 'alice'
      await signOut()
      await login(fixture.alice, chatUrl(sessionId))
      await openPanel()
      await panel().getByRole('button', { name: 'Draft a responsibility', exact: true }).click()
      const scope = page.getByRole('dialog', { name: 'Review and accept', exact: true })
      await expect(scope.getByText('Tracking only', { exact: true })).toBeVisible()
      const title = 'Coworker handoff · ' + project
      await scope.getByLabel('Title', { exact: true }).fill(title)
      await scope.getByLabel('Outcome', { exact: true }).fill('Write a concise reading summary')
      await scope.getByLabel('Criterion 1', { exact: true }).fill('Cite two examples from the chapter')
      expect(canonical.commands).toBe(prior)
      const acceptance = page.waitForResponse(response => new URL(response.url()).pathname === '/api/responsibilities/v1/commands' && response.request().method() === 'POST')
      await scope.getByRole('button', { name: 'Accept and track', exact: true }).click()
      const response = await acceptance
      const command = response.request().postDataJSON()
      expect(command.command).toMatchObject({ operation: 'admit', accept_tracking: true, scope: { title, execution_policy: 'tracking_only' } })
      const heading = page.getByRole('heading', { name: title, exact: true })
      if (!response.ok()) {
        expect(response.status()).toBe(503)
        expect((await response.json()).error).toMatchObject({ command_id: command.command_id, outcome: 'unknown' })
        const resolve = scope.getByRole('button', { name: 'Check saved result', exact: true })
        await expect(heading.or(resolve).first()).toBeVisible({ timeout: 35_000 })
        if (!(await heading.isVisible()) && await resolve.isEnabled()) {
          await resolve.click({ timeout: 5_000 }).catch((error: Error) => {
            if (error.name !== 'TimeoutError' || !new URL(page.url()).searchParams.has('responsibility')) throw error
          })
        }
      }
      await expect(heading).toBeVisible({ timeout: 35_000 })
      const opened = new URL(page.url())
      expect(opened.searchParams.get('view')).toBe('overview')
      expect(opened.searchParams.get('dt_workspace')).toBe(ws)
      const headers = await response.request().allHeaders()
      const receipt = await api.get(`/api/responsibilities/v1/commands/${command.command_id}?dt_workspace=${ws}`, {
        headers: { 'X-Responsibility-Context': headers['x-responsibility-context'] },
      })
      expect(receipt.status()).toBe(200)
      expect(await receipt.json()).toMatchObject({ command_id: command.command_id, outcome: 'applied', record: {
        responsibility_id: opened.searchParams.get('responsibility'), title, state: 'waiting', blocker: 'execution_unavailable',
      } })
      expect(canonical.commands).toBe(prior + 1)
      await page.getByRole('link', { name: 'Activity', exact: true }).click()
      const openReceipt = page.getByRole('button', { name: 'Open original receipt', exact: true })
      await expect(openReceipt).toBeEnabled()
      await openReceipt.click()
      await expect(page.getByText('Original receipt confirmed', { exact: true })).toBeVisible()
      await expect(page.getByText(command.command_id, { exact: true })).toBeVisible()
      expect(canonical.commands).toBe(prior + 1)
      const source = page.getByRole('link', { name: 'Return to conversation', exact: true })
      await expect(source).toHaveAttribute('href', chatUrl(sessionId))
      await capture('draft-tracking-confirmed', heading)
      await source.click()
      await expect(page).toHaveURL(new URL(chatUrl(sessionId), owned.origin).href)
      await expect(launcher()).toBeVisible()
      expect(external).toEqual([])
      expect(voice).toEqual([])
      log('native draft accepted once', { parent: opened.searchParams.get('responsibility'), command: command.command_id, source: sessionId })
    })
  } catch (error) {
    await capture('failure', null).catch(() => {})
    log('failure', { location: page.url().split('?')[0], external, mutations, voice, pageErrors })
    throw error
  }
})
