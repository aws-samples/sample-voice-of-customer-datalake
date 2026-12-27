/**
 * (8.00.00) engineeringRunNotices.ts: the run monitor re-reads a run on its `engineering_run` notices (the inbox
 * router's, to the run's starter), a burst as one re-read; its poll slows only once the page has heard the run.
 */
import { renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { deliverNotice, setRealtimeLive } from '../../realtime/hub'
import { SUBSCRIBED_JOB_POLL_INTERVAL_MS } from '../../realtime/jobRefresh'
import { createQueryWrapper, createTestQueryClient } from '../../test/query-client'
import { runPollInterval, useEngineeringRunNotices } from './engineeringRunNotices'

/** A run's notice, as the router sends it (lambda/engineering/bus/notices.py). */
const runNotice = (runId: string, status = 'task.done') =>
  ({ type: 'job' as const, job_id: runId, job_type: 'engineering_run', status })

const readAgain = (runId: string) => [
  ['engineering-runs', runId, 'overview'], ['engineering-runs', runId, 'board'],
  ['engineering-runs', runId, 'conversation'], ['engineering-runs', runId, 'thread'],
]

function mount(runId: string, live = true) {
  const queryClient = createTestQueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries').mockResolvedValue()
  const view = renderHook(({ on }: { on: boolean }) => { useEngineeringRunNotices(runId, on) },
    { wrapper: createQueryWrapper(queryClient), initialProps: { on: live } })
  const keys = () => invalidate.mock.calls.map(([filters]) => filters?.queryKey)
  return { keys, view }
}

beforeEach(() => {
  vi.useFakeTimers()
  setRealtimeLive(false)
})
afterEach(() => {
  setRealtimeLive(false)
  vi.useRealTimers()
})

describe('useEngineeringRunNotices', () => {
  it("re-reads the run's overview, board, conversation and threads once for a burst of its notices", () => {
    const { keys } = mount('run-burst')
    for (const status of ['task.claimed', 'task.progress', 'task.done']) deliverNotice(runNotice('run-burst', status))
    expect(keys()).toStrictEqual([])
    vi.advanceTimersByTime(1000)
    expect(keys()).toStrictEqual(readAgain('run-burst'))
  })

  it("ignores another run's notice and another job's", () => {
    const { keys } = mount('run-mine')
    deliverNotice(runNotice('run-other'))
    deliverNotice({ type: 'job', job_id: 'run-mine', job_type: 'erasure', status: 'completed' })
    vi.advanceTimersByTime(1000)
    expect(keys()).toStrictEqual([])
  })

  it('re-reads on a (re)connect: a notice may have been missed', () => {
    const { keys } = mount('run-reconnect')
    setRealtimeLive(true)
    vi.advanceTimersByTime(1000)
    expect(keys()).toStrictEqual(readAgain('run-reconnect'))
  })

  it('listens only while the run is under way, and drops a pending re-read on unmount', () => {
    const ended = mount('run-ended', false)
    deliverNotice(runNotice('run-ended'))
    vi.advanceTimersByTime(1000)
    expect(ended.keys()).toStrictEqual([])
    const live = mount('run-unmounted')
    deliverNotice(runNotice('run-unmounted'))
    live.view.unmount()
    vi.advanceTimersByTime(1000)
    expect(live.keys()).toStrictEqual([])
  })
})

describe('runPollInterval', () => {
  it('keeps the poll for a run this page has not heard, push live or not', () => {
    setRealtimeLive(true)
    expect(runPollInterval('run-unheard', 5000)).toBe(5000)
  })

  it("slows once the page heard the run's notice, only while push is live", () => {
    mount('run-heard')
    deliverNotice(runNotice('run-heard'))
    expect(runPollInterval('run-heard', 5000)).toBe(5000)
    setRealtimeLive(true)
    expect(runPollInterval('run-heard', 5000)).toBe(SUBSCRIBED_JOB_POLL_INTERVAL_MS)
    expect(runPollInterval('run-heard', 15_000)).toBe(15_000)
  })
})
