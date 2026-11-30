import { expect as baseExpect, test, type APIRequestContext, type BrowserContext, type Page } from '@playwright/test'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'

type Account = { username: string; password: string; uid: string }
type Fixture = {
  instance: string
  alice: Account
  workspaces: string[]
  offer_review: true
  native_check: boolean
  native_check_layout: boolean
  learning_offers: { workspace: string; practice: { id: number; title: string }[] }
}
type Offer = { id: string; kind: 'mastery' | 'practice'; title: string; version: number; status: string }
type Brief = { source_revision: string; title: string; criteria: string[] }
type Review = { id: string; revision: number; status: string; title: string }
type Evidence = {
  outbound_attempts: number; engine_turns: number; ready_reviews: number; review_count: number; review_stages: string[]
}
type Outcome = {
  state: 'pending' | 'recorded' | 'refused'; refusal: string | null; rating: string; correct: boolean | null
  self_report: boolean; native_due_at: number | null; preceded_by_native: boolean
}
type Guided = {
  phase: string; version: number; binding: string; remind: boolean; scheduled_at: number | null
  question: string | null; title: string | null; source_title: string | null; source_label: string | null
  source_href: string | null; hint: string | null; answer: string | null; reference: string | null
  check: { kind: 'objective' | 'prose'; options: Record<string, string> | null; multi: boolean } | null
  outcome: Outcome | null; notice: { state: string } | null
}
type Practice = {
  state: { review_count: number; version: number; last_review: { origin?: { kind: string; aid: string; reference_access: string; delay_s: number } | null; self_report: boolean } | null }
}

// X2 (FIRST_SLICE.md 3.2): journey steps 4 to 9 on a phone with native checks and visible notices.
// The synthetic clock advances the ledger. Both widths cover the real stored question and comparison (AC-80).
const expect = baseExpect.configure({ timeout: 30_000 })
const REVIEWS = '/api/study-reviews'
const QUESTION = 'Which gas is released during photosynthesis?'
const RECALL = 'What gas do plants release during photosynthesis?'
const WIDTH = 412
const NARROW = 320
const CAPTION = 'Last review: Check after guided review · no hints in the check · 12 h after scheduling'
const LONG_CODE = 'photosynthesisPracticeQuestionWithAnUnbrokenLayoutTestIdentifier'

function scoped(path: string, workspace: string) {
  return path + (path.includes('?') ? '&' : '?') + 'dt_workspace=' + encodeURIComponent(workspace)
}

async function read<T>(api: APIRequestContext, path: string): Promise<T> {
  const response = await api.get(path, { maxRedirects: 0 })
  expect(response.status(), path).toBe(200)
  return response.json()
}

async function login(page: Page, account: Account, next: string) {
  expect(await page.context().cookies()).toEqual([])
  const confirmation = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/auth/login' && response.request().method() === 'POST',
  { timeout: 90_000 })
  await page.goto('/login?next=' + encodeURIComponent(next), { waitUntil: 'domcontentloaded' })
  await page.getByLabel('Email or username').fill(account.username)
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  expect((await confirmation).status()).toBe(200)
  await expect(page).not.toHaveURL(/\/login/)
  expect(await read<{ user_id: string }>(page.request, '/api/auth/status')).toMatchObject({ user_id: account.uid })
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

/** No horizontal scroll at the current width, and every listed control at least 44 px each way. */
async function fits(page: Page, width: number, controls: ReturnType<Page['locator']>[]) {
  const [inner, client, scroll] = await page.evaluate(() => [
    innerWidth, document.documentElement.clientWidth, document.documentElement.scrollWidth,
  ])
  expect(inner).toBe(width)
  expect(scroll, 'no horizontal scroll').toBeLessThanOrEqual(client)
  for (const control of controls) {
    expect(await control.count(), 'a control to measure').toBeGreaterThan(0)
    for (const box of await Promise.all((await control.all()).map(item => item.boundingBox()))) {
      expect(box, 'a visible control').not.toBeNull()
      expect(box!.height).toBeGreaterThanOrEqual(44)
      expect(box!.width).toBeGreaterThanOrEqual(44)
      expect(box!.x).toBeGreaterThanOrEqual(-0.5)
      expect(box!.x + box!.width).toBeLessThanOrEqual(width + 0.5)
    }
  }
}

