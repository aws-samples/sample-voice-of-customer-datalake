/**
 * @fileoverview The date range a link opened Categories over (`?from=&to=`, 8.00.00): said in words above the page,
 * with Clear to go back to the header's time range.
 * @module pages/Categories/UrlRangeNotice
 */
import { CalendarRange, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { UrlDateRange } from './urlDateRange'

export function UrlRangeNotice({ range, onClear }: Readonly<{ range: UrlDateRange; onClear: () => void }>) {
  const { t } = useTranslation('categories')
  return (
    <div role="status" className="card flex flex-wrap items-center justify-between gap-2 text-sm">
      <span className="inline-flex items-center gap-2 text-text">
        <CalendarRange size={16} aria-hidden="true" />
        {t('urlRange.showing', { from: range.from, to: range.to })}
      </span>
      <button type="button" className="btn btn-ghost btn-sm" onClick={onClear}>
        <X size={14} aria-hidden="true" />
        {t('urlRange.clear')}
      </button>
    </div>
  )
}
