import {
  devices, expect as baseExpect, test,
  type APIRequestContext, type BrowserContext, type Locator, type Page, type Route,
} from '@playwright/test'
import { readFileSync, unlinkSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'

// One packaged journey for a research connection, from each of the four real home learning modes:
// settle a question, approve a search, close the browser, then open the saved result from the Inbox
// in a fresh browser and return to the exact question. The phone is Playwright's Pixel 7
// emulation, not a device. Large text is a 200% root font size, not an operating system setting.

type Mode = 'chat' | 'lesson' | 'quiet' | 'interactive'
type Account = { username: string; password: string; uid: string }
type Fixture = {
  instance: string
  alice: Account
  bob: Account
  workspaces: string[]
  research_connection: {
    workspace: string
    outsider: Account
    prompts: Record<Mode, string>
    queries: Record<Mode, string>
    goal: string
    expected: Record<Mode, 'ready' | 'partial'>
    quote: string
    arxiv_ids: string[]
    expected_stages: string[]
  }
}
type Observations = {
  outbound_attempts: number
  engine_turns: number
  research_searches: number
  research_stages: string[]
  tts_requests: number
  narration_calls: number
  research_ready: number
  research_partial: number
  research_statuses: Record<string, number>
}
type Origin = {
  mode: Mode; question_message_id: number; answer_message_id: number; branch_id: number; older_source: boolean
}
type Item = {
  id: string; revision: number; status: string
  request: { public_query: string; goal: string; depth: string } | null
  origin: Origin | null
}
type Conversation = { messages: { id: number; role: string }[] }
type Settled = { sid: string; question: number; answer: number }
type Admitted = { commandId: string; url: string; body: Record<string, unknown> }
type Quiet = { events: string[]; outside: string[] }

const expect = baseExpect.configure({ timeout: 30_000 })
const MODES: Mode[] = ['chat', 'lesson', 'quiet', 'interactive']
const LABEL: Record<Mode, string> = { chat: 'Chat', lesson: 'Step by step', quiet: 'Quiet', interactive: 'Interactive' }
const ADMIT = '/api/study-reviews/research-connections'
const RELEASE = 'research-connection-release'
const LOST = 'We could not confirm the request was saved.'
const CAPACITY = 'You already have the maximum number of research connections in progress. Stop one or wait for one to finish, then try again.'
const ABSTRACT_ONLY = 'Checked by a model against paper abstracts. Not an independent confirmation.'
const OLDER = 'Your conversation changed after this request.'
const PARTIAL_REASON = 'The abstracts did not support a claim strong enough to show.'
const STATUS_TEXT = { ready: 'Ready to review', partial: 'Partial result available' }
const LARGE_TEXT = '200%'

function scoped(path: string, workspace: string) {
  return path + (path.includes('?') ? '&' : '?') + 'dt_workspace=' + encodeURIComponent(workspace)
}

async function read<T>(api: APIRequestContext, path: string): Promise<T> {
  const response = await api.get(path, { maxRedirects: 0 })
  expect(response.status(), path).toBe(200)
  return response.json()
}

async function login(page: Page, account: Account, next: string) {
  const reply = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/auth/login' && response.request().method() === 'POST',
    { timeout: 90_000 })
  await page.goto('/login?next=' + encodeURIComponent(next), { waitUntil: 'domcontentloaded' })
  await page.getByLabel('Email or username').fill(account.username)
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  expect((await reply).status()).toBe(200)
  await expect(page).not.toHaveURL(/\/login/, { timeout: 120_000 })
  const status = await read<{ user_id: string }>(page.context().request, '/api/auth/status')
  expect(status.user_id).toBe(account.uid)
}

/**
 * Keeps a browser on the fixture's origin and counts what a returning learner must not trigger:
 * microphone requests, playback decisions, speech, voice requests, ask-hint reads, research
 * requests and conversation turns. Page-side hits are forwarded to Node so they survive navigation.
 */
async function guard(context: BrowserContext, origin: string, largeText = false): Promise<Quiet> {
  const seen: Quiet = { events: [], outside: [] }
  await context.exposeFunction('__rcHit', (kind: string) => { seen.events.push(kind) })
  await context.addInitScript(() => {
    const hit = (kind: string) => {
      const sink = (window as unknown as { __rcHit?: (kind: string) => Promise<void> }).__rcHit
      sink?.(kind).catch(() => undefined)
    }
    if (navigator.mediaDevices?.getUserMedia) {
      navigator.mediaDevices.getUserMedia = async () => {
        hit('mic')
        throw new DOMException('The audit blocks the microphone', 'NotAllowedError')
      }
    }
    const play = HTMLMediaElement.prototype.play
    HTMLMediaElement.prototype.play = function (this: HTMLMediaElement) {
      hit('play')
      this.playbackRate = 4
      return play.call(this)
    }
    const start = AudioBufferSourceNode.prototype.start
    AudioBufferSourceNode.prototype.start = function (this: AudioBufferSourceNode, ...args: [number?, number?, number?]) {
      hit('play')
      return start.apply(this, args)
    }
    if (window.speechSynthesis?.speak) {
      const speak = window.speechSynthesis.speak.bind(window.speechSynthesis)
      window.speechSynthesis.speak = (utterance: SpeechSynthesisUtterance) => {
        hit('speak')
        return speak(utterance)
      }
    }
  })
  if (largeText) {
    await context.addInitScript(size => {
      const sheet = new CSSStyleSheet()
      sheet.replaceSync(`html { font-size: ${size} !important }`)
      document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet]
    }, LARGE_TEXT)
  }
  context.on('request', request => {
    const url = new URL(request.url())
    if (url.origin !== origin) return
    if (url.pathname.startsWith('/api/voice')) seen.events.push('voice')
    if (url.pathname.endsWith('/ask-hint')) seen.events.push('hint')
    if (request.method() === 'POST' && url.pathname.startsWith(ADMIT)) seen.events.push('research_request')
  })
  context.on('page', page => page.on('websocket', socket => socket.on('framesent', frame => {
    try {
      if (JSON.parse(String(frame.payload)).type === 'start_turn') seen.events.push('turn')
    } catch { /* A frame that is not JSON starts no turn. */ }
  })))
  await context.route(
    url => ['http:', 'https:'].includes(url.protocol) && url.origin !== origin,
    route => {
      const url = new URL(route.request().url())
      seen.outside.push(url.origin + url.pathname)
      return route.abort('blockedbyclient')
    },
  )
  const socketOrigin = origin.replace(/^http/, 'ws')
  await context.routeWebSocket(
    url => url.origin !== socketOrigin || !['/ws', '/_next/webpack-hmr'].includes(url.pathname),
    route => {
      const url = new URL(route.url())
      seen.outside.push(url.origin + url.pathname)
      return route.close({ code: 1008 })
    },
  )
  return seen
}