/** The same controls at 320 px, then back to the phone width. */
async function narrow(page: Page, controls: ReturnType<Page['locator']>[]) {
  await page.setViewportSize({ width: NARROW, height: 915 })
  try {
    await fits(page, NARROW, controls)
  } finally {
    await page.setViewportSize({ width: WIDTH, height: 915 })
  }
}

/** A non-control element (a status chip, a message line) sits inside the screen at the current width. */
async function inside(page: Page, width: number, element: ReturnType<Page['locator']>) {
  const box = await element.boundingBox()
  expect(box, 'a visible element').not.toBeNull()
  expect(box!.x).toBeGreaterThanOrEqual(-0.5)
  expect(box!.x + box!.width).toBeLessThanOrEqual(width + 0.5)
  expect((await page.evaluate(() => document.documentElement.scrollWidth)), 'no horizontal scroll').toBeLessThanOrEqual(width)
}

async function fitsPrompt(
  page: Page, heading: ReturnType<Page['locator']>, controls: ReturnType<Page['locator']>[],
) {
  const formula = heading.locator('.katex')
  const literal = heading.locator('code', { hasText: LONG_CODE })
  await expect(heading.getByText('whole prompt', { exact: true })).toBeVisible()
  await expect(literal).toBeVisible()
  await expect(formula).toBeVisible()
  await fits(page, WIDTH, controls)
  await inside(page, WIDTH, formula)
  await page.setViewportSize({ width: NARROW, height: 915 })
  try {
    await fits(page, NARROW, controls)
    await inside(page, NARROW, heading)
    await inside(page, NARROW, formula)
    await inside(page, NARROW, literal)
    const [client, scroll] = await heading.locator('.md-renderer').evaluate(el => [el.clientWidth, el.scrollWidth])
    expect(scroll, 'the long literal wraps inside the question column').toBeLessThanOrEqual(client)
  } finally {
    await page.setViewportSize({ width: WIDTH, height: 915 })
  }
}

test.use({ locale: 'en-US', serviceWorkers: 'block' })

