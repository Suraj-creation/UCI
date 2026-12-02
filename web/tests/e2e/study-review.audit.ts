import { expect as baseExpect, test, type APIRequestContext, type BrowserContext, type Page, type Request as BrowserRequest } from '@playwright/test'
import { readFileSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'

type Account = { username: string; password: string; uid: string }
type Fixture = {
  instance: string
  alice: Account
  bob: Account
  companion: { profile_id: string; model_id: string }
  study_review: { workspace: string; prompt: string; reply: string }
}
type Observations = {
  outbound_attempts: number
  engine_turns: number
  review_stages: string[]
  ready_reviews: number
}
type ReviewReceipt = { id: string; revision: number; session_id: string; status: string }
type ReviewCustody = {
  id: string; revision: number; custody: { state: string; expires_at: number }; review: ReviewReceipt | null
}
type Conversation = {
  status: string
  preferences: { workspace_id: string; llm_selection: Fixture['companion'] }
  messages: { id: number; role: string; content: string }[]
}

const expect = baseExpect.configure({ timeout: 30_000 })
const TITLE = 'Photosynthesis review'
const QUESTION = 'What energy source powers photosynthesis?'
const ANSWER = 'Light energy.'
const REVIEWS = '/api/study-reviews'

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
  // In development the signed-in route can recompile after the login response.
  await expect(page).not.toHaveURL(/\/login/, { timeout: 120_000 })
  const status = await read<{ user_id: string }>(page.context().request, '/api/auth/status')
  expect(status.user_id).toBe(account.uid)
}

type ContinueRequest = { method: string; path: string; duration: number; status?: number; failed?: string }
const continueRequests = new WeakMap<BrowserContext, ContinueRequest[]>()

async function isolateBrowser(context: BrowserContext, origin: string, outside: string[]) {
  const requests: ContinueRequest[] = []
  continueRequests.set(context, requests)
  const track = (request: BrowserRequest) => {
    const url = new URL(request.url())
    return url.origin === origin && (url.pathname === '/api/continue' || url.pathname === '/api/continue/place')
  }
  const record = (request: BrowserRequest, outcome: Pick<ContinueRequest, 'status' | 'failed'>) => {
    requests.push({ method: request.method(), path: new URL(request.url()).pathname, duration: request.timing().responseEnd, ...outcome })
    if (requests.length > 12) requests.shift()
  }
  context.on('requestfinished', async request => {
    if (track(request)) record(request, { status: (await request.response().catch(() => null))?.status() })
  })
  context.on('requestfailed', request => {
    if (track(request)) record(request, { failed: request.failure()?.errorText })
  })
  await context.route(
    url => ['http:', 'https:'].includes(url.protocol) && url.origin !== origin,
    route => {
      const url = new URL(route.request().url())
      outside.push(url.origin + url.pathname)
      return route.abort('blockedbyclient')
    },
  )
  const socketOrigin = origin.replace(/^http/, 'ws')
  await context.routeWebSocket(
    url => url.origin !== socketOrigin || !['/ws', '/_next/webpack-hmr'].includes(url.pathname),
    route => {
      const url = new URL(route.url())
      outside.push(url.origin + url.pathname)
      return route.close({ code: 1008 })
    },
  )
}

test.use({ locale: 'en-US', serviceWorkers: 'block' })

