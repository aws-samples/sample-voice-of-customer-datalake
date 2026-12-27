/**
 * @fileoverview A review stored while the AI service was out (`enrichment: 'pending'`, 8.00.00, G177) reads "Not
 * analysed yet" in the feedback list (FeedbackCard), the detail page and the review modal (both render
 * FeedbackDetailContent's sections), never "Other"; its category is a label, not a filter, until the re-enrich pass
 * fills it. Before 8.00.00 the schema dropped the mark and every view showed "Other".
 */
import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { render } from '../../test/test-utils'
import FeedbackCard from './FeedbackCard'
import TagsSection from '../../pages/FeedbackDetail/FeedbackTags'
import { ClassificationSection } from '../../pages/FeedbackDetail/FeedbackDetailParts'
import { normalizeFeedbackItem } from '../../api/feedbackSchema'
import type { FeedbackItem } from '../../api/types'

/** A pending review as the API answers it: no category, sentiment, urgency or persona, the mark. */
const RAW_PENDING = {
  feedback_id: 'p1', source_id: 'p1', source_platform: 'manual_import', source_channel: 'review',
  original_text: 'The checkout page froze twice', original_language: 'en', processed_at: '2026-12-20T08:00:00Z',
  source_created_at: '2026-12-20T08:00:00Z', enrichment: 'pending',
}
const pending: FeedbackItem = normalizeFeedbackItem(RAW_PENDING)
const enriched: FeedbackItem = normalizeFeedbackItem({ ...RAW_PENDING, enrichment: undefined, category: 'other' })

describe('the feedback schema keeps the pending mark', () => {
  it('reads enrichment: pending, and anything else as absent', () => {
    expect(pending.enrichment).toBe('pending')
    expect(normalizeFeedbackItem({ ...RAW_PENDING, enrichment: 'done' }).enrichment).toBeUndefined()
  })
})

describe('a pending review in the feedback list', () => {
  it('shows Not analysed yet, never Other', () => {
    render(<FeedbackCard feedback={pending} />)
    expect(screen.getByText('Not analysed yet')).toBeInTheDocument()
    expect(screen.queryByText('Other')).not.toBeInTheDocument()
  })

  it('says why on the label', () => {
    render(<FeedbackCard feedback={pending} />)
    // A <Tooltip kind="description"> (no native title): the reason is the label's accessible description.
    expect(screen.getByText('Not analysed yet')).toHaveAccessibleDescription(/AI service/)
  })

  it('still shows an enriched review\'s Other as before', () => {
    render(<FeedbackCard feedback={enriched} />)
    expect(screen.getByText('Other')).toBeInTheDocument()
    expect(screen.queryByText('Not analysed yet')).not.toBeInTheDocument()
  })
})

describe('a pending review on the detail page and in the review modal', () => {
  it('reads Not analysed yet in its classification, with why', () => {
    render(<ClassificationSection feedback={pending} editable={false} />)
    expect(screen.getByText('Not analysed yet')).toBeInTheDocument()
    expect(screen.getByText(/analysed automatically once the service is back/)).toBeInTheDocument()
    expect(screen.queryByText('Other')).not.toBeInTheDocument()
  })

  it('shows its category as a label, not a Categories filter', () => {
    const onOpen = vi.fn()
    render(<TagsSection feedback={pending} onOpen={onOpen} />)
    const label = screen.getByText('Not analysed yet')
    expect(label.closest('button')).toBeNull()
    expect(screen.queryByText('Other')).not.toBeInTheDocument()
  })
})
