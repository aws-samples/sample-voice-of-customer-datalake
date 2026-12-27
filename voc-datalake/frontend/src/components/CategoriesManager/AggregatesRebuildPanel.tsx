/**
 * @fileoverview "Rebuild the counters" (8.00.00, admin only): beside the reprocess panel, the deployment's in
 * Administration → Taxonomy → Categories, a workspace's own on its settings page. It shows the newest daily
 * aggregates reconciliation of the scope (a match, or the counters that disagree and what repairs them) and starts a
 * rebuild of the scope's counters for a date range from the stored reviews: counts written as absolute values, a
 * bucket that emptied set to zero, nothing deleted. One replay of a scope at a time (409 while a rebuild or a
 * reprocess runs). docs/processing-pipeline.md → "Rebuilding aggregates from Administration".
 *
 * @module components/CategoriesManager/AggregatesRebuildPanel
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { AlertCircle, Calculator, Loader2 } from 'lucide-react'
import { apiErrorStatus } from '../../api/apiErrorStatus'
import { isTerminalRebuild, MAX_REBUILD_DAYS } from '../../api/aggregatesRebuildApi'
import type { AggregatesCheck, RebuildJob, RebuildRange } from '../../api/aggregatesRebuildApi'
import { formatCount } from '../../utils/numberFormat'
import ConfirmModal from '../ConfirmModal/ConfirmModal'
import { CHECK_STATUS, PROGRESS } from './rebuildCopy'
import { buildRange, utcToday } from './rebuildForm'
import { STATUS } from './reprocessCopy'
import { useAggregatesRebuild, useStartRebuild } from './useAggregatesRebuild'

function LastCheck({ check }: Readonly<{ check: AggregatesCheck | null }>) {
  const { t, i18n } = useTranslation('components')
  if (check === null) return <p className="text-xs text-muted">{t('categoriesManager.rebuild.noCheck')}</p>
  const status = CHECK_STATUS[check.status]
  return (
    <div className="rounded-md border border-border p-2 space-y-1 text-xs" data-testid="aggregates-last-check">
      <p>
        <span className={`badge badge-${status.tone}`}>{t(status.labelKey)}</span>
        {' '}{t('categoriesManager.rebuild.checkedDay', { day: check.day })}
        {check.status === 'mismatch' && ` · ${t('categoriesManager.rebuild.mismatched', { count: check.mismatched_rows })}`}
      </p>
      {check.mismatches.length > 0 && (
        <ul className="font-mono space-y-0.5">
          {check.mismatches.map((row) => (
            <li key={`${row.pk}#${row.field}`}>{row.pk} · {row.field}: {formatCount(row.stored, i18n.language)} → {formatCount(row.expected, i18n.language)}</li>
          ))}
        </ul>
      )}
      {check.repair !== null && <p className="text-muted">{check.repair}</p>}
    </div>
  )
}

function JobProgress({ job }: Readonly<{ job: RebuildJob }>) {
  const { t, i18n } = useTranslation('components')
  const running = !isTerminalRebuild(job)
  const status = STATUS[job.status]
  return (
    <div className="rounded-md border border-border bg-bg-accent p-3 space-y-2" aria-live="polite">
      <p className="flex flex-wrap items-center gap-2 text-xs">
        <span className={`badge badge-${status.tone}`}>
          {running && <Loader2 size={12} className="animate-spin" aria-hidden="true" />}
          {t(status.labelKey)}
        </span>
        <span className="text-muted">
          {t('categoriesManager.rebuild.progress', { from: job.date_from, to: job.date_to,
            done: formatCount(job.days_done, i18n.language), total: formatCount(job.days_total, i18n.language) })}
        </span>
      </p>
      <dl className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
        {PROGRESS.map(({ field, labelKey }) => (
          <div key={field}>
            <dt className="text-muted">{t(labelKey)}</dt>
            <dd className="font-mono text-text-strong">{formatCount(job[field], i18n.language)}</dd>
          </div>
        ))}
      </dl>
      {job.error !== undefined && <p role="alert" className="text-xs text-danger">{job.error}</p>}
    </div>
  )
}

function StartError({ error }: Readonly<{ error: unknown }>) {
  const { t } = useTranslation('components')
  const key = apiErrorStatus(error) === 409 ? 'categoriesManager.rebuild.alreadyRunning' : 'categoriesManager.rebuild.startError'
  return (
    <p role="alert" className="text-sm text-text flex items-center gap-2 bg-danger-subtle border border-danger/30 rounded-md px-3 py-2">
      <AlertCircle size={14} className="text-danger flex-shrink-0" aria-hidden="true" />
      {t(key)}
    </p>
  )
}

/** Whether a rebuild of the scope is under way (none read yet, or the newest one ended, is not). */
function isRunning(job: RebuildJob | null): boolean {
  return job !== null && !isTerminalRebuild(job)
}