function browserCounts(seen: Quiet, from: number) {
  const counts = { mic: 0, play: 0, speak: 0, voice_requests: 0, ask_hint_requests: 0, research_requests: 0, conversation_turns: 0 }
  const names: Record<string, keyof typeof counts> = {
    mic: 'mic', play: 'play', speak: 'speak', voice: 'voice_requests', hint: 'ask_hint_requests',
    research_request: 'research_requests', turn: 'conversation_turns',
  }
  for (const event of seen.events.slice(from)) counts[names[event]] += 1
  return counts
}

function serverDelta(before: Observations, after: Observations) {
  return {
    model_turns: after.engine_turns - before.engine_turns,
    speech_requests: after.tts_requests - before.tts_requests,
    narration_calls: after.narration_calls - before.narration_calls,
    research_searches: after.research_searches - before.research_searches,
    research_stages: after.research_stages.length - before.research_stages.length,
    outbound_attempts: after.outbound_attempts - before.outbound_attempts,
  }
}

async function tabTo(page: Page, target: Locator, first: 'Tab' | 'Shift+Tab' = 'Tab') {
  const reached = () => target.evaluate(node => node === document.activeElement)
  for (const key of first === 'Tab' ? ['Tab', 'Shift+Tab'] : ['Shift+Tab', 'Tab']) {
    for (let step = 0; step < 90; step += 1) {
      if (await reached()) return
      await page.keyboard.press(key)
    }
  }
  throw Error('Keyboard focus never reached ' + String(target))
}

async function focusUnobscured(page: Page) {
  const clear = await page.evaluate(() => {
    const node = document.activeElement
    if (!node || node === document.body) return false
    const box = node.getBoundingClientRect()
    if (box.width === 0 || box.height === 0 || box.bottom <= 0 || box.top >= innerHeight || box.right <= 0 || box.left >= innerWidth) return false
    const x = Math.min(Math.max(box.left + box.width / 2, 0), innerWidth - 1)
    const y = Math.min(Math.max(box.top + Math.min(box.height / 2, 8), 0), innerHeight - 1)
    const top = document.elementFromPoint(x, y)
    return !!top && (top === node || node.contains(top))
  })
  expect(clear, 'The focused control is hidden or covered').toBe(true)
}

async function noSideScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1)
}

