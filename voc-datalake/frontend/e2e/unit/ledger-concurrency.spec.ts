/**
 * Workers of one shard share `created.json`. Before the ledger lock, two processes appending at
 * the same moment could each read the old list and write their own copy, so one entry was lost,
 * and a lost entry is prod data the teardown never deletes. Several processes now append to one
 * JSON list at once under `withFileLock` (what `recordCreated` holds), and every entry survives. The run's shared
 * fixtures are made once however many workers ask at once (`withAsyncFileLock`, what `ensureE2eProject` holds).
 */
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const E2E_ROOT = path.resolve(HERE, '..')
const WRITERS = 6
const PER_WRITER = 15

/** Run `script` (an ES module importing the e2e libs by relative path) in its own Node process. */
function runScript(script: string, label: string): Promise<number> {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, ['--experimental-strip-types', '--no-warnings', '--input-type=module', '-e', script], {
      cwd: E2E_ROOT,
      stdio: ['ignore', 'ignore', 'pipe'],
    })
    let stderr = ''
    child.stderr.on('data', (chunk: Buffer) => { stderr += chunk.toString() })
    child.on('error', reject)
    child.on('exit', (code) => (code === 0 ? resolve(code) : reject(new Error(`${label} exited ${code}: ${stderr.slice(0, 400)}`))))
  })
}

/** One child process appending PER_WRITER ids to `<out>/created.json`, read-modify-write under the lock. */
function writer(out: string, index: number): Promise<number> {
  const file = path.join(out, 'created.json')
  return runScript([
    "import fs from 'node:fs'",
    "import { withFileLock } from './lib/fileLock.ts'",
    `const file = ${JSON.stringify(file)}`,
    `for (let i = 0; i < ${PER_WRITER}; i += 1) withFileLock(file + '.lock', () => {`,
    "  const list = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : []",
    `  fs.writeFileSync(file + '.tmp', JSON.stringify([...list, { id: 'w${index}_' + i }]))`,
    "  fs.renameSync(file + '.tmp', file)",
    '})',
  ].join('\n'), `writer ${index}`)
}

/**
 * One child process doing what `ensureE2eProject` (lib/projects.ts) does: under `withAsyncFileLock`, look for the
 * entity, else "create" it (an awaited call, here a timer) and record it. Each create appends a line to `creates`.
 */
function ensurer(out: string, index: number): Promise<number> {
  const made = path.join(out, 'made.json')
  const creates = path.join(out, 'creates.log')
  return runScript([
    "import fs from 'node:fs'",
    "import { withAsyncFileLock } from './lib/fileLock.ts'",
    `await withAsyncFileLock(${JSON.stringify(`${made}.lock`)}, async () => {`,
    `  if (fs.existsSync(${JSON.stringify(made)})) return`,
    '  await new Promise((resolve) => setTimeout(resolve, 150))',
    `  fs.appendFileSync(${JSON.stringify(creates)}, 'e${index}\\n')`,
    `  fs.writeFileSync(${JSON.stringify(made)}, JSON.stringify({ by: ${index} }))`,
    '})',
  ].join('\n'), `ensurer ${index}`)
}

test('concurrent writers under the ledger lock lose no entry', async () => {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'e2e-ledger-lock-'))
  try {
    await Promise.all(Array.from({ length: WRITERS }, (_unused, index) => writer(out, index)))
    const raw: unknown = JSON.parse(fs.readFileSync(path.join(out, 'created.json'), 'utf8'))
    expect(Array.isArray(raw)).toBe(true)
    const ids = new Set(Array.isArray(raw) ? raw.map((entry: { id?: unknown }) => entry.id) : [])
    expect(ids.size).toBe(WRITERS * PER_WRITER)
    expect(fs.existsSync(path.join(out, 'created.json.lock'))).toBe(false)
  } finally {
    fs.rmSync(out, { recursive: true, force: true })
  }
})

test('concurrent ensurers under the async lock create the shared entity once (flows-matrix, 8.00.00)', async () => {
  // Four flows-matrix workers each checked the ledger, found no project, and created one: two cards of one name.
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'e2e-ensure-once-'))
  try {
    await Promise.all(Array.from({ length: WRITERS }, (_unused, index) => ensurer(out, index)))
    const creates = fs.readFileSync(path.join(out, 'creates.log'), 'utf8').split('\n').filter((line) => line !== '')
    expect(creates).toHaveLength(1)
    expect(fs.existsSync(path.join(out, 'made.json.lock'))).toBe(false)
  } finally {
    fs.rmSync(out, { recursive: true, force: true })
  }
})
