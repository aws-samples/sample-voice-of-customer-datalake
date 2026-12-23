/**
 * Links are underlined, not just coloured (E2E F7, axe `link-in-text-block`).
 *
 * The app used `text-accent-text hover:underline` for links, so at rest a link
 * differed from the sentence around it by hue alone (WCAG 1.4.1). The shared
 * `.link` class underlines always; this pins the class and bans the hover-only
 * spelling from coming back anywhere in the app.
 */
import { readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { allSourceFiles } from '@test/appSources'

const SRC = resolve(__dirname, '..')
const css = readFileSync(join(SRC, 'index.css'), 'utf8')

describe('.link', () => {
  it('underlines at rest, not only on hover', () => {
    const rule = /\n {2}\.link \{([^}]*)\}/.exec(css)?.[1] ?? ''
    expect(rule).toContain('text-decoration-line: underline')
    expect(rule).toContain('color: var(--accent-text)')
  })

  it('wraps a long URL instead of pushing the page sideways (Radar citations, 449 px at 390 px / 200 %)', () => {
    const rule = /\n {2}\.link \{([^}]*)\}/.exec(css)?.[1] ?? ''
    expect(rule).toContain('overflow-wrap: break-word')
    expect(rule).toContain('max-width: 100%')
    // Only external links (URL text) lower their min-content: an in-app "Details" link
    // with `anywhere` was squeezed to one letter per line in a Dashboard card row.
    expect(css).toMatch(/\n {2}\.link\[href\^="http"\] \{ overflow-wrap: anywhere; \}/)
  })

  it('has one quiet variant, for a card title that is the card\'s link: heading colour, underlined on hover and focus', () => {
    const rule = /\n {2}\.link-quiet \{([^}]*)\}/.exec(css)?.[1] ?? ''
    expect(rule).toContain('color: var(--text-strong)')
    expect(rule).toContain('text-decoration-line: none')
    expect(css).toMatch(/\n {2}\.link-quiet:hover, \.link-quiet:focus-visible \{ text-decoration-line: underline; \}/)
    expect(/\n {2}\.link-quiet:focus-visible \{([^}]*)\}/.exec(css)?.[1] ?? '').toContain('outline: 2px solid var(--ring)')
  })

  it('is never replaced by a hover-only underline in a class string', () => {
    const offenders = allSourceFiles().filter((file) => /"[^"\n]*\bhover:underline\b[^"\n]*"|'[^'\n]*\bhover:underline\b[^'\n]*'/.test(readFileSync(join(SRC, file), 'utf8')))
    expect(offenders).toStrictEqual([])
  })

  it('is what the two links axe flagged now use', () => {
    const uses = (file: string) => readFileSync(join(SRC, file), 'utf8')
    expect(uses('pages/Account/ProfileSections.tsx')).toMatch(/<Link to="\/connect" className="link">/)
    expect(uses('pages/Settings/IntegrationsSection.tsx')).toMatch(/<Link to="\/connect" className="link">/)
  })
})