interface RebuildConfirmProps {
  readonly range: RebuildRange | null
  readonly isOpen: boolean
  readonly isLoading: boolean
  readonly onConfirm: (range: RebuildRange) => void
  readonly onCancel: () => void
}

/** The confirmation of a rebuild of `range`; nothing while the chosen dates make no range. */
function RebuildConfirm({ range, isOpen, isLoading, onConfirm, onCancel }: RebuildConfirmProps) {
  const { t } = useTranslation('components')
  if (range === null) return null
  return (
    <ConfirmModal
      isOpen={isOpen}
      title={t('categoriesManager.rebuild.confirmTitle')}
      message={t('categoriesManager.rebuild.confirmMessage', { from: range.date_from, to: range.date_to })}
      confirmLabel={t('categoriesManager.rebuild.start')}
      variant="warning"
      isLoading={isLoading}
      onConfirm={() => onConfirm(range)}
      onCancel={onCancel}
    />
  )
}

export default function AggregatesRebuildPanel({ inWorkspace = false }: Readonly<{ inWorkspace?: boolean }>) {
  const { t } = useTranslation('components')
  const titleId = useId()
  const fromId = useId()
  const toId = useId()
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [confirming, setConfirming] = useState(false)
  const { data } = useAggregatesRebuild()
  const start = useStartRebuild(() => setConfirming(false))
  const today = utcToday()
  const range = buildRange(dateFrom, dateTo, today)
  const job = data?.job ?? null
  const busy = isRunning(job)

  return (
    <section className="rounded-lg border border-border p-3 sm:p-4 space-y-3" aria-labelledby={titleId}>
      <div className="flex items-center gap-2">
        <Calculator size={16} className="text-accent" aria-hidden="true" />
        <h3 id={titleId} className="text-sm font-semibold tracking-tight text-text-strong">{t('categoriesManager.rebuild.title')}</h3>
      </div>
      <p className="text-sm text-muted">
        {t(inWorkspace ? 'categoriesManager.rebuild.workspaceDescription' : 'categoriesManager.rebuild.description')}
      </p>
      <LastCheck check={data?.lastCheck ?? null} />
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <label htmlFor={fromId} className="block text-xs font-medium text-text-strong mb-1">{t('categoriesManager.reprocess.dateFrom')}</label>
          <input id={fromId} type="date" max={today} value={dateFrom} onChange={(event) => setDateFrom(event.target.value)}
            className="input py-1.5" />
        </div>
        <div>
          <label htmlFor={toId} className="block text-xs font-medium text-text-strong mb-1">{t('categoriesManager.reprocess.dateTo')}</label>
          <input id={toId} type="date" max={today} value={dateTo} onChange={(event) => setDateTo(event.target.value)}
            className="input py-1.5" />
        </div>
        <button type="button" className="btn btn-secondary" onClick={() => setConfirming(true)}
          disabled={busy || range === null || start.isPending}>
          <Calculator size={16} aria-hidden="true" />
          {t('categoriesManager.rebuild.start')}
        </button>
      </div>
      <p className="text-xs text-muted">{t('categoriesManager.rebuild.rangeHint', { max: MAX_REBUILD_DAYS })}</p>
      {start.isError && <StartError error={start.error} />}
      {job !== null && <JobProgress job={job} />}
      <RebuildConfirm range={range} isOpen={confirming} isLoading={start.isPending} onConfirm={(chosen) => start.mutate(chosen)}
        onCancel={() => setConfirming(false)} />
    </section>
  )
}
