import { expect as baseExpect, test, type APIRequestContext, type BrowserContext, type Locator, type Page } from '@playwright/test'
import { lstatSync, mkdirSync, readFileSync, realpathSync, renameSync, rmdirSync } from 'node:fs'
import { basename, dirname, join, sep } from 'node:path'

type Account = { username: string; password: string; uid: string }
type Seeded = { session_id: string; title: string; message_id: number; workspace: string }
type Fixture = {
  instance: string
  alice: Account
  bob: Account
  workspaces: [string, string]
  history_search: {
    term: string
    markup: string
    shared_session: string
    matches: [Seeded & { role: 'assistant' }, Seeded & { role: 'user' }]
    archived: Seeded
    offline_store: { workspace: string; path: string }
    deletable: Record<'desktop' | 'mobile', Seeded>
    archived_twins: Record<'desktop' | 'mobile', { term: string; rows: [Seeded, Seeded] }>
  }
}
type SearchRow = {
  title: string
  session_id: string
  content_workspace_id: string
  content_workspace_name: string
  match_message_id: number | null
  match_role: string | null
  match_excerpt: string | null
  preferences?: { archived?: boolean }
}
type SearchPage = { sessions: SearchRow[]; total: number; unavailable_workspaces?: string[] }

const expect = baseExpect.configure({ timeout: 30_000 })
const HISTORY = '/space/chat-history'
const SEARCH = '/api/sessions/search'
const NAMES = ['Tracking', 'Separate workspace'] as const

function searchUrl(term: string, workspace?: string) {
  const query = new URLSearchParams({ q: term, limit: '100', offset: '0', all_workspaces: 'true' })
  if (workspace !== undefined) query.set('dt_workspace', workspace)
  return SEARCH + '?' + query
}

async function search(api: APIRequestContext, term: string): Promise<SearchPage> {
  const response = await api.get(searchUrl(term), { maxRedirects: 0 })
  expect(response.status(), await response.text()).toBe(200)
  expect(response.headers()['cache-control']).toBe('private, no-store')
  return response.json()
}

async function signIn(context: BrowserContext, account: Account) {
  const { username, password } = account
  const response = await context.request.post('/api/auth/login', { data: { username, password } })
  expect(response.status(), await response.text()).toBe(200)
  const status = await context.request.get('/api/auth/status')
  expect((await status.json()).user_id).toBe(account.uid)
}

async function contain(context: BrowserContext, origin: string, outside: string[]) {
  await context.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== origin, route => {
    outside.push(new URL(route.request().url()).origin)
    return route.abort('blockedbyclient')
  })
  const socketOrigin = origin.replace(/^http/, 'ws')
  await context.routeWebSocket(url => url.origin !== socketOrigin, route => {
    outside.push(new URL(route.url()).origin)
    return route.close({ code: 1008 })
  })
}

function searchResponse(page: Page) {
  return page.waitForResponse(response =>
    new URL(response.url()).pathname === SEARCH && response.request().method() === 'GET',
  { timeout: 60_000 })
}

// Takes one owned session store offline for real: the database file moves
// aside and an empty directory takes its name, so every SQLite open of that
// workspace's store fails (also as root, unlike a permission change) and
// nothing can recreate an empty database there. Only a regular file inside
// the evaluation home is ever touched.
function offlineStore(home: string, path: string) {
  const root = realpathSync(home) + sep
  if (!realpathSync(dirname(path)).startsWith(root) || basename(path) !== 'chat_history.db' ||
      !lstatSync(path).isFile()) {
    throw Error('The offline store must be a session database inside the evaluation home')
  }
  const aside = path + '.audit-offline'
  renameSync(path, aside)
  mkdirSync(path, { mode: 0o700 })
  let restored = false
  return () => {
    if (restored) return
    restored = true
    rmdirSync(path)
    renameSync(aside, path)
  }
}

async function openHistory(page: Page) {
  await page.goto(HISTORY, { waitUntil: 'domcontentloaded', timeout: 120_000 })
  const input = page.getByPlaceholder('Search chat history...')
  await expect(input).toBeVisible({ timeout: 120_000 })
  return input
}

