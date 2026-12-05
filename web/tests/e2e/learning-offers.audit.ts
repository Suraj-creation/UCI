import { expect as baseExpect, test, type APIRequestContext, type BrowserContext, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { basename, join } from 'node:path'

type Account = { username: string; password: string; uid: string }
type Fixture = {
  instance: string
  alice: Account
  bob: Account
  workspaces: [string, string]
  learning_offers: {
    workspace: string
    path_id: string
    path_title: string
    mastery: [{ id: string; title: string }, { id: string; title: string }]
    practice: [{ id: number; title: string }, { id: number; title: string }]
  }
}
type Offer = { id: string; title: string; source_title: string; version: number; status: 'available' | 'snoozed'; wake_at: number | null }
type Snapshot = {
  phase: string
  preferences: { revision: number; enabled: boolean; sources: string[]; timezone: string; days: number[]; start_minute: number; end_minute: number; daily_cap: number }
  items: Offer[]
  history: { offer_id: string; status: string; reason: string; title: string | null }[]
}
type Objective = { objective: { id: string; name: string; evidence_count: number; mastery_source: string } }
type Practice = { entry: { id: number; question: string }; state: { lapses: number; review_count: number; version: number } }

const expect = baseExpect.configure({ timeout: 30_000 })
const OFFERS = '/api/learning-offers'
const PRACTICE = '/api/question-notebook/practice/questions/'

function scoped(path: string, workspace: string) {
  const separator = path.includes('?') ? '&' : '?'
  return path + separator + 'dt_workspace=' + encodeURIComponent(workspace)
}

async function read<T>(api: APIRequestContext, path: string): Promise<T> {
  const response = await api.get(path, { maxRedirects: 0 })
  expect(response.status(), path).toBe(200)
  return response.json()
}

async function login(page: Page, account: Account, next: string) {
  const confirmation = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/auth/login' && response.request().method() === 'POST',
  { timeout: 90_000 })
  await page.goto('/login?next=' + encodeURIComponent(next), { waitUntil: 'domcontentloaded' })
  await page.getByLabel('Email or username').fill(account.username)
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  expect((await confirmation).status()).toBe(200)
  await expect(page).not.toHaveURL(/\/login/)
  const status = await read<{ user_id: string }>(page.request, '/api/auth/status')
  expect(status.user_id).toBe(account.uid)
}

async function isolate(context: BrowserContext, origin: string, outside: string[]) {
  await context.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== origin, route => {
    outside.push(new URL(route.request().url()).origin)
    return route.abort('blockedbyclient')
  })
  const socketOrigin = origin.replace(/^http/, 'ws')
  await context.routeWebSocket(url => url.origin !== socketOrigin || !['/ws', '/ws/mastery-paths'].includes(url.pathname), route => {
    const url = new URL(route.url())
    outside.push(url.origin + url.pathname)
    return route.close({ code: 1008 })
  })
}

function card(page: Page, id: string) {
  return page.locator(`[data-learning-offer-id="${id}"]`)
}

function control(container: ReturnType<typeof card>, name: string) {
  return container.getByRole('button', { name, exact: true }).or(container.getByRole('link', { name, exact: true }))
}

function disclosure(container: ReturnType<typeof card>, name: string) {
  return container.getByRole('button', { name, exact: true }).or(container.locator('summary').filter({ hasText: name }))
}

function expanded(toggle: ReturnType<typeof disclosure>) {
  return toggle.evaluate(element => element.getAttribute('aria-expanded') ?? String(element.closest('details')?.open))
}

test.use({ locale: 'en-US', serviceWorkers: 'block' })

