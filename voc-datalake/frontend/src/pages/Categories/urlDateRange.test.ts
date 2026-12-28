import { describe, expect, it } from 'vitest'
import {
  categoriesRangeHref, rangeDateParams, readUrlDateRange, releaseWindow, withoutRange,
} from './urlDateRange'
import { utcToday } from '../../utils/dateUtils'

const TODAY = '2026-12-20'

function read(query: string) {
  return readUrlDateRange(new URLSearchParams(query), TODAY)
}

describe('the Categories URL range (8.00.00)', () => {
  it('reads a valid range', () => {
    expect(read('from=2026-12-01&to=2026-12-14')).toStrictEqual({ from: '2026-12-01', to: '2026-12-14' })
  })

  it.each([
    ['', 'no range'],
    ['from=2026-12-01', 'one end only'],
    ['from=2026-12-14&to=2026-12-01', 'from after to'],
    ['from=2026-12-01&to=2026-12-21', 'to after today'],
    ['from=2026-02-30&to=2026-03-01', 'a day that does not exist'],
    ['from=1-1-1&to=2026-12-01', 'not YYYY-MM-DD'],
  ])('refuses %s (%s)', (query) => {
    expect(read(query)).toBeNull()
  })

  it('sends the range as the days ending on its last day, never a review basis', () => {
    expect(rangeDateParams({ from: '2026-12-01', to: '2026-12-14' })).toStrictEqual({ days: 14, until: '2026-12-14' })
    expect(rangeDateParams({ from: '2026-12-14', to: '2026-12-14' })).toStrictEqual({ days: 1, until: '2026-12-14' })
  })

  it('links a category over a range and clears only the range', () => {
    const href = categoriesRangeHref({ from: '2026-12-01', to: '2026-12-14' }, 'billing')
    expect(href).toBe('/categories?category=billing&from=2026-12-01&to=2026-12-14')
    expect(withoutRange(new URLSearchParams('category=billing&from=a&to=b')).toString()).toBe('category=billing')
  })

  it("is a release watch row's window: the days before it and the days after", () => {
    expect(releaseWindow('2026-12-10', 14, 6)).toStrictEqual({ from: '2026-11-26', to: '2026-12-15' })
    expect(releaseWindow('not a day', 14, 6)).toBeNull()
  })

  it("reads today's UTC day", () => {
    expect(utcToday(new Date('2026-12-20T23:30:00Z'))).toBe('2026-12-20')
  })
})
