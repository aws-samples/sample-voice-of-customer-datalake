/**
 * @fileoverview Copy tables of the rebuild panel (8.00.00). Labels that vary by value are held in `*Key` properties
 * with their namespace, so scripts/i18n-check.mjs can see them (it cannot read a template literal key).
 *
 * @module components/CategoriesManager/rebuildCopy
 */
import type { AggregatesCheck, RebuildJob } from '../../api/aggregatesRebuildApi'
import type { Tone } from '../../theme/tones'

export const CHECK_STATUS: Record<AggregatesCheck['status'], { tone: Tone; labelKey: string }> = {
  match: { tone: 'ok', labelKey: 'components:categoriesManager.rebuild.check.match' },
  mismatch: { tone: 'danger', labelKey: 'components:categoriesManager.rebuild.check.mismatch' },
  unsettled: { tone: 'warn', labelKey: 'components:categoriesManager.rebuild.check.unsettled' },
  too_large: { tone: 'warn', labelKey: 'components:categoriesManager.rebuild.check.too_large' },
}

type ProgressField = 'rows_written' | 'rows_unchanged' | 'rows_zeroed' | 'rows_conflicted' | 'days_unsettled'
  | 'days_too_large' | 'days_empty'

export const PROGRESS: ReadonlyArray<{ field: ProgressField & keyof RebuildJob; labelKey: string }> = [
  { field: 'rows_written', labelKey: 'components:categoriesManager.rebuild.counters.rows_written' },
  { field: 'rows_unchanged', labelKey: 'components:categoriesManager.rebuild.counters.rows_unchanged' },
  { field: 'rows_zeroed', labelKey: 'components:categoriesManager.rebuild.counters.rows_zeroed' },
  { field: 'rows_conflicted', labelKey: 'components:categoriesManager.rebuild.counters.rows_conflicted' },
  { field: 'days_unsettled', labelKey: 'components:categoriesManager.rebuild.counters.days_unsettled' },
  { field: 'days_too_large', labelKey: 'components:categoriesManager.rebuild.counters.days_too_large' },
  { field: 'days_empty', labelKey: 'components:categoriesManager.rebuild.counters.days_empty' },
]
