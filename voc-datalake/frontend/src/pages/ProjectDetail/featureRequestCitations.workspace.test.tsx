/**
 * A project's cited requests on a page loaded inside a workspace (7.455.00): they are the deployment's requests while
 * the projects' switch is off, which a workspace's own boards never hold, so they are shown unlinked there.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../../workspace/workspacePath', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../workspace/workspacePath')>(),
  PAGE_BASENAME: '/workspace/acme',
}))

const { default: FeedbackCorpus } = await import('./FeedbackCorpus')
const { citationsOpen, linkFeatureRequestCitations } = await import('./featureRequestCitations')

describe('a project\'s cited requests in a workspace', () => {
  it('lists the requests by id, unlinked, once asked', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><FeedbackCorpus feedbackIds={['r1']} featureRequestIds={['fr_1']} /></MemoryRouter>)
    await user.click(screen.getByRole('button', { name: 'Show requests' }))
    expect(screen.getByText('Request fr_1')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Request fr_1' })).not.toBeInTheDocument()
  })

  it('leaves a document\'s citations as they are written', () => {
    expect(citationsOpen()).toBe(false)
    expect(linkFeatureRequestCitations('As asked [FR:fr_1].')).toBe('As asked [FR:fr_1].')
  })
})
