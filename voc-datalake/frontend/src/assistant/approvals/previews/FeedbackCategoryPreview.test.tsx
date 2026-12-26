/**
 * @fileoverview The `set_feedback_category` card: it quotes the review (cleaned, cut at 200 characters), shows its
 * category and subcategory before and after, and warns when the proposed category is not one the person can see
 * (the route would refuse it), but not while the categories are still loading.
 */
import { screen } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderWithQueryClient } from '../../../test/query-client'
import { FeedbackCategoryPreview } from './FeedbackCategoryPreview'

const getFeedbackById = vi.hoisted(() => vi.fn())
vi.mock('../../../api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../../api/client')>()
  return { ...actual, api: { ...actual.api, getFeedbackById } }
})

const visible = vi.hoisted(() => ({ categories: [{ name: 'billing' }], isLoading: false }))
vi.mock('../../../hooks/useCategories', () => ({ useVisibleCategories: () => visible }))

const WARNING = /is not one you can see/

function show(originalText: string, category = 'billing', subcategory?: string): void {
  getFeedbackById.mockResolvedValue({ feedback_id: 'fb_1', original_text: originalText, category: 'delivery', subcategory: 'late' })
  renderWithQueryClient(<FeedbackCategoryPreview args={{ feedback_id: 'fb_1', category, subcategory }} />)
}

beforeEach(() => {
  getFeedbackById.mockReset()
  visible.categories = [{ name: 'billing' }]
  visible.isLoading = false
})

describe('the review quote', () => {
  it.each([
    ['without its markdown escapes', 'Works great\\. 5\\* service', 'Works great. 5* service'],
    ['cut at 200 characters', 'a'.repeat(250), `${'a'.repeat(200)}…`],
  ])('quotes the review %s', async (_label, text, quoted) => {
    show(text)

    expect(await screen.findByText(quoted)).toBeInTheDocument()
  })

  it('quotes nothing for a review without text', async () => {
    show('')

    expect(await screen.findByText('delivery')).toBeInTheDocument()
    expect(screen.queryByRole('blockquote')).not.toBeInTheDocument()
  })
})

describe('the category change', () => {
  it('shows the stored category and subcategory beside the proposed ones', async () => {
    show('Late again.', 'billing', 'refunds')

    expect(await screen.findByText('delivery')).toBeInTheDocument()
    expect(screen.getByText('late')).toBeInTheDocument()
    expect(screen.getByText('refunds')).toBeInTheDocument()
    expect(getFeedbackById).toHaveBeenCalledWith('fb_1')
  })

  it('shows no proposed subcategory as empty, and no warning for a visible category', async () => {
    show('Late again.')

    expect(await screen.findByText('late')).toBeInTheDocument()
    expect(screen.getByText('(empty)')).toBeInTheDocument()
    expect(screen.queryByText(WARNING)).not.toBeInTheDocument()
  })

  it('warns that a category the person cannot see will be refused', async () => {
    show('Late again.', 'pricing')

    expect(await screen.findByText('The category “pricing” is not one you can see — the change will be refused.')).toBeInTheDocument()
  })

  it('does not warn while the categories are still loading', async () => {
    visible.categories = []
    visible.isLoading = true
    show('Late again.', 'pricing')

    expect(await screen.findByText('delivery')).toBeInTheDocument()
    expect(screen.queryByText(WARNING)).not.toBeInTheDocument()
  })
})
