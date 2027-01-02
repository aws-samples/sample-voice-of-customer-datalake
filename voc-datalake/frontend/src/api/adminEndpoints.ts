/**
 * @fileoverview Admin endpoint groups of the API client: Cognito user
 * administration and the system logs. Spread into `api` by `./client`; see
 * `./requestKit` for why these are factories.
 */
import { buildSearchParams, del, post, put, type FetchApi } from './requestKit'
import type {
  CognitoUser, LogsSummary, ProcessingLogEntry, ValidationLogEntry,
} from './types'
import { normalizeSystemLogs, type SystemLogs, type SystemLogsParams } from './systemLogs'
import { normalizeScraperLogs } from './scrapersSchema'
import {
  normalizeSystemEnvironment, normalizeSystemFailureQueues, normalizeSystemRequest,
  type SystemEnvironmentEntry, type SystemFailureQueues, type SystemRequest, type SystemRequestParams,
} from './systemDiagnostics'

type UserMessage = { success: boolean; message: string }

/** `/users/*` — admin only, enforced by the route. */
export function userAdminEndpoints(fetchApi: FetchApi) {
  const userPath = (username: string, suffix = '') => `/users/${encodeURIComponent(username)}${suffix}`
  return {
    getUsers: () => fetchApi<{ success: boolean; users: CognitoUser[]; message?: string }>('/users'),

    createUser: (data: {
      username: string
      email: string
      name?: string
      given_name?: string
      family_name?: string
      group: 'admins' | 'users'
    }) =>
      fetchApi<{ success: boolean; message?: string; error?: string; user?: CognitoUser }>('/users', post(data)),

    updateUserGroup: (username: string, group: 'admins' | 'users') =>
      fetchApi<UserMessage>(userPath(username, '/group'), put({ group })),

    // Update user attributes (first/last name). Used by the People editor sheet (UserNameSection).
    updateUser: (username: string, data: { given_name: string; family_name: string }) =>
      fetchApi<UserMessage & { given_name: string; family_name: string; name: string }>(userPath(username), put(data)),

    resetUserPassword: (username: string) =>
      fetchApi<UserMessage>(userPath(username, '/reset-password'), post()),

    enableUser: (username: string) => fetchApi<UserMessage>(userPath(username, '/enable'), put()),

    disableUser: (username: string) => fetchApi<UserMessage>(userPath(username, '/disable'), put()),

    deleteUser: (username: string) => fetchApi<UserMessage>(userPath(username), del()),

    // Platform admins only (403 otherwise); a grant only to an administrator (400), never a revoke of the last
    // enabled platform admin (409). docs/multi-workspace.md → Control plane.
    setPlatformAdmin: (username: string, platformAdmin: boolean) =>
      fetchApi<UserMessage>(userPath(username, '/platform-admin'), put({ platform_admin: platformAdmin })),
  }
}

/** `/logs/*` — validation failures, processing errors, scraper runs, system errors.
 *  The trail is the current workspace's (the default request scope sends its
 *  `X-Workspace-Id`; the deployment's outside one). The reads are open to every
 *  authenticated user except `GET /logs/system*` (the deployment's diagnostics,
 *  its `admins`'); `DELETE /logs/validation/{source}` (the only delete route in
 *  `logs_handler.py`) is the workspace's admins' (the deployment's `admins`
 *  outside one), enforced by the route. */
export function logsEndpoints(fetchApi: FetchApi) {
  return {
    getValidationLogs: (params?: { source?: string; days?: number; limit?: number }) =>
      fetchApi<{ logs: ValidationLogEntry[]; count: number; days: number }>(
        `/logs/validation?${buildSearchParams(params ?? {})}`,
      ),

    getProcessingLogs: (params?: { source?: string; days?: number; limit?: number }) =>
      fetchApi<{ logs: ProcessingLogEntry[]; count: number; days: number }>(
        `/logs/processing?${buildSearchParams(params ?? {})}`,
      ),

    getScraperLogs: async (scraperId: string, params?: { days?: number; limit?: number }) =>
      normalizeScraperLogs(await fetchApi<unknown>(
        `/logs/scraper/${scraperId}?${buildSearchParams(params ?? {})}`,
      )),

    getLogsSummary: (days?: number) =>
      fetchApi<{ summary: LogsSummary; days: number }>(`/logs/summary?${buildSearchParams({ days })}`),

    // The deployment's view for its `admins` (default, also from a workspace's path: as before), or (8.00.00) a
    // workspace's own lines for its admins (`'workspace'`: the request's X-Workspace-Id).
    getSystemLogs: async (params: SystemLogsParams, scope: 'workspace' | 'deployment' = 'deployment'): Promise<SystemLogs> =>
      normalizeSystemLogs(await fetchApi<unknown>(`/logs/system?${buildSearchParams(params)}`, { method: 'GET' }, scope)),

    // The three diagnostics beside it are admin-only too (shared/system_*.py).
    getSystemRequest: async (params: SystemRequestParams): Promise<SystemRequest> =>
      normalizeSystemRequest(await fetchApi<unknown>(`/logs/system/request?${buildSearchParams(params)}`)),

    getSystemFailureQueues: async (): Promise<SystemFailureQueues> =>
      normalizeSystemFailureQueues(await fetchApi<unknown>('/logs/system/queues')),

    getSystemEnvironment: async (): Promise<SystemEnvironmentEntry[]> =>
      normalizeSystemEnvironment(await fetchApi<unknown>('/logs/system/environment')),

    // Admin-only server-side (403 for anyone else), so its UI control must be gated on `useIsAdmin`.
    clearValidationLogs: (source: string) =>
      fetchApi<{ success: boolean; deleted: number }>(`/logs/validation/${source}`, del()),
  }
}