test('scoped study suggestions hand off to real learning records and follow the owner between devices', async ({
  baseURL, browser, context, page, request,
}, info) => {
  const timeoutSeconds = Number(process.env.DEEPTUTOR_EVAL_LEARNING_OFFERS_BROWSER_TIMEOUT_SECONDS ?? 300)
  if (!Number.isSafeInteger(timeoutSeconds) || timeoutSeconds <= 0) {
    throw Error('The learning offers browser timeout must be a positive number of seconds')
  }
  test.setTimeout(timeoutSeconds * 1000)
  const home = process.env.DEEPTUTOR_HOME
  if (!home || !basename(home).startsWith('aven-evaluation-') ||
      readFileSync(join(home, '.evaluation-owner'), 'utf8') !== basename(home) || !baseURL) {
    throw Error('Run the learning-offers-browser phase with a fresh evaluation home')
  }
  const endpoint = new URL(baseURL)
  if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' || !endpoint.port) {
    throw Error('The study suggestions audit needs its own loopback frontend')
  }
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  if (!fixture.learning_offers) throw Error('The dedicated learning offers fixture is required')
  const { workspace, path_id: pathId, mastery, practice } = fixture.learning_offers
  const origin = endpoint.origin
  const outside: string[] = []
  const chat = scoped('/chat', workspace)
  const inbox = scoped('/responsibilities?view=inbox&filter=offers', workspace)
  const offersPath = scoped(OFFERS, workspace)
  const objectivePath = (id: string) => scoped(`/api/mastery-paths/progress/${encodeURIComponent(pathId)}/objectives/${encodeURIComponent(id)}`, workspace)
  const practicePath = scoped(PRACTICE + practice[0].id, workspace)
  const snapshot = (api: APIRequestContext) => read<Snapshot>(api, offersPath)
  const titles = (projection: Snapshot) => projection.items.filter(item => item.status === 'available').map(item => item.title)
  const evidence = () => read<{ outbound_attempts: number; engine_turns: number }>(request, '/api/evaluation-companion')
  const capture = (target: Page, name: string) => target.screenshot({
    path: info.outputPath(name + '.png'), animations: 'disabled',
  })
  let firstMastery: Offer
  let firstPractice: Offer
  let initialPractice: Practice

  await isolate(context, origin, outside)
  expect(await read<{ instance: string }>(request, '/api/evaluation-instance')).toMatchObject({ instance: fixture.instance })

  await test.step('Opt in through the desktop Inbox and see two real due suggestions', async () => {
    await login(page, fixture.alice, chat)
    expect(await page.evaluate(() => [innerWidth, innerHeight])).toEqual([1280, 800])
    expect(await snapshot(page.request)).toMatchObject({
      phase: 'visible', preferences: { enabled: false, daily_cap: 2 }, items: [],
    })
    await expect(page.getByText(mastery[0].title, { exact: true })).toHaveCount(0)
    await page.goto(inbox)
    await expect(page.getByRole('heading', { name: 'Study suggestions', exact: true })).toBeVisible()
    const settings = page.getByRole('button', { name: 'Offer settings', exact: true })
    await settings.click()
    await page.getByRole('button', { name: 'Turn on suggestions', exact: true }).click()
    await expect(settings).toHaveAttribute('aria-expanded', 'false')
    await expect.poll(async () => titles(await snapshot(page.request))).toEqual([mastery[0].title, practice[0].title])
    const projection = await snapshot(page.request)
    firstMastery = projection.items[0]
    firstPractice = projection.items[1]
    const mainCard = card(page, firstMastery.id)
    await expect(mainCard).toContainText(firstMastery.title)
    const reason = disclosure(mainCard, 'Why this suggestion?')
    await expect.poll(() => expanded(reason)).toBe('false')
    await reason.focus()
    await page.keyboard.press('Enter')
    await expect(reason).toBeFocused()
    await expect.poll(() => expanded(reason)).toBe('true')
    await expect(mainCard.getByText(firstMastery.source_title, { exact: true })).toBeVisible()
    await capture(page, 'desktop-offer-reason')

    initialPractice = await read<Practice>(page.request, practicePath)
    expect(initialPractice).toMatchObject({ entry: { id: practice[0].id, question: practice[0].title }, state: { lapses: 2, review_count: 2 } })
    expect(await evidence()).toMatchObject({ outbound_attempts: 0, engine_turns: 0 })
  })

  const mobile = await browser.newContext({
    baseURL, viewport: { width: 360, height: 640 }, deviceScaleFactor: 2,
    isMobile: true, hasTouch: true, locale: 'en-US', colorScheme: 'dark', reducedMotion: 'reduce', serviceWorkers: 'block',
  })
  try {
    await isolate(mobile, origin, outside)
    const phone = await mobile.newPage()

    await test.step('Independently sign in on the phone and reach the same suggestions from Chat and Coworker', async () => {
      expect(await mobile.cookies()).toEqual([])
      await login(phone, fixture.alice, chat)
      expect(await phone.evaluate(() => [innerWidth, innerHeight])).toEqual([360, 640])
      const theme = phone.locator('html')
      await expect(theme).toHaveClass(/\bdark\b/)
      await expect(theme).not.toHaveClass(/\btheme-glass\b/)
      const preview = phone.getByRole('region', { name: 'Study suggestions', exact: true })
      const suggestion = card(phone, firstMastery.id)
      await expect(preview.locator('[data-learning-offer-id]')).toHaveCount(1)
      await expect(suggestion).toBeVisible()
      await expect(control(suggestion, 'Review this objective')).toBeInViewport()
      await expect(preview.getByRole('link', { name: 'All study suggestions', exact: true })).toBeInViewport()
      await expect(disclosure(suggestion, 'Manage suggestion')).toHaveCount(0)
      await expect(phone.getByRole('textbox', { name: 'How can I help you today?', exact: true })).toBeInViewport()
      await capture(phone, 'phone-chat-suggestion-warm-dark')
      await phone.getByRole('button', { name: 'Open coworker', exact: true }).click()
      const panel = phone.locator('[data-companion-dialog-owner]').getByRole('dialog')
      await panel.getByRole('link', { name: 'All study suggestions', exact: true }).click()
      await expect.poll(() => new URL(phone.url()).searchParams.get('filter')).toBe('offers')
      expect(new URL(phone.url()).searchParams.get('dt_workspace')).toBe(workspace)
      await expect(card(phone, firstMastery.id)).toBeVisible()
      await expect(card(phone, firstPractice.id)).toBeVisible()
      const filters = phone.getByRole('navigation').filter({ has: phone.getByRole('link', { name: 'Offers', exact: true }) })
      const bounds = await filters.getByRole('link').evaluateAll(links => links.map(link => {
        const { top, width, height } = link.getBoundingClientRect()
        return { top, width, height }
      }))
      expect(bounds).toHaveLength(4)
      expect(new Set(bounds.map(({ top }) => Math.round(top))).size).toBe(1)
      expect(bounds.every(({ width, height }) => width >= 44 && height >= 44)).toBe(true)
      expect(await phone.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(361)
      await capture(phone, 'phone-inbox-offers')
      for (const width of [320, 390]) {
        await phone.setViewportSize({ width, height: 640 })
        const layout = await filters.evaluate(nav => ({
          fits: nav.scrollWidth <= nav.clientWidth + 1,
          targets: Array.from(nav.querySelectorAll('a'), link => {
            const { width, height } = link.getBoundingClientRect()
            return width >= 44 && height >= 44
          }),
        }))
        expect(layout.fits && layout.targets.every(Boolean)).toBe(true)
        await capture(phone, `phone-inbox-offers-${width}`)
      }
      await phone.setViewportSize({ width: 360, height: 640 })
      const oldFont = await phone.evaluate(() => {
        const previous = document.documentElement.style.fontSize
        document.documentElement.style.fontSize = '200%'
        return previous
      })
      try {
        expect(await filters.evaluate(nav => nav.scrollWidth <= nav.clientWidth + 1)).toBe(true)
        await capture(phone, 'phone-inbox-offers-large-text')
      } finally {
        await phone.evaluate(previous => { document.documentElement.style.fontSize = previous }, oldFont)
      }
    })

    await test.step('Open the exact Mastery objective and Practice question without writing learning evidence', async () => {
      await page.bringToFront()
      const waitForReport = page.waitForResponse(response =>
        new URL(response.url()).pathname === new URL(objectivePath(mastery[0].id), origin).pathname && response.status() === 200)
      await control(card(page, firstMastery.id), 'Review this objective').click()
      await expect.poll(() => new URL(page.url()).pathname).toBe('/learning/mastery/' + pathId)
      expect(new URL(page.url()).searchParams.get('objective')).toBe(mastery[0].id)
      expect(new URL(page.url()).searchParams.get('dt_workspace')).toBe(workspace)
      const report = await (await waitForReport).json() as Objective
      expect(report.objective).toMatchObject({ id: mastery[0].id, name: mastery[0].title, evidence_count: 1 })
      const selected = page.getByRole('button', { name: new RegExp(mastery[0].title), pressed: true })
      await expect(selected).toBeFocused()
      await expect(page.getByText(fixture.learning_offers.path_title, { exact: true }).first()).toBeVisible()
      await capture(page, 'desktop-mastery-objective')

      await phone.bringToFront()
      await phone.reload()
      await expect(card(phone, firstPractice.id)).toBeVisible()
      await expect(card(phone, firstMastery.id)).toHaveCount(0)
      const practiceAction = control(card(phone, firstPractice.id), 'Practice this mistake')
      expect((await practiceAction.boundingBox())?.height).toBeGreaterThanOrEqual(44)
      await practiceAction.tap()
      await expect.poll(() => new URL(phone.url()).pathname).toBe('/learning/practice')
      expect(new URL(phone.url()).searchParams.get('question')).toBe(String(practice[0].id))
      expect(new URL(phone.url()).searchParams.get('dt_workspace')).toBe(workspace)
      await expect(phone.getByText(practice[0].title, { exact: true })).toBeVisible()
      await expect(phone.getByRole('button', { name: 'Check and reveal answer', exact: true })).toBeVisible()
      await capture(phone, 'phone-practice-question')
      expect(await read<Practice>(phone.request, practicePath)).toMatchObject(initialPractice)
      expect(await evidence()).toMatchObject({ outbound_attempts: 0, engine_turns: 0 })
      await expect.poll(async () => titles(await snapshot(page.request))).toEqual([])
    })

    await test.step('Carry a correction and its Undo between the two signed-in browsers', async () => {
      await page.bringToFront()
      await page.goto(inbox)
      await page.getByRole('button', { name: 'Offer settings', exact: true }).click()
      await page.getByRole('combobox', { name: /daily.*(?:cap|limit)|suggestions per day/i }).selectOption('3')
      await page.getByRole('button', { name: 'Save preferences', exact: true }).click()
      await expect(page.getByRole('button', { name: 'Offer settings', exact: true })).toHaveAttribute('aria-expanded', 'false')
      await expect.poll(async () => titles(await snapshot(page.request))).toEqual([mastery[1].title])
      const extra = (await snapshot(page.request)).items[0]
      await disclosure(card(page, extra.id), 'Manage suggestion').click()
      await control(card(page, extra.id), 'I already know this').click()
      await expect.poll(async () => titles(await snapshot(page.request))).toEqual([])

      await phone.bringToFront()
      let slowHistoryReads = 0
      await phone.route(url =>
        url.pathname === OFFERS && url.searchParams.get('dt_workspace') === workspace &&
        url.searchParams.get('summary') !== 'true',
      async route => {
        slowHistoryReads += 1
        const response = await route.fetch({ maxRedirects: 0 })
        await new Promise(resolve => setTimeout(resolve, 9_000))
        await route.fulfill({ response })
      }, { times: 1 })
      await phone.goto(inbox)
      const history = phone.getByRole('region', { name: 'Offer history', exact: true })
      await expect(history).toContainText(extra.title)
      expect(slowHistoryReads).toBe(1)
      expect((await snapshot(phone.request)).history).toContainEqual(expect.objectContaining({
        offer_id: extra.id, status: 'corrected', reason: 'already_know', title: extra.title,
      }))
      await history.getByRole('button', { name: 'Undo', exact: true }).tap()
      await expect.poll(async () => titles(await snapshot(page.request))).toEqual([extra.title])
      await page.bringToFront()
      await page.reload()
      await expect(card(page, extra.id)).toBeVisible()
      await disclosure(card(page, extra.id), 'Manage suggestion').click()
      await control(card(page, extra.id), 'Snooze for one hour').click()
      await expect.poll(async () => titles(await snapshot(phone.request))).toEqual([])
      const snoozed = (await snapshot(phone.request)).items.find(item => item.id === extra.id)
      expect(snoozed).toMatchObject({ status: 'snoozed', wake_at: expect.any(Number) })
      expect(snoozed?.wake_at ?? 0).toBeGreaterThan(Math.floor(Date.now() / 1000))
      await phone.bringToFront()
      await phone.reload()
      await expect(phone.getByRole('region', { name: 'Offer history', exact: true })).toContainText(extra.title)
      const report = await read<Objective>(phone.request, objectivePath(mastery[1].id))
      expect(report.objective).toMatchObject({ id: mastery[1].id, evidence_count: 1, mastery_source: '' })
    })

    await test.step('Recheck a removed source before exposing it on the other device', async () => {
      const path = scoped('/api/mastery-paths/progress/' + encodeURIComponent(pathId), workspace)
      const removed = await page.request.delete(path, { maxRedirects: 0 })
      expect(removed.status()).toBe(200)
      expect(await removed.json()).toEqual({ status: 'ok' })
      const projection = await snapshot(phone.request)
      expect(projection.items).toEqual([])
      expect(projection.history.some(item => item.title === mastery[1].title)).toBe(false)
      await phone.reload()
      await expect(phone.getByRole('heading', { name: 'Study suggestions', exact: true })).toBeVisible()
      await expect(phone.getByText(mastery[1].title, { exact: true })).toHaveCount(0)
    })

    await test.step('Cleanly deny another workspace and another signed-in account', async () => {
      const otherWorkspace = await phone.request.get(scoped(OFFERS, fixture.workspaces[1]))
      expect([200, 403, 404]).toContain(otherWorkspace.status())
      const otherBody = await otherWorkspace.text()
      expect(otherBody).not.toContain(mastery[0].title)
      expect(otherBody).not.toContain(firstMastery.id)
      if (otherWorkspace.ok()) {
        expect(JSON.parse(otherBody)).toMatchObject({ items: [], history: [] })
      }

      const foreign = await browser.newContext({ baseURL, locale: 'en-US', serviceWorkers: 'block' })
      try {
        await isolate(foreign, origin, outside)
        const stranger = await foreign.newPage()
        await login(stranger, fixture.bob, '/chat')
        const foreignProjection = await stranger.request.get(offersPath, { maxRedirects: 0 })
        expect([403, 404]).toContain(foreignProjection.status())
        expect(await foreignProjection.text()).not.toContain(firstMastery.id)
        const foreignAction = await stranger.request.post(scoped(`${OFFERS}/${firstPractice.id}/action`, workspace), {
          data: { action: 'dismiss', version: firstPractice.version }, maxRedirects: 0,
        })
        expect([403, 404]).toContain(foreignAction.status())
        expect(await foreignAction.text()).not.toContain(firstPractice.title)
      } finally {
        await foreign.close()
      }
    })
  } finally {
    await mobile.close()
  }

  expect(await evidence()).toMatchObject({ outbound_attempts: 0, engine_turns: 0 })
  expect(outside).toEqual([])
})
