/**
 * @fileoverview `/feature-requests/:slug`: the board named in the address is the one shown, its name and
 * description head the page (the default subtitle when it has none), and a board that is not there
 * links back to the boards list. The board itself is FeatureBoard's (FeatureBoard.test.tsx), stood in
 * for here by a stub that renders what the page hands it.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { Route, Routes } from 'react-router-dom'
import type { ReactNode } from 'react'
import { TestRouter } from '@test/TestRouter'
import BoardPage from './BoardPage'
import type { FeatureBoard as Board } from '../../api/featureBoardsSchema'

/** The description of the board the stub hands to the page's header; set per test. */
const shownBoard = vi.hoisted(() => ({ description: '' }))

vi.mock('./FeatureBoard', async () => {
  const { SEEDED_BOARD } = await import('../../api/featureBoardsSchema')
  return {
    default: ({ boardRef, header, notFound }: Readonly<{ boardRef: string; header?: (board: Board) => ReactNode; notFound: ReactNode }>) => (
      <section aria-label="Board">
        <p>{`Showing board "${boardRef}"`}</p>
        {header?.({ ...SEEDED_BOARD, description: shownBoard.description })}
        {notFound}
      </section>
    ),
  }
})

function renderAt(entry: string) {
  render(
    <TestRouter initialEntries={[entry]}>
      <Routes>
        <Route path="/feature-requests/:slug/*" element={<BoardPage />} />
        <Route path="/no-slug" element={<BoardPage />} />
      </Routes>
    </TestRouter>,
  )
}

beforeEach(() => {
  shownBoard.description = ''
})

describe('BoardPage', () => {
  it('shows the board the address names', () => {
    renderAt('/feature-requests/beta-feedback')
    expect(screen.getByText('Showing board "beta-feedback"')).toBeInTheDocument()
  })

  it('asks for no board by name when the address carries none', () => {
    renderAt('/no-slug')
    expect(screen.getByText('Showing board ""')).toBeInTheDocument()
  })

  it('titles the page with the board\'s name', () => {
    renderAt('/feature-requests/sales-feature-requests')
    expect(screen.getByRole('heading', { level: 1, name: 'Sales feature requests' })).toBeInTheDocument()
  })

  it('says what a board holds when the board has no description', () => {
    renderAt('/feature-requests/sales-feature-requests')
    expect(screen.getByText('Requests, with the people behind each one.')).toBeInTheDocument()
  })

  it('shows the board\'s own description when it has one', () => {
    shownBoard.description = 'What our sales team hears from Example Air'
    renderAt('/feature-requests/sales-feature-requests')
    expect(screen.getByText('What our sales team hears from Example Air')).toBeInTheDocument()
    expect(screen.queryByText('Requests, with the people behind each one.')).not.toBeInTheDocument()
  })

  it('says a missing board is not there and links back to the boards', () => {
    renderAt('/feature-requests/gone')
    expect(screen.getByRole('heading', { name: 'Board not found' })).toBeInTheDocument()
    expect(screen.getByText('This board does not exist, or it is not shared with you.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Back to the boards' })).toHaveAttribute('href', '/feature-requests')
  })
})
