/**
 * @fileoverview A date range in the Categories URL (`?from=YYYY-MM-DD&to=YYYY-MM-DD`, 8.00.00): a link (the morning
 * brief's release window, a release row's category) opens Categories over that range instead of the header's time
 * range. The range is sent as the API's `days` window ending on `until` (lambda/shared/window_end.py), on the import
 * date: the server refuses `until` with the review-date basis, so the range never sends one.
 * @module pages/Categories/urlDateRange
 */
import { z } from 'zod'
import type { DateRangeParams } from '../../api/client'

const DAY_MS = 86_400_000
/** The API's own bound on a window (`days` 1–9999, `until` within as many days back). */
const MAX_DAYS = 9999

/** A real calendar day as `YYYY-MM-DD`, read at UTC midnight. */
const DaySchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/).refine((value) => {
  const time = Date.parse(`${value}T00:00:00Z`)
  return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === value
})

export interface UrlDateRange {
  from: string
  to: string
}

function dayNumber(day: string): number {
  return Math.round(Date.parse(`${day}T00:00:00Z`) / DAY_MS)
}

function dayIso(day: number): string {
  return new Date(day * DAY_MS).toISOString().slice(0, 10)
}

/** Today in UTC as `YYYY-MM-DD` (the API's days are UTC days). */
export function utcToday(now: Date = new Date()): string {
  return now.toISOString().slice(0, 10)
}

/** The range the URL names, or null: both days real, `from` not after `to`, `to` not after `today`, within the bound. */
export function readUrlDateRange(params: URLSearchParams, today: string): UrlDateRange | null {
  const from = DaySchema.safeParse(params.get('from'))
  const to = DaySchema.safeParse(params.get('to'))
  if (!from.success || !to.success) return null
  const span = dayNumber(to.data) - dayNumber(from.data)
  const back = dayNumber(today) - dayNumber(to.data)
  if (span < 0 || back < 0 || span + 1 > MAX_DAYS || back > MAX_DAYS) return null
  return { from: from.data, to: to.data }
}

/** The request window of a range: its days, ending on `to` (imported basis). */
export function rangeDateParams(range: UrlDateRange): DateRangeParams {
  return { days: dayNumber(range.to) - dayNumber(range.from) + 1, until: range.to }
}

/** `params` without the range (Clear). */
export function withoutRange(params: URLSearchParams): URLSearchParams {
  const next = new URLSearchParams(params)
  next.delete('from')
  next.delete('to')
  return next
}

/** Categories filtered by `category` (when given) over `range`. */
export function categoriesRangeHref(range: UrlDateRange, category?: string): string {
  const params = new URLSearchParams(category === undefined ? {} : { category })
  params.set('from', range.from)
  params.set('to', range.to)
  return `/categories?${params.toString()}`
}

/** The window a release watch row compares: the days before its release and the days after (both as the server read them). */
export function releaseWindow(releaseDay: string, beforeDays: number, afterDays: number): UrlDateRange | null {
  if (!DaySchema.safeParse(releaseDay).success) return null
  const start = dayNumber(releaseDay)
  return { from: dayIso(start - Math.max(beforeDays, 0)), to: dayIso(start + Math.max(afterDays, 1) - 1) }
}
