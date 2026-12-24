#!/usr/bin/env node
/**
 * `npm run dev` from the repo root: the mock API (voc-datalake/frontend/mock-server.js,
 * http://localhost:3001 — the Vite `/api` proxy and the runtime-config fallback both
 * point there) and the Vite dev server, together in one terminal.
 *
 * - If something already listens on the mock port, it is reused rather than started
 *   twice (a second mock would exit with EADDRINUSE).
 * - Ctrl+C stops both; if either exits on its own, the other is stopped too, with what it started (on Windows
 *   through `taskkill /T`, scripts/dev-npm.mjs `treeStop`).
 * - Extra arguments go to Vite: `npm run dev -- --port 5191`.
 * - Vite gets VITE_ENABLE_WORKSPACE_DELETE=true (Workspace settings offers "Delete workspace", which the mock
 *   serves) unless the environment sets it: `VITE_ENABLE_WORKSPACE_DELETE=false npm run dev` hides it.
 * - Vite gets VITE_ENABLE_VOICE=true too (a persona offers Talk, and the mock plays a fake voice session over its own
 *   WebSocket, frontend/mock-voice.js) unless the environment sets it: `VITE_ENABLE_VOICE=false npm run dev` hides it.
 * - Vite gets VITE_ENABLE_ENGINEERING=true too (the engineering agents' pages, the setup guide and the knowledge reviews,
 *   which the mock serves; the e2e mock run's setup-guide-reviews.spec.ts fails without it) unless the environment sets
 *   it: `VITE_ENABLE_ENGINEERING=false npm run dev` hides them.
 * - Under `npm run` it runs npm's own CLI with the running Node and no shell, on every platform, since Node refuses
 *   to spawn npm.cmd without one on Windows (scripts/dev-npm.mjs).
 *
 * Stdlib only, so it adds no dependency.
 */
import { spawn } from 'node:child_process'
import { createConnection } from 'node:net'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { exitTracker, npmSpawn, treeStop } from './dev-npm.mjs'

const FRONTEND_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', 'voc-datalake', 'frontend')
const MOCK_PORT = Number(process.env.PORT ?? 3001)

/** Resolves true when a server already accepts connections on `port`. */
function portInUse(port) {
  return new Promise((resolve) => {
    const socket = createConnection({ port, host: '127.0.0.1' })
    socket.once('connect', () => { socket.destroy(); resolve(true) })
    socket.once('error', () => resolve(false))
  })
}

const children = []
const exits = exitTracker()

function stopAll(code) {
  for (const child of children) {
    if (child.exitCode === null && child.signalCode === null) {
      exits.markStopped(child)
      stopTree(child)
    }
  }
  process.exitCode = exits.settle(code)
}

/** The child and what it started: `taskkill /T` on Windows, where `kill()` would leave the grandchild running. */
function stopTree(child) {
  const stop = treeStop({ platform: process.platform, pid: child.pid })
  if (stop === null) {
    child.kill('SIGTERM')
    return
  }
  spawn(stop.command, stop.args, { stdio: 'ignore', windowsHide: true }).on('error', () => child.kill('SIGTERM'))
}

/** The mock serves features a deployment turns on by flag; the dev server offers them unless the environment says otherwise. */
const DEV_ENV = {
  ...process.env,
  VITE_ENABLE_WORKSPACE_DELETE: process.env.VITE_ENABLE_WORKSPACE_DELETE ?? 'true',
  VITE_ENABLE_VOICE: process.env.VITE_ENABLE_VOICE ?? 'true',
  VITE_ENABLE_ENGINEERING: process.env.VITE_ENABLE_ENGINEERING ?? 'true',
}

function start(label, args) {
  // npm's own CLI under `npm run`, so Windows needs no shell (scripts/dev-npm.mjs).
  let npm
  try {
    npm = npmSpawn({ platform: process.platform, env: process.env, execPath: process.execPath, args })
  } catch (error) {
    console.error(error.message)
    stopAll(1)
    return
  }
  const child = spawn(npm.command, npm.args, { ...npm.options, cwd: FRONTEND_DIR, stdio: 'inherit', env: DEV_ENV })
  child.on('exit', (code, signal) => {
    const exit = exits.exitOf(child, code, signal)
    if (exit.ours) return
    if (exit.failed) console.error(`[dev] ${label} exited with code ${code}`)
    stopAll(code ?? 0)
  })
  child.on('error', (error) => {
    console.error(`[dev] could not start ${label}: ${error.message}`)
    stopAll(1)
  })
  children.push(child)
}

for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => stopAll(0))

if (await portInUse(MOCK_PORT)) {
  console.log(`[dev] mock API already running on http://localhost:${MOCK_PORT} — reusing it`)
} else {
  console.log(`[dev] starting the mock API on http://localhost:${MOCK_PORT}`)
  start('mock API', ['run', 'mock'])
}
start('Vite', ['run', 'dev', '--', ...process.argv.slice(2)])
