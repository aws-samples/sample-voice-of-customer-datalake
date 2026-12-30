/**
 * An exclusive lock between processes, as a create-exclusive file (no dependencies, so a child
 * process can load this module on its own; unit/ledger-concurrency.spec.ts does).
 *
 * The workers of one shard share `created.json`. An unlocked read-modify-write let two concurrent
 * `recordCreated` calls drop an entry, and a dropped entry is prod data the teardown never deletes.
 * A lock older than STALE_MS (a killed worker) is taken over.
 */
import fs from 'node:fs'

const WAIT_MS = 10_000
const STALE_MS = 30_000
const POLL_MS = 25
const SLEEPER = new Int32Array(new SharedArrayBuffer(4))

function isExists(error: unknown): boolean {
  return typeof error === 'object' && error !== null && 'code' in error && error.code === 'EEXIST'
}

/** Run `fn` while holding the lock file `lockPath`. */
export function withFileLock<T>(lockPath: string, fn: () => T): T {
  const deadline = Date.now() + WAIT_MS
  for (;;) {
    try {
      fs.closeSync(fs.openSync(lockPath, 'wx'))
      break
    } catch (error) {
      if (!isExists(error)) throw error
      const age = Date.now() - (fs.statSync(lockPath, { throwIfNoEntry: false })?.mtimeMs ?? Date.now())
      if (age > STALE_MS) fs.rmSync(lockPath, { force: true })
      else if (Date.now() > deadline) throw new Error(`lock ${lockPath} held for more than ${WAIT_MS} ms`)
      else Atomics.wait(SLEEPER, 0, 0, POLL_MS)
    }
  }
  try {
    return fn()
  } finally {
    fs.rmSync(lockPath, { force: true })
  }
}

/** How long `withAsyncFileLock` waits, and when its lock counts as abandoned: an API call or two, a slow one. */
const ASYNC_WAIT_MS = 120_000
const ASYNC_STALE_MS = 90_000
const ASYNC_POLL_MS = 100

/**
 * Run the async `fn` while holding the lock file `lockPath`, for work across processes that awaits (an API create
 * that must happen once per run however many workers ask at once). Waits without blocking the worker's event loop;
 * a lock older than ASYNC_STALE_MS (a killed worker) is taken over.
 */
export async function withAsyncFileLock<T>(lockPath: string, fn: () => Promise<T>): Promise<T> {
  const deadline = Date.now() + ASYNC_WAIT_MS
  for (;;) {
    try {
      fs.closeSync(fs.openSync(lockPath, 'wx'))
      break
    } catch (error) {
      if (!isExists(error)) throw error
      const age = Date.now() - (fs.statSync(lockPath, { throwIfNoEntry: false })?.mtimeMs ?? Date.now())
      if (age > ASYNC_STALE_MS) fs.rmSync(lockPath, { force: true })
      else if (Date.now() > deadline) throw new Error(`lock ${lockPath} held for more than ${ASYNC_WAIT_MS} ms`)
      else await new Promise((resolve) => setTimeout(resolve, ASYNC_POLL_MS))
    }
  }
  try {
    return await fn()
  } finally {
    fs.rmSync(lockPath, { force: true })
  }
}
