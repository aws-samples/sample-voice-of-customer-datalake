/**
 * Rule 1 (docs/kiro-design-system.md › Rules): app UI styles with semantic tokens, never a Tailwind palette class
 * (`bg-white`, `text-gray-600`, `bg-blue-600`). This is the residue grep of "Verifying a change" as a test, over the
 * same files: every production `.ts` / `.tsx` under src/ but the renderers the page puts out of scope (print/PDF,
 * the embeddable form themes, generated prototypes: test/appSources.ts) and the QR codes, whose white ground keeps
 * them scannable.
 */
import { describe, expect, it } from 'vitest'
import { appUiSources } from '@test/appSources'

/** The utilities the page's grep names: a palette colour after one of these is a palette class. */
const UTILITIES = ['bg', 'text', 'border', 'ring', 'from', 'to', 'via', 'fill', 'stroke', 'divide', 'outline', 'placeholder', 'shadow']
/** Tailwind's palette colours, as the page's grep lists them. */
const COLOURS = ['white', 'black', 'gray', 'slate', 'zinc', 'neutral', 'blue', 'indigo', 'purple', 'violet', 'green', 'emerald',
  'red', 'rose', 'amber', 'yellow', 'orange', 'sky', 'cyan', 'teal', 'pink']

/**
 * The page's grep, as one regex (global: every class on a line is reported): a utility, an optional side, a colour and
 * an optional shade.
 */
const PALETTE = new RegExp(String.raw`\b(${UTILITIES.join('|')})(-[lrtbxy])?-(${COLOURS.join('|')})(-\d+)?\b`, 'gu')

/**
 * Out of scope by the page ("QR codes (white background for scannability)"): the files that draw a code, the feedback
 * form's QR panel and the authenticator setup's code at sign-in (8.00.00, required MFA).
 */
const QR_CODES: ReadonlySet<string> = new Set(['components/FormQrCode/QrPanel.tsx', 'pages/Login/TotpForm.tsx'])

/** Each palette class in `source`, as `line: class`. */
function paletteClasses(source: string): string[] {
  return source.split('\n').flatMap((line, index) => [...line.matchAll(PALETTE)].map((match) => `${String(index + 1)}: ${match[0]}`))
}

describe('paletteClasses', () => {
  it('finds a palette class with or without a side and a shade, and not a semantic token', () => {
    const source = 'className="bg-white text-gray-600"\nclassName="border-t-red-500 bg-card text-muted border-border"'
    expect(paletteClasses(source)).toStrictEqual(['1: bg-white', '1: text-gray-600', '2: border-t-red-500'])
    expect(paletteClasses('className="bg-accent-subtle text-text-strong ring-accent"')).toStrictEqual([])
  })
})

describe('rule 1: no Tailwind palette class in app UI', () => {
  const files = appUiSources()

  it('scans the app (the walk itself works)', () => {
    expect(files.length).toBeGreaterThan(500)
    expect([...QR_CODES].filter((path) => !files.some((file) => file.at === path))).toStrictEqual([])
  })

  it('finds none outside the out-of-scope renderers', () => {
    const found = files.filter((file) => !QR_CODES.has(file.at))
      .flatMap((file) => paletteClasses(file.source).map((hit) => `${file.at}:${hit}`))
    expect(found).toStrictEqual([])
  })
})
