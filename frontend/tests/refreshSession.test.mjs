import assert from 'node:assert/strict'
import { Buffer } from 'node:buffer'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import { URL } from 'node:url'
import ts from 'typescript'

const source = await readFile(new URL('../src/features/auth/refreshSession.ts', import.meta.url), 'utf8')
const javascript = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext } }).outputText
const { createRefreshCoordinator } = await import(`data:text/javascript;base64,${Buffer.from(javascript).toString('base64')}`)

function tokenStorage() {
  const values = new Map([['access', 'old-access'], ['refresh', 'old-refresh']])
  return {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
    removeItem: (key) => values.delete(key),
  }
}

test('concurrent requests share one rotating refresh', async () => {
  const storage = tokenStorage()
  let calls = 0
  let resolve
  const pending = new Promise((done) => { resolve = done })
  const refresh = createRefreshCoordinator(storage, 'access', 'refresh', () => { calls += 1; return pending })
  const requests = [refresh(), refresh(), refresh()]
  assert.equal(calls, 1)
  resolve({ access: 'new-access', refresh: 'new-refresh' })
  await Promise.all(requests)
  assert.equal(storage.getItem('access'), 'new-access')
  assert.equal(storage.getItem('refresh'), 'new-refresh')
})

test('a failed refresh clears the expired session', async () => {
  const storage = tokenStorage()
  const refresh = createRefreshCoordinator(storage, 'access', 'refresh', async () => { throw new Error('expired') })
  await assert.rejects(refresh(), /expired/)
  assert.equal(storage.getItem('access'), null)
  assert.equal(storage.getItem('refresh'), null)
})

test('a refresh cannot restore a session after sign-out', async () => {
  const storage = tokenStorage()
  let resolve
  const refresh = createRefreshCoordinator(storage, 'access', 'refresh', () => new Promise((done) => { resolve = done }))
  const pending = refresh()
  storage.removeItem('access')
  storage.removeItem('refresh')
  resolve({ access: 'new-access', refresh: 'new-refresh' })
  await assert.rejects(pending, /session has changed/)
  assert.equal(storage.getItem('access'), null)
  assert.equal(storage.getItem('refresh'), null)
})

test('a failed refresh does not clear a newly signed-in session', async () => {
  const storage = tokenStorage()
  let reject
  const refresh = createRefreshCoordinator(storage, 'access', 'refresh', () => new Promise((_, fail) => { reject = fail }))
  const pending = refresh()
  storage.setItem('access', 'other-access')
  storage.setItem('refresh', 'other-refresh')
  reject(new Error('expired'))
  await assert.rejects(pending, /expired/)
  assert.equal(storage.getItem('access'), 'other-access')
  assert.equal(storage.getItem('refresh'), 'other-refresh')
})
