/**
 * @fileoverview One change to a connection's benchmark case (useBenchCaseChange.ts): a saved change reads the
 * connection's cases again and closes; a 409 reads them again and says the case moved; any other refusal is said in the
 * server's words and reads nothing again.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { act, renderHook, waitFor } from '@testing-library/react'
import { createQueryWrapper, createTestQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { ApiError } from '../../lib/errors'
import { engineeringBenchCasesKeys } from '../../api/engineeringBenchCasesApi'
import type { BenchCaseChange } from '../../api/engineeringBenchCasesApi'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { useBenchCaseChange } = await import('./useBenchCaseChange')

const CASE_PATH = '/agents/engineering/connections/storefront/benchmark-cases/cart-total-bug'
const LINE = { id: 'cart-total-bug', version: 3, kind: 'bug', title: 'A cart of one item totals zero', retired: true, by: 'admin-demo', at: '2026-11-20T09:00:00Z' }
const RETIRE: BenchCaseChange = { expected_version: 2, retired: true, reason: 'The cart was rewritten.' }
const LIST_KEY = engineeringBenchCasesKeys.list('storefront')

function renderChange() {
  const client = createTestQueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  const onDone = vi.fn()
  const view = renderHook(() => useBenchCaseChange('storefront', onDone), { wrapper: createQueryWrapper(client) })
  const run = () => { act(() => { view.result.current.run({ caseId: 'cart-total-bug', change: RETIRE }) }) }
  return { view, invalidate, onDone, run }
}

beforeEach(() => { resetFetchApi() })

describe('useBenchCaseChange', () => {
  it('sends the change to the case, reads the connection\'s cases again and closes', async () => {
    routeFetchApi({ [`PUT ${CASE_PATH}`]: () => ({ connection: 'storefront', case: LINE }) })
    const { view, invalidate, onDone, run } = renderChange()
    run()
    await waitFor(() => { expect(onDone).toHaveBeenCalledTimes(1) })
    expect(sentFetchApiBody(CASE_PATH, 'PUT')).toStrictEqual(RETIRE)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: LIST_KEY })
    expect(view.result.current.failure).toBeNull()
  })

  it('says the case moved on a 409, reads the cases again and stays open', async () => {
    routeFetchApi({ [`PUT ${CASE_PATH}`]: () => { throw new ApiError(409, 'the case changed since you opened it: read it again') } })
    const { view, invalidate, onDone, run } = renderChange()
    run()
    await waitFor(() => { expect(view.result.current.failure).toStrictEqual({ kind: 'changed' }) })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: LIST_KEY })
    expect(onDone).not.toHaveBeenCalled()
  })

  it('says any other refusal in the server\'s words and reads nothing again', async () => {
    const why = 'the case does not load: a case\'s kind is one of bug, feature, review'
    routeFetchApi({ [`PUT ${CASE_PATH}`]: () => { throw new ApiError(400, why) } })
    const { view, invalidate, onDone, run } = renderChange()
    run()
    await waitFor(() => { expect(view.result.current.failure).toStrictEqual({ kind: 'refused', message: why }) })
    expect(invalidate).not.toHaveBeenCalled()
    expect(onDone).not.toHaveBeenCalled()
  })

  it('refuses an answer off its shape, so a change is never taken as saved unread', async () => {
    routeFetchApi({ [`PUT ${CASE_PATH}`]: () => ({ connection: 'storefront' }) })
    const { view, onDone, run } = renderChange()
    run()
    await waitFor(() => {
      expect(view.result.current.failure).toStrictEqual({ kind: 'refused', message: 'The answer to the change was unreadable' })
    })
    expect(onDone).not.toHaveBeenCalled()
  })
})
