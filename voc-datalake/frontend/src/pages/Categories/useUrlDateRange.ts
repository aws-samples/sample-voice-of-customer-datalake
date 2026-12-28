/**
 * @fileoverview The Categories page's request window: the URL's range (`?from=&to=`, 8.00.00) when it names a valid
 * one, else the header's time range; with Clear, which drops the range from the URL (replace, so Back is not needed).
 * @module pages/Categories/useUrlDateRange
 */
import { useSearchParams } from 'react-router-dom'
import type { DateRangeParams } from '../../api/client'
import { utcToday } from '../../utils/dateUtils'
import { rangeDateParams, readUrlDateRange, withoutRange } from './urlDateRange'
import type { UrlDateRange } from './urlDateRange'

export interface PageWindow {
  dateParams: DateRangeParams
  /** The URL's range, or null when the header's time range applies. */
  range: UrlDateRange | null
  clearRange: () => void
}

export function useUrlDateRange(headerParams: DateRangeParams): PageWindow {
  const [searchParams, setSearchParams] = useSearchParams()
  const range = readUrlDateRange(searchParams, utcToday())
  return {
    dateParams: range === null ? headerParams : rangeDateParams(range),
    range,
    clearRange: () => { setSearchParams((current) => withoutRange(current), { replace: true }) },
  }
}
