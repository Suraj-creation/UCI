import { digest, fail, list, object, one, text } from './effectsValidation'
import type { BrowserOwner } from './model'
import { readU2Artifact, sha256Hex, type U2Artifact } from './u2Api'

// The whole N5 challenge payload is capped at this size, including its other artifacts.
const maxBytes = 49_152
const maxRecords = 23 // Requests and urllib each have eight entries. HTTPX has seven.
const resourceIds = new Map([
  ['Requests Quickstart', 'requests'],
  ['HTTPX QuickStart', 'httpx'],
  ['Python urllib.request HOWTO', 'urllib'],
])
const dimensions = ['prerequisites', 'topics', 'exercises', 'fit', 'access', 'cost', 'maintenance', 'limitations'] as const
const traits = ['direct_json', 'explicit_timeout', 'default_timeout'] as const

export type U2Evidence = {
  id: string
  resource: string
  dimension: typeof dimensions[number]
  traits: typeof traits[number][]
  canonical_url: string
  reference_urls: string[]
  retrieved_url: null
  retrieved_at: null
  retrieval_precision: null
  acquisition_attempt: null
  edition: string
  locator: string
  excerpt: string
  evidence_kind: 'curated_paraphrase'
  digest: string
  digest_scope: 'utf8_curated_paraphrase'
}

const isEvidence = object<U2Evidence>({
  id: text(1, 32),
  resource: text(1, 256),
  dimension: one(...dimensions),
  traits: list(one(...traits), traits.length),
  canonical_url: text(1, 2048),
  reference_urls: list(text(1, 2048), 2),
  retrieved_url: one(null),
  retrieved_at: one(null),
  retrieval_precision: one(null),
  acquisition_attempt: one(null),
  edition: text(1, 256),
  locator: text(1, 1024),
  excerpt: text(1, 4096),
  evidence_kind: one('curated_paraphrase'),
  digest,
  digest_scope: one('utf8_curated_paraphrase'),
})

export async function readU2Evidence(
  owner: BrowserOwner,
  responsibility: string,
  run: string,
  artifact: U2Artifact,
  signal: AbortSignal,
) {
  if (artifact.name !== 'sources.jsonl' || artifact.bytes < 1 || artifact.bytes > maxBytes) return fail()
  const blob = await readU2Artifact(owner, responsibility, run, artifact, signal)
  signal.throwIfAborted()
  const source = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(await blob.arrayBuffer())
  if (!source.endsWith('\n')) return fail()
  const lines = source.slice(0, -1).split('\n')
  if (lines.length > maxRecords) return fail()
  const ids = new Set<string>()
  const records = lines.map(line => {
    const value: unknown = JSON.parse(line)
    // The fixture publishes compact JSON. Re-encoding also rejects duplicate field names.
    if (!isEvidence(value) || JSON.stringify(value) !== line) return fail()
    const resource = resourceIds.get(value.resource)
    if (
      !resource ||
      value.id !== resource + '-' + value.dimension ||
      (resource === 'httpx' && value.dimension === 'maintenance') ||
      ids.has(value.id) ||
      value.reference_urls[0] !== value.canonical_url ||
      new Set(value.reference_urls).size !== value.reference_urls.length ||
      new Set(value.traits).size !== value.traits.length
    ) return fail()
    ids.add(value.id)
    return value
  })
  const utf8 = new TextEncoder()
  const verified = await Promise.all(records.map(async record =>
    await sha256Hex(utf8.encode(record.excerpt)) === record.digest,
  ))
  if (verified.includes(false)) return fail()
  signal.throwIfAborted()
  return records
}
