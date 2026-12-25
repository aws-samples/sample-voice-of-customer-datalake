/**
 * @fileoverview M3's freeze (7.551.00, docs/multi-workspace.md "The cut-over mark", step 1): a write in the
 * deployment's scope answers 503 `deployment_moving` while the deployment moves into its workspace. The SPA's generic
 * path already carries it: the client keeps the server's own sentence and code (`apiErrorFor`), pages that show the
 * server's reason show "This deployment is moving into its workspace; please try again shortly." (`serverReason`),
 * it reads as worth trying again, never as a settled refusal (`refusalReason` null, as for every 5xx), and a query
 * is retried as any 503 is (`shouldRetryQuery`). Pinned here so a change to that path keeps the answer clear.
 */
import { describe, it, expect } from 'vitest'
import { apiErrorFor } from './client'
import { shouldRetryQuery } from './queryPolicies'
import { apiErrorCode, refusalReason, serverReason } from '../lib/errors'

const MOVING = {
  success: false, error: 'This deployment is moving into its workspace; please try again shortly.',
  code: 'deployment_moving', retry_after: 60,
}
const answer = () => new Response(JSON.stringify(MOVING), { status: 503, headers: { 'Retry-After': '60' } })

describe("the freeze's 503 deployment_moving", () => {
  it('keeps its status, code and clear sentence', async () => {
    const error = await apiErrorFor(answer())
    expect([error.status, apiErrorCode(error), serverReason(error)]).toStrictEqual(
      [503, 'deployment_moving', 'This deployment is moving into its workspace; please try again shortly.'])
  })

  it('reads as worth trying again, and a query is retried as for any 503', async () => {
    const error = await apiErrorFor(answer())
    expect([refusalReason(error), shouldRetryQuery(0, error), shouldRetryQuery(1, error)]).toStrictEqual(
      [null, true, false])
  })
})
