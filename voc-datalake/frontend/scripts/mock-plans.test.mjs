#!/usr/bin/env node

/**
 * The dev mock's failing plan (mock-plans.js, `pl_0a1b2c3d4e5f`; e2e/tests/plan-retry.spec.ts drives it in a browser)
 * against the conductor's retry (shared/plans_store.py offer_retry): its first step fails once and pauses on its retry
 * (the error on the step, `pending.retry`, the step after it still pending), a card's other fingerprint is refused,
 * and Retry runs the step again and the plan goes on to the end, the error gone.
 *
 * Run: node --test scripts/mock-plans.test.mjs
 */

import { strict as assert } from 'node:assert'
import { describe, it } from 'node:test'
import { mockCaller, useMockServer } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)
const PLAN = '/agents/plans/pl_0a1b2c3d4e5f'
const ERROR = 'The projects service did not answer in time.'

/** The plan after `polls` reads (each read moves it one step). */
async function poll(polls) {
  let plan
  for (let read = 0; read < polls; read += 1) {
    const [status, body] = await call('GET', PLAN)
    assert.equal(status, 200)
    plan = body.plan
  }
  return plan
}

const stepOf = (plan, id) => plan.steps.find((step) => step.id === id)

describe('the mock plan whose first step fails once', () => {
  it('pauses on its retry, refuses another card, and Retry runs it again to the end', async () => {
    // (read 1: running, s1 started; read 2: s1 fails and pauses; read 3: still paused, nothing moves)
    const offered = await poll(3)
    assert.equal(offered.status, 'running')
    const failed = stepOf(offered, 's1')
    assert.equal(failed.status, 'needs_approval')
    assert.equal(failed.error, ERROR)
    assert.deepEqual({ ...failed.pending, fingerprint: undefined }, {
      retry: true, pinned: true, tool: 'create_project', args: { name: 'Acme loyalty' }, reason: ERROR, fingerprint: undefined })
    assert.match(failed.pending.fingerprint, /^[0-9a-f]{64}$/)
    assert.equal(stepOf(offered, 's2').status, 'pending')

    const [stale] = await call('POST', `${PLAN}/steps/s1/approve`, { fingerprint: 'e'.repeat(64) })
    assert.equal(stale, 409)

    const [approved, body] = await call('POST', `${PLAN}/steps/s1/approve`, { fingerprint: failed.pending.fingerprint })
    assert.equal(approved, 200)
    const retried = stepOf(body.plan, 's1')
    assert.equal(retried.status, 'pending')
    assert.equal(retried.error, undefined)
    assert.equal(retried.pending, undefined)

    // (s1 started again, s1 done, s2 started, s2 done)
    const finished = await poll(4)
    assert.equal(finished.status, 'completed')
    assert.deepEqual(finished.steps.map((step) => step.status), ['done', 'done'])
  })
})
