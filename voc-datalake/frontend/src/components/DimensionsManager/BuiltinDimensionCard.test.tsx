/** The built-in `feedback_type` card in Settings → Dimensions: read-only, its values with what each covers. */
import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import type { Dimension } from '../../api/dimensionsSchema'

// The backfill button has its own spec (FeedbackTypeBackfill.test.tsx); here only that the card carries it.
vi.mock('./FeedbackTypeBackfill', () => ({ default: () => <div data-testid="feedback-type-backfill" /> }))

import BuiltinDimensionCard from './BuiltinDimensionCard'

const FEEDBACK_TYPE: Dimension = {
  key: 'feedback_type', label: 'Review type', infer: true, builtin: true,
  values: [
    { name: 'bug', label: 'Bug', description: 'Something does not work' },
    { name: 'praise' },
  ],
}

describe('BuiltinDimensionCard', () => {
  it('names the dimension, its key and that it is built in', () => {
    render(<BuiltinDimensionCard dimension={FEEDBACK_TYPE} />)
    const card = screen.getByRole('region', { name: 'Review type' })
    expect(within(card).getByRole('heading', { name: 'Review type' })).toBeInTheDocument()
    expect(within(card).getByText('feedback_type')).toBeInTheDocument()
    expect(within(card).getByText('Built in')).toBeInTheDocument()
  })

  it('lists each value by its label with what it covers, or by its name when it has no label', () => {
    render(<BuiltinDimensionCard dimension={FEEDBACK_TYPE} />)
    const items = screen.getAllByRole('listitem')
    expect(items.map((item) => item.textContent)).toStrictEqual(['Bug · Something does not work', 'praise'])
  })

  it('carries the backfill for reviews stored before the type existed', () => {
    render(<BuiltinDimensionCard dimension={FEEDBACK_TYPE} />)
    expect(screen.getByTestId('feedback-type-backfill')).toBeInTheDocument()
  })
})