test('Continue restores Coworker and a private review across signed-in browsers', async ({
  baseURL, browser, context, page, request,
}, info) => {
  const timeoutSeconds = Number(process.env.DEEPTUTOR_EVAL_STUDY_REVIEW_BROWSER_TIMEOUT_SECONDS ?? 300)
  if (!Number.isSafeInteger(timeoutSeconds) || timeoutSeconds <= 0) {
    throw Error('The study review browser timeout must be a positive number of seconds')
  }
  test.setTimeout(timeoutSeconds * 1000)
  const home = process.env.DEEPTUTOR_HOME
  if (!home || !basename(home).startsWith('aven-evaluation-') ||
      readFileSync(join(home, '.evaluation-owner'), 'utf8') !== basename(home) || !baseURL) {
    throw Error('Run the study-review-browser phase with a fresh evaluation home')
  }
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  if (!fixture.study_review) throw Error('The dedicated study-review pilot fixture is required')
  const { workspace, prompt, reply } = fixture.study_review
  const pair = { profile_id: fixture.companion.profile_id, model_id: fixture.companion.model_id }
  const endpoint = new URL(baseURL)
  if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' || !endpoint.port) {
    throw Error('The study review audit needs its own loopback frontend')
  }
  const origin = endpoint.origin
  const outside: string[] = []
  const observe = () => read<Observations>(request, '/api/evaluation-companion')
  const chatStart = scoped('/chat', workspace)
  const capture = (target: Page, name: string) => target.screenshot({
    path: info.outputPath(name + '.png'),
    animations: 'disabled',
    style: 'nextjs-portal { display: none !important }',
  })
  let sessionId = ''
  let userId = 0
  let assistantId = 0
  let receipt: ReviewReceipt | undefined
  let commandId = ''
  let canonical = ''

  await isolateBrowser(context, origin, outside)
  const instance = await read<{ instance: string }>(request, '/api/evaluation-instance')
  expect(instance.instance).toBe(fixture.instance)
  expect(await observe()).toMatchObject({
    outbound_attempts: 0, engine_turns: 0, review_stages: [], ready_reviews: 0,
  })

  await test.step('Sign in to the seeded workspace and persist a real completed chat', async () => {
    await login(page, fixture.alice, chatStart)
    expect(await read(context.request, scoped('/api/continue', workspace))).toEqual({ items: [] })
    expect(await read(context.request, scoped(REVIEWS + '/availability', workspace)))
      .toMatchObject({ enabled: true, can_prepare: true })
    await page.getByRole('button', { name: 'Open coworker', exact: true }).click()
    const panel = page.locator('[data-companion-dialog-owner]').getByRole('dialog')
    await panel.getByLabel('Conversation model').selectOption(JSON.stringify([pair.profile_id, pair.model_id]))
    await panel.getByRole('textbox', { name: 'Message draft' }).fill(prompt)
    await panel.getByRole('button', { name: 'Send', exact: true }).click()
    await expect(page).toHaveURL(/\/chat\/[^?]+\?dt_workspace=/, { timeout: 60_000 })
    sessionId = decodeURIComponent(new URL(page.url()).pathname.split('/').at(-1) ?? '')
    expect(sessionId).not.toBe('')
    await expect(panel.getByText(reply, { exact: true })).toBeVisible()
    const conversationPath = scoped('/api/sessions/' + encodeURIComponent(sessionId), workspace)
    await expect.poll(async () => (await read<Conversation>(context.request, conversationPath)).status)
      .toBe('completed')
    const session = await read<Conversation>(context.request, conversationPath)
    expect(session.preferences).toMatchObject({ workspace_id: workspace, llm_selection: pair })
    expect(session.messages.map(({ role, content }) => ({ role, content }))).toEqual([
      { role: 'user', content: prompt }, { role: 'assistant', content: reply },
    ])
    userId = session.messages[0].id
    assistantId = session.messages[1].id
    expect(userId).toBeGreaterThan(0)
    expect(assistantId).toBeGreaterThan(userId)
    await panel.getByRole('button', { name: 'Keep my place', exact: true }).click()
    try {
      await expect(panel.getByText('Saved for your other devices.', { exact: true })).toBeVisible()
    } catch (failure) {
      await capture(page, 'desktop-place-feedback-unavailable').catch(() => undefined)
      const focused = await page.evaluate(() => document.activeElement?.tagName)
      const state = {
        path: new URL(page.url()).pathname, panels: await panel.count(), focused,
        alerts: await panel.getByRole('alert').count(),
        saveButtons: await panel.getByRole('button', { name: 'Keep my place', exact: true }).count(),
        savedLabels: await panel.getByText('Saved for your other devices.', { exact: true }).count(),
        requests: continueRequests.get(page.context()),
      }
      throw new Error(`${String(failure)}\nSaved place feedback: ${JSON.stringify(state)}`)
    }
    const deviceLink = await panel.getByRole('link', { name: 'Create device link' }).getAttribute('href')
    const next = new URL(origin + deviceLink).searchParams.get('next')
    const target = new URL(origin + next)
    expect(target.pathname).toBe('/chat/' + sessionId)
    expect(target.searchParams.get('message')).toBe(String(assistantId))
    expect(target.searchParams.get('companion')).toBe('open')
    await panel.getByRole('button', { name: 'Close coworker' }).first().click()
    await expect(page.getByText(reply, { exact: true }).first()).toBeVisible()
  })

  await test.step('Select saved messages and accept the private brief', async () => {
    await page.getByRole('button', { name: 'Prepare a review', exact: true }).first().click()
    const picker = page.getByRole('dialog', { name: 'Select messages', exact: true })
    await expect(picker).toBeVisible()
    const user = picker.getByRole('checkbox', { name: new RegExp(prompt.replace(/\?$/, '')) })
    const assistant = picker.getByRole('checkbox', { name: /Photosynthesis uses light energy/ })
    await expect(assistant).toBeChecked()
    await expect(user).not.toBeChecked()
    await user.check()
    await expect(user).toBeChecked()
    await expect(picker.getByRole('status').filter({ hasText: '2 selected' })).toBeVisible()
    await picker.getByRole('button', { name: 'Review brief', exact: true }).click()
    const brief = page.getByRole('dialog', { name: 'Review brief', exact: true })
    await expect(brief.getByText('Private to you', { exact: true })).toBeVisible()
    await expect(brief.getByText(/only you can view the saved review/i)).toBeVisible()
    await expect(brief.getByText('2 messages selected', { exact: true })).toBeVisible()
    await brief.getByLabel(/review title/i).fill(TITLE)
    await capture(page, 'private-brief')
    const confirm = brief.getByRole('button', { name: 'Prepare review', exact: true })
    const [response] = await Promise.all([
      page.waitForResponse(response => new URL(response.url()).pathname === REVIEWS && response.request().method() === 'POST', { timeout: 45_000 }),
      confirm.click(),
    ]).catch(async failure => {
      await capture(page, 'desktop-brief-admission-failure').catch(() => undefined)
      throw new Error(`${String(failure)}\nPrepare review at ${new URL(page.url()).pathname}`)
    })
    expect(response.status()).toBe(201)
    const command = response.request().postDataJSON()
    expect(command).toMatchObject({
      session_id: sessionId, branch_id: assistantId, message_ids: [userId, assistantId],
      source_revision: expect.stringMatching(/^[a-f0-9]{64}$/),
      command_id: expect.stringMatching(/^[a-f0-9-]{36}$/),
    })
    commandId = command.command_id
    receipt = await response.json() as ReviewReceipt
    expect(receipt).toMatchObject({ revision: 1, session_id: sessionId })
    expect(receipt.id).toMatch(/^[a-f0-9-]{36}$/)
    canonical = scoped('/responsibilities?study_review=' + receipt.id + '&revision=1', workspace)
    await expect(brief).toHaveCount(0)
    await expect.poll(async () => (await observe()).review_stages).toEqual(['draft', 'verifying'])
    expect((await observe()).ready_reviews).toBe(0)
  })

  await test.step('Close the desktop before release and independently observe the committed result', async () => {
    await context.close()
    expect(page.isClosed()).toBe(true)
    writeFileSync(join(home, 'study-review-release'), '', { flag: 'wx' })
    await expect.poll(async () => (await observe()).ready_reviews).toBe(1)
    expect(await observe()).toMatchObject({
      outbound_attempts: 0, engine_turns: 1, review_stages: ['draft', 'verifying', 'verified'],
    })
  })

  const phoneContext = await browser.newContext({
    baseURL, viewport: { width: 360, height: 640 }, hasTouch: true, isMobile: true,
    deviceScaleFactor: 2, locale: 'en-US', reducedMotion: 'reduce', serviceWorkers: 'block',
  })
  let savedPractice = ''
  await phoneContext.addInitScript(() => {
    // Only the text workflow is under test. Mobile browsers can lack the
    // media API entirely, independent of any connected audio accessory.
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: undefined })
  })
  try {
    await isolateBrowser(phoneContext, origin, outside)
    const phone = await phoneContext.newPage()
    phone.on('pageerror', error => console.error('Phone browser error:', error.message))
    const chat = scoped('/chat/' + encodeURIComponent(sessionId), workspace)
    await test.step('Sign in on a phone and reopen the exact conversation and review from Continue', async () => {
      expect((await phoneContext.cookies()).length).toBe(0)
      await login(phone, fixture.alice, chatStart)
      expect(await phone.evaluate(() => innerWidth)).toBe(360)
      expect(await phone.evaluate(() => typeof navigator.mediaDevices)).toBe('undefined')
      const list = phone.getByRole('region', { name: 'Continue', exact: true })
      const fromContinue = list.getByRole('link', { name: 'Open review — ' + TITLE, exact: true })
      await expect(fromContinue).toHaveAttribute('href', canonical)
      expect(await phone.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(361)
      await capture(phone, 'phone-continue')
      await fromContinue.click()
      await expect(phone).toHaveURL(origin + canonical)
      await expect(phone.getByRole('heading', { name: TITLE })).toBeVisible()
      await phone.goto(chatStart)
      const openChat = list.getByRole('link', { name: /^Open chat — / })
      const href = new URL(origin + (await openChat.getAttribute('href')))
      expect(href.pathname).toBe('/chat/' + sessionId)
      expect(href.searchParams.get('message')).toBe(String(assistantId))
      expect(href.searchParams.get('branch')).toBe(String(assistantId))
      await openChat.click()
      const panel = phone.locator('[data-companion-dialog-owner]').getByRole('dialog')
      try {
        await expect.poll(() => new URL(phone.url()).pathname).toBe(href.pathname)
        await expect(phone.locator(`[data-chat-message-id="${assistantId}"]`)).toBeAttached()
        await expect(panel.getByText(reply, { exact: true })).toBeVisible()
      } catch (error) {
        await capture(phone, 'phone-chat-return-failure')
        throw error
      }
      await expect(panel.getByRole('textbox', { name: 'Message draft' })).toHaveValue('')
      await panel.getByRole('button', { name: 'Close coworker' }).first().click()
      await expect(phone.getByText(reply, { exact: true }).first()).toBeVisible()
      const card = phone.locator(`[data-study-review-id="${receipt!.id}"]`)
      await expect(card).toHaveAttribute('data-study-review-revision', '1')
      await expect(card.getByRole('heading', { name: TITLE })).toBeVisible()
      const open = card.getByRole('link', { name: 'Open review', exact: true })
      await expect(open).toHaveAttribute('href', canonical)
      await open.click()
      await expect(phone).toHaveURL(origin + canonical)
      await expect(phone.getByRole('heading', { name: TITLE })).toBeVisible()
      expect(await phone.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(361)
      await capture(phone, 'phone-review-opening')
      await phone.getByRole('link', { name: 'Practice', exact: true }).click()
      await expect(phone.getByRole('heading', { name: 'Practice', exact: true })).toBeInViewport()
      await expect(phone.getByText(QUESTION, { exact: true })).toBeVisible()
      // Four of the five questions: the last is held back from the private result until the later check (S1, AC-10).
      await expect(phone.getByRole('button', { name: 'Show answer', exact: true })).toHaveCount(4)
      await expect(phone.getByText(ANSWER, { exact: true })).toHaveCount(0)
      await phone.getByRole('button', { name: 'Show answer', exact: true }).first().click()
      await expect(phone.getByText(ANSWER, { exact: true })).toBeVisible()
      await capture(phone, 'phone-review')
      await phone.getByRole('button', { name: 'Ask for changes', exact: true }).click()
      const correction = phone.getByRole('dialog', { name: 'Ask for changes', exact: true })
      await expect(correction.getByRole('textbox')).toBeFocused()
      await correction.getByRole('textbox').fill('Explain the light reaction in one more sentence.')
      await capture(phone, 'phone-review-correction')
      await correction.getByRole('button', { name: /close/i }).click()
      await expect(correction).toHaveCount(0)

      await phone.getByRole('button', { name: new RegExp('source message.*' + assistantId, 'i') }).last().click()
      const citation = phone.getByRole('dialog', { name: 'Source message', exact: true })
      await expect(citation).toBeVisible()
      await expect(citation.getByText(/light energy/i)).toBeVisible()
      await expect(citation.getByRole('link', { name: /open conversation/i }))
        .toHaveAttribute('href', scoped('/chat/' + encodeURIComponent(sessionId) + '?study_message=' + assistantId + '&branch=' + assistantId, workspace))
      await capture(phone, 'phone-citation')
      await citation.getByRole('button', { name: /close/i }).click()
    })

    await test.step('Inbox Ready opens the same work ID and revision', async () => {
      const inbox = scoped('/responsibilities?view=inbox&filter=results', workspace)
      await phone.getByRole('link', { name: /back to inbox/i }).click()
      await expect(phone).toHaveURL(origin + inbox)
      await expect(phone.getByRole('region', { name: 'Inbox', exact: true })
        .or(phone.getByRole('heading', { name: 'Inbox', exact: true })).first()).toBeVisible()
      await expect(phone.getByRole('button', { name: 'Results', exact: true })
        .or(phone.getByRole('link', { name: 'Ready', exact: true })).first()).toBeVisible()
      const card = phone.locator(`[data-study-review-id="${receipt!.id}"]`)
      await expect(card).toHaveAttribute('data-study-review-revision', '1')
      const open = card.getByRole('link', { name: 'Open review', exact: true })
      await expect(open).toHaveAttribute('href', canonical)
      await capture(phone, 'phone-inbox-ready')
      await open.click()
      await expect(phone).toHaveURL(origin + canonical)
      await expect(phone.getByText(QUESTION, { exact: true })).toBeVisible()
    })

    await test.step('Keep a review section on the phone and reopen it on a fresh laptop', async () => {
      const practice = phone.getByRole('heading', { name: 'Practice', exact: true })
      await practice.locator('..').getByRole('button', { name: 'Keep my place', exact: true }).click()
      await expect(phone.getByText('Saved for your other devices.', { exact: true })).toBeVisible()
      savedPractice = canonical + '&section=practice'
      const laptopContext = await browser.newContext({
        baseURL, viewport: { width: 1280, height: 800 }, locale: 'en-US', serviceWorkers: 'block',
      })
      try {
        await isolateBrowser(laptopContext, origin, outside)
        const laptop = await laptopContext.newPage()
        await login(laptop, fixture.alice, chatStart)
        const list = laptop.getByRole('region', { name: 'Continue', exact: true })
        const resume = list.getByRole('link', { name: 'Open review — ' + TITLE, exact: true })
        try {
          await expect(resume).toHaveAttribute('href', savedPractice)
        } catch (failure) {
          await capture(laptop, 'laptop-continue-unavailable').catch(() => undefined)
          const projection = await read<{ items: { kind: string; href: string }[] }>(laptopContext.request, scoped('/api/continue', workspace))
          const expectedSavedPlace = projection.items.some(item => item.kind === 'review' && item.href === savedPractice)
          throw new Error(`${String(failure)}\nContinue has expected saved place: ${expectedSavedPlace}\nRendered links: ${await list.getByRole('link').count()}\nRequests: ${JSON.stringify(continueRequests.get(laptopContext))}`)
        }
        await capture(laptop, 'laptop-continue')
        await resume.click()
        await expect(laptop).toHaveURL(origin + savedPractice)
        await expect(laptop.getByRole('heading', { name: 'Practice', exact: true })).toBeFocused()
        await expect(laptop.getByText(ANSWER, { exact: true })).toHaveCount(0)

        await laptopContext.clearCookies()
        await laptop.goto(origin + savedPractice)
        await expect(laptop).toHaveURL(/\/login\?/)
        expect(new URL(laptop.url()).searchParams.get('next')).toBe(savedPractice)
        await login(laptop, fixture.alice, savedPractice)
        await expect(laptop.getByRole('heading', { name: 'Practice', exact: true })).toBeFocused()

        await laptop.goto(chat)
        await expect(laptop.getByText(reply, { exact: true }).first()).toBeVisible()
        await laptop.getByRole('button', { name: 'Open coworker', exact: true }).click()
        const laptopPanel = laptop.locator('[data-companion-dialog-owner]').getByRole('dialog')
        const draft = laptopPanel.getByRole('textbox', { name: 'Message draft' })
        await draft.fill('A draft that belongs to this laptop')
        await phone.goto(chat)
        await phone.getByRole('button', { name: 'Open coworker', exact: true }).click()
        const phonePanel = phone.locator('[data-companion-dialog-owner]').getByRole('dialog')
        const phoneDraft = phonePanel.getByRole('textbox', { name: 'Message draft' })
        await expect(phoneDraft).toHaveValue('')
        const followUp = 'Connect the light reactions to the next step.'
        await phoneDraft.fill(followUp)
        await phonePanel.getByRole('button', { name: 'Send', exact: true }).click()
        await expect.poll(async () => (await observe()).engine_turns).toBe(2)
        await expect(laptop.locator('[data-chat-message-role="user"]').filter({ hasText: followUp })).toBeAttached()
        await expect(draft).toHaveValue('A draft that belongs to this laptop')
        await laptopPanel.getByRole('button', { name: 'Close coworker' }).first().click()
        await expect(laptop.getByText(followUp, { exact: true })).toBeVisible()
      } finally {
        await laptopContext.close()
      }
    })

    await test.step('Recheck Ready, command recovery and Continue before and after source withdrawal', async () => {
      await phone.goto(canonical)
      await expect(phone.getByRole('heading', { name: TITLE })).toBeVisible()
      await expect(phone.getByText(/^Saved review expires/)).toBeVisible()
      const reviewPath = REVIEWS + '/' + receipt!.id
      const detailPath = scoped(reviewPath + '?revision=1&include_custody=true', workspace)
      const downloadPath = scoped(reviewPath + '/download?revision=1', workspace)
      const recovery = scoped(REVIEWS + '/commands/' + commandId, workspace)
      const recent = scoped(REVIEWS + '/commands', workspace)
      const ready = scoped(REVIEWS + '?ready_only=true', workspace)
      const continuePath = scoped('/api/continue', workspace)
      const target = { id: receipt!.id, revision: 1 }
      expect(await read(phoneContext.request, recovery)).toMatchObject({ ...target, status: 'ready' })
      for (const path of [recent, ready]) {
        expect(await read(phoneContext.request, path)).toMatchObject({
          items: expect.arrayContaining([expect.objectContaining({ ...target, status: 'ready' })]),
        })
      }
      expect(await read(phoneContext.request, continuePath)).toMatchObject({
        items: expect.arrayContaining([expect.objectContaining({ ...target, href: savedPractice })]),
      })
      const live = await read<ReviewCustody>(phoneContext.request, detailPath)
      expect(live).toMatchObject({ id: receipt!.id, revision: 1, custody: { state: 'available' },
        review: { id: receipt!.id, revision: 1, status: 'ready' } })
      expect(Number.isFinite(live.custody.expires_at)).toBe(true)
      const saved = await phoneContext.request.get(downloadPath)
      expect(saved.status()).toBe(200)
      expect(saved.headers()['content-disposition']).toContain('-r1.md')
      expect(await saved.text()).toContain(QUESTION)
      await phone.getByRole('button', { name: 'Show answer', exact: true }).first().click()
      await phone.getByRole('button', { name: new RegExp('source message.*' + assistantId, 'i') }).last().click()
      const citation = phone.getByRole('dialog', { name: 'Source message' })
      await expect(citation).toBeVisible()

      const session = '/api/sessions/' + encodeURIComponent(sessionId)
      const deletion = await phoneContext.request.delete(scoped(session + '/messages/' + assistantId, workspace))
      expect(deletion.status()).toBe(200)
      expect(await deletion.json()).toMatchObject({ deleted: true })
      const surviving = await read<Conversation>(phoneContext.request, scoped(session, workspace))
      expect(surviving.messages.some(message => message.id === assistantId)).toBe(false)
      expect(surviving.messages.length).toBeGreaterThan(0)

      await expect(phone.getByText(/The source changed or was removed/)).toBeVisible()
      await expect(phone).toHaveURL(origin + canonical)
      await expect(phone.getByRole('heading', { name: 'Study review', exact: true })).toBeVisible()
      await expect(phone.getByText('Revision 1', { exact: true })).toBeVisible()
      for (const privateText of [TITLE, QUESTION, ANSWER]) {
        await expect(phone.getByText(privateText, { exact: true })).toHaveCount(0)
      }
      await expect(citation).toHaveCount(0)
      await expect(phone.getByRole('button', { name: /export markdown|keep my place|mark complete/i })).toHaveCount(0)
      await expect(phone.getByRole('link', { name: /back to conversation/i })).toHaveCount(0)
      const redacted = await phoneContext.request.get(detailPath)
      expect(redacted.status()).toBe(200)
      expect(redacted.headers()['cache-control']).toBe('private, no-store')
      expect(await redacted.json()).toEqual({ id: receipt!.id, revision: 1,
        custody: { state: 'source_withdrawn', expires_at: live.custody.expires_at }, review: null })
      expect(await read(phoneContext.request, recovery)).toMatchObject({
        ...target, status: 'withdrawn', source_title: '',
      })
      for (const path of [recent, ready, continuePath]) {
        const { items } = await read<{ items: (ReviewReceipt & { href?: string })[] }>(
          phoneContext.request, path,
        )
        const withdrawn = items.find(item => item.id === target.id)
        expect(withdrawn).toMatchObject({ ...target, status: 'withdrawn', source_title: '' })
        if (path === continuePath) expect(withdrawn?.href).toBe(canonical)
      }
      const denied = await phoneContext.request.get(downloadPath)
      expect(denied.status()).toBe(404)
      expect(denied.headers()['cache-control']).toBe('private, no-store')
      expect(await denied.json()).toEqual({ detail: 'This review is unavailable.' })
      await capture(phone, 'phone-review-source-withdrawn')
    })
  } finally {
    await phoneContext.close()
  }

  const outsider = await browser.newContext({ baseURL, locale: 'en-US', serviceWorkers: 'block' })
  try {
    await isolateBrowser(outsider, origin, outside)
    await test.step('An independently signed-in outsider cannot read the review', async () => {
      const other = await outsider.newPage()
      await login(other, fixture.bob, '/chat')
      const detailPath = scoped(REVIEWS + '/' + receipt!.id + '?revision=1', workspace)
      const response = await outsider.request.get(detailPath, { maxRedirects: 0 })
      expect(response.status()).toBe(404)
      expect(await response.text()).not.toContain(TITLE)
      const resumeList = await outsider.request.get(scoped('/api/continue', workspace), { maxRedirects: 0 })
      expect(resumeList.status()).toBe(404)
      expect(await resumeList.text()).not.toContain(TITLE)
      const otherWorkspace = await read<{ items: { id: string }[] }>(outsider.request, scoped('/api/continue', ''))
      expect(otherWorkspace.items.map(item => item.id)).not.toContain(receipt!.id)
      await other.goto(canonical, { waitUntil: 'domcontentloaded' })
      await expect(other.getByText('This review is unavailable.', { exact: true })).toBeVisible()
      await expect(other.getByText(TITLE, { exact: true })).toHaveCount(0)
      await expect(other.getByText(QUESTION, { exact: true })).toHaveCount(0)
    })
  } finally {
    await outsider.close()
  }
  expect(outside).toEqual([])
  expect((await observe()).outbound_attempts).toBe(0)
})
