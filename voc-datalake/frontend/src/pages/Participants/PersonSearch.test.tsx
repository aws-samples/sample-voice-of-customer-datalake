/**
 * @fileoverview Finding an existing person: typing searches the people, someone already chosen is never
 * offered again, "No one matches." when nobody is left, and picking a person hands them on and clears
 * the search.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import PersonSearch from './PersonSearch'
import { participantRoutes } from './participants-fixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

/** The search over the fixture people (Ana Lopez, Dev Shah), with `excludeIds` already chosen. */
function renderSearch(excludeIds: readonly string[] = []) {
  const user = userEvent.setup()
  const onPick = vi.fn()
  routeFetchApi(participantRoutes(), { ignoreQuery: true })
  renderWithQueryClient(<PersonSearch label="Add a person" excludeIds={excludeIds} onPick={onPick} />)
  return { user, onPick, box: screen.getByRole('searchbox', { name: 'Add a person' }) }
}

beforeEach(() => {
  resetFetchApi()
})

describe('PersonSearch', () => {
  it('reads nobody before anything is typed', () => {
    renderSearch()
    expect(fetchApi.mock.calls).toStrictEqual([])
  })

  it('lists the people matching what is typed, with their email', async () => {
    const { user, box } = renderSearch()
    await user.type(box, 'example')
    const results = await screen.findByRole('list', { name: 'Matching people' })
    expect(results).toHaveTextContent('Ana Lopez')
    expect(results).toHaveTextContent('dev.shah@acme.example')
  })

  it('never offers someone already chosen', async () => {
    const { user, box } = renderSearch(['per_dev'])
    await user.type(box, 'example')
    expect(await screen.findByRole('button', { name: /Ana Lopez/ })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Dev Shah/ })).not.toBeInTheDocument()
  })

  it('says no one matches when every match is already chosen', async () => {
    const { user, box } = renderSearch(['per_ana', 'per_dev'])
    await user.type(box, 'example')
    expect(await screen.findByText('No one matches.')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Matching people' })).not.toBeInTheDocument()
  })

  it('hands the picked person on and clears the search', async () => {
    const { user, onPick, box } = renderSearch()
    await user.type(box, 'ana')
    await user.click(await screen.findByRole('button', { name: /Ana Lopez/ }))
    expect(onPick).toHaveBeenCalledWith(expect.objectContaining({ person_id: 'per_ana', email: 'ana.lopez@example.com' }))
    expect(box).toHaveValue('')
  })
})
