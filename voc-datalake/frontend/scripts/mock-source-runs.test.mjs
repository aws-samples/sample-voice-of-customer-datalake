#!/usr/bin/env node

/**
 * The dev mock's source runs (mock-sources.js, mock-server.js `mockSourceRunStatus`): a run `POST /sources/{source}/run`
 * starts reads back by its `execution_id` through `GET /sources/status?run_status=…&execution_id=…`, whether or not
 * the start named an app. The assistant's run_source starts a source with no app and reads its run back before it says
 * "Started" (assistant/approvals/planExecutors.ts); without this the mock answered never_run and every such card
 * failed.
 *
 * Run: node --test scripts/mock-source-runs.test.mjs
 */

import { strict as assert } from 'node:assert'
import { describe, it } from 'node:test'
import { mockCaller, useMockServer } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)

async function readBack(source, executionId) {
  const query = new URLSearchParams({ run_status: source, execution_id: executionId })
  return call('GET', `/sources/status?${query}`)
}

describe('mock source runs', () => {
  it('reads back a run started with no app by its execution id', async () => {
    const [status, started] = await call('POST', '/sources/app_reviews_ios/run')
    assert.equal(status, 200)
    assert.ok(started.execution_id, 'the start names its run')

    const [, run] = await readBack('app_reviews_ios', started.execution_id)

    assert.equal(run.execution_id, started.execution_id)
    assert.equal(run.status, 'running')
  })

  it('answers never_run for an execution id no run of the source has', async () => {
    await call('POST', '/sources/app_reviews_ios/run')

    const [, run] = await readBack('app_reviews_ios', 'run_app_reviews_ios_nobody')

    assert.equal(run.status, 'never_run')
  })
})