async function sendInMode(page: Page, mode: Mode, prompt: string, workspace: string): Promise<Settled> {
  await page.goto(scoped('/chat', workspace))
  const radio = page.getByRole('radio', { name: LABEL[mode], exact: true })
  await expect(radio).toBeEnabled()
  if (mode === 'chat') {
    await expect(radio).toBeChecked()
  } else {
    await page.locator('label').filter({ has: radio }).click()
    await expect(radio).toBeChecked()
  }
  const box = page.getByRole('textbox').last()
  await box.fill(prompt)
  // The mode picker can render before the account's model and draft owner have loaded.
  await expect(page.getByRole('button', { name: 'Select model', exact: true })).toBeEnabled()
  await expect(page.getByRole('button', { name: 'Send', exact: true })).toBeEnabled()
  await box.press('Enter')
  await expect(page).toHaveURL(/\/chat\/[^?]+/, { timeout: 60_000 })
  const sid = decodeURIComponent(new URL(page.url()).pathname.split('/').at(-1) ?? '')
  expect(sid).not.toBe('')
  const audio = mode === 'quiet' || mode === 'interactive'
  const action = page.locator(`[data-research-action="${audio ? 'audio' : 'reply'}"]`)
  await expect(action).toHaveCount(1, { timeout: 90_000 })
  await expect(action).toBeVisible()
  await expect(action).toHaveText('Find a research connection')
  await expect(page.locator(`[data-research-action="${audio ? 'reply' : 'audio'}"]`)).toHaveCount(0)
  if (mode === 'lesson') await expect(page.getByRole('button', { name: 'Continue', exact: false })).toBeEnabled()
  if (mode === 'quiet') await expect(page.getByRole('group', { name: 'Quiet lesson' })).toBeVisible()
  if (mode === 'interactive') {
    await expect(page.getByRole('region', { name: 'Interactive lesson' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Enable listening' })).toBeVisible()
  }
  const { messages } = await read<Conversation>(page.context().request, scoped('/api/sessions/' + encodeURIComponent(sid), workspace))
  const question = messages.find(message => message.role === 'user')?.id
  const answer = messages.filter(message => message.role === 'assistant').at(-1)?.id
  expect(question).toBeGreaterThan(0)
  expect(answer).toBeGreaterThan(question!)
  return { sid, question: question!, answer: answer! }
}

type How = { keyboard?: boolean; touch?: boolean; loss?: 'reply' | 'request'; depth?: 'Overview' | 'Methods'; refused?: boolean }

async function approve(page: Page, mode: Mode, fixture: Fixture['research_connection'], how: How): Promise<Admitted | null> {
  const query = fixture.queries[mode]
  const audio = mode === 'quiet' || mode === 'interactive'
  const action = page.locator(`[data-research-action="${audio ? 'audio' : 'reply'}"]`)
  const press = (target: Locator) => how.touch ? target.tap() : target.click()
  const depth = how.depth ?? 'Overview'
  if (how.keyboard) {
    await page.getByRole('textbox').last().focus()
    await tabTo(page, action, 'Shift+Tab')
    await focusUnobscured(page)
    await page.keyboard.press('Enter')
  } else {
    await press(action)
  }
  const review = page.locator('[data-research-review]')
  await expect(review).toBeVisible()
  const words = review.getByRole('textbox', { name: 'Search words for arXiv' })
  const goal = review.getByRole('textbox', { name: 'What should the connection explain? (optional)' })
  const submit = review.getByRole('button', { name: 'Review request', exact: true })
  if (how.keyboard) {
    await tabTo(page, words)
    await focusUnobscured(page)
    await page.keyboard.press('ControlOrMeta+A')
    await page.keyboard.type(query)
    await tabTo(page, goal)
    await page.keyboard.type(fixture.goal)
    if (depth !== 'Overview') {
      await tabTo(page, review.getByRole('radio', { name: 'Overview', exact: true }))
      await page.keyboard.press('ArrowRight')
    }
    await expect(review.getByRole('radio', { name: depth, exact: true })).toBeChecked()
    await tabTo(page, submit)
    await focusUnobscured(page)
    await page.keyboard.press('Enter')
  } else {
    await words.fill(query)
    await goal.fill(fixture.goal)
    if (depth !== 'Overview') await review.locator('label').filter({ has: page.getByRole('radio', { name: depth, exact: true }) }).click()
    await expect(review.getByRole('radio', { name: depth, exact: true })).toBeChecked()
    await press(submit)
  }
  const disclosure = page.locator('[data-research-disclosure]')
  await expect(disclosure).toBeVisible()
  await expect(disclosure.locator('[data-research-destination="arxiv"]')).toContainText(query)
  await expect(disclosure.locator('[data-research-destination="model"]')).toBeVisible()
  await expect(disclosure).toContainText('Public paper abstracts')
  await expect(disclosure).toContainText('Your conversation text and title')
  const usageLimits = disclosure.getByText('Maximum model calls', { exact: true }).locator('..')
  await expect(usageLimits.getByRole('definition')).toHaveText(['3', '1', '2', '3072'])
  const start = disclosure.getByRole('button', { name: 'Start research', exact: true })

  let sent: { url: string; body: Record<string, unknown> } | undefined
  const isAdmit = (url: URL) => url.pathname === ADMIT
  const intercept = async (route: Route) => {
    const request = route.request()
    if (request.method() !== 'POST') return route.fallback()
    sent ??= { url: request.url(), body: request.postDataJSON() as Record<string, unknown> }
    if (how.loss === 'reply') await route.fetch()
    return how.loss ? route.abort('failed') : route.fallback()
  }
  await page.route(isAdmit, intercept)
  const saved = how.loss ? null : page.waitForResponse(response =>
    new URL(response.url()).pathname === ADMIT && response.request().method() === 'POST', { timeout: 30_000 })
  if (how.keyboard) {
    await tabTo(page, start)
    await focusUnobscured(page)
    await page.keyboard.press('Enter')
  } else {
    await press(start)
  }
  if (how.refused) {
    // The product allows three open research connections per learner and workspace.
    const refused = await saved!
    expect(refused.status()).toBe(409)
    expect((await refused.json()).detail.code).toBe('capacity_reached')
    await page.unroute(isAdmit, intercept)
    // The full queue is named as such, and the form and the exact disclosure stay for a later, explicit retry.
    await expect(page.getByRole('alert').filter({ hasText: CAPACITY })).toBeVisible()
    await expect(disclosure).toBeVisible()
    await expect(start).toBeEnabled()
    await expect(page.locator('li[data-research-connection-id]')).toHaveCount(0)
    return null
  }
  if (saved) expect((await saved).status()).toBe(201)
  await expect.poll(() => sent !== undefined).toBe(true)
  const commandId = String(sent!.body.command_id)
  expect(commandId).toMatch(/^[0-9a-f-]{36}$/)
  if (how.loss) {
    await expect(page.getByText(LOST)).toBeVisible()
    await page.unroute(isAdmit, intercept)
    const lookup = page.waitForResponse(response => new URL(response.url()).pathname === ADMIT + '/commands/' + commandId)
    await press(page.getByRole('button', { name: 'Check whether it was saved', exact: true }))
    if (how.loss === 'reply') {
      expect((await lookup).status()).toBe(200)
    } else {
      expect((await lookup).status()).toBe(404)
      await expect(page.getByText('The request was not saved.')).toBeVisible()
      const retried = page.waitForResponse(response =>
        new URL(response.url()).pathname === ADMIT && response.request().method() === 'POST')
      const retry = page.waitForRequest(request =>
        new URL(request.url()).pathname === ADMIT && request.method() === 'POST')
      await press(page.getByRole('button', { name: 'Try again', exact: true }))
      expect((await retry).postDataJSON().command_id).toBe(commandId)
      expect((await retried).status()).toBe(201)
    }
  } else {
    await page.unroute(isAdmit, intercept)
  }
  const region = page.getByRole('region', { name: 'Research connections for this conversation' })
  const card = region.locator('li[data-research-connection-id]')
  await expect(card).toHaveCount(1)
  await expect(card).toContainText(query)
  await expect(card).toContainText('From ' + LABEL[mode])
  await expect(card).toContainText('Queued')
  await expect(page.getByText(LOST)).toHaveCount(0)
  return { commandId, url: sent!.url, body: sent!.body }
}

async function waitFor<T>(read: () => Promise<T>, done: (value: T) => boolean, label: string, seconds = 60): Promise<T> {
  const until = Date.now() + seconds * 1000
  for (;;) {
    const value = await read()
    if (done(value)) return value
    if (Date.now() > until) throw Error('Timed out waiting for ' + label)
    await new Promise(resolve => setTimeout(resolve, 500))
  }
}

test.use({ locale: 'en-US', serviceWorkers: 'block' })

test('Research connection survives a closed browser and returns to the exact question in four modes', async ({
  baseURL, browser, request,
}, info) => {
  const timeoutSeconds = Number(process.env.DEEPTUTOR_EVAL_RESEARCH_CONNECTION_BROWSER_TIMEOUT_SECONDS ?? 900)
  if (!Number.isSafeInteger(timeoutSeconds) || timeoutSeconds <= 0) {
    throw Error('The research connection browser timeout must be a positive number of seconds')
  }
  test.setTimeout(timeoutSeconds * 1000)
  const home = process.env.DEEPTUTOR_HOME
  if (!home || !basename(home).startsWith('aven-evaluation-') ||
      readFileSync(join(home, '.evaluation-owner'), 'utf8') !== basename(home) || !baseURL) {
    throw Error('Run the research-connection-browser phase with a fresh evaluation home')
  }
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  const rc = fixture.research_connection
  if (!rc) throw Error('The research connection fixture is required')
  const workspace = rc.workspace
  const otherWorkspace = fixture.workspaces.find(candidate => candidate !== workspace)!
  const endpoint = new URL(baseURL)
  if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' || !endpoint.port) {
    throw Error('The research connection audit needs its own loopback frontend')
  }
  const origin = endpoint.origin
  const observe = () => read<Observations>(request, '/api/evaluation-companion')
  const capture = (target: Page, name: string) => target.screenshot({
    path: info.outputPath(name + '.png'),
    animations: 'disabled',
    style: 'nextjs-portal { display: none !important }',
  })
  const evidence = (values: Record<string, unknown>) => console.log('RESEARCH_CONNECTION ' + JSON.stringify(values))
  const inbox = scoped('/responsibilities?view=inbox&filter=results', workspace)
  const resultUrl = (item: Item) =>
    scoped(`/responsibilities?research_connection=${item.id}&revision=${item.revision}`, workspace)
  const desktopOptions = { baseURL, locale: 'en-US', serviceWorkers: 'block' } as const
  const phoneOptions = { ...devices['Pixel 7'], baseURL, locale: 'en-US', serviceWorkers: 'block' } as const
  const watchers: Quiet[] = []
  const watch = async (context: BrowserContext, largeText = false) => {
    const seen = await guard(context, origin, largeText)
    watchers.push(seen)
    return seen
  }

  expect((await read<{ instance: string }>(request, '/api/evaluation-instance')).instance).toBe(fixture.instance)
  expect(await observe()).toMatchObject({
    outbound_attempts: 0, engine_turns: 0, research_searches: 0, research_stages: [],
    tts_requests: 0, narration_calls: 0, research_ready: 0, research_partial: 0,
  })

  const settled = {} as Record<Mode, Settled>
  const admitted = {} as Record<Mode, Admitted>
  let items = {} as Record<Mode, Item>

  // Journey A: the original browsers, in two waves. The product keeps at most three open research
  // connections per learner and workspace. Chat, Step by step and Quiet are approved first (and a
  // fourth approval, Interactive, is refused); those three finish while every browser is closed.
  // Interactive is then approved in another browser. Every conversation settles before any approval,
  // so the five-minute research deadline starts only when its request is approved.
  const desktop = await browser.newContext(desktopOptions)
  const phone = await browser.newContext(phoneOptions)
  const seenDesktop = await watch(desktop)
  const seenPhone = await watch(phone)
  let wave1: Item[] = []
  try {
    const home1 = await desktop.newPage()
    const home2 = await phone.newPage()
    await test.step('Sign in on the original desktop and phone browsers', async () => {
      await login(home1, fixture.alice, scoped('/chat', workspace))
      await login(home2, fixture.alice, scoped('/chat', workspace))
      expect(await read(desktop.request, scoped('/api/study-reviews/availability', workspace)))
        .toMatchObject({ enabled: true, can_prepare: true, research_enabled: true })
    })
    const pages: Record<Mode, Page> = {
      chat: home1, lesson: await desktop.newPage(), quiet: home2, interactive: await desktop.newPage(),
    }
    for (const mode of MODES) {
      await test.step(`Settle a question in ${LABEL[mode]}`, async () => {
        const page = pages[mode]
        const frames: string[] = []
        const snapshots: string[] = []
        const policyReads: string[] = []
        const notices: string[] = []
        const policyStart = new WeakMap<object, number>()
        page.on('request', request => {
          if (new URL(request.url()).pathname === '/api/sessions/capabilities') policyStart.set(request, Date.now())
        })
        page.on('requestfinished', async request => {
          if (new URL(request.url()).pathname === '/api/sessions/capabilities')
            policyReads.push(`${(await request.response())?.status()} ${Math.round(request.timing().responseEnd)}ms`)
        })
        page.on('requestfailed', request => {
          const started = policyStart.get(request)
          if (started !== undefined) policyReads.push(`${request.failure()?.errorText} ${Date.now() - started}ms`)
        })
        page.on('response', async response => {
          if (response.request().method() !== 'GET' || response.status() !== 200 ||
              !/^\/api\/sessions\/[^/]+$/.test(new URL(response.url()).pathname)) return
          try {
            const session = await response.json()
            if (typeof session.status === 'string' && Array.isArray(session.active_turns)) {
              snapshots.push(`${session.status}/active=${Boolean(session.active_turn_id)}/turns=${session.active_turns.length}`)
            }
          } catch { /* Navigation can cancel body delivery. */ }
        })
        await page.exposeFunction('__rcNotice', (message: string) => notices.push(message))
        await page.addInitScript(() => {
          const observer = new MutationObserver(mutations => {
            for (const mutation of mutations) for (const node of mutation.addedNodes) {
              if (!(node instanceof HTMLElement)) continue
              const toast = node.closest('[role="status"][aria-atomic="false"]') ?? node.querySelector('[role="status"][aria-atomic="false"]')
              if (toast?.textContent) void (window as unknown as { __rcNotice(text: string): void }).__rcNotice(toast.textContent)
            }
          })
          observer.observe(document, { childList: true, subtree: true })
        })
        page.on('websocket', socket => {
          const record = (direction: string, payload: string | Buffer) => {
            try {
              const event = JSON.parse(String(payload))
              const done = event.type === 'done' ? event.metadata ?? {} : null
              frames.push([direction, event.type, event.seq, event.turn_id, event.stage,
                event.protocol_version, done ? typeof event.timestamp : undefined,
                done?.status, done?.synthesized,
                done ? `user=${done.user_message_id > 0}/assistant=${done.assistant_message_id > 0}` : undefined,
                event.error_code ?? event.metadata?.error_code].filter(value => value !== undefined).join('/'))
            } catch { /* Only v2 events are diagnostic. */ }
          }
          socket.on('framesent', frame => record('send', frame.payload))
          socket.on('framereceived', frame => record('receive', frame.payload))
        })
        try {
          const audio = mode === 'quiet' || mode === 'interactive'
          const seen = mode === 'quiet' ? seenPhone : seenDesktop
          const from = seen.events.length
          const beforeAudio = audio ? await observe() : null
          settled[mode] = await sendInMode(page, mode, rc.prompts[mode], workspace)
          if (beforeAudio) {
            await test.step(`Play and pause the ${LABEL[mode]} explanation`, async () => {
              const player = page.getByRole('group', { name: LABEL[mode] + ' lesson', exact: true })
              const interrupted = player.getByText(
                'Connection interrupted. Retry to recheck lesson access and resume audio.', { exact: true },
              )
              const plays = () => browserCounts(seen, from).play
              await expect.poll(async () => plays() > 0 || await interrupted.isVisible()).toBe(true)
              if (plays() === 0) await player.getByRole('button', { name: 'Retry', exact: true }).click({ timeout: 30_000 })
              await expect.poll(plays).toBeGreaterThan(0)
              await player.getByRole('button', { name: 'Pause', exact: true }).click({ timeout: 30_000 })
              await expect(player.getByRole('status')).toHaveText('Paused')
              const afterAudio = await observe()
              expect(afterAudio.tts_requests).toBeGreaterThan(beforeAudio.tts_requests)
              expect(afterAudio.narration_calls).toBeGreaterThan(beforeAudio.narration_calls)
            })
          }
        } catch (failure) {
          await capture(page, `unsettled-${mode}`)
          const controls = await page.locator('main').ariaSnapshot()
          const visibility = await page.evaluate(() => document.visibilityState)
          const facts = await observe()
          const path = new URL(page.url()).pathname
          const sid = /^\/chat\/([^/]+)$/.exec(path)?.[1]
          const activity = sid ? await read(page.context().request, scoped(`/api/sessions/${sid}/activity`, workspace)) : null
          throw new Error(`${String(failure)}\nChat URL: ${path} (${visibility})\nNative frames: ${frames.join(', ')}\nSession snapshots: ${snapshots.join(', ')}\nActivity: ${JSON.stringify(activity)}\nCapability reads: ${policyReads.join(', ')}\nNarration ${facts.narration_calls}, TTS ${facts.tts_requests}\nNotices: ${notices.join(' | ')}\nChat controls: ${controls}`)
        }
      })
    }
    await test.step('Quiet and Interactive narration really played in the original browsers', async () => {
      expect(browserCounts(seenPhone, 0).play).toBeGreaterThan(0)
      expect(browserCounts(seenDesktop, 0).play).toBeGreaterThan(0)
      expect((await observe()).tts_requests).toBeGreaterThan(1)
      expect(browserCounts(seenDesktop, 0).mic + browserCounts(seenPhone, 0).mic).toBe(0)
    })
    await test.step('Chat: a lost reply is recovered with the same command', async () => {
      admitted.chat = (await approve(pages.chat, 'chat', rc, { loss: 'reply' }))!
      evidence({ case: 'lost_post', variant: 'reply_lost', mode: 'chat', same_command_id: true, recovered: true })
    })
    await test.step('Chat: concurrent replay is one receipt; a changed payload conflicts', async () => {
      const [first, second] = await Promise.all([
        desktop.request.post(admitted.chat.url, { data: admitted.chat.body }),
        desktop.request.post(admitted.chat.url, { data: admitted.chat.body }),
      ])
      expect([first.status(), second.status()]).toEqual([201, 201])
      const a = await first.json()
      const b = await second.json()
      expect([a.id, a.revision]).toEqual([b.id, b.revision])
      const changed = await desktop.request.post(admitted.chat.url, {
        data: { ...admitted.chat.body, depth: admitted.chat.body.depth === 'overview' ? 'methods' : 'overview' },
      })
      expect(changed.status()).toBe(409)
      const listed = await read<{ items: Item[] }>(desktop.request, scoped(ADMIT + '?session_id=' + encodeURIComponent(settled.chat.sid), workspace))
      expect(listed.items.map(item => [item.id, item.revision])).toEqual([[a.id, a.revision]])
      evidence({ case: 'concurrent_replay', same_receipt: true, changed_payload_status: changed.status() })
    })
    await test.step('Chat: editing the question makes a sibling branch; the approved branch is an older source', async () => {
      const bubble = pages.chat.locator(`[data-chat-message-id="${settled.chat.question}"]`)
      await bubble.getByRole('button', { name: 'Edit', exact: true }).click()
      await bubble.getByRole('textbox').fill(rc.prompts.chat + ' Keep it short.')
      await bubble.getByRole('button', { name: 'Send', exact: true }).click()
      const branches = await waitFor(
        async () => (await read<Conversation>(desktop.request, scoped('/api/sessions/' + encodeURIComponent(settled.chat.sid), workspace))).messages,
        messages => messages.length === 4 && messages.at(-1)?.role === 'assistant', 'the edited branch')
      expect(branches.filter(message => message.role === 'user')).toHaveLength(2)
      const region = pages.chat.getByRole('region', { name: 'Research connections for this conversation' })
      await expect(region).toContainText(OLDER, { timeout: 60_000 })
    })
    await test.step('Step by step: a request that never arrived is retried with the same command', async () => {
      admitted.lesson = (await approve(pages.lesson, 'lesson', rc, { loss: 'request' }))!
      evidence({ case: 'lost_post', variant: 'request_not_saved', mode: 'lesson', same_command_id: true, recovered: true })
      await expect(pages.lesson.getByRole('button', { name: 'Continue', exact: false })).toBeEnabled()
    })
    await test.step('Quiet on the phone emulation: approve with touch', async () => {
      await noSideScroll(pages.quiet)
      admitted.quiet = (await approve(pages.quiet, 'quiet', rc, { touch: true, depth: 'Methods' }))!
      await expect(pages.quiet.getByRole('group', { name: 'Quiet lesson' })).toBeVisible()
      await noSideScroll(pages.quiet)
      await capture(pages.quiet, 'phone-quiet-approved')
    })
    await test.step('A fourth open request is refused and saves nothing', async () => {
      expect(await approve(pages.interactive, 'interactive', rc, { refused: true })).toBeNull()
      expect((await observe()).research_statuses).toEqual({ queued: 3 })
      evidence({ case: 'capacity', refused: true, status: 409, open_limit: 3 })
    })
    await test.step('Nothing starts while the original browsers are open', async () => {
      const now = await observe()
      expect(now.research_searches).toBe(0)
      expect(now.research_stages).toEqual([])
      expect(browserCounts(seenDesktop, 0).mic + browserCounts(seenPhone, 0).mic).toBe(0)
      wave1 = (await read<{ items: Item[] }>(desktop.request, scoped(ADMIT, workspace))).items
      expect(wave1).toHaveLength(3)
    })
  } finally {
    await desktop.close()
    await phone.close()
  }

  const published = async (count: number, statuses: Record<string, number>, stages: string[], label: string) => {
    await waitFor(observe, now => now.research_ready + now.research_partial === count, label, 180)
    const done = await observe()
    expect(done.research_statuses).toEqual(statuses)
    expect(done.research_searches).toBe(count)
    expect([...done.research_stages].sort()).toEqual(stages)
  }
  const release = join(home, RELEASE)
  await test.step('The learner is away: research is released and the first three finish', async () => {
    writeFileSync(release, 'released\n')
    await published(3, { ready: 2, partial: 1 }, rc.expected_stages.filter(stage => !stage.startsWith('interactive:')), 'three published results')
  })

  const later = await browser.newContext(desktopOptions)
  const seenLater = await watch(later)
  try {
    await test.step('Interactive in another browser: the settled question opens silently, then approve with the keyboard', async () => {
      unlinkSync(release)
      const page = await later.newPage()
      const before = await observe()
      await login(page, fixture.alice, scoped('/chat/' + encodeURIComponent(settled.interactive.sid), workspace))
      await expect(page.getByRole('region', { name: 'Interactive lesson' })).toBeVisible()
      await expect(page.getByRole('button', { name: 'Enable listening' })).toBeVisible()
      await expect(page.locator('[data-research-action="audio"]')).toHaveCount(1)
      await page.waitForTimeout(3000)
      const counters = { ...browserCounts(seenLater, 0), ...serverDelta(before, await observe()) }
      const { ask_hint_requests: hint, ...silent } = counters
      expect(hint).toBeLessThanOrEqual(1)
      expect(silent, 'Reopening an Interactive question must start nothing').toEqual(
        Object.fromEntries(Object.keys(silent).map(name => [name, 0])))
      evidence({ case: 'interactive_reopen', counters: silent })
      admitted.interactive = (await approve(page, 'interactive', rc, { keyboard: true }))!
      await capture(page, 'desktop-interactive-approved')
      const now = await observe()
      expect(now.research_statuses).toEqual({ ready: 2, partial: 1, queued: 1 })
      expect(now.research_searches).toBe(3)
      wave1 = (await read<{ items: Item[] }>(later.request, scoped(ADMIT, workspace))).items
      expect(wave1).toHaveLength(4)
    })
  } finally {
    await later.close()
  }

  await test.step('Every saved request names its own native anchor', async () => {
    items = Object.fromEntries(MODES.map(mode => {
      const item = wave1.find(candidate => candidate.request?.public_query === rc.queries[mode])
      expect(item, mode).toBeDefined()
      return [mode, item!]
    })) as Record<Mode, Item>
    for (const mode of MODES) {
      expect(items[mode].origin).toMatchObject({
        mode, question_message_id: settled[mode].question, answer_message_id: settled[mode].answer,
        branch_id: settled[mode].answer,
      })
      expect(items[mode].request?.depth).toBe(mode === 'quiet' ? 'methods' : 'overview')
    }
  })

  await test.step('The learner is away again: the last request is released and finishes', async () => {
    writeFileSync(release, 'released\n')
    await published(4, { ready: 3, partial: 1 }, rc.expected_stages, 'four published results')
  })
  // The closed browsers' own narration may still be finishing: wait until the counters hold still.
  const quiet = await waitFor(async () => {
    const first = await observe()
    await new Promise(resolve => setTimeout(resolve, 3000))
    const second = await observe()
    return { first, second }
  }, ({ first, second }) => first.tts_requests === second.tts_requests && first.narration_calls === second.narration_calls &&
    first.engine_turns === second.engine_turns, 'the closed browsers to go quiet', 60)
  expect(quiet.second.research_searches).toBe(4)

  // Journeys B and C: a fresh browser opens each result from the Inbox and returns to the question.
  async function openAndReturn(
    page: Page, seen: Quiet, mode: Mode, viewport: 'desktop' | 'phone_emulation', input: 'pointer' | 'keyboard' | 'touch',
  ) {
    const item = items[mode]
    const origin1 = item.origin!
    const mark = seen.events.length
    const before = await observe()
    const press = (target: Locator) => input === 'touch' ? target.tap() : target.click()
    await page.goto(inbox)
    const list = page.getByRole('region', { name: 'Research connections', exact: true })
    const card = list.locator('li[data-research-connection-id]').filter({ hasText: rc.queries[mode] })
    await expect(card).toHaveCount(1)
    await expect(card).toContainText('From ' + LABEL[mode])
    await expect(card).toContainText(STATUS_TEXT[rc.expected[mode]])
    if (viewport === 'phone_emulation') await noSideScroll(page)
    const open = card.getByRole('link', { name: rc.expected[mode] === 'partial' ? 'Open partial research connection' : 'Open research connection', exact: true })
    if (viewport === 'phone_emulation') expect((await open.boundingBox())!.height).toBeGreaterThanOrEqual(44)
    if (input === 'keyboard') {
      await tabTo(page, open)
      await focusUnobscured(page)
      await page.keyboard.press('Enter')
    } else {
      await press(open)
    }
    await expect(page).toHaveURL(new RegExp('research_connection=' + item.id + '&revision=' + item.revision))
    await expect(page.getByRole('heading', { name: 'Research connection', level: 1 })).toBeVisible()
    const main = page.locator('main')
    await expect(main).toContainText(STATUS_TEXT[rc.expected[mode]])
    await expect(main).toContainText(ABSTRACT_ONLY)
    await expect(main).toContainText(rc.queries[mode])
    await expect(main).toContainText('Paper abstract only')
    await expect(main).toContainText('arXiv:' + rc.arxiv_ids[0])
    await expect(main).toContainText(mode === 'quiet' ? 'Methods' : 'Overview')
    const claims = page.locator('[data-research-claim]')
    await expect(claims).toHaveCount(1)
    await expect(claims.first()).toContainText(rc.quote)
    if (rc.expected[mode] === 'partial') await expect(main).toContainText(PARTIAL_REASON)
    if (mode === 'chat') await expect(main).toContainText(OLDER)
    await expect(page.getByRole('button', { name: 'Stop research' })).toHaveCount(0)
    if (viewport === 'phone_emulation') await noSideScroll(page)
    await capture(page, `${viewport}-${mode}-result`)
    const back = page.getByRole('link', { name: 'Back to your question', exact: true })
    const href = new URL(String(await back.getAttribute('href')), origin)
    expect(href.pathname).toBe('/chat/' + settled[mode].sid)
    expect(href.searchParams.get('research_question')).toBe(String(origin1.question_message_id))
    expect(href.searchParams.get('research_branch')).toBe(String(origin1.branch_id))
    expect(href.searchParams.get('dt_workspace')).toBe(workspace)
    if (input === 'keyboard') {
      await tabTo(page, back)
      await focusUnobscured(page)
      await page.keyboard.press('Enter')
    } else {
      await press(back)
    }
    const question = page.locator(`[data-chat-message-id="${origin1.question_message_id}"][data-research-return="question"]`)
    await expect(question).toBeVisible()
    await expect(question).toBeFocused()
    await expect(page.getByRole('status').filter({ hasText: 'Returned to your original question.' })).toHaveCount(1)
    if (mode === 'chat') {
      // The edited sibling branch is active, yet the return restores the approved branch.
      await expect(page.locator(`[data-chat-message-id="${origin1.answer_message_id}"]`)).toBeVisible()
      await expect(page.locator('[data-chat-message-id]')).toHaveCount(2)
    }
    if (mode === 'quiet') await expect(page.getByRole('group', { name: 'Quiet lesson' })).toBeVisible()
    if (mode === 'interactive') await expect(page.getByRole('region', { name: 'Interactive lesson' })).toBeVisible()
    if (viewport === 'phone_emulation') await noSideScroll(page)
    await capture(page, `${viewport}-${mode}-returned`)
    await page.waitForTimeout(3000)
    const counters = { ...browserCounts(seen, mark), ...serverDelta(before, await observe()) }
    expect(counters, `${viewport} ${mode} must start nothing on open or return`).toEqual(
      Object.fromEntries(Object.keys(counters).map(name => [name, 0])))
    evidence({ mode, viewport, input, status: rc.expected[mode], return: 'focused', counters })
    return question
  }

  async function freshBrowser(options: typeof desktopOptions | typeof phoneOptions, largeText = false) {
    const context = await browser.newContext(options)
    const seen = await watch(context, largeText)
    const page = await context.newPage()
    await login(page, fixture.alice, inbox)
    if (largeText) expect(await page.evaluate(() => getComputedStyle(document.documentElement).fontSize)).toBe('32px')
    return { context, seen, page }
  }

  const desktopInput: Record<Mode, 'pointer' | 'keyboard'> = {
    chat: 'pointer', lesson: 'pointer', quiet: 'pointer', interactive: 'keyboard',
  }
  const fresh = await freshBrowser(desktopOptions)
  try {
    for (const mode of MODES) {
      await test.step(`Desktop: open the ${LABEL[mode]} result and return to its question (${desktopInput[mode]})`, async () => {
        await openAndReturn(fresh.page, fresh.seen, mode, 'desktop', desktopInput[mode])
        if (mode === 'lesson') {
          // M2: the lesson's own Continue control still works after the return.
          const before = (await read<Conversation>(fresh.context.request, scoped('/api/sessions/' + encodeURIComponent(settled.lesson.sid), workspace))).messages.length
          const proceed = fresh.page.getByRole('button', { name: 'Continue', exact: false })
          await expect(proceed).toBeEnabled()
          await proceed.click()
          await waitFor(
            async () => (await read<Conversation>(fresh.context.request, scoped('/api/sessions/' + encodeURIComponent(settled.lesson.sid), workspace))).messages.length,
            length => length >= before + 2, 'the next lesson stretch')
          evidence({ case: 'lesson_continue', continued: true })
        }
      })
    }
    await test.step('A return to a branch that is gone says so and opens nothing', async () => {
      const before = await observe()
      const mark = fresh.seen.events.length
      await fresh.page.goto(scoped(
        `/chat/${encodeURIComponent(settled.chat.sid)}?research_question=${settled.chat.question}&research_branch=999999999`, workspace))
      await expect(fresh.page.getByText('Original question or branch unavailable')).toBeVisible()
      await expect(fresh.page.getByRole('link', { name: 'Open the conversation' })).toBeVisible()
      await expect(fresh.page.locator('[data-research-return="question"]')).toHaveCount(0)
      await fresh.page.waitForTimeout(3000)
      const counters = { ...browserCounts(fresh.seen, mark), ...serverDelta(before, await observe()) }
      expect(counters).toEqual(Object.fromEntries(Object.keys(counters).map(name => [name, 0])))
      evidence({ case: 'unavailable', counters })
    })
  } finally {
    await fresh.context.close()
  }

  const small = await freshBrowser(phoneOptions, true)
  try {
    for (const mode of MODES) {
      await test.step(`Phone emulation, large text: open the ${LABEL[mode]} result and return to its question`, async () => {
        await openAndReturn(small.page, small.seen, mode, 'phone_emulation', 'touch')
      })
    }
  } finally {
    await small.context.close()
  }

  // Journey D: nobody else can see, recover, start or stop it.
  const chatItem = items.chat
  const probe = async (context: BrowserContext, scope: string, label: string, expected: number[]) => {
    const responses = await Promise.all([
      context.request.get(scoped(`${ADMIT}/${chatItem.id}?revision=${chatItem.revision}`, scope), { maxRedirects: 0 }),
      context.request.get(scoped(ADMIT, scope), { maxRedirects: 0 }),
      context.request.get(scoped(`${ADMIT}/commands/${admitted.chat.commandId}`, scope), { maxRedirects: 0 }),
      context.request.post(scoped(ADMIT, scope), {
        data: { ...admitted.chat.body, command_id: crypto.randomUUID() }, maxRedirects: 0,
      }),
      context.request.post(scoped(`${ADMIT}/${chatItem.id}/stop`, scope), {
        data: { revision: chatItem.revision, command_id: crypto.randomUUID() }, maxRedirects: 0,
      }),
    ])
    for (const response of responses) {
      expect(expected, `${label} ${response.url()}`).toContain(response.status())
      const text = await response.text()
      for (const secret of [rc.queries.chat, rc.goal, rc.quote, rc.arxiv_ids[0], 'Combining Predicted']) {
        expect(text, `${label} leaked ${secret}`).not.toContain(secret)
      }
    }
    return responses.map(response => response.status())
  }
  const hidden = async (page: Page, label: string) => {
    const body = await page.locator('body').innerText()
    for (const secret of [rc.queries.chat, rc.goal, rc.quote, 'Combining Predicted', rc.prompts.chat]) {
      expect(body, `${label} page leaked ${secret}`).not.toContain(secret)
    }
  }

  const stranger = await browser.newContext(desktopOptions)
  await watch(stranger)
  try {
    await test.step('An outsider signed in to another account sees nothing', async () => {
      const page = await stranger.newPage()
      await login(page, rc.outsider, '/chat')
      const availability = await stranger.request.get(scoped('/api/study-reviews/availability', workspace), { maxRedirects: 0 })
      expect([401, 403, 404]).toContain(availability.status())
      const statuses = await probe(stranger, workspace, 'outsider', [401, 403, 404])
      await page.goto(resultUrl(chatItem))
      await expect(page.getByText('This research connection is unavailable or has expired.')).toBeVisible()
      await hidden(page, 'outsider')
      evidence({ case: 'outsider', denied: true, statuses })
    })
  } finally {
    await stranger.close()
  }

  const member = await browser.newContext(desktopOptions)
  await watch(member)
  try {
    await test.step('The same ids in another workspace of the same learner show nothing', async () => {
      const page = await member.newPage()
      await login(page, fixture.alice, '/chat')
      const statuses = await probe(member, otherWorkspace, 'other workspace', [403, 404])
      await page.goto(scoped(`/responsibilities?research_connection=${chatItem.id}&revision=${chatItem.revision}`, otherWorkspace))
      await expect(page.getByText('This research connection is unavailable or has expired.')).toBeVisible()
      await hidden(page, 'other workspace')
      evidence({ case: 'other_workspace', denied: true, statuses })
    })
  } finally {
    await member.close()
  }

  const anonymous = await browser.newContext(desktopOptions)
  await watch(anonymous)
  try {
    await test.step('Signed out, the result, the list, recovery, start and stop are refused', async () => {
      const statuses = await probe(anonymous, workspace, 'signed out', [401])
      const page = await anonymous.newPage()
      await page.goto(resultUrl(chatItem))
      await expect(page).toHaveURL(/\/login/)
      await hidden(page, 'signed out')
      evidence({ case: 'signed_out', denied: true, statuses })
    })
  } finally {
    await anonymous.close()
  }

  await test.step('Nothing ran twice and nothing left the machine', async () => {
    const end = await observe()
    expect(end.research_searches).toBe(4)
    expect([...end.research_stages].sort()).toEqual(rc.expected_stages)
    expect(end.research_statuses).toEqual({ ready: 3, partial: 1 })
    expect(end.outbound_attempts).toBe(0)
    expect(watchers.flatMap(seen => seen.outside)).toEqual([])
  })
})
