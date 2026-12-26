/**
 * @fileoverview (7.616.00) Agents → Registry → Use Fable for the judgement seats (JudgementFableSetting.tsx): off by
 * default, a switch that saves at once, who turned it on and when, each seat's line (Fable natively, or why it keeps its
 * model: on Kiro, Fable native-only by design), and the server's words on a failure.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { ApiError } from '../../../lib/errors'
import type { JudgementFable } from '../../../api/engineeringJudgementApi'

const state = vi.fn<() => Promise<JudgementFable>>()
const set = vi.fn<(on: boolean) => Promise<JudgementFable>>()
vi.mock('../../../api/engineeringJudgementApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../../api/engineeringJudgementApi')>(),
  engineeringJudgementApi: { state: () => state(), set: (on: boolean) => set(on) },
}))

const { JudgementFableSetting } = await import('./JudgementFableSetting')

const OFF: JudgementFable = {
  on: false, by: null, at: null,
  seats: {
    coordinator: { applies: true, model: 'fable', reason: null },
    hunter: { applies: false, model: null, reason: 'Fable runs only on the native harness' },
    'final-go': { applies: false, model: null, reason: 'Fable needs aws_review' },
  },
}
const ON: JudgementFable = { ...OFF, on: true, by: 'alice', at: '2026-12-18T11:00:00+00:00' }

beforeEach(() => {
  state.mockReset()
  set.mockReset()
})

describe('Use Fable for the judgement seats', () => {
  it('is off by default and says what turning it on does for each seat', async () => {
    state.mockResolvedValue(OFF)
    renderWithQueryClient(<JudgementFableSetting />)
    const toggle = await screen.findByRole('switch', { name: 'Use Fable for the judgement seats' })
    const seats = within(screen.getByRole('list', { name: 'What it does for each seat' })).getAllByRole('listitem')
    expect([toggle, seats.map((seat) => seat.textContent)]).toStrictEqual([expect.anything(), [
      'coordinatorruns Fable 5.2 on the native harness', 'hunterkeeps its model: Fable runs only on the native harness',
      'final-gokeeps its model: Fable needs aws_review']])
    expect(toggle).not.toBeChecked()
  })

  it('turns it on at once and says who did and when', async () => {
    state.mockResolvedValue(OFF)
    set.mockResolvedValue(ON)
    renderWithQueryClient(<JudgementFableSetting />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('switch', { name: 'Use Fable for the judgement seats' }))
    expect(await screen.findByText(/Turned on by alice/)).toBeInTheDocument()
    expect([set.mock.calls, screen.getByRole('switch')]).toStrictEqual([[[true]], expect.anything()])
    expect(screen.getByRole('switch')).toBeChecked()
  })

  it("says the server's words when the change fails", async () => {
    state.mockResolvedValue(OFF)
    set.mockRejectedValue(new ApiError(503, "the judgement seats' Fable setting could not be saved: retry"))
    renderWithQueryClient(<JudgementFableSetting />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('switch', { name: 'Use Fable for the judgement seats' }))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(
      "the judgement seats' Fable setting could not be saved: retry"))
  })
})
