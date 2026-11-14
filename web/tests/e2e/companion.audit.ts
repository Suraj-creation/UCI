import {
  expect as baseExpect, test,
  type APIRequestContext, type Locator, type Page, type TestInfo,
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
type Json = Record<string, any> // eslint-disable-line @typescript-eslint/no-explicit-any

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
// Legacy shell reads the five mounted real routers do not serve (fixture returns 404).
const MOUNTED = /^\/api\/(auth|settings|sessions|voice|responsibilities|task-board|evaluation-)/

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
  const capture = (name: string, target: Page = page, masks: Locator[] = []) =>
    target.screenshot({
      path: info.outputPath(name + '.png'), scale: 'css', animations: 'disabled', mask: masks,
      // The Next development overlay is not product UI. It is hidden for every picture.
      style: 'nextjs-portal { display: none !important }',
    })

  // ---- Isolation observers: foreign network, mutations, voice, canonical feed, console.
  const external: string[] = []
  const mutations: string[] = []
  const failures: string[] = []
  const voice: string[] = []
  const canonical: { events: number; commands: number; availability: number } = { events: 0, commands: 0, availability: 0 }
  const ledger: { method: string; path: string; query: Record<string, string> }[] = []
  const pageErrors: string[] = []
  let consoleErrors = 0
  const observe = (target: Page) => {
    target.on('request', req => {
      const url = new URL(req.url())
      if (['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin) external.push(url.origin)
      if (!url.pathname.startsWith('/api/')) return
      ledger.push({ method: req.method(), path: url.pathname, query: Object.fromEntries(url.searchParams) })
      if (req.method() !== 'GET') mutations.push(req.method() + ' ' + url.pathname)
      if (url.pathname.startsWith('/api/voice')) voice.push(req.method() + ' ' + url.pathname)
      if (url.pathname === '/api/responsibilities/v1/events') canonical.events++
      if (url.pathname === '/api/responsibilities/v1/commands') canonical.commands++
      if (url.pathname === '/api/responsibilities/v1/availability') canonical.availability++
    })
    target.on('response', response => {
      const url = new URL(response.url())
      if (url.pathname.startsWith('/api/') && response.status() >= 400)
        failures.push(`${response.request().method()} ${url.pathname} ${response.status()}`)
    })
    target.on('pageerror', error => pageErrors.push(error.message.slice(0, 200)))
    target.on('console', message => { if (message.type() === 'error') consoleErrors++ })
  }
  observe(page)
  const hmr = new URL('/_next/webpack-hmr', owned)
  hmr.protocol = 'ws:'
  const turnSocket = new URL('/ws', owned)
  turnSocket.protocol = 'ws:'
  const isHmr = (url: URL) => url.origin === hmr.origin && url.pathname === hmr.pathname
  const probes = new Set<string>()
  const denied = (url: string) => { if (!probes.has(url)) external.push(url) }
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
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page).toHaveURL(/\/login/)
  }
  const sidebar = async (name: string, target: Page = page) => {
    const menu = target.getByRole('button', { name: 'Open navigation' })
    if (await menu.isVisible()) await menu.click()
    await target.getByRole('link', { name, exact: true }).first().click()
  }
  const openPanel = async (target: Page = page) => {
    await expect(launcher(target)).toBeVisible({ timeout: 90_000 })
    await launcher(target).click()
    await expect(draftBox(target)).toBeVisible()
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
  const chatUrl = (id = '') => `/chat${id ? '/' + encodeURIComponent(id) : ''}?dt_workspace=${encodeURIComponent(ws)}`
  const draftKey = (account: Account, workspace: string, route = '/chat') => `${account.uid}:${workspace}:${route}`
  const baseline = { turns: 0 }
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
      await page.goto(chatUrl(), { waitUntil: 'domcontentloaded' })
      await expect(page).toHaveURL(/\/login/)
      await expect(launcher()).toHaveCount(0)
      await capture('login-denied', page, [page.getByLabel('Email or username'), page.getByLabel('Password', { exact: true })])
    })

    await test.step('native login with a temporary account; settings shows one launcher and an explicit handoff', async () => {
      await login(fixture.alice, '/settings/general?dt_workspace=' + ws)
      await expect(launcher()).toHaveCount(1, { timeout: 90_000 })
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
      await capture('settings-handoff')
      await closeButton().click()
      await expect(panel()).toHaveCount(0)
      await expect(launcher()).toBeFocused()
      log('settings handoff', { launchers: 1, socketsOpened: sockets.length })
    })

    await test.step('utility route offers the same single launcher and handoff', async () => {
      await page.goto('/profile?dt_workspace=' + ws, { waitUntil: 'domcontentloaded' })
      await expect(launcher()).toHaveCount(1, { timeout: 90_000 })
      await launcher().click()
      await expect(panel().getByRole('button', { name: 'Open conversation', exact: true })).toBeVisible()
      await expect(panel().getByRole('textbox')).toHaveCount(0)
      await capture('utility-handoff')
      await closeButton().click()
      expect(sockets).toHaveLength(0)
    })

    await test.step('handoff opens the workspace dialog ready, once, with the actual query scope', async () => {
      await page.goto('/settings/general?dt_workspace=' + ws, { waitUntil: 'domcontentloaded' })
      await expect(launcher()).toBeVisible({ timeout: 90_000 })
      await launcher().click()
      await panel().getByRole('button', { name: 'Open conversation', exact: true }).click()
      await expect(draftBox()).toBeVisible({ timeout: 90_000 })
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
      if ((await select.inputValue()) === '') await select.selectOption(JSON.stringify([pair.profile_id, pair.model_id]))
      await expect(select).toHaveValue(JSON.stringify([pair.profile_id, pair.model_id]))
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
      await page.keyboard.press('Escape')
      await expect(panel()).toHaveCount(0)
      await expect(launcher()).toBeFocused()
      await launcher().click()
      await expect(draftBox()).toBeFocused()
    })

    await test.step('type, edit and send: exactly one real WebSocket start, provider-free leaf', async () => {
      await draftBox().fill(text)
      await draftBox().press('End')
      await draftBox().pressSequentially(edit)
      await expect(draftBox()).toHaveValue(text + edit)
      await expect(panel().getByRole('status')).toContainText('Draft ready')
      expect(starts(sockets)).toHaveLength(0)
      const before = await counters()
      await capture('draft')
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
      await expect(panel().getByRole('status')).toContainText('Ready')
      await expect(panel().getByText('Recording is unavailable for this account')).toBeVisible()
      await expect(panel().getByText('Speech playback is unavailable for this account')).toBeVisible()
      await capture('reply-promoted')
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
      await expect(main.getByText(text + edit, { exact: true })).toBeVisible()
      await expect(main.getByText(fixture.companion.reply, { exact: true })).toBeVisible()
      expect(voice).toEqual([])
      expect(await page.evaluate(() => (window as unknown as { __mic: number }).__mic)).toBe(0)
      await capture('ordinary-chat')
      log('native rows', { user: 1, assistant: 1, sessionStatus: detail.status })
    })

    await test.step('the responsibility link opens only the route-owned surface; no canonical command', async () => {
      await openPanel()
      const eventsBefore = canonical.events
      await panel().getByRole('link', { name: 'View tracked responsibilities' }).click()
      await expect(page).toHaveURL(new RegExp(`/responsibilities\\?dt_workspace=${ws}`))
      expect(canonical.commands).toBe(0)
      log('tracking link followed', { eventsOnPanel: eventsBefore, commands: canonical.commands })
      await page.goBack()
      await expect(page).toHaveURL(new RegExp(`/chat/${sessionId}`))
      await expect(launcher()).toBeVisible({ timeout: 90_000 })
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
      await page.getByRole('button', { name: 'Conversation workspace' }).click()
      await page.getByRole('menuitemradio', { name: otherName }).click()
      await expect(page).toHaveURL(new RegExp('dt_workspace=' + other), { timeout: 90_000 })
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
      await expect(launcher()).toBeVisible({ timeout: 90_000 })
      const rows: object[] = []
      for (const [label, size] of [['project', project], ['zoom200', zoom200]] as const) {
        await page.setViewportSize(size)
        const launcherBox = (await launcher().boundingBox())!
        expect(launcherBox.width).toBeGreaterThanOrEqual(43.99)
        expect(launcherBox.height).toBeGreaterThanOrEqual(43.99)
        await openPanel()
        const targets: Record<string, Locator> = {
          close: closeButton(), model: model(), draft: draftBox(), send: sendButton(),
          tracking: panel().getByRole('link', { name: 'View tracked responsibilities' }),
        }
        const boxes: Record<string, Box> = {}
        for (const [name, locator] of Object.entries(targets)) boxes[name] = (await locator.boundingBox())!
        const dialog = (await panel().boundingBox())!
        for (const name of ['close', 'send']) {
          expect(boxes[name].width, `${label} ${name} width`).toBeGreaterThanOrEqual(43.99)
          expect(boxes[name].height, `${label} ${name} height`).toBeGreaterThanOrEqual(43.99)
        }
        const names = Object.keys(boxes)
        for (const [i, a] of names.entries()) for (const b of names.slice(i + 1))
          expect(intersects(boxes[a], boxes[b]), `${label}: ${a} overlaps ${b}`).toBe(false)
        expect(dialog.x).toBeGreaterThanOrEqual(0)
        expect(dialog.x + dialog.width).toBeLessThanOrEqual(size.width + 0.5)
        expect(dialog.y + dialog.height).toBeLessThanOrEqual(size.height + 0.5)
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
        for (const [name, locator] of Object.entries(targets))
          expect(await locator.evaluate(el => {
            const r = el.getBoundingClientRect()
            const top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)
            return !!top && (top === el || el.contains(top))
          }), `${label}: ${name} is hit-testable`).toBe(true)
        await capture('layout-' + label)
        rows.push({ label, size, dialog, close: boxes.close, send: boxes.send, launcher: launcherBox })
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
        await capture('layout-safe-area')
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
      const field = (await draftBox().boundingBox())!
      const dialog = (await panel().boundingBox())!
      expect(dialog.y + dialog.height).toBeLessThanOrEqual(shrunk.height + 0.5)
      expect(field.y + field.height).toBeLessThanOrEqual(shrunk.height + 0.5)
      await expect(draftBox()).toBeFocused()
      await capture('layout-visual-viewport')
      await page.setViewportSize(project)
      await closeButton().click()
      await cdp.detach().catch(() => {})
      log('layout', { rows, safeArea: insetOutcome, visualViewport: observed, shrunk, recordButtons: 0,
        note: 'Record is absent because speech-to-text is unset; its 44px target is not measurable here' })
    })

    await test.step('long translated labels fit at the project size and at 200%', async () => {
      const project = page.viewportSize()!
      const sizes = [project, { width: Math.floor(project.width / 2), height: Math.floor(project.height / 2) }]
      const results: object[] = []
      const applyLanguage = async (code: string) => {
        await page.goto('/settings/general?dt_workspace=' + ws, { waitUntil: 'domcontentloaded' })
        await expect(page.locator('[data-companion-rail] button')).toHaveCount(1, { timeout: 90_000 })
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
        await capture(`settings-unsaved-${code}`)
        await bar.locator('button').last().click()
        await expect(bar).toHaveCount(0, { timeout: 60_000 })
        await capture(`settings-saved-${code}`)
        return { toolbar: toolbar.length, rail }
      }
      for (const code of ['de', 'pl', 'uk']) {
        const settings = await applyLanguage(code)
        await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
        const opener = page.locator('[data-companion-rail] button, button[aria-expanded="false"][aria-label]').last()
        for (const size of sizes) {
          await page.setViewportSize(size)
          const label = await page.evaluate(() => document.querySelector('html')?.lang ?? '')
          const open = page.locator('button[aria-expanded="false"]').filter({ has: page.locator('[class*="rounded-full"]') }).last()
          await expect(open.or(opener).first()).toBeVisible({ timeout: 90_000 })
          await open.or(opener).first().click()
          await expect(panel()).toHaveCount(1)
          const fit = await panel().evaluate(el => {
            const box = el.getBoundingClientRect()
            const over = [...el.querySelectorAll<HTMLElement>('*')].filter(child => {
              const r = child.getBoundingClientRect()
              return r.width > 0 && (r.right > box.right + 0.5 || r.left < box.left - 0.5)
            }).length
            return { over, scrollOverflow: el.scrollWidth > el.clientWidth + 1, right: box.right, width: box.width }
          })
          expect(fit.over, `${code} ${size.width}: children outside the dialog`).toBe(0)
          expect(fit.scrollOverflow, `${code} ${size.width}: horizontal scroll inside the dialog`).toBe(false)
          expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
          for (const button of await panel().getByRole('button').all()) {
            const b = (await button.boundingBox())!
            expect(b.x).toBeGreaterThanOrEqual(0)
            expect(b.x + b.width).toBeLessThanOrEqual(size.width + 0.5)
          }
          await capture(`translated-${code}-${size.width}`)
          results.push({ code, size, lang: label, fit, settings })
          await panel().getByRole('button').first().click()
          await expect(panel()).toHaveCount(0)
        }
        await page.setViewportSize(project)
      }
      await applyLanguage('en')
      log('translated labels', { results })
      await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
      await expect(launcher()).toBeVisible({ timeout: 90_000 })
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
        await expect(panel(raced).getByRole('status')).toContainText('Sending message')
        await expect(draftBox(raced)).toHaveValue('')
        await closeButton(raced).click()
        await expect(panel(raced)).toHaveCount(0)
        await sidebar('Responsibilities', raced)
        await expect(raced).toHaveURL(/\/responsibilities/)
        release()
        await raced.waitForTimeout(2500)
        expect(starts(racedSockets)).toHaveLength(0)
        expect((await counters()).engine_turns).toBe(turnsBefore)
        const list = await read<{ sessions: Json[] }>(api, `/api/sessions?dt_workspace=${ws}`)
        expect(JSON.stringify(list)).not.toContain('Race probe message')
        log('minimise then navigate before the write', { startFrames: starts(racedSockets).length, engineTurnsDelta: 0 })
      } finally {
        release()
        await raced.close()
      }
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
      await page.waitForTimeout(1500)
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
      await pageSend().click()
      await expect.poll(async () => (await counters()).engine_turns, { timeout: 60_000 }).toBe(turnsBeforeAbort + 1)
      await page.waitForTimeout(1500)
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
      await pageSend().click()
      await expect.poll(async () => (await counters()).engine_turns, { timeout: 60_000 }).toBe(turnsBeforeRecreate + 1)
      await page.waitForTimeout(1500)
      expect(await draftOps()).toEqual([])
      expect((await savedDrafts()).rows).toEqual([[key, rewrite]])
      log('A7 delete and recreate abort', { deletes: 0 })
      await rawDraftWrite(key, null)
    })

    await test.step('account switch and back: another account neither sees nor changes a saved draft', async () => {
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
      // Bob: no assignment, so no launcher on his own workspace, and nothing of Alice's content.
      await login(fixture.bob, '/chat')
      const bobOptions = page.waitForResponse(r => new URL(r.url()).pathname === '/api/settings/llm-options'
        && new URL(r.url()).searchParams.has('companion_workspace'))
      await page.goto('/chat', { waitUntil: 'domcontentloaded' })
      const bobProjection = await (await bobOptions).json()
      expect(bobProjection.companion.chatAllowed).toBe(false)
      expect(bobProjection.options).toEqual([])
      await expect(pageComposer()).toBeVisible({ timeout: 90_000 })
      await expect(launcher()).toHaveCount(0)
      await expect(pageComposer()).toHaveValue('')
      expect((await savedDrafts()).rows).toEqual(before)
      for (const route of [`/api/sessions/${sessionId}?dt_workspace=${ws}`, `/api/sessions?dt_workspace=${ws}`,
        `/api/settings/llm-options?companion_workspace=${ws}`]) {
        const denial = await api.get(route, { maxRedirects: 0 })
        expect([403, 404], route).toContain(denial.status())
        expect(await denial.text()).not.toContain(text)
      }
      await page.goto(chatUrl(sessionId), { waitUntil: 'domcontentloaded' })
      await page.waitForTimeout(3000)
      await expect(launcher()).toHaveCount(0)
      expect(await page.locator('body').innerText()).not.toContain(text + edit)
      await capture('denied-private-route')
      await signOut()
      await login(fixture.alice, chatUrl(sessionId))
      await expect(launcher()).toBeVisible({ timeout: 90_000 })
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
      const unexpected = failures.filter(f => {
        const [method, route, status] = f.split(' ')
        return !(method === 'GET' && !MOUNTED.test(route) && status === '404')
          && !(status === '404' || status === '403' || status === '401')
      })
      expect(unexpected).toEqual([])
      log('qualification', {
        project, browser: browser.version(), viewport: page.viewportSize(), engineTurns: finalState.engine_turns - baseline.turns,
        outbound: finalState.outbound_attempts, external, voice, canonical, mutations: [...new Set(mutations)].sort(),
        consoleErrors, failedReadsByStatus: failures.reduce<Record<string, number>>((acc, f) => {
          const status = f.split(' ')[2]
          acc[status] = (acc[status] ?? 0) + 1
          return acc
        }, {}),
      })
    })
  } catch (error) {
    await capture('failure').catch(() => {})
    log('failure', { location: page.url().split('?')[0], external, mutations, voice, pageErrors })
    throw error
  }
})
