/**
 * "What changed" (8.00.00): a reprocess job's comparison, read only once opened, in the editor's scope; each review's
 * changed fields before and after, a field holding the review's own words named but never shown, a cut list said as
 * cut, a job that changed nothing said as such, and a failed read said in words.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { renderWithQueryClient } from '@test/query-client'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { default: ReprocessChanges } = await import('./ReprocessChanges')
const { ConfigScopeContext } = await import('../../workspace/configScope')

const PATH = '/settings/categories/reprocess/rp_1/changes'
const CHANGES = {
  job_id: 'rp_1', total: 1, kept_limit: 200, truncated: false,
  items: [{
    feedback_id: 'fb_1', source_platform: 'webscraper', fields: [
      { field: 'category', values_kept: true, before: 'delivery', after: 'pricing' },
      { field: 'dimensions', values_kept: true, before: null, after: { channel: 'app' } },
      { field: 'problem_summary', values_kept: false },
    ],
  }],
}

/** Open "What changed" over `answer`: the user. */
async function openChanges(answer: () => unknown) {
  routeFetchApi({ [`GET ${PATH}`]: answer })
  const user = userEvent.setup()
  renderWithQueryClient(<ReprocessChanges jobId="rp_1" />)
  await user.click(screen.getByRole('button', { name: 'What changed' }))
  return user
}

beforeEach(() => { resetFetchApi() })

describe('ReprocessChanges', () => {
  it('reads nothing until it is opened', () => {
    routeFetchApi({ [`GET ${PATH}`]: () => CHANGES })
    renderWithQueryClient(<ReprocessChanges jobId="rp_1" />)
    expect([screen.getByRole('button', { name: 'What changed' }).getAttribute('aria-expanded'), fetchApi.mock.calls])
      .toStrictEqual(['false', []])
  })

  it("lists each field's before and after, and names a changed text without its words", async () => {
    await openChanges(() => CHANGES)
    const list = await screen.findByTestId('reprocess-changes')
    expect([...within(list).getAllByRole('listitem')].slice(1).map((item) => item.textContent)).toStrictEqual([
      'category: delivery → pricing',
      'dimensions: — → {"channel":"app"}',
      'problem_summary: text changed (not copied here)',
    ])
    expect(within(list).getByText('fb_1 · webscraper')).toBeInTheDocument()
  })

  it('says a cut list is cut, with how many changed in all', async () => {
    await openChanges(() => ({ ...CHANGES, total: 1500, truncated: true }))
    expect(await screen.findByText('The first 1 of 1,500 reviews changed are listed.')).toBeInTheDocument()
  })

  it('says when the job changed no review', async () => {
    await openChanges(() => ({ ...CHANGES, items: [], total: 0 }))
    expect(await screen.findByText('This job changed no review.')).toBeInTheDocument()
  })

  it('says when the comparison could not be read, and closes again', async () => {
    const user = await openChanges(() => { throw new Error('API Error: 500') })
    expect(await screen.findByRole('alert')).toHaveTextContent('What this job changed could not be loaded.')
    await user.click(screen.getByRole('button', { name: 'What changed' }))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it("reads the deployment's job as a deployment-wide request", async () => {
    routeFetchApi({ [`GET ${PATH}`]: () => CHANGES })
    renderWithQueryClient(
      <ConfigScopeContext.Provider value="deployment"><ReprocessChanges jobId="rp_1" /></ConfigScopeContext.Provider>,
    )
    await userEvent.click(screen.getByRole('button', { name: 'What changed' }))
    await screen.findByTestId('reprocess-changes')
    expect(fetchApi.mock.calls.map((call) => call[2])).toStrictEqual(['deployment'])
  })
})
