/**
 * `apiCall`'s network retry (lib/api.ts `sendWithReadRetry`, 8.00.00 live run: a read after a DELETE failed with
 * `TypeError: fetch failed` while eight shards ran at once). Only a read is sent again, only after a failure with no
 * answer, at most twice; a write is never sent twice, and any answer (a 5xx too) is returned as it is.
 */
import { expect, test } from '@playwright/test'
import { sendWithReadRetry } from '../lib/api'

const NO_WAIT: readonly number[] = [0, 0]

/** A `send` that fails with `failures` in order, then answers `status`; counts its calls. */
function flakySend(failures: readonly unknown[], status = 200): { send: () => Promise<Response>; calls: () => number } {
  const state = { calls: 0 }
  return {
    send: async () => {
      const failure = failures[state.calls]
      state.calls += 1
      if (failure !== undefined) throw failure
      return new Response('{}', { status })
    },
    calls: () => state.calls,
  }
}

test('a read is sent again after a network failure, and answers', async () => {
  const flaky = flakySend([new TypeError('fetch failed')])
  expect((await sendWithReadRetry('GET', flaky.send, NO_WAIT)).status).toBe(200)
  expect(flaky.calls()).toBe(2)
})

test('a read is tried three times at most', async () => {
  const flaky = flakySend([new TypeError('fetch failed'), new TypeError('fetch failed'), new TypeError('fetch failed')])
  await expect(sendWithReadRetry('GET', flaky.send, NO_WAIT)).rejects.toThrow('fetch failed')
  expect(flaky.calls()).toBe(3)
})

test('a write is never sent twice', async () => {
  for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) {
    const flaky = flakySend([new TypeError('fetch failed')])
    await expect(sendWithReadRetry(method, flaky.send, NO_WAIT), method).rejects.toThrow('fetch failed')
    expect(flaky.calls(), method).toBe(1)
  }
})

test('an answer, a 5xx included, and any other error are not retried', async () => {
  const answered = flakySend([], 503)
  expect((await sendWithReadRetry('GET', answered.send, NO_WAIT)).status).toBe(503)
  expect(answered.calls()).toBe(1)
  const other = flakySend([new Error('boom')])
  await expect(sendWithReadRetry('GET', other.send, NO_WAIT)).rejects.toThrow('boom')
  expect(other.calls()).toBe(1)
})
