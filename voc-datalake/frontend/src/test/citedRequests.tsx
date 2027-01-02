/**
 * @fileoverview The corpus line's cited requests, opened as a person opens them (pages/ProjectDetail/FeedbackCorpus):
 * shared by the deployment's spec and the workspace's (featureRequestCitations.workspace.test.tsx), which mocks the
 * page's address before it imports the component, so the component is passed in.
 */
import type { ComponentProps, ComponentType } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import type FeedbackCorpus from '../pages/ProjectDetail/FeedbackCorpus'

/** Render `Corpus` with one review and the request `fr_1`, press Show requests and return the request's link. */
export async function openCitedRequest(Corpus: ComponentType<ComponentProps<typeof FeedbackCorpus>>): Promise<HTMLElement> {
  const user = userEvent.setup()
  render(<MemoryRouter><Corpus feedbackIds={['r1']} featureRequestIds={['fr_1']} /></MemoryRouter>)
  await user.click(screen.getByRole('button', { name: 'Show requests' }))
  return screen.getByRole('link', { name: 'Request fr_1' })
}
