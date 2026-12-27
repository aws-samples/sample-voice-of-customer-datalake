/**
 * Administration → System → Logs → Scraper runs (ScraperRunsPanel.tsx): a run the site's robots.txt held back shows
 * how many pages it skipped and, behind a disclosure, the listed ones (at most 50: the rest counted, not listed); a
 * run that skipped none shows nothing of it (docs/scrapers.md → robots.txt).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '../../test/query-client'
import ScraperLogsPanel from './ScraperRunsPanel'

const mockGetScrapers = vi.fn<(...args: unknown[]) => unknown>()
const mockGetScraperLogs = vi.fn<(...args: unknown[]) => unknown>()

vi.mock('../../plugins', () => ({ getPluginManifests: () => [] }))

vi.mock('../../api/client', () => ({
  api: {
    getScrapers: () => mockGetScrapers(),
    getScraperLogs: (id: string, params: unknown) => mockGetScraperLogs(id, params),
    getSourceRunStatus: vi.fn(),
  },
}))

/** One logged run, as normalizeScraperLogs answers it. */
const run = (id: string, robots: { listed: string[]; count: number }) => ({
  run_id: id, status: 'completed', started_at: '2026-12-20T08:00:00Z', completed_at: '2026-12-20T08:01:00Z',
  pages_scraped: 2, items_found: 14, errors: [], skipped_by_robots: robots.listed, skipped_by_robots_count: robots.count,
})

beforeEach(() => {
  vi.clearAllMocks()
  mockGetScrapers.mockResolvedValue({ scrapers: [{ id: 'scraper_1', name: 'Example reviews', enabled: true }] })
})

async function openRuns() {
  const user = userEvent.setup()
  renderWithQueryClient(<ScraperLogsPanel days={7} />)
  await user.click(await screen.findByRole('button', { name: /Example reviews/ }))
  return user
}

describe('scraper runs: the pages robots.txt disallowed', () => {
  it('counts the skipped pages and lists the listed ones, the rest counted', async () => {
    mockGetScraperLogs.mockResolvedValue({ logs: [run('run_1', {
      listed: ['https://example.com/reviews/private', 'https://example.com/account/reviews'], count: 3,
    })], count: 1 })
    const user = await openRuns()

    const summary = await screen.findByText('3 pages skipped: robots.txt disallows them')
    await user.click(summary)
    expect(screen.getByText('https://example.com/reviews/private')).toBeInTheDocument()
    expect(screen.getByText('https://example.com/account/reviews')).toBeInTheDocument()
    expect(screen.getByText('…and 1 more, not listed')).toBeInTheDocument()
    expect(mockGetScraperLogs).toHaveBeenCalledWith('scraper_1', { days: 7, limit: 10 })
  })

  it('says nothing of robots.txt for a run that skipped no page', async () => {
    mockGetScraperLogs.mockResolvedValue({ logs: [run('run_2', { listed: [], count: 0 })], count: 1 })
    await openRuns()

    expect(await screen.findByText('14 items')).toBeInTheDocument()
    expect(screen.queryByText(/robots\.txt/)).not.toBeInTheDocument()
  })

  it('lists every skipped page without a remainder when all of them are listed', async () => {
    mockGetScraperLogs.mockResolvedValue({ logs: [run('run_3', {
      listed: ['https://example.com/reviews/private'], count: 1,
    })], count: 1 })
    const user = await openRuns()

    await user.click(await screen.findByText('1 page skipped: robots.txt disallows it'))
    expect(screen.getByText('https://example.com/reviews/private')).toBeInTheDocument()
    expect(screen.queryByText(/more, not listed/)).not.toBeInTheDocument()
  })
})
