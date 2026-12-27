/**
 * An HTML prototype's frame keeps the document it loaded: a re-signed URL of the same document never reloads it, a
 * different document does, and a URL that had already lapsed when it arrived gives way to its replacement. A draft's
 * frame opens no popups, and a legacy prototype without a URL is shown inline.
 */
import { createRef } from 'react'
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { HtmlPrototypeFrame } from './PrototypeRenderer'

/** A CloudFront-signed prototype URL; `Expires` is in seconds since the epoch. */
function signed(path: string, expiresSeconds: number, signature: string): string {
  return `https://cdn.example.com/prototypes/${path}/index.html?Expires=${expiresSeconds}&Signature=${signature}`
}

// An hour ahead: live for the whole test, and inside setTimeout's range (a far-future delay overflows it).
const LIVE = Math.floor(Date.now() / 1000) + 3600
const LAPSED = 1_000_000
const FIRST = signed('p1', LIVE, 'one')
const RESIGNED = signed('p1', LIVE + 3600, 'two')
const OTHER_DOCUMENT = signed('p2', LIVE, 'three')
const DEAD = signed('p1', LAPSED, 'dead')

/** The two frames: one loaded from its URL, one written inline (a legacy prototype). */
const FRAME_KINDS: ReadonlyArray<[string, string | undefined]> = [['a URL', FIRST], ['inline HTML', undefined]]

/** Mount the frame on `first`, hand it `next`, and return the address it shows. */
function srcAfter(first: string, next: string): string | null {
  const { rerender } = render(<HtmlPrototypeFrame url={first} title="Trip planner" />)
  rerender(<HtmlPrototypeFrame url={next} title="Trip planner" />)
  return screen.getByTitle('Trip planner').getAttribute('src')
}

describe('HtmlPrototypeFrame — the loaded address', () => {
  it.each<[string, string, string, string]>([
    ['keeps the loaded document when the same document is re-signed', FIRST, RESIGNED, FIRST],
    ['loads a different document', FIRST, OTHER_DOCUMENT, OTHER_DOCUMENT],
    ['replaces a URL that had lapsed before it was loaded', DEAD, RESIGNED, RESIGNED],
    ['keeps a lapsed URL while nothing replaces it', DEAD, DEAD, DEAD],
  ])('%s', (_case, first, next, shown) => {
    expect(srcAfter(first, next)).toBe(shown)
  })

  it('falls back to the inline prototype once the URL is gone', () => {
    const { rerender } = render(<HtmlPrototypeFrame url={FIRST} html="<p>Inline</p>" title="Trip planner" />)
    rerender(<HtmlPrototypeFrame html="<p>Inline</p>" title="Trip planner" />)
    const frame = screen.getByTitle('Trip planner')
    expect(frame).not.toHaveAttribute('src')
    expect(frame).toHaveAttribute('srcdoc', '<p>Inline</p>')
  })
})

describe('HtmlPrototypeFrame — the frame', () => {
  it.each<[string, boolean, string]>([
    ['a published prototype may open popups', false, 'allow-scripts allow-popups'],
    ['a draft runs scripts only', true, 'allow-scripts'],
  ])('sandboxes it so %s', (_case, draft, sandbox) => {
    render(<HtmlPrototypeFrame url={FIRST} draft={draft} title="Trip planner" />)
    expect(screen.getByTitle('Trip planner')).toHaveAttribute('sandbox', sandbox)
  })

  it.each(FRAME_KINDS)('names the frame "Prototype" when it has no title, for %s', (_case, url) => {
    render(<HtmlPrototypeFrame url={url} html="<p>Inline</p>" title="" />)
    expect(screen.getByTitle('Prototype')).toHaveClass('w-full', 'h-full', 'border-0')
  })

  it.each(FRAME_KINDS)('sizes the frame as the caller asks, for %s', (_case, url) => {
    render(<HtmlPrototypeFrame url={url} html="<p>Inline</p>" title="Trip planner" className="h-96" />)
    expect(screen.getByTitle('Trip planner')).toHaveAttribute('class', 'h-96')
  })

  it('hands the frame to the pin bridge', () => {
    const frameRef = createRef<HTMLIFrameElement>()
    render(<HtmlPrototypeFrame url={FIRST} title="Trip planner" frameRef={frameRef} />)
    expect(frameRef.current).toBe(screen.getByTitle('Trip planner'))
  })
})
