/**
 * The review page opened from a form's own pages (8.00.00, G215): `?form=<form id>` reaches the API's read by id and
 * the Similar read, so an in-app micro-feedback answer opens there; without it the page asks as before.
 */
import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { createTestQueryClient } from '../../test/query-client'
import { configStoreModule } from '../Categories/categories-fixtures'

const mockGetFeedbackById = vi.fn<(id: string, form: string | undefined) => Promise<unknown>>()

// (the real read normalizes the wire record, api/client.ts: a sparse one reads its defaults)
vi.mock('../../api/client', async () => {
  const { normalizeFeedbackItem } = await import('../../api/feedbackSchema')
  return { api: {
    getFeedbackById: async (id: string, form?: string) => normalizeFeedbackItem(await mockGetFeedbackById(id, form)),
    getSimilarFeedback: () => Promise.resolve({ items: [] }),
  } }
})

vi.mock('../../store/configStore', () => configStoreModule())

import FeedbackDetail from './FeedbackDetail'

function renderAt(entry: string) {
  render(
    <QueryClientProvider client={createTestQueryClient()}>
      <MemoryRouter initialEntries={[entry]}>
        <Routes>
          <Route path="/feedback/:id" element={<FeedbackDetail />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  mockGetFeedbackById.mockReset().mockResolvedValue({
    feedback_id: 'fb_1', source_platform: 'feedback_form', source_channel: 'form_fm_app', original_text: 'Thumbs up',
    original_language: 'en', sentiment_label: 'positive', sentiment_score: 0.8,
    category: 'other', urgency: 'low', tags: ['voc_app'], keywords: [], source_created_at: '2026-01-01T10:00:00Z',
    processed_at: '2026-01-01T10:05:00Z',
  })
})

describe('a review opened by its id', () => {
  it("names the form its own pages named", async () => {
    renderAt('/feedback/fb_1?form=fm_app')
    expect(await screen.findByText('Thumbs up')).toBeInTheDocument()
    expect(mockGetFeedbackById).toHaveBeenCalledWith('fb_1', 'fm_app')
  })

  it.each(['/feedback/fb_1', '/feedback/fb_1?form='])('names no form at %s', async (entry) => {
    renderAt(entry)
    expect(await screen.findByText('Thumbs up')).toBeInTheDocument()
    expect(mockGetFeedbackById).toHaveBeenCalledWith('fb_1', undefined)
  })
})
