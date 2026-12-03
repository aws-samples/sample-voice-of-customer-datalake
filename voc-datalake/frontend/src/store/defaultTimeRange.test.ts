/**
 * The page's default time range is the assistant's default window (`DEFAULT_WINDOW_DAYS`, stream contract): a request
 * the browser sends and one sent with no window (a scheduled or API run) read the same days.
 */
import { describe, expect, it } from 'vitest'
import { DEFAULT_WINDOW_DAYS } from '@stream/assistant/contract'
import { DEFAULT_TIME_RANGE } from './timeRanges'

describe('the default time range', () => {
  it('is the assistant’s default window', () => {
    expect(DEFAULT_TIME_RANGE).toBe(`${DEFAULT_WINDOW_DAYS}d`)
  })
})
