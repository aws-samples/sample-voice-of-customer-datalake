/**
 * @fileoverview ScraperCard's run status: the latest run summarised under the stats (pages, reviews, outcome, the
 * first error), a run's live progress after Run now (running, failed, completed with or without errors, at most two
 * errors listed and the rest counted), an unreadable status showing nothing, the server's refusal shown instead of a
 * run's progress, and the URL count with pagination.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { makeScraper } from './scrapers-fixtures'
import ScraperCard from './ScraperCard'
import type { ScraperRunStatus } from '../../api/scrapersSchema'
import type { ScraperConfig } from '../../api/types'

const getScraperStatus = vi.fn<(id: string) => Promise<ScraperRunStatus>>()
vi.mock('../../api/scrapersApi', () => ({
  scrapersApi: { getScraperStatus: (id: string) => getScraperStatus(id) },
}))

const S = (key: string, opts?: Record<string, unknown>) => i18n.t(key, { ns: 'scrapers', ...opts })
const onRun = vi.fn()
const withUrl = makeScraper({ base_url: 'https://shop.example.com/reviews' })

function run(status: string, errors: string[] = []): ScraperRunStatus {
  return {
    scraper_id: 's-1', execution_id: undefined, status, started_at: '2026-03-20T14:30:00Z', completed_at: undefined,
    pages_scraped: 3, items_found: 12, errors, skipped_by_robots: [], skipped_by_robots_count: 0,
  }
}

function renderCard(scraper: ScraperConfig = withUrl, runRefusal?: string) {
  render(
    <ScraperCard scraper={scraper} isAdmin onEdit={vi.fn()} onDelete={vi.fn()} onRun={onRun} runRefusal={runRefusal} />,
  )
}

/** Run now, then confirm "Fetch reviews". */
async function startRun() {
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: S('card.runNow') }))
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: S('card.runConfirmLabel') }))
}

/** The run's live panel, once its first poll answered. */
async function runPanel() {
  const pages = await screen.findByText(S('status.pagesScraped'))
  const panel = pages.closest('.rounded-lg')
  if (!(panel instanceof HTMLElement)) throw new Error('run status panel not found')
  return within(panel)
}

/** Every status read answers `status`; render the card, run it, and return its live panel. */
async function runAnswering(status: ScraperRunStatus) {
  getScraperStatus.mockResolvedValue(status)
  renderCard()
  await startRun()
  return runPanel()
}

beforeEach(() => {
  getScraperStatus.mockResolvedValue(run('never_run'))
})

describe('ScraperCard latest run summary', () => {
  it.each([
    ['completed', S('status.completed')],
    ['error', S('status.failed')],
    ['completed_with_errors', S('status.completedWithErrors')],
  ])('summarises a %s run with its outcome', async (status, outcome) => {
    getScraperStatus.mockResolvedValue(run(status))
    renderCard()
    expect(await screen.findByText(S('card.lastSummary', { pages: 3, reviews: 12 }))).toBeInTheDocument()
    expect(screen.getByText(outcome)).toBeInTheDocument()
  })

  it('shows the latest run\'s first error', async () => {
    getScraperStatus.mockResolvedValue(run('error', ['Timed out fetching page 2', 'Second problem']))
    renderCard()
    expect(await screen.findByText('Timed out fetching page 2')).toBeInTheDocument()
    expect(screen.queryByText('Second problem')).not.toBeInTheDocument()
  })

  it('says the scraper never ran when its status cannot be read', async () => {
    getScraperStatus.mockRejectedValue(new Error('offline'))
    renderCard()
    await waitFor(() => expect(getScraperStatus).toHaveBeenCalledWith('s-1'))
    expect(screen.getByText(S('card.never'))).toBeInTheDocument()
    expect(screen.queryByText(S('card.lastSummary', { pages: 3, reviews: 12 }))).not.toBeInTheDocument()
  })
})

describe('ScraperCard run progress', () => {
  it('shows a running run with its counts and the started notice', async () => {
    const panel = await runAnswering(run('running'))
    expect(panel.getByText(S('status.running'))).toBeInTheDocument()
    expect(panel.getByRole('status')).toHaveTextContent(S('card.runStarted'))
    expect(onRun).toHaveBeenCalledWith()
  })

  it('turns Run now into a disabled Running button while the run lasts', async () => {
    await runAnswering(run('running'))
    expect(screen.getByRole('button', { name: S('status.running') })).toBeDisabled()
  })

  it('lists two errors of a failed run and counts the rest', async () => {
    const panel = await runAnswering(run('error', ['First error', 'Second error', 'Third error']))
    expect(panel.getByText(S('status.failed'))).toBeInTheDocument()
    expect(panel.getByText('Second error')).toBeInTheDocument()
    expect(panel.queryByText('Third error')).not.toBeInTheDocument()
    expect(panel.getByText(S('status.moreErrors', { count: 1 }))).toBeInTheDocument()
  })

  it.each([
    ['with errors', 'completed_with_errors', ['One page failed'], S('status.completedWithErrors')],
    ['cleanly', 'completed', [], S('status.completed')],
  ])('says a run completed %s and frees Run now again', async (_label, status, errors, outcome) => {
    const panel = await runAnswering(run(status, errors))
    expect(panel.getByText(outcome)).toBeInTheDocument()
    expect(await screen.findByRole('button', { name: S('card.runNow') })).toBeEnabled()
  })

  it('shows no progress while the run\'s status cannot be read', async () => {
    renderCard()
    getScraperStatus.mockRejectedValue(new Error('offline'))
    await startRun()
    await waitFor(() => expect(getScraperStatus).toHaveBeenCalledTimes(2))
    expect(screen.queryByText(S('status.pagesScraped'))).not.toBeInTheDocument()
  })

  it('shows the server\'s refusal instead of the run\'s progress', async () => {
    getScraperStatus.mockResolvedValue(run('running'))
    renderCard(withUrl, 'This workspace has not enabled the web scraper.')
    await startRun()
    expect(screen.getByRole('alert')).toHaveTextContent('This workspace has not enabled the web scraper.')
    expect(screen.queryByText(S('status.pagesScraped'))).not.toBeInTheDocument()
  })
})

describe('ScraperCard URL count', () => {
  it('counts the base URL, the extra URLs and every further page', () => {
    renderCard(makeScraper({
      base_url: 'https://shop.example.com/reviews',
      urls: ['https://shop.example.com/a', 'https://shop.example.com/b'],
      pagination: { enabled: true, param: 'page', max_pages: 5, start: 1 },
    }))
    expect(screen.getByText('7')).toBeInTheDocument()
  })
})
