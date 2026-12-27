import { describe, expect, it } from 'vitest'
import { scraperWriteRules } from './scraperSave'
import type { ScraperConfig } from '../../api/types'

const STORED: ScraperConfig = {
  id: 's1', name: 'Example Air reviews', enabled: true, base_url: 'https://reviews.example.com', urls: [],
  frequency_minutes: 0, container_selector: '.review', text_selector: '.text',
  pagination: { enabled: false, param: 'page', max_pages: 1, start: 1 },
}

describe('scraperWriteRules (POST /scrapers needs a mode since 8.00.00)', () => {
  it('sends a new scraper as a create', () => {
    expect(scraperWriteRules(null)).toStrictEqual({ mode: 'create' })
  })

  it('sends an edit as an update, stale-checked by the etag the scraper was read with', () => {
    expect(scraperWriteRules({ ...STORED, etag: '0123456789abcdef' }))
      .toStrictEqual({ mode: 'update', base_etag: '0123456789abcdef' })
  })

  it('sends an edit of a scraper read without an etag as a plain update', () => {
    expect(scraperWriteRules(STORED)).toStrictEqual({ mode: 'update' })
  })
})
