/**
 * @fileoverview The rebuild panel's range (8.00.00): two days, the first not after the second, none after today, at
 * most `MAX_REBUILD_DAYS` days (the API's own rule, lambda/shared/aggregates_rebuild_jobs.py `parse_range`).
 *
 * @module components/CategoriesManager/rebuildForm
 */
import { MAX_REBUILD_DAYS } from '../../api/aggregatesRebuildApi'
import type { RebuildRange } from '../../api/aggregatesRebuildApi'

const DAY_MS = 24 * 60 * 60 * 1000
const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/

function dayNumber(value: string): number | null {
  if (!ISO_DAY.test(value)) return null
  const parsed = Date.parse(`${value}T00:00:00Z`)
  return Number.isNaN(parsed) || new Date(parsed).toISOString().slice(0, 10) !== value ? null : parsed / DAY_MS
}

/** The range to send, or null while the two days do not make one (`today`: `YYYY-MM-DD`, UTC). */
export function buildRange(dateFrom: string, dateTo: string, today: string): RebuildRange | null {
  const first = dayNumber(dateFrom)
  const last = dayNumber(dateTo)
  const now = dayNumber(today)
  if (first === null || last === null || now === null) return null
  if (first > last || last > now || last - first + 1 > MAX_REBUILD_DAYS) return null
  return { date_from: dateFrom, date_to: dateTo }
}

/** Today in UTC, `YYYY-MM-DD` (the days the counters are kept by). */
export function utcToday(now: Date = new Date()): string {
  return now.toISOString().slice(0, 10)
}
