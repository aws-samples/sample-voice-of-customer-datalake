/**
 * Environment for the production e2e suite. Every secret comes from env vars;
 * nothing here is ever logged.
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { MOCK_SPEC_NAMES } from './mock-specs'

function required(name: string): string {
  const value = process.env[name]
  if (value === undefined || value.trim() === '') {
    throw new Error(`Missing required env var ${name} (see e2e/README.md)`)
  }
  return value.trim()
}

export type Role = 'admin' | 'user'

/**
 * `E2E_MOCK=1`: the run drives the local dev mock (`PORT=… node mock-server.js` +
 * `VITE_API_ENDPOINT=… vite`), not a deployment. There is no login (a DEV build
 * without Cognito is an admin session), so direct API calls carry no token and
 * the e2e-user steps skip. This is the suite's ONE mock switch: nothing else
 * reads `E2E_MOCK` (pinned by unit/helpers.spec.ts).
 */
export const MOCK = process.env['E2E_MOCK'] === '1'

// The specs the mock run takes are in mock-specs.ts (scripts/mock-e2e.sh and the e2e docs name it); re-exported here
// for the suite.
export { MOCK_SPEC_NAMES }

/** Matches a path of one of `MOCK_SPEC_NAMES` (Playwright `testMatch`). */
export const MOCK_SPECS = new RegExp(`(?:^|/)(?:${MOCK_SPEC_NAMES.join('|')})\\.spec\\.ts$`)

export const ROLES: readonly Role[] = ['admin', 'user']

export function siteUrl(): string {
  return required('E2E_SITE').replace(/\/+$/, '')
}

export function apiUrl(): string {
  return required('E2E_API').replace(/\/+$/, '')
}

/** `WORKSPACE_SLUG` of lambda/shared/workspace_ids.py: an address a workspace may have (lib/workspaces.ts re-exports it). */
export const WORKSPACE_SLUG = /^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$/

/**
 * `E2E_WORKSPACE`: the slug of the workspace the run acts in, on a deployment born on workspaces (8.00.00: nothing
 * opens outside one, `/projects` naming none is a 409 `workspace_required`). Both test users must be its members.
 * Set, every `apiCall` names it (`X-Workspace-Id`, unless the call names another) and `site()` opens the app's pages
 * inside it (`/workspace/{slug}/…`). Unset, the run acts outside any workspace, as before.
 */
export function runWorkspaceSlug(env: Readonly<Record<string, string | undefined>> = process.env): string | null {
  const raw = (env['E2E_WORKSPACE'] ?? '').trim()
  if (raw === '') return null
  if (!WORKSPACE_SLUG.test(raw)) throw new Error(`E2E_WORKSPACE must be a workspace slug (${WORKSPACE_SLUG.source})`)
  return raw
}

/**
 * The SPA's top-level routes outside the app shell (src/routes.tsx: sign-in, the ballot, the boards, review links,
 * unsubscribe) and an address already inside a workspace: never moved into the run's workspace.
 */
