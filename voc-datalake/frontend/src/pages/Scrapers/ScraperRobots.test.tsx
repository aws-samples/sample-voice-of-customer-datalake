/**
 * @fileoverview robots.txt on the Data sources page (docs/scrapers.md → robots.txt): the card's badge for a scraper
 * an admin marked "ignore robots.txt", the last run's note of the pages the site's robots.txt disallowed, and the
 * editor's toggle that saves `ignore_robots_txt`.
 */
import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { renderWithQueryClient } from '@test/query-client'
import { at } from '@test/defined'
import { makeScraper, scrapersApiStubModule } from './scrapers-fixtures'
import ScraperCard from './ScraperCard'
import ScraperEditor from './ScraperEditor'
import type { ScraperConfig } from '../../api/types'

const SKIPPED = 'https://shop.example.com/reviews/private'

// Every scrapersApi call answers a finished run that skipped three pages by robots.txt (one listed).
vi.mock('../../api/scrapersApi', async (importOriginal) => scrapersApiStubModule(importOriginal, {
  status: 'completed', pages_scraped: 1, items_found: 4, errors: [],
  skipped_by_robots: ['https://shop.example.com/reviews/private'], skipped_by_robots_count: 3,
}))

const scrapersText = (key: string) => i18n.t(key, { ns: 'scrapers' })

function showCard(scraper: ScraperConfig) {
  const noop = vi.fn()
  return renderWithQueryClient(<ScraperCard scraper={scraper} isAdmin onEdit={noop} onDelete={noop} onRun={noop} />)
}

const ROBOTS_KEYS = ['card.robotsIgnoredBadge', 'status.skippedByRobots', 'status.skippedByRobotsHint',
  'editor.ignoreRobotsTxt', 'editor.ignoreRobotsTxtHint'] as const

describe('the robots.txt strings', () => {
  it('resolve from the i18n test setup', () => {
    for (const key of ROBOTS_KEYS) {
      expect(scrapersText(key)).not.toBe(key)
    }
  })
})

describe('ScraperCard and robots.txt', () => {
  it('shows the badge on a scraper that ignores robots.txt', () => {
    showCard(makeScraper({ base_url: 'https://example.com/reviews', ignore_robots_txt: true }))
    expect(screen.getByText(scrapersText('card.robotsIgnoredBadge'))).toBeInTheDocument()
  })

  it('shows no badge on a scraper that honours robots.txt', () => {
    showCard(makeScraper({ base_url: 'https://example.com/reviews' }))
    expect(screen.queryByText(scrapersText('card.robotsIgnoredBadge'))).not.toBeInTheDocument()
  })

  it('says how many pages the last run skipped by robots.txt and names the first', async () => {
    showCard(makeScraper({ base_url: 'https://shop.example.com/reviews' }))
    const note = await screen.findByRole('note')
    expect(note).toHaveTextContent(scrapersText('status.skippedByRobots'))
    expect(note).toHaveTextContent('3')
    expect(note).toHaveTextContent(SKIPPED)
  })
})

describe('ScraperEditor robots.txt toggle', () => {
  function openEditor(scraper: ScraperConfig) {
    const onSave = vi.fn<(s: ScraperConfig) => Promise<unknown>>(() => Promise.resolve())
    renderWithQueryClient(<ScraperEditor scraper={scraper} isAdmin onSave={onSave} onClose={vi.fn()} />)
    return onSave
  }
  const toggle = () => screen.getByRole('checkbox', { name: scrapersText('editor.ignoreRobotsTxt') })
  const save = () => userEvent.click(screen.getByRole('button', { name: scrapersText('editor.save') }))

  it('starts off and explains when to use it', () => {
    openEditor(makeScraper({ base_url: 'https://example.com/reviews' }))
    expect(toggle()).not.toBeChecked()
    expect(toggle()).toHaveAccessibleDescription(scrapersText('editor.ignoreRobotsTxtHint'))
  })

  it('saves ignore_robots_txt: true once checked', async () => {
    const onSave = openEditor(makeScraper({ base_url: 'https://example.com/reviews' }))
    await userEvent.click(toggle())
    await save()
    expect(at(onSave.mock.calls, 0)[0].ignore_robots_txt).toBe(true)
  })

  it('leaves the field out once unchecked, so the scraper honours robots.txt again', async () => {
    const onSave = openEditor(makeScraper({ base_url: 'https://example.com/reviews', ignore_robots_txt: true }))
    expect(toggle()).toBeChecked()
    await userEvent.click(toggle())
    await save()
    expect(at(onSave.mock.calls, 0)[0].ignore_robots_txt).toBeUndefined()
  })
})
