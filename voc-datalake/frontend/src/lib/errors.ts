/**
 * @fileoverview Custom error classes for the VoC frontend.
 * @module lib/errors
 */

/** Thrown when the user's session has expired or is invalid. */
export class AuthError extends Error {
  constructor(message = 'Session expired. Please login again.') {
    super(message)
    this.name = 'AuthError'
  }
}

/** Thrown when a required configuration is missing or not loaded. */
export class ConfigError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ConfigError'
  }
}

/** A refused repeat's account of the import it repeats (`ApiError.imported`): how many it queued, and when (ISO 8601). */
export interface ImportedBefore {
  readonly count: number
  readonly at: string
}

/** Thrown when an API request fails with a non-OK status. */
export class ApiError extends Error {
  readonly status: number
  /** The machine-readable `code` the body carried beside its `error` (lambda/shared/exceptions.py
   *  `ApiError.code`, e.g. `addressed_some_full`), when it sent one: read it, never the sentence. */
  readonly code: string | undefined
  /** The run an error body names (`run_id`: an engineering run's start that may have written it), if any. */
  readonly runId: string | undefined
  /** The readiness checks an engineering Enable's 409 names as failing (`checks`), as sent:
   *  api/engineeringReadinessApi.ts reads them. */
  readonly checks: unknown[] | undefined
  /** What a refused repeat already did (`imported`: a paste confirmed again, 7.184.00: its first import's queued
   *  reviews and when), if the body said. */
  readonly imported: ImportedBefore | undefined
  /** The erasure a second start's 409 names as running (`running_job`, 8.00.00 FX5), as sent:
   *  api/sourceProfilesApi.ts `runningErasureOf` reads it. */
  readonly runningJob: unknown

  constructor(status: number, message = `API Error: ${String(status)}`, code?: string, runId?: string, checks?: unknown[],
    imported?: ImportedBefore, runningJob?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.runId = runId
    this.checks = checks
    this.imported = imported
    this.runningJob = runningJob
  }
}

/** The machine-readable code of a failed request (see `ApiError.code`), or null. */
export function apiErrorCode(error: unknown): string | null {
  return error instanceof ApiError ? error.code ?? null : null
}

/**
 * The server's own reason a request failed — the `error`/`message` of its 4xx
 * body, e.g. "No feedback data found for the given filters" — or null when it
 * sent none (the ApiError then carries only its default `API Error: {status}`)
 * or the failure is not an ApiError at all (no answer, a bug).
 */
export function serverReason(error: unknown): string | null {
  if (!(error instanceof ApiError)) return null
  return error.message === new ApiError(error.status).message ? null : error.message
}

const TOO_MANY_REQUESTS = 429

/**
 * The server's reason for a refusal that trying again cannot fix (a 4xx with a reason: the version's
 * HTML is gone, an early spec), or null when "try again" is the right answer: a 5xx, no answer at all,
 * a refusal without a reason, and a 429 (a throttle passes; its reason is no instruction).
 */
export function refusalReason(error: unknown): string | null {
  if (!(error instanceof ApiError) || error.status < 400 || error.status >= 500 || error.status === TOO_MANY_REQUESTS) return null
  return serverReason(error)
}
