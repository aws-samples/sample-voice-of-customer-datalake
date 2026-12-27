/**
 * @fileoverview (8.00.00, G174) Give the go on a run waiting at a committing step (RunGiveGo.tsx): the step's go posted
 * once with its step, said as resumed, given (resume it yourself) or given already; the server's refusals in plain
 * words (not the token's owner, a step no longer waiting, anything else). Where the run workspace shows it:
 * RunWorkspace.test.tsx.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { ApiError } from '../../../lib/errors'
import type { RouteHandler } from '@test/fetchApiRoutes'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { RunGiveGo } = await import('./RunGiveGo')

const RUN = '01JDA7K3M9Q2R5T8V0W4X6Y1Z3'
const GO = `POST /agents/engineering/${RUN}/go`
const GIVEN = { by: 'person:sub', at: '2026-11-20T10:00:00Z', created: true, step: 'commit' }

function renderGiveGo(answer: RouteHandler) {
  routeFetchApi({ [GO]: answer }, { missStatus: 500 })
  const client = createTestQueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  renderWithQueryClient(<RunGiveGo runId={RUN} step="commit" />, client)
  return invalidate
}

const posted = () => fetchApi.mock.calls.filter(([path]) => path === `/agents/engineering/${RUN}/go`)

beforeEach(() => { resetFetchApi() })

describe('Give the go on a committing step', () => {
  it('says which step waits', () => {
    renderGiveGo(() => ({ go: GIVEN, resumed: true }))
    expect(screen.getByText("This run works AI-assisted: step commit commits to the run's branch, so it waits for your go."))
      .toBeInTheDocument()
  })

  it('posts its go once, with its step', async () => {
    renderGiveGo(() => ({ go: GIVEN, resumed: true }))
    const give = screen.getByRole('button', { name: 'Give the go' })
    await userEvent.click(give)
    expect(await screen.findByRole('status')).toHaveTextContent('Your go is given: step commit goes on.')
    await userEvent.click(give)
    expect(posted()).toHaveLength(1)
    expect(posted()[0]?.[1]).toMatchObject({ method: 'POST', body: JSON.stringify({ step: 'commit' }) })
  })

  it('reads the run again after its go', async () => {
    const invalidate = renderGiveGo(() => ({ go: GIVEN, resumed: true }))
    await userEvent.click(screen.getByRole('button', { name: 'Give the go' }))
    await waitFor(() => {
      expect(invalidate).toHaveBeenCalledWith({ queryKey: ['engineering-runs', RUN, 'overview'] })
    })
  })

  it.each([
    [{ go: GIVEN, resumed: false }, 'Your go is given: resume the run to go on with step commit.'],
    [{ go: { ...GIVEN, created: false }, resumed: false }, 'A go was given on this step already.'],
  ])('says what the go did (%#)', async (answer, words) => {
    renderGiveGo(() => answer)
    await userEvent.click(screen.getByRole('button', { name: 'Give the go' }))
    expect(await screen.findByRole('status')).toHaveTextContent(words)
  })

  it.each([
    [new ApiError(403, 'only the owner', 'token_owner_go'), "Only the token's owner gives this run its go."],
    [new ApiError(409, 'step commit does not wait for a go'), 'This step no longer waits for a go: the run was read again.'],
    [new ApiError(503, 'down'), 'The go could not be given: try again.'],
  ])('says the server\'s refusal (%s)', async (error, words) => {
    renderGiveGo(() => { throw error })
    await userEvent.click(screen.getByRole('button', { name: 'Give the go' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(words)
  })
})
