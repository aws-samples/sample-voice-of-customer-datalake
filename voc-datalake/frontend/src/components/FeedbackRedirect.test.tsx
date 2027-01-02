/** The retired `/feedback` list route lands on Categories, its deep-link filters kept. */
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { Route, Routes } from 'react-router-dom'
import { TestRouter } from '@test/TestRouter'
import Where from '@test/LocationWhere'
import FeedbackRedirect from './FeedbackRedirect'

function openOldLink(entry: string) {
  render(
    <TestRouter initialEntries={[entry]}>
      <Routes>
        <Route path="/feedback" element={<FeedbackRedirect />} />
        <Route path="/categories" element={<Where />} />
      </Routes>
    </TestRouter>,
  )
}

describe('FeedbackRedirect', () => {
  it.each([
    ['/feedback', '/categories'],
    ['/feedback?category=delivery&q=late', '/categories?category=delivery&q=late'],
    ['/feedback?source=webscraper', '/categories?source=webscraper'],
  ])('sends %s to %s', (entry, expected) => {
    openOldLink(entry)
    expect(screen.getByTestId('where')).toHaveTextContent(expected)
  })
})
