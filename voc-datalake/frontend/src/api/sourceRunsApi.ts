/**
 * @fileoverview Start a plugin's ingestor by hand (`POST /sources/{source}/run`,
 * admin-only, `integrations_handler.py`), for the assistant's `run_source` tool.
 *
 * Its own module (not `api.runSource` in `client.ts`) so the call goes through
 * the imported `fetchApi` — the seam the approval-card specs and the plan
 * write-request lockstep observe. No body: every app config of the source runs.
 *
 * An answer without a run id is a failure ({@link RunNotStartedError}), never a
 * run with an empty id: the route names the run it recorded, and a run nobody
 * can find was not started.
 *
 * @module api/sourceRunsApi
 */
import { post, runScope } from './requestKit'
import { fetchApi } from './client'
import { parseRunStarted } from '../pages/Scrapers/sourceRunStatus'

/** `POST /sources/{source}/run` answered without the id of the run it recorded. */
export class RunNotStartedError extends Error {
  constructor(source: string) {
    super(`The ${source} import was not started: the server named no run. Try again.`)
    this.name = 'RunNotStartedError'
  }
}

export async function startSourceRun(source: string): Promise<{ execution_id: string }> {
  const raw = await fetchApi<unknown>(`/sources/${encodeURIComponent(source)}/run`, post(), runScope(source))
  const executionId = parseRunStarted(raw)
  if (executionId === undefined) throw new RunNotStartedError(source)
  return { execution_id: executionId }
}
