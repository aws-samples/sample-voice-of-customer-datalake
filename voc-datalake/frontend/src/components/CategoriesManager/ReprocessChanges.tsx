/**
 * @fileoverview "What changed": a reprocess job's old/new comparison (8.00.00), opened from its progress. Each review
 * it rewrote, with every field it changed before and after; a field holding the review's own words is named as
 * changed, its words never shown (they are not copied into the comparison: lambda/shared/reprocess_changes.py). The
 * first reviews are listed, all are counted. docs/categories.md → "What a reprocess changed".
 *
 * @module components/CategoriesManager/ReprocessChanges
 */
import { useId, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { ChevronDown, ChevronRight, Loader2 } from 'lucide-react'
import { aggregatesRebuildApi, reprocessChangesKey } from '../../api/aggregatesRebuildApi'
import type { ReprocessChanges as Changes } from '../../api/aggregatesRebuildApi'
import { formatCount } from '../../utils/numberFormat'
import { scopedKey, useConfigScope } from '../../workspace/configScope'

/** A label as the comparison kept it: text, a number, a map of dimensions, or nothing. */
function shown(value: unknown): string {
  if (value === undefined || value === null || value === '') return '—'
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') return String(value)
  return JSON.stringify(value)
}

function ChangeList({ changes }: Readonly<{ changes: Changes }>) {
  const { t, i18n } = useTranslation('components')
  if (changes.items.length === 0) return <p className="text-xs text-muted">{t('categoriesManager.reprocess.changes.none')}</p>
  return (
    <div className="space-y-2">
      {changes.truncated && (
        <p className="text-xs text-muted">
          {t('categoriesManager.reprocess.changes.truncated', {
            shown: formatCount(changes.items.length, i18n.language), total: formatCount(changes.total, i18n.language),
          })}
        </p>
      )}
      <ul className="space-y-2 max-h-80 overflow-y-auto" data-testid="reprocess-changes">
        {changes.items.map((item) => (
          <li key={item.feedback_id} className="rounded-md border border-border p-2 text-xs">
            <p className="font-mono text-text-strong">{item.feedback_id} · {item.source_platform}</p>
            <ul className="mt-1 space-y-0.5">
              {item.fields.map((field) => (
                <li key={field.field}>
                  <span className="text-muted">{field.field}: </span>
                  {field.values_kept
                    ? <span>{shown(field.before)} → <strong>{shown(field.after)}</strong></span>
                    : <span className="text-muted">{t('categoriesManager.reprocess.changes.textChanged')}</span>}
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function ReprocessChanges({ jobId }: Readonly<{ jobId: string }>) {
  const { t } = useTranslation('components')
  const scope = useConfigScope()
  const panelId = useId()
  const [open, setOpen] = useState(false)
  const { data, isLoading, isError } = useQuery({
    queryKey: scopedKey(reprocessChangesKey(jobId), scope),
    queryFn: () => aggregatesRebuildApi.getChanges(jobId, scope),
    enabled: open,
  })
  return (
    <div className="space-y-2">
      <button type="button" className="btn btn-ghost btn-sm" aria-expanded={open} aria-controls={panelId}
        onClick={() => setOpen((current) => !current)}>
        {open ? <ChevronDown size={14} aria-hidden="true" /> : <ChevronRight size={14} aria-hidden="true" />}
        {t('categoriesManager.reprocess.changes.toggle')}
      </button>
      {open && (
        <div id={panelId}>
          {isLoading && <Loader2 size={14} className="animate-spin" aria-label={t('categoriesManager.reprocess.changes.loading')} />}
          {isError && <p role="alert" className="text-xs text-danger">{t('categoriesManager.reprocess.changes.error')}</p>}
          {data !== undefined && <ChangeList changes={data} />}
        </div>
      )}
    </div>
  )
}
