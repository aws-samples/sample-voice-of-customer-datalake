/**
 * @fileoverview The wire for the model check's parts of `GET /settings/model` (S4): an offered row's `not_confirmed`
 * (absent: confirmed), the `model_check` summary (absent: null), a surface's `fallback` (absent or malformed: null),
 * each lenient as an older API sends none of them.
 */
import { describe, it, expect } from 'vitest'
import { normalizeModelCheck, normalizeOfferedModels, readFallback } from './modelSettingsSchema'

const ROW = { key: 'k', id: 'm-1', label: 'Model one', description: '' }

describe('the model check on the wire', () => {
  it('reads an offered row\'s not_confirmed, absent as confirmed', () => {
    expect(normalizeOfferedModels([{ ...ROW, not_confirmed: true }, { ...ROW, id: 'm-2' }]).map((row) => row.not_confirmed))
      .toStrictEqual([true, false])
  })

  it('reads the summary, absent or malformed as none', () => {
    const summary = { read: true, enforced: false, this_release: true, checked_at: 5, expired: false, under_way: true }
    expect([normalizeModelCheck(summary), normalizeModelCheck(undefined), normalizeModelCheck('x')])
      .toStrictEqual([summary, null, null])
  })

  it('reads a fall, its to null for a refused one, absent or malformed as none', () => {
    expect([readFallback({ from: 'a', to: null }), readFallback({ from: 'a', to: 'b', why: 'w' }), readFallback(undefined),
      readFallback({ to: 'b' })]).toStrictEqual([{ from: 'a', to: null }, { from: 'a', to: 'b', why: 'w' }, null, null])
  })
})
