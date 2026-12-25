/**
 * A project's cited requests on a page loaded inside a workspace (8.00.00): its evidence is that workspace's boards'
 * requests, so they open there, the document's links under the workspace's own address.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../../workspace/workspacePath', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../workspace/workspacePath')>(),
  PAGE_BASENAME: '/workspace/acme',
  pageHref: (path: string) => `/workspace/acme${path}`,
}))

const { default: FeedbackCorpus } = await import('./FeedbackCorpus')
const { linkFeatureRequestCitations } = await import('./featureRequestCitations')

describe('a project\'s cited requests in a workspace', () => {
  it('lists the requests as links that open each on its board, once asked', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><FeedbackCorpus feedbackIds={['r1']} featureRequestIds={['fr_1']} /></MemoryRouter>)
    await user.click(screen.getByRole('button', { name: 'Show requests' }))
    expect(screen.getByRole('link', { name: 'Request fr_1' })).toHaveAttribute('href', '/feature-requests/requests/fr_1')
  })

  it('links a document\'s citations under the workspace\'s address, the visible text unchanged', () => {
    expect(linkFeatureRequestCitations('As asked [FR:fr_1].'))
      .toBe(String.raw`As asked [\[FR:fr_1\]](/workspace/acme/feature-requests/requests/fr_1).`)
  })
})
