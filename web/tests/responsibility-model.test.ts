import test from 'node:test'
import assert from 'node:assert/strict'
import {
  parseSnapshot,
  parseDetail,
  parseResult,
  applyChange,
  acceptSnapshot,
  detailMatches,
  guardCursor,
} from '../features/responsibilities/model'
import {
  change,
  cursor,
  detail,
  epoch,
  owner,
  parentId,
  receipt,
  snapshot,
  summary,
} from './fixtures/responsibilities'

test('rejects malformed nested wire objects, unsafe counters, invalid UTC dates and future fields', () => {
  for (const record of [
    { ...summary(), record_version: 2 ** 53 },
    { ...summary(), updated_at: '2026-02-31T00:00:00Z' },
    { ...summary(), allowed_commands: ['complete'] },
    { ...summary(), execution: true },
  ]) {
    assert.throws(() => parseSnapshot({ ...snapshot(), records: [record] }))
  }
  assert.throws(() => parseDetail({ ...detail(), scope: { ...detail().scope, scope_version: 2 } }))
  assert.throws(() => parseResult({ ...receipt(), record: null }))
})
test('cursor, sequence and versions protect snapshot/detail from stale receipts and reads', () => {
  const first = snapshot()
  const newer = applyChange(first, change(2), owner)
  assert.deepEqual(applyChange(newer, change(2), owner), newer)
  assert.throws(() => applyChange(newer, change(4), owner))
  assert.throws(() =>
    applyChange(newer, { ...change(3), record: { ...summary(3), scope_version: 1 } }, owner)
  )
  assert.equal(acceptSnapshot(newer, first), newer)
  assert.equal(detailMatches(detail(1), newer.records[0]), false)
  assert.equal(detailMatches(detail(2), newer.records[0]), true)
  assert.throws(() => guardCursor(cursor(1, parentId), owner, epoch, 1))
  assert.throws(() => guardCursor(cursor(1), { ...owner, workspace: '' }, epoch, 1))
  assert.throws(() => guardCursor(cursor(1) + '=', owner, epoch, 1))
})
