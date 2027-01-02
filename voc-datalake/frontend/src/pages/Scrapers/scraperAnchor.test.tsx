/**
 * @fileoverview The Scrapers page's in-page anchors: a card's id is `scraper-<id>`, and a `#hash` in the URL scrolls
 * the element it names into view once the list is ready; an empty, undecodable or unknown hash scrolls nothing.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render } from '@testing-library/react'
import { TestRouter } from '@test/TestRouter'
import { stubElementScrollIntoView } from '@test/stubScrollTo'
import { scraperAnchorId, useScrollToHash } from './scraperAnchor'

/** The assistant's result link to the card of scraper `s 1` (the id percent-encoded, as a URL carries it). */
const CARD_LINK = '/scrapers#scraper-s%201'

function Probe({ ready }: Readonly<{ ready: boolean }>) {
  useScrollToHash(ready)
  return <div id={scraperAnchorId('s 1')}>card</div>
}

function renderAt(entry: string, ready = true) {
  return render(<TestRouter initialEntries={[entry]}><Probe ready={ready} /></TestRouter>)
}

beforeEach(() => stubElementScrollIntoView())

describe('scraperAnchorId', () => {
  it('prefixes the scraper id', () => {
    expect(scraperAnchorId('abc')).toBe('scraper-abc')
  })
})

describe('useScrollToHash', () => {
  it('scrolls the element the encoded hash names to the top once ready', () => {
    renderAt(CARD_LINK)
    expect(vi.mocked(Element.prototype.scrollIntoView).mock.contexts).toStrictEqual([document.getElementById('scraper-s 1')])
    expect(Element.prototype.scrollIntoView).toHaveBeenCalledWith({ block: 'start' })
  })

  it.each([
    ['the list is not ready yet', CARD_LINK, false],
    ['the hash is empty', '/scrapers#', true],
    ['there is no hash', '/scrapers', true],
    ['the hash cannot be decoded', '/scrapers#%E0%A4%A', true],
    ['no element has that id', '/scrapers#scraper-gone', true],
  ])('scrolls nothing when %s', (_label, entry, ready) => {
    renderAt(entry, ready)
    expect(vi.mocked(Element.prototype.scrollIntoView).mock.calls).toStrictEqual([])
  })

  it('scrolls once the list becomes ready', () => {
    const { rerender } = renderAt(CARD_LINK, false)
    rerender(<TestRouter initialEntries={[CARD_LINK]}><Probe ready /></TestRouter>)
    expect(Element.prototype.scrollIntoView).toHaveBeenCalledWith({ block: 'start' })
  })
})
