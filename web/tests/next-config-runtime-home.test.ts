import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { runInNewContext } from 'node:vm'

// Evaluate the real configuration with a recording filesystem. Even the
// legacy-default case must never read the checkout's actual settings.
const web = process.cwd()
const source = readFileSync(path.join(web, 'next.config.js'), 'utf8')
for (const home of [undefined, path.resolve(web, 'synthetic-runtime')]) {
  test(`Next resolves runtime settings under ${home ? 'explicit home' : 'legacy default'}`, () => {
    const paths: string[] = []
    const env = home ? { DEEPTUTOR_HOME: home } : {}
    const mod = { exports: {} as { env?: Record<string, string> } }
    runInNewContext(source, {
      __dirname: web, module: mod, process: { env },
      require(name: string) {
        if (name === 'path') return path
        if (name === 'os') return { networkInterfaces: () => ({}) }
        assert.equal(name, 'fs')
        return { readFileSync(file: string) {
          paths.push(file)
          return file.endsWith('auth.json') ? '{"enabled":true}' : '{"backend_port":34567}'
        } }
      },
    })
    const dir = path.resolve(home || path.dirname(web), 'data/user/settings')
    assert.deepEqual(paths.slice(0, 2), ['system.json', 'auth.json'].map(f => path.join(dir, f)))
    assert.equal(mod.exports.env?.NEXT_PUBLIC_AUTH_ENABLED, 'true')
    assert.equal(mod.exports.env?.NEXT_PUBLIC_API_BASE, 'http://localhost:34567')
  })
}