async function runSearch(page: Page, term: string) {
  const input = page.getByPlaceholder('Search chat history...')
  const reply = searchResponse(page)
  await input.fill(term)
  expect((await reply).status()).toBe(200)
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
}

async function noHorizontalOverflow(page: Page, label: string) {
  const widths = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth,
  }))
  expect(widths.scroll, label + ' has no horizontal overflow').toBeLessThanOrEqual(widths.client)
}

// The app shell's sidebar lists the same conversations; scope to the History section.
function history(page: Page): Locator {
  return page.locator('section').filter({ has: page.getByPlaceholder('Search chat history...') })
}

function result(page: Page, title: string): Locator {
  return history(page).getByRole('button', { name: new RegExp('^' + title) })
}

async function expectExactMessage(page: Page, row: Seeded, text: string) {
  await expect(page).toHaveURL(url =>
    url.pathname === '/chat/' + row.session_id &&
    url.searchParams.get('dt_workspace') === row.workspace &&
    url.searchParams.get('message') === String(row.message_id), { timeout: 60_000 })
  const message = page.locator(`[data-chat-message-id="${row.message_id}"]`)
  await expect(message).toBeVisible({ timeout: 60_000 })
  await expect(message).toContainText(text)
  await expect(message).toBeFocused()
  await expect(message).toBeInViewport()
}

test.use({ locale: 'en-US', serviceWorkers: 'block' })

