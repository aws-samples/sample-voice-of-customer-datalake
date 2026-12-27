/**
 * @fileoverview The ranked categories before and after one release (`top_categories`
 * from `lambda/shared/release_watch.py`), each opening Categories filtered by it over the release's window (8.00.00:
 * `?from=&to=`, `pages/Categories/urlDateRange.ts`).
 * An after-row is marked "New" when it was not in the top list before, and "Up from N"
 * when its count rose: in words, not by colour alone. Counts are compared as sent, like
 * the server's complaint deltas.
 * @module components/ReleaseWatch/TopCategoryShift
 */
import { ArrowUpRight, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useDisplayLabels } from '../../hooks/useDisplayLabels'
import type { ReleaseSide } from '../../api/releaseWatchSchema'
import { IconBadge } from '../IconBadge/IconBadge'
import { categoriesRangeHref } from '../../pages/Categories/urlDateRange'
import type { UrlDateRange } from '../../pages/Categories/urlDateRange'

/** The most a side lists; the server sends at most three (`TOP_CATEGORIES`). */
const SHOWN = 3

type Ranked = ReleaseSide['top_categories'][number]

/** What changed for one after-row: absent before, grew (with the earlier count), or neither. */
type Shift = { kind: 'new' } | { kind: 'grew'; from: number } | null

function shiftOf(row: Ranked, before: readonly Ranked[]): Shift {
  const earlier = before.find((b) => b.name === row.name)
  if (earlier === undefined) return { kind: 'new' }
  return row.count > earlier.count ? { kind: 'grew', from: earlier.count } : null
}

/** Categories filtered by `category`, over the release's window when it is known (the header's range otherwise). */
function categoriesHref(category: string, window: UrlDateRange | null): string {
  if (window !== null) return categoriesRangeHref(window, category)
  return `/categories?${new URLSearchParams({ category }).toString()}`
}

function ShiftBadge({ shift }: Readonly<{ shift: Shift }>) {
  const { t } = useTranslation('decisions')
  if (shift === null) return null
  if (shift.kind === 'new') {
    return (
      <IconBadge toneClass="badge-accent" icon={Sparkles}>{t('releaseWatch.topCategories.new')}</IconBadge>
    )
  }
  return (
    <IconBadge toneClass="badge-warn" icon={ArrowUpRight}>{t('releaseWatch.topCategories.grew', { count: shift.from })}</IconBadge>
  )
}

function RankedList({ rows, label, before, range }: Readonly<{
  rows: readonly Ranked[]; label: string; before?: readonly Ranked[]; range: UrlDateRange | null
}>) {
  const { t } = useTranslation('decisions')
  const labels = useDisplayLabels()
  // An empty cell keeps the after-list in its column when only the after side has rows.
  if (rows.length === 0) return <div />
  return (
    <div className="min-w-0">
      <p className="text-xs text-muted">{label}</p>
      <ol aria-label={label} className="mt-1 space-y-1 text-sm">
        {rows.slice(0, SHOWN).map((row) => (
          <li key={row.name} className="flex flex-wrap items-center gap-x-2 gap-y-1 min-w-0">
            <Link to={categoriesHref(row.name, range)} className="link break-words">{labels.category(row.name)}</Link>
            <span className="font-mono text-muted">
              {t('releaseWatch.topCategories.count', { count: row.count })}
            </span>
            {before !== undefined && <ShiftBadge shift={shiftOf(row, before)} />}
          </li>
        ))}
      </ol>
    </div>
  )
}

/** Nothing at all when neither side has a ranked category. */
export default function TopCategoryShift({ before, after, range = null }: Readonly<{
  before: ReleaseSide; after: ReleaseSide; range?: UrlDateRange | null
}>) {
  const { t } = useTranslation('decisions')
  if (before.top_categories.length === 0 && after.top_categories.length === 0) return null
  const shown = before.top_categories.slice(0, SHOWN)
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <RankedList rows={shown} label={t('releaseWatch.topCategories.before')} range={range} />
      <RankedList rows={after.top_categories} label={t('releaseWatch.topCategories.after')} before={shown} range={range} />
    </div>
  )
}
