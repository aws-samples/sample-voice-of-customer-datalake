/**
 * Direct API access with a role's id token (the same header the SPA sends).
 * Used to resolve ids for screens, for the GET sweep, and to prove cleanup.
 * Response bodies are never written to disk by these helpers.
 */
import { MOCK, apiUrl, runWorkspaceSlug, type Role } from './env'
import { isRecord } from './guards'
import { idTokenFor } from './session'
import { e2eFetch, type ExpectedStatuses } from './trafficTag'

export interface ApiResult {
  status: number
  ms: number
  bytes: number
  body: unknown
}

/**
 * `expect`: the 4xx statuses this call is MEANT to be refused with, so the log sweep counts them as expected.
 * `workspace`: the workspace id the call acts in, sent as `X-Workspace-Id` as the SPA does inside `/workspace/{slug}/`
 * (docs/multi-workspace.md); absent, the run's workspace (`E2E_WORKSPACE`, lib/env.ts) when one is set; `null`, or
 * absent without one, the call acts outside any workspace (the deployment's own data).
 */
export interface ApiCallOptions {
  expect?: ExpectedStatuses
  workspace?: string | null
}

/** The run's workspace id per role, read once per process: each role's own list proves it is a member. */
const runWorkspaceIds = new Map<Role, Promise<string>>()

/** The id of the workspace `slug` in `role`'s own `GET /me/workspaces`; throws when the role is not a member. */
async function memberWorkspaceId(role: Role, slug: string): Promise<string> {
  const result = await apiCall(role, 'GET', '/me/workspaces', undefined, { workspace: null })
  const row = listOf(result.body, 'workspaces').find((workspace) => workspace['slug'] === slug)
  const id = stringField(row, 'id')
  if (id === undefined) {
    throw new Error(`E2E_WORKSPACE=${slug}: the ${role} test user is not a member of it (GET /me/workspaces answered ${result.status})`)
  }
  return id
}

/** The workspace a call names: its own, none (`null`), else the run's (`E2E_WORKSPACE`; never on the mock). */
async function workspaceOf(role: Role, workspace: string | null | undefined): Promise<string | null> {
  if (workspace !== undefined) return workspace
  const slug = MOCK ? null : runWorkspaceSlug()
  if (slug === null) return null
  let id = runWorkspaceIds.get(role)
  if (id === undefined) {
    id = memberWorkspaceId(role, slug)
    runWorkspaceIds.set(role, id)
  }
  return id
}

/** The id of the workspace the run acts in as `role` (`E2E_WORKSPACE`), or null outside one (and on the mock). */
export function runWorkspaceId(role: Role): Promise<string | null> {
  return workspaceOf(role, undefined)
}

/**
 * The dev mock has no login: it answers every caller as its admin, unless `x-mock-board-viewer: user` makes the call a
 * second, non-admin app user (e2e.user@example.com, mock-feature-requests.js), as the live suite's e2e-user is.
 */
function mockHeaders(role: Role): Record<string, string> {
  return role === 'user' ? { 'Content-Type': 'application/json', 'x-mock-board-viewer': 'user' } : { 'Content-Type': 'application/json' }
}

/** The methods `apiCall` sends again after a transient network failure: reads, which change nothing. */
const RETRIED_METHODS: ReadonlySet<string> = new Set(['GET', 'HEAD'])
/** The waits before each new try of a read (two more tries at most). */
const NETWORK_RETRY_DELAYS_MS: readonly number[] = [500, 2_000]

/** Node's fetch rejects with `TypeError: fetch failed` when the socket fails before any answer (no status at all). */
function isNetworkFailure(error: unknown): boolean {
  return error instanceof TypeError && error.message === 'fetch failed'
}

/**
 * `send`, tried again after a transient network failure when `method` is a read (8.00.00 live run: a `fetch failed`
 * from the runner while eight shards ran at once). A write is never sent twice: it may have landed before the socket
 * failed. Any answer, a 5xx included, is returned as it is: only a failure with no answer is retried.
 */
export async function sendWithReadRetry(method: string, send: () => Promise<Response>, delays: readonly number[] = NETWORK_RETRY_DELAYS_MS): Promise<Response> {
  try {
    return await send()
  } catch (error) {
    const [delay, ...rest] = delays
    if (delay === undefined || !RETRIED_METHODS.has(method.toUpperCase()) || !isNetworkFailure(error)) throw error
    await new Promise((resolve) => setTimeout(resolve, delay))
    return sendWithReadRetry(method, send, rest)
  }
}

export async function apiCall(role: Role, method: string, path: string, body?: unknown, options: ApiCallOptions = {}): Promise<ApiResult> {
  const started = performance.now()
  const headers: Record<string, string> = MOCK ? mockHeaders(role) : { Authorization: idTokenFor(role), 'Content-Type': 'application/json' }
  const workspace = await workspaceOf(role, options.workspace)
  if (workspace !== null) headers['X-Workspace-Id'] = workspace
  const response = await sendWithReadRetry(method, () => e2eFetch(`${apiUrl()}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  }, { expect: options.expect }))
  return resultOf(response, started)
}

/** How much of a non-JSON body an `ApiResult` keeps (enough to read an error page, never a whole one). */
const TEXT_BODY_PREVIEW_CHARS = 300

/** A fetch response as an `ApiResult`: JSON body when it parses, else the start of the text. */
export async function resultOf(response: Response, started: number): Promise<ApiResult> {
  const text = await response.text()
  const ms = Math.round(performance.now() - started)
  const parsed: unknown = (() => {
    try {
      return JSON.parse(text)
    } catch {
      return text.slice(0, TEXT_BODY_PREVIEW_CHARS)
    }
  })()
  return { status: response.status, ms, bytes: text.length, body: parsed }
}

/** The array under `key` in a JSON object body (lenient: [] when absent). */
export function listOf(body: unknown, key: string): Array<Record<string, unknown>> {
  if (!isRecord(body)) return []
  const value = body[key]
  return Array.isArray(value) ? value.filter(isRecord) : []
}

export function stringField(item: Record<string, unknown> | undefined, ...keys: string[]): string | undefined {
  if (item === undefined) return undefined
  for (const key of keys) {
    const value = item[key]
    if (typeof value === 'string' && value !== '') return value
  }
  return undefined
}