test('journey steps 4 to 9: schedule, due notice, objective check, Practice record and caption on a 412 px phone', async ({
  baseURL, browser, request,
}, info) => {
  const canonical = info.project.name === 'canonical-study-review-browser'
  const seconds = Number(process.env.DEEPTUTOR_EVAL_NATIVE_CHECK_BROWSER_TIMEOUT_SECONDS ?? 360)
  if (!Number.isSafeInteger(seconds) || seconds <= 0) throw Error('The native check browser timeout must be a positive number of seconds')
  test.setTimeout(seconds * 1000)
  const home = process.env.DEEPTUTOR_HOME
  if (!home || !basename(home).startsWith('aven-evaluation-') ||
      readFileSync(join(home, '.evaluation-owner'), 'utf8') !== basename(home) || !baseURL) {
    throw Error('Run the native-check-browser phase with a fresh evaluation home')
  }
  const endpoint = new URL(baseURL)
  if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' || !endpoint.port) {
    throw Error('The native check audit requires its own loopback frontend')
  }
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  if (!fixture.offer_review || !fixture.native_check || !fixture.native_check_layout) {
    throw Error('The native check layout fixture is required')
  }
  const { workspace, practice } = fixture.learning_offers
  const entry = practice[0]
  const origin = endpoint.origin
  const outside: string[] = []
  const observe = () => read<Evidence>(request, '/api/evaluation-companion')
  const capture = (target: Page, name: string) => target.screenshot({ path: info.outputPath(name + '.png'), animations: 'disabled' })
  const practicePath = scoped(`/api/question-notebook/practice/questions/${entry.id}`, workspace)
  const inbox = scoped('/responsibilities?view=inbox&filter=results', workspace)
  const chat = scoped('/chat', workspace)

  expect(await read<{ instance: string }>(request, '/api/evaluation-instance')).toMatchObject({ instance: fixture.instance })
  const mobile = await browser.newContext({
    baseURL, viewport: { width: WIDTH, height: 915 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    locale: 'en-US', timezoneId: 'Europe/London', reducedMotion: 'reduce', serviceWorkers: 'block',
  })
  const desktop = canonical ? await browser.newContext({ baseURL, locale: 'en-US', serviceWorkers: 'block' }) : null
  try {
    await isolate(mobile, origin, outside)
    if (desktop) await isolate(desktop, origin, outside)
    const phone = await mobile.newPage()
    const laptop = await desktop?.newPage()
    const live = phone.locator('[data-guided-review-phase] [role="status"][aria-live="polite"]')
    const guidedPath = (review: Review) => scoped(`${REVIEWS}/${review.id}/guided?revision=${review.revision}`, workspace)
    let review!: Review

    await test.step('Prepare one private practice review (journey steps 1 to 3, over the API)', async () => {
      await login(phone, fixture.alice, chat)
      const api = phone.request
      const view = await read<{ preferences: Record<string, unknown> }>(api, scoped('/api/learning-offers', workspace))
      const enabled = await api.put(scoped('/api/learning-offers/preferences', workspace), {
        data: { ...view.preferences, enabled: true },
      })
      expect(enabled.status()).toBe(200)
      let offer: Offer | undefined
      await expect.poll(async () => {
        offer = (await read<{ items: Offer[] }>(api, scoped('/api/learning-offers', workspace))).items.find(item => item.kind === 'practice')
        return offer?.title ?? ''
      }).toMatch(/^Which gas is released during photosynthesis\?/)
      const brief = await read<Brief>(api, scoped(`${REVIEWS}/offers/${offer!.id}?version=${offer!.version}`, workspace))
      const admission = scoped(`${REVIEWS}/offers/${offer!.id}`, workspace)
      const data = {
        offer_version: offer!.version, source_revision: brief.source_revision,
        command_id: crypto.randomUUID(), title: brief.title, criteria: brief.criteria,
      }
      const admitted = await api.post(admission, { data })
      expect(admitted.status()).toBe(201)
      review = await admitted.json()
      await expect.poll(async () => (await observe()).ready_reviews).toBe(1)
      expect(await observe()).toMatchObject({ engine_turns: 0, outbound_attempts: 0, review_count: 1 })
      if (laptop) {
        await login(laptop, fixture.alice, inbox)
        const replay = await laptop.request.post(admission, { data })
        expect([200, 201]).toContain(replay.status())
        expect(await replay.json()).toMatchObject({ id: review.id, revision: review.revision })
        const changed = await laptop.request.post(admission, { data: { ...data, title: 'Different title' } })
        expect(changed.status()).toBe(409)
      }
    })

    if (desktop && laptop) {
      await test.step('Open the exact Practice review through Inbox and Continue after reconnect', async () => {
        const detail = scoped(`${REVIEWS}/${review.id}?revision=${review.revision}`, workspace)
        const opened = scoped(`/responsibilities?study_review=${review.id}&revision=${review.revision}`, workspace)
        const result = await read<Review & { result: object }>(phone.request, detail)
        const digest = createHash('sha256').update(JSON.stringify(result.result)).digest('hex')
        const card = laptop.locator(`[data-study-review-id="${review.id}"]`)
        await expect(card).toHaveAttribute('data-study-review-revision', String(review.revision))
        await card.getByRole('link', { name: 'Open review', exact: true }).click()
        await expect(laptop).toHaveURL(new URL(opened, origin).href)
        await desktop.setOffline(true)
        try {
          const offline = await laptop.reload().then(() => false, () => true)
          expect(offline).toBe(true)
        } finally {
          await desktop.setOffline(false)
        }
        await laptop.goto(chat)
        const continued = laptop.getByRole('region', { name: 'Continue', exact: true })
          .getByRole('link', { name: 'Open review — ' + review.title, exact: true })
        await continued.click()
        await expect(laptop).toHaveURL(new URL(opened, origin).href)
        const reopened = await read<typeof result>(laptop.request, detail)
        expect(reopened).toEqual(result)
        expect(createHash('sha256').update(JSON.stringify(reopened.result)).digest('hex')).toBe(digest)

        const denied = await laptop.request.get(detail.replace(
          /dt_workspace=[^&]*/, 'dt_workspace=' + encodeURIComponent(fixture.workspaces[1]),
        ), { maxRedirects: 0 })
        expect([403, 404]).toContain(denied.status())
        expect(await denied.text()).not.toContain(review.title)
      })
    }

    const before = (await read<Practice>(phone.request, practicePath)).state
    expect(before).toMatchObject({ review_count: 2, last_review: { origin: null } })

    await test.step('Step 4: read the long question and comparison before scheduling the Practice check', async () => {
      await phone.goto(scoped(`/responsibilities?study_review=${review.id}&revision=${review.revision}`, workspace))
      await phone.getByRole('link', { name: 'Start guided review', exact: true }).tap()
      const question = phone.locator('[data-guided-review-phase="question"]')
      const comparison = phone.locator('[data-guided-review-phase="comparison"]')
      const earlierPrompt = (section: typeof question) => section.getByRole('heading', { name: /^What gas do plants release/, level: 2 })
      await expect(earlierPrompt(question)).toBeFocused()
      await fitsPrompt(phone, earlierPrompt(question), [question.getByRole('link'), question.getByRole('textbox'), question.getByRole('button')])
      await phone.getByRole('textbox', { name: 'Your response', exact: true }).fill('I think plants release oxygen. ' + LONG_CODE)
      await phone.getByRole('button', { name: 'Compare my answer', exact: true }).tap()
      await expect(comparison).toBeVisible()
      await expect(comparison.locator('strong', { hasText: /^Oxygen$/ })).toBeVisible()
      await fitsPrompt(phone, earlierPrompt(comparison), [comparison.getByRole('link'), comparison.getByRole('button')])
      await phone.getByRole('button', { name: 'Next question', exact: true }).tap()
      await expect(question).toBeVisible()
      await phone.getByRole('textbox', { name: 'Your response', exact: true }).fill('I think plants release oxygen.')
      await phone.getByRole('button', { name: 'Compare my answer', exact: true }).tap()
      await expect(comparison).toBeVisible()
      expect(await read<Guided>(phone.request, guidedPath(review))).toMatchObject({ binding: 'practice', phase: 'comparison' })
      // The last comparison shows the schedule step directly: its primary button is Schedule check.
      await fits(phone, WIDTH, [phone.getByRole('button', { name: 'Schedule check', exact: true })])
      await narrow(phone, [phone.getByRole('button', { name: 'Schedule check', exact: true })])
    })

    await test.step('Step 5: schedule the check with the reminder on, in hours that cover the whole day', async () => {
      await expect(phone.getByText(/Your check is the original Practice question, with no hints in the check/)).toBeVisible()
      // The default reminder hours, in the learner's time zone, before any change.
      const remind = phone.getByRole('checkbox', { name: 'Remind me in AVEN (08:00–21:00, Europe/London)', exact: true })
      await expect(remind).toBeVisible()
      await remind.check()
      await phone.getByRole('button', { name: 'Change hours', exact: true }).tap()
      // The audit runs at any wall-clock time, so the window covers the day: the notice is never deferred.
      const from = phone.getByRole('combobox', { name: /^From/ })
      const until = phone.getByRole('combobox', { name: /^Until/ })
      await from.selectOption({ value: '0' })
      await until.selectOption({ value: '1440' })
      const controls = [
        phone.locator('[data-guided-review-phase="comparison"]').getByRole('link'),
        phone.locator('label').filter({ has: phone.getByRole('checkbox', { name: /^Remind me in AVEN/ }) }),
        phone.getByRole('button', { name: 'Schedule check', exact: true }),
        phone.getByRole('button', { name: 'Change hours', exact: true }), from, until,
      ]
      await fits(phone, WIDTH, controls)
      await narrow(phone, controls)
      await capture(phone, 'phone-native-check-schedule')
      await phone.getByRole('button', { name: 'Schedule check', exact: true }).tap()
      const scheduledView = phone.locator('[data-guided-review-phase="scheduled"]')
      await expect(scheduledView).toBeVisible()
      await expect(live).toHaveText(/^Check scheduled for /)
      const scheduledControls = [scheduledView.getByRole('link'), scheduledView.getByRole('button')]
      await fits(phone, WIDTH, scheduledControls)
      await narrow(phone, scheduledControls)
      const scheduled = await read<Guided>(phone.request, guidedPath(review))
      expect(scheduled).toMatchObject({ phase: 'scheduled', remind: true, question: null, answer: null, reference: null })
      expect(scheduled.notice).toMatchObject({ state: expect.stringMatching(/^(pending|deferred)$/) })
    })

    await test.step('Step 6: on the synthetic clock the notice becomes available; Inbox and Continue list the due check', async () => {
      // The test process owns this fresh evaluation home: this marker advances the guided ledger's clock only.
      writeFileSync(join(home, 'guided-review-clock-advanced'), '', { flag: 'wx' })
      await expect.poll(async () => (await read<{ count: number }>(phone.request, scoped(`${REVIEWS}/notices`, workspace))).count).toBe(1)
      // The notice is available, not yet acknowledged; opening the check acknowledges it (AC-1, step 7).
      expect((await read<Guided>(phone.request, guidedPath(review))).notice).toMatchObject({ state: 'available' })
      await phone.goto(inbox)
      await expect(phone.getByRole('heading', { name: 'Due checks (1)' })).toBeVisible()
      // The review-only Inbox has its own Ready filter.
      await expect(phone.getByRole('link', { name: 'Ready', exact: true })).toHaveCount(canonical ? 1 : 0)
      const due = phone.getByRole('region', { name: 'Due checks (1)' })
      await expect(due.getByText(/^Check from guided review · scheduled .* · due since /)).toBeVisible()
      await expect(due).not.toContainText(QUESTION)
      await expect(due).not.toContainText(review.title)
      const controls = [
        due.getByRole('link', { name: 'Open', exact: true }),
        due.getByRole('button', { name: 'Not now', exact: true }),
        due.getByRole('button', { name: 'Stop reminders', exact: true }),
      ]
      await fits(phone, WIDTH, controls)
      await capture(phone, 'phone-native-check-due-checks')
      // The same section fits a 320 px screen with no horizontal scroll (AC-13, AC-46).
      await narrow(phone, controls)

      // The failure line: an aborted acknowledge leaves the row, says so in text, and fits at 320 px.
      const noticeAction = (url: URL) => /\/notices\/[^/]+\/(acknowledge|stop)$/.test(url.pathname)
      await phone.setViewportSize({ width: NARROW, height: 915 })
      await phone.route(noticeAction, route => route.request().method() === 'POST' ? route.abort('failed') : route.fallback())
      await due.getByRole('button', { name: 'Not now', exact: true }).tap()
      const failure = due.getByText('AVEN couldn’t update that reminder. Nothing changed.', { exact: true })
      await expect(failure).toBeVisible()
      await expect(phone.getByRole('heading', { name: 'Due checks (1)' })).toBeVisible()
      await inside(phone, NARROW, failure)
      await fits(phone, NARROW, controls)
      await capture(phone, 'phone-native-check-due-checks-failed-320')
      await phone.unroute(noticeAction)

      // The empty-state confirmation: with the answer stubbed (the server keeps the notice for the real Open below),
      // each action removes the only row, focus lands on the confirmation line, and it fits at 320 px.
      await phone.route(noticeAction, route => route.request().method() === 'POST'
        ? route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ state: 'acknowledged' }) })
        : route.fallback())
      for (const [button, confirmation] of [['Not now', 'Reminder dismissed'], ['Stop reminders', 'Reminders stopped']]) {
        await phone.goto(inbox)
        await phone.getByRole('region', { name: 'Due checks (1)' }).getByRole('button', { name: button, exact: true }).tap()
        const emptied = phone.locator('p:not(.sr-only)', { hasText: confirmation })
        await expect(emptied).toBeVisible()
        await expect(emptied).toBeFocused()
        await expect(phone.getByRole('heading', { name: /^Due checks/ })).toHaveCount(0)
        await inside(phone, NARROW, emptied)
        await fits(phone, NARROW, [])
      }
      await capture(phone, 'phone-native-check-due-checks-empty-320')
      await phone.unroute(noticeAction)
      await phone.setViewportSize({ width: WIDTH, height: 915 })
      expect((await read<{ count: number }>(phone.request, scoped(`${REVIEWS}/notices`, workspace))).count).toBe(1)

      const nativeAvailability = (url: URL) => url.pathname === '/api/responsibilities/v1/availability'
      await phone.route(nativeAvailability, route => route.fulfill({ status: 404, json: { detail: 'not_found' } }))
      await phone.setViewportSize({ width: NARROW, height: 915 })
      try {
        // Simulate an unavailable tracking store while using the same real study-review API and notice.
        await phone.goto(inbox)
        const ready = phone.getByRole('link', { name: 'Ready', exact: true })
        await expect(ready).toHaveAttribute('aria-current', 'page')
        const fallback = phone.getByRole('region', { name: 'Due checks (1)' })
        await expect(fallback.getByText(/^Check from guided review · scheduled .* · due since /)).toBeVisible()
        await fits(phone, NARROW, [ready, fallback.getByRole('link'), fallback.getByRole('button')])
        await capture(phone, 'phone-review-only-inbox-ready-320')
      } finally {
        await phone.unroute(nativeAvailability)
        await phone.setViewportSize({ width: WIDTH, height: 915 })
      }

      await phone.goto(chat)
      const work = phone.getByRole('region', { name: 'Continue', exact: true })
      const start = work.getByRole('link', { name: 'Start later check', exact: true })
      await expect(start).toBeVisible()
      const chip = work.getByText('Check due', { exact: true })
      await expect(chip).toBeVisible()
      await expect(work).not.toContainText(review.title)
      await expect(work).not.toContainText(QUESTION)
      await fits(phone, WIDTH, [start])
      await inside(phone, WIDTH, chip)
      await phone.setViewportSize({ width: NARROW, height: 915 })
      try {
        await fits(phone, NARROW, [start])
        await inside(phone, NARROW, chip)
        await inside(phone, NARROW, work)
      } finally {
        await phone.setViewportSize({ width: WIDTH, height: 915 })
      }
    })

    await test.step('Step 7: open the check; only the Practice question and its options, no cue', async () => {
      await phone.goto(inbox)
      const requested = phone.waitForResponse(response =>
        new URL(response.url()).pathname === `${REVIEWS}/${review.id}/guided` && response.request().method() === 'GET')
      const opened = phone.waitForResponse(response =>
        new URL(response.url()).pathname === `${REVIEWS}/${review.id}/guided/open` && response.request().method() === 'POST')
      await phone.getByRole('region', { name: 'Due checks (1)' }).getByRole('link', { name: 'Open', exact: true }).tap()
      await requested
      const openReceipt = await opened
      expect(openReceipt.request().postDataJSON()).toMatchObject({ entry: 'due_checks', revision: review.revision })
      expect(openReceipt.status()).toBe(200)
      expect(await openReceipt.json()).toEqual({ counted: true })
      // The link acknowledges separately from the counting receipt, before submission (AC-1 and AC-76).
      await expect.poll(async () => (await read<Guided>(phone.request, guidedPath(review))).notice?.state).toBe('acknowledged')
      expect((await read<{ count: number }>(phone.request, scoped(`${REVIEWS}/notices`, workspace))).count).toBe(0)
      const check = phone.locator('[data-guided-review-phase="due"]')
      await expect(check.getByRole('heading', { name: 'Check after guided review', level: 1 })).toBeVisible()
      await expect(check.getByText('This is your original Practice question, with no hints in the check.')).toBeVisible()
      const dueHeading = check.getByRole('heading', { name: /^Which gas is released during photosynthesis/, level: 2 })
      await expect(dueHeading).toBeFocused()
      await expect(check.getByText(QUESTION, { exact: true })).toHaveCount(1)
      const group = check.getByRole('group', { name: 'Your answer' })
      await expect(group.getByRole('radio')).toHaveCount(2)
      await expect(group.getByText('Oxygen')).toBeVisible()
      await expect(group.getByText('Nitrogen')).toBeVisible()
      for (const absent of ['Show worked example', 'Show reference answer', 'Open coworker']) {
        await expect(phone.getByRole('button', { name: absent, exact: true })).toHaveCount(0)
      }
      await expect(phone.getByRole('link', { name: 'Open learning source', exact: true })).toHaveCount(0)
      await expect(phone.getByRole('link', { name: 'Back to saved review', exact: true })).toHaveCount(0)
      const confidence = check.getByRole('group', { name: 'How sure are you? (optional)' })
      await expect(confidence.locator('label')).toHaveText(['Skip', 'Guessing', 'Unsure', 'Fairly sure', 'Certain'])
      await expect(confidence.getByRole('radio', { name: 'Skip' })).toBeChecked()
      const dueState = await read<Guided>(phone.request, guidedPath(review))
      expect(dueState).toMatchObject({
        phase: 'due', binding: 'practice', title: null, source_title: null, source_label: null,
        question: entry.title,
        source_href: null, hint: null, answer: null, reference: null,
        check: { kind: 'objective', options: { A: 'Nitrogen', B: 'Oxygen' }, multi: false },
      })
      expect(JSON.stringify(dueState)).not.toContain(RECALL)
      await fitsPrompt(phone, dueHeading, [check.getByRole('link'), group.locator('label'), confidence.locator('label'), check.getByRole('button', { name: 'Submit check', exact: true })])
      await capture(phone, 'phone-native-check-question-only')
    })

    await test.step('Step 8: submit by keyboard; Saving to Practice, then the recorded outcome and one Practice event', async () => {
      const check = phone.locator('[data-guided-review-phase="due"]')
      await expect(check.getByRole('button', { name: 'Submit check', exact: true })).toBeDisabled()
      await check.getByRole('radio', { name: /Oxygen/ }).focus()
      await phone.keyboard.press('Space')
      await expect(check.getByRole('radio', { name: /Oxygen/ })).toBeChecked()
      const confidence = check.getByRole('group', { name: 'How sure are you? (optional)' })
      await confidence.getByRole('radio', { name: 'Fairly sure' }).focus()
      await phone.keyboard.press('Space')
      await expect(confidence.getByRole('radio', { name: 'Fairly sure' })).toBeChecked()
      await check.getByRole('button', { name: 'Submit check', exact: true }).focus()
      const posted = phone.waitForResponse(response =>
        new URL(response.url()).pathname === `${REVIEWS}/${review.id}/guided` && response.request().method() === 'POST')
      await phone.keyboard.press('Enter')
      const response = await posted
      expect(response.status()).toBe(200)
      const command = response.request().postDataJSON()
      expect(command).toMatchObject({ action: 'check', revision: review.revision, answer: 'B', confidence: 3 })
      expect(command.command_id).toMatch(/^[a-f0-9-]{36}$/)
      const checked = phone.locator('[data-guided-review-phase="checked"]')
      await expect(checked.getByRole('heading', { name: 'Check complete', level: 1 })).toBeFocused()
      await expect(checked.getByText(/^Recorded in Practice: Good\. Next due /)).toBeVisible()
      await expect(live).toHaveText(/^Recorded in Practice: Good, next due /)
      await expect(checked.getByText('Your answer was correct.')).toBeVisible()
      await expect(checked.getByRole('heading', { name: 'Reference answer' })).toBeVisible()
      await expect(checked.getByText('B. Oxygen', { exact: true })).toBeVisible()
      await expect(phone.getByRole('button', { name: 'Submit check', exact: true })).toHaveCount(0)
      await fits(phone, WIDTH, [])
      await narrow(phone, [])
      await capture(phone, 'phone-native-check-recorded')

      const outcome = (await read<Guided>(phone.request, guidedPath(review))).outcome
      expect(outcome).toMatchObject({ state: 'recorded', rating: 'good', correct: true, self_report: false, preceded_by_native: false })
      // Exactly one Practice event, with the check's provenance; replaying the command writes nothing.
      const replay = await phone.request.post(guidedPath(review), { data: command })
      expect(replay.status()).toBe(200)
      expect((await replay.json()).outcome).toMatchObject({ state: 'recorded' })
      const after = (await read<Practice>(phone.request, practicePath)).state
      expect(after.review_count).toBe(before.review_count + 1)
      expect(after.version).toBe(before.version + 1)
      expect(after.last_review).toMatchObject({
        self_report: false,
        origin: { kind: 'guided_check', aid: 'none_offered', reference_access: 'retrievable' },
      })
      expect(after.last_review!.origin!.delay_s).toBeGreaterThanOrEqual(12 * 3600)
      if (laptop) {
        const stale = await laptop.request.post(guidedPath(review), {
          data: { ...command, command_id: crypto.randomUUID() },
        })
        expect(stale.status()).toBe(409)
        expect((await read<Guided>(laptop.request, guidedPath(review))).outcome).toEqual(outcome)
        expect((await read<Practice>(laptop.request, practicePath)).state).toEqual(after)
      }
      await expect.poll(async () => (await read<{ count: number }>(phone.request, scoped(`${REVIEWS}/notices`, workspace))).count).toBe(0)
      await phone.goto(inbox)
      await expect(phone.getByRole('heading', { name: /^Due checks/ })).toHaveCount(0)
    })

    await test.step('Step 9: the Practice question view captions the last review without claiming it was unaided', async () => {
      await phone.goto(scoped(`/learning/practice?question=${entry.id}`, workspace))
      const caption = phone.getByText(CAPTION, { exact: true })
      await expect(caption).toBeVisible()
      await expect(phone.getByText(/unaided|no hints available/i)).toHaveCount(0)
      await fits(phone, WIDTH, [])
      await narrow(phone, [])
      await capture(phone, 'phone-native-check-practice-caption')
    })
    if (laptop) {
      await test.step('Withdraw the Practice source and deny the saved artifact in both browsers', async () => {
        const removed = await phone.request.delete(
          scoped(`/api/question-notebook/entries/${entry.id}`, workspace),
          { maxRedirects: 0 },
        )
        expect(removed.status()).toBe(200)
        const detail = scoped(`${REVIEWS}/${review.id}?revision=${review.revision}`, workspace)
        for (const client of [phone, laptop]) {
          expect(await read(client.request, detail)).toMatchObject({ status: 'withdrawn', result: null })
          const guided = await client.request.get(guidedPath(review), { maxRedirects: 0 })
          expect([403, 404, 410]).toContain(guided.status())
          expect(await guided.text()).not.toContain(RECALL)
        }
        await laptop.reload()
        await expect(laptop.getByText(/The source changed or was removed/)).toBeVisible()
      })
    }
  } finally {
    await desktop?.close()
    await mobile.close()
  }

  expect(await observe()).toMatchObject({ engine_turns: 0, outbound_attempts: 0, review_count: 1 })
  expect(outside).toEqual([])
})
