/**
 * (7.614.00) The Registry's greyed Fable note (agents.json `modelChoice.issues.fableRetention`) in every locale: the
 * recorded mode interpolated exactly once, and its pointer naming that locale's own UI labels (the page, its Automations
 * tab, a row's Set up and Change setup…, the Set up drawer's readiness step), so a person finds what it points at. The
 * English sentence itself is held equal to the server's (lambda/engineering/runtime/test/test_engineering_fable_native.py).
 */
import { describe, expect, it } from 'vitest'
import { sortedStrings } from '@test/stringLists'
import * as fs from 'fs'
import * as path from 'path'
import { supportedLanguages } from './languages'

const LOCALES_DIR = path.join(__dirname, '../../public/locales')

/** The UI labels the sentence's pointer names, as key paths in each locale's agents.json. */
const POINTER_KEYS: readonly (readonly string[])[] = [
  ['shell', 'title'], ['shell', 'tabs', 'agents'], ['automations', 'actions', 'set_up'],
  ['automations', 'menu', 'changeSetup'], ['automations', 'drawer', 'readiness'],
]

function agentsOf(lang: string): unknown {
  return JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, lang, 'agents.json'), 'utf8'))
}

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null

/** The string at `keys` in `node`, or undefined. */
function at(node: unknown, keys: readonly string[]): string | undefined {
  const value = keys.reduce<unknown>((current, key) => (isRecord(current) ? current[key] : undefined), node)
  return typeof value === 'string' ? value : undefined
}

/**
 * The labels at `keys` the sentence does not name, each said with its key: matched longest first, each match cut out of
 * the sentence before the next is looked for, so a label that sits inside a longer one (ja セットアップ inside
 * セットアップを変更…) counts only where it stands on its own; an empty or missing label is never found.
 */
function missingLabels(strings: unknown, sentence: string,
  keys: readonly (readonly string[])[] = POINTER_KEYS): string[] {
  const labels = keys.map((path) => ({ key: path.join('.'), label: at(strings, path) ?? '' }))
  const longestFirst = [...labels].sort((a, b) => b.label.length - a.label.length)
  return longestFirst.reduce<{ left: string; missing: string[] }>(({ left, missing }, { key, label }) => {
    if (label === '') return { left, missing: [...missing, `${key}: (empty)`] }
    const found = left.indexOf(label)
    if (found < 0) return { left, missing: [...missing, `${key}: ${label}`] }
    return { left: `${left.slice(0, found)}\u0000${left.slice(found + label.length)}`, missing }
  }, { left: sentence, missing: [] }).missing
}

const sentenceOf = (lang: string): string => at(agentsOf(lang), ['modelChoice', 'issues', 'fableRetention']) ?? ''

describe("the greyed Fable note in every locale", () => {
  it('covers the nine locales', () => {
    expect(sortedStrings([...supportedLanguages])).toStrictEqual(['de', 'en', 'es', 'fr', 'ja', 'ko', 'pl', 'pt', 'zh'])
  })

  it.each([...supportedLanguages])('interpolates the mode exactly once in %s', (lang) => {
    expect(sentenceOf(lang).split('{{mode}}').length - 1).toBe(1)
  })

  it.each([...supportedLanguages])("names %s's own UI labels in its pointer", (lang) => {
    expect(missingLabels(agentsOf(lang), sentenceOf(lang))).toStrictEqual([])
  })

  it('finds a label inside a longer one only once the longer one is cut out', () => {
    const strings = { a: { short: 'Set up', long: 'Set up again' } }
    const keys = [['a', 'short'], ['a', 'long']]
    expect(missingLabels(strings, 'Open Set up again.', keys)).toStrictEqual(['a.short: Set up'])
    expect(missingLabels(strings, 'Open Set up again, then Set up.', keys)).toStrictEqual([])
    expect(missingLabels({ a: { short: '' } }, 'anything', [['a', 'short']])).toStrictEqual(['a.short: (empty)'])
  })
})
