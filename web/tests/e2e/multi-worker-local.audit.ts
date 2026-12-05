import { expect as baseExpect, test as base, type Page } from '@playwright/test'
import { WorkerRelay } from './fixtures/worker-relay'

const expect = baseExpect.configure({ timeout: 20000 })
const test = base.extend<{ relay: WorkerRelay }>({
  relay: async ({ page }, provide, info) => {
    const relay = new WorkerRelay()
    await relay.install(page)
    try {
      await page.goto('/chat')
      await provide(relay)
      expect(relay.legacyRequests).toEqual([])
    } finally {
      await info.attach('native-worker-trace', {
        body: JSON.stringify(
          {
            workers: relay.config.workers,
            browserReceived: await relay.receivedSequences(page).catch(() => ({})),
            persisted: relay
              .turnIds()
              .map(id => ({ turn: relay.turn(id), sequences: relay.storedSequences(id) })),
            trace: relay.trace,
          },
          null,
          2
        ),
        contentType: 'application/json',
      })
      relay.close()
    }
  },
})

test.describe.configure({ mode: 'default', timeout: 100_000 })
const inProgress = 'The study is in progress.'
const complete = 'The study is complete.'

async function sendPrompt(page: Page, prompt: string) {
  await page.getByRole('textbox').last().fill(prompt)
  await page.getByRole('button', { name: 'Send', exact: true }).click()
}

test('resumes through another worker without gaps or duplicates', async ({ page, relay }) => {
  await sendPrompt(page, relay.prompt('cross_worker_resume'))
  await expect(page.getByText(inProgress, { exact: false }).last()).toBeVisible()
  const id = await relay.firstTurn()
  await relay.disconnect()
  await expect
    .poll(() =>
      relay.trace.some(
        t =>
          t.direction === 'command' &&
          t.worker === 'worker-b' &&
          ['resume_from', 'subscribe_turn'].includes(t.frame.type) &&
          t.frame.turn_id === id &&
          (t.frame.after_seq ?? t.frame.seq ?? 0) > 0
      )
    )
    .toBe(true)
  relay.release()
  await expect(page.getByText(complete, { exact: false }).last()).toBeVisible()
  await relay.requireCompleteReplay(page, id)
})

test('keeps cancellation pending until worker C receives and acknowledges it', async ({
  page,
  relay,
}) => {
  await sendPrompt(page, relay.prompt('cross_worker_cancel'))
  await expect(page.getByText(inProgress, { exact: false }).last()).toBeVisible()
  const id = await relay.firstTurn()
  const allowCancellation = relay.holdCancellation()
  await page.getByRole('button', { name: 'Stop generating', exact: true }).click()
  await expect
    .poll(() => relay.trace.some(t => t.direction === 'command' && t.frame.type === 'cancel_turn'))
    .toBe(true)
  await expect(page.getByRole('button', { name: 'Stop generating', exact: true })).toBeVisible()
  expect(relay.turn(id).status).toBe('running')
  allowCancellation()
  await expect
    .poll(() =>
      relay.trace.some(
        t =>
          t.worker === 'worker-c' &&
          t.frame.type === 'command_ack' &&
          t.frame.command_type === 'cancel_turn' &&
          t.frame.accepted &&
          t.frame.turn_id === id
      )
    )
    .toBe(true)
  await expect.poll(() => relay.turn(id).status).toBe('cancelled')
  await expect(page.getByRole('button', { name: 'Stop generating', exact: true })).toHaveCount(0)
})

test('answers through worker D and completes the same turn', async ({ page, relay }) => {
  await sendPrompt(page, relay.prompt('cross_worker_reply'))
  const id = await relay.firstTurn()
  await expect.poll(() => relay.turn(id).status).toBe('waiting_input')
  await page.getByText('Continue on the same turn', { exact: true }).click()
  await page.getByRole('button', { name: 'Submit', exact: true }).click()
  await expect
    .poll(() =>
      relay.trace.some(
        t =>
          t.worker === 'worker-d' &&
          t.frame.type === 'command_ack' &&
          t.frame.command_type === 'submit_user_reply' &&
          t.frame.accepted &&
          t.frame.turn_id === id
      )
    )
    .toBe(true)
  await expect(page.getByText(complete, { exact: false }).last()).toBeVisible()
  await expect.poll(() => relay.turn(id).status).toBe('completed')
})

test('reloads mid-stream and continues from the persisted cursor', async ({ page, relay }) => {
  await sendPrompt(page, relay.prompt('reload_replay'))
  await expect(page.getByText(inProgress, { exact: false }).last()).toBeVisible()
  const id = await relay.firstTurn()
  const session = relay.turn(id).session_id
  await expect(page).toHaveURL(new RegExp('/chat/' + session))
  relay.destination = 'worker-b'
  await page.reload()
  await expect
    .poll(() =>
      relay.trace.some(
        t =>
          t.worker === 'worker-b' &&
          t.direction === 'command' &&
          ['resume_from', 'subscribe_turn'].includes(t.frame.type) &&
          t.frame.turn_id === id &&
          (t.frame.after_seq ?? t.frame.seq ?? 0) > 0
      )
    )
    .toBe(true)
  relay.release()
  await expect(page.getByText(complete, { exact: false }).last()).toBeVisible()
  await relay.requireCompleteReplay(page, id)
})

test('observes a foreign-owned turn without affecting its lifecycle', async ({ page, relay }) => {
  const otherWorkspace = relay.config.otherWorkspace
  expect(otherWorkspace).toBeTruthy()
  await sendPrompt(page, relay.prompt('foreign_observation'))
  await expect(page.getByText(inProgress, { exact: false }).last()).toBeVisible()
  const id = await relay.firstTurn()
  const observation = await relay.observe(relay.turn(id).session_id)
  expect(observation.turn_id).toBe(id)
  expect(observation.status).toBe('running')
  expect(observation.owner_id).toBe(relay.config.workers['worker-a'].id)
  const other = await relay.observe(relay.turn(id).session_id, otherWorkspace)
  expect(other.status).toBe('none')
  expect(other.turn_id).toBe('')
  relay.release()
  await expect(page.getByText(complete, { exact: false }).last()).toBeVisible()
  await expect.poll(() => relay.turn(id).status).toBe('completed')
})

// Last in each project: the controller terminates one of its four child processes.
test('recovers a lost owner and regenerates on another worker', async ({ page, relay }) => {
  await sendPrompt(page, relay.prompt('owner_loss'))
  await expect(page.getByText(inProgress, { exact: false }).last()).toBeVisible()
  const id = await relay.firstTurn()
  relay.stopOwner()
  await expect.poll(() => relay.turn(id).failure_code, { timeout: 45000 }).toBe('worker_lost')
  expect(relay.turn(id).retryable).toBe(1)
  await page.getByRole('button', { name: 'Retry', exact: true }).last().click()
  await expect(page.getByText(complete, { exact: false }).last()).toBeVisible()
  await expect
    .poll(() =>
      relay
        .turnIds()
        .some(
          other =>
            other !== id &&
            relay.turn(other).session_id === relay.turn(id).session_id &&
            relay.turn(other).owner_id === relay.config.workers['worker-b'].id &&
            relay.turn(other).status === 'completed'
        )
    )
    .toBe(true)
})