const OUTSIDE_THE_APP = /^\/(?:login|vote|board|review|unsubscribe|workspace)(?:[/?#]|$)/
/** A static file the site serves (`/config.json`, `/voc-mcp-skill.md`, `/assets/…`): not a route. */
const STATIC_FILE = /^\/(?:assets\/|[^/?#]+\.[a-z0-9]+(?:[?#]|$))/i

/**
 * `pathname` (an app path with its query, as a spec writes it) inside the workspace `slug`: `/projects?x=1` →
 * `/workspace/acme/projects?x=1`, `/` → `/workspace/acme` (the router's own address of its basename's root).
 * Unchanged without a slug, for the routes outside the app shell and for static files.
 */
export function inWorkspace(pathname: string, slug: string | null): string {
  if (slug === null || !pathname.startsWith('/') || OUTSIDE_THE_APP.test(pathname) || STATIC_FILE.test(pathname)) return pathname
  const rest = /^\/(?=[?#]|$)/.test(pathname) ? pathname.slice(1) : pathname
  return `/workspace/${slug}${rest}`
}

/** An app path as the browser's address shows it in this run (`inWorkspace` with `E2E_WORKSPACE`). */
export function appPath(pathname: string): string {
  return inWorkspace(pathname, runWorkspaceSlug())
}

/**
 * The browser's `pathname` as the app's router sees it: without the leading `/workspace/{slug}` of the workspace
 * `slug` (`/workspace/acme/projects` → `/projects`, `/workspace/acme` → `/`). Any other path is unchanged.
 */
export function outsideWorkspace(pathname: string, slug: string | null): string {
  if (slug === null) return pathname
  const prefix = `/workspace/${slug}`
  if (pathname === prefix) return '/'
  return pathname.startsWith(`${prefix}/`) ? pathname.slice(prefix.length) : pathname
}

/** The page's path as the app's router sees it in this run (`outsideWorkspace` with `E2E_WORKSPACE`). */
export function routerPath(pathname: string): string {
  return outsideWorkspace(pathname, runWorkspaceSlug())
}

export function credentials(role: Role): { username: string; password: string } {
  return role === 'admin'
    ? { username: required('E2E_ADMIN_USER'), password: required('E2E_ADMIN_PASSWORD') }
    : { username: required('E2E_USER_USER'), password: required('E2E_USER_PASSWORD') }
}

// fileURLToPath, not URL.pathname: the latter keeps %20 for paths with spaces.
const HERE = path.dirname(fileURLToPath(import.meta.url))

/** JSON step records, the API sweep and the summary land here. */
export const OUT_DIR = process.env['E2E_OUT'] ?? path.resolve(HERE, '..', 'e2e-output')

/** Screenshots. */
export const SCREENS_DIR = process.env['E2E_SCREENS'] ?? path.join(OUT_DIR, 'screens')

/**
 * Where the saved sessions of a run live: `E2E_AUTH_DIR`, else `<E2E_OUT>/.auth`, else `e2e/.auth`.
 * Following E2E_OUT keeps parallel runs (shards, tracks) from overwriting each other's sessions: each
 * run's setup writes its own `<role>.json`, and a spec never reads a session another run's setup rotated.
 */
export function authDirFor(env: Readonly<Record<string, string | undefined>>): string {
  const nonEmpty = (name: string): string | null => {
    const value = env[name]?.trim()
    return value === undefined || value === '' ? null : value
  }
  const explicit = nonEmpty('E2E_AUTH_DIR')
  if (explicit !== null) return path.resolve(explicit)
  const out = nonEmpty('E2E_OUT')
  if (out !== null) return path.resolve(out, '.auth')
  return path.resolve(HERE, '..', '.auth')
}

/** Saved browser sessions (contain tokens; mode 700 / 600, gitignored, never print). */
export const AUTH_DIR = authDirFor(process.env)

/** Creates AUTH_DIR readable by the owner only (session files inside are written with mode 600). */
export function ensureAuthDir(): void {
  fs.mkdirSync(AUTH_DIR, { recursive: true, mode: 0o700 })
  fs.chmodSync(AUTH_DIR, 0o700)
}

export function storageStatePath(role: Role): string {
  return path.join(AUTH_DIR, `${role}.json`)
}

/**
 * Whether the run's saved sessions are deleted when its cleanup finishes: yes for the default folders
 * (`<E2E_OUT>/.auth`, `e2e/.auth`), which belong to this run alone. Not when `E2E_AUTH_DIR` names a
 * folder (the caller owns it, e.g. shards sharing one) or `E2E_KEEP_AUTH=1` (re-running specs by hand).
 */
export function removesAuthAfterRun(env: Readonly<Record<string, string | undefined>>): boolean {
  return (env['E2E_AUTH_DIR'] ?? '').trim() === '' && env['E2E_KEEP_AUTH'] !== '1'
}

/** Deletes the run's saved sessions (Cognito tokens): nothing secret stays on disk after a run. */
export function removeAuthDir(): void {
  if (removesAuthAfterRun(process.env)) fs.rmSync(AUTH_DIR, { recursive: true, force: true })
}

/** Prefix of every entity this suite creates; cleanup only ever touches these. */
export const E2E_PREFIX = 'e2e-'

/** The built-in workflow: shared by every deployment, never archivable (its DELETE is a 409), never in a ledger. */
export const BUILTIN_WORKFLOW_ID = 'wf_default'

/** Optional QA track tag (`s1`, `s2`…): lower-case letters and digits only. */
export const TRACK = (() => {
  const raw = (process.env['E2E_TRACK'] ?? '').trim()
  if (raw === '') return null
  if (!/^[a-z][a-z0-9]{0,15}$/.test(raw)) throw new Error('E2E_TRACK must match ^[a-z][a-z0-9]{0,15}$')
  return raw
})()

/** `<epoch ms>`, or `<track>-<epoch ms>` when E2E_TRACK is set. */
export function defaultRunId(): string {
  return TRACK === null ? `${Date.now()}` : `${TRACK}-${Date.now()}`
}

/** Set once by playwright.config.ts and inherited by every worker. */
export const RUN_ID = process.env['E2E_RUN_ID'] ?? defaultRunId()

/** Every name this run creates starts with this (`e2e-<run id>-`). */
export const RUN_PREFIX = `${E2E_PREFIX}${RUN_ID}-`

/**
 * Names this suite created, for the OPT-IN leftover sweep (E2E_SWEEP_LEFTOVERS=1).
 * Without a track: `e2e-<epoch ms>-…` (a human's "e2e-demo" never matches).
 * With one: only `e2e-<track>-<epoch ms>-…`, so a sweep never reaches another
 * track's data.
 */
export const SUITE_NAME = TRACK === null
  ? new RegExp(`^${E2E_PREFIX}\\d{12,}-`)
  : new RegExp(`^${E2E_PREFIX}${TRACK}-\\d{12,}-`)
