/**
 * @fileoverview The values a locale keeps identical to English on purpose
 * (`i18n-intended-english.json`), read by the i18n audit's untranslated check.
 *
 * Every entry names one exact `ns:key`, the English value it was reviewed against and the
 * languages that keep it; each group carries the reason. An entry stops applying as soon as the
 * English value changes, so a rewritten string is reviewed again. No patterns.
 */

import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = fileURLToPath(new URL('.', import.meta.url))

/** `scripts/i18n-intended-english.json`, resolved from this script's location. */
export const INTENDED_ENGLISH_FILE = resolve(__dirname, 'i18n-intended-english.json')

const isRecord = (value) => value !== null && typeof value === 'object' && !Array.isArray(value)

/** Why one `ns:key` entry is malformed (empty when it is not). */
function entryProblems(key, entry, languages) {
  const problems = []
  if (!/^\w+:[\w.]+$/.test(key)) problems.push(`${key}: not an exact ns:key`)
  if (!isRecord(entry) || typeof entry.en !== 'string' || !Array.isArray(entry.langs) || entry.langs.length === 0) {
    return [...problems, `${key}: needs "en" and a non-empty "langs"`]
  }
  for (const lang of entry.langs) if (!languages.includes(lang)) problems.push(`${key}: unknown language ${lang}`)
  return problems
}

/** Why one group is malformed; `seen` collects the keys of the groups before it. */
function groupProblems(group, languages, seen) {
  const id = isRecord(group) && typeof group.id === 'string' ? group.id : '?'
  const problems = []
  if (!isRecord(group) || typeof group.reason !== 'string' || group.reason.trim() === '') problems.push(`group ${id}: no reason`)
  if (!isRecord(group?.entries)) return [...problems, `group ${id}: no entries object`]
  for (const [key, entry] of Object.entries(group.entries)) {
    if (seen.has(key)) problems.push(`${key}: listed twice`)
    seen.add(key)
    problems.push(...entryProblems(key, entry, languages))
  }
  return problems
}

/** Why `data` is not a well-formed list (empty when it is). */
export function intendedEnglishProblems(data, languages) {
  if (!isRecord(data) || !Array.isArray(data.groups)) return ['the file must be an object with a "groups" array']
  const seen = new Set()
  return data.groups.flatMap((group) => groupProblems(group, languages, seen))
}

/**
 * The list as a lookup. `allows(ns, key, lang, english)` is true only for a listed key and
 * language whose English value is still the one reviewed; `unused()` gives the `ns:key/lang`
 * pairs no check asked about (translated since, removed, or their English changed).
 */
export function intendedEnglish(data, languages) {
  const problems = intendedEnglishProblems(data, languages)
  if (problems.length > 0) throw new Error(`i18n-intended-english.json: ${problems.join('; ')}`)
  const entries = new Map()
  for (const group of data.groups) {
    for (const [key, entry] of Object.entries(group.entries)) entries.set(key, entry)
  }
  const used = new Set()
  return {
    allows(ns, key, lang, english) {
      const entry = entries.get(`${ns}:${key}`)
      if (!entry || entry.en !== english || !entry.langs.includes(lang)) return false
      used.add(`${ns}:${key}/${lang}`)
      return true
    },
    unused() {
      const out = []
      for (const [key, entry] of entries) {
        for (const lang of entry.langs) if (!used.has(`${key}/${lang}`)) out.push(`${key}/${lang}`)
      }
      return out
    },
  }
}

/** The shipped list, parsed and checked. */
export function loadIntendedEnglish(languages) {
  return intendedEnglish(JSON.parse(readFileSync(INTENDED_ENGLISH_FILE, 'utf-8')), languages)
}
