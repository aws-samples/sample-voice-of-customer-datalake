/**
 * @fileoverview "Paused after repeated failures" notice on a Settings source card.
 * @module pages/Settings/SourceCircuitNotice
 *
 * Shown while the plugin's circuit breaker is tripped (plugins/_shared/circuit_breaker.py): every run of that breaker
 * is skipped until it is reset. Since 8.00.00 no trip turns the schedule off (the plugin's one rule fans the tick out
 * to every workspace), so the notice points to Reset, an admin's; turning a schedule that was turned off by hand back
 * on also closes the breaker (useSourceSchedule.ts).
 */
import { useTranslation } from 'react-i18next'
import { AlertTriangle, Loader2, RotateCcw } from 'lucide-react'
import { Tooltip } from '../../components/Tooltip/Tooltip'
import { useAdminOnlyReason } from '../../hooks/useAdminOnlyReason'
import { formatTimestamp } from './logsFormat'
import type { SourceCircuit } from '../../api/sourcesStatusSchema'

/** A one-line reason: the stored error is bounded at 500 characters, the card shows less. */
const MAX_REASON_CHARS = 160

function shortReason(error: string): string {
  const firstLine = (error.split('\n', 1)[0] ?? '').trim()
  return firstLine.length > MAX_REASON_CHARS ? `${firstLine.slice(0, MAX_REASON_CHARS - 1)}…` : firstLine
}

interface Props {
  readonly circuit: SourceCircuit
  readonly isAdmin: boolean
  readonly resetting: boolean
  readonly resetFailed: boolean
  readonly onReset: () => void
}

/** Reset, an admin's: for anyone else focusable and off (aria-disabled), saying why in its tooltip. */
function ResetButton({ isAdmin, resetting, onReset }: Readonly<Pick<Props, 'isAdmin' | 'resetting' | 'onReset'>>) {
  const { t } = useTranslation('settings')
  const adminOnly = useAdminOnlyReason(isAdmin)
  return (
    <Tooltip kind="description" content={adminOnly ?? t('sourceCard.circuit.resetHint')}>
      <button
        type="button"
        onClick={isAdmin ? onReset : undefined}
        disabled={isAdmin && resetting}
        aria-disabled={isAdmin ? undefined : true}
        className="btn btn-secondary btn-sm flex items-center gap-1.5 self-start disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {resetting
          ? <Loader2 size={14} className="animate-spin" aria-hidden="true" />
          : <RotateCcw size={14} aria-hidden="true" />}
        {resetting ? t('sourceCard.circuit.resetting') : t('sourceCard.circuit.reset')}
      </button>
    </Tooltip>
  )
}

export default function SourceCircuitNotice({ circuit, isAdmin, resetting, resetFailed, onReset }: Props) {
  const { t, i18n } = useTranslation('settings')
  if (!circuit.tripped) return null

  const reason = circuit.last_error === null || circuit.last_error === '' ? null : shortReason(circuit.last_error)
  return (
    <div role="status" className="mx-3 sm:mx-4 mb-3 rounded-md border border-warn bg-warn-subtle p-3 text-sm">
      <div className="flex flex-col sm:flex-row sm:items-start gap-2 sm:gap-3">
        <AlertTriangle size={16} aria-hidden="true" className="text-warn flex-shrink-0 mt-0.5" />
        <div className="min-w-0 flex-1 space-y-1">
          <p className="font-medium text-text-strong">{t('sourceCard.circuit.paused')}</p>
          <p className="text-text">
            {circuit.tripped_at === null ? null : (
              <span>{t('sourceCard.circuit.since', { time: formatTimestamp(circuit.tripped_at, t, i18n.language) })} · </span>
            )}
            <span>{t('sourceCard.circuit.failures', { n: circuit.failure_count })}</span>
          </p>
          {reason === null ? null : (
            // (the stored error in full behind its one short line)
            <Tooltip kind="description" content={circuit.last_error ?? undefined}>
              <p className="text-muted break-words">
                {t('sourceCard.circuit.reason', { reason })}
              </p>
            </Tooltip>
          )}
          <p className="text-muted">{t('sourceCard.circuit.skippedUntilReset')}</p>
          {resetFailed && <p className="text-warn" role="alert">{t('sourceCard.circuit.resetFailed')}</p>}
        </div>
        <ResetButton isAdmin={isAdmin} resetting={resetting} onReset={onReset} />
      </div>
    </div>
  )
}