test('a signed-in learner finds, reads and reopens earlier conversations across workspaces', async ({
  baseURL, browser, context, page,
}, info) => {
  const timeoutSeconds = Number(process.env.DEEPTUTOR_EVAL_HISTORY_SEARCH_BROWSER_TIMEOUT_SECONDS ?? 420)
  if (!Number.isSafeInteger(timeoutSeconds) || timeoutSeconds <= 0) {
    throw Error('The history search browser timeout must be a positive number of seconds')
  }
  test.setTimeout(timeoutSeconds * 1000)
  const home = process.env.DEEPTUTOR_HOME
  if (!home || !basename(home).startsWith('aven-evaluation-') ||
      readFileSync(join(home, '.evaluation-owner'), 'utf8') !== basename(home) || !baseURL) {
    throw Error('Run the history-search-browser phase with a fresh evaluation home')
  }
  const endpoint = new URL(baseURL)
  if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' || !endpoint.port) {
    throw Error('The history search audit needs its own loopback frontend')
  }
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  if (!fixture.history_search) throw Error('The dedicated history search fixture is required')
  const seeded = fixture.history_search
  const [orbit, revision] = seeded.matches
  const device = info.project.name.endsWith('mobile') ? 'mobile' : 'desktop'
  const disposable = seeded.deletable[device]
  const twins = seeded.archived_twins[device]
  const origin = endpoint.origin
  const outside: string[] = []
  const capture = async (target: Page, name: string) =>
    info.attach(name, { body: await target.screenshot({ animations: 'disabled' }), contentType: 'image/png' })

  const anonymous = await browser.newContext({ baseURL, serviceWorkers: 'block' })
  const { viewport, userAgent, deviceScaleFactor, isMobile, hasTouch } = info.project.use
  const outsider = await browser.newContext({
    viewport, userAgent, deviceScaleFactor, isMobile, hasTouch, locale: 'en-US', baseURL, serviceWorkers: 'block',
  })
  try {
    await Promise.all([contain(context, origin, outside), contain(outsider, origin, outside), contain(anonymous, origin, outside)])

    await test.step('the search API refuses an unauthenticated request', async () => {
      const response = await anonymous.request.get(searchUrl(seeded.term), { maxRedirects: 0 })
      expect(response.status()).toBe(401)
    })

    await signIn(context, fixture.alice)
    await signIn(outsider, fixture.bob)

    await test.step('the real server scopes each match by workspace and session', async () => {
      const page = await search(context.request, seeded.term)
      const keys = page.sessions.map(row => [row.content_workspace_id, row.session_id].join(' '))
      for (const row of [orbit, revision, seeded.archived, disposable])
        expect(keys).toContain([row.workspace, row.session_id].join(' '))
      const same = page.sessions.filter(row => row.session_id === seeded.shared_session)
      expect(same.map(row => row.content_workspace_id).sort()).toEqual([orbit.workspace, revision.workspace].sort())
      for (const expected of [orbit, revision]) {
        const row = same.find(item => item.content_workspace_id === expected.workspace)!
        expect(row).toMatchObject({ match_message_id: expected.message_id, match_role: expected.role })
      }
      expect(page.unavailable_workspaces).toEqual([])
    })

    await test.step('History shows two literal same-ID results with speaker and workspace', async () => {
      await openHistory(page)
      await runSearch(page, seeded.term)
      const first = result(page, orbit.title)
      const second = result(page, revision.title)
      await expect(first).toHaveCount(1)
      await expect(second).toHaveCount(1)
      // The markup-like excerpt renders as literal text, never as an element.
      await expect(first).toContainText('<b>equal areas</b>')
      await expect(first).toContainText('[link](x)')
      await expect(first.locator('b, a, strong')).toHaveCount(0)
      await expect(first.locator('mark')).toHaveText([seeded.term])
      await expect(first).toContainText(NAMES[0] + '·Assistant')
      await expect(second).toContainText('quillfeather mnemonic')
      await expect(second).toContainText(NAMES[1] + '·You')
      // An archived match stays out of the active list.
      await expect(result(page, seeded.archived.title)).toHaveCount(0)
      await noHorizontalOverflow(page, 'History results')
      await capture(page, device + '-history-results')
    })

    await test.step('clicking a result opens the exact native Chat message in its workspace', async () => {
      await result(page, orbit.title).click()
      await expectExactMessage(page, orbit, 'equal areas')
      await noHorizontalOverflow(page, 'Chat at the matched message')
      await capture(page, device + '-chat-orbit')
    })

    await test.step('keyboard activation opens the same-ID conversation in the other workspace', async () => {
      await openHistory(page)
      await runSearch(page, seeded.term)
      const second = result(page, revision.title)
      await second.focus()
      await expect(second).toBeFocused()
      await page.keyboard.press('Enter')
      await expectExactMessage(page, revision, 'quillfeather mnemonic')
      await noHorizontalOverflow(page, 'Chat at the keyboard-opened message')
    })

    await test.step('an archived match is managed from the Archived filter', async () => {
      await openHistory(page)
      await runSearch(page, seeded.term)
      await expect(result(page, seeded.archived.title)).toHaveCount(0)
      await page.getByLabel('Filter by archive status').selectOption('archived')
      await expect(result(page, seeded.archived.title)).toBeVisible()
      await expect(history(page).getByRole('button', { name: 'Unarchive' })).toHaveCount(1)
      await expect(result(page, orbit.title)).toHaveCount(0)
      await noHorizontalOverflow(page, 'Archived search results')
      await page.getByLabel('Filter by archive status').selectOption('active')
      await expect(result(page, orbit.title)).toBeVisible()
    })

    await test.step('Unarchive restores exactly the clicked same-ID conversation in its workspace', async () => {
      const filter = page.getByLabel('Filter by archive status')
      await filter.selectOption('archived')
      await runSearch(page, twins.term)
      const rows = twins.rows.map(row => result(page, row.title))
      for (const row of rows) await expect(row).toHaveCount(1)
      await expect(history(page).getByRole('button', { name: 'Unarchive' })).toHaveCount(2)
      // Restore whichever twin is listed second: a lookup by session ID alone
      // finds the first one, so this is the row that ID-only identity gets wrong.
      const listed = await history(page).getByRole('button', { name: /archived twin/ }).allTextContents()
      const target = twins.rows.find(row => listed[1]?.startsWith(row.title))!
      const twin = twins.rows.find(row => row !== target)!
      expect(target, JSON.stringify(listed)).toBeTruthy()
      const restoreOf = (row: Seeded) =>
        result(page, row.title).locator('xpath=..').getByRole('button', { name: 'Unarchive' })
      // Hold the request so the in-flight state can be read on both rows.
      let release = () => {}
      const held = new Promise<void>(resolve => { release = resolve })
      const patches: string[] = []
      const organization = (url: URL) => url.pathname === '/api/sessions/' + target.session_id + '/organization'
      await page.route(organization, async route => {
        patches.push(new URL(route.request().url()).searchParams.get('dt_workspace') ?? '')
        await held
        await route.continue()
      })
      const restored = page.waitForResponse(response =>
        organization(new URL(response.url())) && response.request().method() === 'PATCH')
      await restoreOf(target).click()
      await expect.poll(() => patches.length).toBe(1)
      expect(patches).toEqual([target.workspace])
      await expect(restoreOf(target)).toBeDisabled()
      await expect(restoreOf(twin)).toBeEnabled()
      release()
      expect((await restored).status()).toBeLessThan(300)
      await page.unroute(organization)
      await expect(result(page, target.title)).toHaveCount(0)
      await expect(result(page, twin.title)).toHaveCount(1)
      await expect(restoreOf(twin)).toBeEnabled()
      expect(patches).toHaveLength(1)
      await noHorizontalOverflow(page, 'Archive after restoring one twin')
      await capture(page, device + '-restored-twin')
      // The server agrees: one twin is active in its workspace, the other stays archived in its own.
      for (const [row, archived] of [[target, false], [twin, true]] as const) {
        const direct = await context.request.get(
          '/api/sessions/' + row.session_id + '?dt_workspace=' + encodeURIComponent(row.workspace))
        expect(direct.status()).toBe(200)
        expect(Boolean((await direct.json()).preferences?.archived), row.workspace).toBe(archived)
      }
      const after = (await search(context.request, twins.term)).sessions
        .filter(row => row.session_id === target.session_id)
      expect(after.map(row => [row.content_workspace_id, Boolean(row.preferences?.archived)]).sort())
        .toEqual([[target.workspace, false], [twin.workspace, true]].sort())
      await filter.selectOption('active')
      await expect(result(page, target.title)).toHaveCount(1)
      await expect(result(page, twin.title)).toHaveCount(0)
      await runSearch(page, seeded.term)
    })

    await test.step('a deleted conversation no longer appears', async () => {
      const row = result(page, disposable.title)
      await expect(row).toBeVisible()
      // The actions control sits beside the result in the same row.
      await row.locator('xpath=..').getByRole('button', { name: 'Conversation actions' }).click()
      page.once('dialog', dialog => void dialog.accept())
      const removed = page.waitForResponse(response =>
        new URL(response.url()).pathname === '/api/sessions/' + disposable.session_id &&
        response.request().method() === 'DELETE')
      const refreshed = searchResponse(page)
      await page.getByRole('menuitem', { name: 'Delete chat' }).click()
      expect((await removed).status()).toBeLessThan(300)
      await refreshed
      await expect(result(page, disposable.title)).toHaveCount(0)
      await expect(result(page, orbit.title)).toBeVisible()
      const direct = await context.request.get(
        '/api/sessions/' + disposable.session_id + '?dt_workspace=' + encodeURIComponent(disposable.workspace))
      expect(direct.status()).toBe(404)
      const after = await search(context.request, seeded.term)
      expect(after.sessions.map(item => item.session_id)).not.toContain(disposable.session_id)
    })

    await test.step('a failed workspace store keeps the other results and Retry recovers', async () => {
      // A genuine read failure: the second workspace's session database is
      // taken offline on disk, the real server reports it, and no reply is altered.
      const offline = seeded.offline_store
      expect(offline.workspace).toBe(revision.workspace)
      expect(offline.workspace).not.toBe(orbit.workspace)
      const warning = page.getByText('Some workspaces could not be loaded. Available content is shown.')
      const restore = offlineStore(home, offline.path)
      try {
        await page.getByPlaceholder('Search chat history...').fill('')
        const reply = searchResponse(page)
        await runSearch(page, seeded.term)
        const partial: SearchPage = await (await reply).json()
        const api = await search(context.request, seeded.term)
        for (const body of [partial, api]) {
          expect(body.unavailable_workspaces).toEqual([offline.workspace])
          expect(body.sessions.filter(row => row.content_workspace_id === offline.workspace)).toEqual([])
          const kept = body.sessions.filter(row =>
            row.session_id === orbit.session_id && row.content_workspace_id === orbit.workspace)
          expect(kept).toHaveLength(1)
          expect(kept[0]).toMatchObject({
            title: orbit.title, content_workspace_name: NAMES[0],
            match_message_id: orbit.message_id, match_role: orbit.role, match_excerpt: seeded.markup,
          })
        }
        await expect(warning).toBeVisible()
        const kept = result(page, orbit.title)
        await expect(kept).toHaveCount(1)
        await expect(kept).toContainText('<b>equal areas</b>')
        await expect(kept).toContainText(NAMES[0] + '·Assistant')
        await expect(result(page, revision.title)).toHaveCount(0)
        await noHorizontalOverflow(page, 'Partial search')
        await capture(page, device + '-partial-search')
        // The available result still opens in its own workspace.
        await kept.click()
        await expectExactMessage(page, orbit, 'equal areas')
        await openHistory(page)
        await runSearch(page, seeded.term)
        await expect(warning).toBeVisible()
        await expect(result(page, orbit.title)).toHaveCount(1)
        await expect(result(page, revision.title)).toHaveCount(0)
      } finally {
        restore()
      }
      const retried = searchResponse(page)
      await history(page).getByRole('button', { name: 'Retry', exact: true }).click()
      const full = await retried
      expect(full.status()).toBe(200)
      expect(((await full.json()) as SearchPage).unavailable_workspaces).toEqual([])
      await expect(warning).toHaveCount(0)
      await expect(result(page, orbit.title)).toHaveCount(1)
      await expect(result(page, revision.title)).toHaveCount(1)
      const after = await search(context.request, seeded.term)
      expect(after.unavailable_workspaces).toEqual([])
      const keys = after.sessions.map(row => [row.content_workspace_id, row.session_id].join(' '))
      for (const row of [orbit, revision]) expect(keys).toContain([row.workspace, row.session_id].join(' '))
    })

    await test.step('another signed-in account sees none of it', async () => {
      const bobPage = await outsider.newPage()
      await openHistory(bobPage)
      await runSearch(bobPage, seeded.term)
      await expect(history(bobPage).getByText('No records match your search')).toBeVisible()
      await expect(bobPage.getByText(seeded.term, { exact: false })).toHaveCount(0)
      await noHorizontalOverflow(bobPage, 'Empty search for another account')
      const bobSearch = await search(outsider.request, seeded.term)
      expect(bobSearch).toMatchObject({ sessions: [], total: 0 })
      for (const row of [orbit, revision]) {
        const scope = '?dt_workspace=' + encodeURIComponent(row.workspace)
        expect((await outsider.request.get('/api/sessions/' + row.session_id + scope)).status()).toBe(404)
        expect((await outsider.request.get(searchUrl(seeded.term, row.workspace))).status()).toBe(404)
      }
      // The exact Chat URL from Alice's result: every conversation read the
      // browser makes in her workspace is refused.
      const scopedReads: number[] = []
      bobPage.on('response', response => {
        const url = new URL(response.url())
        if (url.pathname.startsWith('/api/sessions') && url.searchParams.get('dt_workspace') === orbit.workspace)
          scopedReads.push(response.status())
      })
      await bobPage.goto(`/chat/${orbit.session_id}?dt_workspace=${encodeURIComponent(orbit.workspace)}&message=${orbit.message_id}`,
        { waitUntil: 'domcontentloaded', timeout: 120_000 })
      await expect.poll(() => scopedReads.length, { timeout: 120_000 }).toBeGreaterThan(0)
      expect(scopedReads.every(status => status === 404), JSON.stringify(scopedReads)).toBe(true)
      await expect(bobPage.locator(`[data-chat-message-id="${orbit.message_id}"]`)).toHaveCount(0)
      await expect(bobPage.getByText('equal areas')).toHaveCount(0)
      await capture(bobPage, device + '-outsider-denied')
    })

    expect(outside).toEqual([])
    console.log('HISTORY_SEARCH ' + JSON.stringify({
      device, sameIdResults: 2, keyboardOpen: true, archived: 'archived-filter', restored: 'exact-same-id-row', deleted: 'absent',
      partialRetry: 'real-store-failure', outsider: 'none', offOrigin: outside.length,
    }))
  } finally {
    await Promise.all([outsider.close(), anonymous.close()])
  }
})
