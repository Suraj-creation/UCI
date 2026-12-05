// Independent closed wire checks: a generated TypeScript type is not a runtime validator.
export type Check = (v: unknown) => boolean
export const fail = (): never => {
  throw new TypeError('invalid_responsibility_protocol')
}
export function object<T>(fields: { [K in keyof Required<T>]: Check }) {
  const checks = Object.entries<Check>(fields)
  return (v: unknown): v is T =>
    typeof v === 'object' &&
    !!v &&
    !Array.isArray(v) &&
    Object.keys(v).length === checks.length &&
    checks.every(([k, check]) => Object.hasOwn(v, k) && check(Reflect.get(v, k)))
}
export const one =
  (...values: readonly unknown[]): Check =>
  v =>
    values.includes(v)
export const nullable =
  (check: Check): Check =>
  v =>
    v === null || check(v)
export const list =
  (check: Check, max = 100): Check =>
  v =>
    Array.isArray(v) && v.length <= max && v.every(check)
export const text =
  (min = 0, max = 16384): Check =>
  v =>
    typeof v === 'string' && v.isWellFormed() && [...v].length >= min && [...v].length <= max
export const nonnegative: Check = v =>
  typeof v === 'number' && Number.isSafeInteger(v) && v >= 0
export const positive: Check = v => nonnegative(v) && (v as number) > 0
export const bool: Check = v => typeof v === 'boolean'
export const target: Check = v =>
  typeof v === 'string' && /^test-[a-z0-9][a-z0-9-]{0,62}$/.test(v)
export const digest: Check = v => typeof v === 'string' && /^[a-f0-9]{64}$/.test(v)
export const utc: Check = v => {
  if (
    typeof v !== 'string' ||
    !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)$/.test(v) ||
    v.startsWith('0000')
  )
    return false
  return (
    Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0, 19) === v.slice(0, 19)
  )
}
export const parent = object<{
  state: string
  blocker: string | null
  record_version: number
  scope_version: number
  control_version: number
  last_seq: number
}>({
  state: one(
    'proposed',
    'accepted',
    'planning',
    'running',
    'waiting',
    'paused',
    'completed',
    'partially_completed',
    'failed',
    'cancelled'
  ),
  blocker: nullable(text(1, 256)),
  record_version: positive,
  scope_version: positive,
  control_version: positive,
  last_seq: nonnegative,
})
export const ordered =
  (checks: Check[]): Check =>
  v =>
    Array.isArray(v) && v.length === checks.length && checks.every((check, i) => check(v[i]))
