import { expect as baseExpect, test, type APIRequestContext, type BrowserContext, type Page, type Request } from '@playwright/test'
import { readFileSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'

type Account = { username: string; password: string; uid: string }
type Kind = 'mastery' | 'practice'
type Fixture = {
  instance: string
  alice: Account
  bob: Account
  workspaces: string[]
  offer_review: true
  learning_offers: {
    workspace: string
    path_id: string
    mastery: { id: string; title: string }[]
    practice: { id: number; title: string }[]
  }
}
type Offer = { id: string; kind: Kind; title: string; version: number; status: string }
type Brief = {
  offer_id: string; offer_version: number; source_kind: Kind; source_title: string; source_label: string
  source_revision: string; source_href: string; title: string; criteria: string[]
}
type Review = {
  id: string; revision: number; status: string; title: string; session_id: null
  source_kind: Kind; source_href: string; source_revision: string
  result: { recap: { text: string; citations: { message_id: number; quote: string }[] }[]; questions: unknown[] } | null
}
type Evidence = {
  outbound_attempts: number; engine_turns: number; ready_reviews: number; review_count: number; review_stages: string[]
}
type Practice = { state: { review_count: number; version: number; lapses: number } }
type Mastery = { objective: { id: string; evidence_count: number; mastery_source: string; attempts: unknown[]; evidence: unknown[] } }
type Guided = {
  phase: 'question' | 'comparison' | 'scheduled' | 'due' | 'checked' | 'finished'
  version: number
  due_at: number | null
  answer: string | null
}

const expect = baseExpect.configure({ timeout: 30_000 })
const OFFERS = '/api/learning-offers'
const REVIEWS = '/api/study-reviews'
const RECALL_PROMPTS = {
  mastery: 'Which colors of visible light does chlorophyll absorb strongly?',
  practice: 'What gas do plants release during photosynthesis?',
} as const
const GUIDED_ANSWER = 'I think photosynthesis releases oxygen.'
const CHECK_ANSWER = 'Oxygen is released during photosynthesis.'
const EARLY_ANSWER = 'An early response must not be saved.'
const kinds = ['mastery', 'practice'] as const
const phases = ['draft', 'verifying', 'verified']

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

function assertSource(href: string, origin: string, workspace: string, native: { path: string; key: string; id: string }) {
  const url = new URL(href, origin)
  expect(url.origin).toBe(origin)
  expect(url.pathname).toBe(native.path)
  expect(url.searchParams.getAll('dt_workspace')).toEqual([workspace])
  expect(url.searchParams.get(native.key)).toBe(native.id)
}

test.use({ locale: 'en-US', serviceWorkers: 'block' })

test('prepare exact private reviews from both native study suggestion sources', async ({
  baseURL, browser, context, page, request,
}, info) => {
  const seconds = Number(process.env.DEEPTUTOR_EVAL_OFFER_REVIEW_BROWSER_TIMEOUT_SECONDS ?? 360)
  if (!Number.isSafeInteger(seconds) || seconds <= 0) throw Error('The offer review browser timeout must be a positive number of seconds')
  test.setTimeout(seconds * 1000)
  const home = process.env.DEEPTUTOR_HOME
  if (!home || !basename(home).startsWith('aven-evaluation-') ||
      readFileSync(join(home, '.evaluation-owner'), 'utf8') !== basename(home) || !baseURL) {
    throw Error('Run the offer-review-browser phase with a fresh evaluation home')
  }
  const endpoint = new URL(baseURL)
  if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' || !endpoint.port) {
    throw Error('The private offer review audit requires its own loopback frontend')
  }
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  if (fixture.offer_review !== true) throw Error('The combined offer and private review fixture is required')
  const { workspace, path_id: pathId, mastery, practice } = fixture.learning_offers
  const origin = endpoint.origin
  const outside: string[] = []
  const offerInbox = scoped('/responsibilities?view=inbox&filter=offers', workspace)
  const readyInbox = scoped('/responsibilities?view=inbox&filter=results', workspace)
  const chat = scoped('/chat', workspace)
  const offerProjection = (api: APIRequestContext) => read<{ items: Offer[] }>(api, scoped(OFFERS, workspace))
  const observe = () => read<Evidence>(request, '/api/evaluation-companion')
  const detailPath = (item: Review) => scoped(`${REVIEWS}/${item.id}?revision=${item.revision}`, workspace)
  const guidedPath = (item: Review, scope = workspace) => scoped(`${REVIEWS}/${item.id}/guided?revision=${item.revision}`, scope)
  const savedHref = (item: Review) => scoped(`/responsibilities?study_review=${item.id}&revision=${item.revision}`, workspace)
  const matchesRevision = (url: URL, item: Review, guided = false) => url.pathname === '/responsibilities' &&
    url.searchParams.get('study_review') === item.id && url.searchParams.get('revision') === String(item.revision) &&
    url.searchParams.get('dt_workspace') === workspace && (!guided || url.searchParams.get('guided') === '1')
  const guidedPhase = (target: Page, name: Guided['phase']) => target.locator(`[data-guided-review-phase="${name}"]`)
  const briefingPath = (offer: Offer, scope = workspace) => scoped(`${REVIEWS}/offers/${offer.id}?version=${offer.version}`, scope)
  const capture = (target: Page, name: string) => target.screenshot({ path: info.outputPath(name + '.png'), animations: 'disabled' })
  const native = {
    mastery: { path: '/learning/mastery/' + pathId, key: 'objective', id: mastery[0].id, label: mastery[0].title, title: 'Chlorophyll private review' },
    practice: { path: '/learning/practice', key: 'question', id: String(practice[0].id), label: practice[0].title, title: 'Photosynthesis practice review' },
  }
  const masteryPath = scoped(`/api/mastery-paths/progress/${pathId}/objectives/${mastery[0].id}`, workspace)
  const practicePath = scoped(`/api/question-notebook/practice/questions/${practice[0].id}`, workspace)
  const accepted: Record<Kind, Review | undefined> = { mastery: undefined, practice: undefined }
  const displayed: Record<Kind, Offer | undefined> = { mastery: undefined, practice: undefined }

  expect(await read<{ instance: string }>(request, '/api/evaluation-instance')).toMatchObject({ instance: fixture.instance })
  await isolate(context, origin, outside)
  const mobile = await browser.newContext({
    baseURL, viewport: { width: 360, height: 640 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    locale: 'en-US', colorScheme: 'dark', reducedMotion: 'reduce', serviceWorkers: 'block',
  })
  let originalPractice: Practice
  let originalMastery: Mastery['objective']
  try {
    await isolate(mobile, origin, outside)
    const phone = await mobile.newPage()
    await test.step('Open both due native suggestions on a 360 px Warm Dark phone', async () => {
      await login(phone, fixture.alice, offerInbox)
      expect(await phone.evaluate(() => [innerWidth, innerHeight])).toEqual([360, 640])
      await expect(phone.locator('html')).toHaveClass(/\bdark\b/)
      await expect(phone.locator('html')).not.toHaveClass(/\btheme-glass\b/)
      await phone.getByRole('button', { name: 'Offer settings', exact: true }).tap()
      await phone.getByRole('button', { name: 'Turn on suggestions', exact: true }).tap()
      await expect(phone.getByRole('button', { name: 'Offer settings', exact: true })).toHaveAttribute('aria-expanded', 'false')
      await expect.poll(async () => (await offerProjection(phone.request)).items.map(item => item.kind)).toEqual(kinds)
      for (const offer of (await offerProjection(phone.request)).items) {
        expect(offer).toMatchObject({ title: native[offer.kind].label, status: 'available' })
        expect(offer.id).toMatch(/^[a-f0-9]{32}$/)
        displayed[offer.kind] = offer
      }
      originalPractice = await read(phone.request, practicePath)
      expect(originalPractice.state).toMatchObject({ review_count: 2, lapses: 2 })
      const { objective: { id, evidence_count, mastery_source, attempts, evidence } } = await read<Mastery>(phone.request, masteryPath)
      originalMastery = { id, evidence_count, mastery_source, attempts, evidence }
      expect(originalMastery).toMatchObject({ id: mastery[0].id, evidence_count: 1, mastery_source: '' })
      expect(await observe()).toMatchObject({ engine_turns: 0, outbound_attempts: 0, review_count: 0, review_stages: [] })
    })

    for (const [index, kind] of kinds.entries()) {
      await test.step(`Cancel and then confirm the exact private ${kind} review`, async () => {
        const offer = displayed[kind]!
        const source = native[kind]
        const before = await observe()
        expect(before.review_count).toBe(index)
        const card = phone.locator(`[data-learning-offer-id="${offer.id}"]`)
        const prepare = card.getByRole('link', { name: 'Prepare a review for later', exact: true })
        const dialog = phone.getByRole('dialog', { name: 'Review brief', exact: true })
        const confirm = dialog.getByRole('button', { name: 'Prepare review', exact: true })
        const cancel = dialog.getByRole('button', { name: 'Cancel', exact: true })

        const openBrief = async (): Promise<Brief> => {
          const link = new URL((await prepare.getAttribute('href'))!, origin)
          expect(link.pathname).toBe('/responsibilities')
          expect(link.searchParams.get('prepare_offer')).toBe(offer.id)
          expect(link.searchParams.get('offer_version')).toBe(String(offer.version))
          expect(link.searchParams.get('dt_workspace')).toBe(workspace)
          const preview = phone.waitForResponse(response =>
            new URL(response.url()).pathname === `${REVIEWS}/offers/${offer.id}` && response.request().method() === 'GET')
          await prepare.tap()
          const response = await preview
          expect(response.status()).toBe(200)
          const responseUrl = new URL(response.url())
          expect(responseUrl.searchParams.get('version')).toBe(String(offer.version))
          expect(responseUrl.searchParams.get('dt_workspace')).toBe(workspace)
          const brief = await response.json() as Brief
          expect(brief).toMatchObject({ offer_id: offer.id, offer_version: offer.version, source_kind: kind, source_label: source.label })
          expect(brief.source_revision).toMatch(/^[a-f0-9]{64}$/)
          assertSource(brief.source_href, origin, workspace, source)
          await expect(dialog.getByText('Private to you', { exact: true })).toBeVisible()
          await expect(dialog.locator('[data-autofocus]')).toBeFocused()
          const pinned = dialog.getByRole('region', { name: 'Selected source', exact: true })
          await expect(pinned.getByText(source.label, { exact: true }).first()).toBeVisible()
          await expect(pinned.getByText(brief.source_title, { exact: true }).first()).toBeVisible()
          await expect(dialog.getByLabel('Review title', { exact: true })).toHaveValue(brief.title)
          await expect(dialog.getByLabel('Criterion 1', { exact: true })).toHaveValue(brief.criteria[0])
          await expect(cancel).toBeInViewport()
          await expect(confirm).toBeInViewport()
          expect(await phone.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(361)
          return brief
        }

        const initial = await openBrief()
        if (kind === 'mastery') await capture(phone, 'phone-offer-review-brief-warm-dark')
        expect(await observe()).toMatchObject(before)
        await cancel.tap()
        await expect(dialog).toHaveCount(0)
        await expect.poll(() => new URL(phone.url()).searchParams.has('prepare_offer')).toBe(false)
        expect(await observe()).toMatchObject(before)
        expect((await offerProjection(phone.request)).items).toContainEqual(expect.objectContaining({ id: offer.id, version: offer.version, status: 'available' }))

        const confirmed = await openBrief()
        expect(confirmed).toMatchObject({ source_revision: initial.source_revision, offer_version: initial.offer_version })
        await dialog.getByLabel('Review title', { exact: true }).fill(source.title)
        const criteria = ['Use only the selected learning source.', ...confirmed.criteria.slice(1)]
        await dialog.getByLabel('Criterion 1', { exact: true }).fill(criteria[0])
        await expect(confirm).toBeInViewport()
        expect(await observe()).toMatchObject(before)
        const [response] = await Promise.all([
          phone.waitForResponse(response => new URL(response.url()).pathname === `${REVIEWS}/offers/${offer.id}` && response.request().method() === 'POST', { timeout: 45_000 }),
          confirm.tap(),
        ]).catch(async failure => {
          await capture(phone, 'phone-offer-admission-failure').catch(() => undefined)
          throw new Error(`${String(failure)}\nPrepare review at ${new URL(phone.url()).pathname}`)
        })
        expect(response.status()).toBe(201)
        expect(response.request().postDataJSON()).toEqual({
          offer_version: offer.version, source_revision: confirmed.source_revision,
          command_id: expect.any(String), title: source.title, criteria,
        })
        const receipt = await response.json() as Review
        expect(receipt).toMatchObject({ title: source.title, revision: 1, session_id: null })
        expect(receipt.id).toMatch(/^[a-f0-9-]{36}$/)
        await expect.poll(() => new URL(phone.url()).searchParams.get('study_review')).toBe(receipt.id)
        expect(new URL(phone.url()).searchParams.get('revision')).toBe('1')
        expect(new URL(phone.url()).searchParams.get('dt_workspace')).toBe(workspace)
        await expect.poll(async () => (await observe()).ready_reviews).toBe(index + 1)
        expect(await observe()).toMatchObject({
          review_count: index + 1, engine_turns: 0, outbound_attempts: 0,
          review_stages: kinds.slice(0, index + 1).flatMap(name => phases.map(phase => `${name}:${phase}`)),
        })
        const ready = await read<Review>(phone.request, detailPath(receipt))
        expect(ready).toMatchObject({
          id: receipt.id, revision: receipt.revision, title: source.title, source_kind: kind,
          source_revision: confirmed.source_revision, status: 'ready', session_id: null,
        })
        expect(ready.result?.recap[0].citations).toEqual([{ message_id: expect.any(Number), quote: source.label }])
        expect(ready.result?.questions).toHaveLength(1)
        const sourceLink = phone.getByRole('link', { name: 'Open learning source', exact: true })
        await expect(sourceLink).toBeVisible()
        assertSource((await sourceLink.getAttribute('href'))!, origin, workspace, source)
        await expect(phone.getByText('Ready to review', { exact: true })).toBeVisible()
        const question = phone.getByText(RECALL_PROMPTS[kind], { exact: true }).locator('..')
        await expect(question.getByRole('button', { name: 'Show answer', exact: true })).toBeVisible()
        await expect(question.getByText(source.label, { exact: true })).toHaveCount(0)
        if (kind === 'mastery') {
          await capture(phone, 'phone-offer-review-result-warm-dark')
          await phone.getByRole('button', { name: /^Open source passage / }).first().tap()
          const citation = phone.getByRole('dialog', { name: 'Source passage', exact: true })
          await expect(citation.getByText(source.label, { exact: true })).toBeVisible()
          assertSource((await citation.getByRole('link', { name: 'Open learning source', exact: true }).getAttribute('href'))!, origin, workspace, source)
          await capture(phone, 'phone-offer-review-citation')
          await citation.getByRole('button', { name: 'Close', exact: true }).tap()
        }
        accepted[kind] = ready
        if (kind === 'mastery') await phone.goto(offerInbox)
      })
    }
    const practiceReview = accepted.practice!
    await test.step('Start guided practice on the phone and save a response after help', async () => {
      await phone.getByRole('link', { name: 'Start guided review', exact: true }).tap()
      await phone.waitForURL(url => matchesRevision(url, practiceReview, true))
      const question = guidedPhase(phone, 'question')
      await expect(question.getByText(RECALL_PROMPTS.practice, { exact: true })).toBeVisible()
      const learningSource = question.getByRole('link', { name: 'Open learning source', exact: true })
      await expect(learningSource).toBeVisible()
      assertSource((await learningSource.getAttribute('href'))!, origin, workspace, native.practice)
      expect(await read<Guided>(phone.request, guidedPath(practiceReview))).toMatchObject({
        phase: 'question', version: 0, used_help: false, answer: null, reference: null,
      })
      const action = question.getByRole('button', { name: 'Show worked example', exact: true })
      await expect(action).toBeEnabled()
      await action.tap()
      await expect(question.getByText('Start by restating: ' + native.practice.label, { exact: true })).toBeVisible()
      expect(await read<Guided>(phone.request, guidedPath(practiceReview))).toMatchObject({ phase: 'question', used_help: true })
      await question.getByRole('textbox', { name: 'Your response', exact: true }).fill(GUIDED_ANSWER)
      await question.getByRole('button', { name: 'Compare my answer', exact: true }).tap()
      await expect(guidedPhase(phone, 'comparison').getByText(GUIDED_ANSWER, { exact: true })).toBeVisible()
      expect(await read<Guided>(phone.request, guidedPath(practiceReview))).toMatchObject({
        phase: 'comparison', used_help: true, answer: GUIDED_ANSWER,
      })
      expect(await phone.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(361)
      await capture(phone, 'phone-guided-comparison-warm-dark')
      // Close the phone tab while keeping the handset's independent sign-in.
      await phone.close()
    })

    await test.step('Reopen both stored revisions from a fresh browser after the phone closes', async () => {
      await login(page, fixture.alice, readyInbox)
      expect(await page.evaluate(() => [innerWidth, innerHeight])).toEqual([1280, 800])
      for (const kind of kinds) {
        const item = accepted[kind]!
        const card = page.locator(`[data-study-review-id="${item.id}"]`)
        await expect(card).toHaveAttribute('data-study-review-revision', '1')
        await card.getByRole('link', { name: 'Open review', exact: true }).click()
        await page.waitForURL(url => matchesRevision(url, item))
        await expect(page.getByRole('heading', { name: item.title, level: 1, exact: true })).toBeVisible()
        expect(await read<Review>(page.request, detailPath(item))).toMatchObject({ status: 'ready', source_revision: item.source_revision, result: item.result })
        if (kind === 'practice') await capture(page, 'desktop-offer-review-exact-revision')
        await page.getByRole('link', { name: 'Back to Inbox', exact: true }).click()
      }
      await page.goto(chat)
      const review = accepted.mastery!
      const resume = page.getByRole('region', { name: 'Continue', exact: true }).getByRole('link', { name: 'Open review — ' + review.title, exact: true })
      await resume.click()
      await page.waitForURL(url => matchesRevision(url, review))
      await expect(page.getByRole('heading', { name: review.title, level: 1, exact: true })).toBeVisible()
      expect(await read(page.request, practicePath)).toMatchObject(originalPractice)
      expect(await read(page.request, masteryPath)).toMatchObject({ objective: originalMastery })
    })

    await test.step('Resume guided practice in Continue, finish, and refuse an early unaided response', async () => {
      await page.goto(chat)
      const resume = page.getByRole('region', { name: 'Continue', exact: true })
        .getByRole('link', { name: 'Resume guided review — ' + practiceReview.title, exact: true })
      await resume.click()
      await page.waitForURL(url => matchesRevision(url, practiceReview, true))
      const comparison = guidedPhase(page, 'comparison')
      await expect(comparison.getByText(GUIDED_ANSWER, { exact: true })).toBeVisible()
      const finishing = Math.floor(Date.now() / 1000)
      // The last comparison shows the schedule step; its primary button schedules the later check (no reminder ticked).
      await comparison.getByRole('button', { name: 'Schedule check', exact: true }).click()
      await expect(guidedPhase(page, 'scheduled').getByRole('heading', { name: 'Later check scheduled', exact: true })).toBeVisible()
      const scheduled = await read<Guided>(page.request, guidedPath(practiceReview))
      expect(scheduled).toMatchObject({ phase: 'scheduled', question: null, answer: null, reference: null })
      expect(scheduled.due_at).toBeGreaterThanOrEqual(finishing + 12 * 3600)
      expect(scheduled.due_at).toBeLessThanOrEqual(Math.ceil(Date.now() / 1000) + 12 * 3600)
      const tooEarly = await page.request.post(guidedPath(practiceReview), {
        data: { revision: practiceReview.revision, version: scheduled.version, action: 'check', answer: EARLY_ANSWER },
      })
      expect(tooEarly.status()).toBe(409)
      const earlyBody = await tooEarly.text()
      expect(earlyBody).not.toContain(RECALL_PROMPTS.practice)
      expect(earlyBody).not.toContain(native.practice.label)
      expect(await read<Guided>(page.request, guidedPath(practiceReview))).toEqual(scheduled)
    })

    await test.step('Open only the due question from Continue and submit it on the phone', async () => {
      // The test process owns this fresh evaluation home. This marker advances
      // only Alice's guided clock for the seeded workspace, not any real clock.
      writeFileSync(join(home, 'guided-review-clock-advanced'), '', { flag: 'wx' })
      await page.goto(chat)
      const work = page.getByRole('region', { name: 'Continue', exact: true })
      const start = work.getByRole('link', { name: 'Start later check', exact: true })
      await expect(start).toBeVisible()
      await expect(work).not.toContainText(practiceReview.title)
      await expect(work).not.toContainText(native.practice.label)
      const fullResultReads: string[] = []
      const trackReads = (outgoing: Request) => {
        const pathname = new URL(outgoing.url()).pathname
        if (outgoing.method() === 'GET' && pathname === `${REVIEWS}/${practiceReview.id}`) fullResultReads.push(pathname)
      }
      page.on('request', trackReads)
      await start.click()
      await page.waitForURL(url => matchesRevision(url, practiceReview, true))
      const due = guidedPhase(page, 'due')
      await expect(due.getByRole('heading', { name: 'Later check', exact: true })).toBeVisible()
      await expect(due.getByText(RECALL_PROMPTS.practice, { exact: true })).toBeVisible()
      await expect(page.getByRole('link', { name: 'Open learning source', exact: true })).toHaveCount(0)
      await expect(page.getByRole('link', { name: 'Back to saved review', exact: true })).toHaveCount(0)
      await expect(page.getByRole('button', { name: 'Show reference answer', exact: true })).toHaveCount(0)
      await expect(page.getByRole('button', { name: 'Show worked example', exact: true })).toHaveCount(0)
      await expect(page.getByRole('button', { name: 'Open coworker', exact: true })).toHaveCount(0)
      await expect(page.getByText(native.practice.label, { exact: true })).toHaveCount(0)
      const unaided = await read<Guided>(page.request, guidedPath(practiceReview))
      expect(unaided).toMatchObject({
        phase: 'due', question: RECALL_PROMPTS.practice, title: null, source_title: null, source_label: null,
        source_href: null, hint: null, answer: null, reference: null,
      })
      expect(JSON.stringify(unaided)).not.toContain(native.practice.label)
      expect(JSON.stringify(unaided)).not.toContain(GUIDED_ANSWER)
      expect(JSON.stringify(unaided)).not.toContain('Oxygen')
      page.off('request', trackReads)
      expect(fullResultReads).toEqual([])
      await capture(page, 'desktop-unaided-check-question-only')

      const checkingPhone = await mobile.newPage()
      await checkingPhone.goto(savedHref(practiceReview) + '&guided=1')
      const phoneCheck = guidedPhase(checkingPhone, 'due')
      await expect(phoneCheck.getByText(RECALL_PROMPTS.practice, { exact: true })).toBeVisible()
      await expect(checkingPhone.getByRole('button', { name: 'Open coworker', exact: true })).toHaveCount(0)
      expect(await checkingPhone.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(361)
      const answer = phoneCheck.getByRole('textbox', { name: 'Your response', exact: true })
      await answer.fill(CHECK_ANSWER)
      const submit = phoneCheck.getByRole('button', { name: 'Submit check', exact: true })
      await submit.scrollIntoViewIfNeeded()
      await capture(checkingPhone, 'phone-unaided-check-question-only')
      const submission = checkingPhone.waitForResponse(response =>
        new URL(response.url()).pathname === `${REVIEWS}/${practiceReview.id}/guided` && response.request().method() === 'POST')
      await submit.tap()
      const response = await submission
      expect(response.status()).toBe(200)
      const command = response.request().postDataJSON()
      expect(command).toMatchObject({ action: 'check', revision: practiceReview.revision, answer: CHECK_ANSWER })
      const checkedPhone = guidedPhase(checkingPhone, 'checked')
      await expect(checkedPhone.getByRole('heading', { name: 'Check complete', exact: true })).toBeVisible()
      await expect(checkedPhone.getByText('Oxygen', { exact: true })).toBeVisible()
      const completed = await read<Guided>(page.request, guidedPath(practiceReview))
      expect(completed).toMatchObject({ phase: 'checked', used_help: false, answer: CHECK_ANSWER, reference: 'Oxygen' })
      expect(completed.version).toBe(unaided.version + 1)
      const replay = await page.request.post(guidedPath(practiceReview), { data: command })
      expect(replay.status()).toBe(200)
      expect(await replay.json()).toEqual(completed)
      for (const version of [command.version, completed.version]) {
        const duplicate = await page.request.post(guidedPath(practiceReview), {
          data: { ...command, version, answer: 'A second answer must not replace the first.' },
        })
        expect(duplicate.status()).toBe(409)
      }
      expect(await read<Guided>(page.request, guidedPath(practiceReview))).toEqual(completed)

      await page.reload()
      await expect(guidedPhase(page, 'checked').getByText(CHECK_ANSWER, { exact: true })).toBeVisible()
      expect(await read<Guided>(checkingPhone.request, guidedPath(practiceReview))).toEqual(completed)
      expect(await read(page.request, practicePath)).toMatchObject(originalPractice)
      expect(await read(page.request, masteryPath)).toMatchObject({ objective: originalMastery })
      expect(await observe()).toMatchObject({ engine_turns: 0, outbound_attempts: 0, review_count: 2 })
    })
  } finally {
    await mobile.close()
  }

  await test.step('Refuse a foreign account and keep the ready review across separate practice before source removal', async () => {
    const practiceReview = accepted.practice!
    const foreign = await browser.newContext({ baseURL, locale: 'en-US', serviceWorkers: 'block' })
    try {
      await isolate(foreign, origin, outside)
      const stranger = await foreign.newPage()
      await login(stranger, fixture.bob, '/chat')
      for (const path of [detailPath(practiceReview), briefingPath(displayed.practice!), guidedPath(practiceReview)]) {
        const denied = await stranger.request.get(path, { maxRedirects: 0 })
        expect([403, 404]).toContain(denied.status())
        const body = await denied.text()
        expect(body).not.toContain(native.practice.label)
        expect(body).not.toContain(CHECK_ANSWER)
      }
    } finally {
      await foreign.close()
    }
    const outsideOffer = await page.request.get(briefingPath(displayed.practice!, fixture.workspaces[1]), { maxRedirects: 0 })
    expect([403, 404]).toContain(outsideOffer.status())
    expect(await outsideOffer.text()).not.toContain(native.practice.label)

    // Explicitly grade through the original native surface, after checking that
    // the offer handoff itself wrote no assessment. Schedule changes leave the pin intact.
    const graded = await page.request.post(scoped(`/api/question-notebook/practice/questions/${practice[0].id}/review`, workspace), {
      data: { version: originalPractice.state.version, request_id: 'offer_review_native_practice_check', rating: 'good', answer: 'B' },
    })
    expect(graded.status()).toBe(200)
    expect((await read<Practice>(page.request, practicePath)).state.review_count).toBe(originalPractice.state.review_count + 1)
    expect(await read<Review>(page.request, detailPath(practiceReview))).toMatchObject({ status: 'ready', result: practiceReview.result })
    expect(await read<Guided>(page.request, guidedPath(practiceReview))).toMatchObject({ phase: 'checked' })

    const removed = await page.request.delete(scoped(`/api/question-notebook/entries/${practice[0].id}`, workspace), { maxRedirects: 0 })
    expect(removed.status()).toBe(200)
    expect(await read<Review>(page.request, detailPath(practiceReview))).toMatchObject({ status: 'withdrawn', result: null })
    const revoked = await page.request.get(guidedPath(practiceReview), { maxRedirects: 0 })
    expect([403, 404, 410]).toContain(revoked.status())
    const body = await revoked.text()
    expect(body).not.toContain(RECALL_PROMPTS.practice)
    expect(body).not.toContain(CHECK_ANSWER)
    await page.goto(savedHref(practiceReview))
    await expect(page.getByText(/The source changed or was removed/)).toBeVisible()
    await expect(page.getByText(RECALL_PROMPTS.practice, { exact: true })).toHaveCount(0)
    await expect(page.getByRole('link', { name: 'Open learning source', exact: true })).toHaveCount(0)
    expect(await read<Review>(page.request, detailPath(accepted.mastery!))).toMatchObject({ status: 'ready' })
  })

  expect(await observe()).toMatchObject({ engine_turns: 0, outbound_attempts: 0, review_count: 2 })
  expect(outside).toEqual([])
})
